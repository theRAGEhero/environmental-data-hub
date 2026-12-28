"""Read-only physical component inventory for ZIP, XLSX and ODS inputs.

The inventory is independent of historical WS1 profile sidecars. It enumerates
archive members and workbook sheet/table declarations in original order,
retaining duplicate member occurrence, locators, visibility and malformation
evidence. Nothing is extracted to disk, written or fetched over the network.

Cell-level materialization is explicitly deferred: worksheet cell XML is not
scanned, ``formula_cache_status`` stays ``None`` and ``cell_materialization``
is ``"deferred"``. A listed sheet is not an extracted table.
"""

from __future__ import annotations

import posixpath
import re
import xml.etree.ElementTree as ET
import zipfile
import zlib
from dataclasses import dataclass, replace
from io import BytesIO
from pathlib import Path

DEFAULT_MAX_MEMBERS = 10_000
DEFAULT_MAX_EXPANDED_BYTES = 1024 ** 3
MAX_NESTED_WORKBOOK_BYTES = 64 * 1024 * 1024
MAX_XML_METADATA_BYTES = 64 * 1024 * 1024
CELL_MATERIALIZATION = "deferred"

OFFICE = "urn:oasis:names:tc:opendocument:xmlns:office:1.0"
ODS_TABLE = "urn:oasis:names:tc:opendocument:xmlns:table:1.0"
XLSX_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
XLSX_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

# Recognised for physical listing only; no extraction is implied.
RECOGNIZED_SUFFIXES = frozenset({
    ".csv", ".tsv", ".parquet", ".dbf", ".shp", ".shx", ".prj", ".cpg",
    ".sbn", ".sbx", ".qix", ".xml", ".json", ".geojson", ".txt", ".pdf",
    ".css", ".md", ".html", ".htm", ".yaml", ".yml", ".xlsx", ".ods", ".zip",
})

# Name-pattern hint only (legacy cover/index heuristic); never removes a sheet.
INDEX_NAME = re.compile(
    r"^(?:index|indice|titolo|descrizione.*|copertina|cover|serie storiche.*)$", re.I)


@dataclass(frozen=True, slots=True)
class ComponentEntry:
    member: str | None
    occurrence: int
    sheet: str | None
    sheet_ordinal: int | None
    role: str
    status: str
    format: str | None = None
    visible: bool | None = None
    sheet_state: str | None = None
    is_index: bool | None = None
    source_sheet: str | None = None
    sheet_id: str | None = None
    relationship_id: str | None = None
    source_part: str | None = None
    size_bytes: int | None = None
    compressed_bytes: int | None = None
    failure_reason: str | None = None
    formula_cache_status: str | None = None
    cell_materialization: str = CELL_MATERIALIZATION


class _UnreadableWorkbook(Exception):
    """A nested/direct workbook cannot be structurally listed."""


class _BudgetExceeded(ValueError):
    """An explicit physical or expanded-byte limit would be exceeded."""


@dataclass
class _Budget:
    max_members: int
    max_expanded_bytes: int
    members: int = 0
    expanded_bytes: int = 0

    def add_archive(self, entries, *, context: str) -> None:
        member_total = self.members + len(entries)
        if member_total > self.max_members:
            raise _BudgetExceeded(
                f"inventory member limit exceeded: {member_total} > "
                f"max_members={self.max_members} ({context})")
        expanded = sum(entry.file_size for entry in entries)
        byte_total = self.expanded_bytes + expanded
        if byte_total > self.max_expanded_bytes:
            raise _BudgetExceeded(
                f"inventory expanded byte limit exceeded: {byte_total} > "
                f"max_expanded_bytes={self.max_expanded_bytes} ({context})")
        self.members = member_total
        self.expanded_bytes = byte_total

    def check_output(self, count: int, *, context: str) -> None:
        if count > self.max_members:
            raise _BudgetExceeded(
                f"inventory component limit exceeded: {count} > "
                f"max_members={self.max_members} ({context})")


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _suffix(name: str) -> str:
    base = posixpath.basename(name.replace("\\", "/"))
    return posixpath.splitext(base)[1].lower()


def _index_hint(name: str | None) -> bool | None:
    if name is None:
        return None
    return bool(INDEX_NAME.match(name.strip()))


def _read_bounded(stream, *, max_bytes: int, label: str) -> bytes:
    data = bytearray()
    while True:
        chunk = stream.read(65_536)
        if not chunk:
            break
        if len(data) + len(chunk) > max_bytes:
            raise _UnreadableWorkbook(
                f"{label}: expanded content exceeds declared size/bound")
        data.extend(chunk)
    return bytes(data)


def _parse_xml(data: bytes, label: str) -> ET.Element:
    try:
        return ET.fromstring(data)
    except ET.ParseError as error:
        raise _UnreadableWorkbook(f"{label}: invalid XML ({error})") from error


def _read_zip_entry(archive: zipfile.ZipFile, info: zipfile.ZipInfo, *,
                    max_bytes: int, label: str) -> bytes:
    """Read one ZIP member selected by ZipInfo, bounded before and during read."""
    if info.file_size > max_bytes:
        raise _UnreadableWorkbook(
            f"{label}: declared size {info.file_size} exceeds read cap "
            f"of {max_bytes} bytes")
    try:
        with archive.open(info) as stream:
            return _read_bounded(stream, max_bytes=max_bytes, label=label)
    except _UnreadableWorkbook:
        raise
    except (zipfile.BadZipFile, RuntimeError, OSError, EOFError,
            NotImplementedError, zlib.error) as error:
        raise _UnreadableWorkbook(
            f"cannot read member {label!r}: {error}") from error


def _read_part(archive: zipfile.ZipFile, name: str) -> bytes:
    return _read_zip_entry(archive, archive.getinfo(name),
                           max_bytes=MAX_XML_METADATA_BYTES, label=name)


def _open_zip_bytes(data: bytes, label: str) -> zipfile.ZipFile:
    try:
        return zipfile.ZipFile(BytesIO(data))
    except zipfile.BadZipFile as error:
        raise _UnreadableWorkbook(
            f"{label}: not a readable ZIP package: {error}") from error


class _BoundedZipStream:
    """File-like reader that refuses to yield more than its declared bound."""

    def __init__(self, stream, *, max_bytes: int, label: str):
        self._stream = stream
        self._max_bytes = max_bytes
        self._read_bytes = 0
        self._label = label

    def read(self, size: int = -1) -> bytes:
        if size is None or size < 0 or size > 65_536:
            size = 65_536
        chunk = self._stream.read(size)
        self._read_bytes += len(chunk)
        if self._read_bytes > self._max_bytes:
            raise _UnreadableWorkbook(
                f"{self._label}: expanded content exceeds declared/bounded size")
        return chunk


def _package_names(archive: zipfile.ZipFile) -> set[str]:
    names: set[str] = set()
    for info in archive.infolist():
        if info.is_dir():
            continue
        if info.filename in names:
            raise _UnreadableWorkbook(
                f"ambiguous duplicate package entry {info.filename!r}")
        names.add(info.filename)
    return names


def _resolve_part(target: str) -> str:
    if not target or "\\" in target:
        raise _UnreadableWorkbook(f"invalid internal relationship target {target!r}")
    if target.startswith("//") or "://" in target:
        raise _UnreadableWorkbook(
            f"external relationship target {target!r} is not a package part")
    if target.startswith("/"):
        normalized = posixpath.normpath(target.lstrip("/"))
    else:
        normalized = posixpath.normpath(posixpath.join("xl", target))
    if normalized in {"", ".", ".."} or normalized.startswith("../"):
        raise _UnreadableWorkbook(
            f"relationship target escapes package: {target!r}")
    return normalized


def _sheet_relationship_id(element: ET.Element) -> str | None:
    for key, value in element.attrib.items():
        if key == f"{{{XLSX_REL}}}id":
            return value
    for key, value in element.attrib.items():
        if _local(key) == "id":
            return value
    return None


def _xlsx_entries(archive: zipfile.ZipFile, *, member: str | None,
                  occurrence: int, budget: _Budget, base_entries: int,
                  label: str) -> list[ComponentEntry]:
    names = _package_names(archive)
    for required in ("xl/workbook.xml", "xl/_rels/workbook.xml.rels"):
        if required not in names:
            raise _UnreadableWorkbook(f"{label}: XLSX package lacks {required}")
    workbook = _parse_xml(_read_part(archive, "xl/workbook.xml"),
                          f"{label}: xl/workbook.xml")
    relationships = _parse_xml(_read_part(archive, "xl/_rels/workbook.xml.rels"),
                               f"{label}: xl/_rels/workbook.xml.rels")
    rels: dict[str, tuple[str, str]] = {}
    for element in relationships.iter():
        if _local(element.tag) != "Relationship":
            continue
        rel_id = element.get("Id")
        target = element.get("Target")
        if not rel_id or not target:
            raise _UnreadableWorkbook(
                f"{label}: relationship missing Id or Target")
        if rel_id in rels:
            raise _UnreadableWorkbook(
                f"{label}: duplicate relationship Id {rel_id!r}")
        if element.get("TargetMode") == "External":
            raise _UnreadableWorkbook(
                f"{label}: external relationship {rel_id!r} is not supported")
        rels[rel_id] = (_resolve_part(target), element.get("Type") or "")

    entries: list[ComponentEntry] = []
    ordinal = 0
    sheets_container = workbook.find(f"{{{XLSX_MAIN}}}sheets")
    declared_sheets = ([] if sheets_container is None else
                       sheets_container.findall(f"{{{XLSX_MAIN}}}sheet"))
    for element in declared_sheets:
        ordinal += 1
        name = element.get("name")
        state = element.get("state")
        rel_id = _sheet_relationship_id(element)
        if rel_id is None or rel_id not in rels:
            raise _UnreadableWorkbook(
                f"{label}: sheet {ordinal} ({name!r}) references missing "
                f"relationship {rel_id!r}")
        target, rel_type = rels[rel_id]
        if target not in names:
            raise _UnreadableWorkbook(
                f"{label}: sheet {ordinal} ({name!r}) relationship target "
                f"missing from package: {target!r}")
        if state is None or state == "visible":
            visible: bool | None = True
        elif state in {"hidden", "veryHidden"}:
            visible = False
        else:
            visible = None
        if rel_type.endswith("/chartsheet"):
            role = "xlsx_chartsheet"
        elif rel_type.endswith("/dialogsheet"):
            role = "xlsx_dialogsheet"
        else:
            role = "xlsx_worksheet"
        budget.check_output(base_entries + len(entries) + 1, context=label)
        entries.append(ComponentEntry(
            member=member,
            occurrence=occurrence,
            sheet=name,
            sheet_ordinal=ordinal,
            role=role,
            status="inventory_only",
            format="xlsx",
            visible=visible,
            sheet_state=state,
            is_index=_index_hint(name),
            source_sheet=None,
            sheet_id=element.get("sheetId"),
            relationship_id=rel_id,
            source_part=target,
        ))
    if ordinal == 0:
        raise _UnreadableWorkbook(f"{label}: XLSX workbook declares no sheets")
    return entries


def _attr_local(element: ET.Element, local_name: str) -> str | None:
    for key, value in element.attrib.items():
        if _local(key) == local_name:
            return value
    return None


def _ods_entries(archive: zipfile.ZipFile, *, member: str | None,
                 occurrence: int, budget: _Budget, base_entries: int,
                 label: str) -> list[ComponentEntry]:
    names = _package_names(archive)
    if "content.xml" not in names:
        raise _UnreadableWorkbook(f"{label}: ODS package lacks content.xml")
    info = archive.getinfo("content.xml")
    xml_label = f"{label}: content.xml"
    tables: list[dict[str, object]] = []
    stack: list[ET.Element] = []
    active_table: ET.Element | None = None
    active_depth: int | None = None
    try:
        with archive.open(info) as raw:
            stream = _BoundedZipStream(
                raw, max_bytes=info.file_size, label=xml_label)
            for event, elem in ET.iterparse(stream, events=("start", "end")):
                if event == "start":
                    parent = stack[-1] if stack else None
                    if (elem.tag == f"{{{ODS_TABLE}}}table"
                            and len(stack) == 3
                            and parent.tag == f"{{{OFFICE}}}spreadsheet"
                            and stack[-2].tag == f"{{{OFFICE}}}body"
                            and stack[0].tag == f"{{{OFFICE}}}document-content"):
                        budget.check_output(base_entries + len(tables) + 1, context=label)
                        tables.append({
                            "name": elem.get(f"{{{ODS_TABLE}}}name"),
                            "display": _attr_local(elem, "display"),
                            "source_sheet": None,
                        })
                        active_table = elem
                    elif (active_table is not None
                          and active_depth == len(stack)
                          and stack[-1] is active_table
                          and _local(elem.tag) == "table-source"):
                        if tables[-1]["source_sheet"] is None:
                            tables[-1]["source_sheet"] = _attr_local(
                                elem, "table-name")
                    stack.append(elem)
                    if elem is active_table:
                        active_depth = len(stack)
                else:
                    if elem is active_table:
                        active_table = None
                        active_depth = None
                    stack.pop()
                    parent = stack[-1] if stack else None
                    elem.clear()
                    if parent is not None:
                        if len(parent) and parent[-1] is elem:
                            del parent[-1]
                        else:
                            parent.remove(elem)
    except _UnreadableWorkbook:
        raise
    except ET.ParseError as error:
        raise _UnreadableWorkbook(
            f"{xml_label}: invalid XML ({error})") from error
    except (zipfile.BadZipFile, RuntimeError, OSError, EOFError,
            NotImplementedError, zlib.error) as error:
        raise _UnreadableWorkbook(
            f"cannot read part 'content.xml': {error}") from error
    if not tables:
        raise _UnreadableWorkbook(f"{label}: ODS content.xml contains no tables")
    entries: list[ComponentEntry] = []
    for ordinal, table in enumerate(tables, start=1):
        name = table["name"]
        display = table["display"]
        if display is None:
            visible: bool | None = None
        elif display.lower() == "true":
            visible = True
        elif display.lower() == "false":
            visible = False
        else:
            visible = None
        entries.append(ComponentEntry(
            member=member,
            occurrence=occurrence,
            sheet=name,
            sheet_ordinal=ordinal,
            role="ods_table",
            status="inventory_only",
            format="ods",
            visible=visible,
            sheet_state=display,
            is_index=_index_hint(name),
            source_sheet=table["source_sheet"],
            sheet_id=None,
            relationship_id=None,
            source_part="content.xml",
        ))
    return entries


def _workbook_component_entries(
        archive: zipfile.ZipFile, suffix: str, *, member: str | None,
        occurrence: int, role: str, fmt: str, size_bytes: int | None,
        compressed_bytes: int | None, budget: _Budget, base_entries: int,
        label: str) -> list[ComponentEntry]:
    """Shared direct/nested package listing; caller owns the open ZipFile."""
    budget.add_archive(archive.infolist(), context=label)
    workbook_entry = ComponentEntry(
        member=member, occurrence=occurrence, sheet=None, sheet_ordinal=None,
        role=role, status="inventory_only", format=fmt, size_bytes=size_bytes,
        compressed_bytes=compressed_bytes)
    parser = _xlsx_entries if suffix == ".xlsx" else _ods_entries
    try:
        sheets = parser(
            archive, member=member, occurrence=occurrence, budget=budget,
            base_entries=base_entries + 1, label=label)
    except _UnreadableWorkbook as error:
        workbook_entry = replace(workbook_entry, status="unreadable",
                                 failure_reason=str(error))
        sheets = []
    budget.check_output(base_entries + 1 + len(sheets), context=label)
    return [workbook_entry, *sheets]


def _direct_workbook(path: Path, suffix: str, budget: _Budget) -> list[ComponentEntry]:
    role = "xlsx_workbook" if suffix == ".xlsx" else "ods_workbook"
    size = path.stat().st_size
    label = f"direct {path.name}"
    try:
        archive = zipfile.ZipFile(path)
    except zipfile.BadZipFile as error:
        budget.check_output(1, context=label)
        return [ComponentEntry(
            member=None, occurrence=1, sheet=None, sheet_ordinal=None,
            role=role, status="unreadable", format=suffix[1:], size_bytes=size,
            failure_reason=f"{label}: not a readable ZIP package: {error}")]
    with archive:
        return _workbook_component_entries(
            archive, suffix, member=None, occurrence=1, role=role,
            fmt=suffix[1:], size_bytes=size, compressed_bytes=None,
            budget=budget, base_entries=0, label=label)


def _nested_workbook_entries(
        archive: zipfile.ZipFile, info: zipfile.ZipInfo, suffix: str,
        occurrence: int, budget: _Budget, base_entries: int,
        label: str) -> list[ComponentEntry]:
    name = info.filename
    role = "xlsx_workbook" if suffix == ".xlsx" else "ods_workbook"
    fmt = suffix[1:]
    inner_label = f"{label}:{name} occurrence {occurrence}"
    member_entry = ComponentEntry(
        member=name, occurrence=occurrence, sheet=None, sheet_ordinal=None,
        role=role, status="inventory_only", format=fmt,
        size_bytes=info.file_size, compressed_bytes=info.compress_size)
    try:
        data = _read_zip_entry(archive, info,
                               max_bytes=MAX_NESTED_WORKBOOK_BYTES,
                               label=inner_label)
        inner = _open_zip_bytes(data, inner_label)
    except _UnreadableWorkbook as error:
        budget.check_output(base_entries + 1, context=label)
        return [replace(member_entry, status="unreadable",
                        failure_reason=str(error))]
    with inner:
        return _workbook_component_entries(
            inner, suffix, member=name, occurrence=occurrence, role=role,
            fmt=fmt, size_bytes=info.file_size,
            compressed_bytes=info.compress_size, budget=budget,
            base_entries=base_entries, label=inner_label)


def _archive_entries(archive: zipfile.ZipFile, budget: _Budget,
                     label: str) -> list[ComponentEntry]:
    budget.add_archive(archive.infolist(), context=label)
    occurrences: dict[str, int] = {}
    result: list[ComponentEntry] = []
    for info in archive.infolist():
        if info.is_dir():
            continue
        name = info.filename
        occurrence = occurrences.get(name, 0) + 1
        occurrences[name] = occurrence
        suffix = _suffix(name)
        fmt = suffix[1:] or None
        if suffix in {".xlsx", ".ods"}:
            result.extend(_nested_workbook_entries(
                archive, info, suffix, occurrence, budget, len(result), label))
            continue
        status = "inventory_only" if suffix in RECOGNIZED_SUFFIXES else "unsupported"
        entry = ComponentEntry(
            member=name, occurrence=occurrence, sheet=None, sheet_ordinal=None,
            role="archive_member", status=status, format=fmt,
            size_bytes=info.file_size, compressed_bytes=info.compress_size)
        budget.check_output(len(result) + 1, context=label)
        result.append(entry)
    return result


def inventory(path: str | Path, *, max_members: int = DEFAULT_MAX_MEMBERS,
              max_expanded_bytes: int = DEFAULT_MAX_EXPANDED_BYTES
              ) -> list[ComponentEntry]:
    """Return typed, immutable physical component entries in source order.

    Limits cover outer archive entries, nested workbook package entries and
    emitted component entries. Malformed outer ZIP containers raise ValueError;
    malformed nested/direct workbooks are returned as explicit ``unreadable``
    entries with no fabricated sheets. No files are written or extracted.
    """
    if not isinstance(max_members, int) or isinstance(max_members, bool) or max_members < 0:
        raise ValueError("max_members must be a non-negative integer")
    if (not isinstance(max_expanded_bytes, int) or isinstance(max_expanded_bytes, bool)
            or max_expanded_bytes < 0):
        raise ValueError("max_expanded_bytes must be a non-negative integer")
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(str(source))
    budget = _Budget(max_members=max_members,
                     max_expanded_bytes=max_expanded_bytes)
    suffix = source.suffix.lower()
    if suffix in {".xlsx", ".ods"}:
        return _direct_workbook(source, suffix, budget)
    if suffix == ".zip" or zipfile.is_zipfile(source):
        try:
            archive = zipfile.ZipFile(source)
        except zipfile.BadZipFile as error:
            raise ValueError(
                f"{source.name}: malformed ZIP archive: {error}") from error
        with archive:
            return _archive_entries(archive, budget, source.name)
    status = "inventory_only" if suffix in RECOGNIZED_SUFFIXES else "unsupported"
    return [ComponentEntry(
        member=None, occurrence=1, sheet=None, sheet_ordinal=None,
        role="direct_file", status=status, format=suffix[1:] or None,
        size_bytes=source.stat().st_size)]
