import hashlib
import io
import json
import os
from pathlib import Path

import pytest
import yaml

from edh import importing
from edh.catalog import Dataset, Distribution
from edh.cli import parser, run
from edh.importing import bounded_copy, import_snapshot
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


def test_import_cap_equal_to_source_size_succeeds_after_preflight_fix(tmp_path):
    source = tmp_path / "source.json"
    source.write_text(json.dumps(fixture_document()), encoding="utf-8")
    source_size = source.stat().st_size
    root = tmp_path / "storage"
    dataset = fixture_dataset()

    # Previously the staged copy was charged again, so cap == source_size failed.
    manifest = import_snapshot(
        dataset, root, source, provenance_note="preflight budget test", cap=source_size)
    assert manifest["size_bytes"] == source_size
    assert manifest["sha256"] == hashlib.sha256(source.read_bytes()).hexdigest()
    assert (root / "raw" / dataset.id / manifest["snapshot_id"] / "fixture.json").is_file()
    assert not (root / "staging" / dataset.id).exists() or not any(
        (root / "staging" / dataset.id).iterdir())


def test_import_over_budget_fails_before_staging_or_copy(tmp_path, monkeypatch):
    source = tmp_path / "source.json"
    source.write_text(json.dumps(fixture_document()), encoding="utf-8")
    source_size = source.stat().st_size
    root = tmp_path / "storage"
    dataset = fixture_dataset()
    bounded_calls = []
    copyfileobj_calls = []

    def record_bounded(*args, **kwargs):
        bounded_calls.append((args, kwargs))
        raise AssertionError("bounded_copy must not run for over-budget import")

    def record_copyfileobj(*args, **kwargs):
        copyfileobj_calls.append((args, kwargs))
        raise AssertionError("shutil.copyfileobj must not run for over-budget import")

    monkeypatch.setattr(importing, "bounded_copy", record_bounded)
    monkeypatch.setattr(importing.shutil, "copyfileobj", record_copyfileobj)
    with pytest.raises(ValueError, match="budget available"):
        import_snapshot(
            dataset, root, source, provenance_note="over budget",
            cap=source_size - 1)
    assert bounded_calls == []
    assert copyfileobj_calls == []
    assert not (root / "staging").exists()
    assert not (root / "raw").exists()


def test_bounded_copy_rejects_source_exceeding_bound_and_truncation():
    output = io.BytesIO()
    with pytest.raises(ValueError, match="grew beyond expected size"):
        bounded_copy(io.BytesIO(b"12345"), output, 4)
    assert output.getvalue() == b"1234"

    short_output = io.BytesIO()
    with pytest.raises(ValueError, match="shorter than expected size"):
        bounded_copy(io.BytesIO(b"123"), short_output, 4)
    assert short_output.getvalue() == b"123"

    exact_output = io.BytesIO()
    assert bounded_copy(io.BytesIO(b"1234"), exact_output, 4, chunk_size=2) == 4
    assert exact_output.getvalue() == b"1234"


def test_import_reuses_existing_snapshot_with_restrictive_cap_without_copy(
        tmp_path, monkeypatch):
    source = tmp_path / "source.json"
    source.write_text(json.dumps(fixture_document()), encoding="utf-8")
    root = tmp_path / "storage"
    dataset = fixture_dataset()
    first = import_snapshot(dataset, root, source, provenance_note="reuse test")
    bounded_calls = []

    def fail_bounded(*args, **kwargs):
        bounded_calls.append((args, kwargs))
        raise AssertionError("reuse must not copy into staging")

    monkeypatch.setattr(importing, "bounded_copy", fail_bounded)
    second = import_snapshot(dataset, root, source, provenance_note="reuse test", cap=1)
    assert second == first
    assert bounded_calls == []
    assert len(list(snapshots(root, dataset.id))) == 1
    assert not (root / "staging").exists()
    statuses = [
        json.loads(path.read_text())["status"]
        for path in (root / "logs" / dataset.id).glob("*.json")
    ]
    assert "reused" in statuses


def test_import_reuses_equivalent_duplicate_with_restrictive_cap_without_copy(
        tmp_path, monkeypatch):
    source = tmp_path / "source.json"
    source.write_text(json.dumps(fixture_document()), encoding="utf-8")
    root = tmp_path / "storage"
    dataset = fixture_dataset()
    first = import_snapshot(dataset, root, source, provenance_note="equivalent reuse")
    other_version = fixture_dataset()
    other_version.distribution.version = "v2"
    bounded_calls = []

    def fail_bounded(*args, **kwargs):
        bounded_calls.append((args, kwargs))
        raise AssertionError("equivalent duplicate reuse must not copy into staging")

    monkeypatch.setattr(importing, "bounded_copy", fail_bounded)
    second = import_snapshot(
        other_version, root, source, provenance_note="equivalent reuse", cap=1)
    assert second == first
    assert bounded_calls == []
    assert len(list(snapshots(root, dataset.id))) == 1
    assert not (root / "staging").exists()
    statuses = [
        json.loads(path.read_text())["status"]
        for path in (root / "logs" / dataset.id).glob("*.json")
    ]
    assert "equivalent_duplicate_reused" in statuses


def install_mutating_source_open(monkeypatch, source, mutation):
    source = Path(source)
    real_open = Path.open
    state = {"triggered": False}

    class MutatingReader:
        def __init__(self, handle):
            self._handle = handle

        def __enter__(self):
            self._handle.__enter__()
            return self

        def __exit__(self, *args):
            return self._handle.__exit__(*args)

        def __getattr__(self, name):
            return getattr(self._handle, name)

        def read(self, size=-1):
            data = self._handle.read(size)
            if not state["triggered"]:
                state["triggered"] = True
                if mutation == "grow":
                    with real_open(source, "ab") as extra:
                        extra.write(b"x")
                elif mutation == "truncate":
                    os.truncate(source, 0)
                else:
                    raise AssertionError(f"unsupported mutation: {mutation}")
            return data

    def patched_open(self, *args, **kwargs):
        handle = real_open(self, *args, **kwargs)
        if Path(self) == source and args and args[0] == "rb" and not state["triggered"]:
            return MutatingReader(handle)
        return handle

    monkeypatch.setattr(Path, "open", patched_open)


@pytest.mark.parametrize(("mutation", "message"), [
    ("grow", "grew"),
    ("truncate", "truncated"),
])
def test_guarded_source_digest_rejects_mutation_during_read(
        tmp_path, monkeypatch, mutation, message):
    source = tmp_path / "source.json"
    source.write_text(json.dumps(fixture_document()) * 20, encoding="utf-8")
    install_mutating_source_open(monkeypatch, source, mutation)
    with pytest.raises(ValueError, match=message):
        importing.guarded_source_digest(source, chunk_size=16)


@pytest.mark.parametrize("reuse_mode", ["existing", "equivalent"])
@pytest.mark.parametrize("mutation", ["grow", "truncate"])
def test_import_reuse_rejects_source_mutation_without_reuse_log(
        tmp_path, monkeypatch, reuse_mode, mutation):
    source = tmp_path / "source.json"
    source.write_text(json.dumps(fixture_document()), encoding="utf-8")
    root = tmp_path / "storage"
    dataset = fixture_dataset()
    import_snapshot(dataset, root, source, provenance_note="mutation reuse")
    logs_before = sorted((root / "logs" / dataset.id).glob("*.json"))
    if reuse_mode == "existing":
        target_dataset = dataset
    else:
        target_dataset = fixture_dataset()
        target_dataset.distribution.version = "v2"
    install_mutating_source_open(monkeypatch, source, mutation)
    with pytest.raises(ValueError, match="changed"):
        import_snapshot(
            target_dataset, root, source, provenance_note="mutation reuse", cap=1)
    logs_after = sorted((root / "logs" / dataset.id).glob("*.json"))
    assert logs_after == logs_before
    statuses = [json.loads(path.read_text())["status"] for path in logs_after]
    assert "reused" not in statuses
    assert "equivalent_duplicate_reused" not in statuses
    assert len(list(snapshots(root, dataset.id))) == 1


@pytest.mark.parametrize("reuse_mode", ["existing", "equivalent"])
def test_import_reuse_rechecks_source_identity_before_logging(
        tmp_path, monkeypatch, reuse_mode):
    source = tmp_path / "source.json"
    source.write_text(json.dumps(fixture_document()), encoding="utf-8")
    root = tmp_path / "storage"
    dataset = fixture_dataset()
    import_snapshot(dataset, root, source, provenance_note="identity reuse")
    logs_before = sorted((root / "logs" / dataset.id).glob("*.json"))
    original_validate = importing._validate_import_payload
    mutated = {"done": False}

    def validate_then_mutate(path, distribution):
        original_validate(path, distribution)
        if not mutated["done"]:
            mutated["done"] = True
            with source.open("ab") as extra:
                extra.write(b"x")

    monkeypatch.setattr(importing, "_validate_import_payload", validate_then_mutate)
    if reuse_mode == "existing":
        target_dataset = dataset
    else:
        target_dataset = fixture_dataset()
        target_dataset.distribution.version = "v2"
    with pytest.raises(ValueError, match="source identity changed"):
        import_snapshot(
            target_dataset, root, source, provenance_note="identity reuse", cap=1)
    logs_after = sorted((root / "logs" / dataset.id).glob("*.json"))
    assert logs_after == logs_before


def write_manual_local_snapshot(root, dataset, payload_bytes, provenance_note):
    sha256 = hashlib.sha256(payload_bytes).hexdigest()
    snapshot_id = hashlib.sha256(
        f"{dataset.distribution.url}\n{dataset.distribution.version}\n{sha256}".encode()
    ).hexdigest()
    destination = root / "raw" / dataset.id / snapshot_id
    destination.mkdir(parents=True)
    (destination / dataset.distribution.filename).write_bytes(payload_bytes)
    manifest = {
        "dataset_id": dataset.id,
        "snapshot_id": snapshot_id,
        "source_url": dataset.distribution.url,
        "original_source_url": dataset.distribution.url,
        "filename": dataset.distribution.filename,
        "format": dataset.distribution.format,
        "version": dataset.distribution.version,
        "sha256": sha256,
        "request_method": "local_recovery",
        "recovered_from": provenance_note,
    }
    (destination / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return destination


@pytest.mark.parametrize("reuse_mode", ["existing", "equivalent"])
def test_import_reuse_rejects_existing_snapshot_with_invalid_current_payload(
        tmp_path, reuse_mode):
    payload_bytes = json.dumps({"records": "not-a-list"}).encode("utf-8")
    source = tmp_path / "source.json"
    source.write_bytes(payload_bytes)
    root = tmp_path / "storage"
    dataset = fixture_dataset()
    write_manual_local_snapshot(root, dataset, payload_bytes, "invalid payload reuse")
    if reuse_mode == "existing":
        target_dataset = dataset
    else:
        target_dataset = fixture_dataset()
        target_dataset.distribution.version = "v2"
    with pytest.raises(ValueError, match="non-list records field"):
        import_snapshot(
            target_dataset, root, source, provenance_note="invalid payload reuse", cap=1)
    assert not (root / "logs").exists() or not list((root / "logs").rglob("*.json"))
