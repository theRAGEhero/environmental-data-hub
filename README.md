# Environmental Data Hub — WS3 architecture proposal (`ws3/architecture-plan`)

> **Experimental planning draft — not scientifically validated.** This branch
> is a proposed architecture and implementation plan based on `main`. It
> contains no platform implementation code, no derived data and no public
> deployment or publication; the runnable WS3 prototype is developed and
> reviewed separately. Code is open source under the repository's existing
> licence; every dataset remains subject to its own licence and attribution.

## Branch purpose

`ws3/architecture-plan` defines the proposed WS3 architecture, products,
consultation and evidence plan on top of the Phase 1 baseline:

- Deliver a coverage and provenance atlas first, then municipality and GRINS
  station profiles and source-term discovery.
- Keep the first public release focused on what is in the archive and what each
  source supports. Quantitative comparisons, trends requiring scientific
  interpretation, and regulatory conclusions require separate review; composite
  pollution scores are outside platform scope.
- Record implementation boundaries, expert questions and verification limits so
  that no unverified claim is presented as complete, equivalent or approved.

## Start here

- [WS3 architecture review index](docs/ws3/README.md)
- [Data architecture and technology decisions](docs/ws3/architecture.md)
- [Vertical slices and public interface](docs/ws3/products.md)
- [Expert consultation plan](docs/ws3/consultation.md)
- [Implementation backlog](docs/ws3/backlog.yaml)
- [Independent review of WS1 and WS2](docs/ws3/review.md)
- [Verification receipt](docs/ws3/verification.json)
- [Methodology review queue](decisions/methodology.yaml)

## Phase 1 quickstart

The branch inherits the Phase 1 infrastructure for discovering, acquiring,
preserving and profiling environmental data, initially for Italy. Python, YAML
and DuckDB run locally without a database server or hosted service.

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
Raw bytes and manifests live in `raw/<dataset-id>/<snapshot-id>/`; profiles and
companion documents live in `profiles/<dataset-id>/<snapshot-id>/`; operational
state is exposed by `edh failures`, `edh reviews`, `edh storage` and
`edh coverage`.

## Licence and data note

- The repository's existing MIT `LICENSE` covers the code (final
  ownership/licensing decisions pending); dataset licences, attribution and
  reuse terms must be checked per source.
- No raw data, sealed bundles, credentials, operator logs or temporary files
  are included in Git. Missing metadata stays null; missing,
  below-quantification and zero remain distinct.
- Pending scientific, identity, equivalence, regulatory and health questions
  remain human decisions in `decisions/methodology.yaml`; agents may propose
  but must not approve them.

## Main branch

- [Main repository README](https://github.com/theRAGEhero/environmental-data-hub/blob/main/README.md)
- [Reviewer navigation](https://github.com/theRAGEhero/environmental-data-hub/blob/main/docs/REVIEWER_NAVIGATION.md)
