# Acquisition operator handoff (2026-12-29)

Scope: concise acquisition specifications for documented leads identified by the
Researcher during the Municipality, GRINS station and TERMS milestones. **No
payload was acquired by agents**, no raw archive file was modified, and no
blocked endpoint was retried without new evidence. Acquisition remains under
operator control: write only under `environmental-data-storage/` through the
existing `staging/`, `raw/<dataset-id>/<snapshot-id>/`, `profiles/`, `logs/` and
`metadata/` layout, preserve prior snapshots, record the exact source URL,
retrieval time, content digest, byte size, media/format and licence evidence,
and keep temporary or derived files outside Git and outside immutable raw
snapshots.

Common requirements for every item: explicit operator permission for outbound
network access to the listed publisher domain and write access to the shared
archive; deterministic manifest + receipt; bounded transfer/expiry; no
modification of existing snapshots; no automatic catalogue claim of source
completeness; licence/terms saved beside metadata; validation results recorded
in a new receipt. Existing source bytes, receipts and pinned evidence remain
unchanged.

## 1. National hydrography — MASE Geoportale Nazionale WFS

- **Official source:** MASE Geoportale Nazionale, `http://wms.pcn.minambiente.it/ogc`
  (`map=/ms_ogc/wfs/Aste_fluviali.map`, `service=WFS&request=GetCapabilities`);
  sibling WMS `map=/ms_ogc/WMS_v1.3/Vettoriali/Aste_fluviali.map`.
- **Exact layers:** `ID.RETICOLO.FIUMI_PRINCIPALI_SECONDARI`,
  `ID.RETICOLO.FIUMI_TORRENTI`, `ID.RETICOLO.CORSI_ACQUA` (1:250,000),
  `ID.RETICOLO.ELEMENTI_IDRICI` (1:10,000).
- **Format/coverage:** WFS 1.1.0 advertises GML 3.1.1 (`text/xml; subtype=gml/3.1.1`),
  EPSG:4326, national extent; metadata revision 2013-01-23, flagged
  `notConformant`; HTTP-only; no declared size.
- **Licence:** capabilities fees/access fields blank. AGID HVD guidance cites
  CC BY 4.0 for the national 1:250,000 hydrography; **verify the official legal
  notice before publication** and record the exact notice used.
- **Method:** save GetCapabilities XML/GML; request GetFeature per layer in
  bounded page/bbox requests (Italy bbox, EPSG:4326, `srsName=EPSG:4326`);
  never proxy WFS at request time.
- **Validation:** XML/GML parse; expected layer names/CRS; feature count and
  native bounds per layer; geometry validity/null accounting; preserve source
  attributes/identifiers; compare requested BBOX counts against publisher
  totals only where documented.
- **Archive destination:** `raw/mase-reticolo-idrografico-<layer>/<snapshot-id>/`
  with `metadata/` sidecar; operator assigns snapshot ID and manifest.
- **Permissions:** archive operator outbound HTTP and archive write; read-only
  analysis only. **Status:** live endpoint confirmed, licence/legal notice to
  verify; no payload acquired.

## 2. Groundwater chemistry — ARPAE Emilia-Romagna (Opendatasoft)

- **Official source:** `https://dati.arpae.it/explore/dataset/acqua-chimismo-sotterranee/`
  and metadata API
  `https://dati.arpae.it/api/explore/v2.1/catalog/datasets/acqua-chimismo-sotterranee`.
- **Distribution:** Opendatasoft v2.1 CSV/JSON export (records/offset or export
  endpoint); documented 1,420,869 records; fields `codice_rer`, `data`,
  `parametro`, `valore_numerico`, `valore_testo`, `simbolo_soglia`,
  `unita_misura`; weekly update; modified 2026-11-16.
- **Coverage:** title/description say 2010–2025; DCAT temporal says
  1987–ongoing — record both claims; do not assert a reconciled period.
- **Licence:** CC BY 4.0 (record exact metadata/licence).
- **Estimated size:** large (1.4M rows; likely hundreds of MB CSV); use bounded
  export/pagination and verify complete row count against API total.
- **Method:** save catalogue metadata JSON; bounded paginated CSV/JSON export;
  record request/response headers and row count; no live queries at serving
  time.
- **Validation:** row count vs API total (if available), field schema, UTF-8,
  duplicate/repeat audit, preserve qualifiers/units/raw text and numeric
  fields separately; no unit conversion or censoring interpretation.
- **Archive destination:** `raw/arpae-acque-chimismo-sotterranee/<snapshot-id>/`.
- **Secondary lead:** `acqua-fiumi-monitoraggio-2020-2025` and
  `acqua-fiumi-monitoraggio-2010-2019` listed in the same catalogue (not
  individually verified; same metadata-first procedure).
- **Permissions:** archive operator outbound HTTPS and archive write.
  **Status:** metadata live confirmed; no payload acquired.

## 3. Groundwater analytical results — ARPAC Campania (CKAN)

- **Official source:** `https://dati.arpacampania.it/en/dataset/monitoraggio-acque-sotterranee-s12`
  (CKAN dataset “Monitoraggio chimico acque sotterranee”).
- **Distribution:** annual CSV resources 2002–2025; verified 2023 resource page
  and datastore dump example
  `https://dati.arpacampania.it/en/datastore/dump/fb046dec-503f-49c1-a33e-367a5f740180`;
  fields `COD_STAZ`, `DATA_PRELIEVO`, `DESC_INQ`, `UN_MISURA`, `MISURA`;
  update notice 05.05.2025, page modified 13 May 2026.
- **Licence:** CC BY 4.0 (record resource/package metadata).
- **Method:** CKAN `package_show` metadata JSON plus per-year CSV/dump
  downloads; prioritize 2023–2025 then historical years; validate each year
  independently and sum only with explicit per-year snapshot references.
- **Validation:** row counts, field schema, encoding, station/date/analyte/unit
  preservation, qualifier tokens (e.g. `<`), missing/blank distinction, no
  merging across years.
- **Archive destination:** `raw/arpac-campania-acque-sotterranee-<year>/<snapshot-id>/`
  (or one dataset snapshot if operator policy treats the annual series as one
  package; document exact resource URLs).
- **Permissions:** archive operator outbound HTTPS and archive write.
  **Status:** dataset/resource pages confirmed; no payload acquired.

## 4. PFAS monitoring — Arpa Piemonte (ArcGIS REST)

- **Official source:** metadata
  `https://www.geoportale.piemonte.it/geonetwork/auth/api/records/arlpa_to:01.02.20-D_2023-10-18-18:09`
  and ArcGIS REST
  `https://webgis.arpa.piemonte.it/server/rest/services/acqua/PFAS_acque/MapServer`.
- **Distributions/layers:** point layer id 5; tables id 10 PFAS – Misure,
  id 9 PFAS – Anagrafica sostanze, id 11 PFAS – Misure – Data; formats
  JSON/GeoJSON/PBF; EPSG:32632; since 2021, 19 PFAS; weekly update (per
  metadata/publisher page).
- **Licence:** CC BY 4.0 (record metadata XML and attribution).
- **Method:** save metadata XML and MapServer JSON; query layers with
  `resultOffset`/`resultRecordCount` (maxRecordCount 2000 per response) until
  pagination complete; preserve source object IDs and raw attribute names.
- **Validation:** geometry/count/bounds for point layer; table referential
  integrity (station/substance/date keys where present); duplicate/missing
  audit; keep PFAS substance labels/units/qualifiers verbatim; no regulatory or
  exposure inference.
- **Archive destination:** `raw/arpa-piemonte-pfas-acque/<snapshot-id>/`.
- **Permissions:** archive operator outbound HTTPS and archive write.
  **Status:** metadata/REST live confirmed; no payload acquired.

## 5. PFAS groundwater 2023 — ARPA Lombardia (XLSX)

- **Official source:** `https://www.arpalombardia.it/dati/2023/acqua/dati-pfas-2023-acque-sotterranee/`
  (published 31/12/2024); XLSX link
  `https://www.arpalombardia.it/media/fwsdqgd0/dati_pfas_2023_acque_sott.xlsx`.
- **Format/coverage:** XLSX, 2023 groundwater PFAS dataset; size not verified.
- **Licence:** terms point to ARPA data/logo regulation; **no explicit CC
  licence confirmed** — obtain licence/rights clarification before acquisition
  or public reuse. If preserved internally for analysis, mark withheld and
  unresolved rights in metadata.
- **Validation:** workbook inventory/sheet selection, raw cell preservation,
  formula/cache separation, analyte/unit/matrix/qualifier preservation.
- **Archive destination:** `raw/arpa-lombardia-pfas-acque-sotterranee-2023/<snapshot-id>/`
  (only after rights/operator decision).
- **Permissions:** archive operator HTTPS + archive write; legal/rights
  confirmation gate. **Status:** documented lead only; no payload acquired.

## 6. PFAS indicator — ARPA Toscana (aggregated, secondary)

- **Official source:** `https://dati.toscana.it/dataset/percentuale-delle-stazioni-di-monitoraggio-delle-acque-e-del-biota-con-residui-di-pfas`;
  CSV link
  `https://www.arpat.toscana.it/datiemappe/dati/percentuale-stazioni-monitoraggio-acque-con-residui-di-pfas/attachment_download/csv`.
- **Coverage/format:** 2018–2022, CSV+PDF, CC-BY (record release 11-11-2022,
  modified 13-10-2023); aggregated percentage of stations, **not raw
  concentrations**; low priority/secondary.
- **Method/validation:** save metadata JSON/CSV/PDF; preserve aggregate label and
  denominator; never attribute aggregate percentages to stations or
  municipalities; no concentration reconstruction.
- **Archive destination:** `raw/arpat-toscana-pfas-indicatore-2018-2022/<snapshot-id>/`.
- **Permissions:** archive operator HTTPS and archive write. **Status:** metadata
  page confirmed; no payload acquired.

## 7. Documentary vocabulary — EFSA SSD2 catalogues (not environmental data)

- **Official source:** EFSA SSD2 catalogue concept DOI
  `https://doi.org/10.5281/zenodo.779880`, current v10
  `https://doi.org/10.5281/zenodo.18429596` (`DCF_catalogues.zip`,
  `catalogue_list.xlsx`, CC BY 4.0; published 2026-01-30).
- **Why:** the acquired Italy 2024 pesticide ZIP contains only the data CSV, no
  SSD2 dictionary; release/version matching to the 2024 data is unverified.
- **Method/validation:** operator acquisition of catalogue release/version with
  exact DOI/version metadata; verify files, hash, encoding and catalogue
  identifiers; record that any label mapping is source-vocabulary evidence only,
  not an approved EDH semantic identity or release match.
- **Archive destination:** `environmental-data-storage/metadata/vocabularies/efsa-ssd2/<version>/`
  (or operator-approved location outside raw snapshots; do not mix with raw
  dataset snapshots).
- **Permissions:** archive operator HTTPS + metadata write; licence CC BY 4.0.
  **Status:** documented lead; not acquired.

## 8. EEA Waterbase Water Quality ICM 2026 — do not retry without new evidence

- Edition page
  `https://www.eea.europa.eu/en/datahub/datahubitem-view/fbf3717c-cd7b-4785-933a-d0cf510542e1`
  returned 200 (record UUID `82e194cc-2506-411c-b341-9eb50b6ad5e0`,
  Prod-ID `DAT-240-en`, coverage 1900–2025, formats CSV/TXT/SQL/SQLite);
  direct download `https://sdi.eea.europa.eu/data/82e194cc-2506-411c-b341-9eb50b6ad5e0`,
  SDI catalogue API and Discodata returned 503 on 2026-12-29.
- **Action:** retain as unverified; do not substitute an older edition or repeat
  the same endpoints until the publisher confirms availability or a documented
  alternative is found.

## 9. Terra Italia v2 activation review (2026-12-29) — new findings

This review inspected already-acquired snapshots and shortlisted only items
that directly block citizen-facing environmental visualizations. No existing
snapshot was modified. These leads are consolidated here for the archive
operator; endpoints that returned 403/503 were not retried.

### 9.1 EEA air-quality monitoring station metadata (blocked, operator only)

- **Need:** station latitude/longitude and active-period metadata for the 648
  EEA station codes in `eea-air-quality-it-2024-01` (snapshot
  `64715d53d565486f03775e5fb72dccf41419b719203937697f2d91c39f9ff866`). The
  acquired Parquet has observations only; `Samplingpoint` embeds the code
  (`IT/SPO.IT0592A_…`).
- **Official leads attempted on 2026-12-29 (no retry):**
  - `https://air.discomap.eea.europa.eu/arcgis/rest/services/AirQuality/AirQualityDownloadServiceEUMonitoringStations/MapServer` → HTTP 403.
  - `https://discomap.eea.europa.eu/App/AQViewer/index.html?fqn=Airquality_Dissem.b2g.measurements` → HTTP 403.
  - `https://sdi.eea.europa.eu/catalogue/srv/api/records/09637656-c7e0-4091-aac3-1c67358cbe90` and `/catalogue/api/records/...` → HTTP 503.
  - `https://dd.eionet.europa.eu/vocabulary/aq/{pollutant,observationvalidity,observationverification}/` → pollutant list reachable via downloads API `/Pollutant`; observation validity/verification vocabularies returned 503.
- **Interim internal handling:** 632/648 EEA station codes match the existing
  GRINS registry (`grins-aqclim-station-registry`, CC BY 4.0) after stripping
  the documented `STA.` prefix. The prototype uses this as a disclosed
  candidate coordinate crosswalk, lists the 16 unmatched codes in quality
  metadata, and shows no station for them. Pollutant code mapping was taken
  from the official EEA `/Pollutant` endpoint (1 SO2, 5 PM10, 7 O3, 8 NO2,
  10 CO, 20 C6H6, 6001 PM2.5) on 2026-12-29.
- **Operator action:** acquire the EEA monitoring-station geometry release
  under CC BY 4.0 into
  `raw/eea-air-quality-monitoring-stations/<snapshot-id>/` with manifest,
  license evidence and CRS/active-period metadata; then replace the candidate
  crosswalk.

### 9.2 EFSA SSD2 and FoodEx2 vocabulary labels (retrieved to scratch, not archived)

- **SSD2 catalogues:** Zenodo record `18429596` (`DCF_catalogues.zip` 55,767,684
  bytes, sha256 `3f97cc55e08f27e6d9d118771cc0cc2ac06ab050500b7a938d570624b0766f1b`,
  CC BY 4.0; `catalogue_list.xlsx` 20,990 bytes). Used to label PARAM (297/297
  chemical and 651/651 pesticide codes), UNIT (9 codes), PARAMTYP, RESEVAL,
  COUNTRY and EXPRRES codes. Catalogue version is 2026-01-30 / PARAM 17.0;
  not release-matched to the 2024 dataset.
- **FoodEx2 MTX 12.0:** `https://github.com/openefsa/foodex2-sca-backend/blob/master/api/data/mtx/MTX_12.0.xlsx`
  (2,490,382 bytes, sha256 `2e5ae6e9161b58aa3b86a4f73182a00bfb2eff883bd5245abf2d0e13ff8d7eb5`).
  Covers 944/945 chemical food codes and 333/333 pesticide food codes; code
  `A19EK` remains unmapped/raw. The repository declares no licence
  (`NOASSERTION`), so internal lookup only and publication/redistribution is
  withheld pending rights clarification and a release-matched official
  FoodEx2 catalogue.
- **Current location (outside archive and Git):**
  `/home/aygun/Documents/Environmental-Data-Hub/ws3-review/citizen/vocab/efsa_vocab.json`
  (78,820 bytes; subset maps + provenance/hashes).
- **Operator action:** decide whether to store the SSD2 catalogue under
  `environmental-data-storage/metadata/vocabularies/efsa-ssd2/<version>/`
  per section 7 and obtain an explicit licence/release decision for FoodEx2.

### 9.3 ARPA Puglia drinking water 2024/2025 (documentary clarification)

- 2023 resource (`arpa-puglia-acque-potabili-2023`, snapshot
  `78fbb801ccab52ea239349f4adddc6a5752ae75074a966828de4d85175b55f96`) contains
  115,843 analytical records (205 parameters, 229 comuni) and supports the
  non-geographic 2023 dashboard.
- 2024 resource (`arpa-puglia-acque-potabili-2024`) has 1,939 rows of 5
  columns and 2025 (`arpa-puglia-acque-potabili-2025`) has 1,953 rows of 9
  columns (intake/acceptance/product fields) with no analytical results or
  coordinates. They are not visualizable as contamination data.
- **Operator action:** ask ARPA Puglia / Regione Puglia where the 2024–2025
  analytical results are published (if any), and whether sampling-point
  coordinates or an official municipal/sampling-point crosswalk exists.

### 9.4 National hydrography still missing (unchanged lead)

- MASE Geoportale Nazionale WFS (section 1) remains unacquired; without river
  geometries the prototype shows ARPA Veneto/FVG river sampling points, not
  river lines. No retry attempted.

### 9.5 Other leads retained from sections 1–8

- ARPAE Emilia-Romagna groundwater, ARPAC Campania groundwater, ARPA Piemonte
  PFAS, ARPA Lombardia PFAS 2023, ARPA Toscana PFAS indicator, EFSA SSD2
  catalogue: unchanged status from the sections above.
- EEA Waterbase ICM 2026: still do not retry without new evidence.
