"""Internal structural build for the pinned source-term discovery inputs.

``python -m edh.terms_build --inputs PATH --pin PATH --output-root PATH``
verifies the exact frozen pin, streams SHA-256 verification for the four
pinned inputs, extracts only the explicitly allowlisted metadata fields and
seals one immutable content-addressed bundle containing ``terms.parquet`` and
``counts.json``. No occurrence counts, day-level values, compound splitting,
canonical chemical identity or publication decisions are emitted.
"""

from __future__ import annotations

import argparse
import csv
import errno
import hashlib
import io
import json
import os
import platform
import re
import shutil
import stat
import sys
import tempfile
import unicodedata
import zipfile
from collections import Counter
from importlib.metadata import version
from pathlib import Path

from .build_bundle import (
    BuildInput,
    BuildResult,
    BuildSpec,
    build_bundle,
    canonical_json_bytes,
)


SCHEMA_VERSION = 1
RECIPE_VERSION = "terms-build-v1"
EXPECTED_EVIDENCE_COMMITS = {
    "ws1_commit": "98d84eddb6f2394a3be406fc0df9aa1a85c7ad1e",
    "ws2_commit": "f2c824fc23379c754d70a1116d46fa1ddbb1e283",
}
SOURCE_CONTRACTS = (
    "efsa_pesticides",
    "eea_air_quality",
    "fvg_groundwater",
    "arpav_river_pesticides",
)
ALLOWED_ROLES = (
    "reported_parameter_code",
    "reported_parameter",
    "source_cas_claim",
    "header_hint",
)
ALLOWED_DOMAINS = ("air", "water", "food")
CAS_SYNTAX_NOTE = (
    "Controllo sintattico della cifra di controllo CAS; non è validazione "
    "di registro né identità approvata."
)
CAS_SYNTAX_STATUSES = (
    "valid_syntax",
    "invalid_check_digit",
    "invalid_format",
    "not_applicable",
)
MAPPING_STATUS = "source_claim_only_unmapped"
MEASUREMENT_COMPARABILITY = "not_assessed"

EEA_POLLUTANT_VOCABULARY = {
    "1": {
        "notation": "SO2",
        "label": "Sulphur dioxide (air)",
        "uri": "http://dd.eionet.europa.eu/vocabulary/aq/pollutant/1",
        "preferred_unit": "ug.m-3",
    },
    "5": {
        "notation": "PM10",
        "label": "Particulate matter < 10 µm (aerosol)",
        "uri": "http://dd.eionet.europa.eu/vocabulary/aq/pollutant/5",
        "preferred_unit": "ug.m-3",
    },
    "7": {
        "notation": "O3",
        "label": "Ozone (air)",
        "uri": "http://dd.eionet.europa.eu/vocabulary/aq/pollutant/7",
        "preferred_unit": "ug.m-3",
    },
    "8": {
        "notation": "NO2",
        "label": "Nitrogen dioxide (air)",
        "uri": "http://dd.eionet.europa.eu/vocabulary/aq/pollutant/8",
        "preferred_unit": "ug.m-3",
    },
    "10": {
        "notation": "CO",
        "label": "Carbon monoxide (air)",
        "uri": "http://dd.eionet.europa.eu/vocabulary/aq/pollutant/10",
        "preferred_unit": "mg.m-3",
    },
    "20": {
        "notation": "C6H6",
        "label": "Benzene (air)",
        "uri": "http://dd.eionet.europa.eu/vocabulary/aq/pollutant/20",
        "preferred_unit": "ug.m-3",
    },
    "6001": {
        "notation": "PM2.5",
        "label": "Particulate matter < 2.5 µm (aerosol)",
        "uri": "http://dd.eionet.europa.eu/vocabulary/aq/pollutant/6001",
        "preferred_unit": "ug.m-3",
    },
}

DOCUMENTED_VOCABULARY_LABEL = "documented_source_vocabulary_label"
DOCUMENTED_VOCABULARY_UNAVAILABLE = "documented_vocabulary_label_unavailable"
DOCUMENTED_VOCABULARY_NONE = "no_authoritative_dictionary_acquired"
DOCUMENTED_VOCABULARY_STATUSES = (
    DOCUMENTED_VOCABULARY_LABEL,
    DOCUMENTED_VOCABULARY_UNAVAILABLE,
    DOCUMENTED_VOCABULARY_NONE,
)

EXPECTED_INPUTS = {
    "efsa_pesticides": {
        "name": "MOPER_ALL_DATA_SSD2_2024_IT.ZIP",
        "bytes": 30080989,
        "sha256": "9a6afdbb4f8f2f427d38179556d8ba4e8982c16661690a722e9c36de755e38e3",
        "role": "efsa_pesticides",
        "dataset_id": "efsa-pesticides-it",
        "snapshot_id": "10c8192587a868daaf0b03a8283a3ca6cf88fe2c2433e36b5b4dfeeea870244f",
        "member": "MOPER_ALL_DATA_SSD2__2024_IT.CSV",
        "publisher": "Italian Ministry of Health (via EFSA Knowledge Junction on Zenodo)",
        "domain": "food",
        "matrix": "food",
        "release": "2024",
        "programme": "EFSA SSD2 Italy 2024 pesticide residues",
        "namespace": "efsa-ssd2",
        "license": "CC-BY-4.0",
    },
    "eea_air_quality": {
        "name": "EEA_E1a_IT_7pollutants_202401.zip",
        "bytes": 43575588,
        "sha256": "5d7f131b30704b3924c467f3eadd4a954fc211727e978a1a6c7ce8d3e067e54d",
        "role": "eea_air_quality",
        "dataset_id": "eea-air-quality-it-2024-01",
        "snapshot_id": "64715d53d565486f03775e5fb72dccf41419b719203937697f2d91c39f9ff866",
        "member": "E1a/data.parquet",
        "publisher": "European Environment Agency",
        "domain": "air",
        "matrix": "ambient air",
        "release": "2024-01",
        "programme": "EEA Air Quality E1a",
        "namespace": "eea-e1a",
        "license": "CC-BY-4.0",
    },
    "fvg_groundwater": {
        "name": "ARPAFVG_acque_sotterranee.csv",
        "bytes": 131649166,
        "sha256": "96abc57f650b4637612e540d48834241a1c04d0487642a3306b23bc6e93d68ca",
        "role": "fvg_groundwater",
        "dataset_id": "arpa-fvg-acque-sotterranee",
        "snapshot_id": "06f7f865fb5e03033858a861149c4e0af93069a2b17c97ffa49fd4263939d1ed",
        "member": None,
        "publisher": "ARPA FVG",
        "domain": "water",
        "matrix": "groundwater",
        "release": "2026-12-27",
        "programme": "ARPA FVG groundwater classification monitoring",
        "namespace": "arpa-fvg-wthn-aebz",
        "license": "IODL-2.0",
    },
    "arpav_river_pesticides": {
        "name": "FIUMI_EQ_Pesticidi_2010_2025_OPEN_DATA.csv",
        "bytes": 13703446,
        "sha256": "42885fd7676ec14ce273fca014866e1a60ca161fad6e889fef2fbde4194d9ae7",
        "role": "arpav_river_pesticides",
        "dataset_id": "arpa-veneto-fiumi-pesticidi",
        "snapshot_id": "37e5362edfc4497bd293628bea07ef45c82b10e69ef42e17f455525ac8d6320e",
        "member": None,
        "publisher": "ARPA Veneto (ARPAV)",
        "domain": "water",
        "matrix": "rivers and lakes",
        "release": "2010-2025",
        "programme": "ARPAV river pesticides",
        "namespace": "arpa-veneto-fiumi-pesticidi",
        "license": "CC-BY-4.0",
    },
}

ARTIFACT_TERMS = "terms.parquet"
ARTIFACT_COUNTS = "counts.json"
EXPECTED_ARTIFACT_NAMES = frozenset({ARTIFACT_TERMS, ARTIFACT_COUNTS})

TERM_COLUMNS = (
    ("term_id", "VARCHAR"),
    ("source_contract", "VARCHAR"),
    ("dataset_id", "VARCHAR"),
    ("publisher", "VARCHAR"),
    ("snapshot_id", "VARCHAR"),
    ("source_input", "VARCHAR"),
    ("source_member", "VARCHAR"),
    ("source_field", "VARCHAR"),
    ("source_field_index", "INTEGER"),
    ("role", "VARCHAR"),
    ("raw_token", "VARCHAR"),
    ("raw_unit_label", "VARCHAR"),
    ("raw_matrix_label", "VARCHAR"),
    ("raw_qualifier_label", "VARCHAR"),
    ("raw_context_label", "VARCHAR"),
    ("raw_related_label", "VARCHAR"),
    ("domain", "VARCHAR"),
    ("matrix", "VARCHAR"),
    ("release", "VARCHAR"),
    ("programme", "VARCHAR"),
    ("namespace", "VARCHAR"),
    ("license", "VARCHAR"),
    ("exact_key", "VARCHAR"),
    ("search_key", "VARCHAR"),
    ("candidate_identity", "VARCHAR"),
    ("mapping_status", "VARCHAR"),
    ("approved_relationship", "BOOLEAN"),
    ("measurement_comparability", "VARCHAR"),
    ("cas_syntax_status", "VARCHAR"),
    ("cas_syntax_note", "VARCHAR"),
    ("documented_vocabulary_notation", "VARCHAR"),
    ("documented_vocabulary_label", "VARCHAR"),
    ("documented_vocabulary_uri", "VARCHAR"),
    ("documented_vocabulary_status", "VARCHAR"),
)

EFSA_REQUIRED_COLUMNS = (
    "paramCode.base.param",
    "paramType",
    "resType",
    "resUnit",
    "sampMatType",
)
EEA_REQUIRED_COLUMNS = ("Pollutant", "Unit", "AggType")
FVG_REQUIRED_COLUMNS = ("parametro", "cas", "um", "matrice")
ARPAV_METADATA_HEADERS = (
    "Anno",
    "Bacino idrografico",
    "Codice corpo idrico",
    "Corpo idrico",
    "Comune",
    "Prov",
    "CODICE DELLA STAZIONE",
    "X GAUSS BOAGA FUSO OVEST",
    "Y GAUSS BOAGA FUSO OVEST",
    "DATA",
)

MAX_PIN_BYTES = 1024 * 1024
MAX_ARCHIVE_MEMBER_BYTES = 1024 * 1024 * 1024
_READ_CHUNK = 1024 * 1024
_SAFE_NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._-]{0,127}")
_SAFE_MEMBER_PART = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._-]*")
_SHA256 = re.compile(r"[0-9a-f]{64}")
_COMMIT = re.compile(r"[0-9a-f]{40}")
_CAS_FORMAT = re.compile(r"^[0-9]{2,7}-[0-9]{2}-[0-9]$")
_OPEN_FLAGS = (
    os.O_RDONLY
    | getattr(os, "O_NOFOLLOW", 0)
    | getattr(os, "O_NONBLOCK", 0)
    | getattr(os, "O_CLOEXEC", 0)
)


class TermsBuildError(ValueError):
    """An explicit structural or path-safety failure in the terms build."""

    def __init__(self, message: str, *, code: str = "terms_build_error"):
        super().__init__(message)
        self.code = code


def _sql_literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _quote_ident(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise ValueError(f"unsupported JSON constant {value!r}")


def _is_within(path: Path, parent: Path) -> bool:
    return path == parent or parent in path.parents


def _safe_member(value: object) -> bool:
    if value is None:
        return True
    if not isinstance(value, str) or not value or value.startswith("/"):
        return False
    if "\\" in value:
        return False
    parts = value.split("/")
    return all(_SAFE_MEMBER_PART.fullmatch(part) is not None for part in parts)


def _search_key(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value)
    stripped = "".join(
        char for char in decomposed if not unicodedata.combining(char)
    )
    return " ".join(stripped.casefold().split())


def _cas_syntax(raw_token: str) -> tuple[str, str | None]:
    if _CAS_FORMAT.fullmatch(raw_token) is None:
        return "invalid_format", CAS_SYNTAX_NOTE
    digits = raw_token.replace("-", "")
    check_digit = int(digits[-1])
    body = digits[:-1]
    total = 0
    multiplier = 1
    for char in reversed(body):
        total += int(char) * multiplier
        multiplier += 1
    if total % 10 == check_digit:
        return "valid_syntax", CAS_SYNTAX_NOTE
    return "invalid_check_digit", CAS_SYNTAX_NOTE


class _BoundedZipStream:
    """Wrap a decompressed ZIP member stream with an actual-byte cap."""

    def __init__(self, stream, limit: int):
        self._stream = stream
        self._limit = limit
        self._read = 0

    def read(self, size: int = -1) -> bytes:
        if size is None or size < 0:
            size = max(1, min(_READ_CHUNK, self._limit - self._read + 1))
        if size <= 0:
            return b""
        chunk = self._stream.read(size)
        self._read += len(chunk)
        if self._read > self._limit:
            raise TermsBuildError(
                "archive member exceeds the decompressed byte cap"
            )
        return chunk

    @property
    def closed(self) -> bool:
        return bool(getattr(self._stream, "closed", False))

    def readable(self) -> bool:
        return True

    def writable(self) -> bool:
        return False

    def seekable(self) -> bool:
        return False

    def flush(self) -> None:
        return None

    def close(self) -> None:
        return None


def compute_term_id(
    *,
    source_contract: str,
    source_field: str,
    source_field_index: int | None,
    role: str,
    raw_token: str,
    raw_unit_label: str | None = None,
    raw_matrix_label: str | None = None,
    raw_qualifier_label: str | None = None,
    raw_context_label: str | None = None,
    raw_related_label: str | None = None,
) -> str:
    identity = [
        source_contract,
        source_field,
        source_field_index,
        role,
        raw_token,
        raw_unit_label,
        raw_matrix_label,
        raw_qualifier_label,
        raw_context_label,
        raw_related_label,
    ]
    canonical = json.dumps(
        identity,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def _guard_output_root(
    inputs_root: Path, pin_path: Path, output_root: Path
) -> Path:
    repo_root = Path(__file__).resolve().parents[2]
    out = Path(output_root).resolve(strict=False)
    inputs = Path(inputs_root).resolve(strict=False)
    pin = Path(pin_path).resolve(strict=False)
    if _is_within(out, repo_root):
        raise TermsBuildError(
            "output root must be outside the Git worktree; use private scratch space"
        )
    archives = {(repo_root.parent / "environmental-data-storage").resolve(strict=False)}
    env_storage = os.environ.get("EDH_STORAGE")
    if env_storage:
        archives.add(Path(env_storage).resolve(strict=False))
    if "environmental-data-storage" in out.parts:
        raise TermsBuildError(
            "output root must not be inside the environmental-data-storage archive"
        )
    for archive in archives:
        if _is_within(out, archive) or _is_within(archive, out):
            raise TermsBuildError(
                "output root must not overlap the environmental-data-storage archive"
            )
    if _is_within(out, inputs) or _is_within(inputs, out):
        raise TermsBuildError(
            "output root must not overlap the frozen inputs directory"
        )
    if out == pin or _is_within(pin, out):
        raise TermsBuildError("output root must not contain the pin manifest")
    return out


def _read_pin(pin_path: Path) -> dict[str, object]:
    try:
        descriptor = os.open(pin_path, _OPEN_FLAGS)
    except FileNotFoundError as error:
        raise TermsBuildError("pin manifest is missing") from error
    except OSError as error:
        if error.errno == errno.ELOOP:
            raise TermsBuildError("pin manifest is a symlink and is not accepted") from error
        raise TermsBuildError(
            f"pin manifest cannot be opened: {error.strerror or error}"
        ) from error
    try:
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode):
            raise TermsBuildError("pin manifest is not a regular file")
        if info.st_size > MAX_PIN_BYTES:
            raise TermsBuildError("pin manifest exceeds the byte limit")
        with os.fdopen(descriptor, "rb", closefd=False) as file:
            raw = file.read(MAX_PIN_BYTES + 1)
        after = os.fstat(descriptor)
    except TermsBuildError:
        raise
    except OSError as error:
        raise TermsBuildError(
            f"pin manifest cannot be read: {error.strerror or error}"
        ) from error
    finally:
        os.close(descriptor)
    if (
        len(raw) != info.st_size
        or after.st_size != info.st_size
        or after.st_mtime_ns != info.st_mtime_ns
        or after.st_ino != info.st_ino
    ):
        raise TermsBuildError("pin manifest changed while being read")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise TermsBuildError("pin manifest is not valid UTF-8") from error
    try:
        document = json.loads(
            text,
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )
    except (json.JSONDecodeError, ValueError) as error:
        raise TermsBuildError(f"pin manifest is not valid JSON: {error}") from error
    if not isinstance(document, dict):
        raise TermsBuildError("pin manifest must be a JSON object")
    return document


def _validate_pin(document: dict[str, object]) -> dict[str, dict[str, object]]:
    if set(document) != {"schema_version", "ws1_commit", "ws2_commit", "files"}:
        raise TermsBuildError(
            "pin manifest keys do not match the documented terms pin schema"
        )
    if type(document["schema_version"]) is not int or document["schema_version"] != 1:
        raise TermsBuildError("pin manifest schema_version must be 1")
    for key in ("ws1_commit", "ws2_commit"):
        value = document[key]
        if not isinstance(value, str) or _COMMIT.fullmatch(value) is None:
            raise TermsBuildError(f"pin manifest {key} is not a 40-hex commit")
        if EXPECTED_EVIDENCE_COMMITS.get(key) != value:
            raise TermsBuildError(
                f"pin manifest {key} does not reference the documented commit"
            )
    raw_files = document["files"]
    if not isinstance(raw_files, list):
        raise TermsBuildError("pin manifest files must be a list")
    entry_keys = {
        "name", "bytes", "sha256", "role", "dataset_id", "snapshot_id",
        "member", "publisher", "domain", "matrix", "release", "programme",
        "namespace", "license",
    }
    expected_roles = set(EXPECTED_INPUTS)
    if expected_roles != set(SOURCE_CONTRACTS):
        raise TermsBuildError("documented terms input specification is incomplete")
    entries: dict[str, dict[str, object]] = {}
    seen_names: set[str] = set()
    seen_snapshots: set[str] = set()
    for index, entry in enumerate(raw_files):
        if not isinstance(entry, dict) or set(entry) != entry_keys:
            raise TermsBuildError(
                f"pin manifest files[{index}] does not have the exact documented keys"
            )
        name = entry["name"]
        role = entry["role"]
        size = entry["bytes"]
        digest = entry["sha256"]
        dataset_id = entry["dataset_id"]
        snapshot_id = entry["snapshot_id"]
        member = entry["member"]
        if not isinstance(name, str) or _SAFE_NAME.fullmatch(name) is None:
            raise TermsBuildError(
                f"pin manifest files[{index}] name must be a safe basename"
            )
        if not isinstance(role, str) or role not in expected_roles:
            raise TermsBuildError(
                f"pin manifest files[{index}] role is not a documented source contract"
            )
        if type(size) is not int or size < 0:
            raise TermsBuildError(
                f"pin manifest files[{index}] bytes must be a non-negative integer"
            )
        if not isinstance(digest, str) or _SHA256.fullmatch(digest) is None:
            raise TermsBuildError(
                f"pin manifest files[{index}] sha256 is invalid"
            )
        if not isinstance(snapshot_id, str) or _SHA256.fullmatch(snapshot_id) is None:
            raise TermsBuildError(
                f"pin manifest files[{index}] snapshot_id is invalid"
            )
        if not _safe_member(member):
            raise TermsBuildError(
                f"pin manifest files[{index}] member is not a safe relative path"
            )
        for field in (
            "dataset_id", "publisher", "domain", "matrix", "release",
            "programme", "namespace", "license",
        ):
            value = entry[field]
            if not isinstance(value, str) or not value.strip():
                raise TermsBuildError(
                    f"pin manifest files[{index}] {field} must be a non-empty string"
                )
        if role in entries:
            raise TermsBuildError(
                f"pin manifest contains duplicate role {role!r}"
            )
        if name in seen_names:
            raise TermsBuildError(
                f"pin manifest contains duplicate file name {name!r}"
            )
        if snapshot_id in seen_snapshots:
            raise TermsBuildError(
                f"pin manifest contains duplicate snapshot_id {snapshot_id!r}"
            )
        seen_names.add(name)
        seen_snapshots.add(snapshot_id)
        entries[role] = entry
    if set(entries) != expected_roles:
        raise TermsBuildError(
            "pin manifest file roles do not match the documented source contracts"
        )
    for role in SOURCE_CONTRACTS:
        expected = EXPECTED_INPUTS[role]
        entry = entries[role]
        for field in entry_keys:
            if entry[field] != expected[field]:
                raise TermsBuildError(
                    f"pin manifest {role} {field} does not match the documented pin"
                )
    return entries


def _load_and_verify_inputs(
    inputs_root: str | Path, pin_path: str | Path
) -> tuple[dict[str, object], dict[str, dict[str, object]], dict[str, str]]:
    document = _read_pin(Path(pin_path))
    entries = _validate_pin(document)
    root = Path(inputs_root)
    try:
        resolved = root.resolve(strict=True)
    except OSError as error:
        raise TermsBuildError("frozen input root is missing or unreadable") from error
    if not resolved.is_dir():
        raise TermsBuildError("frozen input root is not a directory")
    try:
        entries_on_disk = set(os.listdir(resolved))
    except OSError as error:
        raise TermsBuildError("frozen input root cannot be read") from error
    expected_names = {str(entry["name"]) for entry in entries.values()}
    missing = sorted(expected_names - entries_on_disk)
    extra = sorted(entries_on_disk - expected_names)
    if missing or extra:
        raise TermsBuildError(
            "frozen input directory must contain exactly the four pinned files"
        )
    root_flags = (
        os.O_RDONLY
        | getattr(os, "O_DIRECTORY", 0)
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_CLOEXEC", 0)
    )
    try:
        root_fd = os.open(resolved, root_flags)
    except OSError as error:
        raise TermsBuildError(
            f"frozen input root cannot be opened: {error.strerror or error}"
        ) from error
    input_paths: dict[str, str] = {}
    try:
        for role in SOURCE_CONTRACTS:
            spec = entries[role]
            name = str(spec["name"])
            expected_size = int(spec["bytes"])
            expected_sha = str(spec["sha256"])
            try:
                descriptor = os.open(name, _OPEN_FLAGS, dir_fd=root_fd)
            except FileNotFoundError as error:
                raise TermsBuildError(f"frozen input {name!r} is missing") from error
            except OSError as error:
                if error.errno == errno.ELOOP:
                    raise TermsBuildError(
                        f"frozen input {name!r} is a symlink and is not accepted"
                    ) from error
                raise TermsBuildError(
                    f"frozen input {name!r} cannot be opened: "
                    f"{error.strerror or error}"
                ) from error
            try:
                info = os.fstat(descriptor)
                if not stat.S_ISREG(info.st_mode):
                    raise TermsBuildError(
                        f"frozen input {name!r} is not a regular file"
                    )
                if info.st_size != expected_size:
                    raise TermsBuildError(
                        f"frozen input {name!r} size does not match the documented pin"
                    )
                hasher = hashlib.sha256()
                read = 0
                with os.fdopen(descriptor, "rb", closefd=False) as file:
                    while True:
                        chunk = file.read(_READ_CHUNK)
                        if not chunk:
                            break
                        read += len(chunk)
                        if read > expected_size:
                            raise TermsBuildError(
                                f"frozen input {name!r} exceeds its declared size"
                            )
                        hasher.update(chunk)
                after = os.fstat(descriptor)
            except TermsBuildError:
                raise
            except OSError as error:
                raise TermsBuildError(
                    f"frozen input {name!r} cannot be read: "
                    f"{error.strerror or error}"
                ) from error
            finally:
                os.close(descriptor)
            if (
                read != expected_size
                or after.st_size != expected_size
                or after.st_mtime_ns != info.st_mtime_ns
                or after.st_ino != info.st_ino
            ):
                raise TermsBuildError(
                    f"frozen input {name!r} changed while being verified"
                )
            if hasher.hexdigest() != expected_sha:
                raise TermsBuildError(
                    f"frozen input {name!r} SHA-256 checksum mismatch"
                )
            input_paths[role] = str(resolved / name)
    finally:
        os.close(root_fd)
    return document, entries, input_paths


def _source_metadata(entry: dict[str, object]) -> dict[str, object]:
    return {
        "dataset_id": entry["dataset_id"],
        "publisher": entry["publisher"],
        "snapshot_id": entry["snapshot_id"],
        "source_input": entry["name"],
        "source_member": entry["member"],
        "domain": entry["domain"],
        "matrix": entry["matrix"],
        "release": entry["release"],
        "programme": entry["programme"],
        "namespace": entry["namespace"],
        "license": entry["license"],
    }


def _make_term_row(
    source_contract: str,
    source_meta: dict[str, object],
    *,
    source_field: str,
    source_field_index: int | None,
    role: str,
    raw_token: str,
    raw_unit_label: str | None = None,
    raw_matrix_label: str | None = None,
    raw_qualifier_label: str | None = None,
    raw_context_label: str | None = None,
    raw_related_label: str | None = None,
) -> dict[str, object]:
    if role == "source_cas_claim":
        cas_status, cas_note = _cas_syntax(raw_token)
    else:
        cas_status, cas_note = "not_applicable", None
    if source_contract == "eea_air_quality":
        vocabulary = EEA_POLLUTANT_VOCABULARY.get(raw_token)
        if vocabulary is not None:
            vocabulary_notation = vocabulary["notation"]
            vocabulary_label = vocabulary["label"]
            vocabulary_uri = vocabulary["uri"]
            vocabulary_status = DOCUMENTED_VOCABULARY_LABEL
        else:
            vocabulary_notation = None
            vocabulary_label = None
            vocabulary_uri = None
            vocabulary_status = DOCUMENTED_VOCABULARY_UNAVAILABLE
    else:
        vocabulary_notation = None
        vocabulary_label = None
        vocabulary_uri = None
        vocabulary_status = DOCUMENTED_VOCABULARY_NONE
    return {
        "term_id": compute_term_id(
            source_contract=source_contract,
            source_field=source_field,
            source_field_index=source_field_index,
            role=role,
            raw_token=raw_token,
            raw_unit_label=raw_unit_label,
            raw_matrix_label=raw_matrix_label,
            raw_qualifier_label=raw_qualifier_label,
            raw_context_label=raw_context_label,
            raw_related_label=raw_related_label,
        ),
        "source_contract": source_contract,
        "dataset_id": source_meta["dataset_id"],
        "publisher": source_meta["publisher"],
        "snapshot_id": source_meta["snapshot_id"],
        "source_input": source_meta["source_input"],
        "source_member": source_meta["source_member"],
        "source_field": source_field,
        "source_field_index": source_field_index,
        "role": role,
        "raw_token": raw_token,
        "raw_unit_label": raw_unit_label,
        "raw_matrix_label": raw_matrix_label,
        "raw_qualifier_label": raw_qualifier_label,
        "raw_context_label": raw_context_label,
        "raw_related_label": raw_related_label,
        "domain": source_meta["domain"],
        "matrix": source_meta["matrix"],
        "release": source_meta["release"],
        "programme": source_meta["programme"],
        "namespace": source_meta["namespace"],
        "license": source_meta["license"],
        "exact_key": raw_token,
        "search_key": _search_key(raw_token),
        "candidate_identity": None,
        "mapping_status": MAPPING_STATUS,
        "approved_relationship": False,
        "measurement_comparability": MEASUREMENT_COMPARABILITY,
        "cas_syntax_status": cas_status,
        "cas_syntax_note": cas_note,
        "documented_vocabulary_notation": vocabulary_notation,
        "documented_vocabulary_label": vocabulary_label,
        "documented_vocabulary_uri": vocabulary_uri,
        "documented_vocabulary_status": vocabulary_status,
    }


def _open_zip_member(
    archive: zipfile.ZipFile, member: str, filename: str
) -> tuple[zipfile.ZipInfo, int]:
    matches = [
        info for info in archive.infolist()
        if info.filename == member and not info.is_dir()
    ]
    if not matches:
        raise TermsBuildError(
            f"archive {filename!r} lacks required member {member!r}"
        )
    if len(matches) > 1:
        raise TermsBuildError(
            f"archive {filename!r} contains duplicate member {member!r}"
        )
    info = matches[0]
    if info.file_size > MAX_ARCHIVE_MEMBER_BYTES:
        raise TermsBuildError(
            f"archive member {member!r} exceeds the bounded read limit"
        )
    return info, info.file_size


def _read_csv_header(reader) -> list[str]:
    try:
        return next(reader)
    except StopIteration as error:
        raise TermsBuildError("CSV input lacks a header") from error


def _column_indexes(
    header: list[str],
    required: tuple[str, ...],
    label: str,
) -> dict[str, int]:
    indexes: dict[str, int] = {}
    for column in required:
        positions = [idx for idx, value in enumerate(header) if value == column]
        if not positions:
            raise TermsBuildError(f"{label} lacks required column {column!r}")
        if len(positions) > 1:
            raise TermsBuildError(f"{label} repeats required column {column!r}")
        indexes[column] = positions[0]
    return indexes


def _extract_efsa(
    path: Path,
    entry: dict[str, object],
) -> tuple[list[dict[str, object]], int]:
    source_meta = _source_metadata(entry)
    tuples: set[tuple[str, str, str, str, str]] = set()
    skipped = 0
    try:
        with zipfile.ZipFile(path) as archive:
            info, _size = _open_zip_member(
                archive, str(entry["member"]), str(entry["name"])
            )
            with archive.open(info) as stream:
                bounded = _BoundedZipStream(stream, MAX_ARCHIVE_MEMBER_BYTES)
                with io.TextIOWrapper(
                    bounded, encoding="utf-8-sig", newline=""
                ) as text:
                    reader = csv.reader(text)
                    header = _read_csv_header(reader)
                    indexes = _column_indexes(
                        header, EFSA_REQUIRED_COLUMNS, "EFSA CSV"
                    )
                    for row in reader:
                        if not row:
                            continue
                        def cell(column: str) -> str:
                            idx = indexes[column]
                            return row[idx] if idx < len(row) else ""
                        raw_token = cell("paramCode.base.param")
                        if raw_token.strip() == "":
                            skipped += 1
                            continue
                        tuples.add((
                            raw_token,
                            cell("resType"),
                            cell("resUnit"),
                            cell("sampMatType"),
                            cell("paramType"),
                        ))
    except TermsBuildError:
        raise
    except (zipfile.BadZipFile, OSError, UnicodeDecodeError, csv.Error) as error:
        raise TermsBuildError(
            f"EFSA archive {entry['name']!r} could not be read: {error}"
        ) from error
    rows = [
        _make_term_row(
            "efsa_pesticides",
            source_meta,
            source_field="paramCode.base.param",
            source_field_index=None,
            role="reported_parameter_code",
            raw_token=raw_token,
            raw_qualifier_label=qualifier,
            raw_unit_label=unit,
            raw_matrix_label=matrix,
            raw_context_label=context,
        )
        for raw_token, qualifier, unit, matrix, context in sorted(tuples)
    ]
    return rows, skipped


def _extract_eea(
    path: Path,
    entry: dict[str, object],
    work_dir: Path,
) -> tuple[list[dict[str, object]], int]:
    import duckdb

    source_meta = _source_metadata(entry)
    member = str(entry["member"])
    extracted = work_dir / "eea_e1a_data.parquet"
    try:
        with zipfile.ZipFile(path) as archive:
            info, _size = _open_zip_member(archive, member, str(entry["name"]))
            flags = (
                os.O_WRONLY
                | os.O_CREAT
                | os.O_EXCL
                | getattr(os, "O_NOFOLLOW", 0)
                | getattr(os, "O_CLOEXEC", 0)
            )
            descriptor = os.open(extracted, flags, 0o600)
            with os.fdopen(descriptor, "wb") as file:
                with archive.open(info) as stream:
                    bounded = _BoundedZipStream(
                        stream, MAX_ARCHIVE_MEMBER_BYTES
                    )
                    while True:
                        chunk = bounded.read(_READ_CHUNK)
                        if not chunk:
                            break
                        file.write(chunk)
    except TermsBuildError:
        raise
    except (zipfile.BadZipFile, OSError, RuntimeError, EOFError) as error:
        raise TermsBuildError(
            f"EEA archive {entry['name']!r} could not be read: {error}"
        ) from error
    try:
        with duckdb.connect(":memory:", config={
            "autoload_known_extensions": "false",
            "autoinstall_known_extensions": "false",
            "threads": "1",
            "preserve_insertion_order": "true",
            "memory_limit": "512MB",
            "temp_directory": str(work_dir),
        }) as database:
            columns = [
                row[0]
                for row in database.execute(
                    f"DESCRIBE SELECT * FROM read_parquet("
                    f"{_sql_literal(str(extracted))})"
                ).fetchall()
            ]
            for required in EEA_REQUIRED_COLUMNS:
                if required not in columns:
                    raise TermsBuildError(
                        f"EEA parquet member lacks required column {required!r}"
                    )
            skipped = int(database.execute(
                "SELECT COUNT(*) FROM read_parquet("
                f"{_sql_literal(str(extracted))}) WHERE \"Pollutant\" IS NULL "
                "OR trim(CAST(\"Pollutant\" AS VARCHAR)) = ''"
            ).fetchone()[0])
            rows = database.execute(
                "SELECT DISTINCT CAST(\"Pollutant\" AS VARCHAR), "
                "CAST(\"Unit\" AS VARCHAR), CAST(\"AggType\" AS VARCHAR) "
                f"FROM read_parquet({_sql_literal(str(extracted))}) "
                "WHERE \"Pollutant\" IS NOT NULL "
                "AND trim(CAST(\"Pollutant\" AS VARCHAR)) <> ''"
            ).fetchall()
    except TermsBuildError:
        raise
    except Exception as error:
        raise TermsBuildError(
            f"EEA parquet member {member!r} could not be queried: {error}"
        ) from error
    tuples = {
        (
            str(raw_token),
            None if unit is None else str(unit),
            None if context is None else str(context),
        )
        for raw_token, unit, context in rows
        if raw_token is not None and str(raw_token).strip() != ""
    }

    def _eea_sort_key(item: tuple[str, str | None, str | None]):
        raw_token, unit, context = item
        return (
            raw_token,
            0 if unit is None else 1,
            "" if unit is None else unit,
            0 if context is None else 1,
            "" if context is None else context,
        )

    result = [
        _make_term_row(
            "eea_air_quality",
            source_meta,
            source_field="Pollutant",
            source_field_index=None,
            role="reported_parameter_code",
            raw_token=raw_token,
            raw_unit_label=unit,
            raw_context_label=context,
            raw_matrix_label=None,
            raw_qualifier_label=None,
            raw_related_label=None,
        )
        for raw_token, unit, context in sorted(tuples, key=_eea_sort_key)
    ]
    return result, skipped


def _extract_fvg(
    path: Path,
    entry: dict[str, object],
) -> tuple[list[dict[str, object]], int, int]:
    source_meta = _source_metadata(entry)
    parameters: set[tuple[str, str, str]] = set()
    cas_terms: set[tuple[str, str, str, str]] = set()
    blank_cas_rows = 0
    blank_param_rows = 0
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as file:
            reader = csv.reader(file)
            header = _read_csv_header(reader)
            indexes = _column_indexes(header, FVG_REQUIRED_COLUMNS, "FVG CSV")
            for row in reader:
                if not row:
                    continue
                def cell(column: str) -> str:
                    idx = indexes[column]
                    return row[idx] if idx < len(row) else ""
                parametro = cell("parametro")
                cas = cell("cas")
                unit = cell("um")
                matrix = cell("matrice")
                if parametro.strip() == "":
                    blank_param_rows += 1
                    continue
                parameters.add((parametro, unit, matrix))
                if cas.strip() == "":
                    blank_cas_rows += 1
                    continue
                cas_terms.add((cas, unit, matrix, parametro))
    except TermsBuildError:
        raise
    except (OSError, UnicodeDecodeError, csv.Error) as error:
        raise TermsBuildError(
            f"FVG CSV {entry['name']!r} could not be read: {error}"
        ) from error
    rows = [
        _make_term_row(
            "fvg_groundwater",
            source_meta,
            source_field="parametro",
            source_field_index=None,
            role="reported_parameter",
            raw_token=parametro,
            raw_unit_label=unit,
            raw_matrix_label=matrix,
            raw_qualifier_label=None,
            raw_context_label=None,
            raw_related_label=None,
        )
        for parametro, unit, matrix in sorted(parameters)
    ]
    rows.extend(
        _make_term_row(
            "fvg_groundwater",
            source_meta,
            source_field="cas",
            source_field_index=None,
            role="source_cas_claim",
            raw_token=cas,
            raw_unit_label=unit,
            raw_matrix_label=matrix,
            raw_qualifier_label=None,
            raw_context_label=None,
            raw_related_label=parametro,
        )
        for cas, unit, matrix, parametro in sorted(cas_terms)
    )
    return rows, blank_cas_rows, blank_param_rows


def _extract_arpav(
    path: Path,
    entry: dict[str, object],
) -> tuple[list[dict[str, object]], int]:
    source_meta = _source_metadata(entry)
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as file:
            reader = csv.reader(file)
            header = _read_csv_header(reader)
    except (OSError, UnicodeDecodeError, csv.Error) as error:
        raise TermsBuildError(
            f"ARPAV CSV {entry['name']!r} header could not be read: {error}"
        ) from error
    if len(header) < len(ARPAV_METADATA_HEADERS) or tuple(
        header[:len(ARPAV_METADATA_HEADERS)]
    ) != ARPAV_METADATA_HEADERS:
        raise TermsBuildError(
            "ARPAV CSV first 10 metadata headers do not match the documented header"
        )
    rows: list[dict[str, object]] = []
    blank_headers = 0
    for column_ordinal, header_text in enumerate(
        header[len(ARPAV_METADATA_HEADERS):],
        start=len(ARPAV_METADATA_HEADERS) + 1,
    ):
        if header_text.strip() == "":
            blank_headers += 1
            continue
        rows.append(_make_term_row(
            "arpav_river_pesticides",
            source_meta,
            source_field="column_header",
            source_field_index=column_ordinal,
            role="header_hint",
            raw_token=header_text,
            raw_unit_label=None,
            raw_matrix_label=None,
            raw_qualifier_label=None,
            raw_context_label=None,
            raw_related_label=None,
        ))
    return rows, blank_headers


def _sort_key(row: dict[str, object]) -> tuple[object, ...]:
    return (
        row["source_contract"],
        row["source_field_index"] if row["source_field_index"] is not None else 0,
        row["source_field"],
        row["role"],
        row["raw_token"],
        row["raw_unit_label"] or "",
        row["raw_matrix_label"] or "",
        row["raw_qualifier_label"] or "",
        row["raw_context_label"] or "",
        row["raw_related_label"] or "",
    )


def _write_duckdb_parquet(
    destination: Path,
    table_name: str,
    columns: tuple[tuple[str, str], ...],
    rows: list[dict[str, object]],
    work_dir: Path,
) -> None:
    import duckdb

    with duckdb.connect(":memory:", config={
        "autoload_known_extensions": "false",
        "autoinstall_known_extensions": "false",
        "threads": "1",
        "preserve_insertion_order": "true",
        "memory_limit": "1024MB",
        "temp_directory": str(work_dir),
    }) as database:
        definition = ", ".join(f"{name} {sql_type}" for name, sql_type in columns)
        database.execute(f"CREATE TABLE {table_name} ({definition})")
        projection = ", ".join(
            f"unnest(?::{sql_type}[])" for _name, sql_type in columns
        )
        for start in range(0, len(rows), 1024):
            batch = rows[start:start + 1024]
            values = [
                [row.get(name) for row in batch] for name, _sql_type in columns
            ]
            database.execute(
                f"INSERT INTO {table_name} SELECT {projection}", values
            )
        database.execute(
            f"COPY {table_name} TO {_sql_literal(str(destination))} (FORMAT PARQUET)"
        )


def _build_spec() -> BuildSpec:
    recipe = {
        Path(__file__).name: hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    }
    runtime = [
        f"python-{platform.python_version()}",
        f"duckdb-{version('duckdb')}",
    ]
    return BuildSpec(
        schema_version=SCHEMA_VERSION,
        recipe_version=RECIPE_VERSION,
        recipe_sha256=hashlib.sha256(canonical_json_bytes(recipe)).hexdigest(),
        runtime_version="+".join(runtime),
    )


def build_terms(
    inputs_root: str | Path,
    pin_path: str | Path,
    output_root: str | Path,
) -> BuildResult:
    """Verify the pinned term inputs and seal one immutable build."""
    inputs_path = Path(inputs_root)
    pin = Path(pin_path)
    root = _guard_output_root(inputs_path, pin, Path(output_root))
    document, entries, input_paths = _load_and_verify_inputs(inputs_path, pin)
    build_inputs = tuple(
        BuildInput(
            role=role,
            input_id=str(entries[role]["name"]),
            sha256=str(entries[role]["sha256"]),
        )
        for role in SOURCE_CONTRACTS
    )

    def write_entries(staging: Path) -> None:
        work_dir = Path(tempfile.mkdtemp(prefix=".terms-work-", dir=staging))
        try:
            efsa_rows, efsa_skipped = _extract_efsa(
                Path(input_paths["efsa_pesticides"]),
                entries["efsa_pesticides"],
            )
            eea_rows, eea_blank_pollutant = _extract_eea(
                Path(input_paths["eea_air_quality"]),
                entries["eea_air_quality"],
                work_dir,
            )
            fvg_rows, fvg_blank_cas, fvg_blank_param = _extract_fvg(
                Path(input_paths["fvg_groundwater"]),
                entries["fvg_groundwater"],
            )
            arpav_rows, arpav_blank_headers = _extract_arpav(
                Path(input_paths["arpav_river_pesticides"]),
                entries["arpav_river_pesticides"],
            )
            rows = efsa_rows + eea_rows + fvg_rows + arpav_rows
            rows.sort(key=_sort_key)
            if len({str(row["term_id"]) for row in rows}) != len(rows):
                raise TermsBuildError("term_id collision while building terms")
            skipped = {
                "arpav_blank_headers": arpav_blank_headers,
                "fvg_blank_cas_rows": fvg_blank_cas,
                "efsa_blank_param_rows": efsa_skipped,
                "eea_blank_pollutant_rows": eea_blank_pollutant,
                "fvg_blank_param_rows": fvg_blank_param,
            }
            cas_counts = {status: 0 for status in CAS_SYNTAX_STATUSES}
            for row in rows:
                cas_counts[str(row["cas_syntax_status"])] += 1
            sources = {
                role: _source_metadata(entries[role])
                for role in SOURCE_CONTRACTS
            }
            counts = {
                "schema_version": SCHEMA_VERSION,
                "pin": {
                    "ws1_commit": str(document["ws1_commit"]),
                    "ws2_commit": str(document["ws2_commit"]),
                },
                "sources": sources,
                "terms": {
                    "total_rows": len(rows),
                    "by_source_contract": dict(sorted(Counter(
                        str(row["source_contract"]) for row in rows
                    ).items())),
                    "by_role": dict(sorted(Counter(
                        str(row["role"]) for row in rows
                    ).items())),
                    "by_domain": dict(sorted(Counter(
                        str(row["domain"]) for row in rows
                    ).items())),
                    "by_matrix": dict(sorted(Counter(
                        str(row["matrix"]) for row in rows
                    ).items())),
                    "by_source_field": dict(sorted(Counter(
                        str(row["source_field"]) for row in rows
                    ).items())),
                },
                "cas_syntax_counts": cas_counts,
                "skipped": skipped,
                "mapping_summary": {
                    "mapping_status": MAPPING_STATUS,
                    "approved_relationships": 0,
                    "candidate_identities": 0,
                    "measurement_comparability": MEASUREMENT_COMPARABILITY,
                },
                "documented_vocabularies": {
                    "eea_e1a": {
                        "status": "labels_attached",
                        "source": "EEA Air Quality pollutant vocabulary "
                                  "(EEA download API /Pollutant; "
                                  "Eionet DD aq/pollutant)",
                        "label_count": len(EEA_POLLUTANT_VOCABULARY),
                        "caveat": "Source vocabulary labels only; not approved "
                                  "identity; labels/URIs come from official EEA "
                                  "download API and archived Eionet DD captures; "
                                  "live DD returned 503 at research time; "
                                  "release/edition mapping unverified.",
                    },
                    "efsa_ssd2": {
                        "status": "no_catalogue_acquired",
                        "note": "Official EFSA SSD2 catalogues available on "
                                "Zenodo 779880/v10 but not acquired/"
                                "release-matched",
                    },
                    "fvg_groundwater": {
                        "status": "no_official_dictionary",
                    },
                    "arpav_river_pesticides": {
                        "status": "no_official_dictionary",
                    },
                },
            }
            _write_duckdb_parquet(
                staging / ARTIFACT_TERMS,
                "terms",
                TERM_COLUMNS,
                rows,
                work_dir,
            )
            (staging / ARTIFACT_COUNTS).write_bytes(canonical_json_bytes(counts))
        finally:
            shutil.rmtree(work_dir, ignore_errors=True)

    return build_bundle(root, _build_spec(), build_inputs, write_entries)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build the internal source-term lexical discovery slice from pinned inputs."
    )
    parser.add_argument("--inputs", required=True, type=Path)
    parser.add_argument("--pin", required=True, type=Path)
    parser.add_argument("--output-root", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        result = build_terms(args.inputs, args.pin, args.output_root)
    except (TermsBuildError, ValueError, OSError, KeyError, TypeError) as exc:
        print(f"edh.terms_build: {exc}", file=sys.stderr)
        return 2
    sys.stdout.write(json.dumps({
        "version_id": result.version_id,
        "version_dir": str(result.version_dir),
        "reused": result.reused,
    }, ensure_ascii=False, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
