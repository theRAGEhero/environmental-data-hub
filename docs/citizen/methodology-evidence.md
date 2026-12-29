# Scientific consultation evidence prepared for Terra Italia v2 (2026-12-29)

`decisions/methodology.yaml` is unchanged (22 pending requests). This note
collects concrete, reproducible evidence for the relevant open questions so
that human reviewers can answer them without re-profiling the archive. None of
this approves an interpretation; the prototype keeps the listed fallbacks.

## `air-national-eea-units-and-sentinels` / `air-eea-coverage`

Snapshot `eea-air-quality-it-2024-01` (`64715d53…`), `E1a/data.parquet`:

- 1,352,057 hourly rows, 744 `Start` hours, 2024-01-01 00:00 to
  2024-02-01 00:00, `AggType=hour`, `Verification=1` throughout.
- `Pollutant` codes present: 1 (154,224 rows), 5 (96,720), 7 (257,640),
  8 (463,728), 10 (139,344), 20 (175,673), 6001 (64,728).
- Official EEA `/Pollutant` endpoint (retrieved 2026-12-29, saved in scratch
  `eea-pollutants.json`) maps: 1=SO2, 5=PM10, 7=O3, 8=NO2, 10=CO, 20=C6H6,
  6001=PM2.5 (URLs `http://dd.eionet.europa.eu/vocabulary/aq/pollutant/<code>`).
- Units: `ug.m-3` for all except Pollutant 10 (CO) `mg.m-3` (139,344 rows).
- `Validity` counts: 1 → 1,191,421; -1 → 85,862; 2 → 39,004; 3 → 33,965;
  -99 → 1,805. Eionet validity/verification vocabulary endpoints returned 503
  on 2026-12-29 (not retried); code meanings remain to be confirmed by the
  EEA data steward.
- Station-hour collisions: 2,232 code-hour collisions in the pinned snapshot
  (PM10 1,488 collisions / 2,976 rows, e.g. IT0461A `gravi` and `BETA`
  sampling points with identical values; PM2.5 744 collisions / 1,488 rows);
  0 value or validity conflicts. `Samplingpoint` includes method/start, so a
  station code can have multiple sampling points. Prototype collapses
  identical station-hour pairs after deterministic ordering
  (`Start, Samplingpoint, Value, Validity`), counts `source_rows`, `n_rows`
  and `collision_rows`, and fails the build on any conflicting pair
  (`collision_conflict_rows=0`). Retained unique station-hours after collapse:
  PM10 92,256 (5,681 sentinels retained vs 5,908 raw sentinel rows); PM2.5
  61,008 (5,459 sentinels retained vs 5,704 raw sentinel rows).
- `Value=-9999` → 87,663 rows (sentinel; never plotted). Other negative values
  (`Value<0` and `Value<>-9999`) → 1,311 rows, by pollutant: SO2 211,
  PM10 397, O3 106, NO2 55, CO 39, C6H6 0, PM2.5 503. No documented treatment
  is asserted; the prototype retains them as raw values and exposes flags.
- Station codes: 648 distinct `ITxxxxA` codes parsed from `Samplingpoint`
  (`IT/SPO.<code>_<pollutant>_<method>_<start>`). 632 match GRINS registry
  codes after removing `STA.` (16 unmatched: IT0775A, IT2300A, IT2302A,
  IT2321A, IT2322A, IT2323A, IT2325A–IT2327A, IT2329A, IT2334A–IT2339A).
  Station metadata acquisition from EEA discomap/SDI was blocked (403/503);
  see acquisition handoff §9.1.
- Question for reviewers: which `Validity` codes permit a raw value to be
  displayed/aggregated; what is the meaning of non-sentinel negative values
  per pollutant/unit; and can the EEA station-code ↔ GRINS registry crosswalk
  be approved or must it wait for EEA station metadata?

## `regional-socrata-duplicates-and-long-format`

- **ARPA FVG NO₂** (`arpa-fvg-aria-no2`): 311,169 raw rows, 197,711 exact
  distinct rows, 113,458 exact duplicate rows; duplicates can have multiplicity
  up to 45 for a station-date (e.g. Fossalon 2023-09-29 value 10 repeated 45
  times). Flags use mixed `True`/`Vero` and `False`/`Falso` strings. 353 rows
  have invalid coordinates (0/0): 325 belong to stations with no valid row
  (Gorizia-via Terza Armata, Zoppola-via L.Vinci — omitted from map/series) and
  28 belong to a mixed station (S.Quirino-via Mulino di sotto — retained using
  its latest valid row). 91 NO₂ stations are retained.
- **ARPA FVG PM10** (`arpa-fvg-aria-pm10`): 197,266 raw = distinct rows;
  335 rows have invalid coordinates (0/0): 290 belong to 3 stations with no
  valid row (Campagna- via dei Venier, Gorizia-via Terza Armata,
  Zoppola-via L.Vinci) and 45 belong to 2 mixed stations (Roveredo in P.-via
  Verdi, S.Quirino-via Mulino di sotto — retained). 101 PM10 stations retained.
- **ARPA FVG groundwater** (`arpa-fvg-acque-sotterranee`): 518,643 raw rows =
  distinct rows; 191 points; 165 points have more than one coordinate pair
  over time; 2 source spellings for the same groundwater matrix; results
  numeric or `<…` only (452,891 censored/text cells).
- **ARPA FVG surface water** (`arpa-fvg-acque-superficiali-interne`):
  959,573 raw = distinct rows; 469 points; 126 points have more than one
  coordinate pair; 4 raw matrix labels (RW/LW with/without spaces); results
  numeric / `<…` / 1 null; 2021 absent.
- **ARPA Lombardia groundwater** (`arpa-lombardia-acque-sotterranee-analitico`):
  64,536 raw rows, 89 exact duplicate rows; 426 station codes, 356 with at
  least one coordinate, 90 with none, 20 with mixed rows; all year 2016
  (77 sample dates). Text results include `ne`, `nd`, `nv`, exponent strings
  and `<…` with `segno='<'`.
- **ARPA Puglia air 2023** (12 monthly snapshots): 258,055 raw rows, 127,020
  exact distinct rows, 131,035 duplicate rows; multiplicities up to 11
  (e.g. Taranto CISI CO 2023-06-15 value 0.5 repeated 11 times). Prototype
  uses exact distinct rows for display and discloses raw/distinct counts.
- Question for reviewers: confirm whether exact duplicate rows are export
  artefacts/retrieval duplicates or genuine records; approve a deterministic
  display rule (prototype: disclose raw+distinct and use exact-distinct rows).

## `water-pesticides-and-pfas-qualifiers`

- **Veneto PFAS ODS** (`arpa-veneto-pfas-acque-prelevate`): 16,204 samples,
  1,373 points, 2013-07-02..2026-10-29, matrices SUPERFICIALI 10,033 /
  SOTTERRANEE 5,831 / SORGENTI O RISORGIVE 340. Qualifier counts in curated
  columns: `(-)` (not determined) and `< LOQ`/`<10`/`<2`/`<5` …; numeric
  detected fractions vary by compound (e.g. Sum of 4 PFAS 11,968 numeric;
  PFOA linear 7,300 numeric / 14,068 populated; PFOS linear 9,277 numeric;
  PFHxS linear 2,827 numeric / 15,671 populated; PFNA linear 410 numeric /
  16,113 populated). Two source-reported sum columns (4 PFAS, 30 PFAS) have
  no documented derivation beyond their header text; kept as source sums.
- **Veneto rivers** (`arpa-veneto-fiumi-pesticidi`): 16,902 populated rows,
  47,151 all-empty rows; 102 substance columns; 998,888 non-empty cells,
  of which 51,414 numeric and 947,474 `<x` censored (dominant `<0.01`
  760,439); 378 stations, 439 station/coordinate combinations; 14 curated
  substances have numeric detections ranging 444–5,198.
- **Veneto lakes** (`arpa-veneto-laghi-pesticidi`): 847 samples, 13 stations,
  143 substance columns, 35,551 non-empty cells (1,001 numeric, 34,550
  censored `<x`).
- Questions for reviewers: confirm `< LOQ`/`<value` censor semantics and
  limits, whether `(-)` means not analysed or not detected, whether source
  rows may be treated as independent sampling events, and whether source sums
  (PFAS) may be displayed as reported sums.

## `water-lombardia-qualifiers-units-and-limits`

- 64,536 rows/2016: `valore_testuale` numeric 21,386; `<` + numeric 41,459
  (segno `<` 41,459); non-numeric text `ne` 1,552, `nd` 107, `nv` 12,
  exponent strings 19. `valore_numerico` populated 64,417 (for `<` rows it
  carries the limit value). Units case variants (`µg/l` 41,867 vs `µg/L`
  6,670; `mg/l` 4,638 vs `mg/L` 961). `limitediattenzione` / `limitedilegge`
  populated 45,265 / 45,265 (19,271 null) and are not interpreted.
- Questions: exact definitions of `segno`, `valore_numerico_normalizzato`,
  `limitediattenzione`/`limitedilegge` basis, `ne`/`nd`/`nv`, and whether
  `µg/l` vs `µg/L` are equivalent source typography. Prototype keeps raw
  strings/units and only classifies numeric vs below-limit vs other text.

## `food-pesticides-qualifiers` / `food-pesticides-coverage`

- **EFSA pesticides** snapshot `10c81925…`: 937,309 rows, all `sampY=2024`
  (`sampM` 1..12), 651 `paramCode.base.param`, 333 FoodEx2 base codes,
  `resUnit` G061A (mg/kg) only, `resType` LOQ 932,782 / VAL 4,527,
  `evalCode` J002A 844,858 / J029A 92,367 / J031A 50 / J003A 34. `resVal`
  populated only for VAL (4,527) with range 0.0023–262.0; `resValRec`
  populated 156,350 rows (not used in UI).
- **EFSA chemical contaminants** snapshot `2e3b63ec…`: 81,576 rows (2024),
  297 `paramCode.base.param`, 945 `anMatCode.base.building` codes,
  `resType`: LOQ 46,147, VAL 34,064, CCB 802, LOD 490, BIN 73; `resVal`
  populated 34,064 for VAL and 53 rows for LOQ; 9 unit codes; `origCountry`
  105 values.
- **Vocabulary labels:** SSD2 catalogue (Zenodo 18429596, CC BY 4.0,
  2026-01-30, PARAM 17.0) maps 297/297 chemical and 651/651 pesticide
  parameters, plus unit/paramtype/reseval/country codes. FoodEx2 MTX 12.0
  (openefsa repo, no licence declared) maps 944/945 chemical food codes and
  333/333 pesticide food codes; `A19EK` unmapped.
- Questions: approve VAL/LOQ/CCB/LOD/BIN display semantics and denominators
  for counts; confirm whether the 2026-01-30 SSD2 catalogue and FoodEx2 MTX
  12.0 are acceptable label references for the 2024 datasets (and resolve
  FoodEx2 rights). Prototype shows counts only, no concentration scale,
  no prevalence/compliance/exposure, no multi-year trend.

## `soil-mosaico-status-and-coverage` / `mosaic-and-piemonte-licence-scope`

- 17,545 point procedure records (17,514 distinct national IDs; 30 duplicate
  groups with 61 rows), 1,995 `Coordinate_convenzionali=SI`, 1,422 activation
  dates equal to `01/01/1970 00:00:00 (UTC)`. Source status counts:
  Non contaminato 10,186; Contaminato 3,905; Potenzialmente contaminato 2,641;
  Non disponibile 671; In attesa di accertamenti analitici 142. Nineteen
  regions; territorial coverage not homogeneous (ISPRA note).
- Licence: ISPRA site-wide legal notice mapped to CC BY 4.0 in the snapshot
  manifest; no layer-specific licence field. Prototype is internal-only and
  withholds public redistribution.
- Questions: confirm status definitions, date/epoch semantics, secondary
  municipality roles, coverage caveat wording, and layer-specific licence
  terms. Prototype shows procedure points with source labels, no prevalence,
  no site/risk claims.

## `ws3-grins-variable-support`

- Unchanged: 2,988,648 station-day rows, 8 AQ mean variables and 9 climate
  covariates; numerical daily series remain withheld. Registry (744 points)
  and availability counts remain available. The EEA station crosswalk uses
  only registry coordinates, not GRINS AQ values.
