# CosaCiCirconda.it — citizen-facing environmental discovery (v3.1)

**CosaCiCirconda.it** (cosacicirconda.it) — *Cosa respiriamo. Cosa beviamo.
Cosa mangiamo.* Esplora l'ambiente italiano attraverso i dati. **Powered by
Environmental Data Hub.**

Internal, read-only citizen frontend for the Environmental Data Hub. The map is
the homepage: Italy is framed at national scale over a seamless local
multiscale basemap (continuous Natural Earth public-domain base with an
optional pinned Protomaps OpenStreetMap-derived PMTiles local detail overlay),
with the municipal land-consumption layer already drawn. Five themes (Suolo, Aria, Acqua, Cibo, Siti contaminati) expose actual
source-reported environmental measurements or administrative classifications,
with compact legends, selectors, legends/units/periods, timestamped historical
charts, shareable state, downloadable view cards, plain-language substance
explanations and progressive method notes.

**Visibility:** `internal_only`. **Publication:** `withheld`. No public release
is authorised and the domain `cosacicirconda.it` is not live. The v3.1
functionality, map-first homepage, internal-only/withheld safeguards, existing
technical platform, explorers, APIs, sealed bundles, archive, 22-question
methodology queue and scientific/licensing gates are preserved. Historical
records (including `docs/citizen/acceptance.json`,
`docs/citizen/rebranding-receipt.json` and milestone documents) retain the
previous names "Terra Italia" and "Cosa ci circonda?" and are not rewritten.

The public identity, brand architecture (Environmental Data Hub technical
infrastructure; CosaCiCirconda.it public multidisciplinary platform;
AcquePulite.it separate unchanged specialist water project) and configurable
future base URL are documented in [brand.md](brand.md).

## Run locally

The prototype lives in worktree `Inquinamento-citizen/` on branch
`citizen/immersive-experience`. Derived files are built outside Git under
`ws3-review/citizen/data/` from sealed bundles, read-only archive snapshots and
an internal vocabulary file; the optional vector basemap is a pinned local
PMTiles extract under `ws3-review/citizen/basemap-source/`.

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
allowlisted files under `web/citizen/` and `--data` plus the deterministic
same-origin `/app-config.json` identity/configuration document, enforces
CSP/security headers and never reads the archive at serving time.
`/data/basemap/italy.pmtiles` is served by the same handler from the exact
allowlist with streaming HTTP `Range` (`206`/`416`) support and no
`Content-Encoding`; the archive is never loaded whole into memory.

The optional future public base URL for share links is configured with
`EDH_CITIZEN_PUBLIC_BASE_URL` (or `--public-base-url` on `edh.citizen_api` /
`public_base_url=` on `create_server`). It is **unset by default**: share links
continue to use the local page origin and the domain is not made live. Explicit
values are validated (http/https only, https required outside
localhost/127.0.0.1/::1, no credentials/query/fragment/backslash/dot path
segments, trailing slash normalized). `/app-config.json` returns
`schema_version` 1, the brand object (`display_name`, `domain`, `tagline`,
`description`, `attribution`), `public_base_url` (null or normalized),
`visibility: "internal_only"` and `publication_state: "withheld"` with
`no-store` and security headers. The frontend fetches it through the single
`fetchJson` helper with a graceful null fallback; when unset, the exact local
fallback `String(window.location.origin) + String(window.location.pathname)` is
preserved and the local-preview warning remains.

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

## Frontend structure (v3.1)

The v2 monolith was split incrementally without a framework migration:

| File | Responsibility |
|---|---|
| `web/citizen/index.html` | Map-first shell with the live HTML CosaCiCirconda.it typographic wordmark and metadata, one compact category rail, discovery rail/context banner, compact legend, on-demand layer sheet, detail/dashboard sheets, info/identity/glossary and share modals |
| `web/citizen/tokens.css` | Design tokens, `atlas` (default editorial) and `contrast` map directions, light/dark themes, local `@font-face` tokens |
| `web/citizen/assets/` | Owner-provided symbol PNG derivatives (no genuine SVG supplied): `cosacicirconda-symbol.png` 540×512 transparent RGBA for header/loading/share; `favicon-32.png`, `apple-touch-icon.png`, `icon-192.png`, `icon-512.png` transparent RGBA; `icon-maskable-512.png` 512×512 RGB with full-bleed `#fbf8f2` brand paper background |
| `web/citizen/manifest.webmanifest` | Local Italian PWA manifest (`CosaCiCirconda.it`, standalone, theme/background tokens unchanged, local PNG icons `icon-192.png`, `icon-512.png` and maskable `icon-maskable-512.png`) |
| `web/citizen/citizen.css` | Components, layout, legend, sheets, detail hierarchy, charts/tables, share card, modals |
| `web/citizen/responsive.css` | 360/390/430/768 mobile + tablet, short landscape, reduced-motion rules |
| `web/citizen/cartography.js` | Local PMTiles protocol/style, continuous Natural Earth base plus polygon-safe PMTiles detail, theme-aware paint, fallback relief, PMTiles/NE DOM labels (local fonts) and neutral/composition cluster badges |
| `web/citizen/charts.js` | Pure timestamp-based chart model + accessible SVG renderer + underlying data table; scatter for irregular series, gap-broken line for regular series, censored markers distinct |
| `web/citizen/content.js` | Plain-Italian substance glossary, discovery views with coverage/period/context, limitations copy |
| `web/citizen/share-card.js` | Observation-first local canvas share card (preloaded local symbol PNG drawn with `ctx.drawImage` + canvas wordmark `CosaCiCirconda` in ink and `.it` in accent, "Powered by Environmental Data Hub" attribution, map snapshot/drawn fallback with attribution + location plate, measured value, location, date, parameter, source, concise qualification, secondary technical metadata, internal/local-preview badges in the footer) and PNG download (`cosacicirconda-anteprima.png`) |
| `web/citizen/citizen.js` | Application state, hash/deep links, lazy loading, layer computations, clustering/overlap chooser, uncertainty filters, details, search, terms, info, sharing, `/app-config.json` loading and optional configured public share base URL with local fallback |
| `web/citizen/vendor/` | MapLibre GL JS 4.7.1, PMTiles 4.5.0 client + licences; local fonts |

Design investigation and decisions are recorded in
[design-comparison.md](design-comparison.md), [cartography.md](cartography.md)
and [geographic-validation.md](geographic-validation.md).

## Implemented layers (19)

| Category | Layer id | Kind | Source / verified scope |
|---|---|---|---|
| Suolo | `suolo-consumo` | Municipality choropleth | ISPRA/SNPA land consumption 2025 on ISTAT 2026-01-01 boundaries; 7,892 valid geometries, 4 omitted; lexical candidate join disclosed. **Default homepage layer** after v3 evaluation (see design comparison). |
| Suolo | `suolo-rifiuti` | Municipality choropleth | ISPRA municipal waste 2024 direct records only (7,384 of 7,762 matched); referrals/aggregates never attributed; absolute tonnes. |
| Aria | `aria-eea` | `air_eea_observations` | EEA E1a verified hourly observations, Italy, Jan 2024: 1,352,057 rows, 744 hours, 648 stations, 7 pollutants (NO₂, PM10, PM2.5, O₃, SO₂, CO, C₆H₆). Raw hourly values at a selected hour; no averaging; `-9999` sentinel excluded (87,663 rows) and never plotted; negative non-sentinel values preserved; raw Validity/Verification codes; 2,232 identical station-hour collisions across sampling-point methods collapsed and disclosed, conflicting rows fail the build; 632/648 stations mapped to GRINS registry coordinates via disclosed **candidate crosswalk** (16 unmatched listed), now flagged `coordinate_uncertainty:"candidate_crosswalk"` and shown with an uncertainty ring; official EEA pollutant vocabulary mapping; timestamped hourly SVG chart per station. Featured discovery view. |
| Aria | `aria-fvg` | `air_station_series` | ARPA FVG NO₂ (hourly daily max) and PM10 (daily) 2005–2026, 93/104 source station names (91 NO₂ / 101 PM10 retained after row-level invalid-coordinate exclusion; 2/3 stations without any valid coordinate omitted and listed), raw daily values at selected date, source flags (`dati_insuff`, `pres_superam`), timestamped yearly chart; 113,458 exact NO₂ duplicates disclosed and not weighted twice. |
| Aria | `aria-puglia` | `air_station_series` | ARPA Puglia 2023 monthly files: 74 stations, 365 days, 10 pollutants; raw daily values at selected date, daily chart; 258,055 raw rows vs 127,020 distinct (131,035 exact duplicates disclosed); source limit/exceedance/quality-class fields not used. |
| Aria | `aria-stazioni` | `station_points` | GRINS registry 744 station points (WGS84), station type; not monitoring coverage or pollution. Clustered at national/regional scale. |
| Aria | `aria-variabili` | `station_variables` | GRINS AQCLIM variable availability counts only; numeric daily series remain withheld (`ws3-grins-variable-support`). |
| Acqua | `acqua-pfas-veneto` | `water_sampling_points` | ARPA Veneto PFAS samples 2013–2026: 16,204 samples, 1,373 points, 12 curated PFAS columns/source-reported sums (4 and 30 PFAS), matrices SUPERFICIALI/SOTTERRANEE/SORGENTI O RISORGIVE, ng/L; numeric vs `< LOQ` vs `(-)` distinct and never zero; latest per point/year/matrix map + raw history and timestamped scatter table/chart. |
| Acqua | `acqua-veneto-fiumi` | `water_sampling_points` | ARPA Veneto river pesticides 2010–2025: 16,902 populated samples (47,151 all-empty rows disclosed/excluded), 378 stations, 14 substances in µg/l; EPSG:3003→WGS84 latest station coordinates; censored values/limits distinct. |
| Acqua | `acqua-veneto-laghi` | `water_sampling_points` | ARPA Veneto lake pesticides 2010–2025: 847 samples, 13 stations, 12 substances; separate lake matrix; EPSG:3003→WGS84. |
| Acqua | `acqua-fvg-sotterranee` | `water_sampling_points` | ARPA FVG groundwater 2005–2025: 518,643 rows, 191 points, 17 curated parameter+unit options (Nitrati mg/l NO3 and mg/l N separate, metals, PFAS labels as published, pesticides), raw results numeric/`<...`; latest point coordinates (165 points with multiple coords disclosed). |
| Acqua | `acqua-fvg-superficiali` | `water_sampling_points` | ARPA FVG inland surface water 2006–2025 (2021 absent): 959,573 rows, 469 points; matrix selector `fiumi`/`laghi` (raw RW/LW spellings preserved in quality); 17 curated parameter+unit options; no cross-matrix mixing. |
| Acqua | `acqua-lombardia` | `water_sampling_points` | ARPA Lombardia groundwater 2016 only: 64,536 raw rows (89 exact duplicates disclosed), 356 georeferenced stations (70 without coordinates omitted), 10 curated parameters; `<`/`ne`/`nd`/`nv` distinct categories, no threshold comparison. |
| Acqua | `acqua-puglia-potabile` | `non_geo_dashboard` | ARPA Puglia drinking-water analyses 2023: 115,843 records, 205 parameters, 229 comuni, 1,189 sampling points; non-geographic counts by result status/outcome/month/top comuni; counts not compliance rates; 2024/2025 intake-only resources excluded. Discovery covers Puglia only. |
| Acqua | `acqua-indice` | `terms_index` | Existing source-term lexical index (FVG groundwater + ARPAV river pesticide headers); secondary layer, source labels only. |
| Cibo | `cibo-contaminanti-efsa` | `non_geo_dashboard` | EFSA/Ministero della Salute chemical contaminants Italy 2024: 81,576 results, 297 contaminants, 945 FoodEx2 codes; top-60 contaminant dashboards of counts by status (VAL/LOQ/CCB/LOD/BIN), unit, month, top-12 foods; no concentrations, geography, exposure or risk; labels from SSD2 catalogue + FoodEx2 MTX 12.0 (internal, non-release-matched, FoodEx2 rights unresolved). |
| Cibo | `cibo-pesticidi-efsa` | `non_geo_dashboard` | EFSA/Ministero della Salute pesticide residues Italy 2024: 937,309 results, 651 pesticides, 333 food codes; top-60 counts by VAL/LOQ, month, top-12 foods; 2024 only; no prevalence/compliance/exposure; same label caveats. |
| Cibo | `cibo-indice` | `terms_index` | Existing EFSA pesticide term index; secondary source-lexical layer. |
| Siti | `siti-mosaico` | `mosaico_points` | ISPRA MOSAICO 2024: 17,545 administrative procedure point records (17,514 distinct national IDs, 61 duplicate-ID rows disclosed), native EPSG:32632 transformed to WGS84; source contamination statuses (Contaminato 3,905; Potenzialmente contaminato 2,641; Non contaminato 10,186; In attesa di accertamenti analitici 142; Non disponibile 671), procedure statuses/types, activation dates (1,422 epoch 1970 flagged), 1,995 conventional-coordinate flags; **1,262 procedures outside their indicated primary municipality** and 5 with no matching geometry in the valid set (point-in-polygon against ISTAT 2026-01-01 boundaries, coordinates not corrected); fields `municipality_match`, `outside_municipality`, `coordinate_uncertainty` and uncertainty filters/markers added; procedure records, not unique sites, prevalence or severity; internal only. |

## Cartography and visual encoding

- **Local multiscale vector basemap (optional, preferred):** pinned Protomaps
  Basemap v4 PMTiles extract of Italy (`[6.63,36.62,18.52,47.09]`, maxzoom 13,
  1,193,071,580 bytes / SHA-256
  `462e4446a53532d77d185e18d69255821429067061ff9e04d3aae3a60b0a6865`,
  build `20261230`), derived from OpenStreetMap (ODbL) with attribution
  `© OpenStreetMap contributors · Protomaps`. It is copied and hash-verified by
  `edh.citizen_basemap` from the external source directory, recorded in
  `basemap/sources.json`, and served locally with HTTP Range by the read-only
  server. The 1.2 GB archive is external, not in Git and not publicly served.
- **Continuous base + fallback:** Natural Earth land, lakes, rivers, country
  and region boundary vectors are always installed as the continuous
  pan-European/Mediterranean base in both PMTiles and fallback modes. The
  1:50m/10m public-domain vectors and pre-warped shaded-relief image remain the
  automatic fallback if PMTiles metadata/archive is absent or fails; alignment
  corrections from `geographic-validation.md` are preserved (`basemap-terrain`
  is shown only in fallback mode to avoid an extract seam).
- **Seamless PMTiles detail:** fill layers are polygon-only (`$type ==
  "Polygon"`), ocean polygons match the background sea colour exactly, water
  polygons (`kind` `water`/`lake`) use the water colour, and river/canal
  LineStrings are drawn only by line layers. This fixes the v3 rectangular
  extract boundary and the false broad blue bands at Terni/Castelfiorentino
  (confirmed as river lines rendered by a mixed-geometry fill layer, not
  genuine water polygons or a coordinate error; see
  `geographic-validation.md`). `landuse`/`natural` fade in from zoom 8, road
  minzooms start at 7/9/10.5/12, and extract-edge boundary layers were removed
  in favour of continuous Natural Earth boundaries.
- **Progressive detail and labels:** vector layers render earth/landcover/
  landuse, water, restrained Natural Earth boundaries, road hierarchy
  (casing/fill, bridges/tunnels) and buildings from local zoom. Labels remain a
  local DOM overlay using local OFL Manrope/Newsreader fonts (no glyph PBFs or
  remote fonts): Natural Earth `labels.json` through zoom 14 plus local
  PMTiles `places` and named `water` labels with zoom caps, population/rank
  ordering, deduplication and collision checks. Named street labels remain a
  known limitation.
- **Encoding:** one active thematic view; sequential blue concentration classes
  with legend method statement (concise legend, exact intervals in expandable
  method notes; fixed per pollutant/parameter for temporal comparability);
  distinct encodings for numeric values, below-quantification amber rings,
  missing/not-determined/other-text hollow markers, EEA source-validity
  borders, candidate-crosswalk/uncertain-position rings, categorical
  administrative statuses (non-semantic palette) and monitoring locations.
  Warning red is not used for categorical admin status or numeric classes.
- **Visualization modes:** point layers default to **thematic** mode showing
  actual measured values/availability/classifications: numeric layers are drawn
  unclustered with computed value radii (missing/sentinel/censored/uncertain
  markers preserved); MOSAICO keeps composition clusters whose stacked colour
  bar and count show the distribution of documented administrative statuses
  (not severity/prevalence). An explicit **coverage** mode shows neutral
  station/sampling-point count clusters and neutral markers only. Overlapping
  records open the compact chooser in the detail sheet.
- **Themes/directions:** `atlas` editorial atlas (default) and `contrast`
  high-contrast map, each with light and dark mode; `#theme-toggle` cycles
  light/dark, `#style-select` in "Dati e metodo" switches direction; persisted
  in hash when selected. `prefers-reduced-motion` disables transitions and
  uses instant camera jumps. Key text contrast measured 6.09–17.04:1 across
  atlas/contrast light/dark token pairs.

- **Thematic visibility and simplification (v3.1):** municipal choropleth
  fill opacity has a floor of ~0.44 at default intensity (old curve reached
  0.02 at z15), with a 35–100% intensity slider and a local-scale note that
  the colour describes the whole municipality, not buildings or parcels;
  national municipal boundaries are stronger. Legends show human parameter
  names, actual selected date/time/year/matrix, unit, coverage, concise
  qualification and source, with detailed prose and exact class intervals in
  expandable "Note sul metodo"; technical wording is rendered in plain Italian
  with the same meaning. Share cards prioritise the observation and keep
  technical IDs in secondary metadata; previews show the exported image once.
  Non-geographic dashboards open in a dedicated statistics view with the map
  hidden; EFSA dashboards add food-category exploration over existing
  top-60/top-12 aggregates (non-exhaustive disclosed; FoodEx2 rights/release
  match remains an internal-only blocker).

## Scientific integrity and gates

- No aggregation across time, matrices, parameters or sources; no interpolation,
  thresholds, composite scores, health-risk or exposure inference. Displayed
  classes are visualization classes (quantiles, fixed intervals or source categories), not
  regulatory thresholds.
- Missing, sentinel (`-9999`), below-limit/`<…`, not-determined `(-)` and text
  codes remain distinct from zero and from each other. Water charts plot only
  numeric values and censored values with an explicit numeric limit on the
  scale; below-limit results without a numeric limit remain in the table/count
  and are not positioned at a fabricated limit.
- Charts use actual observation timestamps for horizontal spacing (not array
  index), preserve multiple same-day observations and missing periods, do not
  interpolate, use scatter mode where connecting samples would be misleading
  (water histories), break regular hourly/daily lines at missing gaps, and
  provide distinct censored markers, accessible tooltips and underlying data
  tables. See `tests/test_citizen_charts.py` (15 Node-executed behavioral
  tests).
- EEA raw hourly values are displayed one pollutant at a time with source
  validity/verification flags and no averaging; the pending
  `air-national-eea-units-and-sentinels` decision is not bypassed. GRINS daily
  numeric series stay withheld.
- Regional air/water values are source-reported raw observations; exact
  duplicates are disclosed and excluded only from display series with counts
  in quality notes. No source data are fabricated.
- MOSAICO points are administrative procedure records, not unique contaminated
  sites or severity measures; position quality (conventional coordinates,
  outside indicated municipality, unknown geometry) is disclosed, filterable and
  never corrected or presented as verified precise contamination location.
- EFSA dashboards are counts only; no `resVal`/`resLOQ` concentration scale, no
  production geography, no exposure/risk/compliance claim, no multi-year trend.
- Puglia 2023 drinking-water counts are analysis records, not compliance rates;
  no coordinates or municipal geometry join.
- Plain-Italian substance explanations (`content.js`,
  `docs/citizen/substance-glossary.md`) are environmental-literacy wording
  with authoritative citations (OMS/EEA/EFSA/European Commission); they do not
  infer individual exposure or health consequences and are not approved
  methodology decisions.
- `decisions/methodology.yaml` remains unchanged with 22 pending requests.

## Performance (measured 2026-12-30, local headless Chromium, cache disabled, 1440×900 / 390×844)

| Metric | Before (v2) | After (v3) |
|---|---|---|
| First map canvas present (desktop / mobile) | 696 ms / 580 ms | 521 ms / 482 ms |
| Loading overlay hidden (desktop / mobile) | 5,092 ms / 3,394 ms | 1,028 ms / 1,202 ms |
| Initial transfer | 11,569,018 B (19 resources) | 8,330,166 B (26 resources) |
| Initial large data | municipalities + stations + terms + atlas | meta + basemap + active layer only (municipalities for default choropleth); stations/terms/atlas loaded lazily on demand |

Measured on the final build; repeated runs showed local variance (map canvas
396–521 ms, overlay 858–1,432 ms). Raw measurement copies are recorded in
acceptance evidence (`ws3-review/citizen/performance/`). The map is
initialized after `meta.json`; secondary indexes (`municipalities`, `stations`,
`terms`, `atlas`) are cached promises fetched only when the active layer,
search, terms view or info modal needs them. A blocked secondary layer shows a
non-blocking error while the basemap remains usable.

## Verification

- Primary Python suite (no optional geo deps): **524 passed, 22 skipped**
  (`./.venv/bin/python -m pytest -q`).
- Full geo environment suite (shapely/pyproj): **544 passed, 2 skipped**
  (`PYTHONPATH=src ../Inquinamento-ws2/.venv/bin/python -m pytest -q`).
- Frontend acceptance checks: **43 passed** (includes Node syntax and
  const-reassignment guard across all app JS).
- Chart/content behavioral tests: **15 passed** (Node-executed chart model and
  DOM renderer/table scenarios: Jan/Feb/Dec elapsed-time spacing, same-day
  observations, missing dates, censored/below-quantification, negative/all-equal
  scales, long regular hourly/daily line mode, irregular scatter mode).
- Real deterministic build: rebuilt from pinned bundles/archive/vocab/basemap;
  PMTiles verified by SHA-256 and copied to runtime `basemap/italy.pmtiles`;
  `mosaico.json` confirms 16,278 inside / 1,262 outside / 5 unknown; EEA
  features carry `coordinate_uncertainty:"candidate_crosswalk"`; API range
  request `bytes=0-6` returns `206` with `Content-Range:
  bytes 0-6/1193071580`, `Accept-Ranges: bytes`, no `Content-Encoding`.
- Browser CDP verification at 1440×900, 390×844, 360×800, 430×932, 768×1024
  and 844×390 landscape: 0 runtime exceptions, 0 console errors, 0 external
  requests, no horizontal overflow; layer switching, discovery context,
  uncertainty filter, overlapping-record choosers, timestamped charts and
  tables, share preview/PNG download, deep-link restoration, blocked-resource
  error state, search, keyboard Escape, theme/style switching and reduced
  motion exercised. Touch targets measured 44–46 px at mobile widths.
- Desktop/mobile before/after screenshots and diagnostics are outside Git under
  `ws3-review/citizen/screenshots-v3/before/` and
  `ws3-review/citizen/screenshots-v3/after/` (v3 baseline) and
  `ws3-review/citizen/screenshots-v31/before/` and
  `ws3-review/citizen/screenshots-v31/after/` (comparable v3.1 set: national
  homepage light/dark, EEA national/local/coverage, PFAS, MOSAICO
  thematic/coverage, Venice land consumption z10/z12/z14, Terni,
  Castelfiorentino, food parameter/food mode, mobile homepage/detail/food/
  discovery, exported share cards).
- v3.1 browser CDP verification: 21 captured states at 1440×900 and 390×844
  with 0 runtime exceptions, 0 console errors, 0 console warnings and 0
  external requests; pixel continuity check confirmed identical sea colour
  inside/outside the old extract; local labels visible at z12.5; cluster click
  zoom and overlapping-record chooser exercised; opacity slider, legend mode
  switch, food view and share-card export exercised. Initial transfer measured
  8,481,923 B / 26 resources, DOMContentLoaded/load ≈192/204 ms; no
  horizontal overflow at 390px.
- Independent review by Xiaomi MiMo V2.6 Pro (fixed reviewer model) covered
  temporal charts, geographic uncertainty, clustering/encoding, cartography and
  API security, scientific communication, hash/mobile/share and tests. It
  confirmed one minor accessibility defect (static "Grafico a linee"
  `aria-label` could contradict data-driven scatter mode), now fixed with
  mode-aware labels and a Node regression test; two low robustness concerns
  (Shapely <2 silent MOSAICO match fallback; unreachable censor-limit fallback
  and unused option) were fixed with a loud build error and a regression test;
  one low RFC 9110 Range nuance (416 for malformed Range instead of 200) is
  accepted for the internal local server. No substantive scientific
  communication, uncertainty-disclosure or API-security defects were found.
  Findings and resolutions are recorded in `docs/citizen/acceptance.json`.
- v3.1 independent review by Xiaomi MiMo V2.6 Pro (fixed reviewer model,
  read-only static review of changed paths and evidence): three confirmed
  findings were fixed: legends mislabelled fixed municipal/waste/availability
  classes as "quantili" (now a provenance-aware fixed-intervals note), docs
  claimed an OSM copyright hyperlink that the text-only CSP-safe attribution
  control does not implement (docs corrected and licensing question routed to
  human review), and an EEA uncertainty count duplicated "stazioni escluse".
  Four low concerns were also addressed: Natural Earth land/lake fill layers
  now carry `$type == "Polygon"` guards, simplified class bounds use consistent
  two-decimal formatting (exact intervals retained in tooltips/method notes),
  MOSAICO composition descriptors include an explicit unclassified-status
  bucket, and the documented base stack order was corrected. Regression checks
  cover the class-note provenance, NE fill guards and cluster composition
  expression. Findings/resolutions are recorded in `docs/citizen/acceptance.json`.
- Cosa ci circonda? rebrand/configurable base URL pass (2026-12-31):
  `PYTHONPATH=src .venv/bin/python -m pytest -q tests/test_citizen_frontend.py
  tests/test_citizen_api.py` -> **93 passed, 1 skipped** (symlink-availability
  skip); `PYTHONPATH=src .venv/bin/python -m pytest -q` -> **562 passed,
  22 skipped** (optional geo libraries and symlink availability). The
  frontend test suite ran `node --check` on all app JS successfully.
  Orchestrator browser verification on the restarted local server covered
  1440/1024/768/560/430/390/360px widths, light/dark atlas themes, the
  info/identity modal, the share modal and exported PNG, favicon and manifest;
  no horizontal overflow was found and the wordmark stays visible and within
  the topbar at 360px and 390px with 44px controls. Default sharing keeps
  `http://127.0.0.1:8870/#...` and the local-preview warning; a temporary local
  server with `EDH_CITIZEN_PUBLIC_BASE_URL=https://cosacicirconda.it/`
  verified `/app-config.json`, `https://cosacicirconda.it/#...` and the
  internal-preview note, while publication remains `withheld`. Screenshots are
  stored outside Git in `ws3-review/citizen/screenshots-rebranding/`. The
  independent Xiaomi MiMo V2.6 Pro review found no confirmed defects; its low
  concern that the configured-base share-card footer/alt still said "Anteprima
  locale" was fixed with regression assertions, and whether to add
  attribution/domain to every metadata surface remains an owner decision.
  Machine-readable receipt:
  [rebranding-receipt.json](rebranding-receipt.json). Historical
  acceptance/milestone records keep the previous "Terra Italia" name.
- CosaCiCirconda.it visual-identity integration pass (2026-12-31): the
  owner-provided CosaCiCirconda.it symbol (source preserved at
  `docs/citizen/assets/cosacicircondalogo-source.png`; transparent PNG
  derivatives only because no genuine SVG was supplied) replaces the
  preliminary circular sun/wave mark and `favicon.svg` across the shell,
  loading overlay, info/share modals, canvas share card, favicon links and PWA
  manifest. The live HTML wordmark reads `CosaCiCirconda.it` with accent
  `.it`; the desktop single line and compact two-line mobile lockup at
  360/390px remain within the topbar. Reviewer follow-up fixes include
  share-card symbol readiness/auto-rerender/download awaiting, scoped
  `.share-card-media > img` CSS so the fallback symbol keeps `object-fit:
  contain`, and accurate owner filename provenance. Verification:
  `tests/test_citizen_frontend.py tests/test_citizen_api.py` ->
  **99 passed, 1 skipped**; full suite -> **568 passed, 22 skipped** (optional
  geo libraries and symlink availability). Final browser, screenshot,
  independent-reviewer and JS syntax/`node --check` evidence are recorded in
  [visual-identity-receipt.json](visual-identity-receipt.json); the single
  Workstream B commit on `citizen/immersive-experience` is reported in the
  final handoff.
- Acceptance record: `docs/citizen/acceptance.json` (historical, unchanged).
- Data contract: `docs/citizen/data-contract.md`; activation matrix:
  `docs/citizen/implementation-matrix.md`; design comparison:
  `docs/citizen/design-comparison.md`; cartography:
  `docs/citizen/cartography.md`; substance glossary:
  `docs/citizen/substance-glossary.md`; geographic alignment investigation:
  `docs/citizen/geographic-validation.md`; methodology evidence:
  `docs/citizen/methodology-evidence.md`.

## Known blockers and limitations

- **Acquisition/technical:** EEA monitoring-station metadata endpoints returned
  403/503 on 2026-12-29; the interim 632/648 station-code candidate crosswalk to
  the GRINS registry is used internally (16 unmatched excluded) and marked as
  provisional in the UI. National hydrography (MASE WFS) is not acquired, so
  water layers show sampling points, not river lines.
- **Cartography:** The PMTiles archive is optional external runtime data
  (~1.11 GiB); without it the app falls back to Natural Earth, losing local
  street/building detail. Local town/village and river/lake labels now come
  from loaded PMTiles source features rendered as DOM overlays with local
  fonts; named street labels are still not rendered because no glyph PBFs are
  bundled. 3D terrain/DEM is deferred; 2D was prioritised. Redistribution or
  public deployment of the OpenStreetMap-derived archive requires human
  licensing review (currently internal-only/withheld).
- **Documentary:** Puglia 2024/2025 drinking-water resources lack analytical
  results; ARPA Toscana sensor scope and Trentino encoding/scope unresolved;
  FVG NO₂/Puglia air/FVG-Lombardia duplicate mechanisms need publisher
  clarification; GRINS variable support/coordinates; MOSAICO release/epoch
  dates; SSD2/FoodEx2 release match. EFSA food-category exploration is limited
  to the top-60 parameters and top-12 foods per parameter already in the
  derived data and is explicitly non-exhaustive; FoodEx2 MTX 12.0 rights and
  release matching remain unresolved internal-only blockers.
- **Scientific decisions:** pending methodology requests on EEA flags/sentinels
  and candidate crosswalk, soil lexical candidate join, air/water qualifiers,
  Lombardia fields, PFAS/pesticide censoring, MOSAICO status/coverage, duplicates
  weighting, GRINS eligibility (see `decisions/methodology.yaml` and
  `docs/citizen/methodology-evidence.md`).
- **Licensing/publication:** whole prototype internal-only/withheld; MOSAICO
  relies on ISPRA site notice (layer-specific licence unresolved); FoodEx2
  MTX 12.0 vocabulary has no declared licence (internal lookup only, rights to
  clarify); no public redistribution or publication.
