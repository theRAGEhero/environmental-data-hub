# Terra Italia v2 — geographic alignment investigation and validation (2026-12-30)

## Reported symptom

Thematic municipal polygons appeared misaligned with the underlying basemap
terrain, particularly along coastlines, Sardinia, Sicily and northern Italy.

## Root cause (confirmed)

The defect was confined to the **basemap terrain image layer**. All vector and
point layers (ISTAT municipalities, Natural Earth countries/regions/lakes/
rivers/labels, EEA/GRINS/FVG/Puglia air stations, PFAS/pesticide/groundwater
sampling points, MOSAICO points) were already correctly transformed to EPSG:4326
and projected by MapLibre into Web Mercator. Three independent defects affected
the terrain image only:

1. **MapLibre image-source corner order was reversed (vertical flip).**
   `web/citizen/citizen.js` declared
   `BASEMAP_TERRAIN_BOUNDS = [[-15,27],[41,27],[41,66],[-15,66]]` (bottom-left
   first). MapLibre's style specification and vendored 4.7.1 implementation
   require clockwise order starting at **top-left**:
   `[top-left, top-right, bottom-right, bottom-left]`; `ImageSource.setCoordinates`
   projects the four corners with `LngLat`→Mercator and binds vertex UVs as
   `a[0]→(0,0), a[1]→(1,0), a[3]→(0,1), a[2]→(1,1)`. The old array therefore
   rendered the terrain image vertically flipped (north at the bottom).
2. **The raster was equirectangular (linear in latitude) while MapLibre image
   sources interpolate texture rows linearly in Web Mercator.** Even with
   correct corners, a plate-carrée image mapped to `[-15,27,41,66]` is displaced
   by latitude-dependent amounts in its interior: at Italy (~42°N) the linear
   Mercator fraction is 0.698 versus the equirectangular fraction 0.615, a
   ~3.2° latitude error (~350 km). The source raster must be warped to
   EPSG:3857 rows before use.
3. **Terrain crop lost one source row.** `scripts/citizen_terrain.py` used
   `int()` truncation for the south edge (1889.9999999999998 → 1889), producing
   1680×1169 instead of the exact 1680×1170 crop (source edges -15..41 /
   27..66), then stretching it over the full bounds — a secondary ~0.03°
   (~3.7 km) north-south scale error.

No arbitrary visual offsets were applied.

## Fix

- `scripts/citizen_terrain.py` now crops the exact pixel edges
  `(4950, 720, 6630, 1890)` = 1680×1170 and resamples each output row by
  inverse Web Mercator latitude (EPSG:3857) to a 1680×1820 raster (aspect
  1.083333 vs Mercator 1.083332, 0.0001% error), preserving the pale grading.
  Output is pinned as `ws3-review/citizen/basemap-source/terrain.jpg`.
- `src/edh/citizen_basemap.py` constants/fallback updated (`TERRAIN_HEIGHT=1820`,
  Mercator row warp helper) and `sources.json` records
  `terrain.projection="EPSG:3857 (Web Mercator)", lonlat_bounds=[-15,27,41,66],
  pixel_size=[1680,1820]`.
- `web/citizen/citizen.js` `BASEMAP_TERRAIN_BOUNDS` corrected to
  `[[-15,66],[41,66],[41,27],[-15,27]]` (top-left, top-right, bottom-right,
  bottom-left). Vector layers, label projection and data coordinates were not
  changed.

## Validation of each item

### Coordinate reference systems / MapLibre
- All GeoJSON data layers are EPSG:4326 lon/lat; MapLibre converts to Web
  Mercator at runtime. DOM labels use `map.project([lon,lat])`.
- MapLibre image source corners verified against vendored `ImageSource`
  (`setCoordinates` / `_boundsArray`) and style spec order; corrected corners now
  map TL→(-15,66), TR→(41,66), BR→(41,27), BL→(-15,27).

### Terrain raster georeferencing
- Natural Earth `NE1_50M_SR_W.tif` = 10800×5400 geographic WGS84, TFW pixel
  0.0333333°, origin (-179.98333, 89.98333); exact crop edges verified to
  lon -15.0..41.0, lat 27.0..66.0.
- Output row mapping verified by construction; output dimensions 1680×1820.
- Browser pixel validation (`screenshots-alignment/basemap-only.png`, map
  centered 42.2N/12.5E zoom 5.6, labels hidden; known independent land/sea
  points projected with Web Mercator): screenshot RGB matches `terrain.jpg` at
  every point and `r-b` separates land (+2..+9) from sea (-22..-26):
  Roma, Milano, Sardegna, Sicilia, Corsica, Po Valley = land; Tyrrhenian,
  Adriatic, Gulf of Genoa, Ionian = sea.

### Natural Earth source projections
- All source GeoJSON layers are EPSG:4326 lon/lat; no reprojection applied.
  Clipping/simplification (0.02°/0.01°, 3-decimal rounding) preserves location:
  `basemap/countries.geojson` Italia bbox `(6.628, 36.688, 18.486, 47.082)`;
  `italy_regions.geojson` union bbox `(6.603, 35.489, 18.516, 47.08)`;
  labels carry Natural Earth `LABEL_X/LABEL_Y`/city coordinates.

### ISTAT geometry transformations
- Municipalities are transformed in `citizen_build.py` with
  `Transformer.from_crs("EPSG:32632","EPSG:4326",always_xy=True)` and
  `shapely.transform`, then simplified 0.002° (~200 m).
- Independent city-point test (coordinates outside the source geometry): all
  tested city centres fall inside their correct municipality polygon — Roma
  058091, Milano 015146, Napoli 063049, Palermo 082053, Cagliari 118006,
  Torino 001272, Bolzano 021008, Aosta 007003, Trieste 032006, Bari 072006,
  Venezia 027042, Firenze 048017.
- Independent polygon comparison against Natural Earth 10m Italian regions:
  area overlap 98.57% of Natural Earth / 99.14% of municipalities; median
  boundary distance 0.44 km, p90 1.58 km; bbox agreement ~0.02°; centroid
  difference 0.015° lat (~1.7 km, explained by generalized coastline). No
  systematic shift/rotation/scale.

### Environmental station and sampling-point coordinates
- All layers are EPSG:4326 (WGS84). Veneto river/lake points use EPSG:3003
  (`Gauss Boaga fuso ovest` → WGS84); MOSAICO uses EPSG:32632 → WGS84.
- Checked with municipality polygons and known places:
  - Veneto rivers/lakes: Cencenighe/Biois 11.968,46.351; Verona Adige
    11.043,45.422; Lago di Fimon 11.544,45.474 — all match.
  - FVG groundwater/surface: Polcenigo 12.497,46.040; Gorizia 13.609,45.953;
    Trieste 13.820,45.609 — all inside/on correct municipalities.
  - Lombardia groundwater: Mede 8.740,45.097; 334/345 name-matched points inside
    their municipality, remainder on generalized boundary (max 0.006°) —
    consistent.
  - Puglia air: Bari stations 16.86–16.89,41.10–41.12; 71/74 inside municipality,
    3 within 0.01° of boundary.
  - FVG air: Gorizia 13.616,45.937; all 110 points inside Italy buffer.
  - EEA/GRINS: 627/632 inside matched municipality; 5 coastal stations within
    0.001° of coast; 632/648 codes matched; 16 unmatched excluded.
  - PFAS Veneto: 1,274/1,372 matched points inside municipality; exclusions are
    lagoon/coastal/water points and 1 non-Veneto point (source-recorded), max
    distance 0.26°; coordinates align with known places (e.g. Brentino Belluno
    Adige valley).
  - MOSAICO: 16,278/17,540 with municipality code inside polygon; 1,262 outside
    (514 >0.1°, 74 >0.5°) are **source coordinate anomalies** in the published
    WFS layer (e.g. a Rimini procedure at 9.89E,44.90N; no conventional flag)
    preserved verbatim, not a transform error; transform verified by Terni
    12.616,42.562 and other matched points.
- Thematic point layers were not shifted.

### Zoom-level validation
- National (Italy + Europe context): desktop and mobile screenshots show
  municipality coastline/islands matching terrain relief (Sardinia, Sicily,
  peninsula, Alps).
- Regional: Sardinia, Sicily, northern Italy (Alps/Po Valley/lakes) at z≈7.2–7.5
  align with terrain and Natural Earth outlines.
- Local: Venice lagoon coast, Rome/Tyrrhenian coast and Sardinian coast at
  z≈9.8–10.2 show polygons terminating on the terrain sea edge without lateral
  or north-south offset.
- New screenshots: `ws3-review/citizen/screenshots-alignment/`
  (`desktop-national.png`, `desktop-regional-sardinia.png`,
  `desktop-regional-sicily.png`, `desktop-regional-north.png`,
  `desktop-local-venice.png`, `desktop-local-rome.png`,
  `desktop-local-sardinia.png`, `mobile-national.png`,
  `mobile-local-venice.png`, `basemap-only.png`); updated functional
  screenshots in `ws3-review/citizen/screenshots-v2/final-*`.

## Terra Italia v3 — geographic uncertainty made visible (2026-12-30)

The v3 interface preserves every source coordinate and the alignment fixes
above. Uncertain positions are now disclosed in the data projection and in the
map UI instead of being silently corrected:

- **EEA monitoring stations.** Every `aria_eea.geojson` feature carries
  `coordinate_uncertainty: "candidate_crosswalk"` alongside the existing
  `crosswalk: "station_code_candidate"`; 632/648 station codes were matched to
  the GRINS registry and 16 remain excluded. The map renders an outer
  uncertainty ring on these stations, the legend/detail explain that the
  position is provisional (candidate station-code crosswalk to GRINS, not
  verified by EEA), and the qualification is carried into share cards/state.
  No coordinate is moved.
- **MOSAICO procedure records.** At build time the primary municipality polygon
  (`municipalities.geojson` ISTAT 2026-01-01 boundaries) is checked against
  each transformed point's `municipality_code` using a point-in-polygon test.
  Each feature receives `municipality_match` (`inside`/`outside`/`unknown`),
  `outside_municipality` (bool) and `coordinate_uncertainty` (`none`,
  `conventional`, `outside_municipality`,
  `conventional_outside_municipality`, `unknown_municipality_geometry`).
  Counts in `mosaico.json` (`municipality_match`, `outside_municipality`,
  `municipality_geometry_unavailable`, `coordinate_uncertainty`) disclose the
  result: 16,278 inside, 1,262 outside the indicated primary municipality,
  and 5 records whose municipality code has no geometry in the valid set
  (17,545 records total). These are flags only; source coordinates are
  preserved verbatim and no record is reassigned.
- **UI treatment.** Conventional-coordinate records and records outside the
  indicated municipality get distinct marker rings/badges and a position-quality
  filter (all / conventional / outside / any uncertain), separate from
  contamination-status colours. Detail panels, legend notes and share cards
  explain that these are provisional/administrative positions, not verified
  precise contamination locations. The 1,995 conventional-coordinate flags and
  1,262 outside-municipality flags are reported as counts, not accuracy radii
  or corrections.

## Terra Italia v3.1 — Terni and Castelfiorentino blue-area investigation (2026-12-30)

Two local screenshots (Terni and Castelfiorentino, `siti-mosaico` at
zoom ≈12.5) showed broad blue bands along the Nera/Velino and Elsa river
corridors that looked unlike normal river widths. The investigation did not
change any coordinate.

- **What the source data contains.** The pinned PMTiles `water` source-layer
  is mixed-geometry. At Terni it contains genuine water polygons
  (`kind: "water"`, `kind_detail: "river"|"lake"|"basin"`), river/canal
  *LineString/MultiLineString* features (`kind: "river"|"canal"`, including
  named `Nera`, `Velino`, `Canale Recentino`), and small water polygons
  (e.g. basins). At Castelfiorentino the `kind: "water"` /
  `kind_detail: "river"` polygon has an area of about 0.108 km² over a
  ~3 km × 4.6 km bbox (a normal narrow river corridor), while the named
  `Elsa` river is a LineString. No coordinate transformation was wrong.
- **Confirmed rendering/classification cause.** The v3 style applied a
  `fill` layer (`basemap-pmtiles-water`) to the whole mixed-geometry `water`
  source-layer without a geometry-type filter. Live MapLibre 4.7.1 checks:
  hiding the fill layer removed the broad blue band; setting the fill filter
  to `kind == "river"` painted the same broad band in red from the
  LineString river features. In other words, the fill layer effectively
  filled closed river lines as areas. The `earth` source-layer has the same
  mixed-geometry risk (it contains cliff LineStrings at high zoom).
- **Fix.** Fill layers now filter to `$type == "Polygon"`; ocean polygons
  are painted with the exact background sea colour; water polygons
  (`kind` `water`/`lake`) are painted with the water colour; river/canal
  lines are drawn only by line layers. The Terni/Castelfiorentino screenshots
  after the fix show narrow river lines and genuine small water polygons
  without the false filled bands. Geographic coordinates and source
  identifiers were untouched.
