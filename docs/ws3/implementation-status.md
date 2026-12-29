# WS3 implementation status and handoff

The project owner approved `56cef75` as the working technical baseline. Work
is reviewed on `integration/ws2-evidence` in the sibling
`Inquinamento-integration/` worktree. `main`, `ws2/independent-audit` and
`ws3/architecture-plan` remain at their original commits. The integration
branch descends from WS3 and identifies the original WS2 evidence by commit
and content hash. No main merge or production release has been approved.

## First implementation baseline

| Backlog package | Verified increment and what remains |
|---|---|
| `EVIDENCE` | Six atlas inputs match the reviewed WS2 Git blobs and the existing 23-file replay. [Input seal](atlas-inputs.json) and errata are tracked; the original tables, probes and dossiers remain on the WS2 ref. No historical source strings or diagnostics are copied into the integration diff. Reuse approval for distributable evidence remains independent. |
| `ACQUISITION` | `adce575` rejects short complete JSON responses mislabeled as CSV, including through quarantine/promotion, and preserves legitimate CSV served under `application/json`. A pass is not proof of table shape. C1 source-state evidence, validator/resume fixes, budget propagation and broader format validation remain open. |
| `GEOMETRY` | `c33b3b7` corrects late-property null counts and nested GeometryCollection bounds without counting child shapes as features. `dc204bd` preserves per-layer native CRS and bounds in CLI exports; the legacy single-layer field is null when multiple layers are present. `484adc5` detects truncated SHP and mismatched SHX offsets; all four ISTAT layers profiled on an isolated copy. Keep topology, DBF pairing and CRS/axis review open. |
| `SEAL` | `d2a024f` verifies bounded metadata inputs and returns the verified bytes, rejecting missing or mismatched inputs and unsafe file types. Immutable versioned raw/sidecar pinning, deterministic release build recipes and crash-safe promotion remain open. |
| `COMPONENTS` | `fa8767e` independently lists all 2,220 pinned worksheet/table keys across nine snapshots (2,219 XLSX and one ODS). The ARPAV PFAS ODS manifest exposed a 100,660,443-byte XML member; streaming replaced an incompatible in-memory cap. Formula and cache materialization, source layout approval and old profile migration remain open. |
| `ATLAS` | `eabac3b` projects frozen metadata with separate structural, declared, rights and review states. Two read-only offline CLI runs produced byte-identical JSON: 127 catalogue entries, 49 families, 81 acquired entries, 83 snapshots and 2,220 worksheets/tables. All entries were explicitly withheld from publication. Reviewed relationship projections, non-heuristic observed extents and the public policy-backed release remain open. |
| `UI` | `5ed2471` renders a dependency-free Italian-first atlas preview at [`web/atlas/index.html`](../../web/atlas/index.html). Its fixtures are synthetic. The [browser fixture](../../tests/browser/atlas.html) (`041e6f9`) passed in network-isolated Chromium: domain/search filters, discordant periods, withheld links, reset/focus, no results and table overflow at 390 px. Keyboard/screen-reader usability and connection to approved public bundles still need acceptance. |

`POLICY`, `PUBLISH` and `SIGNOFF` gate the public atlas. More extensive
scientific mapping or interpretation is not required for the internal CLI.
`MUNICIPAL`, `STATIONS` and `TERMS` can proceed independently as their
existing [structural dependencies](backlog.yaml) close; the test targets and
snapshot locations are in [the slice specifications](products.md).
All 22 entries in the [methodology queue](../../decisions/methodology.yaml)
remain pending. Scientific interpretations, licensing/privacy approvals and
publication are separate human decisions.

## Internal atlas and P0 structural acceptance

The internal atlas milestone is accepted. The P0 checks needed for this
offline milestone and the first municipality build have passed. Live
source-completeness evidence, publication controls and source-scope decisions
still have their own acceptance gates in [the backlog](backlog.yaml).
The [internal milestone receipt](internal-milestone-receipt.json) records the
current checks and the scope of each result. The full Python suite passed
229 tests with the geo extra; without it, 219 passed and 10 were skipped.

The [local atlas](../../web/atlas/index.html) now accepts a preview file
generated from the same sealed metadata. After preparing `"$build/evidence"`
as shown below, run:

```bash
umask 077
PYTHONPATH=src python -m edh.atlas_preview --evidence-dir "$build/evidence" \
  --pin docs/ws3/atlas-inputs.json > "$build/acceptance/atlas-preview.json"
```

Open the static atlas and select this file. The browser test loaded 127 real
metadata records and inspected an exact GRINS snapshot reference with the
network disabled. The preview excludes raw data, private paths, archive
digests and request URLs; all entries remain withheld from publication.

| Backlog package | Verified this cycle |
|---|---|
| `ACQUISITION` | `1200905`: an unpinned interrupted prefix only resumes with matching strong GET representation evidence and an exact range; legacy publisher-pinned inputs still require the final checksum. The Socrata receipt classifier is fixture-tested; its network connector, pagination and publisher completeness remain open. |
| `COMPONENTS` / `SEAL` | `d602509`: selected-sheet cell evidence and immutable internal artifact builds. The pinned ISPRA land worksheet has 7,896 distinct code lexemes and 331,674 cells read. Formula and cache are kept separate; no formulas are evaluated. There is no public release pointer. |
| `GEOMETRY` | `744fc09`: pinned ISTAT GeoParquet was byte-identical across two builds. All 7,896 municipality codes were retained; four invalid shapes are flagged with no output geometry. Optional geospatial dependencies are declared in `.[geo]`. |
| `MUNICIPAL` | `bab4308`: two isolated builds produced the same sealed version. DuckDB verified 7,896 boundary identifiers, 7,892 valid shapes and 7,896 source land rows. Of 7,897 nonempty waste records, 7,762 are direct, 114 referrals, 20 aggregates and one footer; the physical blank record is preserved. A lexical audit found 7,896 padded land matches, 7,384 direct waste candidates and 114 referral candidates. All referral numeric fields are withheld in the artifact. |
| `SCIENCE` | `23c75d5`: deterministic [consultation export](consultation.md) in Markdown and JSON. All 22 questions remain pending. |

The historical [agent performance log](agent-performance.json) records model
metadata, reported usage, correction cycles and acceptance checks from the
retired project-local role IDs. Ten DeepSeek implementation sessions reported
USD 0.47156; one GLM 5.3 Flash review of acquisition resume reported USD
0.00710. The USD 0.47866 subtotal describes those runs only; lead-model usage
and account credit balances are not included. GLM 5.4 and Astra were not used.

## Rebuild the internal atlas

From `Inquinamento-integration/`, use an environment with the repository's
Python dependencies. Keep both evidence and output under the consolidated
directory, outside Git and the acquisition archive. The `git archive` step
extracts exact already-reviewed metadata blobs; it requires neither
publisher requests nor the raw archive. The CLI verifies the input seal and
writes JSON to stdout only.

```bash
set -euo pipefail
umask 077
build=../ws3-review/implementation
mkdir -p "$build/evidence" "$build/acceptance"
git archive f2c824fc23379c754d70a1116d46fa1ddbb1e283 -- \
  reports/atlas/catalogue.csv reports/atlas/families.csv \
  reports/atlas/partitions.csv reports/atlas/snapshot-lock.json \
  reports/atlas/temporal-observed.csv reports/atlas/worksheets.csv \
  | tar -xf - -C "$build/evidence" --strip-components=2
PYTHONPATH=src python -m edh.atlas --evidence-dir "$build/evidence" \
  --pin docs/ws3/atlas-inputs.json > "$build/acceptance/atlas.json"
PYTHONPATH=src python -m pytest
```

Do not put the internal evidence directory or JSON under `web/`. For worktree
testing with a reused editable environment, set `PYTHONPATH=src` (or pytest
`-o pythonpath=src`) to test the **current** worktree. The prototype can be
opened directly as a local HTML file, with no server.

## Build and inspect the internal municipality bundle

Install with `python -m pip install -e '.[test,geo]'` for the geometry adapter
and its tests. In a private
directory outside Git and the archive, stage the three flat files listed in
[the input pin](municipality-inputs.json). Find each source under
`raw/<dataset-id>/<snapshot-id>/<filename>` using the staged WS2
`snapshot-lock.json` from the atlas instructions. Use the existing snapshots;
the build validates the filenames, sizes, digests and evidence commits before
creating outputs.

```bash
umask 077
build=../ws3-review/implementation
PYTHONPATH=src python -m edh.municipality_build \
  --inputs "$build/municipality-inputs" --pin docs/ws3/municipality-inputs.json \
  --output-root "$build/acceptance/municipality"
```

In the `version_dir` printed by the CLI, `boundaries.parquet` holds the ISTAT
registry and its valid native geometries, `land.parquet` holds the two exact
2025 workbook fields with cell locators and raw values, and `waste.parquet`
holds separate source reporting scopes for 2024. `counts.json` records
exceptions and structural counts, and `manifest.json` binds the inputs,
recipe, runtime and artifacts to the version ID. An identical rebuild
checks the existing version before reporting it as reused. These are
internal files for local DuckDB inspection from within that version directory:

```sql
SELECT geometry_status, count(*) FROM read_parquet('boundaries.parquet') GROUP BY 1;
SELECT count(*), count(DISTINCT pro_com) FROM read_parquet('land.parquet');
SELECT scope, count(*) FROM read_parquet('waste.parquet') GROUP BY 1;
```

The three sources retain separate grains and vintages. Lexical matches are
audit counts and do not authorize a vintage-aligned link. The real bundle
rebuilt in 86.48 s and 78.68 s locally; the second run reused the verified
version. The local acceptance receipt and bundle are in
`../ws3-review/implementation/acceptance/milestone2/municipality-batched.q8mn0i/`.

## Internal Municipality Explorer milestone

The internal Municipality Explorer vertical slice is implemented and accepted
for internal inspection only on `integration/ws2-evidence`; publication remains
withheld and no public release is authorized. The
[municipality explorer receipt](municipality-explorer-receipt.json) records the
machine-readable outcomes and preserves historical receipts separately.

- **Query layer** (`src/edh/municipality_query.py`): verifies the sealed
  bundle manifest/artifact hashes, path guards and single-vintage uniqueness;
  exposes deterministic search, profiles, native-coordinate geometry previews,
  separate waste aggregates and summary counts through read-only DuckDB SELECTs.
  Padded land and suffix waste links are always explicitly unverified lexical
  candidates (`approved: false`); referral numerics are excluded at SQL
  projection level; aggregate rows never enter a municipality profile; missing,
  empty, dash/placeholder, unparseable and source zero stay distinct.
- **Read-only API** (`src/edh/municipality_api.py`): typed envelopes under
  `/v1/releases/{product_release}/...`, non-disclosing 404s, 405 for writes,
  bounded cursor offsets, URL-safe release IDs, JSON errors with security
  headers even for unsupported methods/malformed requests, no-store caching and
  static UI serving. No acquisition archive or external worktree is read.
- **Internal browser** (`web/municipality/`): Italian-first accessible search,
  deep links, municipality profile, SVG/text native EPSG:32632 preview with
  explicit invalid-geometry exceptions, source-specific land/waste panels,
  referral/aggregate separation, provenance/limitations and pending methodology
  review status. Responsive at 390 px with no page overflow.

Representative real-data cases checked against the sealed bundle: `001001`
Agliè (valid geometry, land 2025 values, direct waste 2024 with unparseable
percentage preserved as non-value), `072037` Rutigliano (invalid geometry
exception with intact text profile), `007004` Arnad (referral only; values
withheld), `007001` Allein (no direct/referral record; aggregate row 1183 not
attributed), and aggregate row `1183` only through the aggregate endpoint.

Verification executed on 2026-12-29:

- Full Python suite: `241 passed, 10 skipped` (optional geo libraries absent
  from the reused `.venv`; command
  `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src ./.venv/bin/python -m pytest -q -p no:cacheprovider`).
- Real-data acceptance script (`../ws3-review/implementation/acceptance/milestone3/run_acceptance.py`):
  `116 passed, 0 failed`, including query, API, security/read-only checks and
  headless browser page rendering; sealed bundle hashes unchanged.
- Interactive headless Chromium (`run_interactive.py`): `27 passed, 0 failed`,
  including search/select/deep links, invalid geometry without SVG, referral
  and missing states, aggregate table, 390 px layout, same-origin-only requests
  and no runtime exceptions.

Independent MiMo review (`ollama-cloud/mimo-v2.6-pro`) of consequential query,
geographic and data-disclosure logic reported 7 findings (3 confirmed defects,
4 concerns) and no blockers/high-severity issues; all 7 were corrected with
regression tests in one correction cycle, plus one responsive footer-overflow
defect found by the orchestrator's interactive browser run. Reported
subagent billing was not surfaced by the harness; no frontier models or paid
services were used. Historical `agent-performance.json` is unchanged.

Acquisition discovery by the Researcher identified documented leads without
payload acquisition: MASE Geoportale Nazionale WFS national hydrography
(GML; licence to verify), Arpae Emilia-Romagna groundwater/surface-water
monitoring (CC BY 4.0), ARPAC Campania groundwater CSVs 2002–2025 (CC BY 4.0),
Arpa Piemonte PFAS ArcGIS REST (CC BY 4.0), Lombardia PFAS 2023 XLSX (terms
unclear) and Toscana PFAS indicator (aggregated; CC-BY). EEA Waterbase ICM 2026
download/SDI endpoints remained 503; no payload was acquired and no older
edition was substituted. These leads require operator acquisition approvals;
none block the internal platform.

## Internal GRINS Monitoring Station Explorer milestone

The internal GRINS Monitoring Station Explorer slice (`STATIONS`) is
implemented and accepted for internal inspection only on
`integration/ws2-evidence`; publication remains withheld. The
[station explorer receipt](station-explorer-receipt.json) records the
machine-readable evidence.

- **Sealed build** (`src/edh/grins_build.py`): verifies the seven pinned
  inputs from [grins-inputs.json](grins-inputs.json) (registry + six daily
  partitions) with streaming SHA-256 before and after parsing, preserves the
  actual source column order, validates headers/dates/orphans/unique day keys
  and seals deterministic content-addressed Parquet artifacts (`stations`,
  `station_grid`, `variable_support`, `counts.json`). Two builds with
  different recipe hashes produced byte-identical artifacts.
- **Query/API** (`src/edh/grins_query.py`, `src/edh/grins_api.py`): strict
  counts/provenance validation with no constant fallbacks, cross-artifact
  invariants, read-only SELECT queries, station search by code/name/ISTAT code,
  profile/variables/summary endpoints, family filters with bound cursors,
  non-disclosing 404s, 405 writes, JSON errors/security headers and no day-level
  values.
- **Internal browser** (`web/stations/`): Italian-first overview, search,
  deep links, registry/coordinate cards, separate source-registry municipality
  and pending geometric candidate, calendar-grid warning, AQ/CL variable
  support table with filters and withheld eligibility, provenance/limitations
  and pending methodology status; 390 px layout and same-origin requests
  verified.

Real sealed bundle `82f1d211d2f63d99c5d44439a0713c348ac22de09c45072d656b24c5e1f6afad`:
744 stations (all coordinates valid), 2,988,648 unique station-day rows,
4,017 dates (2013-01-01–2023-12-31), zero orphan/duplicate keys, 57 variables
(48 AQ source-processed daily statistics + 9 CL ERA5/ERA5-Land reanalysis
covariates), 42,408 support rows, `eligible_values` null/withheld. Verified
per-column real expectations: `AQ_mean_NO2` 898,834 literal `NA` / 2,089,814
finite parses; `AQ_mean_NH3` 2,986,930 `NA` / 1,718 finite parses; true-zero
counts distinct. Representative station `STA.IT0063A` (Piombino) shows raw
registry tokens, valid WGS84 coordinates, undocumented altitude unit, pending
geometric candidate and complete-grid warning.

Verification executed on 2026-12-29:

- Full Python suite: `262 passed, 10 skipped` (optional geo libraries absent).
- Station synthetic tests: `21 passed`.
- Real-data acceptance (`../ws3-review/implementation/acceptance/milestone4/run_acceptance.py`):
  `98 passed, 0 failed`, including query/API/security/read-only checks and
  headless browser rendering; sealed bundle hashes unchanged.
- Interactive headless Chromium (`run_interactive.py`): `22 passed, 0 failed`,
  including search, profile/deep links, AQ/CL/all variable filters, grid status
  translation, 390 px layout, same-origin-only requests and no runtime errors.

Independent MiMo review reported 7 findings (2 confirmed defects, 5 concerns)
and no blockers/high-severity issues; 6 were corrected with regression tests
(UI grid-status enum alignment, ISTAT-code search, strict provenance/counts,
cross-artifact invariants, daily input TOCTOU re-verification, reserved
`summary` code), and the architecture `grins_station_day` day-key/reject-ledger
divergence is documented as deferred future work. Real acceptance also exposed
and fixed an adapter column-order assumption and a UI empty-family parameter
bug. Researchers documented the official GRINS sources and unresolved unit/
missingness caveats (CO unit conflict, altitude/Area comune units, literal `NA`
observed but daily missing token not stated, imputation-uncertainty companion
not acquired).

## Internal Substance and Parameter Explorer milestone

The `TERMS` source-term discovery slice is implemented and accepted for
internal inspection only on `integration/ws2-evidence`; publication remains
withheld. The [terms explorer receipt](terms-explorer-receipt.json) records the
machine-readable evidence.

- **Sealed build** (`src/edh/terms_build.py`): verifies the four pinned inputs
  from [terms-inputs.json](terms-inputs.json) (EFSA food pesticides ZIP member,
  EEA air E1a ZIP member Parquet, ARPA FVG groundwater CSV, ARPAV river
  pesticides wide CSV) with streaming SHA-256 and bounded decompressed streams;
  extracts only allowlisted fields/headers; preserves original tokens, units,
  matrices, qualifiers, contexts and related labels verbatim; validates CAS
  check digit syntax only; seals deterministic content-addressed
  `terms.parquet` and `counts.json`.
- **Query/API** (`src/edh/terms_query.py`, `src/edh/terms_api.py`): strict
  counts/manifest/semantic validation including recomputed `term_id`, blank
  token rejection, exact raw/CAS priority, case/diacritic search, documented
  EEA source-vocabulary notation/label search, source/domain/matrix/role
  filters, bound cursors, `same_text` affordance without merging, read-only
  SELECTs, hardened HTTP methods/errors/headers/traversal and no frequencies.
- **Internal browser** (`web/terms/`): Italian-first overview, pending
  methodology reviews, documented vocabulary metadata, search/filter/deep links,
  source-term cards, CAS syntax status, explicit identity/comparability legend,
  pagination, 390 px layout and same-origin requests.

Real sealed bundle `ea60ecbdb9bb17f81894ef66ddf19ce90d5b34e2d79edd63fd3660b3a45eeb62`:
2,352 source terms = EFSA 904 context tuples + EEA 7 pollutant codes + FVG 702
parameters + FVG 637 CAS claims + ARPAV 102 headers; skipped ARPAV blank header
1 and FVG blank CAS rows 19,779; CAS valid syntax 637 / not applicable 1,715;
all terms `source_claim_only_unmapped`, candidate identities 0, approved
relationships 0, comparability `not_assessed`. EEA official vocabulary
labels/notations/URIs attached for codes 1,5,7,8,10,20,6001 as source-vocabulary
labels only; EFSA catalogue unavailable/release-unmatched; FVG/ARPAV no
official dictionaries. Verification executed 2026-12-29:

- Standard Python suite: `277 passed, 10 skipped` (optional geo absent from
  reused `.venv`).
- Geographic suite via existing `../Inquinamento-ws2/.venv` with
  `PYTHONPATH=src`: **`287 passed, 0 skipped`** — the prior 10-test geographic
  verification gap is closed without modifying environments.
- TERMS synthetic tests: `15 passed`.
- Real-data acceptance (`../ws3-review/implementation/acceptance/milestone5/run_acceptance.py`):
  `91 passed, 0 failed`; interactive Chromium `21 passed, 0 failed`; sealed
  bundle hashes unchanged.

Independent MiMo review reported 9 items (2 confirmed defects, 6 concerns,
1 false positive after verification); 8 were corrected with regression tests
(blank token skip/fail-closed, empty-normalized query guard, term_id
re-verification, mixed-NULL EEA sorting, strict counts keys, exact_key
whitespace display, same_text duplicate contexts, actual decompressed ZIP byte
caps); the false-positive label-provenance item resulted in clarified EEA
caveat wording. Orchestrator integration also fixed nullable `source_member`
UI validation, documented-vocabulary search for NO2, and summary vocabulary
metadata exposure. Researcher documented EFSA SSD2 catalogue availability
(not acquired), EEA vocabulary/validity context, FVG/ARPAV dictionary absence
and CAS publication/reuse legal review. All 22 methodology decisions remain
pending; municipal, station and term publication gates remain human decisions.
`TERMS` completion leaves platform integration and the methodology review
interface as the next dependency-ready internal work.

## Internal methodology review interface and platform integration

The internal consultation interface and coherent explorer navigation are
implemented on `integration/ws2-evidence` for internal use only. The
[methodology/platform receipt](methodology-platform-receipt.json) records the
evidence.

- **Methodology loader/API** (`src/edh/methodology.py`,
  `src/edh/methodology_api.py`): reads `decisions/methodology.yaml` read-only
  with exact queue hash/release, preserves all 22 records and original evidence,
  keeps supplementary internal examples/representations/visual comparisons/links
  separate with strict exact-key validation, exposes summary/list/detail
  endpoints, and serves the methodology UI, platform hub and atlas static assets
  through a hardened read-only whitelist server (port 8768).
- **Methodology UI** (`web/methodology/`): Italian accessible consultation
  queue with all 10 inspection aspects, explicit `awaiting_human_review` /
  `not_approved` / empty decision history, prepared-example and illustrative
  visual-comparison sections (accessible meters + text alternatives), and
  contextual local explorer links opened only on user action.
- **Platform hub/navigation** (`web/platform/`, consistent nav on
  `web/atlas/`, `web/municipality/`, `web/stations/`, `web/terms/`,
  `web/methodology/`): local default-port links (8765 municipality, 8766
  stations, 8767 terms, 8768 methodology/atlas/hub), `aria-current` per page,
  clear distinction between service unavailable, missing data and pending
  methodology; explorer services remain separate local processes.
- **Prepared consultation evidence** (`docs/ws3/methodology-examples.json`):
  filled the 8 missing representative-example entries from verified sealed
  evidence with original/structural/display representations and 8 illustrative
  visual comparisons (municipality/waste/GRINS/TERMS/Toscana/Puglia/release
  disclosure), clearly labelled internal preparation, not expert recommendations
  or approvals.
- **Acquisition operator handoff** (`docs/ws3/acquisition-handoff.md`):
  concise specifications for MASE hydrography WFS, ARPAE groundwater/surface
  water, ARPAC Campania groundwater, Arpa Piemonte PFAS, Lombardia PFAS (rights
  gate), Toscana PFAS indicator, EFSA SSD2 catalogues and EEA 503 status; no
  payloads acquired, no blocked endpoints retried.

Additional Researcher documentary findings (ISPRA waste scopes and ISTAT
historical geography): ISPRA's official note confirms `Aggregazione` is
aggregate-only and `Vedi aggregazione` is a member referral (copying aggregate
values to municipalities is unsupported); annual CSV `IstatComune` is 8 digits
(region2+province3+municipality3), not ISTAT `PRO_COM_T`; RD(%) formula is
ΣRDi×100/RU, with unresolved rounding/dictionary/population-date details.
SITUAS provides dated variation reports and code reconstruction/API endpoints;
ISTAT Geoportale exposes Comuni2026/2025/2024 layers (7,896 features for
2025/2026) and Sardinia recoding (e.g., 092009→118006); crosswalks do not
allocate split/transferred territory or area-based values. These remain
documentary findings pending publisher/specialist confirmation, not approved
methodology.

Verification executed 2026-12-29:

- Standard Python suite: `288 passed, 10 skipped`.
- Geographic suite via existing `../Inquinamento-ws2/.venv`: **`298 passed, 0 skipped`**.
- Methodology synthetic tests: `11 passed`.
- Real-data acceptance (`../ws3-review/implementation/acceptance/milestone6/run_acceptance.py`):
  `86 passed, 0 failed`; interactive Chromium `16 passed, 0 failed`; all queue
  records remain pending, no approvals, decision history empty.

Independent MiMo review reported 3 low-severity items (2 confirmed defects,
1 concern): strict key sets for representations/related links, dynamic
queue-count limitations wording, and `64,79%` parse-example clarification/test;
all 3 were corrected with regression tests plus real-file queue/example and
real-shell navigation tests. No high/medium defects or false positives.

## Orchestrator handoff

OpenCode 2.4.2 loads four global roles from `~/.config/opencode/agents/`:
`orchestrator` (primary, preferred manually selectable model
`ollama-cloud/deepseek-v4.1-flash:1214#max`), `builder` and `researcher`
(`ollama-cloud/deepseek-v4.1-flash:1214#max`), and `reviewer`
(`ollama-cloud/mimo-v2.6-pro`, Xiaomi MiMo V2.6 Pro via Ollama Cloud). The
catalog exposes MiMo reasoning as a toggle with no selectable effort variants,
so no variant is configured and the model's default reasoning mode is the
maximum available; no variant ID was invented. `reviewer` is a different
model family from `builder`. Global reusable rules live in
`~/.config/opencode/AGENTS.md`; EDH-specific domain restrictions and permission
narrowings live in `AGENTS.md` and `.opencode/opencode.json`. The six retired
project-local EDH definitions were backed up outside discovery and removed
after verification; see the [agent configuration migration
record](agent-configuration.md) and its
[machine-readable receipt](agent-configuration.json). Historical provider
checks in the [implementation receipt](implementation-receipt.json) remain
evidence of earlier OpenCode Free runs, not current configuration.

Use `builder` with fixture tests and lead review for routine implementation.
Use `reviewer` selectively for an independent, read-only review of a specific
disputed or consequential diff, such as a publication filter, a provenance
invariant or a possible misleading join. Ordinary refactors and changes with
conclusive fixtures do not need a second model. GLM 5.4, Astra and other
frontier models are not configured and are never invoked automatically or
silently substituted; using one requires explicit user approval for a targeted
escalation and manual selection by the user. Neither model can authorize
scientific interpretations, data reuse or publication. Subagents cannot start
children; EDH `builder` shell access is limited to `git status`, `git diff`,
`git rev-parse` and `./.venv/bin/python -m pytest`, and `reviewer` shell access
is limited to read-only `git status` and `git diff`. The lead stages only
reviewed paths and reruns acceptance tests in the integration worktree.

The internal platform now has a coherent local navigation hub, four source
explorers (municipality, GRINS stations, source terms, coverage/provenance
atlas) and the read-only methodology review interface. The next steps are
project-owner-led scientific consultation using the prepared interface/exports,
operator execution of the acquisition handoff where authorized, any extension
to additional TERMS source contracts (drinking water, soil, industrial,
dedicated PFAS), and the human release gates (`SCOPE`, `POLICY`, `PUBLISH`,
`SIGNOFF`, `MUNICIPAL-RELEASE`, `STATION-RELEASE`, `TERM-RELEASE`). Acceptance
logs stay outside Git beneath `ws3-review/implementation/`; the receipts
preserve measured outcomes without copying operator logs, transcripts or data.
No pending work assumes a main merge, network fetch, expenditure or live
publication.

## Difficult acquisition sources

The 2026 Waterbase Water Quality ICM [edition page](https://www.eea.europa.eu/en/datahub/datahubitem-view/fbf3717c-cd7b-4785-933a-d0cf510542e1)
documents coverage through 2025; it does not verify an Italy-filtered extract.
A bounded HEAD probe on 2026-12-28 returned 200 for that page and the EEA
industrial reporting landing page, and 503 for the Waterbase edition
resolver, its factsheet, Discodata and the industrial factsheet. No file
was acquired. Keep these routes unverified for acquisition. Next, look for a
publisher-confirmed alternative for that exact edition or a national/regional
source that improves groundwater coverage; do not silently substitute an old
edition. National hydrography and facility-level releases remain discovery
priorities. These leads do not gate the existing pinned atlas or ISTAT/ISPRA
structural work.
