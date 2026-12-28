import csv
import hashlib
import io
import json
from pathlib import Path

import pytest

from edh import atlas

WS1 = "98d84eddb6f2394a3be406fc0df9aa1a85c7ad1e"
WS2 = "f2c824fc23379c754d70a1116d46fa1ddbb1e283"


def base_data():
    catalogue = [
        {
            "dataset_id": "ds-alpha",
            "family_id": "fam-water",
            "acquired": "True",
            "title": "Alpha synthetic",
            "publisher": "Synthetic Publisher",
            "source_documented_attribution": "Example Regional Agency notice",
            "domain": "water",
            "matrix": "surface water",
            "kind": "time_series",
            "record_grain_interpretation": "station-day",
            "catalogue_geography": "Example Region (declared)",
            "ws2_geographic_scope": "regional",
            "catalogue_period": "1999 declared",
            "release_landing": "https://example.org/alpha",
            "access_status": "verified_api",
            "catalogue_licence": "CC-BY-4.0 claim",
            "rights_evidence": "site notice only",
            "publication_state": "approved_metadata",
            "review_ids": json.dumps(
                [
                    "ws3-public-release-disclosure",
                    "ws3-source-term-identity-evidence",
                ]
            ),
            "limitations": json.dumps(["declared geography is not observed"]),
            "private_note": "SECRET_VALUE",
        },
        {
            "dataset_id": "ds-beta",
            "family_id": "fam-water",
            "acquired": "True",
            "title": "Beta synthetic",
            "publisher": "Synthetic Publisher",
            "source_documented_attribution": "",
            "domain": "air",
            "matrix": "air",
            "kind": "table",
            "record_grain_interpretation": "station-day",
            "catalogue_geography": "",
            "ws2_geographic_scope": "local",
            "catalogue_period": "",
            "release_landing": "https://example.org/beta",
            "access_status": "verified_headers",
            "catalogue_licence": "",
            "rights_evidence": "unknown",
            "publication_state": "review_pending",
            "review_ids": "[]",
            "limitations": "",
            "private_note": "SECRET_VALUE",
        },
        {
            "dataset_id": "ds-delta",
            "family_id": "fam-soil",
            "acquired": "True",
            "title": "Delta synthetic",
            "publisher": "Synthetic Publisher",
            "source_documented_attribution": "Example Municipality terms notice",
            "domain": "soil",
            "matrix": "soil",
            "kind": "workbook",
            "record_grain_interpretation": "polygon",
            "catalogue_geography": "Example Municipality",
            "ws2_geographic_scope": "municipal",
            "catalogue_period": "2015 declared",
            "release_landing": "https://example.org/delta",
            "access_status": "verified_headers",
            "catalogue_licence": "CC-BY-3.0 claim",
            "rights_evidence": "publisher terms claim",
            "publication_state": "withheld",
            "review_ids": json.dumps(["ws3-toscana-sensor-publication-scope"]),
            "limitations": json.dumps(["partial workbook selection"]),
            "private_note": "SECRET_VALUE",
        },
        {
            "dataset_id": "ds-gamma",
            "family_id": "",
            "acquired": "False",
            "title": "Gamma discovery",
            "publisher": "Synthetic Publisher",
            "source_documented_attribution": "",
            "domain": "water",
            "matrix": "",
            "kind": "discovery",
            "record_grain_interpretation": "",
            "catalogue_geography": "Example Region",
            "ws2_geographic_scope": "",
            "catalogue_period": "2015 declared",
            "release_landing": "https://example.org/gamma",
            "access_status": "discovered",
            "catalogue_licence": "",
            "rights_evidence": "",
            "publication_state": "withheld",
            "review_ids": "",
            "limitations": "",
            "private_note": "SECRET_VALUE",
        },
    ]
    families = [
        {
            "family_id": "fam-water",
            "kind": "water_family",
            "record_grain_interpretation": "mixed",
            "partitions": json.dumps(["ds-beta", "ds-alpha"]),
            "snapshot_count": "2",
            "scientific_review_status": "pending",
        },
        {
            "family_id": "fam-soil",
            "kind": "soil_family",
            "record_grain_interpretation": "workbook",
            "partitions": json.dumps(["ds-delta"]),
            "snapshot_count": "1",
            "scientific_review_status": "not_approved",
        },
    ]
    snapshots = [
        {
            "dataset_id": "ds-alpha",
            "snapshot_id": "snap-alpha",
            "sha256": "a" * 64,
            "size_bytes": 100,
            "retrieved_at": "2026-01-02T03:04:05Z",
            "version": "v1",
            "source_url": "https://example.org/alpha.zip",
            "request_method": "GET",
            "request_parameters": {"query": "alpha", "year": 2024},
            "profile_claim_all_files": True,
            "license": "CC-BY-4.0 snapshot claim",
            "subset": "full",
            "manifest_sha256": "d" * 64,
            "profile_sha256": "e" * 64,
            "publisher_md5": "f" * 32,
            "private_archive_path": "/home/private/archive/raw/alpha.zip",
        },
        {
            "dataset_id": "ds-beta",
            "snapshot_id": "snap-beta",
            "sha256": "b" * 64,
            "size_bytes": 200,
            "retrieved_at": "2026-02-03T04:05:06Z",
            "version": None,
            "source_url": "https://example.org/beta.xlsx",
            "request_method": "POST",
            "request_parameters": {"body": {"scope": "partial"}},
            "profile_claim_all_files": True,
            "license": "unknown",
            "subset": None,
            "manifest_sha256": "2" * 64,
            "profile_sha256": None,
            "private_archive_path": "/home/private/archive/raw/beta.xlsx",
        },
        {
            "dataset_id": "ds-delta",
            "snapshot_id": "snap-delta",
            "sha256": "c" * 64,
            "size_bytes": 300,
            "retrieved_at": "2026-03-04T05:06:07Z",
            "version": "1",
            "source_url": "https://example.org/delta.xlsx",
            "request_method": "GET",
            "request_parameters": None,
            "profile_claim_all_files": False,
            "license": "CC-BY-3.0 snapshot claim",
            "subset": "selected sheet",
            "manifest_sha256": None,
            "profile_sha256": None,
            "private_archive_path": "/home/private/archive/raw/delta.xlsx",
        },
    ]
    partitions = [
        {
            "dataset_id": "ds-alpha",
            "snapshot_id": "snap-alpha",
            "member": "a.csv",
            "record_count": "2",
            "profile_status": "complete",
            "ws2_scope": "included",
        },
        {
            "dataset_id": "ds-alpha",
            "snapshot_id": "snap-alpha",
            "member": "a.dbf",
            "record_count": "2",
            "profile_status": "complete",
            "ws2_scope": "included",
        },
        {
            "dataset_id": "ds-alpha",
            "snapshot_id": "snap-alpha",
            "member": "a.shp",
            "record_count": "2",
            "profile_status": "complete",
            "ws2_scope": "included",
        },
        {
            "dataset_id": "ds-beta",
            "snapshot_id": "snap-beta",
            "member": "partial.xlsx",
            "record_count": "10",
            "profile_status": "partial",
            "ws2_scope": "included",
        },
        {
            "dataset_id": "ds-delta",
            "snapshot_id": "snap-delta",
            "member": "soil.xlsx",
            "record_count": "5",
            "profile_status": "partial",
            "ws2_scope": "included",
        },
    ]
    worksheets = [
        {
            "dataset_id": "ds-beta",
            "snapshot_id": "snap-beta",
            "member": "partial.xlsx",
            "sheet": "Data",
            "ws1_selected": "True",
            "nonempty_physical_rows": "10",
        },
        {
            "dataset_id": "ds-beta",
            "snapshot_id": "snap-beta",
            "member": "partial.xlsx",
            "sheet": "Notes",
            "ws1_selected": "False",
            "nonempty_physical_rows": "",
        },
        {
            "dataset_id": "ds-delta",
            "snapshot_id": "snap-delta",
            "member": "soil.xlsx",
            "sheet": "Hidden",
            "ws1_selected": "False",
            "nonempty_physical_rows": "0",
        },
    ]
    temporal = [
        {
            "dataset_id": "ds-alpha",
            "snapshot_id": "snap-alpha",
            "member": "a.csv",
            "field": "date",
            "role": "date_prefix_heuristic",
            "precision": "day",
            "min": "2020-01-01",
            "max": "2020-12-31",
            "parsed": "True",
            "present": "True",
            "implausible_year_count": "0",
            "jan_1970_date_count": "1",
        },
        {
            "dataset_id": "ds-delta",
            "snapshot_id": "snap-delta",
            "member": "soil.xlsx",
            "field": "year",
            "role": "year_heuristic",
            "precision": "year",
            "min": "1905",
            "max": "2024",
            "parsed": "True",
            "present": "False",
            "implausible_year_count": "2",
            "jan_1970_date_count": "0",
        },
    ]
    return {
        "catalogue": catalogue,
        "families": families,
        "snapshots": snapshots,
        "partitions": partitions,
        "worksheets": worksheets,
        "temporal": temporal,
    }


def csv_bytes(fieldnames, rows):
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=fieldnames, extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return buffer.getvalue().encode("utf-8")


def inputs_from(data, *, reverse=False):
    def ordered(rows):
        return list(reversed(rows)) if reverse else list(rows)

    catalogue_fields = tuple(atlas.CATALOGUE_COLUMNS) + ("private_note",)
    snapshot_document = {
        "schema_version": 1,
        "generated_by": "SECRET_GENERATOR",
        "snapshots": ordered(data["snapshots"]),
    }
    return {
        "catalogue.csv": csv_bytes(catalogue_fields, ordered(data["catalogue"])),
        "families.csv": csv_bytes(atlas.FAMILY_COLUMNS, ordered(data["families"])),
        "snapshot-lock.json": json.dumps(snapshot_document).encode("utf-8"),
        "partitions.csv": csv_bytes(
            atlas.PARTITION_COLUMNS, ordered(data["partitions"])
        ),
        "worksheets.csv": csv_bytes(atlas.WORKSHEET_COLUMNS, ordered(data["worksheets"])),
        "temporal-observed.csv": csv_bytes(
            atlas.TEMPORAL_COLUMNS, ordered(data["temporal"])
        ),
    }


def manifest_for(inputs):
    return {
        "schema_version": 1,
        "ws1_commit": WS1,
        "ws2_commit": WS2,
        "files": [
            {
                "name": name,
                "bytes": len(content),
                "sha256": hashlib.sha256(content).hexdigest(),
            }
            for name, content in sorted(inputs.items())
        ],
    }


def build(data_or_inputs, *, manifest=None, reverse=False):
    if "catalogue" in data_or_inputs:
        inputs = inputs_from(data_or_inputs, reverse=reverse)
    else:
        inputs = data_or_inputs
    if manifest is None:
        manifest = manifest_for(inputs)
    return atlas.build_atlas(inputs, manifest)


def dataset_by_id(result, dataset_id):
    return next(item for item in result["datasets"] if item["dataset_id"] == dataset_id)


def test_build_atlas_projects_allowlisted_internal_structure():
    inputs = inputs_from(base_data())
    manifest = manifest_for(inputs)
    result = atlas.build_atlas(inputs, manifest)

    assert result["schema_version"] == 1
    assert result["visibility"] == "internal_only"
    assert result["notice"].startswith("Internal frozen evidence atlas.")
    assert result["source_cut"] == {
        "ws1_commit": WS1,
        "ws2_commit": WS2,
        "manifest_schema_version": 1,
        "input_pins": manifest["files"],
    }
    assert result["summary"] == {
        "dataset_count": 4,
        "acquired_dataset_count": 3,
        "unacquired_dataset_count": 1,
        "family_count": 2,
        "snapshot_count": 3,
        "member_count": 5,
        "worksheet_count": 3,
        "selected_worksheet_count": 1,
        "temporal_evidence_count": 2,
    }
    assert [family["family_id"] for family in result["families"]] == [
        "fam-soil",
        "fam-water",
    ]
    assert result["families"][1]["partitions"] == ["ds-alpha", "ds-beta"]
    assert [dataset["dataset_id"] for dataset in result["datasets"]] == [
        "ds-alpha",
        "ds-beta",
        "ds-delta",
        "ds-gamma",
    ]

    alpha = dataset_by_id(result, "ds-alpha")
    assert alpha["family_id"] == "fam-water"
    assert alpha["acquired"] is True
    assert alpha["record_grain_interpretation"] == "station-day"
    assert alpha["publisher"] == "Synthetic Publisher"
    assert alpha["source_documented_attribution"] == "Example Regional Agency notice"
    assert alpha["declared_geography"] == "Example Region (declared)"
    assert alpha["observed_geography"] is None
    assert alpha["geographic_role"] == "contextual_not_measured"
    assert alpha["geographic_extent_basis"] == "not_inferred_from_declared_labels"
    assert alpha["declared_period"] == "1999 declared"
    assert alpha["source_completeness"] == "unverified"
    assert alpha["source_completeness_basis"] == "no_validated_denominator"
    assert alpha["scientific_review_status"] == "pending"
    assert alpha["scientific_review_basis"] == "historical_queue_link_only"
    assert alpha["publication_state"] == "withheld"
    assert alpha["publication_basis"] == "fail_closed_internal_only"
    assert alpha["catalogue_publication_state"] == "approved_metadata"
    assert alpha["catalogue_licence"] == "CC-BY-4.0 claim"
    assert alpha["rights_evidence"] == "site notice only"
    assert alpha["rights_evidence_status"] == "claim_not_approval"
    assert alpha["review_ids"] == [
        "ws3-public-release-disclosure",
        "ws3-source-term-identity-evidence",
    ]
    assert alpha["limitations"] == ["declared geography is not observed"]
    assert len(alpha["snapshots"]) == 1
    snapshot = alpha["snapshots"][0]
    assert set(snapshot) == {
        "snapshot_id",
        "sha256",
        "size_bytes",
        "retrieved_at",
        "version",
        "source_url",
        "request_method",
        "request_parameters",
        "profile_claim_all_files",
        "license",
        "subset",
        "manifest_sha256",
        "profile_sha256",
        "publisher_md5",
    }
    assert snapshot["snapshot_id"] == "snap-alpha"
    assert snapshot["sha256"] == "a" * 64
    assert snapshot["license"] == "CC-BY-4.0 snapshot claim"
    assert snapshot["request_parameters"] == {"query": "alpha", "year": 2024}
    assert snapshot["manifest_sha256"] == "d" * 64
    assert snapshot["profile_sha256"] == "e" * 64
    assert snapshot["publisher_md5"] == "f" * 32
    assert [partition["member"] for partition in alpha["partitions"]] == [
        "a.csv",
        "a.dbf",
        "a.shp",
    ]
    assert alpha["inventory_scope"] == {
        "snapshot_count": 1,
        "member_count": 3,
        "worksheet_count": 0,
        "selected_worksheet_count": 0,
        "profile_scope": "separate_snapshot_claim_and_partition_status",
        "record_count_aggregation": "not_summed_across_members_or_dbf_shp",
    }
    assert len(alpha["temporal_observed"]) == 1
    temporal = alpha["temporal_observed"][0]
    assert temporal["role"] == "date_prefix_heuristic"
    assert temporal["role_basis"] == "legacy_heuristic"
    assert temporal["role_is_heuristic"] is True
    assert temporal["extent_type"] == "observed_parsed_extrema"
    assert temporal["continuous_coverage"] is False
    assert temporal["min"] == "2020-01-01"
    assert temporal["max"] == "2020-12-31"
    assert temporal["jan_1970_date_count"] == 1

    beta = dataset_by_id(result, "ds-beta")
    assert beta["declared_geography"] is None
    assert beta["declared_period"] is None
    assert beta["catalogue_licence"] is None
    assert beta["source_documented_attribution"] is None
    assert beta["snapshots"][0]["version"] is None
    assert beta["snapshots"][0]["profile_claim_all_files"] is True
    assert beta["snapshots"][0]["manifest_sha256"] == "2" * 64
    assert beta["snapshots"][0]["profile_sha256"] is None
    assert beta["snapshots"][0]["publisher_md5"] is None
    assert beta["partitions"][0]["profile_status"] == "partial"
    assert [
        (worksheet["sheet"], worksheet["ws1_selected"], worksheet["nonempty_physical_rows"])
        for worksheet in beta["worksheets"]
    ] == [
        ("Data", True, 10),
        ("Notes", False, None),
    ]
    assert beta["inventory_scope"]["selected_worksheet_count"] == 1
    assert beta["inventory_scope"]["worksheet_count"] == 2

    delta = dataset_by_id(result, "ds-delta")
    assert delta["source_documented_attribution"] == "Example Municipality terms notice"
    assert delta["scientific_review_status"] == "not_approved"
    assert delta["snapshots"][0]["profile_claim_all_files"] is False
    assert delta["snapshots"][0]["manifest_sha256"] is None
    assert delta["snapshots"][0]["profile_sha256"] is None
    assert delta["snapshots"][0]["publisher_md5"] is None
    assert delta["partitions"][0]["profile_status"] == "partial"
    assert delta["worksheets"][0]["ws1_selected"] is False
    assert delta["worksheets"][0]["nonempty_physical_rows"] == 0
    assert delta["declared_period"] == "2015 declared"
    assert delta["temporal_observed"][0]["min"] == "1905"
    assert delta["temporal_observed"][0]["max"] == "2024"
    assert delta["temporal_observed"][0]["present"] is False
    assert delta["temporal_observed"][0]["continuous_coverage"] is False
    assert delta["temporal_observed"][0]["extent_type"] == "observed_parsed_extrema"

    gamma = dataset_by_id(result, "ds-gamma")
    assert gamma["acquired"] is False
    assert gamma["family_id"] is None
    assert gamma["source_documented_attribution"] is None
    assert gamma["source_completeness"] == "unverified"
    assert gamma["scientific_review_status"] is None
    assert gamma["snapshots"] == []
    assert gamma["partitions"] == []
    assert gamma["worksheets"] == []
    assert gamma["temporal_observed"] == []
    assert gamma["declared_period"] == "2015 declared"
    assert gamma["publication_state"] == "withheld"

    serialized = json.dumps(result, ensure_ascii=False, sort_keys=True)
    assert "SECRET" not in serialized
    assert "/home/private" not in serialized
    assert "private_note" not in serialized
    assert "operator_note" not in serialized
    assert "private_archive_path" not in serialized


def test_source_documented_attribution_is_separate_and_never_interpolated():
    result = build(base_data())
    alpha = dataset_by_id(result, "ds-alpha")
    beta = dataset_by_id(result, "ds-beta")
    assert alpha["source_documented_attribution"] != alpha["publisher"]
    assert beta["publisher"] == "Synthetic Publisher"
    assert beta["source_documented_attribution"] is None


def test_build_is_deterministic_across_calls_and_row_order():
    inputs = inputs_from(base_data())
    manifest = manifest_for(inputs)
    first = atlas.build_atlas(inputs, manifest)
    second = atlas.build_atlas(inputs, manifest)
    assert first == second
    assert json.dumps(first, ensure_ascii=False, sort_keys=True) == json.dumps(
        second, ensure_ascii=False, sort_keys=True
    )

    reversed_inputs = inputs_from(base_data(), reverse=True)
    third = atlas.build_atlas(reversed_inputs, manifest_for(reversed_inputs))
    assert third["families"] == first["families"]
    assert third["datasets"] == first["datasets"]
    assert third["summary"] == first["summary"]


@pytest.mark.parametrize(
    "mutate, message",
    [
        (
            lambda data: data["catalogue"].append(dict(data["catalogue"][0])),
            "duplicate dataset_id",
        ),
        (
            lambda data: data["families"].append(dict(data["families"][0])),
            "duplicate family_id",
        ),
        (
            lambda data: data["snapshots"].append(dict(data["snapshots"][0])),
            "duplicate snapshot",
        ),
        (
            lambda data: data["partitions"].append(dict(data["partitions"][0])),
            "duplicate partition member",
        ),
        (
            lambda data: data["worksheets"].append(dict(data["worksheets"][0])),
            "duplicate worksheet",
        ),
        (
            lambda data: data["temporal"].append(dict(data["temporal"][0])),
            "duplicate temporal evidence",
        ),
    ],
)
def test_rejects_duplicate_keys(mutate, message):
    data = base_data()
    mutate(data)
    with pytest.raises(ValueError, match=message):
        build(inputs_from(data))


@pytest.mark.parametrize(
    "mutate, message",
    [
        (
            lambda data: data["partitions"][0].update(snapshot_id="snap-missing"),
            "unknown snapshot in partition",
        ),
        (
            lambda data: data["snapshots"][0].update(dataset_id="ds-missing"),
            "unknown dataset in snapshot",
        ),
        (
            lambda data: data["snapshots"].append(
                {
                    **data["snapshots"][0],
                    "dataset_id": "ds-gamma",
                    "snapshot_id": "snap-gamma",
                }
            ),
            "snapshot references unacquired dataset",
        ),
        (
            lambda data: data["partitions"][0].update(dataset_id="ds-missing"),
            "unknown dataset in partition",
        ),
        (
            lambda data: data["worksheets"][0].update(member="missing.xlsx"),
            "unknown partition member in worksheet",
        ),
        (
            lambda data: data["temporal"][0].update(member="missing.csv"),
            "unknown partition member in temporal evidence",
        ),
        (
            lambda data: data["families"][1].update(
                partitions=json.dumps(["ds-missing"])
            ),
            "unknown dataset in family",
        ),
        (
            lambda data: data["families"][1].update(
                partitions=json.dumps(["ds-delta", "ds-gamma"])
            ),
            "contains unacquired dataset",
        ),
        (
            lambda data: data["families"][0].update(
                partitions=json.dumps(["ds-beta"])
            ),
            "dataset missing from family partitions",
        ),
        (
            lambda data: data["catalogue"][3].update(family_id="fam-water"),
            "unacquired dataset must not have a family",
        ),
        (
            lambda data: data["families"][1].update(partitions=json.dumps([])),
            "family has no partitions",
        ),
        (
            lambda data: data["families"][0].update(
                partitions=json.dumps(["ds-beta", "ds-alpha", "ds-alpha"])
            ),
            "duplicate partition IDs",
        ),
    ],
)
def test_rejects_unknown_references_and_membership_errors(mutate, message):
    data = base_data()
    mutate(data)
    with pytest.raises(ValueError, match=message):
        build(inputs_from(data))


def test_rejects_unknown_family_and_missing_family_for_acquired_dataset():
    data = base_data()
    data["catalogue"][0]["family_id"] = "fam-missing"
    data["families"][0]["partitions"] = json.dumps(["ds-beta"])
    with pytest.raises(ValueError, match="unknown family"):
        build(inputs_from(data))

    data = base_data()
    data["catalogue"][0]["family_id"] = ""
    data["families"][0]["partitions"] = json.dumps(["ds-beta"])
    with pytest.raises(ValueError, match="acquired dataset has no family"):
        build(inputs_from(data))


def test_rejects_acquired_dataset_without_snapshots():
    data = base_data()
    data["snapshots"] = [
        snapshot for snapshot in data["snapshots"] if snapshot["dataset_id"] != "ds-delta"
    ]
    data["partitions"] = [
        partition
        for partition in data["partitions"]
        if partition["dataset_id"] != "ds-delta"
    ]
    data["worksheets"] = [
        worksheet
        for worksheet in data["worksheets"]
        if worksheet["dataset_id"] != "ds-delta"
    ]
    data["temporal"] = [
        item for item in data["temporal"] if item["dataset_id"] != "ds-delta"
    ]
    data["families"][1]["snapshot_count"] = "0"
    with pytest.raises(ValueError, match="acquired dataset has no snapshots: ds-delta"):
        build(inputs_from(data))


def test_rejects_family_snapshot_count_mismatch():
    data = base_data()
    data["families"][0]["snapshot_count"] = "1"
    with pytest.raises(
        ValueError, match="family snapshot_count mismatch for fam-water"
    ):
        build(inputs_from(data))


def test_rejects_missing_unexpected_and_malformed_inputs():
    inputs = inputs_from(base_data())
    manifest = manifest_for(inputs)

    missing = dict(inputs)
    del missing["worksheets.csv"]
    with pytest.raises(ValueError, match="missing required inputs"):
        atlas.build_atlas(missing, manifest)

    unexpected = dict(inputs)
    unexpected["extra.json"] = b"{}"
    with pytest.raises(ValueError, match="unexpected inputs"):
        atlas.build_atlas(unexpected, manifest)

    not_bytes = dict(inputs)
    not_bytes["catalogue.csv"] = "not bytes"
    with pytest.raises(ValueError, match="expected bytes"):
        atlas.build_atlas(not_bytes, manifest)

    missing_column = dict(inputs)
    missing_column["families.csv"] = csv_bytes(
        tuple(column for column in atlas.FAMILY_COLUMNS if column != "kind"),
        [],
    )
    with pytest.raises(ValueError, match="missing columns: kind"):
        atlas.build_atlas(missing_column, manifest)

    bad_bool = dict(inputs)
    bad_bool["catalogue.csv"] = bad_bool["catalogue.csv"].replace(
        b"ds-alpha,fam-water,True,", b"ds-alpha,fam-water,maybe,", 1
    )
    with pytest.raises(ValueError, match="must be True, False or blank"):
        atlas.build_atlas(bad_bool, manifest)

    bad_json_list = dict(inputs)
    bad_json_list["families.csv"] = bad_json_list["families.csv"].replace(
        b'["ds-beta", "ds-alpha"]', b'["not closed"', 1
    )
    if bad_json_list["families.csv"] == inputs["families.csv"]:
        data = base_data()
        data["families"][0]["partitions"] = '["not closed"'
        bad_json_list = inputs_from(data)
    with pytest.raises(ValueError, match="malformed JSON"):
        atlas.build_atlas(bad_json_list, manifest)

    malformed_lock = dict(inputs)
    malformed_lock["snapshot-lock.json"] = b"{not json"
    with pytest.raises(ValueError, match="snapshot-lock.json: malformed JSON"):
        atlas.build_atlas(malformed_lock, manifest)


def test_cli_uses_verified_evidence_loader(tmp_path, capsys):
    inputs = inputs_from(base_data())
    manifest = manifest_for(inputs)
    evidence_dir = tmp_path / "evidence"
    evidence_dir.mkdir()
    for name, content in inputs.items():
        (evidence_dir / name).write_bytes(content)
    pin_path = tmp_path / "pin.json"
    pin_path.write_text(json.dumps(manifest), encoding="utf-8")

    code = atlas.main(["--evidence-dir", str(evidence_dir), "--pin", str(pin_path)])
    captured = capsys.readouterr()

    assert code == 0
    assert captured.err == ""
    assert json.loads(captured.out) == atlas.build_atlas(inputs, manifest)
    assert captured.out.lstrip().startswith("{")
    assert captured.out.rstrip().endswith("}")


def test_cli_failure_writes_no_stdout(tmp_path, capsys):
    code = atlas.main(
        [
            "--evidence-dir",
            str(tmp_path / "missing-evidence"),
            "--pin",
            str(tmp_path / "pin.json"),
        ]
    )
    captured = capsys.readouterr()

    assert code == 2
    assert captured.out == ""
    assert "edh.atlas:" in captured.err
