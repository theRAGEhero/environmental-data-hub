# Global agent configuration and EDH migration

Date: 2026-12-29. The implementation moved from six project-local EDH
definitions to four reusable global OpenCode agents and preserves EDH domain
rules and permission narrowings in this repository. No EDH code, data,
methodology, archive or publication state was changed.

> Public-release redaction: local home-directory paths, the internal SearXNG URL and session identifiers have been replaced with placeholders; the technical content and recorded outcomes are unchanged.

## Installed version and global paths

- OpenCode: `v2.4.2` at `~/.opencode/bin/opencode`.
- Global configuration: `~/.config/opencode/opencode.json`.
- Global reusable instructions: `~/.config/opencode/AGENTS.md`.
- Global agents: `~/.config/opencode/agents/{orchestrator,builder,researcher,reviewer}.md`.
- Backup outside active discovery:
  `~/.local/share/opencode/backups/global-config-migration-20261229/`
  (old global `opencode.json`, old six EDH agent files, and pre-migration
  copies of the edited EDH docs/instructions; `service.json` was not copied).
- Preserved global files: `cli.json`, `tui.json`, `service.json`, existing
  plugins and existing skills. The `mcp.servers.searxng` entry in
  `opencode.json` is byte-for-byte equivalent as a parsed object.

## Final global configuration

`~/.config/opencode/opencode.json`:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "default_agent": "orchestrator",
  "mcp": {
    "servers": {
      "searxng": {
        "type": "local",
        "command": [
          "~/.local/share/mcp-searxng-bridge-venv/bin/python",
          "~/.local/share/mcp-searxng-bridge/server.py"
        ],
        "environment": {
          "SEARXNG_URL": "<private-searxng-url>"
        }
      }
    }
  },
  "experimental": {
    "subagent_depth": 1
  }
}
```

The global instructions at `~/.config/opencode/AGENTS.md` contain only
reusable engineering rules: role/model policy, delegation/assignment contract,
builder/researcher/reviewer boundaries, manual frontier escalation with
handoff, no silent substitution, safety and reporting. They contain no EDH
objectives, datasets, schemas, paths, terminology, publication rules or domain
logic.

## Role definitions

| Role | Mode | Configured model | Effective execution metadata |
|---|---|---|---|
| `orchestrator` | primary | `ollama-cloud/deepseek-v4.1-flash:1214#max` | provider `ollama-cloud`, model `deepseek-v4.1-flash:1214`, variant `max`; manual override verified |
| `builder` | subagent | `ollama-cloud/deepseek-v4.1-flash:1214#max` | provider `ollama-cloud`, model `deepseek-v4.1-flash:1214`, variant `max` |
| `researcher` | subagent | `ollama-cloud/deepseek-v4.1-flash:1214#max` | provider `ollama-cloud`, model `deepseek-v4.1-flash:1214`, variant `max` |
| `reviewer` | subagent | `ollama-cloud/mimo-v2.6-pro` | provider `ollama-cloud`, model `mimo-v2.6-pro`, resolved variant `default` |

`reviewer` is a different model family (`mimo-pro`) from `builder`
(`deepseek-flash`). The current catalog for `mimo-v2.6-pro` exposes reasoning
as a toggle and reports an empty `variants` list, so no `#variant` is invented
or configured; the model runs in its default (reasoning-enabled) mode, which is
the maximum available reasoning setting in this catalog. No silent substitution
or automatic frontier escalation is configured.

### Effective permissions

- Global base restrictions (all four roles): no `execute` (Code Mode), no
  `external_directory` access, no recursive `subagent` spawning by default,
  no edits to `.opencode/*`, `*opencode.json*`, `.env` or `.env.*` (except
  `.env.example`), and no shell publication/destructive patterns (`git push`,
  `git reset --hard`, `git clean`, `sudo`, `rm -rf` root/home/parent paths,
  `gh`, package/docker publish/upload commands). `experimental.subagent_depth`
  is `1` as an additional recursion bound.
- `orchestrator` may launch only `builder`, `researcher` and `reviewer` via
  native `subagent` permissions; it has normal project edit/shell access
  subject to the shared restrictions.
- `builder` is general-purpose within its assignment and project worktree; it
  has normal edit/shell access subject to the shared restrictions, cannot
  launch subagents and cannot ask interactive questions.
- `researcher` denies `edit`, `shell`, `subagent`, `question` and
  `generate_image`; it may use read/search/web/skill tools only.
- `reviewer` denies `edit`, `subagent`, `question`, `generate_image` and all
  `shell` commands except read-only `git status`, `git diff`, `git log`,
  `git show` and `git rev-parse`. Project configuration can append narrow
  per-assignment safe read-only test allows after these rules (verified with
  `python3 -B -m unittest *` in the synthetic project).
- EDH project configuration `.opencode/opencode.json` further restricts
  `builder` shell to `git status`, `git diff`, `git rev-parse` and
  `./.venv/bin/python -m pytest *`, and restricts `reviewer` shell to `git
  status` and `git diff`, preserving the retired EDH agents' allowlists. It
  also makes `decisions/*`, pinned input indexes, historical receipts,
  `agent-performance.json`, `verification.json` and `raw/*` read-only for
  agents.

## EDH migration and preserved constraints

- Removed six active project-local definitions:
  `.opencode/agents/edh-acquisition.md`, `edh-backend.md`, `edh-data.md`,
  `edh-frontend.md`, `edh-reviewer.md` and `edh-testing.md`. No local agent was
  retained: the old security boundary is reproduced by the global role
  permissions plus `.opencode/opencode.json`.
- Backups remain only outside discovery at the backup path above.
- `AGENTS.md` now names the four global roles and keeps the former six domain
  boundaries as explicit project-local restrictions: acquisition/archive
  operator control, structural/Parquet/geometry provenance and deterministic
  builds, allowlisted read-only query/release-serving boundaries, frontend
  contracts/withheld-field rules, fixture-based testing, independent review,
  pending methodology decisions, licensing/publication restrictions, protected
  records and no recursive delegation.
- `docs/ws3/README.md`, `docs/ws3/implementation-status.md` and
  `docs/ws3/backlog.yaml` were updated to remove obsolete role/model routing;
  `delegation_policy` and package `delegation` values now use `builder` and the
  four global roles. Historical `agent-performance.json` and
  `implementation-receipt.json` records were preserved as historical evidence,
  not rewritten.

## Verification performed

- `opencode --version` returned `opencode v2.4.2`.
- `opencode debug agents` in an unrelated `/tmp` project listed all four global
  roles and no `edh-*` agents. `opencode debug agents` in EDH after
  `opencode reload` listed the four roles and no obsolete `edh-*` agents.
- `opencode debug config` loaded the global config and
  `.opencode/opencode.json`; effective shell/edit rules matched the intended
  project narrowings.
- Synthetic bounded workflow in `<tmp>/synthetic-verify-20261229`
  (unrelated git project with a seeded defect in `src/calc.py`):
  - Project `AGENTS.md` marker `SYNTH_PROJECT_RULE_OK` appeared in the final
    responses of the roles that ran, confirming project instructions were
    effective.
  - Orchestrator session `<redacted-session>` delegated to
    researcher `<redacted-session>`, two parallel builders
    `<redacted-session>` and
    `<redacted-session>` (overlapping execution windows), and
    reviewer `<redacted-session>`. All four role sessions succeeded
    with the exact provider/model/variant metadata in the table above.
  - Reviewer ran the project-approved read-only test command
    `python3 -B -m unittest discover -s tests -v` (15 tests passed) and
    reported the seeded confirmed defect: `src/calc.py:5` returns
    `min(value / maximum, 1.0)` without lower-bound clamping, reproducing
    `normalize_score(-5.0, 10.0) == -0.5` instead of `0.0`, with correction and
    missing regression test; it also reported non-blocking concerns. The
    orchestrator verified the diff and left the seeded defect unfixed as
    instructed.
- Manual orchestrator selection: running orchestrator with
  `--model ollama-cloud/glm-5.3-flash#low` produced orchestrator metadata
  `glm-5.3-flash#low` (session `<redacted-session>`), while its
  builder child `<redacted-session>` remained
  `deepseek-v4.1-flash:1214#max`; the builder created only the assigned
  `manual_override.txt` containing `OK`.
- Enforcement attempts:
  - Researcher (`<redacted-session>`): write/edit, shell and
    subagent tools were unavailable under native permissions; no files or
    children created.
  - Reviewer (`<redacted-session>`): no edit/subagent tools; it
    reported policy denial for write/shell attempts and no forbidden files
    existed; the approved read-only unittest command succeeded in the workflow.
  - Builder (`<redacted-session>`): subagent tool unavailable and
    `git push origin main` returned native
    `permission.rejected: Permission denied: shell`.
  - Builder permission test (`<redacted-session>`): edit of
    `.opencode/opencode.json` returned native
    `permission.rejected: Permission denied: edit`; read of `/etc/hostname`
    returned native `permission.rejected: Permission denied: external_directory`;
    both files remained untouched.
- Integrity checks: `cli.json`, `tui.json` and `service.json` SHA-256 hashes
  matched the pre-migration manifest; `mcp.servers.searxng` parsed identically
  to the backup; existing plugin and skill directory names remained intact;
  the backup does not contain `service.json`.
- Not run: EDH Python test suite and CLIs were not rerun because this migration
  changed only configuration and documentation, not EDH code, data or
  publication artifacts.

## Reported synthetic verification costs

Reported model usage from sanitized/real session metadata for the synthetic
checks (not account balances; the operator/lead session cost is not included):

| Session/check | Reported USD |
|---|---:|
| Reviewer smoke | 0.0035236656 |
| Workflow orchestrator | 0.0078531000 |
| Workflow researcher | 0.0017436540 |
| Workflow builder A | 0.0025999020 |
| Workflow builder B | 0.0017911860 |
| Workflow reviewer | 0.0029469360 |
| Manual override orchestrator | 0.0030480500 |
| Manual override builder | 0.0024018960 |
| Enforcement researcher | 0.0018444000 |
| Enforcement reviewer | 0.0057950844 |
| Enforcement builder | 0.0017957940 |
| Configuration/external denial builder | 0.0005660040 |
| **Total** | **0.0359096720** |

By reported model: `deepseek-v4.1-flash:1214#max` USD 0.020595936;
`mimo-v2.6-pro` USD 0.012265686; `glm-5.3-flash#low` USD 0.00304805.

## Limitations and reuse

The global setup is portable to unrelated projects by placing project-specific
constraints in that repository's `AGENTS.md` and, when needed, narrow native
permission overrides in `.opencode/opencode.json`. Reviewer safe test commands
require an explicit narrow project/assignment allow rule; the baseline grants
only read-only Git inspection. MiMo has no selectable reasoning-effort variant
in the current catalog, so its default reasoning mode is the maximum available
without inventing a variant. Cost figures cover only the synthetic checks
above; lead-model usage and credit balances are unknown.
