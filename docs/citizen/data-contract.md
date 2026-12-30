# Terra Italia v2 — citizen data contract (internal, withheld)

This contract is the interface between the deterministic Python projection
(`edh.citizen_build` + `edh.citizen_environment` + `edh.citizen_basemap`) and
the static frontend in `web/citizen/`. Everything stays **internal_only** and
**withheld** from publication. Source records are displayed as reported by the
publisher; no thresholds, composite scores, health risk, exposure, interpolation
or cross-source joins are derived by the frontend.

## Build inputs

`edh.citizen_build` keeps its existing sealed-bundle arguments and adds three
optional arguments:

- `--archive PATH` — read-only `environmental-data-storage/` root. When given,
  every consumed snapshot manifest is read and the raw file `sha256` is checked
  against the manifest before reading. Never writes to the archive.
- `--vocab PATH` — JSON vocabulary file (default external
  `ws3-review/citizen/vocab/efsa_vocab.json`). Contains `ssd2.param/unit/...`
  and `foodex.terms` label maps plus provenance. If omitted, raw codes are used.
- `--basemap-source PATH` — directory with pinned Natural Earth source files.
  When given, `edh.citizen_basemap.build_basemap(source, out)` writes
  `out/basemap/*` (see Basemap).

When optional arguments are omitted, the legacy projection still builds
(existing layers only) so unit tests remain fast. The real local run passes all
three.

### Consumed raw snapshots (pinned)

| Dataset id | Snapshot id | Member consumed |
|---|---|---|
| `eea-air-quality-it-2024-01` | `64715d53d565486f03775e5fb72dccf41419b719203937697f2d91c39f9ff866` | `EEA_E1a_IT_7pollutants_202401.zip` → `E1a/data.parquet` |
| `grins-aqclim-station-registry` | `a501ee2efcea2fc442abcfd90f73732a6d60e55ad3c22da995d46e3fc08cd39d` | `Station_registry_information.CSV` |
| `ispra-mosaico` | `6608932d8d618d880a04084341a4b18d587f34ada465ca496896ce4deca52272` | `MOSAICO_Procedimenti_anno_2024.geojson` |
| `arpa-veneto-pfas-acque-prelevate` | `da580843c6daea1a2344c97e73d58713be585c41b957dd80bc24ab83c8b1dbfa` | `ARPAV_pfas_in_acque_2026_10_31.ods` |
| `arpa-veneto-fiumi-pesticidi` | `37e5362edfc4497bd293628bea07ef45c82b10e69ef42e17f455525ac8d6320e` | `FIUMI_EQ_Pesticidi_2010_2025_OPEN_DATA.csv` |
| `arpa-veneto-laghi-pesticidi` | `d69429491207ad80dbea97a3a54f0fce9343eabc5cff291b0082297599779b08` | `LAGHI_Pesticidi_2010_2025_OPEN_DATA.csv` |
| `arpa-fvg-acque-sotterranee` | `06f7f865fb5e03033858a861149c4e0af93069a2b17c97ffa49fd4263939d1ed` | `ARPAFVG_acque_sotterranee.csv` |
| `arpa-fvg-acque-superficiali-interne` | `8e79f208a42b5f93296ca3d6dceabb6ade72224d1ec1fdcb0e2dad7967a97015` | `ARPAFVG_acque_superficiali_interne.csv` |
| `arpa-lombardia-acque-sotterranee-analitico` | `b0ba1e3917af9d0b15a2693a47963513f47e2a77b621264368c08a4b484dc5bf` | `ARPALombardia_acque_sotterranee_analitico.csv` |
| `arpa-puglia-acque-potabili-2023` | `78fbb801ccab52ea239349f4adddc6a5752ae75074a966828de4d85175b55f96` | `Puglia_acque_potabili_2023.csv` |
| `arpa-fvg-aria-no2` | `e32ddff14af41af1e52650910901aa0333bfd9c45f71cd9a5151877ea6b432c3` | `ARPAFVG_aria_NO2.csv` |
| `arpa-fvg-aria-pm10` | `5efca6cf3e6f43c13085d73ddfed0b55d609480a46902433874402c300034541` | `ARPAFVG_aria_PM10.csv` |
| `efsa-chemical-contaminants-it-2024` | `2e3b63ece452d4592039d1034f4f4ead0a2c92ad8913eb701271e369fa5c7b71` | `OCC_CHEMMON2025_IT_2024.ZIP` → `OCC_CHEMMON2025_IT_2024.CSV` |
| `efsa-pesticides-it` | `10c8192587a868daaf0b03a8283a3ca6cf88fe2c2433e36b5b4dfeeea870244f` | `MOPER_ALL_DATA_SSD2_2024_IT.ZIP` → `MOPER_ALL_DATA_SSD2__2024_IT.CSV` |
| `arpa-puglia-qualita-aria-2023-01` … `-12` | discover single snapshot dir under each dataset | `ARPAPuglia_qualita_aria_2023_<MM>.csv` |

Snapshot verification helper: find `manifest.json` under
`raw/<dataset-id>/<snapshot-id>/`, compare `manifest["sha256"]` with the
`sha256` of the raw file named in `manifest["filename"]`; fail the build on
mismatch. For the 12 Puglia air dataset directories, the single snapshot
directory is selected and verified the same way. Zip members are extracted to
a temporary directory outside the archive/output and never written back.

## Output files (`--output DIR`)

Existing files stay: `meta.json`, `municipalities.geojson`, `stations.geojson`,
`terms.json`, `atlas.json`.

New files (written only when the corresponding optional input is supplied):

| File | Content |
|---|---|
| `aria_eea.geojson` | 632 EEA station points (from GRINS registry coordinates via station-code candidate crosswalk) |
| `aria_eea_<pid>.json` | One file per EEA pollutant: `no2`, `pm10`, `pm25`, `o3`, `so2`, `co`, `c6h6` |
| `aria_fvg.geojson` | FVG air station points (NO₂ and PM10 union, omitting stations with `lon=0/lat=0`) |
| `aria_fvg_no2.json`, `aria_fvg_pm10.json` | FVG raw daily series |
| `aria_puglia.geojson` | Puglia 2023 air stations (74) |
| `aria_puglia_<pid>.json` | One file per Puglia pollutant: `no2`, `pm10`, `pm25`, `o3`, `so2`, `co`, `c6h6`, `ipa`, `h2s`, `blackcarb` |
| `mosaico.geojson`, `mosaico.json` | MOSAICO 2024 procedure points (WGS84) + summary |
| `acqua_veneto_pfas.geojson`, `acqua_veneto_pfas.json` | Veneto PFAS sampling points + raw series |
| `acqua_veneto_fiumi.geojson`, `acqua_veneto_fiumi.json` | Veneto river pesticide stations + raw series |
| `acqua_veneto_laghi.geojson`, `acqua_veneto_laghi.json` | Veneto lake pesticide stations + raw series |
| `acqua_fvg_sotterranee.geojson`, `acqua_fvg_sotterranee.json` | FVG groundwater points + raw series |
| `acqua_fvg_superficiali.geojson`, `acqua_fvg_superficiali.json` | FVG surface-water points + raw series (matrix code per record) |
| `acqua_lombardia.geojson`, `acqua_lombardia.json` | Lombardia 2016 groundwater points + raw series |
| `acqua_puglia_potabile.json` | Puglia 2023 drinking-water non-geographic dashboard aggregates |
| `cibo_efsa_chimici.json` | EFSA 2024 chemical contaminant non-geographic dashboard aggregates |
| `cibo_efsa_pesticidi.json` | EFSA 2024 pesticide non-geographic dashboard aggregates |
| `basemap/terrain.jpg`, `basemap/countries.geojson`, `basemap/italy_regions.geojson`, `basemap/lakes.geojson`, `basemap/rivers.geojson`, `basemap/labels.json`, `basemap/sources.json` | Local Natural Earth basemap |

`citizen_api.py` must add exact static/data routes for every new file (no
directory listing, same `MAX_DATA_BYTES`, content types `.geojson`, `.json`,
`.jpg`).

## Layer ids and meta contract

`meta.json` keeps existing top-level keys (`categories`, `counts`, `layers`,
`limitations`, `missing_requirements`, `publication_state`, `schema_version`,
`sources`, `substances`, `visibility`). Add `basemap` summary when basemap is
built. Categories:

```json
[
 {"id":"suolo","label":"Suolo","default_layer":"suolo-consumo"},
 {"id":"aria","label":"Aria","default_layer":"aria-eea"},
 {"id":"acqua","label":"Acqua","default_layer":"acqua-pfas-veneto"},
 {"id":"cibo","label":"Cibo","default_layer":"cibo-contaminanti-efsa"},
 {"id":"siti","label":"Siti contaminati","default_layer":"siti-mosaico"}
]
```

Layer ids:

- Suolo: `suolo-consumo`, `suolo-rifiuti` (unchanged).
- Aria: `aria-eea` (default), `aria-fvg`, `aria-puglia`, `aria-stazioni`,
  `aria-variabili` (existing GRINS registry/availability).
- Acqua: `acqua-pfas-veneto` (default), `acqua-veneto-fiumi`,
  `acqua-veneto-laghi`, `acqua-fvg-sotterranee`, `acqua-fvg-superficiali`,
  `acqua-lombardia`, `acqua-puglia-potabile`, `acqua-indice` (existing terms).
- Cibo: `cibo-contaminanti-efsa` (default), `cibo-pesticidi-efsa`,
  `cibo-indice` (existing terms).
- Siti: `siti-mosaico`.

Every layer keeps the existing common fields: `id`, `category`, `kind`,
`available`, `label`, `short_label`, `description`, `period`, `period_label`,
`unit`, `source`, `source_short`, `caveat`, `limitations`,
`missing_requirements` (when relevant), `provenance`, `license`. Legend fields:
`classes` (`[{min,max,label,color}]`), `status_legend` (for water/air flag
classes), and `caveat_short` (one short Italian sentence for the legend chip).

New kinds and their extra fields:

### `air_eea_observations` (aria-eea)

```json
{
  "kind": "air_eea_observations",
  "geometry_file": "aria_eea.geojson",
  "default_pollutant": "no2",
  "default_time": "2024-01-15T12:00:00",
  "pollutants": [
    {"id":"no2","code":8,"notation":"NO2","label":"NO₂",
     "name":"Diossido di azoto","unit":"µg/m³","unit_raw":"ug.m-3",
     "file":"aria_eea_no2.json","classes":[...]}
  ],
  "status_legend": [
    {"id":"validity_one","label":"bordo bianco: codice validità fonte 1"},
    {"id":"other_flag","label":"bordo arancione: altro codice validità fonte"},
    {"id":"sentinel","label":"punto grigio: sentinella -9999 (non tracciata)"},
    {"id":"missing","label":"punto piccolo grigio: nessuna riga per l'ora"}
  ],
  "selectors": [
    {"id":"pollutant","type":"select","options":[...],"default":"no2"},
    {"id":"time","type":"hour","default":"2024-01-15T12:00:00"}
  ],
  "quality": {"raw_rows":1352057, "stations_eea":648, "stations_matched":632,
              "stations_unmatched":16, "sentinel_values":87663,
              "negative_non_sentinel":1311, "verification_codes":[1]}
}
```

`aria_eea.geojson` feature properties:
`code` (e.g. `IT0592A`), `source_id` (`STA.IT0592A`), `name` (GRINS AirQualityStation), `station_type`, `station_area`, `region_code`, `province_code`, `municipality`, `crosswalk` (`"station_code_candidate"`), `altitude` (nullable number).

`aria_eea_<pid>.json`:

```json
{
  "pollutant": {"id":"no2","code":8,"notation":"NO2","label":"NO₂","name":"Diossido di azoto","unit":"µg/m³","unit_raw":"ug.m-3","classes":[...]},
  "times": ["2024-01-01T00:00:00", "..."],
  "series": {
    "IT0592A": {"v": [29.69, null, "..."], "f": [1, -9999, "..."],
                 "n_rows": 744, "source_rows": 744, "collision_rows": 0,
                 "sentinel_count": 3, "validity_counts": {"1": 700, "2": 20, "-1": 21}}
  },
  "counts": {"rows": 463728, "stations_in_file": 624, "stations_with_map": 611,
             "sentinel_values": 23935, "negative_values": 55,
             "station_hour_collisions": 0, "collision_rows": 0,
             "collision_conflict_rows": 0,
             "collision_rule": "righe identiche per stessa stazione-ora collassate; righe conflittuali falliscono la build"}
}
```

`v[i]` is the raw numeric `Value` for the selected hour (including negative
non-sentinel values) or `null` when the row is a `-9999` sentinel or absent.
`f[i]` is the raw integer `Validity` code, `-9999` for a sentinel row, or
`null` when no row exists. `Verification` is 1 throughout (recorded in quality).
Never plot `-9999` as a concentration. No aggregation. Classes are visualization
classes from non-sentinel quantiles of that pollutant; they are not thresholds.

Station-hour collision rule: E1a `Samplingpoint` may contain more than one
sampling point/method for the same station code, pollutant and hour (pinned
snapshot: PM10 1,488 identical collisions, PM2.5 744 identical collisions;
0 value/flag conflicts). Rows are ordered by `Start, Samplingpoint, Value,
Validity`; identical duplicate station-hour pairs (including sentinel pair
`(null, -9999)`) are collapsed and counted in `source_rows`, `n_rows`
(distinct populated hour slots), `collision_rows` and
`station_hour_collisions`; `sentinel_count` and `validity_counts` are counted on
retained unique slots. Any conflicting pair raises a build error
(`collision_conflict_rows=0` in the pinned snapshot).

### `air_station_series` (aria-fvg, aria-puglia)

```json
{
  "kind": "air_station_series",
  "geometry_file": "aria_fvg.geojson",
  "default_pollutant": "no2",
  "default_date": "2026-12-20",
  "pollutants": [
    {"id":"no2","label":"NO₂","name":"Diossido di azoto","unit":"µg/m³",
     "file":"aria_fvg_no2.json","classes":[...],"flag_fields":["insufficient","exceed"]}
  ],
  "selectors": [
    {"id":"pollutant","type":"select","default":"no2","options":[...]},
    {"id":"date","type":"date","min":"2005-01-01","max":"2026-12-20","default":"2026-12-20"}
  ],
  "quality": {"raw_rows":311169,"distinct_rows":197711,"duplicate_rows":113458,
              "dedupe_rule":"exact duplicate rows removed for display; raw and distinct counts disclosed"}
}
```

`aria_fvg.geojson` properties: `id` (deterministic station id), `name`
(source `ubicazione`), `network`, `lon`, `lat`, `has_no2` (bool), `has_pm10`
(bool). Row-level coordinate validity: a row is valid when longitude/latitude
are finite numeric values not both 0/0. Invalid-coordinate rows are excluded
from series; a station is omitted only when no row has valid coordinates, and
station coordinates come from the latest valid row. `omitted_no_coords` counts
stations without any valid row; `invalid_coord_rows_dropped`,
`invalid_coord_rows_from_mixed_stations`, `mixed_coord_stations` and
`invalid_coord_rows_omitted_stations` disclose the exclusions.

`aria_fvg_<pid>.json`: `{"pollutant": {...}, "dates": ["YYYY-MM-DD", ...],
"series": {"<station id>": {"e": [[dateIndex, value, insufficientFlag, exceedFlag], ...]}},
"counts": {...}}`. Only distinct exact source rows are stored; missing dates are
simply absent (no interpolation). `insufficientFlag`/`exceedFlag` are booleans
normalized from source `dati_insuff`/`pres_superam` (`True`/`Vero` → true,
`False`/`Falso` → false) and are source flags, not derived assessments.

`aria_puglia.geojson` properties: `id` (`id_station`), `name` (`denominazione`),
`comune`, `provincia`, `lon`, `lat`, `area_type`, `station_type`, `network`.
`aria_puglia_<pid>.json`: `{"pollutant": {"id","label","unit","file","classes"},
"dates":["2023-01-01",...], "series": {"<id_station>": {"e": [[dateIndex, value], ...]}},
"counts": {"raw_rows":258055,"distinct_rows":127020,"duplicate_rows":131035,...}}`.
Exact duplicate rows are disclosed and not counted twice in the display series.
`limite`, `superamenti`, `indice_qualita`, `classe_qualita` are NOT used in the
UI; they remain in the archive only.

### `water_sampling_points` (all six map water layers)

```json
{
  "kind": "water_sampling_points",
  "geometry_file": "acqua_veneto_pfas.geojson",
  "data_file": "acqua_veneto_pfas.json",
  "default_parameter": "somma4",
  "default_year": "2025",
  "selectors": [
    {"id":"parameter","type":"select","options":[{"value":"somma4","label":"Somma di 4 PFAS (ng/L)"}],"default":"somma4"},
    {"id":"year","type":"select","options":["2013","..."],"default":"2026"},
    {"id":"matrix","type":"select","options":[{"value":"SUPERFICIALI","label":"Acque superficiali"}],"default":"SOTTERRANEE"}
  ],
  "status_legend": [
    {"id":"numeric","label":"valore numerico riportato dalla fonte","color":"#..."},
    {"id":"below_loq","label":"sotto limite di quantificazione (< ...), non zero","color":"#..."},
    {"id":"not_determined","label":"non determinato (-)","color":"#..."},
    {"id":"other_text","label":"altro esito testuale della fonte","color":"#..."},
    {"id":"no_sample","label":"nessun campione nell'anno selezionato","color":"#..."}
  ]
}
```

`*_data.json`:

```json
{
  "schema_version": 1,
  "source_id": "arpa-veneto-pfas-acque-prelevate",
  "unit_note": "...",
  "matrices": [{"value":"SUPERFICIALI","label":"Acque superficiali"}],
  "parameters": [
    {"id":"somma4", "label":"Somma di 4 PFAS (PFOA, PFOS, PFNA, PFHxS)",
     "source_label":"Somma di 4 PFAS (PFOA PFOS PFNA PFHxS) (ng/L)",
     "unit":"ng/L", "note":"somma riportata dalla fonte",
     "classes":[{"min":0,"max":1,"label":"...","color":"#..."}],
     "points": {
        "001234": [["2026-03-04", "0.22", "numeric", 0.22, null, "SOTTERRANEE"], ...]
     }}
  ],
  "quality": {"raw_rows":16204, "duplicate_rows":0, "points":1373, "period":"2013-07-02..2026-10-29"}
}
```

Each result entry tuple is `[date_iso, raw_value, status, numeric_value,
limit_value, matrix_code]`:
- `raw_value` exact source string (`"< LOQ"`, `"0.22"`, `"(-)"`, `"<0.01"`, `"ne"`).
- `status` one of `numeric`, `below_loq`, `not_determined`, `other_text`,
  `missing`. `numeric_value` number only for `numeric`; `limit_value` parsed
  numeric threshold for `below_loq` when parseable, otherwise null. Censored
  values are never zero.
- `matrix_code` is the normalized source matrix for layers with a matrix
  selector: PFAS → `SUPERFICIALI` / `SOTTERRANEE` / `SORGENTI O RISORGIVE`;
  FVG surface → `fiumi` / `laghi`; other layers use a single value or `null`.

Frontend behavior for these layers: for the selected parameter/year (and
matrix, when present) pick the latest result per point by date (tie: last in
source order), show `numeric` values on the visualization classes, show
`below_loq` / `not_determined` / `other_text` as distinct categories, and
`no_sample` for points without an entry. No aggregation across records, dates,
matrices or parameters. Detail panel shows the point metadata, the raw history
for the selected parameter (filtered to the selected matrix) and a chart with
numeric values; censored values remain distinct, never plotted as zero.

Geometry files: `{"type":"FeatureCollection","features":[{"type":"Feature",
"id":"<point id>","properties":{"id":"...","name":"...","code":"...",
"comune":"...","provincia":"...","water_body":"...","basin":"..."},
"geometry":{"type":"Point","coordinates":[lon,lat]}}]}` (fields omitted → "" or null).

Layer-specific notes:

- `acqua-pfas-veneto`: 12 curated parameters, every unit `ng/L`; ids and
  exact source columns: `somma4` ← `Somma di 4 PFAS (PFOA PFOS PFNA PFHxS) (ng/L)`,
  `somma30` ← `Somma di 30 PFAS (ng/L)`, `pfoa_linear` ←
  `acido perfluoroottanoico (ng/L) - PFOA isomero lineare`, `pfos_linear` ←
  `acido perfluoroottansolfonico (ng/L) - PFOS isomero lineare`, `pfhxs_linear` ←
  `acido perfluoroesansolfonico (ng/L) - PFHxS isomero lineare`, `pfna_linear` ←
  `acido perfluorononanoico (ng/L) - PFNA Isomero lineare`, `pfba` ←
  `acido perfluorobutanoico (ng/L) - PFBA`, `pfbs` ←
  `acido perfluorobutanosolfonico (ng/L) - PFBS`, `pfhxa` ←
  `acido perfluoroesanoico (ng/L) - PFHxA`, `pfpea` ←
  `acido perfluoropentanoico (ng/L) -  PFPeA`, `genx` ←
  `Acido 2,3,3,3-tetrafluoro-2-(eptafluoropropossi) propanoico (ng/L) - HFPO-DA o GenX`,
  `fts62` ← `6:2-fluorotelomero solfonato (ng/L) - 6:2 FTS`.
  `somma4`/`somma30` are source-reported sums (mark in `note`). Matrices
  `SUPERFICIALI`, `SOTTERRANEE`, `SORGENTI O RISORGIVE`; dates `DD/MM/YYYY`
  parsed to ISO; years 2013–2026; 1373 points; WGS84 already.
- `acqua-veneto-fiumi`: selected substances (from wide columns, unit `µg/l`):
  `Metolachlor`, `Desetilterbutilazina`, `Terbutilazina`, `Bentazone`,
  `Dimetomorf`, `Terbutrina`, `Desetilatrazina`, `Mcpa`, `Metribuzina`, `Diuron`,
  `Atrazina`, `Glifosate`, `Metolachlor ESA`, `Boscalid`. 378 stations (latest
  coordinates per station code, EPSG:3003 → WGS84; note coordinates vary over
  time in source). Dates `DD/MM/YYYY`. `year` 2010–2025. 16,902 populated rows;
  47,151 all-empty rows in file reported in quality (excluded from series).
- `acqua-veneto-laghi`: 13 stations, same coordinate transform, dates
  `DD/MM/YYYY` (`DD/MM/YY` for early years accepted), years 2010–2025; selected
  substances with populated detections (`Desetilterbutilazina`, `Terbutilazina`,
  `Metolachlor`, `Terbutrina`, `Bentazone`, `Desetilatrazina`, `Atrazina`,
  `Mecoprop`, `2,4 - D`, `Pendimetalin`, `Alachlor`, `Glifosato`/`Glifosate`
  exact source header).
- `acqua-fvg-sotterranee`: units per option; options (exact source labels):
  Nitrati `mg/l NO3`, Nitrati `mg/l N`, Arsenico, Piombo, Mercurio totale,
  PFOA/PFOS/PFHxS/PFNA exact labels present, Atrazina, Glifosato, Metolachlor,
  Terbutilazina, Desetilatrazina, Desetilterbutilazina, Bentazone,
  Dimetomorf (somma di isomeri), Metolachlor ESA. Points `codicepunto` (191),
  coordinates latest per point; 2005–2025; no matrix selector (all
  groundwater); raw risultato strings.
- `acqua-fvg-superficiali`: same style; matrices `fiumi` (raw `RW-*`) and
  `laghi` (raw `LW-*`) as selector; 469 points; 2006–2025 (2021 absent from
  source; note it); raw matrices preserved in quality.
- `acqua-lombardia`: year fixed `2016` (no year selector); 10 curated
  parameters (exact source names): Nitrati (mg/l), Arsenico (µg/l), Piombo
  (µg/l), Mercurio (µg/l), Cadmio (µg/l), Nichel (µg/l), Selenio (µg/l),
  Atrazina (µg/L), Atrazina-desetil (µg/L), Atrazina-desisopropil (µg/L).
  Points from `cod_stazione` with geo_x/geo_y (lon/lat); omit stations with no
  coordinates, report count; dates ISO `2016-...`; duplicates 89 raw rows
  disclosed (raw rows 64536); `ne`/`nd`/`nv`/other text → `other_text`.
- `acqua-puglia-potabile`: no geometry file; `non_geo_dashboard` (below).

### `mosaico_points` (siti-mosaico)

```json
{
  "kind": "mosaico_points",
  "geometry_file": "mosaico.geojson",
  "data_file": "mosaico.json",
  "classes": [
    {"value":"Contaminato","label":"Contaminato (classificazione amministrativa della fonte)","color":"#..."},
    {"value":"Potenzialmente contaminato","label":"Potenzialmente contaminato","color":"#..."},
    {"value":"Non contaminato","label":"Non contaminato","color":"#..."},
    {"value":"In attesa di accertamenti analitici","label":"In attesa di accertamenti analitici","color":"#..."},
    {"value":"Non disponibile","label":"Non disponibile","color":"#..."}
  ],
  "selectors": [
    {"id":"status","type":"chips","options":[{"value":"all","label":"Tutti"}, ...],"default":"all"}
  ],
  "quality": {"features":17545,"distinct_national_ids":17514,"duplicate_id_rows":61,
              "conventional_coordinates":1995,"epoch_1970_dates":1422}
}
```

`mosaico.geojson` properties (English keys, source values verbatim):
`objectid` (int), `procedure_id` (Identificativo_Nazionale_del_procedimento),
`procedure_unique_id` (Identificativo_procedimento), `regional_code`,
`region`, `province`, `municipality`, `municipality_code`,
`secondary_municipality_codes` (string joining non-null codes with `,`),
`authority`, `arpae`, `activation_date_raw`, `activation_date` (ISO date or
null), `activation_date_epoch_1970` (bool), `procedure_status`,
`procedure_type`, `contamination_status`, `orphan_site`, `subject_type`,
`role`, `reason`, `sin_code`, `conventional_coordinates` (bool). Geometry is a
Point in WGS84 (transformed from EPSG:32632; keep `source_crs: EPSG:32632` in
`mosaico.json`). 17,545 procedure records — never presented as unique sites or
prevalence.

`mosaico.json`: `{"schema_version":1,"source_crs":"EPSG:32632",
"counts":{"features":17545,"distinct_national_ids":17514,
"by_contamination_status":{...},"by_procedure_status":{...},
"by_region":{...},"conventional_coordinates":1995,
"epoch_1970_dates":1422},"quality":{...}}`.

### `non_geo_dashboard` (acqua-puglia-potabile, cibo-contaminanti-efsa, cibo-pesticidi-efsa)

```json
{
  "kind": "non_geo_dashboard",
  "data_file": "cibo_efsa_chimici.json",
  "dashboard": {
    "select_label": "Scegli il contaminante",
    "parameter_label": "Contaminante",
    "category_label": "Alimento (categoria FoodEx2)",
    "status_label": "Stato del risultato",
    "month_label": "Mese del campionamento",
    "metrics": [
      {"id":"records","label":"Risultati riportati"},
      {"id":"quantified","label":"Risultati quantificati (VAL)"},
      {"id":"below_loq","label":"Sotto il limite di quantificazione (LOQ)"}
    ],
    "notes": ["..."]
  },
  "selectors": [{"id":"parameter","type":"select","options":[...],"default":"..."}]
}
```

Dashboard data JSON:

```json
{
  "schema_version": 1,
  "dataset_id": "...",
  "title": "...",
  "period": "2024",
  "parameter_kind": "contaminant" | "pesticide" | "drinking_water_parameter",
  "unit_note": "...",
  "status_labels": {"VAL":"Valore quantificato (fonte)","LOQ":"Sotto il limite di quantificazione (LOQ, fonte)", "...":"..."},
  "totals": {"records":81576,"parameters_all":297,"food_codes_all":945,
             "status_counts":{...},"monthly":[12 ints],
             "unit_labels":[...]},
  "parameters": [
    {"id":"RF-00000174-CHE","code":"RF-00000174-CHE","label":"Lead (Pb)",
     "label_it":"Piombo (Pb)" (optional UI translation only),
     "source_label":"Lead (Pb)",
     "records":3984,"status_counts":{"VAL":1652,"LOQ":2219,"CCB":...},
     "units":[{"code":"G061A","label":"Milligram/kilogram","count":3954}],
     "monthly":[12 ints],
     "food_categories":[{"code":"A01QV","label":"Bovine fresh meat",
                         "records":..,"status_counts":{...}}],
     "comuni":[...]  // only for Puglia drinking water
    }
  ],
  "quality": {...},
  "mapping": {...}
}
```

- EFSA chemicals: 81,576 records, 297 parameters (top 60 in `parameters`,
  sorted by records desc, tie code asc), 945 food codes (top 12 per parameter),
  12 monthly counts; units from `resUnit` vocab labels; statuses raw `resType`
  (`VAL`,`LOQ`,`CCB`,`LOD`,`BIN`); `resVal` only for VAL, `resLOQ` only for
  LOQ — do NOT plot a continuous concentration scale; counts only.
- EFSA pesticides: 937,309 records, 651 parameters (top 60), 333 food codes
  (top 12 per parameter), `resUnit` always `G061A` (Milligram/kilogram);
  statuses VAL/LOQ only; period 2024 only.
- Food labels come from `vocab["foodex"]["terms"]`; unmapped → raw code as
  label. Parameter labels from `vocab["ssd2"]["param"]`; unmapped → code.
  `label_it` only for a small curated list of common contaminants/foods (UI
  translation of the English vocabulary label, clearly documented as UI text,
  not an approved chemical identity).
- Puglia drinking water 2023: 115,843 records, 205 parameters (all in
  `parameters`), 229 comuni; status_counts keys `numeric`, `below_limit`,
  `qualitative`, `missing`; `outcome_counts` keys `Conforme`, `Non conforme`,
  `missing`; no coordinates; `comuni` top 12 by records with
  `{name, records, outcome_counts, status_counts}`; counts are analysis
  records, not compliance rates. `sources` include only 2023; 2024/2025
  intake-only resources are excluded and noted in limitations.
- `data_file` for non-geo layers is loaded lazily; no map layers are added.
  The map shows only the basemap (all thematic layers hidden).

## Basemap contract (`edh.citizen_basemap`)

`build_basemap(source_dir, output_dir) -> dict` reads from `source_dir`:

- `ne_50m_admin_0_countries.geojson`
- `ne_50m_populated_places.geojson`
- `ne_50m_geography_regions_polys.geojson`
- `ne_10m_admin_1_states_provinces.geojson`
- `ne_10m_lakes.geojson`
- `ne_10m_rivers_lake_centerlines.geojson`
- `terrain.jpg` (prepared from `NE1_50M_SR_W/NE1_50M_SR_W.tif`, bounds
  `[-15, 27, 41, 66]`, **1680×1820, pre-warped to Web Mercator EPSG:3857 over
  those lon/lat bounds**, pale relief; regenerated by
  `scripts/citizen_terrain.py` with Pillow+NumPy) — copied/validated by the
  build; if absent but the TIFF and Pillow are available it may regenerate it.

It writes into `output_dir/basemap/`:

- `terrain.jpg`: the prepared crop of the Natural Earth shaded-relief raster to
  bounds `[-15, 27, 41, 66]` (west, south, east, north), pale/desaturated to sit
  behind the data palette (land around `#eef0e6`, sea around `#d7e7e8`),
  **warped from equirectangular source rows to Web Mercator (EPSG:3857) rows**
  (1680×1820; because MapLibre image sources interpolate linearly in Web
  Mercator), JPEG quality ~82, target < 500 KB. The image source corners in
  `web/citizen/citizen.js` must be top-left, top-right, bottom-right,
  bottom-left: `[[-15,66],[41,66],[41,27],[-15,27]]`.
- `countries.geojson`: 50m countries clipped to bbox `[-16, 26, 42, 67]`,
  simplified with shapely (tolerance ~0.02°, preserve topology), rounded 3
  decimals; properties `name` (`NAME_IT` or `NAME`), `iso` (`ISO_A3`),
  `labelrank` (`LABELRANK`), `label_lon`/`label_lat` (`LABEL_X`,`LABEL_Y`).
- `italy_regions.geojson`: 10m admin1 Italy provinces dissolved by `region`
  (shapely unary_union, simplify ~0.01°), properties `name` (`region`, with
  `Apulia`→`Puglia`, `Sicily`→`Sicilia`), `iso`.
- `lakes.geojson`: 10m lakes whose geometry intersects the bbox, simplified
  ~0.01°, properties `name` (`name_it` or `name`), `scalerank`.
- `rivers.geojson`: 10m rivers intersecting bbox, simplified ~0.01°,
  properties `name`, `scalerank`.
- `labels.json`: array of label objects
  `{"id","type","name","lon","lat","minzoom","maxzoom","rank","size"}`
  (plus optional `source_name` when the display name differs from the Natural
  Earth source name) with types `country`, `region`, `city`, `mountain`,
  `lake`, `river`.
  Sources: countries (`LABEL_X/Y`, `NAME_IT/NAME`, minzoom 3.2–4.5, maxzoom 7),
  Italian regions (representative point of region polygon, minzoom 5.0,
  maxzoom 9.5), populated places in bbox (filter `SCALERANK <= 7` or Italian
  places with `POP_MAX >= 50000`; minzoom by SCALERANK: 0–2→3.4, 3→4.2,
  4→4.9, 5→5.6, 6→6.3, 7+→7.0; maxzoom 12; `size` 1=small,2=medium,3=large;
  Italian display names with a small curated Italian exonym map for major
  non-Italian cities, source spelling preserved in `source_name` when mapped),
  mountains (`geography_regions_polys` `FEATURECLA` Range/mtn/Plateau inside
  bbox, `NAME_IT`/`NAME`, minzoom 4.8–6.0, maxzoom 8.5, size),
  lakes (10m lakes with name in bbox, minzoom 4.8–6.5, maxzoom 10),
  rivers (10m rivers with name in bbox, label at midpoint of longest
  linestring inside bbox, minzoom 5.0/5.8/6.5 by scalerank, maxzoom 11).
- `sources.json`: `{"bounds":[-15,27,41,66], "attribution":"Natural Earth
  (pubblico dominio) — naturalearthdata.com", "sources":[{filename, sha256,
  bytes}], "generated_by":"edh.citizen_basemap"}`.

Deterministic output (sorted keys, stable ordering, no timestamps). Do not
fetch anything at runtime or build time; only read `source_dir`.

## Frontend behaviour requirements (summary)

- MapLibre MapLibre 4.7.1 local vendor, no external glyphs/sprites/tiles.
  Terrain raster as local image source (or raster) over bounds; vector
  countries/regions/lakes/rivers from `/data/basemap/*`; DOM-overlay labels
  from `/data/basemap/labels.json` (no text glyph PBF required). Map maxBounds
  around Europe (`[-16, 26, 42, 67]`), initial view Italy (`[[6.5,35.4],[18.7,47.1]]`).
  Add attribution "Natural Earth (pubblico dominio)" + local data attribution.
- Strict thematic switching: only the active layer's map source/layers are
  visible. Suolo → municipalities fill; aria-eea/fvg/puglia → only that
  station layer; water map layers → only that point layer; mosaico → only
  mosaico points; non-geo/terms/unavailable → all thematic layers hidden
  (basemap only). Clear hover/selection when switching.
- All new GeoJSON/data loaded lazily on first activation; show loading state.
  Cache loaded JSON in memory. Handle missing/failed load gracefully with a
  visible error, never silent empty map.
- Selectors (pollutant/parameter/year/date/time/matrix/status) rendered in
  panel; change updates map + legend + detail + share state; URL hash stores
  layer, category, lat/lng/zoom, and selector values (`param`, `date`, `time`,
  `year`, `matrix`, `status`) plus existing `comune`, `station`, `substance`,
  `terms_q`, `terms_chip`. Shared URL restores layer/selectors/camera.
- Legend: active layer title, source, period, explicit unit, classes/status
  legend, short caveat that opens "Dati e metodo"; never truncate caveats.
- Detail panel: for points show source fields + selected-parameter series and
  SVG line/bar chart with explicit unit, dates and missing/censored markers;
  for EEA show selected hour raw value, validity/verification codes, counts,
  and hourly chart (no aggregation); for MOSAICO show procedure status,
  contamination status, dates, authority, conventional coordinates flag,
  procedure-not-site caveat; for water show raw table and chart; for non-geo
  show dashboard charts in a wide scrollable sheet (desktop) / bottom sheet
  (mobile) with map still visible.
- Discovery chips (compact row under category strip or in panel):
  "Dove vengono rilevati i PFAS?", "Com'è cambiata la qualità dell'aria?",
  "Dove si trovano i siti contaminati?", "Quanto territorio abbiamo
  consumato?", "Cosa sappiamo dell'acqua che beviamo?" (active) and a muted
  "Emissioni industriali — dati non disponibili". Each active chip switches
  category/layer/selectors to the relevant supported view.
- Citizen language: plain Italian primary copy; move "withheld",
  "internal_only", "candidato lessicale", "vintage", "eligible_values",
  "finite_parse_values", "SSD2", "FoodEx2", "EPSG" etc. to progressive
  disclosure ("Dati e metodo" / "Note e limiti"). Keep one short internal-only
  banner ("Dati interni di prova, non pubblicabili").
- Share card: layer label, period, selected parameter/matrix/date/time, value
  summary/caveat, source, copy-link; no external requests; include internal
  banner.
- Mobile: bottom sheet with drag/collapse handle, max-height so map remains
  visible; detail/chart sheet scrolls internally; no horizontal overflow;
  touch targets ≥44px; labels readable; legend collapsible.
- No inline style attributes or inline event handlers in HTML; no eval; all
  assets/data same-origin; CSP-compatible; no external URLs in runtime
  requests (existing optional technical platform link allowed).
- Numeric formatting with Italian locale (`Intl.NumberFormat('it-IT')`) and
  Italian dates/months; preserve raw source strings in detail; units
  superscripted explicitly.

## Terra Italia v3 addendum (2026-12-30)

The v3 milestone keeps every v2 source/value contract above and adds the
following interface, projection and serving additions. Source coordinates are
never altered.

### Projection additions

- `aria_eea.geojson` feature properties add
  `coordinate_uncertainty: "candidate_crosswalk"` alongside
  `crosswalk: "station_code_candidate"`. The 632/648 match and 16 excluded
  counts are unchanged.
- `mosaico.geojson` feature properties add:
  - `municipality_match`: `"inside"` | `"outside"` | `"unknown"` (primary
    `municipality_code` point-in-polygon against ISTAT 2026-01-01 municipality
    geometries; secondary codes not treated as inside);
  - `outside_municipality`: boolean;
  - `coordinate_uncertainty`: `"none"` | `"conventional"` |
    `"outside_municipality"` | `"conventional_outside_municipality"` |
    `"unknown_municipality_geometry"`.
- `mosaico.json` `counts` and `quality` add `municipality_match`
  (`{inside, outside, unknown}`), `outside_municipality`,
  `municipality_geometry_unavailable` and `coordinate_uncertainty` counts. On
  the pinned 2024 snapshot: inside 16,278, outside 1,262, unknown 5 (17,545
  total). These are flags only; coordinates remain verbatim.
- `mosaico_points` layer description/caveat/limitations disclose the 1,262
  outside-municipality records, 5 unknown geometry records and provisional
  position nature.
- MOSAICO categorical class colours are non-semantic (no red/green severity
  implication): Contaminato `#6d4c8f`, Potenzialmente contaminato `#c47f2c`,
  Non contaminato `#3f7f7a`, In attesa di accertamenti analitici `#4f78a8`,
  Non disponibile `#6b7280`. Water status legend `numeric` is blue `#1d5f8a`;
  concentration visualisation classes remain the sequential blue ramp.

### Basemap projection additions (optional PMTiles)

- `edh.citizen_basemap.build_basemap(source_dir, out)` accepts optional
  `italy.pmtiles` (regular file, magic `PMTiles`, size <= 8 GiB) and optional
  sidecar `italy.pmtiles.json` in `source_dir`. It verifies magic/sidecar
  SHA-256 and byte count by streaming (never loads the archive into memory),
  copies bytes atomically to `out/basemap/italy.pmtiles`, and records metadata
  under `sources.json["pmtiles"]`:
  `{filename, bytes, sha256, source, source_url, build_date, bbox, minzoom,
  maxzoom, license, attribution, ...sidecar fields}`. Summary `files` includes
  `italy.pmtiles` and `summary["pmtiles"]` carries the same metadata. When
  absent, the existing seven Natural Earth files/output are unchanged.
- `scripts/citizen_basemap_tiles.py` is an operator-only verification/sidecar/
  extract helper (pinned source URL `https://build.protomaps.com/20261230.pmtiles`,
  bbox `[6.63, 36.62, 18.52, 47.09]`, maxzoom 13, pinned SHA-256
  `462e4446a53532d77d185e18d69255821429067061ff9e04d3aae3a60b0a6865`). It is
  never called by the build or server and never downloads unless its explicit
  `extract --execute` command is invoked by an operator.

### Read-only server additions

- `STATIC_ROUTES` adds exact allowlisted local assets: `/tokens.css`,
  `/responsive.css`, `/content.js`, `/charts.js`, `/cartography.js`,
  `/share-card.js`, `/vendor/pmtiles.js`, `/vendor/pmtiles.LICENSE.txt`;
  existing files/routes stay.
- `/data/basemap/italy.pmtiles` is a dedicated exact route (not in
  `DATA_ROUTES`), served from `basemap/italy.pmtiles` with streaming HTTP
  `Range` support: GET/HEAD, `200`/`206`/`416`, `Accept-Ranges: bytes`,
  `Content-Type: application/vnd.pmtiles`, no `Content-Encoding`,
  `Content-Range`, `Content-Length`, security headers, 8 GiB cap,
  symlink/non-regular rejection, 404 when absent, 405 for other methods.

### Frontend v3 contract

- Files/scripts: `index.html` links `tokens.css`, `citizen.css`,
  `responsive.css`; scripts defer in order `vendor/maplibre-gl.js`,
  `vendor/pmtiles.js`, `content.js`, `charts.js`, `cartography.js`,
  `share-card.js`, `citizen.js`. All assets remain local, same-origin, CSP
  compatible, no inline handlers/styles/eval/innerHTML/external URLs.
- Default homepage layer: `suolo-consumo` (Suolo) after documented evaluation
  in `design-comparison.md`. Default category `suolo`; `aria-eea` is a featured
  discovery view (`no2`, `2024-01-15T12:00:00`). `HOME_LAYER`/`HOME_CATEGORY`
  constants remain easy to change.
- Hash keys: `layer, category, lat, lng, zoom, comune, station, point,
  substance, period, terms_q, terms_chip, param, time, date, year, matrix,
  status, uncertainty, theme, style, discovery`. Selected point (`point`) is
  restored with detail open; camera in hash always wins over auto-fit, and
  selection without a camera centers the selected feature. Share URL is
  canonical `origin + pathname + #hash` (no transient query string).
- Lazy loading: initial load fetches `meta.json` and small basemap metadata/
  labels before map init; `municipalities.geojson`, `stations.geojson`,
  `terms.json`, `atlas.json` and active layer data are cached lazy promises;
  `terms.json`/`stations.geojson`/`atlas.json` are not requested for the
  default choropleth. Secondary failures show a non-blocking error and leave
  the basemap usable.
- Cartography (`cartography.js`): optional PMTiles vector source via vendored
  pmtiles protocol with URL built from `location.origin`; progressive
  earth/landcover/landuse/water/boundaries/roads/buildings layers; theme-aware
  atlas/contrast/light/dark paint; Natural Earth raster+vector fallback;
  attribution switches (`© OpenStreetMap contributors · Protomaps · Etichette
  Natural Earth (pubblico dominio) · Dati locali` when PMTiles active, Natural
  Earth fallback otherwise). DOM labels from `labels.json`; no glyph PBFs.
- Point layers use GeoJSON clustering (`clusterRadius: 40`,
  `clusterMaxZoom: 10`) with transparent hit circles and neutral DOM
  `.cluster-badge` count labels; cluster counts denote grouped stations/records,
  not severity. Local zoom reveals individual points; click queries a ~12 px
  viewport window and shows `.detail-candidate-btn` chooser when multiple
  records match.
- Visual encodings: EEA validity borders (white/orange), candidate crosswalk
  amber ring, MOSAICO conventional amber ring and outside/unknown violet ring,
  water below-quantification amber hollow ring, not-determined/other-text/no-
  sample/missing distinct hollow/gray/violet, categorical admin statuses.
  MOSAICO uncertainty filter buttons (`[data-uncertainty-value]`: all,
  conventional, outside, uncertain) live in the collapsible `Filtri` section,
  persist in hash and update legend counts/filter text.
- Charts (`charts.js`): `TerraCharts.buildLineChartModel/Figure` use actual
  observation timestamps (`t`) for x positions; preserve same-day duplicates and
  missing gaps; model `mode` is `line` only for regular series (>=4 numeric
  points, >=75% intervals within 0.5–1.5x median, max interval <=6x median) and
  gap-broken; otherwise `scatter` (all water histories pass `connect:false`).
  Censored samples have `variant:"censor"` + numeric `censorY` and never
  connect; below-limit values without a numeric limit are not positioned on the
  scale (kept in table/count). `buildChartDataTable` renders all observations
  with raw/status/date/unit; EEA/FVG/Puglia/water details use these APIs.
- Content (`content.js`): plain-Italian `SUBSTANCES`, `getSubstanceInfo`,
  `DISCOVERY` (pfas, pm10, siti, suolo, potabile, eea, emissioni), `LIMITS`,
  `GLOSSARY_INTRO`, `GLOSSARY_SOURCES`; no external URLs in JS; wording and
  citations documented in `docs/citizen/substance-glossary.md`.
- Share (`share-card.js`): canvas 1200×675 card with map snapshot or drawn
  fallback, title, main observation/metric, location, selectors, period,
  source, caveat, uncertainty qualification and internal/local-preview badges;
  preview in `#share-image`, download via `#share-download` (PNG). Copy-link
  note states local-only instance limitation; no localhost URL presented as
  publicly accessible.
- Visual directions/themes: `html[data-style="atlas|contrast"]` and
  `html[data-theme="light|dark"]` in `tokens.css`; `#theme-toggle` persists
  light/dark; `#style-select` in info modal switches direction; hash records
  explicit theme/style. `prefers-reduced-motion` uses jumpTo/no transitions.
- Mobile breakpoint aligns JS/CSS at 768 px; at <=430/390/360 topbar icon
  buttons and category pills are 44px high, legend starts collapsed and uses
  two columns when expanded; discovery selection collapses the legend; detail
  and dashboard are bottom sheets (62dvh/68dvh) leaving the map visible; short
  landscape (<=900×<=520) collapses legend and places context/legend without
  overlap.
- Detail hierarchy: large primary value/status + unit, human-readable Italian
  date/location, plain-language substance explanation and "cosa possiamo/non
  possiamo concludere" from `content.js`, chart + data table, source, visible
  limitations, technical identifiers in `<details>` "Dati tecnici e
  identificativi".
- Verification: tests `tests/test_citizen_charts.py` (15 Node-executed
  behavioral tests) and `tests/test_citizen_frontend.py` (32 checks) complement
  the existing build/environment/basemap/API tests.

## Terra Italia v3.1 frontend refinements (2026-12-30)

No new data files, API routes, datasets, acquisition steps or backend
redesign were introduced in v3.1.

- **Visualization classes.** `suolo-consumo` `LAND_CLASSES` colours were
  adjusted for thematic contrast (`#f7e3b5`, `#f2c97a`, `#eaa94d`, `#dd852d`,
  `#c6611e`, `#9f3f1a`, `#71240f`) with the same numeric intervals and labels;
  displayed legend boundaries may be shortened for readability while the exact
  original boundaries remain in tooltips, method notes and data tables.
  `suolo-consumo.caveat_short` now states the municipal-code match in plain
  Italian without changing its meaning (`abbinamento per codice comunale non
  ancora verificato ai confini ISTAT 2026-01-01`).
- **Client-side visualization modes.** Point layers gain a UI-only
  `thematic` / `coverage` mode. `thematic` (default) shows existing computed
  values/classifications and censoring/uncertainty encodings; numeric layers
  are drawn unclustered and MOSAICO uses client-side `clusterProperties` to
  summarize the documented administrative-status composition of a cluster.
  `coverage` draws neutral count clusters and neutral markers. No new numeric
  field, aggregation, interpolation, score or threshold is produced.
- **Local labels.** PMTiles `places` and named `water` features are read from
  already-served local tiles and rendered as DOM labels with local fonts; no
  glyph files or external requests are added.
- **Food category exploration.** The EFSA dashboards add a client-side view
  built strictly from existing `parameters[].food_categories[]` entries (top
  60 parameters and top-12 foods per parameter as already present in the
  derived JSON). The UI states that the view is non-exhaustive and preserves
  the FoodEx2 MTX 12.0 / SSD2 rights blocker: labels come from the internal
  vocabulary, are not release-matched to 2024 and are internal-only. No new
  food categories, units, concentrations, geography or prevalence/compliance
  claims are introduced.
- **Dedicated statistics view.** Non-geographic dashboards hide the map and
  its controls and open a centered/statistics sheet; this is presentation-only
  and does not alter the contract.
