"""Deterministic internal citizen prototype data projection.

``python -m edh.citizen_build --municipality-bundle PATH --grins-bundle PATH
--terms-bundle PATH --atlas-preview PATH --output DIR`` verifies the three
sealed bundles through the existing read-only query facades, reads only
allowlisted projections with DuckDB SELECT statements on the verified Parquet
artifacts, and writes static browser files outside the Git worktree.

The output is internal only and remains withheld from publication. No value is
joined across vintages without an explicit lexical-candidate label, referral
waste numerics are never selected, GRINS eligible values remain withheld, and
geometry is not invented for invalid boundary rows.
"""

from __future__ import annotations

import argparse
import copy
import errno
import json
import math
import os
import re
import stat
import sys
import tempfile
from collections import Counter
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator, Mapping, Sequence

from .grins_query import GrinsQuery, GrinsQueryError
from .municipality_query import MunicipalityQuery, MunicipalityQueryError
from .terms_query import TermsQuery, TermsQueryError

SCHEMA_VERSION = 1
INTERNAL_VISIBILITY = "internal_only"
PUBLICATION_STATE = "withheld"
BOUNDARY_VINTAGE = "2026-01-01"
LAND_ARTIFACT = "land.parquet"
WASTE_ARTIFACT = "waste.parquet"
BOUNDARIES_ARTIFACT = "boundaries.parquet"
STATIONS_ARTIFACT = "stations.parquet"
STATION_GRID_ARTIFACT = "station_grid.parquet"
VARIABLE_SUPPORT_ARTIFACT = "variable_support.parquet"
TERMS_ARTIFACT = "terms.parquet"

MAX_ATLAS_PREVIEW_BYTES = 32 * 1024 * 1024

OUTPUT_FILES = (
    "atlas.json",
    "meta.json",
    "municipalities.geojson",
    "stations.geojson",
    "terms.json",
)

WASTE_SCOPES = ("direct", "referral", "aggregate", "footer", "unknown")

AIR_VARIABLE_KEYS = (
    "no2", "pm10", "pm25", "o3", "co", "so2", "nh3", "no",
)
POLLUTANT_KEYS = {
    "NO2": "no2",
    "PM10": "pm10",
    "PM2.5": "pm25",
    "O3": "o3",
    "CO": "co",
    "SO2": "so2",
    "NH3": "nh3",
    "NO": "no",
}

TERM_ALLOWED_FIELDS = (
    "term_id",
    "raw_token",
    "source_contract",
    "dataset_id",
    "publisher",
    "domain",
    "matrix",
    "role",
    "release",
    "programme",
    "raw_matrix_label",
    "raw_qualifier_label",
    "raw_context_label",
    "cas_syntax_status",
    "documented_vocabulary_notation",
    "documented_vocabulary_label",
    "documented_vocabulary_uri",
    "mapping_status",
    "measurement_comparability",
    "approved_relationship",
    "license",
)

LAND_CLASSES = (
    {"min": 0, "max": 2, "label": "0–2%", "color": "#f7e3b5"},
    {"min": 2, "max": 5, "label": "2–5%", "color": "#f2c97a"},
    {"min": 5, "max": 10, "label": "5–10%", "color": "#eaa94d"},
    {"min": 10, "max": 20, "label": "10–20%", "color": "#dd852d"},
    {"min": 20, "max": 35, "label": "20–35%", "color": "#c6611e"},
    {"min": 35, "max": 55, "label": "35–55%", "color": "#9f3f1a"},
    {"min": 55, "max": 100, "label": "55–100%", "color": "#71240f"},
)

WASTE_CLASSES = (
    {"min": 0, "max": 250, "label": "0–250 t", "color": "#eef7f4"},
    {"min": 250, "max": 1000, "label": "250–1.000 t", "color": "#c7e6dd"},
    {"min": 1000, "max": 3000, "label": "1.000–3.000 t", "color": "#96d0c0"},
    {"min": 3000, "max": 8000, "label": "3.000–8.000 t", "color": "#62b29f"},
    {"min": 8000, "max": 20000, "label": "8.000–20.000 t", "color": "#3b917f"},
    {
        "min": 20000,
        "max": 60000,
        "label": "20.000–60.000 t",
        "color": "#256e61",
    },
    {"min": 60000, "max": None, "label": "≥ 60.000 t", "color": "#164a41"},
)

STATION_VARIABLE_CLASSES = (
    {"min": 0, "max": 0, "label": "0", "color": "#e5e7eb"},
    {"min": 1, "max": 500, "label": "1–500", "color": "#b9d3e6"},
    {"min": 501, "max": 1500, "label": "501–1.500", "color": "#84b3d4"},
    {"min": 1501, "max": 3000, "label": "1.501–3.000", "color": "#4f8fbd"},
    {"min": 3001, "max": None, "label": "3.001+", "color": "#1f5d8c"},
)

STATION_TYPE_CLASSES = (
    {"value": "background", "label": "Background", "color": "#0072B2"},
    {"value": "traffic", "label": "Traffico", "color": "#D55E00"},
    {"value": "industrial", "label": "Industriale", "color": "#CC79A7"},
)

CATEGORIES = (
    {"id": "suolo", "label": "Suolo", "default_layer": "suolo-consumo"},
    {"id": "aria", "label": "Aria", "default_layer": "aria-stazioni"},
    {"id": "acqua", "label": "Acqua", "default_layer": "acqua-indice"},
    {"id": "cibo", "label": "Cibo", "default_layer": "cibo-indice"},
    {"id": "industrie", "label": "Industrie", "default_layer": "industrie-info"},
)

V2_CATEGORIES = (
    {
        "id": "suolo",
        "label": "Suolo",
        "short_label": "Suolo",
        "default_layer": "suolo-consumo",
    },
    {
        "id": "aria",
        "label": "Aria",
        "short_label": "Aria",
        "default_layer": "aria-eea",
    },
    {
        "id": "acqua",
        "label": "Acqua",
        "short_label": "Acqua",
        "default_layer": "acqua-pfas-veneto",
    },
    {
        "id": "cibo",
        "label": "Cibo",
        "short_label": "Cibo",
        "default_layer": "cibo-contaminanti-efsa",
    },
    {
        "id": "siti",
        "label": "Siti contaminati",
        "short_label": "Siti",
        "default_layer": "siti-mosaico",
    },
)

V2_NEW_LAYER_ORDER = (
    "aria-eea",
    "aria-fvg",
    "aria-puglia",
    "acqua-pfas-veneto",
    "acqua-veneto-fiumi",
    "acqua-veneto-laghi",
    "acqua-fvg-sotterranee",
    "acqua-fvg-superficiali",
    "acqua-lombardia",
    "acqua-puglia-potabile",
    "cibo-contaminanti-efsa",
    "cibo-pesticidi-efsa",
    "siti-mosaico",
)
V2_NEW_LAYER_IDS = frozenset(V2_NEW_LAYER_ORDER)

V2_COUNT_INT_FIELDS = (
    "aria_eea_stations",
    "aria_eea_rows",
    "aria_fvg_stations",
    "aria_fvg_rows",
    "aria_puglia_stations",
    "aria_puglia_rows",
    "mosaico_features",
    "acqua_veneto_pfas_points",
    "acqua_veneto_pfas_rows",
    "acqua_veneto_fiumi_stations",
    "acqua_veneto_fiumi_rows",
    "acqua_veneto_laghi_stations",
    "acqua_veneto_laghi_rows",
    "acqua_fvg_sotterranee_points",
    "acqua_fvg_sotterranee_rows",
    "acqua_fvg_superficiali_points",
    "acqua_fvg_superficiali_rows",
    "acqua_lombardia_points",
    "acqua_lombardia_rows",
    "acqua_puglia_potabile_parameters",
    "acqua_puglia_potabile_rows",
    "cibo_efsa_chimici_parameters",
    "cibo_efsa_chimici_records",
    "cibo_efsa_pesticidi_parameters",
    "cibo_efsa_pesticidi_records",
)

V2_GLOBAL_LIMITATIONS = (
    "Anteprima interna (internal_only): pubblicazione ritenuta (withheld); "
    "nessun contenuto è approvato per il rilascio pubblico.",
    "Nessuna richiesta esterna viene effettuata dal frontend: tutti i dati "
    "provengono dai file statici serviti localmente.",
    "Nessuna aggregazione tra fonti, parametri o matrici e nessun join tra "
    "fonti diverse è derivato; i collegamenti tra confini, suolo e rifiuti "
    "restano candidati lessicali non approvati con vintage distinti.",
    "Le classi cromatiche sono classi di visualizzazione (quantili o "
    "categorie della fonte), non soglie normative, sanitarie o di rischio; "
    "nessun punteggio composito, stima di esposizione o rischio è derivato.",
    "Dati mancanti, sotto-soglia/limite e valori pari a zero restano distinti; "
    "i valori assenti non vengono inventati o interpolati.",
    "EEA: la sentinella -9999 non è mai tracciata come concentrazione; i "
    "codici di validità e verifica sono grezzi e l'incrocio coordinate con "
    "il registro GRINS è candidato (16 stazioni senza coordinata).",
    "Aria FVG/Puglia: i duplicati esatti della fonte sono divulgati e rimossi "
    "solo dalla serie mostrata; i flag fonte non sono soglie.",
    "Acque: i valori < LOQ/limite e (-) sono categorie distinte e mai zero; "
    "le somme PFAS sono quelle dichiarate dalla fonte; nessuna aggregazione "
    "tra anni, matrici o parametri.",
    "MOSAICO: i punti sono procedimenti amministrativi, non siti unici o "
    "prevalenza; le date 01/01/1970 sono un valore epoca segnalato e le "
    "coordinate convenzionali restano un flag della fonte.",
    "Cibo EFSA: solo conteggi, nessuna scala di concentrazione (resVal/resLOQ "
    "non proiettati) e nessuna geografia; etichette da vocabolario interno "
    "SSD2/FoodEx2 MTX 12.0 non release-matched, diritti FoodEx2 non chiariti; "
    "label_it sono traduzioni UI, non identità approvate.",
    "Acqua potabile Puglia: i conteggi sono record di analisi, non tassi di "
    "conformità; 2024/2025 intake-only esclusi.",
    "Basemap: Natural Earth (pubblico dominio) locale, geometrie semplificate "
    "per la sola visualizzazione e nessuna richiesta esterna.",
)

CURATED_SUBSTANCES = (
    {
        "id": "no2",
        "label": "NO₂",
        "name": "Diossido di azoto",
        "kind": "air_pollutant",
        "grins_variable": "NO2",
        "station_property": "var_no2",
        "terms_notation": "NO2",
        "available_geographic": "station_variables",
    },
    {
        "id": "pm10",
        "label": "PM10",
        "name": "Particolato PM10",
        "kind": "air_pollutant",
        "grins_variable": "PM10",
        "station_property": "var_pm10",
        "terms_notation": "PM10",
        "available_geographic": "station_variables",
    },
    {
        "id": "pm25",
        "label": "PM2.5",
        "name": "Particolato fine PM2.5",
        "kind": "air_pollutant",
        "grins_variable": "PM2.5",
        "station_property": "var_pm25",
        "terms_notation": "PM2.5",
        "available_geographic": "station_variables",
    },
    {
        "id": "o3",
        "label": "O₃",
        "name": "Ozono",
        "kind": "air_pollutant",
        "grins_variable": "O3",
        "station_property": "var_o3",
        "terms_notation": "O3",
        "available_geographic": "station_variables",
    },
    {
        "id": "co",
        "label": "CO",
        "name": "Monossido di carbonio",
        "kind": "air_pollutant",
        "grins_variable": "CO",
        "station_property": "var_co",
        "terms_notation": "CO",
        "available_geographic": "station_variables",
    },
    {
        "id": "so2",
        "label": "SO₂",
        "name": "Diossido di zolfo",
        "kind": "air_pollutant",
        "grins_variable": "SO2",
        "station_property": "var_so2",
        "terms_notation": "SO2",
        "available_geographic": "station_variables",
    },
    {
        "id": "nh3",
        "label": "NH₃",
        "name": "Ammoniaca",
        "kind": "air_pollutant",
        "grins_variable": "NH3",
        "station_property": "var_nh3",
        "terms_notation": None,
        "available_geographic": "station_variables",
    },
    {
        "id": "no",
        "label": "NO",
        "name": "Monossido di azoto",
        "kind": "air_pollutant",
        "grins_variable": "NO",
        "station_property": "var_no",
        "terms_notation": None,
        "available_geographic": "station_variables",
    },
    {
        "id": "arsenico",
        "label": "Arsenico",
        "name": "Arsenico",
        "kind": "heavy_metal",
        "grins_variable": None,
        "station_property": None,
        "terms_notation": None,
        "terms_match": ["arsen"],
        "available_geographic": None,
    },
    {
        "id": "piombo",
        "label": "Piombo",
        "name": "Piombo",
        "kind": "heavy_metal",
        "grins_variable": None,
        "station_property": None,
        "terms_notation": None,
        "terms_match": ["piomb"],
        "available_geographic": None,
    },
    {
        "id": "mercurio",
        "label": "Mercurio",
        "name": "Mercurio",
        "kind": "heavy_metal",
        "grins_variable": None,
        "station_property": None,
        "terms_notation": None,
        "terms_match": ["mercur"],
        "available_geographic": None,
    },
    {
        "id": "pfas",
        "label": "PFAS",
        "name": "PFAS (sostanze per- e polifluoroalchiliche)",
        "kind": "pfas",
        "grins_variable": None,
        "station_property": None,
        "terms_notation": None,
        "terms_match": ["perfluor", "pfoa", "pfos"],
        "available_geographic": None,
    },
    {
        "id": "pesticidi",
        "label": "Pesticidi",
        "name": "Pesticidi (residui e principi attivi)",
        "kind": "pesticide",
        "grins_variable": None,
        "station_property": None,
        "terms_notation": None,
        "terms_contracts": ["efsa_pesticides", "arpav_river_pesticides"],
        "available_geographic": None,
    },
)

BASE_SOURCES = (
    {
        "id": "istat-boundaries-2026",
        "label": "ISTAT — Limiti amministrativi comunali",
        "publisher": "ISTAT",
        "period": "2026-01-01",
        "dataset_id": "istat-limiti-amministrativi-2026-generalizzati",
        "role": "boundaries",
        "license": None,
    },
    {
        "id": "ispra-land-2026",
        "label": "ISPRA/SNPA — Dati principali consumo di suolo 2026",
        "publisher": "ISPRA/SNPA",
        "period": "2025",
        "dataset_id": "ispra-consumo-suolo-2026-dati-principali",
        "role": "land",
        "license": None,
    },
    {
        "id": "ispra-waste-2024",
        "label": "ISPRA — Catasto rifiuti urbani comunale 2024",
        "publisher": "ISPRA",
        "period": "2024",
        "dataset_id": "ispra-catasto-rifiuti-urbani-comunale-2024",
        "role": "waste",
        "license": None,
    },
    {
        "id": "grins-aqclim",
        "label": "GRINS AQCLIM — Zenodo 17605148",
        "publisher": "GRINS",
        "period": "2013-2023",
        "dataset_id": "grins-aqclim-station-registry",
        "role": "stations",
        "license": None,
    },
)

ATLAS_SOURCE = {
    "id": "atlas-preview",
    "label": "Anteprima interna di metadati (atlas)",
    "publisher": "Environmental Data Hub",
    "period": None,
    "dataset_id": None,
    "role": "metadata_preview",
    "license": None,
}

GLOBAL_LIMITATIONS = (
    "Anteprima interna (internal_only): pubblicazione ritenuta (withheld); "
    "nessun contenuto è approvato per il rilascio pubblico.",
    "Nessuna richiesta esterna viene effettuata dal frontend: tutti i dati "
    "provengono dai file statici serviti localmente.",
    "I collegamenti tra confini, consumo di suolo e rifiuti sono candidati "
    "lessicali non approvati; i vintage sono distinti (confini 2026-01-01, "
    "suolo 2025, rifiuti 2024).",
    "I comuni con geometria non valida sono esclusi dalla mappa e riportati "
    "nei conteggi; nessuna geometria è inventata.",
    "Rinvii ad aggregazione e aggregati dei rifiuti non sono attribuiti ai "
    "comuni; i valori comunali sono assoluti, non pro capite.",
    "GRINS: i punti sono il registro stazioni, non la copertura di "
    "monitoraggio; non sono pubblicate concentrazioni giornaliere né valori "
    "eleggibili (withheld). I riepiloghi AQ processati possono essere imputati "
    "e l'accuratezza delle coordinate non è documentata.",
    "Indice termini: elenco lessicale di etichette di fonte, senza identità "
    "chimica approvata né comparabilità delle misure; la cifra di controllo "
    "CAS è solo un controllo sintattico.",
    "Le classi cromatiche (definite in questo file con etichette testuali) "
    "sono classi di visualizzazione, non soglie normative, sanitarie o di "
    "rischio; nessun punteggio composito o stima di rischio è derivato.",
    "Dati mancanti e valori nulli sono distinti dallo zero; i valori assenti "
    "non vengono inventati.",
    "Acqua, cibo, PFAS, industrie e siti contaminati non hanno dati "
    "geografici verificati in questa anteprima.",
)

COUNT_INT_FIELDS = (
    "municipalities",
    "valid_geometries",
    "invalid_geometries",
    "land_rows",
    "land_rows_matched_to_boundary",
    "land_rows_unmatched_to_boundary",
    "waste_direct",
    "waste_referral",
    "waste_aggregate",
    "waste_footer",
    "waste_unknown",
    "waste_direct_matched_to_boundary",
    "waste_direct_unmatched_to_boundary",
    "waste_referral_matched_to_boundary",
    "waste_referral_unmatched_to_boundary",
    "municipalities_without_waste_record",
    "stations",
    "station_grid_rows",
    "station_days",
    "station_support_rows",
    "station_mean_variable_rows",
    "station_support_columns",
    "stations_with_any_aq",
    "terms",
    "atlas_datasets",
)

_SAFE_TOKEN = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._-]{0,127}")
_DECIMAL_DOT = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)")
_OPEN_FLAGS = (
    os.O_RDONLY
    | getattr(os, "O_NOFOLLOW", 0)
    | getattr(os, "O_NONBLOCK", 0)
    | getattr(os, "O_CLOEXEC", 0)
)


class CitizenBuildError(ValueError):
    """Explicit failure in the citizen prototype projection build."""

    def __init__(self, message: str, *, code: str = "citizen_build_error"):
        super().__init__(message)
        self.code = code


# ----------------------------------------------------------------------
# Generic helpers
# ----------------------------------------------------------------------
def _sql_literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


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


def canonical_json_bytes(value: object) -> bytes:
    """Return deterministic UTF-8 JSON bytes with sorted keys and no NaN."""
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def parse_decimal_dot(value: object) -> float | None:
    """Parse a source decimal lexeme using a dot separator.

    ``None`` and unparseable values stay ``None``; ``0`` stays ``0.0``.
    Comma decimals, thousands separators, non-finite tokens and exponents are
    rejected rather than guessed.
    """
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
        if not math.isfinite(number):
            return None
        return 0.0 if number == 0 else number
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or _DECIMAL_DOT.fullmatch(text) is None:
        return None
    try:
        number = float(text)
    except ValueError:
        return None
    if not math.isfinite(number):
        return None
    return 0.0 if number == 0 else number


def _require_nonnegative_int(value: object, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise CitizenBuildError(f"{label} must be a non-negative integer")
    return value


def _safe_token(value: object, label: str) -> str:
    if not isinstance(value, str) or _SAFE_TOKEN.fullmatch(value) is None:
        raise CitizenBuildError(f"{label} must be a safe identifier")
    return value


@contextmanager
def _connect() -> Iterator[Any]:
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


def _parquet_sql(path: Path) -> str:
    return f"read_parquet({_sql_literal(str(path))})"


def _fetch_all(
    database: Any,
    sql: str,
    params: Sequence[object] = (),
) -> list[tuple[Any, ...]]:
    try:
        return database.execute(sql, list(params)).fetchall()
    except Exception as error:
        raise CitizenBuildError(
            "verified Parquet artifact could not be read"
        ) from error


def _fetch_one(
    database: Any,
    sql: str,
    params: Sequence[object] = (),
) -> tuple[Any, ...]:
    try:
        row = database.execute(sql, list(params)).fetchone()
    except Exception as error:
        raise CitizenBuildError(
            "verified Parquet artifact could not be read"
        ) from error
    if row is None:
        raise CitizenBuildError(
            "verified Parquet artifact returned no aggregate row"
        )
    return row


def _fetch_rows(
    database: Any,
    sql: str,
    params: Sequence[object] = (),
) -> list[dict[str, Any]]:
    try:
        cursor = database.execute(sql, list(params))
        columns = [entry[0] for entry in cursor.description]
        return [
            dict(zip(columns, row, strict=True))
            for row in cursor.fetchall()
        ]
    except Exception as error:
        raise CitizenBuildError(
            "verified Parquet artifact could not be read"
        ) from error


def _read_regular_file(path: Path, label: str, max_bytes: int) -> bytes:
    try:
        descriptor = os.open(path, _OPEN_FLAGS)
    except FileNotFoundError as error:
        raise CitizenBuildError(f"{label} is missing") from error
    except OSError as error:
        if error.errno == errno.ELOOP:
            raise CitizenBuildError(
                f"{label} is a symlink and is not accepted"
            ) from error
        raise CitizenBuildError(f"{label} cannot be opened") from error
    try:
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode):
            raise CitizenBuildError(f"{label} is not a regular file")
        if info.st_size > max_bytes:
            raise CitizenBuildError(f"{label} exceeds the bounded size")
        with os.fdopen(descriptor, "rb", closefd=False) as handle:
            data = handle.read(max_bytes + 1)
        after = os.fstat(descriptor)
    except CitizenBuildError:
        raise
    except OSError as error:
        raise CitizenBuildError(f"{label} cannot be read") from error
    finally:
        os.close(descriptor)
    if (
        len(data) != info.st_size
        or after.st_size != info.st_size
        or after.st_mtime_ns != info.st_mtime_ns
        or after.st_ino != info.st_ino
    ):
        raise CitizenBuildError(f"{label} changed while being read")
    if len(data) > max_bytes:
        raise CitizenBuildError(f"{label} exceeds the bounded size")
    return data


def _read_atlas_preview(path: Path) -> dict[str, Any]:
    resolved = path.resolve(strict=False)
    if "environmental-data-storage" in resolved.parts:
        raise CitizenBuildError(
            "atlas preview must not be inside the environmental-data-storage "
            "archive"
        )
    raw = _read_regular_file(
        resolved, "atlas preview", MAX_ATLAS_PREVIEW_BYTES
    )
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise CitizenBuildError("atlas preview is not valid UTF-8") from error
    try:
        document = json.loads(
            text,
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )
    except (json.JSONDecodeError, ValueError) as error:
        raise CitizenBuildError("atlas preview is not valid JSON") from error
    if not isinstance(document, dict):
        raise CitizenBuildError("atlas preview must be a JSON object")
    return document


def _guard_output_dir(
    output_dir: Path,
    bundle_dirs: Sequence[Path],
    atlas_path: Path,
    repo_root: Path,
) -> Path:
    raw_output = Path(output_dir)
    if raw_output.exists() and not raw_output.is_dir():
        raise CitizenBuildError("output path must be a directory")
    out = raw_output.resolve(strict=False)
    if _is_within(out, repo_root):
        raise CitizenBuildError(
            "output directory must be outside the Git worktree"
        )
    if "environmental-data-storage" in out.parts:
        raise CitizenBuildError(
            "output directory must not be inside the "
            "environmental-data-storage archive"
        )
    for bundle in bundle_dirs:
        resolved_bundle = Path(bundle).resolve(strict=False)
        if _is_within(out, resolved_bundle) or _is_within(resolved_bundle, out):
            raise CitizenBuildError(
                "output directory must not overlap an input bundle"
            )
    resolved_atlas = Path(atlas_path).resolve(strict=False)
    if _is_within(out, resolved_atlas) or _is_within(resolved_atlas, out):
        raise CitizenBuildError(
            "output directory must not overlap the atlas preview input"
        )
    return out


def _atomic_write(destination: Path, data: bytes) -> None:
    descriptor, temporary_name = tempfile.mkstemp(
        dir=destination.parent,
        prefix=f".{destination.name}.",
        suffix=".tmp",
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)


def _load_geo_modules() -> tuple[Any, Any, Any, Any, Any]:
    try:
        import numpy as np
        from pyproj import Transformer
        from shapely import transform as shapely_transform
        from shapely import wkb as shapely_wkb
        from shapely.geometry import mapping
    except ImportError as error:
        raise CitizenBuildError(
            "optional geo dependencies are required for the citizen build: "
            "install shapely and pyproj (for example: pip install -e '.[geo]')"
        ) from error
    return shapely_wkb, shapely_transform, mapping, Transformer, np


# ----------------------------------------------------------------------
# Municipality projection
# ----------------------------------------------------------------------
def _pad_land_code(value: object) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        value = str(value)
    text = value.strip()
    if not text:
        return None
    return text.zfill(6) if len(text) <= 6 else text


def _index_land_rows(
    land_rows: Sequence[Mapping[str, Any]],
) -> dict[str, dict[str, float | None]]:
    indexed: dict[str, dict[str, float | None]] = {}
    for row in land_rows:
        code = _pad_land_code(row.get("pro_com"))
        if code is None:
            continue
        if code in indexed:
            raise CitizenBuildError(
                "land artifact maps multiple rows to the same padded code"
            )
        indexed[code] = {
            "pct": parse_decimal_dot(row.get("pct_raw_lexeme")),
            "area": parse_decimal_dot(row.get("area_raw_lexeme")),
        }
    return indexed


def _index_waste_direct_rows(
    rows: Sequence[Mapping[str, Any]],
) -> dict[str, dict[str, Any]]:
    indexed: dict[str, dict[str, Any]] = {}
    for row in rows:
        code = row.get("candidate_municipality_code")
        if code is None or code == "":
            continue
        if not isinstance(code, str):
            raise CitizenBuildError(
                "waste direct candidate_municipality_code must be text"
            )
        if code in indexed:
            raise CitizenBuildError(
                "waste artifact maps multiple direct rows to one candidate code"
            )
        indexed[code] = {
            "region": row.get("regione_raw"),
            "total": parse_decimal_dot(row.get("totale_ru_t_value")),
            "population": parse_decimal_dot(row.get("popolazione_value")),
        }
    return indexed


def _index_waste_referral_rows(
    rows: Sequence[Mapping[str, Any]],
) -> dict[str, dict[str, Any]]:
    indexed: dict[str, dict[str, Any]] = {}
    for row in rows:
        code = row.get("candidate_municipality_code")
        if code is None or code == "":
            continue
        if not isinstance(code, str):
            raise CitizenBuildError(
                "waste referral candidate_municipality_code must be text"
            )
        if code in indexed:
            raise CitizenBuildError(
                "waste artifact maps multiple referral rows to one candidate code"
            )
        # Referral numeric columns are never selected or stored.
        indexed[code] = {"region": row.get("regione_raw")}
    return indexed


def _as_wkb(value: object, code: object) -> bytes:
    if isinstance(value, bytes):
        return value
    if isinstance(value, (bytearray, memoryview)):
        return bytes(value)
    raise CitizenBuildError(
        f"valid boundary {code!r} lacks WKB geometry bytes"
    )


def assemble_municipality_projection(
    boundary_rows: Sequence[Mapping[str, Any]],
    land_rows: Sequence[Mapping[str, Any]],
    waste_direct_rows: Sequence[Mapping[str, Any]],
    waste_referral_rows: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Join allowlisted land/waste values to boundaries without geometry I/O.

    Referral rows carry no numeric values. Missing rows stay distinct from
    zero. Invalid boundary geometries are excluded from feature rows and
    reported separately.
    """
    land_index = _index_land_rows(land_rows)
    direct_index = _index_waste_direct_rows(waste_direct_rows)
    referral_index = _index_waste_referral_rows(waste_referral_rows)
    overlap = set(direct_index) & set(referral_index)
    if overlap:
        raise CitizenBuildError(
            "waste artifact maps both direct and referral rows to one code"
        )

    boundary_codes: set[str] = set()
    valid_rows: list[dict[str, Any]] = []
    invalid: list[dict[str, Any]] = []
    for row in boundary_rows:
        code = row.get("pro_com_t")
        if not isinstance(code, str) or not code:
            raise CitizenBuildError(
                "boundary artifact contains an empty or non-text code"
            )
        if code in boundary_codes:
            raise CitizenBuildError("boundary artifact repeats a code")
        boundary_codes.add(code)
        name = row.get("name")
        vintage = row.get("boundary_vintage")
        if not isinstance(vintage, str) or not vintage:
            raise CitizenBuildError(
                "boundary artifact contains a missing boundary_vintage"
            )
        status = row.get("geometry_status")
        if status != "valid":
            invalid.append({"code": code, "name": name})
            continue
        wkb_bytes = _as_wkb(row.get("geometry"), code)
        land = land_index.get(code)
        land_present = land is not None
        if code in direct_index:
            waste_scope = "direct"
            waste_total = direct_index[code]["total"]
            waste_population = direct_index[code]["population"]
            waste_region = direct_index[code]["region"]
        elif code in referral_index:
            waste_scope = "referral"
            waste_total = None
            waste_population = None
            waste_region = referral_index[code]["region"]
        else:
            waste_scope = "none"
            waste_total = None
            waste_population = None
            waste_region = None
        properties = {
            "code": code,
            "name": name,
            "boundary_vintage": vintage,
            "geometry_status": "valid",
            "land_pct": land["pct"] if land_present else None,
            "land_area_ha": land["area"] if land_present else None,
            "land_row_present": land_present,
            "waste_scope": waste_scope,
            "waste_total": waste_total,
            "waste_population": waste_population,
            "waste_region": waste_region,
        }
        valid_rows.append({
            "code": code,
            "name": name,
            "boundary_vintage": vintage,
            "geometry_status": "valid",
            "geometry_wkb": wkb_bytes,
            "properties": properties,
        })

    valid_rows.sort(key=lambda item: item["code"])
    invalid.sort(key=lambda item: item["code"])
    land_matched = sum(1 for code in land_index if code in boundary_codes)
    direct_matched = sum(1 for code in direct_index if code in boundary_codes)
    referral_matched = sum(
        1 for code in referral_index if code in boundary_codes
    )
    without_waste = sum(
        1 for code in boundary_codes
        if code not in direct_index and code not in referral_index
    )
    counts = {
        "municipalities": len(boundary_rows),
        "valid_geometries": len(valid_rows),
        "invalid_geometries": len(invalid),
        "invalid_geometry_municipalities": invalid,
        "land_rows": len(land_rows),
        "land_rows_matched_to_boundary": land_matched,
        "land_rows_unmatched_to_boundary": len(land_rows) - land_matched,
        "waste_direct_matched_to_boundary": direct_matched,
        "waste_direct_unmatched_to_boundary": (
            len(waste_direct_rows) - direct_matched
        ),
        "waste_referral_matched_to_boundary": referral_matched,
        "waste_referral_unmatched_to_boundary": (
            len(waste_referral_rows) - referral_matched
        ),
        "municipalities_without_waste_record": without_waste,
    }
    return {
        "rows": valid_rows,
        "invalid_municipalities": invalid,
        "counts": counts,
    }


def _round_coordinate(value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise CitizenBuildError("geometry coordinate is not numeric")
    number = float(value)
    if not math.isfinite(number):
        raise CitizenBuildError("geometry coordinate is not finite")
    rounded = round(number, 5)
    return 0.0 if rounded == 0 else rounded


def _round_nested_coordinates(value: object) -> list[Any]:
    if not isinstance(value, (list, tuple)):
        raise CitizenBuildError("geometry coordinates have an invalid shape")
    if not value:
        return []
    first = value[0]
    if isinstance(first, (int, float)) and not isinstance(first, bool):
        return [_round_coordinate(item) for item in value]
    return [_round_nested_coordinates(item) for item in value]


def build_municipalities_geojson(
    valid_rows: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Transform verified UTM WKB polygons to simplified WGS84 GeoJSON."""
    shapely_wkb, shapely_transform, mapping, Transformer, np = (
        _load_geo_modules()
    )
    transformer = Transformer.from_crs(
        "EPSG:32632", "EPSG:4326", always_xy=True
    )

    def _transform_coordinates(coordinates: Any) -> Any:
        x, y = transformer.transform(coordinates[:, 0], coordinates[:, 1])
        return np.column_stack([x, y])

    features: list[dict[str, Any]] = []
    for row in sorted(valid_rows, key=lambda item: item["code"]):
        geometry = shapely_wkb.loads(row["geometry_wkb"])
        projected = shapely_transform(geometry, _transform_coordinates)
        simplified = projected.simplify(0.002, preserve_topology=True)
        if simplified.is_empty:
            raise CitizenBuildError(
                f"boundary {row['code']!r} became empty after simplification"
            )
        mapped = mapping(simplified)
        geometry_type = mapped.get("type")
        if geometry_type not in {"Polygon", "MultiPolygon"}:
            raise CitizenBuildError(
                f"boundary {row['code']!r} has unsupported geometry type"
            )
        coordinates = mapped.get("coordinates")
        features.append({
            "type": "Feature",
            "properties": row["properties"],
            "geometry": {
                "type": geometry_type,
                "coordinates": _round_nested_coordinates(coordinates),
            },
        })
    return {"type": "FeatureCollection", "features": features}


# ----------------------------------------------------------------------
# Station projection
# ----------------------------------------------------------------------
def _station_support_entry(
    row: Mapping[str, Any],
) -> dict[str, Any]:
    return {
        "source_column": row.get("source_column"),
        "grid_slots": _require_nonnegative_int(
            row.get("grid_slots"), "station grid_slots"
        ),
        "finite": _require_nonnegative_int(
            row.get("finite_parse_values"), "station finite_parse_values"
        ),
        "raw_missing_tokens": _require_nonnegative_int(
            row.get("raw_missing_tokens"), "station raw_missing_tokens"
        ),
        "finite_zero_values": _require_nonnegative_int(
            row.get("finite_zero_values"), "station finite_zero_values"
        ),
        "unit": row.get("documented_units"),
        "units_status": row.get("units_status"),
        "eligibility_status": row.get("eligibility_status"),
    }


def build_stations_projection(
    station_rows: Sequence[Mapping[str, Any]],
    support_rows: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Build station Points and AQ mean support metadata."""
    variables_by_station: dict[str, dict[str, dict[str, Any]]] = {}
    for row in support_rows:
        code = row.get("station_code")
        if not isinstance(code, str) or not code:
            raise CitizenBuildError(
                "variable_support row contains an invalid station_code"
            )
        pollutant = row.get("pollutant_or_parameter")
        key = POLLUTANT_KEYS.get(pollutant if isinstance(pollutant, str) else "")
        if key is None:
            raise CitizenBuildError(
                "variable_support mean row carries an unexpected pollutant"
            )
        station_variables = variables_by_station.setdefault(code, {})
        if key in station_variables:
            raise CitizenBuildError(
                "variable_support repeats a station mean pollutant row"
            )
        station_variables[key] = _station_support_entry(row)

    station_codes: set[str] = set()
    features: list[dict[str, Any]] = []
    for row in sorted(
        station_rows, key=lambda item: str(item.get("station_code"))
    ):
        code = row.get("station_code")
        if not isinstance(code, str) or not code:
            raise CitizenBuildError(
                "stations artifact contains an invalid station_code"
            )
        if code in station_codes:
            raise CitizenBuildError(
                "stations artifact repeats a station_code"
            )
        station_codes.add(code)
        if row.get("coordinate_status") != "valid":
            raise CitizenBuildError(
                f"station {code!r} lacks a valid registry coordinate"
            )
        longitude = row.get("longitude")
        latitude = row.get("latitude")
        if (
            isinstance(longitude, bool)
            or not isinstance(longitude, (int, float))
            or isinstance(latitude, bool)
            or not isinstance(latitude, (int, float))
            or not math.isfinite(float(longitude))
            or not math.isfinite(float(latitude))
        ):
            raise CitizenBuildError(
                f"station {code!r} lacks finite longitude/latitude"
            )
        station_variables = variables_by_station.get(code, {})
        ordered_variables = {
            key: station_variables[key]
            for key in AIR_VARIABLE_KEYS
            if key in station_variables
        }
        properties: dict[str, Any] = {
            "code": code,
            "municipality": row.get("registry_municipality_name"),
            "municipality_code": row.get("registry_municipality_code"),
            "station_type": row.get("station_type_raw"),
            "station_area": row.get("station_area_raw"),
            "altitude_raw": row.get("altitude_raw"),
            "altitude_status": row.get("altitude_status"),
            "coordinate_status": row.get("coordinate_status"),
            "variable_count": len(ordered_variables),
        }
        for key in AIR_VARIABLE_KEYS:
            entry = ordered_variables.get(key)
            properties[f"var_{key}"] = entry["finite"] if entry else None
        properties["variables"] = ordered_variables
        features.append({
            "type": "Feature",
            "properties": properties,
            "geometry": {
                "type": "Point",
                "coordinates": [float(longitude), float(latitude)],
            },
        })

    extra_stations = set(variables_by_station) - station_codes
    if extra_stations:
        raise CitizenBuildError(
            "variable_support references a station absent from stations"
        )
    stations_with_any = sum(
        1 for variables in variables_by_station.values()
        if any(entry["finite"] > 0 for entry in variables.values())
    )
    stations_by_variable = {
        key: sum(
            1 for variables in variables_by_station.values()
            if variables.get(key, {}).get("finite", 0) > 0
        )
        for key in AIR_VARIABLE_KEYS
    }
    return {
        "geojson": {
            "type": "FeatureCollection",
            "features": features,
        },
        "counts": {
            "stations_with_any_aq": stations_with_any,
            "stations_with_aq_by_variable": stations_by_variable,
            "station_mean_variable_rows": len(support_rows),
        },
    }


# ----------------------------------------------------------------------
# Terms projection
# ----------------------------------------------------------------------
def project_terms(
    term_rows: Sequence[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    """Return the sorted allowlisted terms array preserving raw tokens."""
    seen: set[str] = set()
    selected: list[dict[str, Any]] = []
    for row in term_rows:
        term_id = row.get("term_id")
        if not isinstance(term_id, str) or not term_id:
            raise CitizenBuildError("terms artifact contains an invalid term_id")
        if term_id in seen:
            raise CitizenBuildError("terms artifact repeats a term_id")
        seen.add(term_id)
        selected.append({
            field: row.get(field) for field in TERM_ALLOWED_FIELDS
        })
    selected.sort(key=lambda item: item["term_id"])
    return selected


def _count_by(
    rows: Sequence[Mapping[str, Any]], field: str
) -> dict[str, int]:
    counts: Counter[str] = Counter()
    for row in rows:
        value = row.get(field)
        if not isinstance(value, str) or not value:
            raise CitizenBuildError(
                f"terms artifact contains an invalid {field}"
            )
        counts[value] += 1
    return {key: int(counts[key]) for key in sorted(counts)}


def summarize_terms_sources(
    term_rows: Sequence[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    grouped: dict[str, dict[str, Any]] = {}
    metadata_fields = (
        "dataset_id", "publisher", "release", "programme", "license",
    )
    for row in term_rows:
        contract = row.get("source_contract")
        if not isinstance(contract, str) or not contract:
            raise CitizenBuildError(
                "terms artifact contains an invalid source_contract"
            )
        meta = {field: row.get(field) for field in metadata_fields}
        if contract in grouped and grouped[contract] != meta:
            raise CitizenBuildError(
                "terms artifact repeats a contract with differing metadata"
            )
        grouped[contract] = meta
    sources: list[dict[str, Any]] = []
    for contract in sorted(grouped):
        meta = grouped[contract]
        label = meta["programme"]
        if not isinstance(label, str) or not label:
            label = meta["publisher"]
        sources.append({
            "id": f"terms-{contract}",
            "label": label,
            "publisher": meta["publisher"],
            "period": meta["release"],
            "dataset_id": meta["dataset_id"],
            "role": "terms_index",
            "license": meta["license"],
        })
    return sources


def build_terms_projection(
    term_rows: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    terms = project_terms(term_rows)
    return {
        "terms": terms,
        "terms_by_contract": _count_by(terms, "source_contract"),
        "terms_by_domain": _count_by(terms, "domain"),
        "sources": summarize_terms_sources(terms),
    }


# ----------------------------------------------------------------------
# Atlas summary
# ----------------------------------------------------------------------
def summarize_atlas(preview: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(preview, Mapping):
        raise CitizenBuildError("atlas preview must be a JSON object")
    schema_version = preview.get("schema_version")
    if type(schema_version) is not int or schema_version != SCHEMA_VERSION:
        raise CitizenBuildError("atlas preview schema_version must be 1")
    visibility = _safe_token(preview.get("visibility"), "atlas visibility")
    source_cut = _safe_token(preview.get("source_cut"), "atlas source_cut")
    data = preview.get("data")
    if not isinstance(data, list):
        raise CitizenBuildError("atlas preview data must be a list")
    domain_counts: Counter[str] = Counter()
    availability_counts: Counter[str] = Counter()
    for item in data:
        if not isinstance(item, Mapping):
            raise CitizenBuildError(
                "atlas preview data entries must be objects"
            )
        domain = item.get("domain")
        availability = item.get("availability")
        if not isinstance(domain, str) or not domain.strip():
            raise CitizenBuildError(
                "atlas preview entry lacks a domain"
            )
        if not isinstance(availability, str) or not availability.strip():
            raise CitizenBuildError(
                "atlas preview entry lacks an availability"
            )
        domain_counts[domain] += 1
        availability_counts[availability] += 1
    return {
        "schema_version": SCHEMA_VERSION,
        "visibility": visibility,
        "source_cut": source_cut,
        "dataset_count": len(data),
        "domain_counts": {
            key: int(domain_counts[key]) for key in sorted(domain_counts)
        },
        "availability_counts": {
            key: int(availability_counts[key])
            for key in sorted(availability_counts)
        },
        "publication_state": PUBLICATION_STATE,
    }


# ----------------------------------------------------------------------
# Meta contract
# ----------------------------------------------------------------------
def validate_counts(
    counts: Mapping[str, Any], *, v2: bool = False
) -> None:
    if not isinstance(counts, Mapping):
        raise CitizenBuildError("counts must be a mapping")
    for field in COUNT_INT_FIELDS:
        if field not in counts:
            raise CitizenBuildError(f"counts lacks {field}")
        _require_nonnegative_int(counts[field], f"counts.{field}")
    if v2:
        for field in V2_COUNT_INT_FIELDS:
            if field not in counts:
                raise CitizenBuildError(f"counts lacks {field}")
            _require_nonnegative_int(counts[field], f"counts.{field}")
    invalid = counts.get("invalid_geometry_municipalities")
    if not isinstance(invalid, list):
        raise CitizenBuildError(
            "counts.invalid_geometry_municipalities must be a list"
        )
    for entry in invalid:
        if not isinstance(entry, Mapping):
            raise CitizenBuildError(
                "invalid_geometry_municipalities entries must be objects"
            )
        code = entry.get("code")
        name = entry.get("name")
        if not isinstance(code, str) or not code:
            raise CitizenBuildError(
                "invalid_geometry_municipalities entry lacks code"
            )
        if name is not None and not isinstance(name, str):
            raise CitizenBuildError(
                "invalid_geometry_municipalities entry has a non-text name"
            )
    if len(invalid) != counts["invalid_geometries"]:
        raise CitizenBuildError(
            "invalid_geometry_municipalities length disagrees with "
            "invalid_geometries"
        )
    if counts["valid_geometries"] + counts["invalid_geometries"] != (
        counts["municipalities"]
    ):
        raise CitizenBuildError(
            "valid_geometries + invalid_geometries must equal municipalities"
        )
    if (
        counts["land_rows_matched_to_boundary"]
        + counts["land_rows_unmatched_to_boundary"]
        != counts["land_rows"]
    ):
        raise CitizenBuildError(
            "land row matched/unmatched counts must sum to land_rows"
        )
    if (
        counts["waste_direct_matched_to_boundary"]
        + counts["waste_direct_unmatched_to_boundary"]
        != counts["waste_direct"]
    ):
        raise CitizenBuildError(
            "waste direct matched/unmatched counts must sum to waste_direct"
        )
    if (
        counts["waste_referral_matched_to_boundary"]
        + counts["waste_referral_unmatched_to_boundary"]
        != counts["waste_referral"]
    ):
        raise CitizenBuildError(
            "waste referral matched/unmatched counts must sum to waste_referral"
        )
    if counts["municipalities_without_waste_record"] > counts["municipalities"]:
        raise CitizenBuildError(
            "municipalities_without_waste_record exceeds municipalities"
        )
    if counts["stations_with_any_aq"] > counts["stations"]:
        raise CitizenBuildError(
            "stations_with_any_aq exceeds stations"
        )
    if counts["station_mean_variable_rows"] > counts["station_support_rows"]:
        raise CitizenBuildError(
            "station_mean_variable_rows exceeds station_support_rows"
        )
    stations_by_variable = counts.get("stations_with_aq_by_variable")
    if not isinstance(stations_by_variable, Mapping):
        raise CitizenBuildError(
            "counts.stations_with_aq_by_variable must be an object"
        )
    if set(stations_by_variable) != set(AIR_VARIABLE_KEYS):
        raise CitizenBuildError(
            "counts.stations_with_aq_by_variable keys are incomplete"
        )
    for key in AIR_VARIABLE_KEYS:
        value = _require_nonnegative_int(
            stations_by_variable[key], f"stations_with_aq_by_variable.{key}"
        )
        if value > counts["stations"]:
            raise CitizenBuildError(
                "stations_with_aq_by_variable exceeds stations"
            )
    for field in ("terms_by_contract", "terms_by_domain"):
        mapping = counts.get(field)
        if not isinstance(mapping, Mapping):
            raise CitizenBuildError(f"counts.{field} must be an object")
        if not mapping and counts["terms"] != 0:
            raise CitizenBuildError(f"counts.{field} must be non-empty")
        total = 0
        for key, value in mapping.items():
            if not isinstance(key, str) or not key:
                raise CitizenBuildError(f"counts.{field} has an invalid key")
            total += _require_nonnegative_int(value, f"counts.{field}.{key}")
        if total != counts["terms"]:
            raise CitizenBuildError(
                f"counts.{field} must sum to terms"
            )


def _copy_classes(classes: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    return [copy.deepcopy(dict(item)) for item in classes]


def _format_it_count(value: object) -> str:
    number = _require_nonnegative_int(value, "count")
    return f"{number:,}".replace(",", ".")


def _top_missing_requirements(counts: Mapping[str, Any]) -> dict[str, list[str]]:
    invalid = counts["invalid_geometries"]
    referral = counts["waste_referral"]
    aggregate = counts["waste_aggregate"]
    return {
        "acqua": [
            "Nessun dataset geografico verificato su qualità o concentrazioni "
            "delle acque è acquisito in questa anteprima.",
            "Nessuna revisione approvata di identità, comparabilità o diritti "
            "delle fonti idriche.",
            "Nessun collegamento territoriale o bacino idrografico approvato.",
        ],
        "cibo": [
            "Nessun dato geografico su residui di pesticidi negli alimenti è "
            "acquisito o attribuibile a territori.",
            "Catalogo ufficiale EFSA SSD2 non acquisito o non mappato alla "
            "release 2024.",
            "Nessuna stima di esposizione o rischio alimentare.",
        ],
        "industrie": [
            "Nessun dataset verificato su industrie, emissioni o impianti è "
            "acquisito.",
            "Nessuna mappatura verificata di autorizzazioni, emissioni o "
            "sostanze.",
            "Nessuna inferenza di rischio da prossimità.",
        ],
        "pfas": [
            "I termini PFAS sono solo etichette lessicali di fonte (acque "
            "sotterranee ARPA FVG), senza identità approvata né dati "
            "geografici o concentrazioni.",
            "Nessuna somma, equivalenza o confronto tra composti PFAS.",
        ],
        "siti_contaminati": [
            "Nessun dato verificato su siti contaminati o bonifiche è "
            "acquisito.",
            "Nessuna inferenza di rischio sanitario o ambientale da "
            "prossimità.",
        ],
        "aria": [
            "Regola di eleggibilità GRINS non revisionata: eligible_values "
            "resta ritenuto (withheld).",
            "Nessuna concentrazione giornaliera, media osservata o copertura "
            "di monitoraggio è pubblicata.",
            "Accuratezza ed epoca delle coordinate non documentate; nessuna "
            "verifica geometrica.",
        ],
        "suolo": [
            "Join lessicale tra confini, suolo e rifiuti non approvato; "
            "vintage distinti (confini 2026-01-01, suolo 2025, rifiuti 2024).",
            f"Rinvii ({referral}) e aggregati ({aggregate}) dei rifiuti "
            "esclusi dai valori comunali.",
            f"{invalid} comuni con geometria non valida esclusi dalla mappa.",
        ],
        "sostanze": [
            "Identità chimica, comparabilità delle misure e relazioni tra "
            "fonti non approvate.",
            "terms_match e terms_contracts sono filtri lessicali di ricerca, "
            "non identità né equivalenze.",
            "La cifra di controllo CAS è solo un controllo sintattico di "
            "formato.",
        ],
    }


def _top_missing_requirements_v2(counts: Mapping[str, Any]) -> dict[str, list[str]]:
    invalid = counts["invalid_geometries"]
    referral = counts["waste_referral"]
    aggregate = counts["waste_aggregate"]
    return {
        "acqua": [
            "Nessuna revisione approvata di identità, comparabilità o diritti "
            "delle fonti idriche; nessuna aggregazione tra fonti o matrici.",
            "Nessun collegamento territoriale o bacino idrografico approvato.",
            "Trattamento dei valori < LOQ e (-) e delle somme PFAS fonte non "
            "approvato.",
        ],
        "cibo": [
            "Nessuna geografia di campionamento o attribuzione territoriale.",
            "Diritti del vocabolario FoodEx2 e release-match SSD2/FoodEx2 non "
            "chiariti; etichette interne non approvate.",
            "Nessuna stima di esposizione, conformità o rischio alimentare; "
            "nessuna scala di concentrazione esposta.",
        ],
        "industrie": [
            "Nessun dataset verificato su industrie, emissioni o impianti è "
            "acquisito.",
            "Nessuna mappatura verificata di autorizzazioni, emissioni o "
            "sostanze.",
            "Nessuna inferenza di rischio da prossimità.",
        ],
        "pfas": [
            "Il livello PFAS Veneto espone campioni grezzi e somme dichiarate "
            "dalla fonte; nessuna equivalenza o somma è calcolata dal sistema.",
            "Trattamento umano di < LOQ, (-) e isomeri non approvato.",
        ],
        "siti_contaminati": [
            "I punti MOSAICO sono procedimenti amministrativi, non siti unici o "
            "prevalenza; nessuna inferenza di rischio sanitario o ambientale.",
            "Licenza di dettaglio del livello MOSAICO e copertura territoriale "
            "da chiarire.",
        ],
        "aria": [
            "Regola di eleggibilità GRINS non revisionata: eligible_values "
            "resta ritenuto (withheld).",
            "EEA: coordinate ufficiali delle stazioni non acquisite (incrocio "
            "candidato GRINS, 16 stazioni senza coordinata).",
            "Nessuna aggregazione oraria/giornaliera o confronto tra reti e "
            "inquinanti.",
        ],
        "suolo": [
            "Join lessicale tra confini, suolo e rifiuti non approvato; "
            "vintage distinti (confini 2026-01-01, suolo 2025, rifiuti 2024).",
            f"Rinvii ({referral}) e aggregati ({aggregate}) dei rifiuti "
            "esclusi dai valori comunali.",
            f"{invalid} comuni con geometria non valida esclusi dalla mappa.",
        ],
        "sostanze": [
            "Identità chimica, comparabilità delle misure e relazioni tra "
            "fonti non approvate.",
            "terms_match e terms_contracts sono filtri lessicali di ricerca, "
            "non identità né equivalenze.",
            "La cifra di controllo CAS è solo un controllo sintattico di "
            "formato.",
        ],
    }


def _build_meta_layers(
    counts: Mapping[str, Any],
    *,
    v2: bool = False,
    environment: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    invalid = counts["invalid_geometries"]
    referral = counts["waste_referral"]
    aggregate = counts["waste_aggregate"]
    waste_direct = counts["waste_direct"]
    waste_direct_matched = counts["waste_direct_matched_to_boundary"]
    waste_direct_unmatched = counts["waste_direct_unmatched_to_boundary"]
    referral_label = _format_it_count(referral)
    aggregate_label = _format_it_count(aggregate)
    direct_label = _format_it_count(waste_direct)
    direct_matched_label = _format_it_count(waste_direct_matched)
    direct_unmatched_label = _format_it_count(waste_direct_unmatched)
    suolo_consumo = {
        "id": "suolo-consumo",
        "category": "suolo",
        "label": "Consumo di suolo 2025",
        "short_label": "Consumo di suolo",
        "kind": "municipality_choropleth",
        "available": True,
        "property": "land_pct",
        "value_format": "percent",
        "period": "2025",
        "period_label": "2025",
        "source": "ISPRA/SNPA — Dati principali consumo di suolo 2026",
        "source_short": "ISPRA/SNPA · 2025",
        "unit": "% del territorio comunale",
        "description": (
            "Percentuale del territorio comunale classificata come suolo "
            "consumato nel 2025 secondo ISPRA/SNPA. Il valore è una "
            "dichiarazione della fonte riferita al comune e viene mostrato "
            "sul confine comunale ISTAT con vintage 2026-01-01."
        ),
        "caveat": (
            "Il collegamento tra il codice comunale del suolo (PRO_COM) e il "
            "confine 2026-01-01 è un candidato lessicale non approvato e i "
            "due riferimenti temporali sono distinti. Le classi cromatiche "
            "sono classi di visualizzazione, non soglie normative, sanitarie "
            "o di rischio."
        ),
        "limitations": [
            "Join lessicale per codice comunale (PRO_COM con zeri iniziali "
            "ripristinati) non approvato; nessuna equivalenza territoriale "
            "storica è affermata.",
            "Vintage separati: confini amministrativi 2026-01-01, indicatore "
            "di consumo di suolo 2025.",
            f"{invalid} comuni con geometria non valida non sono "
            "rappresentati sulla mappa.",
            "Le classi di colore sono classi di visualizzazione, non soglie "
            "né giudizi.",
            "Nessuna stima di rischio, salute o confronto temporale è "
            "derivata.",
            "Anteprima interna: pubblicazione ritenuta (withheld).",
        ],
        "provenance": [
            "Confini: ISTAT — Limiti amministrativi comunali, vintage "
            "2026-01-01 (EPSG:32632 trasformato in EPSG:4326 WGS 84, "
            "semplificazione 0,002°, coordinate arrotondate a 5 decimali).",
            "Indicatore: ISPRA/SNPA — Dati principali consumo di suolo 2026, "
            "foglio Comuni_2006_2025, campo percentuale 2025.",
            "Join lessicale: codice PRO_COM della fonte riportato a 6 cifre "
            "e confrontato con il codice comune ISTAT.",
        ],
        "classes": _copy_classes(LAND_CLASSES),
        "missing_label": "Valore di consumo suolo non disponibile",
        "missing_note": (
            f"{invalid} comuni con geometria non valida non sono "
            "rappresentati sulla mappa."
        ),
    }
    suolo_rifiuti = {
        "id": "suolo-rifiuti",
        "category": "suolo",
        "label": "Rifiuti urbani 2024",
        "short_label": "Rifiuti urbani",
        "kind": "municipality_choropleth",
        "available": True,
        "property": "waste_total",
        "value_format": "tonnes",
        "period": "2024",
        "period_label": "2024",
        "source": "ISPRA — Catasto rifiuti urbani comunale 2024",
        "source_short": "ISPRA · 2024",
        "unit": "tonnellate (record diretti)",
        "description": (
            "Rifiuti urbani totali in tonnellate dichiarati da ISPRA per il "
            "2024 nei soli record comunali diretti. I comuni con rinvio ad "
            "aggregazione o senza record diretto non ricevono un valore."
        ),
        "caveat": (
            f"Solo {direct_matched_label} dei {direct_label} record diretti "
            "di rifiuti urbani corrispondono a un confine comunale "
            "2026-01-01 tramite join lessicale candidato (non approvato); "
            f"{direct_unmatched_label} record diretti restano senza "
            "corrispondenza e non sono mostrati né attribuiti. I rinvii ad "
            f"aggregazione ({referral_label}) sono ritenuti (withheld) e "
            "non espongono valori numerici; gli aggregati "
            f"({aggregate_label}) non sono attribuiti ai comuni. I valori "
            "sono assoluti in tonnellate, non pro capite. Le classi "
            "cromatiche sono classi di visualizzazione, non soglie."
        ),
        "limitations": [
            f"Solo {direct_matched_label} dei {direct_label} record diretti "
            "di rifiuti urbani corrispondono a un confine comunale "
            "2026-01-01 tramite join lessicale candidato non approvato; "
            f"{direct_unmatched_label} record diretti sono senza "
            "corrispondenza e non sono mostrati né attribuiti.",
            f"I rinvii ad aggregazione ({referral_label}) sono ritenuti "
            "(withheld): i loro valori numerici non sono selezionati né "
            f"esposti; gli aggregati ({aggregate_label}) non sono "
            "attribuiti ai comuni.",
            "Valori assoluti in tonnellate, non pro capite e non normalizzati "
            "per popolazione.",
            "Join lessicale tramite candidate_municipality_code non "
            "approvato; vintage rifiuti 2024 distinto dai confini 2026-01-01.",
            "Le classi di colore sono classi di visualizzazione, non soglie "
            "né giudizi.",
            "Anteprima interna: pubblicazione ritenuta (withheld).",
        ],
        "provenance": [
            "Confini: ISTAT — Limiti amministrativi comunali, vintage "
            "2026-01-01 (EPSG:32632 trasformato in EPSG:4326 WGS 84, "
            "semplificazione 0,002°).",
            "Rifiuti: ISPRA — Catasto rifiuti urbani comunale 2024, record "
            "con scope diretto (totale rifiuti urbani in tonnellate e "
            "popolazione dichiarata).",
            "Join lessicale: candidate_municipality_code confrontato con "
            "pro_com_t del confine; rinvii e aggregati esclusi dai valori.",
        ],
        "classes": _copy_classes(WASTE_CLASSES),
        "missing_label": "Record diretto senza valore numerico pubblicato",
        "missing_note": (
            f"Rinvii ad aggregazione ({referral_label}) sono ritenuti "
            f"(withheld), gli aggregati ({aggregate_label}) e i comuni "
            "senza record diretto non sono attribuiti; valori assoluti in "
            "tonnellate, non pro capite. "
            f"Solo {direct_matched_label} dei {direct_label} record diretti "
            "corrispondono a un confine comunale 2026-01-01 tramite join "
            f"lessicale candidato; {direct_unmatched_label} record diretti "
            "sono senza corrispondenza e non sono mostrati né attribuiti."
        ),
    }
    aria_stazioni = {
        "id": "aria-stazioni",
        "category": "aria",
        "label": "Stazioni di monitoraggio GRINS",
        "short_label": "Stazioni GRINS",
        "kind": "station_points",
        "available": True,
        "color_by": "station_type",
        "period": "2013-2023",
        "period_label": "2013–2023",
        "source": "GRINS AQCLIM — Zenodo 17605148",
        "source_short": "GRINS · 2013–2023",
        "unit": "registro stazioni",
        "description": (
            "Punti del registro stazioni GRINS AQCLIM colorati per tipo di "
            "stazione dichiarato dalla fonte (background, traffico, "
            "industriale). Il punto indica la posizione di registro, non la "
            "copertura di monitoraggio né una misura."
        ),
        "caveat": (
            "I punti rappresentano il registro stazioni, non la copertura di "
            "monitoraggio, la popolazione esposta o l'attività nel periodo. "
            "Le coordinate sono quelle dichiarate dalla fonte, con "
            "accuratezza non documentata; la posizione non è verificata "
            "geometricamente. Le classi di colore sono categoriche e "
            "accompagnate da etichette testuali."
        ),
        "limitations": [
            "Registro punti GRINS: nessuna affermazione su copertura di "
            "monitoraggio, rappresentatività territoriale o distanza dalla "
            "popolazione.",
            "Nessuna concentrazione giornaliera o media osservata è "
            "pubblicata in questo livello.",
            "Accuratezza ed epoca di riferimento delle coordinate non "
            "documentate; associazione al comune da registro sorgente, non "
            "spaziale.",
            "Le stazioni non sono equivalenti alle stazioni EEA e non "
            "implicano confronti tra reti.",
            "Nessun punteggio composito o stima di rischio sanitario.",
            "Anteprima interna: pubblicazione ritenuta (withheld).",
        ],
        "provenance": [
            "GRINS AQCLIM — Zenodo 17605148, registro stazioni "
            "(Station_registry_information.CSV).",
            "Coordinate WGS 84 (EPSG:4326) dichiarate dalla fonte; "
            "precisione non documentata.",
            "Tipo e area di stazione sono etichette grezze della fonte.",
        ],
        "classes": _copy_classes(STATION_TYPE_CLASSES),
    }
    aria_variabili = {
        "id": "aria-variabili",
        "category": "aria",
        "label": "Disponibilità variabili GRINS",
        "short_label": "Disponibilità variabili",
        "kind": "station_variables",
        "available": True,
        "default_substance": "no2",
        "period": "2013-2023",
        "period_label": "2013–2023",
        "source": "GRINS AQCLIM — Zenodo 17605148",
        "source_short": "GRINS · 2013–2023",
        "unit": "celle giornaliere con valore numerico",
        "description": (
            "Numero di celle giornaliere con valore numerico finito "
            "(finite_parse_values) per la variabile selezionata (statistica "
            "media giornaliera AQ) in ciascuna stazione GRINS nel periodo "
            "2013–2023. variable_count in stations.geojson conta le variabili "
            "aria (medie giornaliere AQ) con riga di supporto (massimo 8); "
            f"le {counts['station_support_columns']} colonne di supporto "
            f"includono anche {counts.get('station_climate_columns', 0)} "
            "covariate climatiche."
        ),
        "caveat": (
            "I conteggi di celle finite non sono misure, concentrazioni né "
            "copertura di monitoraggio: i valori AQ sono riepiloghi "
            "giornalieri processati dalla fonte e possono includere "
            "imputazioni. I valori eleggibili (eligible_values) restano "
            "ritenuti in attesa di una regola revisionata. Le classi sono di "
            "visualizzazione, non soglie. Una riga di supporto con zero "
            "valori finiti è distinta da una variabile senza riga di "
            "supporto."
        ),
        "limitations": [
            "I conteggi descrivono la presenza di celle con valore numerico "
            "finito, non la qualità, l'osservazione o la copertura del "
            "monitoraggio.",
            "I riepiloghi AQ processati possono essere imputati; l'incertezza "
            "dell'imputazione non è acquisita.",
            "eligible_values è ritenuto (withheld) finché una regola non è "
            "revisionata: nessun valore giornaliero o concentrazione è "
            "pubblicato.",
            "Una variabile senza riga di supporto è distinta da una riga con "
            "zero valori finiti; nessun valore mancante è inventato.",
            "Le classi di colore sono classi di visualizzazione, non soglie "
            "normative o sanitarie.",
            "Le unità sono preservate come dichiarate dalla fonte; per CO lo "
            "stato unità è documented_conflict e l'unità è nulla.",
            "Anteprima interna: pubblicazione ritenuta (withheld).",
        ],
        "provenance": [
            "GRINS AQCLIM — Zenodo 17605148, sei partizioni giornaliere "
            "2013–2023, griglia completa di "
            f"{_format_it_count(counts['station_days'])} giorni per stazione.",
            "Conteggi di supporto variabili per "
            "variable_family='air_processed_summary' e statistic='mean': "
            "grid_slots, raw_missing_tokens, finite_parse_values, "
            "finite_zero_values, unità e stato unità dal bundle sigillato.",
            "Nessun valore giornaliero, concentrazione o media osservata è "
            "incluso.",
        ],
        "classes": _copy_classes(STATION_VARIABLE_CLASSES),
        "no_value_label": "Nessun valore numerico",
    }
    acqua_indice = {
        "id": "acqua-indice",
        "category": "acqua",
        "label": "Acqua — indice delle sostanze",
        "short_label": "Indice sostanze",
        "kind": "terms_index",
        "available": False,
        "terms_domain": "water",
        "period": "2010-2025",
        "period_label": "2010–2025 (fonti)",
        "source": "Indice termini: FVG acque sotterranee, ARPAV acque "
        "superficiali",
        "source_short": "Indice termini · acqua",
        "unit": "nessun dato geografico",
        "description": (
            "Elenco lessicale dei termini di fonte per acque sotterranee "
            "(FVG) e acque superficiali (ARPAV) disponibile nel file "
            "terms.json. Non contiene dati geografici, concentrazioni o "
            "valori di misura."
        ),
        "caveat": (
            "Indice lessicale di etichette e numeri CAS come affermati dalle "
            "fonti: nessuna identità chimica approvata, comparabilità delle "
            "misure o dato territoriale. La cifra di controllo CAS è solo un "
            "controllo di sintassi. La pubblicazione resta ritenuta "
            "(withheld)."
        ),
        "limitations": [
            "Nessun dato geografico o di concentrazione per l'acqua è "
            "acquisito in questa anteprima.",
            "I termini sono elenchi lessicali di fonte, non identità "
            "chimiche approvate né misure.",
            "Nomi o numeri CAS identici tra fonti non dimostrano "
            "comparabilità delle misure.",
            "La cifra di controllo CAS è solo sintattica; il riuso dei CAS "
            "RN resta interno (withheld) in attesa di revisione.",
            "Copertura limitata ai contratti indicizzati (FVG acque "
            "sotterranee e ARPAV acque superficiali); completezza non "
            "verificata.",
            "Nessuna frequenza o valore è esposto in questo livello.",
        ],
        "provenance": [
            "Indice termini: ARPA FVG acque sotterranee, ARPA Veneto "
            "pesticidi acque superficiali (fiumi e laghi).",
            "Nessun dato geografico, valore o serie temporale è servito; "
            "solo campi allowlisted in terms.json.",
        ],
        "missing_requirements": [
            "Nessun dataset geografico verificato su qualità o concentrazioni "
            "delle acque è acquisito.",
            "Revisione umana di identità, comparabilità e diritti delle "
            "fonti idriche non completata.",
            "Nessun collegamento territoriale o bacino idrografico approvato.",
        ],
    }
    cibo_indice = {
        "id": "cibo-indice",
        "category": "cibo",
        "label": "Cibo — indice delle sostanze",
        "short_label": "Indice sostanze",
        "kind": "terms_index",
        "available": False,
        "terms_domain": "food",
        "period": "2024",
        "period_label": "2024 (fonte)",
        "source": "EFSA — pesticide residues terms",
        "source_short": "Indice termini · cibo",
        "unit": "nessun dato geografico",
        "description": (
            "Elenco lessicale dei termini di fonte per residui di pesticidi "
            "negli alimenti (EFSA SSD2, Italia 2024) disponibile nel file "
            "terms.json. Non contiene dati geografici, concentrazioni, "
            "frequenze o valori di misura."
        ),
        "caveat": (
            "Indice lessicale di etichette come affermate dalla fonte: "
            "nessuna identità chimica approvata, comparabilità o prevalenza; "
            "catalogo ufficiale EFSA SSD2 non acquisito o mappato alla "
            "release 2024. La pubblicazione resta ritenuta (withheld)."
        ),
        "limitations": [
            "Nessun dato geografico o di concentrazione per gli alimenti è "
            "acquisito in questa anteprima.",
            "I termini sono elenchi lessicali di fonte, non identità "
            "chimiche approvate né misure.",
            "Nessuna prevalenza, frequenza o stima di esposizione è derivata.",
            "Catalogo ufficiale EFSA SSD2 non acquisito né verificato "
            "rispetto alla release 2024; nessuna etichetta di vocabolario "
            "EFSA è assegnata.",
            "Copertura limitata al contratto indicizzato (EFSA pesticidi "
            "alimentari 2024); completezza non verificata.",
        ],
        "provenance": [
            "Indice termini: EFSA — pesticide residues terms, Italia 2024 "
            "(paramCode.base.param).",
            "Nessun dato geografico, valore o serie temporale è servito; "
            "solo campi allowlisted in terms.json.",
        ],
        "missing_requirements": [
            "Nessun dataset geografico su residui di pesticidi negli "
            "alimenti è acquisito o attribuibile a territori.",
            "Catalogo ufficiale EFSA SSD2 non acquisito o mappato alla "
            "release 2024.",
            "Nessuna stima di esposizione o rischio alimentare.",
        ],
    }
    industrie_info = {
        "id": "industrie-info",
        "category": "industrie",
        "label": "Industrie ed emissioni — dati non disponibili",
        "short_label": "Dati non disponibili",
        "kind": "unavailable",
        "available": False,
        "period": "—",
        "period_label": "Dato non acquisito",
        "source": "Nessun dataset verificato",
        "source_short": "Dato mancante",
        "unit": "nessun dato geografico",
        "description": (
            "Nessun dataset verificato su industrie, emissioni o siti "
            "contaminati è disponibile in questa anteprima."
        ),
        "caveat": (
            "Il livello è mostrato come non disponibile: nessun dato è stato "
            "acquisito o verificato e nulla è stimato o inferito."
        ),
        "limitations": [
            "Nessun dato verificato su industrie, emissioni o siti "
            "contaminati è acquisito.",
            "Nessuna inferenza di rischio o esposizione da prossimità.",
            "Anteprima interna: pubblicazione ritenuta (withheld).",
        ],
        "provenance": [
            "Nessun dataset verificato acquisito per industrie ed emissioni.",
        ],
        "missing_requirements": [
            "Dataset verificato su industrie ed emissioni (ad esempio "
            "registri E-PRTR o AIA) non acquisito.",
            "Dataset verificato su siti contaminati non acquisito.",
            "Revisione di licenza, scope e qualità non disponibile.",
        ],
    }
    layers = {
        "suolo-consumo": suolo_consumo,
        "suolo-rifiuti": suolo_rifiuti,
        "aria-stazioni": aria_stazioni,
        "aria-variabili": aria_variabili,
        "acqua-indice": acqua_indice,
        "cibo-indice": cibo_indice,
        "industrie-info": industrie_info,
    }
    if not v2:
        return layers

    # v2: update the lexical terms layers so they no longer claim that no
    # water/food data exist; the actual layers are elsewhere.
    layers.pop("industrie-info", None)
    layers["acqua-indice"].update({
        "description": (
            "Elenco lessicale dei termini di fonte per acque (FVG, ARPAV, "
            "ARPA Lombardia, acque potabili Puglia) disponibile in terms.json. "
            "L'indice resta un elenco di etichette di fonte: i dati e le "
            "concentrazioni sono nei livelli dedicati (PFAS Veneto, fiumi e "
            "laghi Veneto, acque FVG, Lombardia, acqua potabile Puglia)."
        ),
        "caveat": (
            "Indice lessicale di etichette e numeri CAS come affermati dalle "
            "fonti: nessuna identità chimica approvata, comparabilità delle "
            "misure o dato territoriale. La cifra di controllo CAS è solo un "
            "controllo di sintassi. I dati idrici sono nei livelli dedicati; "
            "la pubblicazione resta ritenuta (withheld)."
        ),
        "caveat_short": (
            "Indice lessicale dei termini di fonte; i dati idrici sono nei "
            "livelli dedicati."
        ),
        "limitations": [
            "L'indice termini resta un elenco lessicale di etichette di fonte, "
            "non identità chimiche approvate né misure.",
            "I dati idrici (PFAS Veneto, fiumi/laghi Veneto, FVG sotterranee e "
            "superficiali, Lombardia, Puglia potabile) sono in livelli separati; "
            "nessuna equivalenza tra fonti è affermata.",
            "Nomi o numeri CAS identici tra fonti non dimostrano comparabilità "
            "delle misure.",
            "La cifra di controllo CAS è solo sintattica; il riuso dei CAS RN "
            "resta interno (withheld) in attesa di revisione.",
            "Copertura limitata ai contratti indicizzati; completezza non "
            "verificata.",
        ],
        "missing_requirements": [
            "Revisione umana di identità, comparabilità e diritti delle fonti "
            "idriche non completata.",
            "Nessun collegamento territoriale o bacino idrografico approvato.",
        ],
    })
    layers["cibo-indice"].update({
        "description": (
            "Elenco lessicale dei termini di fonte per residui di pesticidi "
            "negli alimenti (EFSA SSD2, Italia 2024) disponibile in terms.json. "
            "L'indice resta un elenco di etichette: i dashboard di conteggi "
            "sono nei livelli cibo-contaminanti-efsa e cibo-pesticidi-efsa."
        ),
        "caveat": (
            "Indice lessicale di etichette come affermate dalla fonte: "
            "nessuna identità chimica approvata, comparabilità o prevalenza; "
            "catalogo ufficiale EFSA SSD2 non archiviato né verificato "
            "rispetto alla release 2024; etichette da vocabolario interno non "
            "release-matched. I dashboard alimentari espongono solo conteggi; "
            "la pubblicazione resta ritenuta (withheld)."
        ),
        "caveat_short": (
            "Indice lessicale dei termini di fonte; i dashboard alimentari "
            "sono in livelli separati."
        ),
        "limitations": [
            "L'indice termini resta un elenco lessicale di etichette di fonte, "
            "non identità chimiche approvate né misure.",
            "I dashboard EFSA (cibo-contaminanti-efsa, cibo-pesticidi-efsa) "
            "espongono solo conteggi e nessuna concentrazione o geografia.",
            "Nessuna prevalenza, frequenza o stima di esposizione è derivata.",
            "Catalogo ufficiale EFSA SSD2 non verificato rispetto alla release "
            "2024; etichette da vocabolario interno non release-matched.",
            "Copertura limitata al contratto indicizzato; completezza non "
            "verificata.",
        ],
    })
    # Ensure common v2 legend/license fields on the existing layers.
    existing_extras = {
        "suolo-consumo": {
            "license": None,
            "caveat_short": (
                "Consumo di suolo ISPRA/SNPA 2025; abbinamento per codice "
                "comunale non ancora verificato ai confini ISTAT 2026-01-01; "
                "classi di colore non soglie."
            ),
        },
        "suolo-rifiuti": {
            "license": None,
            "caveat_short": (
                "Solo record diretti ISPRA 2024; rinvii e aggregati esclusi; "
                "valori assoluti in tonnellate."
            ),
        },
        "aria-stazioni": {
            "license": "CC-BY-4.0",
            "caveat_short": (
                "Registro stazioni GRINS 2013–2023, non copertura di "
                "monitoraggio né misure."
            ),
        },
        "aria-variabili": {
            "license": "CC-BY-4.0",
            "caveat_short": (
                "Conteggi di celle finite GRINS; valori eleggibili ritenuti "
                "(withheld)."
            ),
        },
        "acqua-indice": {"license": None},
        "cibo-indice": {"license": None},
    }
    for layer_id, layer in layers.items():
        layer.setdefault("license", None)
        layer.setdefault("caveat_short", layer["caveat"])
        layer.setdefault("classes", [])
        layer.setdefault("status_legend", [])
        if layer_id in existing_extras:
            layer.update(existing_extras[layer_id])

    environment_layers = {}
    if environment is not None:
        environment_layers = environment.get("layers")
        if not isinstance(environment_layers, Mapping):
            raise CitizenBuildError(
                "v2 environment projection lacks layers"
            )
    missing = V2_NEW_LAYER_IDS - set(environment_layers)
    if missing:
        raise CitizenBuildError(
            "v2 environment projection lacks layers: "
            + ", ".join(sorted(missing))
        )
    for layer_id in V2_NEW_LAYER_ORDER:
        layer = copy.deepcopy(dict(environment_layers[layer_id]))
        if layer.get("id") != layer_id:
            raise CitizenBuildError(
                f"v2 environment layer id mismatch for {layer_id!r}"
            )
        layer.setdefault("license", None)
        layer.setdefault("caveat_short", layer.get("caveat", ""))
        layer.setdefault("classes", [])
        layer.setdefault("status_legend", [])
        layers[layer_id] = layer
    return layers


def build_meta(
    counts: Mapping[str, Any],
    *,
    terms_sources: Sequence[Mapping[str, Any]] | None = None,
    v2: bool = False,
    environment: Mapping[str, Any] | None = None,
    basemap: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Build the exact internal citizen UI meta contract."""
    validate_counts(counts, v2=v2)
    sources = [copy.deepcopy(dict(item)) for item in BASE_SOURCES]
    if v2 and environment is not None:
        env_sources = environment.get("sources")
        if not isinstance(env_sources, Sequence):
            raise CitizenBuildError(
                "v2 environment projection lacks sources"
            )
        sources.extend(
            copy.deepcopy(dict(item)) for item in env_sources
        )
    if terms_sources is not None:
        ordered_terms = sorted(
            (copy.deepcopy(dict(item)) for item in terms_sources),
            key=lambda item: str(item.get("id", "")),
        )
        sources.extend(ordered_terms)
    if basemap is not None:
        sources.append({
            "id": "basemap-natural-earth",
            "label": "Natural Earth — basemap (pubblico dominio)",
            "publisher": "Natural Earth",
            "period": None,
            "dataset_id": None,
            "role": "basemap",
            "license": "pubblico dominio",
        })
    sources.append(copy.deepcopy(ATLAS_SOURCE))
    if v2:
        if environment is None:
            raise CitizenBuildError(
                "v2 meta requires the environment projection"
            )
        layers = _build_meta_layers(
            counts, v2=True, environment=environment
        )
        limitations = list(V2_GLOBAL_LIMITATIONS)
        for entry in environment.get("limitations", []):
            if isinstance(entry, str) and entry and entry not in limitations:
                limitations.append(entry)
        missing_requirements = _top_missing_requirements_v2(counts)
        categories = _copy_classes(V2_CATEGORIES)
    else:
        layers = _build_meta_layers(counts)
        limitations = list(GLOBAL_LIMITATIONS)
        missing_requirements = _top_missing_requirements(counts)
        categories = _copy_classes(CATEGORIES)
    meta: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "visibility": INTERNAL_VISIBILITY,
        "publication_state": PUBLICATION_STATE,
        "categories": categories,
        "layers": layers,
        "substances": [
            copy.deepcopy(dict(item)) for item in CURATED_SUBSTANCES
        ],
        "counts": copy.deepcopy(dict(counts)),
        "sources": sources,
        "limitations": limitations,
        "missing_requirements": missing_requirements,
    }
    if basemap is not None:
        meta["basemap"] = copy.deepcopy(dict(basemap))
    return meta


# ----------------------------------------------------------------------
# Artifact reads and build orchestration
# ----------------------------------------------------------------------
def _fetch_municipal_artifacts(
    database: Any, bundle_dir: Path
) -> dict[str, Any]:
    # The GeoParquet geometry column is WKB. Reading it with DuckDB's spatial
    # extension autoloading disabled exposes the stored WKB bytes directly
    # (equivalent to ST_AsWKB(geometry) for shapely).
    boundaries = _fetch_rows(
        database,
        "SELECT pro_com_t, name, boundary_vintage, geometry_status, geometry "
        f"FROM {_parquet_sql(bundle_dir / BOUNDARIES_ARTIFACT)} "
        "ORDER BY pro_com_t, feature_ordinal",
    )
    land_rows = _fetch_rows(
        database,
        "SELECT pro_com, pct_raw_lexeme, area_raw_lexeme "
        f"FROM {_parquet_sql(bundle_dir / LAND_ARTIFACT)} "
        "ORDER BY pro_com, source_row",
    )
    waste_direct_rows = _fetch_rows(
        database,
        "SELECT candidate_municipality_code, regione_raw, "
        "popolazione_value, totale_ru_t_value "
        f"FROM {_parquet_sql(bundle_dir / WASTE_ARTIFACT)} "
        "WHERE scope = 'direct' "
        "ORDER BY candidate_municipality_code, row_ordinal",
    )
    # Referral numeric columns are intentionally never selected.
    waste_referral_rows = _fetch_rows(
        database,
        "SELECT candidate_municipality_code, regione_raw "
        f"FROM {_parquet_sql(bundle_dir / WASTE_ARTIFACT)} "
        "WHERE scope = 'referral' "
        "ORDER BY candidate_municipality_code, row_ordinal",
    )
    scope_rows = _fetch_all(
        database,
        "SELECT scope, COUNT(*) "
        f"FROM {_parquet_sql(bundle_dir / WASTE_ARTIFACT)} "
        "GROUP BY scope ORDER BY scope",
    )
    scope_counts = {
        str(scope): int(count) for scope, count in scope_rows
    }
    unexpected_scopes = sorted(set(scope_counts) - set(WASTE_SCOPES))
    if unexpected_scopes:
        raise CitizenBuildError(
            "waste artifact contains unexpected scope values"
        )
    if (
        scope_counts.get("direct", 0) != len(waste_direct_rows)
        or scope_counts.get("referral", 0) != len(waste_referral_rows)
    ):
        raise CitizenBuildError(
            "waste artifact scope counts disagree with selected rows"
        )
    return {
        "boundaries": boundaries,
        "land_rows": land_rows,
        "waste_direct_rows": waste_direct_rows,
        "waste_referral_rows": waste_referral_rows,
        "scope_counts": scope_counts,
    }


def _fetch_grins_artifacts(
    database: Any, bundle_dir: Path
) -> dict[str, Any]:
    station_rows = _fetch_rows(
        database,
        "SELECT station_code, longitude, latitude, altitude_raw, "
        "altitude_status, station_type_raw, station_area_raw, "
        "coordinate_status, registry_municipality_code, "
        "registry_municipality_name "
        f"FROM {_parquet_sql(bundle_dir / STATIONS_ARTIFACT)} "
        "ORDER BY station_code",
    )
    support_rows = _fetch_rows(
        database,
        "SELECT station_code, source_column, pollutant_or_parameter, "
        "grid_slots, raw_missing_tokens, finite_parse_values, "
        "finite_zero_values, documented_units, units_status, "
        "eligibility_status "
        f"FROM {_parquet_sql(bundle_dir / VARIABLE_SUPPORT_ARTIFACT)} "
        "WHERE variable_family = 'air_processed_summary' "
        "AND statistic = 'mean' "
        "ORDER BY station_code, column_ordinal",
    )
    grid_stats = _fetch_one(
        database,
        "SELECT COALESCE(SUM(grid_rows_present), 0), "
        "COALESCE(MAX(distinct_dates), 0) "
        f"FROM {_parquet_sql(bundle_dir / STATION_GRID_ARTIFACT)}",
    )
    support_totals = _fetch_one(
        database,
        "SELECT COUNT(*), COUNT(DISTINCT source_column) "
        f"FROM {_parquet_sql(bundle_dir / VARIABLE_SUPPORT_ARTIFACT)}",
    )
    climate_columns = _fetch_one(
        database,
        "SELECT COUNT(DISTINCT source_column) "
        f"FROM {_parquet_sql(bundle_dir / VARIABLE_SUPPORT_ARTIFACT)} "
        "WHERE variable_family = 'climate_covariate'",
    )
    return {
        "station_rows": station_rows,
        "support_rows": support_rows,
        "station_climate_columns": int(climate_columns[0]),
        "station_grid_rows": int(grid_stats[0]),
        "station_days": int(grid_stats[1]),
        "station_support_rows": int(support_totals[0]),
        "station_support_columns": int(support_totals[1]),
    }


def _fetch_terms_artifacts(
    database: Any, bundle_dir: Path
) -> list[dict[str, Any]]:
    columns = ", ".join(TERM_ALLOWED_FIELDS)
    return _fetch_rows(
        database,
        f"SELECT {columns} "
        f"FROM {_parquet_sql(bundle_dir / TERMS_ARTIFACT)} "
        "ORDER BY term_id",
    )


def _verify_bundles(
    municipality_bundle: Path,
    grins_bundle: Path,
    terms_bundle: Path,
) -> None:
    try:
        MunicipalityQuery(municipality_bundle)
    except MunicipalityQueryError as error:
        raise CitizenBuildError(
            f"municipality bundle verification failed: {error}"
        ) from error
    try:
        GrinsQuery(grins_bundle)
    except GrinsQueryError as error:
        raise CitizenBuildError(
            f"GRINS bundle verification failed: {error}"
        ) from error
    try:
        TermsQuery(terms_bundle)
    except TermsQueryError as error:
        raise CitizenBuildError(
            f"terms bundle verification failed: {error}"
        ) from error


def build_citizen_data(
    municipality_bundle: str | Path,
    grins_bundle: str | Path,
    terms_bundle: str | Path,
    atlas_preview: str | Path,
    output_dir: str | Path,
    *,
    archive: str | Path | None = None,
    vocab: str | Path | None = None,
    basemap_source: str | Path | None = None,
) -> dict[str, Any]:
    """Verify sealed inputs and write the deterministic citizen projection."""
    municipality_dir = Path(municipality_bundle)
    grins_dir = Path(grins_bundle)
    terms_dir = Path(terms_bundle)
    atlas_path = Path(atlas_preview)
    repo_root = Path(__file__).resolve().parents[2]
    out = _guard_output_dir(
        Path(output_dir),
        [municipality_dir, grins_dir, terms_dir],
        atlas_path,
        repo_root,
    )
    if archive is not None:
        archive_path = Path(archive).resolve(strict=False)
        if _is_within(out, archive_path) or _is_within(archive_path, out):
            raise CitizenBuildError(
                "output directory must not overlap the archive"
            )
    _verify_bundles(municipality_dir, grins_dir, terms_dir)
    preview = _read_atlas_preview(atlas_path)
    atlas_summary = summarize_atlas(preview)
    # Fail before heavy reads when the optional geometry dependencies are absent.
    _load_geo_modules()

    with _connect() as database:
        municipal = _fetch_municipal_artifacts(database, municipality_dir)
        grins = _fetch_grins_artifacts(database, grins_dir)
        term_rows = _fetch_terms_artifacts(database, terms_dir)

    municipal_projection = assemble_municipality_projection(
        municipal["boundaries"],
        municipal["land_rows"],
        municipal["waste_direct_rows"],
        municipal["waste_referral_rows"],
    )
    municipalities_geojson = build_municipalities_geojson(
        municipal_projection["rows"]
    )
    stations_projection = build_stations_projection(
        grins["station_rows"], grins["support_rows"]
    )
    terms_projection = build_terms_projection(term_rows)

    counts: dict[str, Any] = dict(municipal_projection["counts"])
    counts.update({
        "waste_direct": int(municipal["scope_counts"].get("direct", 0)),
        "waste_referral": int(municipal["scope_counts"].get("referral", 0)),
        "waste_aggregate": int(municipal["scope_counts"].get("aggregate", 0)),
        "waste_footer": int(municipal["scope_counts"].get("footer", 0)),
        "waste_unknown": int(municipal["scope_counts"].get("unknown", 0)),
        "stations": len(grins["station_rows"]),
        "station_grid_rows": grins["station_grid_rows"],
        "station_days": grins["station_days"],
        "station_support_rows": grins["station_support_rows"],
        "station_support_columns": grins["station_support_columns"],
        "station_climate_columns": grins["station_climate_columns"],
        "station_mean_variable_rows": stations_projection["counts"][
            "station_mean_variable_rows"
        ],
        "stations_with_any_aq": stations_projection["counts"][
            "stations_with_any_aq"
        ],
        "stations_with_aq_by_variable": stations_projection["counts"][
            "stations_with_aq_by_variable"
        ],
        "terms": len(terms_projection["terms"]),
        "terms_by_contract": terms_projection["terms_by_contract"],
        "terms_by_domain": terms_projection["terms_by_domain"],
        "atlas_datasets": atlas_summary["dataset_count"],
    })
    environment = None
    v2 = archive is not None
    files = {
        "municipalities.geojson": canonical_json_bytes(
            municipalities_geojson
        ),
        "stations.geojson": canonical_json_bytes(
            stations_projection["geojson"]
        ),
        "terms.json": canonical_json_bytes(terms_projection["terms"]),
        "atlas.json": canonical_json_bytes(atlas_summary),
    }
    if v2:
        from .citizen_environment import build_environment_projection

        environment = build_environment_projection(
            Path(archive),
            vocab_path=Path(vocab) if vocab is not None else None,
            municipalities_geojson=municipalities_geojson,
        )
        counts.update(environment["counts"])
        files.update(environment["files"])
    out.mkdir(parents=True, exist_ok=True, mode=0o700)
    basemap_summary: dict[str, Any] | None = None
    if basemap_source is not None:
        try:
            from .citizen_basemap import build_basemap
        except ImportError as error:
            raise CitizenBuildError(
                "edh.citizen_basemap is required for --basemap-source"
            ) from error
        try:
            basemap_summary = build_basemap(Path(basemap_source), out)
        except CitizenBuildError:
            raise
        except Exception as error:
            raise CitizenBuildError(
                f"basemap build failed: {error}"
            ) from error
        if not isinstance(basemap_summary, dict):
            raise CitizenBuildError("basemap builder returned no summary")
    meta = build_meta(
        counts,
        terms_sources=terms_projection["sources"],
        v2=v2,
        environment=environment,
        basemap=basemap_summary,
    )
    files["meta.json"] = canonical_json_bytes(meta)
    output_names = list(OUTPUT_FILES)
    if v2 and environment is not None:
        output_names.extend(sorted(environment["files"]))
    for name in output_names:
        _atomic_write(out / name, files[name])
    basemap_files: list[str] = []
    if basemap_summary is not None:
        summary_files = basemap_summary.get("files")
        if isinstance(summary_files, Mapping):
            basemap_files = [
                f"basemap/{name}" for name in sorted(summary_files)
            ]
        else:
            basemap_files = [
                "basemap/terrain.jpg",
                "basemap/countries.geojson",
                "basemap/italy_regions.geojson",
                "basemap/lakes.geojson",
                "basemap/rivers.geojson",
                "basemap/labels.json",
                "basemap/sources.json",
            ]
    return {
        "schema_version": SCHEMA_VERSION,
        "files": output_names + basemap_files,
        "counts": copy.deepcopy(counts),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Build the deterministic internal citizen prototype projection "
            "from verified sealed bundles."
        )
    )
    parser.add_argument("--municipality-bundle", required=True, type=Path)
    parser.add_argument("--grins-bundle", required=True, type=Path)
    parser.add_argument("--terms-bundle", required=True, type=Path)
    parser.add_argument("--atlas-preview", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--vocab", type=Path)
    parser.add_argument("--basemap-source", type=Path)
    args = parser.parse_args(argv)

    try:
        result = build_citizen_data(
            args.municipality_bundle,
            args.grins_bundle,
            args.terms_bundle,
            args.atlas_preview,
            args.output,
            archive=args.archive,
            vocab=args.vocab,
            basemap_source=args.basemap_source,
        )
    except (
        CitizenBuildError, OSError, ValueError, KeyError, TypeError, ImportError,
    ) as error:
        print(f"edh.citizen_build: {error}", file=sys.stderr)
        return 2
    sys.stdout.write(
        json.dumps(
            result,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ) + "\n"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
