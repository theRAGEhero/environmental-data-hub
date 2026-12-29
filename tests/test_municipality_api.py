import base64
import hashlib
import http.client
import json
import os
import shutil
import socket
import struct
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote

import pytest

from edh.municipality_api import create_server
from edh.municipality_build import LAND_COLUMNS, WASTE_COLUMNS
from edh.municipality_query import MunicipalityQuery, MunicipalityQueryError

SNAP_ISTAT = "snap-istat-test"
SNAP_LAND = "snap-land-test"
SNAP_WASTE = "snap-waste-test"
VINTAGE = "2026-01-01"
RELEASE = "rel-test-001"
AREA_HEADER = "Suolo consumato 2025 [ettari]"
PCT_HEADER = "Suolo consumato 2025 [%]"
CSP = (
    "default-src 'self'; style-src 'self'; img-src 'self' data:; "
    "script-src 'self'; connect-src 'self'; base-uri 'none'; "
    "form-action 'self'; frame-ancestors 'none'"
)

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


def _wkb_polygon(rings, *, byte_order="little"):
    first = rings[0][0]
    dimensions = len(first)
    geometry_type = 3 + (1000 if dimensions >= 3 else 0) + (
        2000 if dimensions >= 4 else 0
    )
    order, body = _wkb_header(byte_order, geometry_type)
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


def build_small_bundle(parent, *, release=RELEASE):
    version_dir = parent / "releases" / release
    version_dir.mkdir(parents=True, exist_ok=True)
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
            "001005",
            "Città",
            5,
            geometry_type="Point",
            geometry=_wkb_point(1.0, 2.0),
        ),
    ]
    zero = ("0", "value", None, "0")
    zero_area = ("0,00", "value", None, "0.00")
    dash = ("-", "unparseable", "dash_token", None)
    blank = ("", "absent", "blank_cell", None)
    absent = (None, "absent", "cell_absent", None)
    land = [
        _land_row(
            pro_com="1001",
            source_row=2,
            area_cell_present=True,
            area_raw_lexeme="0",
            area_raw_lexeme_present=True,
            area_formula_present=True,
            area_cached_lexeme_present=True,
            area_locator="B2",
            pct_cell_present=True,
            pct_source_text="1,5",
            pct_locator="C2",
        ),
        _land_row(
            pro_com="10002",
            source_row=3,
            area_cell_present=True,
            area_locator="B3",
            pct_cell_present=False,
        ),
    ]
    waste = [
        _with_numbers(
            _waste_row(
                3,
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
            ),
            zero,
            zero_area,
            zero,
        ),
        _with_numbers(
            _waste_row(
                4,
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
            ),
            dash,
            dash,
            dash,
        ),
        _with_numbers(
            _waste_row(
                5,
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
            ),
            blank,
            blank,
            blank,
        ),
        _with_numbers(
            _waste_row(
                6,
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
            ),
            absent,
            absent,
            absent,
        ),
        _with_numbers(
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
            ("100", "value", None, "100"),
            ("10,5", "value", None, "10.5"),
            ("20", "value", None, "20"),
        ),
        _with_numbers(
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
            ("100", "value", None, "100"),
            ("10,5", "value", None, "10.5"),
            ("20", "value", None, "20"),
        ),
        _with_numbers(
            _waste_row(
                9,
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
        ),
        _with_numbers(
            _waste_row(
                10,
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
        ),
        _with_numbers(
            _waste_row(
                11,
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
        ),
        _waste_row(
            12,
            scope="footer",
            scope_reason="footer_record_without_code_or_scope",
            footer_note_raw="Note: nota di chiusura",
            istat_comune_raw="Note: nota di chiusura",
            istat_comune_trimmed="Note: nota di chiusura",
            candidate_code_status="not_applicable_scope",
        ),
        _waste_row(
            13,
            scope="unknown",
            scope_reason="empty_record",
            candidate_code_status="not_applicable_scope",
        ),
    ]
    _write_parquet(
        version_dir / "boundaries.parquet",
        "boundary_features",
        BOUNDARY_COLUMNS,
        boundaries,
        geo_metadata=GEO_METADATA,
    )
    _write_parquet(version_dir / "land.parquet", "land_rows", LAND_COLUMNS, land)
    _write_parquet(version_dir / "waste.parquet", "waste_rows", WASTE_COLUMNS, waste)
    counts = {
        "schema_version": 1,
        "boundary": {"snapshot_id": SNAP_ISTAT, "boundary_vintage": VINTAGE},
        "land": {"snapshot_id": SNAP_LAND},
        "waste": {"snapshot_id": SNAP_WASTE, "source_vintage": "2024"},
    }
    (version_dir / "counts.json").write_bytes(
        json.dumps(
            counts, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
    )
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
    artifacts = []
    for name in sorted(
        {"boundaries.parquet", "land.parquet", "waste.parquet", "counts.json"}
    ):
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
            manifest, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
    )
    return version_dir


@pytest.fixture
def bundle(tmp_path):
    return build_small_bundle(tmp_path)


@pytest.fixture
def api_server(bundle):
    server = create_server(bundle, "127.0.0.1", 0)
    thread = threading.Thread(
        target=server.serve_forever,
        kwargs={"poll_interval": 0.05},
        daemon=True,
    )
    thread.start()
    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def _request(server, method, path):
    connection = http.client.HTTPConnection(
        "127.0.0.1", server.server_port, timeout=5
    )
    try:
        connection.request(method, path)
        response = connection.getresponse()
        body = response.read()
        headers = {key.lower(): value for key, value in response.getheaders()}
        return response.status, headers, body
    finally:
        connection.close()


def _json(body):
    return json.loads(body.decode("utf-8"))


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


def _raw_request(server, payload):
    with socket.create_connection(
        ("127.0.0.1", server.server_port), timeout=5
    ) as connection:
        connection.settimeout(5)
        connection.sendall(payload)
        buffer = b""
        while b"\r\n\r\n" not in buffer:
            chunk = connection.recv(65536)
            if not chunk:
                break
            buffer += chunk
        if b"\r\n\r\n" not in buffer:
            return None, {}, buffer
        header, _separator, rest = buffer.partition(b"\r\n\r\n")
        lines = header.split(b"\r\n")
        parts = lines[0].split(b" ", 2)
        status = int(parts[1]) if len(parts) >= 2 else None
        headers = {}
        for line in lines[1:]:
            if b":" in line:
                name, value = line.split(b":", 1)
                headers[name.decode("latin-1").strip().lower()] = (
                    value.decode("latin-1").strip()
                )
        content_length = int(headers.get("content-length", "0"))
        body = rest
        while len(body) < content_length:
            chunk = connection.recv(65536)
            if not chunk:
                break
            body += chunk
        return status, headers, body[:content_length]


def _assert_security_headers(headers):
    assert headers["cache-control"] == "no-store"
    assert headers["x-content-type-options"] == "nosniff"
    assert headers["referrer-policy"] == "no-referrer"
    assert headers["content-security-policy"] == CSP


def test_server_attributes_search_profile_geometry_aggregates_summary(
    api_server, bundle
):
    server = api_server
    assert isinstance(server, ThreadingHTTPServer)
    assert server.product_release == RELEASE
    assert server.query.product_release == RELEASE

    status, headers, body = _request(
        server, "GET", f"/v1/releases/{RELEASE}/municipalities?q=roma"
    )
    assert status == 200
    assert headers["content-type"] == "application/json; charset=utf-8"
    _assert_security_headers(headers)
    payload = _json(body)
    assert set(payload) == {
        "schema_version",
        "product_release",
        "data",
        "provenance",
        "limitations",
    }
    assert payload["schema_version"] == 1
    assert payload["product_release"] == RELEASE
    assert payload["provenance"] == server.query.provenance()
    assert payload["limitations"] == server.query.limitations()
    assert set(payload["data"]) == {"items", "total", "limit", "query"}
    assert [item["code"] for item in payload["data"]["items"]] == [
        "001001", "001003", "001004"
    ]
    assert payload["data"]["query"] == "roma"

    status, headers, body = _request(
        server,
        "GET",
        f"/v1/releases/{RELEASE}/municipalities?q=roma&limit=1",
    )
    assert status == 200
    page1 = _json(body)
    assert "next_cursor" in page1
    assert [item["code"] for item in page1["data"]["items"]] == ["001001"]
    cursor = quote(page1["next_cursor"], safe="")
    status, headers, body = _request(
        server,
        "GET",
        f"/v1/releases/{RELEASE}/municipalities?q=roma&limit=1&cursor={cursor}",
    )
    assert status == 200
    page2 = _json(body)
    assert [item["code"] for item in page2["data"]["items"]] == ["001003"]
    assert "next_cursor" in page2

    status, headers, body = _request(
        server,
        "GET",
        f"/v1/releases/{RELEASE}/municipalities?limit=2",
    )
    assert status == 200
    assert "next_cursor" in _json(body)

    status, headers, body = _request(
        server, "GET", f"/v1/releases/{RELEASE}/municipalities/{VINTAGE}/001001"
    )
    assert status == 200
    profile_payload = _json(body)
    assert set(profile_payload) == {
        "schema_version",
        "product_release",
        "data",
        "provenance",
        "limitations",
    }
    assert profile_payload["data"] == server.query.municipality_profile(
        VINTAGE, "001001"
    )
    serialized = body.decode("utf-8")
    assert "999" not in serialized
    assert "888,00" not in serialized

    status, headers, body = _request(
        server,
        "GET",
        f"/v1/releases/{RELEASE}/municipalities/{VINTAGE}/010002",
    )
    assert status == 200
    invalid_profile = _json(body)
    assert invalid_profile["data"]["geometry"]["available_for_preview"] is False

    status, headers, body = _request(
        server,
        "GET",
        f"/v1/releases/{RELEASE}/municipalities/{VINTAGE}/001001/geometry",
    )
    assert status == 200
    geometry_payload = _json(body)
    assert geometry_payload["data"] == server.query.municipality_geometry(
        VINTAGE, "001001"
    )
    assert geometry_payload["data"]["available"] is True

    status, headers, body = _request(
        server,
        "GET",
        f"/v1/releases/{RELEASE}/municipalities/{VINTAGE}/010002/geometry",
    )
    assert status == 200
    invalid_geometry = _json(body)
    assert invalid_geometry["data"]["available"] is False
    assert invalid_geometry["data"]["bounds"] is None
    assert invalid_geometry["data"]["rings"] == []

    status, headers, body = _request(
        server, "GET", f"/v1/releases/{RELEASE}/waste/aggregates?limit=1"
    )
    assert status == 200
    aggregates = _json(body)
    assert set(aggregates["data"]) == {"items", "total", "limit"}
    assert aggregates["data"]["total"] == 2
    assert len(aggregates["data"]["items"]) == 1
    assert "next_cursor" in aggregates
    cursor = quote(aggregates["next_cursor"], safe="")
    status, headers, body = _request(
        server,
        "GET",
        f"/v1/releases/{RELEASE}/waste/aggregates?limit=1&cursor={cursor}",
    )
    assert status == 200
    agg2 = _json(body)
    assert [item["row_ordinal"] for item in agg2["data"]["items"]] == [11]
    assert "next_cursor" not in agg2

    status, headers, body = _request(
        server, "GET", f"/v1/releases/{RELEASE}/waste/summary"
    )
    assert status == 200
    summary = _json(body)
    assert set(summary) == {
        "schema_version",
        "product_release",
        "data",
        "provenance",
        "limitations",
    }
    assert summary["data"] == server.query.waste_summary()
    assert "next_cursor" not in summary


def test_head_methods_errors_and_non_disclosing_404(api_server, bundle):
    server = api_server
    path = f"/v1/releases/{RELEASE}/municipalities?q=roma&limit=1"
    get_status, get_headers, get_body = _request(server, "GET", path)
    head_status, head_headers, head_body = _request(server, "HEAD", path)
    assert head_status == get_status == 200
    assert head_body == b""
    assert head_headers["content-length"] == str(len(get_body))
    for key in (
        "content-type",
        "cache-control",
        "x-content-type-options",
        "referrer-policy",
        "content-security-policy",
    ):
        assert head_headers[key] == get_headers[key]

    head_status, head_headers, head_body = _request(server, "HEAD", "/")
    assert head_status == 200
    assert head_body == b""
    assert head_headers["content-type"].startswith("text/html")

    for method in ("POST", "PUT", "PATCH", "DELETE", "OPTIONS"):
        status, headers, body = _request(server, method, path)
        assert status == 405
        assert headers["allow"] == "GET, HEAD"
        assert headers["content-type"] == "application/json; charset=utf-8"
        _assert_security_headers(headers)
        error = _json(body)
        assert error == {
            "schema_version": 1,
            "error": {
                "code": "method_not_allowed",
                "message": "Metodo non consentito.",
            },
        }

    not_found = {
        "schema_version": 1,
        "error": {
            "code": "not_found",
            "message": "Risorsa non disponibile.",
        },
    }
    for path_404 in (
        "/nope",
        "/v1/releases/other-release/municipalities",
        f"/v1/releases/{RELEASE}/municipalities/2025-01-01/001001",
        f"/v1/releases/{RELEASE}/municipalities/{VINTAGE}/999999",
        f"/v1/releases/{RELEASE}/municipalities/{VINTAGE}/999999/geometry",
        f"/v1/releases/{RELEASE}/waste/unknown",
        "/nope?secret=should-not-leak",
    ):
        status, headers, body = _request(server, "GET", path_404)
        assert status == 404
        assert headers["content-type"] == "application/json; charset=utf-8"
        _assert_security_headers(headers)
        assert _json(body) == not_found
        assert "secret" not in body.decode("utf-8")
        assert str(bundle) not in body.decode("utf-8")

    bad_queries = [
        f"/v1/releases/{RELEASE}/municipalities?unknown=1",
        f"/v1/releases/{RELEASE}/municipalities?limit=0",
        f"/v1/releases/{RELEASE}/municipalities?limit=101",
        f"/v1/releases/{RELEASE}/municipalities?limit=abc",
        f"/v1/releases/{RELEASE}/municipalities?limit=",
        f"/v1/releases/{RELEASE}/municipalities?q=roma&q=citta",
        f"/v1/releases/{RELEASE}/municipalities?q={'x' * 201}",
        f"/v1/releases/{RELEASE}/municipalities/{VINTAGE}/001001?x=1",
        f"/v1/releases/{RELEASE}/waste/summary?limit=5",
    ]
    for path_400 in bad_queries:
        status, headers, body = _request(server, "GET", path_400)
        assert status == 400
        _assert_security_headers(headers)
        error = _json(body)
        assert error["schema_version"] == 1
        assert error["error"]["code"] == "invalid_query"

    for path_bad_code in (
        f"/v1/releases/{RELEASE}/municipalities/{VINTAGE}/1001",
        f"/v1/releases/{RELEASE}/municipalities/{VINTAGE}/abc",
        f"/v1/releases/{RELEASE}/municipalities/{VINTAGE}/001001/geometry/extra",
    ):
        status, headers, body = _request(server, "GET", path_bad_code)
        if path_bad_code.endswith("/extra"):
            assert status == 404
            assert _json(body) == not_found
        else:
            assert status == 400
            assert _json(body)["error"]["code"] == "invalid_code"

    status, headers, body = _request(
        server, "GET", f"/v1/releases/{RELEASE}/waste/aggregates?limit=1"
    )
    agg_cursor = _json(body)["next_cursor"]
    for path_bad_cursor in (
        f"/v1/releases/{RELEASE}/municipalities?cursor=not-a-cursor",
        f"/v1/releases/{RELEASE}/municipalities?limit=1&cursor={quote(agg_cursor, safe='')}",
        f"/v1/releases/{RELEASE}/municipalities?q=roma&limit=1&cursor={quote(agg_cursor, safe='')}",
    ):
        status, headers, body = _request(server, "GET", path_bad_cursor)
        assert status == 400
        assert _json(body)["error"]["code"] == "invalid_cursor"


def test_raw_unsupported_methods_and_malformed_requests(api_server):
    server = api_server

    for method in ("PROPFIND", "get"):
        status, headers, body = _raw_request(
            server,
            (
                f"{method} /v1/releases/{RELEASE}/municipalities HTTP/1.1\r\n"
                "Host: x\r\nConnection: close\r\n\r\n"
            ).encode("ascii"),
        )
        assert status == 405, method
        assert headers["allow"] == "GET, HEAD"
        assert headers["content-type"] == (
            "application/json; charset=utf-8"
        )
        _assert_security_headers(headers)
        assert _json(body) == {
            "schema_version": 1,
            "error": {
                "code": "method_not_allowed",
                "message": "Metodo non consentito.",
            },
        }
        assert method.encode("ascii") not in body

    status, headers, body = _raw_request(server, b"GARBAGE\r\n\r\n")
    assert status == 400
    assert headers["content-type"] == "application/json; charset=utf-8"
    _assert_security_headers(headers)
    assert _json(body) == {
        "schema_version": 1,
        "error": {
            "code": "invalid_request",
            "message": "Richiesta non valida.",
        },
    }
    assert b"GARBAGE" not in body
    assert b"<html" not in body.lower()

    status, headers, body = _raw_request(
        server,
        b"GET / HTTP/9.9\r\nHost: x\r\nConnection: close\r\n\r\n",
    )
    assert status == 505
    assert headers["content-type"] == "application/json; charset=utf-8"
    _assert_security_headers(headers)
    assert _json(body) == {
        "schema_version": 1,
        "error": {
            "code": "invalid_request",
            "message": "Richiesta non valida.",
        },
    }
    assert b"HTTP/9.9" not in body
    assert b"<html" not in body.lower()


def test_forged_cursor_offset_returns_400(api_server):
    server = api_server
    forged_search = _forge_cursor(
        release=RELEASE,
        kind="municipality_search",
        q="",
        limit=50,
        offset=10**30,
    )
    status, headers, body = _request(
        server,
        "GET",
        f"/v1/releases/{RELEASE}/municipalities?cursor="
        + quote(forged_search, safe=""),
    )
    assert status == 400
    _assert_security_headers(headers)
    assert _json(body)["error"]["code"] == "invalid_cursor"

    forged_aggregates = _forge_cursor(
        release=RELEASE,
        kind="waste_aggregates",
        q=None,
        limit=50,
        offset=10**30,
    )
    status, headers, body = _request(
        server,
        "GET",
        f"/v1/releases/{RELEASE}/waste/aggregates?cursor="
        + quote(forged_aggregates, safe=""),
    )
    assert status == 400
    _assert_security_headers(headers)
    assert _json(body)["error"]["code"] == "invalid_cursor"


def test_config_static_assets_and_traversal(api_server, bundle):
    server = api_server

    status, headers, body = _request(server, "GET", "/municipality-config.js")
    assert status == 200
    assert headers["content-type"] == "application/javascript; charset=utf-8"
    _assert_security_headers(headers)
    text = body.decode("utf-8")
    prefix = "window.EDH_MUNICIPALITY_CONFIG = "
    assert text.startswith(prefix)
    config = json.loads(text[len(prefix):].rstrip().rstrip(";"))
    assert config == {
        "product_release": RELEASE,
        "boundary_vintage": "2026-01-01",
        "visibility": "internal_only",
        "publication_state": "withheld",
    }

    status, headers, body = _request(server, "GET", "/")
    assert status == 200
    assert headers["content-type"] == "text/html; charset=utf-8"
    _assert_security_headers(headers)
    html = body.decode("utf-8")
    assert "municipality.css" in html
    assert "municipality.js" in html
    assert "municipality-config.js" in html
    # Only approved local internal-navigation links may use http://; no
    # external publisher or network resource URLs belong in the shell.
    import re

    urls = re.findall(r'(?:href|src)="([^"]+)"', html)
    for url in urls:
        if url.startswith("http://") or url.startswith("https://"):
            assert re.fullmatch(
                r"http://127\.0\.0\.1:(?:8765|8766|8767|8768)/.*", url
            ), url
    assert "https://" not in html

    status, headers, body = _request(server, "GET", "/municipality.css")
    assert status == 200
    assert headers["content-type"] == "text/css; charset=utf-8"
    _assert_security_headers(headers)
    assert body

    status, headers, body = _request(server, "GET", "/municipality.js")
    assert status == 200
    assert headers["content-type"] == "application/javascript; charset=utf-8"
    _assert_security_headers(headers)
    assert b"EDH_MUNICIPALITY_CONFIG" in body

    not_found = {
        "schema_version": 1,
        "error": {
            "code": "not_found",
            "message": "Risorsa non disponibile.",
        },
    }
    traversal_paths = (
        "/../etc/passwd",
        "/%2e%2e/etc/passwd",
        "/municipality.js/../index.html",
        "/index.html",
        "/web/municipality/index.html",
        "/municipality.css/",
        "/municipality-config.js/",
        "/municipality.js%2f..%2findex.html",
        f"/v1/releases/{RELEASE}/municipalities/{VINTAGE}/..",
        f"/v1/releases/{RELEASE}/municipalities/{VINTAGE}/..%2f001001",
        "/%2e%2e",
        "/municipality",
    )
    for path in traversal_paths:
        status, headers, body = _request(server, "GET", path)
        assert status == 404, path
        assert _json(body) == not_found
        assert b"root:" not in body
        assert str(bundle) not in body.decode("utf-8")

    # Send an unnormalized double-slash request target directly over TCP.
    with socket.create_connection(
        ("127.0.0.1", server.server_port), timeout=5
    ) as connection:
        connection.sendall(
            b"GET // HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\n\r\n"
        )
        raw = b""
        while True:
            chunk = connection.recv(65536)
            if not chunk:
                break
            raw += chunk
    header, raw_body = raw.split(b"\r\n\r\n", 1)
    assert int(header.split(b" ", 2)[1]) == 404
    assert _json(raw_body) == not_found


def test_config_for_safe_release_identifier(tmp_path, bundle):
    safe_release = "rel-safe_1.0-2"
    safe = tmp_path / safe_release
    shutil.copytree(bundle, safe)
    server = create_server(safe, "127.0.0.1", 0)
    thread = threading.Thread(
        target=server.serve_forever,
        kwargs={"poll_interval": 0.05},
        daemon=True,
    )
    thread.start()
    try:
        assert server.product_release == safe_release
        status, headers, body = _request(server, "GET", "/municipality-config.js")
        assert status == 200
        assert headers["content-type"] == "application/javascript; charset=utf-8"
        assert body.decode("utf-8") == (
            'window.EDH_MUNICIPALITY_CONFIG = {"product_release":"'
            + safe_release
            + '","boundary_vintage":"2026-01-01",'
            '"visibility":"internal_only","publication_state":"withheld"};'
        )
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_unsafe_release_basename_is_rejected(tmp_path, bundle):
    unsafe = tmp_path / 'release-"<&'
    shutil.copytree(bundle, unsafe)
    for factory in (
        lambda: MunicipalityQuery(unsafe),
        lambda: create_server(unsafe, "127.0.0.1", 0),
    ):
        with pytest.raises(MunicipalityQueryError) as info:
            factory()
        assert info.value.code == "invalid_bundle"
        message = str(info.value)
        assert str(tmp_path) not in message
        assert "/home/" not in message


def test_unexpected_errors_are_generic_500(api_server, monkeypatch):
    server = api_server

    def boom(*args, **kwargs):
        raise RuntimeError("SECRET /home/private/path")

    monkeypatch.setattr(server.query, "search_municipalities", boom)
    status, headers, body = _request(
        server, "GET", f"/v1/releases/{RELEASE}/municipalities"
    )
    assert status == 500
    _assert_security_headers(headers)
    assert _json(body) == {
        "schema_version": 1,
        "error": {"code": "internal_error", "message": "Errore interno."},
    }
    text = body.decode("utf-8")
    assert "SECRET" not in text
    assert "/home/private" not in text
    assert "Traceback" not in text


def _repo_file_snapshot(repo_root):
    snapshot = {}
    for relative in ("src/edh", "web", "decisions"):
        root = repo_root / relative
        if not root.exists():
            continue
        for path in sorted(root.rglob("*")):
            if "__pycache__" in path.parts or ".pytest_cache" in path.parts:
                continue
            if "web/municipality" in path.as_posix():
                continue
            if path.is_file():
                info = path.stat()
                snapshot[str(path)] = (info.st_size, info.st_mtime_ns)
    return snapshot


def test_bundle_unchanged_repo_untouched_and_api_deterministic(tmp_path, bundle):
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    bundle_dir = bundle.resolve()
    before_bundle = {
        path.name: (path.read_bytes(), path.stat().st_mtime_ns)
        for path in bundle_dir.iterdir()
    }
    before_repo = _repo_file_snapshot(Path(repo_root))

    servers = []
    threads = []
    for _ in range(2):
        server = create_server(bundle, "127.0.0.1", 0)
        thread = threading.Thread(
            target=server.serve_forever,
            kwargs={"poll_interval": 0.05},
            daemon=True,
        )
        thread.start()
        servers.append(server)
        threads.append(thread)

    paths = (
        f"/v1/releases/{RELEASE}/municipalities?q=roma&limit=1",
        f"/v1/releases/{RELEASE}/municipalities/{VINTAGE}/001001",
        f"/v1/releases/{RELEASE}/municipalities/{VINTAGE}/001001/geometry",
        f"/v1/releases/{RELEASE}/waste/aggregates?limit=1",
        f"/v1/releases/{RELEASE}/waste/summary",
        "/municipality-config.js",
        "/",
        "/municipality.css",
        "/municipality.js",
        "/nope",
        f"/v1/releases/{RELEASE}/municipalities?limit=0",
    )
    results = []
    try:
        for server in servers:
            server_results = []
            for path in paths:
                status, headers, body = _request(server, "GET", path)
                server_results.append((status, body))
                text = body.decode("utf-8", errors="replace")
                assert str(tmp_path) not in text
                assert str(bundle_dir) not in text
                assert repo_root not in text
                assert "/home/" not in text
                assert "Traceback" not in text
            results.append(server_results)
    finally:
        for server, thread in zip(servers, threads):
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    assert results[0] == results[1]

    after_bundle = {
        path.name: (path.read_bytes(), path.stat().st_mtime_ns)
        for path in bundle_dir.iterdir()
    }
    assert after_bundle == before_bundle
    assert set(after_bundle) == {
        "manifest.json",
        "counts.json",
        "boundaries.parquet",
        "land.parquet",
        "waste.parquet",
    }
    after_repo = _repo_file_snapshot(Path(repo_root))
    assert after_repo == before_repo
    assert not list(bundle_dir.parent.glob(".staging-*"))
    assert not list(bundle_dir.glob("*.tmp"))
