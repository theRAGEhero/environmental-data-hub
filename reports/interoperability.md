# Preliminary interoperability findings

| Candidate | Evidence and limits |
|---|---|
| SSD2 result and sample identifiers | `resId_A` is unique and complete in the profiled 2024 file. That proves only snapshot-local uniqueness. `sampId_A` is a candidate for sample grouping; check its scope and cardinality against the [SSD2 reporting guidance](https://doi.org/10.2903/sp.efsa.2019.EN-1544). |
| Time | The 2024 file has `sampY = 2024` throughout and an empty `repYear`. Keep sampling year, reporting period and retrieval date separate. |
| Geography | `repCountry` contains the literal `N_A` in all rows. Publisher metadata identifies the submitting authority, but does not disambiguate sample or product origin. Do not join these rows to Italian administrative units on that basis. |
| Qualifiers, limit and unit | The file contains `resType`, `resLOQ`, `resUnit` and `resVal`. Preserve original codes. Map unit codes to QUDT only after checking the authoritative EFSA vocabulary; retain qualifiers independently of the unit mapping. |
| Cross-domain substances | Food `paramCode.base.param` and Waterbase determinand IDs may describe overlapping substances, but can differ in residue definitions or grouping. Investigate authoritative CAS/ChEBI relationships. No crosswalk is established. |
| Water and industrial identifiers | EEA references water quality site and water body identifiers in its [WISE-6 reporting dictionary](https://dd.eionet.europa.eu/datasets/3363). [Industrial reporting](https://www.eea.europa.eu/en/datahub/datahubitem-view/9405f714-8015-4b5b-a63c-280b82861b3d) distinguishes facilities and installations. Verify identity scope before joining any of these to other registers. |
| EEA national air extract | Italy Jan-2024 E1a uses numeric pollutant codes, mixed `ug.m-3`/`mg.m-3` units and negative sentinel values (`-9999`) plus validity codes. Pollutant-code/unit/flag crosswalks are not established; keep raw values and flags separate. |
| Regional water classifications | ARPA Veneto LIMeco indicators, ARPA Lazio provisional 2021–2023 WFD classifications (river, lake, coastal, transitional), ARPA Veneto groundwater classes and ARPA Lombardia historical 2016 analytical measurements use different scopes, periods, matrices and units. Only release-specific analyses are valid until reviewed. |
| Regional water monitoring networks and stations | ARPA Veneto pesticide/PFAS sample and station identifiers, ARPA Lazio water-body codes and ARPA Lombardia point records use different identifier systems and geographic formats (including Gauss-Boaga coordinates, degrees/minutes and comma decimals). No cross-region station or water-body crosswalk is established. |
| Pesticides and PFAS across matrices | EFSA food residues, ARPA Veneto river/lake pesticides and ARPA Veneto PFAS water samples use different substances/groupings, matrices, units and censoring qualifiers (`resVal`, `< LOQ`, `<10`, `(-)`). Do not join by substance name or sum concentrations without reviewed definitions. |
| Air monitoring metadata | ARPA Lazio's 2024 CSV is a 54-station registry, not pollutant measurements; EEA E1a uses its own sampling-point and pollutant codes. Station identity spaces and coverage are not yet linked. |
| Wastewater registers vs monitoring | The ARPA Veneto January 2024 register describes public treatment plants and discharges under CC BY 3.0, not treatment performance. Linking plants to discharge or water-quality observations requires reviewed identifiers and status definitions. |
| AcquePulite findings | AcquePulite's river scoring combines WFD classifications and historical measurements and loses baseline coverage through regional adapter replacement. Its derived scores and screening thresholds are not adopted as evidence in this hub. |

DCAT and PROV-O are candidates for catalogue and provenance export. Evaluate
ISO 19156, SOSA/SSN and SensorThings for observation semantics, INSPIRE for
spatial/reporting identifiers, and GeoJSON/GeoParquet for spatial interchange.
These are candidates for Phase 2 evaluation, not adopted schemas.
