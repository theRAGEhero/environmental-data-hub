import hashlib
import io
import json
import struct
import zipfile

import pytest

import edh.municipality_build as municipality_build
from edh.municipal_waste import WHITELISTED_COLUMNS
from edh.municipality_build import (
    ARTIFACT_BOUNDARIES,
    ARTIFACT_COUNTS,
    ARTIFACT_LAND,
    ARTIFACT_WASTE,
    BOUNDARY_FILE,
    BOUNDARY_LAYER,
    BOUNDARY_VINTAGE,
    EXPECTED_EVIDENCE_COMMITS,
    ISTAT_SNAPSHOT_ID,
    ISPRA_LAND_SNAPSHOT_ID,
    ISPRA_WASTE_SNAPSHOT_ID,
    LAND_FILE,
    LAND_REQUIRED_HEADERS,
    LAND_SHEET,
    WASTE_FILE,
    build_municipality,
    main,
)

XLSX_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
XLSX_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
REL_WORKSHEET = (
    "http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet"
)

FIELDS = (("PRO_COM_T", "C", 6), ("COMUNE", "C", 30))


def _shp_header(length_bytes, shape_type=5, bounds=(0.0, 0.0, 30.0, 30.0)):
    header = bytearray(100)
    struct.pack_into(">i", header, 0, 9994)
    struct.pack_into(">i", header, 24, length_bytes // 2)
    struct.pack_into("<i", header, 28, 1000)
    struct.pack_into("<i", header, 32, shape_type)
    struct.pack_into("<4d", header, 36, *bounds)
    return bytes(header)


def _polygon_content(points):
    xs = [point[0] for point in points]
    ys = [point[1] for point in points]
    content = struct.pack("<i", 5)
    content += struct.pack("<4d", min(xs), min(ys), max(xs), max(ys))
    content += struct.pack("<i", 1)
    content += struct.pack("<i", len(points))
    content += struct.pack("<i", 0)
    content += b"".join(struct.pack("<2d", x, y) for x, y in points)
    return content


def _square(x=0.0, y=0.0, size=4.0):
    return _polygon_content([
        (x, y), (x + size, y), (x + size, y + size), (x, y + size), (x, y),
    ])


def _bowtie(x=0.0, y=0.0, size=4.0):
    return _polygon_content([
        (x, y), (x + size, y + size), (x + size, y), (x, y + size), (x, y),
    ])


def _build_shp_shx(contents):
    body = bytearray()
    index = bytearray()
    offset = 100
    for number, content in enumerate(contents, start=1):
        body.extend(struct.pack(">ii", number, len(content) // 2))
        body.extend(content)
        index.extend(struct.pack(">ii", offset // 2, len(content) // 2))
        offset += 8 + len(content)
    bounds = (0.0, 0.0, 30.0, 30.0)
    shp = _shp_header(100 + len(body), bounds=bounds) + bytes(body)
    shx = _shp_header(100 + len(index), bounds=bounds) + bytes(index)
    return shp, shx


def _build_dbf(fields, rows):
    header_length = 32 + 32 * len(fields) + 1
    record_length = 1 + sum(length for _, _, length in fields)
    header = bytearray(32)
    header[0] = 0x03
    struct.pack_into("<I", header, 4, len(rows))
    struct.pack_into("<H", header, 8, header_length)
    struct.pack_into("<H", header, 10, record_length)
    output = bytearray(header)
    for name, kind, length in fields:
        descriptor = bytearray(32)
        encoded_name = name.encode("ascii")
        descriptor[0:len(encoded_name)] = encoded_name
        descriptor[11:12] = kind.encode("ascii")
        descriptor[16] = length
        output.extend(descriptor)
    output.append(0x0D)
    for deleted, values in rows:
        output.extend(b"*" if deleted else b" ")
        for (_, kind, length), value in zip(fields, values, strict=True):
            raw = value.encode("utf-8")
            if len(raw) > length:
                raise ValueError("fixture value exceeds DBF field length")
            output.extend(
                raw.ljust(length, b" ") if kind == "C" else raw.rjust(length, b" ")
            )
    output.append(0x1A)
    return bytes(output)


def _boundary_zip_bytes():
    pyproj = pytest.importorskip("pyproj")

    contents = [_square(), _bowtie(10.0, 10.0)]
    rows = [
        (False, ("001001", "Comune Uno")),
        (False, ("001002", "Comune Due")),
    ]
    shp, shx = _build_shp_shx(contents)
    members = [
        (f"{BOUNDARY_LAYER}.dbf", _build_dbf(FIELDS, rows)),
        (f"{BOUNDARY_LAYER}.shx", shx),
        (f"{BOUNDARY_LAYER}.shp", shp),
        (
            f"{BOUNDARY_LAYER}.prj",
            pyproj.CRS.from_epsg(32632).to_wkt().encode("utf-8"),
        ),
    ]
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, payload in members:
            archive.writestr(name, payload)
    return buffer.getvalue()


def _worksheet_xml(*rows):
    return (
        f'<worksheet xmlns="{XLSX_MAIN}"><sheetData>'
        f'{"".join(rows)}</sheetData></worksheet>'
    )


def _row(number, *cells):
    return f'<row r="{number}">{"".join(cells)}</row>'


def _inline(ref, value):
    return f'<c r="{ref}" t="inlineStr"><is><t>{value}</t></is></c>'


def _xlsx_bytes():
    land_rows = [
        _row(
            1,
            _inline("A1", LAND_REQUIRED_HEADERS[0]),
            _inline("B1", LAND_REQUIRED_HEADERS[1]),
            _inline("C1", LAND_REQUIRED_HEADERS[2]),
            _inline("D1", "Suolo consumato 2020-2025 [ettari]"),
        ),
        _row(
            2,
            _inline("A2", "001001"),
            '<c r="B2"><f>0</f><v>0</v></c>',
            '<c r="C2"><v>0</v></c>',
            '<c r="D2"><v>9999</v></c>',
        ),
        _row(
            3,
            _inline("A3", "010002"),
            '<c r="B3"><v>12.5</v></c>',
        ),
        _row(
            4,
            _inline("A4", "001003"),
            '<c r="B4"/>',
            _inline("C4", "1,5"),
        ),
        '<row r="5"/>',
    ]
    sheets = [
        {"name": "Altro", "xml": _worksheet_xml(_row(1, _inline("A1", "ignored")))},
        {"name": LAND_SHEET, "xml": _worksheet_xml(*land_rows)},
    ]
    declarations = []
    relationships = []
    parts = {}
    for index, spec in enumerate(sheets, start=1):
        name = spec["name"]
        target = f"worksheets/sheet{index}.xml"
        declarations.append(
            f'<sheet name="{name}" sheetId="{index}" r:id="rId{index}"/>'
        )
        relationships.append(
            f'<Relationship Id="rId{index}" Type="{REL_WORKSHEET}" '
            f'Target="{target}"/>'
        )
        parts[f"xl/{target}"] = spec["xml"]
    workbook = (
        f'<workbook xmlns="{XLSX_MAIN}" xmlns:r="{XLSX_REL}"><sheets>'
        f'{"".join(declarations)}</sheets></workbook>'
    )
    rels = (
        f'<Relationships xmlns="{PKG_REL}">'
        f'{"".join(relationships)}</Relationships>'
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("xl/workbook.xml", workbook)
        archive.writestr("xl/_rels/workbook.xml.rels", rels)
        for name, payload in parts.items():
            archive.writestr(name, payload)
    return buffer.getvalue()


def _waste_csv_bytes():
    header = ";".join(WHITELISTED_COLUMNS)
    rows = [
        "ISPRA Catasto Rifiuti 2024",
        header,
        "01001001;Comune;01;001;Aosta;0;0,00;0",
        "02002002;Vedi aggregazione: Comune di Torino;02;002;Torino;200;20,00;15,00",
        "03003003;Aggregazione: ATO;03;003;Milano;300;30,00;25,00",
        "04004004;Comune;04;004;Bergamo;;-;",
        ";;;;;;;",
        "Note: nota di chiusura",
    ]
    return ("\ufeff" + "\n".join(rows) + "\n").encode("utf-8")


def _make_inputs(tmp_path):
    inputs = tmp_path / "inputs"
    inputs.mkdir()
    files = {
        BOUNDARY_FILE: _boundary_zip_bytes(),
        LAND_FILE: _xlsx_bytes(),
        WASTE_FILE: _waste_csv_bytes(),
    }
    for name, data in files.items():
        (inputs / name).write_bytes(data)
    manifest = {
        "schema_version": 1,
        **EXPECTED_EVIDENCE_COMMITS,
        "files": [
            {
                "name": name,
                "bytes": len(files[name]),
                "sha256": hashlib.sha256(files[name]).hexdigest(),
            }
            for name in sorted(files)
        ],
    }
    pin = tmp_path / "pin.json"
    pin.write_text(json.dumps(manifest), encoding="utf-8")
    return inputs, pin, files


def _duckdb_connect():
    import duckdb

    return duckdb.connect(config={
        "autoload_known_extensions": "false",
        "autoinstall_known_extensions": "false",
        "threads": "1",
    })


@pytest.fixture
def synthetic_digests(monkeypatch):
    pytest.importorskip("shapefile")
    pytest.importorskip("shapely")

    def apply(files):
        mapping = {
            name: hashlib.sha256(data).hexdigest()
            for name, data in files.items()
        }
        monkeypatch.setattr(
            municipality_build, "EXPECTED_INPUT_SHA256", mapping
        )
        return mapping
    return apply


def _sql_literal(value):
    return "'" + str(value).replace("'", "''") + "'"


def test_build_is_deterministic_and_preserves_source_grains(
    tmp_path, synthetic_digests
):
    inputs, pin, files = _make_inputs(tmp_path)
    synthetic_digests(files)
    root_a = tmp_path / "out-a"
    root_b = tmp_path / "out-b"

    first = build_municipality(inputs, pin, root_a)
    second = build_municipality(inputs, pin, root_b)

    assert first.version_id == second.version_id
    assert first.manifest_bytes == second.manifest_bytes
    expected_artifacts = sorted(
        {ARTIFACT_BOUNDARIES, ARTIFACT_LAND, ARTIFACT_WASTE, ARTIFACT_COUNTS}
    )
    assert [entry["name"] for entry in first.manifest["artifacts"]] == expected_artifacts
    assert sorted(path.name for path in first.version_dir.iterdir()) == sorted(
        expected_artifacts + ["manifest.json"]
    )
    for name in expected_artifacts:
        assert (first.version_dir / name).read_bytes() == (
            second.version_dir / name
        ).read_bytes()
    for root in (root_a, root_b):
        assert not list(root.glob(".municipality-inputs-*"))
        assert not list(root.glob(".staging-*"))

    assert sorted(
        (entry["role"], entry["id"], entry["sha256"])
        for entry in first.manifest["inputs"]
    ) == sorted(
        (role, name, hashlib.sha256(files[name]).hexdigest())
        for role, name in (
            ("boundary", BOUNDARY_FILE),
            ("land", LAND_FILE),
            ("waste", WASTE_FILE),
        )
    )

    counts = json.loads((first.version_dir / ARTIFACT_COUNTS).read_bytes())
    assert counts["pin"] == EXPECTED_EVIDENCE_COMMITS
    assert counts["boundary"]["snapshot_id"] == ISTAT_SNAPSHOT_ID
    assert counts["boundary"]["boundary_vintage"] == BOUNDARY_VINTAGE
    assert counts["boundary"]["geometry_status_counts"] == {
        "invalid_geometry": 1,
        "valid": 1,
    }
    assert counts["land"]["snapshot_id"] == ISPRA_LAND_SNAPSHOT_ID
    assert counts["land"]["required_headers"] == list(LAND_REQUIRED_HEADERS)
    assert counts["land"]["row_count"] == 3
    header_texts = [entry["text"] for entry in counts["land"]["header_labels"]]
    assert "Suolo consumato 2020-2025 [ettari]" in header_texts
    assert counts["waste"]["snapshot_id"] == ISPRA_WASTE_SNAPSHOT_ID
    assert counts["waste"]["header"]["had_bom"] is True
    assert counts["waste"]["scope_counts"] == {
        "direct": 2,
        "referral": 1,
        "aggregate": 1,
        "footer": 1,
        "unknown": 1,
    }
    assert counts["waste"]["record_count"] == 6
    assert counts["waste"]["nonempty_record_count"] == 5
    assert counts["waste"]["blank_record_count"] == 1
    assert counts["waste"]["referral_numeric_withheld_count"] == 1

    with _duckdb_connect() as database:
        boundaries = database.execute(
            "SELECT pro_com_t, name, geometry_status, snapshot_id, "
            "boundary_vintage, geometry IS NULL "
            f"FROM read_parquet({_sql_literal(first.version_dir / ARTIFACT_BOUNDARIES)}) "
            "ORDER BY feature_ordinal"
        ).fetchall()
        assert boundaries == [
            ("001001", "Comune Uno", "valid", ISTAT_SNAPSHOT_ID,
             BOUNDARY_VINTAGE, False),
            ("001002", "Comune Due", "invalid_geometry", ISTAT_SNAPSHOT_ID,
             BOUNDARY_VINTAGE, True),
        ]

        land = database.execute(
            "SELECT pro_com, area_raw_lexeme, area_formula, area_formula_present, "
            "area_cached_lexeme_present, pct_raw_lexeme, pct_source_text, "
            "pct_cell_present, snapshot_id, area_header_label, pct_header_label, "
            "area_locator "
            f"FROM read_parquet({_sql_literal(first.version_dir / ARTIFACT_LAND)}) "
            "ORDER BY source_row"
        ).fetchall()
        assert land == [
            ("001001", "0", "0", True, True, "0", None, True,
             ISPRA_LAND_SNAPSHOT_ID, LAND_REQUIRED_HEADERS[1],
             LAND_REQUIRED_HEADERS[2], "B2"),
            ("010002", "12.5", None, False, False, None, None, False,
             ISPRA_LAND_SNAPSHOT_ID, LAND_REQUIRED_HEADERS[1],
             LAND_REQUIRED_HEADERS[2], "B3"),
            ("001003", None, None, False, False, None, "1,5", True,
             ISPRA_LAND_SNAPSHOT_ID, LAND_REQUIRED_HEADERS[1],
             LAND_REQUIRED_HEADERS[2], "B4"),
        ]
        assert database.execute(
            f"SELECT COUNT(*) FROM read_parquet("
            f"{_sql_literal(first.version_dir / ARTIFACT_LAND)}) "
            "WHERE area_raw_lexeme = '9999'"
        ).fetchone()[0] == 0

        waste = database.execute(
            "SELECT scope, istat_comune_raw, istat_comune_trimmed, "
            "candidate_region_prefix, candidate_municipality_code, "
            "numeric_withheld, popolazione_value, totale_ru_t_value, "
            "totale_ru_t_status, percentuale_rd_value, totale_ru_t_raw, "
            "source_vintage, snapshot_id, scope_target_raw, footer_note_raw, "
            "scope_label_raw "
            f"FROM read_parquet({_sql_literal(first.version_dir / ARTIFACT_WASTE)}) "
            "ORDER BY row_ordinal"
        ).fetchall()
        assert waste[0] == (
            "direct", "01001001", "01001001", "01", "001001", False,
            "0", "0.00", "value", "0", "0,00", "2024",
            ISPRA_WASTE_SNAPSHOT_ID, None, None, "Comune",
        )
        assert waste[1] == (
            "referral", "02002002", "02002002", "02", "002002", True,
            None, None, None, None, None, "2024",
            ISPRA_WASTE_SNAPSHOT_ID, " Comune di Torino", None,
            "Vedi aggregazione: Comune di Torino",
        )
        assert waste[2][0] == "aggregate"
        assert waste[2][5] is False
        assert waste[2][6:10] == ("300", "30.00", "value", "25.00")
        assert waste[2][13] == " ATO"
        assert waste[2][15] == "Aggregazione: ATO"
        assert waste[3][0] == "direct"
        assert waste[3][6] is None
        assert waste[3][8] == "unparseable"
        assert waste[3][9] is None
        assert waste[4][0] == "unknown"
        assert waste[5][0] == "footer"
        assert waste[5][14] == "Note: nota di chiusura"

    assert len({ISTAT_SNAPSHOT_ID, ISPRA_LAND_SNAPSHOT_ID, ISPRA_WASTE_SNAPSHOT_ID}) == 3


def test_rejected_pin_does_not_create_sealed_path(tmp_path, capsys):
    inputs, pin, _ = _make_inputs(tmp_path)
    manifest = json.loads(pin.read_text(encoding="utf-8"))
    manifest["files"][0]["sha256"] = "0" * 64
    bad_pin = tmp_path / "bad-pin.json"
    bad_pin.write_text(json.dumps(manifest), encoding="utf-8")
    root = tmp_path / "rejected"

    assert main([
        "--inputs", str(inputs),
        "--pin", str(bad_pin),
        "--output-root", str(root),
    ]) == 2
    assert "SHA-256" in capsys.readouterr().err
    assert not root.exists()
    assert not (root / "versions").exists()


def test_unrelated_valid_pin_cannot_claim_real_snapshots(tmp_path, capsys):
    inputs, pin, _ = _make_inputs(tmp_path)
    root = tmp_path / "unrelated"

    assert main([
        "--inputs", str(inputs),
        "--pin", str(pin),
        "--output-root", str(root),
    ]) == 2
    assert "documented pinned SHA-256" in capsys.readouterr().err
    assert not root.exists()
    assert not (root / "versions").exists()


def test_pinned_payload_cannot_claim_an_unrelated_evidence_commit(
    tmp_path, synthetic_digests
):
    inputs, pin, files = _make_inputs(tmp_path)
    synthetic_digests(files)
    manifest = json.loads(pin.read_text(encoding="utf-8"))
    manifest["ws2_commit"] = "0" * 40
    pin.write_text(json.dumps(manifest), encoding="utf-8")
    root = tmp_path / "unrelated-commit"

    with pytest.raises(ValueError, match="documented WS1 and WS2 commits"):
        build_municipality(inputs, pin, root)
    assert not root.exists()


def test_cli_builds_version_from_valid_pin(tmp_path, capsys, synthetic_digests):
    inputs, pin, files = _make_inputs(tmp_path)
    synthetic_digests(files)
    root = tmp_path / "cli-out"

    assert main([
        "--inputs", str(inputs),
        "--pin", str(pin),
        "--output-root", str(root),
    ]) == 0
    summary = json.loads(capsys.readouterr().out)
    version_dir = root / "versions" / summary["version_id"]
    assert version_dir.is_dir()
    assert (version_dir / ARTIFACT_COUNTS).is_file()
    assert summary["reused"] is False


def test_guards_archive_and_input_overlap(tmp_path):
    inputs, pin, _ = _make_inputs(tmp_path)
    nested = inputs / "nested-output"
    with pytest.raises(ValueError, match="overlap"):
        build_municipality(inputs, pin, nested)
    assert not nested.exists()

    archive_root = tmp_path / "environmental-data-storage" / "out"
    with pytest.raises(ValueError, match="environmental-data-storage"):
        build_municipality(inputs, pin, archive_root)
    assert not archive_root.exists()
