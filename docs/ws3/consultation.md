# Expert consultation and decision gates

The original 14 requests and WS2 dossiers remain pending. The [queue](../../decisions/methodology.yaml) also contains separate WS3 proposals for gaps whose scopes were too broad or absent. Technical corrections and metadata views can proceed after their own approvals, without waiting for unrelated science.

Generate the academic handoff directly from the queue. From the repository
root, write these files to the consolidated workspace, outside Git:

```bash
mkdir -p ../consultation-export
python scripts/export_consultation.py --queue decisions/methodology.yaml --format markdown \
  > ../consultation-export/methodology.md
python scripts/export_consultation.py --queue decisions/methodology.yaml --format json \
  > ../consultation-export/methodology.json
```

The export preserves the queue's original local references and source links.
When sending a dossier outside the workspace, include any supporting local
document that is cleared for sharing. Recorded proposals are not approvals.

## What to send and what to request back

Send one ticket per scoped question, the appropriate WS2 dossier (`expert-review/consultation-dossiers/` at the pinned WS2 commit), release/distribution/member or field locator, minimal safe examples and the blocked UI field. Use publisher clarification first where a version, scope or field code can be documented. Treat inaccessible references as missing evidence and record an alternative source or a reason for deferral. No row-level evidence is sent outside its access policy.

Require a response with authority, exact reference/version and effective scope, named reviewer/role, dated disposition (`approved`, `rejected`, `needs_evidence`), definitions and exclusions, required uncertainty and limits, positive and negative test cases, allowed uses, and any conditions needing another reviewer. Where mathematical/statistical recipes are relevant, require reproducible method and validation examples; source values remain preserved. A publisher explanation does not authorize redistribution; legal/privacy approval does not approve interpretation. Save an immutable decision with supersession and test fixtures referenced by a proposed rule. An agent may draft the rule or tests; a responsible human records the decision. Re-review on source/schema, scope, method or rights change.

## Original queue: make each question answerable

| Existing request / dossier | Ask and evidence needed | Decision or deliverable; blocked use |
|---|---|---|
| `food-pesticides-qualifiers` / Food 1 | EFSA SSD2 data steward and food chemist: in Zenodo 20035740 Italy 2024, how do `VAL` and the three numeric `LOQ` `resVal` records relate to `resValRec`, `resLOQ` and `G061A`? | Exact dictionary and fixtures for three states plus valid denominators or unusable populations. Blocks numeric food summaries/censor handling. |
| `food-pesticides-coverage` / Food 2 | Publisher and sampling statistician: does the 2024 distribution represent a specified programme/commodity frame distinct from the 2011–2024 landing? What do sampling/reporting/origin countries mean, and does the 103-record contaminant file amend the original 2020 file? | Release/edition relation and inclusion criteria for series, with country-field definitions; no multi-year or pooled EFSA catalogue counts presented as prevalence. |
| `air-eea-coverage` / Air 1 | EEA product owner: which E1a summary filters match the actual Roma versus January 2024 selection, and what station/sampling-point active support and export denominator exist? | Release-aligned e-reporting identity/coverage evidence and fixture showing a genuinely missing interval vs an unrequested one; blocks EEA completeness and cross-network station linkage. |
| `air-national-eea-units-and-sentinels` / Air 2 | Atmospheric chemist and EEA steward: for January 2024, which pollutant, aggregation, validity and verification codes permit a value? What are `-9999` and other negatives per unit and statistic? | Versioned Eionet codebook and eligibility vectors, including excluded cases; blocks plotted physical values and statistics requiring those flags. |
| `puglia-air-duplicate-rows` / Air 5 | ARPA Puglia publisher: for the exact 12 monthly 2023 exports, are repeated rows introduced by the API view, revisions or genuine replicates? What are the unit/time statistic and stable observation key? | Producer evidence plus expected key and multiplicity examples; no deduplication weighting or source comparison. |
| `regional-socrata-duplicates-and-long-format` / Air 3 and Water 2 | FVG and Lombardia data owners and analytical chemist: compare duplicated FVG NO₂, Lombardia groundwater and long-format sample/test records to source IDs and export logic; where do replicate/depth/matrix/basis vary? | Per-view record/replicate dictionary, justified aggregation scope and counterexamples; no assumed duplicate deletion or pivot. |
| `lazio-air-network-and-drinking-water-scope` / Air 4 | ARPA Lazio network owner and radiological expert: what is active station support in the 54-site registry? For the exact radiological release, what do inequality, MAR, uncertainty and supply-zone fields mean? | Separate station activity and lab-context documents with approved allowable map precision; blocks network completeness, radiation trend and compliance. |
| `water-regional-classification-comparability` / Water 1 and 4 | Aquatic ecologist/hydrologist: for Lazio 2021–23 and Veneto LIMeco/groundwater, which class labels share scheme, matrix, level and cycle, including `ND` and provisional? For one ISS lake sheet, what are cell time, depth and sample-unit meanings? | Explicit schema/scheme match conditions or decision to keep panels separate; blocks common colour scale, inferred lake/water-body join and classifications derived from unrelated samples. |
| `water-lombardia-qualifiers-units-and-limits` / Water 2 | ARPA Lombardia/chemist: within `ixjj-e763`, what are `segno`, `valore_numerico_normalizzato`, `sqama` and `sqacma`, and where do limits refer to a different analyte fraction/averaging basis? | Versioned source dictionary and fixture for censor vs regulatory limit; blocks conversion and compliance display. |
| `water-pesticides-and-pfas-qualifiers` / Water 3 | ARPAV chemist and statistician: within the Veneto rivers/lakes and PFAS ODS releases, when do `< LOQ`, `<10`, `(-)`, depth and matrix labels apply? How are documented sums/isomers defined? | Column × matrix × period rules and censor/test cases; blocks cross-matrix quantitative analysis, substitutions and sums. |
| `soil-mosaico-status-and-coverage` / Territory 1 | ISPRA procedure owner, soil science and legal: what are the classes, reporting gaps, primary/secondary municipality roles, and meaning of 1970-01-01 activations in the exact WFS layer? | Official release and status/date statement and safe wording; no contamination prevalence or point-risk map. |
| `mosaic-and-piemonte-licence-scope` / Territory 2 | Legal/publishers: does ISPRA's site notice apply to MOSAICO WFS, what applies to Piemonte `MapServer/2`, and what are the ISS embedded notice conditions and Toscana's exact licence version? | Exact distribution rights, exceptions and obligations per action. Blocks reuse badges, preview rows and layer downloads. |
| `wastewater-register-scope-and-licence` / Territory 3 | ARPAV wastewater specialist/legal: in the January 2024 register, what do `SIT_ID`, equivalent inhabitants and discharge status mean, and to which source/legal regime do they apply? | Registry ID/scope, verified CC BY 3.0 attribution and eligibility for source-labelled fields; no inference of service or compliance. |
| `cross-domain-identifiers-and-comparisons` / Territory 4 | Chemist, geoinformatics and epidemiology: which authority versions link analyte/residue definitions or geography, and which matrices, periods and denominators would justify an analysis? | Explicit links with negative examples (different salt, matrix, territory version), uncertainty and exposure-design requirements. No apparent exposure, cause or risk from proximity. |

## WS3 priority consultations

| Queue ID | Scope of decision and test to request | Safe release fallback |
|---|---|---|
| `ws3-municipality-vintage-links` | ISTAT/ISPRA and geoinformatics: confirm the administrative version of each land period and waste row and the admissible 2026 context links; test one unchanged code and one split/merge. | Dated territory registry and separate publisher links; no silent backcast. |
| `ws3-municipal-waste-reporting-scope` | ISPRA reporting steward: define direct, referral and aggregate scope, missing tokens and percentage denominator; test each from 2024 and one code that changed by 2026. | Release metadata; report referral as such if permitted; no municipal aggregate replication. |
| `ws3-grins-variable-support` | GRINS owner and atmospheric statistician: field-by-field units, grid support, observed/processed/imputed provenance, literal non-values and uncertainty for the acquired files; test one raw `NA` and one populated day with absent uncertainty. | Source-labelled registry and technical availability, with no numerical trend. |
| `ws3-grins-station-territory-context` | GRINS/ISTAT custodian and geoinformatics: coordinate/LAU vintage, relocation and permitted spatial context; resolve one disagreeing and one outside case under a defined CRS/precision policy. | Same-release station registry and independently labelled raw place context only. |
| `ws3-toscana-sensor-publication-scope` | Municipal publisher and atmospheric SME: who operates the five resources, what do timestamps/15-minute cadence mean, which periods and variables are valid and what is validated/eligible? | Exact source metadata and unresolved scope; no regulated-series claim. |
| `ws3-puglia-bathing-assessment-period` | Puglia bathing authority: explain `QUALITÀ 2025` versus 2024 slug and identify the area-ID version, season and underlying sampling window. Test unmatched/retired area. | Separate metadata for each distribution, no class geometry overlay. |
| `ws3-public-release-disclosure` | Licensing and privacy stewards: for shortlisted inputs, issue field/action-level decisions, especially exact coordinates, reuse of geometry/derived outputs, vocabulary excerpts and small counts. | Withhold unresolved detail; use cleared metadata where available. |
| `ws3-source-term-identity-evidence` | Registry specialists/chemists: decide whether any exact source claims can map to a named concept in pinned authority versions and under what basis. Test same CAS label used for different fractions/groupings. | Lexical browsing; separate source-specific results. |
