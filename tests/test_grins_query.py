import base64
import hashlib
import json
import os
import shutil

import pytest

from test_grins_build import (
    INPUT_NAMES,
    SNAPSHOTS,
    SYNTH_WS1,
    SYNTH_WS2,
    make_inputs,
)
from edh import grins_build
from edh.build_bundle import canonical_json_bytes
from edh.grins_query import (
    GRINS_RELEASE,
    INTERNAL_VISIBILITY,
    MAX_COUNTS_BYTES,
    MAX_CURSOR_OFFSET,
    PUBLICATION_STATE,
    GrinsQuery,
    GrinsQueryError,
)

ROLES = (
    "station_registry",
    "daily_2013_2014",
    "daily_2015_2016",
    "daily_2017_2018",
    "daily_2019_2020",
    "daily_2021_2022",
    "daily_2023",
)
DATASET_IDS = {
    "station_registry": "grins-aqclim-station-registry",
    "daily_2013_2014": "grins-aqclim-2013-2014",
    "daily_2015_2016": "grins-aqclim-2015-2016",
    "daily_2017_2018": "grins-aqclim-2017-2018",
    "daily_2019_2020": "grins-aqclim-2019-2020",
    "daily_2021_2022": "grins-aqclim-2021-2022",
    "daily_2023": "grins-aqclim-2023",
}


@pytest.fixture
def bundle(tmp_path, monkeypatch):
    inputs, pin, _payloads = make_inputs(tmp_path, monkeypatch)
    result = grins_build.build_grins(inputs, pin, tmp_path / "built")
    return result.version_dir


def _copy_bundle(bundle, tmp_path, name):
    destination = tmp_path / name
    shutil.copytree(bundle, destination)
    return destination


def _forge_cursor(*, release, kind, filter_value, limit, offset, prefix):
    payload = {
        "v": 1,
        "release": release,
        "kind": kind,
        "filter": filter_value,
        "limit": limit,
        "offset": offset,
    }
    canonical = json.dumps(
        payload, ensure_ascii=True, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    payload["integrity"] = hashlib.sha256(prefix + canonical).hexdigest()[:32]
    raw = json.dumps(
        payload, ensure_ascii=True, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _replace_artifact_bytes(bundle, artifact, data):
    path = bundle / artifact
    path.write_bytes(data)
    manifest_path = bundle / "manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    for entry in manifest["artifacts"]:
        if entry["name"] == artifact:
            entry["bytes"] = len(data)
            entry["sha256"] = hashlib.sha256(data).hexdigest()
            break
    manifest_path.write_bytes(canonical_json_bytes(manifest))


def _rewrite_artifact(bundle, artifact, transform, work_dir):
    import duckdb

    original = bundle / artifact
    temporary = work_dir / f"rewrite-{artifact}"
    with duckdb.connect(config={
        "autoload_known_extensions": "false",
        "autoinstall_known_extensions": "false",
        "threads": "1",
    }) as database:
        database.execute(
            f"CREATE TABLE t AS SELECT * FROM read_parquet('{original}')"
        )
        transform(database, original)
        database.execute(
            f"COPY t TO '{temporary}' (FORMAT PARQUET)"
        )
    os.replace(temporary, original)
    manifest_path = bundle / "manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    for entry in manifest["artifacts"]:
        if entry["name"] == artifact:
            data = original.read_bytes()
            entry["bytes"] = len(data)
            entry["sha256"] = hashlib.sha256(data).hexdigest()
            break
    manifest_path.write_bytes(canonical_json_bytes(manifest))


def test_manifest_tamper_path_guards_and_release_validation(tmp_path, bundle):
    query = GrinsQuery(bundle)
    assert query.product_release == bundle.name
    assert query.grins_release == GRINS_RELEASE

    tampered = _copy_bundle(bundle, tmp_path, "tampered")
    path = tampered / "stations.parquet"
    data = bytearray(path.read_bytes())
    data[-1] ^= 0xFF
    path.write_bytes(bytes(data))
    with pytest.raises(GrinsQueryError, match="SHA-256|size mismatch"):
        GrinsQuery(tampered)

    missing = _copy_bundle(bundle, tmp_path, "missing")
    (missing / "variable_support.parquet").unlink()
    with pytest.raises(GrinsQueryError, match="bundle"):
        GrinsQuery(missing)

    unexpected = _copy_bundle(bundle, tmp_path, "unexpected")
    (unexpected / "extra.parquet").write_bytes(b"x")
    with pytest.raises(GrinsQueryError, match="bundle"):
        GrinsQuery(unexpected)

    symlinked = _copy_bundle(bundle, tmp_path, "symlinked")
    artifact = symlinked / "station_grid.parquet"
    external = tmp_path / "external-grid.parquet"
    shutil.copy2(artifact, external)
    artifact.unlink()
    os.symlink(external, artifact)
    with pytest.raises(GrinsQueryError, match="symlink"):
        GrinsQuery(symlinked)

    archive_bundle = tmp_path / "environmental-data-storage" / "raw" / "release"
    with pytest.raises(GrinsQueryError, match="environmental-data-storage") as info:
        GrinsQuery(archive_bundle)
    assert info.value.code == "invalid_bundle"

    target = tmp_path / "environmental-data-storage" / "raw"
    target.mkdir(parents=True)
    (target / "release").mkdir()
    link = tmp_path / "archive-alias"
    os.symlink(target, link)
    with pytest.raises(GrinsQueryError, match="environmental-data-storage"):
        GrinsQuery(link / "release")

    unsafe = _copy_bundle(bundle, tmp_path, 'release-"<&')
    with pytest.raises(GrinsQueryError, match="safe URL identifier") as info:
        GrinsQuery(unsafe)
    assert info.value.code == "invalid_bundle"
    assert str(tmp_path) not in str(info.value)


def test_semantic_referential_validation_failures(tmp_path, bundle):
    work = tmp_path / "rewrite-work"
    work.mkdir()

    duplicate_station = _copy_bundle(bundle, tmp_path, "duplicate-station")
    _rewrite_artifact(
        duplicate_station,
        "stations.parquet",
        lambda database, original: database.execute(
            f"INSERT INTO t SELECT * FROM read_parquet('{original}') "
            "WHERE station_code = '001ST' LIMIT 1"
        ),
        work,
    )
    with pytest.raises(GrinsQueryError) as info:
        GrinsQuery(duplicate_station)
    assert info.value.code == "invalid_bundle"
    assert str(tmp_path) not in str(info.value)

    missing_grid = _copy_bundle(bundle, tmp_path, "missing-grid")
    _rewrite_artifact(
        missing_grid,
        "station_grid.parquet",
        lambda database, _original: database.execute(
            "DELETE FROM t WHERE station_code = 'ST005'"
        ),
        work,
    )
    with pytest.raises(GrinsQueryError) as info:
        GrinsQuery(missing_grid)
    assert info.value.code == "invalid_bundle"

    orphan_variable = _copy_bundle(bundle, tmp_path, "orphan-variable")
    _rewrite_artifact(
        orphan_variable,
        "variable_support.parquet",
        lambda database, _original: database.execute(
            "UPDATE t SET station_code = 'GHOST' "
            "WHERE station_code = 'ST005' AND column_ordinal = 1"
        ),
        work,
    )
    with pytest.raises(GrinsQueryError) as info:
        GrinsQuery(orphan_variable)
    assert info.value.code == "invalid_bundle"

    bad_sum = _copy_bundle(bundle, tmp_path, "bad-sum")
    _rewrite_artifact(
        bad_sum,
        "variable_support.parquet",
        lambda database, _original: database.execute(
            "UPDATE t SET raw_missing_tokens = raw_missing_tokens + 1 "
            "WHERE station_code = '001ST' AND column_ordinal = 1"
        ),
        work,
    )
    with pytest.raises(GrinsQueryError) as info:
        GrinsQuery(bad_sum)
    assert info.value.code == "invalid_bundle"

    negative = _copy_bundle(bundle, tmp_path, "negative")
    _rewrite_artifact(
        negative,
        "variable_support.parquet",
        lambda database, _original: database.execute(
            "UPDATE t SET grid_slots = -1 "
            "WHERE station_code = '001ST' AND column_ordinal = 1"
        ),
        work,
    )
    with pytest.raises(GrinsQueryError) as info:
        GrinsQuery(negative)
    assert info.value.code == "invalid_bundle"

    inflated = _copy_bundle(bundle, tmp_path, "inflated")
    _rewrite_artifact(
        inflated,
        "variable_support.parquet",
        lambda database, _original: database.execute(
            "UPDATE t SET grid_slots = grid_slots + 1, "
            "raw_missing_tokens = raw_missing_tokens + 1 "
            "WHERE station_code = '001ST' AND column_ordinal = 1"
        ),
        work,
    )
    with pytest.raises(GrinsQueryError) as info:
        GrinsQuery(inflated)
    assert info.value.code == "invalid_bundle"

    eligible = _copy_bundle(bundle, tmp_path, "eligible")
    _rewrite_artifact(
        eligible,
        "variable_support.parquet",
        lambda database, _original: database.execute(
            "UPDATE t SET eligible_values = 1.0 "
            "WHERE station_code = '001ST' AND column_ordinal = 1"
        ),
        work,
    )
    with pytest.raises(GrinsQueryError) as info:
        GrinsQuery(eligible)
    assert info.value.code == "invalid_bundle"

    grid_mismatch = _copy_bundle(bundle, tmp_path, "grid-mismatch")
    _rewrite_artifact(
        grid_mismatch,
        "station_grid.parquet",
        lambda database, _original: database.execute(
            "UPDATE t SET grid_rows_present = 5, distinct_dates = 5, "
            "missing_calendar_dates = 4017 - 5 "
            "WHERE station_code = '001ST'"
        ),
        work,
    )
    with pytest.raises(GrinsQueryError) as info:
        GrinsQuery(grid_mismatch)
    assert info.value.code == "invalid_bundle"

    bad_grid_formula = _copy_bundle(bundle, tmp_path, "bad-grid-formula")
    _rewrite_artifact(
        bad_grid_formula,
        "station_grid.parquet",
        lambda database, _original: database.execute(
            "UPDATE t SET missing_calendar_dates = missing_calendar_dates + 1 "
            "WHERE station_code = '001ST'"
        ),
        work,
    )
    with pytest.raises(GrinsQueryError) as info:
        GrinsQuery(bad_grid_formula)
    assert info.value.code == "invalid_bundle"

    bad_release = _copy_bundle(bundle, tmp_path, "bad-release")
    _rewrite_artifact(
        bad_release,
        "stations.parquet",
        lambda database, _original: database.execute(
            "UPDATE t SET grins_release = 'other-release' "
            "WHERE station_code = '001ST'"
        ),
        work,
    )
    with pytest.raises(GrinsQueryError) as info:
        GrinsQuery(bad_release)
    assert info.value.code == "invalid_bundle"


def test_counts_validation_provenance_and_summary_source(tmp_path, bundle):
    query = GrinsQuery(bundle)
    provenance = query.provenance()
    assert [entry["snapshot_id"] for entry in provenance] == [
        SNAPSHOTS[role] for role in ROLES
    ]
    assert [entry["source_input"] for entry in provenance] == [
        INPUT_NAMES[role] for role in ROLES
    ]

    invalid_json = _copy_bundle(bundle, tmp_path, "counts-json")
    _replace_artifact_bytes(invalid_json, "counts.json", b"{not valid json")
    with pytest.raises(GrinsQueryError, match="counts") as info:
        GrinsQuery(invalid_json)
    assert info.value.code == "invalid_bundle"

    oversized = _copy_bundle(bundle, tmp_path, "counts-oversized")
    _replace_artifact_bytes(
        oversized, "counts.json", b"{" + b" " * MAX_COUNTS_BYTES + b"}"
    )
    with pytest.raises(GrinsQueryError, match="counts") as info:
        GrinsQuery(oversized)
    assert info.value.code == "invalid_bundle"

    counts = json.loads((bundle / "counts.json").read_bytes())

    missing_snapshot = json.loads(json.dumps(counts))
    del missing_snapshot["daily_partitions"][0]["snapshot_id"]
    case = _copy_bundle(bundle, tmp_path, "counts-missing-snapshot")
    _replace_artifact_bytes(
        case, "counts.json", canonical_json_bytes(missing_snapshot)
    )
    with pytest.raises(GrinsQueryError, match="counts") as info:
        GrinsQuery(case)
    assert info.value.code == "invalid_bundle"

    missing_role = json.loads(json.dumps(counts))
    missing_role["daily_partitions"] = missing_role["daily_partitions"][:-1]
    case = _copy_bundle(bundle, tmp_path, "counts-missing-role")
    _replace_artifact_bytes(
        case, "counts.json", canonical_json_bytes(missing_role)
    )
    with pytest.raises(GrinsQueryError, match="counts") as info:
        GrinsQuery(case)
    assert info.value.code == "invalid_bundle"

    bad_total = json.loads(json.dumps(counts))
    bad_total["grid"]["total_rows"] += 1
    case = _copy_bundle(bundle, tmp_path, "counts-total-mismatch")
    _replace_artifact_bytes(case, "counts.json", canonical_json_bytes(bad_total))
    with pytest.raises(GrinsQueryError, match="counts") as info:
        GrinsQuery(case)
    assert info.value.code == "invalid_bundle"

    bad_duplicate = json.loads(json.dumps(counts))
    bad_duplicate["grid"]["duplicate_day_keys"] = 1
    case = _copy_bundle(bundle, tmp_path, "counts-duplicate-mismatch")
    _replace_artifact_bytes(
        case, "counts.json", canonical_json_bytes(bad_duplicate)
    )
    with pytest.raises(GrinsQueryError, match="counts") as info:
        GrinsQuery(case)
    assert info.value.code == "invalid_bundle"

    missing_input = _copy_bundle(bundle, tmp_path, "missing-input-role")
    manifest_path = missing_input / "manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    manifest["inputs"] = [
        entry for entry in manifest["inputs"]
        if entry["role"] != "daily_2023"
    ]
    manifest_path.write_bytes(canonical_json_bytes(manifest))
    with pytest.raises(GrinsQueryError, match="inputs|provenance") as info:
        GrinsQuery(missing_input)
    assert info.value.code == "invalid_bundle"

    changed_summary_counts = json.loads(json.dumps(counts))
    changed_summary_counts["grid"]["orphan_rows"] = 2
    case = _copy_bundle(bundle, tmp_path, "counts-summary-values")
    _replace_artifact_bytes(
        case, "counts.json", canonical_json_bytes(changed_summary_counts)
    )
    changed_query = GrinsQuery(case)
    summary = changed_query.station_summary()
    assert summary["calendar_grid"]["distinct_dates"] == 7
    assert summary["calendar_grid"]["orphan_rows"] == 2


def test_search_ranking_pagination_and_cursor_binding(tmp_path, bundle):
    query = GrinsQuery(bundle)
    all_results = query.search_stations()
    assert all_results["query"] == ""
    assert all_results["limit"] == 50
    assert all_results["total"] == 6
    assert all_results["next_cursor"] is None
    assert [item["station_code"] for item in all_results["items"]] == [
        "0001", "001ST", "ST002", "ST003", "ST004", "ST005"
    ]
    for item in all_results["items"]:
        assert set(item) == {
            "station_code",
            "registry_municipality_name",
            "registry_municipality_code",
            "station_type_raw",
            "station_area_raw",
            "coordinate_status",
            "has_valid_registry_coordinate",
        }
        assert item["has_valid_registry_coordinate"] == (
            item["coordinate_status"] == "valid"
        )
    by_code = {item["station_code"]: item for item in all_results["items"]}
    assert by_code["001ST"]["registry_municipality_name"] == "Roma"
    assert by_code["001ST"]["has_valid_registry_coordinate"] is True
    assert by_code["0001"]["registry_municipality_name"] == " Città di Test "
    assert by_code["ST002"]["coordinate_status"] == "outside_expected_bbox"
    assert by_code["ST002"]["has_valid_registry_coordinate"] is False

    roma = query.search_stations(q="roma")
    assert [item["station_code"] for item in roma["items"]] == [
        "001ST", "ST003"
    ]
    accent = query.search_stations(q="  Città  ")
    assert accent["query"] == "Città"
    assert [item["station_code"] for item in accent["items"]] == ["0001"]
    exact = query.search_stations(q="001ST")
    assert exact["items"][0]["station_code"] == "001ST"
    assert exact["total"] == 1
    code_contains = query.search_stations(q="001")
    assert [item["station_code"] for item in code_contains["items"]] == [
        "0001", "001ST"
    ]
    for query_code in ("058091", "58091"):
        municipality = query.search_stations(q=query_code)
        assert [item["station_code"] for item in municipality["items"]] == [
            "001ST", "ST003"
        ]
    for query_code in ("058092", "58092"):
        municipality = query.search_stations(q=query_code)
        assert [item["station_code"] for item in municipality["items"]] == [
            "0001"
        ]
    leading_zero = query.search_stations(q="0001")
    assert leading_zero["items"][0]["station_code"] == "0001"
    assert leading_zero["total"] == 1

    page1 = query.search_stations(limit=2)
    assert [item["station_code"] for item in page1["items"]] == [
        "0001", "001ST"
    ]
    assert page1["next_cursor"]
    page2 = query.search_stations(limit=2, cursor=page1["next_cursor"])
    assert [item["station_code"] for item in page2["items"]] == [
        "ST002", "ST003"
    ]
    page3 = query.search_stations(limit=2, cursor=page2["next_cursor"])
    assert [item["station_code"] for item in page3["items"]] == [
        "ST004", "ST005"
    ]
    assert page3["next_cursor"] is None

    for bad_limit in (0, 101, -1, True, False, "5", 1.0, None):
        with pytest.raises(GrinsQueryError) as info:
            query.search_stations(limit=bad_limit)
        assert info.value.code == "invalid_limit"
    for bad_q in (5, None, ["x"], "x" * 201):
        with pytest.raises(GrinsQueryError) as info:
            query.search_stations(q=bad_q)
        assert info.value.code == "invalid_query"

    cursor = page1["next_cursor"]
    with pytest.raises(GrinsQueryError) as info:
        query.search_stations(q="roma", limit=2, cursor=cursor)
    assert info.value.code == "invalid_cursor"
    with pytest.raises(GrinsQueryError) as info:
        query.search_stations(limit=3, cursor=cursor)
    assert info.value.code == "invalid_cursor"
    with pytest.raises(GrinsQueryError) as info:
        query.search_stations(limit=2, cursor=cursor + "A")
    assert info.value.code == "invalid_cursor"
    with pytest.raises(GrinsQueryError) as info:
        query.search_stations(limit=2, cursor="bad!!")
    assert info.value.code == "invalid_cursor"

    other_release = _copy_bundle(bundle, tmp_path, "rel-other-2")
    other_query = GrinsQuery(other_release)
    with pytest.raises(GrinsQueryError) as info:
        other_query.search_stations(limit=2, cursor=cursor)
    assert info.value.code == "invalid_cursor"

    forged = _forge_cursor(
        release=bundle.name,
        kind="station_search",
        filter_value="",
        limit=50,
        offset=10**30,
        prefix=b"edh-grins-cursor-v1:",
    )
    with pytest.raises(GrinsQueryError) as info:
        query.search_stations(cursor=forged)
    assert info.value.code == "invalid_cursor"
    just_over = _forge_cursor(
        release=bundle.name,
        kind="station_search",
        filter_value="",
        limit=50,
        offset=MAX_CURSOR_OFFSET + 1,
        prefix=b"edh-grins-cursor-v1:",
    )
    with pytest.raises(GrinsQueryError) as info:
        query.search_stations(cursor=just_over)
    assert info.value.code == "invalid_cursor"


def test_profile_fields_raw_preservation_and_methodology(tmp_path, bundle):
    query = GrinsQuery(bundle)
    profile = query.station_profile("001ST")
    assert profile is not None
    assert set(profile) == {
        "identity",
        "registry",
        "coordinates",
        "registry_municipality",
        "geometric_candidate",
        "calendar_grid",
        "variable_support_summary",
        "methodology",
    }
    assert profile["identity"] == {
        "station_code": "001ST",
        "grins_release": GRINS_RELEASE,
        "visibility": INTERNAL_VISIBILITY,
        "publication_state": PUBLICATION_STATE,
        "registry_snapshot_id": SNAPSHOTS["station_registry"],
    }
    assert set(profile["registry"]) == {
        "source_row",
        "station_type_raw",
        "station_area_raw",
        "cod_rip",
        "cod_reg",
        "cod_prov",
        "cod_cm",
        "cod_uts",
        "pro_com_raw",
        "pro_com_t_raw",
        "comune_raw",
        "area_comune_raw",
        "area_comune_unit_status",
    }
    assert profile["registry"] == {
        "source_row": 2,
        "station_type_raw": "background",
        "station_area_raw": "urban",
        "cod_rip": "1",
        "cod_reg": "12",
        "cod_prov": "058",
        "cod_cm": "058",
        "cod_uts": "058091",
        "pro_com_raw": "58091",
        "pro_com_t_raw": "058091",
        "comune_raw": "Roma",
        "area_comune_raw": "1287.36",
        "area_comune_unit_status": "documented_unit_inconsistent_unresolved",
    }
    coordinates = profile["coordinates"]
    assert set(coordinates) == {
        "longitude_raw",
        "latitude_raw",
        "longitude",
        "latitude",
        "coordinate_status",
        "coordinate_reason",
        "source_order",
        "crs",
        "documented_coordinate_accuracy",
        "documented_reference_epoch",
        "altitude_raw",
        "altitude",
        "altitude_status",
        "altitude_unit",
        "altitude_unit_status",
        "note",
    }
    assert coordinates["longitude_raw"] == "12.5"
    assert coordinates["latitude_raw"] == "41.9"
    assert coordinates["longitude"] == pytest.approx(12.5)
    assert coordinates["latitude"] == pytest.approx(41.9)
    assert coordinates["coordinate_status"] == "valid"
    assert coordinates["coordinate_reason"] is None
    assert coordinates["source_order"] == "Longitude then Latitude per source header"
    assert coordinates["crs"] == "WGS 84 (EPSG:4326) per GRINS documentation"
    assert coordinates["documented_coordinate_accuracy"] is None
    assert coordinates["documented_reference_epoch"] is None
    assert coordinates["altitude_raw"] == "50.5"
    assert coordinates["altitude"] == pytest.approx(50.5)
    assert coordinates["altitude_status"] == "parsed"
    assert coordinates["altitude_unit"] is None
    assert coordinates["altitude_unit_status"] == "not_documented"
    assert isinstance(coordinates["note"], str)

    assert profile["registry_municipality"] == {
        "association_type": "source_registry_association",
        "code": "058091",
        "code_raw5": "58091",
        "name": "Roma",
        "boundary_vintage": None,
        "note": profile["registry_municipality"]["note"],
    }
    assert profile["geometric_candidate"] == {
        "status": "not_computed_pending_review",
        "candidate": None,
        "note": profile["geometric_candidate"]["note"],
    }
    grid = profile["calendar_grid"]
    assert grid["station_code"] == "001ST"
    assert grid["calendar_start"] == "2013-01-01"
    assert grid["calendar_end"] == "2023-12-31"
    assert grid["calendar_slots"] == 4017
    assert grid["grid_rows_present"] == 6
    assert grid["distinct_dates"] == 6
    assert grid["missing_calendar_dates"] == 4011
    assert grid["duplicate_day_keys"] == 0
    assert grid["grid_status"] == "partial_calendar_grid"
    assert grid["grid_note"] and grid["note"] == grid["grid_note"]

    summary = profile["variable_support_summary"]
    assert summary["variable_count"] == 57
    assert set(summary["families"]) == {
        "air_processed_summary", "climate_covariate"
    }
    air = summary["families"]["air_processed_summary"]
    climate = summary["families"]["climate_covariate"]
    assert air["variable_count"] == 48
    assert climate["variable_count"] == 9
    assert air["grid_slots"] == 48 * 6
    assert climate["grid_slots"] == 9 * 6
    assert air["raw_missing_tokens"] + air["raw_blank_tokens"] + air[
        "non_finite_tokens"
    ] + air["non_numeric_tokens"] + air["finite_parse_values"] == air["grid_slots"]
    assert climate["raw_missing_tokens"] + climate["raw_blank_tokens"] + climate[
        "non_finite_tokens"
    ] + climate["non_numeric_tokens"] + climate["finite_parse_values"] == climate[
        "grid_slots"
    ]
    assert air["eligible_values"] is None
    assert climate["eligible_values"] is None
    assert summary["eligibility_status"] == "withheld_pending_reviewed_rule"
    assert "not observation coverage" in summary["note"].lower()

    methodology = profile["methodology"]
    assert methodology["status"] == "review_pending"
    ids = [review["id"] for review in methodology["reviews"]]
    assert ids == sorted(ids)
    assert "ws3-grins-variable-support" in ids
    assert "ws3-grins-station-territory-context" in ids
    for review in methodology["reviews"]:
        assert set(review) == {
            "id", "status", "category", "problem", "questions_for_experts"
        }
        assert review["status"] == "awaiting_human_review"

    raw = query.station_profile("0001")
    assert raw["registry"]["comune_raw"] == " Città di Test "
    assert raw["registry"]["pro_com_raw"] == "58092"
    assert raw["registry"]["pro_com_t_raw"] == "058092"
    assert raw["coordinates"]["longitude_raw"] == " 13.1 "
    assert raw["coordinates"]["altitude_raw"] == " 12.0 "
    assert raw["coordinates"]["longitude"] == pytest.approx(13.1)
    assert raw["coordinates"]["altitude"] == pytest.approx(12.0)
    assert raw["coordinates"]["coordinate_status"] == (
        "ambiguous_duplicate_coordinate_pair"
    )
    assert query.station_profile("ST002")["coordinates"]["coordinate_status"] == (
        "outside_expected_bbox"
    )
    assert query.station_profile("ST004")["coordinates"]["coordinate_status"] == (
        "invalid_coordinate"
    )
    assert query.station_profile("ST005")["coordinates"]["coordinate_status"] == (
        "missing_coordinate"
    )
    assert query.station_profile("NOPE") is None
    for bad_code in ("bad code", "a" * 65, "", " x", 123, "summary"):
        with pytest.raises(GrinsQueryError) as info:
            query.station_profile(bad_code)
        assert info.value.code == "invalid_code"
    with pytest.raises(GrinsQueryError) as info:
        query.station_variables("summary")
    assert info.value.code == "invalid_code"

    missing_methodology = GrinsQuery(
        bundle, methodology_path=tmp_path / "missing.yaml"
    )
    assert missing_methodology.methodology_reviews() == []
    assert missing_methodology.station_profile("001ST")["methodology"] == {
        "status": "unknown", "reviews": []
    }


def test_station_variables_filters_pagination_and_cursor(bundle):
    query = GrinsQuery(bundle)
    all_rows = query.station_variables("001ST")
    assert all_rows is not None
    assert set(all_rows) == {
        "items", "total", "limit", "family", "next_cursor"
    }
    assert all_rows["total"] == 57
    assert all_rows["limit"] == 50
    assert all_rows["family"] is None
    items = all_rows["items"]
    assert len(items) == 50
    assert [item["column_ordinal"] for item in items] == list(range(1, 51))
    assert all_rows["next_cursor"]
    item_keys = {
        "station_code",
        "source_column",
        "variable_family",
        "variable_kind",
        "pollutant_or_parameter",
        "statistic",
        "column_ordinal",
        "grid_slots",
        "raw_missing_tokens",
        "raw_blank_tokens",
        "non_finite_tokens",
        "non_numeric_tokens",
        "finite_parse_values",
        "finite_zero_values",
        "finite_nonzero_values",
        "eligible_values",
        "eligibility_status",
        "documented_units",
        "units_status",
        "units_note",
        "variable_note",
    }
    for item in items:
        assert set(item) == item_keys
        assert item["eligible_values"] is None
        assert item["eligibility_status"] == "withheld_pending_reviewed_rule"
        assert item["variable_note"]
        assert item["finite_nonzero_values"] == (
            item["finite_parse_values"] - item["finite_zero_values"]
        )
    no2 = next(item for item in items if item["source_column"] == "AQ_mean_NO2")
    assert no2["variable_family"] == "air_processed_summary"
    assert no2["variable_kind"] == "air_processed_daily_statistic"
    assert no2["pollutant_or_parameter"] == "NO2"
    assert no2["statistic"] == "mean"
    assert no2["grid_slots"] == 6
    assert no2["raw_missing_tokens"] == 1
    assert no2["raw_blank_tokens"] == 1
    assert no2["non_finite_tokens"] == 1
    assert no2["non_numeric_tokens"] == 1
    assert no2["finite_parse_values"] == 2
    assert no2["finite_zero_values"] == 1
    assert no2["finite_nonzero_values"] == 1
    assert no2["documented_units"] == "µg/m³"
    assert no2["units_status"] == "documented"
    co = next(item for item in items if item["source_column"] == "AQ_mean_CO")
    assert co["documented_units"] is None
    assert co["units_status"] == "documented_conflict"
    assert "conflict" in co["units_note"].lower()

    page2 = query.station_variables(
        "001ST", limit=50, cursor=all_rows["next_cursor"]
    )
    assert [item["column_ordinal"] for item in page2["items"]] == list(
        range(51, 58)
    )
    assert page2["next_cursor"] is None

    air = query.station_variables("001ST", family="air_processed_summary")
    assert air["total"] == 48
    assert air["family"] == "air_processed_summary"
    assert len(air["items"]) == 48
    assert all(
        item["variable_family"] == "air_processed_summary"
        for item in air["items"]
    )
    climate = query.station_variables("001ST", family="climate_covariate")
    assert climate["total"] == 9
    assert [item["source_column"] for item in climate["items"]] == [
        "CL_blh", "CL_lai_hv", "CL_lai_lv", "CL_rh", "CL_ssr",
        "CL_t2m", "CL_tp", "CL_winddir", "CL_windspeed",
    ]
    assert climate["items"][0]["statistic"] is None
    t2m = next(
        item for item in climate["items"] if item["source_column"] == "CL_t2m"
    )
    assert t2m["documented_units"] == "°C"
    assert t2m["units_status"] == "documented"
    winddir = next(
        item for item in climate["items"] if item["source_column"] == "CL_winddir"
    )
    assert winddir["documented_units"] == "mode (1=N, 2=E, 3=S, 4=W)"

    assert query.station_variables("NOPE") is None
    with pytest.raises(GrinsQueryError) as info:
        query.station_variables("001ST", family="other")
    assert info.value.code == "invalid_query"
    with pytest.raises(GrinsQueryError) as info:
        query.station_variables("001ST", family="")
    assert info.value.code == "invalid_query"
    with pytest.raises(GrinsQueryError) as info:
        query.station_variables("001ST", limit=0)
    assert info.value.code == "invalid_limit"
    with pytest.raises(GrinsQueryError) as info:
        query.station_variables("bad code")
    assert info.value.code == "invalid_code"

    cursor = air["next_cursor"]
    if cursor is None:
        air_page = query.station_variables(
            "001ST", family="air_processed_summary", limit=10
        )
        cursor = air_page["next_cursor"]
    air_paged = query.station_variables(
        "001ST", family="air_processed_summary", limit=10
    )
    cursor = air_paged["next_cursor"]
    assert cursor
    with pytest.raises(GrinsQueryError) as info:
        query.station_variables(
            "001ST", family="climate_covariate", limit=10, cursor=cursor
        )
    assert info.value.code == "invalid_cursor"
    with pytest.raises(GrinsQueryError) as info:
        query.station_variables(
            "001ST", family="air_processed_summary", limit=20, cursor=cursor
        )
    assert info.value.code == "invalid_cursor"
    with pytest.raises(GrinsQueryError) as info:
        query.station_variables(
            "ST002", family="air_processed_summary", limit=10, cursor=cursor
        )
    assert info.value.code == "invalid_cursor"

    forged = _forge_cursor(
        release=bundle.name,
        kind="station_variables",
        filter_value={"station_code": "001ST", "family": None},
        limit=50,
        offset=10**30,
        prefix=b"edh-grins-cursor-v1:",
    )
    with pytest.raises(GrinsQueryError) as info:
        query.station_variables("001ST", cursor=forged)
    assert info.value.code == "invalid_cursor"


def test_provenance_limitations_summary_and_determinism(tmp_path, bundle):
    query = GrinsQuery(bundle)
    provenance = query.provenance()
    assert len(provenance) == 7
    assert [entry["role"] for entry in provenance] == list(ROLES)
    for entry in provenance:
        assert set(entry) == {
            "dataset_id",
            "publisher",
            "snapshot_id",
            "reference_period",
            "role",
            "source_input",
        }
        assert entry["publisher"] == "GRINS"
        assert entry["dataset_id"] == DATASET_IDS[entry["role"]]
        assert entry["snapshot_id"] == SNAPSHOTS[entry["role"]]
        assert entry["source_input"] == INPUT_NAMES[entry["role"]]
    expected_periods = {
        "station_registry": "2013-2023",
        "daily_2013_2014": "2013-2014",
        "daily_2015_2016": "2015-2016",
        "daily_2017_2018": "2017-2018",
        "daily_2019_2020": "2019-2020",
        "daily_2021_2022": "2021-2022",
        "daily_2023": "2023",
    }
    assert {
        entry["role"]: entry["reference_period"] for entry in provenance
    } == expected_periods

    limitations = query.limitations()
    assert limitations and all(isinstance(x, str) and x for x in limitations)
    joined = "\n".join(limitations).casefold()
    for needle in (
        "internal_only",
        "withheld",
        "griglia",
        "imputazione",
        "era5",
        "reanalisi",
        "conflitti",
        "geometrico",
        "eea",
        "revisione",
        "completezza",
    ):
        assert needle in joined

    reviews = query.methodology_reviews()
    ids = [review["id"] for review in reviews]
    assert ids == sorted(ids)
    assert "ws3-grins-variable-support" in ids
    assert "ws3-grins-station-territory-context" in ids
    assert all(review["status"] == "awaiting_human_review" for review in reviews)

    summary = query.station_summary()
    assert set(summary) == {
        "station_count",
        "coordinate_status_counts",
        "station_type_counts",
        "station_area_counts",
        "calendar_grid",
        "variables",
        "reference_period",
    }
    assert summary["station_count"] == 6
    assert summary["coordinate_status_counts"] == {
        "ambiguous_duplicate_coordinate_pair": 2,
        "invalid_coordinate": 1,
        "missing_coordinate": 1,
        "outside_expected_bbox": 1,
        "valid": 1,
    }
    assert summary["station_type_counts"] == {
        "background": 3, "industrial": 2, "traffic": 1
    }
    assert summary["station_area_counts"] == {
        "background": 1, "rural": 1, "suburban": 1, "urban": 3
    }
    grid = summary["calendar_grid"]
    assert grid == {
        "calendar_slots": 4017,
        "total_rows": 7,
        "unique_station_day_keys": 7,
        "distinct_dates": 7,
        "orphan_rows": 0,
        "duplicate_day_keys": 0,
        "min_date": "2013-01-01",
        "max_date": "2023-12-31",
        "grid_status_counts": {"partial_calendar_grid": 6},
    }
    variables = summary["variables"]
    assert variables["column_count"] == 57
    assert variables["aq_column_count"] == 48
    assert variables["cl_column_count"] == 9
    assert variables["family_counts"] == {
        "air_processed_summary": 288, "climate_covariate": 54
    }
    totals = variables["totals"]
    assert totals["grid_slots"] == 399
    assert totals["raw_missing_tokens"] == 380
    assert totals["raw_blank_tokens"] == 2
    assert totals["non_finite_tokens"] == 2
    assert totals["non_numeric_tokens"] == 4
    assert totals["finite_parse_values"] == 11
    assert totals["finite_zero_values"] == 4
    assert totals["finite_nonzero_values"] == 7
    assert totals["eligible_values"] is None
    assert summary["reference_period"] == {
        "calendar_start": "2013-01-01",
        "calendar_end": "2023-12-31",
        "grins_release": GRINS_RELEASE,
    }

    before = {
        path.name: (path.read_bytes(), path.stat().st_mtime_ns)
        for path in bundle.iterdir()
    }
    second = GrinsQuery(bundle)

    def snapshot(q):
        return {
            "search": q.search_stations(q="roma", limit=1),
            "profile": q.station_profile("001ST"),
            "variables": q.station_variables("001ST", limit=10),
            "summary": q.station_summary(),
            "provenance": q.provenance(),
            "limitations": q.limitations(),
            "reviews": q.methodology_reviews(),
        }
    first_result = snapshot(query)
    second_result = snapshot(second)
    serialized_first = json.dumps(
        first_result, ensure_ascii=False, sort_keys=True
    )
    serialized_second = json.dumps(
        second_result, ensure_ascii=False, sort_keys=True
    )
    assert serialized_first == serialized_second
    assert str(tmp_path) not in serialized_first
    assert str(bundle.resolve()) not in serialized_first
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
        "stations.parquet",
        "station_grid.parquet",
        "variable_support.parquet",
    }
