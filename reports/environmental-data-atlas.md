# Environmental Data Atlas — WS2 frozen archive

The atlas covers **49 analytical families, 81 acquired distributions, 83 snapshots and all 127 catalogue leads** as of the [audit baseline](independent-audit.md). It is designed to answer what exists, where and when it applies, what the record represents, and what cannot yet be joined or published. It contains structural metadata, aggregate checks and selected source vocabulary, not a row-level dataset export.

## Read the atlas

| Inventory | Unit of evidence and use |
|---|---|
| [Catalogue](atlas/catalogue.csv), [families](atlas/families.csv) | One row per catalogue ID / family; product class, matrices, assessed grain, publisher, authoritative release and documentation links, limitations and programme/review IDs. The 46 empty acquire slots are discovery leads or documented routes. |
| [Snapshot lock](atlas/snapshot-lock.json), [partitions](atlas/partitions.csv), [worksheets](atlas/worksheets.csv) | Frozen lineage; 177 file/member rows and all XLSX sheets. Distinguishes selected profile from physical worksheet inventory. A DBF and SHP describe the same layer; members can be metadata, covers or overlapping slices, never additive by default. |
| [Geography matrix](atlas/geography.csv), [20-region × domain matrix](atlas/regional-domain-matrix.csv), [observed territorial tokens](atlas/geography-observed.csv) | Catalogue scope alongside WS2 documented footprint; regional matrix counts dedicated local/regional releases (national products excluded). Province/region/country codes counted as they appear, not merged into a common registry. Geometry evidence is in [partitions](atlas/partitions.csv) and [targeted checks](atlas/targeted-checks.json). Place-of-sampling, origin, report country, primary municipality and publisher are not interchangeable. |
| [Declared periods](atlas/temporal-declared.csv), [observed date fields](atlas/temporal-observed.csv) | Extrema, precision, parsedness and flagged years by date field and snapshot. Dates for XLSX/DBF and source assessment periods remain subject to release/worksheet semantics; named columns are not proof of contiguous coverage. UTC not inferred for date-only values. |
| [Column profile](atlas/column-profile.csv), [field roles](atlas/field-inventory.csv), [candidate keys](atlas/candidate-keys.csv) | Member-level types/null/distinct counts and regime candidates; field-name matches are structural hints. Single-column and composite uniqueness are partition-specific, do not establish persistent entity identifiers. |
| [Entity inventory](atlas/entities.csv) | Field-level evidence for territories, monitoring sites, sampling events, water bodies, facilities and procedures. Geometry types and source CRS are in partition evidence; no global identity assigned. |
| [Substances and parameters](atlas/substances.csv), [units](atlas/units.csv), [indicators](atlas/indicators.csv), [other source codes](atlas/source-vocabulary.csv) | Lexical values and header candidates with source and counts where queried, retaining CAS claims, mixtures, isomers, sums and broad parameter names separately. Codes such as `G061A`/`ug.m-3` are exact source tokens. `canonical_id` is intentionally null; header presence isn't proof of a quantified value. Indicators inventory covers source fields (including particulate matter and climate summaries, land-use/waste measures, LIMeco, inspection/assessment fields and worksheet hints) with no assumed equivalence or conversion. |
| [Quality](atlas/partitions.csv), [audit findings](atlas/findings.yaml), [licences](atlas/licences.csv) | Separates integrity check, structural/profile scope, observed data quality, scientific status and publication constraints. CSV text originating with publishers is data; use text-safe import rather than interpreting it as spreadsheet formulas. |
| [Relationships](atlas/relationships.json) | Proposed and tested links, explicit cardinality/denominators, assumptions and unresolved cases. Review before publishing a joined product. |

### Domain and data-class coverage

| Catalogue domain | Acquired distributions | Main evidence available |
|---|---:|---|
| Air | 32 | EEA January/pilot, ARPA daily/measurement extracts, GRINS daily grid and station reference, local sensor/bulletin products. |
| Water | 31 | Regional calibration/monitoring and analytical results, drinking-water records, bathing, LIMeco and WFD assessments, ISS lake campaigns and wastewater register. |
| Food | 8 | EFSA SSD2 Italy: 2024 pesticide distribution and seven chemical occurrence extracts; no population-risk denominator. |
| Cross-domain | 5 | ISTAT/LAU references, two noise distributions and one radon summary. Catalogue tags are navigation metadata, not rigorous matrices. |
| Industrial | 3 | Two waste facility registries and one municipal waste statistics product; no complete facility-level releases/permit chain. National NFR/CRT are tagged as air. |
| Soil | 2 | Land consumption and reported remediation procedures, not a sampling-based national soil chemistry atlas. |

Product classes at the family level: **20 measurement**, **7 derived statistic**, **7 regulatory assessment**, **6 registry**, **4 administrative record**, **2 geographic feature**, **2 inventory estimate**, and **1 mixed derived/modelled** (GRINS, split logically by variable). Environmental noise inspections and FVG daily air statistics are separate from physical raw measurements; MOSAICO and waste plant registers are administrative, while reported WFD/bathing classes are scoped assessments.

### Geographic and temporal interpretation

- National **references** exist for administrative geography, land consumption and municipal waste; national **air products** have a defined station network or a constrained time/pollutant export. National **food** is an Italian authority distribution, not georeferenced municipal exposure. National **emission inventories** have national sector support, not facility points.
- More detailed acquired environmental products cover FVG, Lazio, Lombardia, Puglia, Veneto, selected locations in Toscana and Trentino, and Umbrian/Lazio lake campaigns. Other regions can appear in national footprints or agency reporting without having comparable regional water, soil, noise or monitoring products in this archive.
- Dates appear in different roles: `sampY`, `Start`/`End`, `data_referto`, `Data_di_attivazione`, active dates, triennial status headers and release vintages. A continuous station-day grid is not proof of continuous observed concentrations. March–June Toscana, partial workbook sheet coverage and the 2024/25 bathing Class mismatch are explicit exceptions to convenient labels.
- See [coverage gaps](coverage-gaps.md) for priorities. Unknown/missing means no defensible assertion can be made from this archive; maps must not display unknown territory or time as zero environmental load.

## Reproduce the atlas

From the WS2 root, with Python 3.11+ and adequate external scratch space (on this run, DuckDB used a 1 GB memory cap and 6 GB spill cap per connection):

```sh
python -m venv /tmp/opencode/edh-ws2-venv
. /tmp/opencode/edh-ws2-venv/bin/activate
python -m pip install -e '.[test]' -r scripts/ws2/requirements.txt
archive=/home/aygun/Documents/environmental-data-storage
output=/tmp/opencode/edh-ws2-rebuild
pin=reports/atlas/snapshot-lock.json
python scripts/ws2/atlas.py --archive "$archive" --output "$output" --pin "$pin" --scratch /tmp/opencode
python scripts/ws2/relations.py --archive "$archive" --output "$output" --pin "$pin" --scratch /tmp/opencode
python scripts/ws2/audit_checks.py --archive "$archive" --output "$output/audit-checks.json" --pin "$pin" --scratch /tmp/opencode
# Optional network checks, deliberately point-in-time:
python scripts/ws2/probe_sources.py --output "$output/source-probes.json"
```

Pinned mode rechecks profile and manifest bytes as well as payload hashes and will fail fast on mismatches. WS1 may later regenerate profile sidecars; reproduction of these exact inputs requires their pinned version. Omitting `--pin` intentionally selects a new archive cut and may require adding or revising family descriptions; it's not a substitute for reproducing this audit. `managed_file_bytes_at_run_end` can change with independent WS1 work; probes are never used as inputs to the frozen raw queries. The human-authored decisions, quality findings and documentary assertions are versioned separately.
