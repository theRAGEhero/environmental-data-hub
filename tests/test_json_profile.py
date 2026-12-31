import json
from pathlib import Path

import pytest

from edh.catalog import Dataset, Distribution
from edh.profile import profile_json, profile_json_records, profile_jsonstat, profile_snapshot, profile_geojson
from edh.storage import digest


def write_json(path: Path, document) -> Path:
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


def test_jsonstat_flattens_dimensions_and_reports_missing_cells(tmp_path):
    document = {
        "version": "2.0",
        "class": "dataset",
        "label": "Fixture rates",
        "source": "Fixture source",
        "updated": "2026-06-08T23:00:00+02:00",
        "id": ["unit", "sex", "age", "icd10", "geo", "time"],
        "size": [1, 2, 2, 2, 2, 2],
        "dimension": {
            "unit": {"label": "Unit", "category": {"index": {"RT": 0}, "label": {"RT": "Rate"}}},
            "sex": {"label": "Sex", "category": {"index": ["T", "M"], "label": {"T": "Total", "M": "Males"}}},
            "age": {"label": "Age", "category": {"index": {"TOTAL": 0, "Y_LT65": 1}}},
            "icd10": {"label": "ICD-10", "category": {"index": {"A00": 0, "C00": 1}}},
            "geo": {"label": "Geo", "category": {"index": {"IT": 0, "ITF": 1}}},
            "time": {"label": "Time", "category": {"index": {"2011": 0, "2023": 1}}},
        },
        # Linear index with time varying fastest; index 0 = RT/T/TOTAL/A00/IT/2011,
        # index 3 = RT/T/TOTAL/A00/IT/2023.
        "value": {"0": 12.5, "3": 10.0, "6": 8.0},
        "status": {"3": "e"},
    }
    path = write_json(tmp_path / "rates.json", document)
    profile = profile_jsonstat(path, "eurostat-hlth-cd-asdr2-fixture")
    assert profile["record_count"] == 3
    assert profile["grid_cells"] == 32
    assert profile["missing_cells"] == 29
    assert profile["duplicate_rows_after_first"] == 0
    assert profile["all_null_rows"] == 0
    names = [column["name"] for column in profile["columns"]]
    assert names == ["unit", "sex", "age", "icd10", "geo", "time", "value", "status"]
    columns = {column["name"]: column for column in profile["columns"]}
    assert columns["status"]["null_count"] == 2
    assert columns["status"]["distinct_non_null_count"] == 1
    assert columns["value"]["read_type"] == "number"
    assert columns["value"]["distinct_non_null_count"] == 3
    checks = profile["documented_field_checks"]
    assert checks["observation_start"] == "2011"
    assert checks["observation_end"] == "2023"
    assert checks["dataset_label"] == "Fixture rates"
    assert checks["dimensions"]["icd10"]["categories"] == {"A00": None, "C00": None}
    assert checks["dimensions"]["geo"]["categories"] == {"IT": None, "ITF": None}
    assert checks["dimension_codes"]["age"] == ["TOTAL", "Y_LT65"]
    assert checks["dimension_codes"]["icd10"] == ["A00", "C00"]
    assert "standardised" in checks["indicator_definition"].lower()
    assert "not an incidence" in checks["interpretation"].lower()


def test_jsonstat_linear_index_decode_and_duplicate_detection(tmp_path):
    document = {
        "class": "dataset",
        "id": ["geo", "time"],
        "size": [2, 2],
        "dimension": {
            "geo": {"category": {"index": {"IT": 0, "FR": 1}, "label": {"IT": "Italy", "FR": "France"}}},
            "time": {"category": {"index": {"2020": 0, "2021": 1}}}},
        "value": {"0": 1.0, "1": 2.0, "2": 1.0, "3": None},
    }
    path = write_json(tmp_path / "grid.json", document)
    profile = profile_jsonstat(path, "fixture")
    assert profile["record_count"] == 4
    assert profile["grid_cells"] == 4
    assert profile["explicit_null_cells"] == 1
    assert profile["omitted_cells"] == 0
    assert profile["missing_cells"] == 1
    assert profile["documented_field_checks"]["observed_value_cells"] == 3
    assert profile["duplicate_rows_after_first"] == 0
    value_column = next(column for column in profile["columns"] if column["name"] == "value")
    assert value_column["null_count"] == 1
    assert value_column["read_type"] == "null|number"
    checks = profile["documented_field_checks"]
    assert checks["observation_start"] == "2020"
    assert checks["observation_end"] == "2021"


def test_json_records_wrapper_profiles_and_wise_checks(tmp_path):
    document = {
        "source": "WISE recovered wrapper",
        "recovered": True,
        "nested_config": {"x": 1},
        "records": [
            {"id": "a", "cYear": 2021, "status": "Good", "value": 1},
            {"id": "b", "cYear": 2022, "status": "Poor", "value": 2},
            {"id": "b", "cYear": 2022, "status": "Poor", "value": 2},
            {"id": None, "cYear": None, "status": None, "value": None},
        ],
    }
    path = write_json(tmp_path / "records.json", document)
    profile = profile_json_records(path, "eea-wise-wfd-2022-it-status-recovered")
    assert profile["record_count"] == 4
    assert profile["duplicate_rows_after_first"] == 1
    assert profile["all_null_rows"] == 1
    columns = {column["name"]: column for column in profile["columns"]}
    assert [column["name"] for column in profile["columns"]] == ["id", "cYear", "status", "value"]
    assert columns["status"]["null_count"] == 1
    assert columns["status"]["distinct_non_null_count"] == 2
    assert columns["id"]["distinct_non_null_count"] == 2
    assert columns["id"]["null_count"] == 1
    checks = profile["documented_field_checks"]
    assert checks["wrapper_metadata"] == {
        "source": "WISE recovered wrapper", "recovered": True}
    assert checks["wrapper_non_scalar_metadata"] == [{"key": "nested_config", "type": "object"}]
    assert checks["cYear_range"] == {
        "field": "cYear", "minimum": 2021, "maximum": 2022, "non_null_count": 3}
    assert checks["status_fields"]["status"]["limit"] == 30
    assert checks["status_fields"]["status"]["top_values"] == [["Poor", 2], ["Good", 1]]
    assert "no compliance, health or causal meaning" in checks["interpretation"]


def test_json_dispatch_geometry_geojson_and_errors(tmp_path):
    geojson = {
        "type": "FeatureCollection",
        "features": [{"type": "Feature", "id": "a",
                      "geometry": {"type": "Point", "coordinates": [1, 2]},
                      "properties": {"status": "open"}}],
    }
    path = write_json(tmp_path / "features.json", geojson)
    profile = profile_json(path, "fixture", "EPSG:4326")
    assert profile["record_count"] == 1
    assert profile["geometry"]["types"] == {"Point": 1}
    assert profile == profile_geojson(path, "fixture", "EPSG:4326")

    malformed = tmp_path / "bad.json"
    malformed.write_text("{not json", encoding="utf-8")
    with pytest.raises(ValueError, match="invalid JSON"):
        profile_json(malformed, "fixture")

    unsupported = write_json(tmp_path / "other.json", {"hello": "world"})
    with pytest.raises(ValueError, match="unsupported JSON payload"):
        profile_json(unsupported, "fixture")


def test_profile_snapshot_dispatches_jsonstat_and_preserves_raw_bytes(tmp_path):
    root = tmp_path / "store"
    directory = root / "raw" / "eurostat-hlth-cd-asdr2-fixture" / "snapshot"
    directory.mkdir(parents=True)
    document = {
        "class": "dataset",
        "id": ["geo", "time"],
        "size": [1, 2],
        "dimension": {
            "geo": {"category": {"index": {"IT": 0}, "label": {"IT": "Italy"}}},
            "time": {"category": {"index": {"2011": 0, "2023": 1}}},
        },
        "value": {"0": 1.0, "1": 2.0},
    }
    path = write_json(directory / "rates.json", document)
    raw_bytes = path.read_bytes()
    manifest = {
        "filename": path.name, "sha256": digest(path), "snapshot_id": "snapshot",
        "version": "1", "license": "CC-BY-4.0", "dataset_id": "eurostat-hlth-cd-asdr2-fixture",
        "subset": "test", "crs": None,
    }
    dataset = Dataset(
        id="eurostat-hlth-cd-asdr2-fixture", name="Health fixture", domain="health",
        license="CC-BY-4.0",
        distribution=Distribution(url="https://example.test/rates.json", filename=path.name,
                                  format="json", authentication="none"),
    )
    profile = profile_snapshot(dataset, directory, manifest, root, 1_000_000, 10_000)
    [table] = profile["files"]
    assert table["format"] == "json"
    assert table["record_count"] == 2
    assert table["missing_cells"] == 0
    assert profile["technical_validation"]["all_files_profiled"] is True
    assert path.read_bytes() == raw_bytes


def test_jsonstat_sparse_time_bounds_and_unverified_unit(tmp_path):
    document = {
        "class": "dataset", "id": ["unit", "time"], "size": [1, 2],
        "dimension": {
            "unit": {"category": {"index": {"NR": 0}}},
            "time": {"category": {"index": {"2011": 0, "2023": 1}}}},
        "value": {"0": 1.25},
    }
    profile = profile_jsonstat(write_json(tmp_path / "sparse.json", document),
                               "eurostat-hlth-cd-asdr2-italy")
    checks = profile["documented_field_checks"]
    assert checks["observation_start"] == "2011"
    assert checks["observation_end"] == "2011"
    assert checks["declared_time_end"] == "2023"
    assert profile["missing_cells"] == 1
    assert checks["interpretation_status"].startswith("unresolved:")
    assert "indicator_definition" not in checks


def test_jsonstat_dense_arrays_and_status_only_cells(tmp_path):
    document = {
        "class": "dataset", "id": ["time"], "size": [2],
        "dimension": {"time": {"category": {"index": {"2020": 0, "2021": 1}}}},
        "value": [1.0, 2.0], "status": ["e", "a"],
    }
    dense = profile_jsonstat(write_json(tmp_path / "dense.json", document), "fixture")
    assert dense["record_count"] == 2 and dense["missing_cells"] == 0
    assert dense["explicit_null_cells"] == 0 and dense["omitted_cells"] == 0
    assert dense["documented_field_checks"]["status_value_counts"] == {"e": 1, "a": 1}
    sparse = {
        "class": "dataset", "id": ["time"], "size": [2],
        "dimension": {"time": {"category": {"index": {"2020": 0, "2021": 1}}}},
        "value": {"0": 1.0}, "status": {"1": "e"},
    }
    result = profile_jsonstat(write_json(tmp_path / "status-only.json", sparse), "fixture")
    assert result["record_count"] == 2
    assert result["explicit_null_cells"] == 0
    assert result["omitted_cells"] == 1
    assert result["missing_cells"] == 1
    assert result["documented_field_checks"]["status_only_cells"] == 1
    status_col = next(c for c in result["columns"] if c["name"] == "status")
    assert status_col["null_count"] == 1


def test_jsonstat_explicit_null_omitted_and_status_only_missingness(tmp_path):
    document = {
        "class": "dataset", "id": ["time"], "size": [4],
        "dimension": {"time": {"category": {"index": {
            "2020": 0, "2021": 1, "2022": 2, "2023": 3}}}},
        "value": {"0": 1.0, "1": None}, "status": {"2": "e"},
    }
    result = profile_jsonstat(write_json(tmp_path / "sparse-null.json", document), "fixture")
    assert result["grid_cells"] == 4
    assert result["record_count"] == 3  # present value, explicit null and status-only rows
    assert result["explicit_null_cells"] == 1
    assert result["omitted_cells"] == 2  # status-only cell 2 + completely absent cell 3
    assert result["missing_cells"] == 3
    assert result["missing_cells"] == result["explicit_null_cells"] + result["omitted_cells"]
    checks = result["documented_field_checks"]
    assert checks["observed_value_cells"] == 1
    assert checks["status_only_cells"] == 1
    value_column = next(c for c in result["columns"] if c["name"] == "value")
    assert value_column["null_count"] == 2  # explicit null + status-only row
    assert value_column["distinct_non_null_count"] == 1

    dense_document = {
        "class": "dataset", "id": ["time"], "size": [3],
        "dimension": {"time": {"category": {"index": {
            "2020": 0, "2021": 1, "2022": 2}}}},
        "value": [1.0, None, 0.0],
    }
    dense = profile_jsonstat(
        write_json(tmp_path / "dense-null.json", dense_document), "fixture")
    assert dense["record_count"] == 3
    assert dense["explicit_null_cells"] == 1
    assert dense["omitted_cells"] == 0
    assert dense["missing_cells"] == 1
    assert dense["documented_field_checks"]["observed_value_cells"] == 2

    short_document = {
        "class": "dataset", "id": ["time"], "size": [3],
        "dimension": {"time": {"category": {"index": {
            "2020": 0, "2021": 1, "2022": 2}}}},
        "value": [1.0, None],
    }
    short = profile_jsonstat(write_json(tmp_path / "short-dense.json", short_document), "fixture")
    assert short["record_count"] == 2
    assert short["explicit_null_cells"] == 1
    assert short["omitted_cells"] == 1
    assert short["missing_cells"] == 2
    assert short["documented_field_checks"]["observed_value_cells"] == 1


def test_jsonstat_rejects_incomplete_duplicate_and_noncanonical_indices(tmp_path):
    incomplete = {
        "class": "dataset", "id": ["time"], "size": [2],
        "dimension": {"time": {"category": {"index": {"2020": 0}}}},
        "value": {"0": 1.0},
    }
    with pytest.raises(ValueError, match="incomplete/oversized"):
        profile_jsonstat(write_json(tmp_path / "incomplete.json", incomplete), "fixture")
    duplicate = {
        "class": "dataset", "id": ["geo"], "size": [2],
        "dimension": {"geo": {"category": {"index": {"IT": 0, "FR": 0}}}},
        "value": {"0": 1.0},
    }
    with pytest.raises(ValueError, match="duplicate category index position"):
        profile_jsonstat(write_json(tmp_path / "duplicate.json", duplicate), "fixture")
    noncanonical = {
        "class": "dataset", "id": ["time"], "size": [2],
        "dimension": {"time": {"category": {"index": {"2020": 0, "2021": 1}}}},
        "value": {"00": 1.0},
    }
    with pytest.raises(ValueError, match="invalid JSON-stat linear index"):
        profile_jsonstat(write_json(tmp_path / "noncanonical.json", noncanonical), "fixture")


def test_json_records_full_frequencies_and_mixed_years(tmp_path):
    records = [{"id": str(i), "cYear": "unknown", "status": f"st{i}"} for i in range(105)]
    records += [{"id": f"d{i}", "cYear": 2022, "status": "dominant"} for i in range(5)]
    document = {"records": records}
    profile = profile_json_records(write_json(tmp_path / "records.json", document),
                                   "eea-wise-wfd-2022-it-status-recovered")
    top = profile["documented_field_checks"]["status_fields"]["status"]["top_values"]
    assert top[0] == ["dominant", 5]
    years = profile["documented_field_checks"]["cYear_range"]
    assert years["minimum"] == years["maximum"] == 2022.0
    assert years["non_numeric_count"] == 105
