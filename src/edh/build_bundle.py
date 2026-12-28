"""Seal one content-addressed derived-artifact build beneath a caller root.

``versions/<version_id>`` is an immutable sealed build: canonical ``manifest.json``
names sorted inputs (role, safe ID, SHA-256), sorted artifacts (basename, bytes,
SHA-256) and explicit schema/recipe/recipe-hash/runtime versions. ``version_id``
is the SHA-256 of the exact manifest bytes. A ``.staging-*`` directory is only
an incomplete build; failures remove it, and a crash may leave one for cleanup.
Nothing here publishes, creates a ``current`` pointer or makes an eligibility
decision; a sealed version is not a published bundle.

The writer callback receives a private staging directory inside the output root
and must leave only bounded flat regular files. Existing versions are reused
only after exact manifest and artifact digest verification; corrupt targets are
rejected untouched. Rename is atomic on the same filesystem under ``filelock``.
Best-effort fsync calls do not guarantee power-loss durability. No input path is
opened, no archive is read and no network or extraction is performed.
"""

from __future__ import annotations

import errno
import hashlib
import json
import os
import re
import shutil
import stat
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable

from filelock import FileLock, Timeout


MANIFEST_VERSION = 1
HASH_ALGORITHM = "sha256"
HASH_VERSION = 1
MAX_MANIFEST_BYTES = 1024 * 1024
MAX_ARTIFACTS = 1024
MAX_ARTIFACT_BYTES = 512 * 1024 * 1024
MAX_TOTAL_ARTIFACT_BYTES = 2 * 1024 * 1024 * 1024

_MANIFEST_NAME = "manifest.json"
_SAFE_NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._-]{0,127}")
_SHA256 = re.compile(r"[0-9a-f]{64}")
_VERSION = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+:~@=-]{0,255}")
_OPEN_FLAGS = (
    os.O_RDONLY
    | os.O_NOFOLLOW
    | os.O_NONBLOCK
    | getattr(os, "O_CLOEXEC", 0)
)
_READ_CHUNK = 1024 * 1024


class BuildError(ValueError):
    """A reference, staged entry or sealed target violated the contract."""


def _check_safe(value: object, label: str) -> str:
    if not isinstance(value, str) or not _SAFE_NAME.fullmatch(value):
        raise BuildError(
            f"{label} must be a safe ASCII identifier/basename without paths"
        )
    return value


def _check_sha(value: object, label: str) -> str:
    if not isinstance(value, str) or not _SHA256.fullmatch(value):
        raise BuildError(f"{label} must be 64 lowercase hexadecimal characters")
    return value


def _check_version(value: object, label: str) -> str:
    if not isinstance(value, str) or not _VERSION.fullmatch(value):
        raise BuildError(
            f"{label} must be a non-empty printable ASCII version without whitespace"
        )
    return value


@dataclass(frozen=True)
class BuildInput:
    """An input reference by role, safe ID and SHA-256, never a path."""

    role: str
    input_id: str
    sha256: str

    def __post_init__(self) -> None:
        _check_safe(self.role, "input role")
        _check_safe(self.input_id, "input id")
        _check_sha(self.sha256, "input sha256")


@dataclass(frozen=True)
class BuildSpec:
    """Explicit schema, recipe, recipe-hash and runtime versions."""

    schema_version: int
    recipe_version: str
    recipe_sha256: str
    runtime_version: str

    def __post_init__(self) -> None:
        if (
            type(self.schema_version) is not int
            or self.schema_version < 1
            or self.schema_version > 2_147_483_647
        ):
            raise BuildError("schema_version must be a positive integer")
        _check_version(self.recipe_version, "recipe_version")
        _check_sha(self.recipe_sha256, "recipe_sha256")
        _check_version(self.runtime_version, "runtime_version")


@dataclass(frozen=True)
class BuildResult:
    """Sealed version location and canonical manifest."""

    version_id: str
    version_dir: Path
    manifest: dict
    manifest_bytes: bytes
    reused: bool


def canonical_json_bytes(value: object) -> bytes:
    """Serialize deterministic UTF-8 canonical JSON."""
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def _normalize_inputs(inputs: Iterable[BuildInput]) -> list[dict]:
    if isinstance(inputs, (str, bytes)):
        raise BuildError("inputs must be BuildInput references, not paths")
    try:
        items = list(inputs)
    except TypeError as error:
        raise BuildError("inputs must be an iterable of BuildInput references") from error
    if not items:
        raise BuildError("at least one input reference is required")
    seen: set[tuple[str, str]] = set()
    result: list[dict] = []
    for index, item in enumerate(items):
        if not isinstance(item, BuildInput):
            raise BuildError(f"inputs[{index}] must be a BuildInput reference")
        key = (item.role, item.input_id)
        if key in seen:
            raise BuildError(
                f"duplicate input reference for role {item.role!r} "
                f"and id {item.input_id!r}"
            )
        seen.add(key)
        result.append({"role": item.role, "id": item.input_id, "sha256": item.sha256})
    return sorted(result, key=lambda entry: (entry["role"], entry["id"], entry["sha256"]))


def _ensure_dir(path: Path, label: str, *, parents: bool = False) -> None:
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        try:
            path.mkdir(parents=parents, mode=0o700, exist_ok=True)
        except OSError as error:
            raise BuildError(f"{label} cannot be created: {error.strerror or error}") from error
        try:
            info = os.lstat(path)
        except OSError as error:
            raise BuildError(f"{label} cannot be inspected: {error.strerror or error}") from error
    except OSError as error:
        raise BuildError(f"{label} cannot be inspected: {error.strerror or error}") from error
    if stat.S_ISLNK(info.st_mode):
        raise BuildError(f"{label} is a symlink and is not accepted")
    if not stat.S_ISDIR(info.st_mode):
        raise BuildError(f"{label} is not a directory")


def _open_regular(path: Path, label: str, max_bytes: int) -> tuple[int, os.stat_result]:
    try:
        descriptor = os.open(path, _OPEN_FLAGS)
    except FileNotFoundError as error:
        raise BuildError(f"{label} is missing") from error
    except OSError as error:
        if error.errno == errno.ELOOP:
            raise BuildError(f"{label} is a symlink and is not accepted") from error
        raise BuildError(f"{label} cannot be opened: {error.strerror or error}") from error
    try:
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode):
            raise BuildError(f"{label} is not a regular file")
        if info.st_size > max_bytes:
            raise BuildError(f"{label} is {info.st_size:,} bytes; limit is {max_bytes:,} bytes")
    except BaseException:
        os.close(descriptor)
        raise
    return descriptor, info


def _read_regular(path: Path, label: str, max_bytes: int) -> bytes:
    descriptor, info = _open_regular(path, label, max_bytes)
    try:
        with os.fdopen(descriptor, "rb", closefd=False) as file:
            data = file.read(max_bytes + 1)
    finally:
        os.close(descriptor)
    if len(data) != info.st_size:
        raise BuildError(f"{label} changed while it was being read")
    return data


def _digest_regular(path: Path, label: str, max_bytes: int, remaining_total: int,
                    *, expected_size: int | None = None,
                    expected_sha: str | None = None) -> tuple[int, str]:
    descriptor, info = _open_regular(path, label, max_bytes)
    try:
        size = info.st_size
        if size > remaining_total:
            raise BuildError(
                f"{label} would exceed the total artifact limit of "
                f"{MAX_TOTAL_ARTIFACT_BYTES:,} bytes"
            )
        if expected_size is not None and size != expected_size:
            raise BuildError(
                f"{label} is corrupt: expected {expected_size:,} bytes but has {size:,}"
            )
        hasher = hashlib.sha256()
        read = 0
        with os.fdopen(descriptor, "rb", closefd=False) as file:
            while True:
                chunk = file.read(_READ_CHUNK)
                if not chunk:
                    break
                read += len(chunk)
                if read > max_bytes or read > remaining_total:
                    raise BuildError(f"{label} exceeds the bounded read/artifact limit")
                hasher.update(chunk)
        after = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    if (
        read != size
        or after.st_size != size
        or after.st_mtime_ns != info.st_mtime_ns
        or after.st_ino != info.st_ino
    ):
        raise BuildError(f"{label} changed while it was being read")
    digest = hasher.hexdigest()
    if expected_sha is not None and digest != expected_sha:
        raise BuildError(f"{label} is corrupt: SHA-256 mismatch")
    return read, digest


def _collect_artifacts(staging: Path) -> list[dict]:
    try:
        names = os.listdir(staging)
    except OSError as error:
        raise BuildError(f"staging cannot be listed: {error.strerror or error}") from error
    if not names:
        raise BuildError("build writer produced no artifacts")
    if len(names) > MAX_ARTIFACTS:
        raise BuildError(f"build produced {len(names)} artifacts; limit is {MAX_ARTIFACTS}")
    seen: set[str] = set()
    artifacts: list[dict] = []
    total = 0
    for name in sorted(names):
        if name in seen:
            raise BuildError(f"duplicate artifact basename {name!r}")
        seen.add(name)
        _check_safe(name, f"artifact name {name!r}")
        if name == _MANIFEST_NAME:
            raise BuildError(f"artifact name {name!r} is reserved for the manifest")
        path = staging / name
        try:
            info = os.lstat(path)
        except OSError as error:
            raise BuildError(f"artifact {name!r} cannot be inspected: {error.strerror or error}") from error
        if stat.S_ISLNK(info.st_mode):
            raise BuildError(f"artifact {name!r} is a symlink and is not accepted")
        if stat.S_ISDIR(info.st_mode):
            raise BuildError(f"artifact {name!r} is a directory; subdirectories are not accepted")
        if not stat.S_ISREG(info.st_mode):
            raise BuildError(f"artifact {name!r} is not a regular file")
        size, digest = _digest_regular(
            path, f"artifact {name!r}", MAX_ARTIFACT_BYTES, MAX_TOTAL_ARTIFACT_BYTES - total
        )
        total += size
        artifacts.append({"name": name, "bytes": size, "sha256": digest})
    return artifacts


def _write_manifest(staging: Path, manifest_bytes: bytes) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0)
    try:
        descriptor = os.open(staging / _MANIFEST_NAME, flags, 0o600)
    except OSError as error:
        raise BuildError(f"manifest cannot be created: {error.strerror or error}") from error
    with os.fdopen(descriptor, "wb") as file:
        file.write(manifest_bytes)
        file.flush()
        os.fsync(file.fileno())


def _best_effort_fsync(path: Path, *, directory: bool = False) -> None:
    flags = _OPEN_FLAGS | (getattr(os, "O_DIRECTORY", 0) if directory else 0)
    try:
        descriptor = os.open(path, flags)
    except OSError:
        return
    try:
        os.fsync(descriptor)
    except OSError:
        pass
    finally:
        os.close(descriptor)


def _verify_existing(version_dir: Path, version_id: str,
                     manifest_bytes: bytes, artifacts: list[dict]) -> None:
    try:
        info = os.lstat(version_dir)
    except OSError as error:
        raise BuildError(
            f"existing immutable version {version_id!r} cannot be inspected: "
            f"{error.strerror or error}"
        ) from error
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
        raise BuildError(f"existing immutable version {version_id!r} is not a regular directory")
    expected_names = {_MANIFEST_NAME} | {artifact["name"] for artifact in artifacts}
    if len(expected_names) != len(artifacts) + 1:
        raise BuildError("duplicate expected artifact basename")
    try:
        actual_names = set(os.listdir(version_dir))
    except OSError as error:
        raise BuildError(
            f"existing immutable version {version_id!r} cannot be listed: "
            f"{error.strerror or error}"
        ) from error
    if actual_names != expected_names:
        raise BuildError(
            f"existing immutable version {version_id!r} contents differ from "
            "the expected sealed manifest; refusing to overwrite"
        )
    existing_manifest = _read_regular(
        version_dir / _MANIFEST_NAME,
        f"existing immutable version {version_id!r} manifest",
        MAX_MANIFEST_BYTES,
    )
    if existing_manifest != manifest_bytes:
        raise BuildError(
            f"existing immutable version {version_id!r} manifest differs; refusing to overwrite"
        )
    total = 0
    for artifact in sorted(artifacts, key=lambda entry: entry["name"]):
        name = artifact["name"]
        size, _ = _digest_regular(
            version_dir / name,
            f"existing immutable version {version_id!r} artifact {name!r}",
            MAX_ARTIFACT_BYTES,
            MAX_TOTAL_ARTIFACT_BYTES - total,
            expected_size=artifact["bytes"],
            expected_sha=artifact["sha256"],
        )
        total += size


def build_bundle(
    output_root: Path,
    spec: BuildSpec,
    inputs: Iterable[BuildInput],
    write_entries: Callable[[Path], None],
    *,
    lock_timeout: float = 60.0,
) -> BuildResult:
    """Materialize and seal one immutable content-addressed version."""
    if not isinstance(spec, BuildSpec):
        raise BuildError("spec must be a BuildSpec")
    if not callable(write_entries):
        raise BuildError("write_entries must be callable")
    normalized_inputs = _normalize_inputs(inputs)

    root = Path(output_root)
    _ensure_dir(root, "output root", parents=True)
    staging = Path(tempfile.mkdtemp(prefix=".staging-", dir=root))
    try:
        write_entries(staging)
        artifacts = _collect_artifacts(staging)
        manifest = {
            "manifest_version": MANIFEST_VERSION,
            "schema_version": spec.schema_version,
            "recipe_version": spec.recipe_version,
            "recipe_sha256": spec.recipe_sha256,
            "runtime_version": spec.runtime_version,
            "hash_algorithm": HASH_ALGORITHM,
            "hash_version": HASH_VERSION,
            "inputs": normalized_inputs,
            "artifacts": artifacts,
        }
        manifest_bytes = canonical_json_bytes(manifest)
        if len(manifest_bytes) > MAX_MANIFEST_BYTES:
            raise BuildError(
                f"manifest is {len(manifest_bytes):,} bytes; limit is {MAX_MANIFEST_BYTES:,} bytes"
            )
        version_id = hashlib.sha256(manifest_bytes).hexdigest()
        versions_dir = root / "versions"
        final_dir = versions_dir / version_id
        try:
            with FileLock(str(root / ".build.lock"), timeout=lock_timeout):
                _ensure_dir(versions_dir, "versions directory")
                if os.path.lexists(final_dir):
                    _verify_existing(final_dir, version_id, manifest_bytes, artifacts)
                    return BuildResult(version_id, final_dir, manifest, manifest_bytes, True)
                _write_manifest(staging, manifest_bytes)
                for artifact in artifacts:
                    _best_effort_fsync(staging / artifact["name"])
                _best_effort_fsync(staging, directory=True)
                try:
                    os.rename(staging, final_dir)
                except OSError as error:
                    raise BuildError(
                        f"sealed version cannot be installed at {final_dir}: "
                        f"{error.strerror or error}"
                    ) from error
                _best_effort_fsync(versions_dir, directory=True)
                return BuildResult(version_id, final_dir, manifest, manifest_bytes, False)
        except Timeout as error:
            raise BuildError("timed out waiting for the build output lock") from error
    finally:
        if os.path.lexists(staging):
            shutil.rmtree(staging, ignore_errors=True)
