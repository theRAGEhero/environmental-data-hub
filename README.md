# Environmental Data Hub

> **Experimental project — not a scientifically validated environmental assessment
> platform.**
>
> Environmental Data Hub is an ongoing experimental open-source civic-technology
> project. It is **not** a validated scientific, regulatory or health assessment
> system. Do not use the project, its outputs or its citizen prototype for
> regulatory, legal, health, compliance, exposure, risk or causal decisions.
>
> The Terra Italia v2 citizen prototype is `internal_only` with publication
> `withheld`. It is not deployed and no public release is authorised.

## Mission and civic purpose

Environmental Data Hub is a civic-technology initiative to discover, acquire,
preserve, validate and profile official environmental data, initially for
Italy. It favours reproducible local workflows (Python, YAML and DuckDB; no
hosted service or database server required) and keeps raw publisher bytes,
identifiers, units, qualifiers and flags intact. The goal is a transparent,
auditable foundation for public environmental information without turning
source data into unreviewed scientific, regulatory or health claims.

Workflows are deterministic and runnable without AI. Human review is required
for uncertain equivalence, identity, regulatory, health and causal
interpretations; agents may propose but must not approve those decisions.
AcquePulite.it is a separate, read-only upstream reference during Phase 1: no
code or files were copied from it (EUPL-1.2; see
[reports/acquepulite-compatibility.md](reports/acquepulite-compatibility.md)).

## Current development status

The project is one Git repository with five sibling worktrees and branches.
**No branch has been merged into `main`, and no public release or deployment has
been authorised.** The source repository is public at
<https://github.com/theRAGEhero/environmental-data-hub>; raw data, sealed
bundles, generated outputs and private configuration remain external. See
[docs/REPOSITORY_ORGANIZATION.md](docs/REPOSITORY_ORGANIZATION.md).

The latest development branches carry **22 methodology decisions** in
`decisions/methodology.yaml`, all `awaiting_human_review` (the `main` Phase 1
queue carries the earlier 14 requests; the extended branches carry 22). Pending
decisions are not approvals.

| Branch | Local worktree | Scope | Latest verified status |
|---|---|---|---|
| `main` | `Inquinamento/` | Phase 1 backend: acquisition, profiling, catalogue, `edh` CLI, tests and reports | 163 catalogue entries; 117 acquired and profiled datasets; 120 raw snapshots; 14 pending methodology requests; `python -m pytest -q`: **56 passed** (2026-12-31 synthesis sprint; see [reports/sprint-2026-12-31.md](reports/sprint-2026-12-31.md)) |
| `ws2/independent-audit` | `Inquinamento-ws2/` | Independent audit, environmental data atlas outputs, consultation dossiers, draft data-model schema, WS2 scripts and interoperability analysis | Report/data-output branch; no production code change; inherits the 23-passing Phase 1 baseline |
| `ws3/architecture-plan` | `Inquinamento-ws3/` | Proposed data architecture, products, consultation plan, backlog, review documents and extended methodology queue | Documentation branch; no code; extended queue has 22 pending decisions; inherits the 23-passing baseline |
| `integration/ws2-evidence` | `Inquinamento-integration/` | WS3 technical platform: read-only APIs, query/build modules, sealed release bundles, technical explorer UIs, platform docs and tests | Last verified suite: **288 passed, 10 skipped** (optional geospatial libraries absent); local read-only services on `127.0.0.1:8865-8868`; not deployed |
| `citizen/immersive-experience` | `Inquinamento-citizen/` | Terra Italia v2 citizen environmental-discovery prototype: read-only hardened local server, 19 layers, local basemap, citizen docs and tests | Primary suite: **504 passed, 17 skipped**; historical geo-environment run: 520 passed, 1 skipped; `internal_only` / `withheld`; not deployed; no public release authorised |

All five branches were re-verified on 2026-12-30 after this documentation,
script and sanitization update: `main` 23 passed; `ws2/independent-audit` 23
passed; `ws3/architecture-plan` 23 passed; `integration/ws2-evidence` 288
passed, 10 skipped; and `citizen/immersive-experience` 504 passed, 17 skipped
(see [docs/REVIEWER_NAVIGATION.md](docs/REVIEWER_NAVIGATION.md)). Optional
geospatial dependencies account for the skipped tests. The external archive
(`environmental-data-storage/`) and sealed bundles/runtime data (`ws3-review/`)
are not tracked in Git and are required for full data operations and local
service startup.

## Repository and component map

Most Phase 1 files live on `main`; branch-only components are linked to their
branches on GitHub.

| Component | Where | What it provides |
|---|---|---|
| Acquisition infrastructure | `src/edh/acquire.py`, `src/edh/storage.py`, `src/edh/cli.py`, `catalog/`, `scripts/` on `main` | Official-source catalogue, bounded direct/API/WFS acquisition, HEAD and range preflight, checksum and content checks, quarantine, strict range handling, immutable snapshots and manifests, CLI `edh`, source inventory and regional matrix scripts |
| Environmental data processing and profiling | `src/edh/profile.py` on `main` | Full-table statistics for CSV, Parquet (including ZIP members), ODS, XLSX, DBF, SHP geometry and GeoJSON; explicit all-null-row, null, distinct, duplicate, geometry and native-CRS bounds counts; raw bytes remain unchanged |
| Structural and semantic representations | [WS2 draft data model](https://github.com/theRAGEhero/environmental-data-hub/blob/ws2/independent-audit/schemas/environmental-data-model-draft.yaml), [WS2 atlas](https://github.com/theRAGEhero/environmental-data-hub/tree/ws2/independent-audit/reports/atlas), [WS3 architecture](https://github.com/theRAGEhero/environmental-data-hub/blob/ws3/architecture-plan/docs/ws3/architecture.md), platform build/query modules on `integration/ws2-evidence` | Audit metadata tables, families, partitions, worksheets, temporal/geographic observations, relationships; structural representation distinguished from semantic or scientific interpretation |
| Read-only APIs | [src/edh/municipality_api.py](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/src/edh/municipality_api.py), [grins_api.py](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/src/edh/grins_api.py), [terms_api.py](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/src/edh/terms_api.py), [methodology_api.py](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/src/edh/methodology_api.py) | Typed read-only service surfaces over sealed, externally built release bundles; write methods rejected; no live publisher calls or archive access at serving time |
| Technical explorers | [web/municipality](https://github.com/theRAGEhero/environmental-data-hub/tree/integration/ws2-evidence/web/municipality), [web/stations](https://github.com/theRAGEhero/environmental-data-hub/tree/integration/ws2-evidence/web/stations), [web/terms](https://github.com/theRAGEhero/environmental-data-hub/tree/integration/ws2-evidence/web/terms), [web/methodology](https://github.com/theRAGEhero/environmental-data-hub/tree/integration/ws2-evidence/web/methodology), [web/atlas](https://github.com/theRAGEhero/environmental-data-hub/tree/integration/ws2-evidence/web/atlas), [web/platform](https://github.com/theRAGEhero/environmental-data-hub/tree/integration/ws2-evidence/web/platform) | Local, read-only technical interfaces for municipality, station, source-term, methodology, atlas and platform navigation; external sealed bundles required; not publicly deployed |
| Methodology Review Interface | [web/methodology](https://github.com/theRAGEhero/environmental-data-hub/tree/integration/ws2-evidence/web/methodology), [methodology_api.py](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/src/edh/methodology_api.py), [methodology-platform-receipt.json](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/docs/ws3/methodology-platform-receipt.json) | Internal read-only consultation interface exposing the 22 pending requests, evidence examples and limitations without implying approval |
| Terra Italia citizen frontend | [docs/citizen/README.md](https://github.com/theRAGEhero/environmental-data-hub/blob/citizen/immersive-experience/docs/citizen/README.md), [docs/citizen/data-contract.md](https://github.com/theRAGEhero/environmental-data-hub/blob/citizen/immersive-experience/docs/citizen/data-contract.md), [web/citizen](https://github.com/theRAGEhero/environmental-data-hub/tree/citizen/immersive-experience/web/citizen) | Terra Italia v2 citizen discovery prototype: local MapLibre basemap, 19 layers across Suolo, Aria, Acqua, Cibo and Siti contaminati, source-reported values only, progressive methodology notes; `internal_only` / `withheld` |
| Tests | `tests/` on `main`, plus [tests on `integration/ws2-evidence`](https://github.com/theRAGEhero/environmental-data-hub/tree/integration/ws2-evidence/tests), [tests on `citizen/immersive-experience`](https://github.com/theRAGEhero/environmental-data-hub/tree/citizen/immersive-experience/tests) | Automated checks for acquisition, quarantine, logical deduplication, profiling, APIs, deterministic builds, sealed bundles and frontend contracts |
| Data contracts | [docs/citizen/data-contract.md](https://github.com/theRAGEhero/environmental-data-hub/blob/citizen/immersive-experience/docs/citizen/data-contract.md), [docs/ws3/products.md](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/docs/ws3/products.md), [implementation-contract.md](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/docs/ws3/implementation-contract.md) | Frozen input pins, record grains, API envelope, endpoints, screen states and acceptance contracts |
| Architecture documentation | [docs/architecture.md](docs/architecture.md), [WS3 plan README](https://github.com/theRAGEhero/environmental-data-hub/blob/ws3/architecture-plan/docs/ws3/README.md), [WS3 implementation docs](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/docs/ws3/README.md) | Phase 1 implementation notes, proposed platform architecture, technology decisions and release boundaries |
| Methodology decisions and consultation materials | [decisions/methodology.yaml](decisions/methodology.yaml), [WS2 consultation dossiers](https://github.com/theRAGEhero/environmental-data-hub/blob/ws2/independent-audit/expert-review/consultation-dossiers/README.md), [WS3 consultation plan](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/docs/ws3/consultation.md), [citizen methodology evidence](https://github.com/theRAGEhero/environmental-data-hub/blob/citizen/immersive-experience/docs/citizen/methodology-evidence.md) | Open human-review questions, evidence examples, affected datasets, visualisation consequences; no automatic approval |
| Acquisition handoffs | [docs/ws3/acquisition-handoff.md](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/docs/ws3/acquisition-handoff.md) | Operator-controlled specifications for documented leads; no payload acquired by agents and no blocked endpoint retried without new evidence |
| Reports | [reports/phase1-status.md](reports/phase1-status.md), [source inventory](reports/source-inventory.md), [regional coverage](reports/regional-coverage.md), [Socrata integrity](reports/socrata-integrity.md), [AcquePulite compatibility](reports/acquepulite-compatibility.md), [interoperability](reports/interoperability.md), [WS2 audit](https://github.com/theRAGEhero/environmental-data-hub/blob/ws2/independent-audit/reports/environmental-data-atlas.md) | Measured status, source probes, coverage gaps, integrity findings and interoperability analysis |

## Architecture and reproducibility

### Data boundary

The platform is designed around a strict provenance boundary:

```text
raw archive (external, immutable)
  -> structural representation (exact source tables, JSON, geometry; parsing/profiling)
  -> harmonised representation (release-scoped mappings and explicit crosswalks)
  -> interpreted layer (scientific/regulatory/health interpretations, human-reviewed only)
  -> public projection (policy-cleared fields, immutable sealed release)
```

- **Raw** publisher bytes and manifests live in the external archive, not Git.
  Snapshots preserve byte-for-byte content, publisher identifiers, units,
  qualifiers and flags; repeat fetches preserve existing snapshots.
- **Structural** processing counts and profiles without silently rewriting
  source semantics. Missing, below-quantification/censored, sentinel and true
  zero values remain distinct.
- **Harmonised** mappings and crosswalks require evidence and reviewed rules;
  uncertain equivalence, identity, regulatory, health and causal
  interpretations stay pending in
  [decisions/methodology.yaml](decisions/methodology.yaml).
- **Interpreted** outputs require human specialist review. No composite
  pollution scores, thresholds, exposure or risk inference are implemented.
- **Public projection** is gated by policy, rights and sign-off. Every current
  release and the citizen prototype remain withheld; sealed bundles are built
  externally and served read-only.

Builds and checks are deterministic and runnable without AI. The project
preserves provenance and repeated-build identity; the external archive and
sealed bundles are required inputs and are never committed.

### Run Phase 1 locally (`main`)

```sh
cd "<workspace>/Inquinamento"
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
python -m pytest -q
```

By default the archive is stored in the repository's sibling
`environmental-data-storage/`. Override it with `EDH_STORAGE` or
`edh --storage <external-storage-path> ...`. Default byte limits are 250 MiB
per transfer, 1 GiB per expanded archive and 10 GiB of managed storage; set
`--transfer-limit`, `--extraction-limit` or `--storage-limit` before the
subcommand to change them. Dry runs use HTTP HEAD or the EEA export summary
without saving files. `edh resume --all` retries staged transfers; strict range
checks prevent an incomplete export being accepted as a completed snapshot.

Raw bytes and manifests live in `raw/<dataset-id>/<snapshot-id>/`; profiles and
companion documents live in `profiles/<dataset-id>/<snapshot-id>/`.
`edh failures`, `edh reviews`, `edh storage` and `edh coverage` expose
operational state. Status and coverage also save JSON in external `metadata/`.

### Branch-specific local services

Portable local lifecycle entry points are `scripts/run_platform.py` on
`integration/ws2-evidence` and `scripts/run_citizen.py` on
`citizen/immersive-experience`. Optional workspace-level wrappers
`start-platform.sh`, `stop-platform.sh`, `start-citizen.sh` and
`stop-citizen.sh` live outside Git at the workspace root and call those
tracked branch runners with `EDH_WORKSPACE` set to the workspace root.

```sh
# Technical platform: integration/ws2-evidence
cd "<workspace>/Inquinamento-integration"
. .venv/bin/activate
python scripts/run_platform.py start
python scripts/run_platform.py stop

# Terra Italia citizen prototype: citizen/immersive-experience
cd "<workspace>/Inquinamento-citizen"
. .venv/bin/activate
python scripts/run_citizen.py start
python scripts/run_citizen.py stop
```

The platform services are read-only and local on `127.0.0.1:8865-8868`; the
citizen server is read-only and local on `127.0.0.1:8870`. Both require
external sealed bundles and/or archive snapshots and derived data built
outside Git under `<workspace>/ws3-review/`. They are not deployed and must
not be exposed publicly. See the
[platform docs](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/docs/ws3/README.md)
and [citizen docs](https://github.com/theRAGEhero/environmental-data-hub/blob/citizen/immersive-experience/docs/citizen/README.md)
for build inputs, data contracts and acceptance evidence.

## Data provenance, excluded materials and licensing

- **Official sources first.** Catalogue entries cite the exact release and
  distribution, distinguish documented claims from hypotheses, and leave
  unknown metadata null. Raw bytes, publisher identifiers, units, qualifiers and
  flags are preserved.
- **Excluded from Git.** The external raw archive (`environmental-data-storage/`,
  about 1.9 GiB: 166 raw files / about 2.02 GB, 83 snapshots, profiles,
  metadata, logs, quarantine and staging), the review/runtime workspace
  (`ws3-review/`, about 4.2 GiB: sealed bundles, acceptance evidence, platform
  and citizen runtime data about 78 MB / 51 files, Natural Earth basemap source
  rasters/GeoJSON, GRINS/terms raw inputs, screenshots, scratch, logs and PIDs),
  the regenerable `consultation-export/`, per-worktree `.venv` environments and
  symlinks, caches, `.env*` files (except `.env.example`), keys, logs, PIDs,
  `node_modules/`, `dist/` and `build/` are excluded. No raw datasets,
  restricted data, credentials or large binaries are intended for version
  control. The largest reachable tracked blob is a ~2.29 MB WS2 audit metadata
  CSV. Synthetic test-fixture strings are not secrets.
- **Licensing status.** Code is licensed under the existing MIT `LICENSE`
  (Copyright 2026 Environmental Data Hub contributors); `pyproject.toml`
  declares MIT. Data are **not** covered by the code licence: each dataset
  retains its publisher licence and attribution, and raw data are not in Git.
  Bundled third-party assets include MapLibre GL JS (BSD-3-Clause) and Manrope
  and Newsreader fonts (SIL OFL-1.1), with license files on the citizen branch;
  Natural Earth basemap sources are public domain and not tracked; AcquePulite.it
  is an EUPL-1.2 read-only reference with no copied code or verbatim files.
  Python dependencies use permissive licences. Unresolved dataset rights
  include ISPRA MOSAICO layer-specific licence (site notice only), EFSA FoodEx2
  MTX 12.0 vocabulary (no declared licence; internal only), Toscana generic
  `cc-by` version not pinned, ISS additional attribution/notification notice,
  ARPAV wastewater CC BY 3.0, and unacquired ARPA Piemonte layer terms.
  **No data redistribution or public deployment is authorised.** See
  [docs/LICENSING.md](docs/LICENSING.md) for the analysis and recommendation;
  the final licensing decision rests with the owner.

## Scientific validation status and limitations

- This is an **ongoing experimental project**, not a scientifically validated
  environmental assessment platform. It is not suitable for regulatory,
  legal, health, compliance, exposure, risk or causal decisions.
- **22 methodology decisions remain pending** on the latest development
  branches (14 on `main`), all `awaiting_human_review`. Agents may propose but
  must not approve them. No composite scores, thresholds, exposure or risk
  inference are implemented.
- Source caveats are preserved rather than smoothed away: provisional WFD
  classifications, derived GRINS daily statistics rather than raw observations,
  MOSAICO administrative procedure records rather than confirmed contaminated
  sites, exact duplicate rows retained and disclosed, and mixed units/qualifiers
  kept visible. Missing, below-quantification, sentinel and true zero values
  differ and are never silently conflated.
- Coverage is incomplete. Several official endpoints remain blocked or
  unavailable (for example EEA Waterbase/WISE/industrial metadata services),
  national hydrography awaits an accessible official channel, some regional
  water-quality URLs return 404, legacy XLS archives and LUCAS Soil remain
  unacquired, and the ARPA Piemonte licence is unresolved.
- The Terra Italia citizen prototype (19 layers) is `internal_only` /
  `withheld`, local-read-only and not deployed. It displays source-reported
  values and disclosed visualization classes, not regulatory thresholds or
  validated interpretations. No public release is authorised.
- AcquePulite.it is inspected read-only as an EUPL-1.2 upstream reference; no
  code was copied and the hub has no runtime dependency on it.

## Development roadmap and contribution opportunities

The roadmap in [ROADMAP.md](ROADMAP.md) is:

1. **Phase 1:** Seed the catalogue; acquire, preserve, validate and profile
   representative real distributions. Expand connectors and analysis against
   the other pilots, then fill the national and regional coverage gaps.
2. **Phase 2:** Use the evidence and human decisions from Phase 1 to evaluate
   observation, facility, administrative and provenance models.
3. **Later:** Normalisation and registries; spatial storage and distribution;
   AcquePulite.it consumption; environmental portal; wider expansion.

Contribution opportunities include official-source connectors and validators,
profiling and deterministic build checks, automated tests, audit replication
and atlas evidence, data contracts and architecture documentation, accessibility
and local explorer work, and evidence-based proposals for the pending expert
consultations.

Before contributing:

- Prefer official sources; cite the exact release and distribution; distinguish
  documented claims from hypotheses; leave unknown metadata null.
- Preserve raw bytes, publisher identifiers, units, qualifiers and flags. Never
  commit raw or restricted data, sealed bundles, derived data, credentials,
  `.env*` files, keys, operator logs, temporary files or personal data.
- Keep workflows deterministic and runnable without AI; extend catalogue and
  connectors independently; repeated fetches must preserve existing snapshots.
- Run `python -m pytest` and exercise affected CLI commands; record what
  worked, failed or was skipped.
- Route uncertain equivalence, identity, regulatory, health and causal
  interpretations to [decisions/methodology.yaml](decisions/methodology.yaml).
  Agents may propose but must not approve; human review is required.
- Do not merge into `main`, publish, deploy or redistribute data without owner
  authorisation. Follow the public open-source synchronization and pre-push
  audit checklist in
  [docs/REPOSITORY_ORGANIZATION.md](docs/REPOSITORY_ORGANIZATION.md).

## Documentation

Main branch:

- [ROADMAP.md](ROADMAP.md) — phased roadmap.
- [docs/architecture.md](docs/architecture.md) — Phase 1 implementation notes.
- [docs/REVIEWER_NAVIGATION.md](docs/REVIEWER_NAVIGATION.md) — reviewer map,
  verification commands and caveats.
- [docs/REPOSITORY_ORGANIZATION.md](docs/REPOSITORY_ORGANIZATION.md) — local
  worktrees, preservation rules and repository synchronization.
- [docs/LICENSING.md](docs/LICENSING.md) — code licence recommendation,
  third-party assets and unresolved data rights.
- [decisions/methodology.yaml](decisions/methodology.yaml) — pending human
  methodology decisions.
- [reports/phase1-status.md](reports/phase1-status.md) — measured Phase 1
  status, provenance and blockers.
- [reports/sprint-2026-12-31.md](reports/sprint-2026-12-31.md) and
  [reports/sprint-2026-12-31-summary.json](reports/sprint-2026-12-31-summary.json)
  — 2026-12-31 autonomous acquisition sprint results, provenance, readiness
  classification and disclosure audit (internal profiling only; publication
  not cleared).
- [reports/acquepulite-compatibility.md](reports/acquepulite-compatibility.md),
  [reports/source-inventory.md](reports/source-inventory.md),
  [reports/regional-coverage.md](reports/regional-coverage.md),
  [reports/socrata-integrity.md](reports/socrata-integrity.md) and
  [reports/interoperability.md](reports/interoperability.md).
- [LICENSE](LICENSE) — MIT licence for project code.

Branch documentation on GitHub:

- **WS2 independent audit:** [consultation dossiers](https://github.com/theRAGEhero/environmental-data-hub/blob/ws2/independent-audit/expert-review/consultation-dossiers/README.md),
  [environmental data atlas](https://github.com/theRAGEhero/environmental-data-hub/blob/ws2/independent-audit/reports/environmental-data-atlas.md),
  [independent audit](https://github.com/theRAGEhero/environmental-data-hub/blob/ws2/independent-audit/reports/independent-audit.md),
  [atlas outputs](https://github.com/theRAGEhero/environmental-data-hub/tree/ws2/independent-audit/reports/atlas),
  [draft data model](https://github.com/theRAGEhero/environmental-data-hub/blob/ws2/independent-audit/schemas/environmental-data-model-draft.yaml),
  [methodology-as-code architecture](https://github.com/theRAGEhero/environmental-data-hub/blob/ws2/independent-audit/docs/methodology-as-code-architecture.md)
  and [visualisation requirements](https://github.com/theRAGEhero/environmental-data-hub/blob/ws2/independent-audit/docs/visualisation-requirements.md).
- **WS3 architecture plan:** [README](https://github.com/theRAGEhero/environmental-data-hub/blob/ws3/architecture-plan/docs/ws3/README.md),
  [architecture](https://github.com/theRAGEhero/environmental-data-hub/blob/ws3/architecture-plan/docs/ws3/architecture.md),
  [products](https://github.com/theRAGEhero/environmental-data-hub/blob/ws3/architecture-plan/docs/ws3/products.md),
  [consultation](https://github.com/theRAGEhero/environmental-data-hub/blob/ws3/architecture-plan/docs/ws3/consultation.md),
  [backlog](https://github.com/theRAGEhero/environmental-data-hub/blob/ws3/architecture-plan/docs/ws3/backlog.yaml),
  [review](https://github.com/theRAGEhero/environmental-data-hub/blob/ws3/architecture-plan/docs/ws3/review.md).
- **Platform implementation (`integration/ws2-evidence`):** [README](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/docs/ws3/README.md),
  [implementation status and handoff](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/docs/ws3/implementation-status.md),
  [architecture](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/docs/ws3/architecture.md),
  [products](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/docs/ws3/products.md),
  [integration](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/docs/ws3/integration.md),
  [consultation](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/docs/ws3/consultation.md),
  [acquisition handoff](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/docs/ws3/acquisition-handoff.md)
  and [verification receipt](https://github.com/theRAGEhero/environmental-data-hub/blob/integration/ws2-evidence/docs/ws3/verification.json).
- **Terra Italia citizen prototype (`citizen/immersive-experience`):** [README](https://github.com/theRAGEhero/environmental-data-hub/blob/citizen/immersive-experience/docs/citizen/README.md),
  [data contract](https://github.com/theRAGEhero/environmental-data-hub/blob/citizen/immersive-experience/docs/citizen/data-contract.md),
  [implementation matrix](https://github.com/theRAGEhero/environmental-data-hub/blob/citizen/immersive-experience/docs/citizen/implementation-matrix.md),
  [acceptance record](https://github.com/theRAGEhero/environmental-data-hub/blob/citizen/immersive-experience/docs/citizen/acceptance.json),
  [geographic validation](https://github.com/theRAGEhero/environmental-data-hub/blob/citizen/immersive-experience/docs/citizen/geographic-validation.md)
  and [methodology evidence](https://github.com/theRAGEhero/environmental-data-hub/blob/citizen/immersive-experience/docs/citizen/methodology-evidence.md).
- **Repository:** <https://github.com/theRAGEhero/environmental-data-hub>.
