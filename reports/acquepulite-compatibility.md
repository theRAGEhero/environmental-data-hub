# AcquePulite compatibility report

Inspected read-only on 26 December 2026 at commit
`8295e58b9aee05137cae8c88098d1eacfb4bf348`
(https://github.com/theRAGEhero/acquepulite, EUPL-1.2). Reference clone:
`/tmp/opencode/acquepulite-reference`. No AcquePulite code or repository files
were modified, and no code was copied verbatim into the hub.

## Compatibility summary

AcquePulite is a map-first river dashboard with useful discovery leads for
regional ARPA surface-water data. Its own README and `PLAN.md` explicitly
document coverage gaps, stale series and reproducibility problems. The hub
treats AcquePulite as an upstream reference only: official portals, licences
and downloads were independently verified where possible, with raw bytes and
manifests kept outside Git.

## Sources and integrations found

| Source | Access mechanism | Licence claim in repo | Independent check 2026-12-26 |
|---|---|---|---|
| ARPA Lombardia Socrata view `ixjj-e763` | Socrata resource CSV/JSON | CC0 1.0 | Metadata API `licenseId=CC0_10`; 226,346 rows; dates 2016-01-07 to 2016-12-29; acquired (`arpa-lombardia-acque-superficiali`) |
| ARPA Veneto LIMeco CSV | Direct CSV download | CC BY 4.0 | Dataset page states CC BY 4.0; 958,202-byte CSV; acquired (`arpa-veneto-limeco`) |
| ARPA Lazio river status 2021–2023 | CKAN CSV and datastore API | CC BY 4.0 | CKAN `package_show` returns `license_id=cc-by`, issued 2026-01-14; CSV 10,198 bytes; acquired (`arpa-lazio-fiumi-2021-2023`) |
| ARPA Piemonte Po basin classification | ArcGIS REST layer `MapServer/2` | ARPA attribution; see service metadata | Layer and GeoJSON query return 596 features; explicit open licence not stated; catalogued as documented pending licence review |
| ARPA FVG classification tables | Official HTML tables | CC BY 4.0 | Official page reachable; HTML scraping not implemented; structured FVG air, water, bathing, sediment and waste datasets acquired via the regional Socrata portal on 2026-12-27 (`catalog/datasets/socrata-regional.yaml`) |
| ARPAE Emilia-Romagna surface water | CKAN/CSV/Google Sheets export, local adapter files | CC BY 4.0 | Cited dataset URL returns **404**; local files absent from clone; stale snapshot noted upstream |
| ARPAT Toscana Arno/Serchio/Ombrone/Toscana Nord | Four direct CSVs | CC BY 4.0 | All four cited CSV URLs return **404** |
| WISE WFD 2022 status + hydrography | ArcGIS REST layers `MapServer/2` and `/16` | EEA standard re-use / CC BY 4.0 | EEA discomap hosts return **403** from this environment; repo has 3.4 MB status snapshot and a hydrography manifest whose GeoJSON is missing |
| EEA Industrial Emissions / IED | Portal SPA; Playwright blob capture or manual download | EEA standard re-use (CC BY 4.0) | EEA portal/SDI/discodata endpoints return **503**; no dataset snapshot in repo; OSM fallback is not an official facility register |
| OpenStreetMap Overpass/Nominatim/API | On-demand external queries | ODbL 1.0 | External enrichment only; not official monitoring or emissions data |
| Wikidata / Wikipedia | External REST/SPARQL/summary APIs | Wikidata CC0; Wikipedia CC BY-SA | On-demand context with conservative matching; not monitoring data |

## Existing snapshots and download endpoints

- `backend/data/regional/wise-wfd-2022-it-status.json` (~3.4 MB): WISE WFD
  2022 Italian status records; upstream endpoint currently 403.
- `backend/data/regional/arpa-lazio-fiumi-2021-2023.csv` (~12 KB): versioned
  fallback copy of official ARPA Lazio CSV.
- `backend/data/regional/nuts-2024-it-regions.geojson` (~40 KB): NUTS 2024
  regions for regional assignment.
- `backend/data/hydrography/manifest.json`: records WISE WFD 2022 line layer
  version `2022-v1.7-2024-07` and SHA-256, but the referenced GeoJSON is not in
  the clone.
- ARPAE local CSVs are referenced by the adapter but absent; ARPAE download
  script `scripts/fetch_arpae.ps1` is not present.
- No `backend/data/eea/` snapshot is committed; EEA industrial download requires
  a browser-driven blob capture (`backend/scripts/downloadEeaDataset.js`).
- Endpoint patterns worth reusing: ArcGIS REST `query?...&f=geojson`, CKAN
  `package_show` / resource CSV fallback, Socrata resource CSV with explicit
  limit, and direct CSV with BOM/delimiter handling. The hub preserves these
  mechanisms in generic acquisition/profiling code rather than copying adapters.

## Existing transformations and methodological findings

- `wfdClassification.js` normalises Italian ecological/chemical status labels,
  applies one-out-all-out combination and chemical constraints, and assigns
  screening scores. `wiseNational.js` matches WISE status to river geometry by
  water-body code and NUTS region.
- Adapters map source-specific fields/statuses into a common river output.
  Regional adapters currently **replace** the WISE national baseline instead of
  enriching it, reducing displayed coverage (README: 1,214 of 3,208 water
  bodies; Toscana 11 of 831; Lombardia 18 of 551).
- Historical measurement series are not comparable with WFD classifications:
  Lombardia ends 2016, ARPAE ends 2019, while classifications span 2014–2025
  and are not visibly distinguished. LIMeco is a nutrient/oxygen indicator,
  not complete WFD ecological status.
- Lazio uses a live CKAN/CSV first and a versioned fallback snapshot during
  outages; its assessment is provisional 2021–2023.
- README notes pollutant screening thresholds are not yet traced to a legal
  instrument and mix regulatory regimes; 267 water bodies are unclassified and
  270 of 478 stations could not be tied reliably to river lines.
- Frontend tests are absent; EEA industrial requires manual/browser download;
  several adapters fetch live during startup (PLAN.md notes seven of nine).
- Broken/stale endpoints as of 2026-12-26: ARPAT and ARPAE 404; EEA discomap
  403; EEA portal/SDI/discodata 503.

## Machine-readable imports

- `catalog/registries/acquepulite-sources.yaml`: sources, checks, registry and
  status notes.
- `catalog/datasets/expanded.yaml`: independent catalogue entries for acquired
  or verified leads (`arpa-lombardia-acque-superficiali`, `arpa-veneto-limeco`,
  `arpa-lazio-fiumi-2021-2023`, `arpa-piemonte-classificazione-acqua`).
- `catalog/datasets/regional.yaml` and `catalog/datasets/socrata-regional.yaml`:
  further official ARPA Veneto/Lazio and ARPA FVG/Lombardia acquisitions.
- `reports/source-inventory.md` and `catalog/registries/source-inventory.yaml`:
  bounded probe status for every catalogue entry.
- `reports/regional-coverage.md` and
  `catalog/registries/italian-regional-coverage.yaml`: structured regional
  coverage matrix.
