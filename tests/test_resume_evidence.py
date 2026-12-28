import hashlib
import io
import json
import threading
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from edh.acquire import acquire, preflight, session
from edh.catalog import Dataset, Distribution
from edh.storage import digest, snapshots, write_json


def make_release():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("../../table.csv", "id,result\n1,0\n2,\n2,\n")
    return buffer.getvalue()


def make_rebundled_release():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        info = zipfile.ZipInfo("../../table.csv", date_time=(2030, 1, 1, 0, 0, 0))
        archive.writestr(info, "id,result\n1,0\n2,\n2,\n")
    return buffer.getvalue()


@pytest.fixture
def release():
    return make_release()


@pytest.fixture
def http_file(release):
    class Handler(BaseHTTPRequestHandler):
        requests_seen = []

        def log_message(self, *args):
            pass

        def etag_for_head(self):
            if self.path == "/weak":
                return 'W/"v1"'
            if self.path == "/missing":
                return None
            return '"v1"'

        def do_HEAD(self):
            self.send_response(200)
            self.send_header("Content-Length", str(len(release)))
            self.send_header("Content-Type", "application/zip")
            etag = self.etag_for_head()
            if etag:
                self.send_header("ETag", etag)
            self.end_headers()

        def do_GET(self):
            range_header = self.headers.get("Range")
            attempt_number = sum(1 for item in Handler.requests_seen if item["path"] == self.path)
            Handler.requests_seen.append({
                "path": self.path,
                "range": range_header,
                "if_range": self.headers.get("If-Range"),
            })
            if self.path in {"/interrupt-missing", "/interrupt-matching"} and attempt_number == 0:
                self.send_response(200)
                self.send_header("Content-Length", "17")
                self.send_header("Content-Type", "application/zip")
                if self.path == "/interrupt-matching":
                    self.send_header("ETag", '"v1"')
                self.end_headers()
                self.wfile.write(release[:17] if self.path == "/interrupt-matching"
                                 else b"X" * 17)
                self.wfile.flush()
                return
            offset = int(range_header.removeprefix("bytes=").rstrip("-")) if range_header else 0
            status = 206 if range_header else 200
            etag = '"v1"'
            if self.path == "/weak":
                etag = 'W/"v1"'
            elif self.path in {"/missing", "/missing-get", "/response-missing"}:
                etag = None
            elif self.path == "/response-weak":
                etag = 'W/"v1"'
            elif self.path == "/etag-change":
                etag = '"v2"'
            if self.path == "/etag-change" and range_header:
                status = 200
                offset = 0
            start = offset + 1 if self.path == "/wrong-range" else offset
            self.send_response(status)
            if status == 206:
                self.send_header(
                    "Content-Range", f"bytes {start}-{len(release) - 1}/{len(release)}")
            self.send_header("Content-Length", str(len(release) - offset))
            self.send_header("Content-Type", "application/zip")
            if etag:
                self.send_header("ETag", etag)
            self.end_headers()
            self.wfile.write(release[offset:])

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}", Handler.requests_seen
        finally:
            server.shutdown()
            thread.join()


def make_dataset(url, data, publisher_md5="auto"):
    if publisher_md5 == "auto":
        publisher_md5 = hashlib.md5(data, usedforsecurity=False).hexdigest()
    return Dataset(
        id="fixture", name="Fixture", domain="water", license="CC0-1.0",
        access_status="verified_headers",
        distribution=Distribution(
            url=url, filename="release.zip", version="1", format="zip",
            size_bytes=len(data), publisher_md5=publisher_md5, authentication="none",
        ),
    )


def pending_dir(root, dataset):
    token = hashlib.sha256(dataset.distribution.url.encode()).hexdigest()
    return root / "staging" / dataset.id / token


def seed_pending(root, dataset, expected, payload_bytes, proof=None):
    pending = pending_dir(root, dataset)
    pending.mkdir(parents=True, exist_ok=True)
    state = expected
    if proof is not None:
        state = {
            **expected,
            "attempt": {
                "partial_bytes": len(payload_bytes),
                "partial_sha256": hashlib.sha256(payload_bytes).hexdigest(),
                "representation_proof": proof,
            },
        }
    write_json(pending / "transfer.json", state)
    (pending / dataset.distribution.filename).write_bytes(payload_bytes)
    return pending


def strong_proof(expected):
    return {"kind": "strong_etag", "validator": expected["http"]["ETag"]}


def preflight_for(dataset):
    with session(0) as client:
        return preflight(client, dataset.distribution)


def quarantined_payloads(root, dataset):
    return list((root / "quarantine" / dataset.id).rglob(dataset.distribution.filename))


def test_same_size_stale_pending_cannot_be_promoted_without_get_or_pin(
        tmp_path, http_file, release):
    base, seen = http_file
    root = tmp_path / "store"
    dataset = make_dataset(f"{base}/file", release, publisher_md5=None)
    stale = b"x" * len(release)
    seed_pending(root, dataset, preflight_for(dataset), stale)

    manifest = acquire(dataset, root, 1_000_000, 10_000, 0, dry_run=False)

    assert manifest["sha256"] == hashlib.sha256(release).hexdigest()
    assert seen == [{"path": "/file", "range": None, "if_range": None}]
    assert (root / "raw" / dataset.id / manifest["snapshot_id"] / "release.zip").read_bytes() == release
    assert [path.read_bytes() for path in quarantined_payloads(root, dataset)] == [stale]
    assert manifest["resumed_from_bytes"] == 0
    evidence = manifest["transfer_evidence"]
    assert evidence["mode"] == "full_response"
    assert evidence["range_verified"] is False


def test_same_size_pending_with_matching_publisher_pin_may_promote_without_get(
        tmp_path, http_file, release):
    base, seen = http_file
    root = tmp_path / "store"
    dataset = make_dataset(f"{base}/file", release)
    seed_pending(root, dataset, preflight_for(dataset), release)

    manifest = acquire(dataset, root, 1_000_000, 10_000, 0, dry_run=False)

    assert seen == []
    assert manifest["sha256"] == hashlib.sha256(release).hexdigest()
    assert manifest["resumed_from_bytes"] == len(release)
    evidence = manifest["transfer_evidence"]
    assert evidence["mode"] == "pinned_complete_pending"
    assert evidence["verification_basis"] == "publisher_checksum_pending_validation"
    assert evidence["publisher_checksum_verified"] is True
    assert evidence["consistency_certified"] is True


def test_same_size_stale_pending_with_wrong_pin_is_quarantined_and_refetched(
        tmp_path, http_file, release):
    base, seen = http_file
    root = tmp_path / "store"
    dataset = make_dataset(f"{base}/file", release)
    stale = b"x" * len(release)
    seed_pending(root, dataset, preflight_for(dataset), stale)

    manifest = acquire(dataset, root, 1_000_000, 10_000, 0, dry_run=False)

    assert manifest["sha256"] == hashlib.sha256(release).hexdigest()
    assert seen == [{"path": "/file", "range": None, "if_range": None}]
    assert [path.read_bytes() for path in quarantined_payloads(root, dataset)] == [stale]


def test_orphan_pending_partial_is_not_appended_without_transfer_evidence(
        tmp_path, http_file, release):
    base, seen = http_file
    root = tmp_path / "store"
    dataset = make_dataset(f"{base}/file", release, publisher_md5=None)
    pending = pending_dir(root, dataset)
    pending.mkdir(parents=True)
    (pending / "release.zip").write_bytes(release[:17])

    manifest = acquire(dataset, root, 1_000_000, 10_000, 0, dry_run=False)

    assert manifest["resumed_from_bytes"] == 0
    assert seen == [{"path": "/file", "range": None, "if_range": None}]
    assert [path.read_bytes() for path in quarantined_payloads(root, dataset)] == [release[:17]]
    assert (root / "raw" / dataset.id / manifest["snapshot_id"] / "release.zip").read_bytes() == release


@pytest.mark.parametrize("name,basis", [
    ("weak", "unverified_weak_response_validator"),
    ("missing", "unverified_missing_response_validator"),
])
def test_weak_or_missing_preflight_validator_restarts_safely(
        tmp_path, http_file, release, name, basis):
    base, seen = http_file
    root = tmp_path / "store"
    dataset = make_dataset(f"{base}/{name}", release, publisher_md5=None)
    seed_pending(root, dataset, preflight_for(dataset), release[:17])

    manifest = acquire(dataset, root, 1_000_000, 10_000, 0, dry_run=False)

    assert seen == [{"path": f"/{name}", "range": None, "if_range": None}]
    assert manifest["resumed_from_bytes"] == 0
    evidence = manifest["transfer_evidence"]
    assert evidence["verification_basis"] == basis
    assert evidence["consistency_certified"] is False
    assert [path.read_bytes() for path in quarantined_payloads(root, dataset)] == [release[:17]]
    assert (root / "raw" / dataset.id / manifest["snapshot_id"] / "release.zip").read_bytes() == release


def test_tampered_partial_against_recorded_attempt_is_quarantined_and_restarted(
        tmp_path, http_file, release):
    base, seen = http_file
    root = tmp_path / "store"
    dataset = make_dataset(f"{base}/file", release, publisher_md5=None)
    expected = preflight_for(dataset)
    pending = pending_dir(root, dataset)
    pending.mkdir(parents=True)
    write_json(pending / "transfer.json", {
        **expected,
        "attempt": {"partial_bytes": 17, "partial_sha256": "0" * 64},
    })
    tampered = release[:16] + b"x"
    (pending / "release.zip").write_bytes(tampered)

    manifest = acquire(dataset, root, 1_000_000, 10_000, 0, dry_run=False)

    assert seen == [{"path": "/file", "range": None, "if_range": None}]
    assert manifest["resumed_from_bytes"] == 0
    assert [path.read_bytes() for path in quarantined_payloads(root, dataset)] == [tampered]
    assert (root / "raw" / dataset.id / manifest["snapshot_id"] / "release.zip").read_bytes() == release


def test_verified_resume_with_pinned_legacy_partial(
        tmp_path, http_file, release):
    base, seen = http_file
    root = tmp_path / "store"
    dataset = make_dataset(f"{base}/file", release)
    seed_pending(root, dataset, preflight_for(dataset), release[:17])

    manifest = acquire(dataset, root, 1_000_000, 10_000, 0, dry_run=False)

    assert seen == [{"path": "/file", "range": "bytes=17-", "if_range": '"v1"'}]
    assert manifest["resumed_from_bytes"] == 17
    evidence = manifest["transfer_evidence"]
    assert evidence["mode"] == "resumed_range"
    assert evidence["range_verified"] is True
    assert evidence["verification_basis"] == "strong_validator_and_publisher_checksum"
    assert evidence["consistency_certified"] is True
    assert evidence["request_range"] == "bytes=17-"
    assert evidence["request_if_range"] == '"v1"'
    assert (root / "raw" / dataset.id / manifest["snapshot_id"] / "release.zip").read_bytes() == release


def test_unpinned_legacy_partial_without_get_proof_restarts(
        tmp_path, http_file, release):
    base, seen = http_file
    root = tmp_path / "store"
    dataset = make_dataset(f"{base}/file", release, publisher_md5=None)
    seed_pending(root, dataset, preflight_for(dataset), release[:17])

    manifest = acquire(dataset, root, 1_000_000, 10_000, 0, dry_run=False)

    assert seen == [{"path": "/file", "range": None, "if_range": None}]
    assert manifest["resumed_from_bytes"] == 0
    assert [path.read_bytes() for path in quarantined_payloads(root, dataset)] == [release[:17]]
    assert (root / "raw" / dataset.id / manifest["snapshot_id"] / "release.zip").read_bytes() == release


def test_interrupted_unpinned_get_with_missing_response_etag_does_not_authorize_resume(
        tmp_path, http_file, release):
    base, seen = http_file
    root = tmp_path / "store"
    dataset = make_dataset(f"{base}/interrupt-missing", release, publisher_md5=None)

    with pytest.raises(Exception):
        acquire(dataset, root, 1_000_000, 10_000, 0, dry_run=False)

    pending = pending_dir(root, dataset)
    state = json.loads((pending / "transfer.json").read_text())
    assert set(state["attempt"]) == {
        "version", "started_at", "outcome", "plan", "plan_reason",
        "preflight_validator_strength", "checksum_pinned", "partial_bytes",
        "partial_sha256", "representation_proof",
    }
    assert state["source_url"] == dataset.distribution.url
    assert state["attempt"]["partial_bytes"] == 17
    assert state["attempt"]["partial_sha256"] is not None
    assert state["attempt"]["representation_proof"] is None
    assert (pending / "release.zip").read_bytes() == b"X" * 17

    manifest = acquire(dataset, root, 1_000_000, 10_000, 0, dry_run=False)

    assert [item["range"] for item in seen] == [None, None]
    assert manifest["resumed_from_bytes"] == 0
    assert [path.read_bytes() for path in quarantined_payloads(root, dataset)] == [b"X" * 17]
    assert (root / "raw" / dataset.id / manifest["snapshot_id"] / "release.zip").read_bytes() == release
    assert manifest["transfer_evidence"]["range_verified"] is False


def test_interrupted_get_with_matching_strong_validator_can_resume(
        tmp_path, http_file, release):
    base, seen = http_file
    root = tmp_path / "store"
    dataset = make_dataset(f"{base}/interrupt-matching", release, publisher_md5=None)

    with pytest.raises(Exception):
        acquire(dataset, root, 1_000_000, 10_000, 0, dry_run=False)

    pending = pending_dir(root, dataset)
    state = json.loads((pending / "transfer.json").read_text())
    assert set(state["attempt"]) == {
        "version", "started_at", "outcome", "plan", "plan_reason",
        "preflight_validator_strength", "checksum_pinned", "partial_bytes",
        "partial_sha256", "representation_proof",
    }
    assert state["source_url"] == dataset.distribution.url
    assert state["attempt"]["representation_proof"]["kind"] == "strong_etag"
    assert state["attempt"]["representation_proof"]["validator"] == '"v1"'
    assert (pending / "release.zip").read_bytes() == release[:17]

    manifest = acquire(dataset, root, 1_000_000, 10_000, 0, dry_run=False)

    assert [item["range"] for item in seen] == [None, "bytes=17-"]
    assert seen[1]["if_range"] == '"v1"'
    assert not list((root / "quarantine" / dataset.id).rglob("release.zip"))
    assert manifest["resumed_from_bytes"] == 17
    evidence = manifest["transfer_evidence"]
    assert evidence["mode"] == "resumed_range"
    assert evidence["verification_basis"] == "strong_validator"
    assert evidence["consistency_certified"] is True
    assert (root / "raw" / dataset.id / manifest["snapshot_id"] / "release.zip").read_bytes() == release


@pytest.mark.parametrize("name", ["response-missing", "response-weak"])
def test_resumed_range_without_matching_strong_validator_or_pin_is_rejected(
        tmp_path, http_file, release, name):
    base, seen = http_file
    root = tmp_path / "store"
    dataset = make_dataset(f"{base}/{name}", release, publisher_md5=None)
    dataset.distribution.etag_policy = "allow_change"
    expected = preflight_for(dataset)
    pending = seed_pending(root, dataset, expected, release[:17], strong_proof(expected))

    with pytest.raises(ValueError, match="lacks a matching strong validator or pinned publisher checksum"):
        acquire(dataset, root, 1_000_000, 10_000, 0, dry_run=False)

    assert seen == [{"path": f"/{name}", "range": "bytes=17-", "if_range": '"v1"'}]
    assert not list(snapshots(root, dataset.id))
    assert (pending / "release.zip").read_bytes() == release[:17]


def test_resumed_range_with_missing_response_validator_allowed_by_publisher_pin(
        tmp_path, http_file, release):
    base, seen = http_file
    root = tmp_path / "store"
    dataset = make_dataset(f"{base}/response-missing", release)
    seed_pending(root, dataset, preflight_for(dataset), release[:17])

    manifest = acquire(dataset, root, 1_000_000, 10_000, 0, dry_run=False)

    assert seen == [{"path": "/response-missing", "range": "bytes=17-", "if_range": '"v1"'}]
    evidence = manifest["transfer_evidence"]
    assert evidence["verification_basis"] == "publisher_checksum"
    assert evidence["publisher_checksum_verified"] is True
    assert evidence["consistency_certified"] is True
    assert evidence["requires_checksum_validation"] is False
    assert (root / "raw" / dataset.id / manifest["snapshot_id"] / "release.zip").read_bytes() == release


def test_bad_range_is_rejected_without_promotion(tmp_path, http_file, release):
    base, seen = http_file
    root = tmp_path / "store"
    dataset = make_dataset(f"{base}/wrong-range", release, publisher_md5=None)
    expected = preflight_for(dataset)
    pending = seed_pending(root, dataset, expected, release[:17], strong_proof(expected))

    with pytest.raises(ValueError, match="unexpected range response"):
        acquire(dataset, root, 1_000_000, 10_000, 0, dry_run=False)

    assert not list(snapshots(root, dataset.id))
    assert seen == [{"path": "/wrong-range", "range": "bytes=17-", "if_range": '"v1"'}]
    assert (pending / "release.zip").read_bytes() == release[:17]


def test_missing_get_etag_permitted_as_fresh_unverified_response(
        tmp_path, http_file, release):
    base, seen = http_file
    root = tmp_path / "store"
    dataset = make_dataset(f"{base}/missing-get", release, publisher_md5=None)

    manifest = acquire(dataset, root, 1_000_000, 10_000, 0, dry_run=False)

    assert seen == [{"path": "/missing-get", "range": None, "if_range": None}]
    assert manifest["resumed_from_bytes"] == 0
    evidence = manifest["transfer_evidence"]
    assert evidence["verification_basis"] == "unverified_missing_response_validator"
    assert evidence["consistency_certified"] is False


def test_permissive_etag_change_is_fresh_unverified(tmp_path, http_file, release):
    base, seen = http_file
    root = tmp_path / "store"
    dataset = make_dataset(f"{base}/etag-change", release, publisher_md5=None)
    with pytest.raises(ValueError, match="ETag changed"):
        acquire(dataset, root, 1_000_000, 10_000, 0, dry_run=False)
    assert not list(snapshots(root, dataset.id))

    dataset.distribution.etag_policy = "allow_change"
    manifest = acquire(dataset, root, 1_000_000, 10_000, 0, dry_run=False)
    assert manifest["sha256"] == hashlib.sha256(release).hexdigest()
    assert seen == [
        {"path": "/etag-change", "range": None, "if_range": None},
        {"path": "/etag-change", "range": None, "if_range": None},
    ]
    evidence = manifest["transfer_evidence"]
    assert evidence["verification_basis"] == "unverified_changed_response_validator"
    assert evidence["consistency_certified"] is False


def test_historical_ws1_snapshot_remains_reusable_without_new_evidence(
        tmp_path, http_file, release):
    base, seen = http_file
    root = tmp_path / "store"
    dataset = make_dataset(f"{base}/file", release)
    directory = root / "raw" / dataset.id / "legacy"
    directory.mkdir(parents=True)
    (directory / "release.zip").write_bytes(release)
    legacy_manifest = {
        "dataset_id": dataset.id,
        "snapshot_id": "legacy",
        "source_url": dataset.distribution.url,
        "version": "1",
        "filename": "release.zip",
        "sha256": digest(directory / "release.zip"),
        "publisher_md5": dataset.distribution.publisher_md5,
        "retrieved_at": "2025-01-01T00:00:00+00:00",
    }
    write_json(directory / "manifest.json", legacy_manifest)

    reused = acquire(dataset, root, 1_000_000, 10_000, 0, dry_run=False)

    assert reused == legacy_manifest
    assert "transfer_evidence" not in reused
    assert seen == []
    assert (directory / "release.zip").read_bytes() == release


def test_archived_logical_reuse_still_reads_legacy_manifest(
        tmp_path, http_file, release):
    base, seen = http_file
    root = tmp_path / "store"
    dataset = make_dataset(f"{base}/file", release, publisher_md5=None)
    archived = make_rebundled_release()
    assert archived != release
    directory = root / "raw" / dataset.id / "legacy"
    directory.mkdir(parents=True)
    (directory / "release.zip").write_bytes(archived)
    legacy_manifest = {
        "dataset_id": dataset.id,
        "snapshot_id": "legacy",
        "source_url": dataset.distribution.url,
        "version": "1",
        "filename": "release.zip",
        "sha256": digest(directory / "release.zip"),
        "publisher_md5": None,
        "retrieved_at": "2025-01-01T00:00:00+00:00",
    }
    write_json(directory / "manifest.json", legacy_manifest)

    reused = acquire(dataset, root, 1_000_000, 10_000, 0, dry_run=False)

    assert reused == legacy_manifest
    assert len(list(snapshots(root, dataset.id))) == 1
    assert seen == [{"path": "/file", "range": None, "if_range": None}]
    statuses = [json.loads(path.read_text())["status"]
                for path in (root / "logs" / dataset.id).glob("*.json")]
    assert "equivalent_duplicate_reused" in statuses
    assert (directory / "release.zip").read_bytes() == archived
