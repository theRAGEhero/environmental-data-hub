# Sprint Health — catalogue domain, JSON profiling and aggregate health acquisitions

Date: 2026-12-31. Worktree: shared Environmental Data Hub repository. Shared raw/profile
storage: sibling `environmental-data-storage` directory (outside Git). All acquisitions are
internal technical profiling only; publication eligibility is not cleared and human review is
required for every entry.

## 1. Domain establishment and technical changes

- `src/edh/catalog.py`: added `health` to the `Dataset.domain` literal alongside the existing
  six domains (`air`, `water`, `soil`, `food`, `industrial`, `cross-domain`). Existing domains
  and catalogue validation are unchanged.
- `src/edh/profile.py`: added `.json` dispatch while keeping `.geojson` on the existing
  `profile_geojson` path unchanged.
  - **JSON-stat 2.0 datasets** (`class: dataset` with `id`, `size`, `dimension`, `value`):
    decodes linear indices into category codes respecting each dimension's `category.index`
    map/list, counts observed value cells, computes `grid_cells` and `missing_cells`, profiles
    every dimension column plus `value` (and `status` when present) with read types, null and
    distinct non-null counts, duplicate rows and candidate single-column keys, derives
    `observation_start`/`observation_end` from time-dimension categories, and emits a
    dimension summary. For `eurostat-hlth-cd-asdr2-*` it records the indicator definition,
    unit/sex/age/icd10/geo codes and an explicit statement that the measure is standardised
    mortality, not incidence/prevalence/hospitalisation/exposure/causal attribution.
  - **Generic JSON `records` wrapper**: profiles the full `records` list of flat objects
    (inferred column types, null/distinct counts, duplicates, candidate keys, scalar wrapper
    metadata summary). For `eea-wise-wfd-2022-it-status-recovered` it adds observed `cYear`
    range and top values for fields whose names contain `status`, explicitly without inventing
    semantic meaning. No WISE recovered JSON was acquired in this stream; this path is covered
    by synthetic regression tests for the other stream's recovered wrapper.
  - Malformed JSON raises `ValueError` with the filename and parser error; unsupported JSON
    structures raise a clear `ValueError`. Raw bytes are never modified or rewritten.
- New tests: `tests/test_health_domain.py` (health domain validation, existing domains still
  valid, invalid domain rejected, `load_catalogue` plus CLI `list`/`export`/`status`/`coverage`
  with a temporary catalogue) and `tests/test_json_profile.py` (JSON-stat grid flattening,
  missing cells, status column, Eurostat notes, generic records wrapper with WISE checks,
  GeoJSON dispatch, malformed/unsupported errors, `profile_snapshot` raw-byte preservation).
- Catalogue additions are confined to `catalog/datasets/sprint-health.yaml`.

## 2. Tests run and results

Command:

```
.venv/bin/python -m pytest tests/test_health_domain.py tests/test_json_profile.py tests/test_pilot.py -q
```

Result: **36 passed, 1 failed** (exit 1). The single failure is
`tests/test_pilot.py::test_expansion_registries_are_consistent`: the shared catalogue now
contains 163 entries (including other streams' concurrent additions and these three health
entries) while `catalog/registries/source-inventory.yaml` still records
`total_catalogue_entries: 127`; updating that registry is outside this stream's allowed paths
and is expected to be reconciled by the orchestrator.

Command:

```
.venv/bin/python -m pytest tests/test_health_domain.py tests/test_json_profile.py -q
```

Result: **14 passed** (all new tests; existing `tests/test_pilot.py` behaviour other than the
registry-count check also passed in the command above).

Full catalogue load check: `load_catalogue("catalog/datasets")` loaded 163 entries with no
validation errors; the three health entries are all `eligible=True`
(`eurostat-hlth-cd-asdr2-italy` and `eurostat-hlth-cd-asdr2-italy-regions` as
`verified_api`; `dpc-covid19-italia-andamento-nazionale` as `verified_headers`).
`.venv/bin/edh list --domain health` and `.venv/bin/edh export --domain health --format csv`
returned all three entries as downloaded/profiled. Global `edh status`/`coverage` were not run
(as requested) and run-level coverage spans remain for the orchestrator.

## 3. Acquired and verified datasets

All three datasets were acquired with `.venv/bin/edh download` and profiled with
`.venv/bin/edh profile`; `technical_validation.all_files_profiled = true`,
`checksum_verified = true`, `scientific_validation = not_performed` in each profile.

### 3.1 `eurostat-hlth-cd-asdr2-italy` — Eurostat standardised death rates, Italy

- **Publisher**: Eurostat — European Commission.
- **Landing page**: https://ec.europa.eu/eurostat/databrowser/view/hlth_cd_asdr2/default/table
  (HTTP 200, text/html, 8,128 bytes on 2026-12-31).
- **Download URL**: https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/HLTH_CD_ASDR2?format=JSON&lang=EN&geo=IT
  (HTTP 200, `application/json`, chunked without `Content-Length`; HEAD returns 200 without
  `Content-Length`, so `size_bytes` is omitted in the catalogue and the measured size comes from
  the manifest).
- **Retrieved**: 2026-12-31T05:53:23.642759+00:00 (acquisition manifest).
- **Bytes / SHA-256**: 139,228 bytes;
  `b31b1dd0b07465145d25477f44bc95893d7f31261c118059a20ba8460464c70b`.
- **Storage evidence (relative to shared storage)**:
  `raw/eurostat-hlth-cd-asdr2-italy/f9636e0c4b4b896e05d18b4b528774e17b6112fa1b968ee77370811ea450eafb/`
  (`eurostat_hlth_cd_asdr2_italy.json`, `manifest.json`) and
  `profiles/eurostat-hlth-cd-asdr2-italy/f9636e0c4b4b896e05d18b4b528774e17b6112fa1b968ee77370811ea450eafb/`
  (`profile.json`, `metadata.yaml`, `README.md`, `manifest.json`).
- **Licence evidence**: https://ec.europa.eu/eurostat/web/main/help/copyright-notice returned
  HTTP 200 (174,856 bytes). The page states the editorial content is licensed under Creative
  Commons Attribution 4.0 International, and that reuse of statistical data and metadata for
  commercial or non-commercial purposes is authorised provided the source is acknowledged,
  implemented by the Commission Decision of 12 December 2011, subject to individual copyright
  notices. Catalogue licence string records the Eurostat reuse policy and CC BY 4.0 editorial
  content; attribution requires “Eurostat — hlth_cd_asdr2”.
- **Declared coverage**: temporal `2011–2023 observed cells; dataset updated 2026-06-08`;
  geographic Italy (`geo=IT`), source series defined by NUTS 2 region of residence; annual.
- **Observed schema/profile**: JSON-stat 2.0 dataset, id
  `freq,unit,sex,age,icd10,geo,time`, size `[1,1,3,3,93,1,13]`; columns
  `freq`, `unit`, `sex`, `age`, `icd10`, `geo`, `time`, `value` (7 string dimensions, 1 number
  value); all dimension null counts 0; distinct counts `1,1,3,3,93,1,13`; `value` distinct
  non-null 4,567; **10,521 records** (observed cells), grid cells 10,881, **missing cells 360**,
  duplicate rows after first 0, all-null rows 0, no single-column key candidate. Observation
  range derived from the time dimension: `2011`–`2023`; no JSON-stat `status` map present.
  Dimension categories: unit `RT` (Rate); sex `T/M/F`; age `TOTAL/Y_LT65/Y_GE65`; 93 ICD-10
  categories preserved as codes; geo `IT`; time 2011–2023.
- **Indicator definition and limitations**: standardised death rate per 100,000 (unit RT) by
  ICD-10 cause, sex and age. It is a mortality outcome measure only — not incidence,
  prevalence, hospitalisation, exposure or causal effect; no pollution attribution. Missing
  cells are omitted from the JSON-stat value map and are not zero/absence. Preserve ICD-10
  codes, sex/age categories, RT unit and source identifiers; no recoding/aggregation without
  review. Publication eligibility not cleared.

### 3.2 `eurostat-hlth-cd-asdr2-italy-regions` — Eurostat standardised death rates, 21 NUTS 2 regions

- **Publisher, landing page, licence evidence**: same as 3.1 (Eurostat; data browser page HTTP
  200; copyright notice HTTP 200 with the same reuse policy evidence).
- **Download URL**: repeated `geo=` filter for the 21 Italian NUTS 2 codes
  `ITC1,ITC2,ITC3,ITC4,ITF1,ITF2,ITF3,ITF4,ITF5,ITF6,ITG1,ITG2,ITH1,ITH2,ITH3,ITH4,ITH5,ITI1,ITI2,ITI3,ITI4`
  against `https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/HLTH_CD_ASDR2?format=JSON&lang=EN&...`
  (exact URL in catalogue YAML and manifest). HTTP 200, `application/json`, chunked without
  `Content-Length`.
- **Retrieved**: 2026-12-31T05:53:26.627558+00:00.
- **Bytes / SHA-256**: 2,886,360 bytes;
  `b662a2de4b3f8870619efbbb0cc1ff3229e9a4a6696c232d6f0942b08171cee4`.
- **Storage evidence (relative to shared storage)**:
  `raw/eurostat-hlth-cd-asdr2-italy-regions/37f9fcda07898a3e26ebd4ed2749feff124d1202688fd8531ed54f45903ac6a9/`
  and the matching `profiles/eurostat-hlth-cd-asdr2-italy-regions/37f9fcda07898a3e26ebd4ed2749feff124d1202688fd8531ed54f45903ac6a9/`.
- **Declared coverage**: temporal 2011–2023 observed cells, updated 2026-06-08; geographic 21
  Italian NUTS 2 regions; annual.
- **Observed schema/profile**: id `freq,unit,sex,age,icd10,geo,time`, size
  `[1,1,3,3,93,21,13]`; columns as 3.1 with geo distinct 21; **207,618 records** (observed
  cells), grid 228,501, **missing cells 20,883**, duplicate rows 0, all-null rows 0, no
  single-column key candidate; `value` distinct 27,773; observation range 2011–2023; geo codes
  are the 21 requested NUTS 2 codes; no status map present.
- **Indicator definition and limitations**: same standardised mortality definition and
  limitations as 3.1. Additionally this distribution excludes the national `IT` aggregate and
  covers NUTS 2 regions only; regional comparisons require review of population denominators,
  suppression and standardisation. Publication eligibility not cleared.

### 3.3 `dpc-covid19-italia-andamento-nazionale` — Italian Civil Protection COVID-19 national surveillance

- **Publisher**: Dipartimento della Protezione Civile — Presidenza del Consiglio dei Ministri.
- **Landing page / documentation**: https://github.com/pcm-dpc/COVID-19 and
  https://github.com/pcm-dpc/COVID-19/blob/master/README.md (repository API and README
  returned HTTP 200 on 2026-12-31).
- **Download URL**: https://raw.githubusercontent.com/pcm-dpc/COVID-19/master/dati-andamento-nazionale/dpc-covid19-ita-andamento-nazionale.csv
  (HTTP 200, `text/plain; charset=utf-8`, `Content-Length: 253811`).
- **Retrieved**: 2026-12-31T05:54:35.270594+00:00.
- **Bytes / SHA-256**: 253,811 bytes;
  `30f6a1bd3aa3d99d9072af0e9be8ab23c7cab78e09651e1017b37ae0b97a050b`.
- **Storage evidence (relative to shared storage)**:
  `raw/dpc-covid19-italia-andamento-nazionale/9df485e905a3fe9048ea35acd84a94d562c8185f4e9018fc476694aac6f0a536/`
  and the matching `profiles/dpc-covid19-italia-andamento-nazionale/9df485e905a3fe9048ea35acd84a94d562c8185f4e9018fc476694aac6f0a536/`.
- **Licence evidence**: repository README explicitly states the data are made available with
  licence **CC-BY-4.0** (“mette a disposizione, con licenza CC-BY-4.0”), with attribution
  required; the GitHub API metadata reports licence key `other`/`NOASSERTION` because of the
  repository's custom notice, so the README statement plus repository licence badge/files are
  the licence evidence. Catalogue licence is `CC-BY-4.0`.
- **Declared/observed temporal coverage**: source states daily updates at 18:30; acquired
  snapshot rows run from `2020-02-24T18:00:00` to `2025-01-08T17:00:00` (1,781 records; the
  series end is an observation of this snapshot, not a claim of currentness). Geographic
  coverage: Italy national (`stato=ITA`, distinct 1).
- **Observed schema/profile**: 25 columns, all read as raw VARCHAR by the CSV profiler; 1,781
  records; 0 duplicate rows; 0 all-null rows; candidate single-column keys `data`,
  `totale_casi`, `tamponi` (technical uniqueness only, not semantic keys). Columns:
  `data` (timestamp, 1,781 distinct), `stato` (1), `ricoverati_con_sintomi` (1,618 distinct),
  `terapia_intensiva` (844), `totale_ospedalizzati` (1,614), `isolamento_domiciliare` (1,772),
  `totale_positivi` (1,773), `variazione_totale_positivi` (1,587), `nuovi_positivi` (1,633),
  `dimessi_guariti` (1,780), `deceduti` (1,755), `casi_da_sospetto_diagnostico` (null 1,619,
  distinct 160), `casi_da_screening` (null 1,619, distinct 162), `totale_casi` (1,781),
  `tamponi` (1,781), `casi_testati` (null 55, distinct 1,726), `note` (null 1,737, distinct 44),
  `ingressi_terapia_intensiva` (null 283, distinct 210), `note_test` (all null),
  `note_casi` (all null), `totale_positivi_test_molecolare` (null 326, distinct 1,454),
  `totale_positivi_test_antigenico_rapido` (null 326, distinct 1,455),
  `tamponi_test_molecolare` (null 326, distinct 1,455),
  `tamponi_test_antigenico_rapido` (null 326, distinct 1,455). The profile's generic CSV
  type inference is `VARCHAR`; numeric/count types are not coerced and raw text/formatting is
  preserved.
- **Indicator definition and limitations**: official aggregate daily national COVID-19
  surveillance time series. Columns mix prevalent counts (e.g. `totale_positivi`,
  `ricoverati_con_sintomi`, `terapia_intensiva`), daily flows (e.g. `nuovi_positivi`,
  `variazione_totale_positivi`) and cumulative running totals (e.g. `totale_casi`, `deceduti`,
  `tamponi`); consult the source README/notes before deriving incidence, prevalence or trends.
  Testing volume and case definitions changed over time; `tamponi` counts tests, not necessarily
  unique people, and `casi_testati` is a published tested-case count. Aggregate counts only:
  no patient-level or identifiable information, no reconstruction of individuals, no pollution
  attribution or causal claims. Health and environmental indicators remain separate and are
  not joined or interpreted. Missing cells are preserved as null. Publication eligibility not
  cleared.

## 4. Blocked, skipped or unsuccessful sources

- **ISTAT esploradati SDMX** (rate-limit aware, conservative queries; no ISTAT dataset acquired):
  - `https://esploradati.istat.it/SDMXWS/rest/dataflow/IT1` returned HTTP 200
    `application/vnd.sdmx.structure+xml; version=2.1` (14,254,655 bytes) on 2026-12-31.
    Parsed Italian dataflows included mortality-related ids `26_29_DF_DCIS_DECESSI_1`
    (“Indicatori sintetici” / “Synthetic indicators”), `26_29_DF_DCIS_DECESSI_2`
    (“Morti” / “Deaths”), `26_29_DF_DCIS_DECESSI_3` (“Quozienti specifici” / “Death rate”),
    `39_1_DF_DCIS_IND_MORT_EDU_1` (“Indicatori di mortalità per causa e titolo di studio”),
    and `39_494_DF_DCIS_CMORTE1_RES_5` (“Istruzione, stato civile e mese di decesso”).
  - ISTAT SDMX CSV queries with `Accept: application/vnd.sdmx.data+csv;version=2.0.0`:
    - `https://esploradati.istat.it/SDMXWS/rest/data/IT1,26_29_DF_DCIS_DECESSI_1,1.0/all?startPeriod=2023&endPeriod=2023`
      → HTTP 200, 314 bytes, CSV header only (no observation rows).
    - same path with `startPeriod=2021&endPeriod=2022` → HTTP 200, 314 bytes, header only.
    - same path with `startPeriod=2019&endPeriod=2020` → HTTP 200, 314 bytes, header only.
    - same path without period filter (`.../26_29_DF_DCIS_DECESSI_1,1.0/all`) → curl timeout
      after 30 s with 0 bytes received.
    - `.../26_29_DF_DCIS_DECESSI_2,1.0/all?startPeriod=2020&endPeriod=2022` → curl timeout
      after 40 s with 0 bytes received.
    - `.../39_1_DF_DCIS_IND_MORT_EDU_1,1.0/all` → curl timeout after 35 s with 0 bytes
      received.
    No ISTAT data file was saved or catalogued; querying was stopped to avoid hammering the
    SDMX rate limit. ISTAT licence terms were verified separately at
    https://www.istat.it/note-legali/ (HTTP 200): “Salvo diversa indicazione, tutti i contenuti
    pubblicati su questo sito sono soggetti alla licenza Creative Commons – Attribuzione –
    versione 4.0.” Next attempt should use a documented pause and a small single-series key
    or bulk CSV page rather than broad `all` queries.
- **Ministry of Health (`www.salute.gov.it`)**: HEAD probes returned HTTP 403 in the
  orchestrator pre-check. A browser-user-agent GET to
  `https://www.salute.gov.it/portale/documentazione/p6_2_2_1.jsp?lingua=italiano&id=2851`
  returned HTTP 200 HTML (59,647 bytes) but the page was a 2019 tobacco-prevention narrative
  report with a PDF attachment only, not an SDO machine-readable table. No SDO table URL was
  verified within the time-box; no Ministry dataset was catalogued.
- **WHO Global Health Observatory probe (skipped)**: one GET to
  `https://ghoapi.azureedge.net/api/WHOSIS_000001?$filter=SpatialDim%20eq%20'ITA'%20and%20Dim1%20eq%20'SEX_BTSX'&$format=csv`
  returned HTTP 200 `application/json; odata.metadata=minimal` (14,255 bytes) with an OData
  `value` array (not CSV and not a `records` wrapper). Not acquired: profiler scope was kept
  to the requested JSON-stat/`records` formats and WHO licence/indicator review was not
  completed.
- **WISE recovered JSON wrapper**: profiling fallback implemented and unit-tested but no real
  WISE recovered JSON was present in this stream's allowed work; other stream owns that
  acquisition.

## 5. Next backlog

1. Reconcile `catalog/registries/source-inventory.yaml` count (127) with the expanded
   catalogue (163) in the orchestrator's final integration, and add health entries to any
   domain/coverage registries that require them.
2. Retry ISTAT SDMX with a deliberate delay and narrow single-series/period key or official
   bulk CSV export; verify whether `DECESSI_1` is an indicator table without observations in
   this endpoint or needs a specific key/version. Preserve ISTAT flags/notes and cite CC BY 4.0.
3. Locate and verify an official Ministry of Health SDO machine-readable table URL (or ISS
   SENTIERI/PASSI, AIRTUM, ARS Toscana, ARPA sources) with explicit reuse terms; avoid
   narrative PDFs and patient-level records.
4. If a WISE recovered JSON wrapper is acquired, run the new generic records profile and
   confirm `cYear` range/status field frequency checks against real field names.
5. Human methodological review of health indicators versus environmental indicators: keep
   separate, do not join or infer pollution attribution/causality, and explicitly clear or
   reject publication eligibility for each acquired health dataset.
