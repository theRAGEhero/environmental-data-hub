import hashlib
import json
import re
import time
import uuid
import zipfile
from pathlib import Path

import requests
from filelock import FileLock
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .catalog import Dataset, Distribution
from .storage import check_space, digest, now, read_json, snapshots, write_json


TIMEOUT = (15, 60)
HTTP_METADATA = ("Content-Type", "Content-Length", "Content-Disposition", "ETag", "Last-Modified",
                 "Content-MD5", "Content-Range")
MAGIC = {"zip": b"PK\x03\x04", "xlsx": b"PK\x03\x04", "ods": b"PK\x03\x04", "parquet": b"PAR1",
         "xls": b"\xd0\xcf\x11\xe0", "sqlite": b"SQLite format 3\0", "gpkg": b"SQLite format 3\0"}
LOGICAL_CONTENT_DIGEST_VERSION = 2
CSV_DETECTION_BYTES = 64 * 1024


def session(delay: float) -> requests.Session:
    client = requests.Session()
    retry = Retry(total=3, status_forcelist=(429, 500, 502, 503, 504), backoff_factor=1, retry_after_max=120)
    client.mount("https://", HTTPAdapter(max_retries=retry))
    client.mount("http://", HTTPAdapter(max_retries=retry))
    client.headers.update({"User-Agent": "EnvironmentalDataHub/0.1", "Accept-Encoding": "identity"})
    client.hooks["response"].append(lambda response, *args, **kwargs: time.sleep(delay))
    return client


def preflight(client: requests.Session, distribution: Distribution) -> dict:
    if export := distribution.filtered_export:
        with client.post(export.summary_url, json=export.parameters, timeout=TIMEOUT) as response:
            response.raise_for_status()
            validate_headers(response)
            summary = response.json()
            expected_files = summary.get("numberFiles")
            if not isinstance(expected_files, int) or not 1 <= expected_files <= 10_000:
                raise ValueError(f"invalid or empty export summary: {summary!r}")
            return {"source_url": distribution.url, "request_method": "POST",
                    "request_parameters": export.parameters, "summary_url": export.summary_url,
                    "summary_number_files": expected_files, "max_bytes": export.max_bytes,
                    "summary_response": summary}
    if distribution.preflight_mode == "range_get":
        with client.get(distribution.url, headers={"Range": "bytes=0-0"}, stream=True,
                        allow_redirects=True, timeout=TIMEOUT) as response:
            if response.status_code != 206:
                response.raise_for_status()
                raise ValueError("range preflight requires a 206 partial response")
            validate_headers(response)
            http = {name: response.headers[name] for name in HTTP_METADATA if name in response.headers}
            content_range = response.headers.get("Content-Range", "")
            match = re.fullmatch(r"bytes 0-0/(\d+)", content_range)
            if not match:
                raise ValueError(f"unexpected range preflight Content-Range: {content_range!r}")
            size = int(match.group(1))
            if size < 0:
                raise ValueError("invalid negative source size")
            if distribution.size_bytes is not None and size != distribution.size_bytes:
                raise ValueError("remote size differs from catalogue; verify the release before acquisition")
            return {"source_url": distribution.url, "resolved_url": response.url,
                    "size_bytes": size, "http": http}
    with client.head(distribution.url, allow_redirects=True, timeout=TIMEOUT) as response:
        response.raise_for_status()
        if response.status_code != 200:
            raise ValueError(f"unexpected preflight status: {response.status_code}")
        http = {name: response.headers[name] for name in HTTP_METADATA if name in response.headers}
        validate_headers(response)
        size = int(http.get("Content-Length", 0)) or distribution.size_bytes
        if size is not None and size < 0:
            raise ValueError("invalid negative source size")
        if distribution.size_bytes is not None and size != distribution.size_bytes:
            raise ValueError("remote size differs from catalogue; verify the release before acquisition")
        return {"source_url": distribution.url, "resolved_url": response.url, "size_bytes": size, "http": http}


def validate_headers(response: requests.Response) -> None:
    if response.headers.get("Content-Encoding", "identity").lower() != "identity":
        raise ValueError("server returned a transformed HTTP representation")
    if "text/html" in response.headers.get("Content-Type", "").lower():
        raise ValueError("server returned HTML instead of dataset")


def transfer(client: requests.Session, pending: Path, expected: dict, checksum_pinned: bool,
             allow_etag_change: bool = False) -> dict:
    size = expected["size_bytes"]
    if size is None:
        # A WFS/API may omit Content-Length. Stream once under the hard transfer cap.
        offset = 0
        headers = {}
    else:
        offset = pending.stat().st_size if pending.exists() else 0
        validator = expected["http"].get("ETag", "")
        headers = {}
        if 0 < offset < size and validator.startswith('"'):
            headers = {"Range": f"bytes={offset}-", "If-Range": validator}
        elif offset == size and (checksum_pinned or validator.startswith('"')):
            return {"resumed_from_bytes": offset, "http_get": None}

    with client.get(expected["source_url"], headers=headers, stream=True, timeout=TIMEOUT) as response:
        response.raise_for_status()
        validate_headers(response)
        response_validator = response.headers.get("ETag")
        if size is None and response.status_code != 200:
            raise ValueError(f"unexpected unbounded download status: {response.status_code}")
        validator = expected["http"].get("ETag", "")
        if (validator.startswith('"') and response_validator not in {None, validator}
                and not allow_etag_change):
            raise ValueError("ETag changed between preflight and download")
        if response.status_code == 206 and not response_validator and not checksum_pinned:
            raise ValueError("range response lacks a validator or pinned publisher checksum")
        if response.status_code == 206:
            content_range = response.headers.get("Content-Range", "")
            if not headers or content_range != f"bytes {offset}-{size - 1}/{size}":
                raise ValueError(f"incomplete or unexpected range response: {content_range!r}")
        elif response.status_code == 200:
            offset = 0
        else:
            raise ValueError(f"unexpected download status: {response.status_code}")
        written = offset
        with pending.open("ab" if offset else "wb") as file:
            for block in response.iter_content(chunk_size=1024 * 1024):
                written += len(block)
                if written > (size if size is not None else expected["max_bytes"]):
                    raise ValueError("response exceeded transfer bound")
                file.write(block)
        if size is not None and written != size:
            raise ValueError(f"incomplete download: {written:,} of {size:,} bytes")
        return {"resumed_from_bytes": offset, "http_get": {
            "status": response.status_code, **{name: response.headers[name] for name in HTTP_METADATA
                                               if name in response.headers}
        }}


def transfer_export(client: requests.Session, pending: Path, expected: dict) -> dict:
    # Filtered exports are recomputed by the service; range resume does not apply.
    with client.post(expected["source_url"], json=expected["request_parameters"],
                     stream=True, timeout=TIMEOUT) as response:
        response.raise_for_status()
        validate_headers(response)
        if response.status_code != 200:
            raise ValueError(f"filtered export must be complete (expected 200, got {response.status_code})")
        http = {name: response.headers[name] for name in HTTP_METADATA if name in response.headers}
        limit = expected["max_bytes"]
        length = int(http.get("Content-Length", 0))
        if length > limit:
            raise ValueError(f"export size {length:,} bytes exceeds limit {limit:,}")
        written = 0
        with pending.open("wb") as file:
            for block in response.iter_content(chunk_size=1024 * 1024):
                written += len(block)
                if written > limit:
                    raise ValueError(f"export exceeded limit of {limit:,} bytes")
                file.write(block)
        if length and written != length:
            raise ValueError(f"incomplete export: received {written:,} of {length:,} bytes")
        return {"resolved_url": response.url, "resumed_from_bytes": 0, "http_get": None,
                "http_post": {"status": response.status_code, **http}}


def is_json_response(path: Path, distribution: Distribution) -> bool:
    """Detect a short, complete JSON body in place of the requested CSV."""
    with path.open("rb") as file:
        sample = file.read(CSV_DETECTION_BYTES + 1)
    if len(sample) > CSV_DETECTION_BYTES:
        return False
    try:
        text = sample.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = sample.decode("latin-1")
    candidates = [text]
    options = distribution.csv_profile
    if options and options.skip_rows:
        lines = text.splitlines(keepends=True)
        if len(lines) > options.skip_rows:
            candidates.append("".join(lines[options.skip_rows:]))
    for candidate in candidates:
        stripped = candidate.lstrip()
        if not stripped.startswith(("{", "[")):
            continue
        try:
            json.loads(stripped)
        except (ValueError, RecursionError):
            continue
        return True
    return False


def validate_payload(path: Path, distribution: Distribution) -> None:
    with path.open("rb") as file:
        prefix = file.read(4096)
    if not prefix or re.search(rb"^\s*(?:\xef\xbb\xbf)?\s*<(?:!doctype\s+html|html\b)", prefix, re.I):
        raise ValueError("empty payload or HTML masquerading as data")
    if distribution.format == "csv" and is_json_response(path, distribution):
        raise ValueError("payload is a JSON document, not CSV")
    if distribution.format in MAGIC and not prefix.startswith(MAGIC[distribution.format]):
        raise ValueError(f"payload does not match expected {distribution.format} signature")
    if distribution.format in {"json", "geojson"} and prefix.lstrip()[:1] not in {b"{", b"["}:
        raise ValueError("payload does not start with a JSON object or array")
    if distribution.format in {"zip", "xlsx", "ods"}:
        with zipfile.ZipFile(path) as archive:
            if not any(member.file_size for member in archive.infolist() if not member.is_dir()):
                raise ValueError("archive has no non-empty files")
    if distribution.format == "xls":
        # Legacy binary spreadsheet; acquisition is allowed but profiling is unsupported.
        if not prefix.startswith(MAGIC["xls"]):
            raise ValueError("payload does not match expected xls signature")
    if distribution.publisher_md5 and digest(path, "md5") != distribution.publisher_md5:
        raise ValueError("publisher MD5 mismatch")


def acquire(dataset: Dataset, root: Path, cap: int, limit: int, delay: float, dry_run: bool) -> dict:
    distribution = dataset.distribution
    if not dataset.eligible or distribution is None:
        raise ValueError("acquisition requires a verified access route, known reuse terms and public distribution")
    try:
        with session(delay) as client:
            expected = preflight(client, distribution)
            bound = expected.get("size_bytes", expected.get("max_bytes"))
            if bound is None:
                bound = limit
                expected["max_bytes"] = limit
            if bound > limit:
                raise ValueError(f"transfer bound {bound:,} bytes exceeds limit {limit:,}")
            if dry_run:
                return {"dataset_id": dataset.id, "dry_run": True, **expected}
            root.mkdir(parents=True, exist_ok=True)
            with FileLock(root / ".storage.lock", timeout=60):
                return save(dataset, distribution, root, cap, client, expected)
    except Exception as error:
        if not dry_run:
            log(root, dataset.id, {"status": "failed", "operation": "download", "error": str(error)})
        raise


def log(root: Path, dataset_id: str, data: dict) -> None:
    write_json(root / "logs" / dataset_id / f"{uuid.uuid4()}.json",
               {"dataset_id": dataset_id, "timestamp": now(), **data})


def save(dataset: Dataset, distribution: Distribution, root: Path, cap: int,
         client: requests.Session, expected: dict) -> dict:
    for directory, manifest in snapshots(root, dataset.id):
        same_release = manifest["source_url"] == distribution.url and manifest["version"] == distribution.version
        if (same_release and distribution.publisher_md5
                and manifest["publisher_md5"] == distribution.publisher_md5
                and digest(directory / manifest["filename"]) == manifest["sha256"]):
            log(root, dataset.id, {"status": "reused", "sha256": manifest["sha256"]})
            return manifest

    request_key = distribution.url
    if distribution.filtered_export:
        request_key += "\n" + json.dumps(distribution.filtered_export.parameters, sort_keys=True)
    token = hashlib.sha256(request_key.encode()).hexdigest()
    pending = root / "staging" / dataset.id / token
    pending.mkdir(parents=True, exist_ok=True)
    state = pending / "transfer.json"
    payload = pending / distribution.filename
    if state.exists() and read_json(state) != expected:
        quarantine(root, dataset.id, pending)
        pending.mkdir(parents=True)
    existing = payload.stat().st_size if payload.exists() else 0
    bound = expected.get("size_bytes") or expected.get("max_bytes")
    check_space(root, max(bound - existing, 0), cap)
    write_json(state, expected)
    if distribution.filtered_export:
        transfer_metadata = transfer_export(client, payload, expected)
    else:
        transfer_metadata = transfer(client, payload, expected,
                                     distribution.publisher_md5 is not None,
                                     distribution.etag_policy == "allow_change")
    try:
        validate_payload(payload, distribution)
        logical_digest = logical_content_digest(payload, distribution.format)
        if distribution.filtered_export:
            with zipfile.ZipFile(payload) as archive:
                actual = sum(Path(member.filename).suffix.lower() == ".parquet" and member.file_size > 0
                             for member in archive.infolist() if not member.is_dir())
            if not actual:
                raise ValueError("filtered export contains no Parquet files")
            transfer_metadata["parquet_files_received"] = actual
            transfer_metadata["filtered_total_verification"] = "unavailable"
    except (ValueError, zipfile.BadZipFile):
        quarantine(root, dataset.id, pending)
        raise
    sha256 = digest(payload)
    request_fingerprint = hashlib.sha256(request_key.encode()).hexdigest()
    equivalent = []
    for directory, existing in snapshots(root, dataset.id):
        old_request_key = existing["source_url"]
        if existing.get("request_method") == "POST":
            old_request_key += "\n" + json.dumps(existing["request_parameters"], sort_keys=True)
        old_fingerprint = existing.get("request_fingerprint") or hashlib.sha256(
            old_request_key.encode()).hexdigest()
        if old_fingerprint != request_fingerprint or existing.get("version") != distribution.version:
            continue
        old_path = directory / existing["filename"]
        if digest(old_path) != existing["sha256"]:
            raise ValueError("historical snapshot failed integrity check")
        if existing.get("logical_content_digest_version") == LOGICAL_CONTENT_DIGEST_VERSION:
            old_logical = existing.get("logical_content_sha256")
        else:
            old_logical = logical_content_digest(old_path, distribution.format)
        if old_logical == logical_digest:
            equivalent.append(existing)
    if equivalent:
        existing = min(equivalent, key=lambda item: (item.get("retrieved_at", ""),
                                                     item["snapshot_id"]))
        cleanup_staging(payload, pending)
        log(root, dataset.id, {"status": "equivalent_duplicate_reused", "sha256": sha256,
                               "snapshot_id": existing["snapshot_id"]})
        return existing
    key = hashlib.sha256(
        f"{request_key}\n{distribution.version}\n{logical_digest}".encode()).hexdigest()
    destination = root / "raw" / dataset.id / key
    if destination.exists():
        previous = read_json(destination / "manifest.json")
        if digest(destination / previous["filename"]) != previous["sha256"]:
            raise ValueError("historical snapshot failed integrity check")
        payload.unlink()
        (pending / "manifest.json").unlink(missing_ok=True)
        state.unlink()
        pending.rmdir()
        log(root, dataset.id, {"status": "reused", "sha256": sha256})
        return previous
    manifest = {
        "dataset_id": dataset.id, "snapshot_id": key, **expected, **transfer_metadata,
        "filename": distribution.filename, "version": distribution.version, "size_bytes": payload.stat().st_size,
        "retrieved_at": now(), "sha256": sha256, "logical_content_sha256": logical_digest,
        "logical_content_digest_version": LOGICAL_CONTENT_DIGEST_VERSION,
        "request_fingerprint": request_fingerprint, "publisher_md5": distribution.publisher_md5,
        "crs": distribution.crs,
        "subset": distribution.subset, "license": dataset.license, "attribution": dataset.attribution,
    }
    write_json(pending / "manifest.json", manifest)
    destination.parent.mkdir(parents=True, exist_ok=True)
    pending.rename(destination)
    (destination / "transfer.json").unlink(missing_ok=True)
    log(root, dataset.id, {"status": "downloaded", "sha256": sha256, **transfer_metadata})
    return manifest


def cleanup_staging(payload: Path, pending: Path) -> None:
    payload.unlink()
    (pending / "manifest.json").unlink(missing_ok=True)
    (pending / "transfer.json").unlink(missing_ok=True)
    pending.rmdir()


def logical_content_digest(path: Path, fmt: str) -> str:
    """Hash content independent of volatile container/transport metadata."""
    if fmt in {"zip", "xlsx"}:
        outer = hashlib.sha256(b"edh-archive-members-v1\0")
        with zipfile.ZipFile(path) as archive:
            entries = []
            for member in archive.infolist():
                if member.is_dir():
                    continue
                with archive.open(member) as stream:
                    inner = hashlib.file_digest(stream, "sha256").hexdigest()
                entries.append((member.filename, inner))
        for name, inner in sorted(entries):
            outer.update(json.dumps([name, inner], ensure_ascii=False).encode() + b"\n")
        return outer.hexdigest()
    if fmt == "geojson":
        with path.open(encoding="utf-8-sig") as file:
            document = json.load(file)
        if isinstance(document, dict) and document.get("type") == "FeatureCollection":
            # GeoServer/WFS sets this response generation timestamp, not content identity.
            document = {key: value for key, value in document.items() if key != "timeStamp"}
        canonical = json.dumps(document, ensure_ascii=False, sort_keys=True,
                               separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(b"edh-geojson-content-v1\0" + canonical).hexdigest()
    return digest(path)


def quarantine(root: Path, dataset_id: str, pending: Path) -> None:
    target = root / "quarantine" / dataset_id / str(uuid.uuid4())
    target.parent.mkdir(parents=True, exist_ok=True)
    pending.rename(target)
