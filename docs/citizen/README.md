# Terra Italia — citizen-facing environmental discovery (v2)

Internal, read-only citizen frontend for the Environmental Data Hub. The map is
the homepage: Italy is framed at national scale over a local Natural Earth
basemap, with the municipal land-consumption layer already drawn. Five themes
(Suolo, Aria, Acqua, Cibo, Siti contaminati) expose actual source-reported
environmental measurements or administrative classifications, with selectors,
legends, units, periods, historical charts, shareable state and progressive
method notes.

**Visibility:** `internal_only`. **Publication:** `withheld`. No public release
is authorised. The existing technical platform, explorers, APIs, sealed
bundles, archive, 22-question methodology queue and scientific gates are
preserved.

## Run locally

The prototype lives in worktree `Inquinamento-citizen/` on branch
`citizen/immersive-experience`. Derived files are built outside Git under
`ws3-review/citizen/data/` from sealed bundles, read-only archive snapshots and
an internal vocabulary file; the basemap is derived from pinned Natural Earth
public-domain sources.

From the workspace root (the parent directory containing `Inquinamento-citizen/` and `ws3-review/`):

```bash
# Build derived data if missing and start the read-only server
./start-citizen.sh

# Force a deterministic rebuild (sealed bundles + archive + basemap), then start
./start-citizen.sh --rebuild

# Check status / stop
./Inquinamento-citizen/.venv/bin/python ws3-review/citizen/run_citizen.py status
./stop-citizen.sh
```

Open **http://127.0.0.1:8870/**. The technical platform remains at
`http://127.0.0.1:8868/platform/index.html` (optional link in "Dati e metodo").
The serving process (`edh.citizen_api`) is read-only, serves only exact
allowlisted files under `web/citizen/` and `--data`, enforces CSP/security
headers and never reads the archive at serving time.

Build command (executed by `run_citizen.py` with the ws2 geo venv):

```bash
PYTHONPATH=Inquinamento-citizen/src Inquinamento-ws2/.venv/bin/python -m edh.citizen_build \
  --municipality-bundle ... --grins-bundle ... --terms-bundle ... \
  --atlas-preview ws3-review/platform/atlas-preview.json \
  --archive environmental-data-storage \
  --vocab ws3-review/citizen/vocab/efsa_vocab.json \
  --basemap-source ws3-review/citizen/basemap-source \
  --output ws3-review/citizen/data
```

`citizen_build` verifies sealed bundles through the existing query facades and
checks every consumed raw snapshot `sha256` against its `manifest.json` before
reading. Zip members are extracted to temporary directories only; the archive
is never modified. Legacy 5-argument `build_citizen_data` / `build_meta` calls
remain supported for tests. `scripts/citizen_terrain.py` reproduces the pale
terrain JPEG from the Natural Earth 1:50m shaded-relief TIFF; the generated
`terrain.jpg` is pinned in the external basemap source directory; it is
pre-warped from the Natural Earth equirectangular raster to Web Mercator
(EPSG:3857, 1680×1820 over lon [-15,41] / lat [27,66]) because MapLibre image
sources interpolate linearly in Web Mercator, and the image-source corners are
supplied in MapLibre's required top-left/top-right/bottom-right/bottom-left
order. All vector layers and environmental points remain EPSG:4326 lon/lat
converted to MapLibre Web Mercator at runtime.

## Implemented layers (19)

| Category | Layer id | Kind | Source / verified scope |
|---|---|---|---|
| Suolo | `suolo-consumo` | Municipality choropleth | ISPRA/SNPA land consumption 2025 on ISTAT 2026-01-01 boundaries; 7,892 valid geometries, 4 omitted; lexical candidate join disclosed. Default homepage layer. |
| Suolo | `suolo-rifiuti` | Municipality choropleth | ISPRA municipal waste 2024 direct records only (7,384 of 7,762 matched); referrals/aggregates never attributed; absolute tonnes. |
| Aria | `aria-eea` | `air_eea_observations` | EEA E1a verified hourly observations, Italy, Jan 2024: 1,352,057 rows, 744 hours, 648 stations, 7 pollutants (NO₂, PM10, PM2.5, O₃, SO₂, CO, C₆H₆). Raw hourly values at a selected hour; no averaging; `-9999` sentinel excluded (87,663 rows) and never plotted; negative non-sentinel values preserved; raw Validity/Verification codes; 2,232 identical station-hour collisions across sampling-point methods (PM10 1,488, PM2.5 744; 0 conflicts) collapsed and disclosed, conflicting rows fail the build; 632/648 stations mapped to GRINS registry coordinates via disclosed station-code candidate crosswalk (16 unmatched listed); official EEA pollutant vocabulary mapping; hourly SVG chart per station. |
| Aria | `aria-fvg` | `air_station_series` | ARPA FVG NO₂ (hourly daily max) and PM10 (daily) 2005–2026, 93/104 source station names (91 NO₂ / 101 PM10 retained after row-level invalid-coordinate exclusion; 2/3 stations without any valid coordinate omitted and listed), raw daily values at selected date, source flags (`dati_insuff`, `pres_superam`), yearly chart; 113,458 exact NO₂ duplicates disclosed and not weighted twice. |
| Aria | `aria-puglia` | `air_station_series` | ARPA Puglia 2023 monthly files: 74 stations, 365 days, 10 pollutants; raw daily values at selected date, daily chart; 258,055 raw rows vs 127,020 distinct (131,035 exact duplicates disclosed); source limit/exceedance/quality-class fields not used. |
| Aria | `aria-stazioni` | `station_points` | GRINS registry 744 station points (WGS84), station type; not monitoring coverage or pollution. |
| Aria | `aria-variabili` | `station_variables` | GRINS AQCLIM variable availability counts only; numeric daily series remain withheld (`ws3-grins-variable-support`). |
| Acqua | `acqua-pfas-veneto` | `water_sampling_points` | ARPA Veneto PFAS samples 2013–2026: 16,204 samples, 1,373 points, 12 curated PFAS columns/source-reported sums (4 and 30 PFAS), matrices SUPERFICIALI/SOTTERRANEE/SORGENTI O RISORGIVE, ng/L; numeric vs `< LOQ` vs `(-)` distinct and never zero; latest per point/year/matrix map + raw history and chart. |
| Acqua | `acqua-veneto-fiumi` | `water_sampling_points` | ARPA Veneto river pesticides 2010–2025: 16,902 populated samples (47,151 all-empty rows disclosed/excluded), 378 stations, 14 substances in µg/l; EPSG:3003→WGS84 latest station coordinates; censored values/limits distinct. |
| Acqua | `acqua-veneto-laghi` | `water_sampling_points` | ARPA Veneto lake pesticides 2010–2025: 847 samples, 13 stations, 12 substances; separate lake matrix; EPSG:3003→WGS84. |
| Acqua | `acqua-fvg-sotterranee` | `water_sampling_points` | ARPA FVG groundwater 2005–2025: 518,643 rows, 191 points, 17 curated parameter+unit options (Nitrati mg/l NO3 and mg/l N separate, metals, PFAS labels as published, pesticides), raw results numeric/`<...`; latest point coordinates (165 points with multiple coords disclosed). |
| Acqua | `acqua-fvg-superficiali` | `water_sampling_points` | ARPA FVG inland surface water 2006–2025 (2021 absent): 959,573 rows, 469 points; matrix selector `fiumi`/`laghi` (raw RW/LW spellings preserved in quality); 17 curated parameter+unit options; no cross-matrix mixing. |
| Acqua | `acqua-lombardia` | `water_sampling_points` | ARPA Lombardia groundwater 2016 only: 64,536 raw rows (89 exact duplicates disclosed), 356 georeferenced stations (70 without coordinates omitted), 10 curated parameters; `<`/`ne`/`nd`/`nv` distinct categories, no threshold comparison. |
| Acqua | `acqua-puglia-potabile` | `non_geo_dashboard` | ARPA Puglia drinking-water analyses 2023: 115,843 records, 205 parameters, 229 comuni, 1,189 sampling points; non-geographic counts by result status/outcome/month/top comuni; counts not compliance rates; 2024/2025 intake-only resources excluded. |
| Acqua | `acqua-indice` | `terms_index` | Existing source-term lexical index (FVG groundwater + ARPAV river pesticide headers); secondary layer, source labels only. |
| Cibo | `cibo-contaminanti-efsa` | `non_geo_dashboard` | EFSA/Ministero della Salute chemical contaminants Italy 2024: 81,576 results, 297 contaminants, 945 FoodEx2 codes; top-60 contaminant dashboards of counts by status (VAL/LOQ/CCB/LOD/BIN), unit, month, top-12 foods; no concentrations, geography, exposure or risk; labels from SSD2 catalogue + FoodEx2 MTX 12.0 (internal, non-release-matched, FoodEx2 rights unresolved). |
| Cibo | `cibo-pesticidi-efsa` | `non_geo_dashboard` | EFSA/Ministero della Salute pesticide residues Italy 2024: 937,309 results, 651 pesticides, 333 food codes; top-60 counts by VAL/LOQ, month, top-12 foods; 2024 only; no prevalence/compliance/exposure; same label caveats. |
| Cibo | `cibo-indice` | `terms_index` | Existing EFSA pesticide term index; secondary source-lexical layer. |
| Siti | `siti-mosaico` | `mosaico_points` | ISPRA MOSAICO 2024: 17,545 administrative procedure point records (17,514 distinct national IDs, 61 duplicate-ID rows disclosed), native EPSG:32632 transformed to WGS84; source contamination statuses (Contaminato 3,905; Potenzialmente contaminato 2,641; Non contaminato 10,186; In attesa di accertamenti analitici 142; Non disponibile 671), procedure statuses/types, activation dates (1,422 epoch 1970 flagged), 1,995 conventional-coordinate flags; procedure records, not unique sites, prevalence or severity; internal only. |

Basemap: local Natural Earth 1:50m/10m vectors and shaded relief (public
domain), 68 countries, 20 dissolved Italian regions, 218 lakes, 203 rivers,
580 labels (Italian city names, countries, regions, mountains, lakes, rivers)
and a pale terrain image (~800 KB total). Labels are DOM overlays; no external
glyphs, tiles or requests.

## Scientific integrity and gates

- No aggregation across time, matrices, parameters or sources; no interpolation,
  thresholds, composite scores, health-risk or exposure inference. Displayed
  classes are visualization classes (quantiles or source categories), not
  regulatory thresholds.
- Missing, sentinel (`-9999`), below-limit/`<…`, not-determined `(-)` and textual
  codes remain distinct from zero and from each other.
- EEA raw hourly values are displayed one pollutant at a time with source
  validity/verification flags and no averaging; the pending
  `air-national-eea-units-and-sentinels` decision is not bypassed (no
  aggregation/cross-pollutant comparison) and pollutant/unit mappings are from
  the official EEA vocabulary. GRINS daily numeric series stay withheld.
- Regional air/water values are source-reported raw observations; exact
  duplicates are disclosed and excluded only from display series with counts
  in quality notes. No source data are fabricated.
- MOSAICO points are administrative procedure records, not unique contaminated
  sites or severity measures; territorial coverage caveat shown; no prevalence
  or risk map.
- EFSA dashboards are counts only; no `resVal`/`resLOQ` concentration scale, no
  production geography, no exposure/risk/compliance claim, no multi-year trend.
- Puglia 2023 drinking-water counts are analysis records, not compliance rates;
  no coordinates or municipal geometry join.
- `decisions/methodology.yaml` remains unchanged with 22 pending requests.
  Concrete evidence for consultations is in `docs/citizen/methodology-evidence.md`; geographic alignment investigation and zoom-level validation: `docs/citizen/geographic-validation.md`.

## Known blockers

- **Acquisition/technical:** EEA monitoring-station metadata endpoints returned
  403/503 on 2026-12-29; interim 632/648 station-code candidate crosswalk to the
  GRINS registry is used internally (16 unmatched excluded). National
  hydrography (MASE WFS) is not acquired, so water layers show sampling points,
  not river lines.
- **Documentary:** Puglia 2024/2025 drinking-water resources lack analytical
  results; ARPA Toscana sensor scope and Trentino encoding/scope unresolved;
  FVG NO₂/Puglia air/FVG-Lombardia duplicate mechanisms need publisher
  clarification; GRINS variable support/coordinates; MOSAICO release/epoch
  dates; SSD2/FoodEx2 release match.
- **Scientific decisions:** pending methodology requests on EEA flags/sentinels,
  air/water qualifiers, Lombardia fields, PFAS/pesticide censoring, MOSAICO
  status/coverage, duplicates weighting, GRINS eligibility (see
  `decisions/methodology.yaml` and `docs/citizen/methodology-evidence.md`).
- **Licensing/publication:** whole prototype internal-only/withheld; MOSAICO
  relies on ISPRA site notice (layer-specific licence unresolved); FoodEx2
  MTX 12.0 vocabulary has no declared licence (internal lookup only, rights to
  clarify); no public redistribution or publication.

## Verification

- Primary Python suite (no optional geo deps): **504 passed, 17 skipped**
  (`./.venv/bin/python -m pytest -q`).
- Full geo environment suite (shapely/pyproj): **520 passed, 1 skipped**
  (`PYTHONPATH=src ../Inquinamento-ws2/.venv/bin/python -m pytest -q`).
- Real deterministic build: 51 files (44 top-level + 7 basemap), 19 layers,
  36+ sources; snapshot hashes verified; `ws3-review/citizen/verify_citizen.py`
  reports `ok: true`, no sentinel leakage, all API routes matched.
- Browser CDP/MapLibre checks at 1440×900 and 390×844 across initial, PFAS,
  EEA, FVG, MOSAICO, Cibo, Puglia water, share, info and detail views: 0 runtime
  exceptions, 0 console errors, 0 external requests, no horizontal overflow.
- Desktop/mobile screenshots and diagnostics are outside Git under
  `ws3-review/citizen/screenshots-v2/`
  (`final-*.png` / `final-*.json`).
- Acceptance record: `docs/citizen/acceptance.json`.
- Data contract: `docs/citizen/data-contract.md`; activation matrix:
  `docs/citizen/implementation-matrix.md`; consultation evidence:
  `docs/citizen/methodology-evidence.md`; geographic alignment investigation and zoom-level validation: `docs/citizen/geographic-validation.md`.
