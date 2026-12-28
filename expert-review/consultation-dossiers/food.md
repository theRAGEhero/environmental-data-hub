# Food toxicology and occurrence reporting

## 1. `food-pesticides-qualifiers` — scientific judgement after dictionary check

**Affected:** `efsa-pesticides-it`; use chemical contaminant releases as comparison of schema and censor fields, not as the same sampling population. [2024 Italian result distribution](https://zenodo.org/records/20035740), `MOPER_ALL_DATA_SSD2_2024_IT.ZIP`. This is a result-file question: what does a filled numeric cell mean conditional on `resType`, recovery, quantity/basis and `resLOQ`?

**Evidence:** The [raw query](../../reports/atlas/partitions.csv) found 937,309 result rows: 4,527 `VAL` rows have `resVal`; of 932,782 `LOQ` rows only 3 have `resVal`, but 155,366 have `resValRec`. `resLOQ` is populated throughout, `resLOD` is empty throughout this extract; all use source unit `G061A`. Numeric recovery-related values are not automatically concentrations or deviations from limit. The Italian contaminant 2020 revision has 103 result IDs already present in the original 17,558-row edition.

**Documentation/literature:** [EFSA SSD2](https://doi.org/10.2903/j.efsa.2013.3424), [occurrence reporting guide](https://doi.org/10.2903/sp.efsa.2019.EN-1544), [data standardisation](https://www.efsa.europa.eu/en/data/data-standardisation), [EFSA (2010), Management of left-censored data](https://doi.org/10.2903/j.efsa.2010.1557) and [Helsel (2006)](https://doi.org/10.1016/j.chemosphere.2006.04.051).

**Approaches:** Keep raw `resVal`, `resValRec`, `resType`, `resLOQ`, method and basis, then derive a scoped result state and left-censor interval only where compatible. Alternatives are source-only categories; interval-censored estimates after a suitable sampling/design check; or explicitly scoped sensitivity bounds for aggregate estimates. Neither half-LOQ nor zero is a general default. Transformations must not merge revised records, sum compound groups over constituents or combine distinct FoodEx2 matrices without review. Show qualifier/layer-specific observations and denominator, not a continuous curve through non-detects.

**Ask food toxicology, analytical chemistry and statistics:** Which SSD2 release dictionary and official conditions govern the three numeric `LOQ` records? Which recovery and basis fields, food matrix and analyte/residue definitions are required? Which censoring estimator and sampling denominator are justified per use case, and what sensitivity reporting is required?

## 2. `food-pesticides-coverage` — publisher clarification, then frame judgement

**Affected:** `efsa-pesticides-it` and related review of `efsa-chemical-contaminants-it-*`. The Zenodo landing collection spans 2011–2024; the exact file samples **2024 only**, and `repYear` is empty. The other Italian occurrence releases show `sampY` matching their named 2019–2024 subsets, two with year 2020, but reporting-year availability varies.

**Documentation/literature:** [Italian release and collection](https://zenodo.org/records/20035740); [FoodEx2 and SSD2](https://www.efsa.europa.eu/en/data/data-standardisation); [EFSA left-censored occurrence guidance](https://doi.org/10.2903/j.efsa.2010.1557) for inference conditioned on the sampling population.

**Approaches:** Record collection, observation, submission and publication times separately. Show sampled country, reporting country and origin as distinct, and suppress trends until historical comparable programme/commodity frames are acquired. A release-only timeline is possible immediately; an Italian food-exposure series would need independent sampling-frame and dietary information. Visualization: display 2024 scope and represented populations beside every plot; do not aggregate targeted samples into prevalence.

**Ask publisher/data steward:** Which record versions and participant sets delimit the historical data? Does the 2020 secondary release replace or merely amend specific records? **Ask food toxicology and environmental statistics:** Which sample/event hierarchy and programme design permit year-to-year or commodity comparisons? When should counts be reported by results versus samples?
