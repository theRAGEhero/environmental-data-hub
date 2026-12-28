import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import os
import threading
from pathlib import Path

import pytest

import edh.build_bundle as build_bundle_module
from edh.build_bundle import (
    BuildError,
    BuildInput,
    BuildSpec,
    build_bundle,
    canonical_json_bytes,
)


ARTIFACTS = {
    "table.parquet": b"PAR1synthetic-parquet-bytesPAR1",
    "query.duckdb": b"synthetic-duckdb-bytes",
}


def make_spec(**overrides):
    values = {
        "schema_version": 1,
        "recipe_version": "recipe-v1",
        "recipe_sha256": "1" * 64,
        "runtime_version": "python-3.12-duckdb-1.4",
    }
    values.update(overrides)
    return BuildSpec(**values)


def make_inputs():
    return (
        BuildInput(
            role="fixture",
            input_id="raw",
            sha256=hashlib.sha256(b"synthetic source bytes").hexdigest(),
        ),
        BuildInput(
            role="schema",
            input_id="columns",
            sha256=hashlib.sha256(b"column: integer").hexdigest(),
        ),
    )


def deterministic_writer(staging: Path) -> None:
    (staging / "table.parquet").write_bytes(ARTIFACTS["table.parquet"])
    (staging / "query.duckdb").write_bytes(ARTIFACTS["query.duckdb"])


def reverse_order_writer(staging: Path) -> None:
    (staging / "query.duckdb").write_bytes(ARTIFACTS["query.duckdb"])
    (staging / "table.parquet").write_bytes(ARTIFACTS["table.parquet"])


def staging_dirs(root: Path) -> list[Path]:
    return sorted(path for path in root.iterdir() if path.name.startswith(".staging-"))


def snapshot_dir(directory: Path) -> dict[str, tuple[bytes, int, int]]:
    return {
        path.name: (
            path.read_bytes(),
            path.stat().st_mtime_ns,
            path.stat().st_ino,
        )
        for path in sorted(directory.iterdir())
    }


def snapshot_contents(directory: Path) -> dict[str, bytes]:
    return {
        path.name: path.read_bytes()
        for path in sorted(directory.iterdir())
    }


def test_seals_canonical_manifest_and_reuses_existing_version(tmp_path):
    root = tmp_path / "output"
    result = build_bundle(root, make_spec(), make_inputs(), deterministic_writer)

    assert result.reused is False
    assert result.version_id == hashlib.sha256(result.manifest_bytes).hexdigest()
    assert result.version_dir == root / "versions" / result.version_id
    assert result.manifest_bytes == canonical_json_bytes(result.manifest)
    assert json.loads(result.manifest_bytes.decode("utf-8")) == result.manifest
    assert result.manifest["manifest_version"] == 1
    assert result.manifest["schema_version"] == 1
    assert result.manifest["recipe_version"] == "recipe-v1"
    assert result.manifest["recipe_sha256"] == "1" * 64
    assert result.manifest["runtime_version"] == "python-3.12-duckdb-1.4"
    assert result.manifest["hash_algorithm"] == "sha256"
    assert result.manifest["hash_version"] == 1
    assert [
        (entry["role"], entry["id"]) for entry in result.manifest["inputs"]
    ] == [("fixture", "raw"), ("schema", "columns")]

    artifacts = result.manifest["artifacts"]
    assert [entry["name"] for entry in artifacts] == sorted(ARTIFACTS)
    for entry in artifacts:
        data = ARTIFACTS[entry["name"]]
        assert entry["bytes"] == len(data)
        assert entry["sha256"] == hashlib.sha256(data).hexdigest()
        assert (result.version_dir / entry["name"]).read_bytes() == data

    assert (result.version_dir / "manifest.json").read_bytes() == result.manifest_bytes
    assert not (root / "current").exists()
    assert not (root / "versions" / "current").exists()
    assert [path.name for path in (root / "versions").iterdir()] == [result.version_id]
    assert staging_dirs(root) == []

    before = snapshot_dir(result.version_dir)
    second = build_bundle(
        root, make_spec(), tuple(reversed(make_inputs())), reverse_order_writer
    )
    assert second.reused is True
    assert second.version_id == result.version_id
    assert second.manifest_bytes == result.manifest_bytes
    assert snapshot_dir(result.version_dir) == before
    assert staging_dirs(root) == []


def test_same_logical_build_is_byte_identical_across_roots(tmp_path):
    first = build_bundle(
        tmp_path / "first", make_spec(), make_inputs(), deterministic_writer
    )
    second = build_bundle(
        tmp_path / "second", make_spec(), tuple(reversed(make_inputs())), reverse_order_writer
    )

    assert first.version_id == second.version_id
    assert first.manifest_bytes == second.manifest_bytes
    assert snapshot_contents(first.version_dir) == snapshot_contents(second.version_dir)


def test_writer_error_rolls_back_staging(tmp_path):
    root = tmp_path / "output"

    def failing_writer(staging: Path) -> None:
        (staging / "partial.parquet").write_bytes(b"partial")
        raise RuntimeError("writer failed")

    with pytest.raises(RuntimeError, match="writer failed"):
        build_bundle(root, make_spec(), make_inputs(), failing_writer)

    assert root.is_dir()
    assert list(root.iterdir()) == []
    assert not (root / "versions").exists()


def test_competing_identical_builds_seal_once_and_reuse(tmp_path):
    root = tmp_path / "output"
    barrier = threading.Barrier(2, timeout=10)

    def competing_writer(staging: Path) -> None:
        deterministic_writer(staging)
        barrier.wait()

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [
            executor.submit(
                build_bundle, root, make_spec(), make_inputs(), competing_writer
            )
            for _ in range(2)
        ]
        results = [future.result(timeout=30) for future in futures]

    assert results[0].version_id == results[1].version_id
    assert sorted(result.reused for result in results) == [False, True]
    version_dirs = list((root / "versions").iterdir())
    assert len(version_dirs) == 1
    assert version_dirs[0].name == results[0].version_id
    assert (version_dirs[0] / "table.parquet").read_bytes() == ARTIFACTS["table.parquet"]
    assert staging_dirs(root) == []

    before = snapshot_dir(version_dirs[0])
    reused = build_bundle(root, make_spec(), make_inputs(), deterministic_writer)
    assert reused.reused is True
    assert snapshot_dir(version_dirs[0]) == before


def test_drift_changes_version_and_preserves_previous_bytes(tmp_path):
    root = tmp_path / "output"
    base_inputs = make_inputs()
    base = build_bundle(root, make_spec(), base_inputs, deterministic_writer)
    base_snapshot = snapshot_dir(base.version_dir)

    changed_inputs = (
        BuildInput(
            role="fixture",
            input_id="raw",
            sha256=hashlib.sha256(b"changed source bytes").hexdigest(),
        ),
        base_inputs[1],
    )
    variants = [
        (replace(make_spec(), schema_version=2), base_inputs),
        (replace(make_spec(), recipe_version="recipe-v2"), base_inputs),
        (replace(make_spec(), recipe_sha256="2" * 64), base_inputs),
        (replace(make_spec(), runtime_version="python-3.13-duckdb-1.4"), base_inputs),
        (make_spec(), changed_inputs),
    ]
    seen = {base.version_id}
    for spec, inputs in variants:
        result = build_bundle(root, spec, inputs, deterministic_writer)
        assert result.reused is False
        assert result.version_id not in seen
        seen.add(result.version_id)

    def changed_writer(staging: Path) -> None:
        (staging / "table.parquet").write_bytes(b"different artifact bytes")
        (staging / "query.duckdb").write_bytes(ARTIFACTS["query.duckdb"])

    content_drift = build_bundle(root, make_spec(), base_inputs, changed_writer)
    assert content_drift.version_id not in seen
    seen.add(content_drift.version_id)

    assert {path.name for path in (root / "versions").iterdir()} == seen
    assert snapshot_dir(base.version_dir) == base_snapshot
    assert staging_dirs(root) == []


def test_corrupt_existing_immutable_target_is_rejected_untouched(tmp_path):
    root = tmp_path / "output"
    good = build_bundle(root, make_spec(), make_inputs(), deterministic_writer)
    artifact_path = good.version_dir / "table.parquet"
    manifest_path = good.version_dir / "manifest.json"
    original_manifest = manifest_path.read_bytes()
    corrupted = b"X" * len(ARTIFACTS["table.parquet"])
    artifact_path.write_bytes(corrupted)

    with pytest.raises(BuildError, match="corrupt|differ|refusing"):
        build_bundle(root, make_spec(), make_inputs(), deterministic_writer)

    assert artifact_path.read_bytes() == corrupted
    assert manifest_path.read_bytes() == original_manifest
    assert [path.name for path in (root / "versions").iterdir()] == [good.version_id]
    assert staging_dirs(root) == []


def test_changed_existing_manifest_is_rejected_untouched(tmp_path):
    root = tmp_path / "output"
    good = build_bundle(root, make_spec(), make_inputs(), deterministic_writer)
    manifest_path = good.version_dir / "manifest.json"
    manifest_path.write_bytes(good.manifest_bytes + b"\n")
    changed_manifest = manifest_path.read_bytes()

    with pytest.raises(BuildError, match="manifest differs|refusing"):
        build_bundle(root, make_spec(), make_inputs(), deterministic_writer)

    assert manifest_path.read_bytes() == changed_manifest
    assert (good.version_dir / "table.parquet").read_bytes() == ARTIFACTS["table.parquet"]
    assert staging_dirs(root) == []


def test_extra_entry_in_existing_version_is_rejected_untouched(tmp_path):
    root = tmp_path / "output"
    good = build_bundle(root, make_spec(), make_inputs(), deterministic_writer)
    extra = good.version_dir / "unexpected.parquet"
    extra.write_bytes(b"extra")

    with pytest.raises(BuildError, match="contents differ|refusing"):
        build_bundle(root, make_spec(), make_inputs(), deterministic_writer)

    assert extra.read_bytes() == b"extra"
    assert staging_dirs(root) == []


@pytest.mark.parametrize(
    ("case", "writer", "pattern"),
    [
        (
            "symlink",
            lambda staging: (
                deterministic_writer(staging),
                (staging / "linked.parquet").symlink_to(staging / "table.parquet"),
            ),
            "symlink",
        ),
        (
            "subdirectory",
            lambda staging: (
                deterministic_writer(staging),
                (staging / "nested").mkdir(),
            ),
            "directory",
        ),
        (
            "reserved-manifest",
            lambda staging: (
                (staging / "manifest.json").write_bytes(b"forged"),
                (staging / "table.parquet").write_bytes(ARTIFACTS["table.parquet"]),
            ),
            "reserved",
        ),
        (
            "fifo",
            lambda staging: (
                deterministic_writer(staging),
                os.mkfifo(staging / "pipe.parquet"),
            ),
            "not a regular file",
        ),
    ],
)
def test_rejects_invalid_staged_entries_and_rolls_back(
    tmp_path, case, writer, pattern
):
    root = tmp_path / case
    with pytest.raises(BuildError, match=pattern):
        build_bundle(root, make_spec(), make_inputs(), writer)

    assert not (root / "versions").exists()
    assert staging_dirs(root) == []


def test_symlink_rejection_does_not_touch_outside_target(tmp_path):
    root = tmp_path / "output"
    outside = tmp_path / "outside.bin"
    outside.write_bytes(b"outside bytes")

    def symlink_writer(staging: Path) -> None:
        deterministic_writer(staging)
        (staging / "linked.parquet").symlink_to(outside)

    with pytest.raises(BuildError, match="symlink"):
        build_bundle(root, make_spec(), make_inputs(), symlink_writer)

    assert outside.read_bytes() == b"outside bytes"
    assert not (root / "versions").exists()
    assert staging_dirs(root) == []


def test_bounded_artifact_limits_reject_and_rollback(tmp_path, monkeypatch):
    monkeypatch.setattr(build_bundle_module, "MAX_ARTIFACTS", 1)
    root = tmp_path / "too-many"
    with pytest.raises(BuildError, match="limit"):
        build_bundle(root, make_spec(), make_inputs(), deterministic_writer)
    assert not (root / "versions").exists()
    assert staging_dirs(root) == []

    monkeypatch.setattr(build_bundle_module, "MAX_ARTIFACTS", 16)
    monkeypatch.setattr(build_bundle_module, "MAX_ARTIFACT_BYTES", 4)
    root = tmp_path / "too-large"
    with pytest.raises(BuildError, match="limit|bytes"):
        build_bundle(root, make_spec(), make_inputs(), deterministic_writer)
    assert not (root / "versions").exists()
    assert staging_dirs(root) == []


def test_invalid_references_and_specs_fail_before_creating_output(tmp_path):
    sha = hashlib.sha256(b"x").hexdigest()
    with pytest.raises(BuildError, match="schema_version"):
        make_spec(schema_version=0)
    with pytest.raises(BuildError, match="schema_version"):
        make_spec(schema_version=True)
    with pytest.raises(BuildError, match="recipe_version"):
        make_spec(recipe_version="bad version")
    with pytest.raises(BuildError, match="recipe_sha256"):
        make_spec(recipe_sha256="A" * 64)
    with pytest.raises(BuildError, match="runtime_version"):
        make_spec(runtime_version="")
    with pytest.raises(BuildError, match="safe ASCII"):
        BuildInput(role="../escape", input_id="raw", sha256=sha)
    with pytest.raises(BuildError, match="safe ASCII"):
        BuildInput(role="fixture", input_id="nested/file", sha256=sha)
    with pytest.raises(BuildError, match="64 lowercase"):
        BuildInput(role="fixture", input_id="raw", sha256="not-a-digest")

    root = tmp_path / "output"
    duplicate = BuildInput(role="fixture", input_id="raw", sha256=sha)
    with pytest.raises(BuildError, match="duplicate input"):
        build_bundle(root, make_spec(), (duplicate, duplicate), deterministic_writer)
    assert not root.exists()

    with pytest.raises(BuildError, match="at least one input"):
        build_bundle(root, make_spec(), (), deterministic_writer)
    assert not root.exists()
