import base64
import hashlib
import json
import os
import shutil
import struct

import pytest

from edh.municipality_build import LAND_COLUMNS, WASTE_COLUMNS
from edh.municipality_query import (
    BOUNDARY_VINTAGE,
    DATASET_IDS,
    INTERNAL_VISIBILITY,
    MAX_CURSOR_OFFSET,
    PUBLICATION_STATE,
    MunicipalityQuery,
    MunicipalityQueryError,
    SCHEMA_VERSION,
)

SNAP_ISTAT = "snap-istat-test"
SNAP_LAND = "snap-land-test"
SNAP_WASTE = "snap-waste-test"
VINTAGE = "2026-01-01"
RELEASE = "rel-test-001"
COORDINATE_NOTE = (
    "Coordinate native EPSG:32632 (metri), non riproiettate; "
    "anteprima di visualizzazione con arrotondamento a 0,1 m."
)
AREA_HEADER = "Suolo consumato 2025 [ettari]"
PCT_HEADER = "Suolo consumato 2025 [%]"

BOUNDARY_COLUMNS = (
    ("pro_com_t", "VARCHAR"),
    ("name", "VARCHAR"),
    ("feature_ordinal", "INTEGER"),
    ("snapshot_id", "VARCHAR"),
    ("boundary_vintage", "VARCHAR"),
    ("geometry_status", "VARCHAR"),
    ("geometry_reason", "VARCHAR"),
    ("geometry_type", "VARCHAR"),
    ("geometry", "BLOB"),
)

GEO_METADATA = {
    "version": "1.1.0",
    "primary_column": "geometry",
    "columns": {
        "geometry": {
            "encoding": "WKB",
            "geometry_types": ["MultiPolygon", "Polygon"],
            "crs": {},
        }
    },
}


def _sql_literal(value):
    return "'" + str(value).replace("'", "''") + "'"


def _write_parquet(path, table, columns, rows, *, geo_metadata=None):
    import duckdb

    with duckdb.connect(config={
        "autoload_known_extensions": "false",
        "autoinstall_known_extensions": "false",
        "threads": "1",
        "preserve_insertion_order": "true",
        "memory_limit": "512MB",
    }) as database:
        definition = ", ".join(f"{name} {sql_type}" for name, sql_type in columns)
        database.execute(f"CREATE TABLE {table} ({definition})")
        projection = ", ".join(
            f"unnest(?::{sql_type}[])" for _name, sql_type in columns
        )
        for start in range(0, len(rows), 512):
            batch = rows[start:start + 512]
            values = [
                [row.get(name) for row in batch] for name, _sql_type in columns
            ]
            database.execute(f"INSERT INTO {table} SELECT {projection}", values)
        if geo_metadata is not None:
            geo_json = json.dumps(
                geo_metadata,
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
            )
            database.execute(
                f"COPY {table} TO {_sql_literal(str(path))} "
                "(FORMAT PARQUET, KV_METADATA "
                f"{{geo: {_sql_literal(geo_json)}}})"
            )
        else:
            database.execute(
                f"COPY {table} TO {_sql_literal(str(path))} (FORMAT PARQUET)"
            )


def _wkb_header(byte_order, geometry_type):
    order = "<" if byte_order == "little" else ">"
    marker = 1 if byte_order == "little" else 0
    return order, struct.pack("B", marker) + struct.pack(order + "I", geometry_type)


def _wkb_polygon(rings, *, byte_order="little", srid=None):
    first = rings[0][0]
    dimensions = len(first)
    geometry_type = 3 + (1000 if dimensions >= 3 else 0) + (
        2000 if dimensions >= 4 else 0
    )
    if srid is not None:
        geometry_type |= 0x20000000
    order, body = _wkb_header(byte_order, geometry_type)
    if srid is not None:
        body += struct.pack(order + "I", srid)
    body += struct.pack(order + "I", len(rings))
    for ring in rings:
        body += struct.pack(order + "I", len(ring))
        for point in ring:
            body += struct.pack(order + f"{len(point)}d", *point)
    return body


def _wkb_multipolygon(polygons, *, byte_order="little"):
    first = polygons[0][0][0]
    dimensions = len(first)
    geometry_type = 6 + (1000 if dimensions >= 3 else 0) + (
        2000 if dimensions >= 4 else 0
    )
    order, body = _wkb_header(byte_order, geometry_type)
    body += struct.pack(order + "I", len(polygons))
    for polygon in polygons:
        body += _wkb_polygon(polygon, byte_order=byte_order)
    return body


def _wkb_point(x, y):
    _order, body = _wkb_header("little", 1)
    return body + struct.pack("<2d", x, y)


def _boundary_row(code, name, ordinal, status="valid", reason=None,
                  geometry_type=None, geometry=None):
    return {
        "pro_com_t": code,
        "name": name,
        "feature_ordinal": ordinal,
        "snapshot_id": SNAP_ISTAT,
        "boundary_vintage": VINTAGE,
        "geometry_status": status,
        "geometry_reason": reason,
        "geometry_type": geometry_type,
        "geometry": geometry,
    }


def _land_row(**overrides):
    row = {name: None for name, _sql_type in LAND_COLUMNS}
    row.update({
        "snapshot_id": SNAP_LAND,
        "source_sheet": "Comuni_2006_2025",
        "sheet_ordinal": 1,
        "sheet_id": "1",
        "source_part": "xl/worksheets/sheet1.xml",
        "header_row": 1,
        "pro_com_header_locator": "A1",
        "area_header_locator": "B1",
        "pct_header_locator": "C1",
        "area_header_label": AREA_HEADER,
        "pct_header_label": PCT_HEADER,
        "pro_com_cell_present": True,
        "pro_com_raw_lexeme_present": True,
        "area_cell_present": False,
        "area_raw_lexeme_present": False,
        "area_formula_present": False,
        "area_cached_lexeme_present": False,
        "pct_cell_present": False,
        "pct_raw_lexeme_present": False,
        "pct_formula_present": False,
        "pct_cached_lexeme_present": False,
    })
    row.update(overrides)
    return row


def _waste_row(ordinal, *, scope, **overrides):
    row = {name: None for name, _sql_type in WASTE_COLUMNS}
    row.update({
        "snapshot_id": SNAP_WASTE,
        "source_vintage": "2024",
        "row_ordinal": ordinal,
        "data_ordinal": ordinal - 2,
        "field_count": 8,
        "logical_field_count": 8,
        "ragged": False,
        "trailing_empty_separator": False,
        "scope": scope,
        "scope_reason": None,
        "scope_label_raw": None,
        "scope_prefix": None,
        "scope_target_raw": None,
        "footer_note_raw": None,
        "istat_comune_raw": None,
        "istat_comune_trimmed": None,
        "candidate_region_prefix": None,
        "candidate_municipality_code": None,
        "candidate_code_status": "not_applicable_scope",
        "regione_raw": None,
        "provincia_raw": None,
        "comune_label_raw": None,
        "numeric_withheld": False,
        "popolazione_raw": None,
        "popolazione_status": None,
        "popolazione_reason": None,
        "popolazione_value": None,
        "totale_ru_t_raw": None,
        "totale_ru_t_status": None,
        "totale_ru_t_reason": None,
        "totale_ru_t_value": None,
        "percentuale_rd_raw": None,
        "percentuale_rd_status": None,
        "percentuale_rd_reason": None,
        "percentuale_rd_value": None,
    })
    row.update(overrides)
    return row


def _with_numbers(row, popolazione, totale_ru_t, percentuale_rd):
    for prefix, (raw, status, reason, value) in (
        ("popolazione", popolazione),
        ("totale_ru_t", totale_ru_t),
        ("percentuale_rd", percentuale_rd),
    ):
        row[f"{prefix}_raw"] = raw
        row[f"{prefix}_status"] = status
        row[f"{prefix}_reason"] = reason
        row[f"{prefix}_value"] = value
    return row


def _synthetic_rows():
    polygon = _wkb_polygon([
        [
            (0.04, 0.06),
            (10.06, 0.06),
            (10.06, 10.04),
            (0.04, 10.04),
            (0.04, 0.06),
        ],
        [
            (2.24, 2.24),
            (2.24, 4.26),
            (4.26, 4.26),
            (4.26, 2.24),
            (2.24, 2.24),
        ],
    ])
    multipolygon = _wkb_multipolygon(
        [
            [
                [
                    (20.0, 20.0),
                    (24.0, 20.0),
                    (24.0, 24.0),
                    (20.0, 24.0),
                    (20.0, 20.0),
                ],
                [
                    (21.0, 21.0),
                    (21.0, 22.0),
                    (22.0, 22.0),
                    (22.0, 21.0),
                    (21.0, 21.0),
                ],
            ],
            [
                [
                    (25.0, 25.0),
                    (26.0, 25.0),
                    (26.0, 26.0),
                    (25.0, 26.0),
                    (25.0, 25.0),
                ]
            ],
        ],
        byte_order="big",
    )
    polygon_z = _wkb_polygon([
        [
            (30.0, 30.0, 5.0),
            (31.0, 30.0, 5.0),
            (31.0, 31.0, 5.0),
            (30.0, 31.0, 5.0),
            (30.0, 30.0, 5.0),
        ]
    ])
    boundaries = [
        _boundary_row(
            "001001", "Roma", 1, geometry_type="Polygon", geometry=polygon
        ),
        _boundary_row(
            "010002",
            "Città di Esempio",
            2,
            status="invalid_geometry",
            reason="Self-intersection",
        ),
        _boundary_row(
            "001003",
            "Roma Nord",
            3,
            geometry_type="MultiPolygon",
            geometry=multipolygon,
        ),
        _boundary_row(
            "001004",
            "Comune di Roma",
            4,
            status="null_geometry",
            reason="null shape record (shape type 0)",
        ),
        _boundary_row(
            "001005", "Città", 5, geometry_type="Polygon", geometry=polygon_z
        ),
        _boundary_row(
            "001006",
            "Borgo Point",
            6,
            geometry_type="Point",
            geometry=_wkb_point(1.0, 2.0),
        ),
        _boundary_row(
            "001007",
            "Borgo Malformato",
            7,
            geometry_type="Polygon",
            geometry=b"\x01\x03\x00\x00",
        ),
    ]

    land = [
        _land_row(
            pro_com="1001",
            source_row=2,
            area_cell_present=True,
            area_raw_lexeme="0",
            area_raw_lexeme_present=True,
            area_formula_present=True,
            area_cached_lexeme_present=True,
            area_formula="0",
            area_cached_lexeme="0",
            area_source_type="n",
            area_locator="B2",
            pct_cell_present=True,
            pct_source_text="1,5",
            pct_source_type="inlineStr",
            pct_locator="C2",
        ),
        _land_row(
            pro_com="10002",
            source_row=3,
            area_cell_present=True,
            area_locator="B3",
            pct_cell_present=False,
            pct_locator=None,
        ),
        _land_row(
            pro_com="1003",
            source_row=4,
            area_cell_present=False,
            area_locator=None,
            pct_cell_present=False,
            pct_locator=None,
        ),
        _land_row(
            pro_com="999999",
            source_row=5,
            area_cell_present=True,
            area_raw_lexeme="1",
            area_raw_lexeme_present=True,
            area_locator="B5",
            pct_cell_present=True,
            pct_raw_lexeme="2",
            pct_raw_lexeme_present=True,
            pct_locator="C5",
        ),
    ]

    zero = ("0", "value", None, "0")
    zero_area = ("0,00", "value", None, "0.00")
    dash = ("-", "unparseable", "dash_token", None)
    blank = ("", "absent", "blank_cell", None)
    absent = (None, "absent", "cell_absent", None)
    normal_pop = ("100", "value", None, "100")
    normal_tot = ("10,5", "value", None, "10.5")
    normal_pct = ("20", "value", None, "20")

    waste = []
    for ordinal, numbers in (
        (3, (zero, zero_area, zero)),
        (4, (dash, dash, dash)),
        (5, (blank, blank, blank)),
        (6, (absent, absent, absent)),
    ):
        row = _waste_row(
            ordinal,
            scope="direct",
            scope_label_raw="Comune",
            scope_prefix="Comune",
            istat_comune_raw="01001001",
            istat_comune_trimmed="01001001",
            candidate_region_prefix="01",
            candidate_municipality_code="001001",
            candidate_code_status="derived",
            regione_raw="Lazio",
            provincia_raw="RM",
            comune_label_raw="Roma",
        )
        waste.append(_with_numbers(row, *numbers))
    waste.append(_with_numbers(
        _waste_row(
            7,
            scope="direct",
            scope_label_raw="Comune",
            scope_prefix="Comune",
            istat_comune_raw="02010002",
            istat_comune_trimmed="02010002",
            candidate_region_prefix="02",
            candidate_municipality_code="010002",
            candidate_code_status="derived",
            regione_raw="Lombardia",
            provincia_raw="MI",
            comune_label_raw="Città di Esempio",
        ),
        normal_pop,
        normal_tot,
        normal_pct,
    ))
    waste.append(_with_numbers(
        _waste_row(
            8,
            scope="direct",
            scope_label_raw="Comune",
            scope_prefix="Comune",
            istat_comune_raw="99099999",
            istat_comune_trimmed="99099999",
            candidate_region_prefix="99",
            candidate_municipality_code="099999",
            candidate_code_status="derived",
            regione_raw="Regione Inesistente",
            provincia_raw="XX",
            comune_label_raw="Comune Inesistente",
        ),
        normal_pop,
        normal_tot,
        normal_pct,
    ))
    waste.append(_with_numbers(
        _waste_row(
            9,
            scope="direct",
            scope_label_raw="Comune",
            scope_prefix="Comune",
            istat_comune_raw="abc",
            istat_comune_trimmed="abc",
            candidate_code_status="unrecognized_code_format",
            regione_raw="Lazio",
            provincia_raw="RM",
            comune_label_raw="Senza Codice",
        ),
        absent,
        blank,
        dash,
    ))
    waste.append(_with_numbers(
        _waste_row(
            10,
            scope="referral",
            scope_label_raw="Vedi aggregazione: Comune di Roma",
            scope_prefix="Vedi aggregazione",
            scope_target_raw=" Comune di Roma",
            istat_comune_raw="02001001",
            istat_comune_trimmed="02001001",
            candidate_region_prefix="02",
            candidate_municipality_code="001001",
            candidate_code_status="derived",
            regione_raw="Lazio",
            provincia_raw="RM",
            comune_label_raw="Roma",
            numeric_withheld=True,
        ),
        ("999", "value", None, "999"),
        ("888,00", "value", None, "888.00"),
        ("77,7", "value", None, "77.7"),
    ))
    waste.append(_with_numbers(
        _waste_row(
            11,
            scope="referral",
            scope_label_raw="Vedi aggregazione: ATO",
            scope_prefix="Vedi aggregazione",
            scope_target_raw=" ATO",
            istat_comune_raw="88088888",
            istat_comune_trimmed="88088888",
            candidate_region_prefix="88",
            candidate_municipality_code="088888",
            candidate_code_status="derived",
            regione_raw="Regione Inesistente",
            provincia_raw="XX",
            comune_label_raw="Comune Inesistente",
            numeric_withheld=True,
        ),
        ("111", "value", None, "111"),
        ("222,00", "value", None, "222.00"),
        ("33,3", "value", None, "33.3"),
    ))
    waste.append(_with_numbers(
        _waste_row(
            12,
            scope="aggregate",
            scope_label_raw="Aggregazione: ATO",
            scope_prefix="Aggregazione",
            scope_target_raw=" ATO",
            istat_comune_raw="03003003",
            istat_comune_trimmed="03003003",
            regione_raw="Lombardia",
            provincia_raw="MI",
            comune_label_raw="Milano",
        ),
        ("300", "value", None, "300"),
        ("30,00", "value", None, "30.00"),
        ("25,00", "value", None, "25.00"),
    ))
    waste.append(_with_numbers(
        _waste_row(
            13,
            scope="aggregate",
            scope_label_raw="Aggregazione: Bacino",
            scope_prefix="Aggregazione",
            scope_target_raw=" Bacino",
            istat_comune_raw="04004004",
            istat_comune_trimmed="04004004",
            regione_raw="Veneto",
            provincia_raw="VE",
            comune_label_raw="Venezia",
        ),
        ("400", "value", None, "400"),
        ("40,00", "value", None, "40.00"),
        dash,
    ))
    waste.append(_waste_row(
        14,
        scope="footer",
        scope_reason="footer_record_without_code_or_scope",
        footer_note_raw="Note: nota di chiusura",
        istat_comune_raw="Note: nota di chiusura",
        istat_comune_trimmed="Note: nota di chiusura",
        candidate_code_status="not_applicable_scope",
    ))
    waste.append(_waste_row(
        15,
        scope="unknown",
        scope_reason="empty_record",
        candidate_code_status="not_applicable_scope",
    ))
    return boundaries, land, waste


def build_bundle(parent, *, release=RELEASE, boundaries=None, land=None,
                 waste=None):
    version_dir = parent / "releases" / release
    version_dir.mkdir(parents=True, exist_ok=True)
    default_boundaries, default_land, default_waste = _synthetic_rows()
    boundaries = default_boundaries if boundaries is None else boundaries
    land = default_land if land is None else land
    waste = default_waste if waste is None else waste
    _write_parquet(
        version_dir / "boundaries.parquet",
        "boundary_features",
        BOUNDARY_COLUMNS,
        boundaries,
        geo_metadata=GEO_METADATA,
    )
    _write_parquet(
        version_dir / "land.parquet", "land_rows", LAND_COLUMNS, land
    )
    _write_parquet(
        version_dir / "waste.parquet", "waste_rows", WASTE_COLUMNS, waste
    )
    counts = {
        "schema_version": 1,
        "boundary": {
            "snapshot_id": SNAP_ISTAT,
            "boundary_vintage": VINTAGE,
            "crs_epsg": 32632,
            "feature_count": len(boundaries),
        },
        "land": {
            "snapshot_id": SNAP_LAND,
            "source_sheet": "Comuni_2006_2025",
            "row_count": len(land),
        },
        "waste": {
            "snapshot_id": SNAP_WASTE,
            "source_vintage": "2024",
        },
    }
    counts_bytes = json.dumps(
        counts,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    (version_dir / "counts.json").write_bytes(counts_bytes)
    inputs = [
        {
            "role": "boundary",
            "id": "Limiti01012026_g.zip",
            "sha256": hashlib.sha256(b"boundary-input").hexdigest(),
        },
        {
            "role": "land",
            "id": "consumo_suolo_2026_dati_principali-1.xlsx",
            "sha256": hashlib.sha256(b"land-input").hexdigest(),
        },
        {
            "role": "waste",
            "id": "ISPRA_RUComunali_2024.csv",
            "sha256": hashlib.sha256(b"waste-input").hexdigest(),
        },
    ]
    inputs.sort(key=lambda entry: (entry["role"], entry["id"], entry["sha256"]))
    artifact_names = sorted(
        {"boundaries.parquet", "land.parquet", "waste.parquet", "counts.json"}
    )
    artifacts = []
    for name in artifact_names:
        data = (version_dir / name).read_bytes()
        artifacts.append({
            "name": name,
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
        })
    manifest = {
        "manifest_version": 1,
        "schema_version": 1,
        "recipe_version": "municipality-build-v1",
        "recipe_sha256": hashlib.sha256(b"recipe").hexdigest(),
        "runtime_version": "test-runtime",
        "hash_algorithm": "sha256",
        "hash_version": 1,
        "inputs": inputs,
        "artifacts": artifacts,
    }
    (version_dir / "manifest.json").write_bytes(
        json.dumps(
            manifest,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    )
    return version_dir


@pytest.fixture
def bundle(tmp_path):
    return build_bundle(tmp_path)


def _copy_bundle(bundle, tmp_path, name):
    destination = tmp_path / name
    shutil.copytree(bundle, destination)
    return destination


def _forge_cursor(*, release, kind, q, limit, offset):
    payload = {
        "v": 1,
        "release": release,
        "kind": kind,
        "q": q,
        "limit": limit,
        "offset": offset,
    }
    canonical = json.dumps(
        payload, ensure_ascii=True, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    payload["integrity"] = hashlib.sha256(
        b"edh-municipality-cursor-v1:" + canonical
    ).hexdigest()[:32]
    raw = json.dumps(
        payload, ensure_ascii=True, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _rewrite_manifest(bundle, mutator):
    path = bundle / "manifest.json"
    document = json.loads(path.read_text(encoding="utf-8"))
    mutator(document)
    path.write_bytes(
        json.dumps(
            document,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    )


def test_manifest_artifact_and_tamper_verification_failures(tmp_path, bundle):
    original = MunicipalityQuery(bundle)
    assert original.product_release == RELEASE

    tampered = _copy_bundle(bundle, tmp_path, "tampered")
    path = tampered / "land.parquet"
    data = bytearray(path.read_bytes())
    data[-1] ^= 0xFF
    path.write_bytes(bytes(data))
    with pytest.raises(MunicipalityQueryError, match="SHA-256|size mismatch"):
        MunicipalityQuery(tampered)

    missing = _copy_bundle(bundle, tmp_path, "missing")
    (missing / "boundaries.parquet").unlink()
    with pytest.raises(MunicipalityQueryError, match="missing"):
        MunicipalityQuery(missing)

    symlinked = _copy_bundle(bundle, tmp_path, "symlinked")
    artifact = symlinked / "waste.parquet"
    external = tmp_path / "external-waste.parquet"
    shutil.copy2(artifact, external)
    artifact.unlink()
    os.symlink(external, artifact)
    with pytest.raises(MunicipalityQueryError, match="symlink"):
        MunicipalityQuery(symlinked)

    unexpected_file = _copy_bundle(bundle, tmp_path, "unexpected-file")
    (unexpected_file / "extra.parquet").write_bytes(b"extra")
    with pytest.raises(MunicipalityQueryError, match="unexpected"):
        MunicipalityQuery(unexpected_file)

    wrong_schema = _copy_bundle(bundle, tmp_path, "wrong-schema")
    _rewrite_manifest(
        wrong_schema,
        lambda document: document.__setitem__("schema_version", 2),
    )
    with pytest.raises(MunicipalityQueryError, match="schema_version"):
        MunicipalityQuery(wrong_schema)

    duplicate = _copy_bundle(bundle, tmp_path, "duplicate")
    def duplicate_artifact(document):
        document["artifacts"].append(dict(document["artifacts"][0]))
    _rewrite_manifest(duplicate, duplicate_artifact)
    with pytest.raises(MunicipalityQueryError, match="duplicate"):
        MunicipalityQuery(duplicate)

    unsafe = _copy_bundle(bundle, tmp_path, "unsafe")
    def unsafe_artifact(document):
        document["artifacts"][0]["name"] = "../escape.parquet"
    _rewrite_manifest(unsafe, unsafe_artifact)
    with pytest.raises(MunicipalityQueryError, match="unsafe"):
        MunicipalityQuery(unsafe)

    unexpected_artifact = _copy_bundle(bundle, tmp_path, "unexpected-artifact")
    def unexpected_artifact_set(document):
        document["artifacts"][0]["name"] = "other.parquet"
    _rewrite_manifest(unexpected_artifact, unexpected_artifact_set)
    with pytest.raises(MunicipalityQueryError, match="artifact set"):
        MunicipalityQuery(unexpected_artifact)


def test_bundle_path_guard_rejects_archive_and_resolved_symlink(tmp_path):
    archive_bundle = (
        tmp_path / "environmental-data-storage" / "raw" / "release"
    )
    with pytest.raises(MunicipalityQueryError, match="environmental-data-storage") as info:
        MunicipalityQuery(archive_bundle)
    assert info.value.code == "forbidden_path"

    target = tmp_path / "environmental-data-storage" / "raw"
    target.mkdir(parents=True)
    (target / "release").mkdir()
    link = tmp_path / "archive-alias"
    os.symlink(target, link)
    with pytest.raises(MunicipalityQueryError, match="environmental-data-storage") as info:
        MunicipalityQuery(link / "release")
    assert info.value.code == "forbidden_path"


def test_search_ranking_accent_code_order_and_pagination(tmp_path, bundle):
    query = MunicipalityQuery(bundle)

    all_results = query.search_municipalities()
    assert all_results["query"] == ""
    assert all_results["limit"] == 50
    assert all_results["total"] == 7
    assert all_results["next_cursor"] is None
    assert [item["code"] for item in all_results["items"]] == [
        "001001",
        "001003",
        "001004",
        "001005",
        "001006",
        "001007",
        "010002",
    ]
    for item in all_results["items"]:
        assert set(item) == {
            "code",
            "name",
            "boundary_vintage",
            "geometry_status",
            "geometry_reason",
            "geometry_type",
            "has_valid_geometry",
        }
        assert item["boundary_vintage"] == VINTAGE
        assert item["has_valid_geometry"] == (item["geometry_status"] == "valid")
    by_code = {item["code"]: item for item in all_results["items"]}
    assert by_code["001001"]["name"] == "Roma"
    assert by_code["001001"]["geometry_type"] == "Polygon"
    assert by_code["010002"]["geometry_status"] == "invalid_geometry"
    assert by_code["010002"]["has_valid_geometry"] is False
    assert by_code["001004"]["geometry_status"] == "null_geometry"

    roma = query.search_municipalities(q="roma")
    assert [item["code"] for item in roma["items"]] == [
        "001001",
        "001003",
        "001004",
    ]
    assert roma["query"] == "roma"

    accent = query.search_municipalities(q="  Città  ")
    assert accent["query"] == "Città"
    assert [item["code"] for item in accent["items"]] == ["001005", "010002"]
    assert accent["items"][0]["name"] == "Città"

    exact_code = query.search_municipalities(q="001001")
    assert exact_code["items"][0]["code"] == "001001"
    assert exact_code["total"] == 1

    code_contains = query.search_municipalities(q="001")
    assert [item["code"] for item in code_contains["items"]] == [
        "001007",
        "001006",
        "001005",
        "001004",
        "001001",
        "001003",
    ]

    page1 = query.search_municipalities(q="", limit=2)
    assert [item["code"] for item in page1["items"]] == ["001001", "001003"]
    assert isinstance(page1["next_cursor"], str) and page1["next_cursor"]
    page2 = query.search_municipalities(
        q="", limit=2, cursor=page1["next_cursor"]
    )
    assert [item["code"] for item in page2["items"]] == ["001004", "001005"]
    page3 = query.search_municipalities(
        q="", limit=2, cursor=page2["next_cursor"]
    )
    assert [item["code"] for item in page3["items"]] == ["001006", "001007"]
    assert page3["next_cursor"]
    page4 = query.search_municipalities(
        q="", limit=2, cursor=page3["next_cursor"]
    )
    assert [item["code"] for item in page4["items"]] == ["010002"]
    assert page4["next_cursor"] is None

    roma_page1 = query.search_municipalities(q="roma", limit=1)
    assert [item["code"] for item in roma_page1["items"]] == ["001001"]
    roma_page2 = query.search_municipalities(
        q="roma", limit=1, cursor=roma_page1["next_cursor"]
    )
    assert [item["code"] for item in roma_page2["items"]] == ["001003"]
    roma_page3 = query.search_municipalities(
        q="roma", limit=1, cursor=roma_page2["next_cursor"]
    )
    assert [item["code"] for item in roma_page3["items"]] == ["001004"]
    assert roma_page3["next_cursor"] is None

    for bad_limit in (0, 101, -1, True, False, "5", 1.0, None):
        with pytest.raises(MunicipalityQueryError) as info:
            query.search_municipalities(limit=bad_limit)
        assert info.value.code == "invalid_limit"

    for bad_q in (5, None, ["x"], "x" * 201):
        with pytest.raises(MunicipalityQueryError) as info:
            query.search_municipalities(q=bad_q)
        assert info.value.code == "invalid_query"

    assert query.search_municipalities(q="  " + "a" * 200 + "  ")["query"] == "a" * 200

    search_cursor = roma_page1["next_cursor"]
    with pytest.raises(MunicipalityQueryError) as info:
        query.search_municipalities(q="citta", limit=1, cursor=search_cursor)
    assert info.value.code == "invalid_cursor"
    with pytest.raises(MunicipalityQueryError) as info:
        query.search_municipalities(q="roma", limit=2, cursor=search_cursor)
    assert info.value.code == "invalid_cursor"
    with pytest.raises(MunicipalityQueryError) as info:
        query.search_municipalities(
            q="roma", limit=1, cursor=search_cursor + "A"
        )
    assert info.value.code == "invalid_cursor"
    with pytest.raises(MunicipalityQueryError) as info:
        query.search_municipalities(q="roma", limit=1, cursor="not base64!!")
    assert info.value.code == "invalid_cursor"
    with pytest.raises(MunicipalityQueryError) as info:
        query.search_municipalities(q="roma", limit=1, cursor="")
    assert info.value.code == "invalid_cursor"

    aggregate_cursor = query.waste_aggregates(limit=1)["next_cursor"]
    with pytest.raises(MunicipalityQueryError) as info:
        query.search_municipalities(cursor=aggregate_cursor)
    assert info.value.code == "invalid_cursor"

    other_release = build_bundle(tmp_path / "other", release="rel-other-002")
    other_query = MunicipalityQuery(other_release)
    assert other_query.product_release == "rel-other-002"
    with pytest.raises(MunicipalityQueryError) as info:
        other_query.search_municipalities(q="roma", limit=1, cursor=search_cursor)
    assert info.value.code == "invalid_cursor"


def test_profile_normal_municipality_and_withholding(bundle):
    query = MunicipalityQuery(bundle)
    profile = query.municipality_profile(VINTAGE, "001001")
    assert profile is not None
    assert set(profile) == {"identity", "geometry", "land", "waste", "methodology"}

    assert profile["identity"] == {
        "code": "001001",
        "name": "Roma",
        "boundary_vintage": VINTAGE,
        "snapshot_id": SNAP_ISTAT,
        "visibility": INTERNAL_VISIBILITY,
        "publication_state": PUBLICATION_STATE,
    }
    assert profile["geometry"] == {
        "status": "valid",
        "type": "Polygon",
        "reason": None,
        "crs_epsg": 32632,
        "available_for_preview": True,
        "preview_unavailable_reason": None,
        "coordinate_note": COORDINATE_NOTE,
    }

    land = profile["land"]
    assert land["available"] is True
    assert set(land) == {"available", "relationship", "facts"}
    assert land["relationship"]["status"] == "lexical_candidate_unverified"
    assert land["relationship"]["approved"] is False
    assert land["relationship"]["basis"] == "padded_lexical_code_match"
    assert land["relationship"]["source_code_raw"] == "1001"
    assert land["relationship"]["target_code"] == "001001"
    assert isinstance(land["relationship"]["note"], str)
    assert len(land["facts"]) == 2
    fact_keys = {
        "key",
        "header_label",
        "header_locator",
        "raw_lexeme",
        "raw_lexeme_present",
        "source_type",
        "source_text",
        "formula",
        "formula_present",
        "cached_lexeme",
        "cached_lexeme_present",
        "cell_present",
        "value_state",
        "missing_reason",
        "value_origin",
        "locator",
        "source_row",
        "snapshot_id",
    }
    for fact in land["facts"]:
        assert set(fact) == fact_keys
        assert fact["snapshot_id"] == SNAP_LAND
        assert fact["source_row"] == 2
    area, pct = land["facts"]
    assert area == {
        "key": "area",
        "header_label": AREA_HEADER,
        "header_locator": "B1",
        "raw_lexeme": "0",
        "raw_lexeme_present": True,
        "source_type": "n",
        "source_text": None,
        "formula": "0",
        "formula_present": True,
        "cached_lexeme": "0",
        "cached_lexeme_present": True,
        "cell_present": True,
        "value_state": "present",
        "missing_reason": None,
        "value_origin": "raw_lexeme",
        "locator": "B2",
        "source_row": 2,
        "snapshot_id": SNAP_LAND,
    }
    assert pct == {
        "key": "pct",
        "header_label": PCT_HEADER,
        "header_locator": "C1",
        "raw_lexeme": None,
        "raw_lexeme_present": False,
        "source_type": "inlineStr",
        "source_text": "1,5",
        "formula": None,
        "formula_present": False,
        "cached_lexeme": None,
        "cached_lexeme_present": False,
        "cell_present": True,
        "value_state": "present",
        "missing_reason": None,
        "value_origin": "source_text",
        "locator": "C2",
        "source_row": 2,
        "snapshot_id": SNAP_LAND,
    }

    waste = profile["waste"]
    assert set(waste) == {
        "source_vintage",
        "relationship",
        "direct",
        "referrals",
        "aggregate_values_attributed",
    }
    assert waste["source_vintage"] == "2024"
    assert waste["relationship"]["status"] == "lexical_candidate_unverified"
    assert waste["relationship"]["basis"] == "suffix_lexical_code_match"
    assert waste["relationship"]["approved"] is False
    assert waste["relationship"]["source_code_raw"] == "01001001"
    assert waste["relationship"]["target_code"] == "001001"
    assert isinstance(waste["relationship"]["note"], str)
    assert waste["aggregate_values_attributed"] is False
    assert waste["direct"]["status"] == "records"
    direct = waste["direct"]["records"]
    assert [record["row_ordinal"] for record in direct] == [3, 4, 5, 6]
    for record in direct:
        assert set(record) == {
            "row_ordinal",
            "istat_comune_raw",
            "istat_comune_trimmed",
            "regione_raw",
            "provincia_raw",
            "comune_label_raw",
            "scope_label_raw",
            "source_label",
            "snapshot_id",
            "source_vintage",
            "numbers",
        }
        assert record["source_label"] == "Comune"
        assert record["snapshot_id"] == SNAP_WASTE
        assert record["source_vintage"] == "2024"
        assert set(record["numbers"]) == {
            "popolazione",
            "totale_ru_t",
            "percentuale_rd",
        }
        for number in record["numbers"].values():
            assert set(number) == {"raw", "status", "reason", "value"}
    assert direct[0]["numbers"]["popolazione"] == {
        "raw": "0", "status": "value", "reason": None, "value": "0"
    }
    assert direct[0]["numbers"]["totale_ru_t"] == {
        "raw": "0,00", "status": "value", "reason": None, "value": "0.00"
    }
    assert direct[0]["numbers"]["percentuale_rd"] == {
        "raw": "0", "status": "value", "reason": None, "value": "0"
    }
    assert direct[1]["numbers"]["popolazione"] == {
        "raw": "-", "status": "unparseable", "reason": "dash_token", "value": None
    }
    assert direct[2]["numbers"]["popolazione"] == {
        "raw": "", "status": "absent", "reason": "blank_cell", "value": None
    }
    assert direct[3]["numbers"]["popolazione"] == {
        "raw": None, "status": "absent", "reason": "cell_absent", "value": None
    }

    assert waste["referrals"]["status"] == "records"
    referrals = waste["referrals"]["records"]
    assert len(referrals) == 1
    referral = referrals[0]
    assert set(referral) == {
        "row_ordinal",
        "istat_comune_raw",
        "istat_comune_trimmed",
        "regione_raw",
        "provincia_raw",
        "comune_label_raw",
        "scope_label_raw",
        "scope_target_raw",
        "snapshot_id",
        "source_vintage",
        "values_withheld",
        "withheld_reason",
    }
    assert referral["row_ordinal"] == 10
    assert referral["scope_target_raw"] == " Comune di Roma"
    assert referral["values_withheld"] is True
    assert referral["withheld_reason"] == "referral_scope_values_withheld"
    assert "numbers" not in referral
    serialized = json.dumps(profile, ensure_ascii=False, sort_keys=True)
    for forbidden in ("999", "888,00", "888.00", "77,7", "77.7"):
        assert forbidden not in serialized
    for forbidden in ("Aggregazione", "Milano", "30,00", "25,00", "300"):
        assert forbidden not in serialized

    assert profile["methodology"]["status"] == "review_pending"
    reviews = profile["methodology"]["reviews"]
    assert reviews
    ids = [review["id"] for review in reviews]
    assert ids == sorted(ids)
    assert "ws3-municipality-vintage-links" in ids
    assert "ws3-municipal-waste-reporting-scope" in ids
    for review in reviews:
        assert set(review) == {
            "id", "status", "category", "problem", "questions_for_experts"
        }
        assert review["status"] == "awaiting_human_review"
        assert isinstance(review["questions_for_experts"], list)


def test_profile_invalid_geometry_missing_rows_and_validation(tmp_path, bundle):
    query = MunicipalityQuery(bundle)

    invalid = query.municipality_profile(VINTAGE, "010002")
    assert invalid is not None
    assert invalid["identity"]["name"] == "Città di Esempio"
    assert invalid["geometry"]["status"] == "invalid_geometry"
    assert invalid["geometry"]["reason"] == "Self-intersection"
    assert invalid["geometry"]["type"] is None
    assert invalid["geometry"]["available_for_preview"] is False
    assert invalid["geometry"]["preview_unavailable_reason"] == "Self-intersection"
    assert invalid["land"]["available"] is True
    assert invalid["land"]["relationship"]["approved"] is False
    assert invalid["land"]["relationship"]["source_code_raw"] == "10002"
    area, pct = invalid["land"]["facts"]
    assert area["value_state"] == "empty"
    assert area["missing_reason"] == "empty_cell"
    assert area["cell_present"] is True
    assert area["raw_lexeme"] is None
    assert pct["value_state"] == "missing"
    assert pct["missing_reason"] == "cell_absent"
    assert pct["cell_present"] is False
    assert pct["locator"] is None
    assert invalid["waste"]["direct"]["status"] == "records"
    assert [
        record["row_ordinal"]
        for record in invalid["waste"]["direct"]["records"]
    ] == [7]
    assert invalid["waste"]["referrals"] == {
        "status": "no_records", "records": []
    }
    assert invalid["waste"]["aggregate_values_attributed"] is False

    no_rows = query.municipality_profile(VINTAGE, "001005")
    assert no_rows is not None
    assert no_rows["geometry"]["available_for_preview"] is True
    assert no_rows["geometry"]["type"] == "Polygon"
    assert no_rows["land"] == {
        "available": False,
        "relationship": {
            "status": "no_source_row",
            "approved": False,
            "basis": None,
            "source_code_raw": None,
            "target_code": "001005",
            "note": no_rows["land"]["relationship"]["note"],
        },
        "facts": [],
    }
    assert no_rows["waste"]["relationship"]["status"] == "no_source_row"
    assert no_rows["waste"]["relationship"]["basis"] is None
    assert no_rows["waste"]["relationship"]["approved"] is False
    assert no_rows["waste"]["relationship"]["source_code_raw"] is None
    assert no_rows["waste"]["direct"] == {
        "status": "no_records", "records": []
    }
    assert no_rows["waste"]["referrals"] == {
        "status": "no_records", "records": []
    }
    serialized = json.dumps(no_rows, ensure_ascii=False, sort_keys=True)
    assert "Aggregazione" not in serialized
    assert "Milano" not in serialized

    unsupported = query.municipality_profile(VINTAGE, "001006")
    assert unsupported["geometry"]["status"] == "valid"
    assert unsupported["geometry"]["available_for_preview"] is False
    assert unsupported["geometry"]["preview_unavailable_reason"] == (
        "unsupported_wkb_geometry_type"
    )
    malformed = query.municipality_profile(VINTAGE, "001007")
    assert malformed["geometry"]["status"] == "valid"
    assert malformed["geometry"]["available_for_preview"] is False
    assert malformed["geometry"]["preview_unavailable_reason"] == "malformed_wkb"

    assert query.municipality_profile("2025-01-01", "001001") is None
    assert query.municipality_profile(VINTAGE, "999999") is None
    assert query.municipality_geometry("2025-01-01", "001001") is None
    assert query.municipality_geometry(VINTAGE, "999999") is None
    for bad_code in ("1001", "001001 ", " 001001", "00100a", 1001, "٠٠١٠٠١"):
        with pytest.raises(MunicipalityQueryError) as info:
            query.municipality_profile(VINTAGE, bad_code)
        assert info.value.code == "invalid_code"
        with pytest.raises(MunicipalityQueryError) as info:
            query.municipality_geometry(VINTAGE, bad_code)
        assert info.value.code == "invalid_code"

    missing_methodology = MunicipalityQuery(
        bundle, methodology_path=tmp_path / "missing-methodology.yaml"
    )
    assert missing_methodology.methodology_reviews() == []
    missing_profile = missing_methodology.municipality_profile(VINTAGE, "001001")
    assert missing_profile["methodology"] == {"status": "unknown", "reviews": []}

    custom = tmp_path / "methodology.yaml"
    custom.write_text(
        "requests:\n"
        "- id: z-other\n"
        "  status: awaiting_human_review\n"
        "  category: other\n"
        "  affected_datasets: [unrelated-dataset]\n"
        "  problem: Not municipal.\n"
        '  questions_for_experts: ["Unrelated?"]\n'
        "- id: m-second\n"
        "  status: awaiting_human_review\n"
        "  category: semantic_interoperability_issue\n"
        "  affected_datasets: ["
        + DATASET_IDS["waste"]
        + "]\n"
        "  problem: Second problem.\n"
        '  questions_for_experts: ["Second question?"]\n'
        "- id: a-first\n"
        "  status: awaiting_human_review\n"
        "  category: documentary_clarification\n"
        "  affected_datasets: ["
        + DATASET_IDS["boundary"]
        + "]\n"
        "  problem: First problem.\n"
        '  questions_for_experts: ["First question?"]\n',
        encoding="utf-8",
    )
    custom_query = MunicipalityQuery(bundle, methodology_path=custom)
    reviews = custom_query.methodology_reviews()
    assert [review["id"] for review in reviews] == ["a-first", "m-second"]
    for review in reviews:
        assert set(review) == {
            "id", "status", "category", "problem", "questions_for_experts"
        }
        assert review["status"] == "awaiting_human_review"


def test_provenance_limitations_and_review_filtering(bundle):
    query = MunicipalityQuery(bundle)
    provenance = query.provenance()
    assert len(provenance) == 3
    assert [entry["role"] for entry in provenance] == [
        "boundary", "land", "waste"
    ]
    assert [entry["dataset_id"] for entry in provenance] == [
        DATASET_IDS["boundary"],
        DATASET_IDS["land"],
        DATASET_IDS["waste"],
    ]
    assert [entry["publisher"] for entry in provenance] == [
        "ISTAT", "ISPRA/SNPA", "ISPRA"
    ]
    assert [entry["reference_period"] for entry in provenance] == [
        "2026-01-01", "2025", "2024"
    ]
    assert [entry["snapshot_id"] for entry in provenance] == [
        SNAP_ISTAT, SNAP_LAND, SNAP_WASTE
    ]
    assert [entry["source_input"] for entry in provenance] == [
        "Limiti01012026_g.zip",
        "consumo_suolo_2026_dati_principali-1.xlsx",
        "ISPRA_RUComunali_2024.csv",
    ]
    for entry in provenance:
        assert set(entry) == {
            "dataset_id",
            "publisher",
            "snapshot_id",
            "reference_period",
            "role",
            "source_input",
        }

    limitations = query.limitations()
    assert isinstance(limitations, list)
    assert limitations
    assert all(isinstance(item, str) and item for item in limitations)
    joined = "\n".join(limitations).casefold()
    for needle in (
        "internal_only",
        "withheld",
        "vintages",
        "lessicali",
        "aggregat",
        "referral",
        "zero",
        "completezza",
        "revisione",
    ):
        assert needle in joined

    reviews = query.methodology_reviews()
    ids = [review["id"] for review in reviews]
    assert ids == sorted(ids)
    assert "ws3-municipality-vintage-links" in ids
    assert "ws3-municipal-waste-reporting-scope" in ids
    for review in reviews:
        assert set(review) == {
            "id", "status", "category", "problem", "questions_for_experts"
        }
        assert review["status"] == "awaiting_human_review"
    assert all(review["status"] != "approved" for review in reviews)

    serialized = json.dumps(
        {
            "provenance": provenance,
            "limitations": limitations,
            "reviews": reviews,
        },
        ensure_ascii=False,
        sort_keys=True,
    )
    assert "/home/" not in serialized
    assert "environmental-data-storage" not in serialized


def test_geometry_endpoint_polygon_multipolygon_invalid_and_rounding(bundle):
    query = MunicipalityQuery(bundle)
    geometry = query.municipality_geometry(VINTAGE, "001001")
    assert geometry is not None
    assert set(geometry) == {
        "code",
        "boundary_vintage",
        "snapshot_id",
        "status",
        "type",
        "reason",
        "available",
        "crs_epsg",
        "coordinate_note",
        "preview_coordinate_rounding_metres",
        "bounds",
        "rings",
    }
    assert geometry["code"] == "001001"
    assert geometry["boundary_vintage"] == VINTAGE
    assert geometry["snapshot_id"] == SNAP_ISTAT
    assert geometry["status"] == "valid"
    assert geometry["type"] == "Polygon"
    assert geometry["reason"] is None
    assert geometry["available"] is True
    assert geometry["crs_epsg"] == 32632
    assert geometry["coordinate_note"] == COORDINATE_NOTE
    assert geometry["preview_coordinate_rounding_metres"] == 0.1
    assert geometry["bounds"] == {
        "min_x": pytest.approx(0.04),
        "min_y": pytest.approx(0.06),
        "max_x": pytest.approx(10.06),
        "max_y": pytest.approx(10.04),
    }
    assert geometry["rings"] == [
        [
            [0.0, 0.1],
            [10.1, 0.1],
            [10.1, 10.0],
            [0.0, 10.0],
            [0.0, 0.1],
        ],
        [
            [2.2, 2.2],
            [2.2, 4.3],
            [4.3, 4.3],
            [4.3, 2.2],
            [2.2, 2.2],
        ],
    ]

    multi = query.municipality_geometry(VINTAGE, "001003")
    assert multi is not None
    assert multi["type"] == "MultiPolygon"
    assert multi["available"] is True
    assert multi["bounds"] == {
        "min_x": 20.0,
        "min_y": 20.0,
        "max_x": 26.0,
        "max_y": 26.0,
    }
    assert len(multi["rings"]) == 3
    assert multi["rings"][0] == [
        [20.0, 20.0], [24.0, 20.0], [24.0, 24.0], [20.0, 24.0], [20.0, 20.0]
    ]
    assert multi["rings"][1] == [
        [21.0, 21.0], [21.0, 22.0], [22.0, 22.0], [22.0, 21.0], [21.0, 21.0]
    ]
    assert multi["rings"][2] == [
        [25.0, 25.0], [26.0, 25.0], [26.0, 26.0], [25.0, 26.0], [25.0, 25.0]
    ]

    polygon_z = query.municipality_geometry(VINTAGE, "001005")
    assert polygon_z is not None
    assert polygon_z["available"] is True
    assert polygon_z["type"] == "Polygon"
    assert polygon_z["bounds"] == {
        "min_x": 30.0,
        "min_y": 30.0,
        "max_x": 31.0,
        "max_y": 31.0,
    }
    assert polygon_z["rings"] == [[
        [30.0, 30.0], [31.0, 30.0], [31.0, 31.0], [30.0, 31.0], [30.0, 30.0]
    ]]

    invalid = query.municipality_geometry(VINTAGE, "010002")
    assert invalid is not None
    assert invalid["status"] == "invalid_geometry"
    assert invalid["type"] is None
    assert invalid["reason"] == "Self-intersection"
    assert invalid["available"] is False
    assert invalid["bounds"] is None
    assert invalid["rings"] == []

    null_geometry = query.municipality_geometry(VINTAGE, "001004")
    assert null_geometry["status"] == "null_geometry"
    assert null_geometry["reason"]
    assert null_geometry["available"] is False
    assert null_geometry["bounds"] is None
    assert null_geometry["rings"] == []

    unsupported = query.municipality_geometry(VINTAGE, "001006")
    assert unsupported["status"] == "valid"
    assert unsupported["type"] == "Point"
    assert unsupported["available"] is False
    assert unsupported["bounds"] is None
    assert unsupported["rings"] == []
    assert unsupported["reason"] == "unsupported_wkb_geometry_type"

    malformed = query.municipality_geometry(VINTAGE, "001007")
    assert malformed["status"] == "valid"
    assert malformed["available"] is False
    assert malformed["bounds"] is None
    assert malformed["rings"] == []
    assert malformed["reason"] == "malformed_wkb"


def test_land_fact_markers_and_cached_formula_classification(tmp_path):
    boundaries = [
        _boundary_row(
            "001001", "Uno", 1, status="null_geometry",
            reason="null shape record (shape type 0)",
        ),
        _boundary_row(
            "001002", "Due", 2, status="null_geometry",
            reason="null shape record (shape type 0)",
        ),
        _boundary_row(
            "001003", "Tre", 3, status="null_geometry",
            reason="null shape record (shape type 0)",
        ),
    ]
    land = [
        _land_row(
            pro_com="1001",
            source_row=2,
            area_cell_present=True,
            area_raw_lexeme="\u2013",
            area_raw_lexeme_present=True,
            area_source_type="n",
            area_locator="B2",
            pct_cell_present=True,
            pct_raw_lexeme="N.D.",
            pct_raw_lexeme_present=True,
            pct_source_type="inlineStr",
            pct_locator="C2",
        ),
        _land_row(
            pro_com="1002",
            source_row=3,
            area_cell_present=True,
            area_raw_lexeme=None,
            area_raw_lexeme_present=False,
            area_source_type=None,
            area_source_text="   ",
            area_formula="ROUND(12.4,1)",
            area_formula_present=True,
            area_cached_lexeme="12,5",
            area_cached_lexeme_present=True,
            area_locator="B3",
            pct_cell_present=True,
            pct_raw_lexeme_present=False,
            pct_locator="C3",
        ),
        _land_row(
            pro_com="1003",
            source_row=4,
            area_cell_present=False,
            area_locator=None,
            pct_cell_present=True,
            pct_raw_lexeme="0.0",
            pct_raw_lexeme_present=True,
            pct_source_type="n",
            pct_locator="C4",
        ),
    ]
    path = build_bundle(
        tmp_path,
        release="rel-land-markers",
        boundaries=boundaries,
        land=land,
        waste=[],
    )
    query = MunicipalityQuery(path)

    first = query.municipality_profile(VINTAGE, "001001")["land"]["facts"]
    dash, placeholder = first
    assert dash["value_state"] == "unparseable"
    assert dash["missing_reason"] == "dash_token"
    assert dash["value_origin"] == "raw_lexeme"
    assert dash["raw_lexeme"] == "\u2013"
    assert dash["raw_lexeme_present"] is True
    assert dash["source_type"] == "n"
    assert dash["cached_lexeme"] is None
    assert dash["cell_present"] is True
    assert placeholder["value_state"] == "unparseable"
    assert placeholder["missing_reason"] == "placeholder_token"
    assert placeholder["value_origin"] == "raw_lexeme"
    assert placeholder["raw_lexeme"] == "N.D."
    assert placeholder["source_type"] == "inlineStr"

    second = query.municipality_profile(VINTAGE, "001002")["land"]["facts"]
    cached_area, empty_pct = second
    assert cached_area["value_state"] == "present"
    assert cached_area["missing_reason"] is None
    assert cached_area["value_origin"] == "cached_lexeme"
    assert cached_area["raw_lexeme"] is None
    assert cached_area["raw_lexeme_present"] is False
    assert cached_area["source_type"] is None
    assert cached_area["source_text"] == "   "
    assert cached_area["formula"] == "ROUND(12.4,1)"
    assert cached_area["formula_present"] is True
    assert cached_area["cached_lexeme"] == "12,5"
    assert cached_area["cached_lexeme_present"] is True
    assert cached_area["cell_present"] is True
    assert empty_pct["value_state"] == "empty"
    assert empty_pct["missing_reason"] == "empty_cell"
    assert empty_pct["value_origin"] is None
    assert empty_pct["cell_present"] is True

    third = query.municipality_profile(VINTAGE, "001003")["land"]["facts"]
    missing_area, zero_pct = third
    assert missing_area["value_state"] == "missing"
    assert missing_area["missing_reason"] == "cell_absent"
    assert missing_area["value_origin"] is None
    assert missing_area["cell_present"] is False
    assert zero_pct["value_state"] == "present"
    assert zero_pct["missing_reason"] is None
    assert zero_pct["value_origin"] == "raw_lexeme"
    assert zero_pct["raw_lexeme"] == "0.0"
    assert zero_pct["raw_lexeme_present"] is True
    assert zero_pct["cell_present"] is True


def test_semantic_validation_rejects_duplicates_and_mixed_vintages(tmp_path):
    default_boundaries, default_land, default_waste = _synthetic_rows()

    duplicate_boundaries = [dict(row) for row in default_boundaries]
    duplicate_boundaries.append({
        **default_boundaries[0],
        "feature_ordinal": 99,
    })

    duplicate_land = [dict(row) for row in default_land]
    duplicate_land.append(_land_row(pro_com="001001", source_row=50))

    mixed_boundaries = [dict(row) for row in default_boundaries]
    mixed_boundaries[1]["boundary_vintage"] = "2025-01-01"

    mixed_waste = [dict(row) for row in default_waste]
    mixed_waste[0]["source_vintage"] = "2023"

    cases = (
        ("duplicate-boundary", duplicate_boundaries, None, None),
        ("duplicate-land", None, duplicate_land, None),
        ("mixed-boundary-vintage", mixed_boundaries, None, None),
        ("mixed-waste-vintage", None, None, mixed_waste),
    )
    for name, boundaries, land, waste in cases:
        path = build_bundle(
            tmp_path / name,
            release=f"rel-{name}",
            boundaries=boundaries,
            land=land,
            waste=waste,
        )
        with pytest.raises(MunicipalityQueryError) as info:
            MunicipalityQuery(path)
        assert info.value.code == "invalid_bundle"
        message = str(info.value)
        assert str(tmp_path) not in message
        assert "/home/" not in message
        assert "environmental-data-storage" not in message


def test_cursor_offset_is_bounded(bundle):
    query = MunicipalityQuery(bundle)
    forged_search = _forge_cursor(
        release=RELEASE,
        kind="municipality_search",
        q="",
        limit=50,
        offset=10**30,
    )
    with pytest.raises(MunicipalityQueryError) as info:
        query.search_municipalities(cursor=forged_search)
    assert info.value.code == "invalid_cursor"

    forged_aggregates = _forge_cursor(
        release=RELEASE,
        kind="waste_aggregates",
        q=None,
        limit=50,
        offset=10**30,
    )
    with pytest.raises(MunicipalityQueryError) as info:
        query.waste_aggregates(cursor=forged_aggregates)
    assert info.value.code == "invalid_cursor"

    just_over = _forge_cursor(
        release=RELEASE,
        kind="municipality_search",
        q="",
        limit=50,
        offset=MAX_CURSOR_OFFSET + 1,
    )
    with pytest.raises(MunicipalityQueryError) as info:
        query.search_municipalities(cursor=just_over)
    assert info.value.code == "invalid_cursor"


def test_wkb_ewkb_srid_validation(tmp_path):
    rings = [[
        (0.0, 0.0),
        (1.0, 0.0),
        (1.0, 1.0),
        (0.0, 1.0),
        (0.0, 0.0),
    ]]
    boundaries = [
        _boundary_row(
            "001001",
            "SRID Corretto",
            1,
            geometry_type="Polygon",
            geometry=_wkb_polygon(rings, srid=32632),
        ),
        _boundary_row(
            "001002",
            "SRID Errato",
            2,
            geometry_type="Polygon",
            geometry=_wkb_polygon(rings, srid=4326),
        ),
    ]
    path = build_bundle(
        tmp_path,
        release="rel-srid-check",
        boundaries=boundaries,
        land=[],
        waste=[],
    )
    query = MunicipalityQuery(path)

    good = query.municipality_geometry(VINTAGE, "001001")
    assert good is not None
    assert good["status"] == "valid"
    assert good["available"] is True
    assert good["bounds"] == {
        "min_x": 0.0,
        "min_y": 0.0,
        "max_x": 1.0,
        "max_y": 1.0,
    }
    assert good["rings"] == [[
        [0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0], [0.0, 0.0]
    ]]
    good_profile = query.municipality_profile(VINTAGE, "001001")
    assert good_profile["geometry"]["status"] == "valid"
    assert good_profile["geometry"]["available_for_preview"] is True

    bad = query.municipality_geometry(VINTAGE, "001002")
    assert bad is not None
    assert bad["status"] == "valid"
    assert bad["available"] is False
    assert bad["bounds"] is None
    assert bad["rings"] == []
    assert bad["reason"] == "wkb_srid_mismatch"
    bad_profile = query.municipality_profile(VINTAGE, "001002")
    assert bad_profile["identity"]["code"] == "001002"
    assert bad_profile["geometry"]["status"] == "valid"
    assert bad_profile["geometry"]["available_for_preview"] is False
    assert "wkb_srid_mismatch" in bad_profile["geometry"]["preview_unavailable_reason"]


def test_waste_aggregates_and_summary(bundle):
    query = MunicipalityQuery(bundle)
    aggregates = query.waste_aggregates()
    assert set(aggregates) == {"items", "total", "limit", "next_cursor"}
    assert aggregates["total"] == 2
    assert aggregates["limit"] == 50
    assert aggregates["next_cursor"] is None
    items = aggregates["items"]
    assert [item["row_ordinal"] for item in items] == [12, 13]
    item_keys = {
        "row_ordinal",
        "source_vintage",
        "snapshot_id",
        "scope",
        "scope_label_raw",
        "scope_target_raw",
        "regione_raw",
        "provincia_raw",
        "comune_label_raw",
        "istat_comune_raw",
        "municipality_attribution",
        "numbers",
    }
    for item in items:
        assert set(item) == item_keys
        assert item["scope"] == "aggregate"
        assert item["municipality_attribution"] == "not_applicable_aggregate_scope"
        assert "candidate_municipality_code" not in item
        assert "candidate_code_status" not in item
        assert set(item["numbers"]) == {
            "popolazione", "totale_ru_t", "percentuale_rd"
        }
        for number in item["numbers"].values():
            assert set(number) == {"raw", "status", "reason", "value"}
    assert items[0]["scope_label_raw"] == "Aggregazione: ATO"
    assert items[0]["scope_target_raw"] == " ATO"
    assert items[0]["numbers"]["popolazione"] == {
        "raw": "300", "status": "value", "reason": None, "value": "300"
    }
    assert items[0]["numbers"]["totale_ru_t"] == {
        "raw": "30,00", "status": "value", "reason": None, "value": "30.00"
    }
    assert items[1]["numbers"]["percentuale_rd"] == {
        "raw": "-", "status": "unparseable", "reason": "dash_token", "value": None
    }

    page1 = query.waste_aggregates(limit=1)
    assert [item["row_ordinal"] for item in page1["items"]] == [12]
    assert page1["next_cursor"]
    page2 = query.waste_aggregates(limit=1, cursor=page1["next_cursor"])
    assert [item["row_ordinal"] for item in page2["items"]] == [13]
    assert page2["next_cursor"] is None

    summary = query.waste_summary()
    assert set(summary) == {
        "boundary_count",
        "geometry_status_counts",
        "land",
        "waste",
        "reference_periods",
        "land_missing_cells",
    }
    assert summary["boundary_count"] == 7
    assert summary["geometry_status_counts"] == {
        "invalid_geometry": 1,
        "null_geometry": 1,
        "valid": 5,
    }
    assert summary["land"] == {
        "row_count": 4,
        "padded_lexical_matches": 3,
    }
    assert summary["waste"] == {
        "source_vintage": "2024",
        "scope_counts": {
            "direct": 7,
            "referral": 2,
            "aggregate": 2,
            "footer": 1,
            "unknown": 1,
        },
        "nonempty_record_count": 12,
        "physical_blank_record_count": 1,
        "referral_numeric_withheld_count": 2,
        "candidate_counts": {
            "direct_rows": 7,
            "direct_with_candidate_code": 6,
            "direct_matched_to_boundary": 5,
            "direct_unmatched_to_boundary": 1,
            "referral_rows": 2,
            "referral_with_candidate_code": 2,
            "referral_matched_to_boundary": 1,
            "referral_unmatched_to_boundary": 1,
        },
    }
    assert summary["reference_periods"] == {
        "boundary_vintage": VINTAGE,
        "land_headers": sorted([AREA_HEADER, PCT_HEADER]),
        "waste_source_vintage": "2024",
    }
    assert summary["land_missing_cells"] == {
        "area_missing": 1,
        "pct_missing": 2,
    }

    second = MunicipalityQuery(bundle)
    assert summary == second.waste_summary()
    assert aggregates == second.waste_aggregates()


def test_deterministic_output_and_no_absolute_paths(tmp_path, bundle):
    first = MunicipalityQuery(bundle)
    second = MunicipalityQuery(bundle)
    bundle_path = bundle.resolve()
    before = {
        path.name: (path.read_bytes(), path.stat().st_mtime_ns)
        for path in bundle.iterdir()
    }

    def snapshot(query):
        return {
            "search": query.search_municipalities(q="roma", limit=1),
            "profile": query.municipality_profile(VINTAGE, "001001"),
            "geometry": query.municipality_geometry(VINTAGE, "001001"),
            "aggregates": query.waste_aggregates(limit=1),
            "summary": query.waste_summary(),
            "provenance": query.provenance(),
            "limitations": query.limitations(),
            "reviews": query.methodology_reviews(),
        }

    first_result = snapshot(first)
    second_result = snapshot(second)
    serialized_first = json.dumps(
        first_result, ensure_ascii=False, sort_keys=True
    )
    serialized_second = json.dumps(
        second_result, ensure_ascii=False, sort_keys=True
    )
    assert serialized_first == serialized_second
    assert str(tmp_path) not in serialized_first
    assert str(bundle_path) not in serialized_first
    assert "/home/" not in serialized_first
    assert "environmental-data-storage" not in serialized_first

    after = {
        path.name: (path.read_bytes(), path.stat().st_mtime_ns)
        for path in bundle.iterdir()
    }
    assert after == before
    assert set(after) == {
        "manifest.json",
        "counts.json",
        "boundaries.parquet",
        "land.parquet",
        "waste.parquet",
    }
    assert not list(bundle.parent.glob(".staging-*"))
    assert not list(bundle.glob("*.tmp"))
