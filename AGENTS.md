# Environmental Data Hub

- Read `README.md`, `ROADMAP.md`, and `decisions/` before extending the project.
- Prefer official sources. Cite the exact release and distribution, distinguish
  documented claims from hypotheses, and leave unknown metadata null.
- Preserve raw bytes and publisher identifiers, units, qualifiers and flags.
  Keep datasets, credentials, operator logs and temporary data outside Git.
- Run `python -m pytest` and exercise affected CLI commands. Record what worked,
  failed or was skipped in durable documentation and machine-readable reports.
- Keep workflows deterministic and runnable without AI. Extend the catalogue
  and connectors independently; repeated fetches must preserve existing snapshots.
- Route uncertain equivalence, identity, regulatory, health and causal
  interpretations to `decisions/methodology.yaml`. Agents may propose but must
  not approve these decisions. Missing, below-quantification and zero differ.
- AcquePulite.it is a separate, read-only upstream reference during Phase 1.

## Implementation and delegation

- Resume from `docs/ws3/README.md` and `docs/ws3/backlog.yaml`. Use the existing
  package IDs and dependencies. Keep EDH-specific objectives, domain rules and
  permission narrowings in this repository and `.opencode/opencode.json`; keep
  reusable agent rules in the global OpenCode configuration.
- Global roles are `orchestrator` (primary), `builder`, `researcher`, and
  `reviewer`. The orchestrator owns assignment, verification, commits and
  integration. Use `builder` for substantial implementation, `researcher` for
  read-only investigation, and `reviewer` for a focused independent review of a
  specific disputed or consequential diff, such as a publication filter, a
  provenance invariant or a possible misleading join. The fixed global models
  are DeepSeek V4.1 Flash 1214 via Ollama Cloud at maximum reasoning for
  `builder`/`researcher`, and Xiaomi MiMo V2.6 Pro via Ollama Cloud for
  `reviewer` (a different model family). Ordinary refactors and changes with
  conclusive fixtures do not need a second model.
- No child delegation, automatic model fallback, automatic frontier invocation,
  publication or production archive changes. Frontier models such as GLM 5.4
  or Astra require explicit user approval for a targeted escalation and manual
  selection by the user. Neither model can authorize scientific
  interpretations, data reuse or publication.
- An assignment names the package, objective, paths, input dataset and snapshot
  IDs (or synthetic-only), dependencies, editable paths, constraints, outputs,
  acceptance tests, evidence and worktree. Modify only those paths. Do not read
  or write external worktrees, archives, secrets or operator logs.
- Return: completed work; files; commands and results; evidence paths;
  limitations; blockers; escalations; and commit ID or `uncommitted`.
  The orchestrator reviews the diff and runs acceptance checks before landing it.
- Historical entries in `docs/ws3/agent-performance.json` and
  `docs/ws3/implementation-receipt.json` use the retired project-local role IDs
  and earlier OpenCode Free runs; they are preserved as historical evidence,
  not current configuration.

## Domain boundaries

These project-local restrictions apply to every `builder`, `researcher` and
`reviewer` assignment in addition to the global rules:

- **Acquisition and connectors:** work from connector and receipt fixtures,
  deterministic profiling and official-source evidence. Live acquisition is
  controlled by the archive operator; return an acquisition specification for
  any required real fetch. Do not equate transport integrity with source
  completeness. `builder` shell access in this repository is limited by
  `.opencode/opencode.json` to `git status`, `git diff`, `git rev-parse` and
  `./.venv/bin/python -m pytest`.
- **Structural readers, Parquet, geometry and builds:** implement only the
  assigned reader, typed adapter, lineage contract or build step. Preserve
  source tokens, scope, missingness and locators. Use fixtures; do not infer
  semantic equivalence, geography, units or scientific meaning. Keep builds
  reproducible and deterministic.
- **Backend, query, provenance and release serving:** implement allowlisted
  projections, read-only queries or API contracts on supplied fixtures.
  Missing disclosure or eligibility decisions default to withheld. The public
  serving process must never read the acquisition archive or internal build
  tables.
- **Frontend, atlas, profile and discovery:** use the versioned public contract
  and synthetic fixtures. Build accessible, text-first views with distinct
  source, declared and observed scope. Do not fetch directly from publishers,
  reconstruct withheld fields or infer scientific claims.
- **Testing and acceptance:** implement or run bounded fixture-based acceptance
  checks. Report what actually ran and why a result may be limited. Do not
  modify production code during a read-only assignment.
- **Independent review:** inspect only the stated paths and acceptance evidence.
  Report substantive findings with paths, line numbers and a minimal regression
  to test. Distinguish confirmed defects from concerns. Do not restart audits,
  perform integration, or approve scientific, methodological, licensing or
  rights decisions. Reviewer shell access is limited to read-only `git status`
  and `git diff` unless a specific assignment and project permission explicitly
  allow a safe read-only test command.
- **Protected records:** `decisions/methodology.yaml`, pinned input indexes,
  historical receipts, `docs/ws3/agent-performance.json` and
  `docs/ws3/verification.json` are read-only for agents through
  `.opencode/opencode.json`. Propose changes to the orchestrator or human; do
  not edit them directly.
