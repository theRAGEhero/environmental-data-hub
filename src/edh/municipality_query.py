"""Read-only query layer over one sealed internal municipality bundle.

The sealed version directory is verified before any Parquet file is read:
manifest schema and exact artifact set, regular non-symlink artifacts with
matching byte size and SHA-256, and a resolved path outside the operator
acquisition archive. Queries use an in-memory DuckDB connection with extension
autoloading disabled and only issue SELECT statements against the verified
files. Nothing is written.

This is an internal projection only. Publication remains withheld, the three
source vintages stay separate, lexical code relationships are unverified
candidates, referral and aggregate values are not attributed to municipalities,
and unreviewed methodology decisions are never treated as approved.
"""

from __future__ import annotations

import base64
import binascii
import errno
import hashlib
import json
import math
import os
import re
import stat
import struct
import unicodedata
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

import yaml


SCHEMA_VERSION = 1
INTERNAL_VISIBILITY = "internal_only"
PUBLICATION_STATE = "withheld"
BOUNDARY_VINTAGE = "2026-01-01"
WASTE_SOURCE_VINTAGE = "2024"
CRS_EPSG = 32632
PREVIEW_COORDINATE_ROUNDING_METRES = 0.1

DATASET_IDS = {
    "boundary": "istat-limiti-amministrativi-2026-generalizzati",
    "land": "ispra-consumo-suolo-2026-dati-principali",
    "waste": "ispra-catasto-rifiuti-urbani-comunale-2024",
}

ARTIFACT_BOUNDARIES = "boundaries.parquet"
ARTIFACT_LAND = "land.parquet"
ARTIFACT_WASTE = "waste.parquet"
ARTIFACT_COUNTS = "counts.json"
MANIFEST_NAME = "manifest.json"
EXPECTED_ARTIFACT_NAMES = frozenset({
    ARTIFACT_BOUNDARIES,
    ARTIFACT_LAND,
    ARTIFACT_WASTE,
    ARTIFACT_COUNTS,
})
EXPECTED_BUNDLE_ENTRIES = EXPECTED_ARTIFACT_NAMES | {MANIFEST_NAME}

KNOWN_INPUT_FILENAMES = {
    "boundary": "Limiti01012026_g.zip",
    "land": "consumo_suolo_2026_dati_principali-1.xlsx",
    "waste": "ISPRA_RUComunali_2024.csv",
}
FALLBACK_SNAPSHOT_IDS = {
    "boundary": "7d16fff216140083825a78f109b853c9b4263c7f400b68e154b12d454db5dc2d",
    "land": "ac0a468cea31e2623fe0d3b02f0c2a32ef9529ef1a7130db7653a1fa104d6c6f",
    "waste": "63099d12cfbe13da01bdb1ae14af4990b161e6086499af00b0750c16c423409f",
}
PROVENANCE_META = (
    ("boundary", "ISTAT", BOUNDARY_VINTAGE),
    ("land", "ISPRA/SNPA", "2025"),
    ("waste", "ISPRA", WASTE_SOURCE_VINTAGE),
)

COORDINATE_NOTE = (
    "Coordinate native EPSG:32632 (metri), non riproiettate; "
    "anteprima di visualizzazione con arrotondamento a 0,1 m."
)

LIMITATIONS = (
    "Anteprima interna (internal_only): pubblicazione ritenuta (withheld); "
    "nessun contenuto è approvato per il rilascio pubblico.",
    "I vintages restano separati: confini 2026-01-01, consumo di suolo 2025 "
    "e rifiuti urbani 2024 non vengono convertiti né retrodatati.",
    "I collegamenti tra codici comunali e righe di consumo di suolo o rifiuti "
    "sono candidati lessicali non verificati e non approvati; non stabiliscono "
    "identità territoriale né equivalenza storica.",
    "Nessun valore di righe aggregate o di rimando (referral) viene attribuito "
    "a un comune; i valori referral restano ritenuti.",
    "Celle mancanti, vuote o non interpretabili restano distinte dal valore "
    "numerico zero.",
    "La completezza della fonte non è verificata; i conteggi descrivono solo "
    "le righe presenti nel bundle sigillato.",
    "Le decisioni metodologiche su vintage e ambiti di rendicontazione sono in "
    "attesa di revisione umana; nessuna approvazione è dedotta.",
)

LAND_RELATIONSHIP_NOTE = (
    "Corrispondenza lessicale con il codice sorgente riempito a sinistra con "
    "zeri fino a sei cifre; relazione candidata non verificata e non approvata."
)
LAND_NO_ROW_NOTE = (
    "Nessuna riga di consumo di suolo nel bundle sigillato per questo comune; "
    "nessuna relazione stabilita."
)
WASTE_RELATIONSHIP_NOTE = (
    "Corrispondenza lessicale per suffisso del codice sorgente; relazione "
    "candidata non verificata e non approvata."
)
WASTE_NO_ROW_NOTE = (
    "Nessuna riga diretta o di rimando nel bundle sigillato per questo comune; "
    "nessuna relazione stabilita."
)

MAX_MANIFEST_BYTES = 1024 * 1024
MAX_ARTIFACT_BYTES = 512 * 1024 * 1024
MAX_TOTAL_ARTIFACT_BYTES = 2 * 1024 * 1024 * 1024
MAX_COUNTS_CAPTURE_BYTES = 8 * 1024 * 1024
MAX_WKB_RINGS = 100_000
MAX_WKB_POINTS = 2_000_000
MAX_QUERY_CHARS = 200
MAX_CURSOR_CHARS = 8192
MAX_CURSOR_OFFSET = 1_000_000
CURSOR_VERSION = 1
_DASH_TOKENS = frozenset({"-", "\u2013", "\u2014", "\u2212"})
_PLACEHOLDER_TOKENS = frozenset({
    "n.d.", "n.d", "nd", "n/d", "n.a.", "na", "n/a", "n.dato",
})

_SAFE_NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._-]{0,127}")
_SHA256 = re.compile(r"[0-9a-f]{64}")
_CODE = re.compile(r"[0-9]{6}")
_CURSOR_TEXT = re.compile(r"[A-Za-z0-9_-]+")
_OPEN_FLAGS = (
    os.O_RDONLY
    | os.O_NOFOLLOW
    | getattr(os, "O_NONBLOCK", 0)
    | getattr(os, "O_CLOEXEC", 0)
)
_READ_CHUNK = 1024 * 1024


class MunicipalityQueryError(ValueError):
    """An explicit contract or validation failure in the municipal query layer."""

    def __init__(self, message: str, *, code: str = "municipality_query_error"):
        super().__init__(message)
        self.code = code


class _WkbError(ValueError):
    """A bounded WKB preview parser failure carrying a stable reason."""

    def __init__(self, reason: str, message: str | None = None):
        super().__init__(message or reason)
        self.reason = reason


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise ValueError(f"unsupported JSON constant {value!r}")


def _sql_literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _is_safe_name(value: object) -> bool:
    return isinstance(value, str) and _SAFE_NAME.fullmatch(value) is not None


def _is_sha256(value: object) -> bool:
    return isinstance(value, str) and _SHA256.fullmatch(value) is not None


def _normalize_text(value: object) -> str:
    if value is None:
        return ""
    decomposed = unicodedata.normalize("NFKD", str(value))
    stripped = "".join(
        char for char in decomposed if not unicodedata.combining(char)
    )
    return stripped.casefold()


def _round_preview(value: float) -> float:
    rounded = round(float(value), 1)
    if rounded == 0:
        return 0.0
    return rounded


def _parse_wkb(data: object) -> tuple[list[list[list[float]]], dict[str, float]]:
    """Parse a Polygon/MultiPolygon WKB BLOB into flattened 2D preview rings.

    Supports little and big endian, ISO Z/M/ZM type offsets and EWKB Z/M/SRID
    flags. Z and M ordinates are read and discarded; preview rings are 2D.
    Point and ring counts are bounded by remaining bytes and hard caps.
    """
    if isinstance(data, memoryview):
        raw = data.tobytes()
    elif isinstance(data, (bytes, bytearray)):
        raw = bytes(data)
    else:
        raise _WkbError("wkb_not_bytes")
    if not raw:
        raise _WkbError("malformed_wkb", "empty WKB")

    position = 0
    total_points = 0
    rings: list[list[list[float]]] = []
    min_x = math.inf
    min_y = math.inf
    max_x = -math.inf
    max_y = -math.inf

    def need(count: int) -> None:
        if count < 0 or position + count > len(raw):
            raise _WkbError("malformed_wkb", "truncated WKB")

    def read_u8() -> int:
        nonlocal position
        need(1)
        value = raw[position]
        position += 1
        return value

    def read_u32(order: str) -> int:
        nonlocal position
        need(4)
        value = struct.unpack_from(order + "I", raw, position)[0]
        position += 4
        return value

    def read_double(order: str) -> float:
        nonlocal position
        need(8)
        value = struct.unpack_from(order + "d", raw, position)[0]
        position += 8
        if not math.isfinite(value):
            raise _WkbError("wkb_non_finite_coordinate")
        return value

    def read_header() -> tuple[str, int, int, bool, bool]:
        nonlocal position
        byte_order = read_u8()
        if byte_order == 0:
            order = ">"
        elif byte_order == 1:
            order = "<"
        else:
            raise _WkbError("wkb_invalid_byte_order")
        raw_type = read_u32(order)
        has_z = False
        has_m = False
        has_srid = False
        if raw_type & 0x80000000:
            has_z = True
            raw_type &= ~0x80000000
        if raw_type & 0x40000000:
            has_m = True
            raw_type &= ~0x40000000
        if raw_type & 0x20000000:
            has_srid = True
            raw_type &= ~0x20000000
        if raw_type >= 3000:
            has_z = True
            has_m = True
            base = raw_type - 3000
        elif raw_type >= 2000:
            has_m = True
            base = raw_type - 2000
        elif raw_type >= 1000:
            has_z = True
            base = raw_type - 1000
        else:
            base = raw_type
        if has_srid:
            srid = read_u32(order)
            if srid != CRS_EPSG:
                raise _WkbError("wkb_srid_mismatch")
        dimensions = 2 + int(has_z) + int(has_m)
        return order, base, dimensions, has_z, has_m

    def parse_polygon_body(order: str, dimensions: int) -> None:
        nonlocal position, total_points, min_x, min_y, max_x, max_y
        point_bytes = dimensions * 8
        ring_count = read_u32(order)
        if ring_count == 0:
            raise _WkbError("malformed_wkb", "empty polygon")
        if ring_count > MAX_WKB_RINGS:
            raise _WkbError("wkb_ring_count_out_of_range")
        need(ring_count * 4)
        for _ in range(ring_count):
            point_count = read_u32(order)
            if point_count == 0:
                raise _WkbError("malformed_wkb", "empty linear ring")
            if point_count > MAX_WKB_POINTS:
                raise _WkbError("wkb_point_count_out_of_range")
            total_points += point_count
            if total_points > MAX_WKB_POINTS:
                raise _WkbError("wkb_point_count_out_of_range")
            if point_count * point_bytes > len(raw) - position:
                raise _WkbError("malformed_wkb", "ring exceeds remaining WKB")
            ring: list[list[float]] = []
            for _ in range(point_count):
                x = read_double(order)
                y = read_double(order)
                for _ in range(dimensions - 2):
                    read_double(order)
                if x < min_x:
                    min_x = x
                if y < min_y:
                    min_y = y
                if x > max_x:
                    max_x = x
                if y > max_y:
                    max_y = y
                ring.append([x, y])
            rings.append(ring)

    order, base, dimensions, _has_z, _has_m = read_header()
    if base not in (3, 6):
        raise _WkbError("unsupported_wkb_geometry_type")
    if base == 3:
        parse_polygon_body(order, dimensions)
    else:
        polygon_count = read_u32(order)
        if polygon_count == 0:
            raise _WkbError("malformed_wkb", "empty multipolygon")
        if polygon_count > MAX_WKB_RINGS:
            raise _WkbError("wkb_polygon_count_out_of_range")
        need(polygon_count * 9)
        for _ in range(polygon_count):
            member_order, member_base, member_dimensions, _z, _m = read_header()
            if member_base != 3:
                raise _WkbError("malformed_wkb", "multipolygon member is not polygon")
            parse_polygon_body(member_order, member_dimensions)

    if position != len(raw):
        raise _WkbError("malformed_wkb", "trailing bytes after WKB geometry")
    if not rings or total_points == 0:
        raise _WkbError("malformed_wkb", "geometry has no coordinates")
    bounds = {
        "min_x": float(min_x),
        "min_y": float(min_y),
        "max_x": float(max_x),
        "max_y": float(max_y),
    }
    return rings, bounds


class MunicipalityQuery:
    """Verified, read-only query facade for one sealed municipality bundle."""

    def __init__(
        self,
        version_dir: str | Path,
        *,
        methodology_path: str | Path | None = None,
    ):
        raw_path = Path(version_dir)
        resolved = raw_path.resolve(strict=False)
        parts = resolved.parts
        if "environmental-data-storage" in parts:
            raise MunicipalityQueryError(
                "bundle path must not be inside the environmental-data-storage archive",
                code="forbidden_path",
            )
        for index, part in enumerate(parts):
            if part == "raw" and "environmental-data-storage" in parts[:index]:
                raise MunicipalityQueryError(
                    "bundle path must not be inside the raw acquisition archive",
                    code="forbidden_path",
                )
        release_name = resolved.name
        if not _is_safe_name(release_name):
            raise MunicipalityQueryError(
                "bundle release directory basename must be a safe URL identifier",
                code="invalid_bundle",
            )
        try:
            if not resolved.is_dir():
                raise MunicipalityQueryError(
                    "bundle directory is missing or is not a directory",
                    code="invalid_bundle",
                )
            entries = set(os.listdir(resolved))
        except MunicipalityQueryError:
            raise
        except OSError as error:
            raise MunicipalityQueryError(
                f"bundle directory cannot be read: {error.strerror or error}",
                code="invalid_bundle",
            ) from error
        missing_entries = sorted(EXPECTED_BUNDLE_ENTRIES - entries)
        extra_entries = sorted(entries - EXPECTED_BUNDLE_ENTRIES)
        if missing_entries or extra_entries:
            details = []
            if missing_entries:
                details.append("missing " + ", ".join(repr(n) for n in missing_entries))
            if extra_entries:
                details.append("unexpected " + ", ".join(repr(n) for n in extra_entries))
            raise MunicipalityQueryError(
                "bundle directory entries do not match the sealed layout ("
                + "; ".join(details) + ")",
                code="invalid_bundle",
            )

        self._version_dir = resolved
        self.product_release = release_name
        self.boundary_vintage = BOUNDARY_VINTAGE

        manifest_bytes = self._read_regular_file(
            resolved / MANIFEST_NAME,
            MANIFEST_NAME,
            MAX_MANIFEST_BYTES,
            missing_message="bundle manifest.json is missing",
            invalid_code="invalid_manifest",
        )
        manifest = self._parse_manifest(manifest_bytes)
        self._manifest = manifest
        self._input_ids = self._validate_inputs(manifest.get("inputs"))
        artifacts = self._validate_artifacts(manifest.get("artifacts"))

        self._artifact_paths: dict[str, Path] = {}
        counts_bytes: bytes | None = None
        total_bytes = 0
        for name in sorted(EXPECTED_ARTIFACT_NAMES):
            entry = artifacts[name]
            size = entry["bytes"]
            total_bytes += size
            if total_bytes > MAX_TOTAL_ARTIFACT_BYTES:
                raise MunicipalityQueryError(
                    "bundle artifacts exceed the total byte limit",
                    code="invalid_bundle",
                )
            path = resolved / name
            captured = self._verify_artifact(
                path,
                name,
                size,
                entry["sha256"],
                capture=(name == ARTIFACT_COUNTS and size <= MAX_COUNTS_CAPTURE_BYTES),
            )
            self._artifact_paths[name] = path
            if captured is not None:
                counts_bytes = captured
        self._counts = self._parse_counts(counts_bytes)
        self._validate_semantic_contract()
        self._snapshot_ids = self._load_snapshot_ids()

        if methodology_path is None:
            repo_root = Path(__file__).resolve().parents[2]
            self._methodology_path = repo_root / "decisions" / "methodology.yaml"
        else:
            self._methodology_path = Path(methodology_path)

    # ------------------------------------------------------------------
    # Input verification helpers
    # ------------------------------------------------------------------
    def _read_regular_file(
        self,
        path: Path,
        label: str,
        max_bytes: int,
        *,
        missing_message: str,
        invalid_code: str,
    ) -> bytes:
        try:
            descriptor = os.open(path, _OPEN_FLAGS)
        except FileNotFoundError as error:
            raise MunicipalityQueryError(
                missing_message, code=invalid_code
            ) from error
        except OSError as error:
            if error.errno == errno.ELOOP:
                raise MunicipalityQueryError(
                    f"{label} is a symlink and is not accepted",
                    code=invalid_code,
                ) from error
            raise MunicipalityQueryError(
                f"{label} cannot be opened: {error.strerror or error}",
                code=invalid_code,
            ) from error
        try:
            info = os.fstat(descriptor)
            if not stat.S_ISREG(info.st_mode):
                raise MunicipalityQueryError(
                    f"{label} is not a regular file", code=invalid_code
                )
            if info.st_size > max_bytes:
                raise MunicipalityQueryError(
                    f"{label} exceeds the {max_bytes}-byte limit",
                    code=invalid_code,
                )
            with os.fdopen(descriptor, "rb", closefd=False) as file:
                data = file.read(max_bytes + 1)
            after = os.fstat(descriptor)
        except MunicipalityQueryError:
            raise
        except OSError as error:
            raise MunicipalityQueryError(
                f"{label} cannot be read: {error.strerror or error}",
                code=invalid_code,
            ) from error
        finally:
            os.close(descriptor)
        if (
            len(data) != info.st_size
            or after.st_size != info.st_size
            or after.st_mtime_ns != info.st_mtime_ns
            or after.st_ino != info.st_ino
        ):
            raise MunicipalityQueryError(
                f"{label} changed while being read", code=invalid_code
            )
        if len(data) > max_bytes:
            raise MunicipalityQueryError(
                f"{label} exceeds the {max_bytes}-byte limit", code=invalid_code
            )
        return data

    def _parse_manifest(self, raw: bytes) -> dict[str, Any]:
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as error:
            raise MunicipalityQueryError(
                "bundle manifest.json is not valid UTF-8", code="invalid_manifest"
            ) from error
        try:
            document = json.loads(
                text,
                object_pairs_hook=_unique_object,
                parse_constant=_reject_constant,
            )
        except (json.JSONDecodeError, ValueError) as error:
            raise MunicipalityQueryError(
                f"bundle manifest.json is not valid JSON: {error}",
                code="invalid_manifest",
            ) from error
        if not isinstance(document, dict):
            raise MunicipalityQueryError(
                "bundle manifest.json must be a JSON object", code="invalid_manifest"
            )
        required = (
            "schema_version",
            "manifest_version",
            "recipe_version",
            "recipe_sha256",
            "runtime_version",
            "inputs",
            "artifacts",
        )
        missing = [key for key in required if key not in document]
        if missing:
            raise MunicipalityQueryError(
                "bundle manifest.json is missing required keys: "
                + ", ".join(sorted(missing)),
                code="invalid_manifest",
            )
        if (
            type(document["schema_version"]) is not int
            or document["schema_version"] != 1
        ):
            raise MunicipalityQueryError(
                "bundle manifest schema_version must be 1",
                code="invalid_manifest",
            )
        if (
            type(document["manifest_version"]) is not int
            or document["manifest_version"] < 1
        ):
            raise MunicipalityQueryError(
                "bundle manifest_version must be a positive integer",
                code="invalid_manifest",
            )
        for key in ("recipe_version", "runtime_version"):
            value = document[key]
            if not isinstance(value, str) or not value.strip():
                raise MunicipalityQueryError(
                    f"bundle manifest {key} must be a non-empty string",
                    code="invalid_manifest",
                )
        if not _is_sha256(document["recipe_sha256"]):
            raise MunicipalityQueryError(
                "bundle manifest recipe_sha256 must be 64 lowercase hex characters",
                code="invalid_manifest",
            )
        return document

    def _validate_inputs(self, inputs: object) -> dict[str, str]:
        if not isinstance(inputs, list):
            raise MunicipalityQueryError(
                "bundle manifest inputs must be a list", code="invalid_manifest"
            )
        mapping: dict[str, str] = {}
        seen: set[tuple[str, str]] = set()
        for index, entry in enumerate(inputs):
            if not isinstance(entry, dict):
                raise MunicipalityQueryError(
                    f"bundle manifest inputs[{index}] must be an object",
                    code="invalid_manifest",
                )
            for key in ("id", "role", "sha256"):
                if key not in entry:
                    raise MunicipalityQueryError(
                        f"bundle manifest inputs[{index}] lacks {key}",
                        code="invalid_manifest",
                    )
            input_id = entry["id"]
            role = entry["role"]
            if not _is_safe_name(input_id):
                raise MunicipalityQueryError(
                    f"bundle manifest inputs[{index}] id must be a safe basename",
                    code="invalid_manifest",
                )
            if not _is_safe_name(role):
                raise MunicipalityQueryError(
                    f"bundle manifest inputs[{index}] role must be a safe identifier",
                    code="invalid_manifest",
                )
            if not _is_sha256(entry["sha256"]):
                raise MunicipalityQueryError(
                    f"bundle manifest inputs[{index}] sha256 is invalid",
                    code="invalid_manifest",
                )
            key = (role, input_id)
            if key in seen:
                raise MunicipalityQueryError(
                    f"bundle manifest contains duplicate input {role!r}/{input_id!r}",
                    code="invalid_manifest",
                )
            seen.add(key)
            if role not in mapping or input_id < mapping[role]:
                mapping[role] = input_id
        return mapping

    def _validate_artifacts(self, artifacts: object) -> dict[str, dict[str, Any]]:
        if not isinstance(artifacts, list) or not artifacts:
            raise MunicipalityQueryError(
                "bundle manifest artifacts must be a non-empty list",
                code="invalid_manifest",
            )
        validated: dict[str, dict[str, Any]] = {}
        for index, entry in enumerate(artifacts):
            if not isinstance(entry, dict):
                raise MunicipalityQueryError(
                    f"bundle manifest artifacts[{index}] must be an object",
                    code="invalid_manifest",
                )
            for key in ("name", "bytes", "sha256"):
                if key not in entry:
                    raise MunicipalityQueryError(
                        f"bundle manifest artifacts[{index}] lacks {key}",
                        code="invalid_manifest",
                    )
            name = entry["name"]
            if not _is_safe_name(name):
                raise MunicipalityQueryError(
                    f"bundle manifest artifact name {name!r} is unsafe",
                    code="unsafe_artifact_name",
                )
            if name == MANIFEST_NAME:
                raise MunicipalityQueryError(
                    "bundle manifest.json cannot be listed as an artifact",
                    code="invalid_artifact_set",
                )
            if name in validated:
                raise MunicipalityQueryError(
                    f"bundle manifest contains duplicate artifact {name!r}",
                    code="duplicate_artifact",
                )
            size = entry["bytes"]
            if type(size) is not int or size < 0:
                raise MunicipalityQueryError(
                    f"bundle manifest artifact {name!r} bytes must be a non-negative integer",
                    code="invalid_manifest",
                )
            if size > MAX_ARTIFACT_BYTES:
                raise MunicipalityQueryError(
                    f"bundle artifact {name!r} exceeds the per-artifact byte limit",
                    code="invalid_bundle",
                )
            if not _is_sha256(entry["sha256"]):
                raise MunicipalityQueryError(
                    f"bundle manifest artifact {name!r} sha256 is invalid",
                    code="invalid_manifest",
                )
            validated[name] = {
                "name": name,
                "bytes": size,
                "sha256": entry["sha256"],
            }
        actual = set(validated)
        if actual != EXPECTED_ARTIFACT_NAMES:
            missing = sorted(EXPECTED_ARTIFACT_NAMES - actual)
            unexpected = sorted(actual - EXPECTED_ARTIFACT_NAMES)
            details = []
            if missing:
                details.append("missing " + ", ".join(repr(n) for n in missing))
            if unexpected:
                details.append("unexpected " + ", ".join(repr(n) for n in unexpected))
            raise MunicipalityQueryError(
                "bundle manifest artifact set does not match the sealed contract ("
                + "; ".join(details) + ")",
                code="invalid_artifact_set",
            )
        return validated

    def _verify_artifact(
        self,
        path: Path,
        name: str,
        expected_size: int,
        expected_sha: str,
        *,
        capture: bool,
    ) -> bytes | None:
        try:
            descriptor = os.open(path, _OPEN_FLAGS)
        except FileNotFoundError as error:
            raise MunicipalityQueryError(
                f"bundle artifact {name!r} is missing", code="missing_artifact"
            ) from error
        except OSError as error:
            if error.errno == errno.ELOOP:
                raise MunicipalityQueryError(
                    f"bundle artifact {name!r} is a symlink and is not accepted",
                    code="symlink_artifact",
                ) from error
            raise MunicipalityQueryError(
                f"bundle artifact {name!r} cannot be opened: "
                f"{error.strerror or error}",
                code="invalid_bundle",
            ) from error
        captured: list[bytes] | None = [] if capture else None
        try:
            info = os.fstat(descriptor)
            if not stat.S_ISREG(info.st_mode):
                raise MunicipalityQueryError(
                    f"bundle artifact {name!r} is not a regular file",
                    code="invalid_artifact",
                )
            if info.st_size != expected_size:
                raise MunicipalityQueryError(
                    f"bundle artifact {name!r} size mismatch: manifest records "
                    f"{expected_size:,} bytes but file has {info.st_size:,} bytes",
                    code="artifact_mismatch",
                )
            hasher = hashlib.sha256()
            read = 0
            with os.fdopen(descriptor, "rb", closefd=False) as file:
                while True:
                    chunk = file.read(_READ_CHUNK)
                    if not chunk:
                        break
                    read += len(chunk)
                    if read > expected_size or read > MAX_ARTIFACT_BYTES:
                        raise MunicipalityQueryError(
                            f"bundle artifact {name!r} exceeds its declared bounds",
                            code="artifact_mismatch",
                        )
                    hasher.update(chunk)
                    if captured is not None:
                        captured.append(chunk)
            after = os.fstat(descriptor)
        except MunicipalityQueryError:
            raise
        except OSError as error:
            raise MunicipalityQueryError(
                f"bundle artifact {name!r} cannot be read: {error.strerror or error}",
                code="invalid_bundle",
            ) from error
        finally:
            os.close(descriptor)
        if (
            read != expected_size
            or after.st_size != expected_size
            or after.st_mtime_ns != info.st_mtime_ns
            or after.st_ino != info.st_ino
        ):
            raise MunicipalityQueryError(
                f"bundle artifact {name!r} changed while being verified",
                code="artifact_mismatch",
            )
        if hasher.hexdigest() != expected_sha:
            raise MunicipalityQueryError(
                f"bundle artifact {name!r} SHA-256 checksum mismatch",
                code="artifact_mismatch",
            )
        if captured is None:
            return None
        return b"".join(captured)

    def _parse_counts(self, raw: bytes | None) -> dict[str, Any] | None:
        if raw is None:
            return None
        try:
            document = json.loads(
                raw.decode("utf-8"),
                object_pairs_hook=_unique_object,
                parse_constant=_reject_constant,
            )
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError):
            return None
        return document if isinstance(document, dict) else None

    @contextmanager
    def _connect(self) -> Iterator[Any]:
        import duckdb

        base_config = {
            "autoload_known_extensions": "false",
            "autoinstall_known_extensions": "false",
            "threads": "1",
            "preserve_insertion_order": "true",
            "memory_limit": "512MB",
        }
        try:
            database = duckdb.connect(
                ":memory:",
                config={**base_config, "enable_geoparquet_conversion": "false"},
            )
        except Exception:
            database = duckdb.connect(":memory:", config=base_config)
        try:
            try:
                database.execute("SET enable_geoparquet_conversion=false")
            except Exception:
                pass
            yield database
        finally:
            database.close()

    def _fetch_dicts(
        self, database: Any, sql: str, params: list[object] | tuple[object, ...] = ()
    ) -> list[dict[str, Any]]:
        cursor = database.execute(sql, params)
        columns = [description[0] for description in cursor.description]
        return [
            dict(zip(columns, row, strict=True))
            for row in cursor.fetchall()
        ]

    def _parquet(self, name: str) -> str:
        return f"read_parquet({_sql_literal(str(self._artifact_paths[name]))})"

    def _validate_semantic_contract(self) -> None:
        try:
            with self._connect() as database:
                boundary_total = database.execute(
                    f"SELECT COUNT(*) FROM {self._parquet(ARTIFACT_BOUNDARIES)}"
                ).fetchone()[0]
                if boundary_total:
                    bad_vintage = database.execute(
                        f"SELECT COUNT(*) FROM {self._parquet(ARTIFACT_BOUNDARIES)} "
                        "WHERE boundary_vintage IS NULL OR boundary_vintage <> ?",
                        [BOUNDARY_VINTAGE],
                    ).fetchone()[0]
                    if bad_vintage:
                        raise MunicipalityQueryError(
                            "boundary artifact contains mixed or unexpected "
                            "boundary_vintage values",
                            code="invalid_bundle",
                        )
                    duplicate = database.execute(
                        f"SELECT 1 FROM {self._parquet(ARTIFACT_BOUNDARIES)} "
                        "GROUP BY pro_com_t HAVING COUNT(*) > 1 LIMIT 1"
                    ).fetchone()
                    if duplicate is not None:
                        raise MunicipalityQueryError(
                            "boundary artifact contains duplicate pro_com_t values",
                            code="invalid_bundle",
                        )
                land_duplicate = database.execute(
                    f"SELECT 1 FROM {self._parquet(ARTIFACT_LAND)} "
                    "WHERE pro_com IS NOT NULL AND trim(pro_com) <> '' "
                    "GROUP BY lpad(pro_com, 6, '0') "
                    "HAVING COUNT(*) > 1 LIMIT 1"
                ).fetchone()
                if land_duplicate is not None:
                    raise MunicipalityQueryError(
                        "land artifact contains duplicate padded municipality codes",
                        code="invalid_bundle",
                    )
                waste_total = database.execute(
                    f"SELECT COUNT(*) FROM {self._parquet(ARTIFACT_WASTE)}"
                ).fetchone()[0]
                if waste_total:
                    bad_vintage = database.execute(
                        f"SELECT COUNT(*) FROM {self._parquet(ARTIFACT_WASTE)} "
                        "WHERE source_vintage IS NULL OR source_vintage <> ?",
                        [WASTE_SOURCE_VINTAGE],
                    ).fetchone()[0]
                    if bad_vintage:
                        raise MunicipalityQueryError(
                            "waste artifact contains mixed or unexpected "
                            "source_vintage values",
                            code="invalid_bundle",
                        )
        except MunicipalityQueryError:
            raise
        except Exception as error:
            raise MunicipalityQueryError(
                "bundle Parquet artifacts could not be validated",
                code="invalid_bundle",
            ) from error

    def _load_snapshot_ids(self) -> dict[str, str]:
        result: dict[str, str] = {}
        try:
            with self._connect() as database:
                for role, artifact in (
                    ("boundary", ARTIFACT_BOUNDARIES),
                    ("land", ARTIFACT_LAND),
                    ("waste", ARTIFACT_WASTE),
                ):
                    rows = database.execute(
                        f"SELECT DISTINCT snapshot_id FROM {self._parquet(artifact)} "
                        "WHERE snapshot_id IS NOT NULL ORDER BY 1"
                    ).fetchall()
                    values = [str(row[0]) for row in rows if row[0] is not None]
                    if values:
                        result[role] = values[0]
        except Exception as error:
            raise MunicipalityQueryError(
                "bundle Parquet artifacts could not be read",
                code="invalid_bundle",
            ) from error
        for role in ("boundary", "land", "waste"):
            if role in result:
                continue
            value = None
            if self._counts is not None:
                section = self._counts.get(role)
                if isinstance(section, dict):
                    candidate = section.get("snapshot_id")
                    if isinstance(candidate, str) and candidate:
                        value = candidate
            result[role] = value or FALLBACK_SNAPSHOT_IDS[role]
        return result

    # ------------------------------------------------------------------
    # Validation and cursor helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _validate_code(code: object) -> str:
        if not isinstance(code, str) or _CODE.fullmatch(code) is None:
            raise MunicipalityQueryError(
                "code must be exactly six ASCII digits", code="invalid_code"
            )
        return code

    @staticmethod
    def _validate_limit(limit: object) -> int:
        if (
            isinstance(limit, bool)
            or not isinstance(limit, int)
            or limit < 1
            or limit > 100
        ):
            raise MunicipalityQueryError(
                "limit must be an integer between 1 and 100",
                code="invalid_limit",
            )
        return limit

    @staticmethod
    def _validate_query(q: object) -> tuple[str, str]:
        if not isinstance(q, str):
            raise MunicipalityQueryError(
                "q must be a string", code="invalid_query"
            )
        trimmed = q.strip()
        if len(trimmed) > MAX_QUERY_CHARS:
            raise MunicipalityQueryError(
                f"q must be at most {MAX_QUERY_CHARS} characters",
                code="invalid_query",
            )
        return trimmed, _normalize_text(trimmed)

    def _encode_cursor(
        self,
        *,
        kind: str,
        q: str | None,
        limit: int,
        offset: int,
    ) -> str:
        payload = {
            "v": CURSOR_VERSION,
            "release": self.product_release,
            "kind": kind,
            "q": q,
            "limit": limit,
            "offset": offset,
        }
        canonical = json.dumps(
            payload, ensure_ascii=True, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        payload["integrity"] = hashlib.sha256(
            b"edh-municipality-cursor-v1:" + canonical
        ).hexdigest()[:32]
        raw = json.dumps(
            payload, ensure_ascii=True, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")

    def _decode_cursor(
        self,
        cursor: object,
        *,
        kind: str,
        q: str | None,
        limit: int,
    ) -> int:
        if (
            not isinstance(cursor, str)
            or not cursor
            or len(cursor) > MAX_CURSOR_CHARS
            or _CURSOR_TEXT.fullmatch(cursor) is None
        ):
            raise MunicipalityQueryError(
                "cursor is invalid", code="invalid_cursor"
            )
        padded = cursor + "=" * (-len(cursor) % 4)
        try:
            raw = base64.b64decode(padded, altchars=b"-_", validate=True)
        except (binascii.Error, ValueError) as error:
            raise MunicipalityQueryError(
                "cursor is invalid", code="invalid_cursor"
            ) from error
        if base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=") != cursor:
            raise MunicipalityQueryError(
                "cursor is invalid", code="invalid_cursor"
            )
        try:
            text = raw.decode("utf-8")
            document = json.loads(
                text,
                object_pairs_hook=_unique_object,
                parse_constant=_reject_constant,
            )
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
            raise MunicipalityQueryError(
                "cursor is invalid", code="invalid_cursor"
            ) from error
        expected_keys = {
            "v",
            "release",
            "kind",
            "q",
            "limit",
            "offset",
            "integrity",
        }
        if not isinstance(document, dict) or set(document) != expected_keys:
            raise MunicipalityQueryError(
                "cursor is invalid", code="invalid_cursor"
            )
        integrity = document["integrity"]
        payload = {
            key: document[key]
            for key in ("v", "release", "kind", "q", "limit", "offset")
        }
        canonical = json.dumps(
            payload, ensure_ascii=True, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        expected_integrity = hashlib.sha256(
            b"edh-municipality-cursor-v1:" + canonical
        ).hexdigest()[:32]
        if not isinstance(integrity, str) or integrity != expected_integrity:
            raise MunicipalityQueryError(
                "cursor is invalid", code="invalid_cursor"
            )
        if type(document["v"]) is not int or document["v"] != CURSOR_VERSION:
            raise MunicipalityQueryError(
                "cursor is invalid", code="invalid_cursor"
            )
        if document["release"] != self.product_release or document["kind"] != kind:
            raise MunicipalityQueryError(
                "cursor is invalid", code="invalid_cursor"
            )
        if document["q"] != q:
            raise MunicipalityQueryError(
                "cursor is invalid", code="invalid_cursor"
            )
        if (
            isinstance(document["limit"], bool)
            or type(document["limit"]) is not int
            or document["limit"] != limit
        ):
            raise MunicipalityQueryError(
                "cursor is invalid", code="invalid_cursor"
            )
        offset = document["offset"]
        if (
            isinstance(offset, bool)
            or type(offset) is not int
            or offset < 0
            or offset > MAX_CURSOR_OFFSET
        ):
            raise MunicipalityQueryError(
                "cursor is invalid", code="invalid_cursor"
            )
        return offset

    # ------------------------------------------------------------------
    # Public metadata contract
    # ------------------------------------------------------------------
    def provenance(self) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        for role, publisher, reference_period in PROVENANCE_META:
            source_input = self._input_ids.get(role) or KNOWN_INPUT_FILENAMES[role]
            items.append({
                "dataset_id": DATASET_IDS[role],
                "publisher": publisher,
                "snapshot_id": self._snapshot_ids[role],
                "reference_period": reference_period,
                "role": role,
                "source_input": source_input,
            })
        return items

    def limitations(self) -> list[str]:
        return list(LIMITATIONS)

    def methodology_reviews(self) -> list[dict[str, Any]]:
        path = self._methodology_path
        try:
            text = path.read_text(encoding="utf-8")
        except (FileNotFoundError, IsADirectoryError):
            return []
        except OSError:
            return []
        try:
            document = yaml.safe_load(text)
        except yaml.YAMLError as error:
            raise MunicipalityQueryError(
                "methodology file is not valid YAML",
                code="invalid_methodology",
            ) from error
        if not isinstance(document, dict):
            return []
        requests = document.get("requests")
        if not isinstance(requests, list):
            return []
        targets = set(DATASET_IDS.values())
        reviews: list[dict[str, Any]] = []
        for request in requests:
            if not isinstance(request, dict):
                continue
            affected = request.get("affected_datasets")
            if not isinstance(affected, list):
                continue
            if not any(
                isinstance(dataset_id, str) and dataset_id in targets
                for dataset_id in affected
            ):
                continue
            review_id = request.get("id")
            if not isinstance(review_id, str) or not review_id:
                continue
            questions = request.get("questions_for_experts")
            if isinstance(questions, list):
                question_list = [
                    item for item in questions if isinstance(item, str)
                ]
            else:
                question_list = []
            reviews.append({
                "id": review_id,
                "status": request.get("status"),
                "category": request.get("category"),
                "problem": request.get("problem"),
                "questions_for_experts": question_list,
            })
        reviews.sort(key=lambda item: item["id"])
        return reviews

    # ------------------------------------------------------------------
    # Search
    # ------------------------------------------------------------------
    def search_municipalities(
        self,
        q: object = "",
        limit: object = 50,
        cursor: object = None,
    ) -> dict[str, Any]:
        trimmed_q, normalized_q = self._validate_query(q)
        validated_limit = self._validate_limit(limit)
        offset = 0
        if cursor is not None:
            offset = self._decode_cursor(
                cursor,
                kind="municipality_search",
                q=normalized_q,
                limit=validated_limit,
            )

        with self._connect() as database:
            rows = self._fetch_dicts(
                database,
                "SELECT pro_com_t, name, feature_ordinal, boundary_vintage, "
                "geometry_status, geometry_reason, geometry_type "
                f"FROM {self._parquet(ARTIFACT_BOUNDARIES)} "
                "WHERE boundary_vintage = ? AND pro_com_t IS NOT NULL "
                "ORDER BY pro_com_t, feature_ordinal",
                [BOUNDARY_VINTAGE],
            )

        candidates: list[tuple[tuple[object, ...], dict[str, Any]]] = []
        for row in rows:
            code = row["pro_com_t"]
            if not isinstance(code, str):
                continue
            name = row["name"]
            normalized_name = _normalize_text(name)
            if normalized_q == "":
                rank = 0
                sort_key: tuple[object, ...] = (
                    code,
                    row["feature_ordinal"] if row["feature_ordinal"] is not None else 0,
                )
            else:
                if normalized_q == code:
                    rank = 0
                elif normalized_q == normalized_name:
                    rank = 1
                elif normalized_name.startswith(normalized_q):
                    rank = 2
                elif normalized_q in normalized_name:
                    rank = 3
                elif normalized_q in code:
                    rank = 4
                else:
                    continue
                sort_key = (
                    rank,
                    normalized_name,
                    code,
                    row["feature_ordinal"] if row["feature_ordinal"] is not None else 0,
                )
            item = {
                "code": code,
                "name": name,
                "boundary_vintage": row["boundary_vintage"],
                "geometry_status": row["geometry_status"],
                "geometry_reason": row["geometry_reason"],
                "geometry_type": row["geometry_type"],
                "has_valid_geometry": row["geometry_status"] == "valid",
            }
            candidates.append((sort_key, item))

        candidates.sort(key=lambda pair: pair[0])
        total = len(candidates)
        page = [
            item for _key, item in candidates[offset:offset + validated_limit]
        ]
        next_cursor = None
        if offset + validated_limit < total:
            next_cursor = self._encode_cursor(
                kind="municipality_search",
                q=normalized_q,
                limit=validated_limit,
                offset=offset + validated_limit,
            )
        return {
            "items": page,
            "total": total,
            "limit": validated_limit,
            "query": trimmed_q,
            "next_cursor": next_cursor,
        }

    # ------------------------------------------------------------------
    # Profile
    # ------------------------------------------------------------------
    @staticmethod
    def _geometry_preview_availability(
        status: object, blob: object, reason: object
    ) -> tuple[bool, str | None]:
        if status != "valid":
            fallback = reason if isinstance(reason, str) and reason else (
                f"geometry_status_{status}"
            )
            return False, fallback
        if blob is None:
            return False, "geometry_wkb_absent"
        try:
            _parse_wkb(blob)
        except _WkbError as error:
            return False, error.reason
        return True, None

    @staticmethod
    def _land_fact(row: dict[str, Any], key: str, prefix: str) -> dict[str, Any]:
        cell_present = bool(row[f"{prefix}_cell_present"])
        raw_lexeme = row[f"{prefix}_raw_lexeme"]
        raw_lexeme_present = bool(row[f"{prefix}_raw_lexeme_present"])
        source_type = row[f"{prefix}_source_type"]
        source_text = row[f"{prefix}_source_text"]
        formula = row[f"{prefix}_formula"]
        formula_present = bool(row[f"{prefix}_formula_present"])
        cached_lexeme = row[f"{prefix}_cached_lexeme"]
        cached_lexeme_present = bool(row[f"{prefix}_cached_lexeme_present"])
        token: str | None = None
        value_origin: str | None = None
        if cell_present:
            for candidate, origin in (
                (raw_lexeme, "raw_lexeme"),
                (source_text, "source_text"),
                (cached_lexeme, "cached_lexeme"),
            ):
                if isinstance(candidate, str) and candidate.strip() != "":
                    token = candidate
                    value_origin = origin
                    break
        if not cell_present:
            value_state = "missing"
            missing_reason: str | None = "cell_absent"
            value_origin = None
        elif token is None:
            value_state = "empty"
            missing_reason = "empty_cell"
            value_origin = None
        else:
            stripped = token.strip()
            if stripped in _DASH_TOKENS:
                value_state = "unparseable"
                missing_reason = "dash_token"
            elif stripped.casefold() in _PLACEHOLDER_TOKENS:
                value_state = "unparseable"
                missing_reason = "placeholder_token"
            else:
                value_state = "present"
                missing_reason = None
        return {
            "key": key,
            "header_label": row[f"{prefix}_header_label"],
            "header_locator": row[f"{prefix}_header_locator"],
            "raw_lexeme": raw_lexeme,
            "raw_lexeme_present": raw_lexeme_present,
            "source_type": source_type,
            "source_text": source_text,
            "formula": formula,
            "formula_present": formula_present,
            "cached_lexeme": cached_lexeme,
            "cached_lexeme_present": cached_lexeme_present,
            "cell_present": cell_present,
            "value_state": value_state,
            "missing_reason": missing_reason,
            "value_origin": value_origin,
            "locator": row[f"{prefix}_locator"],
            "source_row": row["source_row"],
            "snapshot_id": row["snapshot_id"],
        }

    @staticmethod
    def _numeric_number(row: dict[str, Any], prefix: str) -> dict[str, Any]:
        return {
            "raw": row[f"{prefix}_raw"],
            "status": row[f"{prefix}_status"],
            "reason": row[f"{prefix}_reason"],
            "value": row[f"{prefix}_value"],
        }

    def municipality_profile(
        self, vintage: object, code: object
    ) -> dict[str, Any] | None:
        validated_code = self._validate_code(code)
        if vintage != BOUNDARY_VINTAGE:
            return None

        with self._connect() as database:
            boundary_rows = self._fetch_dicts(
                database,
                "SELECT pro_com_t, name, feature_ordinal, snapshot_id, "
                "boundary_vintage, geometry_status, geometry_reason, "
                "geometry_type, geometry "
                f"FROM {self._parquet(ARTIFACT_BOUNDARIES)} "
                "WHERE pro_com_t = ? AND boundary_vintage = ? "
                "ORDER BY feature_ordinal LIMIT 1",
                [validated_code, BOUNDARY_VINTAGE],
            )
            if not boundary_rows:
                return None
            boundary = boundary_rows[0]

            land_rows = self._fetch_dicts(
                database,
                "SELECT pro_com, snapshot_id, source_sheet, source_row, "
                "area_header_label, area_header_locator, area_cell_present, "
                "area_raw_lexeme, area_raw_lexeme_present, area_source_type, "
                "area_source_text, area_formula, area_formula_present, "
                "area_cached_lexeme, area_cached_lexeme_present, area_locator, "
                "pct_header_label, pct_header_locator, pct_cell_present, "
                "pct_raw_lexeme, pct_raw_lexeme_present, pct_source_type, "
                "pct_source_text, pct_formula, pct_formula_present, "
                "pct_cached_lexeme, pct_cached_lexeme_present, pct_locator "
                f"FROM {self._parquet(ARTIFACT_LAND)} "
                "WHERE pro_com IS NOT NULL AND lpad(pro_com, 6, '0') = ? "
                "ORDER BY source_sheet, source_row LIMIT 1",
                [validated_code],
            )

            waste_source_rows = self._fetch_dicts(
                database,
                "SELECT row_ordinal, istat_comune_raw "
                f"FROM {self._parquet(ARTIFACT_WASTE)} "
                "WHERE scope IN ('direct', 'referral') "
                "AND candidate_municipality_code = ? "
                "ORDER BY row_ordinal LIMIT 1",
                [validated_code],
            )

            direct_rows = self._fetch_dicts(
                database,
                "SELECT row_ordinal, istat_comune_raw, istat_comune_trimmed, "
                "regione_raw, provincia_raw, comune_label_raw, scope_label_raw, "
                "snapshot_id, source_vintage, "
                "popolazione_raw, popolazione_status, popolazione_reason, "
                "popolazione_value, totale_ru_t_raw, totale_ru_t_status, "
                "totale_ru_t_reason, totale_ru_t_value, percentuale_rd_raw, "
                "percentuale_rd_status, percentuale_rd_reason, "
                "percentuale_rd_value "
                f"FROM {self._parquet(ARTIFACT_WASTE)} "
                "WHERE scope = 'direct' AND candidate_municipality_code = ? "
                "ORDER BY row_ordinal",
                [validated_code],
            )

            # Referral rows never select numeric columns at all.
            referral_rows = self._fetch_dicts(
                database,
                "SELECT row_ordinal, istat_comune_raw, istat_comune_trimmed, "
                "regione_raw, provincia_raw, comune_label_raw, scope_label_raw, "
                "scope_target_raw, snapshot_id, source_vintage "
                f"FROM {self._parquet(ARTIFACT_WASTE)} "
                "WHERE scope = 'referral' AND candidate_municipality_code = ? "
                "ORDER BY row_ordinal",
                [validated_code],
            )

        available_preview, preview_unavailable_reason = (
            self._geometry_preview_availability(
                boundary["geometry_status"],
                boundary["geometry"],
                boundary["geometry_reason"],
            )
        )

        if land_rows:
            land_row = land_rows[0]
            land_relationship = {
                "status": "lexical_candidate_unverified",
                "approved": False,
                "basis": "padded_lexical_code_match",
                "source_code_raw": land_row["pro_com"],
                "target_code": boundary["pro_com_t"],
                "note": LAND_RELATIONSHIP_NOTE,
            }
            land_facts = [
                self._land_fact(land_row, "area", "area"),
                self._land_fact(land_row, "pct", "pct"),
            ]
            land_available = True
        else:
            land_relationship = {
                "status": "no_source_row",
                "approved": False,
                "basis": None,
                "source_code_raw": None,
                "target_code": boundary["pro_com_t"],
                "note": LAND_NO_ROW_NOTE,
            }
            land_facts = []
            land_available = False

        if waste_source_rows:
            waste_relationship = {
                "status": "lexical_candidate_unverified",
                "basis": "suffix_lexical_code_match",
                "approved": False,
                "source_code_raw": waste_source_rows[0]["istat_comune_raw"],
                "target_code": boundary["pro_com_t"],
                "note": WASTE_RELATIONSHIP_NOTE,
            }
        else:
            waste_relationship = {
                "status": "no_source_row",
                "basis": None,
                "approved": False,
                "source_code_raw": None,
                "target_code": boundary["pro_com_t"],
                "note": WASTE_NO_ROW_NOTE,
            }

        direct_records = [
            {
                "row_ordinal": row["row_ordinal"],
                "istat_comune_raw": row["istat_comune_raw"],
                "istat_comune_trimmed": row["istat_comune_trimmed"],
                "regione_raw": row["regione_raw"],
                "provincia_raw": row["provincia_raw"],
                "comune_label_raw": row["comune_label_raw"],
                "scope_label_raw": row["scope_label_raw"],
                "source_label": "Comune",
                "snapshot_id": row["snapshot_id"],
                "source_vintage": row["source_vintage"],
                "numbers": {
                    "popolazione": self._numeric_number(row, "popolazione"),
                    "totale_ru_t": self._numeric_number(row, "totale_ru_t"),
                    "percentuale_rd": self._numeric_number(row, "percentuale_rd"),
                },
            }
            for row in direct_rows
        ]
        referral_records = [
            {
                "row_ordinal": row["row_ordinal"],
                "istat_comune_raw": row["istat_comune_raw"],
                "istat_comune_trimmed": row["istat_comune_trimmed"],
                "regione_raw": row["regione_raw"],
                "provincia_raw": row["provincia_raw"],
                "comune_label_raw": row["comune_label_raw"],
                "scope_label_raw": row["scope_label_raw"],
                "scope_target_raw": row["scope_target_raw"],
                "snapshot_id": row["snapshot_id"],
                "source_vintage": row["source_vintage"],
                "values_withheld": True,
                "withheld_reason": "referral_scope_values_withheld",
            }
            for row in referral_rows
        ]

        reviews = self.methodology_reviews()
        methodology = {
            "status": "review_pending" if reviews else "unknown",
            "reviews": reviews,
        }

        return {
            "identity": {
                "code": boundary["pro_com_t"],
                "name": boundary["name"],
                "boundary_vintage": boundary["boundary_vintage"],
                "snapshot_id": boundary["snapshot_id"],
                "visibility": INTERNAL_VISIBILITY,
                "publication_state": PUBLICATION_STATE,
            },
            "geometry": {
                "status": boundary["geometry_status"],
                "type": boundary["geometry_type"],
                "reason": boundary["geometry_reason"],
                "crs_epsg": CRS_EPSG,
                "available_for_preview": available_preview,
                "preview_unavailable_reason": preview_unavailable_reason,
                "coordinate_note": COORDINATE_NOTE,
            },
            "land": {
                "available": land_available,
                "relationship": land_relationship,
                "facts": land_facts,
            },
            "waste": {
                "source_vintage": WASTE_SOURCE_VINTAGE,
                "relationship": waste_relationship,
                "direct": {
                    "status": "records" if direct_records else "no_records",
                    "records": direct_records,
                },
                "referrals": {
                    "status": "records" if referral_records else "no_records",
                    "records": referral_records,
                },
                "aggregate_values_attributed": False,
            },
            "methodology": methodology,
        }

    # ------------------------------------------------------------------
    # Geometry
    # ------------------------------------------------------------------
    def municipality_geometry(
        self, vintage: object, code: object
    ) -> dict[str, Any] | None:
        validated_code = self._validate_code(code)
        if vintage != BOUNDARY_VINTAGE:
            return None
        with self._connect() as database:
            rows = self._fetch_dicts(
                database,
                "SELECT pro_com_t, boundary_vintage, snapshot_id, "
                "geometry_status, geometry_reason, geometry_type, geometry "
                f"FROM {self._parquet(ARTIFACT_BOUNDARIES)} "
                "WHERE pro_com_t = ? AND boundary_vintage = ? "
                "ORDER BY feature_ordinal LIMIT 1",
                [validated_code, BOUNDARY_VINTAGE],
            )
        if not rows:
            return None
        row = rows[0]
        status = row["geometry_status"]
        reason = row["geometry_reason"]
        available = False
        bounds: dict[str, float] | None = None
        rings: list[list[list[float]]] = []
        if status == "valid":
            try:
                raw_rings, raw_bounds = _parse_wkb(row["geometry"])
            except _WkbError as error:
                if reason is None:
                    reason = error.reason
            else:
                available = True
                bounds = raw_bounds
                rings = [
                    [[_round_preview(x), _round_preview(y)] for x, y in ring]
                    for ring in raw_rings
                ]
        return {
            "code": row["pro_com_t"],
            "boundary_vintage": row["boundary_vintage"],
            "snapshot_id": row["snapshot_id"],
            "status": status,
            "type": row["geometry_type"],
            "reason": reason,
            "available": available,
            "crs_epsg": CRS_EPSG,
            "coordinate_note": COORDINATE_NOTE,
            "preview_coordinate_rounding_metres": PREVIEW_COORDINATE_ROUNDING_METRES,
            "bounds": bounds,
            "rings": rings,
        }

    # ------------------------------------------------------------------
    # Waste aggregates and summary
    # ------------------------------------------------------------------
    def waste_aggregates(
        self, limit: object = 50, cursor: object = None
    ) -> dict[str, Any]:
        validated_limit = self._validate_limit(limit)
        offset = 0
        if cursor is not None:
            offset = self._decode_cursor(
                cursor,
                kind="waste_aggregates",
                q=None,
                limit=validated_limit,
            )
        with self._connect() as database:
            total = database.execute(
                f"SELECT COUNT(*) FROM {self._parquet(ARTIFACT_WASTE)} "
                "WHERE scope = 'aggregate'"
            ).fetchone()[0]
            rows = self._fetch_dicts(
                database,
                "SELECT row_ordinal, source_vintage, snapshot_id, scope, "
                "scope_label_raw, scope_target_raw, regione_raw, provincia_raw, "
                "comune_label_raw, istat_comune_raw, popolazione_raw, "
                "popolazione_status, popolazione_reason, popolazione_value, "
                "totale_ru_t_raw, totale_ru_t_status, totale_ru_t_reason, "
                "totale_ru_t_value, percentuale_rd_raw, percentuale_rd_status, "
                "percentuale_rd_reason, percentuale_rd_value "
                f"FROM {self._parquet(ARTIFACT_WASTE)} "
                "WHERE scope = 'aggregate' ORDER BY row_ordinal "
                "LIMIT ? OFFSET ?",
                [validated_limit, offset],
            )
        items = [
            {
                "row_ordinal": row["row_ordinal"],
                "source_vintage": row["source_vintage"],
                "snapshot_id": row["snapshot_id"],
                "scope": "aggregate",
                "scope_label_raw": row["scope_label_raw"],
                "scope_target_raw": row["scope_target_raw"],
                "regione_raw": row["regione_raw"],
                "provincia_raw": row["provincia_raw"],
                "comune_label_raw": row["comune_label_raw"],
                "istat_comune_raw": row["istat_comune_raw"],
                "municipality_attribution": "not_applicable_aggregate_scope",
                "numbers": {
                    "popolazione": self._numeric_number(row, "popolazione"),
                    "totale_ru_t": self._numeric_number(row, "totale_ru_t"),
                    "percentuale_rd": self._numeric_number(row, "percentuale_rd"),
                },
            }
            for row in rows
        ]
        next_cursor = None
        if offset + validated_limit < total:
            next_cursor = self._encode_cursor(
                kind="waste_aggregates",
                q=None,
                limit=validated_limit,
                offset=offset + validated_limit,
            )
        return {
            "items": items,
            "total": total,
            "limit": validated_limit,
            "next_cursor": next_cursor,
        }

    def waste_summary(self) -> dict[str, Any]:
        with self._connect() as database:
            boundaries_sql = self._parquet(ARTIFACT_BOUNDARIES)
            land_sql = self._parquet(ARTIFACT_LAND)
            waste_sql = self._parquet(ARTIFACT_WASTE)

            boundary_count = database.execute(
                f"SELECT COUNT(*) FROM {boundaries_sql} "
                "WHERE boundary_vintage = ?",
                [BOUNDARY_VINTAGE],
            ).fetchone()[0]
            geometry_status_counts = {
                str(status): count
                for status, count in database.execute(
                    f"SELECT geometry_status, COUNT(*) FROM {boundaries_sql} "
                    "WHERE boundary_vintage = ? GROUP BY 1 ORDER BY 1",
                    [BOUNDARY_VINTAGE],
                ).fetchall()
            }
            land_row_count = database.execute(
                f"SELECT COUNT(*) FROM {land_sql}"
            ).fetchone()[0]
            padded_lexical_matches = database.execute(
                f"SELECT COUNT(*) FROM {land_sql} AS l "
                "WHERE l.pro_com IS NOT NULL AND EXISTS ("
                f"SELECT 1 FROM {boundaries_sql} AS b "
                "WHERE b.pro_com_t = lpad(l.pro_com, 6, '0') "
                "AND b.boundary_vintage = ?)",
                [BOUNDARY_VINTAGE],
            ).fetchone()[0]
            area_missing, pct_missing = database.execute(
                f"SELECT "
                "COUNT(*) FILTER (WHERE NOT COALESCE(area_cell_present, FALSE)), "
                "COUNT(*) FILTER (WHERE NOT COALESCE(pct_cell_present, FALSE)) "
                f"FROM {land_sql}"
            ).fetchone()

            land_header_rows = database.execute(
                f"SELECT DISTINCT area_header_label, pct_header_label FROM {land_sql}"
            ).fetchall()
            header_set: set[str] = set()
            for area_label, pct_label in land_header_rows:
                if isinstance(area_label, str) and area_label:
                    header_set.add(area_label)
                if isinstance(pct_label, str) and pct_label:
                    header_set.add(pct_label)
            land_headers = sorted(header_set)

            scope_counts = {
                "direct": 0,
                "referral": 0,
                "aggregate": 0,
                "footer": 0,
                "unknown": 0,
            }
            for scope, count in database.execute(
                f"SELECT scope, COUNT(*) FROM {waste_sql} "
                "WHERE source_vintage = ? GROUP BY 1",
                [WASTE_SOURCE_VINTAGE],
            ).fetchall():
                key = scope if isinstance(scope, str) else str(scope)
                scope_counts[key] = count

            nonempty_record_count, physical_blank_record_count, referral_withheld = (
                database.execute(
                    f"SELECT "
                    "COUNT(*) FILTER (WHERE COALESCE(scope_reason, '') "
                    "<> 'empty_record'), "
                    "COUNT(*) FILTER (WHERE scope_reason = 'empty_record'), "
                    "COUNT(*) FILTER (WHERE scope = 'referral') "
                    f"FROM {waste_sql} WHERE source_vintage = ?",
                    [WASTE_SOURCE_VINTAGE],
                ).fetchone()
            )
            candidate_row = self._fetch_dicts(
                database,
                "WITH waste_rows AS ("
                "SELECT scope, candidate_municipality_code "
                f"FROM {waste_sql} WHERE source_vintage = ?), "
                "boundary_codes AS ("
                "SELECT DISTINCT pro_com_t "
                f"FROM {boundaries_sql} WHERE boundary_vintage = ?) "
                "SELECT "
                "COUNT(*) FILTER (WHERE w.scope = 'direct') AS direct_rows, "
                "COUNT(*) FILTER (WHERE w.scope = 'direct' "
                "AND w.candidate_municipality_code IS NOT NULL) "
                "AS direct_with_candidate_code, "
                "COUNT(*) FILTER (WHERE w.scope = 'direct' "
                "AND b.pro_com_t IS NOT NULL) AS direct_matched_to_boundary, "
                "COUNT(*) FILTER (WHERE w.scope = 'referral') AS referral_rows, "
                "COUNT(*) FILTER (WHERE w.scope = 'referral' "
                "AND w.candidate_municipality_code IS NOT NULL) "
                "AS referral_with_candidate_code, "
                "COUNT(*) FILTER (WHERE w.scope = 'referral' "
                "AND b.pro_com_t IS NOT NULL) AS referral_matched_to_boundary "
                "FROM waste_rows AS w LEFT JOIN boundary_codes AS b "
                "ON w.candidate_municipality_code = b.pro_com_t",
                [WASTE_SOURCE_VINTAGE, BOUNDARY_VINTAGE],
            )[0]
            direct_with_candidate = candidate_row["direct_with_candidate_code"]
            direct_matched = candidate_row["direct_matched_to_boundary"]
            referral_with_candidate = candidate_row["referral_with_candidate_code"]
            referral_matched = candidate_row["referral_matched_to_boundary"]
            candidate_counts = {
                "direct_rows": candidate_row["direct_rows"],
                "direct_with_candidate_code": direct_with_candidate,
                "direct_matched_to_boundary": direct_matched,
                "direct_unmatched_to_boundary": direct_with_candidate - direct_matched,
                "referral_rows": candidate_row["referral_rows"],
                "referral_with_candidate_code": referral_with_candidate,
                "referral_matched_to_boundary": referral_matched,
                "referral_unmatched_to_boundary": (
                    referral_with_candidate - referral_matched
                ),
            }

        return {
            "boundary_count": boundary_count,
            "geometry_status_counts": geometry_status_counts,
            "land": {
                "row_count": land_row_count,
                "padded_lexical_matches": padded_lexical_matches,
            },
            "waste": {
                "source_vintage": WASTE_SOURCE_VINTAGE,
                "scope_counts": scope_counts,
                "nonempty_record_count": nonempty_record_count,
                "physical_blank_record_count": physical_blank_record_count,
                "referral_numeric_withheld_count": referral_withheld,
                "candidate_counts": candidate_counts,
            },
            "reference_periods": {
                "boundary_vintage": BOUNDARY_VINTAGE,
                "land_headers": land_headers,
                "waste_source_vintage": WASTE_SOURCE_VINTAGE,
            },
            "land_missing_cells": {
                "area_missing": area_missing,
                "pct_missing": pct_missing,
            },
        }
