# Repository organization and synchronization

This document describes the canonical local workspace layout, the five Git
worktrees, preservation rules and the public open-source repository
synchronization instructions. Replace `<workspace>` with the absolute path of
the consolidated workspace directory; no machine-specific path is recorded
here.

## 1. Local workspace organization

Originally the project was a single `Inquinamento/` directory. The canonical
local layout is now a consolidated workspace `<workspace>/` containing five
sibling Git worktrees and external local artifact directories. Only the
worktree directories are Git working trees; external artifacts, runtime data,
environment directories and workspace wrappers stay outside Git.

| Path | Type | Purpose |
|---|---|---|
| `<workspace>/Inquinamento/` | Git worktree, `main` | Phase 1 backend, catalogue, `edh` CLI, profiling, tests and reports; contains the shared `.git` object database |
| `<workspace>/Inquinamento-ws2/` | Git worktree, `ws2/independent-audit` | Independent audit, environmental data atlas outputs, consultation dossiers, draft data-model schema, WS2 scripts and interoperability analysis |
| `<workspace>/Inquinamento-ws3/` | Git worktree, `ws3/architecture-plan` | Proposed data architecture, products, consultation plan, backlog, review docs and extended methodology queue; no code |
| `<workspace>/Inquinamento-integration/` | Git worktree, `integration/ws2-evidence` | WS3 technical platform: read-only APIs, query/build modules, sealed release bundles, technical explorers, docs and tests; local read-only services on `127.0.0.1:8865-8868` |
| `<workspace>/Inquinamento-citizen/` | Git worktree, `citizen/immersive-experience` | CosaCiCirconda.it (cosacicirconda.it) v3.1 citizen frontend prototype, formerly Cosa ci circonda? / Terra Italia; read-only hardened local server on `127.0.0.1:8870`; 19 layers; `internal_only` / `withheld`; domain not live |
| `<workspace>/environmental-data-storage/` | External local archive (ignored) | About 1.9 GiB: 166 raw files / about 2.02 GB, 83 snapshots, profiles, metadata, logs, quarantine and staging; raw archive intact |
| `<workspace>/ws3-review/` | External local review/runtime workspace (ignored) | About 4.2 GiB: sealed bundles, acceptance evidence, platform/citizen runtime data (about 78 MB / 51 files), Natural Earth basemap source rasters/GeoJSON, GRINS/terms raw inputs, screenshots, scratch, logs and PIDs |
| `<workspace>/consultation-export/` | External generated output (ignored) | Generated methodology export; regenerable from tracked consultation materials |
| `<workspace>/start-platform.sh`, `stop-platform.sh`, `start-citizen.sh`, `stop-citizen.sh` | Workspace wrappers outside Git | Optional local start/stop wrappers at the workspace root; they derive `EDH_WORKSPACE` and call the tracked portable runners (`Inquinamento-integration/scripts/run_platform.py`, `Inquinamento-citizen/scripts/run_citizen.py`) |

Portable branch-local entry points are `scripts/run_platform.py` on
`integration/ws2-evidence` and `scripts/run_citizen.py` on
`citizen/immersive-experience`. Both derive the workspace from their checkout
location and support `EDH_*` environment overrides documented in their module
docstrings.

### Git repository and worktrees

One Git repository (`<workspace>/Inquinamento/.git`) is shared by five
worktrees with one common object database. Remote configuration:

```text
origin  https://github.com/theRAGEhero/environmental-data-hub.git
```

| Branch | Worktree | Base | Role |
|---|---|---|---|
| `main` | `<workspace>/Inquinamento/` | project history | Phase 1 baseline: acquisition, profiling, catalogue, CLI, tests, reports; 14 pending methodology requests |
| `ws2/independent-audit` | `<workspace>/Inquinamento-ws2/` | `main` at `98d84ed` | Independent audit, atlas outputs, consultation dossiers, draft schema, WS2 scripts, interoperability analysis; no production code change |
| `ws3/architecture-plan` | `<workspace>/Inquinamento-ws3/` | `main` at `98d84ed` | Architecture plan, products, consultation plan, backlog, review docs; extended methodology queue (22 pending) |
| `integration/ws2-evidence` | `<workspace>/Inquinamento-integration/` | `ws3/architecture-plan` at `56cef75` | Platform implementation, read-only APIs, query/build modules, sealed bundles, technical explorers, receipts and tests; no public deployment |
| `citizen/immersive-experience` | `<workspace>/Inquinamento-citizen/` | `integration/ws2-evidence` at `1fd1740` | CosaCiCirconda.it (cosacicirconda.it) citizen discovery prototype (v3.1, formerly Cosa ci circonda? / Terra Italia); `internal_only` / `withheld`; no public release authorised; domain not live |

All five branches share the `main` ancestor `98d84ed`; `integration` and
`citizen` descend from `ws3/architecture-plan` and `integration/ws2-evidence`
respectively. **No branch has been merged into `main`.**

### Local environments, symlinks and caches

- Per-worktree `.venv` environments exist locally. `Inquinamento-integration/.venv`
  and `Inquinamento-citizen/.venv` are symlinks to the main environment; other
  worktrees have local environments.
- `.venv`, `.venv/`, `.pytest_cache/`, `__pycache__/`, `*.egg-info/` are local
  and ignored/excluded; no tracked symlinks point outside the repository.
- `EDH_STORAGE` or the sibling `environmental-data-storage/` directory points
  to the external archive; it is never committed.
- Git worktrees are registered in the shared repository; use
  `git -C "<workspace>/Inquinamento" worktree list` to inspect them.

## 2. Preservation rules

- **Do not delete, move or repurpose functioning worktrees** or external
  artifact directories. Do not run `git worktree remove`, `git worktree prune`
  or `git clean -fdx` against active worktrees or shared external storage.
- **No merges into `main`** without explicit owner decision. Work remains on
  its branch; `main` remains the Phase 1 baseline.
- **No force push and no deletion of remote branches.** Never use
  `git push --force`, `--force-with-lease` as a shortcut, or
  `git push origin --delete`. If a non-force push is rejected, stop and
  escalate.
- **No release publication or deployment.** The platform and citizen services
  remain local/read-only; no public release, website deployment or data
  redistribution is authorised while publication is `withheld`. Public source
  availability does not authorise deploying the platform or citizen site.
- **No Git history rewrite.** History rewriting (for example `git filter-repo`,
  root rebases or forced pushes) has not been authorised and must not be
  performed.
- Preserve unrelated uncommitted work in other worktrees, raw snapshots,
  manifests, quarantine items, logs and audit evidence. Repeated acquisitions
  must preserve existing snapshots.
- Do not change `LICENSE`, approve pending methodology decisions, or alter
  decisions/configuration without explicit owner authorisation.

## 3. Repository synchronization instructions

These instructions replace prior private-repository synchronization notes and
govern public open-source publication.

### Public open-source policy

- The repository is **public** at
  <https://github.com/theRAGEhero/environmental-data-hub> following the
  owner-authorised publication audit. Future pushes remain subject to this
  checklist and owner authorisation where required.
- Repository content is open source under the existing code licence (`MIT` for
  code; see [LICENSING.md](LICENSING.md)). Dataset licences and third-party
  asset licences remain separate, and public availability of a publisher source
  is not permission to redistribute its data.
- Only audited, sanitized, licence-compatible content may be pushed. Raw data,
  restricted data, sealed bundles, derived outputs, credentials, operator logs,
  personal data, machine-specific paths and internal operational metadata must
  not be committed.
- Pushes use exact non-force commands for the five named branches. Visibility
  changes require owner authorisation; release publication/deployment remains
  prohibited.

### Mandatory pre-push audit checklist

Run in the relevant worktree for every branch before pushing; repeat after any
further commit. Push only intended commits on the intended branch.

- [ ] Owner authorisation for the push exists; branch is not being merged into
      `main`; no release/deployment is implied.
- [ ] Working tree review: `git status --short` shows only intended changes.
      Stage explicit paths; never use `git add -A` or stage untracked staging,
      external data, sealed bundles or runtime directories.
- [ ] Whitespace check: `git diff --check` and `git diff --cached --check` are
      clean.
- [ ] Tests and affected CLI commands pass for the worktree; record exact
      outcomes. Use an activated per-worktree environment or `.venv/bin/python`.
- [ ] Credential/secret scan of tracked and staged content: no `.env`/`.env.*`
      (except `.env.example`), `*.pem`, `*.key`, API keys, tokens, passwords,
      private keys or personal data. Synthetic test-fixture strings are not
      secrets; inspect matches contextually.
- [ ] Path and metadata scan: no machine-specific home-directory paths (replace
      with `<workspace>/...` or `/path/to/Inquinamento`), no absolute workspace
      paths, private internal endpoint/network addresses, session identifiers
      or private configuration in content intended for public release.
      Non-secret historical reported-cost verification summaries may remain
      where they are part of recorded evidence and are explicitly labelled.
- [ ] Data/binary review: no raw datasets, restricted data, sealed bundles,
      derived data, screenshots, logs or PIDs; inspect largest tracked files.
- [ ] Licensing and methodology: `LICENSE` unchanged unless owner authorises;
      third-party licence files retained; unresolved data rights documented;
      all 22 pending methodology decisions remain pending with no approval
      implied.
- [ ] Link check: documentation links resolve to existing main or branch paths
      and the listed branches match the status described in the docs.

Example commands (adapt the worktree and review matches manually):

```sh
cd "<workspace>/Inquinamento"   # or the relevant worktree
git status --short
git diff --check
git diff --cached --check
.venv/bin/python -m pytest -q
git grep -nE '/home/[A-Za-z0-9._-]+' -- . ':!tests' || true
git grep -nEi 'api[_-]?key|password|private key|bearer ' -- ':!tests' || true
git ls-files | grep -E '(^|/)\.env($|\.)|\.(pem|key|log|pid)$' || true
git ls-tree -r -l HEAD | sort -k4 -n | tail -10
```

Notes: the two `git grep` commands can match documentation text or synthetic
fixtures; confirm each match. `git ls-tree -r -l HEAD` lists tracked blob sizes;
the largest expected reachable blob is a ~2.29 MB WS2 audit metadata CSV, and
large binaries should not appear. The shared `main` repository audit has
already found no API keys, tokens, private keys, credentials, `.env` files, raw
datasets or large binaries in tracked files or reachable Git history; this
checklist keeps that state true for subsequent pushes.

### Non-force push commands

Run only after the pre-push checklist passes, commits are finalized and the
owner has authorised publication. These push each local branch to its
same-named remote branch without force or deletion:

```sh
git -C "<workspace>/Inquinamento" push origin main
git -C "<workspace>/Inquinamento-integration" push origin integration/ws2-evidence
git -C "<workspace>/Inquinamento-ws2" push origin ws2/independent-audit
git -C "<workspace>/Inquinamento-ws3" push origin ws3/architecture-plan
git -C "<workspace>/Inquinamento-citizen" push origin citizen/immersive-experience
```

Do not substitute `--force`, `--force-with-lease` or `--delete`. If a push is
rejected because the remote moved, stop and escalate rather than overwriting
remote history.

Verify remote heads after pushing:

```sh
git -C "<workspace>/Inquinamento" ls-remote --heads origin
git -C "<workspace>/Inquinamento" for-each-ref \
  --format='%(refname:short) %(objectname)' refs/heads/
```

`git ls-remote --heads origin` should list the five branches present locally
with matching commit IDs (and no unexpected remote branches):
`main`, `integration/ws2-evidence`, `ws2/independent-audit`,
`ws3/architecture-plan`, `citizen/immersive-experience`.

### Visibility check and change (owner only)

Check current visibility and URL with GitHub CLI:

```sh
gh repo view theRAGEhero/environmental-data-hub --json visibility,url
```

The repository was originally created private; the owner authorised public
open-source publication after the disclosure audit. Change visibility in future
**only with explicit owner authorisation**:

```sh
# GitHub CLI, owner authorisation required:
gh repo edit theRAGEhero/environmental-data-hub --visibility public \
  --accept-visibility-change-consequences

# API alternative, owner authorisation required:
gh api repos/theRAGEhero/environmental-data-hub --jq '{visibility, html_url}'
gh api -X PATCH repos/theRAGEhero/environmental-data-hub -f visibility=public
```

Do not change repository visibility, permissions, branch protection or remote
configuration in the course of a routine push.

### ChatGPT and AI reviewer access (public repository)

Once the owner makes the repository public:

1. Share the public repository URL
   <https://github.com/theRAGEhero/environmental-data-hub>; no credentials are
   required. ChatGPT can read it through its GitHub connector if enabled, or
   through an explicitly provided public URL.
2. Point reviewers first to
   <https://github.com/theRAGEhero/environmental-data-hub/blob/main/README.md>
   and
   <https://github.com/theRAGEhero/environmental-data-hub/blob/main/docs/REVIEWER_NAVIGATION.md>.
   For branch content use GitHub branch URLs, for example
   <https://github.com/theRAGEhero/environmental-data-hub/tree/integration/ws2-evidence>
   and
   <https://github.com/theRAGEhero/environmental-data-hub/tree/citizen/immersive-experience>.
3. For a clean local clone in a code-interpreter session:
   ```sh
   git clone https://github.com/theRAGEhero/environmental-data-hub.git
   cd environmental-data-hub
   git branch -r
   ```
   External archive, sealed bundles and derived data are not in the clone.
   Never upload excluded artifacts or credentials to an AI service.
4. Before publication, a private repository requires owner-managed read access
   (for example a GitHub connector authorisation); never share personal access
   tokens or passwords in prompts or files.
5. Confirm the reviewed commit against `git ls-remote --heads origin` and treat
   pending methodology decisions as pending; no approval is implied by any
   document or generated summary.

### Rollback and withdrawal

- To withdraw public access, the owner can make the repository private again
  (CLI or API, owner authorisation only):
  ```sh
  gh repo edit theRAGEhero/environmental-data-hub --visibility private \
    --accept-visibility-change-consequences
  # or:
  gh api -X PATCH repos/theRAGEhero/environmental-data-hub -f visibility=private
  ```
- To withdraw a release or dataset presentation, restore `internal_only` /
  `withheld` status, remove any public deployment/link and notify the owner.
- If a credential were ever exposed, rotate/revoke it immediately, then restrict
  access and document the incident. The current audit found no credentials in
  tracked files.
- **Never roll back with a force push, branch deletion or history rewrite.**
  Preserve commit history and audit evidence; add corrective commits on a new
  or existing branch and let the owner decide. Do not delete remote branches.

## 4. Excluded data and artifacts

| Excluded path or pattern | Contents | Reason excluded |
|---|---|---|
| `environmental-data-storage/` | About 1.9 GiB; 166 raw files / about 2.02 GB; 83 snapshots; profiles, metadata, logs, quarantine, staging | Raw publisher bytes and provenance must stay immutable and external; publisher licences/attribution and restricted data; size exceeds normal Git use |
| `ws3-review/` | About 4.2 GiB; sealed bundles, acceptance evidence, platform and citizen runtime data (about 78 MB / 51 files), Natural Earth rasters/GeoJSON, GRINS/terms raw inputs, screenshots, scratch, logs and PIDs | Large generated/runtime and third-party source assets; may contain restricted or licence-encumbered material; operator-local state |
| `consultation-export/` | Generated methodology export | Regenerable from tracked methodology/consultation sources |
| Per-worktree `.venv`, `.venv/`, `.pytest_cache/`, `__pycache__/`, `*.egg-info/` | Local Python environments, symlinks and caches | Machine-specific, reproducible locally, not source |
| `.env`, `.env.*` (except `.env.example`), `*.pem`, `*.key` | Credentials, keys and environment configuration | Secret material; never commit |
| `*.log`, `*.pid`, `node_modules/`, `dist/`, `build/` | Operational logs/PIDs, dependencies, build outputs | Local/operational or regenerable |
| Citizen derived data and basemap source/terrain outside Git | `ws3-review/citizen/data/`, basemap source, vocabulary inputs, screenshots | Built externally from sealed bundles/archive/public-domain sources; large/derived/licence-sensitive |
| Workspace start/stop scripts | `<workspace>/start-*.sh`, `<workspace>/stop-*.sh` | Local wrappers outside Git; they call the portable branch runners (`scripts/run_platform.py`, `scripts/run_citizen.py`) |

Additional public-release notes:

- **Current-tree sanitization.** Machine-specific home-directory paths in the
  Phase 1 status command examples have been replaced with
  `/path/to/Inquinamento`; the WS2/WS3 reports use workspace-relative paths or
  `<workspace>` placeholders; citizen docs/acceptance records use relative
  `ws3-review/...` paths; and `docs/ws3/agent-configuration.*` on the
  integration/citizen branches has home paths, internal endpoint and session
  identifiers replaced with redaction placeholders (with an explanatory note),
  while non-secret historical reported-cost summaries remain as verification
  evidence. Synthetic test-fixture strings are not secrets.
- **No history rewrite was performed.** The publication audit found no API
  keys, tokens, private keys, credentials, `.env` files, raw datasets or large
  binaries in tracked files or reachable Git history; the largest reachable blob
  is a ~2.29 MB CSV audit metadata table. Earlier commits still contain
  non-secret historical path/operational metadata (local user path strings, one
  internal LAN endpoint reference and OpenCode session/cost metadata) from
  before sanitization. History was not rewritten without explicit authorisation;
  if strict removal is required, the owner must authorise a dedicated history
  rewrite and coordinated force-with-lease update (not performed here).
- **No raw or restricted data is tracked**, and no dataset has been cleared for
  public redistribution or public deployment of the citizen platform. See
  [LICENSING.md](LICENSING.md) for licensing status and unresolved rights.
