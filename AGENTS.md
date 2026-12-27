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
