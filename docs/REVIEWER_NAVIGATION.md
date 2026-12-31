# Reviewer navigation

Concise orientation for independent human or AI reviewers of **Environmental
Data Hub** (default branch `main`).

- Repository: <https://github.com/theRAGEhero/environmental-data-hub>
  (public source repository; raw data and runtime artifacts remain external).
- Latest citizen branch: `citizen/immersive-experience` (worktree
  `Inquinamento-citizen/`), CosaCiCirconda.it (cosacicirconda.it) v3.1,
  formerly Cosa ci circonda? / Terra Italia, `internal_only`, publication
  `withheld`, not deployed, domain not live.
- Latest platform branch: `integration/ws2-evidence` (worktree
  `Inquinamento-integration/`), read-only local services on
  `127.0.0.1:8865-8868`, not deployed.
- No branch has been merged into `main`; no public release, publication or
  deployment has been authorised.

> **Read first:** this is an ongoing experimental project, not a
> scientifically validated environmental assessment platform, and not suitable
> for regulatory, legal, health, compliance, exposure, risk or causal
> decisions.

## Branch and worktree index

| Branch | Local worktree | Role | Latest verified checks |
|---|---|---|---|
| `main` | `Inquinamento/` | Phase 1 backend, catalogue, `edh` CLI, profiling, tests and reports | `python -m pytest -q`: **23 passed** (re-verified for this documentation pass); 127 catalogue entries, 81 acquired/profiled datasets, 83 snapshots, 14 pending methodology requests |
| `ws2/independent-audit` | `Inquinamento-ws2/` | Independent audit, atlas outputs, consultation dossiers, draft data model, WS2 scripts and interoperability analysis | Report/data branch; no production code change; inherits 23-passing baseline |
| `ws3/architecture-plan` | `Inquinamento-ws3/` | Architecture plan, products, consultation plan, backlog, review docs and extended methodology queue | Documentation branch; no code; extended queue has 22 pending decisions; inherits 23-passing baseline |
| `integration/ws2-evidence` | `Inquinamento-integration/` | WS3 technical platform implementation: read-only APIs, query/build modules, sealed bundles, technical explorers, receipts and tests | Last verified in workspace: **288 passed, 10 skipped** (optional geo libraries absent) |
| `citizen/immersive-experience` | `Inquinamento-citizen/` | CosaCiCirconda.it (cosacicirconda.it) v3.1 citizen frontend (formerly Cosa ci circonda? / Terra Italia): read-only local server, 19 layers, local basemap, citizen docs and tests | Primary suite: **504 passed, 17 skipped**; historical geo-environment run: **520 passed, 1 skipped** (pre-rebrand baseline; rebrand and visual-identity counts recorded in `docs/citizen/README.md` and `docs/citizen/visual-identity-receipt.json`); `internal_only` / `withheld`; domain not live |

All worktrees share one Git object database. Branch bases: `ws2/independent-audit`
and `ws3/architecture-plan` branch from `main` (`98d84ed`);
`integration/ws2-evidence` descends from `ws3/architecture-plan` (`56cef75`);
`citizen/immersive-experience` descends from `integration/ws2-evidence`
(`1fd1740`). See
[REPOSITORY_ORGANIZATION.md](REPOSITORY_ORGANIZATION.md) for paths, preservation
rules and synchronization instructions.

## Key documents by branch

### `main`

- [README.md](../README.md) — public entry point and quickstart.
- [ROADMAP.md](../ROADMAP.md) — phased roadmap.
- [docs/architecture.md](architecture.md) — Phase 1 implementation notes.
- [docs/LICENSING.md](LICENSING.md) — code licence recommendation, third-party
  assets and unresolved data rights.
- [docs/REPOSITORY_ORGANIZATION.md](REPOSITORY_ORGANIZATION.md) — worktrees,
  remote, preservation and public synchronization policy.
- [decisions/methodology.yaml](../decisions/methodology.yaml) — 14 Phase 1
  methodology requests awaiting human review on `main` (22 on the extended
  branches).
- [reports/phase1-status.md](../reports/phase1-status.md),
  [reports/acquepulite-compatibility.md](../reports/acquepulite-compatibility.md),
  [reports/source-inventory.md](../reports/source-inventory.md),
  [reports/regional-coverage.md](../reports/regional-coverage.md),
  [reports/socrata-integrity.md](../reports/socrata-integrity.md) and
  [reports/interoperability.md](../reports/interoperability.md).

### `ws2/independent-audit`

- [Consultation dossiers](https://github.com/theRAGEhero/environmental-data-hub/blob/ws2/independent-audit/expert-review/consultation-dossiers/README.md)
  ([food](https://github.com/theRAGEhero/environmental-data-hub/blob/ws2/independent-audit/expert-review/consultation-dossiers/food.md),
  [air and radiological](https://github.com/theRAGEhero/environmental-data-hub/blob/ws2/independent-audit/expert-review/consultation-dossiers/air-and-radiological.md),
  [water](https://github.com/theRAGEhero/environmental-data-hub/blob/ws2/independent-audit/expert-review/consultation-dossiers/water.md),
  [territory and industry](https://github.com/theRAGEhero/environmental-data-hub/blob/ws2/independent-audit/expert-review/consultation-dossiers/territory-and-industry.md)).
- [Environmental data atlas](https://github.com/theRAGEhero/environmental-data-hub/blob/ws2/independent-audit/reports/environmental-data-atlas.md),
  [independent audit](https://github.com/theRAGEhero/environmental-data-hub/blob/ws2/independent-audit/reports/independent-audit.md)
  and [atlas outputs](https://github.com/theRAGEhero/environmental-data-hub/tree/ws2/independent-audit/reports/atlas)
  (including `verification.json` and `snapshot-lock.json`).
- [Draft environmental data model](https://github.com/theRAGEhero/environmental-data-hub/blob/ws2/independent-audit/schemas/environmental-data-model-draft.yaml)
  and [interoperability analysis](https://github.com/theRAGEhero/environmental-data-hub/blob/ws2/independent-audit/reports/interoperability-analysis.md).
- [Methodology-as-code architecture](https://github.com/theRAGEhero/environmental-data-hub/blob/ws2/independent-audit/docs/methodology-as-code-architecture.md)
  and [visualisation requirements](https://github.com/theRAGEhero/environmental-data-hub/blob/ws2/independent-audit/docs/visualisation-requirements.md).
- WS2 scripts: `scripts/ws2/` on `ws2/independent-audit`.

### `ws3/architecture-plan`

- [WS3 plan README](https://github.com/theRAGEhero/environmental-data-hub/blob/ws3/architecture-plan/docs/ws3/README.md),
  [architecture](https://github.com/theRAGEhero/environmental-data-hub/blob/ws3/architecture-plan/docs/ws3/architecture.md),
  [products](https://github.com/theRAGEhero/environmental-data-hub/blob/ws3/architecture-plan/docs/ws3/products.md),
  [consultation](https://github.com/theRAGEhero/environmental-data-hub/blob/ws3/architecture-plan/docs/ws3/consultation.md),
  [backlog](https://github.com/theRAGEhero/environmental-data-hub/blob/ws3/architecture-plan/docs/ws3/backlog.yaml),
  [review](https://github.com/theRAGEhero/environmental-data-hub/blob/ws3/architecture-plan/docs/ws3/review.md)
  and [verification receipt](https://github.com/theRAGEhero/environmental-data-hub/blob/ws3/architecture-plan/docs/ws3/verification.json).
- Extended `decisions/methodology.yaml` on this branch adds 8 pending requests
  (22 total).

### `integration/ws2-evidence`

- [Platform README](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/docs/ws3/README.md)
  and [implementation status and handoff](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/docs/ws3/implementation-status.md).
- [Architecture](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/docs/ws3/architecture.md),
  [products](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/docs/ws3/products.md),
  [integration](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/docs/ws3/integration.md),
  [consultation](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/docs/ws3/consultation.md),
  [acquisition handoff](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/docs/ws3/acquisition-handoff.md),
  [verification](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/docs/ws3/verification.json)
  and [internal milestone receipt](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/docs/ws3/internal-milestone-receipt.json).
- Explorer receipts: [municipality](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/docs/ws3/municipality-explorer-receipt.json),
  [stations](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/docs/ws3/station-explorer-receipt.json),
  [terms](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/docs/ws3/terms-explorer-receipt.json)
  and [methodology platform](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/docs/ws3/methodology-platform-receipt.json).
- Code: read-only APIs `src/edh/municipality_api.py`, `grins_api.py`,
  `terms_api.py`, `methodology_api.py`; query/build modules; UIs under
  `web/municipality`, `web/stations`, `web/terms`, `web/methodology`,
  `web/atlas`, `web/platform`; tests under `tests/`.
- Local platform entry point: `scripts/run_platform.py` (portable branch
  script; workspace wrapper `start-platform.sh` / `stop-platform.sh` exists
  outside Git). External sealed bundles are required; no public deployment.

### `citizen/immersive-experience`

- [Citizen README](https://github.com/theRAGEhero/environmental-data-hub/blob/citizen/immersive-experience/docs/citizen/README.md),
  [brand architecture](https://github.com/theRAGEhero/environmental-data-hub/blob/citizen/immersive-experience/docs/citizen/brand.md),
  [data contract](https://github.com/theRAGEhero/environmental-data-hub/blob/citizen/immersive-experience/docs/citizen/data-contract.md),
  [implementation matrix](https://github.com/theRAGEhero/environmental-data-hub/blob/citizen/immersive-experience/docs/citizen/implementation-matrix.md),
  [acceptance record](https://github.com/theRAGEhero/environmental-data-hub/blob/citizen/immersive-experience/docs/citizen/acceptance.json),
  [geographic validation](https://github.com/theRAGEhero/environmental-data-hub/blob/citizen/immersive-experience/docs/citizen/geographic-validation.md)
  and [methodology evidence](https://github.com/theRAGEhero/environmental-data-hub/blob/citizen/immersive-experience/docs/citizen/methodology-evidence.md).
- Code: `src/edh/citizen_*.py`, `web/citizen/`, `scripts/citizen_terrain.py`
  and tests under `tests/`.
- Third-party licence files in the branch:
  [MapLibre GL JS](https://github.com/theRAGEhero/environmental-data-hub/blob/citizen/immersive-experience/web/citizen/vendor/maplibre-gl.LICENSE.txt),
  [Manrope](https://github.com/theRAGEhero/environmental-data-hub/blob/citizen/immersive-experience/web/citizen/fonts/manrope.LICENSE.txt)
  and [Newsreader](https://github.com/theRAGEhero/environmental-data-hub/blob/citizen/immersive-experience/web/citizen/fonts/newsreader.LICENSE.txt).
- Local citizen entry point: `scripts/run_citizen.py` (portable branch script;
  workspace wrapper `start-citizen.sh` / `stop-citizen.sh` exists outside Git).
  Server is read-only on `127.0.0.1:8870`; derived data, basemap source and
  sealed bundles live outside Git under `<workspace>/ws3-review/citizen/`.
  `internal_only` / `withheld`; not deployed; domain not live. Optional future
  public share base URL: `EDH_CITIZEN_PUBLIC_BASE_URL` (unset by default;
  localhost share links preserved).

## Verification commands and observed results

Replace `<workspace>` with the workspace root. Prefer an activated per-worktree
virtual environment, or call `.venv/bin/python` directly.

```sh
# All five branches re-verified 2026-12-30 after the documentation/script/sanitization update.
# main:
cd "<workspace>/Inquinamento"
.venv/bin/python -m pytest -q
# -> 23 passed

# ws2/independent-audit:
PYTHONPATH=/path/to/Inquinamento-ws2/src /path/to/Inquinamento-ws2/.venv/bin/python -m pytest -q
# -> 23 passed

# ws3/architecture-plan (using the main worktree environment):
PYTHONPATH=/path/to/Inquinamento-ws3/src /path/to/Inquinamento/.venv/bin/python -m pytest -q
# -> 23 passed

# integration/ws2-evidence:
cd "<workspace>/Inquinamento-integration"
.venv/bin/python -m pytest -q
# -> 288 passed, 10 skipped (optional geospatial libraries absent)

# citizen/immersive-experience:
cd "<workspace>/Inquinamento-citizen"
.venv/bin/python -m pytest -q
# -> 504 passed, 17 skipped
# Historical full geo-environment run:
PYTHONPATH=src ../Inquinamento-ws2/.venv/bin/python -m pytest -q
# -> 520 passed, 1 skipped
```

- `ws2/independent-audit`: no production code changes; the Phase 1 baseline
  re-ran 23 passed. Audit replay commands and outcomes are recorded in
  `reports/atlas/verification.json` and the WS2 audit report; replay requires
  the external archive.
- `ws3/architecture-plan`: no code; the inherited baseline re-ran 23 passed. The
  [verification receipt](https://github.com/theRAGEhero/environmental-data-hub/blob/ws3/architecture-plan/docs/ws3/verification.json)
  records 23 passed after appending methodology proposals.
- Reusing a shared editable environment across worktrees requires
  `PYTHONPATH=src` (or pytest `-o pythonpath=src`) so tests exercise the current
  worktree.
- Documentation sanity for this pass: `git diff --check` clean; changed main
  docs contain no machine-specific home paths or private-network addresses.
- External archive and sealed bundles are required for replay/build commands and
  are intentionally absent from Git; branch docs give the exact invocation.

## Excluded from Git

- `environmental-data-storage/` (about 1.9 GiB): 166 raw files / about 2.02 GB,
  83 snapshots, profiles, metadata, logs, quarantine and staging. Reasons:
  publisher licensing/attribution, restricted data, size, operator-local
  provenance and immutability.
- `ws3-review/` (about 4.2 GiB): sealed bundles, acceptance evidence, platform
  and citizen runtime data (about 78 MB / 51 files), Natural Earth basemap
  source rasters/GeoJSON, GRINS/terms raw inputs, screenshots, scratch, logs and
  PIDs. Reasons: size, derived/runtime artifacts, third-party source assets and
  operator-local state.
- `consultation-export/`: regenerable generated methodology export.
- Per-worktree `.venv` environments/symlinks, `.pytest_cache`, `__pycache__`,
  `*.egg-info`.
- `.env`, `.env.*` (except `.env.example`), `*.pem`, `*.key`, `*.log`, `*.pid`,
  `node_modules/`, `dist/`, `build/`.
- Citizen derived data, basemap source/terrain, external vocabulary inputs and
  screenshots.
- No raw datasets, restricted data, credentials or large binaries are intended
  to be tracked. The largest reachable tracked blob is a ~2.29 MB WS2 audit
  metadata CSV. Synthetic strings in test fixtures are not secrets.

## Known caveats and review guidance

- **Pending means pending.** All 22 requests in the extended
  `decisions/methodology.yaml` (14 on `main`) are `awaiting_human_review`.
  Agents may propose evidence but must not approve them. Do not read any
  proposal, example, receipt or UI as an approval or validated interpretation.
- **Scientific status.** No scientific validation; no composite scores,
  thresholds, exposure/risk inference or cross-source concentration rankings.
  Missing, below-quantification/censored, sentinel and true zero values stay
  distinct. Source limitations such as provisional WFD classifications, derived
  GRINS daily statistics, MOSAICO administrative procedure records and retained
  duplicates are disclosed, not resolved.
- **Licensing.** Project code is MIT (existing `LICENSE`; do not change without
  owner authorisation). Bundled assets: MapLibre GL JS BSD-3-Clause, Manrope
  and Newsreader fonts SIL OFL-1.1, Natural Earth public domain (source assets
  not tracked), AcquePulite.it EUPL-1.2 read-only reference with no copied code.
  Python dependencies are permissive. Data are separate: each dataset keeps its
  publisher licence/attribution; unresolved rights include ISPRA MOSAICO
  layer-specific terms, EFSA FoodEx2 MTX 12.0 (internal only), Toscana generic
  `cc-by` version, ISS additional notice, ARPAV wastewater CC BY 3.0 and
  unacquired ARPA Piemonte terms. No data redistribution or public deployment
  is authorised. See [LICENSING.md](LICENSING.md); final decisions rest with
  the owner.
- **Operational metadata.** Current trees were sanitized before publication
  (machine-specific home paths replaced; internal endpoint and session
  identifiers redacted; non-secret historical reported-cost summaries retained
  as verification evidence). Earlier commits still contain non-secret
  historical machine-path and operational metadata (local user path strings,
  one internal LAN endpoint reference and OpenCode session/cost metadata); no
  credentials, tokens, restricted datasets or large binaries were found. No Git
  history rewrite was authorised or performed; never rewrite shared history
  without explicit owner authorisation.
- **Coverage gaps.** Several official endpoints remain blocked or unavailable
  (EEA Waterbase/WISE/industrial, national hydrography, broken regional URLs,
  legacy XLS, LUCAS Soil) and optional geo libraries are absent in the base
  environment; see [phase1-status.md](../reports/phase1-status.md) and branch
  docs.
- **Review discipline.** Inspect only the branch/worktree and evidence named in
  an assignment; distinguish confirmed defects from concerns; note untested
  areas and reproducibility limits. Review the public synchronization and
  pre-push audit checklist in
  [REPOSITORY_ORGANIZATION.md](REPOSITORY_ORGANIZATION.md) before any push or
  visibility change.
