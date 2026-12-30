"""Deterministic environment projections for Terra Italia v2.

Reads verified raw snapshots from the local ``environmental-data-storage``
archive (read-only) and returns canonical JSON payloads plus internal meta
fragments for the citizen prototype. Every consumed snapshot manifest is read
and the raw file sha256 is verified before reading. Zip members are extracted
to a temporary directory only. DuckDB queries are SELECT-only projections on
local files with explicit columns, a bounded memory limit and closed
connections.

Nothing here derives thresholds, risk, composite scores, cross-source joins
or cross-parameter/matrix aggregation. Source facts are shown as reported.
All output remains ``internal_only`` / ``withheld``.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import re
import tempfile
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterable, Iterator, Mapping, Sequence

from .citizen_build import (
    CitizenBuildError,
    canonical_json_bytes,
    parse_decimal_dot,
)

# ----------------------------------------------------------------------
# Pinned snapshots and source metadata
# ----------------------------------------------------------------------
PINNED_SNAPSHOTS = {
    "eea-air-quality-it-2024-01": (
        "64715d53d565486f03775e5fb72dccf41419b719203937697f2d91c39f9ff866"
    ),
    "grins-aqclim-station-registry": (
        "a501ee2efcea2fc442abcfd90f73732a6d60e55ad3c22da995d46e3fc08cd39d"
    ),
    "ispra-mosaico": (
        "6608932d8d618d880a04084341a4b18d587f34ada465ca496896ce4deca52272"
    ),
    "arpa-veneto-pfas-acque-prelevate": (
        "da580843c6daea1a2344c97e73d58713be585c41b957dd80bc24ab83c8b1dbfa"
    ),
    "arpa-veneto-fiumi-pesticidi": (
        "37e5362edfc4497bd293628bea07ef45c82b10e69ef42e17f455525ac8d6320e"
    ),
    "arpa-veneto-laghi-pesticidi": (
        "d69429491207ad80dbea97a3a54f0fce9343eabc5cff291b0082297599779b08"
    ),
    "arpa-fvg-acque-sotterranee": (
        "06f7f865fb5e03033858a861149c4e0af93069a2b17c97ffa49fd4263939d1ed"
    ),
    "arpa-fvg-acque-superficiali-interne": (
        "8e79f208a42b5f93296ca3d6dceabb6ade72224d1ec1fdcb0e2dad7967a97015"
    ),
    "arpa-lombardia-acque-sotterranee-analitico": (
        "b0ba1e3917af9d0b15a2693a47963513f47e2a77b621264368c08a4b484dc5bf"
    ),
    "arpa-puglia-acque-potabili-2023": (
        "78fbb801ccab52ea239349f4adddc6a5752ae75074a966828de4d85175b55f96"
    ),
    "arpa-fvg-aria-no2": (
        "e32ddff14af41af1e52650910901aa0333bfd9c45f71cd9a5151877ea6b432c3"
    ),
    "arpa-fvg-aria-pm10": (
        "5efca6cf3e6f43c13085d73ddfed0b55d609480a46902433874402c300034541"
    ),
    "efsa-chemical-contaminants-it-2024": (
        "2e3b63ece452d4592039d1034f4f4ead0a2c92ad8913eb701271e369fa5c7b71"
    ),
    "efsa-pesticides-it": (
        "10c8192587a868daaf0b03a8283a3ca6cf88fe2c2433e36b5b4dfeeea870244f"
    ),
}

PUGLIA_AIR_DATASETS = tuple(
    f"arpa-puglia-qualita-aria-2023-{month:02d}" for month in range(1, 13)
)

EEA_POLLUTANTS = (
    {
        "id": "no2",
        "code": 8,
        "notation": "NO2",
        "label": "NO₂",
        "name": "Diossido di azoto",
        "unit": "µg/m³",
        "unit_raw": "ug.m-3",
    },
    {
        "id": "pm10",
        "code": 5,
        "notation": "PM10",
        "label": "PM10",
        "name": "Particolato PM10",
        "unit": "µg/m³",
        "unit_raw": "ug.m-3",
    },
    {
        "id": "pm25",
        "code": 6001,
        "notation": "PM2.5",
        "label": "PM2.5",
        "name": "Particolato fine PM2.5",
        "unit": "µg/m³",
        "unit_raw": "ug.m-3",
    },
    {
        "id": "o3",
        "code": 7,
        "notation": "O3",
        "label": "O₃",
        "name": "Ozono",
        "unit": "µg/m³",
        "unit_raw": "ug.m-3",
    },
    {
        "id": "so2",
        "code": 1,
        "notation": "SO2",
        "label": "SO₂",
        "name": "Diossido di zolfo",
        "unit": "µg/m³",
        "unit_raw": "ug.m-3",
    },
    {
        "id": "co",
        "code": 10,
        "notation": "CO",
        "label": "CO",
        "name": "Monossido di carbonio",
        "unit": "mg/m³",
        "unit_raw": "mg.m-3",
    },
    {
        "id": "c6h6",
        "code": 20,
        "notation": "C6H6",
        "label": "C₆H₆",
        "name": "Benzene",
        "unit": "µg/m³",
        "unit_raw": "ug.m-3",
    },
)

FVG_AIR_POLLUTANTS = (
    {
        "id": "no2",
        "source_abbrev": "NO2",
        "label": "NO₂",
        "name": "Diossido di azoto",
        "unit": "µg/m³",
        "unit_raw": "ug/m3",
        "file": "aria_fvg_no2.json",
        "value_column": "media_oraria_max",
        "snapshot": "arpa-fvg-aria-no2",
    },
    {
        "id": "pm10",
        "source_abbrev": "PM10",
        "label": "PM10",
        "name": "Particolato PM10",
        "unit": "µg/m³",
        "unit_raw": "ug/m3",
        "file": "aria_fvg_pm10.json",
        "value_column": "media_giornaliera",
        "snapshot": "arpa-fvg-aria-pm10",
    },
)

PUGLIA_AIR_POLLUTANTS = (
    {
        "id": "no2",
        "source_label": "NO2",
        "label": "NO₂",
        "name": "Diossido di azoto",
        "unit": "µg/m³",
        "unit_raw": "µg/m³",
    },
    {
        "id": "pm10",
        "source_label": "PM10",
        "label": "PM10",
        "name": "Particolato PM10",
        "unit": "µg/m³",
        "unit_raw": "µg/m³",
    },
    {
        "id": "pm25",
        "source_label": "PM2.5",
        "label": "PM2.5",
        "name": "Particolato fine PM2.5",
        "unit": "µg/m³",
        "unit_raw": "µg/m³",
    },
    {
        "id": "o3",
        "source_label": "O3",
        "label": "O₃",
        "name": "Ozono",
        "unit": "µg/m³",
        "unit_raw": "µg/m³",
    },
    {
        "id": "so2",
        "source_label": "SO2",
        "label": "SO₂",
        "name": "Diossido di zolfo",
        "unit": "µg/m³",
        "unit_raw": "µg/m³",
    },
    {
        "id": "co",
        "source_label": "CO",
        "label": "CO",
        "name": "Monossido di carbonio",
        "unit": "mg/m³",
        "unit_raw": "mg/m³",
    },
    {
        "id": "c6h6",
        "source_label": "C6H6",
        "label": "C₆H₆",
        "name": "Benzene",
        "unit": "µg/m³",
        "unit_raw": "µg/m³",
    },
    {
        "id": "ipa",
        "source_label": "IPA",
        "label": "IPA",
        "name": "Idrocarburi policiclici aromatici (IPA)",
        "unit": "ng/m³",
        "unit_raw": "ng/m³",
    },
    {
        "id": "h2s",
        "source_label": "H2S",
        "label": "H₂S",
        "name": "Acido solfidrico",
        "unit": "µg/m³",
        "unit_raw": "µg/m³",
    },
    {
        "id": "blackcarb",
        "source_label": "BLACK CARB",
        "label": "Carbonio nero",
        "name": "Carbonio nero (BLACK CARB)",
        "unit": "ng/m³",
        "unit_raw": "ng/m³",
    },
)

PFAS_PARAMETERS = (
    {
        "id": "somma4",
        "label": "Somma di 4 PFAS (PFOA, PFOS, PFNA, PFHxS)",
        "source_label": (
            "Somma di 4 PFAS (PFOA PFOS PFNA PFHxS) (ng/L)"
        ),
        "unit": "ng/L",
        "note": "somma riportata dalla fonte",
    },
    {
        "id": "somma30",
        "label": "Somma di 30 PFAS",
        "source_label": "Somma di 30 PFAS (ng/L)",
        "unit": "ng/L",
        "note": "somma riportata dalla fonte",
    },
    {
        "id": "pfoa_linear",
        "label": "PFOA (isomero lineare)",
        "source_label": (
            "acido perfluoroottanoico (ng/L) - PFOA isomero lineare"
        ),
        "unit": "ng/L",
        "note": "isomero lineare riportato dalla fonte",
    },
    {
        "id": "pfos_linear",
        "label": "PFOS (isomero lineare)",
        "source_label": (
            "acido perfluoroottansolfonico (ng/L) - PFOS isomero lineare"
        ),
        "unit": "ng/L",
        "note": "isomero lineare riportato dalla fonte",
    },
    {
        "id": "pfhxs_linear",
        "label": "PFHxS (isomero lineare)",
        "source_label": (
            "acido perfluoroesansolfonico (ng/L) - "
            "PFHxS isomero lineare"
        ),
        "unit": "ng/L",
        "note": "isomero lineare riportato dalla fonte",
    },
    {
        "id": "pfna_linear",
        "label": "PFNA (isomero lineare)",
        "source_label": (
            "acido perfluorononanoico (ng/L) - PFNA Isomero lineare"
        ),
        "unit": "ng/L",
        "note": "isomero lineare riportato dalla fonte",
    },
    {
        "id": "pfba",
        "label": "PFBA",
        "source_label": "acido perfluorobutanoico (ng/L) - PFBA",
        "unit": "ng/L",
        "note": None,
    },
    {
        "id": "pfbs",
        "label": "PFBS",
        "source_label": "acido perfluorobutanosolfonico (ng/L) - PFBS",
        "unit": "ng/L",
        "note": None,
    },
    {
        "id": "pfhxa",
        "label": "PFHxA",
        "source_label": "acido perfluoroesanoico (ng/L) - PFHxA",
        "unit": "ng/L",
        "note": None,
    },
    {
        "id": "pfpea",
        "label": "PFPeA",
        "source_label": (
            "acido perfluoropentanoico (ng/L) -  PFPeA"
        ),
        "unit": "ng/L",
        "note": None,
    },
    {
        "id": "genx",
        "label": "GenX (HFPO-DA)",
        "source_label": (
            "Acido 2,3,3,3-tetrafluoro-2-(eptafluoropropossi) propanoico "
            "(ng/L) - HFPO-DA o GenX"
        ),
        "unit": "ng/L",
        "note": None,
    },
    {
        "id": "fts62",
        "label": "6:2 FTS",
        "source_label": (
            "6:2-fluorotelomero solfonato (ng/L) - 6:2 FTS"
        ),
        "unit": "ng/L",
        "note": None,
    },
)

# (id, label, exact source column, unit)
RIVERS_PARAMETERS = (
    ("metolachlor", "Metolachlor", "Metolachlor µg/l", "µg/l"),
    (
        "desetilterbutilazina",
        "Desetilterbutilazina",
        "Desetilterbutilazina µg/l",
        "µg/l",
    ),
    ("terbutilazina", "Terbutilazina", "Terbutilazina µg/l", "µg/l"),
    ("bentazone", "Bentazone", "Bentazone µg/l", "µg/l"),
    ("dimetomorf", "Dimetomorf", "Dimetomorf µg/l", "µg/l"),
    ("terbutrina", "Terbutrina", "Terbutrina µg/l", "µg/l"),
    (
        "desetilatrazina",
        "Desetilatrazina",
        "Desetilatrazina µg/l",
        "µg/l",
    ),
    ("mcpa", "MCPA", "Mcpa µg/l", "µg/l"),
    ("metribuzina", "Metribuzina", "Metribuzina µg/l", "µg/l"),
    ("diuron", "Diuron", "Diuron µg/l", "µg/l"),
    ("atrazina", "Atrazina", "Atrazina µg/l", "µg/l"),
    ("glifosate", "Glifosate", "Glifosate µg/l", "µg/l"),
    (
        "metolachlor_esa",
        "Metolachlor ESA",
        "Metolachlor ESA µg/l",
        "µg/l",
    ),
    ("boscalid", "Boscalid", "Boscalid µg/l", "µg/l"),
)

LAKES_PARAMETERS_BASE = (
    (
        "desetilterbutilazina",
        "Desetilterbutilazina",
        "Desetilterbutilazina µg/l",
        "µg/l",
    ),
    ("terbutilazina", "Terbutilazina", "Terbutilazina µg/l", "µg/l"),
    ("metolachlor", "Metolachlor", "Metolachlor µg/l", "µg/l"),
    ("terbutrina", "Terbutrina", "Terbutrina µg/l", "µg/l"),
    ("bentazone", "Bentazone", "Bentazone µg/l", "µg/l"),
    (
        "desetilatrazina",
        "Desetilatrazina",
        "Desetilatrazina µg/l",
        "µg/l",
    ),
    ("atrazina", "Atrazina", "Atrazina µg/l", "µg/l"),
    ("mecoprop", "Mecoprop", "Mecoprop µg/l", "µg/l"),
    ("2_4_d", "2,4 - D", "2,4 - D µg/l", "µg/l"),
    ("pendimetalin", "Pendimetalin", "Pendimetalin µg/l", "µg/l"),
    ("alachlor", "Alachlor", "Alachlor µg/l", "µg/l"),
)

# FVG water curated parameter+unit options. The exact source variant used is
# resolved per layer (groundwater vs surface water) before querying.
FVG_WATER_BASE_OPTIONS = (
    ("nitrati_mg_l_no3", "Nitrati (mg/l NO3)", "Nitrati", "mg/l NO3", "mg/l NO3"),
    ("arsenico_ug_l", "Arsenico (µg/l)", "Arsenico", "µg/l", "µg/l"),
    ("piombo_ug_l", "Piombo (µg/l)", "Piombo", "µg/l", "µg/l"),
    (
        "mercurio_totale_ug_l",
        "Mercurio totale (µg/l)",
        "Mercurio totale",
        "µg/l",
        "µg/l",
    ),
    ("pfos_ug_l", "PFOS (µg/l)", "PFOS", "µg/l", "µg/l"),
    ("pfoa_ug_l", "PFOA (µg/l)", "PFOA", "µg/l", "µg/l"),
    ("pfhxs_ug_l", "PFHxS (µg/l)", "PFHxS", "µg/l", "µg/l"),
    ("pfna_ug_l", "PFNA (µg/l)", "PFNA", "µg/l", "µg/l"),
    ("atrazina_ug_l", "Atrazina (µg/l)", "Atrazina", "µg/l", "µg/l"),
    ("glifosato_ug_l", "Glifosato (µg/l)", "Glifosato", "µg/l", "µg/l"),
    ("metolachlor_ug_l", "Metolachlor (µg/l)", "Metolachlor", "µg/l", "µg/l"),
    (
        "terbutilazina_ug_l",
        "Terbutilazina (µg/l)",
        "Terbutilazina",
        "µg/l",
        "µg/l",
    ),
    (
        "desetilatrazina_ug_l",
        "Desetilatrazina (µg/l)",
        "Desetilatrazina",
        "µg/l",
        "µg/l",
    ),
    (
        "desetilterbutilazina_ug_l",
        "Desetilterbutilazina (µg/l)",
        "Desetilterbutilazina",
        "µg/l",
        "µg/l",
    ),
    ("bentazone_ug_l", "Bentazone (µg/l)", "Bentazone", "µg/l", "µg/l"),
    (
        "dimetomorf_somma_isomeri_ug_l",
        "Dimetomorf (somma di isomeri) (µg/l)",
        "Dimetomorf (somma di isomeri)",
        "µg/l",
        "µg/l",
    ),
    (
        "metolachlor_esa_ug_l",
        "Metolachlor ESA (µg/l)",
        "Metolachlor ESA",
        "µg/l",
        "µg/l",
    ),
)

FVG_GW_VARIANTS = {
    "pfos_ug_l": "PFOS - Acido Perfluoroottansolfonico",
    "pfoa_ug_l": "PFOA - Acido Perfluoroottanoico",
    "pfhxs_ug_l": "PFHxS - Acido Perfluoroesansolfonico",
    "pfna_ug_l": "PFNA - Acido Perfluorononanoico",
}

FVG_SW_VARIANTS = {
    "pfos_ug_l": "Acido Perfluoroottansolfonico (PFOS)",
    "pfoa_ug_l": "Acido Perfluoroottanoico (PFOA)",
    "pfhxs_ug_l": "Acido Perfluoroesansolfonico (PFHxS)",
    "pfna_ug_l": "Acido Perfluorononanoico (PFNA)",
}

LOMBARDIA_PARAMETERS = (
    ("nitrati_mg_l", "Nitrati (mg/l)", "Nitrati", "mg/l"),
    ("arsenico_ug_l", "Arsenico (µg/l)", "Arsenico", "µg/l"),
    ("piombo_ug_l", "Piombo (µg/l)", "Piombo", "µg/l"),
    ("mercurio_ug_l", "Mercurio (µg/l)", "Mercurio", "µg/l"),
    ("cadmio_ug_l", "Cadmio (µg/l)", "Cadmio", "µg/l"),
    ("nichel_ug_l", "Nichel (µg/l)", "Nichel", "µg/l"),
    ("selenio_ug_l", "Selenio (µg/l)", "Selenio", "µg/l"),
    ("atrazina_ug_l", "Atrazina (µg/L)", "Atrazina", "µg/L"),
    (
        "atrazina_desetil_ug_l",
        "Atrazina-desetil (µg/L)",
        "Atrazina-desetil",
        "µg/L",
    ),
    (
        "atrazina_desisopropil_ug_l",
        "Atrazina-desisopropil (µg/L)",
        "Atrazina-desisopropil",
        "µg/L",
    ),
)

FLAG_CLASSES = (
    {"id": "none", "label": "nessun flag fonte", "color": "#64748b"},
    {
        "id": "insufficient",
        "label": "flag fonte dati_insuff (dati insufficienti)",
        "color": "#d97706",
    },
    {
        "id": "exceed",
        "label": "flag fonte pres_superam (superamento dichiarato)",
        "color": "#b91c1c",
    },
)

EEA_STATUS_LEGEND = (
    {
        "id": "validity_one",
        "label": "bordo bianco: codice validità fonte 1",
    },
    {
        "id": "other_flag",
        "label": "bordo arancione: altro codice validità fonte",
    },
    {
        "id": "sentinel",
        "label": "punto grigio: sentinella -9999 (non tracciata)",
    },
    {
        "id": "missing",
        "label": "punto piccolo grigio: nessuna riga per l'ora",
    },
)

WATER_STATUS_LEGEND = (
    {
        "id": "numeric",
        "label": "valore numerico riportato dalla fonte",
        "color": "#1d5f8a",
    },
    {
        "id": "below_loq",
        "label": "sotto limite di quantificazione (< ...), non zero",
        "color": "#d97706",
    },
    {
        "id": "not_determined",
        "label": "non determinato (-)",
        "color": "#6b7280",
    },
    {
        "id": "other_text",
        "label": "altro esito testuale della fonte",
        "color": "#7c3aed",
    },
    {
        "id": "no_sample",
        "label": "nessun campione nell'anno selezionato",
        "color": "#d1d5db",
    },
)

MOSAICO_CLASSES = (
    {
        "value": "Contaminato",
        "label": "Contaminato (classificazione amministrativa della fonte)",
        "color": "#6d4c8f",
    },
    {
        "value": "Potenzialmente contaminato",
        "label": "Potenzialmente contaminato",
        "color": "#c47f2c",
    },
    {
        "value": "Non contaminato",
        "label": "Non contaminato",
        "color": "#3f7f7a",
    },
    {
        "value": "In attesa di accertamenti analitici",
        "label": "In attesa di accertamenti analitici",
        "color": "#4f78a8",
    },
    {
        "value": "Non disponibile",
        "label": "Non disponibile",
        "color": "#6b7280",
    },
)

MOSAICO_CONTAMINATION_VALUES = tuple(
    item["value"] for item in MOSAICO_CLASSES
)

COORDINATE_UNCERTAINTY_VALUES = (
    "none",
    "conventional",
    "outside_municipality",
    "conventional_outside_municipality",
    "unknown_municipality_geometry",
)

CLASS_COLORS = (
    "#bcd7ec",
    "#7fb2d6",
    "#4a8ec0",
    "#266897",
    "#0c3b5e",
)

# UI-only Italian translation of a small curated set of common English
# vocabulary labels. Not an approved chemical/food identity.
UI_TRANSLATIONS = {
    "Lead (Pb)": "Piombo (Pb)",
    "Cadmium (Cd)": "Cadmio (Cd)",
    "Total mercury": "Mercurio totale",
    "Methylmercury": "Metilmercurio",
    "Inorganic mercury": "Mercurio inorganico",
    "Arsenic (As)": "Arsenico (As)",
    "Total Arsenic": "Arsenico totale",
    "Inorganic Arsenic": "Arsenico inorganico",
    "Nickel (Ni)": "Nichel (Ni)",
    "Aflatoxin B1": "Aflatossina B1",
    "Aflatoxin B2": "Aflatossina B2",
    "Aflatoxin G1": "Aflatossina G1",
    "Aflatoxin G2": "Aflatossina G2",
    "Aflatoxin M1": "Aflatossina M1",
    "Aflatoxin (sum of B1, B2, G1, G2)": (
        "Aflatossine (somma di B1, B2, G1, G2)"
    ),
    "Ochratoxin A": "Ocratossina A",
    "Chlorpyrifos": "Clorpirifos",
    "Diazinon": "Diazinone",
    "Pendimethalin": "Pendimetalin",
    "Permethrin (sum of isomers)": "Permetrina (somma di isomeri)",
    "Deltamethrin (cis-deltamethrin)": (
        "Deltametrina (cis-deltametrina)"
    ),
}

# Small UI-only Italian translations for common FoodEx2 food labels. Not an
# approved food identity.
UI_FOOD_TRANSLATIONS = {
    "Apples": "Mele",
    "Wine, red": "Vino rosso",
    "Wine, white": "Vino bianco",
    "Wheat and similar-": "Grano e simili",
    "Bovine fresh meat": "Carne bovina fresca",
    "Pig fresh meat": "Carne suina fresca",
    "Chicken fresh meat": "Carne di pollo fresca",
    "Hen eggs": "Uova di gallina",
    "Mussels": "Cozze",
    "Peaches and similar-": "Pesche e simili",
}

# ----------------------------------------------------------------------
# Low-level helpers
# ----------------------------------------------------------------------
_SAFE_COLUMN = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_DOT_DECIMAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)")
_COMMA_DECIMAL = re.compile(r"[+-]?[0-9]+,[0-9]+")


def _quote_ident(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _sql_literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _csv_sql(path: Path) -> str:
    return (
        "read_csv("
        + _sql_literal(str(path))
        + ", header=true, delim=',', all_varchar=true, "
        "normalize_names=false)"
    )


def _columns_sql(columns: Sequence[str]) -> str:
    return ", ".join(_quote_ident(name) for name in columns)


@contextmanager
def _connect(scratch_dir: Path) -> Iterator[Any]:
    import duckdb

    config = {
        "autoload_known_extensions": "false",
        "autoinstall_known_extensions": "false",
        "threads": "1",
        "preserve_insertion_order": "true",
        "memory_limit": "768MB",
        "temp_directory": str(scratch_dir),
    }
    database = duckdb.connect(":memory:", config=config)
    try:
        yield database
    finally:
        database.close()


def _fetch_all(
    database: Any, sql: str, params: Sequence[object] = ()
) -> list[tuple[Any, ...]]:
    try:
        return database.execute(sql, list(params)).fetchall()
    except Exception as error:
        raise CitizenBuildError(
            "verified local source could not be queried with DuckDB"
        ) from error


def _fetch_dicts(
    database: Any, sql: str, params: Sequence[object] = ()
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
            "verified local source could not be queried with DuckDB"
        ) from error


def _iter_rows(
    database: Any,
    sql: str,
    params: Sequence[object] = (),
    batch_size: int = 10000,
) -> Iterator[tuple[Any, ...]]:
    try:
        cursor = database.execute(sql, list(params))
    except Exception as error:
        raise CitizenBuildError(
            "verified local source could not be queried with DuckDB"
        ) from error
    try:
        while True:
            batch = cursor.fetchmany(batch_size)
            if not batch:
                break
            yield from batch
    except Exception as error:
        raise CitizenBuildError(
            "verified local source could not be queried with DuckDB"
        ) from error


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    try:
        with path.open("rb") as handle:
            while True:
                chunk = handle.read(1024 * 1024)
                if not chunk:
                    break
                digest.update(chunk)
    except OSError as error:
        raise CitizenBuildError(
            f"raw source file cannot be read: {path.name}"
        ) from error
    return digest.hexdigest()


def verify_snapshot(
    archive_root: str | Path,
    dataset_id: str,
    snapshot_id: str | None = None,
) -> dict[str, Any]:
    """Verify a raw snapshot manifest and its raw file sha256 (read-only)."""
    root = Path(archive_root)
    raw_dir = root / "raw" / dataset_id
    if not raw_dir.is_dir():
        raise CitizenBuildError(
            f"archive dataset directory is missing for {dataset_id}"
        )
    if snapshot_id is None:
        candidates = sorted(
            entry for entry in raw_dir.iterdir() if entry.is_dir()
        )
        if len(candidates) != 1:
            raise CitizenBuildError(
                f"{dataset_id}: expected exactly one snapshot directory, "
                f"found {len(candidates)}"
            )
        snapshot_dir = candidates[0]
    else:
        snapshot_dir = raw_dir / snapshot_id
        if not snapshot_dir.is_dir():
            raise CitizenBuildError(
                f"{dataset_id}: pinned snapshot {snapshot_id} is missing"
            )
    manifest_path = snapshot_dir / "manifest.json"
    try:
        manifest_bytes = manifest_path.read_bytes()
    except OSError as error:
        raise CitizenBuildError(
            f"{dataset_id}: snapshot manifest.json is missing"
        ) from error
    try:
        manifest = json.loads(manifest_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise CitizenBuildError(
            f"{dataset_id}: snapshot manifest.json is not valid JSON"
        ) from error
    if not isinstance(manifest, dict):
        raise CitizenBuildError(
            f"{dataset_id}: snapshot manifest.json must be an object"
        )
    filename = manifest.get("filename")
    expected = manifest.get("sha256")
    if (
        not isinstance(filename, str)
        or not filename
        or Path(filename).name != filename
        or filename in {".", ".."}
    ):
        raise CitizenBuildError(
            f"{dataset_id}: manifest filename is invalid"
        )
    if (
        not isinstance(expected, str)
        or not re.fullmatch(r"[0-9a-fA-F]{64}", expected)
    ):
        raise CitizenBuildError(
            f"{dataset_id}: manifest sha256 is invalid"
        )
    file_path = snapshot_dir / filename
    if not file_path.is_file() or file_path.is_symlink():
        raise CitizenBuildError(
            f"{dataset_id}: raw file {filename} is missing"
        )
    actual = _sha256_file(file_path)
    if actual.lower() != expected.lower():
        raise CitizenBuildError(
            f"{dataset_id}: sha256 mismatch for {filename}: "
            f"manifest {expected.lower()}, actual {actual}"
        )
    return {
        "dataset_id": dataset_id,
        "snapshot_id": snapshot_dir.name,
        "directory": snapshot_dir,
        "path": file_path,
        "filename": filename,
        "manifest": manifest,
        "sha256": actual,
    }


def verify_all_snapshots(archive_root: str | Path) -> dict[str, dict[str, Any]]:
    """Verify every pinned snapshot consumed by the v2 projection."""
    verified: dict[str, dict[str, Any]] = {}
    for dataset_id, snapshot_id in PINNED_SNAPSHOTS.items():
        verified[dataset_id] = verify_snapshot(
            archive_root, dataset_id, snapshot_id
        )
    for dataset_id in PUGLIA_AIR_DATASETS:
        verified[dataset_id] = verify_snapshot(archive_root, dataset_id)
    return verified


def extract_zip_member(
    zip_path: Path, member_name: str, destination_dir: Path
) -> Path:
    """Extract one zip member into a temporary directory (never the archive)."""
    try:
        with zipfile.ZipFile(zip_path) as archive:
            try:
                info = archive.getinfo(member_name)
            except KeyError as error:
                raise CitizenBuildError(
                    f"zip archive lacks member {member_name}"
                ) from error
            destination = destination_dir / Path(info.filename).name
            with archive.open(info) as source, destination.open("wb") as target:
                while True:
                    chunk = source.read(1024 * 1024)
                    if not chunk:
                        break
                    target.write(chunk)
    except CitizenBuildError:
        raise
    except (OSError, zipfile.BadZipFile) as error:
        raise CitizenBuildError(
            f"zip archive member could not be read: {member_name}"
        ) from error
    return destination


_ODS_NS = {
    "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0",
    "table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
    "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
}


def parse_ods_rows(path: Path, max_rows: int = 250000) -> list[list[str]]:
    """Parse the first ODS table into raw cell text rows (profile.py style)."""
    office = f"{{{_ODS_NS['office']}}}"
    table_ns = f"{{{_ODS_NS['table']}}}"
    text_ns = f"{{{_ODS_NS['text']}}}"
    try:
        with zipfile.ZipFile(path) as archive:
            try:
                content = archive.read("content.xml")
            except KeyError as error:
                raise CitizenBuildError(
                    "ODS archive has no content.xml"
                ) from error
    except (OSError, zipfile.BadZipFile) as error:
        raise CitizenBuildError("ODS archive cannot be read") from error
    try:
        root = ET.fromstring(content)
    except ET.ParseError as error:
        raise CitizenBuildError("ODS content.xml is not valid XML") from error
    tables = root.findall(f".//{table_ns}table")
    if not tables:
        raise CitizenBuildError("ODS document contains no table")
    table = tables[0]

    def cell_text(cell: ET.Element) -> str:
        value = cell.get(f"{office}value")
        if value:
            return value
        value = cell.get(f"{office}date-value")
        if value:
            return value
        value = cell.get(f"{office}boolean-value")
        if value:
            return value
        value = cell.get(f"{office}string-value")
        if value:
            return value
        return "\n".join(
            "".join(paragraph.itertext())
            for paragraph in cell.findall(f"{text_ns}p")
        )

    rows: list[list[str]] = []
    for row in table.findall(f"{table_ns}table-row"):
        repeated_rows = int(
            row.get(f"{table_ns}number-rows-repeated", "1") or "1"
        )
        cells: list[str] = []
        for cell in row:
            if cell.tag not in {
                f"{table_ns}table-cell",
                f"{table_ns}covered-table-cell",
            }:
                continue
            repeated_columns = int(
                cell.get(f"{table_ns}number-columns-repeated", "1") or "1"
            )
            if repeated_columns > 1024:
                raise CitizenBuildError(
                    "ODS row repeats more than 1024 columns"
                )
            cells.extend([cell_text(cell)] * repeated_columns)
        while cells and cells[-1] == "":
            cells.pop()
        if not cells:
            continue
        if repeated_rows > 10000 or len(rows) + repeated_rows > max_rows:
            raise CitizenBuildError("ODS table exceeds row limit")
        rows.extend([list(cells) for _ in range(repeated_rows)])
    if not rows:
        raise CitizenBuildError("ODS table has no records")
    return rows


def materialize_ods_csv(rows: Sequence[Sequence[str]], path: Path) -> Path:
    width = max(len(row) for row in rows)
    header = list(rows[0]) + [""] * (width - len(rows[0]))
    seen: Counter[str] = Counter()
    names: list[str] = []
    for index, value in enumerate(header):
        name = value.strip() or f"column_{index + 1}"
        seen[name] += 1
        names.append(name if seen[name] == 1 else f"{name}_{seen[name]}")
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(names)
        for row in rows[1:]:
            writer.writerow(list(row) + [""] * (width - len(row)))
    return path


# ----------------------------------------------------------------------
# Parsing, classification and deterministic classes
# ----------------------------------------------------------------------
def parse_decimal_flexible(value: object) -> float | None:
    """Parse dot decimal or comma decimal lexemes without guessing grouping."""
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
    if not text:
        return None
    if _COMMA_DECIMAL.fullmatch(text):
        return parse_decimal_dot(text.replace(",", "."))
    return parse_decimal_dot(text)


def _normalize_number(value: float | None) -> float | None:
    if value is None:
        return None
    if not math.isfinite(value):
        return None
    return 0.0 if value == 0 else float(value)


def _round_number(value: float | None, decimals: int) -> float | None:
    if value is None:
        return None
    rounded = round(float(value), decimals)
    return 0.0 if rounded == 0 else rounded


def classify_pfas_result(raw: object) -> tuple[str, float | None, float | None]:
    if raw is None:
        return "missing", None, None
    text = str(raw)
    stripped = text.strip()
    if not stripped:
        return "missing", None, None
    if stripped in {"(-)", "-"}:
        return "not_determined", None, None
    if stripped.startswith("<"):
        remainder = stripped[1:].strip()
        return "below_loq", None, parse_decimal_dot(remainder)
    number = parse_decimal_dot(stripped)
    if number is not None:
        return "numeric", number, None
    return "other_text", None, None


def classify_water_result(raw: object) -> tuple[str, float | None, float | None]:
    if raw is None:
        return "missing", None, None
    text = str(raw)
    stripped = text.strip()
    if not stripped:
        return "missing", None, None
    if stripped in {"(-)", "-"}:
        return "not_determined", None, None
    if stripped.startswith("<"):
        remainder = stripped[1:].strip()
        return "below_loq", None, parse_decimal_dot(remainder)
    number = parse_decimal_dot(stripped)
    if number is not None:
        return "numeric", number, None
    return "other_text", None, None


def classify_lombardia_result(
    raw: object, segno: object, numeric_field: object
) -> tuple[str, float | None, float | None]:
    if raw is None:
        return "missing", None, None
    text = str(raw)
    stripped = text.strip()
    if not stripped:
        return "missing", None, None
    segno_text = "" if segno is None else str(segno).strip()
    if stripped.startswith("<") or segno_text == "<":
        remainder = stripped[1:].strip() if stripped.startswith("<") else ""
        limit = parse_decimal_dot(remainder)
        if limit is None:
            limit = parse_decimal_dot(numeric_field)
        return "below_loq", None, limit
    number = parse_decimal_dot(stripped)
    if number is None:
        number = parse_decimal_dot(numeric_field)
    if number is not None:
        return "numeric", number, None
    return "other_text", None, None


def classify_puglia_drinking_result(
    raw: object,
) -> tuple[str, float | None, float | None]:
    if raw is None:
        return "missing", None, None
    text = str(raw)
    stripped = text.strip()
    if not stripped or stripped.lower() == "null":
        return "missing", None, None
    if stripped.startswith("<"):
        remainder = stripped[1:].strip()
        return "below_limit", None, parse_decimal_flexible(remainder)
    number = parse_decimal_flexible(stripped)
    if number is not None:
        return "numeric", number, None
    return "qualitative", None, None


def _normalize_source_flag(value: object) -> bool:
    if value is None:
        return False
    return str(value).strip() in {"True", "Vero"}


def _parse_iso_date(value: object, *, label: str = "date") -> str:
    if not isinstance(value, str):
        raise CitizenBuildError(f"{label} is missing")
    text = value.strip()
    if len(text) >= 10 and re.fullmatch(
        r"\d{4}-\d{2}-\d{2}", text[:10]
    ):
        return text[:10]
    raise CitizenBuildError(f"invalid ISO date in {label}: {value!r}")


def _parse_ddmmyyyy(
    value: object, *, allow_two_digit_year: bool = False, label: str = "date"
) -> str:
    from datetime import datetime

    if not isinstance(value, str):
        raise CitizenBuildError(f"{label} is missing")
    text = value.strip()
    if len(text) >= 10 and re.fullmatch(
        r"\d{4}-\d{2}-\d{2}", text[:10]
    ):
        return text[:10]
    formats = ["%d/%m/%Y"]
    if allow_two_digit_year:
        formats.append("%d/%m/%y")
    for fmt in formats:
        try:
            parsed = datetime.strptime(text, fmt)
        except ValueError:
            continue
        return parsed.date().isoformat()
    raise CitizenBuildError(f"invalid date in {label}: {value!r}")


def _parse_mosaico_date(value: object) -> str | None:
    from datetime import datetime

    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return None
    date_part = text.split(" ", 1)[0]
    try:
        return datetime.strptime(date_part, "%d/%m/%Y").date().isoformat()
    except ValueError:
        return None


def _parse_puglia_date(value: object) -> str:
    from datetime import datetime

    if not isinstance(value, str):
        raise CitizenBuildError("drinking-water date is missing")
    text = value.strip()
    for fmt in ("%d/%m/%Y", "%d/%m/%y", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            continue
    raise CitizenBuildError(f"invalid drinking-water date: {value!r}")


def _parse_iso_datetime(value: object, *, label: str = "datetime") -> str:
    if not isinstance(value, str):
        raise CitizenBuildError(f"{label} is missing")
    text = value.strip()
    if len(text) >= 19 and re.match(
        r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}", text
    ):
        return text[:19].replace(" ", "T")
    raise CitizenBuildError(f"invalid ISO datetime in {label}: {value!r}")


def transform_points(
    points: Sequence[tuple[float, float]],
    source_crs: str,
    *,
    decimals: int = 6,
) -> list[tuple[float, float]]:
    """Transform (x, y) points to WGS84; pyproj imported lazily."""
    try:
        from pyproj import Transformer
    except ImportError as error:
        raise CitizenBuildError(
            "pyproj is required for coordinate transformation from "
            f"{source_crs} to EPSG:4326; install the geo dependencies "
            "(for example: pip install -e '.[geo]')"
        ) from error
    transformer = Transformer.from_crs(
        source_crs, "EPSG:4326", always_xy=True
    )
    transformed: list[tuple[float, float]] = []
    for index, (x, y) in enumerate(points):
        lon, lat = transformer.transform(x, y)
        if not math.isfinite(lon) or not math.isfinite(lat):
            raise CitizenBuildError(
                f"coordinate transformation produced a non-finite point at "
                f"index {index}"
            )
        lon_value = round(float(lon), decimals)
        lat_value = round(float(lat), decimals)
        transformed.append((
            0.0 if lon_value == 0 else lon_value,
            0.0 if lat_value == 0 else lat_value,
        ))
    return transformed


def _quantile(sorted_values: Sequence[float], q: float) -> float:
    if not sorted_values:
        raise CitizenBuildError("cannot compute a quantile of no values")
    if len(sorted_values) == 1:
        return float(sorted_values[0])
    position = (len(sorted_values) - 1) * q
    lower = int(math.floor(position))
    upper = int(math.ceil(position))
    fraction = position - lower
    if lower == upper:
        return float(sorted_values[lower])
    return float(
        sorted_values[lower] * (1 - fraction)
        + sorted_values[upper] * fraction
    )


def _format_number(value: float, decimals: int) -> str:
    rounded = round(float(value), decimals)
    if rounded == 0:
        rounded = 0.0
    text = f"{rounded:.{decimals}f}".rstrip("0").rstrip(".")
    if text in {"", "-0"}:
        return "0"
    return text


def visualization_classes_from_breaks(
    minimum: float,
    maximum: float,
    breaks: Sequence[float],
    *,
    decimals: int = 4,
) -> list[dict[str, Any]]:
    """Build five visualization classes from min/max and four quantile breaks."""
    raw_edges = [float(minimum)] + [float(item) for item in breaks] + [
        float(maximum)
    ]
    edges = [_round_number(edge, decimals) for edge in raw_edges]
    # Keep non-decreasing edges after rounding.
    normalized: list[float] = []
    for edge in edges:
        if edge is None:
            continue
        if normalized and edge < normalized[-1]:
            edge = normalized[-1]
        normalized.append(edge)
    if len(normalized) != 6:
        raise CitizenBuildError("invalid visualization class breaks")

    def _italian_number(value: float) -> str:
        return _format_number(value, decimals).replace(".", ",")

    classes: list[dict[str, Any]] = []
    for index in range(5):
        lower = normalized[index]
        upper = normalized[index + 1]
        if index == 0:
            label = f"≤ {_italian_number(upper)}"
        elif index == 4:
            label = f"> {_italian_number(lower)}"
        else:
            label = (
                f"{_italian_number(lower)}–{_italian_number(upper)}"
            )
        classes.append({
            "min": lower,
            "max": upper,
            "label": label,
            "color": CLASS_COLORS[index],
        })
    return classes


def visualization_classes(
    values: Iterable[float | None],
    *,
    decimals: int = 4,
) -> list[dict[str, Any]]:
    cleaned = sorted(
        float(value)
        for value in values
        if value is not None and math.isfinite(float(value))
    )
    if not cleaned:
        return []
    breaks = [
        _quantile(cleaned, 0.10),
        _quantile(cleaned, 0.50),
        _quantile(cleaned, 0.90),
        _quantile(cleaned, 0.99),
    ]
    return visualization_classes_from_breaks(
        cleaned[0], cleaned[-1], breaks, decimals=decimals
    )


def _point_feature(
    feature_id: str,
    properties: Mapping[str, Any],
    lon: float,
    lat: float,
) -> dict[str, Any]:
    return {
        "type": "Feature",
        "id": feature_id,
        "properties": dict(properties),
        "geometry": {"type": "Point", "coordinates": [lon, lat]},
    }


def _feature_collection(
    features: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    return {"type": "FeatureCollection", "features": list(features)}


def _source_entry(
    *,
    source_id: str,
    label: str,
    publisher: str,
    period: str | None,
    dataset_id: str | None,
    role: str,
    license_name: str | None,
) -> dict[str, Any]:
    return {
        "id": source_id,
        "label": label,
        "publisher": publisher,
        "period": period,
        "dataset_id": dataset_id,
        "role": role,
        "license": license_name,
    }


def _date_min_max(values: Iterable[str]) -> tuple[str, str]:
    ordered = sorted(values)
    if not ordered:
        raise CitizenBuildError("date range has no values")
    return ordered[0], ordered[-1]


# ----------------------------------------------------------------------
# EEA air quality (hourly, January 2024)
# ----------------------------------------------------------------------
def _eea_station_expr(column: str = "Samplingpoint") -> str:
    return f"split_part(split_part({column}, '_', 1), '.', 2)"


def build_eea_air(
    snapshots: Mapping[str, Mapping[str, Any]],
    scratch_dir: Path,
) -> dict[str, Any]:
    eea = snapshots["eea-air-quality-it-2024-01"]
    registry = snapshots["grins-aqclim-station-registry"]

    with tempfile.TemporaryDirectory(
        prefix="eea-", dir=str(scratch_dir)
    ) as temp_name:
        member_path = extract_zip_member(
            eea["path"], "E1a/data.parquet", Path(temp_name)
        )
        with _connect(scratch_dir) as database:
            registry_rows = _fetch_dicts(
                database,
                "SELECT AirQualityStation, Longitude, Latitude, Altitude, "
                "AirQualityStationType, AirQualityStationArea, COD_REG, "
                "COD_PROV, COMUNE "
                f"FROM {_csv_sql(registry['path'])} "
                "ORDER BY AirQualityStation",
            )
            registry_by_code: dict[str, dict[str, Any]] = {}
            for row in registry_rows:
                source_id = row["AirQualityStation"]
                if not isinstance(source_id, str) or not source_id:
                    raise CitizenBuildError(
                        "GRINS registry row lacks AirQualityStation"
                    )
                if source_id.startswith("STA."):
                    code = source_id[len("STA."):]
                else:
                    code = source_id
                if code in registry_by_code:
                    raise CitizenBuildError(
                        "GRINS registry repeats an AirQualityStation code"
                    )
                lon = parse_decimal_dot(row["Longitude"])
                lat = parse_decimal_dot(row["Latitude"])
                if lon is None or lat is None:
                    raise CitizenBuildError(
                        f"GRINS registry station {source_id!r} has invalid "
                        "coordinates"
                    )
                registry_by_code[code] = {
                    "code": code,
                    "source_id": source_id,
                    "name": source_id,
                    "station_type": row["AirQualityStationType"],
                    "station_area": row["AirQualityStationArea"],
                    "region_code": row["COD_REG"],
                    "province_code": row["COD_PROV"],
                    "municipality": row["COMUNE"],
                    "altitude": parse_decimal_dot(row["Altitude"]),
                    "lon": _round_number(lon, 6),
                    "lat": _round_number(lat, 6),
                }

            station_code_expr = _eea_station_expr()
            station_rows = _fetch_all(
                database,
                f"SELECT DISTINCT {station_code_expr} AS code "
                "FROM read_parquet(?) ORDER BY 1",
                [str(member_path)],
            )
            eea_codes = [str(row[0]) for row in station_rows if row[0]]
            station_set = set(eea_codes)
            matched_codes = sorted(station_set & set(registry_by_code))
            unmatched_codes = sorted(station_set - set(registry_by_code))
            matched_set = set(matched_codes)

            time_rows = _fetch_all(
                database,
                "SELECT DISTINCT \"Start\" FROM read_parquet(?) "
                "ORDER BY 1",
                [str(member_path)],
            )
            times = [
                row[0].strftime("%Y-%m-%dT%H:%M:%S")
                for row in time_rows
                if row[0] is not None
            ]
            if len(times) != 744:
                raise CitizenBuildError(
                    f"EEA parquet: expected 744 hourly timestamps, "
                    f"found {len(times)}"
                )
            time_index = {timestamp: index for index, timestamp in enumerate(times)}

            overall_raw_rows, overall_sentinel, overall_negative = _fetch_all(
                database,
                "SELECT COUNT(*), "
                "COUNT(*) FILTER (WHERE Value = -9999), "
                "COUNT(*) FILTER (WHERE Value < 0 AND Value <> -9999) "
                "FROM read_parquet(?)",
                [str(member_path)],
            )[0]
            verification_rows = _fetch_all(
                database,
                "SELECT DISTINCT Verification FROM read_parquet(?) "
                "ORDER BY 1",
                [str(member_path)],
            )
            verification_codes = [
                int(row[0]) for row in verification_rows if row[0] is not None
            ]

            features: list[dict[str, Any]] = []
            for code in matched_codes:
                entry = registry_by_code[code]
                features.append(_point_feature(
                    code,
                    {
                        "code": entry["code"],
                        "source_id": entry["source_id"],
                        "name": entry["name"],
                        "station_type": entry["station_type"],
                        "station_area": entry["station_area"],
                        "region_code": entry["region_code"],
                        "province_code": entry["province_code"],
                        "municipality": entry["municipality"],
                        "crosswalk": "station_code_candidate",
                        "coordinate_uncertainty": "candidate_crosswalk",
                        "altitude": entry["altitude"],
                    },
                    entry["lon"],
                    entry["lat"],
                ))

            files: dict[str, Any] = {
                "aria_eea.geojson": _feature_collection(features)
            }
            pollutant_layers: list[dict[str, Any]] = []
            collision_rule = (
                "righe identiche per stessa stazione-ora collassate; "
                "righe conflittuali falliscono la build"
            )
            pollutant_collision_quality: dict[str, dict[str, Any]] = {}
            layer_station_hour_collisions = 0
            layer_collision_rows = 0
            layer_retained_station_hours = 0
            layer_sentinel_values_retained = 0
            layer_negative_values_retained = 0
            for pollutant in EEA_POLLUTANTS:
                pid = pollutant["id"]
                code_value = pollutant["code"]
                summary = _fetch_all(
                    database,
                    f"SELECT COUNT(*), "
                    f"COUNT(DISTINCT {station_code_expr}), "
                    "COUNT(*) FILTER (WHERE Value = -9999), "
                    "COUNT(*) FILTER (WHERE Value < 0 AND Value <> -9999) "
                    "FROM read_parquet(?) WHERE Pollutant = ?",
                    [str(member_path), code_value],
                )[0]
                rows_count = int(summary[0])
                stations_in_file = int(summary[1])
                sentinel_values = int(summary[2])
                negative_values = int(summary[3])

                quantile_row = _fetch_all(
                    database,
                    "SELECT MIN(Value), MAX(Value), "
                    "quantile_cont(Value, 0.10), "
                    "quantile_cont(Value, 0.50), "
                    "quantile_cont(Value, 0.90), "
                    "quantile_cont(Value, 0.99) "
                    "FROM read_parquet(?) "
                    "WHERE Pollutant = ? AND Value <> -9999",
                    [str(member_path), code_value],
                )[0]
                if quantile_row[0] is None:
                    classes: list[dict[str, Any]] = []
                else:
                    minimum = float(quantile_row[0])
                    maximum = float(quantile_row[1])
                    breaks = [float(item) for item in quantile_row[2:6]]
                    classes = visualization_classes_from_breaks(
                        minimum, maximum, breaks, decimals=4
                    )

                series_acc: dict[str, dict[str, Any]] = {}
                series_sql = (
                    f"SELECT {station_code_expr} AS code, Samplingpoint, "
                    "\"Start\", Value, Validity FROM read_parquet(?) "
                    "WHERE Pollutant = ? "
                    "ORDER BY \"Start\", Samplingpoint, Value, Validity"
                )
                for (
                    code,
                    samplingpoint,
                    start,
                    value,
                    validity,
                ) in _iter_rows(
                    database,
                    series_sql,
                    [str(member_path), code_value],
                    batch_size=20000,
                ):
                    code_text = str(code)
                    if code_text not in matched_set:
                        continue
                    record = series_acc.get(code_text)
                    if record is None:
                        record = {
                            "v": [None] * len(times),
                            "f": [None] * len(times),
                            "occupied": [False] * len(times),
                            "slot_compare": {},
                            "slot_samplingpoint": {},
                            "collision_slots": set(),
                            "source_rows": 0,
                            "n_rows": 0,
                            "collision_rows": 0,
                            "negative_count": 0,
                            "sentinel_count": 0,
                            "validity_counts": Counter(),
                        }
                        series_acc[code_text] = record
                    record["source_rows"] += 1
                    if start is None or value is None:
                        continue
                    timestamp = start.strftime("%Y-%m-%dT%H:%M:%S")
                    index = time_index.get(timestamp)
                    if index is None:
                        raise CitizenBuildError(
                            "EEA row has a timestamp outside the hourly axis"
                        )
                    samplingpoint_text = (
                        "" if samplingpoint is None else str(samplingpoint)
                    )
                    value_float = float(value)
                    validity_int = (
                        int(validity) if validity is not None else None
                    )
                    is_sentinel = value_float == -9999
                    if is_sentinel:
                        display_v = None
                        display_f = -9999
                        compare_key: tuple[Any, ...] = (None, -9999)
                    else:
                        display_v = _round_number(value_float, 4)
                        display_f = validity_int
                        compare_key = (value_float, validity_int)
                    if not record["occupied"][index]:
                        record["occupied"][index] = True
                        record["v"][index] = display_v
                        record["f"][index] = display_f
                        record["slot_compare"][index] = compare_key
                        record["slot_samplingpoint"][index] = samplingpoint_text
                        record["n_rows"] += 1
                        if is_sentinel:
                            record["sentinel_count"] += 1
                        elif value_float < 0:
                            record["negative_count"] += 1
                        if validity_int is not None:
                            record["validity_counts"][str(validity_int)] += 1
                    elif record["slot_compare"][index] == compare_key:
                        record["collision_rows"] += 1
                        record["collision_slots"].add(index)
                    else:
                        previous_samplingpoint = record[
                            "slot_samplingpoint"
                        ][index]
                        raise CitizenBuildError(
                            "EEA station-hour conflict for station "
                            f"{code_text!r} at {timestamp}: sampling points "
                            f"{previous_samplingpoint!r} and "
                            f"{samplingpoint_text!r} differ "
                            f"({record['slot_compare'][index]!r} vs "
                            f"{compare_key!r})"
                        )

                series: dict[str, dict[str, Any]] = {}
                station_hour_collisions = 0
                collision_rows_total = 0
                retained_station_hours = 0
                sentinel_values_retained = 0
                negative_values_retained = 0
                for code in sorted(series_acc):
                    record = series_acc[code]
                    validity_counts = {
                        key: int(record["validity_counts"][key])
                        for key in sorted(
                            record["validity_counts"],
                            key=lambda item: int(item),
                        )
                    }
                    station_hour_collisions += len(record["collision_slots"])
                    collision_rows_total += int(record["collision_rows"])
                    retained_station_hours += int(record["n_rows"])
                    sentinel_values_retained += int(record["sentinel_count"])
                    negative_values_retained += int(record["negative_count"])
                    series[code] = {
                        "v": record["v"],
                        "f": record["f"],
                        "source_rows": int(record["source_rows"]),
                        "n_rows": int(record["n_rows"]),
                        "collision_rows": int(record["collision_rows"]),
                        "sentinel_count": int(record["sentinel_count"]),
                        "validity_counts": validity_counts,
                    }

                pollutant_meta = {
                    "id": pid,
                    "code": code_value,
                    "notation": pollutant["notation"],
                    "label": pollutant["label"],
                    "name": pollutant["name"],
                    "unit": pollutant["unit"],
                    "unit_raw": pollutant["unit_raw"],
                    "file": f"aria_eea_{pid}.json",
                    "classes": classes,
                    "note": (
                        "classi di visualizzazione (quantili dei valori non "
                        "sentinella); non sono soglie"
                    ),
                }
                pollutant_layers.append(pollutant_meta)
                counts = {
                    "rows": rows_count,
                    "stations_in_file": stations_in_file,
                    "stations_with_map": len(series),
                    "sentinel_values": sentinel_values,
                    "negative_values": negative_values,
                    "retained_station_hours": retained_station_hours,
                    "sentinel_values_retained": sentinel_values_retained,
                    "negative_values_retained": negative_values_retained,
                    "station_hour_collisions": station_hour_collisions,
                    "collision_rows": collision_rows_total,
                    "collision_conflict_rows": 0,
                    "collision_rule": collision_rule,
                }
                pollutant_collision_quality[pid] = {
                    "station_hour_collisions": station_hour_collisions,
                    "collision_rows": collision_rows_total,
                    "collision_conflict_rows": 0,
                    "collision_rule": collision_rule,
                    "retained_station_hours": retained_station_hours,
                    "sentinel_values_retained": sentinel_values_retained,
                    "negative_values_retained": negative_values_retained,
                }
                layer_station_hour_collisions += station_hour_collisions
                layer_collision_rows += collision_rows_total
                layer_retained_station_hours += retained_station_hours
                layer_sentinel_values_retained += sentinel_values_retained
                layer_negative_values_retained += negative_values_retained
                files[f"aria_eea_{pid}.json"] = {
                    "pollutant": dict(pollutant_meta),
                    "times": list(times),
                    "series": series,
                    "counts": counts,
                }

            quality = {
                "raw_rows": int(overall_raw_rows),
                "stations_eea": len(eea_codes),
                "stations_matched": len(matched_codes),
                "stations_unmatched": len(unmatched_codes),
                "unmatched_station_codes": unmatched_codes,
                "sentinel_values": int(overall_sentinel),
                "negative_non_sentinel": int(overall_negative),
                "verification_codes": verification_codes,
                "retained_station_hours": layer_retained_station_hours,
                "sentinel_values_retained": layer_sentinel_values_retained,
                "negative_non_sentinel_retained": (
                    layer_negative_values_retained
                ),
                "station_hour_collisions": layer_station_hour_collisions,
                "collision_rows": layer_collision_rows,
                "collision_conflict_rows": 0,
                "collision_rule": collision_rule,
                "by_pollutant": pollutant_collision_quality,
            }
            layer = {
                "id": "aria-eea",
                "category": "aria",
                "kind": "air_eea_observations",
                "available": True,
                "label": "Qualità dell'aria EEA — gennaio 2024",
                "short_label": "Aria EEA",
                "description": (
                    "Valori orari grezzi di sette inquinanti (NO₂, PM10, "
                    "PM2.5, O₃, SO₂, CO, C₆H₆) per le stazioni EEA in "
                    "Italia, gennaio 2024, mostrati per l'ora selezionata. "
                    "Le coordinate provengono dal registro stazioni GRINS "
                    "tramite incrocio candidato per codice stazione."
                ),
                "caveat": (
                    "Il valore -9999 è una sentinella esclusa e non viene mai "
                    "tracciato come concentrazione; i codici di validità e "
                    "verifica sono quelli della fonte. Le coordinate provengono "
                    "da un incrocio candidato per codice stazione con il "
                    "registro GRINS (16 stazioni senza coordinata). I valori "
                    "negativi diversi da -9999 sono preservati come riportati; "
                    "le righe identiche per stessa stazione-ora sono collassate "
                    "e i conflitti bloccano la build; le classi sono di "
                    "visualizzazione, non soglie. Nessuna aggregazione oraria "
                    "o confronto tra inquinanti."
                ),
                "caveat_short": (
                    "Valori orari grezzi EEA; -9999 non tracciato; coordinate "
                    "da incrocio candidato GRINS."
                ),
                "period": "2024-01",
                "period_label": "Gennaio 2024",
                "unit": "µg/m³ (CO in mg/m³) — valori orari come riportati dalla fonte",
                "source": "EEA — Air Quality e-Reporting Italia, gennaio 2024",
                "source_short": "EEA · gen 2024",
                "license": "CC-BY-4.0",
                "limitations": [
                    "Copertura limitata a gennaio 2024 e alle 648 stazioni "
                    "presenti nel file E1a; nessuna media o aggregazione.",
                    "Sentinella -9999 distinta dall'assenza di riga; i valori "
                    "negativi non sentinella restano valori grezzi della fonte.",
                    "I codici di validità (-99, -1, 1, 2, 3) e verifica (1) "
                    "sono etichette grezze della fonte, non giudizi di qualità.",
                    "Incrocio candidato codice stazione EEA → registro GRINS: "
                    "632 corrispondenze, 16 stazioni senza coordinata; "
                    "accuratezza ed epoca delle coordinate non documentate.",
                    "Righe identiche per stessa stazione-ora collassate "
                    "(duplicati esatti di Samplingpoint/Validity con stesso "
                    "valore); righe conflittuali per stessa stazione-ora "
                    "falliscono la build invece di scegliere arbitrariamente. "
                    "I conteggi per stazione riportano source_rows, n_rows "
                    "(ore uniche), collision_rows e validity_counts sulle ore "
                    "uniche considerate.",
                    "Le classi cromatiche sono classi di visualizzazione "
                    "(quantili dei valori non sentinella), non soglie.",
                    "Anteprima interna: pubblicazione ritenuta (withheld).",
                ],
                "provenance": [
                    "EEA — Air Quality e-Reporting, membro E1a/data.parquet, "
                    "gennaio 2024: Samplingpoint, Pollutant, Start, Value, "
                    "Validity, Verification con proiezione esplicita; righe "
                    "ordinate per Start, Samplingpoint, Value, Validity per "
                    "rendere deterministico il controllo delle collisioni.",
                    "Coordinate e metadati stazione: registro GRINS "
                    "Station_registry_information.CSV (campo AirQualityStation "
                    "senza prefisso STA., Longitude, Latitude, Altitude, tipo, "
                    "area, COD_REG, COD_PROV, COMUNE).",
                    "Nessun valore aggregato, nessuna conversione di unità: "
                    "µg/m³ tranne CO in mg/m³ come dichiarato dalla fonte.",
                ],
                "missing_requirements": [
                    "Coordinate ufficiali delle stazioni EEA non acquisite: "
                    "incrocio candidato con registro GRINS (16 stazioni senza "
                    "coordinata).",
                    "Revisione umana di codici di validità e sentinelle non "
                    "completata.",
                ],
                "geometry_file": "aria_eea.geojson",
                "default_pollutant": "no2",
                "default_time": "2024-01-15T12:00:00",
                "pollutants": pollutant_layers,
                "status_legend": [dict(item) for item in EEA_STATUS_LEGEND],
                "selectors": [
                    {
                        "id": "pollutant",
                        "type": "select",
                        "options": [
                            {
                                "value": item["id"],
                                "label": item["label"],
                            }
                            for item in EEA_POLLUTANTS
                        ],
                        "default": "no2",
                    },
                    {
                        "id": "time",
                        "type": "hour",
                        "min": times[0],
                        "max": times[-1],
                        "default": "2024-01-15T12:00:00",
                    },
                ],
                "quality": quality,
            }
            counts_meta = {
                "aria_eea_stations": len(matched_codes),
                "aria_eea_rows": int(overall_raw_rows),
            }
            sources = [{
                "id": "aria-eea",
                "label": "EEA — Qualità dell'aria Italia 2024 (E1a)",
                "publisher": "EEA",
                "period": "2024-01",
                "dataset_id": "eea-air-quality-it-2024-01",
                "role": "air_observations",
                "license": "CC-BY-4.0",
            }]
            return {
                "files": files,
                "layer": layer,
                "sources": sources,
                "counts": counts_meta,
                "limitations": [
                    "EEA: la sentinella -9999 non è mai tracciata come "
                    "concentrazione; i codici di validità e verifica sono "
                    "grezzi e l'incrocio coordinate con il registro GRINS è "
                    "candidato (16 stazioni senza coordinata).",
                ],
            }


# ----------------------------------------------------------------------
# ARPA FVG air quality (NO2 and PM10 daily series)
# ----------------------------------------------------------------------
_FVG_NO2_COLUMNS = (
    "data_misura",
    "dati_insuff",
    "pres_superam",
    "attivo_dal",
    "attivo_fino_al",
    "parametro",
    "param_abbrev",
    "unita_misura",
    "ubicaz_att_dal",
    "ubicaz_att_fino_al",
    "ubicazione",
    "longitudine",
    "latitudine",
    "rete",
    "media_oraria_max",
    "ora_media_oraria_max",
)

_FVG_PM10_COLUMNS = (
    "data_misura",
    "dati_insuff",
    "pres_superam",
    "attivo_dal",
    "attivo_fino_al",
    "unita_misura",
    "ubicazione",
    "longitudine",
    "latitudine",
    "rete",
    "media_giornaliera",
    "geocoded_column",
)


def _fvg_valid_coordinates(
    lon: object, lat: object
) -> tuple[float, float] | None:
    lon_value = parse_decimal_dot(lon)
    lat_value = parse_decimal_dot(lat)
    if lon_value is None or lat_value is None:
        return None
    if lon_value == 0 and lat_value == 0:
        return None
    return (
        _round_number(lon_value, 6),
        _round_number(lat_value, 6),
    )


def build_fvg_air(
    snapshots: Mapping[str, Mapping[str, Any]],
    scratch_dir: Path,
) -> dict[str, Any]:
    files: dict[str, Any] = {}
    pollutant_layers: list[dict[str, Any]] = []
    per_pollutant_quality: dict[str, dict[str, Any]] = {}
    per_pollutant_latest_valid: dict[str, dict[str, dict[str, Any]]] = {}
    per_pollutant_latest_network: dict[str, dict[str, tuple[str, str]]] = {}
    per_pollutant_dates: dict[str, list[str]] = {}
    per_pollutant_valid_names: dict[str, set[str]] = {}
    per_pollutant_omitted: dict[str, list[str]] = {}

    with _connect(scratch_dir) as database:
        for index, config in enumerate(FVG_AIR_POLLUTANTS):
            pid = config["id"]
            snapshot = snapshots[config["snapshot"]]
            source_path = snapshot["path"]
            all_columns = (
                _FVG_NO2_COLUMNS if pid == "no2" else _FVG_PM10_COLUMNS
            )
            table_name = f"fvg_{pid}"
            raw_rows = int(_fetch_all(
                database,
                f"SELECT COUNT(*) FROM {_csv_sql(source_path)}",
            )[0][0])
            try:
                database.execute(
                    f"CREATE TEMP TABLE {table_name} AS "
                    f"SELECT DISTINCT {_columns_sql(all_columns)} "
                    f"FROM {_csv_sql(source_path)}"
                )
            except Exception as error:
                raise CitizenBuildError(
                    f"ARPA FVG {pid} CSV could not be materialized"
                ) from error
            distinct_rows = int(_fetch_all(
                database, f"SELECT COUNT(*) FROM {table_name}"
            )[0][0])
            duplicate_rows = raw_rows - distinct_rows

            value_column = config["value_column"]
            dates = [
                str(row[0])
                for row in _fetch_all(
                    database,
                    "SELECT DISTINCT strftime("
                    "CAST(data_misura AS TIMESTAMP), '%Y-%m-%d') "
                    f"FROM {table_name} ORDER BY 1",
                )
                if row[0]
            ]
            if not dates:
                raise CitizenBuildError(
                    f"ARPA FVG {pid} has no measurement dates"
                )
            date_index = {
                value: position for position, value in enumerate(dates)
            }
            all_names: set[str] = set()
            invalid_row_counts: Counter[str] = Counter()
            invalid_rows_total = 0
            latest_valid: dict[str, dict[str, Any]] = {}
            latest_valid_key: dict[str, tuple[str, float, float]] = {}
            latest_network: dict[str, tuple[str, str]] = {}
            latest_network_key: dict[str, tuple[str, str]] = {}
            series_acc: dict[str, list[list[Any]]] = {}
            numeric_values: list[float] = []
            rows_used = 0
            sql = (
                f"SELECT ubicazione, data_misura, dati_insuff, pres_superam, "
                f"longitudine, latitudine, rete, "
                f"{_quote_ident(value_column)} FROM {table_name} "
                "ORDER BY data_misura, ubicazione, longitudine, latitudine, "
                f"TRY_CAST({_quote_ident(value_column)} AS DOUBLE), "
                f"{_quote_ident(value_column)}, dati_insuff, pres_superam, rete"
            )
            for (
                name,
                measured_at,
                insuff,
                exceed,
                longitude,
                latitude,
                network_value,
                raw_value,
            ) in _iter_rows(database, sql, batch_size=20000):
                name_text = str(name)
                all_names.add(name_text)
                date_text = _parse_iso_date(measured_at, label=f"FVG {pid}")
                coords = _fvg_valid_coordinates(longitude, latitude)
                if coords is None:
                    invalid_row_counts[name_text] += 1
                    invalid_rows_total += 1
                    continue
                lon, lat = coords
                candidate_key = (date_text, lon, lat)
                if (
                    name_text not in latest_valid_key
                    or candidate_key > latest_valid_key[name_text]
                ):
                    latest_valid_key[name_text] = candidate_key
                    latest_valid[name_text] = {
                        "date": date_text,
                        "lon": lon,
                        "lat": lat,
                    }
                if network_value is not None and str(network_value).strip():
                    network_text = str(network_value).strip()
                    network_key = (date_text, network_text)
                    if (
                        name_text not in latest_network_key
                        or network_key > latest_network_key[name_text]
                    ):
                        latest_network_key[name_text] = network_key
                        latest_network[name_text] = (
                            network_text,
                            date_text,
                        )
                value = parse_decimal_dot(raw_value)
                if value is None:
                    raise CitizenBuildError(
                        f"ARPA FVG {pid} has a non-numeric measurement value"
                    )
                position = date_index.get(date_text)
                if position is None:
                    raise CitizenBuildError(
                        f"ARPA FVG {pid} row has a date outside the axis"
                    )
                series_acc.setdefault(name_text, []).append([
                    position,
                    _round_number(value, 4),
                    _normalize_source_flag(insuff),
                    _normalize_source_flag(exceed),
                ])
                numeric_values.append(value)
                rows_used += 1
            valid_names = set(series_acc)
            omitted_names = sorted(all_names - valid_names)
            mixed_names = sorted(
                name for name in valid_names
                if invalid_row_counts.get(name, 0) > 0
            )
            invalid_rows_from_mixed = sum(
                invalid_row_counts[name] for name in mixed_names
            )
            invalid_rows_omitted = (
                invalid_rows_total - invalid_rows_from_mixed
            )
            if set(latest_valid) != valid_names:
                raise CitizenBuildError(
                    f"ARPA FVG {pid}: valid stations lack latest coordinates"
                )
            for entries in series_acc.values():
                entries.sort(key=lambda item: item[0])
            classes = visualization_classes(numeric_values, decimals=4)

            per_pollutant_dates[pid] = dates
            per_pollutant_latest_valid[pid] = latest_valid
            per_pollutant_latest_network[pid] = latest_network
            per_pollutant_valid_names[pid] = valid_names
            per_pollutant_omitted[pid] = omitted_names
            per_pollutant_quality[pid] = {
                "raw_rows": raw_rows,
                "distinct_rows": distinct_rows,
                "duplicate_rows": duplicate_rows,
                "rows_used": rows_used,
                "stations": len(series_acc),
                "stations_in_file": len(all_names),
                "omitted_no_coords": len(omitted_names),
                "omitted_no_coords_names": omitted_names,
                "invalid_coord_rows_total": invalid_rows_total,
                "invalid_coord_rows_dropped": invalid_rows_total,
                "invalid_coord_rows_from_mixed_stations": (
                    invalid_rows_from_mixed
                ),
                "invalid_coord_rows_omitted_stations": (
                    invalid_rows_omitted
                ),
                "mixed_coord_stations": mixed_names,
                "mixed_coord_stations_count": len(mixed_names),
                "dates": len(dates),
                "classes": classes,
            }
            per_pollutant_quality[pid]["series"] = series_acc

    # Assign deterministic station ids over the union of valid names.
    union_valid_names = sorted(
        set(per_pollutant_valid_names.get("no2", set()))
        | set(per_pollutant_valid_names.get("pm10", set()))
    )
    station_id_by_name = {
        name: f"fvg-{position:04d}"
        for position, name in enumerate(union_valid_names, start=1)
    }

    features: list[dict[str, Any]] = []
    for name in union_valid_names:
        candidates: list[tuple[str, str, dict[str, Any]]] = []
        for pid in ("no2", "pm10"):
            latest = per_pollutant_latest_valid.get(pid, {}).get(name)
            if latest is not None:
                candidates.append((latest["date"], pid, latest))
        if not candidates:
            continue
        # Most recent record; a tie prefers PM10 deterministically.
        _, _, latest_row = max(
            candidates, key=lambda item: (item[0], 1 if item[1] == "pm10" else 0)
        )
        network_candidates: list[tuple[str, str]] = []
        for pid in ("no2", "pm10"):
            network_entry = per_pollutant_latest_network.get(pid, {}).get(name)
            if network_entry is not None:
                network_candidates.append(network_entry)
        network = (
            max(network_candidates, key=lambda item: item[1])[0]
            if network_candidates
            else None
        )
        station_id = station_id_by_name[name]
        features.append(_point_feature(
            station_id,
            {
                "id": station_id,
                "name": name,
                "network": network,
                "lon": latest_row["lon"],
                "lat": latest_row["lat"],
                "has_no2": name in per_pollutant_valid_names.get("no2", set()),
                "has_pm10": name in per_pollutant_valid_names.get("pm10", set()),
            },
            latest_row["lon"],
            latest_row["lat"],
        ))
    files["aria_fvg.geojson"] = _feature_collection(features)

    for config in FVG_AIR_POLLUTANTS:
        pid = config["id"]
        quality = per_pollutant_quality[pid]
        series_map = {
            station_id_by_name[name]: {"e": entries}
            for name, entries in quality.pop("series").items()
            if name in station_id_by_name
        }
        pollutant_meta = {
            "id": pid,
            "source_abbrev": config["source_abbrev"],
            "label": config["label"],
            "name": config["name"],
            "unit": config["unit"],
            "unit_raw": config["unit_raw"],
            "file": config["file"],
            "classes": quality["classes"],
            "flag_fields": ["insufficient", "exceed"],
            "note": (
                "classi di visualizzazione (quantili dei valori giornalieri); "
                "non sono soglie"
            ),
        }
        pollutant_layers.append(pollutant_meta)
        counts = {
            "raw_rows": quality["raw_rows"],
            "distinct_rows": quality["distinct_rows"],
            "duplicate_rows": quality["duplicate_rows"],
            "rows_used": quality["rows_used"],
            "stations": len(series_map),
            "stations_in_file": quality["stations_in_file"],
            "omitted_no_coords": quality["omitted_no_coords"],
            "omitted_no_coords_names": quality["omitted_no_coords_names"],
            "invalid_coord_rows_dropped": quality[
                "invalid_coord_rows_dropped"
            ],
            "invalid_coord_rows_from_mixed_stations": quality[
                "invalid_coord_rows_from_mixed_stations"
            ],
            "invalid_coord_rows_omitted_stations": quality[
                "invalid_coord_rows_omitted_stations"
            ],
            "mixed_coord_stations": quality["mixed_coord_stations"],
            "mixed_coord_stations_count": quality[
                "mixed_coord_stations_count"
            ],
        }
        files[config["file"]] = {
            "pollutant": dict(pollutant_meta),
            "dates": list(per_pollutant_dates[pid]),
            "series": series_map,
            "counts": counts,
        }

    by_quality = {
        pid: {
            key: value
            for key, value in per_pollutant_quality[pid].items()
            if key != "classes"
        }
        for pid in ("no2", "pm10")
    }
    all_dates = sorted(
        set(per_pollutant_dates.get("no2", []))
        | set(per_pollutant_dates.get("pm10", []))
    )
    date_min, date_max = _date_min_max(all_dates)
    default_date = "2026-12-20" if "2026-12-20" in all_dates else date_max
    layer = {
        "id": "aria-fvg",
        "category": "aria",
        "kind": "air_station_series",
        "available": True,
        "label": "Qualità dell'aria FVG — NO₂ e PM10",
        "short_label": "Aria FVG",
        "description": (
            "Serie giornaliere grezze di NO₂ (massimo orario giornaliero) e "
            "PM10 (media giornaliera) per le stazioni ARPA FVG, 2005–2026. "
            "Le righe identiche della fonte sono conteggiate e rimosse solo "
            "per la visualizzazione; i flag dati_insuff e pres_superam sono "
            "quelli dichiarati dalla fonte."
        ),
        "caveat": (
            "I duplicati esatti della fonte sono divulgati nei conteggi e "
            "rimossi solo dalla serie mostrata; nessun valore è aggregato o "
            "interpolato. Le date senza riga restano assenti. I flag "
            "dati_insuff e pres_superam sono etichette della fonte "
            "(True/Vero normalizzati a booleano) e non valutazioni derivate. "
            "Le righe con coordinate non valide (assenti o 0/0) sono escluse "
            "dalla serie; la stazione è esclusa solo se nessuna riga ha "
            "coordinate valide e le coordinate sono prese dall'ultima riga "
            "valida. Le classi cromatiche sono quantili di visualizzazione, "
            "non soglie."
        ),
        "caveat_short": (
            "Serie giornaliere grezze ARPA FVG; duplicati esatti divulgati; "
            "righe con coordinate non valide escluse, stazione omessa solo se "
            "nessuna riga valida; classi non soglie."
        ),
        "period": "2005-2026",
        "period_label": "2005–2026",
        "unit": "µg/m³ — valori giornalieri come riportati dalla fonte",
        "source": "ARPA FVG — Qualità dell'aria NO₂ e PM10",
        "source_short": "ARPA FVG · 2005–2026",
        "license": "IODL-2.0",
        "limitations": [
            f"NO₂: {by_quality['no2']['raw_rows']} righe grezze, "
            f"{by_quality['no2']['distinct_rows']} righe distinte esatte, "
            f"{by_quality['no2']['duplicate_rows']} duplicati esatti rimossi "
            "solo dalla serie mostrata.",
            f"PM10: {by_quality['pm10']['raw_rows']} righe grezze, "
            f"{by_quality['pm10']['distinct_rows']} righe distinte esatte.",
            "Regola coordinate per riga: una riga è valida se longitudine e "
            "latitudine sono numeri finiti non entrambi 0/0; le righe non "
            "valide sono escluse dalle serie e la stazione è omessa solo se "
            "nessuna riga ha coordinate valide. Stazioni omesse: "
            f"NO₂ {by_quality['no2']['omitted_no_coords']} nomi, PM10 "
            f"{by_quality['pm10']['omitted_no_coords']} nomi; i nomi non "
            "vengono fusi o normalizzati.",
            "Righe con coordinate non valide escluse: "
            f"NO₂ {by_quality['no2']['invalid_coord_rows_dropped']} "
            f"({by_quality['no2']['mixed_coord_stations_count']} stazioni "
            f"miste: {', '.join(by_quality['no2']['mixed_coord_stations']) or 'nessuna'}), "
            f"PM10 {by_quality['pm10']['invalid_coord_rows_dropped']} "
            f"({by_quality['pm10']['mixed_coord_stations_count']} stazioni "
            f"miste: {', '.join(by_quality['pm10']['mixed_coord_stations']) or 'nessuna'}).",
            "Le coordinate variano nel tempo nella fonte: viene usata "
            "l'ultima riga con coordinate valide per stazione (data e "
            "coordinate come chiave deterministica); nessuna verifica "
            "geometrica.",
            "I flag sono della fonte e non soglie o giudizi; le classi sono "
            "di visualizzazione.",
            "Anteprima interna: pubblicazione ritenuta (withheld).",
        ],
        "provenance": [
            "ARPA FVG — ARPAFVG_aria_NO2.csv e ARPAFVG_aria_PM10.csv: "
            "proiezione esplicita di data_misura, ubicazione, coordinate, "
            "rete, media_oraria_max/media_giornaliera, dati_insuff, "
            "pres_superam.",
            "Righe esattamente duplicate rimosse solo per la serie; conteggi "
            "grezzi, distinti e duplicati riportati in quality e counts.",
            "Righe con coordinate non valide (assenti o 0/0) escluse dalle "
            "serie; stazione mantenuta se esiste almeno una riga con "
            "coordinate valide; coordinate dall'ultima riga valida (WGS84 "
            "dichiarate dalla fonte, arrotondate a 6 decimali).",
            "Nome stazione mantenuto come nella fonte.",
        ],
        "geometry_file": "aria_fvg.geojson",
        "default_pollutant": "no2",
        "default_date": default_date,
        "pollutants": pollutant_layers,
        "status_legend": [dict(item) for item in FLAG_CLASSES],
        "selectors": [
            {
                "id": "pollutant",
                "type": "select",
                "options": [
                    {"value": item["id"], "label": item["label"]}
                    for item in FVG_AIR_POLLUTANTS
                ],
                "default": "no2",
            },
            {
                "id": "date",
                "type": "date",
                "min": date_min,
                "max": date_max,
                "default": default_date,
            },
        ],
        "quality": {
            "raw_rows": (
                by_quality["no2"]["raw_rows"]
                + by_quality["pm10"]["raw_rows"]
            ),
            "distinct_rows": (
                by_quality["no2"]["distinct_rows"]
                + by_quality["pm10"]["distinct_rows"]
            ),
            "duplicate_rows": (
                by_quality["no2"]["duplicate_rows"]
                + by_quality["pm10"]["duplicate_rows"]
            ),
            "dedupe_rule": (
                "exact duplicate rows removed for display; raw and distinct "
                "counts disclosed"
            ),
            "by_pollutant": by_quality,
            "omitted_no_coords": {
                "no2": by_quality["no2"]["omitted_no_coords"],
                "pm10": by_quality["pm10"]["omitted_no_coords"],
            },
            "omitted_no_coords_names": {
                "no2": by_quality["no2"]["omitted_no_coords_names"],
                "pm10": by_quality["pm10"]["omitted_no_coords_names"],
            },
            "invalid_coord_rows_dropped": {
                "no2": by_quality["no2"]["invalid_coord_rows_dropped"],
                "pm10": by_quality["pm10"]["invalid_coord_rows_dropped"],
            },
            "invalid_coord_rows_from_mixed_stations": {
                "no2": by_quality["no2"][
                    "invalid_coord_rows_from_mixed_stations"
                ],
                "pm10": by_quality["pm10"][
                    "invalid_coord_rows_from_mixed_stations"
                ],
            },
            "mixed_coord_stations": {
                "no2": by_quality["no2"]["mixed_coord_stations"],
                "pm10": by_quality["pm10"]["mixed_coord_stations"],
            },
            "station_rule": (
                "righe con coordinate non valide (assenti o 0/0) escluse; "
                "stazione esclusa solo se nessuna riga ha coordinate valide"
            ),
            "stations_features": len(features),
        },
    }
    sources = [
        _source_entry(
            source_id="aria-fvg-no2",
            label="ARPA FVG — Aria Biossido di Azoto (NO₂)",
            publisher="ARPA FVG",
            period="2005-2026",
            dataset_id="arpa-fvg-aria-no2",
            role="air_observations",
            license_name="IODL-2.0",
        ),
        _source_entry(
            source_id="aria-fvg-pm10",
            label="ARPA FVG — Aria PM10",
            publisher="ARPA FVG",
            period="2005-2026",
            dataset_id="arpa-fvg-aria-pm10",
            role="air_observations",
            license_name="IODL-2.0",
        ),
    ]
    return {
        "files": files,
        "layer": layer,
        "sources": sources,
        "counts": {
            "aria_fvg_stations": len(features),
            "aria_fvg_rows": (
                by_quality["no2"]["raw_rows"]
                + by_quality["pm10"]["raw_rows"]
            ),
        },
        "limitations": [
            "ARPA FVG aria: duplicati esatti divulgati e rimossi solo dalla "
            "serie mostrata; i flag fonte non sono soglie; coordinate "
            "dell'ultimo record per nome stazione con stazioni 0/0 escluse.",
        ],
    }


# ----------------------------------------------------------------------
# ARPA Puglia air quality 2023 (12 monthly CSVs)
# ----------------------------------------------------------------------
_PUGLIA_AIR_COLUMNS = (
    "data_di_misurazione",
    "id_station",
    "denominazione",
    "comune",
    "provincia",
    "Longitude",
    "Latitude",
    "tipologia_di_area",
    "tipologia_di_stazione",
    "rete",
    "interesse_rete",
    "inquinante_misurato",
    "valore_inquinante_misurato",
    "limite",
    "unita_misura",
    "superamenti",
    "indice_qualita",
    "classe_qualita",
)

_PUGLIA_AIR_VALUE_COLUMNS = (
    "data_di_misurazione",
    "id_station",
    "denominazione",
    "comune",
    "provincia",
    "Longitude",
    "Latitude",
    "tipologia_di_area",
    "tipologia_di_stazione",
    "rete",
    "inquinante_misurato",
    "valore_inquinante_misurato",
)


def _is_missing_puglia_air(value: object) -> bool:
    if value is None:
        return True
    text = str(value).strip()
    return not text or text.lower() == "null"


def build_puglia_air(
    snapshots: Mapping[str, Mapping[str, Any]],
    scratch_dir: Path,
) -> dict[str, Any]:
    month_paths = [
        snapshots[dataset_id]["path"] for dataset_id in PUGLIA_AIR_DATASETS
    ]
    with _connect(scratch_dir) as database:
        by_month: list[dict[str, Any]] = []
        total_raw = 0
        total_distinct = 0
        for dataset_id, path in zip(
            PUGLIA_AIR_DATASETS, month_paths, strict=True
        ):
            raw_count = int(_fetch_all(
                database,
                f"SELECT COUNT(*) FROM {_csv_sql(path)}",
            )[0][0])
            distinct_count = int(_fetch_all(
                database,
                "SELECT COUNT(*) FROM ("
                f"SELECT DISTINCT {_columns_sql(_PUGLIA_AIR_COLUMNS)} "
                f"FROM {_csv_sql(path)})",
            )[0][0])
            total_raw += raw_count
            total_distinct += distinct_count
            by_month.append({
                "month": dataset_id[-2:],
                "raw_rows": raw_count,
                "distinct_rows": distinct_count,
                "duplicate_rows": raw_count - distinct_count,
            })

        union_sql = " UNION ALL ".join(
            f"SELECT {_columns_sql(_PUGLIA_AIR_COLUMNS)} "
            f"FROM {_csv_sql(path)}"
            for path in month_paths
        )
        try:
            database.execute(
                "CREATE TEMP TABLE puglia_air AS "
                f"SELECT DISTINCT {_columns_sql(_PUGLIA_AIR_COLUMNS)} "
                f"FROM ({union_sql})"
            )
        except Exception as error:
            raise CitizenBuildError(
                "ARPA Puglia air monthly CSVs could not be materialized"
            ) from error
        overall_distinct = int(_fetch_all(
            database, "SELECT COUNT(*) FROM puglia_air"
        )[0][0])
        if overall_distinct != total_distinct:
            raise CitizenBuildError(
                "ARPA Puglia air distinct row total disagrees with monthly sum"
            )

        dates = [
            str(row[0])
            for row in _fetch_all(
                database,
                "SELECT DISTINCT data_di_misurazione FROM puglia_air "
                "ORDER BY 1",
            )
            if row[0]
        ]
        if len(dates) != 365:
            raise CitizenBuildError(
                f"ARPA Puglia air: expected 365 dates, found {len(dates)}"
            )
        date_index = {value: position for position, value in enumerate(dates)}

        station_rows = _fetch_dicts(
            database,
            "SELECT id_station, denominazione, comune, provincia, "
            "Longitude, Latitude, tipologia_di_area, tipologia_di_stazione, "
            "rete FROM puglia_air GROUP BY 1,2,3,4,5,6,7,8,9",
        )
        if len({row["id_station"] for row in station_rows}) != len(
            station_rows
        ):
            raise CitizenBuildError(
                "ARPA Puglia air station metadata conflicts across rows"
            )
        station_rows.sort(
            key=lambda row: (
                int(row["id_station"])
                if str(row["id_station"]).isdigit()
                else 10**9,
                str(row["id_station"]),
            )
        )
        features: list[dict[str, Any]] = []
        for row in station_rows:
            lon = parse_decimal_dot(row["Longitude"])
            lat = parse_decimal_dot(row["Latitude"])
            if lon is None or lat is None or lon == 0 or lat == 0:
                raise CitizenBuildError(
                    "ARPA Puglia air station lacks valid coordinates"
                )
            station_id = str(row["id_station"])
            features.append(_point_feature(
                station_id,
                {
                    "id": station_id,
                    "name": row["denominazione"],
                    "comune": row["comune"],
                    "provincia": row["provincia"],
                    "lon": _round_number(lon, 6),
                    "lat": _round_number(lat, 6),
                    "area_type": row["tipologia_di_area"],
                    "station_type": row["tipologia_di_stazione"],
                    "network": row["rete"],
                },
                _round_number(lon, 6),
                _round_number(lat, 6),
            ))

        # Raw rows per pollutant for duplicate/missing disclosure.
        raw_union = " UNION ALL ".join(
            f"SELECT inquinante_misurato, valore_inquinante_misurato "
            f"FROM {_csv_sql(path)}"
            for path in month_paths
        )
        raw_stats = {
            str(row[0]): (int(row[1]), int(row[2] or 0))
            for row in _fetch_all(
                database,
                "SELECT inquinante_misurato, COUNT(*), SUM(CASE WHEN "
                "valore_inquinante_misurato IS NULL OR "
                "trim(valore_inquinante_misurato) = '' OR "
                "lower(trim(valore_inquinante_misurato)) = 'null' "
                "THEN 1 ELSE 0 END) "
                f"FROM ({raw_union}) GROUP BY 1",
            )
        }
        distinct_stats = {
            str(row[0]): (int(row[1]), int(row[2] or 0))
            for row in _fetch_all(
                database,
                "SELECT inquinante_misurato, COUNT(*), SUM(CASE WHEN "
                "valore_inquinante_misurato IS NULL OR "
                "trim(valore_inquinante_misurato) = '' OR "
                "lower(trim(valore_inquinante_misurato)) = 'null' "
                "THEN 1 ELSE 0 END) "
                "FROM puglia_air GROUP BY 1",
            )
        }

        files: dict[str, Any] = {
            "aria_puglia.geojson": _feature_collection(features)
        }
        pollutant_layers: list[dict[str, Any]] = []
        for config in PUGLIA_AIR_POLLUTANTS:
            pid = config["id"]
            source_label = config["source_label"]
            raw_pollutant = raw_stats.get(source_label, (0, 0))
            distinct_pollutant = distinct_stats.get(source_label, (0, 0))
            rows = _fetch_all(
                database,
                "SELECT id_station, data_di_misurazione, "
                "valore_inquinante_misurato FROM puglia_air "
                "WHERE inquinante_misurato = ? "
                "ORDER BY data_di_misurazione, id_station, "
                "valore_inquinante_misurato",
                [source_label],
            )
            series_acc: dict[str, list[list[Any]]] = {}
            numeric_values: list[float] = []
            missing_rows = 0
            for station_id, measured_on, raw_value in rows:
                if _is_missing_puglia_air(raw_value):
                    missing_rows += 1
                    continue
                value = parse_decimal_dot(raw_value)
                if value is None:
                    raise CitizenBuildError(
                        f"ARPA Puglia air {pid} has a non-numeric value"
                    )
                date_text = _parse_iso_date(
                    measured_on, label=f"ARPA Puglia air {pid}"
                )
                position = date_index.get(date_text)
                if position is None:
                    raise CitizenBuildError(
                        f"ARPA Puglia air {pid} date outside the axis"
                    )
                station_key = str(station_id)
                series_acc.setdefault(station_key, []).append([
                    position,
                    _round_number(value, 4),
                ])
                numeric_values.append(float(value))
            for entries in series_acc.values():
                entries.sort(key=lambda item: item[0])
            classes = visualization_classes(numeric_values, decimals=4)
            pollutant_meta = {
                "id": pid,
                "source_label": source_label,
                "label": config["label"],
                "name": config["name"],
                "unit": config["unit"],
                "unit_raw": config["unit_raw"],
                "file": f"aria_puglia_{pid}.json",
                "classes": classes,
                "note": (
                    "classi di visualizzazione (quantili dei valori "
                    "giornalieri); non sono soglie"
                ),
            }
            pollutant_layers.append(pollutant_meta)
            counts = {
                "raw_rows": raw_pollutant[0],
                "distinct_rows": distinct_pollutant[0],
                "duplicate_rows": raw_pollutant[0] - distinct_pollutant[0],
                "rows_used": sum(len(entries) for entries in series_acc.values()),
                "missing_values": missing_rows,
                "raw_missing_values": raw_pollutant[1],
                "stations": len(series_acc),
                "dates": len(dates),
            }
            files[f"aria_puglia_{pid}.json"] = {
                "pollutant": dict(pollutant_meta),
                "dates": list(dates),
                "series": {
                    key: {"e": series_acc[key]}
                    for key in sorted(series_acc)
                },
                "counts": counts,
            }

        total_duplicate = total_raw - overall_distinct
        quality = {
            "raw_rows": total_raw,
            "distinct_rows": overall_distinct,
            "duplicate_rows": total_duplicate,
            "dedupe_rule": (
                "exact duplicate rows removed for display; raw and distinct "
                "counts disclosed"
            ),
            "by_month": by_month,
            "stations": len(features),
            "dates": len(dates),
            "missing_values_distinct": sum(
                value[1] for value in distinct_stats.values()
            ),
        }
        layer = {
            "id": "aria-puglia",
            "category": "aria",
            "kind": "air_station_series",
            "available": True,
            "label": "Qualità dell'aria Puglia 2023",
            "short_label": "Aria Puglia",
            "description": (
                "Valori giornalieri grezzi di dieci inquinanti in 74 stazioni "
                "ARPA Puglia per il 2023, mostrati per inquinante e data "
                "selezionati. Le righe esattamente duplicate sono divulgate "
                "e rimosse solo dalla serie mostrata."
            ),
            "caveat": (
                f"Le {total_raw} righe grezze includono {total_duplicate} "
                "duplicati esatti della fonte, rimossi solo dalla serie "
                "mostrata e divulgati per mese. I campi limite, superamenti, "
                "indice di qualità e classe di qualità non sono usati né "
                "mostrati nel livello. Le date senza valore sono assenti, "
                "senza interpolazione. Le classi cromatiche sono quantili di "
                "visualizzazione, non soglie normative o sanitarie."
            ),
            "caveat_short": (
                "Serie giornaliere grezze ARPA Puglia 2023; duplicati esatti "
                "divulgati; limiti e classi fonte non usati."
            ),
            "period": "2023",
            "period_label": "2023",
            "unit": "unità della fonte per inquinante (µg/m³, CO mg/m³, IPA e carbonio nero ng/m³)",
            "source": "ARPA Puglia — Qualità dell'aria 2023 (12 file mensili)",
            "source_short": "ARPA Puglia · 2023",
            "license": "CC-BY-4.0",
            "limitations": [
                f"{total_duplicate} righe esattamente duplicate su "
                f"{total_raw} righe grezze (127.020 righe distinte); rimozione "
                "solo per visualizzazione, conteggi mensili divulgati.",
                "I campi limite, superamenti, indice_qualita e classe_qualita "
                "della fonte non sono proiettati né interpretati.",
                "Valori mancanti ('null', vuoto) saltati e conteggiati; "
                "nessuna interpolazione.",
                "Unità e valori come riportati dalla fonte; nessuna "
                "conversione o aggregazione tra inquinanti o stazioni.",
                "Le classi cromatiche sono classi di visualizzazione "
                "(quantili), non soglie.",
                "Anteprima interna: pubblicazione ritenuta (withheld).",
            ],
            "provenance": [
                "ARPA Puglia — 12 CSV mensili ARPAPuglia_qualita_aria_2023_01..12: "
                "proiezione esplicita di data_di_misurazione, id_station, "
                "denominazione, comune, provincia, coordinate, tipologie, "
                "rete, inquinante_misurato, valore_inquinante_misurato.",
                "Deduplica esatta sull'intera riga sorgente ai fini della "
                "visualizzazione; i campi esclusi non compaiono nei dati UI.",
                "Coordinate WGS84 dichiarate dalla fonte; stazioni ordinate "
                "per id_station.",
            ],
            "geometry_file": "aria_puglia.geojson",
            "default_pollutant": "no2",
            "default_date": "2023-01-01",
            "pollutants": pollutant_layers,
            "status_legend": [],
            "selectors": [
                {
                    "id": "pollutant",
                    "type": "select",
                    "options": [
                        {"value": item["id"], "label": item["label"]}
                        for item in PUGLIA_AIR_POLLUTANTS
                    ],
                    "default": "no2",
                },
                {
                    "id": "date",
                    "type": "date",
                    "min": dates[0],
                    "max": dates[-1],
                    "default": "2023-01-01",
                },
            ],
            "quality": quality,
        }
        sources = [
            _source_entry(
                source_id=f"aria-puglia-2023-{month:02d}",
                label=(
                    "ARPA Puglia — Qualità dell'aria 2023 "
                    f"mese {month:02d}"
                ),
                publisher="ARPA Puglia",
                period="2023",
                dataset_id=f"arpa-puglia-qualita-aria-2023-{month:02d}",
                role="air_observations",
                license_name="CC-BY-4.0",
            )
            for month in range(1, 13)
        ]
        return {
            "files": files,
            "layer": layer,
            "sources": sources,
            "counts": {
                "aria_puglia_stations": len(features),
                "aria_puglia_rows": total_raw,
            },
            "limitations": [
                "ARPA Puglia aria: duplicati esatti divulgati e rimossi solo "
                "dalla serie mostrata; limiti, superamenti e classi di "
                "qualità della fonte non sono usati nel livello.",
            ],
        }


# ----------------------------------------------------------------------
# ISPRA MOSAICO 2024 procedure points
# ----------------------------------------------------------------------
def _mosaico_secondary_codes(properties: Mapping[str, Any]) -> str:
    codes: list[str] = []
    for key in (
        "Codice_primo_Comune_secondario",
        "Codice_secondo_Comune_secondario",
    ):
        value = properties.get(key)
        if value is not None and str(value).strip() != "":
            codes.append(str(value))
    return ",".join(codes)


def _mosaico_municipality_matches(
    municipalities_geojson: Mapping[str, Any] | None,
    points: Sequence[tuple[float, float]],
    codes: Sequence[str | None],
) -> list[str]:
    """Classify transformed MOSAICO points against primary municipality polygons.

    Only the primary ``municipality_code`` is checked; secondary municipality
    codes never make a point count as inside. Points and geometries are never
    modified. When no municipality geometry is supplied, every point is
    ``unknown``.
    """
    if municipalities_geojson is None:
        return ["unknown"] * len(points)
    if not isinstance(municipalities_geojson, Mapping):
        raise CitizenBuildError(
            "municipalities_geojson must be a GeoJSON FeatureCollection"
        )
    raw_features = municipalities_geojson.get("features")
    if not isinstance(raw_features, list):
        raise CitizenBuildError(
            "municipalities_geojson lacks a features list"
        )
    try:
        from shapely.geometry import Point, shape
        from shapely.strtree import STRtree
    except ImportError as error:
        raise CitizenBuildError(
            "shapely is required to verify MOSAICO points against "
            "municipality geometries; install the geo dependencies "
            "(for example: pip install -e '.[geo]')"
        ) from error
    polygon_codes: list[str] = []
    polygons: list[Any] = []
    for feature in raw_features:
        if not isinstance(feature, Mapping):
            continue
        properties = feature.get("properties")
        geometry = feature.get("geometry")
        if not isinstance(properties, Mapping) or not isinstance(
            geometry, Mapping
        ):
            continue
        raw_code = properties.get("code")
        if not isinstance(raw_code, str) or not raw_code.strip():
            continue
        if geometry.get("type") not in {"Polygon", "MultiPolygon"}:
            continue
        try:
            polygon = shape(geometry)
        except Exception:
            continue
        if polygon is None or polygon.is_empty:
            continue
        try:
            if not polygon.is_valid:
                continue
        except Exception:
            continue
        polygon_codes.append(raw_code.strip())
        polygons.append(polygon)
    if not polygons:
        return ["unknown"] * len(points)
    code_set = set(polygon_codes)
    tree = STRtree(polygons)
    matches: list[str] = []
    for index, (lon, lat) in enumerate(points):
        raw_code = codes[index]
        code = (
            raw_code.strip()
            if isinstance(raw_code, str) and raw_code.strip()
            else None
        )
        if code is None or code not in code_set:
            matches.append("unknown")
            continue
        point = Point(lon, lat)
        inside = False
        try:
            hits = tree.query(point)
        except Exception:
            hits = ()
        for hit in hits:
            try:
                polygon_index = int(hit)
            except (TypeError, ValueError) as error:
                raise CitizenBuildError(
                    "shapely >= 2.0 is required to verify MOSAICO points "
                    "against municipality geometries (STRtree.query must "
                    "return polygon indices)"
                ) from error
            if (
                polygon_codes[polygon_index] == code
                and polygons[polygon_index].covers(point)
            ):
                inside = True
                break
        matches.append("inside" if inside else "outside")
    return matches


def build_mosaico(
    snapshots: Mapping[str, Mapping[str, Any]],
    scratch_dir: Path,
    municipalities_geojson: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    source = snapshots["ispra-mosaico"]
    try:
        document = json.loads(source["path"].read_bytes().decode("utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise CitizenBuildError("MOSAICO GeoJSON cannot be read") from error
    if not isinstance(document, dict) or document.get("type") != (
        "FeatureCollection"
    ):
        raise CitizenBuildError("MOSAICO GeoJSON is not a FeatureCollection")
    crs = document.get("crs")
    if crs is not None:
        crs_name = ""
        if isinstance(crs, dict):
            properties = crs.get("properties")
            if isinstance(properties, dict):
                crs_name = str(properties.get("name", ""))
        if "32632" not in crs_name:
            raise CitizenBuildError(
                "MOSAICO GeoJSON CRS is not the expected EPSG:32632"
            )
    raw_features = document.get("features")
    if not isinstance(raw_features, list) or not raw_features:
        raise CitizenBuildError("MOSAICO GeoJSON has no features")

    raw_points: list[tuple[float, float]] = []
    records: list[tuple[dict[str, Any], tuple[float, float]]] = []
    for feature in raw_features:
        if not isinstance(feature, dict):
            raise CitizenBuildError("MOSAICO feature is not an object")
        properties = feature.get("properties")
        geometry = feature.get("geometry")
        if not isinstance(properties, dict) or not isinstance(geometry, dict):
            raise CitizenBuildError("MOSAICO feature lacks properties/geometry")
        if geometry.get("type") != "Point":
            raise CitizenBuildError("MOSAICO feature geometry is not a Point")
        coordinates = geometry.get("coordinates")
        if not isinstance(coordinates, list) or len(coordinates) < 2:
            raise CitizenBuildError("MOSAICO Point has invalid coordinates")
        x = coordinates[0]
        y = coordinates[1]
        if (
            isinstance(x, bool)
            or isinstance(y, bool)
            or not isinstance(x, (int, float))
            or not isinstance(y, (int, float))
            or not math.isfinite(float(x))
            or not math.isfinite(float(y))
        ):
            raise CitizenBuildError("MOSAICO Point has non-finite coordinates")
        raw_points.append((float(x), float(y)))
        activation_raw = properties.get("Data_di_attivazione")
        activation_iso = _parse_mosaico_date(activation_raw)
        activation_text = (
            activation_raw if isinstance(activation_raw, str) else None
        )
        epoch_1970 = bool(
            activation_text
            and activation_text.strip().split(" ", 1)[0] == "01/01/1970"
        )
        object_id = properties.get("OBJECTID")
        try:
            object_id_int = int(object_id)
        except (TypeError, ValueError) as error:
            raise CitizenBuildError(
                "MOSAICO feature lacks an integer OBJECTID"
            ) from error
        mapped = {
            "objectid": object_id_int,
            "procedure_id": properties.get(
                "Identificativo_Nazionale_del_procedimento"
            ),
            "procedure_unique_id": properties.get(
                "Identificativo_procedimento"
            ),
            "regional_code": properties.get("Codice_Regionale"),
            "region": properties.get("Regione_del_Comune_Principale"),
            "province": properties.get("Provincia_del_Comune_Principale"),
            "municipality": properties.get("Nome_comune"),
            "municipality_code": properties.get("Codice_Comune_Principale"),
            "secondary_municipality_codes": _mosaico_secondary_codes(
                properties
            ),
            "authority": properties.get("Autorità_competente"),
            "arpae": properties.get("ARPA_APPA_competente"),
            "activation_date_raw": activation_text,
            "activation_date": activation_iso,
            "activation_date_epoch_1970": epoch_1970,
            "procedure_status": properties.get(
                "Stato_corrente_procedimento"
            ),
            "procedure_type": properties.get(
                "Tipo_corrente_procedimento"
            ),
            "contamination_status": properties.get(
                "Stato_corrente_contaminazione"
            ),
            "orphan_site": properties.get("Sito_orfano"),
            "subject_type": properties.get("Tipo_soggetto_corrente"),
            "role": properties.get("Ruolo_soggetto_corrente"),
            "reason": properties.get("Motivo_inserimento"),
            "sin_code": properties.get("Codice_SIN_attuale"),
            "conventional_coordinates": (
                str(properties.get("Coordinate_convenzionali", "")).strip()
                == "SI"
            ),
        }
        records.append((mapped, (float(x), float(y))))

    transformed = transform_points(
        [point for _, point in records],
        "EPSG:32632",
        decimals=6,
    )
    matches = _mosaico_municipality_matches(
        municipalities_geojson,
        transformed,
        [
            mapped["municipality_code"]
            if isinstance(mapped["municipality_code"], str)
            else None
            for mapped, _ in records
        ],
    )
    match_counts: Counter[str] = Counter()
    uncertainty_counts: Counter[str] = Counter()
    for (mapped, _), match in zip(records, matches, strict=True):
        conventional = bool(mapped["conventional_coordinates"])
        if match == "unknown":
            uncertainty = (
                "conventional"
                if conventional
                else "unknown_municipality_geometry"
            )
        elif match == "outside":
            uncertainty = (
                "conventional_outside_municipality"
                if conventional
                else "outside_municipality"
            )
        else:
            uncertainty = "conventional" if conventional else "none"
        mapped["municipality_match"] = match
        mapped["outside_municipality"] = match == "outside"
        mapped["coordinate_uncertainty"] = uncertainty
        match_counts[match] += 1
        uncertainty_counts[uncertainty] += 1

    features: list[dict[str, Any]] = []
    ordered = sorted(
        zip(records, transformed, strict=True),
        key=lambda item: (
            item[0][0]["objectid"],
            str(item[0][0]["procedure_id"]),
            str(item[0][0]["procedure_unique_id"]),
        ),
    )
    for (mapped, _), (lon, lat) in ordered:
        features.append(_point_feature(
            str(mapped["objectid"]),
            mapped,
            lon,
            lat,
        ))

    contamination_counts = Counter(
        str(mapped["contamination_status"])
        for mapped, _ in records
        if mapped["contamination_status"] is not None
    )
    procedure_counts = Counter(
        str(mapped["procedure_status"])
        for mapped, _ in records
        if mapped["procedure_status"] is not None
    )
    region_counts = Counter(
        str(mapped["region"])
        for mapped, _ in records
        if mapped["region"] is not None
    )
    national_ids = Counter(
        str(mapped["procedure_id"])
        for mapped, _ in records
        if mapped["procedure_id"] is not None
    )
    duplicate_groups = {
        key: count for key, count in national_ids.items() if count > 1
    }
    duplicate_id_rows = sum(duplicate_groups.values())
    conventional_count = sum(
        1 for mapped, _ in records if mapped["conventional_coordinates"]
    )
    epoch_count = sum(
        1 for mapped, _ in records if mapped["activation_date_epoch_1970"]
    )
    municipality_match_counts = {
        "inside": int(match_counts["inside"]),
        "outside": int(match_counts["outside"]),
        "unknown": int(match_counts["unknown"]),
    }
    uncertainty_summary = {
        value: int(uncertainty_counts[value])
        for value in sorted(COORDINATE_UNCERTAINTY_VALUES)
    }
    outside_count = int(match_counts["outside"])
    unknown_count = int(match_counts["unknown"])
    counts = {
        "features": len(features),
        "distinct_national_ids": len(national_ids),
        "by_contamination_status": {
            key: int(contamination_counts[key])
            for key in sorted(contamination_counts)
        },
        "by_procedure_status": {
            key: int(procedure_counts[key])
            for key in sorted(procedure_counts)
        },
        "by_region": {
            key: int(region_counts[key]) for key in sorted(region_counts)
        },
        "conventional_coordinates": conventional_count,
        "epoch_1970_dates": epoch_count,
        "municipality_match": municipality_match_counts,
        "outside_municipality": outside_count,
        "municipality_geometry_unavailable": unknown_count,
        "coordinate_uncertainty": uncertainty_summary,
    }
    quality = {
        "features": len(features),
        "distinct_national_ids": len(national_ids),
        "duplicate_id_rows": duplicate_id_rows,
        "duplicate_id_groups": len(duplicate_groups),
        "conventional_coordinates": conventional_count,
        "epoch_1970_dates": epoch_count,
        "municipality_match": dict(municipality_match_counts),
        "outside_municipality": outside_count,
        "municipality_geometry_unavailable": unknown_count,
        "coordinate_uncertainty": dict(uncertainty_summary),
        "source_crs": "EPSG:32632",
    }
    data_document = {
        "schema_version": 1,
        "source_id": "ispra-mosaico",
        "source_crs": "EPSG:32632",
        "counts": counts,
        "quality": quality,
    }
    layer = {
        "id": "siti-mosaico",
        "category": "siti",
        "kind": "mosaico_points",
        "available": True,
        "label": "Siti contaminati — MOSAICO 2024 (procedimenti)",
        "short_label": "Siti contaminati",
        "description": (
            "Punti dei procedimenti amministrativi MOSAICO 2024 (17.545 "
            "record, 17.514 identificativi nazionali distinti) con stato del "
            "procedimento, stato della contaminazione e data di attivazione "
            "come riportati dalla fonte. La geometria nativa EPSG:32632 è "
            "trasformata in WGS84 per la visualizzazione. 1.262 record fuori "
            "dal comune indicato (verifica point-in-polygon sui confini "
            "comunali ISTAT 2026-01-01, nessuna correzione delle coordinate; "
            "5 record con comune non presente nel set geometrie); le "
            "posizioni sono in parte incerte."
        ),
        "caveat": (
            "I punti rappresentano procedimenti amministrativi, non siti "
            "unici, prevalenza o gravità; più procedimenti possono riferirsi "
            "allo stesso identificativo nazionale. Le date 01/01/1970 sono "
            "un valore epoca della fonte, segnalato ma non corretto. Il campo "
            "Coordinate_convenzionali indica coordinate convenzionali "
            "dichiarate dalla fonte. 1.262 record fuori dal comune indicato "
            "(verifica point-in-polygon sui confini comunali ISTAT "
            "2026-01-01, nessuna correzione delle coordinate; 5 record con "
            "comune non presente nel set geometrie); le posizioni sono in "
            "parte incerte. Lo stato della contaminazione è una "
            "classificazione amministrativa della fonte, non una misura o "
            "una soglia. Le classi cromatiche sono categoriche; nessuna "
            "inferenza di rischio o esposizione."
        ),
        "caveat_short": (
            "Procedimenti amministrativi MOSAICO, non siti unici; 1.262 "
            "record fuori dal comune indicato, posizioni in parte incerte; "
            "stato della contaminazione come dichiarato dalla fonte."
        ),
        "period": "2024",
        "period_label": "2024 (rilascio)",
        "unit": "procedimenti amministrativi (conteggi)",
        "source": "ISPRA — MOSAICO Procedimenti 2024",
        "source_short": "ISPRA MOSAICO · 2024",
        "license": "CC-BY-4.0",
        "limitations": [
            "I record sono procedimenti, non siti unici né prevalenza: "
            f"{len(duplicate_groups)} gruppi di identificativi nazionali "
            f"ripetuti ({duplicate_id_rows} righe).",
            "Nessuna affermazione su numero di siti contaminati, prevalenza, "
            "rischio sanitario o ambientale.",
            "Date di attivazione 01/01/1970 (valore epoca) segnalate ma "
            "preservate come riportate.",
            f"{conventional_count} record dichiarano coordinate convenzionali "
            "(Coordinate_convenzionali=SI), preservati come flag della fonte.",
            "1.262 record fuori dal comune indicato (verifica point-in-polygon "
            "sui confini comunali ISTAT 2026-01-01, nessuna correzione delle "
            "coordinate; 5 record con comune non presente nel set geometrie); "
            "le posizioni sono in parte incerte.",
            "Geometria trasformata da EPSG:32632 a EPSG:4326, arrotondata a "
            "6 decimali; precisione non verificata sul campo.",
            "Licenza di dettaglio del livello non chiarita: anteprima "
            "interna, pubblicazione ritenuta (withheld).",
        ],
        "provenance": [
            "ISPRA — MOSAICO_Procedimenti_anno_2024.geojson, 17.545 "
            "features: proiezione esplicita dei campi amministrativi verso "
            "chiavi inglesi, valori sorgente invariati.",
            "Geometria: Point EPSG:32632 trasformato in EPSG:4326 (WGS84) "
            "con pyproj always_xy, coordinate arrotondate a 6 decimali.",
            "Verifica point-in-polygon dei punti trasformati rispetto ai "
            "confini comunali ISTAT 2026-01-01 (solo comune principale, "
            "geometrie semplificate del build); coordinate non modificate.",
            "Data_di_attivazione DD/MM/YYYY HH:MM:SS (UTC) convertita in data "
            "ISO; flag separato per il valore epoca 01/01/1970.",
        ],
        "missing_requirements": [
            "Revisione umana del significato degli stati e della copertura "
            "territoriale prima di qualsiasi lettura pubblica.",
            "Chiarimento della licenza specifica del livello MOSAICO.",
        ],
        "geometry_file": "mosaico.geojson",
        "data_file": "mosaico.json",
        "classes": [dict(item) for item in MOSAICO_CLASSES],
        "selectors": [
            {
                "id": "status",
                "type": "chips",
                "options": [
                    {"value": "all", "label": "Tutti"},
                    *[
                        {"value": item["value"], "label": item["label"]}
                        for item in MOSAICO_CLASSES
                    ],
                ],
                "default": "all",
            }
        ],
        "quality": quality,
    }
    return {
        "files": {
            "mosaico.geojson": _feature_collection(features),
            "mosaico.json": data_document,
        },
        "layer": layer,
        "sources": [{
            "id": "siti-mosaico",
            "label": "ISPRA — MOSAICO Procedimenti 2024",
            "publisher": "ISPRA",
            "period": "2024",
            "dataset_id": "ispra-mosaico",
            "role": "contaminated_sites",
            "license": "CC-BY-4.0",
        }],
        "counts": {"mosaico_features": len(features)},
        "limitations": [
            "MOSAICO: i punti sono procedimenti amministrativi, non siti "
            "unici né prevalenza; 1.262 record fuori dal comune indicato "
            "(verifica point-in-polygon sui confini comunali ISTAT "
            "2026-01-01, coordinate non corrette; 5 record con comune non "
            "presente nel set geometrie) e posizioni in parte incerte; date "
            "epoca 1970 e coordinate convenzionali sono flag della fonte; "
            "nessuna inferenza di rischio.",
        ],
    }


# ----------------------------------------------------------------------
# ARPA Veneto PFAS (ODS, 12 curated parameters)
# ----------------------------------------------------------------------
_PFAS_MATRICES = (
    {"value": "SUPERFICIALI", "label": "Acque superficiali"},
    {"value": "SOTTERRANEE", "label": "Acque sotterranee"},
    {"value": "SORGENTI O RISORGIVE", "label": "Sorgenti o risorgive"},
)


def build_veneto_pfas(
    snapshots: Mapping[str, Mapping[str, Any]],
    scratch_dir: Path,
) -> dict[str, Any]:
    source = snapshots["arpa-veneto-pfas-acque-prelevate"]
    rows = parse_ods_rows(source["path"])
    header = [str(value).strip() for value in rows[0]]
    data_rows = rows[1:]
    if header[:6] != [
        "Provincia",
        "Comune",
        "DATA_DEL_PRELIEVO",
        "TIPOLOGIA_DI_ACQUA_CAMPIONATA",
        "Latitudine",
        "Longitudine",
    ]:
        raise CitizenBuildError("ARPA Veneto PFAS ODS header changed")
    if "num_punto" not in header or "num_campio" not in header:
        raise CitizenBuildError("ARPA Veneto PFAS ODS lacks point/sample ids")
    for parameter in PFAS_PARAMETERS:
        if parameter["source_label"] not in header:
            raise CitizenBuildError(
                "ARPA Veneto PFAS ODS lacks column "
                f"{parameter['source_label']!r}"
            )

    with tempfile.TemporaryDirectory(
        prefix="pfas-", dir=str(scratch_dir)
    ) as temp_name:
        temp_dir = Path(temp_name)
        materialized = materialize_ods_csv(rows, temp_dir / "pfas.csv")
        selected_columns = (
            "Provincia",
            "Comune",
            "DATA_DEL_PRELIEVO",
            "TIPOLOGIA_DI_ACQUA_CAMPIONATA",
            "Latitudine",
            "Longitudine",
            "num_punto",
            "num_campio",
            *[item["source_label"] for item in PFAS_PARAMETERS],
        )
        with _connect(scratch_dir) as database:
            raw_rows = int(_fetch_all(
                database,
                f"SELECT COUNT(*) FROM {_csv_sql(materialized)}",
            )[0][0])
            distinct_full = int(_fetch_all(
                database,
                "SELECT COUNT(*) FROM (SELECT DISTINCT "
                f"{_columns_sql(header)} FROM {_csv_sql(materialized)})",
            )[0][0])
            if raw_rows != len(data_rows):
                raise CitizenBuildError(
                    "ARPA Veneto PFAS ODS materialization row count mismatch"
                )
            cursor_sql = (
                f"SELECT {_columns_sql(selected_columns)} "
                f"FROM {_csv_sql(materialized)}"
            )
            point_meta: dict[str, dict[str, Any]] = {}
            point_latest_date: dict[str, str] = {}
            parameter_points: dict[str, dict[str, list[list[Any]]]] = {
                item["id"]: {} for item in PFAS_PARAMETERS
            }
            numeric_values: dict[str, list[float]] = {
                item["id"]: [] for item in PFAS_PARAMETERS
            }
            matrix_counts: Counter[str] = Counter()
            dates_seen: list[str] = []
            cursor = database.execute(cursor_sql)
            columns = [entry[0] for entry in cursor.description]
            for raw_row in cursor.fetchall():
                row = dict(zip(columns, raw_row, strict=True))
                point_id = str(row["num_punto"])
                date_iso = _parse_ddmmyyyy(
                    row["DATA_DEL_PRELIEVO"], label="PFAS date"
                )
                dates_seen.append(date_iso)
                matrix = str(row["TIPOLOGIA_DI_ACQUA_CAMPIONATA"])
                matrix_counts[matrix] += 1
                lat = parse_decimal_dot(row["Latitudine"])
                lon = parse_decimal_dot(row["Longitudine"])
                if lat is None or lon is None:
                    raise CitizenBuildError(
                        f"PFAS point {point_id!r} lacks coordinates"
                    )
                if (
                    point_id not in point_meta
                    or date_iso >= point_latest_date[point_id]
                ):
                    point_meta[point_id] = {
                        "comune": row["Comune"],
                        "provincia": row["Provincia"],
                        "lon": _round_number(lon, 6),
                        "lat": _round_number(lat, 6),
                    }
                    point_latest_date[point_id] = date_iso
                for parameter in PFAS_PARAMETERS:
                    raw_value = row[parameter["source_label"]]
                    raw_text = "" if raw_value is None else str(raw_value)
                    status, numeric_value, limit_value = classify_pfas_result(
                        raw_text
                    )
                    if status == "numeric":
                        if numeric_value is None:
                            raise CitizenBuildError(
                                "PFAS numeric value could not be parsed"
                            )
                        numeric_values[parameter["id"]].append(numeric_value)
                    parameter_points[parameter["id"]].setdefault(
                        point_id, []
                    ).append([
                        date_iso,
                        raw_text,
                        status,
                        _normalize_number(numeric_value),
                        _normalize_number(limit_value),
                        matrix,
                    ])

    point_ids = sorted(point_meta)
    features = [
        _point_feature(
            point_id,
            {
                "id": point_id,
                "name": point_id,
                "code": point_id,
                "comune": point_meta[point_id]["comune"],
                "provincia": point_meta[point_id]["provincia"],
                "water_body": "",
                "basin": "",
            },
            point_meta[point_id]["lon"],
            point_meta[point_id]["lat"],
        )
        for point_id in point_ids
    ]
    parameters_out: list[dict[str, Any]] = []
    for parameter in PFAS_PARAMETERS:
        pid = parameter["id"]
        points = parameter_points[pid]
        for entries in points.values():
            entries.sort(key=lambda item: item[0])
        classes = visualization_classes(
            numeric_values[pid], decimals=6
        )
        parameters_out.append({
            "id": pid,
            "label": parameter["label"],
            "source_label": parameter["source_label"],
            "unit": parameter["unit"],
            "note": parameter["note"],
            "classes": classes,
            "points": {key: points[key] for key in sorted(points)},
        })

    period = f"{min(dates_seen)}..{max(dates_seen)}"
    quality = {
        "raw_rows": raw_rows,
        "duplicate_rows": raw_rows - distinct_full,
        "points": len(features),
        "period": period,
    }
    data_document = {
        "schema_version": 1,
        "source_id": "arpa-veneto-pfas-acque-prelevate",
        "unit_note": (
            "Unità ng/L come riportate dalla fonte; le somme somma4 e somma30 "
            "sono somme dichiarate dalla fonte, non calcolate. Valori < LOQ e "
            "(-) distinti e mai trattati come zero."
        ),
        "matrices": [dict(item) for item in _PFAS_MATRICES],
        "parameters": parameters_out,
        "quality": quality,
    }
    years = sorted({date[:4] for date in dates_seen})
    layer = {
        "id": "acqua-pfas-veneto",
        "category": "acqua",
        "kind": "water_sampling_points",
        "available": True,
        "label": "PFAS nelle acque Veneto — campioni",
        "short_label": "PFAS Veneto",
        "description": (
            "Campioni di PFAS in acque superficiali, sotterranee e sorgenti "
            "in Veneto (1.373 punti, 12 parametri selezionati tra somme "
            "dichiarate dalla fonte e singoli isomeri). Ogni punto mostra il "
            "risultato più recente per parametro, anno e matrice selezionati."
        ),
        "caveat": (
            "somma4 e somma30 sono somme riportate dalla fonte, non ricalcolate; "
            "isomeri lineari e somme sono distinti. I valori sotto il limite "
            "(< LOQ, <10, ...) e i non determinati (-) sono categorie distinte "
            "e non vengono mai trattati come zero. Le matrici sono quelle "
            "dichiarate dalla fonte; nessuna aggregazione tra matrici, anni o "
            "parametri. Le classi cromatiche sono quantili di visualizzazione, "
            "non soglie."
        ),
        "caveat_short": (
            "Campioni PFAS Veneto come riportati dalla fonte; < LOQ e (-) "
            "distinti, mai zero; somme fonte non ricalcolate."
        ),
        "period": "2013-2026",
        "period_label": "2013–2026",
        "unit": "ng/L — valori come riportati dalla fonte",
        "source": "ARPA Veneto — PFAS in acque prelevate (2026-10-31)",
        "source_short": "ARPA Veneto · 2013–2026",
        "license": "CC-BY-4.0",
        "limitations": [
            "12 parametri selezionati su 47 composti e 2 somme: selezione "
            "curata, non esaustiva.",
            "somma4 e somma30 sono somme della fonte; nessuna somma o "
            "equivalenza è calcolata dal sistema.",
            "I valori < LOQ e (-) restano categorie distinte; nessuna "
            "sostituzione con zero.",
            "Matrici e date come dichiarate dalla fonte; nessuna aggregazione "
            "tra matrici o anni.",
            "Le classi cromatiche sono classi di visualizzazione (quantili), "
            "non soglie.",
            "Anteprima interna: pubblicazione ritenuta (withheld).",
        ],
        "provenance": [
            "ARPA Veneto — ARPAV_pfas_in_acque_2026_10_31.ods, primo foglio "
            "Sheet1: contenuto XML letto e materializzato in CSV temporaneo, "
            "poi proiettato con DuckDB su colonne esplicite.",
            "Date DD/MM/YYYY convertite in ISO; coordinate WGS84 dichiarate "
            "dalla fonte, arrotondate a 6 decimali.",
            "Un punto per num_punto (1.373), metadati comune/provincia dal "
            "record più recente; nessuna geometria inventata.",
        ],
        "missing_requirements": [
            "Revisione umana del trattamento dei valori < LOQ e delle somme "
            "dichiarate dalla fonte.",
        ],
        "geometry_file": "acqua_veneto_pfas.geojson",
        "data_file": "acqua_veneto_pfas.json",
        "default_parameter": "somma4",
        "default_year": "2025",
        "selectors": [
            {
                "id": "parameter",
                "type": "select",
                "options": [
                    {"value": item["id"], "label": item["label"]}
                    for item in PFAS_PARAMETERS
                ],
                "default": "somma4",
            },
            {
                "id": "year",
                "type": "select",
                "options": years,
                "default": "2026",
            },
            {
                "id": "matrix",
                "type": "select",
                "options": [dict(item) for item in _PFAS_MATRICES],
                "default": "SOTTERRANEE",
            },
        ],
        "status_legend": [dict(item) for item in WATER_STATUS_LEGEND],
        "quality": dict(quality, by_matrix={
            key: int(matrix_counts[key]) for key in sorted(matrix_counts)
        }),
    }
    return {
        "files": {
            "acqua_veneto_pfas.geojson": _feature_collection(features),
            "acqua_veneto_pfas.json": data_document,
        },
        "layer": layer,
        "sources": [{
            "id": "acqua-veneto-pfas",
            "label": "ARPA Veneto — PFAS in acque prelevate",
            "publisher": "ARPA Veneto",
            "period": "2013-2026",
            "dataset_id": "arpa-veneto-pfas-acque-prelevate",
            "role": "water_observations",
            "license": "CC-BY-4.0",
        }],
        "counts": {
            "acqua_veneto_pfas_points": len(features),
            "acqua_veneto_pfas_rows": raw_rows,
        },
        "limitations": [
            "PFAS Veneto: i valori < LOQ e (-) restano distinti e mai zero; "
            "somma4/somma30 sono somme dichiarate dalla fonte.",
        ],
    }


# ----------------------------------------------------------------------
# ARPA Veneto river and lake pesticides (wide CSV, EPSG:3003)
# ----------------------------------------------------------------------
def _veneto_wide_parameters(
    kind: str,
) -> tuple[tuple[str, str, str, str], ...]:
    if kind == "fiumi":
        return RIVERS_PARAMETERS
    if kind == "laghi":
        extra = [
            item for item in LAKES_PARAMETERS_BASE
            if item[2] != "Glifosato µg/l"
        ]
        # Resolve Glifosato/Glifosate from the actual source header later;
        # this placeholder is replaced by build_veneto_pesticides.
        return tuple(extra) + (
            ("glifosate", "Glifosate", "Glifosate µg/l", "µg/l"),
        )
    raise CitizenBuildError(f"unknown Veneto wide kind {kind!r}")


def build_veneto_pesticides(
    snapshots: Mapping[str, Mapping[str, Any]],
    scratch_dir: Path,
    *,
    kind: str,
) -> dict[str, Any]:
    is_rivers = kind == "fiumi"
    if is_rivers:
        dataset_id = "arpa-veneto-fiumi-pesticidi"
        matrix_code = "fiumi"
        matrix_label = "Corsi d'acqua (fiumi)"
        layer_id = "acqua-veneto-fiumi"
        file_stem = "acqua_veneto_fiumi"
    elif kind == "laghi":
        dataset_id = "arpa-veneto-laghi-pesticidi"
        matrix_code = "laghi"
        matrix_label = "Laghi e invasi"
        layer_id = "acqua-veneto-laghi"
        file_stem = "acqua_veneto_laghi"
    else:
        raise CitizenBuildError(f"unknown Veneto wide kind {kind!r}")
    source = snapshots[dataset_id]
    source_path = source["path"]

    with _connect(scratch_dir) as database:
        header = [
            str(row[0])
            for row in _fetch_all(
                database,
                f"DESCRIBE SELECT * FROM {_csv_sql(source_path)}",
            )
        ]
        parameter_defs = list(_veneto_wide_parameters(kind))
        if not is_rivers:
            # Resolve the glyphosate header variant actually present.
            for candidate in ("Glifosato µg/l", "Glifosate µg/l"):
                if candidate in header:
                    parameter_defs[-1] = (
                        "glifosate",
                        candidate.split(" ", 1)[0],
                        candidate,
                        "µg/l",
                    )
                    break
        for item in parameter_defs:
            if item[2] not in header:
                raise CitizenBuildError(
                    f"ARPA Veneto {kind} CSV lacks column {item[2]!r}"
                )

        anno_col = "Anno" if is_rivers else "ANNO"
        station_col = (
            "CODICE DELLA STAZIONE" if is_rivers else "Codice Staz"
        )
        x_col = "X GAUSS BOAGA FUSO OVEST"
        y_col = "Y GAUSS BOAGA FUSO OVEST"
        metadata_columns = [
            anno_col,
            "Bacino idrografico",
            "Corpo idrico",
            "Comune",
            "Prov",
            station_col,
            x_col,
            y_col,
            "DATA",
        ]
        needed_columns = metadata_columns + [
            item[2] for item in parameter_defs
        ]
        total_rows = int(_fetch_all(
            database,
            f"SELECT COUNT(*) FROM {_csv_sql(source_path)}",
        )[0][0])
        populated_rows = int(_fetch_all(
            database,
            f"SELECT COUNT(*) FROM {_csv_sql(source_path)} "
            f"WHERE {_quote_ident(anno_col)} IS NOT NULL "
            f"AND trim({_quote_ident(anno_col)}) <> ''",
        )[0][0])
        empty_rows = total_rows - populated_rows
        coordinate_variants = int(_fetch_all(
            database,
            "SELECT COUNT(*) FROM (SELECT DISTINCT "
            f"{_quote_ident(station_col)}, {_quote_ident(x_col)}, "
            f"{_quote_ident(y_col)} FROM {_csv_sql(source_path)} "
            f"WHERE {_quote_ident(anno_col)} IS NOT NULL "
            f"AND trim({_quote_ident(anno_col)}) <> '')",
        )[0][0])
        station_meta: dict[str, dict[str, Any]] = {}
        station_latest: dict[str, str] = {}
        parameter_points: dict[str, dict[str, list[list[Any]]]] = {
            item[0]: {} for item in parameter_defs
        }
        numeric_values: dict[str, list[float]] = {
            item[0]: [] for item in parameter_defs
        }
        dates_seen: list[str] = []
        years_seen: set[str] = set()
        sql = (
            f"SELECT {_columns_sql(needed_columns)} "
            f"FROM {_csv_sql(source_path)} "
            f"WHERE {_quote_ident(anno_col)} IS NOT NULL "
            f"AND trim({_quote_ident(anno_col)}) <> ''"
        )
        cursor = database.execute(sql)
        columns = [entry[0] for entry in cursor.description]
        for raw_row in cursor.fetchall():
            row = dict(zip(columns, raw_row, strict=True))
            station_code = str(row[station_col])
            date_iso = _parse_ddmmyyyy(
                row["DATA"],
                allow_two_digit_year=not is_rivers,
                label=f"ARPA Veneto {kind} date",
            )
            dates_seen.append(date_iso)
            years_seen.add(date_iso[:4])
            if (
                station_code not in station_latest
                or date_iso >= station_latest[station_code]
            ):
                station_latest[station_code] = date_iso
                station_meta[station_code] = {
                    "name": row["Corpo idrico"],
                    "comune": row["Comune"],
                    "provincia": row["Prov"],
                    "water_body": row["Corpo idrico"],
                    "basin": row["Bacino idrografico"],
                    "x": row[x_col],
                    "y": row[y_col],
                }
            for pid, _label, source_column, _unit in parameter_defs:
                raw_value = row[source_column]
                if raw_value is None:
                    continue
                raw_text = str(raw_value)
                if not raw_text.strip():
                    continue
                status, numeric_value, limit_value = classify_water_result(
                    raw_text
                )
                if status == "numeric":
                    if numeric_value is None:
                        raise CitizenBuildError(
                            "Veneto pesticide numeric value parse failure"
                        )
                    numeric_values[pid].append(numeric_value)
                parameter_points[pid].setdefault(station_code, []).append([
                    date_iso,
                    raw_text,
                    status,
                    _normalize_number(numeric_value),
                    _normalize_number(limit_value),
                    matrix_code,
                ])

    station_codes = sorted(station_meta)
    if not station_codes:
        raise CitizenBuildError(f"ARPA Veneto {kind} has no stations")
    raw_points: list[tuple[float, float]] = []
    for code in station_codes:
        meta = station_meta[code]
        x_value = parse_decimal_dot(meta["x"])
        y_value = parse_decimal_dot(meta["y"])
        if x_value is None or y_value is None:
            raise CitizenBuildError(
                f"ARPA Veneto {kind} station {code!r} lacks coordinates"
            )
        raw_points.append((x_value, y_value))
    transformed = transform_points(
        raw_points, "EPSG:3003", decimals=6
    )
    features: list[dict[str, Any]] = []
    for (code, meta), (lon, lat) in zip(
        [(code, station_meta[code]) for code in station_codes],
        transformed,
        strict=True,
    ):
        features.append(_point_feature(
            code,
            {
                "id": code,
                "code": code,
                "name": meta["name"],
                "comune": meta["comune"],
                "provincia": meta["provincia"],
                "water_body": meta["water_body"],
                "basin": meta["basin"],
            },
            lon,
            lat,
        ))

    parameters_out: list[dict[str, Any]] = []
    for pid, label, source_column, unit in parameter_defs:
        points = parameter_points[pid]
        for entries in points.values():
            entries.sort(key=lambda item: item[0])
        parameters_out.append({
            "id": pid,
            "label": label,
            "source_label": source_column,
            "unit": unit,
            "note": (
                "valore riportato dalla fonte; le celle vuote non sono "
                "campioni"
            ),
            "classes": visualization_classes(
                numeric_values[pid], decimals=6
            ),
            "points": {key: points[key] for key in sorted(points)},
        })

    min_date = min(dates_seen)
    max_date = max(dates_seen)
    period = f"{min(years_seen)}-{max(years_seen)}"
    quality = {
        "raw_rows": total_rows,
        "populated_rows": populated_rows,
        "empty_rows": empty_rows,
        "points": len(features),
        "stations": len(features),
        "period": f"{min_date}..{max_date}",
        "years": period,
        "coordinate_variants": coordinate_variants,
    }
    data_document = {
        "schema_version": 1,
        "source_id": dataset_id,
        "unit_note": (
            "Concentrazioni in µg/l come riportate dalla fonte; i valori "
            "sotto il limite (< ...) sono distinti e non zero. Le celle "
            "vuote non sono archiviate come campioni."
        ),
        "matrices": [{"value": matrix_code, "label": matrix_label}],
        "parameters": parameters_out,
        "quality": quality,
    }
    if is_rivers:
        label = "Pesticidi nei fiumi Veneto — campioni"
        short_label = "Fiumi Veneto"
        description = (
            "Campioni di pesticidi nei corsi d'acqua del Veneto (378 stazioni, "
            "14 sostanze selezionate, 2010–2025). Le coordinate EPSG:3003 sono "
            "trasformate in WGS84 usando l'ultimo campionamento per stazione. "
            f"Le {empty_rows} righe vuote del file sono escluse dalla serie e "
            "divulgate nei conteggi."
        )
        caveat = (
            "Il file sorgente contiene righe interamente vuote, escluse dalle "
            "serie e conteggiate. Le coordinate variano nel tempo nella "
            "fonte: viene usato l'ultimo campionamento per codice stazione. "
            "Le celle vuote non sono campioni; i valori < ... sono sotto il "
            "limite di quantificazione e non vengono mai trattati come zero. "
            "Le classi cromatiche sono quantili di visualizzazione, non soglie."
        )
        caveat_short = (
            "Pesticidi nei fiumi Veneto come riportati; righe vuote escluse e "
            "conteggiate; < ... non zero."
        )
        source_label = "ARPA Veneto — Pesticidi nei fiumi 2010–2025"
        source_short = "ARPA Veneto · fiumi 2010–2025"
        extra_limitations = [
            f"{populated_rows} righe popolate e {empty_rows} righe "
            "interamente vuote nel file (64.053 righe dati); le righe vuote "
            "sono escluse dalle serie.",
            f"Coordinate: {coordinate_variants} combinazioni "
            "stazione/coordinata nel tempo; usato l'ultimo campionamento per "
            "stazione (EPSG:3003 → EPSG:4326).",
        ]
        provenance_note = (
            "ARPA Veneto — FIUMI_EQ_Pesticidi_2010_2025_OPEN_DATA.csv: lettura "
            "per colonne esplicite; righe con Anno non nullo usate per le "
            "serie; coordinate Gauss-Boaga fuso ovest EPSG:3003 trasformate "
            "in WGS84 (6 decimali)."
        )
        default_param = "metolachlor"
        counts_meta = {
            "acqua_veneto_fiumi_stations": len(features),
            "acqua_veneto_fiumi_rows": total_rows,
        }
        source_id = "acqua-veneto-fiumi"
        data_file = "acqua_veneto_fiumi.json"
        geometry_file = "acqua_veneto_fiumi.geojson"
    else:
        label = "Pesticidi nei laghi Veneto — campioni"
        short_label = "Laghi Veneto"
        description = (
            "Campioni di pesticidi nei laghi del Veneto (13 stazioni, 12 "
            "sostanze selezionate con dati, 2010–2025). Le coordinate "
            "EPSG:3003 sono trasformate in WGS84 usando l'ultimo campionamento "
            "per stazione."
        )
        caveat = (
            "Le coordinate variano nel tempo nella fonte: viene usato l'ultimo "
            "campionamento per codice stazione. Le celle vuote non sono "
            "campioni; i valori < ... sono sotto il limite di quantificazione "
            "e non vengono mai trattati come zero. Nessun accorpamento con i "
            "fiumi. Le classi cromatiche sono quantili di visualizzazione, "
            "non soglie."
        )
        caveat_short = (
            "Pesticidi nei laghi Veneto come riportati; < ... non zero; "
            "nessun accorpamento con i fiumi."
        )
        source_label = "ARPA Veneto — Pesticidi nei laghi 2010–2025"
        source_short = "ARPA Veneto · laghi 2010–2025"
        extra_limitations = [
            "13 stazioni e 12 sostanze selezionate con dati; nessun "
            "accorpamento con i fiumi.",
            f"Coordinate: {coordinate_variants} combinazioni "
            "stazione/coordinata nel tempo; usato l'ultimo campionamento per "
            "stazione (EPSG:3003 → EPSG:4326).",
        ]
        provenance_note = (
            "ARPA Veneto — LAGHI_Pesticidi_2010_2025_OPEN_DATA.csv: lettura "
            "per colonne esplicite, date DD/MM/YYYY e DD/MM/YY; coordinate "
            "Gauss-Boaga fuso ovest EPSG:3003 trasformate in WGS84."
        )
        default_param = "desetilterbutilazina"
        counts_meta = {
            "acqua_veneto_laghi_stations": len(features),
            "acqua_veneto_laghi_rows": total_rows,
        }
        source_id = "acqua-veneto-laghi"
        data_file = "acqua_veneto_laghi.json"
        geometry_file = "acqua_veneto_laghi.geojson"

    year_options = sorted(years_seen)
    layer = {
        "id": layer_id,
        "category": "acqua",
        "kind": "water_sampling_points",
        "available": True,
        "label": label,
        "short_label": short_label,
        "description": description,
        "caveat": caveat,
        "caveat_short": caveat_short,
        "period": period,
        "period_label": period.replace("-", "–"),
        "unit": "µg/l — valori come riportati dalla fonte",
        "source": source_label,
        "source_short": source_short,
        "license": "CC-BY-4.0",
        "limitations": [
            "Selezione curata di sostanze; nessuna aggregazione tra anni, "
            "stazioni o sostanze.",
            *extra_limitations,
            "I valori < ... restano categorie distinte e mai zero.",
            "Le classi cromatiche sono classi di visualizzazione (quantili), "
            "non soglie.",
            "Anteprima interna: pubblicazione ritenuta (withheld).",
        ],
        "provenance": [
            provenance_note,
            "Nessun valore aggregato o interpolato; celle vuote assenti dalle "
            "serie.",
        ],
        "missing_requirements": [
            "Revisione umana del trattamento dei valori < limite di "
            "quantificazione e delle coordinate storiche.",
        ],
        "geometry_file": geometry_file,
        "data_file": data_file,
        "default_parameter": default_param,
        "default_year": str(max(int(value) for value in years_seen)),
        "selectors": [
            {
                "id": "parameter",
                "type": "select",
                "options": [
                    {"value": pid, "label": param_label}
                    for pid, param_label, _column, _unit in parameter_defs
                ],
                "default": default_param,
            },
            {
                "id": "year",
                "type": "select",
                "options": year_options,
                "default": str(max(int(value) for value in years_seen)),
            },
        ],
        "status_legend": [dict(item) for item in WATER_STATUS_LEGEND],
        "quality": quality,
    }
    return {
        "files": {
            geometry_file: _feature_collection(features),
            data_file: data_document,
        },
        "layer": layer,
        "sources": [{
            "id": source_id,
            "label": source_label,
            "publisher": "ARPA Veneto",
            "period": period,
            "dataset_id": dataset_id,
            "role": "water_observations",
            "license": "CC-BY-4.0",
        }],
        "counts": counts_meta,
        "limitations": [
            f"ARPA Veneto {kind}: celle vuote non archiviate come campioni, "
            "valori < ... distinti e mai zero, coordinate ultime per "
            "stazione (EPSG:3003 → EPSG:4326).",
        ],
    }


# ----------------------------------------------------------------------
# ARPA FVG groundwater and inland surface water (long CSV)
# ----------------------------------------------------------------------
_FVG_WATER_COLUMNS = (
    "provincia",
    "comune",
    "nomecorpoidrico",
    "codicecorpoidrico",
    "codicepunto",
    "profondita",
    "anno",
    "data",
    "cas",
    "parametro",
    "um",
    "risultato",
    "lat_wgs84",
    "lon_wgs84",
    "matrice",
    "numerocampione",
    "chiave",
)


def _fvg_water_resolve_options(
    counts: Mapping[tuple[str, str], int], kind: str
) -> list[dict[str, Any]]:
    variants = FVG_GW_VARIANTS if kind == "sotterranee" else FVG_SW_VARIANTS
    resolved: list[dict[str, Any]] = []
    for option_id, label, parametro, unit, unit_label in FVG_WATER_BASE_OPTIONS:
        candidate = variants.get(option_id, parametro)
        if option_id == "glifosato_ug_l":
            if counts.get(("Glifosato", "µg/l"), 0) >= 200:
                candidate = "Glifosato"
            elif counts.get(("Glifosate", "µg/l"), 0) >= 200:
                candidate = "Glifosate"
            else:
                candidate = "Glifosato"
        count = counts.get((candidate, unit), 0)
        if count < 200:
            continue
        resolved.append({
            "id": option_id,
            "label": label,
            "parametro": candidate,
            "um": unit,
            "unit": unit_label,
            "source_label": f"{candidate} ({unit})",
        })
    return resolved


def _fvg_normalize_matrix(raw_matrix: object, kind: str) -> str:
    text = "" if raw_matrix is None else str(raw_matrix)
    if kind == "sotterranee":
        if text.startswith("GW"):
            return "sotterranee"
        raise CitizenBuildError(
            f"unexpected FVG groundwater matrix {raw_matrix!r}"
        )
    if text.startswith("RW"):
        return "fiumi"
    if text.startswith("LW"):
        return "laghi"
    raise CitizenBuildError(
        f"unexpected FVG surface-water matrix {raw_matrix!r}"
    )


def build_fvg_water(
    snapshots: Mapping[str, Mapping[str, Any]],
    scratch_dir: Path,
    *,
    kind: str,
) -> dict[str, Any]:
    if kind == "sotterranee":
        dataset_id = "arpa-fvg-acque-sotterranee"
        layer_id = "acqua-fvg-sotterranee"
        file_stem = "acqua_fvg_sotterranee"
        default_parameter = "nitrati_mg_l_no3"
    elif kind == "superficiali":
        dataset_id = "arpa-fvg-acque-superficiali-interne"
        layer_id = "acqua-fvg-superficiali"
        file_stem = "acqua_fvg_superficiali"
        default_parameter = "nitrati_mg_l_no3"
    else:
        raise CitizenBuildError(f"unknown FVG water kind {kind!r}")
    source = snapshots[dataset_id]
    source_path = source["path"]

    with _connect(scratch_dir) as database:
        raw_rows = int(_fetch_all(
            database,
            f"SELECT COUNT(*) FROM {_csv_sql(source_path)}",
        )[0][0])
        distinct_rows = int(_fetch_all(
            database,
            "SELECT COUNT(*) FROM (SELECT DISTINCT "
            f"{_columns_sql(_FVG_WATER_COLUMNS)} "
            f"FROM {_csv_sql(source_path)})",
        )[0][0])
        raw_matrices_rows = _fetch_all(
            database,
            f"SELECT matrice, COUNT(*) FROM {_csv_sql(source_path)} "
            "GROUP BY 1 ORDER BY 1",
        )
        raw_matrices = {
            (str(row[0]) if row[0] is not None else ""): int(row[1])
            for row in raw_matrices_rows
        }
        years_present = sorted({
            str(row[0]).strip()
            for row in _fetch_all(
                database,
                f"SELECT DISTINCT trim(anno) FROM {_csv_sql(source_path)} "
                "WHERE anno IS NOT NULL AND trim(anno) <> ''",
            )
            if row[0]
        })
        min_data, max_data = _fetch_all(
            database,
            f"SELECT MIN(data), MAX(data) FROM {_csv_sql(source_path)}",
        )[0]
        min_date = _parse_iso_date(min_data, label=f"FVG {kind} min date")
        max_date = _parse_iso_date(max_data, label=f"FVG {kind} max date")

        pair_counts: dict[tuple[str, str], int] = {}
        for parametro, unit, count in _fetch_all(
            database,
            f"SELECT parametro, um, COUNT(*) FROM {_csv_sql(source_path)} "
            "GROUP BY 1,2",
        ):
            pair_counts[(str(parametro), str(unit))] = int(count)
        options = _fvg_water_resolve_options(pair_counts, kind)
        if not options:
            raise CitizenBuildError(
                f"ARPA FVG {kind}: no curated parameter options found"
            )
        options_by_pair = {
            (item["parametro"], item["um"]): item for item in options
        }
        pair_condition = " OR ".join(
            f"(parametro = {_sql_literal(item['parametro'])} AND "
            f"um = {_sql_literal(item['um'])})"
            for item in options
        )
        rows = _fetch_all(
            database,
            "SELECT codicepunto, data, parametro, um, risultato, matrice "
            f"FROM {_csv_sql(source_path)} WHERE {pair_condition}",
        )
        latest_point_rows = _fetch_dicts(
            database,
            "SELECT codicepunto, provincia, comune, nomecorpoidrico, "
            "codicecorpoidrico, data, lat_wgs84, lon_wgs84, matrice FROM ("
            "SELECT codicepunto, provincia, comune, nomecorpoidrico, "
            "codicecorpoidrico, data, lat_wgs84, lon_wgs84, matrice, "
            "ROW_NUMBER() OVER (PARTITION BY codicepunto ORDER BY data DESC, "
            "chiave DESC) AS rn FROM "
            f"{_csv_sql(source_path)}) WHERE rn = 1",
        )
        points_with_multiple_coords = int(_fetch_all(
            database,
            "SELECT COUNT(*) FROM (SELECT codicepunto "
            f"FROM {_csv_sql(source_path)} GROUP BY 1 HAVING "
            "COUNT(DISTINCT COALESCE(lat_wgs84, '') || '|' || "
            "COALESCE(lon_wgs84, '')) > 1)",
        )[0][0])

    point_meta: dict[str, dict[str, Any]] = {}
    for row in latest_point_rows:
        point_id = str(row["codicepunto"])
        lon = parse_decimal_dot(row["lon_wgs84"])
        lat = parse_decimal_dot(row["lat_wgs84"])
        if lon is None or lat is None:
            continue
        point_meta[point_id] = {
            "comune": row["comune"],
            "provincia": row["provincia"],
            "water_body": row["nomecorpoidrico"],
            "lon": _round_number(lon, 6),
            "lat": _round_number(lat, 6),
        }
    point_ids = sorted(point_meta)
    features = [
        _point_feature(
            point_id,
            {
                "id": point_id,
                "name": point_id,
                "code": point_id,
                "comune": point_meta[point_id]["comune"],
                "provincia": point_meta[point_id]["provincia"],
                "water_body": point_meta[point_id]["water_body"],
                "basin": "",
            },
            point_meta[point_id]["lon"],
            point_meta[point_id]["lat"],
        )
        for point_id in point_ids
    ]

    parameter_points: dict[str, dict[str, list[list[Any]]]] = {
        item["id"]: {} for item in options
    }
    numeric_values: dict[str, list[float]] = {
        item["id"]: [] for item in options
    }
    normalized_matrix_counts: Counter[str] = Counter()
    for raw_matrix, count in raw_matrices.items():
        normalized_matrix_counts[
            _fvg_normalize_matrix(raw_matrix, kind)
        ] += int(count)
    for (
        raw_point_id,
        raw_data,
        parametro,
        unit,
        raw_result,
        raw_matrix,
    ) in rows:
        option = options_by_pair[(str(parametro), str(unit))]
        point_id = str(raw_point_id)
        if point_id not in point_meta:
            continue
        date_iso = _parse_iso_date(raw_data, label=f"FVG {kind} date")
        matrix_code = _fvg_normalize_matrix(raw_matrix, kind)
        raw_text = "" if raw_result is None else str(raw_result)
        status, numeric_value, limit_value = classify_water_result(raw_text)
        if status == "numeric":
            if numeric_value is None:
                raise CitizenBuildError(
                    "FVG water numeric value parse failure"
                )
            numeric_values[option["id"]].append(numeric_value)
        parameter_points[option["id"]].setdefault(point_id, []).append([
            date_iso,
            raw_text,
            status,
            _normalize_number(numeric_value),
            _normalize_number(limit_value),
            matrix_code,
        ])

    parameters_out: list[dict[str, Any]] = []
    for option in options:
        points = parameter_points[option["id"]]
        for entries in points.values():
            entries.sort(key=lambda item: item[0])
        parameters_out.append({
            "id": option["id"],
            "label": option["label"],
            "source_label": option["source_label"],
            "unit": option["unit"],
            "note": (
                "parametro e unità come riportati dalla fonte; nessuna "
                "conversione di unità"
            ),
            "classes": visualization_classes(
                numeric_values[option["id"]], decimals=6
            ),
            "points": {key: points[key] for key in sorted(points)},
        })

    min_year = min(int(value) for value in years_present)
    max_year = max(int(value) for value in years_present)
    year_options = sorted(years_present)
    absent_years = sorted(
        {str(year) for year in range(min_year, max_year + 1)}
        - set(years_present)
    )
    if kind == "sotterranee":
        matrices = [{"value": "sotterranee", "label": "Acque sotterranee"}]
        label = "Acque sotterranee FVG — parametri selezionati"
        short_label = "Sotterranee FVG"
        description = (
            "Campioni di acque sotterranee ARPA FVG (191 punti, 17 opzioni "
            "parametro+unità selezionate, 2005–2025). Ogni punto mostra il "
            "risultato più recente per parametro e anno selezionati; le "
            "coordinate sono l'ultimo record per punto."
        )
        caveat = (
            "I risultati sono stringhe grezze della fonte: valori numerici, "
            "< ... sotto limite di quantificazione e altri esiti testuali "
            "restano categorie distinte e mai zero. Le unità sono quelle "
            "dichiarate per ciascun parametro (es. mg/l NO3, µg/l). Le "
            "coordinate variano nel tempo nella fonte: viene usato l'ultimo "
            "record per codicepunto. Le classi cromatiche sono quantili di "
            "visualizzazione, non soglie."
        )
        caveat_short = (
            "Acque sotterranee FVG come riportate; < ... e testi distinti, "
            "mai zero; unità per parametro."
        )
        source_label = "ARPA FVG — Acque sotterranee (analitico)"
        source_short = "ARPA FVG · sotterranee"
        period = f"{min_year}-{max_year}"
        period_label = f"{min_year}–{max_year}"
        limitations = [
            "Matrice unica sotterranea: le due grafie fonte (GW-Sotterranee, "
            "GW - Sotterranee) sono normalizzate ma riportate grezze in "
            "quality.",
            "17 opzioni parametro+unità selezionate (≥200 righe ciascuna); "
            "inclusi Nitrati mg/l NO3 e non la variante mg/l N.",
            "I valori < ... e gli esiti testuali non sono zero né valori "
            "numerici.",
            "Le coordinate variano nel tempo: usato l'ultimo record per "
            "codicepunto.",
        ]
        provenance_note = (
            "ARPA FVG — ARPAFVG_acque_sotterranee.csv: proiezione esplicita "
            "di provincia, comune, corpo idrico, codicepunto, anno, data, "
            "parametro, um, risultato, lat_wgs84, lon_wgs84, matrice."
        )
        matrix_selector = None
        counts_meta = {
            "acqua_fvg_sotterranee_points": len(features),
            "acqua_fvg_sotterranee_rows": raw_rows,
        }
        source_id = "acqua-fvg-sotterranee"
        extra_limitations: list[str] = []
    else:
        matrices = [
            {"value": "fiumi", "label": "Corsi d'acqua (fiumi)"},
            {"value": "laghi", "label": "Laghi e invasi"},
        ]
        label = "Acque superficiali FVG — parametri selezionati"
        short_label = "Superficiali FVG"
        description = (
            "Campioni di acque superficiali interne ARPA FVG (469 punti, "
            "17 opzioni parametro+unità selezionate, 2006–2025; il 2021 è "
            "assente dalla fonte). Matrici normalizzate fiumi (RW-*) e laghi "
            "(LW-*); coordinate dall'ultimo record per punto."
        )
        caveat = (
            "Le matrici fonte RW-* e LW-* sono normalizzate in fiumi e laghi e "
            "riportate grezze in quality; nessun accorpamento tra matrici o "
            "anni. I risultati sono stringhe grezze della fonte: valori "
            "numerici, < ... e altri esiti testuali restano distinti e mai "
            "zero. L'anno 2021 è assente dalla fonte e non viene interpolato. "
            "Le classi cromatiche sono quantili di visualizzazione, non soglie."
        )
        caveat_short = (
            "Acque superficiali FVG come riportate; fiumi/laghi separati; "
            "2021 assente; < ... non zero."
        )
        source_label = "ARPA FVG — Acque superficiali interne (analitico)"
        source_short = "ARPA FVG · superficiali"
        period = f"{min_year}-{max_year}"
        period_label = f"{min_year}–{max_year} (2021 assente)"
        limitations = [
            "Le due grafie fonte per ciascuna matrice (RW/RW -, LW/LW -) "
            "sono normalizzate in fiumi/laghi e preservate grezze in quality.",
            "L'anno 2021 è assente dalla fonte: nessuna interpolazione; "
            "options anno derivate dai valori presenti.",
            "17 opzioni parametro+unità selezionate (≥200 righe ciascuna).",
            "I valori < ... e gli esiti testuali non sono zero né valori "
            "numerici; nessuna aggregazione tra matrici, anni o parametri.",
            "Le coordinate variano nel tempo: usato l'ultimo record per "
            "codicepunto.",
        ]
        provenance_note = (
            "ARPA FVG — ARPAFVG_acque_superficiali_interne.csv: proiezione "
            "esplicita di provincia, comune, corpo idrico, codicepunto, anno, "
            "data, parametro, um, risultato, lat_wgs84, lon_wgs84, matrice."
        )
        matrix_selector = {
            "id": "matrix",
            "type": "select",
            "options": [dict(item) for item in matrices],
            "default": "fiumi",
        }
        counts_meta = {
            "acqua_fvg_superficiali_points": len(features),
            "acqua_fvg_superficiali_rows": raw_rows,
        }
        source_id = "acqua-fvg-superficiali"
        extra_limitations = [
            f"Anni assenti nella fonte: {', '.join(absent_years) if absent_years else 'nessuno'}.",
        ]

    quality = {
        "raw_rows": raw_rows,
        "distinct_rows": distinct_rows,
        "duplicate_rows": raw_rows - distinct_rows,
        "points": len(features),
        "period": f"{min_date}..{max_date}",
        "years": period,
        "years_absent": absent_years,
        "raw_matrices": raw_matrices,
        "normalized_matrices": {
            key: int(normalized_matrix_counts[key])
            for key in sorted(normalized_matrix_counts)
        },
        "points_with_multiple_coords": points_with_multiple_coords,
        "parameter_options": len(options),
    }
    data_document = {
        "schema_version": 1,
        "source_id": dataset_id,
        "unit_note": (
            "Unità per parametro come riportate dalla fonte (mg/l NO3, µg/l, "
            "...); nessuna conversione. Risultati numerici, < ... e altri "
            "esiti testuali distinti; nessun valore mancante è zero."
        ),
        "matrices": [dict(item) for item in matrices],
        "parameters": parameters_out,
        "quality": quality,
    }
    selectors: list[dict[str, Any]] = [
        {
            "id": "parameter",
            "type": "select",
            "options": [
                {"value": item["id"], "label": item["label"]}
                for item in options
            ],
            "default": default_parameter,
        },
        {
            "id": "year",
            "type": "select",
            "options": year_options,
            "default": str(max_year),
        },
    ]
    if matrix_selector is not None:
        selectors.append(matrix_selector)
    layer = {
        "id": layer_id,
        "category": "acqua",
        "kind": "water_sampling_points",
        "available": True,
        "label": label,
        "short_label": short_label,
        "description": description,
        "caveat": caveat,
        "caveat_short": caveat_short,
        "period": period,
        "period_label": period_label,
        "unit": "unità della fonte per parametro (mg/l NO3, µg/l, ...)",
        "source": source_label,
        "source_short": source_short,
        "license": "IODL-2.0",
        "limitations": [
            *limitations,
            *extra_limitations,
            "Le classi cromatiche sono classi di visualizzazione (quantili), "
            "non soglie.",
            "Anteprima interna: pubblicazione ritenuta (withheld).",
        ],
        "provenance": [
            provenance_note,
            "Nessun valore aggregato o interpolato; coordinate WGS84 "
            "dichiarate dalla fonte arrotondate a 6 decimali.",
        ],
        "missing_requirements": [
            "Revisione umana del trattamento dei valori < limite e degli "
            "esiti testuali della fonte.",
        ],
        "geometry_file": f"{file_stem}.geojson",
        "data_file": f"{file_stem}.json",
        "default_parameter": default_parameter,
        "default_year": str(max_year),
        "selectors": selectors,
        "status_legend": [dict(item) for item in WATER_STATUS_LEGEND],
        "quality": quality,
    }
    return {
        "files": {
            f"{file_stem}.geojson": _feature_collection(features),
            f"{file_stem}.json": data_document,
        },
        "layer": layer,
        "sources": [{
            "id": source_id,
            "label": source_label,
            "publisher": "ARPA FVG",
            "period": period,
            "dataset_id": dataset_id,
            "role": "water_observations",
            "license": "IODL-2.0",
        }],
        "counts": counts_meta,
        "limitations": [
            f"ARPA FVG {kind}: risultati grezzi, < ... distinti e mai zero; "
            "coordinate ultime per punto; nessuna aggregazione tra matrici o "
            "anni.",
        ],
    }


# ----------------------------------------------------------------------
# ARPA Lombardia groundwater analytical data (2016)
# ----------------------------------------------------------------------
_LOMBARDIA_COLUMNS = (
    "provincia",
    "comune",
    "stazione",
    "cod_stazione",
    "codice_pp",
    "desc_punto_prelievo",
    "utm_x",
    "utm_y",
    "tipopunti",
    "cod_ci_adbpo",
    "nome_corpo_idrico",
    "descrizione_corpo_idrico",
    "monitoraggio",
    "quota_pc",
    "complesso_idrogeologico",
    "tipologia_acquifero",
    "percentuale_ci",
    "metodo_perc",
    "anno",
    "datacampionamento",
    "parametro",
    "cas",
    "um",
    "categoria_parametri",
    "limitediattenzione",
    "limitedilegge",
    "valore_testuale",
    "segno",
    "valore_numerico",
    "valore_numerico_normalizzato",
    "geo_y",
    "geo_x",
    "location",
)


def build_lombardia_water(
    snapshots: Mapping[str, Mapping[str, Any]],
    scratch_dir: Path,
) -> dict[str, Any]:
    source = snapshots["arpa-lombardia-acque-sotterranee-analitico"]
    source_path = source["path"]
    parameter_by_pair = {
        (source_name, unit): (pid, label)
        for pid, label, source_name, unit in LOMBARDIA_PARAMETERS
    }

    with _connect(scratch_dir) as database:
        raw_rows = int(_fetch_all(
            database,
            f"SELECT COUNT(*) FROM {_csv_sql(source_path)}",
        )[0][0])
        rows_without_coords_raw = int(_fetch_all(
            database,
            f"SELECT COUNT(*) FROM {_csv_sql(source_path)} "
            "WHERE geo_x IS NULL OR trim(geo_x) = '' "
            "OR geo_y IS NULL OR trim(geo_y) = ''",
        )[0][0])
        min_date_raw, max_date_raw = _fetch_all(
            database,
            f"SELECT MIN(datacampionamento), MAX(datacampionamento) "
            f"FROM {_csv_sql(source_path)}",
        )[0]
        sql = (
            f"SELECT {_columns_sql(_LOMBARDIA_COLUMNS)} "
            f"FROM {_csv_sql(source_path)}"
        )
        cursor = database.execute(sql)
        columns = [entry[0] for entry in cursor.description]
        seen: set[tuple[Any, ...]] = set()
        distinct_rows: list[dict[str, Any]] = []
        for raw_row in cursor.fetchall():
            key = tuple(raw_row)
            if key in seen:
                continue
            seen.add(key)
            distinct_rows.append(dict(zip(columns, raw_row, strict=True)))

    all_stations: set[str] = set()
    point_meta: dict[str, dict[str, Any]] = {}
    latest_point_date: dict[str, str] = {}
    parameter_points: dict[str, dict[str, list[list[Any]]]] = {
        pid: {} for pid, _label, _source_name, _unit in LOMBARDIA_PARAMETERS
    }
    numeric_values: dict[str, list[float]] = {
        pid: [] for pid, _label, _source_name, _unit in LOMBARDIA_PARAMETERS
    }
    for row in distinct_rows:
        station_code = row["cod_stazione"]
        if station_code is None or str(station_code).strip() == "":
            continue
        station_id = str(station_code)
        all_stations.add(station_id)
        date_iso = _parse_iso_date(
            row["datacampionamento"], label="Lombardia sampling date"
        )
        lon = parse_decimal_dot(row["geo_x"])
        lat = parse_decimal_dot(row["geo_y"])
        if lon is not None and lat is not None:
            if (
                station_id not in latest_point_date
                or date_iso >= latest_point_date[station_id]
            ):
                latest_point_date[station_id] = date_iso
                station_name = row["stazione"]
                if station_name is None or str(station_name).strip() == "":
                    station_name = row["desc_punto_prelievo"]
                point_meta[station_id] = {
                    "name": station_name,
                    "comune": row["comune"],
                    "provincia": row["provincia"],
                    "water_body": row["nome_corpo_idrico"],
                    "lon": _round_number(lon, 6),
                    "lat": _round_number(lat, 6),
                }
        pair = (row["parametro"], row["um"])
        parameter_entry = parameter_by_pair.get(pair)
        if parameter_entry is None:
            continue
        pid, _label = parameter_entry
        raw_value = row["valore_testuale"]
        status, numeric_value, limit_value = classify_lombardia_result(
            raw_value, row["segno"], row["valore_numerico"]
        )
        raw_text = "" if raw_value is None else str(raw_value)
        if status == "numeric":
            if numeric_value is None:
                raise CitizenBuildError(
                    "Lombardia numeric value parse failure"
                )
            numeric_values[pid].append(numeric_value)
        parameter_points[pid].setdefault(station_id, []).append([
            date_iso,
            raw_text,
            status,
            _normalize_number(numeric_value),
            _normalize_number(limit_value),
            None,
        ])

    station_ids = sorted(point_meta)
    features = [
        _point_feature(
            station_id,
            {
                "id": station_id,
                "code": station_id,
                "name": point_meta[station_id]["name"],
                "comune": point_meta[station_id]["comune"],
                "provincia": point_meta[station_id]["provincia"],
                "water_body": point_meta[station_id]["water_body"],
                "basin": "",
            },
            point_meta[station_id]["lon"],
            point_meta[station_id]["lat"],
        )
        for station_id in station_ids
    ]
    parameters_out: list[dict[str, Any]] = []
    for pid, label, source_name, unit in LOMBARDIA_PARAMETERS:
        points = parameter_points[pid]
        for entries in points.values():
            entries.sort(key=lambda item: item[0])
        parameters_out.append({
            "id": pid,
            "label": label,
            "source_label": f"{source_name} ({unit})",
            "unit": unit,
            "note": (
                "valore_testuale, segno e valore_numerico come riportati "
                "dalla fonte; nessuna interpretazione dei limiti"
            ),
            "classes": visualization_classes(
                numeric_values[pid], decimals=6
            ),
            "points": {key: points[key] for key in sorted(points)},
        })

    min_date = _parse_iso_date(min_date_raw, label="Lombardia min date")
    max_date = _parse_iso_date(max_date_raw, label="Lombardia max date")
    quality = {
        "raw_rows": raw_rows,
        "distinct_rows": len(distinct_rows),
        "duplicate_rows": raw_rows - len(distinct_rows),
        "points": len(features),
        "stations_total": len(all_stations),
        "stations_omitted_no_coords": len(all_stations - set(point_meta)),
        "rows_without_coords_raw": rows_without_coords_raw,
        "period": f"{min_date}..{max_date}",
        "year": "2016",
    }
    data_document = {
        "schema_version": 1,
        "source_id": "arpa-lombardia-acque-sotterranee-analitico",
        "unit_note": (
            "Unità per parametro come riportate dalla fonte (mg/l, µg/l, "
            "µg/L); nessuna conversione. Valori < ... e codici testuali "
            "(ne, nd, nv, ...) distinti; nessun valore mancante è zero."
        ),
        "matrices": [],
        "parameters": parameters_out,
        "quality": quality,
    }
    layer = {
        "id": "acqua-lombardia",
        "category": "acqua",
        "kind": "water_sampling_points",
        "available": True,
        "label": "Acque sotterranee Lombardia 2016 — parametri selezionati",
        "short_label": "Sotterranee Lombardia",
        "description": (
            "Campioni analitici di acque sotterranee ARPA Lombardia del solo "
            "2016 (356 stazioni con coordinate su 426, 10 parametri "
            "selezionati). I risultati sono le stringhe grezze della fonte, "
            "con valori numerici, < limite e codici testuali distinti."
        ),
        "caveat": (
            "Anno fisso 2016: nessun selettore anno e nessun confronto "
            "temporale. Le righe esattamente duplicate della fonte sono "
            "divulgate e rimosse solo dalla serie mostrata. Le stazioni senza "
            "coordinate geo_x/geo_y valide sono escluse e conteggiate; le "
            "coordinate sono l'ultimo campionamento per codice stazione. I "
            "campi limite di attenzione/legge non sono interpretati; i codici "
            "ne, nd, nv e gli altri esiti testuali restano categorie distinte. "
            "Le classi cromatiche sono quantili di visualizzazione, non soglie."
        ),
        "caveat_short": (
            "Solo 2016; duplicati esatti divulgati; < e codici testuali "
            "distinti, mai zero; stazioni senza coordinate escluse."
        ),
        "period": "2016",
        "period_label": "2016 (anno unico)",
        "unit": "unità della fonte per parametro (mg/l, µg/l, µg/L)",
        "source": "ARPA Lombardia — Acque sotterranee analitico 2016",
        "source_short": "ARPA Lombardia · 2016",
        "license": "CC0-1.0",
        "limitations": [
            f"{raw_rows} righe grezze e {len(distinct_rows)} righe distinte "
            f"({raw_rows - len(distinct_rows)} duplicati esatti rimossi solo "
            "dalla serie mostrata).",
            f"Su {len(all_stations)} codici stazione, {len(point_meta)} hanno "
            f"coordinate valide; {len(all_stations) - len(point_meta)} "
            f"stazioni senza coordinate sono escluse ({rows_without_coords_raw} "
            "righe grezze senza geo_x/geo_y).",
            "Anno fisso 2016: nessuna serie storica o confronto tra anni.",
            "I campi limite di attenzione/legge, segno e valore normalizzato "
            "non sono interpretati né mostrati come soglie.",
            "I codici ne, nd, nv e altri esiti testuali sono altre etichette "
            "della fonte, non valori mancanti o numerici.",
            "Le classi cromatiche sono classi di visualizzazione (quantili), "
            "non soglie.",
            "Anteprima interna: pubblicazione ritenuta (withheld).",
        ],
        "provenance": [
            "ARPA Lombardia — ARPALombardia_acque_sotterranee_analitico.csv: "
            "proiezione esplicita di cod_stazione, stazione, "
            "desc_punto_prelievo, comune, provincia, nome_corpo_idrico, "
            "datacampionamento, parametro, um, valore_testuale, segno, "
            "valore_numerico, geo_x, geo_y.",
            "Deduplica esatta sull'intera riga sorgente ai fini della "
            "visualizzazione; coordinate geo_x/geo_y WGS84 dall'ultimo "
            "campionamento per cod_stazione (6 decimali).",
            "Nessun valore aggregato o interpolato.",
        ],
        "missing_requirements": [
            "Revisione umana dei codici testuali (ne/nd/nv) e dei limiti di "
            "attenzione/legge della fonte.",
        ],
        "geometry_file": "acqua_lombardia.geojson",
        "data_file": "acqua_lombardia.json",
        "default_parameter": "nitrati_mg_l",
        "default_year": "2016",
        "selectors": [
            {
                "id": "parameter",
                "type": "select",
                "options": [
                    {"value": pid, "label": label}
                    for pid, label, _source_name, _unit in LOMBARDIA_PARAMETERS
                ],
                "default": "nitrati_mg_l",
            },
        ],
        "status_legend": [dict(item) for item in WATER_STATUS_LEGEND],
        "quality": quality,
    }
    return {
        "files": {
            "acqua_lombardia.geojson": _feature_collection(features),
            "acqua_lombardia.json": data_document,
        },
        "layer": layer,
        "sources": [{
            "id": "acqua-lombardia",
            "label": "ARPA Lombardia — Acque sotterranee analitico 2016",
            "publisher": "ARPA Lombardia",
            "period": "2016",
            "dataset_id": "arpa-lombardia-acque-sotterranee-analitico",
            "role": "water_observations",
            "license": "CC0-1.0",
        }],
        "counts": {
            "acqua_lombardia_points": len(features),
            "acqua_lombardia_rows": raw_rows,
        },
        "limitations": [
            "Lombardia: solo 2016; 89 duplicati esatti divulgati e rimossi "
            "solo dalla vista; stazioni senza coordinate escluse; < e codici "
            "testuali distinti, mai zero.",
        ],
    }


# ----------------------------------------------------------------------
# ARPA Puglia drinking water 2023 (non-geographic dashboard)
# ----------------------------------------------------------------------
_PUGLIA_DRINKING_COLUMNS = (
    "Data Campionamento",
    "Comune",
    "Punto Prelievo",
    "Parametro",
    "Unità di misura",
    "Risultato",
    "Esito del campionamento",
)

_DRINKING_STATUS_KEYS = (
    "numeric",
    "below_limit",
    "qualitative",
    "missing",
)
_DRINKING_OUTCOME_KEYS = ("Conforme", "Non conforme", "missing")


def build_puglia_drinking_water(
    snapshots: Mapping[str, Mapping[str, Any]],
    scratch_dir: Path,
) -> dict[str, Any]:
    source = snapshots["arpa-puglia-acque-potabili-2023"]
    source_path = source["path"]
    with _connect(scratch_dir) as database:
        cursor = database.execute(
            f"SELECT {_columns_sql(_PUGLIA_DRINKING_COLUMNS)} "
            f"FROM {_csv_sql(source_path)}"
        )
        columns = [entry[0] for entry in cursor.description]
        rows = cursor.fetchall()

    total_records = 0
    status_counts: Counter[str] = Counter()
    outcome_counts: Counter[str] = Counter()
    monthly = [0] * 12
    units_rows: Counter[str] = Counter()
    comuni_seen: set[str] = set()
    points_seen: set[str] = set()
    dates_seen: set[str] = set()
    parameter_stats: dict[str, dict[str, Any]] = {}

    for raw_row in rows:
        row = dict(zip(columns, raw_row, strict=True))
        total_records += 1
        date_iso = _parse_puglia_date(row["Data Campionamento"])
        dates_seen.add(date_iso)
        month = int(date_iso[5:7])
        if not 1 <= month <= 12:
            raise CitizenBuildError("drinking-water month outside 1..12")
        monthly[month - 1] += 1
        parameter = "" if row["Parametro"] is None else str(row["Parametro"])
        label = parameter
        comune = "" if row["Comune"] is None else str(row["Comune"])
        point = "" if row["Punto Prelievo"] is None else str(row["Punto Prelievo"])
        unit = "" if row["Unità di misura"] is None else str(row["Unità di misura"])
        unit = unit.strip()
        comuni_seen.add(comune)
        points_seen.add(point)
        units_rows[unit] += 1
        status, numeric_value, limit_value = classify_puglia_drinking_result(
            row["Risultato"]
        )
        raw_outcome = row["Esito del campionamento"]
        if (
            raw_outcome is None
            or str(raw_outcome).strip() == ""
            or str(raw_outcome).strip().lower() == "null"
        ):
            outcome = "missing"
        else:
            outcome = str(raw_outcome).strip()
        status_counts[status] += 1
        outcome_counts[outcome] += 1
        stats = parameter_stats.get(parameter)
        if stats is None:
            stats = {
                "records": 0,
                "status_counts": Counter(),
                "outcome_counts": Counter(),
                "units": Counter(),
                "monthly": [0] * 12,
                "comuni": {},
            }
            parameter_stats[parameter] = stats
        stats["records"] += 1
        stats["status_counts"][status] += 1
        stats["outcome_counts"][outcome] += 1
        stats["units"][unit] += 1
        stats["monthly"][month - 1] += 1
        comune_stats = stats["comuni"].get(comune)
        if comune_stats is None:
            comune_stats = {
                "records": 0,
                "outcome_counts": Counter(),
                "status_counts": Counter(),
            }
            stats["comuni"][comune] = comune_stats
        comune_stats["records"] += 1
        comune_stats["outcome_counts"][outcome] += 1
        comune_stats["status_counts"][status] += 1

    def _status_map(counter: Mapping[str, int]) -> dict[str, int]:
        return {
            key: int(counter.get(key, 0)) for key in _DRINKING_STATUS_KEYS
        }

    def _outcome_map(counter: Mapping[str, int]) -> dict[str, int]:
        return {
            key: int(counter.get(key, 0))
            for key in _DRINKING_OUTCOME_KEYS
        }

    ordered_parameters = sorted(
        parameter_stats.items(),
        key=lambda item: (-item[1]["records"], item[0]),
    )
    parameters_out: list[dict[str, Any]] = []
    for parameter, stats in ordered_parameters:
        top_comuni = sorted(
            stats["comuni"].items(),
            key=lambda item: (-item[1]["records"], item[0]),
        )[:12]
        parameters_out.append({
            "id": parameter,
            "code": parameter,
            "label": parameter,
            "source_label": parameter,
            "records": int(stats["records"]),
            "status_counts": _status_map(stats["status_counts"]),
            "outcome_counts": _outcome_map(stats["outcome_counts"]),
            "units": [
                {"code": unit, "label": unit, "count": int(count)}
                for unit, count in sorted(
                    stats["units"].items(),
                    key=lambda item: (-item[1], item[0]),
                )
            ],
            "monthly": [int(value) for value in stats["monthly"]],
            "comuni": [
                {
                    "name": name,
                    "records": int(item["records"]),
                    "outcome_counts": _outcome_map(item["outcome_counts"]),
                    "status_counts": _status_map(item["status_counts"]),
                }
                for name, item in top_comuni
            ],
        })

    dates_sorted = sorted(dates_seen)
    min_date, max_date = dates_sorted[0], dates_sorted[-1]
    status_labels = {
        "numeric": "Valore numerico come riportato dalla fonte",
        "below_limit": "Valore inferiore al limite (< ...), non zero",
        "qualitative": "Esito testuale della fonte (es. Accettabile, Non rilevato)",
        "missing": "Senza risultato",
    }
    outcome_labels = {
        "Conforme": "Conforme (esito del campionamento, fonte)",
        "Non conforme": "Non conforme (esito del campionamento, fonte)",
        "missing": "Esito del campionamento mancante (NULL o vuoto)",
    }
    unit_items = [
        {"code": unit, "label": unit, "count": int(count)}
        for unit, count in sorted(
            units_rows.items(), key=lambda item: (-item[1], item[0])
        )
    ]
    totals = {
        "records": total_records,
        "parameters_all": len(parameter_stats),
        "comuni_all": len(comuni_seen),
        "sampling_points_all": len(points_seen),
        "status_counts": _status_map(status_counts),
        "outcome_counts": _outcome_map(outcome_counts),
        "monthly": [int(value) for value in monthly],
        "unit_labels": sorted(units_rows),
        "units": unit_items,
    }
    notes = [
        "I conteggi sono record di analisi, non tassi di conformità né "
        "prevalenze.",
        "Nessuna coordinata geografica è disponibile: il livello è un "
        "dashboard non geografico e non aggiunge layer alla mappa.",
        "Tutti i 205 parametri sono inclusi; i comuni mostrati sono i primi 12 "
        "per numero di record del parametro selezionato.",
        "Esiti e risultati sono etichette grezze della fonte; < ... non è zero "
        "e i valori qualitativi restano separati.",
        "Sono inclusi solo i dati analitici 2023; le risorse 2024/2025 di "
        "intake/controllo senza risultati sono escluse.",
    ]
    quality = {
        "raw_rows": total_records,
        "parameters": len(parameter_stats),
        "comuni": len(comuni_seen),
        "sampling_points": len(points_seen),
        "period": f"{min_date}..{max_date}",
        "status_counts": _status_map(status_counts),
        "outcome_counts": _outcome_map(outcome_counts),
        "notes": notes,
    }
    data_document = {
        "schema_version": 1,
        "dataset_id": "arpa-puglia-acque-potabili-2023",
        "title": "Acqua potabile Puglia 2023 — parametri analitici",
        "period": "2023",
        "parameter_kind": "drinking_water_parameter",
        "unit_note": (
            "Unità come riportate dalla fonte; nessuna conversione; nessun "
            "dato geografico."
        ),
        "status_labels": status_labels,
        "outcome_labels": outcome_labels,
        "totals": totals,
        "parameters": parameters_out,
        "quality": quality,
        "mapping": {
            "parameter_labels": "etichette grezze della colonna Parametro",
            "units": "unità grezze della colonna Unità di misura",
            "status": (
                "classificazione locale di Risultato: numeric, below_limit, "
                "qualitative, missing"
            ),
            "outcome": "valori grezzi di Esito del campionamento",
            "geography": (
                "nessuna coordinata; Comune e Punto Prelievo sono solo "
                "etichette testuali"
            ),
        },
    }
    default_parameter = parameters_out[0]["id"] if parameters_out else ""
    layer = {
        "id": "acqua-puglia-potabile",
        "category": "acqua",
        "kind": "non_geo_dashboard",
        "available": True,
        "label": "Acqua potabile Puglia 2023 — parametri analitici",
        "short_label": "Acqua potabile Puglia",
        "description": (
            "Dashboard non geografica dei risultati analitici 2023 "
            "sull'acqua potabile in Puglia: 115.843 record, 205 parametri, "
            "229 comuni e 1.189 punti di prelievo. Mostra conteggi per stato "
            "del risultato, esito del campionamento, mese e comuni principali."
        ),
        "caveat": (
            "I conteggi sono record di analisi 2023, non tassi di conformità "
            "né giudizi sanitari. Nessuna coordinata geografica: il livello "
            "non aggiunge dati alla mappa. Le risorse 2024/2025 senza "
            "risultati analitici sono escluse."
        ),
        "caveat_short": (
            "Conteggi di analisi, non tassi di conformità; nessuna coordinata "
            "geografica; solo dati 2023."
        ),
        "period": "2023",
        "period_label": "2023",
        "unit": "conteggi di analisi (nessun dato geografico)",
        "source": "Regione Puglia / ARPA Puglia — Acque potabili 2023",
        "source_short": "ARPA Puglia · 2023",
        "license": "CC-BY-4.0",
        "limitations": [
            "I conteggi sono record analitici, non tassi di conformità o "
            "prevalenze; nessuna inferenza sanitaria.",
            "Nessuna coordinata o geometria: dashboard non geografico.",
            "Le risorse 2024/2025 di intake/controllo senza risultati sono "
            "escluse e non mescolate con il 2023.",
            "I valori < ... e le risposte qualitative sono categorie distinte, "
            "mai zero.",
            "Tutti i 205 parametri sono inclusi; i comuni sono i primi 12 per "
            "record del parametro selezionato.",
            "Anteprima interna: pubblicazione ritenuta (withheld).",
        ],
        "provenance": [
            "Regione Puglia / ARPA Puglia — Puglia_acque_potabili_2023.csv: "
            "proiezione esplicita di Data Campionamento, Comune, Punto "
            "Prelievo, Parametro, Unità di misura, Risultato, Esito del "
            "campionamento.",
            "Date d/m/yyyy convertite in ISO; aggregazioni solo di conteggi "
            "per parametro/stato/esito/mese/comune, senza coordinate.",
        ],
        "missing_requirements": [
            "Nessun dataset con coordinate geografiche dei punti di prelievo.",
            "Risultati analitici 2024/2025 non disponibili (solo intake).",
        ],
        "data_file": "acqua_puglia_potabile.json",
        "dashboard": {
            "select_label": "Scegli il parametro",
            "parameter_label": "Parametro",
            "category_label": "Comune (primi 12 per numero di analisi)",
            "status_label": "Stato del risultato",
            "month_label": "Mese del campionamento",
            "metrics": [
                {"id": "records", "label": "Risultati analitici riportati"},
                {"id": "numeric", "label": "Valori numerici"},
                {
                    "id": "below_limit",
                    "label": "Sotto limite (< ...)",
                },
                {"id": "qualitative", "label": "Esiti testuali"},
            ],
            "notes": notes,
        },
        "selectors": [{
            "id": "parameter",
            "type": "select",
            "options": [
                {"value": item["id"], "label": item["label"]}
                for item in parameters_out
            ],
            "default": default_parameter,
        }],
        "quality": quality,
    }
    return {
        "files": {"acqua_puglia_potabile.json": data_document},
        "layer": layer,
        "sources": [{
            "id": "acqua-puglia-potabile",
            "label": "Regione Puglia / ARPA Puglia — Acque potabili 2023",
            "publisher": "Regione Puglia / ARPA Puglia",
            "period": "2023",
            "dataset_id": "arpa-puglia-acque-potabili-2023",
            "role": "drinking_water_dashboard",
            "license": "CC-BY-4.0",
        }],
        "counts": {
            "acqua_puglia_potabile_parameters": len(parameter_stats),
            "acqua_puglia_potabile_rows": total_records,
        },
        "limitations": [
            "Acqua potabile Puglia: i conteggi sono record di analisi, non "
            "tassi di conformità; nessuna coordinata; esclusi 2024/2025 "
            "intake-only.",
        ],
    }


# ----------------------------------------------------------------------
# Vocabularies (EFSA SSD2 / FoodEx2) and EFSA food dashboards
# ----------------------------------------------------------------------
def load_vocab(vocab_path: str | Path | None) -> dict[str, Any]:
    if vocab_path is None:
        return {
            "param": {},
            "unit": {},
            "food": {},
            "sha256": None,
            "provenance": None,
            "schema_version": None,
        }
    path = Path(vocab_path)
    try:
        raw = path.read_bytes()
    except OSError as error:
        raise CitizenBuildError(
            "EFSA vocabulary file cannot be read"
        ) from error
    digest = hashlib.sha256(raw).hexdigest()
    try:
        document = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise CitizenBuildError(
            "EFSA vocabulary file is not valid JSON"
        ) from error
    if not isinstance(document, dict):
        raise CitizenBuildError("EFSA vocabulary file must be an object")
    ssd2 = document.get("ssd2")
    foodex = document.get("foodex")
    if not isinstance(ssd2, dict) or not isinstance(foodex, dict):
        raise CitizenBuildError(
            "EFSA vocabulary lacks ssd2 or foodex sections"
        )
    param = ssd2.get("param")
    unit = ssd2.get("unit")
    food = foodex.get("terms")
    if not isinstance(param, dict) or not isinstance(unit, dict) or not isinstance(
        food, dict
    ):
        raise CitizenBuildError(
            "EFSA vocabulary lacks ssd2.param/unit or foodex.terms maps"
        )
    provenance = document.get("provenance")
    if not isinstance(provenance, dict):
        provenance = {}
    schema_version = document.get("schema_version")
    if not isinstance(schema_version, int):
        schema_version = None
    return {
        "param": {str(k): str(v) for k, v in param.items()},
        "unit": {str(k): str(v) for k, v in unit.items()},
        "food": {str(k): str(v) for k, v in food.items()},
        "sha256": digest,
        "provenance": provenance,
        "schema_version": schema_version,
    }


def _compact_vocab_provenance(provenance: Mapping[str, Any] | None) -> dict[str, Any]:
    if not isinstance(provenance, Mapping):
        return {}
    compact: dict[str, Any] = {}
    for key in ("ssd2", "foodex"):
        entry = provenance.get(key)
        if not isinstance(entry, Mapping):
            continue
        compact[key] = {
            field: entry.get(field)
            for field in (
                "title",
                "license",
                "doi",
                "url",
                "retrieved_at",
                "catalogue_list_sha256",
                "source_sha256",
                "note",
            )
            if field in entry
        }
    return compact


def _efsa_columns_sql() -> str:
    return (
        '"paramCode.base.param", "anMatCode.base.building", "resType", '
        '"resUnit", "sampM"'
    )


def build_efsa_dashboard(
    snapshots: Mapping[str, Mapping[str, Any]],
    scratch_dir: Path,
    vocab: Mapping[str, Any],
    *,
    kind: str,
) -> dict[str, Any]:
    if kind == "chemicals":
        dataset_id = "efsa-chemical-contaminants-it-2024"
        zip_member = "OCC_CHEMMON2025_IT_2024.CSV"
        layer_id = "cibo-contaminanti-efsa"
        data_file = "cibo_efsa_chimici.json"
        parameter_kind = "contaminant"
        title = "Contaminanti chimici negli alimenti — EFSA 2024"
        status_labels = {
            "VAL": "Valore quantificato (fonte)",
            "LOQ": "Sotto il limite di quantificazione (LOQ, fonte)",
            "CCB": "Codice esito fonte CCB (categoria distinta)",
            "LOD": "Sotto il limite di rilevazione (LOD, codice fonte)",
            "BIN": "Esito binario (BIN, codice fonte)",
        }
    elif kind == "pesticides":
        dataset_id = "efsa-pesticides-it"
        zip_member = "MOPER_ALL_DATA_SSD2__2024_IT.CSV"
        layer_id = "cibo-pesticidi-efsa"
        data_file = "cibo_efsa_pesticidi.json"
        parameter_kind = "pesticide"
        title = "Residui di pesticidi negli alimenti — EFSA 2024"
        status_labels = {
            "VAL": "Valore quantificato (fonte)",
            "LOQ": "Sotto il limite di quantificazione (LOQ, fonte)",
        }
    else:
        raise CitizenBuildError(f"unknown EFSA dashboard kind {kind!r}")

    source = snapshots[dataset_id]
    param_labels: Mapping[str, str] = vocab["param"]
    unit_labels: Mapping[str, str] = vocab["unit"]
    food_labels: Mapping[str, str] = vocab["food"]

    with tempfile.TemporaryDirectory(
        prefix=f"efsa-{kind}-", dir=str(scratch_dir)
    ) as temp_name:
        member_path = extract_zip_member(
            source["path"], zip_member, Path(temp_name)
        )
        with _connect(scratch_dir) as database:
            try:
                database.execute(
                    "CREATE TEMP TABLE efsa AS "
                    f"SELECT {_efsa_columns_sql()} "
                    f"FROM {_csv_sql(member_path)}"
                )
            except Exception as error:
                raise CitizenBuildError(
                    f"EFSA {kind} CSV could not be materialized"
                ) from error
            total_records, parameters_all, food_codes_all = _fetch_all(
                database,
                "SELECT COUNT(*), COUNT(DISTINCT \"paramCode.base.param\"), "
                "COUNT(DISTINCT \"anMatCode.base.building\") FROM efsa",
            )[0]
            overall_status = {
                str(row[0]): int(row[1])
                for row in _fetch_all(
                    database,
                    'SELECT "resType", COUNT(*) FROM efsa GROUP BY 1',
                )
                if row[0] is not None
            }
            overall_monthly = [0] * 12
            for month_raw, count in _fetch_all(
                database,
                'SELECT "sampM", COUNT(*) FROM efsa GROUP BY 1',
            ):
                month = int(month_raw)
                if not 1 <= month <= 12:
                    raise CitizenBuildError(
                        f"EFSA {kind} sampling month outside 1..12"
                    )
                overall_monthly[month - 1] += int(count)
            overall_units = [
                (str(row[0]), int(row[1]))
                for row in _fetch_all(
                    database,
                    'SELECT "resUnit" AS unit_code, COUNT(*) AS unit_count '
                    "FROM efsa GROUP BY 1 ORDER BY unit_count DESC, "
                    "unit_code ASC",
                )
                if row[0] is not None
            ]
            top_parameters = [
                (str(row[0]), int(row[1]))
                for row in _fetch_all(
                    database,
                    'SELECT "paramCode.base.param" AS param_code, '
                    "COUNT(*) AS records FROM efsa GROUP BY 1 "
                    "ORDER BY records DESC, param_code ASC LIMIT 60",
                )
            ]
            top_codes = [code for code, _count in top_parameters]
            if top_codes:
                code_list_sql = ", ".join(_sql_literal(code) for code in top_codes)
                where_top = f'WHERE "paramCode.base.param" IN ({code_list_sql})'
                status_rows = _fetch_all(
                    database,
                    'SELECT "paramCode.base.param", "resType", COUNT(*) '
                    f"FROM efsa {where_top} GROUP BY 1,2",
                )
                unit_rows = _fetch_all(
                    database,
                    'SELECT "paramCode.base.param", "resUnit", COUNT(*) '
                    f"FROM efsa {where_top} GROUP BY 1,2",
                )
                month_rows = _fetch_all(
                    database,
                    'SELECT "paramCode.base.param", "sampM", COUNT(*) '
                    f"FROM efsa {where_top} GROUP BY 1,2",
                )
                food_status_rows = _fetch_all(
                    database,
                    'SELECT "paramCode.base.param", '
                    '"anMatCode.base.building", "resType", COUNT(*) '
                    f"FROM efsa {where_top} GROUP BY 1,2,3",
                )
            else:
                status_rows = []
                unit_rows = []
                month_rows = []
                food_status_rows = []

    status_by_param: dict[str, Counter[str]] = defaultdict(Counter)
    for code, status, count in status_rows:
        status_by_param[str(code)][str(status)] += int(count)
    units_by_param: dict[str, Counter[str]] = defaultdict(Counter)
    for code, unit, count in unit_rows:
        units_by_param[str(code)][str(unit)] += int(count)
    monthly_by_param: dict[str, list[int]] = defaultdict(lambda: [0] * 12)
    for code, month_raw, count in month_rows:
        month = int(month_raw)
        if not 1 <= month <= 12:
            raise CitizenBuildError(
                f"EFSA {kind} sampling month outside 1..12"
            )
        monthly_by_param[str(code)][month - 1] += int(count)
    food_status: dict[str, dict[str, Counter[str]]] = defaultdict(
        lambda: defaultdict(Counter)
    )
    food_totals: dict[str, Counter[str]] = defaultdict(Counter)
    for code, food, status, count in food_status_rows:
        code_text = str(code)
        food_text = str(food)
        status_text = str(status)
        food_status[code_text][food_text][status_text] += int(count)
        food_totals[code_text][food_text] += int(count)

    parameters_out: list[dict[str, Any]] = []
    for code, records in top_parameters:
        label = param_labels.get(code, code)
        entry: dict[str, Any] = {
            "id": code,
            "code": code,
            "label": label,
            "source_label": label,
            "records": int(records),
            "status_counts": {
                key: int(status_by_param[code][key])
                for key in sorted(status_by_param[code])
            },
            "units": [
                {
                    "code": unit,
                    "label": unit_labels.get(unit, unit),
                    "count": int(count),
                }
                for unit, count in sorted(
                    units_by_param[code].items(),
                    key=lambda item: (-item[1], item[0]),
                )
            ],
            "monthly": [
                int(value) for value in monthly_by_param[code]
            ],
            "food_categories": [
                {
                    "code": food,
                    "label": food_labels.get(food, food),
                    **(
                        {
                            "label_it": UI_FOOD_TRANSLATIONS[
                                food_labels.get(food, food)
                            ]
                        }
                        if food_labels.get(food, food)
                        in UI_FOOD_TRANSLATIONS
                        else {}
                    ),
                    "records": int(count),
                    "status_counts": {
                        key: int(status)
                        for key, status in sorted(
                            (
                                (status_key, status_value)
                                for status_key, status_value in
                                food_status[code][food].items()
                            )
                        )
                    },
                }
                for food, count in sorted(
                    food_totals[code].items(),
                    key=lambda item: (-item[1], item[0]),
                )[:12]
            ],
        }
        if label in UI_TRANSLATIONS:
            entry["label_it"] = UI_TRANSLATIONS[label]
        parameters_out.append(entry)

    total_units = [
        {
            "code": code,
            "label": unit_labels.get(code, code),
            "count": count,
        }
        for code, count in overall_units
    ]
    totals = {
        "records": int(total_records),
        "parameters_all": int(parameters_all),
        "food_codes_all": int(food_codes_all),
        "status_counts": {
            key: int(overall_status[key])
            for key in sorted(overall_status)
        },
        "monthly": [int(value) for value in overall_monthly],
        "unit_labels": sorted({item["label"] for item in total_units}),
        "units": total_units,
    }
    vocab_compact = _compact_vocab_provenance(vocab.get("provenance"))
    mapping = {
        "parameter_labels": (
            "vocab ssd2.param (lookup interno; non release-matched)"
        ),
        "food_labels": (
            "vocab foodex.terms MTX 12.0 (diritti non chiariti; non "
            "release-matched)"
        ),
        "units": "vocab ssd2.unit",
        "label_it": (
            "traduzioni UI curate per pochi nomi comuni; non identità "
            "chimica approvata"
        ),
        "vocab_schema_version": vocab.get("schema_version"),
        "vocab_sha256": vocab.get("sha256"),
        "vocab_provenance": vocab_compact,
    }
    quality = {
        "raw_rows": int(total_records),
        "parameters_all": int(parameters_all),
        "parameters_included": len(parameters_out),
        "food_codes_all": int(food_codes_all),
        "status_counts": totals["status_counts"],
        "period": "2024",
        "years": ["2024"],
        "units_count": len(total_units),
        "notes": [
            "Solo conteggi: resVal e resLOQ non sono proiettati né tracciati su "
            "una scala di concentrazione.",
            "Nessuna geografia di campionamento: origCountry è il paese di "
            "origine del prodotto, non un territorio italiano.",
            "Top 60 parametri per numero di record; top 12 alimenti per "
            "parametro.",
            "Etichette da vocabolario interno SSD2/FoodEx2 MTX 12.0 non "
            "release-matched; diritti FoodEx2 non chiariti, uso interno.",
            "Periodo 2024 soltanto: nessun andamento pluriennale.",
        ],
    }
    data_document = {
        "schema_version": 1,
        "dataset_id": dataset_id,
        "title": title,
        "period": "2024",
        "parameter_kind": parameter_kind,
        "unit_note": (
            "Unità come riportate dalla fonte (codici SSD2); solo conteggi, "
            "nessuna scala di concentrazione."
            if kind == "chemicals"
            else "Unità G061A (Milligram/kilogram) come riportata dalla "
            "fonte; solo conteggi, nessuna concentrazione."
        ),
        "status_labels": status_labels,
        "totals": totals,
        "parameters": parameters_out,
        "quality": quality,
        "mapping": mapping,
    }
    if kind == "chemicals":
        layer_label = "Contaminanti chimici negli alimenti — EFSA 2024"
        short_label = "Contaminanti EFSA"
        source_label = "EFSA / Ministero della Salute — OCC_CHEMMON2025_IT_2024"
        source_short = "EFSA · 2024"
        description = (
            "Dashboard non geografica dei risultati analitici EFSA 2024 sui "
            "contaminanti chimici negli alimenti in Italia: 81.576 record, "
            "297 contaminanti e 945 categorie alimentari FoodEx2. Mostra i "
            "primi 60 contaminanti per record con conteggi per stato, unità, "
            "mese e alimenti principali; nessuna concentrazione o geografia."
        )
        caveat = (
            "Solo conteggi di risultati analitici EFSA 2024: nessuna "
            "concentrazione, esposizione, rischio o conformità è derivata. "
            "Etichette di alimenti e contaminanti da vocabolari interni non "
            "verificati sulla release 2024; uso interno."
        )
        caveat_short = (
            "Conteggi EFSA 2024, nessuna concentrazione né geografia; "
            "etichette da vocabolario interno non verificato sulla release 2024."
        )
        dashboard = {
            "select_label": "Scegli il contaminante",
            "parameter_label": "Contaminante",
            "category_label": "Alimento (categoria FoodEx2)",
            "status_label": "Stato del risultato",
            "month_label": "Mese del campionamento",
            "metrics": [
                {"id": "records", "label": "Risultati riportati"},
                {
                    "id": "quantified",
                    "label": "Risultati quantificati (VAL)",
                },
                {
                    "id": "below_loq",
                    "label": "Sotto il limite di quantificazione (LOQ)",
                },
            ],
            "notes": quality["notes"],
        }
        layer_limitations = [
            "81.576 record, 297 contaminanti, 945 codici alimentari; mostrati i "
            "primi 60 contaminanti per record.",
            "resVal e resLOQ non sono proiettati: nessuna scala di "
            "concentrazione, nessuna stima di esposizione o rischio.",
            "Nessuna geografia di campionamento; origCountry è il paese di "
            "origine del prodotto.",
            "Etichette SSD2/FoodEx2 da vocabolario interno non release-matched; "
            "diritti FoodEx2 non chiariti; label_it solo testo UI.",
            "Periodo 2024 soltanto; nessun andamento pluriennale.",
            "Anteprima interna: pubblicazione ritenuta (withheld).",
        ]
        layer_provenance = [
            "EFSA / Ministero della Salute — OCC_CHEMMON2025_IT_2024.ZIP, "
            "membro OCC_CHEMMON2025_IT_2024.CSV: proiezione esplicita di "
            "paramCode.base.param, anMatCode.base.building, resType, resUnit, "
            "sampM.",
            "Conteggi aggregati per parametro/stato/unità/mese/alimento; "
            "nessun valore analitico numerico proiettato.",
            "Etichette da vocabolario locale EFSA SSD2 + FoodEx2 MTX 12.0; "
            "provenienza e hash registrati in mapping e fonti.",
        ]
        counts_meta = {
            "cibo_efsa_chimici_parameters": int(parameters_all),
            "cibo_efsa_chimici_records": int(total_records),
        }
        sources = [{
            "id": "cibo-contaminanti-efsa",
            "label": "EFSA / Ministero della Salute — Contaminanti chimici "
            "alimenti Italia 2024",
            "publisher": "EFSA / Ministero della Salute",
            "period": "2024",
            "dataset_id": dataset_id,
            "role": "food_dashboard",
            "license": "CC-BY-4.0",
        }]
        limitations_dynamic = [
            "EFSA contaminanti: solo conteggi, nessuna concentrazione né "
            "geografia; etichette da vocabolario interno SSD2/FoodEx2 MTX 12.0 "
            "non release-matched, diritti FoodEx2 non chiariti.",
        ]
    else:
        layer_label = "Residui di pesticidi negli alimenti — EFSA 2024"
        short_label = "Pesticidi EFSA"
        source_label = "Ministero della Salute / EFSA — Pesticidi alimenti Italia 2024"
        source_short = "EFSA · 2024"
        description = (
            "Dashboard non geografica dei risultati analitici EFSA 2024 sui "
            "residui di pesticidi negli alimenti in Italia: 937.309 record, "
            "651 parametri e 333 categorie alimentari FoodEx2. Mostra i primi "
            "60 parametri per record con conteggi per stato (VAL/LOQ), unità, "
            "mese e alimenti principali; nessuna concentrazione o geografia."
        )
        caveat = (
            "Solo conteggi di risultati analitici EFSA 2024; nessuna "
            "prevalenza, conformità, esposizione o rischio; etichette da "
            "vocabolari interni non verificati sulla release 2024; solo 2024."
        )
        caveat_short = (
            "Conteggi EFSA 2024, nessuna concentrazione né geografia; solo "
            "2024; etichette da vocabolario interno."
        )
        dashboard = {
            "select_label": "Scegli il pesticida",
            "parameter_label": "Pesticida",
            "category_label": "Alimento (categoria FoodEx2)",
            "status_label": "Stato del risultato",
            "month_label": "Mese del campionamento",
            "metrics": [
                {"id": "records", "label": "Risultati riportati"},
                {
                    "id": "quantified",
                    "label": "Risultati quantificati (VAL)",
                },
                {
                    "id": "below_loq",
                    "label": "Sotto il limite di quantificazione (LOQ)",
                },
            ],
            "notes": quality["notes"],
        }
        layer_limitations = [
            "937.309 record, 651 pesticidi, 333 codici alimentari; mostrati i "
            "primi 60 pesticidi per record.",
            "resVal e resLOQ non sono proiettati: nessuna scala di "
            "concentrazione, nessuna prevalenza o conformità.",
            "Nessuna geografia di campionamento; origCountry è il paese di "
            "origine del prodotto.",
            "Etichette SSD2/FoodEx2 da vocabolario interno non release-matched; "
            "diritti FoodEx2 non chiariti; label_it solo testo UI.",
            "Periodo 2024 soltanto: nessun andamento pluriennale.",
            "Anteprima interna: pubblicazione ritenuta (withheld).",
        ]
        layer_provenance = [
            "Ministero della Salute / EFSA — "
            "MOPER_ALL_DATA_SSD2_2024_IT.ZIP, membro "
            "MOPER_ALL_DATA_SSD2__2024_IT.CSV: proiezione esplicita di "
            "paramCode.base.param, anMatCode.base.building, resType, resUnit, "
            "sampM.",
            "Conteggi aggregati per parametro/stato/unità/mese/alimento; "
            "nessun valore analitico numerico proiettato.",
            "Etichette da vocabolario locale EFSA SSD2 + FoodEx2 MTX 12.0; "
            "provenienza e hash registrati in mapping e fonti.",
        ]
        counts_meta = {
            "cibo_efsa_pesticidi_parameters": int(parameters_all),
            "cibo_efsa_pesticidi_records": int(total_records),
        }
        sources = [{
            "id": "cibo-pesticidi-efsa",
            "label": "Ministero della Salute / EFSA — Pesticidi alimenti "
            "Italia 2024",
            "publisher": "Ministero della Salute / EFSA",
            "period": "2024",
            "dataset_id": dataset_id,
            "role": "food_dashboard",
            "license": "CC-BY-4.0",
        }]
        limitations_dynamic = [
            "EFSA pesticidi: solo conteggi, nessuna concentrazione né "
            "geografia; solo 2024; etichette da vocabolario interno "
            "SSD2/FoodEx2 MTX 12.0 non release-matched, diritti FoodEx2 non "
            "chiariti.",
        ]

    default_parameter = top_parameters[0][0] if top_parameters else ""
    layer = {
        "id": layer_id,
        "category": "cibo",
        "kind": "non_geo_dashboard",
        "available": True,
        "label": layer_label,
        "short_label": short_label,
        "description": description,
        "caveat": caveat,
        "caveat_short": caveat_short,
        "period": "2024",
        "period_label": "2024",
        "unit": "conteggi di risultati analitici (nessuna concentrazione mostrata)",
        "source": source_label,
        "source_short": source_short,
        "license": "CC-BY-4.0",
        "limitations": layer_limitations,
        "provenance": layer_provenance,
        "missing_requirements": [
            "Revisione umana dei diritti del vocabolario FoodEx2 e del "
            "release-match SSD2/FoodEx2.",
            "Nessuna geografia di campionamento acquisita.",
            "Nessuna approvazione di interpretazioni di conformità, esposizione "
            "o rischio.",
        ],
        "data_file": data_file,
        "dashboard": dashboard,
        "selectors": [{
            "id": "parameter",
            "type": "select",
            "options": [
                {
                    "value": item["id"],
                    "label": item.get("label_it", item["label"]),
                }
                for item in parameters_out
            ],
            "default": default_parameter,
        }],
        "quality": quality,
    }
    return {
        "files": {data_file: data_document},
        "layer": layer,
        "sources": sources,
        "counts": counts_meta,
        "limitations": limitations_dynamic,
    }


# ----------------------------------------------------------------------
# Full v2 environment projection
# ----------------------------------------------------------------------
def build_environment_projection(
    archive_root: str | Path,
    *,
    vocab_path: str | Path | None = None,
    municipalities_geojson: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Verify all pinned snapshots and build every v2 environment output."""
    archive = Path(archive_root)
    if not archive.is_dir():
        raise CitizenBuildError("archive root is missing or not a directory")
    verified = verify_all_snapshots(archive)
    vocab = load_vocab(vocab_path)

    preferred_temp = Path("/tmp/opencode")
    temp_parent = preferred_temp if preferred_temp.is_dir() else None
    with tempfile.TemporaryDirectory(
        prefix="edh-citizen-env-",
        dir=str(temp_parent) if temp_parent is not None else None,
    ) as temp_name:
        scratch_dir = Path(temp_name) / "scratch"
        scratch_dir.mkdir()
        results = [
            build_eea_air(verified, scratch_dir),
            build_fvg_air(verified, scratch_dir),
            build_puglia_air(verified, scratch_dir),
            build_mosaico(
                verified,
                scratch_dir,
                municipalities_geojson=municipalities_geojson,
            ),
            build_veneto_pfas(verified, scratch_dir),
            build_veneto_pesticides(verified, scratch_dir, kind="fiumi"),
            build_veneto_pesticides(verified, scratch_dir, kind="laghi"),
            build_fvg_water(verified, scratch_dir, kind="sotterranee"),
            build_fvg_water(verified, scratch_dir, kind="superficiali"),
            build_lombardia_water(verified, scratch_dir),
            build_puglia_drinking_water(verified, scratch_dir),
            build_efsa_dashboard(
                verified, scratch_dir, vocab, kind="chemicals"
            ),
            build_efsa_dashboard(
                verified, scratch_dir, vocab, kind="pesticides"
            ),
        ]

    files: dict[str, bytes] = {}
    layers: dict[str, dict[str, Any]] = {}
    sources: list[dict[str, Any]] = []
    counts: dict[str, Any] = {}
    limitations: list[str] = []
    for result in results:
        for name, document in result["files"].items():
            if name in files:
                raise CitizenBuildError(
                    f"environment projection wrote duplicate file {name!r}"
                )
            files[name] = canonical_json_bytes(document)
        layer = result["layer"]
        layer_id = layer["id"]
        if layer_id in layers:
            raise CitizenBuildError(
                f"environment projection wrote duplicate layer {layer_id!r}"
            )
        layers[layer_id] = layer
        sources.extend(result["sources"])
        counts.update(result["counts"])
        for limitation in result.get("limitations", []):
            if limitation not in limitations:
                limitations.append(limitation)

    vocab_compact = _compact_vocab_provenance(vocab.get("provenance"))
    if vocab.get("sha256") is not None:
        retrieved = [
            vocab_compact.get(section, {}).get("retrieved_at")
            for section in ("ssd2", "foodex")
            if isinstance(vocab_compact.get(section), Mapping)
        ]
        period = next((item for item in retrieved if item), None)
        sources.append({
            "id": "efsa-vocab",
            "label": "EFSA SSD2 + FoodEx2 MTX 12.0 (vocabolario interno)",
            "publisher": "EFSA / openefsa",
            "period": period,
            "dataset_id": None,
            "role": "vocabulary",
            "license": (
                "SSD2 CC BY 4.0; FoodEx2 diritti non dichiarati"
            ),
            "sha256": vocab["sha256"],
            "provenance": vocab_compact,
        })
        limitations.append(
            "EFSA: etichette da vocabolario interno SSD2/FoodEx2 MTX 12.0 "
            f"(sha256 {vocab['sha256']}), non release-matched; diritti "
            "FoodEx2 non chiariti, solo uso interno."
        )
    return {
        "files": files,
        "layers": layers,
        "sources": sources,
        "counts": counts,
        "limitations": limitations,
        "vocab": {
            "sha256": vocab.get("sha256"),
            "schema_version": vocab.get("schema_version"),
            "provenance": vocab_compact,
        },
    }
