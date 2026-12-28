import dataclasses
import io
import warnings
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

import pytest

import edh.components as components
from edh.components import CELL_MATERIALIZATION, ComponentEntry, inventory

XLSX_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
XLSX_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG_REL = "http://schemas.openxmlformats.org/package/2006/relationships"


def xlsx_bytes(sheets, *, sheet_parts=None, extra_workbook_xml=""):
    """Build a small synthetic XLSX package without any external dependency."""
    worksheet_parts = sheet_parts or {}
    declarations = []
    relationships = []
    for index, (name, state) in enumerate(sheets, start=1):
        state_attr = f' state="{escape(state)}"' if state is not None else ""
        declarations.append(
            f'<sheet name="{escape(name)}" sheetId="{index}"{state_attr} '
            f'r:id="rId{index}"/>')
        relationships.append(
            f'<Relationship Id="rId{index}" '
            f'Type="http://schemas.openxmlformats.org/officeDocument/2006/'
            f'relationships/worksheet" Target="worksheets/sheet{index}.xml"/>')
    workbook = (
        f'<workbook xmlns="{XLSX_MAIN}" xmlns:r="{XLSX_REL}">'
        f'<sheets>{"".join(declarations)}</sheets>'
        f'{extra_workbook_xml}</workbook>')
    rels = (
        f'<Relationships xmlns="{PKG_REL}">'
        f'{"".join(relationships)}</Relationships>')
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("xl/workbook.xml", workbook)
        archive.writestr("xl/_rels/workbook.xml.rels", rels)
        for index in range(1, len(sheets) + 1):
            archive.writestr(
                f"xl/worksheets/sheet{index}.xml",
                worksheet_parts.get(index,
                    f'<worksheet xmlns="{XLSX_MAIN}"><sheetData/></worksheet>'))
    return buffer.getvalue()


def ods_bytes(tables):
    """Build a small synthetic ODS package. Tables are (name, attrs, children)."""
    fragments = []
    for name, attrs, children in tables:
        fragments.append(
            f'<table:table table:name="{escape(name)}" {attrs}>{children}'
            f'</table:table>')
    content = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<office:document-content '
        'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
        'xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" '
        'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0">'
        '<office:body><office:spreadsheet>'
        f'{"".join(fragments)}'
        '</office:spreadsheet></office:body></office:document-content>')
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("content.xml", content)
    return buffer.getvalue()


def write_zip(path: Path, members):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        with zipfile.ZipFile(path, "w") as archive:
            for name, payload in members:
                archive.writestr(name, payload)


def test_zip_inventory_preserves_order_occurrence_and_unlisted_members(tmp_path):
    path = tmp_path / "bundle.zip"
    write_zip(path, [
        ("notes.txt", "not referenced by any profile"),
        ("data/a.csv", "id\n1\n"),
        ("dup.csv", "first\n"),
        ("dup.csv", "second, longer content\n"),
        ("blob.bin", b"\x00\x01"),
    ])
    entries = inventory(path, max_members=100, max_expanded_bytes=100_000)
    assert all(isinstance(entry, ComponentEntry) for entry in entries)
    assert [entry.member for entry in entries] == [
        "notes.txt", "data/a.csv", "dup.csv", "dup.csv", "blob.bin"]
    assert [entry.occurrence for entry in entries] == [1, 1, 1, 2, 1]
    assert all(entry.sheet is None and entry.sheet_ordinal is None
               for entry in entries)
    assert [entry.role for entry in entries] == ["archive_member"] * 5
    assert [entry.status for entry in entries] == [
        "inventory_only", "inventory_only", "inventory_only", "inventory_only",
        "unsupported"]
    assert [entry.format for entry in entries] == ["txt", "csv", "csv", "csv", "bin"]
    assert entries[0].size_bytes == len("not referenced by any profile")
    assert entries[0].compressed_bytes is not None
    assert entries[0].failure_reason is None
    assert entries[0].formula_cache_status is None
    assert entries[0].cell_materialization == CELL_MATERIALIZATION == "deferred"
    with pytest.raises(dataclasses.FrozenInstanceError):
        entries[0].status = "changed"


def test_direct_xlsx_hidden_index_and_blank_sheets_retain_metadata(tmp_path):
    data = xlsx_bytes([
        ("Index", None),
        ("Dati", "visible"),
        ("Nascosto", "hidden"),
        ("Molto nascosto", "veryHidden"),
        ("Vuoto", None),
    ], extra_workbook_xml=(
        '<extLst><sheet name="Trappola" sheetId="9" r:id="rId1"/></extLst>'))
    path = tmp_path / "book.xlsx"
    path.write_bytes(data)
    entries = inventory(path)
    assert len(entries) == 6
    workbook = entries[0]
    assert (workbook.member, workbook.occurrence, workbook.sheet,
            workbook.sheet_ordinal, workbook.role, workbook.status) == (
        None, 1, None, None, "xlsx_workbook", "inventory_only")
    sheets = entries[1:]
    assert [entry.sheet for entry in sheets] == [
        "Index", "Dati", "Nascosto", "Molto nascosto", "Vuoto"]
    assert [entry.sheet_ordinal for entry in sheets] == [1, 2, 3, 4, 5]
    assert all(entry.member is None and entry.occurrence == 1
               and entry.role == "xlsx_worksheet"
               and entry.status == "inventory_only" for entry in sheets)
    assert [entry.visible for entry in sheets] == [True, True, False, False, True]
    assert [entry.sheet_state for entry in sheets] == [
        None, "visible", "hidden", "veryHidden", None]
    assert [entry.sheet_id for entry in sheets] == ["1", "2", "3", "4", "5"]
    assert [entry.source_part for entry in sheets] == [
        f"xl/worksheets/sheet{index}.xml" for index in range(1, 6)]
    assert [entry.is_index for entry in sheets] == [True, False, False, False, False]
    assert "Trappola" not in [entry.sheet for entry in sheets]
    assert all(entry.source_sheet is None for entry in sheets)
    assert all(entry.formula_cache_status is None for entry in entries)
    assert all(entry.cell_materialization == "deferred" for entry in entries)


def test_nested_workbook_members_emit_member_and_sheets_in_order(tmp_path):
    first = xlsx_bytes([("Primo", None)])
    second = xlsx_bytes([("Secondo", "hidden")])
    path = tmp_path / "mixed.zip"
    write_zip(path, [
        ("book.xlsx", first),
        ("table.csv", "a\n1\n"),
        ("book.xlsx", second),
    ])
    entries = inventory(path)
    assert [(entry.member, entry.occurrence, entry.sheet, entry.sheet_ordinal,
             entry.role, entry.status) for entry in entries] == [
        ("book.xlsx", 1, None, None, "xlsx_workbook", "inventory_only"),
        ("book.xlsx", 1, "Primo", 1, "xlsx_worksheet", "inventory_only"),
        ("table.csv", 1, None, None, "archive_member", "inventory_only"),
        ("book.xlsx", 2, None, None, "xlsx_workbook", "inventory_only"),
        ("book.xlsx", 2, "Secondo", 1, "xlsx_worksheet", "inventory_only"),
    ]
    assert entries[0].size_bytes == len(first)
    assert entries[4].visible is False
    assert entries[4].sheet_state == "hidden"
    assert entries[4].occurrence == 2


def test_ods_secondary_tables_and_source_sheet_metadata(tmp_path):
    data = ods_bytes([
        ("Indice", "",
         '<table:table-row><table:table-cell>'
         '<table:table table:name="Annidata"/>'
         '</table:table-cell></table:table-row>'),
        ("Prima", "",
         '<table:table-source table:table-name="Origine"/>'),
        ("Seconda", 'table:display="false"', ""),
        ("Vuota", "", ""),
    ])
    path = tmp_path / "tables.ods"
    path.write_bytes(data)
    entries = inventory(path)
    assert len(entries) == 5
    assert (entries[0].member, entries[0].role, entries[0].status) == (
        None, "ods_workbook", "inventory_only")
    tables = entries[1:]
    assert [entry.sheet for entry in tables] == [
        "Indice", "Prima", "Seconda", "Vuota"]
    assert "Annidata" not in [entry.sheet for entry in tables]
    assert [entry.sheet_ordinal for entry in tables] == [1, 2, 3, 4]
    assert all(entry.role == "ods_table" and entry.status == "inventory_only"
               and entry.source_part == "content.xml" for entry in tables)
    assert [entry.is_index for entry in tables] == [True, False, False, False]
    assert [entry.source_sheet for entry in tables] == [
        None, "Origine", None, None]
    assert tables[2].sheet_state == "false"
    assert tables[2].visible is False

    nested_path = tmp_path / "with_ods.zip"
    write_zip(nested_path, [("nested/tables.ods", data)])
    nested = inventory(nested_path)
    assert [(entry.member, entry.occurrence, entry.sheet, entry.sheet_ordinal,
             entry.role) for entry in nested] == [
        ("nested/tables.ods", 1, None, None, "ods_workbook"),
        ("nested/tables.ods", 1, "Indice", 1, "ods_table"),
        ("nested/tables.ods", 1, "Prima", 2, "ods_table"),
        ("nested/tables.ods", 1, "Seconda", 3, "ods_table"),
        ("nested/tables.ods", 1, "Vuota", 4, "ods_table"),
    ]


def _zip_summary(data):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        infos = [info for info in archive.infolist() if not info.is_dir()]
        return len(infos), sum(info.file_size for info in infos)


def test_budgets_bound_nested_member_count_and_expanded_bytes(tmp_path):
    xlsx = xlsx_bytes([("Uno", None), ("Due", None)])
    nested_members, nested_expanded = _zip_summary(xlsx)
    path = tmp_path / "nested.zip"
    write_zip(path, [("book.xlsx", xlsx)])
    outer_members, outer_expanded = _zip_summary(path.read_bytes())
    total_members = outer_members + nested_members
    total_expanded = outer_expanded + nested_expanded

    exact_member_limit = max(total_members, 3)
    entries = inventory(path, max_members=exact_member_limit,
                        max_expanded_bytes=total_expanded)
    assert len(entries) == 3

    with pytest.raises(ValueError, match="max_members") as member_error:
        inventory(path, max_members=total_members - 1,
                  max_expanded_bytes=total_expanded)
    assert "nested.zip:book.xlsx occurrence 1" in str(member_error.value)
    with pytest.raises(ValueError, match="max_expanded_bytes"):
        inventory(path, max_members=exact_member_limit,
                  max_expanded_bytes=total_expanded - 1)

    direct_path = tmp_path / "book.xlsx"
    direct_path.write_bytes(xlsx)
    direct_members, direct_expanded = _zip_summary(xlsx)
    assert len(inventory(direct_path, max_members=max(direct_members, 3),
                         max_expanded_bytes=direct_expanded)) == 3
    with pytest.raises(ValueError, match="max_expanded_bytes"):
        inventory(direct_path, max_members=max(direct_members, 3),
                  max_expanded_bytes=direct_expanded - 1)
    with pytest.raises(ValueError, match="max_members"):
        inventory(direct_path, max_members=direct_members - 1,
                  max_expanded_bytes=direct_expanded)


def test_malformed_nested_workbook_is_unreadable_without_fake_sheets(tmp_path):
    path = tmp_path / "mixed.zip"
    write_zip(path, [
        ("broken.xlsx", b"not a zip package"),
        ("ok.csv", "id\n1\n"),
    ])
    entries = inventory(path)
    assert len(entries) == 2
    assert (entries[0].member, entries[0].occurrence, entries[0].sheet,
            entries[0].role, entries[0].status) == (
        "broken.xlsx", 1, None, "xlsx_workbook", "unreadable")
    assert "not a readable ZIP package" in entries[0].failure_reason
    assert entries[1].member == "ok.csv"
    assert entries[1].status == "inventory_only"

    # A workbook whose declared sheet relationship targets a missing part is
    # ambiguous and must not invent a sheet from the declaration alone.
    broken_xlsx = io.BytesIO()
    with zipfile.ZipFile(broken_xlsx, "w") as archive:
        archive.writestr(
            "xl/workbook.xml",
            f'<workbook xmlns="{XLSX_MAIN}" xmlns:r="{XLSX_REL}"><sheets>'
            '<sheet name="Fake" sheetId="1" r:id="rId1"/></sheets></workbook>')
        archive.writestr(
            "xl/_rels/workbook.xml.rels",
            f'<Relationships xmlns="{PKG_REL}"><Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/'
            'relationships/worksheet" Target="worksheets/missing.xml"/>'
            '</Relationships>')
    missing_path = tmp_path / "missing-target.zip"
    write_zip(missing_path, [("missing.xlsx", broken_xlsx.getvalue())])
    [missing] = inventory(missing_path)
    assert missing.member == "missing.xlsx"
    assert missing.role == "xlsx_workbook"
    assert missing.status == "unreadable"
    assert "relationship target missing" in missing.failure_reason
    assert missing.sheet is None


def test_malformed_direct_workbook_and_outer_zip_are_explicit(tmp_path):
    bad_xlsx = tmp_path / "bad.xlsx"
    bad_xlsx.write_bytes(b"not a zip package")
    [direct] = inventory(bad_xlsx)
    assert (direct.member, direct.role, direct.status, direct.sheet) == (
        None, "xlsx_workbook", "unreadable", None)
    assert "not a readable ZIP package" in direct.failure_reason

    bad_ods = tmp_path / "bad.ods"
    bad_ods.write_bytes(b"not a zip package")
    [ods_entry] = inventory(bad_ods)
    assert ods_entry.role == "ods_workbook"
    assert ods_entry.status == "unreadable"

    bad_zip = tmp_path / "bad.zip"
    bad_zip.write_bytes(b"not a zip package")
    with pytest.raises(ValueError, match="malformed ZIP archive"):
        inventory(bad_zip)


def test_inventory_does_not_write_extract_or_read_cells(tmp_path):
    formula_sheet = (
        f'<worksheet xmlns="{XLSX_MAIN}"><sheetData>'
        '<row r="1"><c r="A1"><f>1+1</f><v>0</v></c>'
        '<c r="B1" t="inlineStr"><is><t>blank-next</t></is></c></row>'
        '</sheetData></worksheet>')
    xlsx = xlsx_bytes([("Dati", None), ("Vuoto", None)],
                      sheet_parts={1: formula_sheet})
    source = tmp_path / "input.zip"
    write_zip(source, [("nested/book.xlsx", xlsx), ("data.csv", "a\n")])
    before = {path.relative_to(tmp_path) for path in tmp_path.rglob("*")}
    entries = inventory(source)
    after = {path.relative_to(tmp_path) for path in tmp_path.rglob("*")}
    assert before == after
    assert not (tmp_path / "nested").exists()
    assert [entry.member for entry in entries] == [
        "nested/book.xlsx", "nested/book.xlsx", "nested/book.xlsx",
        "data.csv"]
    assert [entry.sheet for entry in entries] == [None, "Dati", "Vuoto", None]
    assert all(entry.formula_cache_status is None for entry in entries)
    assert all(entry.cell_materialization == "deferred" for entry in entries)


def test_direct_non_workbook_file_and_invalid_limits(tmp_path):
    csv_path = tmp_path / "data.csv"
    csv_path.write_text("a\n1\n", encoding="utf-8")
    [csv_entry] = inventory(csv_path)
    assert (csv_entry.member, csv_entry.occurrence, csv_entry.role,
            csv_entry.status, csv_entry.format) == (
        None, 1, "direct_file", "inventory_only", "csv")
    assert csv_entry.size_bytes == csv_path.stat().st_size

    unknown = tmp_path / "blob.bin"
    unknown.write_bytes(b"bytes")
    [unknown_entry] = inventory(unknown)
    assert unknown_entry.status == "unsupported"
    assert unknown_entry.format == "bin"

    with pytest.raises(ValueError, match="max_members"):
        inventory(csv_path, max_members=-1)
    with pytest.raises(ValueError, match="max_expanded_bytes"):
        inventory(csv_path, max_expanded_bytes=-1)


def test_archive_directory_entries_count_toward_member_limit(tmp_path):
    path = tmp_path / "with_directory.zip"
    write_zip(path, [("folder/", b""), ("folder/data.csv", "a\n1\n")])
    [entry] = inventory(path, max_members=2, max_expanded_bytes=1000)
    assert entry.member == "folder/data.csv"
    with pytest.raises(ValueError, match="max_members"):
        inventory(path, max_members=1, max_expanded_bytes=1000)


def test_metadata_and_nested_workbook_read_caps_are_explicit(
        tmp_path, monkeypatch):
    xlsx = xlsx_bytes([("Dati", None)])
    nested_path = tmp_path / "nested.zip"
    write_zip(nested_path, [("book.xlsx", xlsx)])
    monkeypatch.setattr(components, "MAX_NESTED_WORKBOOK_BYTES", len(xlsx) - 1)
    [entry] = inventory(nested_path)
    assert (entry.member, entry.role, entry.status) == (
        "book.xlsx", "xlsx_workbook", "unreadable")
    assert "read cap" in entry.failure_reason

    direct_path = tmp_path / "book.xlsx"
    direct_path.write_bytes(xlsx)
    monkeypatch.setattr(components, "MAX_NESTED_WORKBOOK_BYTES", len(xlsx))
    monkeypatch.setattr(components, "MAX_XML_METADATA_BYTES", 10)
    [direct] = inventory(direct_path)
    assert (direct.member, direct.role, direct.status) == (
        None, "xlsx_workbook", "unreadable")
    assert "read cap" in direct.failure_reason


def test_ods_streams_large_content_xml_under_archive_budget(
        tmp_path, monkeypatch):
    rows = "".join(
        '<table:table-row><table:table-cell><text:p>'
        + ("x" * 200)
        + '</text:p></table:table-cell></table:table-row>'
        for _ in range(200))
    data = ods_bytes([("Sheet1", "", rows)])
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        total_expanded = sum(info.file_size for info in archive.infolist()
                             if not info.is_dir())
    assert total_expanded > 32
    monkeypatch.setattr(components, "MAX_XML_METADATA_BYTES", 32)
    path = tmp_path / "large.ods"
    path.write_bytes(data)

    entries = inventory(path, max_expanded_bytes=total_expanded)
    assert [(entry.role, entry.sheet, entry.sheet_ordinal)
            for entry in entries] == [
        ("ods_workbook", None, None),
        ("ods_table", "Sheet1", 1),
    ]

    nested_path = tmp_path / "large-nested.zip"
    write_zip(nested_path, [("large.ods", data)])
    nested = inventory(nested_path)
    assert [(entry.role, entry.sheet) for entry in nested] == [
        ("ods_workbook", None), ("ods_table", "Sheet1")]

    with pytest.raises(ValueError, match="max_expanded_bytes"):
        inventory(path, max_expanded_bytes=total_expanded - 1)

    malformed = tmp_path / "malformed.ods"
    with zipfile.ZipFile(malformed, "w") as archive:
        archive.writestr("content.xml", "<office:document-content")
    [bad] = inventory(malformed)
    assert bad.role == "ods_workbook"
    assert bad.status == "unreadable"
    assert "invalid XML" in bad.failure_reason
