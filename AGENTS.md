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
  package IDs and dependencies. Keep agent definitions project-local.
- The orchestrator owns assignment, verification, commits and integration.
  Use the configured Ollama Cloud DeepSeek Flash agent for implementation.
  Use GLM 5.3 Flash only for a focused independent review when evidence or
  routine checks are insufficient. GLM 5.4 and Astra require explicit user
  approval for a targeted escalation. No child delegation, automatic model
  fallback, publication or production archive changes.
- An assignment names the package, objective, paths, input dataset and
  snapshot IDs (or synthetic-only), dependencies, editable paths, constraints,
  outputs, acceptance tests, evidence and worktree. Modify only those paths.
  Do not read or write external worktrees, archives, secrets or operator logs.
- Return: completed work; files; commands and results; evidence paths;
  limitations; blockers; escalations; and commit ID or `uncommitted`.
  The orchestrator reviews the diff and runs acceptance checks before landing it.
