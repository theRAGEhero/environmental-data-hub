import dataclasses
import io
import zipfile
from xml.sax.saxutils import escape

import pytest

from edh.worksheet import SourceCell, WorksheetError, iter_xlsx_cells

XLSX_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
XLSX_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
REL_WORKSHEET = (
    "http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet"
)
REL_SHARED = (
    "http://schemas.openxmlformats.org/officeDocument/2006/relationships/sharedStrings"
)


def row(number, *cells):
    return f'<row r="{number}">{"".join(cells)}</row>'


def worksheet(*rows):
    return (
        f'<worksheet xmlns="{XLSX_MAIN}"><sheetData>'
        f'{"".join(rows)}</sheetData></worksheet>'
    )


def xlsx_bytes(sheets, *, shared_strings=None):
    """Build a synthetic direct XLSX package without third-party dependencies."""
    declarations = []
    relationships = []
    parts = {}
    for index, spec in enumerate(sheets, start=1):
        name = spec["name"]
        state = spec.get("state")
        state_attr = f' state="{escape(state)}"' if state is not None else ""
        target = f"worksheets/sheet{index}.xml"
        declarations.append(
            f'<sheet name="{escape(name)}" sheetId="{index}"{state_attr} '
            f'r:id="rId{index}"/>'
        )
        relationships.append(
            f'<Relationship Id="rId{index}" Type="{REL_WORKSHEET}" '
            f'Target="{target}"/>'
        )
        parts[f"xl/{target}"] = spec.get("xml", worksheet())
    if shared_strings is not None:
        parts["xl/sharedStrings.xml"] = shared_strings
        relationships.append(
            f'<Relationship Id="rId{len(sheets) + 1}" Type="{REL_SHARED}" '
            'Target="sharedStrings.xml"/>'
        )
    workbook = (
        f'<workbook xmlns="{XLSX_MAIN}" xmlns:r="{XLSX_REL}"><sheets>'
        f'{"".join(declarations)}</sheets></workbook>'
    )
    rels = f'<Relationships xmlns="{PKG_REL}">{"".join(relationships)}</Relationships>'
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("xl/workbook.xml", workbook)
        archive.writestr("xl/_rels/workbook.xml.rels", rels)
        for name, payload in parts.items():
            archive.writestr(name, payload)
    return buffer.getvalue()


def test_selected_sheet_returns_immutable_cells_and_keeps_blank(tmp_path):
    data = xlsx_bytes([
        {
            "name": "Altro",
            "xml": worksheet(row(1, '<c r="A1"><v>999</v></c>')),
        },
        {
            "name": "Comuni_2006_2025",
            "state": "visible",
            "xml": worksheet(
                row(1, '<c r="A1"><v>123</v></c>', '<c r="B1" s="1"/>'),
                row(2, '<c r="A2" t="str"><v>testo</v></c>'),
                '<row r="3"/>',
            ),
        },
    ])
    source = tmp_path / "input.xlsx"
    source.write_bytes(data)
    before = {path.relative_to(tmp_path) for path in tmp_path.rglob("*")}

    cells = list(iter_xlsx_cells(source, sheet="Comuni_2006_2025"))

    assert [cell.raw_lexeme for cell in cells] == ["123", None, "testo"]
    assert all(isinstance(cell, SourceCell) for cell in cells)
    first = cells[0]
    assert (first.sheet, first.sheet_ordinal, first.sheet_id,
            first.relationship_id, first.source_part) == (
        "Comuni_2006_2025", 2, "2", "rId2", "xl/worksheets/sheet2.xml")
    assert (first.row, first.column, first.a1, first.cell_ordinal) == (
        1, 1, "A1", 1)
    assert (first.source_type, first.raw_lexeme, first.raw_lexeme_present,
            first.formula, first.formula_present, first.cached_lexeme,
            first.cached_lexeme_present, first.source_text) == (
        None, "123", True, None, False, None, False, None)
    blank = cells[1]
    assert (blank.row, blank.column, blank.a1) == (1, 2, "B1")
    assert (blank.raw_lexeme, blank.raw_lexeme_present, blank.formula_present,
            blank.cached_lexeme_present, blank.source_text) == (
        None, False, False, False, None)
    assert cells[2].raw_lexeme == "testo"
    with pytest.raises(dataclasses.FrozenInstanceError):
        first.raw_lexeme = "changed"
    after = {path.relative_to(tmp_path) for path in tmp_path.rglob("*")}
    assert before == after


def test_leading_zero_and_raw_tokens_are_preserved(tmp_path):
    data = xlsx_bytes([{
        "name": "Dati",
        "xml": worksheet(row(
            1,
            '<c r="A1"><v>00123</v></c>',
            '<c r="B1" t="n"><v>0</v></c>',
            '<c r="C1" t="inlineStr"><is><t>00123</t></is></c>',
            '<c r="D1" t="str"><v>00123</v></c>',
            '<c r="E1" t="d"><v>2024-01-02</v></c>',
        )),
    }])
    path = tmp_path / "leading.xlsx"
    path.write_bytes(data)
    cells = list(iter_xlsx_cells(path, sheet="Dati"))
    assert [cell.raw_lexeme for cell in cells] == [
        "00123", "0", None, "00123", "2024-01-02"]
    assert [cell.source_type for cell in cells] == [
        None, "n", "inlineStr", "str", "d"]
    assert [cell.source_text for cell in cells] == [
        None, None, "00123", None, None]
    assert [cell.column for cell in cells] == [1, 2, 3, 4, 5]


def test_shared_inline_strings_blank_and_trailing_absent(tmp_path):
    shared = (
        f'<sst xmlns="{XLSX_MAIN}">'
        '<si><t>zero &amp; text</t></si>'
        '<si><r><t>ric</t></r><r><t>co</t></r><rPh><t>ignored</t></rPh></si>'
        '<si/>'
        '</sst>'
    )
    data = xlsx_bytes([{
        "name": "Testi",
        "xml": worksheet(row(
            1,
            '<c r="A1" t="s"><v>0</v></c>',
            '<c r="B1" t="s"><v>1</v></c>',
            '<c r="C1" t="s"><v>2</v></c>',
            '<c r="D1" t="inlineStr"><is><t>inline</t></is></c>',
            '<c r="E1" t="inlineStr"><is><r><t>a</t></r>'
            '<r><t>b</t></r></is></c>',
            '<c r="F1" t="inlineStr"><is/></c>',
            '<c r="G1" t="inlineStr"/>',
            '<c r="I1" s="1"/>',
        )),
    }], shared_strings=shared)
    path = tmp_path / "strings.xlsx"
    path.write_bytes(data)
    cells = list(iter_xlsx_cells(path, sheet="Testi"))
    assert [cell.a1 for cell in cells] == [
        "A1", "B1", "C1", "D1", "E1", "F1", "G1", "I1"]
    assert [cell.source_text for cell in cells] == [
        "zero & text", "ricco", "", "inline", "ab", "", None, None]
    assert cells[0].raw_lexeme == "0" and cells[0].raw_lexeme_present
    assert cells[3].raw_lexeme_present is False
    assert cells[5].source_text == ""
    assert cells[6].source_text is None
    assert cells[7].raw_lexeme_present is False


def test_formula_cache_zero_and_missing_cache_are_distinct(tmp_path):
    data = xlsx_bytes([{
        "name": "Formule",
        "xml": worksheet(row(
            1,
            '<c r="A1"><f>1+1</f><v>0</v></c>',
            '<c r="B1"><f>A1+1</f></c>',
            '<c r="C1"><f/></c>',
            '<c r="D1" t="str"><f>"x"</f><v>cached text</v></c>',
            '<c r="E1"><f>NOW()</f><v/></c>',
        )),
    }])
    path = tmp_path / "formulas.xlsx"
    path.write_bytes(data)
    cells = list(iter_xlsx_cells(path, sheet="Formule"))
    assert [(cell.formula_present, cell.formula) for cell in cells] == [
        (True, "1+1"), (True, "A1+1"), (True, ""),
        (True, '"x"'), (True, "NOW()")]
    assert [(cell.cached_lexeme_present, cell.cached_lexeme)
            for cell in cells] == [
        (True, "0"), (False, None), (False, None),
        (True, "cached text"), (True, "")]
    assert cells[0].raw_lexeme == "0" and cells[0].raw_lexeme_present
    assert cells[1].raw_lexeme_present is False
    assert cells[4].raw_lexeme == "" and cells[4].raw_lexeme_present
    assert cells[3].source_text is None


def test_missing_wrong_and_invalid_selected_sheet_fail(tmp_path):
    data = xlsx_bytes([{
        "name": "Dati",
        "xml": worksheet(row(1, '<c r="A1"><v>1</v></c>')),
    }])
    path = tmp_path / "book.xlsx"
    path.write_bytes(data)
    with pytest.raises(WorksheetError) as missing:
        list(iter_xlsx_cells(path, sheet="Assente"))
    assert missing.value.code == "missing_sheet"
    with pytest.raises(WorksheetError) as wrong_case:
        list(iter_xlsx_cells(path, sheet="dati"))
    assert wrong_case.value.code == "missing_sheet"

    bad_xml = xlsx_bytes([{"name": "Rotto", "xml": "<worksheet"}])
    bad_path = tmp_path / "bad.xlsx"
    bad_path.write_bytes(bad_xml)
    with pytest.raises(WorksheetError) as invalid:
        list(iter_xlsx_cells(bad_path, sheet="Rotto"))
    assert invalid.value.code == "invalid_xml"

    no_data = xlsx_bytes([{
        "name": "Vuoto",
        "xml": f'<worksheet xmlns="{XLSX_MAIN}"/>',
    }])
    no_data_path = tmp_path / "no-data.xlsx"
    no_data_path.write_bytes(no_data)
    with pytest.raises(WorksheetError) as missing_data:
        list(iter_xlsx_cells(no_data_path, sheet="Vuoto"))
    assert missing_data.value.code == "missing_sheet_data"


def test_size_row_and_cell_limits(tmp_path):
    data = xlsx_bytes([{
        "name": "Limiti",
        "xml": worksheet(
            row(1, '<c r="A1"><v>1</v></c>', '<c r="B1"><v>2</v></c>'),
            row(2, '<c r="A2"><v>3</v></c>', '<c r="B2"><v>4</v></c>'),
            row(3, '<c r="A3"><v>5</v></c>'),
        ),
    }])
    path = tmp_path / "limits.xlsx"
    path.write_bytes(data)
    with zipfile.ZipFile(path) as archive:
        size = archive.getinfo("xl/worksheets/sheet1.xml").file_size
    with pytest.raises(WorksheetError) as size_error:
        list(iter_xlsx_cells(
            path, sheet="Limiti", max_part_bytes=size - 1))
    assert size_error.value.code == "limit_exceeded"
    with pytest.raises(WorksheetError) as row_error:
        list(iter_xlsx_cells(path, sheet="Limiti", max_rows=2))
    assert row_error.value.code == "limit_exceeded"
    with pytest.raises(WorksheetError) as cell_error:
        list(iter_xlsx_cells(path, sheet="Limiti", max_cells=4))
    assert cell_error.value.code == "limit_exceeded"
    with pytest.raises(ValueError, match="max_rows"):
        list(iter_xlsx_cells(path, sheet="Limiti", max_rows=-1))
