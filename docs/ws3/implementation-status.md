# WS3 implementation status and handoff

The project owner approved `56cef75` as the working technical baseline. Work
is reviewed on `integration/ws2-evidence` in the sibling
`Inquinamento-integration/` worktree. `main`, `ws2/independent-audit` and
`ws3/architecture-plan` remain at their original commits. The integration
branch descends from WS3 and identifies the original WS2 evidence by commit
and content hash. No main merge or production release has been approved.

## What is running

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

## Orchestrator handoff

OpenCode 2.4.2 loads [six native roles](../../.opencode/agents/). The five
implementation roles now use `ollama-cloud/deepseek-v4.1-flash:1214#low`.
The [implementation receipt](implementation-receipt.json) records the
previous OpenCode Free runs; that historical evidence does not establish
which provider executes subsequent runs. The provider-change check loaded all
six roles with `opencode debug agents` and ran a read-only `SIGNOFF` check in
session `ses_d430ee503ffeObRK03D5HwnHHO`. Its assistant execution metadata
confirmed `ollama-cloud/deepseek-v4.1-flash:1214#low`; OpenCode reported
approximately USD 0.0022 for the check.

Use DeepSeek with fixture tests and lead review for routine implementation.
Use the configured `edh-reviewer` (`ollama-cloud/glm-5.3-flash#low`) selectively
for an independent, read-only review of a specific disputed or consequential
diff, such as a publication filter, a provenance invariant or a possible
misleading join. Ordinary refactors and changes with conclusive fixtures do
not need a second model. Consider `ollama-cloud/glm-5.4` only for a short,
consequential decision that remains unresolved after targeted checks and
cheaper review. It is not configured for automatic invocation; using it or
Astra requires explicit user approval for the specific review. Neither model
can authorize scientific interpretations, data reuse or publication.
Agents cannot start children; they received synthetic fixtures, no archive
access, and disjoint path assignments on the integration worktree. The lead
stages only reviewed paths and reruns acceptance tests in that worktree.

Proceed in order: finish the P0 structural/receipt increments needed for the
next products, validate release-qualified atlas assertions, then hand the
public projector an approved field/action policy. Prepare municipality and
GRINS fixture jobs in parallel once their stated dependencies are met.
Acceptance logs stay outside Git beneath `ws3-review/implementation/`;
the [implementation receipt](implementation-receipt.json) preserves measured
outcomes without copying transcripts or data. The full integration suite
passed 108 tests. No pending
work assumes a main merge, network fetch, expenditure or live publication.
