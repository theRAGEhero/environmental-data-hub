"""Read-only query layer over one sealed internal source-term bundle.

The sealed version directory is verified before any Parquet file is read:
manifest schema and exact artifact set, regular non-symlink artifacts with
matching byte size and SHA-256, resolved path outside the acquisition archive,
URL-safe product release basename, strict counts.json validation and semantic
term invariants. Queries use an in-memory DuckDB connection with extension
autoloading disabled and only issue SELECT statements against verified files.
Nothing is written.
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
from collections import Counter
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

import yaml


SCHEMA_VERSION = 1
INTERNAL_VISIBILITY = "internal_only"
PUBLICATION_STATE = "withheld"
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
CAS_SYNTAX_STATUSES = (
    "valid_syntax",
    "invalid_check_digit",
    "invalid_format",
    "not_applicable",
)
CAS_SYNTAX_NOTE = (
    "Controllo sintattico della cifra di controllo CAS; non è validazione "
    "di registro né identità approvata."
)
MAPPING_STATUS = "source_claim_only_unmapped"
MEASUREMENT_COMPARABILITY = "not_assessed"
DOCUMENTED_VOCABULARY_LABEL = "documented_source_vocabulary_label"
DOCUMENTED_VOCABULARY_UNAVAILABLE = "documented_vocabulary_label_unavailable"
DOCUMENTED_VOCABULARY_NONE = "no_authoritative_dictionary_acquired"
DOCUMENTED_VOCABULARY_STATUSES = (
    DOCUMENTED_VOCABULARY_LABEL,
    DOCUMENTED_VOCABULARY_UNAVAILABLE,
    DOCUMENTED_VOCABULARY_NONE,
)
EEA_POLLUTANT_VOCABULARY = {
    "1": {
        "notation": "SO2",
        "label": "Sulphur dioxide (air)",
        "uri": "http://dd.eionet.europa.eu/vocabulary/aq/pollutant/1",
    },
    "5": {
        "notation": "PM10",
        "label": "Particulate matter < 10 µm (aerosol)",
        "uri": "http://dd.eionet.europa.eu/vocabulary/aq/pollutant/5",
    },
    "7": {
        "notation": "O3",
        "label": "Ozone (air)",
        "uri": "http://dd.eionet.europa.eu/vocabulary/aq/pollutant/7",
    },
    "8": {
        "notation": "NO2",
        "label": "Nitrogen dioxide (air)",
        "uri": "http://dd.eionet.europa.eu/vocabulary/aq/pollutant/8",
    },
    "10": {
        "notation": "CO",
        "label": "Carbon monoxide (air)",
        "uri": "http://dd.eionet.europa.eu/vocabulary/aq/pollutant/10",
    },
    "20": {
        "notation": "C6H6",
        "label": "Benzene (air)",
        "uri": "http://dd.eionet.europa.eu/vocabulary/aq/pollutant/20",
    },
    "6001": {
        "notation": "PM2.5",
        "label": "Particulate matter < 2.5 µm (aerosol)",
        "uri": "http://dd.eionet.europa.eu/vocabulary/aq/pollutant/6001",
    },
}
EEA_VOCABULARY_NOTE = (
    "Labels/URIs come from official EEA download API /Pollutant and archived "
    "Eionet DD captures; live DD returned 503 at research time; source "
    "vocabulary labels only, not approved identity; release/edition mapping "
    "unverified."
)
EFSA_SSD2_NOTE = (
    "EFSA SSD2 data uses paramCode->PARAM, resType->VALTYP, resUnit->UNIT, "
    "sampMatType->MTXTYP; official EFSA catalogues (Zenodo 779880 / v10 "
    "18429596) are available but not acquired/release-matched to the 2024 "
    "dataset, so no EFSA labels are assigned."
)
FVG_NOTE = "FVG wthn-aebz has no official field dictionary."
ARPAV_NOTE = "ARPAV headers have no official column dictionary."
DOCUMENTATION_NOTES = {
    "eea_air_quality": EEA_VOCABULARY_NOTE,
    "efsa_pesticides": EFSA_SSD2_NOTE,
    "fvg_groundwater": FVG_NOTE,
    "arpav_river_pesticides": ARPAV_NOTE,
}
ARTIFACT_TERMS = "terms.parquet"
ARTIFACT_COUNTS = "counts.json"
MANIFEST_NAME = "manifest.json"
EXPECTED_ARTIFACT_NAMES = frozenset({ARTIFACT_TERMS, ARTIFACT_COUNTS})
ARTIFACT_NAMES = EXPECTED_ARTIFACT_NAMES
EXPECTED_BUNDLE_ENTRIES = EXPECTED_ARTIFACT_NAMES | {MANIFEST_NAME}

TERM_COLUMNS = (
    "term_id",
    "source_contract",
    "dataset_id",
    "publisher",
    "snapshot_id",
    "source_input",
    "source_member",
    "source_field",
    "source_field_index",
    "role",
    "raw_token",
    "raw_unit_label",
    "raw_matrix_label",
    "raw_qualifier_label",
    "raw_context_label",
    "raw_related_label",
    "domain",
    "matrix",
    "release",
    "programme",
    "namespace",
    "license",
    "exact_key",
    "search_key",
    "candidate_identity",
    "mapping_status",
    "approved_relationship",
    "measurement_comparability",
    "cas_syntax_status",
    "cas_syntax_note",
    "documented_vocabulary_notation",
    "documented_vocabulary_label",
    "documented_vocabulary_uri",
    "documented_vocabulary_status",
)

LIMITATIONS = (
    "Anteprima interna (internal_only): pubblicazione ritenuta (withheld); "
    "nessun contenuto è approvato per il rilascio pubblico.",
    "L'indice è un elenco lessicale di termini di fonte, non un'identità "
    "chimica approvata né un catalogo di sostanze validate.",
    "Lo stesso testo in fonti diverse è solo un'indicazione di ricerca "
    "(same text), non una fusione di record o di significati.",
    "Nomi o numeri CAS identici non dimostrano comparabilità delle misure né "
    "equivalenza di sostanza.",
    "La cifra di controllo CAS è un controllo sintattico di formato, non una "
    "ricerca di registro né una validazione di identità; la pubblicazione o il "
    "riuso di CAS RN può richiedere una licenza e resta interno (withheld) con "
    "revisione legale prima del rilascio pubblico.",
    "Le etichette/URI di vocabolario EEA provengono dall'API ufficiale EEA "
    "download API /Pollutant e da archived Eionet DD captures (catture "
    "archiviate); la DD live ha restituito 503 al momento della ricerca; sono "
    "source vocabulary labels only, not approved identity; la corrispondenza "
    "con release/edition mapping unverified.",
    "EFSA SSD2 usa paramCode→PARAM, resType→VALTYP, resUnit→UNIT e "
    "sampMatType→MTXTYP; i cataloghi ufficiali EFSA (Zenodo 779880 / v10 "
    "18429596) sono disponibili ma non acquisiti né verificati rispetto alla "
    "release 2024, quindi nessuna etichetta EFSA è assegnata.",
    "FVG wthn-aebz non ha un dizionario ufficiale dei campi e le intestazioni "
    "ARPAV non hanno un dizionario ufficiale delle colonne; nessuna etichetta "
    "di vocabolario è assegnata per questi contratti.",
    "Il vocabolario di validità EEA (-99, -1, 1, 2, 3; 2/3 solo dati primari; "
    "-9999 non documentato) è contesto documentario e non viene indicizzato "
    "come campo termine.",
    "Nessuna espansione di etichette multi-composto, somme, isomeri o miscele "
    "e nessuna divisione o fusione automatica viene eseguita.",
    "Nessun grafico o export di concentrazioni cross-source è offerto; non "
    "vengono emessi valori giornalieri o serie misurate.",
    "Unità, qualificatori e matrici sono etichette preservate come affermazioni "
    "della fonte e non sono interpretate.",
    "L'indice non espone frequenze di occorrenza.",
    "Mappatura semantica, identità candidata e relazioni approvate non sono "
    "assegnate.",
    "La copertura è limitata ai quattro contratti sorgente indicizzati "
    "(aria, acque sotterranee, pesticidi acque superficiali, pesticidi "
    "alimentari); altri domini non sono ancora indicizzati.",
    "La completezza della fonte non è verificata; i conteggi descrivono solo "
    "gli artefatti del bundle sigillato.",
    "Le decisioni metodologiche su identità dei termini sono in attesa di "
    "revisione umana; nessuna approvazione è dedotta.",
)

MAX_MANIFEST_BYTES = 1024 * 1024
MAX_ARTIFACT_BYTES = 512 * 1024 * 1024
MAX_TOTAL_ARTIFACT_BYTES = 2 * 1024 * 1024 * 1024
MAX_COUNTS_BYTES = 8 * 1024 * 1024
MAX_QUERY_CHARS = 200
MAX_CURSOR_CHARS = 8192
MAX_CURSOR_OFFSET = 1_000_000
CURSOR_VERSION = 1

_SAFE_NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._-]{0,127}")
_SHA256 = re.compile(r"[0-9a-f]{64}")
_COMMIT = re.compile(r"[0-9a-f]{40}")
_CAS_FORMAT = re.compile(r"^[0-9]{2,7}-[0-9]{2}-[0-9]$")
_CURSOR_TEXT = re.compile(r"[A-Za-z0-9_-]+")
_OPEN_FLAGS = (
    os.O_RDONLY
    | getattr(os, "O_NOFOLLOW", 0)
    | getattr(os, "O_NONBLOCK", 0)
    | getattr(os, "O_CLOEXEC", 0)
)
_READ_CHUNK = 1024 * 1024
_SOURCE_METADATA_FIELDS = (
    "dataset_id",
    "publisher",
    "snapshot_id",
    "source_input",
    "source_member",
    "domain",
    "matrix",
    "release",
    "programme",
    "namespace",
    "license",
)


class TermsQueryError(ValueError):
    """An explicit contract or validation failure in the terms query layer."""

    def __init__(self, message: str, *, code: str = "terms_query_error"):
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


def _is_commit(value: object) -> bool:
    return isinstance(value, str) and _COMMIT.fullmatch(value) is not None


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
    total = 0
    multiplier = 1
    for char in reversed(digits[:-1]):
        total += int(char) * multiplier
        multiplier += 1
    if total % 10 == check_digit:
        return "valid_syntax", CAS_SYNTAX_NOTE
    return "invalid_check_digit", CAS_SYNTAX_NOTE


def _compute_term_id(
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


class TermsQuery:
    """Verified, read-only query facade for one sealed terms bundle."""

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
            raise TermsQueryError(
                "bundle path must not be inside the environmental-data-storage archive",
                code="invalid_bundle",
            )
        for index, part in enumerate(parts):
            if part == "raw" and "environmental-data-storage" in parts[:index]:
                raise TermsQueryError(
                    "bundle path must not be inside the raw acquisition archive",
                    code="invalid_bundle",
                )
        release_name = resolved.name
        if not _is_safe_name(release_name):
            raise TermsQueryError(
                "bundle release directory basename must be a safe URL identifier",
                code="invalid_bundle",
            )
        try:
            if not resolved.is_dir():
                raise TermsQueryError(
                    "bundle directory is missing or is not a directory",
                    code="invalid_bundle",
                )
            entries = set(os.listdir(resolved))
        except TermsQueryError:
            raise
        except OSError as error:
            raise TermsQueryError(
                "bundle directory cannot be read", code="invalid_bundle"
            ) from error
        if entries != EXPECTED_BUNDLE_ENTRIES:
            raise TermsQueryError(
                "bundle directory entries do not match the sealed layout",
                code="invalid_bundle",
            )
        self._version_dir = resolved
        self.product_release = release_name
        manifest = self._parse_manifest(
            self._read_regular_file(
                resolved / MANIFEST_NAME, MANIFEST_NAME, MAX_MANIFEST_BYTES
            )
        )
        self._manifest = manifest
        self._validate_inputs(manifest.get("inputs"))
        artifacts = self._validate_artifacts(manifest.get("artifacts"))
        if artifacts[ARTIFACT_COUNTS]["bytes"] > MAX_COUNTS_BYTES:
            raise TermsQueryError(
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
                raise TermsQueryError(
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
        if methodology_path is None:
            repo_root = Path(__file__).resolve().parents[2]
            self._methodology_path = repo_root / "decisions" / "methodology.yaml"
        else:
            self._methodology_path = Path(methodology_path)

    # ------------------------------------------------------------------
    # Verification helpers
    # ------------------------------------------------------------------
    def _read_regular_file(self, path: Path, label: str, max_bytes: int) -> bytes:
        try:
            descriptor = os.open(path, _OPEN_FLAGS)
        except FileNotFoundError as error:
            raise TermsQueryError(f"{label} is missing", code="invalid_bundle") from error
        except OSError as error:
            if error.errno == errno.ELOOP:
                raise TermsQueryError(
                    f"{label} is a symlink and is not accepted",
                    code="invalid_bundle",
                ) from error
            raise TermsQueryError(
                f"{label} cannot be opened", code="invalid_bundle"
            ) from error
        try:
            info = os.fstat(descriptor)
            if not stat.S_ISREG(info.st_mode):
                raise TermsQueryError(
                    f"{label} is not a regular file", code="invalid_bundle"
                )
            if info.st_size > max_bytes:
                raise TermsQueryError(
                    f"{label} exceeds the byte limit", code="invalid_bundle"
                )
            with os.fdopen(descriptor, "rb", closefd=False) as file:
                data = file.read(max_bytes + 1)
            after = os.fstat(descriptor)
        except TermsQueryError:
            raise
        except OSError as error:
            raise TermsQueryError(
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
            raise TermsQueryError(
                f"{label} changed while being read", code="invalid_bundle"
            )
        return data

    def _parse_manifest(self, raw: bytes) -> dict[str, Any]:
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as error:
            raise TermsQueryError(
                "bundle manifest.json is not valid UTF-8", code="invalid_bundle"
            ) from error
        try:
            document = json.loads(
                text,
                object_pairs_hook=_unique_object,
                parse_constant=_reject_constant,
            )
        except (json.JSONDecodeError, ValueError) as error:
            raise TermsQueryError(
                "bundle manifest.json is not valid JSON", code="invalid_bundle"
            ) from error
        if not isinstance(document, dict):
            raise TermsQueryError(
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
            raise TermsQueryError(
                "bundle manifest.json is missing required keys",
                code="invalid_bundle",
            )
        if type(document["schema_version"]) is not int or document["schema_version"] != 1:
            raise TermsQueryError(
                "bundle manifest schema_version must be 1", code="invalid_bundle"
            )
        if type(document["manifest_version"]) is not int or document["manifest_version"] < 1:
            raise TermsQueryError(
                "bundle manifest_version must be positive", code="invalid_bundle"
            )
        for key in ("recipe_version", "runtime_version"):
            if not isinstance(document[key], str) or not document[key].strip():
                raise TermsQueryError(
                    f"bundle manifest {key} must be non-empty", code="invalid_bundle"
                )
        if not _is_sha256(document["recipe_sha256"]):
            raise TermsQueryError(
                "bundle manifest recipe_sha256 is invalid", code="invalid_bundle"
            )
        return document

    def _validate_inputs(self, inputs: object) -> None:
        if not isinstance(inputs, list):
            raise TermsQueryError(
                "bundle manifest inputs must be a list", code="invalid_bundle"
            )
        seen: set[tuple[str, str]] = set()
        for entry in inputs:
            if not isinstance(entry, dict):
                raise TermsQueryError(
                    "bundle manifest input entry must be an object",
                    code="invalid_bundle",
                )
            for key in ("id", "role", "sha256"):
                if key not in entry:
                    raise TermsQueryError(
                        "bundle manifest input entry lacks required keys",
                        code="invalid_bundle",
                    )
            if not _is_safe_name(entry["id"]) or not _is_safe_name(entry["role"]):
                raise TermsQueryError(
                    "bundle manifest input id/role must be safe identifiers",
                    code="invalid_bundle",
                )
            if not _is_sha256(entry["sha256"]):
                raise TermsQueryError(
                    "bundle manifest input sha256 is invalid", code="invalid_bundle"
                )
            key = (entry["role"], entry["id"])
            if key in seen:
                raise TermsQueryError(
                    "bundle manifest contains duplicate input entries",
                    code="invalid_bundle",
                )
            seen.add(key)

    def _validate_artifacts(self, artifacts: object) -> dict[str, dict[str, Any]]:
        if not isinstance(artifacts, list) or not artifacts:
            raise TermsQueryError(
                "bundle manifest artifacts must be a non-empty list",
                code="invalid_bundle",
            )
        validated: dict[str, dict[str, Any]] = {}
        for entry in artifacts:
            if not isinstance(entry, dict):
                raise TermsQueryError(
                    "bundle manifest artifact entry must be an object",
                    code="invalid_bundle",
                )
            for key in ("name", "bytes", "sha256"):
                if key not in entry:
                    raise TermsQueryError(
                        "bundle manifest artifact entry lacks required keys",
                        code="invalid_bundle",
                    )
            name = entry["name"]
            if not _is_safe_name(name):
                raise TermsQueryError(
                    "bundle manifest artifact name is unsafe", code="invalid_bundle"
                )
            if name == MANIFEST_NAME:
                raise TermsQueryError(
                    "bundle manifest cannot list itself as an artifact",
                    code="invalid_bundle",
                )
            if name in validated:
                raise TermsQueryError(
                    "bundle manifest contains duplicate artifact names",
                    code="invalid_bundle",
                )
            size = entry["bytes"]
            if type(size) is not int or size < 0 or size > MAX_ARTIFACT_BYTES:
                raise TermsQueryError(
                    "bundle manifest artifact bytes is invalid", code="invalid_bundle"
                )
            if not _is_sha256(entry["sha256"]):
                raise TermsQueryError(
                    "bundle manifest artifact sha256 is invalid",
                    code="invalid_bundle",
                )
            validated[name] = {
                "name": name,
                "bytes": size,
                "sha256": entry["sha256"],
            }
        if set(validated) != EXPECTED_ARTIFACT_NAMES:
            raise TermsQueryError(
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
            raise TermsQueryError(
                f"bundle artifact {name!r} is missing", code="invalid_bundle"
            ) from error
        except OSError as error:
            if error.errno == errno.ELOOP:
                raise TermsQueryError(
                    f"bundle artifact {name!r} is a symlink and is not accepted",
                    code="invalid_bundle",
                ) from error
            raise TermsQueryError(
                f"bundle artifact {name!r} cannot be opened", code="invalid_bundle"
            ) from error
        captured: list[bytes] | None = [] if capture else None
        try:
            info = os.fstat(descriptor)
            if not stat.S_ISREG(info.st_mode):
                raise TermsQueryError(
                    f"bundle artifact {name!r} is not a regular file",
                    code="invalid_bundle",
                )
            if info.st_size != expected_size:
                raise TermsQueryError(
                    f"bundle artifact {name!r} size mismatch", code="invalid_bundle"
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
                        raise TermsQueryError(
                            f"bundle artifact {name!r} exceeds its declared bounds",
                            code="invalid_bundle",
                        )
                    hasher.update(chunk)
                    if captured is not None:
                        captured.append(chunk)
            after = os.fstat(descriptor)
        except TermsQueryError:
            raise
        except OSError as error:
            raise TermsQueryError(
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
            raise TermsQueryError(
                f"bundle artifact {name!r} changed while being verified",
                code="invalid_bundle",
            )
        if hasher.hexdigest() != expected_sha:
            raise TermsQueryError(
                f"bundle artifact {name!r} SHA-256 checksum mismatch",
                code="invalid_bundle",
            )
        if captured is None:
            return None
        return b"".join(captured)

    def _parse_counts(self, raw: bytes | None) -> dict[str, Any]:
        if raw is None:
            raise TermsQueryError(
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
            raise TermsQueryError(
                "bundle counts.json is not valid JSON", code="invalid_bundle"
            ) from error
        if not isinstance(document, dict):
            raise TermsQueryError(
                "bundle counts.json must be a JSON object", code="invalid_bundle"
            )
        return document

    @contextmanager
    def _connect(self) -> Iterator[Any]:
        import duckdb

        database = duckdb.connect(":memory:", config={
            "autoload_known_extensions": "false",
            "autoinstall_known_extensions": "false",
            "threads": "1",
            "preserve_insertion_order": "true",
            "memory_limit": "512MB",
        })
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
            raise TermsQueryError(
                f"bundle counts.json {label} is invalid", code="invalid_bundle"
            )
        return value

    def _validate_counts_structure(self) -> dict[str, Any]:
        counts = self._counts
        required = {
            "schema_version", "pin", "sources", "terms", "cas_syntax_counts",
            "skipped", "mapping_summary", "documented_vocabularies",
        }
        if set(counts) != required:
            raise TermsQueryError(
                "bundle counts.json top-level keys do not match the contract",
                code="invalid_bundle",
            )
        if type(counts["schema_version"]) is not int or counts["schema_version"] != 1:
            raise TermsQueryError(
                "bundle counts.json schema_version must be 1", code="invalid_bundle"
            )
        pin = counts["pin"]
        if not isinstance(pin, dict) or set(pin) != {"ws1_commit", "ws2_commit"}:
            raise TermsQueryError(
                "bundle counts.json pin fields are invalid", code="invalid_bundle"
            )
        for key in ("ws1_commit", "ws2_commit"):
            if not _is_commit(pin[key]):
                raise TermsQueryError(
                    "bundle counts.json pin commit is invalid", code="invalid_bundle"
                )
        sources = counts["sources"]
        if not isinstance(sources, dict) or set(sources) != set(SOURCE_CONTRACTS):
            raise TermsQueryError(
                "bundle counts.json sources metadata is incomplete",
                code="invalid_bundle",
            )
        validated_sources: dict[str, dict[str, Any]] = {}
        for role in SOURCE_CONTRACTS:
            meta = sources[role]
            if not isinstance(meta, dict) or set(meta) != set(_SOURCE_METADATA_FIELDS):
                raise TermsQueryError(
                    "bundle counts.json source metadata keys are invalid",
                    code="invalid_bundle",
                )
            for field in _SOURCE_METADATA_FIELDS:
                value = meta[field]
                if field == "source_member":
                    if value is not None and (
                        not isinstance(value, str) or not value.strip()
                    ):
                        raise TermsQueryError(
                            "bundle counts.json source_member is invalid",
                            code="invalid_bundle",
                        )
                elif not isinstance(value, str) or not value.strip():
                    raise TermsQueryError(
                        f"bundle counts.json source metadata {field} is invalid",
                        code="invalid_bundle",
                    )
            if meta["domain"] not in ALLOWED_DOMAINS:
                raise TermsQueryError(
                    "bundle counts.json source domain is invalid",
                    code="invalid_bundle",
                )
            validated_sources[role] = meta
        terms_counts = counts["terms"]
        terms_required = (
            "total_rows", "by_source_contract", "by_role", "by_domain",
            "by_matrix", "by_source_field",
        )
        if not isinstance(terms_counts, dict) or set(terms_counts) != set(
            terms_required
        ):
            raise TermsQueryError(
                "bundle counts.json terms keys do not match the contract",
                code="invalid_bundle",
            )
        total_rows = self._require_int(terms_counts["total_rows"], "terms total_rows")
        for key in (
            "by_source_contract", "by_role", "by_domain", "by_matrix",
            "by_source_field",
        ):
            mapping = terms_counts[key]
            if not isinstance(mapping, dict):
                raise TermsQueryError(
                    f"bundle counts.json terms {key} must be an object",
                    code="invalid_bundle",
                )
            total_mapped = 0
            for map_key, map_value in mapping.items():
                if not isinstance(map_key, str):
                    raise TermsQueryError(
                        f"bundle counts.json terms {key} key is invalid",
                        code="invalid_bundle",
                    )
                total_mapped += self._require_int(
                    map_value, f"terms {key} value"
                )
            if total_mapped != total_rows:
                raise TermsQueryError(
                    f"bundle counts.json terms {key} sum is inconsistent",
                    code="invalid_bundle",
                )
        cas_counts = counts["cas_syntax_counts"]
        if not isinstance(cas_counts, dict) or set(cas_counts) != set(CAS_SYNTAX_STATUSES):
            raise TermsQueryError(
                "bundle counts.json cas_syntax_counts is invalid",
                code="invalid_bundle",
            )
        cas_total = 0
        validated_cas: dict[str, int] = {}
        for status in CAS_SYNTAX_STATUSES:
            value = self._require_int(
                cas_counts[status], f"cas_syntax_counts {status}"
            )
            validated_cas[status] = value
            cas_total += value
        if cas_total != total_rows:
            raise TermsQueryError(
                "bundle counts.json cas_syntax_counts sum is inconsistent",
                code="invalid_bundle",
            )
        skipped = counts["skipped"]
        skipped_keys = (
            "arpav_blank_headers",
            "fvg_blank_cas_rows",
            "efsa_blank_param_rows",
            "eea_blank_pollutant_rows",
            "fvg_blank_param_rows",
        )
        if not isinstance(skipped, dict) or set(skipped) != set(skipped_keys):
            raise TermsQueryError(
                "bundle counts.json skipped fields are invalid",
                code="invalid_bundle",
            )
        validated_skipped = {
            key: self._require_int(skipped[key], f"skipped {key}")
            for key in skipped_keys
        }
        mapping_summary = counts["mapping_summary"]
        if not isinstance(mapping_summary, dict) or set(mapping_summary) != {
            "mapping_status",
            "approved_relationships",
            "candidate_identities",
            "measurement_comparability",
        }:
            raise TermsQueryError(
                "bundle counts.json mapping_summary fields are invalid",
                code="invalid_bundle",
            )
        if (
            mapping_summary["mapping_status"] != MAPPING_STATUS
            or mapping_summary["measurement_comparability"]
            != MEASUREMENT_COMPARABILITY
            or type(mapping_summary["approved_relationships"]) is not int
            or mapping_summary["approved_relationships"] != 0
            or type(mapping_summary["candidate_identities"]) is not int
            or mapping_summary["candidate_identities"] != 0
        ):
            raise TermsQueryError(
                "bundle counts.json mapping_summary is invalid",
                code="invalid_bundle",
            )
        documented = counts["documented_vocabularies"]
        documented_keys = {
            "eea_e1a", "efsa_ssd2", "fvg_groundwater",
            "arpav_river_pesticides",
        }
        if not isinstance(documented, dict) or set(documented) != documented_keys:
            raise TermsQueryError(
                "bundle counts.json documented_vocabularies is incomplete",
                code="invalid_bundle",
            )
        eea = documented["eea_e1a"]
        if not isinstance(eea, dict) or set(eea) != {
            "status", "source", "label_count", "caveat",
        }:
            raise TermsQueryError(
                "bundle counts.json EEA vocabulary metadata is invalid",
                code="invalid_bundle",
            )
        if (
            eea["status"] != "labels_attached"
            or not isinstance(eea["source"], str)
            or not eea["source"].strip()
            or type(eea["label_count"]) is not int
            or eea["label_count"] != len(EEA_POLLUTANT_VOCABULARY)
            or not isinstance(eea["caveat"], str)
            or not eea["caveat"].strip()
        ):
            raise TermsQueryError(
                "bundle counts.json EEA vocabulary metadata is invalid",
                code="invalid_bundle",
            )
        efsa = documented["efsa_ssd2"]
        if not isinstance(efsa, dict) or set(efsa) != {"status", "note"}:
            raise TermsQueryError(
                "bundle counts.json EFSA vocabulary metadata is invalid",
                code="invalid_bundle",
            )
        if (
            efsa["status"] != "no_catalogue_acquired"
            or not isinstance(efsa["note"], str)
            or not efsa["note"].strip()
        ):
            raise TermsQueryError(
                "bundle counts.json EFSA vocabulary metadata is invalid",
                code="invalid_bundle",
            )
        for key in ("fvg_groundwater", "arpav_river_pesticides"):
            entry = documented[key]
            if (
                not isinstance(entry, dict)
                or set(entry) != {"status"}
                or entry.get("status") != "no_official_dictionary"
            ):
                raise TermsQueryError(
                    "bundle counts.json source dictionary metadata is invalid",
                    code="invalid_bundle",
                )
        return {
            "sources": validated_sources,
            "total_rows": total_rows,
            "terms": terms_counts,
            "cas_syntax_counts": validated_cas,
            "skipped": validated_skipped,
            "mapping_summary": mapping_summary,
            "documented_vocabularies": documented,
        }

    def _validate_semantic_contract(self) -> None:
        validated_counts = self._validate_counts_structure()
        sources = validated_counts["sources"]
        try:
            with self._connect() as database:
                schema_rows = database.execute(
                    f"DESCRIBE SELECT * FROM {self._parquet(ARTIFACT_TERMS)}"
                ).fetchall()
                columns = [row[0] for row in schema_rows]
                if set(columns) != set(TERM_COLUMNS) or len(columns) != len(
                    TERM_COLUMNS
                ):
                    raise TermsQueryError(
                        "terms artifact columns do not match the sealed schema",
                        code="invalid_bundle",
                    )
                rows = self._fetch_dicts(
                    database,
                    f"SELECT * FROM {self._parquet(ARTIFACT_TERMS)}",
                )
        except TermsQueryError:
            raise
        except Exception as error:
            raise TermsQueryError(
                "bundle terms artifact could not be read",
                code="invalid_bundle",
            ) from error
        if len(rows) != validated_counts["total_rows"]:
            raise TermsQueryError(
                "terms artifact row count disagrees with counts.json",
                code="invalid_bundle",
            )
        seen_ids: set[str] = set()
        by_source: Counter[str] = Counter()
        by_role: Counter[str] = Counter()
        by_domain: Counter[str] = Counter()
        by_matrix: Counter[str] = Counter()
        by_field: Counter[str] = Counter()
        by_cas: dict[str, int] = {status: 0 for status in CAS_SYNTAX_STATUSES}
        for row in rows:
            term_id = row["term_id"]
            if not isinstance(term_id, str) or not term_id.strip():
                raise TermsQueryError(
                    "terms artifact contains an empty term_id",
                    code="invalid_bundle",
                )
            if term_id in seen_ids:
                raise TermsQueryError(
                    "terms artifact contains duplicate term_id values",
                    code="invalid_bundle",
                )
            seen_ids.add(term_id)
            contract = row["source_contract"]
            if not isinstance(contract, str) or contract not in SOURCE_CONTRACTS:
                raise TermsQueryError(
                    "terms artifact contains an unknown source_contract",
                    code="invalid_bundle",
                )
            role = row["role"]
            if not isinstance(role, str) or role not in ALLOWED_ROLES:
                raise TermsQueryError(
                    "terms artifact contains an unknown role",
                    code="invalid_bundle",
                )
            raw_token = row["raw_token"]
            if not isinstance(raw_token, str):
                raise TermsQueryError(
                    "terms artifact raw_token must be text",
                    code="invalid_bundle",
                )
            if raw_token.strip() == "" or _search_key(raw_token) == "":
                raise TermsQueryError(
                    "terms artifact contains a blank raw_token or search_key",
                    code="invalid_bundle",
                )
            source_field = row["source_field"]
            if not isinstance(source_field, str) or not source_field.strip():
                raise TermsQueryError(
                    "terms artifact source_field must be non-empty",
                    code="invalid_bundle",
                )
            index = row["source_field_index"]
            if role == "header_hint":
                if type(index) is not int or index < 1:
                    raise TermsQueryError(
                        "header_hint source_field_index must be a positive integer",
                        code="invalid_bundle",
                    )
            elif index is not None:
                raise TermsQueryError(
                    "non-header term must not carry source_field_index",
                    code="invalid_bundle",
                )
            expected_term_id = _compute_term_id(
                source_contract=contract,
                source_field=source_field,
                source_field_index=index,
                role=role,
                raw_token=raw_token,
                raw_unit_label=row["raw_unit_label"],
                raw_matrix_label=row["raw_matrix_label"],
                raw_qualifier_label=row["raw_qualifier_label"],
                raw_context_label=row["raw_context_label"],
                raw_related_label=row["raw_related_label"],
            )
            if term_id != expected_term_id:
                raise TermsQueryError(
                    "terms artifact term_id does not match its canonical identity",
                    code="invalid_bundle",
                )
            expected_meta = sources[contract]
            for field in _SOURCE_METADATA_FIELDS:
                if row[field] != expected_meta[field]:
                    raise TermsQueryError(
                        "terms artifact metadata disagrees with counts.json",
                        code="invalid_bundle",
                    )
            if row["exact_key"] != raw_token:
                raise TermsQueryError(
                    "terms artifact exact_key disagrees with raw_token",
                    code="invalid_bundle",
                )
            if row["search_key"] != _search_key(raw_token):
                raise TermsQueryError(
                    "terms artifact search_key disagrees with raw_token",
                    code="invalid_bundle",
                )
            if row["candidate_identity"] is not None:
                raise TermsQueryError(
                    "terms artifact candidate_identity must be NULL",
                    code="invalid_bundle",
                )
            if row["mapping_status"] != MAPPING_STATUS:
                raise TermsQueryError(
                    "terms artifact mapping_status is invalid",
                    code="invalid_bundle",
                )
            if row["approved_relationship"] is not False:
                raise TermsQueryError(
                    "terms artifact approved_relationship must be false",
                    code="invalid_bundle",
                )
            if row["measurement_comparability"] != MEASUREMENT_COMPARABILITY:
                raise TermsQueryError(
                    "terms artifact measurement_comparability is invalid",
                    code="invalid_bundle",
                )
            if role == "source_cas_claim":
                expected_status, expected_note = _cas_syntax(raw_token)
                if (
                    row["cas_syntax_status"] != expected_status
                    or row["cas_syntax_status"] not in {
                        "valid_syntax", "invalid_check_digit", "invalid_format"
                    }
                    or row["cas_syntax_note"] != expected_note
                ):
                    raise TermsQueryError(
                        "terms artifact CAS syntax classification is inconsistent",
                        code="invalid_bundle",
                    )
            else:
                if (
                    row["cas_syntax_status"] != "not_applicable"
                    or row["cas_syntax_note"] is not None
                ):
                    raise TermsQueryError(
                        "terms artifact non-CAS row has CAS syntax metadata",
                        code="invalid_bundle",
                    )
            vocabulary_status = row["documented_vocabulary_status"]
            vocabulary_notation = row["documented_vocabulary_notation"]
            vocabulary_label = row["documented_vocabulary_label"]
            vocabulary_uri = row["documented_vocabulary_uri"]
            if vocabulary_status not in DOCUMENTED_VOCABULARY_STATUSES:
                raise TermsQueryError(
                    "terms artifact documented_vocabulary_status is invalid",
                    code="invalid_bundle",
                )
            if contract == "eea_air_quality":
                vocabulary = EEA_POLLUTANT_VOCABULARY.get(raw_token)
                if vocabulary is not None:
                    if (
                        vocabulary_status != DOCUMENTED_VOCABULARY_LABEL
                        or vocabulary_notation != vocabulary["notation"]
                        or vocabulary_label != vocabulary["label"]
                        or vocabulary_uri != vocabulary["uri"]
                    ):
                        raise TermsQueryError(
                            "terms artifact EEA documented vocabulary label "
                            "is inconsistent",
                            code="invalid_bundle",
                        )
                else:
                    if (
                        vocabulary_status != DOCUMENTED_VOCABULARY_UNAVAILABLE
                        or vocabulary_notation is not None
                        or vocabulary_label is not None
                        or vocabulary_uri is not None
                    ):
                        raise TermsQueryError(
                            "terms artifact unknown EEA code vocabulary state "
                            "is inconsistent",
                            code="invalid_bundle",
                        )
            else:
                if (
                    vocabulary_status != DOCUMENTED_VOCABULARY_NONE
                    or vocabulary_notation is not None
                    or vocabulary_label is not None
                    or vocabulary_uri is not None
                ):
                    raise TermsQueryError(
                        "terms artifact non-EEA documented vocabulary state "
                        "is inconsistent",
                        code="invalid_bundle",
                    )
            by_source[contract] += 1
            by_role[role] += 1
            by_domain[str(row["domain"])] += 1
            by_matrix[str(row["matrix"])] += 1
            by_field[str(source_field)] += 1
            by_cas[str(row["cas_syntax_status"])] += 1
        observed_terms = {
            "total_rows": len(rows),
            "by_source_contract": dict(sorted(by_source.items())),
            "by_role": dict(sorted(by_role.items())),
            "by_domain": dict(sorted(by_domain.items())),
            "by_matrix": dict(sorted(by_matrix.items())),
            "by_source_field": dict(sorted(by_field.items())),
        }
        counts_terms = validated_counts["terms"]
        for key in (
            "total_rows", "by_source_contract", "by_role", "by_domain",
            "by_matrix", "by_source_field",
        ):
            if counts_terms[key] != observed_terms[key]:
                raise TermsQueryError(
                    "bundle counts.json terms counts disagree with terms artifact",
                    code="invalid_bundle",
                )
        if validated_counts["cas_syntax_counts"] != by_cas:
            raise TermsQueryError(
                "bundle counts.json cas_syntax_counts disagrees with terms artifact",
                code="invalid_bundle",
            )
        self._sources = sources
        self._validated_counts = validated_counts

    # ------------------------------------------------------------------
    # Validation helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _validate_limit(limit: object) -> int:
        if (
            isinstance(limit, bool)
            or not isinstance(limit, int)
            or limit < 1
            or limit > 100
        ):
            raise TermsQueryError(
                "limit must be an integer between 1 and 100",
                code="invalid_limit",
            )
        return limit

    @staticmethod
    def _validate_query(q: object) -> tuple[str, str]:
        if not isinstance(q, str):
            raise TermsQueryError("q must be a string", code="invalid_query")
        trimmed = q.strip()
        if len(trimmed) > MAX_QUERY_CHARS:
            raise TermsQueryError(
                f"q must be at most {MAX_QUERY_CHARS} characters",
                code="invalid_query",
            )
        return trimmed, _search_key(trimmed)

    def _validate_filters(
        self,
        source: object,
        domain: object,
        matrix: object,
        role: object,
    ) -> dict[str, str | None]:
        def check(
            value: object,
            label: str,
            allowed: tuple[str, ...] | set[str],
        ) -> str | None:
            if value is None:
                return None
            if not isinstance(value, str) or value not in allowed:
                raise TermsQueryError(
                    f"invalid {label} filter", code="invalid_query"
                )
            return value

        matrices = {str(meta["matrix"]) for meta in self._sources.values()}
        return {
            "source": check(source, "source", SOURCE_CONTRACTS),
            "domain": check(domain, "domain", ALLOWED_DOMAINS),
            "matrix": check(matrix, "matrix", matrices),
            "role": check(role, "role", ALLOWED_ROLES),
        }

    def _encode_cursor(
        self,
        *,
        kind: str,
        normalized_query: str,
        filters: dict[str, str | None],
        limit: int,
        offset: int,
    ) -> str:
        payload = {
            "v": CURSOR_VERSION,
            "release": self.product_release,
            "kind": kind,
            "query": normalized_query,
            "filters": filters,
            "limit": limit,
            "offset": offset,
        }
        canonical = json.dumps(
            payload, ensure_ascii=True, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        payload["integrity"] = hashlib.sha256(
            b"edh-terms-cursor-v1:" + canonical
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
        normalized_query: str,
        filters: dict[str, str | None],
        limit: int,
    ) -> int:
        if (
            not isinstance(cursor, str)
            or not cursor
            or len(cursor) > MAX_CURSOR_CHARS
            or _CURSOR_TEXT.fullmatch(cursor) is None
        ):
            raise TermsQueryError("cursor is invalid", code="invalid_cursor")
        padded = cursor + "=" * (-len(cursor) % 4)
        try:
            raw = base64.b64decode(padded, altchars=b"-_", validate=True)
        except (binascii.Error, ValueError) as error:
            raise TermsQueryError("cursor is invalid", code="invalid_cursor") from error
        if base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=") != cursor:
            raise TermsQueryError("cursor is invalid", code="invalid_cursor")
        try:
            document = json.loads(
                raw.decode("utf-8"),
                object_pairs_hook=_unique_object,
                parse_constant=_reject_constant,
            )
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
            raise TermsQueryError("cursor is invalid", code="invalid_cursor") from error
        expected_keys = {
            "v", "release", "kind", "query", "filters", "limit", "offset",
            "integrity",
        }
        if not isinstance(document, dict) or set(document) != expected_keys:
            raise TermsQueryError("cursor is invalid", code="invalid_cursor")
        integrity = document["integrity"]
        payload = {
            key: document[key]
            for key in ("v", "release", "kind", "query", "filters", "limit", "offset")
        }
        canonical = json.dumps(
            payload, ensure_ascii=True, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        expected_integrity = hashlib.sha256(
            b"edh-terms-cursor-v1:" + canonical
        ).hexdigest()[:32]
        if not isinstance(integrity, str) or integrity != expected_integrity:
            raise TermsQueryError("cursor is invalid", code="invalid_cursor")
        if type(document["v"]) is not int or document["v"] != CURSOR_VERSION:
            raise TermsQueryError("cursor is invalid", code="invalid_cursor")
        if document["release"] != self.product_release or document["kind"] != kind:
            raise TermsQueryError("cursor is invalid", code="invalid_cursor")
        if document["query"] != normalized_query or document["filters"] != filters:
            raise TermsQueryError("cursor is invalid", code="invalid_cursor")
        if (
            isinstance(document["limit"], bool)
            or type(document["limit"]) is not int
            or document["limit"] != limit
        ):
            raise TermsQueryError("cursor is invalid", code="invalid_cursor")
        offset = document["offset"]
        if (
            isinstance(offset, bool)
            or type(offset) is not int
            or offset < 0
            or offset > MAX_CURSOR_OFFSET
        ):
            raise TermsQueryError("cursor is invalid", code="invalid_cursor")
        return offset

    # ------------------------------------------------------------------
    # Metadata
    # ------------------------------------------------------------------
    def provenance(self) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        for role in SOURCE_CONTRACTS:
            meta = self._sources[role]
            items.append({
                "dataset_id": meta["dataset_id"],
                "publisher": meta["publisher"],
                "snapshot_id": meta["snapshot_id"],
                "reference_period": meta["release"],
                "role": role,
                "source_input": meta["source_input"],
                "license": meta["license"],
                "domain": meta["domain"],
                "matrix": meta["matrix"],
                "programme": meta["programme"],
                "namespace": meta["namespace"],
                "source_member": meta["source_member"],
                "documentation_note": DOCUMENTATION_NOTES[role],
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
            raise TermsQueryError(
                "methodology file is not valid YAML",
                code="invalid_methodology",
            ) from error
        if not isinstance(document, dict):
            return []
        requests = document.get("requests")
        if not isinstance(requests, list):
            return []
        target_datasets = {
            str(meta["dataset_id"]) for meta in self._sources.values()
        }
        explicit_ids = {
            "ws3-source-term-identity-evidence",
            "cross-domain-identifiers-and-comparisons",
        }
        reviews: list[dict[str, Any]] = []
        for request in requests:
            if not isinstance(request, dict):
                continue
            review_id = request.get("id")
            if not isinstance(review_id, str) or not review_id:
                continue
            affected = request.get("affected_datasets")
            affected_set = {
                item for item in affected if isinstance(item, str)
            } if isinstance(affected, list) else set()
            if review_id not in explicit_ids and not (
                affected_set & target_datasets
            ):
                continue
            questions = request.get("questions_for_experts")
            question_list = (
                [item for item in questions if isinstance(item, str)]
                if isinstance(questions, list) else []
            )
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
    @staticmethod
    def _item_projection(row: dict[str, Any], same_text: list[dict[str, Any]]) -> dict[str, Any]:
        item = {column: row[column] for column in TERM_COLUMNS}
        item["same_text"] = same_text
        return item

    def search_terms(
        self,
        q: object = "",
        *,
        source: object = None,
        domain: object = None,
        matrix: object = None,
        role: object = None,
        limit: object = 50,
        cursor: object = None,
    ) -> dict[str, Any]:
        trimmed_q, normalized_q = self._validate_query(q)
        validated_filters = self._validate_filters(
            source, domain, matrix, role
        )
        validated_limit = self._validate_limit(limit)
        offset = 0
        if cursor is not None:
            offset = self._decode_cursor(
                cursor,
                kind="term_search",
                normalized_query=normalized_q,
                filters=validated_filters,
                limit=validated_limit,
            )
        with self._connect() as database:
            rows = self._fetch_dicts(
                database,
                f"SELECT * FROM {self._parquet(ARTIFACT_TERMS)}",
            )
        same_map: dict[
            str, list[tuple[str, tuple[str, str, str, str]]]
        ] = {}
        for row in rows:
            key = str(row["search_key"])
            if not key:
                continue
            same_map.setdefault(key, []).append((
                str(row["term_id"]),
                (
                    str(row["source_contract"]),
                    str(row["source_field"]),
                    str(row["role"]),
                    str(row["raw_token"]),
                ),
            ))
        candidates: list[tuple[tuple[object, ...], dict[str, Any]]] = []
        for row in rows:
            if (
                validated_filters["source"] is not None
                and row["source_contract"] != validated_filters["source"]
            ):
                continue
            if (
                validated_filters["domain"] is not None
                and row["domain"] != validated_filters["domain"]
            ):
                continue
            if (
                validated_filters["matrix"] is not None
                and row["matrix"] != validated_filters["matrix"]
            ):
                continue
            if (
                validated_filters["role"] is not None
                and row["role"] != validated_filters["role"]
            ):
                continue
            search_key = str(row["search_key"])
            notation_value = row["documented_vocabulary_notation"]
            label_value = row["documented_vocabulary_label"]
            notation_key = (
                _search_key(str(notation_value))
                if isinstance(notation_value, str) and notation_value.strip()
                else ""
            )
            label_key = (
                _search_key(str(label_value))
                if isinstance(label_value, str) and label_value.strip()
                else ""
            )
            if trimmed_q == "":
                sort_key: tuple[object, ...] = (
                    str(row["source_contract"]),
                    int(row["source_field_index"])
                    if row["source_field_index"] is not None else 0,
                    str(row["raw_token"]),
                    str(row["term_id"]),
                )
            elif normalized_q == "":
                if str(row["exact_key"]) != trimmed_q:
                    continue
                rank = 0
                sort_key = (
                    rank,
                    str(row["source_contract"]),
                    int(row["source_field_index"])
                    if row["source_field_index"] is not None else 0,
                    str(row["raw_token"]),
                    str(row["term_id"]),
                )
            else:
                if str(row["exact_key"]) == trimmed_q:
                    rank = 0
                elif search_key == normalized_q:
                    rank = 1
                elif search_key.startswith(normalized_q):
                    rank = 2
                elif normalized_q in search_key:
                    rank = 3
                elif notation_key and notation_key == normalized_q:
                    rank = 4
                elif notation_key and (
                    notation_key.startswith(normalized_q)
                    or normalized_q in notation_key
                ):
                    rank = 5
                elif label_key and label_key == normalized_q:
                    rank = 6
                elif label_key and (
                    label_key.startswith(normalized_q)
                    or normalized_q in label_key
                ):
                    rank = 7
                else:
                    continue
                sort_key = (
                    rank,
                    str(row["source_contract"]),
                    int(row["source_field_index"])
                    if row["source_field_index"] is not None else 0,
                    str(row["raw_token"]),
                    str(row["term_id"]),
                )
            own_term_id = str(row["term_id"])
            if search_key:
                other_tuples = {
                    entry
                    for other_term_id, entry in same_map.get(search_key, [])
                    if other_term_id != own_term_id
                }
                same_text = [
                    {
                        "source_contract": entry[0],
                        "source_field": entry[1],
                        "role": entry[2],
                        "raw_token": entry[3],
                    }
                    for entry in sorted(other_tuples)
                ]
            else:
                same_text = []
            item = self._item_projection(row, same_text)
            candidates.append((sort_key, item))
        candidates.sort(key=lambda pair: pair[0])
        total = len(candidates)
        page = [
            item for _key, item in candidates[offset:offset + validated_limit]
        ]
        next_cursor = None
        if offset + validated_limit < total:
            next_cursor = self._encode_cursor(
                kind="term_search",
                normalized_query=normalized_q,
                filters=validated_filters,
                limit=validated_limit,
                offset=offset + validated_limit,
            )
        return {
            "items": page,
            "total": total,
            "limit": validated_limit,
            "query": trimmed_q,
            "filters": validated_filters,
            "next_cursor": next_cursor,
        }

    # ------------------------------------------------------------------
    # Summary
    # ------------------------------------------------------------------
    def terms_summary(self) -> dict[str, Any]:
        validated = self._validated_counts
        source_contracts = []
        for role in SOURCE_CONTRACTS:
            meta = dict(self._sources[role])
            entry = {"source_contract": role}
            entry.update({field: meta[field] for field in _SOURCE_METADATA_FIELDS})
            source_contracts.append(entry)
        terms_counts = validated["terms"]
        reviews = self.methodology_reviews()
        methodology = {
            "status": "review_pending" if reviews else "unknown",
            "reviews": reviews,
        }
        return {
            "total_terms": terms_counts["total_rows"],
            "source_contracts": source_contracts,
            "domains": sorted(terms_counts["by_domain"].keys()),
            "matrices": sorted(terms_counts["by_matrix"].keys()),
            "roles": sorted(terms_counts["by_role"].keys()),
            "cas_syntax_counts": dict(validated["cas_syntax_counts"]),
            "mapping_summary": dict(validated["mapping_summary"]),
            "documented_vocabularies": {
                key: dict(value)
                for key, value in validated["documented_vocabularies"].items()
            },
            "methodology": methodology,
            "skipped": dict(validated["skipped"]),
        }
