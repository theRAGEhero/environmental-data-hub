# Stream C — Sprint environment historical acquisitions

Verified and acquired on 2026-12-31 (UTC). All entries are in
`catalog/datasets/sprint-environment.yaml`. Raw bytes, manifests and profiles are in
`../environmental-data-storage` (outside Git). Every acquired raw file matched its
manifest SHA-256, and every profile reports
`technical_validation.all_files_profiled: true`. Scientific validation was not
performed. **Publication eligibility is not cleared** for any dataset; these are
internal profiling acquisitions only.

## Summary of verified acquisitions

| Dataset ID | Bytes | Raw SHA-256 | Retrieved (UTC) | Snapshot | Profile |
|---|---:|---|---|---|---|
| `ispra-catasto-rifiuti-urbani-comunale-2023` | 3,023,941 | `6f7c1dca7b2dd0573185096adea299c405152d7c55d7e4d781c6cbbca42cc6cd` | 2026-12-31T05:42:42Z | `793e0f248d9d…a0c7` | 1/1 file, 7,902 rows |
| `ispra-catasto-rifiuti-urbani-comunale-2022` | 3,000,638 | `ab242d30cd19e47fba406b72d65ad7281cca7c3f746970aa62cb4adcb9363c2d` | 2026-12-31T05:42:54Z | `f42b476eb56c…8a32` | 1/1 file, 7,905 rows |
| `ispra-catasto-rifiuti-urbani-comunale-2021` | 2,983,467 | `eebca74b8586fc0493f51d485ccfe937fb9b253792f19d3d47058653d5df61c4` | 2026-12-31T05:42:59Z | `e360a9631209…0e3` | 1/1 file, 7,904 rows |
| `ispra-catasto-rifiuti-urbani-comunale-2020` | 2,972,521 | `b48fabd4fbe7373fcb479a22cfd24c6dd7258da26661be7d6fa3790fd560ce22` | 2026-12-31T05:43:06Z | `7c9e56978ce3…72f8` | 1/1 file, 7,904 rows |
| `arpat-toscana-qualita-aria-oraria-ar-2008` | 567,019 | `3d6024e0c31a9652186fc4fddd7cba4ea7861fe57ab046fe6cddf570feb062a3` | 2026-12-31T05:42:39Z | `9b978785d6b5…5311` | 20/20 files |
| `arpat-toscana-qualita-aria-oraria-fi-2008` | 1,957,624 | `255414534d4e6f6e2afccfd7a90bdef822b042d9c5ba518d158acfa6794917da` | 2026-12-31T05:42:45Z | `31386e123ca0…09ab` | 70/70 files |
| `arpat-toscana-qualita-aria-oraria-ar-2015` | 389,990 | `dcd6b6294dd243c58c4514f599510e96d8c862697cbecc74a19e6e69bfc55965` | 2026-12-31T05:42:54Z | `436393156963…28d5` | 16/16 files |
| `arpat-toscana-qualita-aria-oraria-fi-2024` | 1,158,565 | `b405e9ac272eadb0897145835d0e4eaad6ceca53690df46b46bcdd6be0f2b08d` | 2026-12-31T05:42:59Z | `94709beb7dea…b748` | 44/44 files |
| `arpa-puglia-meteo-rrqa-andria-2024` | 824,266 | `c26d4d9d43cb8e6d1611ee2dea13b4fa1a239f046a600d774b02b113cc8def1f` | 2026-12-31T05:43:29Z | `36eeea1184bb…a9df` | 1/1 file, 8,784 rows |
| `eea-air-quality-it-2023-01` | 42,933,342 | `6ed5879085d4912da081d554ccb5623b9d815f8f3dcace28f579728cc2e94f27` | 2026-12-31T05:44:03Z | `911dbb5aae9f…c229a` | 1/1 file, 1,342,739 rows |

New raw bytes for this stream: ~59.8 MB (≈57 MiB including manifests), within the
~350 MiB budget. Full snapshot IDs, manifests and profiles:

- `../environmental-data-storage/raw/<dataset-id>/<snapshot-id>/`
- `../environmental-data-storage/profiles/<dataset-id>/<snapshot-id>/`

## 1. ISPRA — municipal waste (2020, 2021, 2022, 2023)

- Source/landing: `https://www.catasto-rifiuti.isprambiente.it/index.php?pg=downloadComune`
  (HTTP 200 on 2026-12-31).
- Download URL pattern (each individually curl-verified HTTP 200,
  `text/csv;charset=UTF-8` before acquisition):
  `https://www.catasto-rifiuti.isprambiente.it/get/getDettaglioComunale.csv.php?aa=YYYY`
  for YYYY = 2023, 2022, 2021, 2020.
- Actual egress: `edh download` performed HEAD/GET to the same URL; responses carried
  `Content-Disposition: attachment; filename=<timestamp>_Anno_YYYY_RUComunali.csv`.
  Server-generated timestamped download names vary per request; catalogued filenames
  are stable local basenames `ISPRA_RUComunali_YYYY.csv`.
- Licence/reuse evidence: ISPRA legal notice
  `https://www.isprambiente.gov.it/it/note-legali` (HTTP 200) states that, unless
  otherwise indicated, site data are published under CC BY 4.0
  (`https://creativecommons.org/licenses/by/4.0/it/legalcode`). Catalogued as
  `CC-BY-4.0`.
- Declared vs observed coverage: declared Italy all municipalities, annual year.
  Observed: 25 columns; rows 7,902 (2023), 7,905 (2022), 7,904 (2021), 7,904 (2020);
  `IstatComune` is a single-column candidate key with unique values and 0 duplicate
  rows. Each non-key column has 1 null (source blank/aggregate structure), preserved.
  Parsed with `csv_profile: {skip_rows: 1, delimiter: ';'}` due to title preamble,
  UTF-8 BOM, semicolon delimiter, leading tabs and comma decimals; raw bytes unchanged.
  Literal `-` missing markers and aggregate/referral rows are preserved, not
  attributed to municipalities. Units are tonnes (`t`) and `%` in column names; no
  values were converted or imputed.
- Limitations: administrative declarations, not direct measurements; ragged rows and
  calculation notes require review; no health/causal interpretation. Publication
  eligibility not cleared.

## 2. ARPAT Toscana — validated air-quality ZIPs (AR 2008, FI 2008, AR 2015, FI 2024)

- Landing: `https://www.arpat.toscana.it/datiemappe/qualita-dellaria-dati-orari`
  (HTTP 200; lists province-year CSV/XLS ZIPs 2008–2025; 2025 files are under the
  `2026/05` uploads path and 2008–2024 under `2025/08`).
- Actual direct URLs, each curl-verified HTTP 200 `application/zip` with matching
  Content-Length and acquired via `edh download`::
  - `https://www.arpat.toscana.it/app/uploads/2025/08/AR_DATI_QA_2008_CSV.zip`
  - `https://www.arpat.toscana.it/app/uploads/2025/08/FI_DATI_QA_2008_CSV.zip`
  - `https://www.arpat.toscana.it/app/uploads/2025/08/AR_DATI_QA_2015_CSV.zip`
  - `https://www.arpat.toscana.it/app/uploads/2025/08/FI_DATI_QA_2024_CSV.zip`
- Licence/reuse evidence (important discrepancy): ARPAT legal notice
  `https://www.arpat.toscana.it/note-legali` (HTTP 200) says website contents are by
  default **CC BY-NC-SA 4.0**, with CC BY 4.0 for vector databases unless otherwise
  specified. The brief's open-data URL
  `https://www.arpat.toscana.it/open-data/open-data-sulla-qualita-dellaria` returned
  HTTP 200 but redirected to `https://api.arpat.toscana.it/swagger/aria/` (734-byte
  Swagger UI HTML), so the claimed IODL 2.0 licence could not be verified. Catalogue
  entries therefore record `CC-BY-NC-SA-4.0` with a non-commercial restriction and
  explicit note that dataset-specific IODL 2.0 is unverified; human review required
  before reuse.
- Declared vs observed coverage: landing page describes hourly data; ZIPs contain one
  CSV per station-pollutant. Observed:
  - AR 2008: 20 members, 4 stations (AR-CASA-STABBI, AR-PIAZZA-REPUBBLICA,
    AR-VIA-ACROPOLI, AR-VIA-FIORENTINA), 6 parameters (CO, NO, NO2, NOX, O3, PM10).
  - FI 2008: 70 members, 14 stations, 8 parameters (CO, NO, NO2, NOX, O3, PM10, PM2.5,
    SO2).
  - AR 2015: 16 members, 3 stations (AR-ACROPOLI, AR-CASA-STABBI, AR-REPUBBLICA),
    7 parameters (CO, NO, NO2, NOX, O3, PM10, PM2.5).
  - FI 2024: 44 members, 8 stations (FI-BASSI, FI-BOBOLI, FI-FIGLINE, FI-GRAMSCI,
    FI-MOSSE, FI-SCANDICCI, FI-SETTIGNANO, FI-SIGNA), 13 parameters including benzene,
    toluene and xylenes.
  - Temporal resolution is **mixed**: gas/NOx members have hourly rows (8,784 in leap
    years 2008/2024; 8,760 in 2015), while PM10/PM2.5 members have one daily average
    row per day (366 in leap years; 365 in 2015). 0 duplicate rows and 0 all-null rows
    across members. Source CSVs are `latin-1`, not UTF-8; profiler records
    `profile_source_encoding: latin-1`.
- Units/flags: units embedded in column headers (`µg/m³`; `mg/m³` for CO; `µg-NO2/m³`
  for NOx); missing/invalid values are literal `NaN` in text fields (not SQL NULL),
  flagged by `VALIDITA'` (`1=valido, 0=invalido`); preserved as strings without
  imputation. Profile columns show distinct values and 0 SQL nulls.
- Limitations: mixed hourly/daily tables must not be pooled as homogeneous hourly
  series; station/parameter coverage varies by year/province; default licence is
  non-commercial and dataset-specific licence unresolved; publication eligibility not
  cleared.

## 3. ARPA Puglia — RRQA Meteo Andria 2024

- Package metadata verified via CKAN:
  `https://dati.puglia.it/ckan/api/3/action/package_show?id=dati-meteo-rrqa-2024`
  (HTTP 200 JSON, `license_id: CC-BY-4.0`, title "Meteo - Monitoraggio dati RRQA Meteo
  - anno 2024", 19 per-station CSV resources plus PDF/API docs). Landing page
  `https://dati.puglia.it/ckan/dataset/dati-meteo-rrqa-2024` redirects to
  `https://dati.puglia.it/v2/dataset/dati-meteo-rrqa-2024` (catalogued effective URL).
- Actual direct URL: `https://dati.arpa.puglia.it/Meteo/dati_rrqa.jsp?id_station=11&year=2024`
  (HTTP 200, 824,266 bytes; server sends `Content-Type: application/json; charset=utf-8`
  despite a comma-separated CSV body). Acquired via `edh download`; SHA-256 and size
  match manifest.
- Declared vs observed coverage: CKAN resource "Stazione RRQA Meteo Andria (BT)",
  year 2024. Observed 8,784 hourly rows (leap year), 19 columns, 0 duplicate rows;
  latitude/longitude constant per station. Columns cover temperature, humidity,
  precipitation, wind speed/direction, global solar radiation, atmospheric pressure
  plus per-variable validation codes (`cod_validazione_*`).
- Missingness: null counts 46–58 for temperature/humidity/precipitation/radiation/
  pressure; wind speed and wind direction are entirely null (8,784/8,784) while their
  validation codes remain populated; preserved as-is. Units are not in the CSV header
  and require the package documentation PDF.
- Limitations: one of 19 station resources (deliberate small subset); meteorological
  observations only, not pollutant concentrations; no health or pollution inference;
  publication eligibility not cleared.

## 4. EEA Air Quality E1a — Italy, January 2023

- Landing/documentation:
  `https://www.eea.europa.eu/en/datahub/datahubitem-view/778ef9f5-6293-4846-badd-56a29c70880d`
  and `https://eeadmz1-downloads-webapp.azurewebsites.net/content/documentation/How_To_Downloads.pdf`.
- Summary check: POST `https://eeadmz1-downloads-api-appservice.azurewebsites.net/DownloadSummary`
  returned HTTP 200 JSON `{"numberFiles":3313,"size":2550}` on 2026-12-31; as noted in
  the existing 2024-01 entry, this endpoint ignores requested dates/aggregation and
  does not establish filtered completeness.
- Actual download: POST
  `https://eeadmz1-downloads-api-appservice.azurewebsites.net/ParquetFile/dynamic`
  with `countries=["IT"]`, `cities=[]`, `pollutants=["NO2","PM10","PM2.5","O3","SO2","CO","C6H6"]`,
  `dataset=2`, `dateTimeStart=2023-01-01T00:00:00Z`,
  `dateTimeEnd=2023-02-01T00:00:00Z`, `aggregationType=hour`, `compress=true`,
  bounded by `max_bytes=100000000`. Response HTTP 200, `application/zip`,
  Content-Length 42,933,342 bytes, containing 1 Parquet member
  `E1a/data.parquet` (expanded 50,246,619 bytes).
- Licence: `CC-BY-4.0` (inherited EEA AQ data standard reuse claim from existing
  `eea-air-quality-it-2024-01` catalogue entry; human review required).
- Declared vs observed coverage: requested Italy, 7 pollutants, hourly, Jan 2023.
  Observed 1,342,739 rows, 1,810 sampling points, 744 hourly start/end timestamps
  (2023-01-01 00:00 to 2023-02-01 00:00), 7 integer pollutant codes, 1 aggregation
  type (`hour`), 0 duplicate rows. Units observed: `ug.m-3` (1,201,667 rows) and
  `mg.m-3` (141,072 rows; CO). Verification=1 for all rows; Validity codes
  `1: 1,184,425`, `-1: 87,461`, `2: 36,853`, `3: 32,922`, `-99: 1,078`.
  `DataCapture` is 100% null (1,342,739). Value range min `-9999`, max `3158.6`;
  negative values 90,172; `-9999` values 88,536. All raw flags/values preserved
  without interpretation.
- Limitations: one calendar month bounded extract; summary counts do not verify
  filtered completeness; integer pollutant codes need mapping from EEA documentation
  before analytical use; sentinel/negative values and validity flags require review;
  publication eligibility not cleared.

## Failed, anomalous or skipped endpoints

- `https://www.arpat.toscana.it/open-data/open-data-sulla-qualita-dellaria`:
  HTTP 200 redirect to `https://api.arpat.toscana.it/swagger/aria/` (734-byte Swagger
  HTML); no IODL 2.0 or dataset licence text found. Claimed IODL 2.0 **unverified**.
- `https://www.arpat.toscana.it/app/uploads/2026/05/AR_DATI_QA_2024_CSV.zip`:
  HTTP 404 (2024 releases are under `2025/08`, not `2026/05`); the working 2024 URL
  was verified and acquired.
- Puglia station endpoint sends `application/json` Content-Type for a CSV body;
  content verified and profiled as CSV. Not a download failure.
- EEA `DownloadSummary` returns the same unfiltered counts (`numberFiles: 3313`,
  `size: 2550`) regardless of requested dates; actual filtered export succeeded.
- Known blocked endpoints from briefing were not retried: water.discomap.eea.europa.eu
  (403), industry.eea.europa.eu (503), ARPAT water CSVs (404), ARPAE dataset page
  (404).
- Deliberately skipped in the time-box: ARPA Lombardia Socrata meteo (licence
  metadata not checked), ISPRA land-consumption indicator tables (no small direct
  file checked), ISPRA waste years ≤2019 (not attempted; 2020–2023 acquired),
  remaining ARPA Puglia stations and ARPAT province-years (not attempted).

## Validation

- `load_catalogue(Path("catalog/datasets"))` succeeded on 2026-12-31 with 137 total
  catalogue entries (including 10 new Stream C entries).
- All 10 raw snapshots re-hashed from disk and matched manifest SHA-256 and size.
- All 10 profiles show `technical_validation.all_files_profiled: true` and
  `checksum_verified: true`; `scientific_validation: not_performed`.
- Targeted offline tests: `tests/test_sprint_environment.py`.
