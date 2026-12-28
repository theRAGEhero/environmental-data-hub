# Environmental Data Hub

Phase 1 infrastructure for discovering, acquiring, preserving and profiling
environmental data, initially for Italy. Python, YAML and DuckDB run locally
without a database server or hosted service. The software license applies to
the code; consult each dataset's own license and attribution.

## Run from the repository root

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

By default the archive is stored in the repository's sibling
`environmental-data-storage/`. Override it via `EDH_STORAGE` or
`edh --storage /absolute/external/path ...`. Default byte limits are 250 MiB
per transfer, 1 GiB per expanded archive, and 10 GiB of managed storage;
set `--transfer-limit`, `--extraction-limit` or `--storage-limit` before the
subcommand to change them. Dry runs use HTTP HEAD or the EEA export summary
without saving files.
`edh resume --all` retries staged transfers; strict range checks prevent an
incomplete export being accepted as a completed snapshot.

Raw bytes and manifests live in `raw/<dataset-id>/<snapshot-id>/`. Profiles
and their companion documents live in `profiles/<dataset-id>/<snapshot-id>/`.
`edh failures`, `edh reviews`, `edh storage`, and `edh coverage` expose
operational state. Status and coverage also save JSON in external `metadata/`.

Acquisition handles public direct HTTP files with verified metadata, bounded
EEA Air Quality API exports, and WFS GeoJSON layers. Profiling covers CSV,
Parquet (including ZIP members), ODS and XLSX spreadsheets, DBF attribute
tables, SHP geometry headers/bounds and GeoJSON, with exact record,
all-null-row, null, distinct, duplicate, geometry, and native-coordinate
bounds counts. CSV columns are read as text by design;
legacy non-UTF-8 CSV is decoded to a temporary UTF-8 copy for profiling while
the raw bytes remain unchanged. Semantic typing and equivalence require
evidence. Unsupported archive members are flagged as such. API-specific
pagination, other geospatial formats, and publication are later work.

See [the roadmap](ROADMAP.md), [implementation notes](docs/architecture.md),
and [methodology review queue](decisions/methodology.yaml). Systematic source
inventory and regional matrix can be regenerated with
`PYTHONPATH=src .venv/bin/python scripts/source_inventory.py` and
`PYTHONPATH=src .venv/bin/python scripts/regional_matrix.py`; see
`reports/phase1-status.md`, `reports/acquepulite-compatibility.md`,
`reports/source-inventory.md`, `reports/regional-coverage.md` and
`reports/socrata-integrity.md`.

## WS2 analytical review

Start with the [independent audit](reports/independent-audit.md) and
[environmental data atlas](reports/environmental-data-atlas.md) for frozen
snapshot evidence and reproducible read-only analysis. The
[interoperability analysis](reports/interoperability-analysis.md) and
[WS2 roadmap](reports/ws2-roadmap.md) describe the measured joins, proposed
model and remaining human review gates.
