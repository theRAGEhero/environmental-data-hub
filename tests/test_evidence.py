import hashlib
import json
import os
from pathlib import Path

import pytest

import edh.evidence as evidence
from edh.evidence import load_frozen_inputs


def fixture_inputs(tmp_path: Path):
    files = {
        "alpha.json": b'{"alpha": 1}\n',
        "beta.bin": b"metadata bytes\x00\xff\n",
    }
    root = tmp_path / "metadata"
    root.mkdir()
    entries = []
    for name, data in files.items():
        (root / name).write_bytes(data)
        entries.append({
            "name": name,
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
        })
    manifest = {
        "schema_version": 1,
        "ws1_commit": "a" * 40,
        "ws2_commit": "b" * 40,
        "files": entries,
    }
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    return root, manifest_path, manifest, files


def test_load_frozen_inputs_is_deterministic_and_returns_verified_bytes(tmp_path):
    root, manifest_path, manifest, files = fixture_inputs(tmp_path)
    expected_names = frozenset(files)

    first_manifest, first_files = load_frozen_inputs(root, manifest_path, expected_names)
    second_manifest, second_files = load_frozen_inputs(root, manifest_path, expected_names)

    assert first_manifest == second_manifest == manifest
    assert first_files == second_files == files
    assert all(type(data) is bytes for data in first_files.values())


def test_rejects_missing_manifest_and_missing_metadata(tmp_path):
    root, manifest_path, _, files = fixture_inputs(tmp_path)
    expected_names = frozenset(files)

    with pytest.raises(ValueError, match="missing"):
        load_frozen_inputs(root, tmp_path / "absent.json", expected_names)

    (root / "alpha.json").unlink()
    with pytest.raises(ValueError, match="missing"):
        load_frozen_inputs(root, manifest_path, expected_names)


def test_rejects_duplicate_manifest_object_keys(tmp_path):
    root, manifest_path, manifest, files = fixture_inputs(tmp_path)
    raw = json.dumps(manifest)
    duplicated = raw.replace(
        '"schema_version": 1',
        '"schema_version": 1, "schema_version": 1',
        1,
    )
    assert duplicated != raw
    manifest_path.write_text(duplicated, encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate JSON key"):
        load_frozen_inputs(root, manifest_path, frozenset(files))

    nested = raw.replace(
        '"name": "alpha.json"',
        '"name": "alpha.json", "name": "alpha.json"',
        1,
    )
    assert nested != raw
    manifest_path.write_text(nested, encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate JSON key"):
        load_frozen_inputs(root, manifest_path, frozenset(files))


def test_rejects_duplicate_file_entry(tmp_path):
    root, manifest_path, manifest, files = fixture_inputs(tmp_path)
    manifest["files"].append(dict(manifest["files"][0]))
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate file entry"):
        load_frozen_inputs(root, manifest_path, frozenset(files))


def test_rejects_changed_metadata_content_and_size(tmp_path):
    root, manifest_path, _, files = fixture_inputs(tmp_path)
    expected_names = frozenset(files)
    original = (root / "alpha.json").read_bytes()

    changed_same_size = original[:-1] + b"X"
    assert len(changed_same_size) == len(original)
    (root / "alpha.json").write_bytes(changed_same_size)
    with pytest.raises(ValueError, match="checksum"):
        load_frozen_inputs(root, manifest_path, expected_names)

    (root / "alpha.json").write_bytes(original + b"extra")
    with pytest.raises(ValueError, match="changed"):
        load_frozen_inputs(root, manifest_path, expected_names)


def test_rejects_symlink_manifest_and_symlink_leaf(tmp_path):
    root, manifest_path, _, files = fixture_inputs(tmp_path)
    expected_names = frozenset(files)

    manifest_link = tmp_path / "manifest-link.json"
    manifest_link.symlink_to(manifest_path)
    with pytest.raises(ValueError, match="symlink"):
        load_frozen_inputs(root, manifest_link, expected_names)

    outside = tmp_path / "outside.json"
    outside.write_bytes(files["alpha.json"])
    (root / "alpha.json").unlink()
    (root / "alpha.json").symlink_to(outside)
    with pytest.raises(ValueError, match="symlink"):
        load_frozen_inputs(root, manifest_path, expected_names)


def test_rejects_non_regular_metadata_without_blocking(tmp_path):
    root, manifest_path, _, files = fixture_inputs(tmp_path)
    (root / "alpha.json").unlink()
    os.mkfifo(root / "alpha.json")
    with pytest.raises(ValueError, match="not a regular file"):
        load_frozen_inputs(root, manifest_path, frozenset(files))


def test_rejects_oversized_manifest(tmp_path, monkeypatch):
    root, manifest_path, _, files = fixture_inputs(tmp_path)
    monkeypatch.setattr(evidence, "MAX_MANIFEST_BYTES", manifest_path.stat().st_size - 1)
    with pytest.raises(ValueError, match="limit"):
        load_frozen_inputs(root, manifest_path, frozenset(files))


def test_rejects_oversized_total_metadata_before_reading(tmp_path, monkeypatch):
    root, manifest_path, manifest, files = fixture_inputs(tmp_path)
    total = sum(entry["bytes"] for entry in manifest["files"])
    monkeypatch.setattr(evidence, "MAX_TOTAL_METADATA_BYTES", total - 1)
    # The cap must fail before missing metadata is opened or read.
    (root / "alpha.json").unlink()
    with pytest.raises(ValueError, match="limit"):
        load_frozen_inputs(root, manifest_path, frozenset(files))


@pytest.mark.parametrize(
    "bad_name",
    ["../escape.txt", "/absolute.txt", "sub/file.txt", "sub\\file.txt", "caf\u00e9.txt", ".", ".."],
)
def test_rejects_non_basename_and_external_names(tmp_path, bad_name):
    root, manifest_path, manifest, files = fixture_inputs(tmp_path)
    manifest["files"][0]["name"] = bad_name
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="basename"):
        load_frozen_inputs(root, manifest_path, frozenset(files))


def test_rejects_manifest_expected_set_mismatch(tmp_path):
    root, manifest_path, _, files = fixture_inputs(tmp_path)
    with pytest.raises(ValueError, match="does not match expected"):
        load_frozen_inputs(root, manifest_path, frozenset({"alpha.json"}))
    with pytest.raises(ValueError, match="does not match expected"):
        load_frozen_inputs(root, manifest_path, frozenset({*files, "gamma.json"}))


def test_rejects_malformed_manifest_contract(tmp_path):
    root, manifest_path, manifest, files = fixture_inputs(tmp_path)
    expected_names = frozenset(files)
    cases = []

    extra_key = json.loads(json.dumps(manifest))
    extra_key["extra"] = True
    cases.append((extra_key, "keys"))

    missing_key = json.loads(json.dumps(manifest))
    del missing_key["ws2_commit"]
    cases.append((missing_key, "keys"))

    bad_schema = json.loads(json.dumps(manifest))
    bad_schema["schema_version"] = True
    cases.append((bad_schema, "schema_version"))

    bad_ws1 = json.loads(json.dumps(manifest))
    bad_ws1["ws1_commit"] = "A" * 40
    cases.append((bad_ws1, "ws1_commit"))

    bad_ws2 = json.loads(json.dumps(manifest))
    bad_ws2["ws2_commit"] = "b" * 39
    cases.append((bad_ws2, "ws2_commit"))

    bad_entry_key = json.loads(json.dumps(manifest))
    bad_entry_key["files"][0]["extra"] = 1
    cases.append((bad_entry_key, "keys"))

    bad_size = json.loads(json.dumps(manifest))
    bad_size["files"][0]["bytes"] = True
    cases.append((bad_size, "bytes"))

    bad_sha = json.loads(json.dumps(manifest))
    bad_sha["files"][0]["sha256"] = "C" * 64
    cases.append((bad_sha, "sha256"))

    for document, pattern in cases:
        manifest_path.write_text(json.dumps(document), encoding="utf-8")
        with pytest.raises(ValueError, match=pattern):
            load_frozen_inputs(root, manifest_path, expected_names)
