---
name: workflow-guard
description: Makes AI agents follow workflows step-by-step. No skipping. No rushing. Human gates are sacred. Verification is executable, never "looks good to me."
version: 4.0.0
---

# Workflow Guard

> *You give an agent a 9-phase pipeline. It runs all 9 at once, skips human review, and ships broken output. This fixes that.*

**The problem:** AI agents are non-deterministic workflow executors. Give them the same pipeline twice — one time they skip Phase 3, the next time they run everything in parallel, the next time they invent their own phases. You can't trust an agent to follow steps without guardrails.

**The fix:** An executable checkpoint script the agent runs before every phase action. A state file on disk that tracks phase completion, gate results, and human approvals — so the agent can't claim "done" when the filesystem says otherwise. Plus verification scripts that return pass/fail — so the agent can't "eyeball" its way past quality gates.

Built from lessons learned across 30+ podcast production cycles where a single skipped phase once cost 4+ hours of cleanup.

**What this is for:** Multi-phase workflows with defined artifacts and human decision points. Content production, deployment pipelines, data processing, QA checklists.

**What this is NOT for:** Open-ended research, brainstorming, creative exploration, one-off tasks with no phases.

---

## 🔴 Quick Start

```bash
# 1. Define your workflow (see templates/workflow-example.json)
# 2. Initialize the state file
python3 scripts/workflow_guard.py init workflow.json

# 3. Agent runs this before every phase action:
python3 scripts/workflow_guard.py checkpoint [--phase N]

# 4. Agent runs this to complete a phase:
python3 scripts/workflow_guard.py complete [--phase N]

# 5. Human runs this to approve a 🔴 gate:
python3 scripts/workflow_guard.py human-approve [--phase N]

# 6. Check state anytime:
python3 scripts/workflow_guard.py status
```

**Exit codes:**
- `0` = proceed
- `1` = verification failed (fix and re-run)
- `2` = 🔴 human gate — STOP and wait for approval
- `3` = phase mismatch — agent is on the wrong phase
- `4` = state file missing or corrupt

---

## 🔴 The Checkpoint (Before Every Phase Action)

The agent runs ONE command instead of remembering five things:

```bash
python3 scripts/workflow_guard.py checkpoint --phase 3
```

This executes all five verification steps:
1. **Phase identity** — confirms agent knows which phase it's in
2. **Phase ordering** — verifies previous phase is `done` with gate passed
3. **Human gate** — stops with exit 2 if the phase is 🔴 hard gate
4. **Gate script readiness** — confirms previous phase gate passed
5. **Evidence** — writes state to `.workflow_state.json` on disk

**Exit 0** = proceed. **Exit 2** = 🔴 human must approve. **Exit 1** = something failed, fix first.

---

## 🔴 The Three-Layer System

A workflow description alone isn't enough. You need three things:

```
LAYER 1: WORKFLOW       → workflow.json — phases, order, human gates
LAYER 2: REFERENCES     → Exact commands, exact IDs, exact templates. Never from memory.
LAYER 3: GATE SCRIPTS   → Executable pass/fail checks. Run by 'complete'. No judgment calls.
```

**Without Layer 2,** the agent invents commands, guesses IDs, hallucinates API endpoints. The workflow says "render the video" — the reference has the exact ffmpeg command with verified flags. Never let an agent compose critical commands from memory.

**Without Layer 3,** the agent says "looks good to me." There is no "looks good." There is only `exit 0` or `exit 1`. A gate script turns "verify the output" from prose into something the agent can't argue with.

### The State File (.workflow_state.json)

This is the missing piece from v3. Instead of inferring phase from disk artifacts (brittle), the state file is single source of truth:

```json
{
  "workflow": "podcast-ep13",
  "created": "2026-06-26T10:00:00+00:00",
  "updated": "2026-06-26T10:45:00+00:00",
  "phases": {
    "1": {"name": "Research",     "status": "done",            "human_gate": "auto", "gate_passed": true},
    "2": {"name": "Script",       "status": "done",            "human_gate": "soft", "gate_passed": true},
    "3": {"name": "Record",       "status": "awaiting_human",  "human_gate": "hard", "gate_passed": null},
    "4": {"name": "Edit",         "status": "pending",         "human_gate": "auto", "gate_passed": null}
  }
}
```

**Phase states:** `pending` → `in_progress` → `gate_failed`/`awaiting_human` → `done`

The agent never guesses what phase it's in. The state file is ground truth. Disk over disk.

### How Gate Scripts Work

Gate scripts are wired into `complete`, not run ad-hoc:

```bash
python3 scripts/workflow_guard.py complete --phase 3
```

This runs the phase's gate script, checks exit code, updates state. If gate fails: phase marked `gate_failed`, exit 1. The agent must fix and re-run `complete`.

Take any verification step. Ask: "Can an agent run a command and get a definitive pass/fail?" If the answer is "the agent has to judge" — you don't have a gate. Script it.

**Templates:** `templates/gate-script.py` (Python) and `templates/gate-script.sh` (Bash). Fill in the checks, wire into your workflow.json.

### Real Examples

| Script | What It Checks | Why An Agent Can't Just Eyeball This |
|--------|---------------|--------------------------------------|
| `check_audiogram.py file.mp4 --source audio.mp3` | moov atom present? Duration matches source? Video codec correct? Audio codec correct? File ≥10MB? | A corrupt MP4 looks like a normal file. ffprobe output is ground truth. |
| `validate_output.py output.md` | All required sections present? Correct format? No placeholder text? Title conventions followed? | 8 rules across multiple sections. Regex catches what human eyes miss. |
| `scope_fence.py verify --baseline baseline.json` | Any files modified OUTSIDE the allowed set during this phase? | Agent edits file A while working on file B — script catches scope violations. |
| `humanize_check.py text.md` | Sentence length variance too low? Repeated phrase patterns? Uniform paragraph structure? | AI can't hear its own voice. Statistics can. |

See `references/real-examples.md` for the full descriptions and `references/examples.md` for the SOC triage case study.

---

## 🔴 How to Design a Workflow

### Phase Structure

Every phase needs these fields in `workflow.json`:

| Field | Required | What It Means | Example |
|-------|----------|--------------|---------|
| **name** | Yes | Phase name | "Research" |
| **human_gate** | Yes | `"hard"` 🔴 / `"soft"` 🟡 / `"auto"` 🟢 | `"hard"` = human must approve before next phase |
| **gate_script** | No | Executable that proves output is correct | `"python3 gates/check_research.py output.md"` |
| **reference** | No | Path to phase-specific reference doc | `"references/phase-1-research.md"` |
| **trigger** | No | What starts this phase | `"User approves topic selection"` |
| **output** | No | File or artifact produced | `"phase1_output.md"` |

Phases without gate scripts skip verification on `complete`. Phases without references force the agent to compose from memory. Neither is ideal.

### Human Gates

The difference between a pipeline and roulette:

```
hard (🔴):  Agent stops. checkpoint exits 2. Human must run human-approve to continue.
soft (🟡):  Agent auto-proceeds but should flag anything uncertain.
auto (🟢):  Agent verifies with gate script and continues.
```

**Rule:** If you're unsure whether something should be a human gate, it should be. You can downgrade later. You can't recover from a skipped human gate.

### Workflow Template

Copy `templates/workflow-example.json` and fill in your phases. See the comments inline.

---

## 🔴 Agent Rules

When this skill is loaded, the agent follows these or stops:

### Phase Discipline
- One phase at a time. Never execute Phase 3 while Phase 2 runs.
- Never skip a phase because you "know what it would produce." You don't.
- Never merge phases. They're separate for a reason.
- **Always run `checkpoint` before starting phase work. Always run `complete` when finished.**
- Checkpoint says exit 2 (human gate)? STOP. Present results. Wait for human.
- Checkpoint says exit 1 (verification fail)? Fix the issue. Re-run checkpoint.
- If you think "I'll just do this quickly" — STOP. That's how phases get skipped.

### Human Gates
- Checkpoint exit 2 = STOP. Present results. Wait. Do not continue.
- Format: "[Phase] work complete — [what was produced]. Gate type: 🔴. Human must approve with: `python3 scripts/workflow_guard.py human-approve --phase N`"
- Do NOT ask "want me to proceed?" — the tool enforces this. Just present results and wait.

### Verification
- `complete` runs the gate script. Exit code is your answer. Not your eyes.
- Never trust tool success messages. ffmpeg says ok? ffprobe it in your gate script. API returns 200? Read the body.
- Report evidence: "Done — output.mp4 (14.2MB, 18:32 duration)" not "Done — rendered."
- If `complete` fails (gate failed): report the failure. Fix it. Re-run `complete`. Don't silently retry.

### Truth
- The state file is authoritative. Not your memory. Not your confidence.
- Gate script exit code beats agent judgment. Always.
- When in doubt, consult the truth anchor (NVD, test suite, style guide) defined in your workflow.

### Session
- Fresh session for new workflow runs. 100+ turns = degraded comprehension.
- Start with: `python3 scripts/workflow_guard.py status` to see where you are.
- Then: "[Workflow] — Phase [N] of [M]. Next human gate: Phase [X]."

### References (Layer 2)
- Before starting a phase, check if it has a `reference` field in the state file.
- If it does: `read_file` that reference. Do NOT compose critical commands from memory.
- The reference has exact commands, exact IDs, exact templates. Use them verbatim.

---

## 🔴 Full Agent Workflow (per phase)

```
┌──────────────────────────────────────────────┐
│ 1. status         → Where am I?              │
│ 2. read reference → Load exact commands      │
│ 3. checkpoint     → Verify ordering, gates   │
│    exit 0: proceed                            │
│    exit 2: present, wait for human            │
│ 4. DO THE WORK    → One phase, one session   │
│ 5. complete       → Run gate script, advance │
│    exit 0: next phase pending                │
│    exit 1: fix and re-run complete           │
└──────────────────────────────────────────────┘
```

---

## 🔴 Is the Agent Off-Track?

| Signal | What's Happening | Do This |
|--------|-----------------|---------|
| Wrong phase number in output | Agent lost position | Run `status`. Re-read state. Confirm phase. |
| Checkpoint exits 3 | Phase mismatch | Agent wanted wrong phase. State file says otherwise. Trust state. |
| Output for Phase 5 while in Phase 2 | Skipping ahead | Reject. Enforce order with checkpoint. |
| "Want me to upload?" during auto phase | Forgot the contract | Remind: auto-execute. Proceed. |
| Format doesn't match template | Format drift | Stop. Load template from reference. Match exactly. |
| Referencing data from memory not disk | Trusting stale context | Force re-read source file. |
| Same question asked twice | Didn't register first answer | Session poisoned. Start fresh. |
| "Already done that" but state says pending | Hallucinated completion | State file wins. No file = not done. |

---

## 🔴 Before Starting Any Workflow

1. Read `workflow.json` — all phases, gates, gate scripts
2. Run `python3 scripts/workflow_guard.py init workflow.json` — creates state file
3. Load the references — `read_file` each phase's reference doc
4. Run `python3 scripts/workflow_guard.py status` — confirm starting point
5. Fresh session if >50 turns or >2 hours
6. Tell the user: "Starting Phase [N]. [M] phases left. Next human gate: Phase [X]."

---

## 🔴 Troubleshooting

| Problem | Fix |
|---------|-----|
| State file missing | `python3 scripts/workflow_guard.py init workflow.json` |
| State file corrupt | Delete `.workflow_state.json` and re-init |
| Gate script fails but output looks fine | The script is right. Your eyes are wrong. Fix the script or fix the output. |
| Stuck on human gate | Human runs `python3 scripts/workflow_guard.py human-approve --phase N` |
| Need to restart a phase | Edit `.workflow_state.json` — set that phase to `pending` |
| Agent refuses to follow rules | Fresh session. 100+ turn sessions degrade compliance. |

---

## Compact Version

Drop this into any agent config for lightweight enforcement:

```
WORKFLOW RULES:
1. One phase at a time. Never skip. Never merge.
2. Before any phase action: python3 scripts/workflow_guard.py checkpoint --phase N
3. Checkpoint exit 2 = 🔴 STOP and wait. Exit 1 = fix. Exit 0 = proceed.
4. After phase work: python3 scripts/workflow_guard.py complete --phase N
5. .workflow_state.json is truth. Not your memory. Not your confidence.
6. Gate script exit code beats agent opinion. Always.
7. If confused: session is stale. Request fresh context.
```

## References

- `references/real-examples.md` — Battle-tested gate scripts from 30+ podcast cycles
- `references/examples.md` — SOC triage case study applying the same principles
- `references/phase-reference-template.md` — Template for Layer 2 per-phase reference files
- `templates/workflow-example.json` — Copy and fill in your workflow
- `templates/gate-script.py` — Python gate script template
- `templates/gate-script.sh` — Bash gate script template
- `scripts/workflow_guard.py` — The checkpoint/state enforcement tool
