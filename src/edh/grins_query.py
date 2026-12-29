"""Read-only query layer over one sealed internal GRINS station bundle.

The sealed version directory is verified before any Parquet file is read:
manifest schema and exact artifact set, regular non-symlink artifacts with
matching byte size and SHA-256, resolved path outside the acquisition archive,
URL-safe product release basename, and semantic referential/count invariants.
Queries use an in-memory DuckDB connection with extension autoloading disabled
and only issue SELECT statements against the verified files. Nothing is written.
"""

from __future__ import annotations

import base64
import binascii
import errno
import hashlib
import json
import os
import re
import stat
import unicodedata
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

import yaml


SCHEMA_VERSION = 1
INTERNAL_VISIBILITY = "internal_only"
PUBLICATION_STATE = "withheld"
GRINS_RELEASE = "zenodo-17605148"

ARTIFACT_STATIONS = "stations.parquet"
ARTIFACT_GRID = "station_grid.parquet"
ARTIFACT_SUPPORT = "variable_support.parquet"
ARTIFACT_COUNTS = "counts.json"
MANIFEST_NAME = "manifest.json"
EXPECTED_ARTIFACT_NAMES = frozenset({
    ARTIFACT_STATIONS,
    ARTIFACT_GRID,
    ARTIFACT_SUPPORT,
    ARTIFACT_COUNTS,
})
ARTIFACT_NAMES = EXPECTED_ARTIFACT_NAMES
EXPECTED_BUNDLE_ENTRIES = EXPECTED_ARTIFACT_NAMES | {MANIFEST_NAME}

REGISTRY_DATASET_ID = "grins-aqclim-station-registry"
DAILY_DATASET_IDS = {
    "daily_2013_2014": "grins-aqclim-2013-2014",
    "daily_2015_2016": "grins-aqclim-2015-2016",
    "daily_2017_2018": "grins-aqclim-2017-2018",
    "daily_2019_2020": "grins-aqclim-2019-2020",
    "daily_2021_2022": "grins-aqclim-2021-2022",
    "daily_2023": "grins-aqclim-2023",
}
DAILY_ROLES = tuple(DAILY_DATASET_IDS)
DATASET_IDS = {"station_registry": REGISTRY_DATASET_ID, **DAILY_DATASET_IDS}
PROVENANCE_ROLES = ("station_registry", *DAILY_ROLES)
REFERENCE_PERIODS = {
    "station_registry": "2013-2023",
    "daily_2013_2014": "2013-2014",
    "daily_2015_2016": "2015-2016",
    "daily_2017_2018": "2017-2018",
    "daily_2019_2020": "2019-2020",
    "daily_2021_2022": "2021-2022",
    "daily_2023": "2023",
}
CALENDAR_START = "2013-01-01"
CALENDAR_END = "2023-12-31"
CALENDAR_SLOTS = 4017
ELIGIBILITY_STATUS = "withheld_pending_reviewed_rule"
AIR_FAMILY = "air_processed_summary"
CLIMATE_FAMILY = "climate_covariate"
FAMILIES = (AIR_FAMILY, CLIMATE_FAMILY)

COORDINATE_NOTE = (
    "Coordinate native del registro in ordine Longitude, Latitude (WGS 84 / "
    "EPSG:4326); accuratezza ed epoca non documentate; altitudine senza unità "
    "documentata; nessuna riproiezione o inferenza."
)
MUNICIPALITY_NOTE = (
    "Associazione solo dal registro sorgente; boundary_vintage non documentata "
    "e nessun collegamento geometrico o storico viene inferito."
)
GEOMETRIC_CANDIDATE_NOTE = (
    "Nessun candidato geometrico calcolato; l'associazione del registro resta "
    "separata e non viene unita a confini o geometrie."
)
VARIABLE_NOTE = (
    "I conteggi descrivono la presenza strutturale delle celle giornaliere nel "
    "file sorgente; i valori finiti non dimostrano osservazioni né copertura "
    "(not observation coverage) e i valori eleggibili restano ritenuti "
    "(withheld) in attesa di una regola revisionata."
)
GRID_NOTE = (
    "La griglia di righe registra solo le righe giornaliere presenti nei file "
    "sorgente; non è copertura osservata né validità delle misure "
    "(row grid is not observation coverage)."
)

LIMITATIONS = (
    "Anteprima interna (internal_only): pubblicazione ritenuta (withheld); "
    "nessun contenuto è approvato per il rilascio pubblico.",
    "La completezza della griglia di righe giornaliere non equivale a copertura "
    "osservata né a validità delle misure; giorni mancanti e griglie parziali "
    "restano visibili.",
    "Le variabili AQ_* sono statistiche giornaliere elaborate dalla fonte con "
    "possibile imputazione; il file di incertezza sull'imputazione non è stato "
    "acquisito.",
    "Le variabili CL_* sono covariate di rianalisi (reanalisi) ERA5/ERA5-Land, "
    "non misure osservate.",
    "I valori finiti non dimostrano osservazioni né copertura; i valori "
    "eleggibili restano ritenuti in attesa di una regola revisionata.",
    "Le unità documentate presentano conflitti non risolti (CO, Altitudine); "
    "l'unità di Area comune è incoerente con i valori grezzi e non viene "
    "interpretata.",
    "L'associazione comunale proviene solo dal registro sorgente; il candidato "
    "geometrico non è calcolato e non viene unito.",
    "Nessuna equivalenza di identità con stazioni o reti EEA è stabilita.",
    "Le decisioni metodologiche su supporto delle variabili e contesto "
    "territoriale sono in attesa di revisione umana; nessuna approvazione è "
    "dedotta.",
    "La completezza della fonte non è verificata; i conteggi descrivono solo "
    "gli artefatti del bundle sigillato.",
)

MAX_MANIFEST_BYTES = 1024 * 1024
MAX_ARTIFACT_BYTES = 512 * 1024 * 1024
MAX_TOTAL_ARTIFACT_BYTES = 2 * 1024 * 1024 * 1024
MAX_COUNTS_BYTES = 8 * 1024 * 1024
MAX_QUERY_CHARS = 200
MAX_CURSOR_CHARS = 8192
MAX_CURSOR_OFFSET = 1_000_000
CURSOR_VERSION = 1
MAX_STATIC_BYTES = 5 * 1024 * 1024

_SAFE_NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._-]{0,127}")
_SHA256 = re.compile(r"[0-9a-f]{64}")
_STATION_CODE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
_CURSOR_TEXT = re.compile(r"[A-Za-z0-9_-]+")
_OPEN_FLAGS = (
    os.O_RDONLY
    | getattr(os, "O_NOFOLLOW", 0)
    | getattr(os, "O_NONBLOCK", 0)
    | getattr(os, "O_CLOEXEC", 0)
)
_READ_CHUNK = 1024 * 1024


class GrinsQueryError(ValueError):
    """An explicit contract or validation failure in the GRINS query layer."""

    def __init__(self, message: str, *, code: str = "grins_query_error"):
        super().__init__(message)
        self.code = code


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


def _canonical_municipality_code(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    stripped = value.strip()
    if not stripped or not stripped.isascii() or not stripped.isdigit():
        return None
    return stripped.zfill(6) if len(stripped) <= 6 else stripped


def _municipality_code_matches(query_normalized: str, *codes: object) -> bool:
    query_code = _canonical_municipality_code(query_normalized)
    if query_code is None:
        return False
    for code in codes:
        code_value = _canonical_municipality_code(code)
        if code_value is not None and code_value == query_code:
            return True
    return False


class GrinsQuery:
    """Verified, read-only query facade for one sealed GRINS station bundle."""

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
            raise GrinsQueryError(
                "bundle path must not be inside the environmental-data-storage archive",
                code="invalid_bundle",
            )
        for index, part in enumerate(parts):
            if part == "raw" and "environmental-data-storage" in parts[:index]:
                raise GrinsQueryError(
                    "bundle path must not be inside the raw acquisition archive",
                    code="invalid_bundle",
                )
        release_name = resolved.name
        if not _is_safe_name(release_name):
            raise GrinsQueryError(
                "bundle release directory basename must be a safe URL identifier",
                code="invalid_bundle",
            )
        try:
            if not resolved.is_dir():
                raise GrinsQueryError(
                    "bundle directory is missing or is not a directory",
                    code="invalid_bundle",
                )
            entries = set(os.listdir(resolved))
        except GrinsQueryError:
            raise
        except OSError as error:
            raise GrinsQueryError(
                "bundle directory cannot be read", code="invalid_bundle"
            ) from error
        missing_entries = sorted(EXPECTED_BUNDLE_ENTRIES - entries)
        extra_entries = sorted(entries - EXPECTED_BUNDLE_ENTRIES)
        if missing_entries or extra_entries:
            raise GrinsQueryError(
                "bundle directory entries do not match the sealed layout",
                code="invalid_bundle",
            )
        self._version_dir = resolved
        self.product_release = release_name
        self.boundary_vintage = None
        manifest_bytes = self._read_regular_file(
            resolved / MANIFEST_NAME,
            MANIFEST_NAME,
            MAX_MANIFEST_BYTES,
        )
        manifest = self._parse_manifest(manifest_bytes)
        self._manifest = manifest
        self._input_ids = self._validate_inputs(manifest.get("inputs"))
        missing_roles = [
            role for role in PROVENANCE_ROLES if role not in self._input_ids
        ]
        if missing_roles:
            raise GrinsQueryError(
                "bundle manifest inputs lack required provenance roles",
                code="invalid_bundle",
            )
        artifacts = self._validate_artifacts(manifest.get("artifacts"))
        if artifacts[ARTIFACT_COUNTS]["bytes"] > MAX_COUNTS_BYTES:
            raise GrinsQueryError(
                "bundle counts.json exceeds the bounded read limit",
                code="invalid_bundle",
            )
        self._artifact_paths: dict[str, Path] = {}
        counts_bytes: bytes | None = None
        total_bytes = 0
        for name in sorted(EXPECTED_ARTIFACT_NAMES):
            entry = artifacts[name]
            size = entry["bytes"]
            total_bytes += size
            if total_bytes > MAX_TOTAL_ARTIFACT_BYTES:
                raise GrinsQueryError(
                    "bundle artifacts exceed the total byte limit",
                    code="invalid_bundle",
                )
            path = resolved / name
            captured = self._verify_artifact(
                path,
                name,
                size,
                entry["sha256"],
                capture=(name == ARTIFACT_COUNTS),
            )
            self._artifact_paths[name] = path
            if captured is not None:
                counts_bytes = captured
        self._counts = self._parse_counts(counts_bytes)
        self._validate_semantic_contract()
        self._snapshot_ids = self._load_snapshot_ids()
        self.grins_release = str(self._counts["grins_release"])
        if methodology_path is None:
            repo_root = Path(__file__).resolve().parents[2]
            self._methodology_path = repo_root / "decisions" / "methodology.yaml"
        else:
            self._methodology_path = Path(methodology_path)

    # ------------------------------------------------------------------
    # Verification helpers
    # ------------------------------------------------------------------
    def _read_regular_file(
        self, path: Path, label: str, max_bytes: int
    ) -> bytes:
        try:
            descriptor = os.open(path, _OPEN_FLAGS)
        except FileNotFoundError as error:
            raise GrinsQueryError(
                f"{label} is missing", code="invalid_bundle"
            ) from error
        except OSError as error:
            if error.errno == errno.ELOOP:
                raise GrinsQueryError(
                    f"{label} is a symlink and is not accepted",
                    code="invalid_bundle",
                ) from error
            raise GrinsQueryError(
                f"{label} cannot be opened", code="invalid_bundle"
            ) from error
        try:
            info = os.fstat(descriptor)
            if not stat.S_ISREG(info.st_mode):
                raise GrinsQueryError(
                    f"{label} is not a regular file", code="invalid_bundle"
                )
            if info.st_size > max_bytes:
                raise GrinsQueryError(
                    f"{label} exceeds the byte limit", code="invalid_bundle"
                )
            with os.fdopen(descriptor, "rb", closefd=False) as file:
                data = file.read(max_bytes + 1)
            after = os.fstat(descriptor)
        except GrinsQueryError:
            raise
        except OSError as error:
            raise GrinsQueryError(
                f"{label} cannot be read", code="invalid_bundle"
            ) from error
        finally:
            os.close(descriptor)
        if (
            len(data) != info.st_size
            or after.st_size != info.st_size
            or after.st_mtime_ns != info.st_mtime_ns
            or after.st_ino != info.st_ino
        ):
            raise GrinsQueryError(
                f"{label} changed while being read", code="invalid_bundle"
            )
        return data

    def _parse_manifest(self, raw: bytes) -> dict[str, Any]:
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as error:
            raise GrinsQueryError(
                "bundle manifest.json is not valid UTF-8", code="invalid_bundle"
            ) from error
        try:
            document = json.loads(
                text,
                object_pairs_hook=_unique_object,
                parse_constant=_reject_constant,
            )
        except (json.JSONDecodeError, ValueError) as error:
            raise GrinsQueryError(
                "bundle manifest.json is not valid JSON", code="invalid_bundle"
            ) from error
        if not isinstance(document, dict):
            raise GrinsQueryError(
                "bundle manifest.json must be a JSON object", code="invalid_bundle"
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
        if any(key not in document for key in required):
            raise GrinsQueryError(
                "bundle manifest.json is missing required keys",
                code="invalid_bundle",
            )
        if (
            type(document["schema_version"]) is not int
            or document["schema_version"] != 1
        ):
            raise GrinsQueryError(
                "bundle manifest schema_version must be 1", code="invalid_bundle"
            )
        if (
            type(document["manifest_version"]) is not int
            or document["manifest_version"] < 1
        ):
            raise GrinsQueryError(
                "bundle manifest_version must be positive", code="invalid_bundle"
            )
        for key in ("recipe_version", "runtime_version"):
            value = document[key]
            if not isinstance(value, str) or not value.strip():
                raise GrinsQueryError(
                    f"bundle manifest {key} must be non-empty",
                    code="invalid_bundle",
                )
        if not _is_sha256(document["recipe_sha256"]):
            raise GrinsQueryError(
                "bundle manifest recipe_sha256 is invalid", code="invalid_bundle"
            )
        return document

    def _validate_inputs(self, inputs: object) -> dict[str, str]:
        if not isinstance(inputs, list):
            raise GrinsQueryError(
                "bundle manifest inputs must be a list", code="invalid_bundle"
            )
        mapping: dict[str, str] = {}
        seen: set[tuple[str, str]] = set()
        for entry in inputs:
            if not isinstance(entry, dict):
                raise GrinsQueryError(
                    "bundle manifest input entry must be an object",
                    code="invalid_bundle",
                )
            for key in ("id", "role", "sha256"):
                if key not in entry:
                    raise GrinsQueryError(
                        "bundle manifest input entry lacks required keys",
                        code="invalid_bundle",
                    )
            input_id = entry["id"]
            role = entry["role"]
            if not _is_safe_name(input_id) or not _is_safe_name(role):
                raise GrinsQueryError(
                    "bundle manifest input id/role must be safe identifiers",
                    code="invalid_bundle",
                )
            if not _is_sha256(entry["sha256"]):
                raise GrinsQueryError(
                    "bundle manifest input sha256 is invalid", code="invalid_bundle"
                )
            key = (role, input_id)
            if key in seen:
                raise GrinsQueryError(
                    "bundle manifest contains duplicate input entries",
                    code="invalid_bundle",
                )
            seen.add(key)
            if role not in mapping or input_id < mapping[role]:
                mapping[role] = input_id
        return mapping

    def _validate_artifacts(self, artifacts: object) -> dict[str, dict[str, Any]]:
        if not isinstance(artifacts, list) or not artifacts:
            raise GrinsQueryError(
                "bundle manifest artifacts must be a non-empty list",
                code="invalid_bundle",
            )
        validated: dict[str, dict[str, Any]] = {}
        for entry in artifacts:
            if not isinstance(entry, dict):
                raise GrinsQueryError(
                    "bundle manifest artifact entry must be an object",
                    code="invalid_bundle",
                )
            for key in ("name", "bytes", "sha256"):
                if key not in entry:
                    raise GrinsQueryError(
                        "bundle manifest artifact entry lacks required keys",
                        code="invalid_bundle",
                    )
            name = entry["name"]
            if not _is_safe_name(name):
                raise GrinsQueryError(
                    "bundle manifest artifact name is unsafe", code="invalid_bundle"
                )
            if name == MANIFEST_NAME:
                raise GrinsQueryError(
                    "bundle manifest cannot list itself as an artifact",
                    code="invalid_bundle",
                )
            if name in validated:
                raise GrinsQueryError(
                    "bundle manifest contains duplicate artifact names",
                    code="invalid_bundle",
                )
            size = entry["bytes"]
            if type(size) is not int or size < 0 or size > MAX_ARTIFACT_BYTES:
                raise GrinsQueryError(
                    "bundle manifest artifact bytes is invalid", code="invalid_bundle"
                )
            if not _is_sha256(entry["sha256"]):
                raise GrinsQueryError(
                    "bundle manifest artifact sha256 is invalid",
                    code="invalid_bundle",
                )
            validated[name] = {
                "name": name,
                "bytes": size,
                "sha256": entry["sha256"],
            }
        if set(validated) != EXPECTED_ARTIFACT_NAMES:
            raise GrinsQueryError(
                "bundle manifest artifact set does not match the sealed contract",
                code="invalid_bundle",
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
            raise GrinsQueryError(
                f"bundle artifact {name!r} is missing", code="invalid_bundle"
            ) from error
        except OSError as error:
            if error.errno == errno.ELOOP:
                raise GrinsQueryError(
                    f"bundle artifact {name!r} is a symlink and is not accepted",
                    code="invalid_bundle",
                ) from error
            raise GrinsQueryError(
                f"bundle artifact {name!r} cannot be opened", code="invalid_bundle"
            ) from error
        captured: list[bytes] | None = [] if capture else None
        try:
            info = os.fstat(descriptor)
            if not stat.S_ISREG(info.st_mode):
                raise GrinsQueryError(
                    f"bundle artifact {name!r} is not a regular file",
                    code="invalid_bundle",
                )
            if info.st_size != expected_size:
                raise GrinsQueryError(
                    f"bundle artifact {name!r} size mismatch",
                    code="invalid_bundle",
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
                        raise GrinsQueryError(
                            f"bundle artifact {name!r} exceeds its declared bounds",
                            code="invalid_bundle",
                        )
                    hasher.update(chunk)
                    if captured is not None:
                        captured.append(chunk)
            after = os.fstat(descriptor)
        except GrinsQueryError:
            raise
        except OSError as error:
            raise GrinsQueryError(
                f"bundle artifact {name!r} cannot be read", code="invalid_bundle"
            ) from error
        finally:
            os.close(descriptor)
        if (
            read != expected_size
            or after.st_size != expected_size
            or after.st_mtime_ns != info.st_mtime_ns
            or after.st_ino != info.st_ino
        ):
            raise GrinsQueryError(
                f"bundle artifact {name!r} changed while being verified",
                code="invalid_bundle",
            )
        if hasher.hexdigest() != expected_sha:
            raise GrinsQueryError(
                f"bundle artifact {name!r} SHA-256 checksum mismatch",
                code="invalid_bundle",
            )
        if captured is None:
            return None
        return b"".join(captured)

    def _parse_counts(self, raw: bytes | None) -> dict[str, Any]:
        if raw is None:
            raise GrinsQueryError(
                "bundle counts.json is missing or could not be captured",
                code="invalid_bundle",
            )
        try:
            document = json.loads(
                raw.decode("utf-8"),
                object_pairs_hook=_unique_object,
                parse_constant=_reject_constant,
            )
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
            raise GrinsQueryError(
                "bundle counts.json is not valid JSON", code="invalid_bundle"
            ) from error
        if not isinstance(document, dict):
            raise GrinsQueryError(
                "bundle counts.json must be a JSON object", code="invalid_bundle"
            )
        return document

    @contextmanager
    def _connect(self) -> Iterator[Any]:
        import duckdb

        config = {
            "autoload_known_extensions": "false",
            "autoinstall_known_extensions": "false",
            "threads": "1",
            "preserve_insertion_order": "true",
            "memory_limit": "512MB",
        }
        database = duckdb.connect(":memory:", config=config)
        try:
            yield database
        finally:
            database.close()

    def _parquet(self, name: str) -> str:
        return f"read_parquet({_sql_literal(str(self._artifact_paths[name]))})"

    def _fetch_dicts(
        self, database: Any, sql: str, params: tuple[object, ...] | list[object] = ()
    ) -> list[dict[str, Any]]:
        cursor = database.execute(sql, params)
        columns = [description[0] for description in cursor.description]
        return [dict(zip(columns, row, strict=True)) for row in cursor.fetchall()]

    @staticmethod
    def _require_int(value: object, label: str, minimum: int = 0) -> int:
        if type(value) is not int or value < minimum:
            raise GrinsQueryError(
                f"bundle counts.json {label} is invalid", code="invalid_bundle"
            )
        return value

    def _validate_counts_contract(
        self, database: Any, grid_sql: str
    ) -> dict[str, Any]:
        counts = self._counts
        if type(counts.get("schema_version")) is not int or counts["schema_version"] != 1:
            raise GrinsQueryError(
                "bundle counts.json schema_version must be 1",
                code="invalid_bundle",
            )
        release = counts.get("grins_release")
        if not isinstance(release, str) or release != GRINS_RELEASE:
            raise GrinsQueryError(
                "bundle counts.json grins_release is invalid",
                code="invalid_bundle",
            )
        raw_partitions = counts.get("daily_partitions")
        if not isinstance(raw_partitions, list):
            raise GrinsQueryError(
                "bundle counts.json daily_partitions must be a list",
                code="invalid_bundle",
            )
        partitions: dict[str, dict[str, Any]] = {}
        for entry in raw_partitions:
            if not isinstance(entry, dict):
                raise GrinsQueryError(
                    "bundle counts.json daily_partitions entry must be an object",
                    code="invalid_bundle",
                )
            required = (
                "role", "snapshot_id", "filename", "row_count",
                "min_date", "max_date",
            )
            if any(key not in entry for key in required):
                raise GrinsQueryError(
                    "bundle counts.json daily_partitions entry lacks required fields",
                    code="invalid_bundle",
                )
            role = entry["role"]
            if not isinstance(role, str) or role not in DAILY_ROLES or role in partitions:
                raise GrinsQueryError(
                    "bundle counts.json daily_partitions roles are invalid",
                    code="invalid_bundle",
                )
            snapshot_id = entry["snapshot_id"]
            filename = entry["filename"]
            if not isinstance(snapshot_id, str) or not snapshot_id.strip():
                raise GrinsQueryError(
                    "bundle counts.json daily snapshot_id is invalid",
                    code="invalid_bundle",
                )
            if not isinstance(filename, str) or not filename.strip():
                raise GrinsQueryError(
                    "bundle counts.json daily filename is invalid",
                    code="invalid_bundle",
                )
            self._require_int(entry["row_count"], "daily row_count")
            for date_key in ("min_date", "max_date"):
                date_value = entry[date_key]
                if date_value is not None and not isinstance(date_value, str):
                    raise GrinsQueryError(
                        "bundle counts.json daily date is invalid",
                        code="invalid_bundle",
                    )
            partitions[role] = entry
        if set(partitions) != set(DAILY_ROLES):
            raise GrinsQueryError(
                "bundle counts.json daily_partitions roles are incomplete",
                code="invalid_bundle",
            )
        grid = counts.get("grid")
        if not isinstance(grid, dict):
            raise GrinsQueryError(
                "bundle counts.json grid must be an object",
                code="invalid_bundle",
            )
        grid_required = (
            "calendar_start", "calendar_end", "calendar_slots", "total_rows",
            "unique_station_day_keys", "distinct_dates", "orphan_rows",
            "duplicate_day_keys", "min_date", "max_date", "grid_status_counts",
        )
        if any(key not in grid for key in grid_required):
            raise GrinsQueryError(
                "bundle counts.json grid lacks required fields",
                code="invalid_bundle",
            )
        if (
            grid["calendar_start"] != CALENDAR_START
            or grid["calendar_end"] != CALENDAR_END
        ):
            raise GrinsQueryError(
                "bundle counts.json grid calendar bounds are invalid",
                code="invalid_bundle",
            )
        calendar_slots = self._require_int(
            grid["calendar_slots"], "grid calendar_slots", minimum=1
        )
        if calendar_slots != CALENDAR_SLOTS:
            raise GrinsQueryError(
                "bundle counts.json grid calendar_slots is invalid",
                code="invalid_bundle",
            )
        total_rows = self._require_int(grid["total_rows"], "grid total_rows")
        unique_keys = self._require_int(
            grid["unique_station_day_keys"], "grid unique_station_day_keys"
        )
        distinct_dates = self._require_int(
            grid["distinct_dates"], "grid distinct_dates"
        )
        orphan_rows = self._require_int(grid["orphan_rows"], "grid orphan_rows")
        duplicate_day_keys = self._require_int(
            grid["duplicate_day_keys"], "grid duplicate_day_keys"
        )
        for date_key in ("min_date", "max_date"):
            date_value = grid[date_key]
            if date_value is not None and not isinstance(date_value, str):
                raise GrinsQueryError(
                    "bundle counts.json grid date is invalid",
                    code="invalid_bundle",
                )
        grid_status_counts = grid["grid_status_counts"]
        if not isinstance(grid_status_counts, dict):
            raise GrinsQueryError(
                "bundle counts.json grid_status_counts must be an object",
                code="invalid_bundle",
            )
        validated_status_counts: dict[str, int] = {}
        for key, value in grid_status_counts.items():
            if not isinstance(key, str):
                raise GrinsQueryError(
                    "bundle counts.json grid_status_counts key is invalid",
                    code="invalid_bundle",
                )
            validated_status_counts[key] = self._require_int(
                value, "grid_status_counts value"
            )

        db_total_rows = int(database.execute(
            f"SELECT COALESCE(SUM(grid_rows_present), 0) FROM {grid_sql}"
        ).fetchone()[0])
        db_max_station_distinct = int(database.execute(
            f"SELECT COALESCE(MAX(distinct_dates), 0) FROM {grid_sql}"
        ).fetchone()[0])
        db_duplicate_sum = int(database.execute(
            f"SELECT COALESCE(SUM(duplicate_day_keys), 0) FROM {grid_sql}"
        ).fetchone()[0])
        db_status_counts = {
            str(row[0]): int(row[1])
            for row in database.execute(
                f"SELECT grid_status, COUNT(*) FROM {grid_sql} "
                "GROUP BY 1 ORDER BY 1"
            ).fetchall()
        }
        db_min_date = database.execute(
            f"SELECT MIN(min_date) FROM {grid_sql} WHERE min_date IS NOT NULL"
        ).fetchone()[0]
        db_max_date = database.execute(
            f"SELECT MAX(max_date) FROM {grid_sql} WHERE max_date IS NOT NULL"
        ).fetchone()[0]
        if total_rows != db_total_rows:
            raise GrinsQueryError(
                "bundle counts.json grid total_rows disagrees with station_grid",
                code="invalid_bundle",
            )
        if unique_keys != total_rows:
            raise GrinsQueryError(
                "bundle counts.json grid unique_station_day_keys disagrees with total_rows",
                code="invalid_bundle",
            )
        if (
            distinct_dates < db_max_station_distinct
            or distinct_dates > calendar_slots
            or distinct_dates > total_rows
        ):
            raise GrinsQueryError(
                "bundle counts.json grid distinct_dates is inconsistent",
                code="invalid_bundle",
            )
        if duplicate_day_keys != db_duplicate_sum:
            raise GrinsQueryError(
                "bundle counts.json grid duplicate_day_keys disagrees with station_grid",
                code="invalid_bundle",
            )
        if validated_status_counts != db_status_counts:
            raise GrinsQueryError(
                "bundle counts.json grid_status_counts disagrees with station_grid",
                code="invalid_bundle",
            )
        if grid["min_date"] != db_min_date or grid["max_date"] != db_max_date:
            raise GrinsQueryError(
                "bundle counts.json grid date bounds disagree with station_grid",
                code="invalid_bundle",
            )
        partition_rows = sum(int(entry["row_count"]) for entry in partitions.values())
        if partition_rows != total_rows:
            raise GrinsQueryError(
                "bundle counts.json daily row counts disagree with grid total_rows",
                code="invalid_bundle",
            )
        partition_mins = [
            entry["min_date"] for entry in partitions.values()
            if entry["min_date"] is not None
        ]
        partition_maxs = [
            entry["max_date"] for entry in partitions.values()
            if entry["max_date"] is not None
        ]
        expected_min = min(partition_mins) if partition_mins else None
        expected_max = max(partition_maxs) if partition_maxs else None
        if grid["min_date"] != expected_min or grid["max_date"] != expected_max:
            raise GrinsQueryError(
                "bundle counts.json grid date bounds disagree with daily partitions",
                code="invalid_bundle",
            )
        self._daily_partitions = partitions
        self._validated_grid = {
            **grid,
            "calendar_slots": calendar_slots,
            "total_rows": total_rows,
            "unique_station_day_keys": unique_keys,
            "distinct_dates": distinct_dates,
            "orphan_rows": orphan_rows,
            "duplicate_day_keys": duplicate_day_keys,
            "grid_status_counts": validated_status_counts,
        }
        return self._validated_grid

    def _validate_semantic_contract(self) -> None:
        try:
            with self._connect() as database:
                stations_sql = self._parquet(ARTIFACT_STATIONS)
                grid_sql = self._parquet(ARTIFACT_GRID)
                support_sql = self._parquet(ARTIFACT_SUPPORT)
                station_total, station_distinct = database.execute(
                    f"SELECT COUNT(*), COUNT(DISTINCT station_code) FROM {stations_sql}"
                ).fetchone()
                bad_station = database.execute(
                    f"SELECT COUNT(*) FROM {stations_sql} "
                    "WHERE station_code IS NULL OR trim(station_code) = ''"
                ).fetchone()[0]
                if station_total != station_distinct or bad_station:
                    raise GrinsQueryError(
                        "stations artifact has duplicate or empty station codes",
                        code="invalid_bundle",
                    )
                if station_total:
                    bad_snapshot = database.execute(
                        f"SELECT COUNT(*) FROM {stations_sql} "
                        "WHERE registry_snapshot_id IS NULL "
                        "OR trim(registry_snapshot_id) = ''"
                    ).fetchone()[0]
                    distinct_snapshot = database.execute(
                        f"SELECT COUNT(DISTINCT registry_snapshot_id) "
                        f"FROM {stations_sql}"
                    ).fetchone()[0]
                    if bad_snapshot or distinct_snapshot != 1:
                        raise GrinsQueryError(
                            "stations artifact must have one non-empty registry_snapshot_id",
                            code="invalid_bundle",
                        )
                    bad_release = database.execute(
                        f"SELECT COUNT(*) FROM {stations_sql} "
                        "WHERE grins_release IS NULL OR trim(grins_release) = '' "
                        "OR grins_release <> ?",
                        [GRINS_RELEASE],
                    ).fetchone()[0]
                    if bad_release:
                        raise GrinsQueryError(
                            "stations artifact grins_release does not match the documented release",
                            code="invalid_bundle",
                        )
                grid_total, grid_distinct = database.execute(
                    f"SELECT COUNT(*), COUNT(DISTINCT station_code) FROM {grid_sql}"
                ).fetchone()
                if grid_total != station_total or grid_distinct != grid_total:
                    raise GrinsQueryError(
                        "station_grid must contain exactly one row per station",
                        code="invalid_bundle",
                    )
                missing_grid = database.execute(
                    f"SELECT COUNT(*) FROM (SELECT station_code FROM {stations_sql} "
                    f"EXCEPT SELECT station_code FROM {grid_sql})"
                ).fetchone()[0]
                extra_grid = database.execute(
                    f"SELECT COUNT(*) FROM (SELECT station_code FROM {grid_sql} "
                    f"EXCEPT SELECT station_code FROM {stations_sql})"
                ).fetchone()[0]
                if missing_grid or extra_grid:
                    raise GrinsQueryError(
                        "station_grid station references do not match stations",
                        code="invalid_bundle",
                    )
                bad_grid = database.execute(
                    f"SELECT COUNT(*) FROM {grid_sql} WHERE "
                    "calendar_start IS NULL OR calendar_start <> ? OR "
                    "calendar_end IS NULL OR calendar_end <> ? OR "
                    "calendar_slots IS NULL OR calendar_slots <> ? OR "
                    "grid_rows_present IS NULL OR grid_rows_present < 0 OR "
                    "distinct_dates IS NULL OR distinct_dates < 0 OR "
                    "missing_calendar_dates IS NULL OR "
                    "duplicate_day_keys IS NULL OR duplicate_day_keys <> 0 OR "
                    "grid_rows_present <> distinct_dates OR "
                    "missing_calendar_dates <> calendar_slots - distinct_dates",
                    [CALENDAR_START, CALENDAR_END, CALENDAR_SLOTS],
                ).fetchone()[0]
                if bad_grid:
                    raise GrinsQueryError(
                        "station_grid contains inconsistent calendar/grid accounting",
                        code="invalid_bundle",
                    )
                orphan_support = database.execute(
                    f"SELECT COUNT(*) FROM {support_sql} AS v "
                    "WHERE NOT EXISTS (SELECT 1 FROM "
                    f"{stations_sql} AS s WHERE s.station_code = v.station_code)"
                ).fetchone()[0]
                if orphan_support:
                    raise GrinsQueryError(
                        "variable_support contains orphan station references",
                        code="invalid_bundle",
                    )
                duplicate_support = database.execute(
                    f"SELECT COUNT(*) FROM (SELECT station_code, source_column "
                    f"FROM {support_sql} GROUP BY 1, 2 HAVING COUNT(*) > 1 LIMIT 1)"
                ).fetchone()[0]
                if duplicate_support:
                    raise GrinsQueryError(
                        "variable_support contains duplicate station/column keys",
                        code="invalid_bundle",
                    )
                bad_counts = database.execute(
                    f"SELECT COUNT(*) FROM {support_sql} WHERE "
                    "grid_slots IS NULL OR grid_slots < 0 OR "
                    "raw_missing_tokens IS NULL OR raw_missing_tokens < 0 OR "
                    "raw_blank_tokens IS NULL OR raw_blank_tokens < 0 OR "
                    "non_finite_tokens IS NULL OR non_finite_tokens < 0 OR "
                    "non_numeric_tokens IS NULL OR non_numeric_tokens < 0 OR "
                    "finite_parse_values IS NULL OR finite_parse_values < 0 OR "
                    "finite_zero_values IS NULL OR finite_zero_values < 0 OR "
                    "finite_nonzero_values IS NULL OR finite_nonzero_values < 0 OR "
                    "raw_missing_tokens + raw_blank_tokens + non_finite_tokens "
                    "+ non_numeric_tokens + finite_parse_values <> grid_slots OR "
                    "finite_zero_values > finite_parse_values OR "
                    "finite_nonzero_values <> "
                    "finite_parse_values - finite_zero_values"
                ).fetchone()[0]
                if bad_counts:
                    raise GrinsQueryError(
                        "variable_support counts are negative or do not sum to grid_slots",
                        code="invalid_bundle",
                    )
                bad_support_grid = database.execute(
                    f"SELECT COUNT(*) FROM {support_sql} AS v "
                    f"JOIN {grid_sql} AS g ON v.station_code = g.station_code "
                    "WHERE v.grid_slots <> g.grid_rows_present"
                ).fetchone()[0]
                if bad_support_grid:
                    raise GrinsQueryError(
                        "variable_support grid_slots does not match station_grid",
                        code="invalid_bundle",
                    )
                nonnull_eligible = database.execute(
                    f"SELECT COUNT(*) FROM {support_sql} "
                    "WHERE eligible_values IS NOT NULL"
                ).fetchone()[0]
                if nonnull_eligible:
                    raise GrinsQueryError(
                        "variable_support eligible_values must be NULL",
                        code="invalid_bundle",
                    )
                self._validate_counts_contract(database, grid_sql)
        except GrinsQueryError:
            raise
        except Exception as error:
            raise GrinsQueryError(
                "bundle Parquet artifacts could not be validated",
                code="invalid_bundle",
            ) from error

    def _load_snapshot_ids(self) -> dict[str, str]:
        result: dict[str, str] = {}
        try:
            with self._connect() as database:
                rows = database.execute(
                    f"SELECT DISTINCT registry_snapshot_id FROM "
                    f"{self._parquet(ARTIFACT_STATIONS)} "
                    "WHERE registry_snapshot_id IS NOT NULL "
                    "AND trim(registry_snapshot_id) <> '' ORDER BY 1"
                ).fetchall()
                values = [str(row[0]) for row in rows if row[0] is not None]
        except Exception as error:
            raise GrinsQueryError(
                "bundle station artifact could not be read", code="invalid_bundle"
            ) from error
        if len(values) != 1:
            raise GrinsQueryError(
                "bundle station artifact lacks a single registry_snapshot_id",
                code="invalid_bundle",
            )
        result["station_registry"] = values[0]
        partitions = getattr(self, "_daily_partitions", None)
        if not isinstance(partitions, dict):
            raise GrinsQueryError(
                "bundle counts.json daily_partitions could not be validated",
                code="invalid_bundle",
            )
        for role in DAILY_ROLES:
            entry = partitions.get(role)
            if not isinstance(entry, dict) or not isinstance(
                entry.get("snapshot_id"), str
            ):
                raise GrinsQueryError(
                    "bundle counts.json lacks a daily snapshot_id",
                    code="invalid_bundle",
                )
            result[role] = str(entry["snapshot_id"])
        return result

    # ------------------------------------------------------------------
    # Validation and cursor helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _validate_code(code: object) -> str:
        if (
            not isinstance(code, str)
            or _STATION_CODE.fullmatch(code) is None
            or code == "summary"
        ):
            raise GrinsQueryError(
                "station code is invalid or reserved",
                code="invalid_code",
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
            raise GrinsQueryError(
                "limit must be an integer between 1 and 100",
                code="invalid_limit",
            )
        return limit

    @staticmethod
    def _validate_query(q: object) -> tuple[str, str]:
        if not isinstance(q, str):
            raise GrinsQueryError("q must be a string", code="invalid_query")
        trimmed = q.strip()
        if len(trimmed) > MAX_QUERY_CHARS:
            raise GrinsQueryError(
                f"q must be at most {MAX_QUERY_CHARS} characters",
                code="invalid_query",
            )
        return trimmed, _normalize_text(trimmed)

    @staticmethod
    def _validate_family(family: object) -> str | None:
        if family is None:
            return None
        if not isinstance(family, str) or family not in FAMILIES:
            raise GrinsQueryError(
                "family must be air_processed_summary or climate_covariate",
                code="invalid_query",
            )
        return family

    def _encode_cursor(
        self,
        *,
        kind: str,
        filter_value: object,
        limit: int,
        offset: int,
    ) -> str:
        payload = {
            "v": CURSOR_VERSION,
            "release": self.product_release,
            "kind": kind,
            "filter": filter_value,
            "limit": limit,
            "offset": offset,
        }
        canonical = json.dumps(
            payload, ensure_ascii=True, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        payload["integrity"] = hashlib.sha256(
            b"edh-grins-cursor-v1:" + canonical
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
        filter_value: object,
        limit: int,
    ) -> int:
        if (
            not isinstance(cursor, str)
            or not cursor
            or len(cursor) > MAX_CURSOR_CHARS
            or _CURSOR_TEXT.fullmatch(cursor) is None
        ):
            raise GrinsQueryError("cursor is invalid", code="invalid_cursor")
        padded = cursor + "=" * (-len(cursor) % 4)
        try:
            raw = base64.b64decode(padded, altchars=b"-_", validate=True)
        except (binascii.Error, ValueError) as error:
            raise GrinsQueryError("cursor is invalid", code="invalid_cursor") from error
        if base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=") != cursor:
            raise GrinsQueryError("cursor is invalid", code="invalid_cursor")
        try:
            text = raw.decode("utf-8")
            document = json.loads(
                text,
                object_pairs_hook=_unique_object,
                parse_constant=_reject_constant,
            )
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
            raise GrinsQueryError("cursor is invalid", code="invalid_cursor") from error
        expected_keys = {
            "v",
            "release",
            "kind",
            "filter",
            "limit",
            "offset",
            "integrity",
        }
        if not isinstance(document, dict) or set(document) != expected_keys:
            raise GrinsQueryError("cursor is invalid", code="invalid_cursor")
        integrity = document["integrity"]
        payload = {
            key: document[key]
            for key in ("v", "release", "kind", "filter", "limit", "offset")
        }
        canonical = json.dumps(
            payload, ensure_ascii=True, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        expected_integrity = hashlib.sha256(
            b"edh-grins-cursor-v1:" + canonical
        ).hexdigest()[:32]
        if not isinstance(integrity, str) or integrity != expected_integrity:
            raise GrinsQueryError("cursor is invalid", code="invalid_cursor")
        if type(document["v"]) is not int or document["v"] != CURSOR_VERSION:
            raise GrinsQueryError("cursor is invalid", code="invalid_cursor")
        if document["release"] != self.product_release or document["kind"] != kind:
            raise GrinsQueryError("cursor is invalid", code="invalid_cursor")
        if document["filter"] != filter_value:
            raise GrinsQueryError("cursor is invalid", code="invalid_cursor")
        if (
            isinstance(document["limit"], bool)
            or type(document["limit"]) is not int
            or document["limit"] != limit
        ):
            raise GrinsQueryError("cursor is invalid", code="invalid_cursor")
        offset = document["offset"]
        if (
            isinstance(offset, bool)
            or type(offset) is not int
            or offset < 0
            or offset > MAX_CURSOR_OFFSET
        ):
            raise GrinsQueryError("cursor is invalid", code="invalid_cursor")
        return offset

    # ------------------------------------------------------------------
    # Public metadata contract
    # ------------------------------------------------------------------
    def provenance(self) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        for role in PROVENANCE_ROLES:
            items.append({
                "dataset_id": DATASET_IDS[role],
                "publisher": "GRINS",
                "snapshot_id": self._snapshot_ids[role],
                "reference_period": REFERENCE_PERIODS[role],
                "role": role,
                "source_input": self._input_ids[role],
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
            raise GrinsQueryError(
                "methodology file is not valid YAML",
                code="invalid_methodology",
            ) from error
        if not isinstance(document, dict):
            return []
        requests = document.get("requests")
        if not isinstance(requests, list):
            return []
        reviews: list[dict[str, Any]] = []
        for request in requests:
            if not isinstance(request, dict):
                continue
            affected = request.get("affected_datasets")
            if not isinstance(affected, list):
                continue
            if not any(
                isinstance(dataset_id, str)
                and dataset_id.startswith("grins-aqclim")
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
    def search_stations(
        self,
        q: object = "",
        limit: object = 50,
        cursor: object = None,
    ) -> dict[str, Any]:
        trimmed_q, normalized_q = self._validate_query(q)
        validated_limit = self._validate_limit(limit)
        filter_value = normalized_q
        offset = 0
        if cursor is not None:
            offset = self._decode_cursor(
                cursor,
                kind="station_search",
                filter_value=filter_value,
                limit=validated_limit,
            )
        with self._connect() as database:
            rows = self._fetch_dicts(
                database,
                "SELECT station_code, registry_municipality_name, "
                "registry_municipality_code, pro_com_raw, station_type_raw, "
                "station_area_raw, coordinate_status, source_row "
                f"FROM {self._parquet(ARTIFACT_STATIONS)} "
                "ORDER BY station_code",
            )
        candidates: list[tuple[tuple[object, ...], dict[str, Any]]] = []
        for row in rows:
            code = row["station_code"]
            if not isinstance(code, str):
                continue
            name = row["registry_municipality_name"]
            normalized_name = _normalize_text(name)
            normalized_code = _normalize_text(code)
            municipality_match = _municipality_code_matches(
                normalized_q,
                row["registry_municipality_code"],
                row["pro_com_raw"],
            )
            if normalized_q == "":
                sort_key: tuple[object, ...] = (code,)
            else:
                if normalized_q == normalized_code:
                    rank = 0
                elif municipality_match:
                    rank = 1
                elif normalized_name.startswith(normalized_q):
                    rank = 2
                elif normalized_q in normalized_name:
                    rank = 3
                elif normalized_q in normalized_code:
                    rank = 4
                else:
                    continue
                sort_key = (rank, normalized_name, code)
            item = {
                "station_code": code,
                "registry_municipality_name": row["registry_municipality_name"],
                "registry_municipality_code": row["registry_municipality_code"],
                "station_type_raw": row["station_type_raw"],
                "station_area_raw": row["station_area_raw"],
                "coordinate_status": row["coordinate_status"],
                "has_valid_registry_coordinate": (
                    row["coordinate_status"] == "valid"
                ),
            }
            candidates.append((sort_key, item))
        candidates.sort(key=lambda pair: pair[0])
        total = len(candidates)
        page = [item for _key, item in candidates[offset:offset + validated_limit]]
        next_cursor = None
        if offset + validated_limit < total:
            next_cursor = self._encode_cursor(
                kind="station_search",
                filter_value=filter_value,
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
    def station_profile(self, code: object) -> dict[str, Any] | None:
        validated_code = self._validate_code(code)
        with self._connect() as database:
            station_rows = self._fetch_dicts(
                database,
                "SELECT * "
                f"FROM {self._parquet(ARTIFACT_STATIONS)} "
                "WHERE station_code = ? ORDER BY source_row LIMIT 1",
                [validated_code],
            )
            if not station_rows:
                return None
            station = station_rows[0]
            grid_rows = self._fetch_dicts(
                database,
                "SELECT * "
                f"FROM {self._parquet(ARTIFACT_GRID)} "
                "WHERE station_code = ? LIMIT 1",
                [validated_code],
            )
            variable_rows = self._fetch_dicts(
                database,
                "SELECT variable_family, grid_slots, raw_missing_tokens, "
                "raw_blank_tokens, non_finite_tokens, non_numeric_tokens, "
                "finite_parse_values, finite_zero_values, finite_nonzero_values, "
                "eligible_values, eligibility_status "
                f"FROM {self._parquet(ARTIFACT_SUPPORT)} "
                "WHERE station_code = ? ORDER BY column_ordinal",
                [validated_code],
            )
        families = {
            AIR_FAMILY: {
                "variable_count": 0,
                "grid_slots": 0,
                "raw_missing_tokens": 0,
                "raw_blank_tokens": 0,
                "non_finite_tokens": 0,
                "non_numeric_tokens": 0,
                "finite_parse_values": 0,
                "finite_zero_values": 0,
                "eligible_values": None,
            },
            CLIMATE_FAMILY: {
                "variable_count": 0,
                "grid_slots": 0,
                "raw_missing_tokens": 0,
                "raw_blank_tokens": 0,
                "non_finite_tokens": 0,
                "non_numeric_tokens": 0,
                "finite_parse_values": 0,
                "finite_zero_values": 0,
                "eligible_values": None,
            },
        }
        for row in variable_rows:
            family = row["variable_family"]
            if family not in families:
                families[family] = {
                    "variable_count": 0,
                    "grid_slots": 0,
                    "raw_missing_tokens": 0,
                    "raw_blank_tokens": 0,
                    "non_finite_tokens": 0,
                    "non_numeric_tokens": 0,
                    "finite_parse_values": 0,
                    "finite_zero_values": 0,
                    "eligible_values": None,
                }
            entry = families[family]
            entry["variable_count"] += 1
            for key in (
                "grid_slots",
                "raw_missing_tokens",
                "raw_blank_tokens",
                "non_finite_tokens",
                "non_numeric_tokens",
                "finite_parse_values",
                "finite_zero_values",
            ):
                entry[key] += int(row[key])
        calendar_grid: dict[str, Any] = {}
        if grid_rows:
            grid = grid_rows[0]
            calendar_grid = {
                "station_code": grid["station_code"],
                "calendar_start": grid["calendar_start"],
                "calendar_end": grid["calendar_end"],
                "calendar_slots": int(grid["calendar_slots"]),
                "grid_rows_present": int(grid["grid_rows_present"]),
                "distinct_dates": int(grid["distinct_dates"]),
                "min_date": grid["min_date"],
                "max_date": grid["max_date"],
                "missing_calendar_dates": int(grid["missing_calendar_dates"]),
                "duplicate_day_keys": int(grid["duplicate_day_keys"]),
                "grid_status": grid["grid_status"],
                "grid_note": grid["grid_note"],
                "note": grid["grid_note"],
            }

        reviews = self.methodology_reviews()
        methodology = {
            "status": "review_pending" if reviews else "unknown",
            "reviews": reviews,
        }
        return {
            "identity": {
                "station_code": station["station_code"],
                "grins_release": station["grins_release"],
                "visibility": INTERNAL_VISIBILITY,
                "publication_state": PUBLICATION_STATE,
                "registry_snapshot_id": station["registry_snapshot_id"],
            },
            "registry": {
                "source_row": int(station["source_row"]),
                "station_type_raw": station["station_type_raw"],
                "station_area_raw": station["station_area_raw"],
                "cod_rip": station["cod_rip"],
                "cod_reg": station["cod_reg"],
                "cod_prov": station["cod_prov"],
                "cod_cm": station["cod_cm"],
                "cod_uts": station["cod_uts"],
                "pro_com_raw": station["pro_com_raw"],
                "pro_com_t_raw": station["pro_com_t_raw"],
                "comune_raw": station["comune_raw"],
                "area_comune_raw": station["area_comune_raw"],
                "area_comune_unit_status": station["area_comune_unit_status"],
            },
            "coordinates": {
                "longitude_raw": station["longitude_raw"],
                "latitude_raw": station["latitude_raw"],
                "longitude": station["longitude"],
                "latitude": station["latitude"],
                "coordinate_status": station["coordinate_status"],
                "coordinate_reason": station["coordinate_reason"],
                "source_order": "Longitude then Latitude per source header",
                "crs": "WGS 84 (EPSG:4326) per GRINS documentation",
                "documented_coordinate_accuracy": None,
                "documented_reference_epoch": None,
                "altitude_raw": station["altitude_raw"],
                "altitude": station["altitude"],
                "altitude_status": station["altitude_status"],
                "altitude_unit": None,
                "altitude_unit_status": "not_documented",
                "note": COORDINATE_NOTE,
            },
            "registry_municipality": {
                "association_type": station["registry_municipality_association"],
                "code": station["registry_municipality_code"],
                "code_raw5": station["pro_com_raw"],
                "name": station["registry_municipality_name"],
                "boundary_vintage": None,
                "note": MUNICIPALITY_NOTE,
            },
            "geometric_candidate": {
                "status": "not_computed_pending_review",
                "candidate": None,
                "note": GEOMETRIC_CANDIDATE_NOTE,
            },
            "calendar_grid": calendar_grid,
            "variable_support_summary": {
                "variable_count": len(variable_rows),
                "families": families,
                "eligibility_status": ELIGIBILITY_STATUS,
                "note": VARIABLE_NOTE,
            },
            "methodology": methodology,
        }

    # ------------------------------------------------------------------
    # Variables
    # ------------------------------------------------------------------
    def station_variables(
        self,
        code: object,
        family: object = None,
        limit: object = 50,
        cursor: object = None,
    ) -> dict[str, Any] | None:
        validated_code = self._validate_code(code)
        validated_family = self._validate_family(family)
        validated_limit = self._validate_limit(limit)
        filter_value = {
            "station_code": validated_code,
            "family": validated_family,
        }
        offset = 0
        if cursor is not None:
            offset = self._decode_cursor(
                cursor,
                kind="station_variables",
                filter_value=filter_value,
                limit=validated_limit,
            )
        with self._connect() as database:
            exists = database.execute(
                f"SELECT 1 FROM {self._parquet(ARTIFACT_STATIONS)} "
                "WHERE station_code = ? LIMIT 1",
                [validated_code],
            ).fetchone()
            if exists is None:
                return None
            where = "station_code = ?"
            params: list[object] = [validated_code]
            if validated_family is not None:
                where += " AND variable_family = ?"
                params.append(validated_family)
            total = database.execute(
                f"SELECT COUNT(*) FROM {self._parquet(ARTIFACT_SUPPORT)} "
                f"WHERE {where}",
                params,
            ).fetchone()[0]
            rows = self._fetch_dicts(
                database,
                "SELECT station_code, source_column, variable_family, "
                "variable_kind, pollutant_or_parameter, statistic, "
                "column_ordinal, grid_slots, raw_missing_tokens, "
                "raw_blank_tokens, non_finite_tokens, non_numeric_tokens, "
                "finite_parse_values, finite_zero_values, finite_nonzero_values, "
                "eligible_values, eligibility_status, documented_units, "
                "units_status, units_note "
                f"FROM {self._parquet(ARTIFACT_SUPPORT)} "
                f"WHERE {where} ORDER BY column_ordinal "
                "LIMIT ? OFFSET ?",
                [*params, validated_limit, offset],
            )
        items = [
            {
                "station_code": row["station_code"],
                "source_column": row["source_column"],
                "variable_family": row["variable_family"],
                "variable_kind": row["variable_kind"],
                "pollutant_or_parameter": row["pollutant_or_parameter"],
                "statistic": row["statistic"],
                "column_ordinal": int(row["column_ordinal"]),
                "grid_slots": int(row["grid_slots"]),
                "raw_missing_tokens": int(row["raw_missing_tokens"]),
                "raw_blank_tokens": int(row["raw_blank_tokens"]),
                "non_finite_tokens": int(row["non_finite_tokens"]),
                "non_numeric_tokens": int(row["non_numeric_tokens"]),
                "finite_parse_values": int(row["finite_parse_values"]),
                "finite_zero_values": int(row["finite_zero_values"]),
                "finite_nonzero_values": int(row["finite_nonzero_values"]),
                "eligible_values": None,
                "eligibility_status": row["eligibility_status"],
                "documented_units": row["documented_units"],
                "units_status": row["units_status"],
                "units_note": row["units_note"],
                "variable_note": VARIABLE_NOTE,
            }
            for row in rows
        ]
        next_cursor = None
        if offset + validated_limit < total:
            next_cursor = self._encode_cursor(
                kind="station_variables",
                filter_value=filter_value,
                limit=validated_limit,
                offset=offset + validated_limit,
            )
        return {
            "items": items,
            "total": int(total),
            "limit": validated_limit,
            "family": validated_family,
            "next_cursor": next_cursor,
        }

    # ------------------------------------------------------------------
    # Summary
    # ------------------------------------------------------------------
    def _group_counts(
        self, database: Any, artifact: str, column: str
    ) -> dict[str, int]:
        rows = database.execute(
            f"SELECT {column}, COUNT(*) FROM {self._parquet(artifact)} "
            f"WHERE {column} IS NOT NULL GROUP BY 1 ORDER BY 1"
        ).fetchall()
        return {str(row[0]): int(row[1]) for row in rows}

    def station_summary(self) -> dict[str, Any]:
        grid = self._validated_grid
        with self._connect() as database:
            station_count = database.execute(
                f"SELECT COUNT(*) FROM {self._parquet(ARTIFACT_STATIONS)}"
            ).fetchone()[0]
            coordinate_status_counts = self._group_counts(
                database, ARTIFACT_STATIONS, "coordinate_status"
            )
            station_type_counts = self._group_counts(
                database, ARTIFACT_STATIONS, "station_type_raw"
            )
            station_area_counts = self._group_counts(
                database, ARTIFACT_STATIONS, "station_area_raw"
            )
            family_column_rows = database.execute(
                "SELECT variable_family, COUNT(DISTINCT source_column) "
                f"FROM {self._parquet(ARTIFACT_SUPPORT)} "
                "GROUP BY 1 ORDER BY 1"
            ).fetchall()
            family_rows = database.execute(
                "SELECT variable_family, COUNT(*) "
                f"FROM {self._parquet(ARTIFACT_SUPPORT)} "
                "GROUP BY 1 ORDER BY 1"
            ).fetchall()
            totals_row = database.execute(
                "SELECT COALESCE(SUM(grid_slots), 0), "
                "COALESCE(SUM(raw_missing_tokens), 0), "
                "COALESCE(SUM(raw_blank_tokens), 0), "
                "COALESCE(SUM(non_finite_tokens), 0), "
                "COALESCE(SUM(non_numeric_tokens), 0), "
                "COALESCE(SUM(finite_parse_values), 0), "
                "COALESCE(SUM(finite_zero_values), 0), "
                "COALESCE(SUM(finite_nonzero_values), 0) "
                f"FROM {self._parquet(ARTIFACT_SUPPORT)}"
            ).fetchone()
        family_columns = {
            str(row[0]): int(row[1]) for row in family_column_rows
        }
        column_count = sum(family_columns.values())
        aq_column_count = family_columns.get(AIR_FAMILY, 0)
        cl_column_count = family_columns.get(CLIMATE_FAMILY, 0)
        family_counts = {str(row[0]): int(row[1]) for row in family_rows}
        totals = {
            "grid_slots": int(totals_row[0]),
            "raw_missing_tokens": int(totals_row[1]),
            "raw_blank_tokens": int(totals_row[2]),
            "non_finite_tokens": int(totals_row[3]),
            "non_numeric_tokens": int(totals_row[4]),
            "finite_parse_values": int(totals_row[5]),
            "finite_zero_values": int(totals_row[6]),
            "finite_nonzero_values": int(totals_row[7]),
            "eligible_values": None,
        }
        return {
            "station_count": int(station_count),
            "coordinate_status_counts": coordinate_status_counts,
            "station_type_counts": station_type_counts,
            "station_area_counts": station_area_counts,
            "calendar_grid": {
                "calendar_slots": grid["calendar_slots"],
                "total_rows": grid["total_rows"],
                "unique_station_day_keys": grid["unique_station_day_keys"],
                "distinct_dates": grid["distinct_dates"],
                "orphan_rows": grid["orphan_rows"],
                "duplicate_day_keys": grid["duplicate_day_keys"],
                "min_date": grid["min_date"],
                "max_date": grid["max_date"],
                "grid_status_counts": grid["grid_status_counts"],
            },
            "variables": {
                "column_count": column_count,
                "aq_column_count": aq_column_count,
                "cl_column_count": cl_column_count,
                "family_counts": family_counts,
                "totals": totals,
            },
            "reference_period": {
                "calendar_start": grid["calendar_start"],
                "calendar_end": grid["calendar_end"],
                "grins_release": self.grins_release,
            },
        }
