import csv
import hashlib
import io
import json
import os

import pytest

from edh import grins_build
from edh.build_bundle import canonical_json_bytes

SYNTH_WS1 = "a" * 40
SYNTH_WS2 = "b" * 40
INPUT_NAMES = {
    role: spec["name"] for role, spec in grins_build.EXPECTED_INPUTS.items()
}
SNAPSHOTS = {
    role: hashlib.sha256(f"snap-{role}".encode()).hexdigest()
    for role in grins_build.EXPECTED_INPUTS
}


def _registry_rows():
    return [
        [
            "001ST", "12.5", "41.9", "50.5", "background", "urban",
            "1", "12", "058", "058", "058091", "58091", "058091",
            "Roma", "1287.36",
        ],
        [
            "ST002", "2.0", "45.0", "", "industrial", "suburban",
            "1", "01", "001", "001", "001001", "1001", "001001",
            "Torino", "130.0",
        ],
        [
            "ST003", "13.1", "42.1", "bad", "traffic", "rural",
            "1", "12", "058", "058", "058091", "58091", "058091",
            "Roma", "1287.36",
        ],
        [
            "ST004", "999", "10", "10", "background", "urban",
            "2", "03", "015", "015", "015146", "15146", "015146",
            "Milano", "181.76",
        ],
        [
            "ST005", "", "45", "-", "industrial", "background",
            "2", "03", "015", "015", "015146", "15146", "015146",
            "Milano", "181.76",
        ],
        [
            "0001", " 13.1 ", " 42.1 ", " 12.0 ", "background", "urban",
            "1", "12", "058", "058", "058092", "58092", "058092",
            " Città di Test ", "12.5",
        ],
    ]


def _registry_bytes(rows=None):
    rows = _registry_rows() if rows is None else rows
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(grins_build.REGISTRY_COLUMNS)
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8")


def _daily_bytes(rows, *, header=None):
    columns = list(grins_build.DAILY_COLUMNS) if header is None else list(header)
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(columns)
    for station, date, overrides in rows:
        row = []
        for column in columns:
            if column == "AirQualityStation":
                row.append(station)
            elif column == "time":
                row.append(date)
            else:
                row.append(overrides.get(column, "NA"))
        writer.writerow(row)
    return buffer.getvalue().encode("utf-8")


def _daily_payloads():
    return {
        "daily_2013_2014": _daily_bytes([
            (
                "001ST",
                "2013-01-01",
                {
                    "AQ_mean_NO2": "1.5",
                    "AQ_mean_CO": "0.0",
                    "CL_t2m": "10.0",
                },
            ),
            (
                "001ST",
                "2013-01-02",
                {
                    "AQ_mean_NO2": "0.0",
                    "AQ_mean_CO": "0.5",
                    "CL_t2m": "NA",
                },
            ),
        ]),
        "daily_2015_2016": _daily_bytes([
            (
                "001ST",
                "2015-01-01",
                {
                    "AQ_mean_NO2": "NA",
                    "AQ_mean_CO": "",
                    "CL_t2m": "NaN",
                },
            ),
        ]),
        "daily_2017_2018": _daily_bytes([
            (
                "001ST",
                "2017-01-01",
                {
                    "AQ_mean_NO2": "",
                    "AQ_mean_CO": "abc",
                    "CL_t2m": "abc",
                },
            ),
        ]),
        "daily_2019_2020": _daily_bytes([
            (
                "001ST",
                "2019-01-01",
                {
                    "AQ_mean_NO2": "NaN",
                    "AQ_mean_CO": "2,5",
                    "CL_t2m": "12.5",
                },
            ),
        ]),
        "daily_2021_2022": _daily_bytes([
            (
                "001ST",
                "2021-01-01",
                {
                    "AQ_mean_NO2": "abc",
                    "AQ_mean_CO": "1.0",
                    "CL_t2m": "0.0",
                },
            ),
        ]),
        "daily_2023": _daily_bytes([
            (
                "ST002",
                "2023-12-31",
                {
                    "AQ_mean_NO2": "3.0",
                    "AQ_mean_CO": "4.0",
                    "CL_t2m": "0.0",
                },
            ),
        ]),
    }


def make_inputs(
    base_dir,
    monkeypatch,
    *,
    registry_payload=None,
    daily_payloads=None,
    pin_mutator=None,
):
    inputs = base_dir / "inputs"
    inputs.mkdir(parents=True, exist_ok=True)
    registry_bytes = (
        _registry_bytes() if registry_payload is None else registry_payload
    )
    daily = _daily_payloads() if daily_payloads is None else daily_payloads
    payloads = {"station_registry": registry_bytes, **daily}
    expected_inputs = {}
    pin_files = []
    for role, payload in payloads.items():
        name = INPUT_NAMES[role]
        (inputs / name).write_bytes(payload)
        digest = hashlib.sha256(payload).hexdigest()
        expected_inputs[role] = {
            "name": name,
            "bytes": len(payload),
            "sha256": digest,
            "snapshot_id": SNAPSHOTS[role],
        }
        pin_files.append({
            "name": name,
            "bytes": len(payload),
            "sha256": digest,
            "role": role,
            "snapshot_id": SNAPSHOTS[role],
        })
    monkeypatch.setattr(
        grins_build,
        "EXPECTED_EVIDENCE_COMMITS",
        {"ws1_commit": SYNTH_WS1, "ws2_commit": SYNTH_WS2},
    )
    monkeypatch.setattr(grins_build, "EXPECTED_INPUTS", expected_inputs)
    pin = {
        "schema_version": 1,
        "ws1_commit": SYNTH_WS1,
        "ws2_commit": SYNTH_WS2,
        "grins_release": grins_build.EXPECTED_GRINS_RELEASE,
        "files": pin_files,
    }
    if pin_mutator is not None:
        pin_mutator(pin)
    pin_path = base_dir / "pin.json"
    pin_path.write_bytes(canonical_json_bytes(pin))
    return inputs, pin_path, payloads


@pytest.fixture
def built_fixture(tmp_path, monkeypatch):
    inputs, pin, payloads = make_inputs(tmp_path, monkeypatch)
    result = grins_build.build_grins(inputs, pin, tmp_path / "out")
    return result, inputs, pin, payloads, tmp_path


def _read_parquet(version_dir, name):
    import duckdb

    with duckdb.connect(config={
        "autoload_known_extensions": "false",
        "autoinstall_known_extensions": "false",
        "threads": "1",
        "preserve_insertion_order": "true",
    }) as database:
        return database.execute(
            f"SELECT * FROM read_parquet('{version_dir / name}')"
        ).fetchall()


def test_real_source_column_order_is_preserved_across_partitions(
    tmp_path, monkeypatch
):
    # The pinned source orders AQ columns by pollutant then statistic and
    # places CL_blh last; preserve that order instead of a canonical guess.
    aq_order = [
        f"AQ_{stat}_{poll}"
        for poll in ("CO", "NH3", "NO", "NO2", "O3", "PM10", "PM2.5", "SO2")
        for stat in ("min", "q1", "mean", "med", "q3", "max")
    ]
    cl_order = [
        "CL_lai_hv", "CL_lai_lv", "CL_rh", "CL_ssr", "CL_t2m", "CL_tp",
        "CL_winddir", "CL_windspeed", "CL_blh",
    ]
    source_header = ["AirQualityStation", "time", *aq_order, *cl_order]
    daily = {
        role: _daily_bytes([
            ("001ST", "2013-01-01", {
                "AQ_mean_NO2": "1.5", "AQ_mean_CO": "0.0", "CL_t2m": "10.0",
                "CL_blh": "NA",
            }),
        ], header=source_header)
        for role in grins_build.DAILY_ROLES
    }
    # Avoid duplicate station/day keys across partitions.
    dates = {
        "daily_2013_2014": "2013-01-01",
        "daily_2015_2016": "2015-01-01",
        "daily_2017_2018": "2017-01-01",
        "daily_2019_2020": "2019-01-01",
        "daily_2021_2022": "2021-01-01",
        "daily_2023": "2023-12-31",
    }
    for role, date in dates.items():
        daily[role] = _daily_bytes([
            ("001ST", date, {
                "AQ_mean_NO2": "1.5", "AQ_mean_CO": "0.0", "CL_t2m": "10.0",
                "CL_blh": "NA",
            }),
        ], header=source_header)
    case = tmp_path / "source-order"
    inputs, pin, _ = make_inputs(case, monkeypatch, daily_payloads=daily)
    result = grins_build.build_grins(inputs, pin, case / "out")
    counts = json.loads((result.version_dir / "counts.json").read_bytes())
    columns = counts["variables"]["source_columns"]
    assert [entry["source_column"] for entry in columns] == source_header[2:]
    assert [entry["column_ordinal"] for entry in columns] == list(range(1, 58))
    import duckdb

    with duckdb.connect(config={
        "autoload_known_extensions": "false",
        "autoinstall_known_extensions": "false",
        "threads": "1",
    }) as database:
        rows = database.execute(
            "SELECT source_column, column_ordinal, grid_slots, "
            "raw_missing_tokens, finite_parse_values, documented_units "
            "FROM read_parquet(?) WHERE station_code = '001ST' AND "
            "source_column IN ('AQ_mean_NO2', 'CL_blh') "
            "ORDER BY column_ordinal",
            [str(result.version_dir / "variable_support.parquet")],
        ).fetchall()
    assert rows == [
        ("AQ_mean_NO2", 21, 6, 0, 6, "µg/m³"),
        ("CL_blh", 57, 6, 6, 0, "m"),
    ]

    # A partition with the same set but a different order must fail closed.
    bad = dict(daily)
    changed = list(source_header)
    changed[2], changed[3] = changed[3], changed[2]
    bad["daily_2023"] = _daily_bytes([
        ("001ST", "2023-12-31", {"AQ_mean_NO2": "1.5"}),
    ], header=changed)
    case_bad = tmp_path / "source-order-mismatch"
    inputs_bad, pin_bad, _ = make_inputs(
        case_bad, monkeypatch, daily_payloads=bad
    )
    with pytest.raises(grins_build.GrinsBuildError, match="header order"):
        grins_build.build_grins(inputs_bad, pin_bad, case_bad / "out")


def test_build_deterministic_artifacts_counts_and_reuse(tmp_path, monkeypatch):
    inputs, pin, payloads = make_inputs(tmp_path, monkeypatch)
    root_a = tmp_path / "out-a"
    root_b = tmp_path / "out-b"
    first = grins_build.build_grins(inputs, pin, root_a)
    second = grins_build.build_grins(inputs, pin, root_b)
    assert first.version_id == second.version_id
    assert first.manifest_bytes == second.manifest_bytes
    assert first.reused is False and second.reused is False
    expected_artifacts = sorted(
        {"stations.parquet", "station_grid.parquet", "variable_support.parquet", "counts.json"}
    )
    assert sorted(path.name for path in first.version_dir.iterdir()) == sorted(
        expected_artifacts + ["manifest.json"]
    )
    for name in expected_artifacts:
        assert (first.version_dir / name).read_bytes() == (
            second.version_dir / name
        ).read_bytes()

    third = grins_build.build_grins(inputs, pin, root_a)
    assert third.reused is True
    assert third.version_id == first.version_id
    counts = json.loads((first.version_dir / "counts.json").read_bytes())
    assert counts["schema_version"] == 1
    assert counts["pin"] == {
        "ws1_commit": SYNTH_WS1,
        "ws2_commit": SYNTH_WS2,
    }
    assert counts["grins_release"] == grins_build.EXPECTED_GRINS_RELEASE
    registry = counts["registry"]
    assert registry["station_count"] == 6
    assert registry["unique"] == 6
    assert registry["coordinate_status_counts"] == {
        "ambiguous_duplicate_coordinate_pair": 2,
        "invalid_coordinate": 1,
        "missing_coordinate": 1,
        "outside_expected_bbox": 1,
        "valid": 1,
    }
    assert registry["altitude_status_counts"] == {
        "missing": 1,
        "parsed": 3,
        "unparseable": 2,
    }
    assert registry["station_type_counts"] == {
        "background": 3,
        "industrial": 2,
        "traffic": 1,
    }
    assert registry["station_area_counts"] == {
        "background": 1,
        "rural": 1,
        "suburban": 1,
        "urban": 3,
    }
    assert registry["municipality_count"] == 4
    assert registry["province_count"] == 3
    assert registry["region_count"] == 3

    grid = counts["grid"]
    assert grid["calendar_start"] == "2013-01-01"
    assert grid["calendar_end"] == "2023-12-31"
    assert grid["calendar_slots"] == 4017
    assert grid["total_rows"] == 7
    assert grid["unique_station_day_keys"] == 7
    assert grid["distinct_dates"] == 7
    assert grid["orphan_rows"] == 0
    assert grid["duplicate_day_keys"] == 0
    assert grid["min_date"] == "2013-01-01"
    assert grid["max_date"] == "2023-12-31"
    assert grid["grid_status_counts"] == {"partial_calendar_grid": 6}

    variables = counts["variables"]
    assert variables["column_count"] == 57
    assert variables["aq_column_count"] == 48
    assert variables["cl_column_count"] == 9
    assert variables["total_support_rows"] == 6 * 57
    assert variables["family_counts"] == {
        "air_processed_summary": 6 * 48,
        "climate_covariate": 6 * 9,
    }
    assert variables["totals"]["eligible_values"] is None
    assert variables["totals"]["grid_slots"] == 7 * 57
    assert len(variables["source_columns"]) == 57
    assert [
        entry["source_column"] for entry in variables["source_columns"]
    ] == list(grins_build.VARIABLE_COLUMNS)

    assert [entry["role"] for entry in counts["daily_partitions"]] == list(
        grins_build.DAILY_ROLES
    )
    assert [entry["row_count"] for entry in counts["daily_partitions"]] == [
        2, 1, 1, 1, 1, 1
    ]


def test_daily_input_changed_during_build_is_rejected(tmp_path, monkeypatch):
    inputs, pin, _payloads = make_inputs(tmp_path, monkeypatch)
    real_parse_registry = grins_build._parse_registry

    def mutate_after_initial_verify(
        registry_bytes, *, registry_snapshot_id, grins_release
    ):
        result = real_parse_registry(
            registry_bytes,
            registry_snapshot_id=registry_snapshot_id,
            grins_release=grins_release,
        )
        target = inputs / INPUT_NAMES["daily_2023"]
        data = target.read_bytes()
        assert b"4.0" in data
        target.write_bytes(data.replace(b"4.0", b"5.0", 1))
        return result

    monkeypatch.setattr(
        grins_build, "_parse_registry", mutate_after_initial_verify
    )
    with pytest.raises(grins_build.GrinsBuildError, match="changed|SHA-256"):
        grins_build.build_grins(inputs, pin, tmp_path / "out")
    assert not (tmp_path / "out" / "versions").exists()


def test_registry_raw_coordinates_altitude_and_separate_municipality(built_fixture):
    result, _inputs, _pin, _payloads, _tmp = built_fixture
    import duckdb

    with duckdb.connect(config={
        "autoload_known_extensions": "false",
        "autoinstall_known_extensions": "false",
        "threads": "1",
    }) as database:
        rows = database.execute(
            "SELECT station_code, source_row, longitude_raw, latitude_raw, "
            "altitude_raw, longitude, latitude, altitude, coordinate_status, "
            "coordinate_reason, altitude_status, altitude_unit, "
            "altitude_unit_status, station_type_raw, station_area_raw, "
            "pro_com_raw, pro_com_t_raw, comune_raw, area_comune_raw, "
            "area_comune_unit_status, registry_municipality_code, "
            "registry_municipality_name, registry_municipality_association, "
            "geometric_candidate_status "
            f"FROM read_parquet('{result.version_dir / 'stations.parquet'}') "
            "ORDER BY station_code"
        ).fetchall()
    assert len(rows) == 6
    by_code = {row[0]: row for row in rows}
    valid = by_code["001ST"]
    assert valid[1] == 2
    assert valid[2:5] == ("12.5", "41.9", "50.5")
    assert valid[5] == pytest.approx(12.5)
    assert valid[6] == pytest.approx(41.9)
    assert valid[7] == pytest.approx(50.5)
    assert valid[8] == "valid"
    assert valid[9] is None
    assert valid[10] == "parsed"
    assert valid[11] is None
    assert valid[12] == "not_documented"
    assert valid[13:15] == ("background", "urban")
    assert valid[15:19] == ("58091", "058091", "Roma", "1287.36")
    assert valid[19] == "documented_unit_inconsistent_unresolved"
    assert valid[20:24] == (
        "058091", "Roma", "source_registry_association",
        "not_computed_pending_review",
    )

    outside = by_code["ST002"]
    assert outside[8] == "outside_expected_bbox"
    assert outside[9] == "outside_expected_italy_bbox"
    assert outside[10] == "missing"
    assert outside[7] is None
    duplicate = by_code["ST003"]
    assert duplicate[8] == "ambiguous_duplicate_coordinate_pair"
    assert duplicate[9] == "duplicate_coordinate_pair"
    assert duplicate[10] == "unparseable"
    invalid = by_code["ST004"]
    assert invalid[8] == "invalid_coordinate"
    assert invalid[9] == "outside_wgs84_bounds"
    assert invalid[5] is None and invalid[6] is None
    missing = by_code["ST005"]
    assert missing[8] == "missing_coordinate"
    assert missing[9] == "blank_coordinate"
    assert missing[10] == "unparseable"
    spaced = by_code["0001"]
    assert spaced[2:5] == (" 13.1 ", " 42.1 ", " 12.0 ")
    assert spaced[5] == pytest.approx(13.1)
    assert spaced[6] == pytest.approx(42.1)
    assert spaced[7] == pytest.approx(12.0)
    assert spaced[17] == " Città di Test "
    assert spaced[18] == "12.5"


def test_variable_support_classification_units_and_grid(built_fixture):
    result, _inputs, _pin, _payloads, _tmp = built_fixture
    import duckdb

    with duckdb.connect(config={
        "autoload_known_extensions": "false",
        "autoinstall_known_extensions": "false",
        "threads": "1",
    }) as database:
        station_grid = database.execute(
            "SELECT * FROM read_parquet("
            f"'{result.version_dir / 'station_grid.parquet'}') "
            "ORDER BY station_code"
        ).fetchall()
        support = database.execute(
            "SELECT * FROM read_parquet("
            f"'{result.version_dir / 'variable_support.parquet'}') "
            "ORDER BY station_code, column_ordinal"
        ).fetchall()
    assert len(station_grid) == 6
    assert len(support) == 6 * 57
    grid_by_code = {row[0]: row for row in station_grid}
    first_grid = grid_by_code["001ST"]
    # station_code, calendar_start, calendar_end, calendar_slots,
    # grid_rows_present, distinct_dates, min_date, max_date,
    # missing_calendar_dates, duplicate_day_keys, grid_status, grid_note
    assert first_grid[1:4] == ("2013-01-01", "2023-12-31", 4017)
    assert first_grid[4:6] == (6, 6)
    assert first_grid[6] == "2013-01-01"
    assert first_grid[7] == "2021-01-01"
    assert first_grid[8] == 4017 - 6
    assert first_grid[9] == 0
    assert first_grid[10] == "partial_calendar_grid"
    assert "not observation coverage" in first_grid[11].lower()

    station_support = [row for row in support if row[0] == "001ST"]
    assert len(station_support) == 57
    columns = [row[1] for row in station_support]
    assert columns == list(grins_build.VARIABLE_COLUMNS)
    by_column = {row[1]: row for row in station_support}
    # station_code, source_column, family, kind, parameter, statistic, ordinal,
    # grid_slots, raw_missing, raw_blank, non_finite, non_numeric, finite_parse,
    # finite_zero, finite_nonzero, eligible, eligibility_status, units, status, note
    no2 = by_column["AQ_mean_NO2"]
    assert no2[2:7] == (
        "air_processed_summary",
        "air_processed_daily_statistic",
        "NO2",
        "mean",
        20,
    )
    assert no2[7:15] == (6, 1, 1, 1, 1, 2, 1, 1)
    assert no2[15] is None
    assert no2[16] == "withheld_pending_reviewed_rule"
    assert no2[17] == "µg/m³"
    assert no2[18] == "documented"
    assert "Zenodo" in no2[19] and "not independently validated" in no2[19]
    assert sum(no2[8:13]) == no2[7]

    co = by_column["AQ_mean_CO"]
    assert co[8:15] == (0, 1, 0, 2, 3, 1, 2)
    assert co[15] is None
    assert co[17] is None
    assert co[18] == "documented_conflict"
    assert "conflict" in co[19].lower()
    assert "CO" in co[19] and "mg/m³" in co[19]

    t2m = by_column["CL_t2m"]
    assert t2m[2:7] == (
        "climate_covariate",
        "climate_reanalysis_covariate",
        "t2m",
        None,
        t2m[6],
    )
    assert t2m[8:15] == (1, 0, 1, 1, 3, 1, 2)
    assert t2m[17] == "°C"
    assert t2m[18] == "documented"
    assert "Table 5" in t2m[19]
    assert t2m[17] is not None

    winddir = by_column["CL_winddir"]
    assert winddir[17] == "mode (1=N, 2=E, 3=S, 4=W)"
    for row in station_support:
        assert row[15] is None
        assert row[16] == "withheld_pending_reviewed_rule"
        assert row[7] == first_grid[4]
        assert sum(row[8:13]) == row[7]
        assert row[14] == row[12] - row[13]
    empty_station = [row for row in support if row[0] == "ST005"]
    assert len(empty_station) == 57
    assert all(row[7] == 0 and sum(row[8:13]) == 0 for row in empty_station)


def test_pin_tampering_missing_symlink_and_changed_inputs(tmp_path, monkeypatch):
    base = tmp_path / "base"
    inputs, pin, payloads = make_inputs(base, monkeypatch)
    assert grins_build.build_grins(inputs, pin, base / "ok").version_id
    from edh import grins_build as module

    def check_pin_failure(name, mutator):
        case = tmp_path / f"pin-{name}"
        case_inputs, case_pin, _ = make_inputs(case, monkeypatch)
        document = json.loads(case_pin.read_text(encoding="utf-8"))
        mutator(document)
        case_pin.write_bytes(canonical_json_bytes(document))
        with pytest.raises(module.GrinsBuildError):
            module.build_grins(case_inputs, case_pin, case / "out")
        assert not (case / "out").exists()

    check_pin_failure("ws1", lambda doc: doc.__setitem__("ws1_commit", "c" * 40))
    check_pin_failure(
        "release", lambda doc: doc.__setitem__("grins_release", "other-release")
    )
    check_pin_failure(
        "name", lambda doc: doc["files"][0].__setitem__("name", "other.csv")
    )
    check_pin_failure(
        "role", lambda doc: doc["files"][0].__setitem__("role", "daily_2023")
    )
    check_pin_failure(
        "bytes", lambda doc: doc["files"][0].__setitem__("bytes", 1)
    )
    check_pin_failure(
        "sha", lambda doc: doc["files"][0].__setitem__("sha256", "0" * 64)
    )
    check_pin_failure(
        "snapshot",
        lambda doc: doc["files"][0].__setitem__("snapshot_id", "0" * 64),
    )
    check_pin_failure(
        "extra",
        lambda doc: doc["files"][0].__setitem__("extra", "x"),
    )

    # Missing input.
    case = tmp_path / "missing-input"
    case_inputs, case_pin, _ = make_inputs(case, monkeypatch)
    (case_inputs / INPUT_NAMES["daily_2023"]).unlink()
    with pytest.raises(module.GrinsBuildError, match="missing"):
        module.build_grins(case_inputs, case_pin, case / "out")

    # Symlink input.
    case = tmp_path / "symlink-input"
    case_inputs, case_pin, case_payloads = make_inputs(case, monkeypatch)
    original = case_inputs / INPUT_NAMES["daily_2023"]
    external = case / "external.csv"
    external.write_bytes(case_payloads["daily_2023"])
    original.unlink()
    os.symlink(external, original)
    with pytest.raises(module.GrinsBuildError, match="symlink"):
        module.build_grins(case_inputs, case_pin, case / "out")

    # Changed input bytes.
    case = tmp_path / "changed-input"
    case_inputs, case_pin, _ = make_inputs(case, monkeypatch)
    target = case_inputs / INPUT_NAMES["station_registry"]
    target.write_bytes(target.read_bytes() + b"\n")
    with pytest.raises(module.GrinsBuildError, match="size|SHA-256|checksum"):
        module.build_grins(case_inputs, case_pin, case / "out")


def test_output_root_guards(tmp_path, monkeypatch):
    inputs, pin, _payloads = make_inputs(tmp_path, monkeypatch)
    nested = inputs / "nested-out"
    with pytest.raises(grins_build.GrinsBuildError, match="overlap"):
        grins_build.build_grins(inputs, pin, nested)
    assert not nested.exists()
    archive_out = tmp_path / "environmental-data-storage" / "out"
    with pytest.raises(grins_build.GrinsBuildError, match="environmental-data-storage"):
        grins_build.build_grins(inputs, pin, archive_out)
    assert not archive_out.exists()


def test_registry_failures_duplicate_empty_and_bad_header(tmp_path, monkeypatch):
    duplicate = _registry_rows()
    duplicate.append(list(duplicate[0]))
    case = tmp_path / "dup"
    inputs, pin, _ = make_inputs(
        case, monkeypatch, registry_payload=_registry_bytes(duplicate)
    )
    with pytest.raises(grins_build.GrinsBuildError, match="duplicate AirQualityStation"):
        grins_build.build_grins(inputs, pin, case / "out")

    empty = _registry_rows()
    empty[0][0] = "   "
    case = tmp_path / "empty"
    inputs, pin, _ = make_inputs(
        case, monkeypatch, registry_payload=_registry_bytes(empty)
    )
    with pytest.raises(grins_build.GrinsBuildError, match="empty AirQualityStation"):
        grins_build.build_grins(inputs, pin, case / "out")

    case = tmp_path / "bad-header"
    bad = _registry_bytes().replace(
        b"AirQualityStation,", b"Station,", 1
    )
    inputs, pin, _ = make_inputs(case, monkeypatch, registry_payload=bad)
    with pytest.raises(grins_build.GrinsBuildError, match="header"):
        grins_build.build_grins(inputs, pin, case / "out")


def test_daily_failures_header_dates_orphans_and_duplicates(tmp_path, monkeypatch):
    # Missing/unexpected/reordered column in one partition header.
    case = tmp_path / "bad-header"
    daily = _daily_payloads()
    header = list(grins_build.DAILY_COLUMNS)
    header[-1] = "CL_unexpected"
    daily["daily_2023"] = _daily_bytes([], header=header)
    inputs, pin, _ = make_inputs(case, monkeypatch, daily_payloads=daily)
    with pytest.raises(grins_build.GrinsBuildError, match="header"):
        grins_build.build_grins(inputs, pin, case / "out")

    # Duplicate header names.
    case = tmp_path / "dup-header"
    daily = _daily_payloads()
    header = list(grins_build.DAILY_COLUMNS)
    header[-1] = header[-2]
    daily["daily_2023"] = _daily_bytes([], header=header)
    inputs, pin, _ = make_inputs(case, monkeypatch, daily_payloads=daily)
    with pytest.raises(grins_build.GrinsBuildError, match="header"):
        grins_build.build_grins(inputs, pin, case / "out")

    # Invalid date and out-of-range date.
    for name, date in (("invalid-date", "2013-02-30"), ("out-of-range", "2024-01-01")):
        case = tmp_path / name
        daily = _daily_payloads()
        daily["daily_2023"] = _daily_bytes([
            ("ST002", date, {"AQ_mean_NO2": "1.0"})
        ])
        inputs, pin, _ = make_inputs(case, monkeypatch, daily_payloads=daily)
        with pytest.raises(grins_build.GrinsBuildError, match="invalid dates|orphan"):
            grins_build.build_grins(inputs, pin, case / "out")

    # Orphan station.
    case = tmp_path / "orphan"
    daily = _daily_payloads()
    daily["daily_2023"] = _daily_bytes([
        ("NOPE", "2023-12-31", {"AQ_mean_NO2": "1.0"})
    ])
    inputs, pin, _ = make_inputs(case, monkeypatch, daily_payloads=daily)
    with pytest.raises(grins_build.GrinsBuildError, match="orphan|invalid dates"):
        grins_build.build_grins(inputs, pin, case / "out")

    # Duplicate station/date across two files.
    case = tmp_path / "duplicate"
    daily = _daily_payloads()
    daily["daily_2023"] = _daily_bytes([
        ("001ST", "2013-01-01", {"AQ_mean_NO2": "1.0"})
    ])
    inputs, pin, _ = make_inputs(case, monkeypatch, daily_payloads=daily)
    with pytest.raises(grins_build.GrinsBuildError, match="duplicate"):
        grins_build.build_grins(inputs, pin, case / "out")
