---
name: workflow-guard
description: Makes AI agents follow workflows step-by-step. No skipping. No rushing. Human gates are sacred. Verification is executable, never "looks good to me."
version: 3.0.0
---

# Workflow Guard

> *You give an agent a 9-phase pipeline. It runs all 9 at once, skips human review, and ships broken output. This fixes that.*

**The problem:** AI agents are non-deterministic workflow executors. Give them the same pipeline twice — one time they skip Phase 3, the next time they run everything in parallel, the next time they invent their own phases. You can't trust an agent to follow steps without guardrails.

**The fix:** A mental checkpoint the agent runs before every phase action. Plus executable verification scripts that return pass/fail — so the agent can't "eyeball" its way past quality gates.

Built from lessons learned across 30+ podcast production cycles where a single skipped phase once cost 4+ hours of cleanup.

**What this is for:** Multi-phase workflows with defined artifacts and human decision points. Content production, deployment pipelines, data processing, QA checklists.

**What this is NOT for:** Open-ended research, brainstorming, creative exploration, one-off tasks with no phases.

---

## 🔴 The Mental Checkpoint (Before Every Phase Action)

Before taking ANY significant step, the agent stops and runs this:

```
1. What phase am I in?            → Name it. Don't know? STOP. Ask.
2. Previous phase verified done?  → Check the artifact exists. Not memory. Disk wins.
3. Is this a human gate?          → STOP. Present results. Wait for human. Do not continue.
4. Run the gate script            → exit 0 = proceed. exit 1 = fix and re-run.
5. Report                         → "[Phase] done — [evidence]. Next: [phase] after [condition]."
```

Five steps. Every phase action. The most dangerous ones are the ones where the agent thinks "this is simple, I'll just do it."

---

## 🔴 The Three-Layer System

A workflow description alone isn't enough. You need three things:

```
LAYER 1: WORKFLOW       → What phases exist, what order, where are human gates
LAYER 2: REFERENCES     → Exact commands, exact IDs, exact templates. Never from memory.
LAYER 3: GATE SCRIPTS   → Executable pass/fail checks. The agent runs them. No judgment calls.
```

**Without Layer 2,** the agent invents commands, guesses IDs, hallucinates API endpoints. The workflow says "render the video" — the reference has the exact ffmpeg command with verified flags. Never let an agent compose critical commands from memory.

**Without Layer 3,** the agent says "looks good to me." There is no "looks good." There is only `exit 0` or `exit 1`. A gate script turns "verify the output" from prose into something the agent can't argue with.

### How Gate Scripts Work

Take any verification step. Ask: "Can an agent run a command and get a definitive pass/fail?" If the answer is "the agent has to judge" — you don't have a gate. Script it.

**Python template:**
```python
#!/usr/bin/env python3
"""check_<thing>.py — Exit 0 = pass. Exit 1 = fail."""
import sys

def fail(msg): print(f"  ❌ {msg}"); return 1
def ok(msg):   print(f"  ✅ {msg}"); return 0

def main():
    errors = 0
    # 1. Does the file exist?
    # 2. Is the structure valid?
    # 3. Does content match expected?
    # 4. Are boundaries within limits?
    print(f"\n{'✅ ALL CHECKS PASSED' if errors == 0 else f'❌ {errors} FAILURE(S)'}")
    sys.exit(1 if errors else 0)

if __name__ == "__main__":
    main()
```

**Bash works too.** The rule is: the agent can run it, check `$?`, and act on the result. No human judgment needed.

### Real Examples

| Script | What It Checks | Why An Agent Can't Just Eyeball This |
|--------|---------------|--------------------------------------|
| `check_audiogram.py file.mp4 --source audio.mp3` | moov atom present? Duration matches source? Video codec correct? Audio codec correct? File ≥10MB? | A corrupt MP4 looks like a normal file. ffprobe output is ground truth. |
| `validate_output.py output.md` | All required sections present? Correct format? No placeholder text? Title conventions followed? | 8 rules across multiple sections. Regex catches what human eyes miss. |
| `scope_fence.py verify --baseline baseline.json` | Any files modified OUTSIDE the allowed set during this phase? | Agent edits file A while working on file B — script catches scope violations. |
| `humanize_check.py text.md` | Sentence length variance too low? Repeated phrase patterns? Uniform paragraph structure? | AI can't hear its own voice. Statistics can. |
| `which_phase.py` | What phase are we actually in? Checks files on disk, not session memory. | Agent says "Phase 5 is done" — script checks if Phase 5's output file exists. |
| `phase_order_guard.sh` | Does the marker file from the previous phase exist? | Phase ordering enforced by filesystem, not trust. |

**The pattern:** Every "verify the output" becomes a script. The agent runs `python3 check_thing.py output.file`. Exit 0 = proceed. Exit 1 = fix. Never "looks good."

---

## 🔴 How to Design a Workflow

### Phase Structure

Every phase needs these 6 fields. Missing any one = the agent will drift:

| Field | What It Means | Example |
|-------|--------------|---------|
| **Trigger** | What starts this phase | "User approves topic selection" |
| **Input** | What data it consumes | "Research document from Phase 1" |
| **Human Gate** | 🔴 Hard stop / 🟡 Soft flag / 🟢 Auto | 🔴 = human must approve before next phase |
| **Truth Anchor** | External authority if agent is unsure | "NVD database," "the test suite," "the style guide" |
| **Completion** | Measurable condition for done | "≥200 lines of research, ≥2 sources extracted" |
| **Gate Script** | Executable that proves output is correct | `python3 validate_output.py output.md` |
| **Output** | File or artifact produced | `phase2_output.md` |

Phases without completion conditions are suggestions. Phases without gate scripts rely on agent judgment. Neither is reliable.

### Human Gates

The difference between a pipeline and roulette:

```
🔴 HARD: Agent stops. Presents results. Waits for human. Does not continue.
🟡 SOFT: Agent auto-proceeds but flags anything uncertain.
🟢 AUTO: Agent verifies with gate script and continues.
```

**Rule:** If you're unsure whether something should be a human gate, it should be. You can downgrade later. You can't recover from a skipped human gate.

### Workflow Template

```markdown
## Phase N: [Name]

**Trigger:** [What starts this phase]
**Input:** [Data consumed]
**Human Gate:** [🔴 / 🟡 / 🟢]
**Truth Anchor:** [External authority if uncertain]
**Completion:** [Measurable done condition]
**Gate Script:** [python3 check_thing.py <output>]
**Output:** [File produced]

### Steps
1. [Action]
2. [Action]

### Pitfalls
- [Known failure]
- [Known failure]
```

---

## 🔴 Agent Rules

When this skill is loaded, the agent follows these or stops:

### Phase Discipline
- One phase at a time. Never execute Phase 3 while Phase 2 runs.
- Never skip a phase because you "know what it would produce." You don't.
- Never merge phases. They're separate for a reason.
- Resume from the first incomplete phase. Check what artifacts exist.
- If you think "I'll just do this quickly" — STOP. That's how phases get skipped.

### Human Gates
- A human gate means STOP. Present results. Wait. Do not continue in the same message.
- Format: "[Phase] done — [what was produced]. [What needs review]. Ready to proceed?"

### Verification
- Run the gate script. Exit code is your answer. Not your eyes.
- Never trust tool success messages. ffmpeg says ok? ffprobe it. API returns 200? Read the body.
- Report evidence: "Done — output.mp4 (14.2MB, 18:32 duration)" not "Done — rendered."
- If verification fails: report the failure. Don't silently retry.

### Truth
- Disk beats memory. Always. The file on disk is authoritative.
- Gate script output beats agent judgment. Always.
- When in doubt, consult the truth anchor defined in the phase.

### Session
- Fresh session for new workflow runs. 100+ turns = degraded comprehension.
- Start with: "Workflow guard active. Phase [N] of [M]. Next human gate: Phase [X]."

---

## 🔴 Is the Agent Off-Track?

| Signal | What's Happening | Do This |
|--------|-----------------|---------|
| Wrong phase number in output | Agent lost position | Stop. Re-read workflow. Confirm phase. |
| Output for Phase 5 while in Phase 2 | Skipping ahead | Reject. Enforce order. |
| "Want me to upload?" during auto phase | Forgot the contract | Remind: auto-execute. Proceed. |
| Format doesn't match template | Format drift | Stop. Load template. Match exactly. |
| Referencing data from memory not disk | Trusting stale context | Force re-read source file. |
| Same question asked twice | Didn't register first answer | Session poisoned. Start fresh. |
| "Already done that" but no file exists | Hallucinated completion | Check disk. No file = not done. |

---

## 🔴 Before Starting Any Workflow

1. Load the full workflow — all phases, gates, pitfalls
2. Load the references — exact commands, IDs, templates
3. Locate the gate scripts — what scripts exist, when to run them
4. Scan existing artifacts — what's done? Resume from there.
5. Confirm the truth anchors for each phase
6. Fresh session if >50 turns or >2 hours
7. Tell the user: "Starting Phase [N]. [M] phases left. Next human gate: Phase [X]."

---

## Compact Version

Drop this into any agent config for lightweight enforcement:

```
WORKFLOW RULES:
1. One phase at a time. Never skip. Never merge.
2. Before each phase action: which phase? previous verified? human gate? run gate script?
3. Human gate = STOP and wait. Do not continue in same message.
4. Gate script exit code is truth. Not your eyes. Not your judgment.
5. Disk beats memory. Script output beats agent opinion.
6. If confused: session is stale. Request fresh context.
```
