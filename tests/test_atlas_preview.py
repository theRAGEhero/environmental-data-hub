import csv
import hashlib
import io
import json

import pytest

from edh import atlas, atlas_preview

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
            "release_landing": "https://example.org/alpha?token=LANDING_SECRET#frag",
            "access_status": "verified_api",
            "catalogue_licence": "CC-BY-4.0 claim",
            "rights_evidence": "site notice only",
            "publication_state": "approved_metadata",
            "review_ids": json.dumps(
                ["ws3-public-release-disclosure", "ws3-source-term-identity-evidence"]
            ),
            "limitations": json.dumps(["HISTORICAL_FREE_TEXT_SECRET"]),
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
            "release_landing": "https://user:secret@example.org/beta",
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
            "dataset_id": "ds-eps",
            "family_id": "fam-support",
            "acquired": "True",
            "title": "Epsilon synthetic",
            "publisher": "Synthetic Publisher",
            "source_documented_attribution": "",
            "domain": "water",
            "matrix": "",
            "kind": "table",
            "record_grain_interpretation": "station-day",
            "catalogue_geography": "",
            "ws2_geographic_scope": "local",
            "catalogue_period": "",
            "release_landing": "https://example.org/eps",
            "access_status": "verified_headers",
            "catalogue_licence": "",
            "rights_evidence": "",
            "publication_state": "withheld",
            "review_ids": "[]",
            "limitations": "",
            "private_note": "SECRET_VALUE",
        },
        {
            "dataset_id": "ds-zeta",
            "family_id": "fam-support",
            "acquired": "True",
            "title": "Zeta synthetic",
            "publisher": "Synthetic Publisher",
            "source_documented_attribution": "",
            "domain": "air",
            "matrix": "",
            "kind": "table",
            "record_grain_interpretation": "",
            "catalogue_geography": "",
            "ws2_geographic_scope": "",
            "catalogue_period": "",
            "release_landing": "https://example.org/zeta",
            "access_status": "verified_headers",
            "catalogue_licence": "",
            "rights_evidence": "",
            "publication_state": "withheld",
            "review_ids": "[]",
            "limitations": "",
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
            "release_landing": "javascript:alert(1)",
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
        {
            "family_id": "fam-support",
            "kind": "support_family",
            "record_grain_interpretation": "mixed",
            "partitions": json.dumps(["ds-zeta", "ds-eps"]),
            "snapshot_count": "2",
            "scientific_review_status": "pending",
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
            "source_url": "https://example.org/raw/alpha.zip?token=SELECTION_SECRET",
            "request_method": "GET",
            "request_parameters": {"query": "SELECTION_SECRET", "year": 2024},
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
            "source_url": "https://example.org/raw/beta.xlsx",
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
            "source_url": "https://example.org/raw/delta.xlsx",
            "request_method": "GET",
            "request_parameters": None,
            "profile_claim_all_files": False,
            "license": "CC-BY-3.0 snapshot claim",
            "subset": "selected sheet",
            "manifest_sha256": None,
            "profile_sha256": None,
            "private_archive_path": "/home/private/archive/raw/delta.xlsx",
        },
        {
            "dataset_id": "ds-eps",
            "snapshot_id": "snap-eps",
            "sha256": "4" * 64,
            "size_bytes": 400,
            "retrieved_at": "2026-04-05T06:07:08Z",
            "version": "v2",
            "source_url": "https://example.org/raw/eps.csv",
            "request_method": "GET",
            "request_parameters": None,
            "profile_claim_all_files": True,
            "license": "unknown",
            "subset": None,
            "manifest_sha256": None,
            "profile_sha256": None,
            "private_archive_path": "/home/private/archive/raw/eps.csv",
        },
        {
            "dataset_id": "ds-zeta",
            "snapshot_id": "snap-zeta",
            "sha256": "5" * 64,
            "size_bytes": 500,
            "retrieved_at": "2026-05-06T07:08:09Z",
            "version": None,
            "source_url": "https://example.org/raw/zeta.csv",
            "request_method": "GET",
            "request_parameters": None,
            "profile_claim_all_files": True,
            "license": "unknown",
            "subset": None,
            "manifest_sha256": None,
            "profile_sha256": None,
            "private_archive_path": "/home/private/archive/raw/zeta.csv",
        },
    ]
    partitions = [
        {
            "dataset_id": "ds-alpha",
            "snapshot_id": "snap-alpha",
            "member": "a.csv",
            "record_count": "2",
            "profile_status": "",
            "ws2_scope": "full_field_queries",
        },
        {
            "dataset_id": "ds-alpha",
            "snapshot_id": "snap-alpha",
            "member": "a.shp",
            "record_count": "2",
            "profile_status": "",
            "ws2_scope": "full_field_queries",
        },
        {
            "dataset_id": "ds-beta",
            "snapshot_id": "snap-beta",
            "member": "partial.xlsx",
            "record_count": "10",
            "profile_status": "",
            "ws2_scope": "physical_all_sheets_semantics_partial",
        },
        {
            "dataset_id": "ds-delta",
            "snapshot_id": "snap-delta",
            "member": "soil.xlsx",
            "record_count": "5",
            "profile_status": "",
            "ws2_scope": "geometry_relation_recheck",
        },
        {
            "dataset_id": "ds-eps",
            "snapshot_id": "snap-eps",
            "member": "eps.csv",
            "record_count": "7",
            "profile_status": "unsupported",
            "ws2_scope": "full_field_queries",
        },
        {
            "dataset_id": "ds-zeta",
            "snapshot_id": "snap-zeta",
            "member": "zeta.csv",
            "record_count": "",
            "profile_status": "",
            "ws2_scope": "",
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
            "dataset_id": "ds-beta",
            "snapshot_id": "snap-beta",
            "member": "partial.xlsx",
            "field": "date",
            "role": "date_prefix_heuristic",
            "precision": "day",
            "min": "2019-01-01",
            "max": "2019-12-31",
            "parsed": "True",
            "present": "True",
            "implausible_year_count": "0",
            "jan_1970_date_count": "0",
        },
        {
            "dataset_id": "ds-beta",
            "snapshot_id": "snap-beta",
            "member": "partial.xlsx",
            "field": "year",
            "role": "year_heuristic",
            "precision": "year",
            "min": "2018",
            "max": "2020",
            "parsed": "True",
            "present": "True",
            "implausible_year_count": "0",
            "jan_1970_date_count": "0",
        },
        {
            "dataset_id": "ds-delta",
            "snapshot_id": "snap-delta",
            "member": "soil.xlsx",
            "field": "year",
            "role": "year_heuristic",
            "precision": "year",
            "min": "2024",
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
        "worksheets.csv": csv_bytes(
            atlas.WORKSHEET_COLUMNS, ordered(data["worksheets"])
        ),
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


def build(data_or_inputs=None, *, reverse=False, manifest=None):
    if data_or_inputs is None:
        data_or_inputs = base_data()
    if "catalogue" in data_or_inputs:
        inputs = inputs_from(data_or_inputs, reverse=reverse)
    else:
        inputs = data_or_inputs
    if manifest is None:
        manifest = manifest_for(inputs)
    return atlas_preview.build_preview(inputs, manifest)


def item_by_id(result, dataset_id):
    return next(item for item in result["data"] if item["id"] == dataset_id)


def test_preview_envelope_and_allowlisted_fields_are_withheld():
    result = build()
    assert set(result) == {"schema_version", "visibility", "source_cut", "data"}
    assert result["schema_version"] == 1
    assert result["visibility"] == "internal_metadata_preview"
    assert result["source_cut"] == WS2
    assert [item["id"] for item in result["data"]] == [
        "ds-alpha", "ds-beta", "ds-delta", "ds-eps", "ds-gamma", "ds-zeta"
    ]
    for item in result["data"]:
        assert tuple(item) == atlas_preview.ITEM_KEYS
        assert item["publication_state"] == "withheld"
        assert item["profiling_status"] is None or isinstance(
            item["profiling_status"], str
        )
        assert all(isinstance(note, str) for note in item["limitations"])

    alpha = item_by_id(result, "ds-alpha")
    assert alpha["availability"] == "archived_in_cut"
    # Query tokens and fragments are stripped from otherwise safe landing URLs.
    assert alpha["source_url"] == "https://example.org/alpha"
    assert alpha["snapshots"] == [{
        "snapshot_id": "snap-alpha",
        "retrieved_at": "2026-01-02T03:04:05Z",
        "version": "v1",
    }]
    assert alpha["review_ids"] == [
        "ws3-public-release-disclosure",
        "ws3-source-term-identity-evidence",
    ]
    assert alpha["inventory_scope"] == {
        "snapshot_count": 1,
        "member_count": 2,
        "worksheet_count": 0,
        "selected_worksheet_count": 0,
    }
    assert alpha["licence_claim"] == "CC-BY-4.0 claim"
    assert alpha["rights_evidence"] == "site notice only"
    assert alpha["source_completeness"] == "unverified"

    beta = item_by_id(result, "ds-beta")
    assert beta["source_documented_attribution"] is None
    assert beta["declared_geography"] is None
    assert beta["declared_period"] is None
    assert beta["licence_claim"] is None
    assert beta["rights_evidence"] is None  # literal unknown becomes null
    assert beta["family_id"] == "fam-water"
    assert beta["snapshots"] == [{
        "snapshot_id": "snap-beta",
        "retrieved_at": "2026-02-03T04:05:06Z",
        "version": None,
    }]
    assert beta["source_url"] is None  # credentials are denied
    assert beta["review_ids"] == []

    gamma = item_by_id(result, "ds-gamma")
    assert gamma["availability"] == "not_archived_in_cut"
    assert gamma["family_id"] is None
    assert gamma["grain"] is None
    assert gamma["source_url"] is None  # javascript URL is denied
    assert gamma["snapshots"] == []
    assert gamma["inventory_scope"] == {
        "snapshot_count": 0,
        "member_count": 0,
        "worksheet_count": 0,
        "selected_worksheet_count": 0,
    }
    assert gamma["source_documented_attribution"] is None

    serialized = json.dumps(result, ensure_ascii=False, sort_keys=True)
    for forbidden in (
        "SECRET", "SELECTION_SECRET", "LANDING_SECRET", "/home/private",
        "private_note", "private_archive_path", "HISTORICAL_FREE_TEXT_SECRET",
        "sha256", "request_parameters", "profile_claim_all_files", "user:secret",
    ):
        assert forbidden not in serialized


def test_fixed_limitations_ignore_historical_free_text_and_are_flat_strings():
    result = build()
    alpha = item_by_id(result, "ds-alpha")
    assert alpha["limitations"] == list(atlas_preview.BASE_LIMITATIONS) + [
        atlas_preview.OBSERVED_LIMITATION
    ]
    gamma = item_by_id(result, "ds-gamma")
    assert gamma["limitations"] == list(atlas_preview.BASE_LIMITATIONS) + [
        atlas_preview.NOT_ARCHIVED_LIMITATION
    ]
    beta = item_by_id(result, "ds-beta")
    assert beta["limitations"] == list(atlas_preview.BASE_LIMITATIONS) + [
        atlas_preview.OBSERVED_LIMITATION,
        atlas_preview.WORKSHEET_LIMITATION,
    ]
    assert "partial workbook selection" not in json.dumps(result)
    for item in result["data"]:
        assert isinstance(item["limitations"], list)
        assert item["limitations"]
        assert all(isinstance(note, str) for note in item["limitations"])


def test_declared_and_observed_periods_remain_distinct_and_unaligned_fields_are_not_pooled():
    result = build()
    alpha = item_by_id(result, "ds-alpha")
    assert alpha["declared_period"] == "1999 declared"
    assert alpha["observed_period"] == "2020-01-01/2020-12-31"
    assert alpha["observed_extrema"] == [{
        "field": "date",
        "role": "date_prefix_heuristic",
        "precision": "day",
        "min": "2020-01-01",
        "max": "2020-12-31",
    }]

    beta = item_by_id(result, "ds-beta")
    assert beta["declared_period"] is None
    assert beta["observed_period"] is None  # date and year are not pooled
    assert beta["observed_extrema"] == [
        {
            "field": "date",
            "role": "date_prefix_heuristic",
            "precision": "day",
            "min": "2019-01-01",
            "max": "2019-12-31",
        },
        {
            "field": "year",
            "role": "year_heuristic",
            "precision": "year",
            "min": "2018",
            "max": "2020",
        },
    ]

    delta = item_by_id(result, "ds-delta")
    assert delta["declared_period"] == "2015 declared"
    assert delta["observed_period"] == "2024"  # scalar structural extremum
    assert delta["declared_geography"] == "Example Municipality"


def test_profiling_status_is_an_honest_string_label_and_counts_stay_in_inventory_scope():
    result = build()

    alpha = item_by_id(result, "ds-alpha")
    # Blank historical profile_status + non-null record_count + named scope is
    # member-level historical evidence, not proof of analysis completeness.
    assert alpha["profiling_status"] == "historical_member_profile"
    assert alpha["inventory_scope"] == {
        "snapshot_count": 1,
        "member_count": 2,
        "worksheet_count": 0,
        "selected_worksheet_count": 0,
    }

    beta = item_by_id(result, "ds-beta")
    # Physical workbook selections and partial scope stay partial despite the
    # snapshot profile_claim_all_files flag being True.
    assert beta["profiling_status"] == "partial"
    assert beta["inventory_scope"] == {
        "snapshot_count": 1,
        "member_count": 1,
        "worksheet_count": 2,
        "selected_worksheet_count": 1,
    }

    delta = item_by_id(result, "ds-delta")
    assert delta["profiling_status"] == "partial"  # geometry recheck/support scope

    eps = item_by_id(result, "ds-eps")
    assert eps["profiling_status"] == "partial"  # unsupported member status

    gamma = item_by_id(result, "ds-gamma")
    assert gamma["profiling_status"] == "not_assessed"
    assert gamma["inventory_scope"]["member_count"] == 0

    zeta = item_by_id(result, "ds-zeta")
    assert zeta["profiling_status"] == "not_assessed"  # no materialized scope


@pytest.mark.parametrize(
    "url",
    [
        "javascript:alert(1)",
        "https://user:pass@example.org/alpha",
        "https://example.org@evil.example/alpha",
        "//example.org/alpha",
        "/relative/path",
        "http:///missing-host",
        "https://example.org/bad path",
        "file:///etc/passwd",
    ],
)
def test_source_url_rejects_unsafe_landing_values(url, monkeypatch):
    data = base_data()
    data["catalogue"][0]["release_landing"] = url
    result = build(data)
    assert item_by_id(result, "ds-alpha")["source_url"] is None


def test_preview_is_deterministic_across_calls_and_reversed_input_rows():
    first_inputs = inputs_from(base_data())
    first = build(first_inputs)
    assert first == build(first_inputs)
    assert json.dumps(first, ensure_ascii=False, sort_keys=True) == json.dumps(
        build(first_inputs), ensure_ascii=False, sort_keys=True
    )

    reversed_inputs = inputs_from(base_data(), reverse=True)
    reversed_result = build(reversed_inputs)
    assert reversed_result == first


def write_evidence(tmp_path, inputs, manifest):
    evidence_dir = tmp_path / "evidence"
    evidence_dir.mkdir()
    for name, content in inputs.items():
        (evidence_dir / name).write_bytes(content)
    pin_path = tmp_path / "pin.json"
    pin_path.write_text(json.dumps(manifest), encoding="utf-8")
    return evidence_dir, pin_path


def test_cli_emits_deterministic_json_and_rejects_malformed_pin_with_no_stdout(
    tmp_path, capsys
):
    inputs = inputs_from(base_data())
    manifest = manifest_for(inputs)
    evidence_dir, pin_path = write_evidence(tmp_path, inputs, manifest)
    args = ["--evidence-dir", str(evidence_dir), "--pin", str(pin_path)]

    assert atlas_preview.main(args) == 0
    first = capsys.readouterr()
    assert first.err == ""
    assert first.out.lstrip().startswith("{")
    assert first.out.rstrip().endswith("}")
    assert json.loads(first.out) == build(inputs, manifest=manifest)

    assert atlas_preview.main(args) == 0
    second = capsys.readouterr()
    assert second.err == ""
    assert second.out == first.out

    bad_manifest = json.loads(json.dumps(manifest))
    bad_manifest["ws2_commit"] = "not-a-commit"
    bad_pin = tmp_path / "bad-pin.json"
    bad_pin.write_text(json.dumps(bad_manifest), encoding="utf-8")
    assert atlas_preview.main(
        ["--evidence-dir", str(evidence_dir), "--pin", str(bad_pin)]
    ) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("edh.atlas_preview:")

    # A changed metadata byte also fails the seal with no stdout.
    (evidence_dir / "catalogue.csv").write_bytes(
        inputs["catalogue.csv"].replace(b"Alpha synthetic", b"Delta synthetic")
    )
    assert atlas_preview.main(args) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "checksum" in captured.err
