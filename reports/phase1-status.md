# Phase 1 status — systematic expansion, 26–28 December 2026

Phase 1 remains in progress. The infrastructure works end to end across
fifty-two real distributions in six domains (air, cross-domain, food,
industrial, soil and water). The catalogue now includes independent source
verification, an AcquePulite compatibility review, a source inventory covering
every catalogue entry, a regional coverage matrix and a Socrata integrity
audit.

## Measured status

| Metric | Measured result |
|---|---:|
| Catalogue entries | 98 |
| Distinct publisher labels in catalogue | 25 |
| Distributions with verified response headers | 48 |
| Distributions with verified filtered API | 3 |
| Distributions with verified WFS layer | 1 |
| Other entries with documented access routes | 4 |
| Unverified discovery leads | 42 |
| Datasets acquired | 52 |
| Datasets profiled | 51 |
| Datasets partially profiled (ISTAT geometry companions) | 1 |
| Acquired domains | air, cross-domain, food, industrial, soil, water |
| Raw snapshot bytes (54 snapshots, verified SHA-256) | 1,972,823,903 |
| Local storage reported by `edh status` | 1,974,142,812 bytes |
| Automated tests | 22 passed |
| Methodology review requests awaiting human review | 13 |

## Consolidation and verification

- **EFSA `resVal` discrepancy resolved.** Direct DuckDB queries against the raw
  ZIP member give **4,530 populated `resVal` cells** (4,527 `VAL` + 3 `LOQ`);
  non-null and non-empty counts both equal 4,530. The earlier figure 530 was a
  transcription/truncation error. `resValRec` remains populated in 156,350 rows.
- **Integrity:** all fifty-four raw snapshots in external storage match their
  manifest SHA-256 and byte size. Repeat downloads of ARPA Lazio lakes, ARPA
  Veneto PFAS ODS and selected Socrata resources reused their single snapshots
  without adding copies. Earlier EFSA, EEA and MOSAICO reproductions are
  recorded below and in external logs. National-batch downloads verified
  publisher MD5 for Zenodo GRINS/EFSA files where supplied; ISTAT ZIP was
  retained raw with DBF attribute tables profiled and geometry companions
  preserved but not geometrically profiled.
- **Tests:** `python -m pytest -q` passes 22 tests, including bounded transfers,
  quarantine, logical deduplication, GeoJSON profiling, ODS and XLSX
  spreadsheet profiling, DBF attribute profiling, custom CSV preamble
  profiling, range-GET preflight, legacy Latin-1 CSV fallback, registry
  consistency and the opt-in `etag_policy` for Socrata weak GET ETags.
- **Profiler/connector changes this pass:** added `preflight_mode: range_get`
  for servers that reject HEAD but answer bounded ranges; added `csv_profile`
  preamble/delimiter options; added DBF attribute-table profiling; improved
  XLSX profiling to select the first non-index data worksheet and record all
  worksheet names; added XLSX/ODS members inside ZIP archives; added
  all-null-row counting, Latin-1 CSV fallback and `xls` acquisition signature
  recognition (legacy XLS profiling remains unsupported). Raw snapshots remain
  byte-for-byte unchanged.
- **Failed runs retained:** six failed local operations remain logged: the
  earlier validation/ETag/no-snapshot failures plus two profiling attempts for
  the legacy-encoded ARPA Lazio radioactivity file before the Latin-1 fallback
  succeeded. No failure log or quarantine item was deleted.
- **Git identity missing** (`user.name` and `user.email` are unset). Exact commands
  to configure an author (repo-local example):
  ```bash
  git -C /home/aygun/Documents/Inquinamento config user.name "Your Name"
  git -C /home/aygun/Documents/Inquinamento config user.email "you@example.com"
  ```
  No identity was invented and Git configuration did not block acquisition.

## Acquired and profiled datasets

External archive: `../environmental-data-storage/raw/`; companion documents:
`../environmental-data-storage/profiles/`. Acquisitions are described across
`catalog/datasets/expanded.yaml`, `regional.yaml`, `socrata-regional.yaml`,
`regional-puglia.yaml` and `national.yaml`.

| Dataset | Licence | Raw size | Profiled content and caveats |
|---|---|---:|---|
| `efsa-pesticides-it` | CC BY 4.0 | 30,080,989 B | 937,309 rows, 215 columns, no duplicate rows; all sampling year 2024; 4,530 `resVal` populated; qualifier distinctions need review |
| `eea-air-quality` (Roma NO2 pilot) | CC BY 4.0 | 20,762 B × 2 snapshots | 13 Parquet files, 312 rows; contains `-9999` and validity codes; two retained container snapshots from pre-dedup repeat |
| `eea-air-quality-it-2024-01` | CC BY 4.0 | 43,575,588 B | 1,352,057 rows, 12 columns, 0 duplicates; Italy all cities, 7 pollutants, hourly, Jan 2024; 88,974 negative values (87,663 `-9999`); mixed `ug.m-3` / `mg.m-3`; all verification=1 |
| `ispra-mosaico` | CC BY 4.0 (site-wide notice) | 19,367,976 B × 2 snapshots | 17,545 remediation-procedure features, unique IDs, no duplicates/nulls; EPSG:32632; second retained pre-dedup snapshot; procedures are not confirmed contaminated sites |
| `arpa-veneto-limeco` | CC BY 4.0 | 958,202 B | 5,111 rows, 20 columns, no duplicates; LIMeco indicator, not complete WFD ecological status |
| `arpa-lazio-fiumi-2021-2023` | CC BY 4.0 | 10,198 B | 110 rows, 7 columns, no duplicates; provisional WFD river status 2021–2023 |
| `arpa-lombardia-acque-superficiali` | CC0 1.0 | 95,030,254 B | 226,346 rows, 31 columns, 4 exact duplicate rows retained; historical series 2016-01-07 to 2016-12-29; raw qualifiers/units preserved |
| `arpa-veneto-fiumi-pesticidi` | CC BY 4.0 | 13,703,446 B | 64,053 CSV rows, 113 columns: **16,902 populated rows + 47,151 all-empty comma rows**; no duplicates among populated rows; censored/text qualifiers preserved |
| `arpa-veneto-laghi-pesticidi` | CC BY 4.0 | 380,282 B | 847 rows, 153 columns, 0 duplicates; 2010–2025 series; ARPAV marks linked lake-pesticide indicator as not updatable |
| `arpa-veneto-acque-sotterranee-qualita-chimica-2025` | CC BY 4.0 | 21,180 B | 291 rows, 8 columns, 0 duplicates, candidate key `punto`; 2025 release of groundwater chemical-quality classes |
| `arpa-veneto-pfas-acque-prelevate` | CC BY 4.0 | 1,734,167 B (ODS) | 16,204 data rows, 55 columns, 0 duplicates, candidate key `num_campio`; mixed compounds, matrices, units and qualifiers (`< LOQ`, `<10`, `(-)`) |
| `arpa-veneto-depuratori-acque-reflue-urbane` | CC BY 3.0 | 97,105 B | 454 rows, 17 columns, 0 duplicates; January 2024 public treatment-plant register, not treatment-performance measurements |
| `arpa-lazio-rete-monitoraggio-aria-2024` | CC BY 4.0 | 4,451 B | 54 stations, 9 columns, 0 duplicates; station registry only, no pollutant concentration measurements; semicolon/comma formatting |
| `arpa-lazio-laghi-2021-2023` | CC BY 4.0 | 1,381 B | 14 rows, 7 columns, 0 duplicates; provisional 2021–2023 WFD lake classification |
| `arpa-lazio-marino-costieri-2021-2023` | CC BY 4.0 | 2,044 B | 20 rows, 6 columns, 0 duplicates; provisional 2021–2023 coastal classification |
| `arpa-lazio-acque-transizione-2021-2023` | CC BY 4.0 | 744 B | 6 rows, 6 columns, 0 duplicates; provisional 2021–2023 transitional-water classification |
| `arpa-lazio-radioattivita-acque-potabili-2024` | CC BY 4.0 | 65,504 B | 392 rows, 21 columns, 0 duplicates; Latin-1 source bytes decoded via profiling fallback; raw activity/unit/uncertainty/qualifier fields preserved |
| `arpa-lazio-acque-sotterranee-2021-2023` | CC BY 4.0 | 16,358 B | 209 rows, 6 columns; 13 all-null rows, 196 populated rows with no populated duplicates; provisional 2021–2023 groundwater chemical status, labels include ND |

### Socrata regional batch, 27 December 2026

Eleven Socrata datasets were added under `catalog/datasets/socrata-regional.yaml`.
All use explicit `etag_policy: allow_change` because Socrata chunked CSV
responses expose weak ETags differing between HEAD and GET while payload
integrity is still checked after transfer.

| Dataset | Licence | Raw size | Profiled content and caveats |
|---|---|---:|---|
| `arpa-fvg-aria-no2` | IODL 2.0 | 61,830,353 B | 311,169 rows, 16 columns; **113,458 exact duplicate rows retained**; NO2 maximum hourly averages |
| `arpa-fvg-aria-pm10` | IODL 2.0 | 31,146,738 B | 197,266 rows, 12 columns, 0 duplicates; PM10 daily averages |
| `arpa-fvg-acque-balneazione` | IODL 2.0 | 1,372,688 B | 6,826 rows, 19 columns, 0 duplicates; microbiological and environmental bathing-water fields |
| `arpa-fvg-acque-sedimenti` | IODL 2.0 | 1,544,978 B | 5,577 rows, 18 columns, 0 duplicates; long-format sediment concentrations |
| `arpa-fvg-acque-sotterranee` | IODL 2.0 | 131,649,166 B | 518,643 rows, 17 columns, 0 duplicates, key `chiave`; long-format groundwater classification chemistry |
| `arpa-fvg-acque-superficiali-interne` | IODL 2.0 | 231,431,682 B | 959,573 rows, 17 columns, 0 duplicates; long-format inland surface-water chemistry |
| `arpa-fvg-acque-marino-costiere-transizione` | IODL 2.0 | 72,116,664 B | 277,147 rows, 17 columns, 0 duplicates, key `chiave`; long-format coastal/transitional chemistry |
| `fvg-impianti-trattamento-rifiuti-2020` | IODL 2.0 | 110,455 B | 389 rows, 11 columns, 0 duplicates; 2020 waste-treatment facility census, not emissions |
| `arpa-lombardia-acque-sotterranee-qualita-2013` | CC0 1.0 | 19,948,263 B | 81,605 rows, 17 columns; **39 exact duplicate rows retained**; historical 2013 groundwater analytical values |
| `arpa-lombardia-acque-sotterranee-analitico` | CC0 1.0 | 30,241,094 B | 64,536 rows, 33 columns; **89 exact duplicate rows retained**; long-format groundwater analytical data |
| `arpa-lombardia-catasto-impianti-rifiuti` | CC0 1.0 | 1,972,265 B | 3,959 rows, 44 columns, 0 duplicates; georeferenced waste-facility register, not emissions |

### National and Puglia batch, 27–28 December 2026

`catalog/datasets/national.yaml` adds 20 national entries; three Puglia
drinking-water entries are in `catalog/datasets/regional-puglia.yaml`.

| Dataset | Licence | Raw size | Profiled content and caveats |
|---|---|---:|---|
| `grins-aqclim-station-registry` | CC BY 4.0 | 78,837 B | 744 rows, 15 columns; unique `AirQualityStation`; station metadata, not measurements |
| `grins-aqclim-lau-metadata` | CC BY 4.0 | 558,556 B | 7,896 rows, 12 columns; LAU metadata and identifiers |
| `grins-aqclim-2013-2014` … `grins-aqclim-2023` (6 slices) | CC BY 4.0 | 179,147,466–205,616,090 B each (2023: 93,279,418 B) | 543,120 / 543,864 / 543,120 / 543,864 / 543,120 / 271,560 rows; 59 columns; 0 duplicates; derived daily air-quality/climate statistics 2013–2023, not raw station observations |
| `ispra-emissioni-pol-nfr-2026` | CC BY 4.0 | 1,844,030 B | XLSX with 36 worksheets; profiler selects first non-cover year sheet (1990): 163 rows, 38 columns; workbook includes 1990–2024 NFR series |
| `ispra-emissioni-ghg-crt-2026` | CC BY 4.0 | 38,161,772 B | ZIP with 36 XLSX workbooks; all 36 profiled (Table1 selected; 61 worksheets per annual workbook); national GHG CRT 1990–2024 |
| `ispra-consumo-suolo-2026-dati-principali` | CC BY 4.0 | 1,725,572 B | XLSX with 4 worksheets; selects Comuni_2006_2025: 7,896 rows, 42 columns; municipal land-consumption indicators |
| `ispra-catasto-rifiuti-urbani-comunale-2024` | CC BY 4.0 | 3,038,451 B | 7,897 rows, 25 columns, 0 duplicates, key `IstatComune`; preamble/delimiter handled by `csv_profile`; municipal waste 2024 |
| `istat-limiti-amministrativi-2026-generalizzati` | CC BY 4.0 | 10,450,609 B | ZIP with four shapefiles; 4/16 files profiled (DBF attributes: 7,896 municipalities, 110 provinces/metropolitan cities, 20 regions, 5 geographic partitions); geometry companions preserved but not profiled |
| `efsa-chemical-contaminants-it-2019` … `-2024` (7 archives) | CC BY 4.0 | 9,876–6,508,130 B each | 215 or 89 columns; 2,346 / 17,558 / 103 / 19,267 / 70,803 / 77,291 / 81,576 rows; 0 duplicates; key `resId_A`; Italian chemical contaminant occurrence data (total 268,944 rows) |
| `arpa-puglia-acque-potabili-2023` | CC BY 4.0 | 19,451,677 B | 115,843 rows, 9 columns; 5,226 exact duplicate rows retained; analytical parameter/unit/result/conformity fields |
| `arpa-puglia-acque-potabili-2024` | CC BY 4.0 | 237,818 B | 1,939 rows, 5 columns; 70 exact duplicate rows retained; control/compliance records |
| `arpa-puglia-acque-potabili-2025` | CC BY 4.0 | 497,081 B | 1,953 rows, 9 columns, 0 duplicates, key `N. Accettazione`; control/sample intake records |

GRINS AQCLIM is a processed national daily-statistics product for 744 Italian
stations derived from ARPA/EEA air-quality and Copernicus climate variables; it
is not raw regulatory monitoring data. Its station registry, LAU metadata and
six 2013–2023 slices are now preserved externally with Zenodo MD5 integrity
pins. The large imputation-uncertainty CSV was not acquired in this batch due
to the default 250 MiB per-transfer limit.

### Socrata integrity review

`reports/socrata-integrity.md` documents 12 Socrata datasets with
`etag_policy: allow_change`: current source counts matched profiled raw row
counts for all 12 at audit time, none uses explicit `$order`, and duplicate
rows were investigated. FVG NO2 has 311,169 rows, 197,711 distinct exact rows
and 113,458 duplicate rows after first, with multiplicities up to 45 (for
example repeated rows dated 2023-09-29); root cause remains unexplained and
all raw rows are preserved.

### Repeatability and deduplication notes

- EEA ZIP responses regenerate container timestamps; logical identity hashes
  member names and uncompressed bytes. The first repeat created a second EEA
  snapshot (`f03777…`); both are retained and later equivalent downloads reuse
  the earliest (`a8e653…`).
- MOSAICO WFS GeoJSON changes only the top-level `timeStamp`; logical identity
  ignores that volatile field. The first repeat created second snapshot
  `53887a…`; both retained, later repeats reuse earliest `6608932…`.
- Lombardia Socrata returns a weak GET ETag differing from HEAD; the dataset
  explicitly opts into `etag_policy: allow_change` while payload integrity is
  still checked after transfer.
- The new ARPA Veneto PFAS ODS and ARPA Lazio lake CSV were re-downloaded and
  reused their existing single snapshots.
- Socrata chunked resources for FVG waste facilities and sediments were
  re-downloaded and reused their existing single snapshots; duplicate rows found
  in FVG NO2 and Lombardia groundwater tables are retained in raw data and
  explicitly documented.

## Systematic source inventory (all catalogue entries)

`scripts/source_inventory.py` probed all 98 current catalogue entries with
bounded requests and no dataset downloads. Machine-readable results:
`catalog/registries/source-inventory.yaml`; summary:
`reports/source-inventory.md`.

Outcome counts from the latest run: 80 reachable pages, 3 no verified
candidate URL, 3 HTTP 502, 4 HTTP 404, 4 request failed/timeout, 2 HTTP 429,
1 HTTP 403, 1 HTTP 503. Some counts changed from earlier runs because several
hosts are intermittent (notably `dati.lazio.it` returned intermittent 502s
while regional datasets were being acquired and probed). Notable verified portals/pages include
SINTAI, ISPRA contaminated sites, catasto rifiuti, ISPRA water, SNPA, SINANET
(partial), Copernicus land/CAMS/Sentinel data pages, Zenodo EFSA community,
Ministry of Health water/recalls pages, OpenAQ, ISTAT boundaries, and the
official ARPA Veneto/Lombardia/Lazio sources added above. JRC ESDAC/LUCAS
hosts redirect to a temporary-unavailability page.

### Inaccessible or unresolved sources (bounded probes, 2026-12-26/27)

- **EEA Waterbase / WISE / industrial / drinking water:** EEA datahub landing
  pages are reachable, but discomap ArcGIS services and related EEA SDI/discodata
  endpoints returned HTTP 403/503; legacy Eionet drinking-water deliveries
  returned 503; EEA industrial portal/dataset endpoints returned 503 or 403.
  Rechecked 2026-12-27: `discodata.eea.europa.eu`, SDI data endpoints and the
  industrial dataset endpoint returned 503; WISE and IED discomap ArcGIS
  endpoints returned 403. AcquePulite confirms the industrial dataset requires
  a browser-generated blob.
- **EEA Water Directives pages:** three water.europa.eu directive candidates
  returned HTTP 502 in this environment; EEA contaminated-sites topic returned
  HTTP 404; CAMS dataset pages returned 404 (landing portal may have moved).
- **AcquePulite regional leads:** ARPA FVG tables are reachable (HTML only),
  and structured FVG datasets were acquired through the regional Socrata
  portal on 2026-12-27; ARPA Piemonte endpoint returns 596 classification
  features but explicit open licence is unresolved; ARPAE Emilia-Romagna cited
  dataset URL and all four ARPAT Toscana basin CSV URLs return HTTP 404; those
  local snapshots are stale or absent. The ARPA Lazio groundwater chemical-status
  CSV returned HTTP 502 intermittently but succeeded on a later bounded retry
  and was acquired.
- **Other unresolved leads:** annual ISPRA indicators and SINANET inventory
  timed out; OpenAQ v3 requires an API key (401), v2 is retired (410); three
  discovery leads have no verified candidate URL in this pass.
- **National hydrography:** ISPRA RNDT metadata documents a CC BY 4.0 national
  1:250,000 hydrographic network with WFS/GeoPackage channels, but
  `sdi.isprambiente.it` WFS/GPKG endpoints returned HTTP 503; an ArcGIS
  `MapServer` at `sinacloud.isprambiente.it` is reachable (61,978 polylines)
  but its GeoJSON query returns an error and only Esri JSON is exposed.
- **LUCAS Soil / JRC:** JRC ESDAC redirects to a temporary-unavailability page
  and LUCAS 2018 topsoil requests registration; no LUCAS file was acquired in
  this batch.
- **Drinking water / ISS:** the ISS Open Data portal exposes CC BY 4.0 lake
  monitoring archives (Albano, Bolsena, Nemi, Trasimeno, Vico) with small ZIP
  bundles; these remain available for a future batch. AnTeA remains an
  authenticated platform and the Ministry drinking-water portal host did not
  resolve in this check. Puglia drinking-water 2023–2025 resources were
  acquired instead.
- **Copernicus / EFSA older pesticide records:** Copernicus product downloads
  were not attempted beyond accessible landing pages; older EFSA Italian
  pesticide record 1323528 is restricted on Zenodo, while the current pesticide
  release and Italy chemical-contaminant archives are acquired.

## AcquePulite compatibility

Read-only clone inspected at commit `8295e58b9aee05137cae8c88098d1eacfb4bf348`,
EUPL-1.2. No upstream files were modified and no code was copied verbatim.
Full report: `reports/acquepulite-compatibility.md`; machine-readable import:
`catalog/registries/acquepulite-sources.yaml`.

Key findings: seven regional ARPA adapters plus WISE/EEA/OSM/Wikidata sources;
reusable connector patterns for Socrata, CKAN, ArcGIS REST and direct CSV;
documented coverage loss (1,214 of 3,208 water bodies), stale Lombardia 2016
and ARPAE 2019 series, mixed classification/screening thresholds, broken
ARPAT/ARPAE URLs, EEA 403/503 blocks, and no committed EEA industrial dataset.
The initial three regional official sources were independently verified and
acquired (Lombardia, Veneto, Lazio); further official ARPA Veneto/Lazio,
ARPA FVG/Lombardia Socrata and Puglia datasets were then acquired directly
from their portals. National GRINS, ISPRA, ISTAT and EFSA resources were also
acquired. Piemonte endpoint was verified but licence remains unresolved.

## Regional coverage matrix

`scripts/regional_matrix.py` produced
`catalog/registries/italian-regional-coverage.yaml` and
`reports/regional-coverage.md`: 22 entities (20 regions plus autonomous
provinces Bolzano/Bozen and Trento) across 10 domains (air quality,
rivers/lakes, groundwater, drinking water, soil contamination, industrial
emissions, wastewater, PFAS, pesticides, contaminated sites).

- Latest portal-probe results: most portals reachable; Liguria, Marche, Abruzzo,
  Puglia, Sicilia and Valle d'Aosta timed out or failed in this environment.
  Lazio's portal and direct files are intermittent (502 observed separately).
- Acquired regional coverage now includes:
  - **Veneto:** LIMeco indicator and 2010–2025 river/lake pesticide series;
    groundwater chemical-quality 2025; PFAS in water 2013–2026; January 2024
    public wastewater treatment-plant register (CC BY 3.0).
  - **Lazio:** provisional 2021–2023 WFD river, lake, coastal, transitional and
    groundwater classifications; 2024 drinking-water radioactivity
    measurements; 54-station air-monitoring network registry (metadata only).
  - **Lombardia:** historical 2016 surface-water analytical measurements;
    historical 2013 and long-format groundwater analytical data; georeferenced
    waste-facility register.
  - **FVG:** NO2 and PM10 air-quality measurements; groundwater, inland
    surface-water, coastal/transitional and sediment classification monitoring
    data; bathing-water microbiological/environmental data; 2020 waste-treatment
    facility census.
  - **Puglia:** 2023 drinking-water analytical results and 2024–2025
    control/sample records; other Puglia domains remain not assessed.
  - **Piemonte:** verified endpoint with licence unresolved;
    **Emilia-Romagna/Toscana** cited URLs broken (404); remaining regions are
    leads only. Other regional domains remain `not_assessed` except explicitly
    labelled national-only or blocked-national cells.

## Methodology review queue

`decisions/methodology.yaml` now contains **13** requests awaiting human review,
covering EFSA qualifiers/coverage, EEA air/unit/sentinel/flag semantics,
MOSAICO administrative classifications and coverage, regional water
classification comparability, Lombardia qualifiers/detection limits, ARPA
Veneto pesticide/PFAS qualifiers and empty rows, Lazio air-network/drinking
water scope, wastewater-register scope and licence, FVG/Lombardia Socrata
duplicates and long-format chemistry, licence scope, and cross-domain
identifiers/relationships. Each request carries a `category` and relevant
academic `disciplines`, plus affected datasets, representative examples from
actual data, potential interpretations, visualisation consequences and
questions for future expert consultation. Acquisition continued without
resolving these interpretations automatically.

## Remaining work and blockers

1. Keep the 13 methodology questions open for later specialist review; do not
   present unreviewed interpretations as validated conclusions.
2. Retry EEA Waterbase/WISE/industrial metadata services later; find official
   alternative channels without repeatedly hammering blocked hosts.
3. Acquire national hydrography through an accessible official channel
   (e.g., when ISPRA WFS/GPKG recovers), LUCAS Soil when ESDAC registration or
   availability permits, and Copernicus products where licences/selection are
   clear.
4. Expand air quality historically using EEA extracts and GRINS; obtain
   additional regional pollutant measurements (Lazio currently has station
   metadata only; FVG has NO2/PM10; GRINS provides derived national daily
   statistics 2013–2023).
5. Add remaining low-coverage regional sources, ISS lake archives, more Puglia
   domains, ARPAT/ARPAE updated endpoints and unresolved-licence Piemonte.
6. Commit and push meaningful milestones to the private GitHub repository;
   external storage remains excluded via `.gitignore`.
