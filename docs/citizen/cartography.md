# Terra Italia v3 — multiscale cartography decision

Date: 2026-12-30. Status: implemented locally with Natural Earth fallback; no
public deployment or data redistribution. Internal-only / withheld remains.

## Options evaluated

| Option | Detail / fit | Storage and tooling | Local/offline | Decision |
|---|---|---|---|---|
| **Protomaps Basemap v4 PMTiles** (OpenStreetMap-derived, Planetiler) | National overview through local streets/buildings; schema v4 `earth`, `landuse`, `landcover`, `water`, `roads`, `buildings`, `boundaries`, `places`, `pois` | One archive extracted with the `go-pmtiles` CLI; no tile server; needs HTTP Range support and a local JS PMTiles client | Excellent: one file, build-time extraction, no runtime external requests | **Primary local basemap when present** |
| OpenFreeMap self-hosted | OSM + Natural Earth, OpenMapTiles schema | Planet ~170 GB self-hosted; weekly planet dumps; overkill for Italy local app | Public instance would be an external runtime dependency; self-host is feasible but heavy | Not used |
| Locally served ZXY vector tiles | Same cartography as PMTiles | Thousands/millions of files or a tile server | Works offline but packaging/worst-case inode count worse than one archive | Not used |
| Raster tiles | Styled/baked; not restylable or queryable | Static PNG/WebP pyramids | Good fallback only | Not primary |
| Natural Earth 10m/50m GeoJSON + shaded relief | Excellent national/regional context; no local streets | Small, public domain, already local | Excellent offline fallback and DOM labels | **Retained fallback** |
| Self-built Planetiler | Full control | Needs OSM Italy extract (~2.1 GB) + Java/Maven | Feasible future path | Deferred |

Sources: Protomaps basemap downloads/build docs
(<https://docs.protomaps.com/basemaps/downloads>,
<https://docs.protomaps.com/basemaps/layers>), OpenFreeMap self-hosting
(<https://github.com/hyperknot/openfreemap/blob/main/docs/self_hosting.md>),
Natural Earth terms (<https://www.naturalearthdata.com/about/terms-of-use>),
PMTiles + MapLibre example
(<https://docs.protomaps.com/pmtiles/maplibre>), OSMF tile policy
(<https://operations.osmfoundation.org/policies/tiles/>).

## Implemented acquisition and storage

- Source: pinned Protomaps v4 daily build `https://build.protomaps.com/20261230.pmtiles`
  (tileset version 4.15.2, OSM replication time 2026-12-30T04:00:00Z).
- Extract: Italy bbox `[6.63, 36.62, 18.52, 47.09]`, maxzoom 13, produced with
  `go-pmtiles 1.31.2 extract`. Measured sizes on 2026-12-30: maxzoom 12 ≈
  550 MiB; maxzoom 13 ≈ 1.11 GiB (1,193,071,580 bytes, SHA-256
  `462e4446a53532d77d185e18d69255821429067061ff9e04d3aae3a60b0a6865`).
  maxzoom 13 adds more residential/service road geometry and neighbourhood
  texture while keeping runtime storage reasonable; maxzoom 12 remains a
  compact alternative.
- The archive and sidecar live outside Git under
  `ws3-review/citizen/basemap-source/italy.pmtiles` and
  `italy.pmtiles.json`. `edh.citizen_basemap` validates the magic bytes and
  SHA-256 deterministically, copies the archive to the runtime `basemap/`
  directory, records it in `basemap/sources.json`, and never fetches at build
  or serve time. `scripts/citizen_basemap_tiles.py` is the operator
  verification/sidecar helper; `build_citizen_data` and the server never call
  the network.
- `edh.citizen_api` serves `/data/basemap/italy.pmtiles` from an exact
  allowlist with HTTP `Range` (`206`/`416`), streaming, security headers, no
  `Content-Encoding` on the archive, and path/symlink protections. The archive
  is never loaded whole into memory by the server.

## Runtime cartography

- MapLibre GL JS 4.7.1 remains vendored locally. The vendored `pmtiles` JS
  client (4.5.0, BSD-3-Clause, license text retained) registers a same-origin
  `pmtiles://` protocol; the URL is constructed at runtime from
  `window.location.origin` and `/data/basemap/italy.pmtiles`, so no external
  URL is embedded in the client code or runtime requests.
- When `basemap/sources.json` contains `pmtiles`, the map style adds
  theme-aware vector layers: earth/land, landcover/landuse, water, restrained
  country/region boundaries, road hierarchy (casing/fill, bridges/tunnels,
  zoom-scaled widths), and buildings from zoom 13. Terrain shaded relief and
  Natural Earth vectors remain available as fallback and optional subtle relief.
- Text labels stay as DOM overlays from the local Natural Earth `labels.json`
  (no glyph PBF dependency). Local streets/neighbourhoods are rendered as
  geometry; named street labels are a known limitation. If named neighbourhood
  labels become required, a locally vendored glyph subset or an additional
  local label source must be reviewed and added explicitly.
- If the archive or `pmtiles` metadata is absent or fails to load, cartography
  falls back to the existing Natural Earth 1:50m/10m vectors and pre-warped
  shaded-relief image. Alignment corrections from
  `docs/citizen/geographic-validation.md` are preserved (terrain corners
  top-left/top-right/bottom-right/bottom-left and EPSG:3857 row warp).
- No 3D terrain/DEM is introduced in this milestone; excellent 2D cartography
  and progressive detail were prioritised.

## Licensing and attribution

- OpenStreetMap data in the PMTiles archive is an ODbL Produced Work; visible
  attribution is shown as plain text `© OpenStreetMap contributors` in the
  compact attribution control, with the full source string and "dettagli in
  Dati e metodo" exposed via title/aria-label, along with the Protomaps and
  Natural Earth credits. The UI deliberately embeds no external URLs/links
  (CSP and local-only policy); whether a hyperlink to the OSM copyright page
  is required for any future public release is a human licensing-review
  question and is not decided here. Natural Earth is public domain ("Made with
  Natural Earth" optional). MapLibre GL JS is BSD-3-Clause; PMTiles client is
  BSD-3-Clause; Protomaps basemap style code is BSD-3-Clause/CC0 design, and
  modified styles must not be named "Protomaps".
- The archive is internal runtime data, not tracked in Git, not publicly
  served, and not redistributed. Any future public deployment requires a
  human licensing/redistribution review; this milestone does not authorise
  public distribution.

## Terra Italia v3.1 — seamless base and local labels (2026-12-30)

### Confirmed defects found in the v3 code and 26 desktop/mobile screenshots

1. **Rectangular PMTiles coverage boundary.** Natural Earth was installed
   only as a fallback when PMTiles failed. In PMTiles mode the map started from
   only the `background` sea colour plus PMTiles layers. At national/European
   zoom the low-zoom tiles cover a rectangular tile extent; land existed only
   inside that extent, PMTiles ocean polygons were painted with the lake/water
   colour (`#b9d6d9`) instead of the sea background (`#d7e7e8`), and
   `landuse`/`natural` tints were visible across the extract rectangle. This
   produced the visible rectangular boundary and missing neighbouring-country
   land at national and European zooms.
2. **Terni and Castelfiorentino blue bands were a rendering/classification
   defect, not genuine water polygons.** The PMTiles `water` source-layer is
   mixed-geometry: river and canal *line* features (`kind: "river"`/`"canal"`)
   share the layer with water *polygon* features (`kind: "water"`/`"lake"`).
   The v3 `basemap-pmtiles-water` fill layer had no geometry-type filter.
   Live MapLibre 4.7.1 queries showed that filtering this fill layer to
   `kind == "river"` reproduced the same broad blue band from the Elsa/Nera
   river LineStrings, while hiding the fill layer removed it. The source
   coordinates were correct; the fill layer was effectively rendering river
   lines as filled areas. The same mixed-geometry risk applied to `earth`
   (which also contains cliff lines at high zoom).
3. **Missing local labels.** The Natural Earth 50m label set contains only 21
   Italian populated places (and its city labels ended at zoom 12); no local
   town/village or river/lake names were available at z12–14 because glyph
   PBFs are not bundled.

### Implemented fix

- **Continuous Natural Earth base always installed.** `buildMapStyle` adds
  Natural Earth GeoJSON sources (countries/regions/lakes/rivers) and
  `loadBasemap` always installs `installNaturalEarth` after data load in both
  PMTiles and fallback modes. The base stack is: background sea → Natural
  Earth land fill → (fallback only) pre-warped terrain relief → Natural Earth
  lakes/rivers → PMTiles detail layers → Natural Earth country/region
  boundary lines → thematic layers.
- **PMTiles detail overlay with correct geometry filters.** All PMTiles fill
  layers now filter to polygons only (`$type == "Polygon"`): `earth`,
  `landuse`, `natural`, `water`, `buildings`. Ocean polygons are a separate
  `basemap-pmtiles-water-ocean` layer painted with the exact `p.sea` colour;
  water polygons (`kind` `water`/`lake`) are painted with `p.water`; river
  lines are drawn only by line layers from `water` LineStrings and
  `physical_line`. PMTiles `earth` uses the same `p.land` colour as the
  Natural Earth land fill, so the extract edge is colour-continuous.
  `landuse`/`natural` fade in from opacity 0 at zoom 8; roads start at zoom 7
  (minor 10.5, bridges/tunnels 12); buildings at 13. PMTiles boundary layers
  were removed from the default stack because they stop at the extract edge;
  Natural Earth country/region boundary lines are continuous everywhere.
- **Fallback preserved.** If the PMTiles archive fails, `removePmtiles`
  removes only the `basemap-pmtiles-*` layers/source; the Natural Earth base
  remains and the terrain relief layer is added.
- **Local geographic labels (DOM, local fonts, no glyph PBFs).** In addition
  to the Natural Earth label overlay, `updateMapLabels` queries loaded PMTiles
  `places` (`city`/`town`/`village`/`hamlet`/`suburb`/`neighbourhood`, with
  `name:it`/`name`, respecting `min_zoom`) and named `water` features (river
  and canal lines at their midpoint; lake/water polygons at their centroid).
  Candidate labels are capped per zoom, sorted by place rank/population,
  deduplicated against static labels, collision-checked against the same
  rectangle set, and removed cleanly on movement/reset. They use the local
  OFL Manrope/Newsreader font stack. Natural Earth city labels remain
  available through zoom 14 (`citizen_basemap.py`).
- **Refined atlas palettes.** Light atlas sea/land/water were deepened and
  harmonised (`#cfe2e4` / `#f7f2e6` / `#a8cfd6`) with stronger boundaries;
  dark atlas uses `#0b2225` / `#1b3834` / `#123f4a`. Contrast style is
  unchanged. No coordinates were modified; no external tiles, glyphs, sprites
  or network requests were added.
- **Composition-aware cluster badges.** `updateClusterBadges` accepts an
  optional composition descriptor (keys, colours, labels) and renders a small
  stacked colour bar plus count inside the same neutral `.cluster-badge`
  container; without composition it renders the neutral count badge.
  MOSAICO uses this to show the documented administrative-status composition
  of a cluster without implying contamination severity.
