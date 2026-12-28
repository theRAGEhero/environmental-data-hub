"""Load sealed frozen metadata inputs after byte-integrity verification.

Checksum validation here establishes byte integrity only. It does not establish
authenticity, provenance, disclosure eligibility, or scientific validity.
"""

import errno
import hashlib
import json
import os
import re
import stat
from pathlib import Path


SCHEMA_VERSION = 1
# Caps are enforced before reading the manifest or metadata file contents.
MAX_MANIFEST_BYTES = 1024 * 1024
MAX_TOTAL_METADATA_BYTES = 16 * 1024 * 1024

_MANIFEST_KEYS = frozenset({"schema_version", "ws1_commit", "ws2_commit", "files"})
_FILE_KEYS = frozenset({"name", "bytes", "sha256"})
_COMMIT_PATTERN = re.compile(r"[0-9a-f]{40}")
_SHA256_PATTERN = re.compile(r"[0-9a-f]{64}")
_NAME_PATTERN = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._-]*")
_OPEN_FLAGS = (
    os.O_RDONLY
    | os.O_NOFOLLOW
    | os.O_NONBLOCK
    | getattr(os, "O_CLOEXEC", 0)
)


def _validate_name(value: object, label: str) -> str:
    if not isinstance(value, str) or not _NAME_PATTERN.fullmatch(value):
        raise ValueError(f"{label} must be a plain ASCII basename")
    return value


def _unique_object(pairs: list[tuple[str, object]]) -> dict:
    result: dict = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"manifest contains duplicate JSON key {key!r}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise ValueError(f"manifest contains unsupported JSON constant {value!r}")


def _validate_commit(manifest: dict, key: str) -> None:
    value = manifest[key]
    if not isinstance(value, str) or not _COMMIT_PATTERN.fullmatch(value):
        raise ValueError(f"manifest {key} must be 40 lowercase hexadecimal characters")


def _read_regular(name, label: str, limit: int, expected_size: int | None = None,
                  dir_fd: int | None = None) -> bytes:
    try:
        descriptor = os.open(name, _OPEN_FLAGS, dir_fd=dir_fd)
    except FileNotFoundError as error:
        raise ValueError(f"{label} is missing") from error
    except OSError as error:
        if error.errno == errno.ELOOP:
            raise ValueError(f"{label} is a symlink and is not accepted") from error
        raise ValueError(f"{label} cannot be opened: {error.strerror or error}") from error
    try:
        try:
            info = os.fstat(descriptor)
            if not stat.S_ISREG(info.st_mode):
                raise ValueError(f"{label} is not a regular file")
            if expected_size is not None and info.st_size != expected_size:
                raise ValueError(
                    f"{label} changed: manifest records {expected_size:,} bytes "
                    f"but file has {info.st_size:,} bytes")
            if info.st_size > limit:
                raise ValueError(
                    f"{label} is {info.st_size:,} bytes; limit is {limit:,} bytes")
            with os.fdopen(descriptor, "rb", closefd=False) as file:
                data = file.read(limit + 1)
        except OSError as error:
            raise ValueError(
                f"{label} could not be read: {error.strerror or error}") from error
    finally:
        os.close(descriptor)
    if expected_size is not None and len(data) != expected_size:
        raise ValueError(
            f"{label} changed: expected {expected_size:,} bytes "
            f"but read {len(data):,} bytes")
    if len(data) > limit:
        raise ValueError(f"{label} exceeds the {limit:,}-byte limit")
    return data


def _open_root(root: Path) -> int:
    try:
        resolved = Path(root).resolve(strict=True)
    except OSError as error:
        raise ValueError(
            f"frozen input root is missing or unreadable: {error.strerror or error}") from error
    if not resolved.is_dir():
        raise ValueError(f"frozen input root is not a directory: {root}")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0)
    try:
        return os.open(resolved, flags)
    except OSError as error:
        raise ValueError(
            f"frozen input root cannot be opened: {error.strerror or error}") from error


def _read_manifest(manifest_path: Path) -> dict:
    raw = _read_regular(
        manifest_path, "frozen input manifest", MAX_MANIFEST_BYTES)
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError("frozen input manifest is not valid UTF-8") from error
    try:
        document = json.loads(
            text,
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )
    except json.JSONDecodeError as error:
        raise ValueError(f"frozen input manifest is not valid JSON: {error.msg}") from error
    if not isinstance(document, dict):
        raise ValueError("frozen input manifest must be a JSON object")
    return document


def load_frozen_inputs(root: Path, manifest_path: Path,
                       expected_names: frozenset[str]) -> tuple[dict, dict[str, bytes]]:
    """Load frozen metadata files from *root* using a sealed manifest.

    Returns the validated manifest and the exact verified file bytes keyed by
    basename. Missing, duplicate, malformed, changed, symlinked, external, or
    oversized inputs raise ``ValueError``. No files are written and no network
    access is performed.
    """
    if isinstance(expected_names, (str, bytes)):
        raise ValueError("expected_names must be a collection of file names")
    try:
        expected = set(expected_names)
    except TypeError as error:
        raise ValueError("expected_names must be a collection of file names") from error
    for name in sorted(expected, key=repr):
        _validate_name(name, "expected input name")

    manifest = _read_manifest(Path(manifest_path))
    missing_keys = sorted(_MANIFEST_KEYS - set(manifest))
    extra_keys = sorted(set(manifest) - _MANIFEST_KEYS)
    if missing_keys or extra_keys:
        raise ValueError(
            f"frozen input manifest keys must be exactly {sorted(_MANIFEST_KEYS)}; "
            f"missing {missing_keys}, unexpected {extra_keys}")
    if type(manifest["schema_version"]) is not int or manifest["schema_version"] != SCHEMA_VERSION:
        raise ValueError(f"frozen input manifest schema_version must be {SCHEMA_VERSION}")
    _validate_commit(manifest, "ws1_commit")
    _validate_commit(manifest, "ws2_commit")

    raw_files = manifest["files"]
    if not isinstance(raw_files, list):
        raise ValueError("frozen input manifest 'files' must be a list")
    entries: list[tuple[str, int, str]] = []
    seen_names: set[str] = set()
    for index, entry in enumerate(raw_files):
        label = f"frozen input manifest files[{index}]"
        if not isinstance(entry, dict):
            raise ValueError(f"{label} must be an object")
        entry_missing = sorted(_FILE_KEYS - set(entry))
        entry_extra = sorted(set(entry) - _FILE_KEYS)
        if entry_missing or entry_extra:
            raise ValueError(
                f"{label} keys must be exactly {sorted(_FILE_KEYS)}; "
                f"missing {entry_missing}, unexpected {entry_extra}")
        name = _validate_name(entry["name"], f"{label} name")
        if name in seen_names:
            raise ValueError(
                f"frozen input manifest contains duplicate file entry {name!r}")
        seen_names.add(name)
        size = entry["bytes"]
        if type(size) is not int or size < 0:
            raise ValueError(f"{label} bytes must be a non-negative integer")
        digest_value = entry["sha256"]
        if not isinstance(digest_value, str) or not _SHA256_PATTERN.fullmatch(digest_value):
            raise ValueError(
                f"{label} sha256 must be 64 lowercase hexadecimal characters")
        entries.append((name, size, digest_value))

    missing_names = sorted(expected - seen_names)
    unexpected_names = sorted(seen_names - expected)
    if missing_names or unexpected_names:
        details = []
        if missing_names:
            details.append("missing " + ", ".join(repr(name) for name in missing_names))
        if unexpected_names:
            details.append("unexpected " + ", ".join(repr(name) for name in unexpected_names))
        raise ValueError(
            "frozen input manifest file set does not match expected names ("
            + "; ".join(details) + ")")

    total_bytes = sum(size for _, size, _ in entries)
    if total_bytes > MAX_TOTAL_METADATA_BYTES:
        raise ValueError(
            f"frozen metadata total is {total_bytes:,} bytes; "
            f"limit is {MAX_TOTAL_METADATA_BYTES:,} bytes")

    files: dict[str, bytes] = {}
    root_descriptor = _open_root(root)
    try:
        for name, size, digest_value in entries:
            data = _read_regular(
                name, f"frozen input {name!r}", size,
                expected_size=size, dir_fd=root_descriptor)
            if hashlib.sha256(data).hexdigest() != digest_value:
                raise ValueError(
                    f"frozen input {name!r} changed: SHA-256 checksum mismatch")
            files[name] = data
    finally:
        os.close(root_descriptor)
    return manifest, files
