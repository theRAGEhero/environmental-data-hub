#!/usr/bin/env python3
"""Bounded, deterministic probe of every catalogue entry's official landing page.

This does not download datasets. It verifies HTTP reachability, captures a bounded
set of links and licence hints, and writes a machine-readable inventory plus a
compact Markdown status table. Failures and missing candidate URLs remain explicit.
"""
from __future__ import annotations

import html
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlsplit

import requests
import yaml

from edh.catalog import load_catalogue

ROOT = Path(__file__).resolve().parents[1]
CATALOGUE = ROOT / "catalog/datasets"
INVENTORY_YAML = ROOT / "catalog/registries/source-inventory.yaml"
INVENTORY_MD = ROOT / "reports/source-inventory.md"

# Official or official-portal candidates for discovery leads without a URL in the catalogue.
# A candidate is only recorded as a verified landing page when the probe succeeds.
CANDIDATES: dict[str, str] = {
    "eea-air-quality-portal": "https://www.eea.europa.eu/en/datahub/datahubitem-view/778ef9f5-6293-4846-badd-56a29c70880d",
    "wise-wfd": "https://water.europa.eu/freshwater/europe-freshwater/water-framework-directive",
    "wise-bathing-water": "https://water.europa.eu/freshwater/europe-freshwater/bathing-water-directive",
    "eea-urban-wastewater": "https://water.europa.eu/freshwater/europe-freshwater/urban-waste-water-treatment-directive",
    "eea-contaminated-sites": "https://www.eea.europa.eu/en/topics/in-depth/contaminated-sites",
    "ispra-sintai": "https://www.sintai.isprambiente.it/",
    "ispra-sin": "https://www.isprambiente.gov.it/it/attivita/suolo-e-territorio/siti-contaminati",
    "ispra-atmospheric-inventory": "https://www.sinanet.isprambiente.it/it/sia-ispra/inventaria",
    "ispra-environmental-indicators": "https://annuario.isprambiente.it/",
    "ispra-waste-registry": "https://www.catasto-rifiuti.isprambiente.it/",
    "snpa-soil-consumption": "https://www.snpa.it/",
    "ispra-land-cover": "https://www.isprambiente.gov.it/it/attivita/cartografia-e-informazione-geografica",
    "ispra-pesticides-in-water": "https://www.isprambiente.gov.it/it/attivita/acqua",
    "ispra-national-environmental-information": "https://www.sinanet.isprambiente.it/",
    "ispra-geographic-services": "https://catalogosgi.isprambiente.it/",
    "cams-european-air-quality-reanalyses": "https://ads.atmosphere.copernicus.eu/datasets/cams-european-air-quality-reanalyses?tab=overview",
    "cams-european-air-quality-forecasts": "https://ads.atmosphere.copernicus.eu/datasets/cams-european-air-quality-forecasts?tab=overview",
    "sentinel-5p-atmosphere": "https://dataspace.copernicus.eu/explore-data/data-collections/sentinel-data/sentinel-5p",
    "copernicus-corine": "https://land.copernicus.eu/en/products/corine-land-cover",
    "copernicus-urban-atlas": "https://land.copernicus.eu/en/products/urban-atlas",
    "copernicus-high-resolution-layers": "https://land.copernicus.eu/en/products/high-resolution-layer-imperviousness",
    "copernicus-imperviousness": "https://land.copernicus.eu/en/products/high-resolution-layer-imperviousness",
    "jrc-lucas-soil": "https://esdac.jrc.ec.europa.eu/content/lucas-soil",
    "jrc-lucas-topsoil": "https://esdac.jrc.ec.europa.eu/content/lucas-topsoil",
    "jrc-esdac": "https://esdac.jrc.ec.europa.eu/",
    "jrc-heavy-metals-soil": "https://esdac.jrc.ec.europa.eu/content/heavy-metals-soils",
    "ec-nitrate-vulnerable-zones": "https://environment.ec.europa.eu/topics/water/nitrates_en",
    "efsa-pesticides-eu": "https://zenodo.org/communities/efsa-kj/",
    "efsa-chemical-contaminants": "https://www.efsa.europa.eu/en/data/data-standards",
    "efsa-heavy-metals": "https://www.efsa.europa.eu/en/data/data-standards",
    "health-drinking-water": "https://www.salute.gov.it/portale/acquaDestinataConsumoUmano/homeAcquaDestinataConsumoUmano.jsp",
    "health-bathing-water": "https://www.salute.gov.it/portale/acqua/homeAcqua.jsp",
    "health-recalls": "https://www.salute.gov.it/portale/controlli/homeControlli.jsp",
    "openaq-observations": "https://openaq.org/",
    "inemar-emissions": "https://www.inemar.eu/",
    "istat-boundaries": "https://www.istat.it/it/archivio/222527",
    "official-hydrography": "https://sgi.isprambiente.it/",
    "iss-antea": "https://www.iss.it/",
    "grins-aqclim": "https://www.snpambiente.it/",
}

LINK_RE = re.compile(
    r"""(?:href|src)\s*=\s*["']([^"'<>]{1,500})["']""", re.I
)
LICENSE_RE = re.compile(
    r"(?:creative commons|CC[ -]?BY|CC0|licen[cs]e|licenza|re-use|riutilizzo)", re.I
)
INTERESTING = re.compile(
    r"(?:download|\.csv|\.zip|\.xlsx?|\.json|\.geojson|\.parquet|\.wfs|\.wms|"
    r"arcgis|/api/|api\.|opendata|open-data|dati\.|dataset|geoportale|csw)",
    re.I,
)
TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.I | re.S)


def clean_text(value: str, limit: int = 180) -> str:
    value = html.unescape(re.sub(r"<[^>]+>", " ", value))
    return " ".join(value.split())[:limit]


def probe(url: str, attempts: int = 2) -> dict[str, Any]:
    result: dict[str, Any] = {"url": url, "attempts": 0}
    headers = {"User-Agent": "EnvironmentalDataHub/0.1 (catalogue source probe)",
               "Accept-Encoding": "identity"}
    for attempt in range(attempts):
        result["attempts"] = attempt + 1
        try:
            with requests.get(url, headers=headers, timeout=(5, 12), stream=True,
                              allow_redirects=True) as response:
                result.update({
                    "status": response.status_code,
                    "final_url": response.url,
                    "content_type": response.headers.get("Content-Type"),
                    "content_length": response.headers.get("Content-Length"),
                })
                if response.status_code in {403, 503} and attempt + 1 < attempts:
                    time.sleep(1)
                    continue
                if response.status_code >= 400:
                    result["outcome"] = f"http_{response.status_code}"
                    return result
                body = b""
                for chunk in response.iter_content(64 * 1024):
                    body += chunk
                    if len(body) >= 700_000:
                        break
                text = body.decode(response.encoding or "utf-8", errors="replace")
                title_match = TITLE_RE.search(text)
                result["title"] = clean_text(title_match.group(1)) if title_match else None
                links = []
                seen = set()
                for href in LINK_RE.findall(text):
                    href = html.unescape(href).strip()
                    if href.startswith(("#", "javascript:", "mailto:", "data:")):
                        continue
                    absolute = urljoin(response.url, href)
                    if urlsplit(absolute).scheme not in {"http", "https"}:
                        continue
                    if absolute in seen:
                        continue
                    if INTERESTING.search(absolute):
                        seen.add(absolute)
                        links.append(absolute[:500])
                    if len(links) >= 10:
                        break
                licenses = []
                for snippet in LICENSE_RE.finditer(text):
                    start = max(0, snippet.start() - 100)
                    end = min(len(text), snippet.end() + 180)
                    candidate = clean_text(text[start:end])
                    if candidate and candidate not in licenses:
                        licenses.append(candidate)
                    if len(licenses) >= 3:
                        break
                result["links"] = links
                result["license_hints"] = licenses
                result["bytes_inspected"] = len(body)
                result["outcome"] = "reachable"
                return result
        except requests.RequestException as error:
            result["error"] = f"{type(error).__name__}: {str(error)[:220]}"
            if attempt + 1 < attempts:
                time.sleep(1)
    result.setdefault("outcome", "request_failed")
    return result


def main() -> None:
    catalogue = load_catalogue(CATALOGUE)
    base_entries = []
    for dataset_id, dataset in catalogue.items():
        candidate = dataset.landing_page or CANDIDATES.get(dataset_id)
        base_entries.append({
            "id": dataset_id,
            "name": dataset.name,
            "publisher": dataset.publisher,
            "domain": dataset.domain,
            "catalogue_access_status": dataset.access_status,
            "catalogue_license": dataset.license,
            "landing_page": dataset.landing_page,
            "probe_candidate": candidate,
            "candidate_source": "catalogue" if dataset.landing_page else
                               ("manual_candidate" if candidate else None),
        })
    urls = [entry["probe_candidate"] for entry in base_entries if entry["probe_candidate"]]
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = iter(pool.map(probe, urls))
        for entry in base_entries:
            if entry["probe_candidate"]:
                entry["probe"] = next(results)
                entry["checked_on"] = date.today().isoformat()
            else:
                entry["probe"] = {
                    "outcome": "no_verified_candidate_url",
                    "note": "Discovery lead has no catalogued URL and no verified official page was resolved in this bounded pass.",
                }
            print(entry["id"], entry["probe"].get("outcome"),
                  entry["probe"].get("status"), entry["probe"].get("url", "")[:90])
    entries = base_entries

    payload = {
        "generated_on": date.today().isoformat(),
        "method": "Bounded GET probe of catalogued or candidate official landing pages; max 1.5 MB body inspected; no dataset download; at most 2 attempts for 403/503.",
        "total_catalogue_entries": len(entries),
        "entries": entries,
    }
    INVENTORY_YAML.write_text(yaml.safe_dump(payload, sort_keys=False, allow_unicode=True),
                              encoding="utf-8")

    lines = [
        "# Source inventory",
        "",
        f"Generated {payload['generated_on']} by `scripts/source_inventory.py`.",
        "",
        "This is a bounded HTTP landing-page probe, not a claim that every linked file is",
        "accessible, complete or reusable. `reachable` means a page answered without HTTP",
        "error within the probe budget. Exact acquisition results are in `reports/phase1-status.md`",
        "and `edh status`; unresolved entries remain explicit.",
        "",
        "| Dataset | Domain | Catalogue route | Probe outcome | HTTP | Verified/candidate page |",
        "|---|---|---|---|---:|---|",
    ]
    for entry in entries:
        probe_result = entry["probe"]
        page = probe_result.get("final_url") or entry.get("probe_candidate") or ""
        lines.append(
            f"| `{entry['id']}` | {entry['domain']} | {entry['catalogue_access_status']} | "
            f"{probe_result.get('outcome')} | {probe_result.get('status', '')} | {page} |"
        )
    counts: dict[str, int] = {}
    for entry in entries:
        outcome = entry["probe"].get("outcome", "unknown")
        counts[outcome] = counts.get(outcome, 0) + 1
    lines.extend(["", "## Outcome counts", ""])
    for outcome, count in sorted(counts.items()):
        lines.append(f"- `{outcome}`: {count}")
    INVENTORY_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
