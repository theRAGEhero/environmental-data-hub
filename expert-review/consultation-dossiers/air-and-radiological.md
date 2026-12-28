# Air monitoring and radiological reporting

## 1. `air-eea-coverage` — technical/documentary, then network judgement

**Affected/evidence:** `eea-air-quality` Roma NO₂ pilot and `eea-air-quality-it-2024-01`. The pilot returned 13 nonempty Parquet members and 312 rows; summary reported 14 files. The 312 exact keys/value-unit-flag tuples exist in the national extract. There is no filter-aligned full coverage denominator or station/sampling-point inventory in these payloads.

**Documentation/literature:** [EEA download guide](https://eeadmz1-downloads-webapp.azurewebsites.net/content/documentation/How_To_Downloads.pdf), [Commission e-reporting context](https://environment.ec.europa.eu/topics/air/air-quality/data-and-reporting_en), [Fusta Moro, Fassò & Rodeschini (2026)](https://doi.org/10.1038/s41597-026-07712-3) on processing EEA source variability.

**Approach/alternatives:** Preserve request filters, returned file list, observed bounds and reported validation codes; ask EEA for the valid expected sampling-point/aggregation set. Release-specific exploratory counts remain available; validated capture metrics need expected intervals. Visualize requested window and realized points separately; do not turn unfiltered file counts into missing stations. **Ask EEA and atmospheric science/geoinformatics:** What do summary file totals count, and which observation-level or network registry IDs/valid dates define the intended denominator?

## 2. `air-national-eea-units-and-sentinels` — documentary dictionary plus scientific judgement

**Affected/evidence:** National EEA and Roma pilot. In 1,352,057 national rows, there are 88,974 negatives and 87,663 `-9999`; `mg.m-3` (139,344) vs `ug.m-3` (1,212,713); `Validity` shows `-99`, `-1`, `1`, `2`, `3`, while `Verification=1` throughout. Numeric pollutant codes include `1`, `5`, `7`, `8`, `10`, `20`, `6001`.

**Documentation/literature:** [EEA Eionet vocabulary](https://dd.eionet.europa.eu/vocabulary/aq/pollutant/) (service was unavailable in the probe), [EEA guide](https://eeadmz1-downloads-webapp.azurewebsites.net/content/documentation/How_To_Downloads.pdf), [Air Quality Directive 2024/2881](https://eur-lex.europa.eu/eli/dir/2024/2881/oj) and the [GRINS methods](https://arxiv.org/html/2602.10749v1) describing flags and *that product's* processing rules.

**Approach/alternatives:** Implement map by E1a codebook version, pollutant, determination method and averaging interval; retain values/flags and only then model distinct invalid/censored/quantified classes. Alternative internal display: show counts and raw labels only. Do not copy GRINS’s thresholds wholesale or convert all negatives to one quality class. Public display should mark uncertainty and never plot `-9999` as a physical measurement. **Ask atmospheric science, chemistry and statistics:** Which combinations of validity/verification, detection-limit qualifier and value are eligible for specific spatial/trend products? Which conversions are valid with available reference conditions?

## 3. `regional-socrata-duplicates-and-long-format` — publisher evidence and statistical judgement

**Affected/evidence:** FVG NO₂; FVG groundwater, inland water, coastal/transitional water and sediments; Lombardia 2013/2016 groundwater. FVG NO₂ exact excess is 113,458/311,169, multiplicity 45; FVG PM10 has none. Some NO₂ rows dated 2023-09-29 repeat; network field missingness defeats the tested location/network/day key. Lombardia groundwater has 39 and 89 repeats in the two products; FVG water carries separate CAS, parameter, unit, matrix and result codes.

**Documentation/literature:** [FVG NO₂ view](https://www.dati.friuliveneziagiulia.it/d/ke9b-p6z2), [FVG groundwater schema](https://www.dati.friuliveneziagiulia.it/d/wthn-aebz), [Socrata ORDER BY](https://dev.socrata.com/docs/queries/order), [GRINS methods, remarks on duplicated EEA observations](https://arxiv.org/html/2602.10749v1), [Helsel (2006)](https://doi.org/10.1016/j.chemosphere.2006.04.051). Neither paper establishes the cause here.

**Approach/alternatives:** Ask publisher for source row IDs, version and replicate semantics; compare retained full row, distinct-row counts and documented sampling units without changing raw data. Same duplicate CSV row may reflect a genuine replicate, a missing identifier or publication artefact. Long format needs parameter, unit and censor mappings before wide pivot. Visuals show raw vs distinct record counts and exclude unreviewed statistical weighting. **Ask data publisher, atmospheric science, chemistry, statistics and geoinformatics:** What distinguishes replicates from revisions or export repeats? What identifies historical station/point positions? Which QA tests should compare equal-count responses?

## 4. `lazio-air-network-and-drinking-water-scope` — documentary and radiological assessment

**Affected/evidence:** [Lazio air network](https://dati.lazio.it/dataset/rete-di-monitoraggio-della-qualita-dell-aria): 54 site metadata rows; no pollutant values. [Lazio radiological drinking water](https://dati.lazio.it/dataset/radioattivita-acque-potabili): 392 2024 lab observations; e.g., T-ALFA `MAR=<` with reported `0.044 BQ/L`, uncertainty empty, and supply-zone context. Source coordinates are sexagesimal with comma fractions and detailed sampling areas.

**Documentation/literature:** Both CKAN releases above; [WHO Management of radioactivity in drinking-water](https://www.who.int/publications/i/item/9789241513746); [Directive 2013/51/Euratom](https://eur-lex.europa.eu/eli/dir/2013/51/oj). Legal application is jurisdiction/version dependent.

**Approach/alternatives:** Treat stations as registry points with documented activation periods if available. Preserve inequalities, uncertainties, sample duration and reporting units; request agency codes before deriving positivity or comparison. Display station locations and monitoring coverage separately. Radioactivity plots should show qualifiers and uncertainty if authorized, with no safety/compliance judgement. **Ask atmospheric science and geoinformatics:** What active/representative network and spatial accuracy can the station list support? **Ask radiochemistry, epidemiology and law:** What does `MAR` denote here; what programme and analytical limits apply; which supply-zone/address/site detail can safely be displayed?

## 5. `puglia-air-duplicate-rows` — publisher clarification before statistical treatment

**Affected/evidence:** Twelve [Puglia 2023 air resources](https://dati.puglia.it/v2/dataset/dati-qualita-aria-2023); 131,035/258,055 excess parsed rows across months, max multiplicity 11. January station/date/pollutant has 10,788 distinct keys in 21,917 rows. Body is CSV despite `application/json`, without length. This proves neither a duplicate connector download nor a failed monitoring process.

**Documentation/literature:** Publisher 2023 package; [GRINS data methods](https://doi.org/10.1038/s41597-026-07712-3) as a comparison of how duplicate observations and data gaps can be investigated. For Toscana as related provenance evidence, the [May municipal package](https://dati.toscana.it/dataset/df8d334b-1a5d-4daf-b9b9-cb7036087a34) describes an unvalidated municipal sensor series; see the [exact CKAN IDs in the probe log](../../reports/atlas/source-probes.json) before comparing networks.

**Approach/alternatives:** Keep station, source date, pollutant, source values and ordinal; test publisher ID or an archived database/export distinction. Compare raw and distinct profiles or leave both as inspection-only. Do not choose a deduplication rule for trend weighting yet. **Ask publisher/atmospheric science/statistics:** Are rows expected to be unique by station/date/pollutant and what statistic is supplied? Are repeated rows duplicates in the source or introduced by a view/join? Which controlled comparison of archive, source and timestamps could distinguish them?
