# Phase 1 implementation

- `catalog/datasets/`: validated dataset descriptors. `discovered` is a
  research lead, `documented` describes an official route without a verified
  payload, `verified_headers` records a successful HTTP metadata probe, and
  `verified_api` records a successful filtered-export summary, and
  `verified_wfs` records an official WFS layer with a fetched feature response.
  Acquisition and profiling status comes from local artifacts. Optional
  `etag_policy: allow_change` records an explicit decision to tolerate changing
  weak validators on a verified public endpoint while still checking payload
  integrity; the default remains strict. `preflight_mode: range_get` supports
  servers that block HEAD but answer a bounded `Range: bytes=0-0` request;
  `csv_profile` records a documented preamble-skip/delimiter policy for
  profiler-only reading while raw bytes stay unchanged.
- `src/edh/acquire.py`: HEAD preflight, transfer state, strict range handling,
  publisher checksum and content checks, quarantine, and snapshot manifests.
  Bounded API exports preserve request parameters and reject capped responses.
  Snapshot identity uses request, release and logical content. For ZIP archives,
  logical identity hashes member names and uncompressed bytes, ignoring container
  timestamps. For GeoJSON, logical identity canonicalizes the document while
  ignoring the top-level response generation `timeStamp`. A regenerated
  equivalent export is logged and reuses the earliest equivalent snapshot
  instead of creating another raw copy.
- `src/edh/profile.py`: full-table statistics, including an explicit
  `all_null_rows` count for tabular files; bounded ZIP expansion and DuckDB
  spilling use external staging. GeoJSON profiling reports feature counts,
  property nulls/distinct values, geometry types and native CRS bounds without
  reprojecting. ODS and XLSX profiling read the first spreadsheet table/sheet
  and materialize raw cell text as a temporary UTF-8 CSV for the same tabular
  checks; multi-sheet XLSX workbooks select the first non-index data worksheet
  while recording all worksheet names; DBF attribute tables are profiled as
  raw text and SHP geometry headers, record counts, shape types and native
  bounds are profiled with CRS names from `.prj`, while SHX/PRJ/CPG companions
  and TXT/PDF/XML/CSS metadata are recognized as supporting files. CSV with
  documented preamble/delimiter options can be read via a profiler-only CSV
  representation. Legacy non-UTF-8 CSV falls back to a temporary Latin-1
  decoding for profiling only; raw snapshot bytes are unchanged and checked
  before profiling.
- `src/edh/cli.py`: operator entry points, status/coverage and catalogue export.
  No execution step relies on AI.

Pydantic checks the catalogue without imposing a common observation schema.
File locks coordinate transfers and profiling against one external archive.
Parquet adds a faster tabular analysis path; spatial tools and databases
can be selected after working against representative distributions.

The usage limit applies to managed data and working data during acquisition
and profiling; short JSON/YAML reports add small overhead. Automatic retention,
routine remote refreshes, and arbitrary unknown-size transfers are not enabled.
Direct downloads use HEAD metadata, a documented `Range: bytes=0-0` preflight
where HEAD is blocked, or a catalogue-pinned size.

## AcquePulite.it

A read-only clone was inspected at commit
`8295e58b9aee05137cae8c88098d1eacfb4bf348` (EUPL-1.2); no upstream file or code
was modified or copied verbatim. Findings are recorded in
`reports/acquepulite-compatibility.md` and
`catalog/registries/acquepulite-sources.yaml`. The hub has no runtime
dependency on AcquePulite.it.

## Systematic inventories

- `scripts/source_inventory.py`: bounded landing-page probe for every
  catalogue entry; writes `catalog/registries/source-inventory.yaml` and
  `reports/source-inventory.md`.
- `scripts/regional_matrix.py`: bounded regional portal probe plus verified
  acquisitions; writes `catalog/registries/italian-regional-coverage.yaml` and
  `reports/regional-coverage.md`. Portal reachability is not treated as proof
  that a dataset exists or is complete.
- Acquisitions and licences are described in `catalog/datasets/` files
  (`regional.yaml`, `socrata-regional.yaml`, `regional-expansion-2.yaml`,
  `regional-puglia.yaml`, `regional-trentino.yaml`, `national.yaml`,
  `additional-domains.yaml`); additional-domain leads are in
  `catalog/registries/additional-domains.yaml`; human interpretation questions
  are queued in `decisions/methodology.yaml`
  rather than resolved by automation. Each request carries a `category`
  (technical, documentary, semantic, scientific, regulatory or
  specialist-review), relevant academic `disciplines`, affected datasets,
  representative examples, visualisation consequences and questions for future
  expert consultation; it remains non-blocking for acquisition and technical
  development.
