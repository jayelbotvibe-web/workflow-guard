# Workflow Guard

**Makes AI agents follow workflows step-by-step. No skipping. No rushing. Human gates are sacred. Verification is executable — never "looks good to me."**

## The Problem

You give an AI agent a multi-phase pipeline. Same prompt, same workflow — sometimes it skips Phase 3, sometimes it runs everything at once, sometimes it invents its own phases. You can't trust an agent to follow steps without guardrails.

## The Fix

An executable checkpoint script + state file that enforces phase order, runs gate scripts, and blocks on human gates. The agent runs one command instead of remembering five things.

```bash
python3 scripts/workflow_guard.py checkpoint --phase 3
# exit 0 = proceed, exit 1 = fix, exit 2 = STOP (human gate), exit 3 = wrong phase
```

## The Three Layers

A workflow description alone isn't enough:

| Layer | What | Why |
|-------|------|-----|
| **Workflow** | `workflow.json` — phases, order, human gates | The agent needs to know WHAT to do |
| **References** | Exact commands, IDs, templates | The agent invents things from memory. Don't let it. |
| **Gate Scripts** | Executable pass/fail checks | "Looks good" is not verification. `exit 0` is. |

Plus the **state file** (`.workflow_state.json`) — single source of truth for phase completion, gate results, and human approvals. Disk over memory. Always.

## Quick Start

```bash
# Define your workflow
cp templates/workflow-example.json my-workflow.json
# Edit my-workflow.json with your phases

# Initialize
python3 scripts/workflow_guard.py init my-workflow.json

# Agent workflow per phase:
python3 scripts/workflow_guard.py status          # Where am I?
python3 scripts/workflow_guard.py checkpoint --phase 1  # Verify ordering + gates
# ... do the work ...
python3 scripts/workflow_guard.py complete --phase 1     # Run gate script, advance

# Human approves a 🔴 gate:
python3 scripts/workflow_guard.py human-approve --phase 3
```

## What It's For

Multi-phase workflows with defined artifacts and human decision points. Content production, deployment pipelines, data processing, QA checklists.

**Not for:** open-ended research, brainstorming, creative exploration, one-off tasks.

## Files

- **[SKILL.md](SKILL.md)** — Full Hermes agent skill. Load into any Hermes instance.
- **[COMPACT.md](COMPACT.md)** — Drop-in rules for any agent config (AGENTS.md, .cursorrules, etc.)
- **[scripts/workflow_guard.py](scripts/workflow_guard.py)** — The checkpoint/state enforcement tool
- **[templates/](templates/)** — Workflow definition + gate script templates
- **[references/](references/)** — Real examples, case studies, reference template

## Install (Hermes Agent)

```bash
hermes plugins install https://github.com/jayelbotvibe-web/workflow-guard --enable
```

Or copy `SKILL.md` to your skills directory and `scripts/workflow_guard.py` to your project.

## Built From

Lessons learned across 30+ production cycles of a multi-phase podcast pipeline where a single skipped phase once cost 4+ hours of cleanup. Every rule in this skill is a scar from a real failure.

## Version History

- **v4.0.0** — Added executable checkpoint script + state file. Replaced mental ritual with concrete tool invocation.
- **v3.0.0** — Three-layer system: workflow, references, gate scripts.
