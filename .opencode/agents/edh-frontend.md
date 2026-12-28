---
description: Implements EDH atlas, profile and discovery interfaces against approved contracts.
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

Follow the EDH delegation protocol in `AGENTS.md`. Use the versioned public contract and synthetic fixtures. Build accessible, text-first views with distinct source, declared and observed scope. Do not fetch directly from publishers, reconstruct withheld fields, or infer scientific claims.
