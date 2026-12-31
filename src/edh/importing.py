import hashlib
import json
import shutil
import uuid
from pathlib import Path

from filelock import FileLock

from .acquire import LOGICAL_CONTENT_DIGEST_VERSION, log, logical_content_digest, validate_payload
from .catalog import Dataset, public_url
from .storage import check_space, digest, now, read_json, snapshots, write_json


def _request_key(distribution, original_source_url: str | None) -> str:
    key = original_source_url or distribution.url
    if distribution.filtered_export:
        key += "\n" + json.dumps(distribution.filtered_export.parameters, sort_keys=True)
    return key


def _safe_payload(destination: Path, manifest: dict, dataset: Dataset,
                  expected_snapshot_id: str | None = None) -> Path:
    if manifest.get("dataset_id") != dataset.id:
        raise ValueError("existing snapshot manifest dataset_id does not match dataset")
    if (expected_snapshot_id is not None
            and manifest.get("snapshot_id") != expected_snapshot_id):
        raise ValueError("existing snapshot manifest snapshot_id does not match its directory")
    filename = manifest.get("filename")
    if (not isinstance(filename, str) or not filename or filename in {".", ".."}
            or Path(filename).name != filename or "/" in filename or "\\" in filename
            or "\x00" in filename):
        raise ValueError("existing snapshot manifest has an unsafe filename")
    destination_resolved = destination.resolve()
    payload = (destination / filename).resolve()
    if payload.parent != destination_resolved:
        raise ValueError("existing snapshot payload resolves outside its snapshot directory")
    if not payload.is_file():
        raise ValueError("existing snapshot payload is missing")
    return payload


def _check_provenance(existing: dict, provenance_note: str, original_url: str,
                      original_retrieved_at: str | None) -> None:
    if existing.get("recovered_from") not in (None, provenance_note):
        raise ValueError("existing snapshot has conflicting recovery provenance")
    if existing.get("request_method") == "local_recovery":
        existing_url = existing.get("original_source_url") or existing.get("source_url")
        if existing_url != original_url:
            raise ValueError("existing snapshot has conflicting original source URL")
        if (original_retrieved_at is not None
                and existing.get("upstream_downloaded_at") not in (None, original_retrieved_at)):
            raise ValueError("existing snapshot has conflicting upstream retrieval timestamp")


def import_snapshot(dataset: Dataset, root: Path, source_path: Path, *, provenance_note: str,
                    expected_sha256: str | None = None, original_retrieved_at: str | None = None,
                    original_source_url: str | None = None,
                    cap: int = 10 * 1024**3) -> dict:
    """Import preserved local bytes into immutable EDH snapshot storage.

    Source bytes are first copied to staging, then all validation and hashing operate on
    the staged bytes that will become the snapshot. Existing snapshots are verified and
    reused, never overwritten.
    """
    distribution = dataset.distribution
    if distribution is None:
        raise ValueError("dataset has no catalogued distribution")
    if not provenance_note or not provenance_note.strip():
        raise ValueError("a non-empty provenance note is required")
    original_url = original_source_url or distribution.url
    if original_source_url:
        public_url(original_source_url)
    source = Path(source_path)
    if not source.is_file():
        raise ValueError(f"source file not found: {source}")
    if source.stat().st_size == 0:
        raise ValueError("source file is empty")
    if expected_sha256 is not None:
        expected_sha256 = expected_sha256.strip().lower()
        if len(expected_sha256) != 64 or any(c not in "0123456789abcdef" for c in expected_sha256):
            raise ValueError("expected SHA-256 must be 64 hexadecimal characters")

    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    request_key = _request_key(distribution, original_source_url)
    request_fingerprint = hashlib.sha256(request_key.encode()).hexdigest()
    with FileLock(root / ".storage.lock", timeout=60):
        staging = root / "staging" / dataset.id / f"import-{uuid.uuid4().hex}"
        staged_payload = staging / distribution.filename
        try:
            staging.mkdir(parents=True)
            with source.open("rb") as reader, staged_payload.open("xb") as writer:
                shutil.copyfileobj(reader, writer, length=1024 * 1024)
            size = staged_payload.stat().st_size
            if size == 0:
                raise ValueError("source file is empty")
            validate_payload(staged_payload, distribution)
            if distribution.format in {"json", "geojson"}:
                try:
                    with staged_payload.open(encoding="utf-8-sig") as file:
                        document = json.load(file)
                except (UnicodeDecodeError, json.JSONDecodeError) as error:
                    raise ValueError(f"source is not valid UTF-8 JSON: {error}") from error
                if isinstance(document, dict) and "records" in document and not isinstance(
                        document["records"], list):
                    raise ValueError("JSON payload has a non-list records field")
            sha256 = digest(staged_payload)
            if expected_sha256 is not None and sha256 != expected_sha256:
                raise ValueError(
                    f"source SHA-256 {sha256} does not match expected {expected_sha256}")
            snapshot_id = hashlib.sha256(
                f"{request_key}\n{distribution.version}\n{sha256}".encode()).hexdigest()
            destination = root / "raw" / dataset.id / snapshot_id
            if destination.exists():
                manifest_path = destination / "manifest.json"
                if not manifest_path.is_file():
                    raise ValueError("existing snapshot directory has no manifest")
                existing = read_json(manifest_path)
                payload = _safe_payload(destination, existing, dataset, snapshot_id)
                if digest(payload) != existing["sha256"]:
                    raise ValueError("historical snapshot failed integrity check")
                if existing["sha256"] != sha256:
                    raise ValueError("existing snapshot checksum differs from imported bytes")
                _check_provenance(existing, provenance_note, original_url, original_retrieved_at)
                log(root, dataset.id, {"status": "reused", "snapshot_id": snapshot_id,
                                       "sha256": sha256, "request_method": "local_recovery"})
                return existing

            for directory, existing in snapshots(root, dataset.id):
                if existing.get("sha256") != sha256:
                    continue
                payload = _safe_payload(directory, existing, dataset)
                if digest(payload) != existing["sha256"]:
                    raise ValueError("historical snapshot failed integrity check")
                _check_provenance(existing, provenance_note, original_url, original_retrieved_at)
                log(root, dataset.id, {"status": "equivalent_duplicate_reused",
                                       "snapshot_id": existing["snapshot_id"], "sha256": sha256,
                                       "request_method": "local_recovery"})
                return existing

            check_space(root, size, cap)
            manifest = {
                "dataset_id": dataset.id,
                "snapshot_id": snapshot_id,
                "source_url": original_url,
                "original_source_url": original_url,
                "filename": distribution.filename,
                "format": distribution.format,
                "size_bytes": size,
                "sha256": sha256,
                "logical_content_sha256": logical_content_digest(staged_payload,
                                                                 distribution.format),
                "logical_content_digest_version": LOGICAL_CONTENT_DIGEST_VERSION,
                "request_fingerprint": request_fingerprint,
                "retrieved_at": now(),
                "version": distribution.version,
                "license": dataset.license,
                "attribution": dataset.attribution,
                "subset": distribution.subset,
                "crs": distribution.crs,
                "publisher_md5": distribution.publisher_md5,
                "request_method": "local_recovery",
                "recovered_from": provenance_note,
                "original_retrieved_at": original_retrieved_at,
                "import_verified": True,
            }
            if original_retrieved_at is not None:
                manifest["upstream_downloaded_at"] = original_retrieved_at
            write_json(staging / "manifest.json", manifest)
            destination.parent.mkdir(parents=True, exist_ok=True)
            staging.rename(destination)
            log(root, dataset.id, {"status": "imported", "snapshot_id": snapshot_id,
                                   "sha256": sha256, "request_method": "local_recovery"})
            return manifest
        finally:
            if staging.exists():
                shutil.rmtree(staging, ignore_errors=True)
