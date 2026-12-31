# Stream D — local snapshot recovery and missing-domain acquisitions (2026-12-31)

All work is internal profiling only. Publication eligibility is **not cleared** for any
dataset in this report.

## Before / after evidence

- Before: `edh` had no local-import command; the catalogue had no recovered WISE WFD 2022
  Italian status entry and no entries for the three missing-domain acquisitions below.
  At the start of this stream `ls ../environmental-data-storage/raw | wc -l` returned 86
  dataset directories (other streams were active concurrently; this is not a clean global
  before/after measure).
- After: `src/edh/importing.py` and `edh import-snapshot` exist; four immutable snapshots
  and four profiles were added to external storage (`../environmental-data-storage`).
  `ls ../environmental-data-storage/raw | wc -l` returned 114 (includes other streams'
  concurrent additions). All four Stream D datasets appear as `profiled` in `edh list`.
- New raw bytes added by this stream: 3,664,945 bytes (~3.50 MiB): WISE 3,556,626;
  Veneto 249; Trentino 32,703; Liguria 75,367. Well below the 150 MiB budget.
- Tests run: `.venv/bin/python -m pytest tests/test_local_import.py -q` → **6 passed**
  (last run 2026-12-31). Full `pytest` was not run because other streams were mid-write;
  `edh status`/`coverage` were not run concurrently.

## Local snapshot import capability

Implemented in `src/edh/importing.py`:

- `import_snapshot(dataset, root, source_path, *, provenance_note, expected_sha256=None,
  original_retrieved_at=None, original_source_url=None, cap=...)` requires a catalogued
  distribution and non-empty provenance; rejects missing/empty files, HTML masquerading
  as data, invalid signatures via existing `acquire.validate_payload`, invalid UTF-8 JSON
  and non-list JSON `records` fields.
- Verifies SHA-256 and optional expected checksum; copies raw bytes unchanged into
  `raw/<dataset_id>/<snapshot_id>/<distribution.filename>` under
  `FileLock(root / ".storage.lock")`, with atomic staging rename and `check_space`.
- Snapshot ID is deterministic from request key + distribution version + SHA-256.
  Existing snapshots are integrity-checked and returned (idempotent, never overwritten);
  another snapshot of the same dataset with identical bytes is reused.
- Manifest is compatible with `edh` snapshots and records: `dataset_id`, `snapshot_id`,
  `source_url` (original upstream URL), `original_source_url`, `filename`, `format`,
  `size_bytes`, `sha256`, `logical_content_sha256`, `logical_content_digest_version`,
  `retrieved_at` (import time), `version`, `license`, `attribution`, `subset`, `crs`,
  `request_fingerprint`, `request_method: "local_recovery"`, `recovered_from`,
  `original_retrieved_at`, `upstream_downloaded_at` (when provided) and
  `import_verified: true`.

CLI invocation (`src/edh/cli.py`; existing commands unchanged):

```bash
.venv/bin/edh --storage ../environmental-data-storage import-snapshot <dataset_id> \
  --source <path> --provenance "<provenance text>" \
  [--expected-sha256 <sha256>] [--upstream-downloaded-at <timestamp>] \
  [--original-source-url <url>]
```

The command works for non-eligible datasets with a distribution (for example
`access_status: documented`). Regression tests in `tests/test_local_import.py` cover
checksum/provenance fields, byte preservation, idempotent re-import, identical-byte reuse
across request keys, HTML/invalid-JSON/checksum/provenance rejection, tamper detection
without overwrite, CLI invocation for a documented dataset, JSON records wrapper profiling
after import, and catalogue loading/eligibility.

Profiling support for `.json` wrapper objects with `records` was added concurrently by
another builder in `src/edh/profile.py`; this stream did not modify that file.

## WISE WFD 2022 Italian river status recovery

Catalogue entry: `catalog/datasets/sprint-recovery.yaml`
(`eea-wise-wfd-2022-it-status-recovered`, `access_status: documented`, `domain: water`,
`license: CC-BY-4.0`, human review required).

- Recovery provenance: read-only AcquePulite reference clone at commit
  `8295e58b9aee05137cae8c88098d1eacfb4bf348`, relative file
  `backend/data/regional/wise-wfd-2022-it-status.json` (wrapper object with `metadata`
  and `records`). The original EEA ArcGIS endpoint
  (`https://water.discomap.eea.europa.eu/arcgis/rest/services/WISE_WFD/WFD2022_SurfaceWaterBody_WM/MapServer/2`)
  returned HTTP 403 on 2026-12-31 and was not independently re-fetched.
- Embedded wrapper metadata observed: title "WISE WFD 2022 Italian river ecological and
  chemical status", version "2022 third River Basin Management Plan", license
  "EEA standard re-use policy / CC BY 4.0", `downloaded_at`
  `2026-08-20T23:44:22.786Z`, `records: 6876`, same `source_url`.
- Snapshot: `bd6222831dba3a8767141784b8e68a08a07c57ddc531f76201f3d28bd23594a0`;
  size 3,556,626 bytes; SHA-256
  `73b4c6fd3980c6c5c214f7ae15eb473cdd38bcaf08c6d5551ae1526c953e8887`; retrieved/imported
  `2026-12-31T05:47:32.124610+00:00`; `request_method: local_recovery`;
  `upstream_downloaded_at: 2026-08-20T23:44:22.786Z`; `import_verified: true`.
- Raw: `../environmental-data-storage/raw/eea-wise-wfd-2022-it-status-recovered/bd6222831dba3a8767141784b8e68a08a07c57ddc531f76201f3d28bd23594a0/wise-wfd-2022-it-status.json`
  and `manifest.json`.
- Profile: `../environmental-data-storage/profiles/eea-wise-wfd-2022-it-status-recovered/bd6222831dba3a8767141784b8e68a08a07c57ddc531f76201f3d28bd23594a0/profile.json`
  (plus `metadata.yaml`, `manifest.json`, `README.md`).
- Profile results: `all_files_profiled: true`, `record_count: 6876`, 16 columns, 0
  duplicate rows, 0 all-null rows, every column has 0 null values in observed records.
  `cYear` is 2022 for all 6,876 records; `countryCode` is `IT` for all records;
  `euSurfaceWaterBodyCode` has 6,876 distinct values. Preserved source label counts
  (no semantic relabelling): `swEcologicalStatusOrPotentialValue` = `2`: 2669, `3`: 2015,
  `4`: 1007, `Unknown`: 666, `1`: 304, `5`: 215; `swChemicalStatusValue` = `2`: 5346,
  `3`: 897, `Unknown`: 633; `swChemicalStatusValueWithoutUPBT` = `2`: 5685,
  `Unknown`: 633, `3`: 558. Profile records `cYear_range`, dynamic `status_fields`
  (3 fields discovered by name), and wrapper metadata structure (nested `metadata` is
  recorded as a non-scalar wrapper key; no semantics invented).
- Limitations: wrapper snapshot, not confirmed raw EEA export bytes; AcquePulite may have
  transformed/normalised fields; EEA endpoint HTTP 403; preserve labels as supplied and do
  not aggregate statuses or infer compliance/health/causal meaning; catalogue matrix is
  "rivers and lakes" while snapshot title/records describe Italian river status; publication
  eligibility not cleared.

## Verified missing-domain acquisitions

### ARPA Veneto — municipal acoustic zoning governance (September 2024)

Catalogue entry in `catalog/datasets/sprint-missing-domains.yaml`:
`arpa-veneto-comuni-zonizzazione-acustica-2024` (`domain: industrial`,
`access_status: verified_headers`, `license: CC-BY-4.0`, human review required).

- Source/landing page:
  `https://www.arpa.veneto.it/dati-ambientali/open-data/agenti-fisici/comuni-con-piano-di-classificazione-acustica-approvato`
  (HTTP 200; page states "Questa opera è distribuita con licenza Creative Commons
  Attribuzione 4.0" / CC BY 4.0 and "aggiornamento al 30 settembre 2024").
- Direct URL:
  `https://www.arpa.veneto.it/dati-ambientali/open-data/file-e-allegati/agenti-fisici/zonizzazione-acustica/n-_comuni_per_provincia_zonizzazione-acustica_agg_sett_2024_2.csv/@@download/file`
  → final URL same; HTTP 200, `text/csv; charset=utf-8`, Content-Length 249,
  Content-Disposition filename `2024_totali_comuni_zonizzati_per_provincia.csv`.
  (Bare host `arpa.veneto.it` failed DNS resolution in this environment; canonical
  `www.arpa.veneto.it` worked.)
- Snapshot `2c97afbdc4545096e3a708d7ed3d107567b74e09452fb1929ebcbb08934c7d6f`;
  retrieved `2026-12-31T05:47:37.273248+00:00`; 249 bytes; SHA-256
  `df9414fcfc21e31fa6a35791ebf110da77fa2d1e4317d68fb55135d50253105d`.
- Profile: 3 data rows × 8 text columns, 0 missing values, 0 duplicate rows, no flags or
  units columns. Source UTF-8 BOM preserved; header row is `2024` + seven province names
  (Belluno, Padova, Rovigo, Treviso, Venezia, Verona, Vicenza); three rows are municipal
  counts (all municipalities, approved zoning plan, non-approved zoning plan).
- Limitations: governance indicator only — not noise exposure, measured levels, limit
  exceedances or compliance; aggregate province counts; publication eligibility not cleared.

### APPA Trentino — environmental gamma dose rate in air

Catalogue entry: `appa-trento-radioattivita-gamma-ambientale` (`domain: air`,
`access_status: verified_api`, `license: CC-BY-4.0`, human review required).

- Metadata: `https://dati.trentino.it/api/3/action/package_show?id=radioattivita-nellaria-rateo-di-dose-gamma-ambientale`
  returned HTTP 200 success; `license_id: cc-by`, `license_title` "Creative Commons
  Attribution 4.0"; one CSV resource (`last_modified` 2022-09-23; package
  `metadata_modified` 2026-12-26T03:54:09.761067).
- Resource URL (Google Sheets pub CSV referenced by CKAN):
  `https://docs.google.com/spreadsheets/d/e/2PACX-1vSQ4zG1qCql6seGQ7GpMVIlcQKHNhevMNJZHDXk_XztbybBtwVT7y6Wuohw7-KCtK9xBLUjUIHb3zn6/pub?gid=1095929933&single=true&output=csv`
  → final URL `https://doc-00-60-sheets.googleusercontent.com/pub/2plit517she982ovllbgk7mlc8/hi45bmjoglqfvdmn1o856hh9j4/1798696055000/105250506097979753968/*/e@2PACX-1vSQ4zG1qCql6seGQ7GpMVIlcQKHNhevMNJZHDXk_XztbybBtwVT7y6Wuohw7-KCtK9xBLUjUIHb3zn6?gid=1095929933&single=true&output=csv`;
  HTTP 200, `text/csv; charset=utf-8`, Content-Disposition
  `DoseGamma-DoseGamma.csv`.
- Snapshot `a061a2a2d831dedeea2c39dea1ca10120a4505dd3fb46de8f045f6bc068ff6d5`;
  retrieved `2026-12-31T05:47:39.573175+00:00`; 32,703 bytes; SHA-256
  `c936c0f64d9edee6c42ff6ef1cd62c66f6389fc00ffd618e6b87d312bbed769f`.
- Profile: 618 data rows × 8 text columns, 0 missing values, 0 duplicate rows; columns
  `Id`, `Numero misurazione`, `Anno`, `Dal`, `Al`, and three columns labelled
  `dose gamma ambientale MINIMA/MEDIA/MASSIMA H*(10) [nSv/h]`; years 2020–2026; 618
  unique `Id` and measurement numbers; source date strings and nSv/h unit labels preserved.
  No flags/qualifier columns.
- Limitations: single fixed station in Via Lidorno 1, Trento (Settore Laboratorio APPA);
  10-day min/mean/max summaries of hourly gamma dose rate, not raw hourly measurements;
  not spatially representative; not a dose/health-risk assessment and source notes state
  no risk threshold; Google Sheets CSV hosting is a source-availability dependency;
  publication eligibility not cleared.

### Regione Liguria — reported asbestos-containing-material sites (D.M. 101/2003, 2023)

Catalogue entry: `regione-liguria-amianto-dm101-siti-2023` (`domain: industrial`,
`access_status: verified_wfs`, `license: CC-BY-4.0`, human review required).

- Metadata/page: `https://dati.regione.liguria.it/dataset/ds-275` and CKAN
  `https://dati.regione.liguria.it/api/3/action/package_show?id=ds-275` returned HTTP 200
  success; `license_id` "Creative Commons Attribuzione 4.0 Internazionale (CC BY 4.0)".
  Page states mapping of sites reported with asbestos-containing materials from public
  and private notifications, Anno 2023, Intero Territorio Ligure, Gauss Boaga Fuso Ovest,
  scala 1:5000.
- Resource choice: catalogued SHP download service URL returned HTTP 200 but only a
  951-byte HTML viewer shell; GPKG is unsupported by the profiler. Official GeoServer WFS
  layer `M2185:L7932` ("Siti") was verified (`GetCapabilities` HTTP 200) and used:
  `https://geoservizi.regione.liguria.it/geoserver/M2185/wfs?service=WFS&version=2.0.0&request=GetFeature&typeNames=M2185:L7932&outputFormat=application/json`
  → HTTP 200, `application/json;charset=UTF-8`, 75,367 bytes.
- Snapshot `096f64fc381ee7f5e5d0b073fffbfc40f28e4c4004a8b03244e9f5d1b4a507ae`;
  retrieved `2026-12-31T05:47:40.775833+00:00`; 75,367 bytes; SHA-256
  `fb76c9545fcb04ff47e1a46a2f9227502e889e565e9b649098acffb27b3c3429`; logical content
  digest (ignoring volatile WFS `timeStamp`) `7d65aa160036d47eee842c825f5a422d87773db29ad2e83c90a8c2c319e86041`.
  WFS responses carry a per-request `timeStamp` (an earlier GET differed only in this
  field); raw bytes are preserved as retrieved.
- Profile: 184 Point features, 0 null geometries, 0 duplicate feature rows, 11 properties
  with 0 missing values in observed features; properties `ID_SITO` (180 distinct),
  `PROVINCIA` (4), `COMUNE` (49), `NOME` (173), `INDIRIZZO` (171), `CAP` (52), `X` (177),
  `Y` (178), `DATA_AGG` (3), `DATA_RIL` (71), `ID` (184). Native coordinate bounds
  x 1,386,870–1,581,479; y 4,848,251–4,932,624. WFS response metadata declares
  `urn:ogc:def:crs:EPSG::3003` (Gauss Boaga Fuso Ovest); no CRS transformation applied.
- Limitations: presence/notification point layer of reported asbestos-containing-material
  sites, not fibre measurements, air concentrations, confirmed contamination, exposure or
  health-risk assessment; point geometry in native coordinates; dataset page year 2023
  while per-feature `DATA_AGG`/`DATA_RIL` vary; publication eligibility not cleared.

## Skipped or failed candidates

- **ARPAT Toscana coastal water column chemical results 2008–2024** — page
  `https://www.arpat.toscana.it/datiemappe/stato-chimico-delle-acque-marino-costiere-colonna-acqua`
  HTTP 200; CSV URL (initial host 301 → canonical `www.arpat.toscana.it`) HTTP 200,
  Content-Type `application/octet-stream`, Content-Length 42,971, Last-Modified
  2025-12-11 10:02:35 GMT. **Not acquired/catalogued**: page has no explicit dataset
  licence; ARPAT legal notice `https://www.arpat.toscana.it/note-legali` states site
  contents default to CC BY-NC-SA 4.0 and states CC BY 4.0 specifically for environmental
  databases distributed in vector format. The CSV is tabular, so the applicable licence is
  ambiguous; human legal review required before acquisition. No bytes added.
- **Regione Liguria SHP/GPKG download service URLs** —
  `https://srvcarto.regione.liguria.it/geoservices/apps/viewer/pages/apps/download/?id=2185&formato=SHP`
  returned HTTP 200, `text/html`, 951 bytes (viewer shell), not data; GPKG unsupported by
  profiler. Substituted with the official WFS GeoJSON layer above.
- **ARPA Veneto bare host** — `https://arpa.veneto.it/...` failed DNS resolution
  (`Could not resolve host`); canonical `https://www.arpa.veneto.it/...` returned HTTP 200
  and is used in the catalogue.
- **ARPAE Emilia-Romagna groundwater/INEMAR** — not attempted within the time-box; no
  resolved direct resource URL was available in the brief and the migrated-portal path was
  not verified. No same-name 404 URL was retried. No bytes added.
- **AcquePulite NUTS 2024 regions GeoJSON** — skipped as instructed: no clear
  source/licence metadata was established; not recovered. AcquePulite WISE hydrography
  GeoJSON was absent from the clone; no recovery claimed.

## Notes / blockers for humans and other streams

- Publication eligibility is not cleared for any dataset here; all carry
  `human_review_required: true` and limitations preserving source labels/units/flags.
- `catalog/registries/source-inventory.yaml` and the regional coverage registry were not
  modified because they are outside this stream's owned paths. Existing registry
  consistency tests may need registry reconciliation by the owning stream after these
  catalogue additions.
- No commit was created (`uncommitted`).
