# Workflow Guard

**Makes AI agents follow workflows step-by-step. No skipping. No rushing. Human gates are sacred. Verification is executable — never "looks good to me."**

## The Problem

You give an AI agent a multi-phase pipeline. Same prompt, same workflow — sometimes it skips Phase 3, sometimes it runs everything at once, sometimes it invents its own phases. You can't trust an agent to follow steps without guardrails.

## The Fix

A mental checkpoint the agent runs before every phase action. Plus executable verification scripts that return pass/fail — so the agent can't "eyeball" its way past quality gates.

```
1. What phase am I in?            → Name it. Don't know? STOP. Ask.
2. Previous phase verified done?  → Check the artifact exists. Not memory. Disk wins.
3. Is this a human gate?          → STOP. Present results. Wait.
4. Run the gate script            → exit 0 = proceed. exit 1 = fix.
5. Report                         → "[Phase] done — [evidence]."
```

## The Three Layers

A workflow description alone isn't enough:

| Layer | What | Why |
|-------|------|-----|
| **Workflow** | Phases, order, human gates | The agent needs to know WHAT to do |
| **References** | Exact commands, IDs, templates | The agent invents things from memory. Don't let it. |
| **Gate Scripts** | Executable pass/fail checks | "Looks good" is not verification. `exit 0` is. |

## What It's For

Multi-phase workflows with defined artifacts and human decision points. Content production, deployment pipelines, data processing, QA checklists.

**Not for:** open-ended research, brainstorming, creative exploration, one-off tasks.

## Files

- **[SKILL.md](SKILL.md)** — Full Hermes agent skill. Load into any Hermes instance.
- **[COMPACT.md](COMPACT.md)** — Drop-in rules for any agent config (AGENTS.md, .cursorrules, etc.)

## Install (Hermes Agent)

```bash
hermes plugins install <repo-url> --enable
```

Or copy `SKILL.md` to your skills directory.

## Built From

Lessons learned across 30+ production cycles of a multi-phase podcast pipeline where a single skipped phase once cost 4+ hours of cleanup. Every rule in this skill is a scar from a real failure.
