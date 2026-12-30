# Terra Italia v2 — archive activation matrix (2026-12-29)

This matrix records what the acquired archive actually supports and how each
source is treated in the citizen prototype. It is an internal working
document: source facts are separated from derived and withheld
interpretations. Raw snapshots remain in `environmental-data-storage/`
(unmodified).

## Priority-source findings

| Source / snapshot | Actual content | Geography / identifiers | Time | Parameters / units / qualifiers | Rights | Disposition in Terra Italia v2 |
|---|---|---|---|---|---|---|
| **EEA air quality** `eea-air-quality-it-2024-01` (1,352,057 hourly rows, 7 pollutants, 648 stations, Jan 2024) | Verified E1a hourly observations: `Samplingpoint`, `Pollutant` integer code, `Start`/`End`, `Value`, `Unit`, `AggType=hour`, `Validity`, `Verification=1`, `ResultTime` | `Samplingpoint` contains e.g. `IT/SPO.IT0592A_…`; no station coordinates in the parquet. 632/648 station codes match GRINS registry codes after stripping documented `STA.` prefix (16 unmatched); candidate crosswalk, disclosed | 744 hours, 2024-01-01..2024-02-01 | Pollutant codes mapped from official EEA `/Pollutant` vocabulary: 1 SO₂, 5 PM10, 7 O₃, 8 NO₂, 10 CO, 20 C₆H₆, 6001 PM2.5. Units `ug.m-3` except CO `mg.m-3`. `Value=-9999` sentinel 87,663 rows; other negative values 1,311 retained. Validity codes {-99,-1,1,2,3} exposed raw; Verification all 1 | CC-BY-4.0 | **Visualizable now (internal)**: raw hourly station observations at a selected hour, pollutant selector, time selector, raw hourly station chart, units, sentinel/missing/validity flags. No aggregation, no cross-pollutant comparison, no thresholds. EEA station metadata acquisition blocked (discomap 403, SDI/vocab 503 on 2026-12-29) |
| **GRINS AQCLIM** `grins-aqclim-2013-2023` + registry | 2,988,648 station-day grid rows, 8 AQ mean variables + 9 climate; registry 744 points WGS84 | GRINS registry coordinates; undocumented accuracy/epoch | 2013–2023 daily | `AQ_mean_*` are source-processed daily summaries possibly imputed; eligibility rule pending (`ws3-grins-variable-support`); climate/AQ mixed | CC-BY-4.0 | **Withheld numeric series** (existing gate). Registry and variable-availability counts remain as secondary layers. No daily concentrations plotted. |
| **ISPRA MOSAICO** `ispra-mosaico` (MOSAICO Procedimenti 2024) | 17,545 procedure point records; 17,514 distinct national procedure IDs (30 duplicate groups/61 rows); `Data_di_attivazione` 1970-01-01 epoch value 1,422; 1,995 `Coordinate_convenzionali=SI` | WGS84 absent: native EPSG:32632 points transformed for display; region/province/municipality codes, authority, ARPA/APPA | Activation dates 1970–2023 (2024 release; no release-date field) | Source administrative labels: `Stato_corrente_contaminazione` (Non contaminato 10,186; Contaminato 3,905; Potenzialmente contaminato 2,641; Non disponibile 671; In attesa di accertamenti analitici 142), procedure statuses (20), procedure types (10). Not measurements, not unique sites, not severity | CC-BY-4.0 from ISPRA site notice; layer-specific licence unresolved (`mosaic-and-piemonte-licence-scope`) | **Visualizable now (internal only)**: procedure point layer with source status filters, source fields, conventional-coordinate flag, epoch-date flag, territorial-coverage caveat. No prevalence/risk/site-count claims; no public redistribution. |
| **ARPA FVG groundwater** `arpa-fvg-acque-sotterranee` | 518,643 rows, exact distinct; 191 points, 449 parameters, 2005–2025 | `codicepunto`, WGS84 `lat_wgs84`/`lon_wgs84` (165 points have >1 coordinate over time), comune, water body | 2005–2025 | Long format: `parametro`, `cas`, `um` (22 units), `risultato` raw numeric or `<…` (452,891 non-numeric cells mostly `<0.01`), `matrice` two source spellings of groundwater, `numerocampione` | IODL-2.0 | **Visualizable now (internal)** for curated exact parameter+unit options: raw results, `<` censored categories/limits, separate units, latest-per-point/year map + detail history. No pivoting across parameters/units/matrices; no aggregation. |
| **ARPA FVG inland surface water** `arpa-fvg-acque-superficiali-interne` | 959,573 rows exact distinct; 469 points, 432 parameters, 2006–2025 (2021 absent) | WGS84; matrices `RW-*` rivers / `LW-*` lakes (two spellings each); 126 points multiple coords | 2006–2025 (no 2021) | Same long format; 24 units; result strings numeric/`<`/1 null | IODL-2.0 | **Visualizable now (internal)**: matrix selector (fiumi/laghi), curated parameter+unit options, raw/censored statuses, latest-per-point/year. No cross-matrix or cross-parameter aggregation. |
| **ARPA Veneto PFAS** `arpa-veneto-pfas-acque-prelevate` | 16,204 samples, 55 columns (sums + 47 PFAS columns), 1,373 points, no exact duplicates | WGS84 lat/lon per sample; `num_punto`, comune, provincia; 3 water types: SUPERFICIALI 10,033 / SOTTERRANEE 5,831 / SORGENTI O RISORGIVE 340 | 2013-07-02..2026-10-29 | Units `ng/L` except TFA `microg/L`; values numeric, `< LOQ`, `<10`, `(-)`; source-reported sums (4 PFAS, 30 PFAS) preserved as source sums; isomers distinct | CC-BY-4.0 | **Visualizable now (internal)** across 12 curated PFAS columns/sums, separate matrix and year selectors, numeric vs `< LOQ` vs `(-)` statuses, raw history. No substitution of `< LOQ` with zero; no cross-compound aggregation. |
| **ARPA Veneto river pesticides** `arpa-veneto-fiumi-pesticidi` | 64,053 physical lines; 16,902 populated rows + 47,151 all-empty comma rows; 378 stations; 102 substance columns; 2010–2025 | Stations have coordinates in Gauss-Boaga fuso ovest (EPSG:3003) transforming to WGS84; 439 station/coord combinations over time → latest coordinate per station code, disclosed | 2010–2025 | Wide format: one column per substance (`µg/l`); values numeric or `<x` (947,474 censored cells vs 51,414 numeric); blank = no reported value | CC-BY-4.0 | **Visualizable now (internal)** for 14 curated substances, raw statuses and detection limits, latest per station/year map + raw history. Empty rows counted in quality notes and excluded from series. No cross-year aggregation. |
| **ARPA Veneto lake pesticides** `arpa-veneto-laghi-pesticidi` | 847 samples, 13 stations, 143 substance columns, 2010–2025 | EPSG:3003 coordinates (latest per station) | 2010–2025 | Same wide format, `µg/l`, mostly `<x`; 1,001 numeric cells | CC-BY-4.0 | **Visualizable now (internal)** for curated substances with detections; separate lake matrix; no pooling with rivers. |
| **ARPA Lombardia groundwater** `arpa-lombardia-acque-sotterranee-analitico` | 64,536 rows (89 exact duplicate rows), 426 station codes, 118 parameters, 2016 only (77 dates Apr–Dec) | `geo_x`/`geo_y` WGS84 available for 356 station codes (rows without coords 14,146; omitted stations counted); `cod_stazione`, comune, water body | 2016 only | Units vary (µg/l, µg/L, mg/l…), raw `valore_testuale` (numeric, `<x`), `segno='<'`, `valore_numerico`, `ne`/`nd`/`nv` textual codes; source attention/legal limits not interpreted | CC0-1.0 | **Visualizable now (internal)** for 10 curated parameters: 2016 only (prominent), numeric vs `<` vs other-text categories, no threshold comparison, no cross-parameter comparison. |
| **ARPA Puglia drinking water 2023** `arpa-puglia-acque-potabili-2023` | 115,843 analytical records, 205 parameters, 229 comuni, 1,189 sampling points, 2023 | No coordinates; `Comune`, `Punto Prelievo`, `ASL` only. No approved municipal geometry crosswalk → non-geographic | 2023 (dates 1/2/2023..9/8/2023) | `Parametro`, `Unità di misura` (18 units), `Risultato` (numeric comma decimal, `<x`, qualitative, NULL), `Esito del campionamento` (Conforme 115,691; Non conforme 140; NULL 12) | CC-BY-4.0 | **Visualizable now as non-geographic dashboard**: parameter selector, counts by result status/outcome/month/top comuni; explicitly counts, not compliance rates; no map layer. |
| **ARPA Puglia drinking water 2024/2025** | 2024: 1,939 rows/5 cols; 2025: 1,953 rows/9 cols — intake/control headers only, no analytical results | No coordinates | 2024/2025 | No concentration/parameter results (2025 has product category/sampling intake) | CC-BY-4.0 | **Missing analytical source data**: excluded; documentary clarification requested. Not mixed with 2023. |
| **EFSA chemical contaminants Italy 2024** `efsa-chemical-contaminants-it-2024` | 81,576 analytical results, 215 columns, 297 contaminants, 945 FoodEx2 codes, 12 sampling months | No sampling geography; `origCountry` is product origin field (105 countries; not production geography of Italy) | 2024 only | `resType`: LOQ 46,147 / VAL 34,064 / CCB 802 / LOD 490 / BIN 73; 9 unit codes; `resVal` only populated for VAL (34,064); `LOQ`/`LOD` censored categories; `evalCode` source evaluation not recalculated | CC-BY-4.0 | **Visualizable now as non-geographic dashboard**: contaminant labels from SSD2 PARAM catalogue (297/297), food category labels from FoodEx2 MTX 12.0 (944/945; 1 raw code), counts by result status/month/food category, unit labels. Counts only; no concentration scale, no exposure/risk/compliance inference, no production geography. |
| **EFSA food pesticides Italy 2024** `efsa-pesticides-it` | 937,309 analytical results, 651 pesticide parameters, 333 food categories, 2024 only | No sampling geography; reporting country IT; `origCountry` product-origin field, not production geography | 2024 only (landing page mentions 2011–2024 collections; file has sampY=2024 only) | `resType`: LOQ 932,782 / VAL 4,527; unit G061A (mg/kg) only; `resVal` only for VAL | CC-BY-4.0 | **Visualizable now as non-geographic dashboard**: top 60 pesticide labels (SSD2), food categories (FoodEx2 MTX 12.0), counts by VAL/LOQ and month. No prevalence/compliance; no multi-year trend. |

## Additional acquired sources examined (not in original priority list)

| Source | Content | Disposition |
|---|---|---|
| `arpa-fvg-aria-no2`, `arpa-fvg-aria-pm10` | 311,169 / 197,266 rows, 2005–2026; NO₂ hourly max daily series (113,458 exact duplicate rows disclosed) and PM10 daily series, 93/104 stations, coordinates WGS84 (stations with 0/0 omitted), source flags `dati_insuff`/`pres_superam`, unit `ug/m3` | **Visualizable now**: raw daily series, date selection, station chart, source flags; exact duplicates disclosed and not weighted twice. |
| `arpa-puglia-qualita-aria-2023-01..12` | 258,055 rows / 127,020 exact distinct (131,035 duplicates), 74 stations WGS84, 365 days, 10 pollutants with units, latitude/longitude | **Visualizable now**: raw daily station values, pollutant/date selection, daily chart; duplicates disclosed; source limit/exceedance/quality-class fields withheld from UI pending review. |
| `arpa-toscana-qualita-aria-2025-02..06` | 250 rows × 8 columns without station identifier; sensor-like 15-minute rows | **Not visualizable** until station/time/ownership documented (`ws3-toscana-sensor-publication-scope`). |
| `appa-trento-qualita-aria-last` | 648 rows, non-UTF-8 encoding, 6 cols | **Not visualizable** this milestone (encoding/scope; small sample). |
| `arpa-lazio-rete-monitoraggio-aria-2024` | 54 station registry rows, no observations | Station metadata only; not an air-quality layer. |
| `arpa-lazio-acque-*`, `arpa-veneto-limeco`, `arpa-veneto-acque-sotterranee-qualita-chimica-2025` | Administrative water status classifications without coords/clear crosswalk | **Blocked by classification comparability / documentary gates**; not displayed. |
| `iss-lago-*` | Small lake chemistry sheets (7–21 rows), mixed units/times | **Blocked by documentary clarification**; not displayed. |
| `arpa-puglia-acque-potabili-2024/2025` | Intake/control records without results | **Missing analytical source data**; excluded. |
| `arpa-lombardia-acque-superficiali` | 226,346 long rows, 2016-ish; gate `water-lombardia-qualifiers` also applies | Not selected this milestone; Lombardia groundwater slice implemented. |
| `arpa-lombardia-acque-potabili-campionamenti` | 23,648 sampling records (no analyte results) | Metadata/sampling only; not a contamination layer. |
| `fvg-impianti-trattamento-rifiuti-2020` | 389 waste plants with coordinates (CC BY 4.0) | Could be a future layer; not an environmental measurement; not in scope. |
| Basemap | Natural Earth 50m/10m vectors + shaded relief, public domain | **Implemented local basemap** (no external runtime). |

## Matrix by implementation status

**Immediately visualizable (faithful internal representation):**
- EEA Jan 2024 hourly station observations (raw values, flags, sentinel handling; candidate station coordinate crosswalk).
- ARPA FVG NO₂/PM10 raw daily series (duplicates disclosed).
- ARPA Puglia 2023 air raw daily series (duplicates disclosed).
- ARPA Veneto PFAS samples (curated compounds/sums, matrices, years).
- ARPA Veneto river/lake pesticide samples (curated substances; censored values).
- ARPA FVG groundwater and surface-water samples (curated parameter+unit options, matrices).
- ARPA Lombardia 2016 groundwater samples (curated parameters; censored/text distinctions).
- ARPA Puglia 2023 drinking-water analyses (non-geographic counts dashboard).
- EFSA 2024 chemical contaminants and pesticide residue analyses (non-geographic counts dashboards with SSD2/FoodEx2 labels).
- ISPRA MOSAICO 2024 procedure points (administrative classifications; internal only).
- Existing ISPRA land consumption and municipal waste municipality choropleths; GRINS station registry/availability.

**Requires additional structural processing (done in this milestone or future):**
- EEA station code → GRINS registry coordinate crosswalk (candidate; 16 unmatched withheld).
- MOSAICO EPSG:32632 → WGS84 point coordinates; activation date parsing and 1970 epoch flag.
- Veneto/Gauss-Boaga EPSG:3003 → WGS84; FVG duplicate-row disclosure; Puglia air duplicate-row disclosure; ODS materialization; zip/CSV projections; EFSA SSD2/FoodEx2 code-to-label subset.

**Requires documentary clarification:**
- Puglia air duplicate mechanism (source returns exact duplicate rows; multiplicities up to 11).
- FVG NO₂ exact duplicate rows (113,458) and FVG/Lombardia long-format duplication/replicate semantics.
- Puglia drinking water 2024/2025 scope (intake vs analyses).
- GRINS coordinate epoch/accuracy and variable support.
- EFSA FoodEx2 MTX 12.0 release match and rights; SSD2 catalogue version vs 2024 dataset (we use 2026-01-30 catalogue, not release-matched).
- ARPA Toscana sensor ownership/cadence; Trentino encoding/scope.
- MOSAICO release date and 1970-01-01 activation dates.

**Requires scientific decisions (human consultation; queue maintained):**
- `air-national-eea-units-and-sentinels`: eligibility of validity codes, negative non-sentinel values, sentinel documentation, pollutant/unit dictionary approval.
- `air-eea-coverage`: export/coverage denominator.
- `water-pesticides-and-pfas-qualifiers`: how `< LOQ`, `<10`, `(-)` and sums/isomers are interpreted statistically.
- `water-lombardia-qualifiers-units-and-limits`: `segno`, `valore_numerico_normalizzato`, `ne`/`nd`/`nv`, attention/legal limits.
- `food-pesticides-qualifiers`: VAL vs LOQ representation and denominators; continuous scale remains withheld.
- `soil-mosaico-status-and-coverage`: status/coverage meaning and safe wording; no prevalence/risk.
- `regional-socrata-duplicates-and-long-format`: whether/how duplicates and long-format rows should be weighted.
- `ws3-grins-variable-support`: GRINS daily series eligibility (stay withheld).
- Additional concrete evidence for consultation: EEA official pollutant vocabulary retrieved; official SSD2 catalogue label coverage 297/297 chemical params and 651/651 pesticide params; FoodEx2 MTX 12.0 coverage 944/945 + 333/333 food codes (1 unmapped `A19EK`); duplicate counts and coordinate-change counts per source; exact status counts.

**Missing source data:**
- EEA monitoring station coordinates (needed for non-candidate crosswalk; acquisition blocked 2026-12-29).
- National hydrography (MASE WFS) for river-line geometry; river sampling points only.
- ARPA Puglia drinking-water analyses for 2024/2025.
- Industrial emissions/facilities register (no acquired dataset); unavailable discovery path marked.
- PFAS/other regional water datasets not yet acquired (Piemonte, Emilia-Romagna, Campania, etc. remain operator handoff leads).

**Legal / publication restrictions:**
- Whole prototype is `internal_only`, `publication_state=withheld`; no public release authorized.
- MOSAICO relies on ISPRA site notice; layer-specific licence unresolved → internal preview only, no public redistribution.
- FoodEx2 MTX 12.0 vocabulary from `openefsa/foodex2-sca-backend` has no declared licence → internal lookup only; publication withheld pending rights clarification.
- EEA station coordinates would come from EEA (CC BY 4.0) once obtainable; interim GRINS (CC BY 4.0) crosswalk disclosed.
- ARPA Veneto/IODL/CC BY/CC0/CC-BY-4.0 attribution kept in sources; no publication.

## Terra Italia v3 addendum (2026-12-30)

The v3 milestone does not acquire new environmental datasets; it changes the
consumer interface, cartography and disclosure layer over the same verified
archive snapshots.

- **Geographic uncertainty flags.** EEA features carry
  `coordinate_uncertainty:"candidate_crosswalk"` in addition to the 632/648
  candidate crosswalk disclosure (16 excluded). MOSAICO features carry
  point-in-polygon `municipality_match` (`inside` 16,278 / `outside` 1,262 /
  `unknown` 5), `outside_municipality`, and `coordinate_uncertainty` flags in
  `mosaico.geojson`/`mosaico.json`; coordinates are unchanged. The UI renders
  distinct uncertainty rings, explanations, counts and an uncertainty filter.
- **Local multiscale basemap.** An optional pinned Protomaps Basemap v4 PMTiles
  extract of Italy (bbox `[6.63,36.62,18.52,47.09]`, maxzoom 13, 1.11 GiB) is
  copied/verified by `edh.citizen_basemap` and served by
  `edh.citizen_api` with HTTP Range. Natural Earth remains the fallback. The
  archive is OpenStreetMap-derived (ODbL, `© OpenStreetMap contributors ·
  Protomaps`), external, internal-only, not redistributed, and not tracked in
  Git. See `docs/citizen/cartography.md`.
- **Frontend v3.** Map-first consumer redesign with one compact category rail,
  collapsible legend/filters, contextual discovery with coverage/period,
  neutral count-only clusters, local overlapping-record chooser, timestamped
  chart module (`charts.js`), plain-language substance glossary
  (`content.js`, `docs/citizen/substance-glossary.md`), canvas share cards
  (`share-card.js`), atlas/contrast directions and light/dark themes
  (`tokens.css`), responsive mobile/tablet/landscape layout
  (`responsive.css`), and lazy loading of secondary data. See
  `docs/citizen/design-comparison.md` and `docs/citizen/data-contract.md`.
- **Verification.** Primary suite 511 passed / 22 skipped; geo suite 531 passed
  / 2 skipped; frontend 32 checks; chart/content 15 Node-executed behavioral
  tests; real rebuild plus browser CDP checks at desktop, mobile, tablet and
  landscape widths with 0 exceptions/console errors/external requests. Details
  and screenshots in `docs/citizen/README.md` and
  `docs/citizen/acceptance.json`.

## Terra Italia v3.1 addendum (2026-12-30)

Targeted visual/functional refinement over the same verified archive and
sealed bundles; no acquisition, back-end redesign, main merge or deployment.

- **Seamless cartography:** continuous Natural Earth base installed in both
  PMTiles and fallback modes; PMTiles detail layers are polygon-only for fills
  with ocean matched to sea, landuse fading in from regional zoom, raised road
  minzooms and no extract-boundary layers. Local labels from PMTiles `places`
  and named `water` layers use local fonts. Terni/Castelfiorentino blue bands
  were confirmed as a mixed-geometry fill-layer defect (river LineStrings
  filled as areas), not genuine water polygons or a coordinate error; fill
  layers now filter `$type == "Polygon"` and river lines render as lines.
  Coordinates and publisher identifiers were not modified.
- **Thematic visibility:** municipal choropleth fill-opacity floor ~0.44 at
  default intensity, optional 35–100% opacity slider, stronger national
  municipal boundaries, and a local-scale note that the colour describes the
  whole municipality.
- **Environmental visualization modes:** thematic default (actual values /
  availability / administrative classifications, unclustered numeric markers,
  composition clusters for MOSAICO) and neutral monitoring-coverage counts.
  Missing/sentinel/censored/uncertain encodings remain distinct; no spatial
  averages, interpolation or synthetic scores.
- **Legend/share/food:** selected-period legend headers, human context,
  concise qualifications, expandable method notes, plain-Italian copy,
  simplified class labels with exact values retained, observation-first share
  cards with map attribution/location and secondary technical IDs, prominent
  timestamped charts, and EFSA food-category exploration over existing
  top-60/top-12 aggregates in a dedicated non-geographic statistics view.
  FoodEx2 rights/release-match remains an internal-only blocker; food counts
  are not prevalence, exposure or compliance.
- **Tests/evidence:** see `docs/citizen/acceptance.json` (`v31_milestone`)
  and `ws3-review/citizen/screenshots-v31/`.
