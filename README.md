# Environmental Data Hub — WS3 technical platform (`integration/ws2-evidence`)

> **Experimental, not scientifically validated.** This branch is an internal
> read-only technical platform prototype. Its outputs are `internal_only` /
> `withheld`: there is no public deployment and no public data release, and the
> branch is not proposed for merge into `main` in its current state. The code is
> open source under the repository's existing licence; every dataset remains
> subject to its own licence and attribution.

## Branch purpose

`integration/ws2-evidence` integrates the WS2 evidence with the WS3 technical
baseline so that archive coverage, provenance and pending methodology questions
can be inspected locally without turning source records into unsupported
scientific or regulatory claims. It provides read-only local APIs and a set of
internal explorers and review screens:

- **Municipality Explorer** — municipal profiles and source coverage at the
  municipality grain, linked to the underlying provenance and metadata.
- **GRINS Station Explorer** — the GRINS station registry, station metadata and
  availability/registry boundaries.
- **Substance & Parameter Explorer** — source-term and substance/parameter
  index, with explicit CAS/vocabulary boundaries.
- **Methodology Review Interface** — read-only navigation of the methodology
  review queue, prepared examples and open questions for expert consultation.
- **Atlas preview** — the coverage and provenance atlas preview produced from
  pinned WS2 inputs.
- **Platform navigation and read-only APIs** — integrated navigation between
  the explorers, the methodology interface and the atlas preview. The local
  services never modify repositories, sealed bundles or the data archive.

The quantitative comparisons, trends, composite scores and regulatory or
health interpretations that the platform deliberately does not produce remain
out of scope pending human review.

## Start here

- [WS3 technical index](docs/ws3/README.md)
- [Implementation status and handoff](docs/ws3/implementation-status.md)
- [Data architecture and technology decisions](docs/ws3/architecture.md)
- [Products, vertical slices and public interface](docs/ws3/products.md)
- [WS2 integration and P0 corrections](docs/ws3/integration.md)
- [Expert consultation plan](docs/ws3/consultation.md)
- [Acquisition handoff](docs/ws3/acquisition-handoff.md)
- Receipts: [verification](docs/ws3/verification.json),
  [municipality explorer](docs/ws3/municipality-explorer-receipt.json),
  [station explorer](docs/ws3/station-explorer-receipt.json),
  [terms explorer](docs/ws3/terms-explorer-receipt.json),
  [methodology interface and platform](docs/ws3/methodology-platform-receipt.json)
- [Methodology review queue](decisions/methodology.yaml)

## Local tests and startup

Run from the branch root:

```sh
python3 -m venv .venv
python -m pip install -e '.[test,geo]'
PYTHONPATH=src .venv/bin/python -m pytest -q
```

The suite was last verified at **288 passed, 10 skipped** in an environment
without the optional geo libraries; the `geo` extra installs the optional
geospatial dependencies used by the corresponding tests.

Start, inspect and stop the local platform with the portable runner in this
branch:

```sh
.venv/bin/python scripts/run_platform.py start
.venv/bin/python scripts/run_platform.py status
.venv/bin/python scripts/run_platform.py stop
```

The runner serves the runtime copy of `web/` and the read-only APIs on
`127.0.0.1` ports **8865–8868** (municipality, stations, terms and
methodology/platform). The platform hub is
`http://127.0.0.1:8868/platform/index.html` and the atlas preview is
`http://127.0.0.1:8868/atlas/index.html`. Only the runtime copy has its local
port references rewritten; the repository's `web/` defaults are untouched.

The default workspace layout expects the sealed bundles and the external
`ws3-review/` inputs to be present next to the branch checkout. These inputs
are **not in Git** and are not redistributable with this repository. The runner
supports these environment overrides (documented in its module docstring):

- `EDH_WORKSPACE` — workspace root containing `ws3-review/`
- `EDH_PLATFORM_RUNTIME` — external runtime directory for the web copy, PIDs,
  logs and copied atlas preview
- `EDH_ATLAS_PREVIEW_SRC` — source atlas preview JSON
- `EDH_MUNICIPALITY_BUNDLE`, `EDH_STATIONS_BUNDLE`, `EDH_TERMS_BUNDLE` —
  sealed versioned bundle paths
- `EDH_PYTHON` — Python interpreter for the child services (defaults to the
  interpreter running the script, here `.venv/bin/python`)

In a full local workspace, workspace-level wrapper scripts may also be used;
the in-repo runner is the portable entry point.

## Data, licensing and scientific caution

- Displayed values are source-reported records and metadata, not validated
  scientific conclusions. The platform does not aggregate across sources,
  interpolate, create composite pollution scores, or infer health risk,
  exposure or regulatory compliance. Missing, below-quantification and zero
  remain distinct; unknown metadata stays null.
- **22 methodology questions** remain pending human review in
  `decisions/methodology.yaml`. Agents may propose but must not approve
  scientific, identity, equivalence, regulatory or health interpretations.
- Dataset licences, attribution requirements and reuse caveats vary by
  publisher. Consult each dataset's own licence and attribution; the code
  licence does not cover the data.
- The repository includes the existing MIT `LICENSE` for code. Final
  ownership/licensing decisions are pending; see the main branch documentation.
- **Excluded from Git:** raw data and archive snapshots, sealed bundles,
  runtime copies and generated outputs, logs, PID files, screenshots, private
  configuration and credentials, and local virtual environments. Runtime
  directories and workspace inputs stay outside the repository.

## Main branch

- [Main repository README](https://github.com/theRAGEhero/environmental-data-hub/blob/main/README.md)
- [Reviewer navigation](https://github.com/theRAGEhero/environmental-data-hub/blob/main/docs/REVIEWER_NAVIGATION.md)
