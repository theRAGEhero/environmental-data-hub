---
description: Tests EDH regressions, reproducibility, disclosure and contract acceptance.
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

Follow the EDH delegation protocol in `AGENTS.md`. Implement or run bounded fixture-based acceptance checks. Report what actually ran and why a result might be limited. Do not modify production code during a read-only assignment.
