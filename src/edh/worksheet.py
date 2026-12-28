"""Bounded, read-only cell iterator for one explicit direct-XLSX worksheet.

Physical member/sheet inventory is handled separately by
``edh.components.inventory``.  This module reads exactly one named worksheet
from a direct ``.xlsx`` path and streams immutable ``SourceCell`` records with
locators, raw type/value tokens, formula text, separate formula-cache presence
(including a cached zero) and resolved source text for shared/inline strings.
Formulas are not evaluated and numbers, dates or units are not interpreted.
Blank cells present in XML are emitted; absent cells are not synthesized.
Nothing is extracted to disk, written or fetched over the network.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
import zipfile
import zlib
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

from . import components

XLSX_MAIN = components.XLSX_MAIN

Q_WORKSHEET = f"{{{XLSX_MAIN}}}worksheet"
Q_SHEETDATA = f"{{{XLSX_MAIN}}}sheetData"
Q_ROW = f"{{{XLSX_MAIN}}}row"
Q_CELL = f"{{{XLSX_MAIN}}}c"
Q_VALUE = f"{{{XLSX_MAIN}}}v"
Q_FORMULA = f"{{{XLSX_MAIN}}}f"
Q_INLINE = f"{{{XLSX_MAIN}}}is"
Q_TEXT = f"{{{XLSX_MAIN}}}t"
Q_RUN = f"{{{XLSX_MAIN}}}r"
Q_SST = f"{{{XLSX_MAIN}}}sst"
Q_SST_ITEM = f"{{{XLSX_MAIN}}}si"

DEFAULT_MAX_ROWS = 1_048_576
DEFAULT_MAX_CELLS = 5_000_000
DEFAULT_MAX_PART_BYTES = 128 * 1024 * 1024
DEFAULT_MAX_SHARED_STRINGS = 2_000_000

_CELL_REF = re.compile(r"([A-Z]+)([1-9][0-9]*)")
_POSITIVE_INT = re.compile(r"[1-9][0-9]*")
_NONNEGATIVE_INT = re.compile(r"[0-9]+")


class WorksheetError(ValueError):
    """Explicit structural worksheet failure."""

    def __init__(self, message: str, *, code: str | None = None):
        super().__init__(message)
        self.code = code


@dataclass(frozen=True, slots=True)
class SourceCell:
    """Immutable structural evidence for one direct-XLSX worksheet cell.

    ``row``/``column`` are one-based; ``a1`` preserves the source reference.
    ``source_type`` is the raw ``t`` attribute or ``None`` when absent.
    ``raw_lexeme`` is exact ``<v>`` text and ``raw_lexeme_present`` distinguishes
    an absent element from an empty one.  ``formula`` is exact ``<f>`` text and
    ``formula_present`` preserves an empty formula element.  ``cached_lexeme``
    and ``cached_lexeme_present`` describe only a formula's ``<v>`` cache, so a
    cached ``"0"`` differs from absent cache.  ``source_text`` resolves shared
    and inline string text only.
    """

    sheet: str
    sheet_ordinal: int
    sheet_id: str | None
    relationship_id: str | None
    source_part: str
    row: int
    column: int
    a1: str
    cell_ordinal: int
    source_type: str | None
    raw_lexeme: str | None
    raw_lexeme_present: bool
    formula: str | None
    formula_present: bool
    cached_lexeme: str | None
    cached_lexeme_present: bool
    source_text: str | None


def _check_limit(name: str, value: object) -> int:
    if (not isinstance(value, int) or isinstance(value, bool) or value < 0):
        raise ValueError(f"{name} must be a non-negative integer")
    return value


def _rich_text(element: ET.Element) -> str:
    """Concatenate direct/rich text runs of an ``<is>`` or ``<si>`` element."""
    parts: list[str] = []
    for child in element:
        if child.tag == Q_TEXT:
            parts.append(child.text or "")
        elif child.tag == Q_RUN:
            for sub in child:
                if sub.tag == Q_TEXT:
                    parts.append(sub.text or "")
    return "".join(parts)


def _column_number(letters: str) -> int:
    number = 0
    for letter in letters:
        number = number * 26 + ord(letter) - ord("A") + 1
    return number


def _select_sheet(source: Path, sheet: str) -> components.ComponentEntry:
    if not isinstance(sheet, str):
        raise WorksheetError("sheet must be an exact string name",
                             code="invalid_sheet")
    try:
        entries = components.inventory(source)
    except ValueError as error:
        raise WorksheetError(str(error), code="inventory_failed") from error
    workbooks = [
        entry for entry in entries
        if entry.member is None and entry.role == "xlsx_workbook"]
    if workbooks and workbooks[0].status == "unreadable":
        raise WorksheetError(
            workbooks[0].failure_reason or "XLSX workbook is unreadable",
            code="unreadable_workbook")
    matches = [
        entry for entry in entries
        if entry.member is None and entry.sheet == sheet
        and entry.role in {"xlsx_worksheet", "xlsx_chartsheet", "xlsx_dialogsheet"}
    ]
    if len(matches) > 1:
        raise WorksheetError(
            f"ambiguous sheet selection: {len(matches)} sheets named {sheet!r}",
            code="ambiguous_sheet")
    if not matches:
        raise WorksheetError(f"sheet {sheet!r} not found in workbook",
                             code="missing_sheet")
    selected = matches[0]
    if selected.role != "xlsx_worksheet":
        raise WorksheetError(
            f"sheet {sheet!r} has unsupported role {selected.role!r}",
            code="unsupported_sheet")
    if selected.source_part is None or selected.sheet_ordinal is None:
        raise WorksheetError(
            f"sheet {sheet!r} lacks a package part locator",
            code="missing_sheet_locator")
    return selected


def _read_part_bytes(archive: zipfile.ZipFile, name: str, *,
                     max_bytes: int) -> bytes:
    try:
        info = archive.getinfo(name)
    except KeyError as error:
        raise WorksheetError(
            f"package part {name!r} is missing", code="missing_package_part") from error
    if info.is_dir():
        raise WorksheetError(
            f"package part {name!r} is a directory", code="invalid_package_part")
    if info.file_size > max_bytes:
        raise WorksheetError(
            f"{name}: declared size {info.file_size} exceeds read cap of "
            f"{max_bytes} bytes", code="limit_exceeded")
    try:
        return components._read_zip_entry(
            archive, info, max_bytes=max_bytes, label=name)
    except components._UnreadableWorkbook as error:
        code = "limit_exceeded" if "exceeds" in str(error) else "unreadable_part"
        raise WorksheetError(str(error), code=code) from error


def _parse_xml(data: bytes, label: str) -> ET.Element:
    try:
        return components._parse_xml(data, label)
    except components._UnreadableWorkbook as error:
        raise WorksheetError(str(error), code="invalid_xml") from error


def _shared_strings_part(archive: zipfile.ZipFile, names: set[str], *,
                         max_part_bytes: int) -> str | None:
    rels_name = "xl/_rels/workbook.xml.rels"
    if rels_name not in names:
        raise WorksheetError(
            f"XLSX package lacks {rels_name}",
            code="missing_package_part")
    root = _parse_xml(
        _read_part_bytes(archive, rels_name, max_bytes=max_part_bytes),
        rels_name)
    targets: list[str] = []
    for element in root.iter():
        if components._local(element.tag) != "Relationship":
            continue
        rel_type = element.get("Type") or ""
        if not rel_type.endswith("/sharedStrings"):
            continue
        target = element.get("Target")
        if not target:
            raise WorksheetError(
                "sharedStrings relationship lacks Target",
                code="invalid_relationship")
        if element.get("TargetMode") == "External":
            raise WorksheetError(
                "external sharedStrings relationship is not supported",
                code="unsupported_relationship")
        try:
            targets.append(components._resolve_part(target))
        except components._UnreadableWorkbook as error:
            raise WorksheetError(
                str(error), code="invalid_relationship") from error
    if len(targets) > 1:
        raise WorksheetError(
            "multiple sharedStrings relationships are ambiguous",
            code="ambiguous_shared_strings")
    if not targets:
        return None
    if targets[0] not in names:
        raise WorksheetError(
            f"sharedStrings target missing from package: {targets[0]!r}",
            code="missing_shared_strings_part")
    return targets[0]


def _read_shared_strings(archive: zipfile.ZipFile, part: str, *,
                         max_part_bytes: int, max_shared_strings: int
                         ) -> tuple[str, ...]:
    info = archive.getinfo(part)
    if info.file_size > max_part_bytes:
        raise WorksheetError(
            f"{part}: declared size {info.file_size} exceeds read cap of "
            f"{max_part_bytes} bytes", code="limit_exceeded")
    strings: list[str] = []
    try:
        with archive.open(info) as raw:
            stream = components._BoundedZipStream(
                raw, max_bytes=info.file_size, label=part)
            for event, element in ET.iterparse(stream, events=("start", "end")):
                if event == "end" and element.tag == Q_SST_ITEM:
                    strings.append(_rich_text(element))
                    if len(strings) > max_shared_strings:
                        raise WorksheetError(
                            f"shared string count exceeds "
                            f"max_shared_strings={max_shared_strings}",
                            code="limit_exceeded")
                    element.clear()
    except WorksheetError:
        raise
    except components._UnreadableWorkbook as error:
        code = "limit_exceeded" if "exceeds" in str(error) else "unreadable_part"
        raise WorksheetError(str(error), code=code) from error
    except ET.ParseError as error:
        raise WorksheetError(
            f"invalid XML in {part} ({error})", code="invalid_xml") from error
    except (zipfile.BadZipFile, RuntimeError, OSError, EOFError,
            NotImplementedError, zlib.error) as error:
        raise WorksheetError(
            f"cannot read part {part!r}: {error}", code="unreadable_part") from error
    return tuple(strings)


def _parse_cell(cell: ET.Element, *, expected_row: int | None,
                cell_ordinal: int, sheet_entry: components.ComponentEntry,
                shared_strings: tuple[str, ...] | None) -> SourceCell:
    ref = cell.get("r")
    if ref is None:
        raise WorksheetError(
            f"sheet {sheet_entry.sheet!r}: cell {cell_ordinal} lacks r reference",
            code="missing_cell_reference")
    match = _CELL_REF.fullmatch(ref)
    if match is None:
        raise WorksheetError(
            f"sheet {sheet_entry.sheet!r}: invalid cell reference {ref!r}",
            code="invalid_cell_reference")
    letters, row_text = match.groups()
    row = int(row_text)
    if expected_row is not None and row != expected_row:
        raise WorksheetError(
            f"sheet {sheet_entry.sheet!r}!{ref}: cell row {row} does not match "
            f"row element reference {expected_row}",
            code="row_reference_mismatch")
    column = _column_number(letters)
    locator = f"{sheet_entry.sheet}!{ref}"

    values: list[ET.Element] = []
    formulas: list[ET.Element] = []
    inline_elements: list[ET.Element] = []
    for child in cell:
        if child.tag == Q_VALUE:
            values.append(child)
        elif child.tag == Q_FORMULA:
            formulas.append(child)
        elif child.tag == Q_INLINE:
            inline_elements.append(child)
        else:
            raise WorksheetError(
                f"{locator}: unsupported cell child {components._local(child.tag)!r}",
                code="unsupported_cell_child")
    if len(values) > 1 or len(formulas) > 1 or len(inline_elements) > 1:
        raise WorksheetError(
            f"{locator}: repeated cell value/formula/inline element",
            code="ambiguous_cell_content")

    source_type = cell.get("t")
    if values:
        raw_lexeme_present = True
        raw_lexeme = values[0].text if values[0].text is not None else ""
    else:
        raw_lexeme_present = False
        raw_lexeme = None
    if formulas:
        formula_present = True
        formula = formulas[0].text if formulas[0].text is not None else ""
    else:
        formula_present = False
        formula = None
    if formula_present and raw_lexeme_present:
        cached_lexeme_present = True
        cached_lexeme = raw_lexeme
    else:
        cached_lexeme_present = False
        cached_lexeme = None

    source_text: str | None = None
    if source_type == "inlineStr" and inline_elements:
        source_text = _rich_text(inline_elements[0])
    if source_type == "s":
        if not raw_lexeme_present or raw_lexeme == "":
            raise WorksheetError(
                f"{locator}: shared string cell lacks a <v> index",
                code="missing_shared_string_index")
        if _NONNEGATIVE_INT.fullmatch(raw_lexeme) is None:
            raise WorksheetError(
                f"{locator}: invalid shared string index {raw_lexeme!r}",
                code="invalid_shared_string_index")
        if shared_strings is None:
            raise WorksheetError(
                f"{locator}: shared string cell requires sharedStrings part",
                code="missing_shared_strings")
        index = int(raw_lexeme)
        if index >= len(shared_strings):
            raise WorksheetError(
                f"{locator}: shared string index {index} out of range "
                f"({len(shared_strings)} entries)",
                code="shared_string_index_out_of_range")
        source_text = shared_strings[index]

    return SourceCell(
        sheet=sheet_entry.sheet,
        sheet_ordinal=sheet_entry.sheet_ordinal,
        sheet_id=sheet_entry.sheet_id,
        relationship_id=sheet_entry.relationship_id,
        source_part=sheet_entry.source_part,
        row=row,
        column=column,
        a1=ref,
        cell_ordinal=cell_ordinal,
        source_type=source_type,
        raw_lexeme=raw_lexeme,
        raw_lexeme_present=raw_lexeme_present,
        formula=formula,
        formula_present=formula_present,
        cached_lexeme=cached_lexeme,
        cached_lexeme_present=cached_lexeme_present,
        source_text=source_text,
    )


def _detach(parent: ET.Element | None, element: ET.Element) -> None:
    if parent is None:
        return
    if len(parent) and parent[-1] is element:
        del parent[-1]
    else:
        parent.remove(element)


def _iter_worksheet_cells(
        stream, *, sheet_entry: components.ComponentEntry,
        shared_strings: tuple[str, ...] | None,
        max_rows: int, max_cells: int) -> Iterator[SourceCell]:
    label = sheet_entry.sheet
    stack: list[ET.Element] = []
    sheet_data_seen = False
    rows_seen = 0
    cells_seen = 0
    cell_ordinal = 0
    for event, element in ET.iterparse(stream, events=("start", "end")):
        if event == "start":
            if not stack and element.tag != Q_WORKSHEET:
                raise WorksheetError(
                    f"{label}: worksheet root is not worksheet XML",
                    code="invalid_worksheet_root")
            if element.tag == Q_SHEETDATA:
                if len(stack) != 1 or stack[-1].tag != Q_WORKSHEET:
                    raise WorksheetError(
                        f"{label}: sheetData is not a direct child of worksheet",
                        code="invalid_worksheet_structure")
                if sheet_data_seen:
                    raise WorksheetError(
                        f"{label}: repeated sheetData elements",
                        code="ambiguous_sheet_data")
                sheet_data_seen = True
            stack.append(element)
            continue

        stack.pop()
        parent = stack[-1] if stack else None
        if element.tag == Q_ROW:
            if parent is None or parent.tag != Q_SHEETDATA:
                raise WorksheetError(
                    f"{label}: row is not a direct child of sheetData",
                    code="invalid_worksheet_structure")
            rows_seen += 1
            if rows_seen > max_rows:
                raise WorksheetError(
                    f"{label}: row limit exceeded: {rows_seen} > "
                    f"max_rows={max_rows}", code="limit_exceeded")
            row_ref_raw = element.get("r")
            if row_ref_raw is None:
                expected_row: int | None = None
            else:
                if _POSITIVE_INT.fullmatch(row_ref_raw) is None:
                    raise WorksheetError(
                        f"{label}: invalid row reference {row_ref_raw!r}",
                        code="invalid_row_reference")
                expected_row = int(row_ref_raw)
            for child in list(element):
                if child.tag != Q_CELL:
                    raise WorksheetError(
                        f"{label}: unsupported row child "
                        f"{components._local(child.tag)!r}",
                        code="unsupported_row_child")
                cells_seen += 1
                if cells_seen > max_cells:
                    raise WorksheetError(
                        f"{label}: cell limit exceeded: {cells_seen} > "
                        f"max_cells={max_cells}", code="limit_exceeded")
                cell_ordinal += 1
                yield _parse_cell(
                    child, expected_row=expected_row,
                    cell_ordinal=cell_ordinal, sheet_entry=sheet_entry,
                    shared_strings=shared_strings)
            element.clear()
            _detach(parent, element)
        elif element.tag == Q_SHEETDATA:
            element.clear()
            _detach(parent, element)
    if not sheet_data_seen:
        raise WorksheetError(
            f"{label}: worksheet part lacks sheetData",
            code="missing_sheet_data")


def _iter_direct_xlsx_cells(
        source: Path, sheet_entry: components.ComponentEntry, *,
        max_rows: int, max_cells: int, max_part_bytes: int,
        max_shared_strings: int) -> Iterator[SourceCell]:
    try:
        archive = zipfile.ZipFile(source)
    except zipfile.BadZipFile as error:
        raise WorksheetError(
            f"{source.name}: not a readable ZIP package: {error}",
            code="malformed_archive") from error
    with archive:
        try:
            names = components._package_names(archive)
        except components._UnreadableWorkbook as error:
            raise WorksheetError(str(error), code="ambiguous_package") from error
        for required in ("xl/workbook.xml", "xl/_rels/workbook.xml.rels"):
            if required not in names:
                raise WorksheetError(
                    f"XLSX package lacks {required}",
                    code="missing_package_part")
        if sheet_entry.source_part not in names:
            raise WorksheetError(
                f"selected worksheet part missing: {sheet_entry.source_part!r}",
                code="missing_package_part")
        shared_part = _shared_strings_part(
            archive, names, max_part_bytes=max_part_bytes)
        shared_strings: tuple[str, ...] | None = None
        if shared_part is not None:
            shared_strings = _read_shared_strings(
                archive, shared_part, max_part_bytes=max_part_bytes,
                max_shared_strings=max_shared_strings)

        part = sheet_entry.source_part
        try:
            info = archive.getinfo(part)
        except KeyError as error:
            raise WorksheetError(
                f"worksheet part {part!r} is missing",
                code="missing_package_part") from error
        if info.file_size > max_part_bytes:
            raise WorksheetError(
                f"{part}: declared size {info.file_size} exceeds read cap of "
                f"{max_part_bytes} bytes", code="limit_exceeded")
        try:
            with archive.open(info) as raw:
                stream = components._BoundedZipStream(
                    raw, max_bytes=info.file_size, label=part)
                yield from _iter_worksheet_cells(
                    stream, sheet_entry=sheet_entry,
                    shared_strings=shared_strings,
                    max_rows=max_rows, max_cells=max_cells)
        except WorksheetError:
            raise
        except components._UnreadableWorkbook as error:
            code = "limit_exceeded" if "exceeds" in str(error) else "unreadable_part"
            raise WorksheetError(str(error), code=code) from error
        except ET.ParseError as error:
            raise WorksheetError(
                f"{part}: invalid XML ({error})", code="invalid_xml") from error
        except (zipfile.BadZipFile, RuntimeError, OSError, EOFError,
                NotImplementedError, zlib.error) as error:
            raise WorksheetError(
                f"{part}: cannot read part: {error}",
                code="unreadable_part") from error


def iter_xlsx_cells(
        path: str | Path, *, sheet: str, member: None = None,
        max_rows: int = DEFAULT_MAX_ROWS,
        max_cells: int = DEFAULT_MAX_CELLS,
        max_part_bytes: int = DEFAULT_MAX_PART_BYTES,
        max_shared_strings: int = DEFAULT_MAX_SHARED_STRINGS
) -> Iterator[SourceCell]:
    """Iterate immutable source cells of one named direct-XLSX worksheet.

    ``sheet`` selects an exact raw worksheet name.  ``member`` is accepted only
    as ``None`` for direct XLSX files; archive/member inventory remains in
    ``edh.components.inventory``.  Invalid/missing/ambiguous sheets, oversized
    XML parts, XML errors and row/cell limit violations raise ``WorksheetError``.
    """
    if member is not None:
        raise WorksheetError(
            "direct XLSX only; use components.inventory for archive members",
            code="unsupported_member")
    max_rows = _check_limit("max_rows", max_rows)
    max_cells = _check_limit("max_cells", max_cells)
    max_part_bytes = _check_limit("max_part_bytes", max_part_bytes)
    max_shared_strings = _check_limit("max_shared_strings", max_shared_strings)
    source = Path(path)
    if not source.is_file():
        raise FileNotFoundError(str(source))
    if source.suffix.lower() != ".xlsx":
        raise WorksheetError(
            f"{source.name}: direct .xlsx path required",
            code="unsupported_source")
    sheet_entry = _select_sheet(source, sheet)
    yield from _iter_direct_xlsx_cells(
        source, sheet_entry, max_rows=max_rows, max_cells=max_cells,
        max_part_bytes=max_part_bytes, max_shared_strings=max_shared_strings)
