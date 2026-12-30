# Environmental Data Hub — WS2 independent audit (`ws2/independent-audit`)

> **Experimental, not scientifically validated.** This branch contains
> research-stage audit, atlas and analysis material over frozen snapshots; it
> is not a published data product and makes no validated scientific,
> regulatory or health claims. Code is open source under the repository's
> existing licence; every dataset remains subject to its own licence and
> attribution.

## Branch context: independent audit and environmental data atlas

`ws2/independent-audit` preserves the Phase 1 infrastructure and adds the WS2
independent audit and environmental data atlas as frozen-snapshot evidence.
The audit and atlas metadata tables are derived evidence and **are not raw
data**: raw archive snapshots are excluded and not in Git, and must be acquired
or located externally to reproduce the analysis. Read the documented caveats
and unresolved licensing questions before reusing any table or finding.

Start here:

- [Independent audit](reports/independent-audit.md)
- [Environmental data atlas](reports/environmental-data-atlas.md)
- [Dataset intelligence](reports/dataset-intelligence.md)
- [Interoperability analysis](reports/interoperability-analysis.md)
- [Coverage gaps](reports/coverage-gaps.md)
- [WS2 roadmap](reports/ws2-roadmap.md)
- [Expert consultation dossiers](expert-review/consultation-dossiers/README.md)
- [Environmental data model draft](schemas/environmental-data-model-draft.yaml)
- [WS2 analysis scripts](scripts/ws2/)
- [Methodology review queue](decisions/methodology.yaml)

## Phase 1 quickstart

Phase 1 infrastructure discovers, acquires, preserves and profiles
environmental data, initially for Italy. Python, YAML and DuckDB run locally
without a database server or hosted service. The software license applies to
the code; consult each dataset's own license and attribution.

Run from the repository root:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[test]'
edh list
edh export --domain food --format csv
edh verify efsa-pesticides-it
edh download efsa-pesticides-it --dry-run
edh download efsa-pesticides-it
edh profile efsa-pesticides-it
edh download eea-air-quality
edh profile eea-air-quality
edh status
python -m pytest
```

By default the archive is stored in the sibling `environmental-data-storage/`
directory next to the repository. Override it via `EDH_STORAGE` or
`edh --storage <external-path> ...`. Default byte limits are 250 MiB per
transfer, 1 GiB per expanded archive, and 10 GiB of managed storage; set
`--transfer-limit`, `--extraction-limit` or `--storage-limit` before the
subcommand to change them. Dry runs use HTTP HEAD or the EEA export summary
without saving files. `edh resume --all` retries staged transfers; strict range
checks prevent an incomplete export being accepted as a completed snapshot.

Raw bytes and manifests live in `raw/<dataset-id>/<snapshot-id>/`. Profiles and
their companion documents live in `profiles/<dataset-id>/<snapshot-id>/`.
`edh failures`, `edh reviews`, `edh storage`, and `edh coverage` expose
operational state. Status and coverage also save JSON in external `metadata/`.

Acquisition handles public direct HTTP files with verified metadata, bounded
EEA Air Quality API exports, and WFS GeoJSON layers. Profiling covers CSV,
Parquet (including ZIP members), ODS and XLSX spreadsheets, DBF attribute
tables, SHP geometry headers/bounds and GeoJSON, with exact record,
all-null-row, null, distinct, duplicate, geometry, and native-coordinate bounds
counts. CSV columns are read as text by design; legacy non-UTF-8 CSV is decoded
to a temporary UTF-8 copy for profiling while the raw bytes remain unchanged.
Semantic typing and equivalence require evidence. Unsupported archive members
are flagged as such. API-specific pagination, other geospatial formats, and
publication are later work.

## Tests and rebuilding analyses

Run the Phase 1 test suite from the branch root with
`PYTHONPATH=src .venv/bin/python -m pytest` (or activate `.venv` and run
`python -m pytest`). The WS2 audit, atlas and report generators under
[`scripts/ws2/`](scripts/ws2/) are deterministic, read-only analyses over
externally stored raw snapshots; configure the archive location with
`--archive`/`--pin` options (see `reports/environmental-data-atlas.md`). Raw
snapshots and regenerated outputs remain outside Git, and no dataset archive
is bundled in this branch.

## Caveats and unresolved decisions

- Audit metadata tables and atlas summaries are derived evidence, not raw
  source data; displayed findings are not validated scientific conclusions.
- Licences, attribution requirements and caveats differ by source and remain
  unresolved for some datasets; do not redistribute raw snapshots or derived
  tables without checking them.
- **14 methodology questions** remain pending human review in
  `decisions/methodology.yaml` on this branch (the WS3 branches extend the
  queue to 22). Missing, below-quantification and zero remain distinct;
  unknown metadata stays null.
- Excluded from Git: raw data and snapshots, logs, credentials/private
  configuration, temporary files and local virtual environments.

## Main branch

- [Main repository README](https://github.com/theRAGEhero/environmental-data-hub/blob/main/README.md)
- [Reviewer navigation](https://github.com/theRAGEhero/environmental-data-hub/blob/main/docs/REVIEWER_NAVIGATION.md)
