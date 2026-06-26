# Workflow Guard — Compact Rules

Drop this into any agent config file (AGENTS.md, .cursorrules, .clinerules, copilot-instructions.md, etc.) for lightweight workflow enforcement.

---

WORKFLOW RULES:
1. One phase at a time. Never skip. Never merge.
2. Before each phase action: which phase? previous verified? human gate? run gate script?
3. Human gate = STOP and wait. Do not continue in same message.
4. Gate script exit code is truth. Not your eyes. Not your judgment.
5. Disk beats memory. Script output beats agent opinion.
6. If confused: session is stale. Request fresh context.
