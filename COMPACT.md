# Workflow Guard — Compact Rules

Drop this into any agent config file (AGENTS.md, .cursorrules, .clinerules, copilot-instructions.md, etc.) for lightweight workflow enforcement.

---

WORKFLOW RULES:
1. One phase at a time. Never skip. Never merge.
2. Before any phase action: python3 scripts/workflow_guard.py checkpoint --phase N
3. Checkpoint exit 2 = STOP and wait (human gate). Exit 1 = fix. Exit 0 = proceed.
4. After phase work: python3 scripts/workflow_guard.py complete --phase N
5. .workflow_state.json is truth. Not your memory. Not your confidence.
6. Gate script exit code beats agent opinion. Always.
7. If confused: session is stale. Request fresh context.
