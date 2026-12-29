"""Internal structural build for the pinned GRINS AQCLIM station inputs.

``python -m edh.grins_build --inputs PATH --pin PATH --output-root PATH``
verifies the exact frozen pin and streams SHA-256 verification across the
seven input files. It materializes only bounded structural artifacts in an
immutable content-addressed :func:`edh.build_bundle.build_bundle` version:
station registry metadata, per-station calendar grid accounting and per-variable
support counts. No day-level values, numeric series, crosswalks, geometric
containment, unit interpretation or publication decisions are emitted.
"""

from __future__ import annotations

import argparse
import csv
import errno
import hashlib
import io
import json
import math
import os
import platform
import re
import shutil
import stat
import sys
import tempfile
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
RECIPE_VERSION = "grins-build-v1"
EXPECTED_EVIDENCE_COMMITS = {
    "ws1_commit": "98d84eddb6f2394a3be406fc0df9aa1a85c7ad1e",
    "ws2_commit": "f2c824fc23379c754d70a1116d46fa1ddbb1e283",
}
EXPECTED_GRINS_RELEASE = "zenodo-17605148"

REGISTRY_ROLE = "station_registry"
REGISTRY_FILE = "Station_registry_information.CSV"
DAILY_ROLES = (
    "daily_2013_2014",
    "daily_2015_2016",
    "daily_2017_2018",
    "daily_2019_2020",
    "daily_2021_2022",
    "daily_2023",
)
EXPECTED_INPUTS = {
    "station_registry": {
        "name": "Station_registry_information.CSV",
        "bytes": 78837,
        "sha256": "3395c9599da61ac45695c1f19cb13665a1e5734806b5d6daa26cdb4b2a43b78c",
        "snapshot_id": "a501ee2efcea2fc442abcfd90f73732a6d60e55ad3c22da995d46e3fc08cd39d",
    },
    "daily_2013_2014": {
        "name": "GRINS_AQCLIM_points_Italy_y20132014.csv",
        "bytes": 179147466,
        "sha256": "5c227f7f5e549381b2673171201f0f5f013ae0a861cb9ab83309428ca0acd5a3",
        "snapshot_id": "20d9f12c6027e96a04f1da29d2dd2aa41077d46ae04bef79e7831b6b0227a20f",
    },
    "daily_2015_2016": {
        "name": "GRINS_AQCLIM_points_Italy_y20152016.csv",
        "bytes": 194023032,
        "sha256": "06f1bd31706b0a72c65abd19d3629b59fa656bb98f3cf996c6fddac45486cd0c",
        "snapshot_id": "e30fda72de687f008c18217ad03bfb2ca435f54325e13f4fa6f6d660c0c5e794",
    },
    "daily_2017_2018": {
        "name": "GRINS_AQCLIM_points_Italy_y20172018.csv",
        "bytes": 200911846,
        "sha256": "2ccf6008f6d3486d8785042ed1ff2b93e4ecd2690190ac6e0cc2b127f6d4dee3",
        "snapshot_id": "739565eda1f23a61111c6634ee63ab02bd21fbf475c5747ed566535dd6ef9e14",
    },
    "daily_2019_2020": {
        "name": "GRINS_AQCLIM_points_Italy_y20192020.csv",
        "bytes": 205616090,
        "sha256": "1e31a2b3f5348ea9d16778c9dcd85ca33932f2edb7fa8da553219658aeb29958",
        "snapshot_id": "0764e85908b67536f36335edd3c87691db2601539c079c50a34f89e50b64373d",
    },
    "daily_2021_2022": {
        "name": "GRINS_AQCLIM_points_Italy_y20212022.csv",
        "bytes": 199518781,
        "sha256": "975882323a6db7cf4931f5a97c453ef75029530c3cc995fd6774b2aaad81ad6b",
        "snapshot_id": "acaddfa471c7f5f2084b9e26cfbb5fa3b559979038dd55411b00c1dc0fedc602",
    },
    "daily_2023": {
        "name": "GRINS_AQCLIM_points_Italy_y2023.csv",
        "bytes": 93279418,
        "sha256": "bc1d2cdf4fde4568e8f3948ea87ed1cce65af05340a465f5713ba27b67db01a7",
        "snapshot_id": "89c2c4f090bfcbb34795e97beb14fc9b10f9a2e1ae40424a390f147dc3d00fb0",
    },
}

ARTIFACT_STATIONS = "stations.parquet"
ARTIFACT_GRID = "station_grid.parquet"
ARTIFACT_SUPPORT = "variable_support.parquet"
ARTIFACT_COUNTS = "counts.json"
EXPECTED_ARTIFACT_NAMES = frozenset({
    ARTIFACT_STATIONS,
    ARTIFACT_GRID,
    ARTIFACT_SUPPORT,
    ARTIFACT_COUNTS,
})

CALENDAR_START = "2013-01-01"
CALENDAR_END = "2023-12-31"
CALENDAR_SLOTS = 4017

REGISTRY_COLUMNS = (
    "AirQualityStation",
    "Longitude",
    "Latitude",
    "Altitude",
    "AirQualityStationType",
    "AirQualityStationArea",
    "COD_RIP",
    "COD_REG",
    "COD_PROV",
    "COD_CM",
    "COD_UTS",
    "PRO_COM",
    "PRO_COM_T",
    "COMUNE",
    "Area comune",
)

AQ_STATISTICS = ("min", "q1", "mean", "med", "q3", "max")
AQ_POLLUTANTS = ("CO", "NH3", "NO", "NO2", "O3", "PM10", "PM2.5", "SO2")
CL_PARAMETERS = (
    "blh",
    "lai_hv",
    "lai_lv",
    "rh",
    "ssr",
    "t2m",
    "tp",
    "winddir",
    "windspeed",
)
AQ_COLUMNS = tuple(
    f"AQ_{statistic}_{pollutant}"
    for statistic in AQ_STATISTICS
    for pollutant in AQ_POLLUTANTS
)
CL_COLUMNS = tuple(f"CL_{parameter}" for parameter in CL_PARAMETERS)
VARIABLE_COLUMNS = AQ_COLUMNS + CL_COLUMNS
DAILY_COLUMNS = ("AirQualityStation", "time") + VARIABLE_COLUMNS

CL_UNITS = {
    "blh": "m",
    "lai_hv": "m²/m²",
    "lai_lv": "m²/m²",
    "rh": "%",
    "ssr": "J/m²",
    "t2m": "°C",
    "tp": "m",
    "winddir": "mode (1=N, 2=E, 3=S, 4=W)",
    "windspeed": "m/s",
}
UNITS_NOTE_DOCUMENTED = (
    "GRINS Zenodo record 17605148 Table 2 / Scientific Data "
    "10.1038/s41597-026-07712-3 Table 5; source-documented unit, not "
    "independently validated by EDH."
)
UNITS_NOTE_AQ_DOCUMENTED = (
    "GRINS Zenodo record 17605148 caption and Scientific Data "
    "10.1038/s41597-026-07712-3 Table 5; source-documented unit, not "
    "independently validated by EDH."
)
UNITS_NOTE_CO_CONFLICT = (
    "Official sources conflict: GRINS Zenodo record 17605148 caption lists "
    "µg/m³ for all pollutants while Scientific Data "
    "10.1038/s41597-026-07712-3 Table 5 lists mg/m³ for CO (µg/m³ otherwise); "
    "unit unresolved, not independently validated by EDH."
)

GRID_NOTE = (
    "La griglia di righe registra solo le righe giornaliere presenti nei file "
    "sorgente; non è copertura osservata né validità delle misure "
    "(row grid is not observation coverage)."
)
ELIGIBILITY_STATUS = "withheld_pending_reviewed_rule"

STATIONS_COLUMNS = (
    ("station_code", "VARCHAR"),
    ("grins_release", "VARCHAR"),
    ("registry_snapshot_id", "VARCHAR"),
    ("source_row", "INTEGER"),
    ("longitude_raw", "VARCHAR"),
    ("latitude_raw", "VARCHAR"),
    ("altitude_raw", "VARCHAR"),
    ("longitude", "DOUBLE"),
    ("latitude", "DOUBLE"),
    ("altitude", "DOUBLE"),
    ("coordinate_status", "VARCHAR"),
    ("coordinate_reason", "VARCHAR"),
    ("altitude_status", "VARCHAR"),
    ("altitude_unit", "VARCHAR"),
    ("altitude_unit_status", "VARCHAR"),
    ("station_type_raw", "VARCHAR"),
    ("station_area_raw", "VARCHAR"),
    ("cod_rip", "VARCHAR"),
    ("cod_reg", "VARCHAR"),
    ("cod_prov", "VARCHAR"),
    ("cod_cm", "VARCHAR"),
    ("cod_uts", "VARCHAR"),
    ("pro_com_raw", "VARCHAR"),
    ("pro_com_t_raw", "VARCHAR"),
    ("comune_raw", "VARCHAR"),
    ("area_comune_raw", "VARCHAR"),
    ("area_comune_unit_status", "VARCHAR"),
    ("registry_municipality_code", "VARCHAR"),
    ("registry_municipality_name", "VARCHAR"),
    ("registry_municipality_association", "VARCHAR"),
    ("geometric_candidate_status", "VARCHAR"),
)

GRID_COLUMNS = (
    ("station_code", "VARCHAR"),
    ("calendar_start", "VARCHAR"),
    ("calendar_end", "VARCHAR"),
    ("calendar_slots", "INTEGER"),
    ("grid_rows_present", "INTEGER"),
    ("distinct_dates", "INTEGER"),
    ("min_date", "VARCHAR"),
    ("max_date", "VARCHAR"),
    ("missing_calendar_dates", "INTEGER"),
    ("duplicate_day_keys", "INTEGER"),
    ("grid_status", "VARCHAR"),
    ("grid_note", "VARCHAR"),
)

SUPPORT_COLUMNS = (
    ("station_code", "VARCHAR"),
    ("source_column", "VARCHAR"),
    ("variable_family", "VARCHAR"),
    ("variable_kind", "VARCHAR"),
    ("pollutant_or_parameter", "VARCHAR"),
    ("statistic", "VARCHAR"),
    ("column_ordinal", "INTEGER"),
    ("grid_slots", "BIGINT"),
    ("raw_missing_tokens", "BIGINT"),
    ("raw_blank_tokens", "BIGINT"),
    ("non_finite_tokens", "BIGINT"),
    ("non_numeric_tokens", "BIGINT"),
    ("finite_parse_values", "BIGINT"),
    ("finite_zero_values", "BIGINT"),
    ("finite_nonzero_values", "BIGINT"),
    ("eligible_values", "DOUBLE"),
    ("eligibility_status", "VARCHAR"),
    ("documented_units", "VARCHAR"),
    ("units_status", "VARCHAR"),
    ("units_note", "VARCHAR"),
)

MAX_MANIFEST_BYTES = 1024 * 1024
MAX_PIN_BYTES = 1024 * 1024
MAX_REGISTRY_BYTES = 64 * 1024 * 1024
_READ_CHUNK = 1024 * 1024
_SAFE_NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._-]{0,127}")
_SHA256 = re.compile(r"[0-9a-f]{64}")
_COMMIT = re.compile(r"[0-9a-f]{40}")
_NUMBER = re.compile(
    r"^[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?$"
)
_NULL_SENTINEL = "__EDH_GRINS_NULL_SENTINEL_DO_NOT_USE__"
_OPEN_FLAGS = (
    os.O_RDONLY
    | getattr(os, "O_NOFOLLOW", 0)
    | getattr(os, "O_NONBLOCK", 0)
    | getattr(os, "O_CLOEXEC", 0)
)


class GrinsBuildError(ValueError):
    """An explicit structural or path-safety failure in the GRINS build."""

    def __init__(self, message: str, *, code: str = "grins_build_error"):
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


def _guard_output_root(
    inputs_root: Path, pin_path: Path, output_root: Path
) -> Path:
    repo_root = Path(__file__).resolve().parents[2]
    out = Path(output_root).resolve(strict=False)
    inputs = Path(inputs_root).resolve(strict=False)
    pin = Path(pin_path).resolve(strict=False)
    if _is_within(out, repo_root):
        raise GrinsBuildError(
            "output root must be outside the Git worktree; use private scratch space"
        )
    archives = {(repo_root.parent / "environmental-data-storage").resolve(strict=False)}
    env_storage = os.environ.get("EDH_STORAGE")
    if env_storage:
        archives.add(Path(env_storage).resolve(strict=False))
    if "environmental-data-storage" in out.parts:
        raise GrinsBuildError(
            "output root must not be inside the environmental-data-storage archive"
        )
    for archive in archives:
        if _is_within(out, archive) or _is_within(archive, out):
            raise GrinsBuildError(
                "output root must not overlap the environmental-data-storage archive"
            )
    if _is_within(out, inputs) or _is_within(inputs, out):
        raise GrinsBuildError(
            "output root must not overlap the frozen inputs directory"
        )
    if out == pin or _is_within(pin, out):
        raise GrinsBuildError("output root must not contain the pin manifest")
    return out


def _read_pin(pin_path: Path) -> dict[str, object]:
    try:
        descriptor = os.open(pin_path, _OPEN_FLAGS)
    except FileNotFoundError as error:
        raise GrinsBuildError("pin manifest is missing") from error
    except OSError as error:
        if error.errno == errno.ELOOP:
            raise GrinsBuildError("pin manifest is a symlink and is not accepted") from error
        raise GrinsBuildError(
            f"pin manifest cannot be opened: {error.strerror or error}"
        ) from error
    try:
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode):
            raise GrinsBuildError("pin manifest is not a regular file")
        if info.st_size > MAX_PIN_BYTES:
            raise GrinsBuildError("pin manifest exceeds the byte limit")
        with os.fdopen(descriptor, "rb", closefd=False) as file:
            raw = file.read(MAX_PIN_BYTES + 1)
        after = os.fstat(descriptor)
    except GrinsBuildError:
        raise
    except OSError as error:
        raise GrinsBuildError(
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
        raise GrinsBuildError("pin manifest changed while being read")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise GrinsBuildError("pin manifest is not valid UTF-8") from error
    try:
        document = json.loads(
            text,
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )
    except (json.JSONDecodeError, ValueError) as error:
        raise GrinsBuildError(f"pin manifest is not valid JSON: {error}") from error
    if not isinstance(document, dict):
        raise GrinsBuildError("pin manifest must be a JSON object")
    return document


def _validate_pin(document: dict[str, object]) -> dict[str, dict[str, object]]:
    expected_keys = {
        "schema_version",
        "ws1_commit",
        "ws2_commit",
        "grins_release",
        "files",
    }
    if set(document) != expected_keys:
        raise GrinsBuildError(
            "pin manifest keys do not match the documented GRINS pin schema"
        )
    if type(document["schema_version"]) is not int or document["schema_version"] != 1:
        raise GrinsBuildError("pin manifest schema_version must be 1")
    expected_commits = EXPECTED_EVIDENCE_COMMITS
    for key in ("ws1_commit", "ws2_commit"):
        value = document[key]
        if not isinstance(value, str) or _COMMIT.fullmatch(value) is None:
            raise GrinsBuildError(f"pin manifest {key} is not a 40-hex commit")
        if expected_commits.get(key) != value:
            raise GrinsBuildError(
                f"pin manifest {key} does not reference the documented commit"
            )
    grins_release = document["grins_release"]
    if not isinstance(grins_release, str) or not grins_release.strip():
        raise GrinsBuildError("pin manifest grins_release must be a non-empty string")
    if grins_release != EXPECTED_GRINS_RELEASE:
        raise GrinsBuildError(
            "pin manifest grins_release does not match the documented release"
        )
    raw_files = document["files"]
    if not isinstance(raw_files, list):
        raise GrinsBuildError("pin manifest files must be a list")
    expected_inputs = EXPECTED_INPUTS
    expected_roles = {REGISTRY_ROLE, *DAILY_ROLES}
    if set(expected_inputs) != expected_roles:
        raise GrinsBuildError("documented input specification is incomplete")
    entries: dict[str, dict[str, object]] = {}
    seen_names: set[str] = set()
    entry_keys = {"name", "bytes", "sha256", "role", "snapshot_id"}
    for index, entry in enumerate(raw_files):
        if not isinstance(entry, dict) or set(entry) != entry_keys:
            raise GrinsBuildError(
                f"pin manifest files[{index}] must contain exactly "
                "name, bytes, sha256, role and snapshot_id"
            )
        name = entry["name"]
        role = entry["role"]
        size = entry["bytes"]
        digest = entry["sha256"]
        snapshot_id = entry["snapshot_id"]
        if not isinstance(name, str) or _SAFE_NAME.fullmatch(name) is None:
            raise GrinsBuildError(
                f"pin manifest files[{index}] name must be a safe basename"
            )
        if not isinstance(role, str) or _SAFE_NAME.fullmatch(role) is None:
            raise GrinsBuildError(
                f"pin manifest files[{index}] role must be a safe identifier"
            )
        if type(size) is not int or size < 0:
            raise GrinsBuildError(
                f"pin manifest files[{index}] bytes must be a non-negative integer"
            )
        if not isinstance(digest, str) or _SHA256.fullmatch(digest) is None:
            raise GrinsBuildError(
                f"pin manifest files[{index}] sha256 is invalid"
            )
        if not isinstance(snapshot_id, str) or _SHA256.fullmatch(snapshot_id) is None:
            raise GrinsBuildError(
                f"pin manifest files[{index}] snapshot_id is invalid"
            )
        if role in entries:
            raise GrinsBuildError(
                f"pin manifest contains duplicate role {role!r}"
            )
        if name in seen_names:
            raise GrinsBuildError(
                f"pin manifest contains duplicate file name {name!r}"
            )
        seen_names.add(name)
        entries[role] = entry
    if set(entries) != expected_roles:
        raise GrinsBuildError(
            "pin manifest file roles do not match the documented file set"
        )
    for role in sorted(expected_roles):
        expected = expected_inputs[role]
        entry = entries[role]
        for field in ("name", "bytes", "sha256", "snapshot_id"):
            if entry[field] != expected[field]:
                raise GrinsBuildError(
                    f"pin manifest {role} {field} does not match the documented pin"
                )
    return entries


def _load_and_verify_inputs(
    inputs_root: str | Path,
    pin_path: str | Path,
) -> tuple[dict[str, object], dict[str, str], bytes]:
    document = _read_pin(Path(pin_path))
    entries = _validate_pin(document)
    root = Path(inputs_root)
    try:
        resolved = root.resolve(strict=True)
    except OSError as error:
        raise GrinsBuildError(
            "frozen input root is missing or unreadable"
        ) from error
    if not resolved.is_dir():
        raise GrinsBuildError("frozen input root is not a directory")
    root_flags = (
        os.O_RDONLY
        | getattr(os, "O_DIRECTORY", 0)
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_CLOEXEC", 0)
    )
    try:
        root_fd = os.open(resolved, root_flags)
    except OSError as error:
        raise GrinsBuildError(
            f"frozen input root cannot be opened: {error.strerror or error}"
        ) from error
    input_paths: dict[str, str] = {}
    registry_chunks: list[bytes] = []
    try:
        for role in (REGISTRY_ROLE, *DAILY_ROLES):
            spec = entries[role]
            name = str(spec["name"])
            expected_size = int(spec["bytes"])
            expected_sha = str(spec["sha256"])
            try:
                descriptor = os.open(name, _OPEN_FLAGS, dir_fd=root_fd)
            except FileNotFoundError as error:
                raise GrinsBuildError(f"frozen input {name!r} is missing") from error
            except OSError as error:
                if error.errno == errno.ELOOP:
                    raise GrinsBuildError(
                        f"frozen input {name!r} is a symlink and is not accepted"
                    ) from error
                raise GrinsBuildError(
                    f"frozen input {name!r} cannot be opened: "
                    f"{error.strerror or error}"
                ) from error
            capture = role == REGISTRY_ROLE
            if capture and expected_size > MAX_REGISTRY_BYTES:
                os.close(descriptor)
                raise GrinsBuildError("registry input exceeds the bounded read limit")
            try:
                info = os.fstat(descriptor)
                if not stat.S_ISREG(info.st_mode):
                    raise GrinsBuildError(
                        f"frozen input {name!r} is not a regular file"
                    )
                if info.st_size != expected_size:
                    raise GrinsBuildError(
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
                            raise GrinsBuildError(
                                f"frozen input {name!r} exceeds its declared size"
                            )
                        hasher.update(chunk)
                        if capture:
                            registry_chunks.append(chunk)
                after = os.fstat(descriptor)
            except GrinsBuildError:
                raise
            except OSError as error:
                raise GrinsBuildError(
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
                raise GrinsBuildError(
                    f"frozen input {name!r} changed while being verified"
                )
            if hasher.hexdigest() != expected_sha:
                raise GrinsBuildError(
                    f"frozen input {name!r} SHA-256 checksum mismatch"
                )
            input_paths[role] = str(resolved / name)
    finally:
        os.close(root_fd)
    return document, input_paths, b"".join(registry_chunks)


def _parse_number(text: str) -> tuple[float | None, str | None]:
    stripped = text.strip()
    if stripped == "":
        return None, "blank"
    if stripped.casefold() in {
        "nan", "+nan", "-nan", "inf", "+inf", "-inf",
        "infinity", "+infinity", "-infinity",
    }:
        return None, "non_finite"
    if _NUMBER.fullmatch(stripped) is None:
        return None, "unparseable"
    try:
        value = float(stripped)
    except ValueError:
        return None, "unparseable"
    if not math.isfinite(value):
        return None, "non_finite"
    return value, None


def _verify_daily_unchanged(
    path: Path,
    filename: str,
    expected_size: int,
    expected_sha: str,
) -> None:
    try:
        descriptor = os.open(path, _OPEN_FLAGS)
    except OSError as error:
        raise GrinsBuildError(
            f"daily input {filename!r} could not be re-verified after parsing"
        ) from error
    try:
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode):
            raise GrinsBuildError(
                f"daily input {filename!r} is no longer a regular file"
            )
        if info.st_size != expected_size:
            raise GrinsBuildError(
                f"daily input {filename!r} changed size during build"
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
                    raise GrinsBuildError(
                        f"daily input {filename!r} changed size during build"
                    )
                hasher.update(chunk)
        after = os.fstat(descriptor)
    except GrinsBuildError:
        raise
    except OSError as error:
        raise GrinsBuildError(
            f"daily input {filename!r} could not be re-verified after parsing"
        ) from error
    finally:
        os.close(descriptor)
    if (
        read != expected_size
        or after.st_size != expected_size
        or after.st_mtime_ns != info.st_mtime_ns
        or after.st_ino != info.st_ino
    ):
        raise GrinsBuildError(
            f"daily input {filename!r} changed while being re-verified"
        )
    if hasher.hexdigest() != expected_sha:
        raise GrinsBuildError(
            f"daily input {filename!r} changed during build (SHA-256 mismatch)"
        )


def _parse_registry(
    registry_bytes: bytes,
    *,
    registry_snapshot_id: str,
    grins_release: str,
) -> tuple[list[dict[str, object]], dict[str, object]]:
    try:
        text = registry_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise GrinsBuildError("station registry CSV is not valid UTF-8") from error
    reader = csv.reader(io.StringIO(text, newline=""))
    try:
        header = next(reader)
    except StopIteration as error:
        raise GrinsBuildError("station registry CSV is empty") from error
    if tuple(header) != REGISTRY_COLUMNS:
        raise GrinsBuildError(
            "station registry CSV header does not match the documented 15 columns"
        )
    parsed: list[dict[str, object]] = []
    seen_codes: set[str] = set()
    for source_row, raw_row in enumerate(reader, start=2):
        if len(raw_row) != len(REGISTRY_COLUMNS):
            raise GrinsBuildError(
                f"station registry row {source_row} has {len(raw_row)} columns; "
                "expected 15"
            )
        raw = dict(zip(REGISTRY_COLUMNS, raw_row, strict=True))
        station_code = raw["AirQualityStation"]
        if station_code.strip() == "":
            raise GrinsBuildError(
                f"station registry row {source_row} has an empty AirQualityStation"
            )
        if station_code in seen_codes:
            raise GrinsBuildError(
                f"station registry contains duplicate AirQualityStation {station_code!r}"
            )
        seen_codes.add(station_code)
        lon_raw = raw["Longitude"]
        lat_raw = raw["Latitude"]
        longitude: float | None = None
        latitude: float | None = None
        coordinate_status: str
        coordinate_reason: str | None
        if lon_raw.strip() == "" or lat_raw.strip() == "":
            coordinate_status = "missing_coordinate"
            coordinate_reason = "blank_coordinate"
        else:
            lon_value, lon_error = _parse_number(lon_raw)
            lat_value, lat_error = _parse_number(lat_raw)
            if lon_error is not None or lat_error is not None:
                coordinate_status = "invalid_coordinate"
                if "non_finite" in {lon_error, lat_error}:
                    coordinate_reason = "non_finite_coordinate"
                else:
                    coordinate_reason = "unparseable_coordinate"
            elif not (
                -180.0 <= lon_value <= 180.0
                and -90.0 <= lat_value <= 90.0
            ):
                coordinate_status = "invalid_coordinate"
                coordinate_reason = "outside_wgs84_bounds"
            else:
                longitude = lon_value
                latitude = lat_value
                coordinate_status = "valid"
                coordinate_reason = None
        alt_raw = raw["Altitude"]
        if alt_raw.strip() == "":
            altitude = None
            altitude_status = "missing"
        else:
            altitude_value, altitude_error = _parse_number(alt_raw)
            if altitude_error is None:
                altitude = altitude_value
                altitude_status = "parsed"
            else:
                altitude = None
                altitude_status = "unparseable"
        parsed.append({
            "station_code": station_code,
            "grins_release": grins_release,
            "registry_snapshot_id": registry_snapshot_id,
            "source_row": source_row,
            "longitude_raw": lon_raw,
            "latitude_raw": lat_raw,
            "altitude_raw": alt_raw,
            "longitude": longitude,
            "latitude": latitude,
            "altitude": altitude,
            "coordinate_status": coordinate_status,
            "coordinate_reason": coordinate_reason,
            "altitude_status": altitude_status,
            "altitude_unit": None,
            "altitude_unit_status": "not_documented",
            "station_type_raw": raw["AirQualityStationType"],
            "station_area_raw": raw["AirQualityStationArea"],
            "cod_rip": raw["COD_RIP"],
            "cod_reg": raw["COD_REG"],
            "cod_prov": raw["COD_PROV"],
            "cod_cm": raw["COD_CM"],
            "cod_uts": raw["COD_UTS"],
            "pro_com_raw": raw["PRO_COM"],
            "pro_com_t_raw": raw["PRO_COM_T"],
            "comune_raw": raw["COMUNE"],
            "area_comune_raw": raw["Area comune"],
            "area_comune_unit_status": "documented_unit_inconsistent_unresolved",
            "registry_municipality_code": raw["PRO_COM_T"],
            "registry_municipality_name": raw["COMUNE"],
            "registry_municipality_association": "source_registry_association",
            "geometric_candidate_status": "not_computed_pending_review",
        })
    pair_counts = Counter(
        (row["longitude"], row["latitude"])
        for row in parsed
        if row["longitude"] is not None and row["latitude"] is not None
    )
    for row in parsed:
        if row["longitude"] is None or row["latitude"] is None:
            continue
        pair = (row["longitude"], row["latitude"])
        if pair_counts[pair] > 1:
            row["coordinate_status"] = "ambiguous_duplicate_coordinate_pair"
            row["coordinate_reason"] = "duplicate_coordinate_pair"
        elif not (
            6.0 <= row["longitude"] <= 19.0
            and 35.0 <= row["latitude"] <= 48.0
        ):
            row["coordinate_status"] = "outside_expected_bbox"
            row["coordinate_reason"] = "outside_expected_italy_bbox"
        else:
            row["coordinate_status"] = "valid"
            row["coordinate_reason"] = None
    parsed.sort(key=lambda row: str(row["station_code"]))
    coordinate_counts = dict(sorted(Counter(
        str(row["coordinate_status"]) for row in parsed
    ).items()))
    altitude_counts = dict(sorted(Counter(
        str(row["altitude_status"]) for row in parsed
    ).items()))
    station_type_counts = dict(sorted(Counter(
        str(row["station_type_raw"]) for row in parsed
    ).items()))
    station_area_counts = dict(sorted(Counter(
        str(row["station_area_raw"]) for row in parsed
    ).items()))
    municipality_count = len({
        str(row["pro_com_t_raw"]) for row in parsed
        if str(row["pro_com_t_raw"]).strip()
    })
    province_count = len({
        str(row["cod_prov"]) for row in parsed
        if str(row["cod_prov"]).strip()
    })
    region_count = len({
        str(row["cod_reg"]) for row in parsed
        if str(row["cod_reg"]).strip()
    })
    counts = {
        "station_count": len(parsed),
        "unique": len({str(row["station_code"]) for row in parsed}),
        "coordinate_status_counts": coordinate_counts,
        "altitude_status_counts": altitude_counts,
        "station_type_counts": station_type_counts,
        "station_area_counts": station_area_counts,
        "municipality_count": municipality_count,
        "province_count": province_count,
        "region_count": region_count,
    }
    return parsed, counts


def _variable_metadata(
    variable_order: tuple[str, ...] | list[str],
) -> list[dict[str, object]]:
    metadata: list[dict[str, object]] = []
    for ordinal, source_column in enumerate(variable_order, start=1):
        if source_column.startswith("AQ_"):
            statistic, pollutant = source_column[3:].split("_", 1)
            variable_family = "air_processed_summary"
            variable_kind = "air_processed_daily_statistic"
            pollutant_or_parameter = pollutant
            statistic_value: str | None = statistic
            if pollutant == "CO":
                documented_units = None
                units_status = "documented_conflict"
                units_note = UNITS_NOTE_CO_CONFLICT
            else:
                documented_units = "µg/m³"
                units_status = "documented"
                units_note = UNITS_NOTE_AQ_DOCUMENTED
        else:
            parameter = source_column[3:]
            variable_family = "climate_covariate"
            variable_kind = "climate_reanalysis_covariate"
            pollutant_or_parameter = parameter
            statistic_value = None
            documented_units = CL_UNITS[parameter]
            units_status = "documented"
            units_note = UNITS_NOTE_DOCUMENTED
        metadata.append({
            "station_code": None,
            "source_column": source_column,
            "variable_family": variable_family,
            "variable_kind": variable_kind,
            "pollutant_or_parameter": pollutant_or_parameter,
            "statistic": statistic_value,
            "column_ordinal": ordinal,
            "grid_slots": None,
            "raw_missing_tokens": None,
            "raw_blank_tokens": None,
            "non_finite_tokens": None,
            "non_numeric_tokens": None,
            "finite_parse_values": None,
            "finite_zero_values": None,
            "finite_nonzero_values": None,
            "eligible_values": None,
            "eligibility_status": ELIGIBILITY_STATUS,
            "documented_units": documented_units,
            "units_status": units_status,
            "units_note": units_note,
        })
    return metadata


def _validate_daily_header(path: Path, filename: str) -> tuple[str, ...]:
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as file:
            reader = csv.reader(file)
            try:
                header = next(reader)
            except StopIteration as error:
                raise GrinsBuildError(f"daily CSV {filename!r} lacks a header") from error
    except UnicodeDecodeError as error:
        raise GrinsBuildError(
            f"daily CSV {filename!r} is not valid UTF-8"
        ) from error
    except OSError as error:
        raise GrinsBuildError(
            f"daily CSV {filename!r} cannot be read: {error.strerror or error}"
        ) from error
    if len(header) != len(set(header)):
        raise GrinsBuildError(f"daily CSV {filename!r} header has duplicate columns")
    if tuple(header[:2]) != ("AirQualityStation", "time"):
        raise GrinsBuildError(
            f"daily CSV {filename!r} header mismatch: expected leading keys "
            "AirQualityStation, time"
        )
    expected_variables = set(VARIABLE_COLUMNS)
    actual_variables = set(header[2:])
    if (
        len(header) != len(DAILY_COLUMNS)
        or actual_variables != expected_variables
    ):
        missing = sorted(expected_variables - actual_variables)
        unexpected = sorted(actual_variables - expected_variables)
        details = []
        if missing:
            details.append("missing " + ", ".join(missing[:5]))
        if unexpected:
            details.append("unexpected " + ", ".join(unexpected[:5]))
        if not details:
            details.append("unexpected column count")
        raise GrinsBuildError(
            f"daily CSV {filename!r} header mismatch: " + "; ".join(details)
        )
    # Source column order is preserved rather than replaced with a canonical
    # order; callers require all partitions to share this exact header order.
    return tuple(header)


def _classify_sql(column: str) -> str:
    identifier = _quote_ident(column)
    return (
        f"CASE WHEN {identifier} IS NULL OR trim({identifier}) = '' THEN 'blank' "
        f"WHEN lower(trim({identifier})) = 'na' THEN 'missing' "
        f"WHEN lower(trim({identifier})) IN "
        "('nan','+nan','-nan','inf','+inf','-inf','infinity','+infinity','-infinity') "
        "THEN 'non_finite' "
        f"WHEN TRY_CAST(trim({identifier}) AS DOUBLE) IS NULL THEN 'non_numeric' "
        f"WHEN NOT isfinite(TRY_CAST(trim({identifier}) AS DOUBLE)) "
        "THEN 'non_finite' ELSE 'finite' END"
    )


def _process_daily(
    input_paths: dict[str, str],
    station_rows: list[dict[str, object]],
    work_dir: Path,
    entries: dict[str, dict[str, object]],
) -> tuple[list[dict[str, object]], list[dict[str, object]], dict[str, object]]:
    import duckdb

    station_codes = sorted(str(row["station_code"]) for row in station_rows)
    daily_stats: list[dict[str, object]] = []
    support_counts: dict[tuple[str, str], list[int]] = {}
    canonical_header: tuple[str, ...] | None = None
    variable_order: tuple[str, ...] | None = None
    with duckdb.connect(":memory:", config={
        "autoload_known_extensions": "false",
        "autoinstall_known_extensions": "false",
        "threads": "1",
        "preserve_insertion_order": "true",
        "memory_limit": "1024MB",
        "temp_directory": str(work_dir),
    }) as database:
        database.execute("CREATE TEMP TABLE registry_codes (station_code VARCHAR)")
        for start in range(0, len(station_codes), 1024):
            batch = station_codes[start:start + 1024]
            database.execute(
                "INSERT INTO registry_codes SELECT unnest(?::VARCHAR[])",
                [batch],
            )
        database.execute(
            "CREATE TEMP TABLE seen_days (station_code VARCHAR, day VARCHAR)"
        )
        for file_index, role in enumerate(DAILY_ROLES):
            path = Path(input_paths[role])
            filename = str(entries[role]["name"])
            header = _validate_daily_header(path, filename)
            if canonical_header is None:
                canonical_header = header
                variable_order = header[2:]
            elif header != canonical_header:
                raise GrinsBuildError(
                    f"daily CSV {filename!r} header order differs from the first "
                    "partition; partition headers must share exact column order"
                )
            view_name = f"daily_raw_{file_index}"
            try:
                relation = database.read_csv(
                    str(path),
                    header=True,
                    all_varchar=True,
                    normalize_names=False,
                )
                if tuple(relation.columns) != canonical_header:
                    raise GrinsBuildError(
                        f"daily CSV {filename!r} header does not match after parsing"
                    )
                relation.create_view(view_name, replace=True)
            except GrinsBuildError:
                raise
            except Exception as error:
                raise GrinsBuildError(
                    f"daily CSV {filename!r} could not be read as CSV: {error}"
                ) from error
            try:
                bad_rows = database.execute(f"""
                    SELECT COUNT(*) FROM {view_name} AS src
                    WHERE src."AirQualityStation" IS NULL
                       OR trim(src."AirQualityStation") = ''
                       OR src."time" IS NULL
                       OR regexp_full_match(
                            src."time", '[0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}}'
                          ) IS NOT TRUE
                       OR TRY_CAST(src."time" AS DATE) IS NULL
                       OR strftime(TRY_CAST(src."time" AS DATE), '%Y-%m-%d')
                          <> src."time"
                       OR TRY_CAST(src."time" AS DATE)
                          < DATE '{CALENDAR_START}'
                       OR TRY_CAST(src."time" AS DATE)
                          > DATE '{CALENDAR_END}'
                       OR NOT EXISTS (
                            SELECT 1 FROM registry_codes rc
                            WHERE rc.station_code = src."AirQualityStation"
                       )
                """).fetchone()[0]
                if bad_rows:
                    raise GrinsBuildError(
                        f"daily CSV {filename!r} contains invalid dates or "
                        "orphan station rows"
                    )
                row_count, min_date, max_date = database.execute(
                    f'SELECT COUNT(*), MIN("time"), MAX("time") '
                    f"FROM {view_name}"
                ).fetchone()
                database.execute(
                    f'INSERT INTO seen_days SELECT "AirQualityStation", "time" '
                    f"FROM {view_name}"
                )
                names_literal = (
                    "["
                    + ", ".join(_sql_literal(c) for c in variable_order)
                    + "]"
                )
                values_literal = (
                    "["
                    + ", ".join(_quote_ident(c) for c in variable_order)
                    + "]"
                )
                long_sql = f"""
                    SELECT station_code, source_column, raw_value,
                           {_classify_sql("raw_value")} AS cls,
                           TRY_CAST(trim(raw_value) AS DOUBLE) AS num
                    FROM (
                        SELECT "AirQualityStation" AS station_code,
                               unnest({names_literal}::VARCHAR[])
                                   AS source_column,
                               unnest({values_literal}) AS raw_value
                        FROM {view_name}
                    ) AS expanded
                """
                support_sql = f"""
                    SELECT station_code, source_column,
                        SUM(CASE WHEN cls = 'missing' THEN 1 ELSE 0 END)
                            AS raw_missing,
                        SUM(CASE WHEN cls = 'blank' THEN 1 ELSE 0 END)
                            AS raw_blank,
                        SUM(CASE WHEN cls = 'non_finite' THEN 1 ELSE 0 END)
                            AS non_finite,
                        SUM(CASE WHEN cls = 'non_numeric' THEN 1 ELSE 0 END)
                            AS non_numeric,
                        SUM(CASE WHEN cls = 'finite' THEN 1 ELSE 0 END)
                            AS finite_parse,
                        SUM(CASE WHEN cls = 'finite' AND num = 0.0 THEN 1 ELSE 0 END)
                            AS finite_zero
                    FROM ({long_sql}) AS classified
                    GROUP BY station_code, source_column
                """
                aggregate_rows = database.execute(support_sql).fetchall()
            except GrinsBuildError:
                raise
            except Exception as error:
                raise GrinsBuildError(
                    f"daily CSV {filename!r} could not be processed: {error}"
                ) from error
            ordinal_by_column = {
                column: idx
                for idx, column in enumerate(variable_order, start=1)
            }
            for row in aggregate_rows:
                station_code = str(row[0])
                source_column = str(row[1])
                if source_column not in ordinal_by_column:
                    raise GrinsBuildError(
                        f"daily CSV {filename!r} produced an unexpected source column"
                    )
                values = [int(value) for value in row[2:8]]
                key = (station_code, source_column)
                if key not in support_counts:
                    support_counts[key] = [0, 0, 0, 0, 0, 0]
                target = support_counts[key]
                for offset in range(6):
                    target[offset] += values[offset]
            _verify_daily_unchanged(
                path,
                filename,
                int(entries[role]["bytes"]),
                str(entries[role]["sha256"]),
            )
            daily_stats.append({
                "role": role,
                "snapshot_id": str(entries[role]["snapshot_id"]),
                "filename": filename,
                "row_count": int(row_count),
                "min_date": min_date,
                "max_date": max_date,
            })

        duplicate_rows = database.execute("""
            SELECT COUNT(*) FROM (
                SELECT station_code, day, COUNT(*) AS count
                FROM seen_days GROUP BY 1, 2 HAVING COUNT(*) > 1 LIMIT 1
            )
        """).fetchone()[0]
        if duplicate_rows:
            raise GrinsBuildError(
                "daily CSVs contain duplicate (station, date) keys"
            )
        total_rows, distinct_dates, global_min, global_max = database.execute(
            "SELECT COUNT(*), COUNT(DISTINCT day), MIN(day), MAX(day) "
            "FROM seen_days"
        ).fetchone()
        station_grid_stats = {
            str(row[0]): (
                int(row[1]),
                int(row[2]),
                row[3],
                row[4],
            )
            for row in database.execute(
                "SELECT station_code, COUNT(*), COUNT(DISTINCT day), "
                "MIN(day), MAX(day) FROM seen_days GROUP BY 1"
            ).fetchall()
        }

    grid_rows: list[dict[str, object]] = []
    grid_status_counts: Counter[str] = Counter()
    for station_code in station_codes:
        present, distinct, min_date, max_date = station_grid_stats.get(
            station_code, (0, 0, None, None)
        )
        missing = CALENDAR_SLOTS - distinct
        grid_status = (
            "complete_calendar_grid"
            if present == CALENDAR_SLOTS and distinct == CALENDAR_SLOTS
            else "partial_calendar_grid"
        )
        grid_status_counts[grid_status] += 1
        grid_rows.append({
            "station_code": station_code,
            "calendar_start": CALENDAR_START,
            "calendar_end": CALENDAR_END,
            "calendar_slots": CALENDAR_SLOTS,
            "grid_rows_present": present,
            "distinct_dates": distinct,
            "min_date": min_date,
            "max_date": max_date,
            "missing_calendar_dates": missing,
            "duplicate_day_keys": 0,
            "grid_status": grid_status,
            "grid_note": GRID_NOTE,
        })

    if variable_order is None:
        raise GrinsBuildError("no daily CSV partitions were processed")
    metadata = _variable_metadata(variable_order)
    support_rows: list[dict[str, object]] = []
    family_counts: Counter[str] = Counter()
    totals = {
        "grid_slots": 0,
        "raw_missing_tokens": 0,
        "raw_blank_tokens": 0,
        "non_finite_tokens": 0,
        "non_numeric_tokens": 0,
        "finite_parse_values": 0,
        "finite_zero_values": 0,
        "finite_nonzero_values": 0,
        "eligible_values": None,
    }
    for station_code in station_codes:
        grid_slots = station_grid_stats.get(station_code, (0, 0, None, None))[0]
        for meta in metadata:
            ordinal = int(meta["column_ordinal"])
            counts = support_counts.get(
                (station_code, str(meta["source_column"])),
                [0, 0, 0, 0, 0, 0],
            )
            (
                raw_missing,
                raw_blank,
                non_finite,
                non_numeric,
                finite_parse,
                finite_zero,
            ) = (int(value) for value in counts)
            if min(
                raw_missing, raw_blank, non_finite, non_numeric,
                finite_parse, finite_zero,
            ) < 0:
                raise GrinsBuildError("variable support counts are negative")
            if (
                raw_missing + raw_blank + non_finite + non_numeric
                + finite_parse
                != grid_slots
            ):
                raise GrinsBuildError(
                    "variable support counts do not sum to the station grid slots"
                )
            if finite_zero > finite_parse:
                raise GrinsBuildError("finite zero count exceeds finite parse count")
            finite_nonzero = finite_parse - finite_zero
            row = {
                "station_code": station_code,
                "source_column": meta["source_column"],
                "variable_family": meta["variable_family"],
                "variable_kind": meta["variable_kind"],
                "pollutant_or_parameter": meta["pollutant_or_parameter"],
                "statistic": meta["statistic"],
                "column_ordinal": ordinal,
                "grid_slots": grid_slots,
                "raw_missing_tokens": raw_missing,
                "raw_blank_tokens": raw_blank,
                "non_finite_tokens": non_finite,
                "non_numeric_tokens": non_numeric,
                "finite_parse_values": finite_parse,
                "finite_zero_values": finite_zero,
                "finite_nonzero_values": finite_nonzero,
                "eligible_values": None,
                "eligibility_status": ELIGIBILITY_STATUS,
                "documented_units": meta["documented_units"],
                "units_status": meta["units_status"],
                "units_note": meta["units_note"],
            }
            support_rows.append(row)
            family_counts[str(row["variable_family"])] += 1
            totals["grid_slots"] += grid_slots
            totals["raw_missing_tokens"] += raw_missing
            totals["raw_blank_tokens"] += raw_blank
            totals["non_finite_tokens"] += non_finite
            totals["non_numeric_tokens"] += non_numeric
            totals["finite_parse_values"] += finite_parse
            totals["finite_zero_values"] += finite_zero
            totals["finite_nonzero_values"] += finite_nonzero

    counts = {
        "grid": {
            "calendar_start": CALENDAR_START,
            "calendar_end": CALENDAR_END,
            "calendar_slots": CALENDAR_SLOTS,
            "total_rows": int(total_rows),
            "unique_station_day_keys": int(total_rows),
            "distinct_dates": int(distinct_dates),
            "orphan_rows": 0,
            "duplicate_day_keys": 0,
            "min_date": global_min,
            "max_date": global_max,
            "grid_status_counts": dict(sorted(grid_status_counts.items())),
        },
        "variables": {
            "column_count": len(VARIABLE_COLUMNS),
            "aq_column_count": len(AQ_COLUMNS),
            "cl_column_count": len(CL_COLUMNS),
            "family_counts": dict(sorted(family_counts.items())),
            "total_support_rows": len(support_rows),
            "totals": totals,
            "source_columns": [
                {
                    "source_column": meta["source_column"],
                    "variable_family": meta["variable_family"],
                    "variable_kind": meta["variable_kind"],
                    "pollutant_or_parameter": meta["pollutant_or_parameter"],
                    "statistic": meta["statistic"],
                    "column_ordinal": meta["column_ordinal"],
                    "documented_units": meta["documented_units"],
                    "units_status": meta["units_status"],
                    "units_note": meta["units_note"],
                }
                for meta in metadata
            ],
        },
        "daily_partitions": daily_stats,
    }
    return grid_rows, support_rows, counts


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
    sources = (Path(__file__),)
    recipe = {
        source.name: hashlib.sha256(source.read_bytes()).hexdigest()
        for source in sources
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


def build_grins(
    inputs_root: str | Path,
    pin_path: str | Path,
    output_root: str | Path,
) -> BuildResult:
    """Verify the pinned GRINS inputs and seal one immutable build."""
    inputs_path = Path(inputs_root)
    pin = Path(pin_path)
    root = _guard_output_root(inputs_path, pin, Path(output_root))
    document, input_paths, registry_bytes = _load_and_verify_inputs(
        inputs_path, pin
    )
    entries = _validate_pin(document)
    grins_release = str(document["grins_release"])
    registry_snapshot_id = str(entries[REGISTRY_ROLE]["snapshot_id"])

    build_inputs = tuple(
        BuildInput(
            role=role,
            input_id=str(entries[role]["name"]),
            sha256=str(entries[role]["sha256"]),
        )
        for role in (REGISTRY_ROLE, *DAILY_ROLES)
    )

    def write_entries(staging: Path) -> None:
        work_dir = Path(tempfile.mkdtemp(prefix=".grins-work-", dir=staging))
        try:
            station_rows, registry_counts = _parse_registry(
                registry_bytes,
                registry_snapshot_id=registry_snapshot_id,
                grins_release=grins_release,
            )
            grid_rows, support_rows, partial = _process_daily(
                input_paths, station_rows, work_dir, entries
            )
            counts = {
                "schema_version": SCHEMA_VERSION,
                "pin": {
                    "ws1_commit": str(document["ws1_commit"]),
                    "ws2_commit": str(document["ws2_commit"]),
                },
                "grins_release": grins_release,
                "registry": registry_counts,
                "grid": partial["grid"],
                "variables": partial["variables"],
                "daily_partitions": partial["daily_partitions"],
            }
            _write_duckdb_parquet(
                staging / ARTIFACT_STATIONS,
                "stations",
                STATIONS_COLUMNS,
                station_rows,
                work_dir,
            )
            _write_duckdb_parquet(
                staging / ARTIFACT_GRID,
                "station_grid",
                GRID_COLUMNS,
                grid_rows,
                work_dir,
            )
            _write_duckdb_parquet(
                staging / ARTIFACT_SUPPORT,
                "variable_support",
                SUPPORT_COLUMNS,
                support_rows,
                work_dir,
            )
            (staging / ARTIFACT_COUNTS).write_bytes(canonical_json_bytes(counts))
        finally:
            shutil.rmtree(work_dir, ignore_errors=True)

    return build_bundle(root, _build_spec(), build_inputs, write_entries)


build_grins_bundle = build_grins


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build the internal GRINS station structural slice from pinned inputs."
    )
    parser.add_argument("--inputs", required=True, type=Path)
    parser.add_argument("--pin", required=True, type=Path)
    parser.add_argument("--output-root", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        result = build_grins(args.inputs, args.pin, args.output_root)
    except (GrinsBuildError, ValueError, OSError, KeyError, TypeError) as exc:
        print(f"edh.grins_build: {exc}", file=sys.stderr)
        return 2
    sys.stdout.write(json.dumps({
        "version_id": result.version_id,
        "version_dir": str(result.version_dir),
        "reused": result.reused,
    }, ensure_ascii=False, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
