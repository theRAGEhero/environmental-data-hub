# Terra Italia v3 — comparative design investigation

Date: 2026-12-30. Scope: design principles only. No AcquePulite code, assets,
scores or scientific interpretations were copied or imported. AcquePulite is
EUPL-1.2 (read-only local checkout at commit `8295e58b9aee05137cae8c88098d1eacfb4bf348`);
Terra Italia remains MIT code with its own independent implementation.

## 1. AcquePulite: principles worth adopting

The strongest ideas are interaction and cartographic principles, not its
pollution-score or proximity interpretation:

- **Styled vector basemap per source layer.** `frontend/src/MapView3D.jsx`
  repaints OpenFreeMap/OpenMapTiles vector layers into a muted light palette
  (water `#dceff7`, boundaries `#526d7b/#a6b5bd`, roads `#d2dce1`) and a
  separate dark variant; overlay layers are rebuilt after `style.load`
  (`MapView3D.jsx:4-11, 13-50, 70-114, 207-213`). Context lines, quality
  reaches and waterway network widths scale with zoom
  (`MapView3D.jsx:257-341, 414-441`).
- **Compact floating controls, one panel at a time.** A floating workspace
  button and L-shaped tool dock (layers/filters with active count) sit on the
  map; only one tool panel opens and outside click/Escape closes it
  (`frontend/src/LayerControl.jsx:44-57, 65-86, 88-230`;
  `frontend/src/styles.css:1105-1207, 1384-1406`).
- **Collapsible detail drawer and mobile bottom sheet.** Grab handle,
  full-screen toggle, close button and internal scroll on desktop
  (`frontend/src/App.jsx:382-399`), becoming a peek/max-height bottom sheet on
  mobile (`frontend/src/styles.css:590-625, 1073-1091`).
- **Persisted light/dark theme coupled to basemap paint.** Theme, basemap,
  layers and filters persist; light UI selects a light basemap and sets
  `data-ui-theme`/`color-scheme` (`frontend/src/App.jsx:33-45, 248-257,
  290-293, 317-322`; `frontend/src/LayerControl.jsx:104-117`).
- **Strong selection and linked context.** Selecting a river/station opens the
  drawer and highlights a halo/outline while dimming other reaches
  (`frontend/src/MapView3D.jsx:273-293, 355-385, 443-505`;
  `frontend/src/RiverPanel.jsx:223-246`).
- **Contextual exploration with explicit caveats.** Detail panels progress from
  identity and source to knowledge, context, facilities and caveats, keeping
  limitations next to the data (`frontend/src/RiverPanel.jsx:125-185,
  223-246, 360-438, 441-524, 526-600`).
- **Source/coverage information is first-class.** A sources drawer lists
  coverage, integrated regional adapters versus baseline, geometry counts,
  licences and update date (`frontend/src/DataSourcesPanel.jsx:25-147`).
- **Do not copy:** EUPL source/assets; derived `pollution_score`; five-level
  severity filters and "Critical" HUD (`App.jsx:47-83, 228-239`); legal-limit
  screening bars; "facilities within 3 km / potential sources" proximity
  framing (`RiverPanel.jsx:185-219, 360-438`). Terra Italia keeps source-reported
  values only, no composite scores, thresholds or exposure/risk inference.

## 2. Principles from map-first consumer products

- **Windy** keeps the map full-bleed and puts layer selection, timeline and
  legend around a single data field; it separates *what* (layers) from *how*
  (settings), and exposes source/model caveats without leaving the map
  (<https://api.windy.com/map-forecast/docs>,
  <https://media.windy.app/page144770606.html>). Terra Italia adopts one active
  thematic view with its legend/time rail adjacent to the map, not a permanent
  panel wall.
- **Electricity Maps** uses one dominant, explained color scale, states
  coverage and granularity, and labels preliminary/estimated status rather than
  implying certainty (<https://help.electricitymaps.com/en/articles/10825301-what-do-the-colors-on-the-map-mean>,
  <https://help.electricitymaps.com/en/articles/13168664-understanding-electricity-maps-data>).
  Terra Italia labels candidate coordinates, censored values, visualization
  classes and coverage in the same spirit: one semantic layer at a time,
  explicit method/coverage, no red/blue "safe/danger" implication.
- **FlightRadar24** combines ready-made filter chips with custom filters,
  allows faded context and a structured expandable detail panel
  (<https://support.fr24.com/support/solutions/articles/3000120424-how-to-use-filters>,
  <https://flightradar24.com/blog/inside-flightradar24/an-overview-of-the-updated-flight-information-panel-on-flightradar24-com>).
  Terra Italia uses neutral cluster counts, local overlapping-record choosers
  and expandable technical metadata.
- **Google Maps** combines a full-bleed map, search, a layers sheet, suggestion
  chips instead of forms and persistent multi-height bottom sheets on mobile
  (<https://support.google.com/maps/answer/3092439,
  <https://m3.material.io/components/bottom-sheets/guidelines>). Terra Italia
  uses predefined discovery questions, contextual detail sheets and keeps the
  map interactive while a sheet is open.

## 3. Visual directions evaluated

Both directions reuse the local Newsreader + Manrope fonts, MapLibre 4.7.1,
the local basemap and the same 19 layers. Class meanings never change with
theme.

**A. Editorial environmental atlas (default).** Warm paper/ivory surfaces,
pale blue-teal sea, forest-green structure, terracotta selection/caveat accent,
gold period marker; Newsreader display headings and Manrope UI text; refined
restrained cartography with subtle borders and soft glass chrome. Dark variant
uses deep green-ink surfaces and paper text with the same data semantics.
Chosen as default: it fits the existing pale Natural Earth relief and
typography, reads as an atlas rather than an emergency console, keeps caveats
readable, and separates chrome from data without hiding provenance.

**B. High-contrast environmental map (opt-in).** Ink/deep-slate cartography,
stronger geographic contrast, brighter sequential data steps, minimal chrome,
high-contrast halos/casings, Manrope-led UI with Newsreader retained for data
titles. Retained as a user-selectable style for dense point layers, low-light
use and accessibility preference. It is not the default because strong
dark/high-contrast treatment can be read as severity or alarm, conflicting
with the project's no-risk-inference posture.

The implementation stores both in design tokens (`web/citizen/tokens.css`),
with light/dark mode independent of the atlas/contrast style choice.

## 4. Default homepage layer evaluation

| Candidate | Coverage | Visual impact | Informational usefulness | Scientific defensibility | Verdict |
|---|---|---|---|---|---|
| `suolo-consumo` | National, 7,892 valid municipal geometries (4 omitted), ISPRA/SNPA 2025 | Very high: fills Italy, immediate pattern | High: "my comune" percentages, official annual source | Source-reported `%` of municipal territory; fixed visualization classes (intervals), not thresholds; lexical candidate join disclosed | **Default** |
| `aria-eea` | National, 632/648 stations, Jan 2024 hourly | Medium at national scale: 632 points can be sparse | High: real hourly observations, time exploration, 7 pollutants | Candidate station-code→GRINS crosswalk unapproved; raw hourly no averaging; validity/sentinel decisions pending | Featured discovery, not default until crosswalk/semantics reviewed |
| `acqua-pfas-veneto` | Veneto only, 1,373 points, 2013–2026 | High local density | Very high public interest; matrices/sums/censoring | Solid internal source display; regional coverage must not imply national | Discovery, not default |
| `siti-mosaico` | National, 17,545 procedure records | Medium: points | Useful "where procedures are" | Administrative procedures, not unique sites/severity; 1,995 conventional coordinates; 1,262 outside indicated municipality; licence unresolved | Discovery, not default |
| EFSA / Puglia dashboards | Non-geographic counts | Not map-first | Useful for food/drinking water | Counts only, no geography/concentration/compliance | Secondary dashboards |

Decision: keep `suolo-consumo` as the homepage default for explicit reasons
(national polygon coverage, immediate local usefulness, clear annual period,
official source and no unresolved hourly/crosswalk interpretation). The
evaluation is recorded so the choice is not merely path dependence. `aria-eea`
is a first-class discovery view and remains one constant away from becoming
default after human review of the candidate station crosswalk and pending
validity/sentinel methodology.

## 5. Implemented interaction patterns

- One compact five-category rail; category selection opens that category's
  default layer; a single collapsible layer sheet is opened on demand for
  alternative layers, descriptions and notes.
- One concise collapsible legend per active layer (category/period, unit,
  class/status legend, source, caveat chip), with selectors in a collapsible
  filter section and a layer-switch action.
- Contextual discovery chips with coverage/period/context banner; no form,
  onboarding flow or search dependency.
- Neutral count-only clusters at national/regional scale for dense point
  layers; individual observations and larger hit targets locally; overlapping
  records selectable via a chooser.
- Distinct encodings: sequential numeric classes, amber below-quantification
  rings, gray/violet missing/other-text, white/orange source validity borders,
  candidate-crosswalk/uncertain-position rings, categorical administrative
  statuses, monitoring-location markers. Warning red is not used for
  categorical admin statuses or numeric classes.
- Geographic uncertainty: EEA candidate crosswalk disclosed on every station
  and in legend/detail/share; MOSAICO conventional-coordinate and
  outside-municipality flags shown distinct with filters and counts; no
  coordinate correction.
- Mobile: full map viewport, horizontal category/discovery rails, collapsible
  legend, bottom-sheet details/dashboards leaving the map visible, 44px touch
  targets, measured camera padding.
- Share: hash preserves layer/camera/selection/selectors/uncertainty/theme;
  downloadable canvas share card includes map/chart, main observation,
  location, date, source, essential caveat and internal-only qualification;
  copy-link text states the local-only limitation.

## 6. Limitations and open decisions

- Product principles are based on public documentation/captures and the pinned
  AcquePulite checkout; no live usability study was performed.
- Human review is still required for the EEA station crosswalk and
  validity/sentinel semantics, the soil lexical candidate join, MOSAICO
  status/coverage/licence wording, FoodEx2 vocabulary rights and all pending
  methodology questions in `decisions/methodology.yaml`.
- The prototype remains `internal_only` / `withheld`; no public deployment or
  data redistribution is authorised.

## 7. Terra Italia v3.1 refinement decisions (2026-12-30)

The v3.1 milestone is a targeted refinement of the existing map-first
experience; it adds no new themes, datasets, acquisition campaigns or backend
redesign.

- **Seamless atlas base.** Natural Earth vectors are always installed as the
  continuous pan-European/Mediterranean base (land, lakes, rivers, country and
  region boundaries), and the pinned Protomaps PMTiles extract supplies local
  landuse, water, roads and buildings only where available. Ocean polygons
  match the background sea; fill layers are polygon-only; landuse fades in
  from regional zoom; road minzooms avoid national/European extract edges.
  This removes the visible rectangular coverage boundary and restores
  neighbouring-country land without modifying coordinates.
- **Local labels with local fonts.** PMTiles `places` and named `water`
  features feed the existing DOM label overlay (Manrope/Newsreader, no glyph
  PBFs or network); local towns, villages, neighbourhoods and rivers appear
  at z11–14 alongside global Natural Earth labels.
- **Thematic visibility at all scales.** The municipal choropleth opacity no
  longer collapses to 0.02 at z15: it has a floor of about 0.44 at default
  intensity, an optional 35–100% intensity slider, and a compact local-scale
  note stating that the colour describes the whole municipality, not
  buildings or parcels. Municipal boundary thickness at national scale is
  increased.
- **Values and classifications before counts.** Point layers have two
  explicit visualization modes:
  - default **thematic** mode shows actual measured values / availability /
    administrative classifications with their existing sequential or
    categorical encodings, missing/censored/uncertain distinction, and
    geography-uncertainty rings. Numeric point layers are unclustered so real
    measurements are visible at national scale; MOSAICO keeps composition
    clusters whose stacked bar shows the distribution of documented
    administrative statuses (not severity or prevalence).
  - **coverage** mode shows neutral station/sampling-point count clusters for
    monitoring coverage only, clearly labelled as non-environmental counts.
  No spatial averages, interpolated surfaces or synthetic scores were added.
- **Simpler legend, fuller method.** The legend prioritises human-readable
  parameter, actual selected date/time/year/matrix, unit, colour scale,
  geographic coverage, concise qualifications and source; detailed
  methodological prose and exact numeric class intervals move into an
  expandable "Note sul metodo" section. Technical phrasing such as
  "join lessicale candidato" is rendered in plain Italian with the same
  meaning; simplified boundary labels retain exact values in tooltips and
  method notes.
- **Observation-first sharing.** The exported canvas card prioritises the
  environmental observation (e.g. "PFAS nelle acque sotterranee", the measured
  value and unit, documented municipality/locality, observation date,
  parameter identity, source, essential caveat) and moves technical
  identifiers to secondary metadata; map snapshots include attribution and a
  documented location plate. The preview shows the exported card once rather
  than duplicating all fields in HTML. Historical charts move up in detail
  panels while keeping timestamp axes and censoring semantics.
- **Food and non-geographic statistics.** EFSA dashboards remain counts-only
  and gain exploration by food category alongside contaminant, built strictly
  from the existing top-60-parameter/top-12-food aggregates (explicitly
  disclosed as non-exhaustive; no prevalence/compliance/exposure inference;
  FoodEx2 rights and release-match remain unresolved internal blockers).
  Non-geographic dashboards open in a dedicated statistics view with the map
  hidden instead of an irrelevant map background.
