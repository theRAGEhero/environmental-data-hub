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
  attribution `© OpenStreetMap contributors` is shown (linked to
  `https://openstreetmap.org/copyright` in the attribution control) along with
  the Protomaps credit. Natural Earth is public domain ("Made with Natural
  Earth" optional). MapLibre GL JS is BSD-3-Clause; PMTiles client is
  BSD-3-Clause; Protomaps basemap style code is BSD-3-Clause/CC0 design, and
  modified styles must not be named "Protomaps".
- The archive is internal runtime data, not tracked in Git, not publicly
  served, and not redistributed. Any future public deployment requires a
  human licensing/redistribution review; this milestone does not authorise
  public distribution.
