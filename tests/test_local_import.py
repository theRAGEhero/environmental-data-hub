import hashlib
import json

import pytest
import yaml

from edh.catalog import Dataset, Distribution
from edh.cli import parser, run
from edh.importing import import_snapshot
from edh.profile import profile_snapshot
from edh.storage import snapshots


def fixture_dataset(**overrides):
    payload = {
        "id": "fixture-recovered",
        "name": "Recovered fixture",
        "domain": "water",
        "license": "CC-BY-4.0",
        "attribution": "Fixture attribution",
        "access_status": "documented",
        "distribution": Distribution(
            url="https://example.test/original/endpoint",
            filename="fixture.json",
            format="json",
            version="v1",
            authentication="none",
            subset="Fixture subset",
        ),
    }
    payload.update(overrides)
    return Dataset(**payload)


def fixture_document():
    return {
        "metadata": {"source_url": "https://example.test/original/endpoint",
                     "license": "CC-BY-4.0", "records": 2},
        "records": [
            {"cYear": 2022, "countryCode": "IT", "surfaceWaterBodyName": "A",
             "swEcologicalStatusOrPotentialValue": "Good", "swChemicalStatusValue": "Fail"},
            {"cYear": 2022, "countryCode": "IT", "surfaceWaterBodyName": "B",
             "swEcologicalStatusOrPotentialValue": None, "swChemicalStatusValue": "Good"},
        ],
    }


def test_import_preserves_bytes_provenance_and_is_idempotent(tmp_path):
    source = tmp_path / "source.json"
    source.write_text(json.dumps(fixture_document()), encoding="utf-8")
    raw = source.read_bytes()
    sha256 = hashlib.sha256(raw).hexdigest()
    root = tmp_path / "storage"
    dataset = fixture_dataset()

    manifest = import_snapshot(
        dataset, root, source, provenance_note="Recovered from reference commit abc123",
        expected_sha256=sha256, original_retrieved_at="2026-08-20T23:44:22.786Z",
    )
    snapshot_id = manifest["snapshot_id"]
    assert manifest["dataset_id"] == dataset.id
    assert manifest["snapshot_id"] == hashlib.sha256(
        f"{dataset.distribution.url}\n{distribution_version(dataset)}\n{sha256}".encode()
    ).hexdigest()
    assert manifest["sha256"] == sha256
    assert manifest["size_bytes"] == len(raw)
    assert manifest["source_url"] == dataset.distribution.url
    assert manifest["original_source_url"] == dataset.distribution.url
    assert manifest["filename"] == "fixture.json"
    assert manifest["format"] == "json"
    assert manifest["version"] == "v1"
    assert manifest["license"] == "CC-BY-4.0"
    assert manifest["attribution"] == "Fixture attribution"
    assert manifest["subset"] == "Fixture subset"
    assert manifest["request_method"] == "local_recovery"
    assert manifest["recovered_from"] == "Recovered from reference commit abc123"
    assert manifest["upstream_downloaded_at"] == "2026-08-20T23:44:22.786Z"
    assert manifest["import_verified"] is True
    assert manifest["retrieved_at"]

    destination = root / "raw" / dataset.id / snapshot_id
    assert (destination / "manifest.json").is_file()
    assert (destination / "fixture.json").read_bytes() == raw
    assert not (root / "staging" / dataset.id).exists() or not any(
        (root / "staging" / dataset.id).iterdir())

    second = import_snapshot(
        dataset, root, source, provenance_note="Recovered from reference commit abc123",
        expected_sha256=sha256, original_retrieved_at="2026-08-20T23:44:22.786Z",
    )
    assert second == manifest
    assert len(list(snapshots(root, dataset.id))) == 1


def distribution_version(dataset):
    return dataset.distribution.version


def test_import_rejects_conflicting_provenance_and_reuses_identical_metadata(tmp_path):
    source = tmp_path / "source.json"
    source.write_text(json.dumps(fixture_document()), encoding="utf-8")
    root = tmp_path / "storage"
    dataset = fixture_dataset()
    first = import_snapshot(dataset, root, source, provenance_note="first provenance")
    with pytest.raises(ValueError, match="conflicting recovery provenance"):
        import_snapshot(
            dataset, root, source, provenance_note="second provenance",
            original_source_url="https://example.test/mirror",
        )
    second = import_snapshot(dataset, root, source, provenance_note="first provenance")
    assert second == first
    assert len(list(snapshots(root, dataset.id))) == 1
    assert (root / "raw" / dataset.id / first["snapshot_id"] / "fixture.json").read_bytes() == (
        source.read_bytes())


def test_import_rejects_html_checksum_mismatch_invalid_json_and_tampering(tmp_path):
    root = tmp_path / "storage"
    dataset = fixture_dataset()

    html = tmp_path / "fake.json"
    html.write_text("<!DOCTYPE html><html><body>not data</body></html>", encoding="utf-8")
    with pytest.raises(ValueError, match="HTML"):
        import_snapshot(dataset, root, html, provenance_note="test")

    invalid = tmp_path / "invalid.json"
    invalid.write_text("{not valid json", encoding="utf-8")
    with pytest.raises(ValueError, match="valid UTF-8 JSON"):
        import_snapshot(dataset, root, invalid, provenance_note="test")

    source = tmp_path / "source.json"
    source.write_text(json.dumps(fixture_document()), encoding="utf-8")
    with pytest.raises(ValueError, match="SHA-256"):
        import_snapshot(dataset, root, source, provenance_note="test",
                        expected_sha256="0" * 64)
    with pytest.raises(ValueError, match="provenance"):
        import_snapshot(dataset, root, source, provenance_note="  ")
    with pytest.raises(ValueError, match="distribution"):
        import_snapshot(fixture_dataset(distribution=None), root, source, provenance_note="test")

    manifest = import_snapshot(dataset, root, source, provenance_note="test")
    payload = root / "raw" / dataset.id / manifest["snapshot_id"] / "fixture.json"
    payload.write_bytes(b'{"records":[]}')
    with pytest.raises(ValueError, match="integrity"):
        import_snapshot(dataset, root, source, provenance_note="test")
    assert payload.read_bytes() == b'{"records":[]}'


def test_cli_import_snapshot_works_for_documented_dataset(tmp_path, capsys):
    repository = tmp_path / "repo"
    catalogue_dir = repository / "catalog" / "datasets"
    catalogue_dir.mkdir(parents=True)
    dataset = fixture_dataset()
    document = json.loads(dataset.model_dump_json())
    (catalogue_dir / "fixture.yaml").write_text(
        yaml.safe_dump([document], sort_keys=False, allow_unicode=True), encoding="utf-8")
    source = tmp_path / "source.json"
    source.write_text(json.dumps(fixture_document()), encoding="utf-8")
    sha256 = hashlib.sha256(source.read_bytes()).hexdigest()
    storage = tmp_path / "storage"

    args = parser().parse_args([
        "--catalogue", str(catalogue_dir), "--storage", str(storage),
        "import-snapshot", "fixture-recovered", "--source", str(source),
        "--provenance", "CLI recovery test", "--expected-sha256", sha256,
        "--upstream-downloaded-at", "2026-08-20T23:44:22.786Z",
    ])
    assert run(args) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["request_method"] == "local_recovery"
    assert result["sha256"] == sha256
    assert (storage / "raw" / dataset.id / result["snapshot_id"] / "fixture.json").read_bytes() == (
        source.read_bytes())


def test_recovered_wrapper_profile_after_import(tmp_path):
    dataset = fixture_dataset(
        id="eea-wise-wfd-2022-it-status-recovered",
        name="WISE recovered fixture",
    )
    source = tmp_path / "wise.json"
    source.write_text(json.dumps(fixture_document()), encoding="utf-8")
    root = tmp_path / "storage"
    manifest = import_snapshot(dataset, root, source, provenance_note="fixture")
    directory = root / "raw" / dataset.id / manifest["snapshot_id"]
    profile = profile_snapshot(dataset, directory, manifest, root, 10_000_000, 10_000)
    assert profile["technical_validation"]["all_files_profiled"] is True
    [table] = profile["files"]
    assert table["record_count"] == 2
    assert table["duplicate_rows_after_first"] == 0
    assert table["columns"][0]["name"] == "cYear"
    checks = table["documented_field_checks"]
    assert "wrapper_metadata" in checks
    assert checks["cYear_range"]["minimum"] == 2022
    assert "swChemicalStatusValue" in checks["status_fields"]
    assert table["columns"][3]["null_count"] == 1


def test_recovery_and_missing_domain_catalogue_entries_load():
    from pathlib import Path
    from edh.catalog import load_catalogue
    catalogue = load_catalogue(Path("catalog/datasets"))
    recovered = catalogue["eea-wise-wfd-2022-it-status-recovered"]
    assert recovered.access_status == "documented"
    assert recovered.distribution.format == "json"
    assert recovered.distribution.filename == "wise-wfd-2022-it-status.json"
    for dataset_id in (
        "arpa-veneto-comuni-zonizzazione-acustica-2024",
        "appa-trento-radioattivita-gamma-ambientale",
        "regione-liguria-amianto-dm101-siti-2023",
    ):
        entry = catalogue[dataset_id]
        assert entry.eligible
        assert entry.human_review_required is True
        assert entry.license is not None
        assert entry.distribution is not None


def test_import_rejects_xml_html_and_credential_urls(tmp_path):
    root = tmp_path / "storage"
    dataset = fixture_dataset()
    html = tmp_path / "xhtml.json"
    html.write_text('<?xml version="1.0"?><html><body>error</body></html>', encoding="utf-8")
    with pytest.raises(ValueError, match="HTML"):
        import_snapshot(dataset, root, html, provenance_note="test")
    source = tmp_path / "source.json"
    source.write_text(json.dumps(fixture_document()), encoding="utf-8")
    with pytest.raises(ValueError):
        import_snapshot(dataset, root, source, provenance_note="test",
                        original_source_url="https://user:pass@example.test/data.json")


def test_import_rejects_manifest_path_traversal(tmp_path):
    source = tmp_path / "source.json"
    source.write_text(json.dumps(fixture_document()), encoding="utf-8")
    root = tmp_path / "storage"
    dataset = fixture_dataset()
    manifest = import_snapshot(dataset, root, source, provenance_note="test")
    snap_dir = root / "raw" / dataset.id / manifest["snapshot_id"]
    outside = root / "raw" / dataset.id / "outside.json"
    outside.write_bytes(source.read_bytes())
    tampered = dict(manifest, filename="../outside.json")
    (snap_dir / "manifest.json").write_text(json.dumps(tampered), encoding="utf-8")
    with pytest.raises(ValueError, match="unsafe filename"):
        import_snapshot(dataset, root, source, provenance_note="test")
