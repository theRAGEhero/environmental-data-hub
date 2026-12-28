#!/usr/bin/env python3
"""Build the Italian regional environmental coverage matrix.

Reads AcquePulite-derived agency leads, independently probes each portal in a
bounded way, and writes machine-readable YAML + a Markdown summary. A cell does
not claim a regional dataset exists unless a source was independently verified
or acquired; national-only coverage is labelled separately.
"""
from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from typing import Any

import requests
import yaml

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "catalog/registries/acquepulite-sources.yaml"
OUT_YAML = ROOT / "catalog/registries/italian-regional-coverage.yaml"
OUT_MD = ROOT / "reports/regional-coverage.md"

DOMAINS = [
    "air_quality",
    "rivers_lakes",
    "groundwater",
    "drinking_water",
    "soil_contamination",
    "industrial_emissions",
    "wastewater",
    "pfas",
    "pesticides",
    "contaminated_sites",
]

DEFAULTS = {
    "air_quality": {"status": "national_source_only", "refs": ["eea-air-quality-it-2024-01"]},
    "groundwater": {"status": "not_assessed", "refs": []},
    "drinking_water": {
        "status": "blocked_or_unverified_national",
        "refs": ["wise-drinking-water-legacy-it", "wise-drinking-water-recast-it"],
    },
    "soil_contamination": {"status": "national_source_only", "refs": ["ispra-mosaico"]},
    "industrial_emissions": {"status": "blocked_national_source", "refs": ["eea-industrial-reporting"]},
    "wastewater": {"status": "not_assessed", "refs": []},
    "pfas": {"status": "not_assessed", "refs": []},
    "pesticides": {"status": "not_assessed", "refs": []},
    "contaminated_sites": {"status": "national_source_only", "refs": ["ispra-mosaico"]},
}

ACQUIRED = {
    "TRN": {
        "air_quality": {
            "status": "acquired_measurements",
            "refs": ["appa-trento-qualita-aria-last"],
            "notes": "Rolling latest-bulletin CSV snapshot; not a historical archive.",
        },
    },
    "TOS": {
        "air_quality": {
            "status": "acquired_measurements",
            "refs": ["arpa-toscana-qualita-aria-2025-02", "arpa-toscana-qualita-aria-2025-03",
                     "arpa-toscana-qualita-aria-2025-04", "arpa-toscana-qualita-aria-2025-05",
                     "arpa-toscana-qualita-aria-2025-06"],
            "notes": "Five monthly 2025 air-quality files from dati.toscana.it; ARPAT-hosted water CSVs still resolve to HTTP 404.",
        },
    },
    "LOM": {
        "drinking_water": {
            "status": "acquired_measurements",
            "refs": ["arpa-lombardia-acque-potabili-campionamenti"],
            "notes": "Regional drinking-water control sampling summary (23,648 rows); not raw analytical results for all parameters.",
        },
        "groundwater": {
            "status": "acquired_measurements",
            "refs": ["arpa-lombardia-acque-sotterranee-qualita-2013",
                     "arpa-lombardia-acque-sotterranee-analitico"],
            "notes": "Historical 2013 analytical values and long-format groundwater analytical data; not current status.",
        },
        "industrial_emissions": {
            "status": "acquired_facility_register",
            "refs": ["arpa-lombardia-catasto-impianti-rifiuti"],
            "notes": "Georeferenced waste-facility register; not emission measurements.",
        },
    },
    "FVG": {
        "air_quality": {
            "status": "acquired_measurements",
            "refs": ["arpa-fvg-aria-no2", "arpa-fvg-aria-pm10"],
            "notes": "NO2 maximum hourly averages and PM10 daily averages; other pollutants not yet acquired.",
        },
        "rivers_lakes": {
            "status": "acquired_measurements",
            "refs": ["arpa-fvg-acque-superficiali-interne"],
            "notes": "Inland surface-water classification monitoring data; plus bathing-water and sediment datasets outside this cell taxonomy.",
        },
        "groundwater": {
            "status": "acquired_measurements",
            "refs": ["arpa-fvg-acque-sotterranee"],
            "notes": "Groundwater classification monitoring data in long format.",
        },
        "industrial_emissions": {
            "status": "acquired_facility_register",
            "refs": ["fvg-impianti-trattamento-rifiuti-2020"],
            "notes": "2020 active waste-treatment facility census; not emission measurements.",
        },
    },
    "VEN": {
        "rivers_lakes": {
            "status": "acquired_classification_and_measurements",
            "refs": ["arpa-veneto-limeco", "arpa-veneto-fiumi-pesticidi", "arpa-veneto-laghi-pesticidi"],
            "notes": "LIMeco indicator plus 2010–2025 river and lake pesticide series; LIMeco is not full ecological status.",
        },
        "groundwater": {
            "status": "acquired_classification",
            "refs": ["arpa-veneto-acque-sotterranee-qualita-chimica-2025"],
            "notes": "2025 chemical-quality release; preserve ARPAV classes and exceedance parameters.",
        },
        "wastewater": {
            "status": "acquired_wastewater_register",
            "refs": ["arpa-veneto-depuratori-acque-reflue-urbane"],
            "notes": "January 2024 public treatment-plant register under CC BY 3.0; not treatment performance.",
        },
        "pfas": {
            "status": "acquired_measurements",
            "refs": ["arpa-veneto-pfas-acque-prelevate"],
            "notes": "2013–2026 water-sample PFAS ODS; mixed matrices, compounds, units and qualifiers.",
        },
        "pesticides": {
            "status": "acquired_measurements",
            "refs": ["arpa-veneto-fiumi-pesticidi", "arpa-veneto-laghi-pesticidi"],
            "notes": "River/lake pesticide series 2010–2025; river file includes 47,151 all-empty rows.",
        },
    },
    "PUG": {
        "air_quality": {
            "status": "acquired_measurements",
            "refs": [f"arpa-puglia-qualita-aria-2023-{month:02d}" for month in range(1, 13)],
            "notes": "Twelve monthly 2023 air-quality files; duplicate rows retained and documented.",
        },
        "drinking_water": {
            "status": "acquired_measurements",
            "refs": ["arpa-puglia-acque-potabili-2023", "arpa-puglia-acque-potabili-2024",
                     "arpa-puglia-acque-potabili-2025"],
            "notes": "2023 analytical results plus 2024–2025 control/compliance records; other Puglia domains not acquired.",
        },
    },
    "LAZ": {
        "air_quality": {
            "status": "acquired_station_metadata",
            "refs": ["arpa-lazio-rete-monitoraggio-aria-2024"],
            "notes": "54-station registry only; no pollutant concentration time series acquired.",
        },
        "rivers_lakes": {
            "status": "acquired_classification",
            "refs": ["arpa-lazio-fiumi-2021-2023", "arpa-lazio-laghi-2021-2023",
                     "arpa-lazio-marino-costieri-2021-2023", "arpa-lazio-acque-transizione-2021-2023"],
            "notes": "Provisional 2021–2023 WFD river, lake, coastal and transitional classifications.",
        },
        "groundwater": {
            "status": "acquired_classification",
            "refs": ["arpa-lazio-acque-sotterranee-2021-2023"],
            "notes": "Provisional 2021–2023 groundwater chemical status; 209 rows incl. 13 all-null rows, labels include ND.",
        },
        "drinking_water": {
            "status": "acquired_measurements",
            "refs": ["arpa-lazio-radioattivita-acque-potabili-2024"],
            "notes": "2024 radioactivity in drinking water; Latin-1 profiling fallback and qualifier fields require review.",
        },
    },
}


def probe(url: str) -> dict[str, Any]:
    headers = {"User-Agent": "EnvironmentalDataHub/0.1 (regional portal probe)",
               "Accept-Encoding": "identity"}
    result: dict[str, Any] = {"url": url}
    for attempt in range(2):
        try:
            with requests.get(url, headers=headers, timeout=(5, 12), stream=True,
                              allow_redirects=True) as response:
                result.update({"status": response.status_code, "final_url": response.url})
                if response.status_code in {403, 503} and attempt == 0:
                    time.sleep(1)
                    continue
                result["outcome"] = "reachable" if response.status_code < 400 else f"http_{response.status_code}"
                return result
        except requests.RequestException as error:
            result["error"] = f"{type(error).__name__}: {str(error)[:180]}"
            if attempt == 0:
                time.sleep(1)
    result.setdefault("outcome", "request_failed")
    return result


def main() -> None:
    data = yaml.safe_load(SOURCES.read_text(encoding="utf-8"))
    agencies = data["arpa_agencies"]
    urls = [entry["portal"] for entry in agencies]
    with ThreadPoolExecutor(max_workers=8) as pool:
        probes = list(pool.map(probe, urls))
    rows = []
    for agency, portal_probe in zip(agencies, probes, strict=True):
        domains = {domain: dict(value) for domain, value in DEFAULTS.items()}
        domains["rivers_lakes"] = {
            "status": agency["water_status"],
            "refs": [agency["water_ref"]] if agency.get("water_ref") else [],
            "notes": agency.get("notes"),
        }
        for domain, override in ACQUIRED.get(agency["code"], {}).items():
            domains[domain] = dict(override)
        rows.append({
            "code": agency["code"],
            "name": agency["name"],
            "type": "autonomous_province" if agency["code"] in {"BOZ", "TRN"} else "region",
            "agency": agency["agency"],
            "portal": agency["portal"],
            "portal_probe": portal_probe,
            "domains": {domain: domains[domain] for domain in DOMAINS},
        })
    payload = {
        "generated_on": date.today().isoformat(),
        "scope": "20 Italian regions plus the autonomous provinces of Bolzano/Bozen and Trento",
        "method": "Independent bounded portal probes plus AcquePulite discovery leads; no regional dataset is claimed acquired/verified unless it appears in the catalogue and snapshot inventory.",
        "domain_order": DOMAINS,
        "status_definitions": {
            "acquired_classification": "Official regional classification table acquired and profiled.",
            "acquired_classification_and_measurements": "Official regional classification and/or analytical measurements acquired and profiled.",
            "acquired_measurements": "Official regional analytical measurements acquired and profiled; scope and qualifiers require review.",
            "acquired_station_metadata": "Official regional air-monitoring station metadata acquired and profiled; not pollutant measurements.",
            "acquired_wastewater_register": "Official regional treatment-plant register acquired and profiled; not treatment performance.",
            "acquired_facility_register": "Official regional facility register acquired and profiled; not emissions or performance measurements.",
            "acquired_historical_measurements": "Official historical analytical series acquired and profiled; not current monitoring.",
            "verified_endpoint_license_unresolved": "Official endpoint independently verified but reuse licence unresolved; not acquired.",
            "reachable_official_html_tables": "Official tables page reachable; structured extraction/acquisition not implemented.",
            "blocked_source_url_404": "Discovery lead URL returned HTTP 404; needs updated official endpoint.",
            "lead_only": "AcquePulite or checklist lead only; exact endpoint not independently verified.",
            "national_source_only": "A national dataset is acquired/verified, but region-specific coverage is not assessed here.",
            "blocked_national_source": "National source exists but is inaccessible from this environment; regional sources not assessed.",
            "blocked_or_unverified_national": "National drinking-water lead blocked or unverified; regional sources not assessed.",
            "not_assessed": "Not systematically assessed in this pass.",
        },
        "entities": rows,
    }
    OUT_YAML.write_text(yaml.safe_dump(payload, sort_keys=False, allow_unicode=True), encoding="utf-8")

    lines = [
        "# Italian regional environmental coverage matrix",
        "",
        f"Generated {payload['generated_on']} by `scripts/regional_matrix.py`.",
        "This is a coverage/status matrix, not a claim of complete regional source",
        "availability. National-only cells are explicitly distinguished from",
        "acquired regional sources.",
        "",
        "## Domain status by region / autonomous province",
        "",
        "| Entity | Portal probe | " + " | ".join(DOMAINS) + " |",
        "|---|---|" + "---|" * len(DOMAINS),
    ]
    for row in rows:
        probe_result = row["portal_probe"]
        probe_label = probe_result.get("status") or probe_result.get("outcome", "")
        cells = [row["domains"][domain]["status"] for domain in DOMAINS]
        lines.append(f"| {row['name']} | {probe_label} | " + " | ".join(cells) + " |")
    lines.extend([
        "",
        "## Regional water leads and evidence",
        "",
        "| Entity | Agency | Rivers/lakes status | Portal | Ref | Notes |",
        "|---|---|---|---|---|---|",
    ])
    for row in rows:
        water = row["domains"]["rivers_lakes"]
        lines.append(
            f"| {row['name']} | {row['agency']} | {water['status']} | {row['portal']} | "
            f"{', '.join(water['refs']) or '-'} | {water.get('notes') or ''} |"
        )
    lines.extend([
        "",
        "## Acquired or verified regional sources",
        "",
        "| Entity | Domain | Status | Dataset refs | Notes |",
        "|---|---|---|---|---|",
    ])
    for row in rows:
        for domain in DOMAINS:
            cell = row["domains"][domain]
            if not cell["status"].startswith("acquired_") and cell["status"] != "verified_endpoint_license_unresolved":
                continue
            lines.append(
                f"| {row['name']} | {domain} | {cell['status']} | "
                f"{', '.join(cell.get('refs', [])) or '-'} | {cell.get('notes') or ''} |"
            )
    lines.extend([
        "",
        "## National context cells",
        "",
        "- `air_quality`: national bounded EEA E1a extract plus GRINS derived daily statistics 2013–2023; regional measurements include FVG NO2/PM10, Puglia 2023 monthly files, Toscana 2025 monthly files and an APPA Trentino rolling bulletin; Lazio has station metadata only.",
        "- `contaminated_sites` / `soil_contamination`: national ISPRA MOSAICO remediation-procedure layer acquired; procedures are not confirmed contamination and territorial coverage is non-homogeneous.",
        "- `industrial_emissions`: EEA industrial reporting is documented but EEA endpoints returned 403/503; regional sources are waste-facility registers only, not facility emission measurements. ISPRA POL/GHG inventories are national aggregates.",
        "- `drinking_water`: legacy WISE drinking-water endpoint returned 503 and recast Italian reporting is unverified; Puglia 2023–2025 controls, Lombardia control sampling summary and Lazio 2024 radioactivity measurements are acquired; other regions are not assessed.",
        "- `groundwater`, `wastewater`, `pfas`, `pesticides`: only regional sources listed above are acquired; other regions remain not assessed in this pass.",
    ])
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
