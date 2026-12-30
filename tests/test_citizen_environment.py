import csv
import hashlib
import json
import zipfile
from datetime import date, timedelta
from pathlib import Path
from xml.sax.saxutils import escape

import pytest

from edh.citizen_build import CitizenBuildError, canonical_json_bytes
from edh.citizen_environment import (
    EEA_POLLUTANTS,
    MOSAICO_CLASSES,
    PFAS_PARAMETERS,
    RIVERS_PARAMETERS,
    WATER_STATUS_LEGEND,
    _FVG_WATER_COLUMNS,
    _LOMBARDIA_COLUMNS,
    build_eea_air,
    build_efsa_dashboard,
    build_fvg_air,
    build_fvg_water,
    build_lombardia_water,
    build_mosaico,
    build_puglia_air,
    build_puglia_drinking_water,
    build_veneto_pesticides,
    build_veneto_pfas,
    classify_lombardia_result,
    classify_pfas_result,
    classify_puglia_drinking_result,
    classify_water_result,
    extract_zip_member,
    load_vocab,
    materialize_ods_csv,
    parse_decimal_flexible,
    parse_ods_rows,
    transform_points,
    verify_snapshot,
    visualization_classes,
    visualization_classes_from_breaks,
    _normalize_source_flag,
)


def _write_snapshot(root, dataset_id, snapshot_id, filename, content):
    snapshot = root / "raw" / dataset_id / snapshot_id
    snapshot.mkdir(parents=True)
    (snapshot / filename).write_bytes(content)
    manifest = {
        "filename": filename,
        "sha256": hashlib.sha256(content).hexdigest(),
    }
    (snapshot / "manifest.json").write_text(
        json.dumps(manifest), encoding="utf-8"
    )
    return snapshot


def test_verify_snapshot_hash_discovery_and_mismatch(tmp_path):
    content = b"raw-bytes"
    snapshot_id = "a" * 64
    snapshot = _write_snapshot(
        tmp_path, "demo-dataset", snapshot_id, "raw.csv", content
    )
    info = verify_snapshot(tmp_path, "demo-dataset", snapshot_id)
    assert info["snapshot_id"] == snapshot_id
    assert info["path"] == snapshot / "raw.csv"
    assert info["sha256"] == hashlib.sha256(content).hexdigest()
    discovered = verify_snapshot(tmp_path, "demo-dataset")
    assert discovered["directory"] == snapshot

    (snapshot / "raw.csv").write_bytes(b"tampered")
    with pytest.raises(CitizenBuildError, match="sha256 mismatch"):
        verify_snapshot(tmp_path, "demo-dataset", snapshot_id)

    with pytest.raises(CitizenBuildError, match="missing"):
        verify_snapshot(tmp_path, "missing-dataset", snapshot_id)
    with pytest.raises(CitizenBuildError, match="pinned snapshot"):
        verify_snapshot(tmp_path, "demo-dataset", "b" * 64)

    second = tmp_path / "raw" / "demo-dataset" / ("c" * 64)
    second.mkdir()
    with pytest.raises(CitizenBuildError, match="exactly one snapshot"):
        verify_snapshot(tmp_path, "demo-dataset")


def test_extract_zip_member_writes_only_to_destination(tmp_path):
    source = tmp_path / "source.zip"
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("nested/member.csv", b"a,b\n1,2\n")
    destination = tmp_path / "temp"
    destination.mkdir()
    extracted = extract_zip_member(source, "nested/member.csv", destination)
    assert extracted.parent == destination
    assert extracted.read_bytes() == b"a,b\n1,2\n"
    with pytest.raises(CitizenBuildError, match="lacks member"):
        extract_zip_member(source, "nested/other.csv", destination)


def test_parse_ods_rows_and_materialize(tmp_path):
    content_xml = """<?xml version="1.0" encoding="UTF-8"?>
<office:document-content
 xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
 xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0"
 xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0">
 <office:body><office:spreadsheet>
  <table:table table:name="Sheet1">
   <table:table-row>
    <table:table-cell office:string-value="Col A"/>
    <table:table-cell office:string-value="Col B"/>
    <table:table-cell table:number-columns-repeated="2" office:string-value=""/>
   </table:table-row>
   <table:table-row>
    <table:table-cell office:value="1.5"/>
    <table:table-cell office:date-value="2024-01-02"/>
    <table:table-cell><text:p>hello</text:p></table:table-cell>
   </table:table-row>
   <table:table-row>
    <table:table-cell office:string-value=""/>
   </table:table-row>
   <table:table-row table:number-rows-repeated="2">
    <table:table-cell office:string-value="x"/>
    <table:table-cell office:string-value="y"/>
   </table:table-row>
  </table:table>
 </office:spreadsheet></office:body>
</office:document-content>
"""
    ods = tmp_path / "tiny.ods"
    with zipfile.ZipFile(ods, "w") as archive:
        archive.writestr("content.xml", content_xml)
    rows = parse_ods_rows(ods)
    assert rows[0] == ["Col A", "Col B"]
    assert rows[1] == ["1.5", "2024-01-02", "hello"]
    assert rows[2:] == [["x", "y"], ["x", "y"]]

    materialized = materialize_ods_csv(rows, tmp_path / "tiny.csv")
    with materialized.open(encoding="utf-8", newline="") as handle:
        parsed = list(csv.reader(handle))
    assert parsed[0] == ["Col A", "Col B", "column_3"]
    assert parsed[1] == ["1.5", "2024-01-02", "hello"]
    assert len(parsed) == 4

    with pytest.raises(CitizenBuildError, match="no content"):
        bad = tmp_path / "bad.ods"
        with zipfile.ZipFile(bad, "w") as archive:
            archive.writestr("other.xml", "<x/>")
        parse_ods_rows(bad)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("0.22", ("numeric", 0.22, None)),
        ("31.", ("numeric", 31.0, None)),
        ("< LOQ", ("below_loq", None, None)),
        ("<0.01", ("below_loq", None, 0.01)),
        ("(-)", ("not_determined", None, None)),
        ("", ("missing", None, None)),
        (None, ("missing", None, None)),
        ("ne", ("other_text", None, None)),
    ],
)
def test_classify_pfas_result(raw, expected):
    assert classify_pfas_result(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("<0.01", ("below_loq", None, 0.01)),
        ("<1", ("below_loq", None, 1.0)),
        ("2.169.034", ("other_text", None, None)),
        ("0", ("numeric", 0.0, None)),
        ("< LOQ", ("below_loq", None, None)),
        ("(-)", ("not_determined", None, None)),
        ("ne", ("other_text", None, None)),
        (None, ("missing", None, None)),
    ],
)
def test_classify_water_result(raw, expected):
    assert classify_water_result(raw) == expected


def test_classify_lombardia_and_puglia_results_and_flags():
    assert classify_lombardia_result("<0.01", "<", "0.01") == (
        "below_loq", None, 0.01
    )
    assert classify_lombardia_result("0.5", "<", "0.25") == (
        "below_loq", None, 0.25
    )
    assert classify_lombardia_result("6", None, "6") == (
        "numeric", 6.0, None
    )
    assert classify_lombardia_result("nv", None, None) == (
        "other_text", None, None
    )
    assert classify_lombardia_result("", None, None) == (
        "missing", None, None
    )
    assert classify_lombardia_result("1e3", None, None) == (
        "other_text", None, None
    )

    assert classify_puglia_drinking_result("8,2") == (
        "numeric", 8.2, None
    )
    assert classify_puglia_drinking_result("< 0,030") == (
        "below_limit", None, 0.03
    )
    assert classify_puglia_drinking_result("Accettabile") == (
        "qualitative", None, None
    )
    assert classify_puglia_drinking_result(">3000") == (
        "qualitative", None, None
    )
    assert classify_puglia_drinking_result("NULL") == (
        "missing", None, None
    )
    assert parse_decimal_flexible("1.234,56") is None
    assert parse_decimal_flexible(" 590 ") == 590.0

    assert _normalize_source_flag("True") is True
    assert _normalize_source_flag("Vero") is True
    assert _normalize_source_flag("False") is False
    assert _normalize_source_flag("Falso") is False
    assert _normalize_source_flag(" Vero ") is True


def test_visualization_classes_are_quantile_display_classes():
    classes = visualization_classes([0, 1, 2, 3, 4, 5, 6, 7, 8, 9])
    assert len(classes) == 5
    assert len({item["color"] for item in classes}) == 5
    bounds = [(item["min"], item["max"]) for item in classes]
    assert bounds[0][0] == 0.0
    assert bounds[-1][1] == 9.0
    assert all(
        bounds[index][1] <= bounds[index + 1][0] + 1e-9
        for index in range(4)
    )
    for item in classes:
        assert set(item) == {"min", "max", "label", "color"}
        assert item["label"]
    assert [item["label"] for item in classes] == [
        "≤ 0,9",
        "0,9–4,5",
        "4,5–8,1",
        "8,1–8,91",
        "> 8,91",
    ]
    expected_example = visualization_classes_from_breaks(
        0.04, 32966, [0.54, 17.2, 50, 81.4]
    )
    assert [item["label"] for item in expected_example] == [
        "≤ 0,54",
        "0,54–17,2",
        "17,2–50",
        "50–81,4",
        "> 81,4",
    ]
    for item in expected_example:
        assert "." not in item["label"]
    assert visualization_classes([]) == []
    assert visualization_classes_from_breaks(
        0, 9, [1, 3, 7, 8]
    ) == visualization_classes_from_breaks(0, 9, [1, 3, 7, 8])
    equal_classes = visualization_classes_from_breaks(0, 0, [0, 0, 0, 0])
    assert equal_classes[4]["max"] == 0.0
    assert equal_classes[0]["label"] == "≤ 0"
    assert equal_classes[-1]["label"] == "> 0"
    assert WATER_STATUS_LEGEND[0]["id"] == "numeric"
    assert WATER_STATUS_LEGEND[0]["color"] == "#1d5f8a"
    assert [item["color"] for item in MOSAICO_CLASSES] == [
        "#6d4c8f",
        "#c47f2c",
        "#3f7f7a",
        "#4f78a8",
        "#6b7280",
    ]
    assert EEA_POLLUTANTS[0]["id"] == "no2"


def test_transform_points_epsg3003_to_wgs84():
    pytest.importorskip("pyproj")
    lon, lat = transform_points(
        [(1647659.753, 5057660.386)], "EPSG:3003"
    )[0]
    assert abs(lon - 10.8949) < 0.001
    assert abs(lat - 45.6566) < 0.001


def test_build_eea_air_synthetic_parquet_series(tmp_path):
    duckdb = pytest.importorskip("duckdb")
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    parquet = tmp_path / "data.parquet"
    database = duckdb.connect(":memory:")
    try:
        database.execute(
            "CREATE TABLE eea (Samplingpoint VARCHAR, Pollutant INTEGER, "
            "\"Start\" TIMESTAMP, \"End\" TIMESTAMP, "
            "Value DECIMAL(38,18), Unit VARCHAR, AggType VARCHAR, "
            "Validity INTEGER, Verification INTEGER, ResultTime TIMESTAMP, "
            "DataCapture DECIMAL(38,18), FkObservationLog VARCHAR)"
        )
        database.execute(
            "INSERT INTO eea SELECT "
            "'IT/SPO.IT0001A_8_chemi_2000-01-01_00:00:00', 8, "
            "TIMESTAMP '2024-01-01 00:00:00' + INTERVAL (i) HOUR, "
            "TIMESTAMP '2024-01-01 01:00:00' + INTERVAL (i) HOUR, "
            "CASE WHEN i = 5 THEN -9999 WHEN i = 6 THEN -2.5 "
            "ELSE 12.34567 END, "
            "'ug.m-3', 'hour', CASE WHEN i = 5 THEN -99 ELSE 1 END, 1, "
            "TIMESTAMP '2025-01-01 00:00:00', NULL, 'x' "
            "FROM range(744) t(i)"
        )
        database.execute(
            "INSERT INTO eea VALUES ("
            "'IT/SPO.IT9999A_8_chemi_2000-01-01_00:00:00', 8, "
            "TIMESTAMP '2024-01-02 00:00:00', "
            "TIMESTAMP '2024-01-02 01:00:00', 5.0, 'ug.m-3', 'hour', 1, 1, "
            "TIMESTAMP '2025-01-01 00:00:00', NULL, 'y')"
        )
        database.execute(
            "INSERT INTO eea VALUES ("
            "'IT/SPO.IT0001A_8_chemi_2000-01-01_00:00:00', 8, "
            "TIMESTAMP '2024-01-01 10:00:00', "
            "TIMESTAMP '2024-01-01 11:00:00', 12.34567, 'ug.m-3', 'hour', "
            "1, 1, TIMESTAMP '2025-01-01 00:00:00', NULL, 'dup')"
        )
        database.execute(
            "COPY eea TO " + repr(str(parquet)) + " (FORMAT PARQUET)"
        )
    finally:
        database.close()

    zip_path = tmp_path / "eea.zip"
    with zipfile.ZipFile(zip_path, "w") as archive:
        archive.write(parquet, "E1a/data.parquet")
    registry_csv = tmp_path / "registry.csv"
    with registry_csv.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow([
            "AirQualityStation", "Longitude", "Latitude", "Altitude",
            "AirQualityStationType", "AirQualityStationArea", "COD_RIP",
            "COD_REG", "COD_PROV", "COD_CM", "COD_UTS", "PRO_COM",
            "PRO_COM_T", "COMUNE", "Area comune",
        ])
        writer.writerow([
            "STA.IT0001A", "10.5", "44.2", "37", "background", "urban",
            "3", "9", "49", "0", "49", "49012", "049012", "Alpha", "1",
        ])

    result = build_eea_air({
        "eea-air-quality-it-2024-01": {"path": zip_path},
        "grins-aqclim-station-registry": {"path": registry_csv},
    }, scratch)
    geo = result["files"]["aria_eea.geojson"]
    assert len(geo["features"]) == 1
    props = geo["features"][0]["properties"]
    assert props["code"] == "IT0001A"
    assert props["source_id"] == "STA.IT0001A"
    assert props["crosswalk"] == "station_code_candidate"
    assert props["coordinate_uncertainty"] == "candidate_crosswalk"
    assert props["altitude"] == 37.0
    quality = result["layer"]["quality"]
    assert "-9999 è una sentinella esclusa" in result["layer"]["caveat"]
    assert "incrocio candidato per codice stazione" in result["layer"]["caveat"]
    assert quality["raw_rows"] == 746
    assert quality["stations_eea"] == 2
    assert quality["stations_matched"] == 1
    assert quality["stations_unmatched"] == 1
    assert quality["unmatched_station_codes"] == ["IT9999A"]
    assert quality["sentinel_values"] == 1
    assert quality["negative_non_sentinel"] == 1
    assert quality["verification_codes"] == [1]
    assert quality["retained_station_hours"] == 744
    assert quality["sentinel_values_retained"] == 1
    assert quality["negative_non_sentinel_retained"] == 1
    assert quality["station_hour_collisions"] == 1
    assert quality["collision_rows"] == 1
    assert quality["collision_conflict_rows"] == 0
    assert quality["collision_rule"] == (
        "righe identiche per stessa stazione-ora collassate; righe "
        "conflittuali falliscono la build"
    )
    assert quality["by_pollutant"]["no2"]["collision_rows"] == 1

    no2 = result["files"]["aria_eea_no2.json"]
    assert len(no2["times"]) == 744
    assert no2["times"][0] == "2024-01-01T00:00:00"
    assert no2["counts"] == {
        "rows": 746,
        "stations_in_file": 2,
        "stations_with_map": 1,
        "sentinel_values": 1,
        "negative_values": 1,
        "retained_station_hours": 744,
        "sentinel_values_retained": 1,
        "negative_values_retained": 1,
        "station_hour_collisions": 1,
        "collision_rows": 1,
        "collision_conflict_rows": 0,
        "collision_rule": (
            "righe identiche per stessa stazione-ora collassate; righe "
            "conflittuali falliscono la build"
        ),
    }
    assert "IT9999A" not in no2["series"]
    series = no2["series"]["IT0001A"]
    assert series["source_rows"] == 745
    assert series["n_rows"] == 744
    assert series["collision_rows"] == 1
    assert series["sentinel_count"] == 1
    assert series["validity_counts"] == {"-99": 1, "1": 743}
    assert series["v"][0] == 12.3457
    assert series["f"][0] == 1
    assert series["v"][5] is None
    assert series["f"][5] == -9999
    assert series["v"][6] == -2.5
    assert series["v"][10] == 12.3457
    assert len(no2["pollutant"]["classes"]) == 5
    assert result["counts"]["aria_eea_stations"] == 1


def _make_eea_snapshots(tmp_path, *, sentinel_hour=5, extra_rows=()):
    duckdb = pytest.importorskip("duckdb")
    parquet = tmp_path / "data.parquet"
    database = duckdb.connect(":memory:")
    try:
        database.execute(
            "CREATE TABLE eea (Samplingpoint VARCHAR, Pollutant INTEGER, "
            "\"Start\" TIMESTAMP, \"End\" TIMESTAMP, "
            "Value DECIMAL(38,18), Unit VARCHAR, AggType VARCHAR, "
            "Validity INTEGER, Verification INTEGER, ResultTime TIMESTAMP, "
            "DataCapture DECIMAL(38,18), FkObservationLog VARCHAR)"
        )
        database.execute(
            "INSERT INTO eea SELECT "
            "'IT/SPO.IT0001A_8_chemi_2000-01-01_00:00:00', 8, "
            "TIMESTAMP '2024-01-01 00:00:00' + INTERVAL (i) HOUR, "
            "TIMESTAMP '2024-01-01 01:00:00' + INTERVAL (i) HOUR, "
            "CASE WHEN i = " + str(int(sentinel_hour)) + " THEN -9999 "
            "ELSE 12.34567 END, "
            "'ug.m-3', 'hour', CASE WHEN i = "
            + str(int(sentinel_hour)) + " THEN -99 ELSE 1 END, 1, "
            "TIMESTAMP '2025-01-01 00:00:00', NULL, 'base' "
            "FROM range(744) t(i)"
        )
        for samplingpoint, start_iso, value, validity in extra_rows:
            sp_literal = "'" + samplingpoint.replace("'", "''") + "'"
            database.execute(
                "INSERT INTO eea VALUES ("
                f"{sp_literal}, 8, TIMESTAMP '{start_iso}', "
                f"TIMESTAMP '{start_iso}', {value}, 'ug.m-3', 'hour', "
                f"{int(validity)}, 1, TIMESTAMP '2025-01-01 00:00:00', "
                "NULL, 'extra')"
            )
        database.execute(
            "COPY eea TO " + repr(str(parquet)) + " (FORMAT PARQUET)"
        )
    finally:
        database.close()
    zip_path = tmp_path / "eea.zip"
    with zipfile.ZipFile(zip_path, "w") as archive:
        archive.write(parquet, "E1a/data.parquet")
    registry_csv = tmp_path / "registry.csv"
    with registry_csv.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow([
            "AirQualityStation", "Longitude", "Latitude", "Altitude",
            "AirQualityStationType", "AirQualityStationArea", "COD_RIP",
            "COD_REG", "COD_PROV", "COD_CM", "COD_UTS", "PRO_COM",
            "PRO_COM_T", "COMUNE", "Area comune",
        ])
        writer.writerow([
            "STA.IT0001A", "10.5", "44.2", "37", "background", "urban",
            "3", "9", "49", "0", "49", "49012", "049012", "Alpha", "1",
        ])
    return {
        "eea-air-quality-it-2024-01": {"path": zip_path},
        "grins-aqclim-station-registry": {"path": registry_csv},
    }


def test_build_eea_air_sentinel_duplicate_collapses(tmp_path):
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    base_sp = "IT/SPO.IT0001A_8_chemi_2000-01-01_00:00:00"
    snapshots = _make_eea_snapshots(
        tmp_path,
        sentinel_hour=5,
        extra_rows=[
            (base_sp, "2024-01-01 05:00:00", -9999, -99),
        ],
    )
    result = build_eea_air(snapshots, scratch)
    no2 = result["files"]["aria_eea_no2.json"]
    series = no2["series"]["IT0001A"]
    assert series["source_rows"] == 745
    assert series["n_rows"] == 744
    assert series["collision_rows"] == 1
    assert series["sentinel_count"] == 1
    assert series["validity_counts"] == {"-99": 1, "1": 743}
    assert series["v"][5] is None
    assert series["f"][5] == -9999
    assert len(series["v"]) == 744
    assert len(series["f"]) == 744
    assert no2["counts"]["sentinel_values"] == 2
    assert no2["counts"]["sentinel_values_retained"] == 1
    assert no2["counts"]["station_hour_collisions"] == 1
    assert no2["counts"]["collision_rows"] == 1
    assert no2["counts"]["collision_conflict_rows"] == 0
    assert "BETA" not in str(series)
    assert base_sp not in str(series)


@pytest.mark.parametrize(
    ("sentinel_hour", "extra_value"),
    [
        (5, "99.0"),
        (5, "-9999"),
        (0, "5.0"),
    ],
)
def test_build_eea_air_conflicting_station_hour_raises(
    tmp_path, sentinel_hour, extra_value
):
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    other_sp = "IT/SPO.IT0001A_8_BETA_2020-01-01_00:00:00"
    snapshots = _make_eea_snapshots(
        tmp_path,
        sentinel_hour=sentinel_hour,
        extra_rows=[
            (other_sp, "2024-01-01 00:00:00", extra_value, 1),
        ],
    )
    with pytest.raises(
        CitizenBuildError, match="station-hour conflict"
    ) as error:
        build_eea_air(snapshots, scratch)
    message = str(error.value)
    assert "IT0001A" in message
    assert "BETA" in message
    assert "2024-01-01T00:00:00" in message


def test_build_fvg_air_synthetic_dedup_flags_and_omissions(tmp_path):
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    no2_path = tmp_path / "no2.csv"
    no2_header = [
        "data_misura", "dati_insuff", "pres_superam", "attivo_dal",
        "attivo_fino_al", "parametro", "param_abbrev", "unita_misura",
        "ubicaz_att_dal", "ubicaz_att_fino_al", "ubicazione", "longitudine",
        "latitudine", "rete", "media_oraria_max", "ora_media_oraria_max",
    ]
    with no2_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(no2_header)
        writer.writerow([
            "2024-01-01T00:00:00.000", "False", "False", "", "", "NO2",
            "NO2", "ug/m3", "", "", "Stazione A", "13.1", "45.1", "Udine",
            "10", "",
        ])
        writer.writerow([
            "2024-01-01T00:00:00.000", "False", "False", "", "", "NO2",
            "NO2", "ug/m3", "", "", "Stazione A", "13.1", "45.1", "Udine",
            "10", "",
        ])
        writer.writerow([
            "2024-01-02T00:00:00.000", "Vero", "Falso", "", "", "NO2",
            "NO2", "ug/m3", "", "", "Stazione A", "13.1", "45.1", "",
            "20", "",
        ])
        writer.writerow([
            "2024-01-03T00:00:00.000", "False", "False", "", "", "NO2",
            "NO2", "ug/m3", "", "", "Stazione B", "0", "0", "Udine",
            "5", "",
        ])
        writer.writerow([
            "2024-01-04T00:00:00.000", "False", "False", "", "", "NO2",
            "NO2", "ug/m3", "", "", "Stazione D", "13.3", "45.3", "Udine",
            "30", "",
        ])
        writer.writerow([
            "2024-01-05T00:00:00.000", "False", "False", "", "", "NO2",
            "NO2", "ug/m3", "", "", "Stazione D", "0", "0", "Udine",
            "31", "",
        ])
        writer.writerow([
            "2024-01-06T00:00:00.000", "False", "False", "", "", "NO2",
            "NO2", "ug/m3", "", "", "Stazione D", "", "", "Udine",
            "32", "",
        ])
    pm10_path = tmp_path / "pm10.csv"
    pm10_header = [
        "data_misura", "dati_insuff", "pres_superam", "attivo_dal",
        "attivo_fino_al", "unita_misura", "ubicazione", "longitudine",
        "latitudine", "rete", "media_giornaliera", "geocoded_column",
    ]
    with pm10_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(pm10_header)
        writer.writerow([
            "2024-01-01T00:00:00.000", "True", "Vero", "", "", "ug/m3",
            "Stazione A", "13.1", "45.1", "Udine", "15", "",
        ])
        writer.writerow([
            "2024-01-02T00:00:00.000", "False", "False", "", "", "ug/m3",
            "Stazione C", "13.2", "45.2", "Pordenone", "8", "",
        ])

    result = build_fvg_air({
        "arpa-fvg-aria-no2": {"path": no2_path},
        "arpa-fvg-aria-pm10": {"path": pm10_path},
    }, scratch)
    geo = result["files"]["aria_fvg.geojson"]
    assert len(geo["features"]) == 3
    by_name = {
        item["properties"]["name"]: item["properties"]
        for item in geo["features"]
    }
    assert set(by_name) == {"Stazione A", "Stazione C", "Stazione D"}
    assert by_name["Stazione A"]["has_no2"] is True
    assert by_name["Stazione A"]["has_pm10"] is True
    assert by_name["Stazione C"]["has_no2"] is False
    assert by_name["Stazione D"]["has_no2"] is True
    assert by_name["Stazione D"]["has_pm10"] is False
    assert by_name["Stazione D"]["lon"] == 13.3
    assert by_name["Stazione D"]["lat"] == 45.3
    assert by_name["Stazione D"]["network"] == "Udine"
    assert by_name["Stazione A"]["network"] == "Udine"
    assert by_name["Stazione A"]["id"].startswith("fvg-")
    quality = result["layer"]["quality"]
    assert quality["omitted_no_coords"] == {"no2": 1, "pm10": 0}
    assert quality["invalid_coord_rows_dropped"] == {"no2": 3, "pm10": 0}
    assert quality["mixed_coord_stations"] == {
        "no2": ["Stazione D"], "pm10": [],
    }
    assert "righe con coordinate non valide" in result["layer"]["caveat"]
    assert "esclusa solo se nessuna riga ha coordinate valide" in (
        result["layer"]["caveat"]
    )
    no2 = result["files"]["aria_fvg_no2.json"]
    assert no2["dates"] == [
        "2024-01-01", "2024-01-02", "2024-01-03",
        "2024-01-04", "2024-01-05", "2024-01-06",
    ]
    assert no2["counts"]["raw_rows"] == 7
    assert no2["counts"]["distinct_rows"] == 6
    assert no2["counts"]["duplicate_rows"] == 1
    assert no2["counts"]["rows_used"] == 3
    assert no2["counts"]["omitted_no_coords"] == 1
    assert no2["counts"]["omitted_no_coords_names"] == ["Stazione B"]
    assert no2["counts"]["invalid_coord_rows_dropped"] == 3
    assert no2["counts"]["invalid_coord_rows_from_mixed_stations"] == 2
    assert no2["counts"]["invalid_coord_rows_omitted_stations"] == 1
    assert no2["counts"]["mixed_coord_stations"] == ["Stazione D"]
    assert no2["counts"]["mixed_coord_stations_count"] == 1
    assert no2["counts"]["stations"] == 2
    assert no2["counts"]["stations_in_file"] == 3
    station_id = by_name["Stazione A"]["id"]
    entries = no2["series"][station_id]["e"]
    assert entries[0] == [0, 10.0, False, False]
    assert entries[1] == [1, 20.0, True, False]
    station_d_id = by_name["Stazione D"]["id"]
    assert no2["series"][station_d_id]["e"] == [
        [3, 30.0, False, False]
    ]
    pm10 = result["files"]["aria_fvg_pm10.json"]
    pm10_entries = pm10["series"][station_id]["e"]
    assert pm10_entries == [[0, 15.0, True, True]]
    assert len(no2["pollutant"]["classes"]) == 5


def test_build_puglia_drinking_synthetic_dashboard(tmp_path):
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    path = tmp_path / "drinking.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow([
            "Data Campionamento", "Comune", "Punto Prelievo", "Parametro",
            "Unità di misura", "Risultato", "Esito del campionamento",
        ])
        writer.writerow([
            "1/1/2023", "Comune A", "P1", "pH", "pH", "8,2", "Conforme",
        ])
        writer.writerow([
            "2/2/2023", "Comune A", "P2", "pH", "pH", "< 0,10", "Conforme",
        ])
        writer.writerow([
            "3/3/2023", "Comune B", "P3", "Piombo", "µg/L", "Accettabile",
            "Non conforme",
        ])
        writer.writerow([
            "4/4/2023", "Comune B", "P3", "Piombo", "µg/L", "NULL",
            "NULL",
        ])
    result = build_puglia_drinking_water({
        "arpa-puglia-acque-potabili-2023": {"path": path}
    }, scratch)
    data = result["files"]["acqua_puglia_potabile.json"]
    assert data["parameter_kind"] == "drinking_water_parameter"
    assert data["totals"]["records"] == 4
    assert data["totals"]["parameters_all"] == 2
    assert data["totals"]["comuni_all"] == 2
    assert data["totals"]["sampling_points_all"] == 3
    assert data["totals"]["status_counts"] == {
        "numeric": 1, "below_limit": 1, "qualitative": 1, "missing": 1,
    }
    assert data["totals"]["outcome_counts"] == {
        "Conforme": 2, "Non conforme": 1, "missing": 1,
    }
    assert data["totals"]["monthly"] == [1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0]
    assert len(data["parameters"]) == 2
    params = {item["id"]: item for item in data["parameters"]}
    assert params["Piombo"]["status_counts"] == {
        "numeric": 0, "below_limit": 0, "qualitative": 1, "missing": 1,
    }
    assert params["Piombo"]["outcome_counts"] == {
        "Conforme": 0, "Non conforme": 1, "missing": 1,
    }
    assert params["Piombo"]["comuni"][0]["name"] == "Comune B"
    assert data["status_labels"]["below_limit"]
    assert data["status_labels"]["missing"] == "Senza risultato"
    assert set(data["status_labels"]) == {
        "numeric", "below_limit", "qualitative", "missing",
    }
    assert result["layer"]["kind"] == "non_geo_dashboard"
    assert result["layer"]["data_file"] == "acqua_puglia_potabile.json"
    assert "geometry_file" not in result["layer"]
    metrics = {
        item["id"]: item["label"]
        for item in result["layer"]["dashboard"]["metrics"]
    }
    assert metrics["below_limit"] == "Sotto limite (< ...)"
    assert result["layer"]["caveat"] == (
        "I conteggi sono record di analisi 2023, non tassi di conformità né "
        "giudizi sanitari. Nessuna coordinata geografica: il livello non "
        "aggiunge dati alla mappa. Le risorse 2024/2025 senza risultati "
        "analitici sono escluse."
    )
    assert data["parameter_kind"] in {"drinking_water_parameter"}
    # Deterministic canonical serialization is valid JSON.
    assert json.loads(canonical_json_bytes(data).decode("utf-8")) == data


def test_load_vocab_and_build_efsa_dashboard_synthetic(tmp_path):
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    vocab_path = tmp_path / "vocab.json"
    vocab_document = {
        "schema_version": 1,
        "ssd2": {
            "param": {"P1": "Lead (Pb)", "P2": "Unmapped contaminant"},
            "unit": {"G061A": "Milligram/kilogram"},
        },
        "foodex": {"terms": {"F1": "Apples"}},
        "provenance": {
            "ssd2": {"title": "SSD2", "license": "CC BY 4.0",
                     "retrieved_at": "2026-12-29"},
            "foodex": {"title": "FoodEx2", "license": "not declared",
                       "retrieved_at": "2026-12-29"},
        },
    }
    vocab_path.write_text(json.dumps(vocab_document), encoding="utf-8")
    vocab = load_vocab(vocab_path)
    assert vocab["sha256"] == hashlib.sha256(
        vocab_path.read_bytes()
    ).hexdigest()
    assert vocab["param"]["P1"] == "Lead (Pb)"
    assert load_vocab(None)["sha256"] is None
    with pytest.raises(CitizenBuildError):
        load_vocab(tmp_path / "missing.json")

    csv_path = tmp_path / "efsa.csv"
    csv_path.write_text(
        "paramCode.base.param,anMatCode.base.building,resType,resUnit,sampM\n"
        "P1,F1,VAL,G061A,1\n"
        "P1,F1,LOQ,G061A,2\n"
        "P2,F2,VAL,G061A,1\n",
        encoding="utf-8",
    )
    zip_path = tmp_path / "efsa.zip"
    with zipfile.ZipFile(zip_path, "w") as archive:
        archive.write(csv_path, "OCC_CHEMMON2025_IT_2024.CSV")
    result = build_efsa_dashboard({
        "efsa-chemical-contaminants-it-2024": {"path": zip_path}
    }, scratch, vocab, kind="chemicals")
    data = result["files"]["cibo_efsa_chimici.json"]
    assert data["dataset_id"] == "efsa-chemical-contaminants-it-2024"
    assert data["parameter_kind"] == "contaminant"
    assert data["totals"]["records"] == 3
    assert data["totals"]["parameters_all"] == 2
    assert data["totals"]["food_codes_all"] == 2
    assert data["totals"]["status_counts"] == {"LOQ": 1, "VAL": 2}
    assert data["totals"]["monthly"][0] == 2
    assert data["totals"]["monthly"][1] == 1
    params = {item["code"]: item for item in data["parameters"]}
    assert params["P1"]["label"] == "Lead (Pb)"
    assert params["P1"]["label_it"] == "Piombo (Pb)"
    assert "label_it" not in params["P2"]
    assert params["P1"]["status_counts"] == {"LOQ": 1, "VAL": 1}
    assert params["P1"]["units"] == [
        {"code": "G061A", "label": "Milligram/kilogram", "count": 2}
    ]
    assert params["P1"]["food_categories"] == [{
        "code": "F1",
        "label": "Apples",
        "label_it": "Mele",
        "records": 2,
        "status_counts": {"LOQ": 1, "VAL": 1},
    }]
    assert params["P2"]["label"] == "Unmapped contaminant"
    assert data["mapping"]["vocab_sha256"] == vocab["sha256"]
    assert data["status_labels"]["VAL"]
    assert result["layer"]["kind"] == "non_geo_dashboard"
    assert result["layer"]["dashboard"]["metrics"][0]["id"] == "records"
    chemical_caveat = result["layer"]["caveat"]
    assert chemical_caveat == (
        "Solo conteggi di risultati analitici EFSA 2024: nessuna "
        "concentrazione, esposizione, rischio o conformità è derivata. "
        "Etichette di alimenti e contaminanti da vocabolari interni non "
        "verificati sulla release 2024; uso interno."
    )
    for jargon in ("resVal", "resLOQ", "label_it", "FoodEx2", "SSD2"):
        assert jargon not in chemical_caveat
    assert result["layer"]["dashboard"]["notes"] == data["quality"]["notes"]
    assert any("resVal" in note for note in data["quality"]["notes"])

    zip_pesticides = tmp_path / "efsa-pesticides.zip"
    with zipfile.ZipFile(zip_pesticides, "w") as archive:
        archive.write(
            csv_path, "MOPER_ALL_DATA_SSD2__2024_IT.CSV"
        )
    result_pesticides = build_efsa_dashboard({
        "efsa-pesticides-it": {"path": zip_pesticides}
    }, scratch, vocab, kind="pesticides")
    pesticide_caveat = result_pesticides["layer"]["caveat"]
    assert pesticide_caveat == (
        "Solo conteggi di risultati analitici EFSA 2024; nessuna prevalenza, "
        "conformità, esposizione o rischio; etichette da vocabolari interni "
        "non verificati sulla release 2024; solo 2024."
    )
    for jargon in ("resVal", "resLOQ", "label_it", "FoodEx2", "SSD2"):
        assert jargon not in pesticide_caveat


# ----------------------------------------------------------------------
# Minimal synthetic regressions for the remaining v2 builders (F5)
# ----------------------------------------------------------------------
def _write_ods_zip(path, rows):
    table_rows = []
    for row in rows:
        cells = "".join(
            '<table:table-cell office:string-value="'
            + escape(str(value), {'"': '&quot;'})
            + '"/>'
            for value in row
        )
        table_rows.append(f"<table:table-row>{cells}</table:table-row>")
    content = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<office:document-content '
        'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
        'xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" '
        'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0">'
        "<office:body><office:spreadsheet>"
        '<table:table table:name="Sheet1">'
        + "".join(table_rows)
        + "</table:table></office:spreadsheet></office:body>"
        "</office:document-content>"
    )
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("content.xml", content)


def test_build_puglia_air_synthetic_duplicates_missing_and_dates(tmp_path):
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    headers = [
        "data_di_misurazione", "id_station", "denominazione", "comune",
        "provincia", "Longitude", "Latitude", "tipologia_di_area",
        "tipologia_di_stazione", "rete", "interesse_rete",
        "inquinante_misurato", "valore_inquinante_misurato", "limite",
        "unita_misura", "superamenti", "indice_qualita", "classe_qualita",
    ]

    def base_row(day, value):
        return [
            day, "1", "Stazione Uno", "Comune Uno", "Bari", "16.0",
            "41.0", "Urbana", "Fondo", "RRQA", "PUBBLICO", "NO2", value,
            "200", "µg/m³", "0", "1", "Buona",
        ]

    rows_by_month = {month: [] for month in range(1, 13)}
    year_rows = []
    start = date(2023, 1, 1)
    for offset in range(365):
        current = start + timedelta(days=offset)
        row = base_row(current.isoformat(), "10.5")
        year_rows.append((current, row))
        rows_by_month[current.month].append(row)
    # Exact duplicate of 2023-01-02 (disclosed, not double weighted).
    rows_by_month[1].append(list(base_row("2023-01-02", "10.5")))
    # Distinct row with missing value on 2023-01-03 (skipped from series).
    rows_by_month[1].append(list(base_row("2023-01-03", "null")))

    snapshots = {}
    for month in range(1, 13):
        path = tmp_path / f"aria_2023_{month:02d}.csv"
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(headers)
            writer.writerows(rows_by_month[month])
        snapshots[f"arpa-puglia-qualita-aria-2023-{month:02d}"] = {
            "path": path
        }

    result = build_puglia_air(snapshots, scratch)
    geo = result["files"]["aria_puglia.geojson"]
    assert len(geo["features"]) == 1
    props = geo["features"][0]["properties"]
    assert props["id"] == "1"
    assert props["name"] == "Stazione Uno"
    assert props["area_type"] == "Urbana"
    assert props["station_type"] == "Fondo"
    assert props["network"] == "RRQA"
    no2 = result["files"]["aria_puglia_no2.json"]
    assert len(no2["dates"]) == 365
    assert no2["dates"][0] == "2023-01-01"
    assert no2["dates"][-1] == "2023-12-31"
    assert no2["counts"] == {
        "raw_rows": 367,
        "distinct_rows": 366,
        "duplicate_rows": 1,
        "rows_used": 365,
        "missing_values": 1,
        "raw_missing_values": 1,
        "stations": 1,
        "dates": 365,
    }
    entries = no2["series"]["1"]["e"]
    assert len(entries) == 365
    assert entries[0] == [0, 10.5]
    assert entries[1] == [1, 10.5]
    assert sum(1 for entry in entries if entry[0] == 1) == 1
    assert all(entry[2:] == [] for entry in entries)
    layer_quality = result["layer"]["quality"]
    assert layer_quality["raw_rows"] == 367
    assert layer_quality["distinct_rows"] == 366
    assert layer_quality["duplicate_rows"] == 1
    assert layer_quality["stations"] == 1
    assert layer_quality["dates"] == 365
    assert len(layer_quality["by_month"]) == 12
    assert sum(item["raw_rows"] for item in layer_quality["by_month"]) == 367
    assert sum(
        item["duplicate_rows"] for item in layer_quality["by_month"]
    ) == 1
    # Excluded source fields are not projected into UI data files.
    serialized = json.dumps(no2, ensure_ascii=False)
    for excluded in (
        "limite", "superamenti", "indice_qualita", "classe_qualita",
    ):
        assert excluded not in serialized
    assert len(no2["pollutant"]["classes"]) == 5


def test_build_mosaico_synthetic_transform_flags_and_duplicate_ids(tmp_path):
    pytest.importorskip("pyproj")
    scratch = tmp_path / "scratch"
    scratch.mkdir()

    def props(**overrides):
        base = {
            "Identificativo_Nazionale_del_procedimento": "IT10TR055032000001",
            "Codice_Regionale": "TR012",
            "Regione_del_Comune_Principale": "Umbria",
            "Provincia_del_Comune_Principale": "Terni",
            "Nome_comune": "Terni",
            "Codice_Comune_Principale": "055032",
            "Codice_primo_Comune_secondario": None,
            "Codice_secondo_Comune_secondario": None,
            "Autorità_competente": "Regione",
            "ARPA_APPA_competente": "ARPA Umbria",
            "Data_di_attivazione": "31/12/2018 00:00:00 (UTC)",
            "Stato_corrente_procedimento": "Caratterizzazione conclusa",
            "Tipo_corrente_procedimento": "DLgs 152/06 ordinaria",
            "Stato_corrente_contaminazione": "Contaminato",
            "Sito_orfano": "Finanziato",
            "Tipo_soggetto_corrente": "Pubblico",
            "Identificativo_procedimento": "10_TR012",
            "Ruolo_soggetto_corrente": "Proprietario",
            "Motivo_inserimento": "DLgs 152/06 Art.242",
            "Codice_SIN_attuale": "NO_SIN",
            "Coordinate_convenzionali": "SI",
            "OBJECTID": 1,
        }
        base.update(overrides)
        return base

    def feature(properties, coordinates):
        return {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": coordinates},
            "properties": properties,
        }

    geojson = {
        "type": "FeatureCollection",
        "crs": {"type": "name", "properties": {"name": "EPSG:32632"}},
        "features": [
            feature(
                props(
                    OBJECTID=2,
                    Identificativo_procedimento="10_TR012_A",
                    **{"Codice_primo_Comune_secondario": "055032"},
                ),
                [796850.0331, 4718515.5019, 0],
            ),
            feature(
                props(
                    OBJECTID=1,
                    Identificativo_Nazionale_del_procedimento="IT10TR055032000001",
                    Identificativo_procedimento="10_TR012_B",
                    **{
                        "Data_di_attivazione": "01/01/1970 00:00:00 (UTC)",
                        "Stato_corrente_contaminazione": "Non contaminato",
                        "Coordinate_convenzionali": "NO",
                    },
                ),
                [796000.0, 4718000.0, 0],
            ),
            feature(
                props(
                    OBJECTID=3,
                    Identificativo_Nazionale_del_procedimento="IT10TR055032000002",
                    Identificativo_procedimento="10_TR013",
                    Regione_del_Comune_Principale="Lazio",
                    **{
                        "Data_di_attivazione": "13/07/2004 00:00:00 (UTC)",
                        "Stato_corrente_contaminazione": (
                            "Potenzialmente contaminato"
                        ),
                        "Coordinate_convenzionali": "NO",
                    },
                ),
                [797000.5, 4718500.25, 0],
            ),
        ],
    }
    path = tmp_path / "mosaico.geojson"
    path.write_text(json.dumps(geojson), encoding="utf-8")
    result = build_mosaico(
        {"ispra-mosaico": {"path": path}}, scratch
    )
    geo = result["files"]["mosaico.geojson"]
    assert len(geo["features"]) == 3
    assert [
        item["properties"]["objectid"] for item in geo["features"]
    ] == [1, 2, 3]
    first, second, third = geo["features"]
    assert first["properties"]["activation_date"] == "1970-01-01"
    assert first["properties"]["activation_date_epoch_1970"] is True
    assert first["properties"]["activation_date_raw"] == (
        "01/01/1970 00:00:00 (UTC)"
    )
    assert first["properties"]["conventional_coordinates"] is False
    assert first["properties"]["municipality_match"] == "unknown"
    assert first["properties"]["outside_municipality"] is False
    assert first["properties"]["coordinate_uncertainty"] == (
        "unknown_municipality_geometry"
    )
    assert second["properties"]["activation_date"] == "2018-12-31"
    assert second["properties"]["activation_date_epoch_1970"] is False
    assert second["properties"]["conventional_coordinates"] is True
    assert second["properties"]["municipality_match"] == "unknown"
    assert second["properties"]["outside_municipality"] is False
    assert second["properties"]["coordinate_uncertainty"] == "conventional"
    assert second["properties"]["secondary_municipality_codes"] == "055032"
    assert third["properties"]["secondary_municipality_codes"] == ""
    assert third["properties"]["municipality_match"] == "unknown"
    assert third["properties"]["coordinate_uncertainty"] == (
        "unknown_municipality_geometry"
    )
    assert second["properties"]["municipality"] == "Terni"
    assert second["properties"]["procedure_status"] == (
        "Caratterizzazione conclusa"
    )
    lon, lat = second["geometry"]["coordinates"]
    assert 12.0 < lon < 13.0
    assert 42.0 < lat < 43.0
    assert round(lon, 6) == lon and round(lat, 6) == lat
    data = result["files"]["mosaico.json"]
    assert data["source_crs"] == "EPSG:32632"
    assert data["counts"]["features"] == 3
    assert data["counts"]["distinct_national_ids"] == 2
    assert data["counts"]["by_contamination_status"] == {
        "Contaminato": 1,
        "Non contaminato": 1,
        "Potenzialmente contaminato": 1,
    }
    assert data["counts"]["by_region"] == {"Lazio": 1, "Umbria": 2}
    assert data["counts"]["conventional_coordinates"] == 1
    assert data["counts"]["epoch_1970_dates"] == 1
    assert data["counts"]["municipality_match"] == {
        "inside": 0, "outside": 0, "unknown": 3,
    }
    assert data["counts"]["outside_municipality"] == 0
    assert data["counts"]["municipality_geometry_unavailable"] == 3
    assert data["counts"]["coordinate_uncertainty"] == {
        "none": 0,
        "conventional": 1,
        "outside_municipality": 0,
        "conventional_outside_municipality": 0,
        "unknown_municipality_geometry": 2,
    }
    assert data["quality"]["duplicate_id_rows"] == 2
    assert data["quality"]["duplicate_id_groups"] == 1
    assert data["quality"]["municipality_match"] == {
        "inside": 0, "outside": 0, "unknown": 3,
    }
    assert data["quality"]["outside_municipality"] == 0
    assert data["quality"]["municipality_geometry_unavailable"] == 3
    assert data["quality"]["coordinate_uncertainty"] == (
        data["counts"]["coordinate_uncertainty"]
    )
    assert result["layer"]["kind"] == "mosaico_points"
    assert len(result["layer"]["classes"]) == 5
    assert result["layer"]["quality"]["features"] == 3
    assert "point-in-polygon" in result["layer"]["description"]
    assert "1.262" in result["layer"]["caveat"]
    assert "in parte incerte" in result["layer"]["caveat_short"]
    assert any(
        "1.262 record fuori dal comune indicato" in item
        for item in result["layer"]["limitations"]
    )


def test_build_mosaico_municipality_match_uncertainty_and_no_coordinate_change(
    tmp_path,
):
    pytest.importorskip("pyproj")
    pytest.importorskip("shapely")
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    from pyproj import Transformer

    to_utm = Transformer.from_crs("EPSG:4326", "EPSG:32632", always_xy=True)

    def props(**overrides):
        base = {
            "Identificativo_Nazionale_del_procedimento": (
                "IT10TR055032000001"
            ),
            "Codice_Regionale": "TR012",
            "Regione_del_Comune_Principale": "Umbria",
            "Provincia_del_Comune_Principale": "Terni",
            "Nome_comune": "Terni",
            "Codice_Comune_Principale": "055032",
            "Codice_primo_Comune_secondario": None,
            "Codice_secondo_Comune_secondario": None,
            "Autorità_competente": "Regione",
            "ARPA_APPA_competente": "ARPA Umbria",
            "Data_di_attivazione": "31/12/2018 00:00:00 (UTC)",
            "Stato_corrente_procedimento": "Caratterizzazione conclusa",
            "Tipo_corrente_procedimento": "DLgs 152/06 ordinaria",
            "Stato_corrente_contaminazione": "Contaminato",
            "Sito_orfano": "Finanziato",
            "Tipo_soggetto_corrente": "Pubblico",
            "Identificativo_procedimento": "10_TR012",
            "Ruolo_soggetto_corrente": "Proprietario",
            "Motivo_inserimento": "DLgs 152/06 Art.242",
            "Codice_SIN_attuale": "NO_SIN",
            "Coordinate_convenzionali": "NO",
            "OBJECTID": 1,
        }
        base.update(overrides)
        return base

    def feature(object_id, lon, lat, **overrides):
        x, y = to_utm.transform(lon, lat)
        coordinates = [x, y, 0]
        properties = props(
            OBJECTID=object_id,
            Identificativo_procedimento=f"10_TR012_{object_id}",
            **overrides,
        )
        raw_points[object_id] = (x, y)
        return {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": coordinates},
            "properties": properties,
        }

    raw_points = {}
    geojson = {
        "type": "FeatureCollection",
        "crs": {"type": "name", "properties": {"name": "EPSG:32632"}},
        "features": [
            # inside primary municipality, not conventional
            feature(1, 12.5, 42.5),
            # inside primary municipality, conventional
            feature(2, 12.5, 42.5, Coordinate_convenzionali="SI"),
            # inside polygon of code 055033 but primary code is 055032:
            # secondary codes must not make it inside
            feature(
                3,
                13.5,
                42.5,
                **{"Codice_primo_Comune_secondario": "055033"},
            ),
            # outside primary municipality, conventional
            feature(4, 13.5, 42.5, Coordinate_convenzionali="SI"),
            # primary code absent from municipality geometries
            feature(5, 12.5, 42.5, Codice_Comune_Principale="999999"),
            # absent code but conventional: uncertainty stays conventional
            feature(
                6,
                12.5,
                42.5,
                Codice_Comune_Principale="999999",
                Coordinate_convenzionali="SI",
            ),
        ],
    }
    path = tmp_path / "mosaico.geojson"
    original_bytes = json.dumps(geojson).encode("utf-8")
    path.write_bytes(original_bytes)
    municipalities = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"code": "055032"},
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[
                        [12.4, 42.4], [12.6, 42.4],
                        [12.6, 42.6], [12.4, 42.6], [12.4, 42.4],
                    ]],
                },
            },
            {
                "type": "Feature",
                "properties": {"code": "055033"},
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[
                        [13.4, 42.4], [13.6, 42.4],
                        [13.6, 42.6], [13.4, 42.6], [13.4, 42.4],
                    ]],
                },
            },
        ],
    }
    result = build_mosaico(
        {"ispra-mosaico": {"path": path}},
        scratch,
        municipalities_geojson=municipalities,
    )
    assert path.read_bytes() == original_bytes
    geo = result["files"]["mosaico.geojson"]
    by_id = {
        item["properties"]["objectid"]: item for item in geo["features"]
    }
    assert by_id[1]["properties"]["municipality_match"] == "inside"
    assert by_id[1]["properties"]["outside_municipality"] is False
    assert by_id[1]["properties"]["coordinate_uncertainty"] == "none"
    assert by_id[2]["properties"]["municipality_match"] == "inside"
    assert by_id[2]["properties"]["coordinate_uncertainty"] == "conventional"
    assert by_id[3]["properties"]["municipality_match"] == "outside"
    assert by_id[3]["properties"]["outside_municipality"] is True
    assert by_id[3]["properties"]["coordinate_uncertainty"] == (
        "outside_municipality"
    )
    assert by_id[3]["properties"]["secondary_municipality_codes"] == "055033"
    assert by_id[4]["properties"]["municipality_match"] == "outside"
    assert by_id[4]["properties"]["coordinate_uncertainty"] == (
        "conventional_outside_municipality"
    )
    assert by_id[5]["properties"]["municipality_match"] == "unknown"
    assert by_id[5]["properties"]["outside_municipality"] is False
    assert by_id[5]["properties"]["coordinate_uncertainty"] == (
        "unknown_municipality_geometry"
    )
    assert by_id[6]["properties"]["municipality_match"] == "unknown"
    assert by_id[6]["properties"]["outside_municipality"] is False
    assert by_id[6]["properties"]["coordinate_uncertainty"] == "conventional"

    expected = transform_points(
        [raw_points[object_id] for object_id in sorted(raw_points)],
        "EPSG:32632",
        decimals=6,
    )
    for object_id, (lon, lat) in zip(sorted(raw_points), expected, strict=True):
        assert by_id[object_id]["geometry"]["coordinates"] == [lon, lat]

    data = result["files"]["mosaico.json"]
    expected_match = {"inside": 2, "outside": 2, "unknown": 2}
    expected_uncertainty = {
        "none": 1,
        "conventional": 2,
        "outside_municipality": 1,
        "conventional_outside_municipality": 1,
        "unknown_municipality_geometry": 1,
    }
    for section in (data["counts"], data["quality"]):
        assert section["municipality_match"] == expected_match
        assert section["outside_municipality"] == 2
        assert section["municipality_geometry_unavailable"] == 2
        assert section["coordinate_uncertainty"] == expected_uncertainty
    assert "1.262 record fuori dal comune indicato" in (
        result["layer"]["description"]
    )
    assert "posizioni sono in parte incerte" in result["layer"]["caveat"]
    assert any(
        "5 record con comune non presente nel set geometrie" in item
        for item in result["layer"]["limitations"]
    )


def test_build_veneto_pfas_synthetic_ods_classification_and_matrices(tmp_path):
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    header = [
        "Provincia", "Comune", "DATA_DEL_PRELIEVO",
        "TIPOLOGIA_DI_ACQUA_CAMPIONATA", "Latitudine", "Longitudine",
        *[item["source_label"] for item in PFAS_PARAMETERS],
        "num_punto", "num_campio",
    ]

    def row(point, day, matrix, values, campio):
        return [
            "VI", "Vicenza", day, matrix, "45.5", "11.5",
            *values, point, campio,
        ]

    rows = [
        header,
        row(
            "P1", "01/02/2020", "SOTTERRANEE",
            [
                "0.22", "<10", "(-)", "< LOQ", "0.5", "0",
                "1.25", "<0.01", "2.5", "3.75", "(-)", "< LOQ",
            ],
            "C1",
        ),
        row(
            "P1", "02/02/2020", "SUPERFICIALI",
            [
                "< LOQ", "1.5", "0.75", "(-)", "<0.01", "0.25",
                "< LOQ", "0.1", "0.2", "0.3", "0.4", "0.5",
            ],
            "C2",
        ),
        row(
            "P2", "03/02/2020", "SORGENTI O RISORGIVE",
            [
                "1.0", "<10", "(-)", "0.5", "< LOQ", "0.1",
                "1.0", "1.1", "1.2", "1.3", "1.4", "1.5",
            ],
            "C3",
        ),
    ]
    ods_path = tmp_path / "pfas.ods"
    _write_ods_zip(ods_path, rows)
    result = build_veneto_pfas(
        {"arpa-veneto-pfas-acque-prelevate": {"path": ods_path}},
        scratch,
    )
    geo = result["files"]["acqua_veneto_pfas.geojson"]
    assert len(geo["features"]) == 2
    assert [item["id"] for item in geo["features"]] == ["P1", "P2"]
    assert geo["features"][0]["properties"] == {
        "id": "P1", "name": "P1", "code": "P1",
        "comune": "Vicenza", "provincia": "VI",
        "water_body": "", "basin": "",
    }
    assert geo["features"][0]["geometry"]["coordinates"] == [11.5, 45.5]
    data = result["files"]["acqua_veneto_pfas.json"]
    assert data["schema_version"] == 1
    assert data["source_id"] == "arpa-veneto-pfas-acque-prelevate"
    assert [item["value"] for item in data["matrices"]] == [
        "SUPERFICIALI", "SOTTERRANEE", "SORGENTI O RISORGIVE",
    ]
    assert len(data["parameters"]) == 12
    parameters = {item["id"]: item for item in data["parameters"]}
    somma4 = parameters["somma4"]
    assert somma4["label"].startswith("Somma di 4 PFAS")
    assert somma4["source_label"] == (
        "Somma di 4 PFAS (PFOA PFOS PFNA PFHxS) (ng/L)"
    )
    assert somma4["unit"] == "ng/L"
    assert somma4["note"] == "somma riportata dalla fonte"
    assert len(somma4["classes"]) == 5
    p1_somma4 = somma4["points"]["P1"]
    assert p1_somma4[0] == [
        "2020-02-01", "0.22", "numeric", 0.22, None, "SOTTERRANEE",
    ]
    assert p1_somma4[1] == [
        "2020-02-02", "< LOQ", "below_loq", None, None, "SUPERFICIALI",
    ]
    assert somma4["points"]["P2"][0] == [
        "2020-02-03", "1.0", "numeric", 1.0, None,
        "SORGENTI O RISORGIVE",
    ]
    somma30 = parameters["somma30"]
    assert somma30["note"] == "somma riportata dalla fonte"
    assert somma30["points"]["P1"][0] == [
        "2020-02-01", "<10", "below_loq", None, 10.0, "SOTTERRANEE",
    ]
    assert somma30["points"]["P1"][1][2] == "numeric"
    pfoa = parameters["pfoa_linear"]
    assert pfoa["points"]["P1"][0] == [
        "2020-02-01", "(-)", "not_determined", None, None, "SOTTERRANEE",
    ]
    assert pfoa["points"]["P2"][0][2] == "not_determined"
    assert parameters["pfos_linear"]["points"]["P1"][0][2] == "below_loq"
    assert parameters["pfos_linear"]["points"]["P1"][0][4] is None
    pfbs_entry = parameters["pfbs"]["points"]["P1"][0]
    assert pfbs_entry[2] == "below_loq"
    assert pfbs_entry[4] == 0.01
    assert parameters["pfna_linear"]["points"]["P1"][0][2:] == [
        "numeric", 0.0, None, "SOTTERRANEE",
    ]
    assert data["quality"] == {
        "raw_rows": 3,
        "duplicate_rows": 0,
        "points": 2,
        "period": "2020-02-01..2020-02-03",
    }
    layer = result["layer"]
    assert layer["kind"] == "water_sampling_points"
    assert layer["default_parameter"] == "somma4"
    assert layer["geometry_file"] == "acqua_veneto_pfas.geojson"
    assert layer["data_file"] == "acqua_veneto_pfas.json"
    year_selector = next(
        item for item in layer["selectors"] if item["id"] == "year"
    )
    assert "2020" in year_selector["options"]
    matrix_selector = next(
        item for item in layer["selectors"] if item["id"] == "matrix"
    )
    assert [item["value"] for item in matrix_selector["options"]] == [
        "SUPERFICIALI", "SOTTERRANEE", "SORGENTI O RISORGIVE",
    ]
    assert len(layer["status_legend"]) == 5


def test_build_veneto_rivers_synthetic_empty_rows_transform_and_headers(tmp_path):
    pytest.importorskip("pyproj")
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    header = [
        "Anno", "Bacino idrografico", "Codice corpo idrico", "Corpo idrico",
        "Comune", "Prov", "CODICE DELLA STAZIONE",
        "X GAUSS BOAGA FUSO OVEST", "Y GAUSS BOAGA FUSO OVEST", "DATA",
        *[item[2] for item in RIVERS_PARAMETERS],
    ]

    def make_row(**overrides):
        base = {name: "" for name in header}
        base.update(overrides)
        return [base[name] for name in header]

    rows = [
        header,
        make_row(
            **{
                "Anno": "2010",
                "Bacino idrografico": "PIAVE",
                "Codice corpo idrico": "114_25",
                "Corpo idrico": "FIUME PIAVE",
                "Comune": "BELLUNO",
                "Prov": "BL",
                "CODICE DELLA STAZIONE": "42",
                "X GAUSS BOAGA FUSO OVEST": "1640000.0",
                "Y GAUSS BOAGA FUSO OVEST": "5050000.0",
                "DATA": "18/01/2010",
                "Metolachlor µg/l": "0.05",
                "Atrazina µg/l": "<0.01",
            }
        ),
        make_row(
            **{
                "Anno": "2015",
                "Bacino idrografico": "PIAVE",
                "Codice corpo idrico": "114_25",
                "Corpo idrico": "FIUME PIAVE",
                "Comune": "BELLUNO",
                "Prov": "BL",
                "CODICE DELLA STAZIONE": "42",
                "X GAUSS BOAGA FUSO OVEST": "1647659.753",
                "Y GAUSS BOAGA FUSO OVEST": "5057660.386",
                "DATA": "10/02/2015",
                "Metolachlor µg/l": "10",
                "Atrazina µg/l": "0.03",
            }
        ),
        make_row(),
    ]
    path = tmp_path / "fiumi.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerows(rows)
    result = build_veneto_pesticides(
        {"arpa-veneto-fiumi-pesticidi": {"path": path}},
        scratch,
        kind="fiumi",
    )
    geo = result["files"]["acqua_veneto_fiumi.geojson"]
    assert len(geo["features"]) == 1
    feature = geo["features"][0]
    assert feature["properties"] == {
        "id": "42",
        "code": "42",
        "name": "FIUME PIAVE",
        "comune": "BELLUNO",
        "provincia": "BL",
        "water_body": "FIUME PIAVE",
        "basin": "PIAVE",
    }
    lon, lat = feature["geometry"]["coordinates"]
    assert abs(lon - 10.8949) < 0.001
    assert abs(lat - 45.6566) < 0.001
    data = result["files"]["acqua_veneto_fiumi.json"]
    quality = data["quality"]
    assert quality["raw_rows"] == 3
    assert quality["populated_rows"] == 2
    assert quality["empty_rows"] == 1
    assert quality["stations"] == 1
    assert quality["coordinate_variants"] == 2
    assert quality["period"] == "2010-01-18..2015-02-10"
    assert quality["years"] == "2010-2015"
    assert len(data["parameters"]) == 14
    parameters = {item["id"]: item for item in data["parameters"]}
    metolachlor = parameters["metolachlor"]
    assert metolachlor["label"] == "Metolachlor"
    assert metolachlor["source_label"] == "Metolachlor µg/l"
    assert metolachlor["unit"] == "µg/l"
    assert len(metolachlor["points"]["42"]) == 2
    assert metolachlor["points"]["42"][0] == [
        "2010-01-18", "0.05", "numeric", 0.05, None, "fiumi",
    ]
    assert metolachlor["points"]["42"][1] == [
        "2015-02-10", "10", "numeric", 10.0, None, "fiumi",
    ]
    atrazina_entries = parameters["atrazina"]["points"]["42"]
    assert atrazina_entries[0] == [
        "2010-01-18", "<0.01", "below_loq", None, 0.01, "fiumi",
    ]
    assert atrazina_entries[1] == [
        "2015-02-10", "0.03", "numeric", 0.03, None, "fiumi",
    ]
    assert parameters["boscalid"]["points"] == {}
    assert len(metolachlor["classes"]) == 5
    assert data["matrices"] == [
        {"value": "fiumi", "label": "Corsi d'acqua (fiumi)"}
    ]
    layer = result["layer"]
    assert layer["id"] == "acqua-veneto-fiumi"
    assert layer["kind"] == "water_sampling_points"
    assert layer["geometry_file"] == "acqua_veneto_fiumi.geojson"
    assert layer["data_file"] == "acqua_veneto_fiumi.json"
    assert len(layer["selectors"][0]["options"]) == 14
    assert len(layer["status_legend"]) == 5


def test_build_fvg_water_synthetic_matrices_options_and_statuses(tmp_path):
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    header = list(_FVG_WATER_COLUMNS)
    raw_matrices = [
        "RW-Corsi dacqua",
        "RW - Corsi d'acqua",
        "LW-Laghi e invasi",
        "LW - Laghi e invasi",
    ]
    values = ["1.5", "<0.5", "(-)", "abc", ""]

    def make_row(i, parametro, um):
        point_index = (i % 5) + 1
        point = f"P{point_index}"
        current = date(2020, 1, 1) + timedelta(days=i)
        if point == "P1" and i == 0:
            lon, lat = 12.0, 45.0
        elif point == "P1":
            lon, lat = 12.5, 45.5
        else:
            lon = 12.5 + 0.1 * point_index
            lat = 45.0 + 0.1 * point_index
        base = {name: "" for name in header}
        base.update({
            "provincia": "GO",
            "comune": "Gorizia",
            "nomecorpoidrico": "Isonzo",
            "codicecorpoidrico": "ITARW01",
            "codicepunto": point,
            "anno": "2020",
            "data": current.isoformat() + "T00:00:00.000",
            "parametro": parametro,
            "um": um,
            "risultato": values[(i // 5) % 5],
            "lat_wgs84": str(lat),
            "lon_wgs84": str(lon),
            "matrice": raw_matrices[i % 4],
            "numerocampione": f"C{i}",
            "chiave": f"K{i}",
        })
        return [base[name] for name in header]

    rows = [header]
    for i in range(205):
        rows.append(make_row(i, "Nitrati", "mg/l NO3"))
    for i in range(205, 210):
        rows.append(make_row(i, "Nitrati", "mg/l N"))
    path = tmp_path / "superficiali.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerows(rows)

    result = build_fvg_water(
        {"arpa-fvg-acque-superficiali-interne": {"path": path}},
        scratch,
        kind="superficiali",
    )
    geo = result["files"]["acqua_fvg_superficiali.geojson"]
    assert len(geo["features"]) == 5
    by_id = {
        item["properties"]["id"]: item for item in geo["features"]
    }
    assert by_id["P1"]["properties"]["name"] == "P1"
    assert by_id["P1"]["properties"]["water_body"] == "Isonzo"
    assert by_id["P1"]["geometry"]["coordinates"] == [12.5, 45.5]
    data = result["files"]["acqua_fvg_superficiali.json"]
    assert data["source_id"] == "arpa-fvg-acque-superficiali-interne"
    assert [item["value"] for item in data["matrices"]] == [
        "fiumi", "laghi",
    ]
    assert len(data["parameters"]) == 1
    parameter = data["parameters"][0]
    assert parameter["id"] == "nitrati_mg_l_no3"
    assert parameter["label"] == "Nitrati (mg/l NO3)"
    assert parameter["unit"] == "mg/l NO3"
    assert parameter["source_label"] == "Nitrati (mg/l NO3)"
    assert len(parameter["classes"]) == 5
    p1_entries = parameter["points"]["P1"]
    assert len(p1_entries) == 41
    statuses = {entry[2] for entry in p1_entries}
    assert statuses == {
        "numeric", "below_loq", "not_determined", "other_text", "missing",
    }
    matrices_seen = {entry[5] for entry in p1_entries}
    assert matrices_seen == {"fiumi", "laghi"}
    first_numeric = next(
        entry for entry in p1_entries if entry[2] == "numeric"
    )
    assert first_numeric[1:5] == ["1.5", "numeric", 1.5, None]
    below_entry = next(
        entry for entry in p1_entries if entry[2] == "below_loq"
    )
    assert below_entry[1] == "<0.5"
    assert below_entry[4] == 0.5
    assert any(
        entry[1] == "(-)" and entry[2] == "not_determined"
        for entry in p1_entries
    )
    assert any(
        entry[1] == "abc" and entry[2] == "other_text"
        for entry in p1_entries
    )
    assert parameter["points"]["P5"]
    quality = data["quality"]
    assert quality["raw_rows"] == 210
    assert quality["distinct_rows"] == 210
    assert quality["duplicate_rows"] == 0
    assert quality["points"] == 5
    assert quality["parameter_options"] == 1
    assert quality["points_with_multiple_coords"] == 1
    assert quality["years"] == "2020-2020"
    assert quality["raw_matrices"] == {
        "RW-Corsi dacqua": 53,
        "RW - Corsi d'acqua": 53,
        "LW-Laghi e invasi": 52,
        "LW - Laghi e invasi": 52,
    }
    assert quality["normalized_matrices"] == {"fiumi": 106, "laghi": 104}
    layer = result["layer"]
    assert layer["id"] == "acqua-fvg-superficiali"
    assert layer["kind"] == "water_sampling_points"
    assert layer["default_parameter"] == "nitrati_mg_l_no3"
    assert layer["default_year"] == "2020"
    selectors = {item["id"]: item for item in layer["selectors"]}
    assert set(selectors) == {"parameter", "year", "matrix"}
    assert selectors["year"]["options"] == ["2020"]
    assert [item["value"] for item in selectors["matrix"]["options"]] == [
        "fiumi", "laghi",
    ]
    assert selectors["matrix"]["default"] == "fiumi"


def test_build_lombardia_water_synthetic_duplicates_qualifiers_and_coords(
    tmp_path,
):
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    header = list(_LOMBARDIA_COLUMNS)

    def make_row(**overrides):
        base = {name: "" for name in header}
        base.update({
            "provincia": "MI",
            "comune": "Milano",
            "stazione": "Stazione Uno",
            "cod_stazione": "GW1",
            "anno": "2016",
            "geo_x": "9.1",
            "geo_y": "45.1",
            "nome_corpo_idrico": "Corpo Test",
        })
        base.update(overrides)
        return [base[name] for name in header]

    row_numeric = make_row(
        datacampionamento="2016-05-01T00:00:00.000",
        parametro="Nitrati",
        um="mg/l",
        valore_testuale="10",
        valore_numerico="10",
    )
    rows = [
        header,
        row_numeric,
        list(row_numeric),
        make_row(
            cod_stazione="GW2",
            stazione="Stazione Due",
            geo_x="",
            geo_y="",
            datacampionamento="2016-05-02T00:00:00.000",
            parametro="Nitrati",
            um="mg/l",
            valore_testuale="ne",
        ),
        make_row(
            datacampionamento="2016-05-03T00:00:00.000",
            parametro="Arsenico",
            um="µg/l",
            valore_testuale="<0.01",
            segno="<",
            valore_numerico="0.01",
        ),
        make_row(
            datacampionamento="2016-05-04T00:00:00.000",
            parametro="Piombo",
            um="µg/l",
            valore_testuale="nd",
        ),
        make_row(
            datacampionamento="2016-05-05T00:00:00.000",
            parametro="Cadmio",
            um="µg/l",
            valore_testuale="nv",
        ),
    ]
    path = tmp_path / "lombardia.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerows(rows)
    result = build_lombardia_water(
        {"arpa-lombardia-acque-sotterranee-analitico": {"path": path}},
        scratch,
    )
    geo = result["files"]["acqua_lombardia.geojson"]
    assert len(geo["features"]) == 1
    feature = geo["features"][0]
    assert feature["properties"] == {
        "id": "GW1",
        "code": "GW1",
        "name": "Stazione Uno",
        "comune": "Milano",
        "provincia": "MI",
        "water_body": "Corpo Test",
        "basin": "",
    }
    assert feature["geometry"]["coordinates"] == [9.1, 45.1]
    data = result["files"]["acqua_lombardia.json"]
    assert data["source_id"] == (
        "arpa-lombardia-acque-sotterranee-analitico"
    )
    assert data["matrices"] == []
    quality = data["quality"]
    assert quality == {
        "raw_rows": 6,
        "distinct_rows": 5,
        "duplicate_rows": 1,
        "points": 1,
        "stations_total": 2,
        "stations_omitted_no_coords": 1,
        "rows_without_coords_raw": 1,
        "period": "2016-05-01..2016-05-05",
        "year": "2016",
    }
    assert len(data["parameters"]) == 10
    parameters = {item["id"]: item for item in data["parameters"]}
    nitrati = parameters["nitrati_mg_l"]
    assert nitrati["label"] == "Nitrati (mg/l)"
    assert nitrati["unit"] == "mg/l"
    assert nitrati["points"]["GW1"] == [
        ["2016-05-01", "10", "numeric", 10.0, None, None],
    ]
    assert nitrati["points"]["GW2"][0][1:3] == ["ne", "other_text"]
    arsenico = parameters["arsenico_ug_l"]
    assert arsenico["points"]["GW1"][0] == [
        "2016-05-03", "<0.01", "below_loq", None, 0.01, None,
    ]
    assert parameters["piombo_ug_l"]["points"]["GW1"][0][1:3] == [
        "nd", "other_text",
    ]
    assert parameters["cadmio_ug_l"]["points"]["GW1"][0][1:3] == [
        "nv", "other_text",
    ]
    assert len(nitrati["classes"]) == 5
    assert parameters["piombo_ug_l"]["classes"] == []
    layer = result["layer"]
    assert layer["id"] == "acqua-lombardia"
    assert layer["kind"] == "water_sampling_points"
    assert layer["period"] == "2016"
    assert layer["default_year"] == "2016"
    assert [item["id"] for item in layer["selectors"]] == ["parameter"]
    assert "2016" in layer["caveat"]
    assert layer["quality"] == quality
