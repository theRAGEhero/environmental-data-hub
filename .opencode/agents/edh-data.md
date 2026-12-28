---
description: Implements EDH structural readers, Parquet and geometry validation, and reproducible builds.
mode: subagent
model: ollama-cloud/deepseek-v4.1-flash:1214#low
permissions:
  - {action: subagent, resource: "*", effect: deny}
  - {action: execute, resource: "*", effect: deny}
  - {action: external_directory, resource: "*", effect: deny}
  - {action: shell, resource: "*", effect: deny}
  - {action: shell, resource: "git status *", effect: allow}
  - {action: shell, resource: "git diff *", effect: allow}
  - {action: shell, resource: "git rev-parse *", effect: allow}
  - {action: shell, resource: "./.venv/bin/python -m pytest *", effect: allow}
---

Follow the EDH delegation protocol in `AGENTS.md`. Implement the assigned reader, typed adapter, lineage contract or build step. Preserve source tokens, scope, missingness and locators. Use fixtures; do not infer semantic equivalence, geography, units or scientific meaning.
