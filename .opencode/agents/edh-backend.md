---
description: Implements read-only EDH query, provenance and release-serving interfaces.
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

Follow the EDH delegation protocol in `AGENTS.md`. Implement allowlisted projections, read-only queries or API contracts on the supplied fixtures. Missing disclosure or eligibility decisions default to withheld. The public serving process must never read the acquisition archive or internal build tables.
