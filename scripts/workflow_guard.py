#!/usr/bin/env python3
"""
workflow_guard.py — Phase enforcement for AI agent workflows.

Commands:
  init <workflow.json>            Create .workflow_state.json from workflow definition
  checkpoint [--phase N]          Run the 5-step pre-phase verification
  complete [--phase N]            Mark phase done (runs gate script, updates state)
  status                          Print current workflow state
  human-approve [--phase N]       Human signals approval for a 🔴 gate
  list-gates                      Show all phases with gate status

Exit codes:
  0 = proceed
  1 = verification failed (fix and re-run checkpoint)
  2 = human gate — STOP and wait for human approval
  3 = phase mismatch — agent is on wrong phase
  4 = state file missing or corrupt

States per phase:
  pending       Not started yet
  in_progress   Agent is working on it
  gate_failed   Gate script failed, needs fix
  awaiting_human  🔴 gate reached, waiting for human
  done          Phase complete, gate passed

State file: .workflow_state.json in working directory.
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path
from datetime import datetime, timezone


STATE_FILE = ".workflow_state.json"

# ── helpers ──────────────────────────────────────────────────────────

def _ts():
    return datetime.now(timezone.utc).isoformat()


def _load_state():
    """Read state file. Returns None if missing/corrupt."""
    try:
        with open(STATE_FILE) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def _save_state(state):
    state["updated"] = _ts()
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)
    print(f"  📝 State saved → {STATE_FILE}")


def _fail(msg):
    print(f"  ❌ {msg}")
    return 1


def _ok(msg):
    print(f"  ✅ {msg}")
    return 0


def _gate_result(state, phase_id):
    """0=pass, 1=fail, None=not run"""
    p = state["phases"].get(str(phase_id), {})
    return p.get("gate_passed")


def _current_phase(state):
    """Find the first non-done phase."""
    for pid in sorted(state["phases"].keys(), key=int):
        p = state["phases"][pid]
        if p["status"] != "done":
            return int(pid)
    return None


def _gate_symbol(gate):
    m = {"hard": "🔴", "soft": "🟡", "auto": "🟢"}
    return m.get(gate, "🟢")


# ── init ─────────────────────────────────────────────────────────────

def cmd_init(workflow_def):
    """Initialize a workflow state file from a JSON definition."""
    if not os.path.exists(workflow_def):
        print(f"❌ Workflow definition not found: {workflow_def}")
        sys.exit(1)

    with open(workflow_def) as f:
        wf = json.load(f)

    existing = _load_state()
    if existing and existing.get("workflow") == wf.get("name"):
        print(f"⚠️  Workflow '{wf['name']}' already initialized.")
        print(f"   Phase: {existing['phases'][str(_current_phase(existing))]['name']}")
        print(f"   Run 'python3 workflow_guard.py status' for details.")
        print(f"   Delete {STATE_FILE} to re-initialize.")
        sys.exit(0)

    state = {
        "workflow": wf.get("name", "unnamed"),
        "created": _ts(),
        "updated": _ts(),
        "phases": {}
    }

    for i, phase in enumerate(wf.get("phases", []), 1):
        state["phases"][str(i)] = {
            "name": phase.get("name", f"Phase {i}"),
            "status": "pending",
            "human_gate": phase.get("human_gate", "auto"),
            "gate_script": phase.get("gate_script", None),
            "reference": phase.get("reference", None),
            "trigger": phase.get("trigger", ""),
            "output": phase.get("output", ""),
            "gate_passed": None,
            "gate_output": "",
            "started": None,
            "completed": None,
        }

    _save_state(state)
    print(f"\n  ✅ Workflow '{state['workflow']}' initialized — {len(wf['phases'])} phases")
    print(f"  Next: Phase 1 — {state['phases']['1']['name']}")
    print(f"  Gate: {_gate_symbol(state['phases']['1']['human_gate'])}")
    sys.exit(0)


# ── checkpoint ───────────────────────────────────────────────────────

def cmd_checkpoint(phase_id=None, skip_human_gate=False):
    """
    Run the 5-step verification before a phase action.
    """
    state = _load_state()
    if state is None:
        print(f"❌ No workflow state file found. Run: python3 workflow_guard.py init <workflow.json>")
        sys.exit(4)

    current = _current_phase(state)
    if current is None:
        print("✅ All phases complete. Nothing to checkpoint.")
        sys.exit(0)

    # Determine phase
    if phase_id is None:
        phase_id = current
        if phase_id is None:
            print("✅ All phases complete.")
            sys.exit(0)
    else:
        phase_id = int(phase_id)

    phase = state["phases"].get(str(phase_id))
    if phase is None:
        print(f"❌ Phase {phase_id} does not exist in this workflow.")
        sys.exit(3)

    print(f"\n═══ CHECKPOINT: Phase {phase_id} — {phase['name']} ═══")

    # ── Step 1: Phase identity ──
    print(f"\n  1️⃣  Phase identity: {phase_id}/{len(state['phases'])} — {phase['name']}")

    # ── Step 2: Phase ordering ──
    print(f"\n  2️⃣  Phase ordering:")
    if phase_id == 1:
        _ok("First phase — no predecessor check needed")
    elif phase_id != current:
        _fail(f"Phase mismatch — current incomplete phase is {current} ('{state['phases'][str(current)]['name']}'), but agent wants Phase {phase_id}")
        print(f"\n  ❌ PHASE MISMATCH — agent is off-track")
        sys.exit(3)
    else:
        prev_id = str(phase_id - 1)
        prev = state["phases"][prev_id]
        if prev["status"] != "done":
            _fail(f"Phase {prev_id} ('{prev['name']}') is NOT done (status: {prev['status']})")
            print(f"\n  ❌ PREVIOUS PHASE INCOMPLETE — fix Phase {prev_id} first")
            sys.exit(1)
        elif prev["gate_passed"] is False:
            _fail(f"Phase {prev_id} gate FAILED — fix and re-complete Phase {prev_id}")
            print(f"\n  ❌ PREVIOUS GATE FAILED")
            sys.exit(1)
        else:
            _ok(f"Phase {prev_id} ('{prev['name']}') verified done")

    # ── Step 3: Human gate ──
    print(f"\n  3️⃣  Human gate: {_gate_symbol(phase['human_gate'])} ({phase['human_gate']})")
    if phase["human_gate"] == "hard" and not skip_human_gate:
        if phase["status"] != "awaiting_human":
            phase["status"] = "awaiting_human"
            _save_state(state)
        print(f"\n  🔴 HUMAN GATE — STOP HERE")
        print(f"  Phase: {phase_id} — {phase['name']}")
        print(f"  Complete the phase work, then wait for human approval.")
        print(f"  Human runs: python3 workflow_guard.py human-approve --phase {phase_id}")
        sys.exit(2)

    if phase["human_gate"] == "soft" and not skip_human_gate:
        print(f"  🟡 Soft gate — agent may proceed but flag anything uncertain")

    # ── Step 4: Gate script (run if previous phase; check result) ──
    print(f"\n  4️⃣  Gate script:")
    if phase["gate_script"] is None:
        _ok("No gate script defined — proceeding without verification gate")
    else:
        print(f"  Script: {phase['gate_script']}")
        if phase["gate_passed"] is True:
            _ok("Gate already passed")
        elif phase["gate_passed"] is False:
            _fail("Gate previously failed — fix and re-run complete")
        else:
            print(f"  Gate not yet run — will execute on 'complete'")

    # ── Step 5: Evidence ──
    print(f"\n  5️⃣  Evidence:")
    if phase["status"] == "pending":
        phase["status"] = "in_progress"
        phase["started"] = _ts()
        _save_state(state)
        _ok("Phase started — state updated")
    else:
        _ok(f"Phase status: {phase['status']}")

    # ── Summary ──
    print(f"\n  ✅ CHECKPOINT PASSED — proceed with Phase {phase_id}")
    if phase["human_gate"] != "hard":
        next_gate = _find_next_human_gate(state, phase_id + 1)
        if next_gate:
            print(f"  Next human gate: Phase {next_gate}")
    sys.exit(0)


def _find_next_human_gate(state, start_phase):
    for pid in range(start_phase, len(state["phases"]) + 1):
        p = state["phases"].get(str(pid))
        if p and p["human_gate"] in ("hard", "soft"):
            return pid
    return None


# ── complete ─────────────────────────────────────────────────────────

def cmd_complete(phase_id=None):
    """Run gate script and mark phase done."""
    state = _load_state()
    if state is None:
        print(f"❌ No workflow state file found.")
        sys.exit(4)

    if phase_id is None:
        phase_id = _current_phase(state)
        if phase_id is None:
            print("✅ All phases complete.")
            sys.exit(0)
    else:
        phase_id = int(phase_id)

    phase = state["phases"].get(str(phase_id))
    if phase is None:
        print(f"❌ Phase {phase_id} does not exist.")
        sys.exit(3)

    print(f"\n═══ COMPLETE: Phase {phase_id} — {phase['name']} ═══")

    # Run gate script if defined
    gate_ok = True
    gate_output = ""
    if phase["gate_script"]:
        print(f"\n  Running gate: {phase['gate_script']}")
        try:
            result = subprocess.run(
                phase["gate_script"],
                shell=True,
                capture_output=True,
                text=True,
                timeout=120,
            )
            gate_output = result.stdout + result.stderr
            gate_ok = (result.returncode == 0)
            print(gate_output)
            if gate_ok:
                _ok(f"Gate passed (exit {result.returncode})")
            else:
                _fail(f"Gate failed (exit {result.returncode})")
        except subprocess.TimeoutExpired:
            gate_ok = False
            gate_output = "GATE TIMEOUT (120s)"
            _fail("Gate timed out")
        except Exception as e:
            gate_ok = False
            gate_output = f"GATE ERROR: {e}"
            _fail(f"Gate error: {e}")
    else:
        _ok("No gate script — skipping verification")

    phase["gate_passed"] = gate_ok
    phase["gate_output"] = gate_output

    if not gate_ok:
        phase["status"] = "gate_failed"
        _save_state(state)
        print(f"\n  ❌ GATE FAILED — fix and re-run")
        print(f"  Run: python3 workflow_guard.py complete --phase {phase_id}")
        sys.exit(1)

    phase["status"] = "done"
    phase["completed"] = _ts()
    _save_state(state)

    # Is there a next phase?
    next_id = phase_id + 1
    if str(next_id) in state["phases"]:
        next_phase = state["phases"][str(next_id)]
        next_phase["status"] = "pending"
        _save_state(state)
        print(f"\n  ✅ Phase {phase_id} complete")
        print(f"  Next: Phase {next_id} — {next_phase['name']} ({_gate_symbol(next_phase['human_gate'])})")
    else:
        print(f"\n  ✅ Phase {phase_id} complete")
        print(f"  🎉 ALL {len(state['phases'])} PHASES DONE — workflow '{state['workflow']}' complete")

    sys.exit(0)


# ── status ───────────────────────────────────────────────────────────

def cmd_status():
    """Print current workflow state."""
    state = _load_state()
    if state is None:
        print("No workflow active. Run: python3 workflow_guard.py init <workflow.json>")
        sys.exit(0)

    current = _current_phase(state)

    print(f"\n═══ {state['workflow']} ═══")
    print(f"Created: {state['created']}")
    print(f"Updated: {state['updated']}")
    print()

    for pid in sorted(state["phases"].keys(), key=int):
        p = state["phases"][pid]
        gate = _gate_symbol(p["human_gate"])
        status = p["status"]
        marker = "◀ CURRENT" if int(pid) == current else ""
        status_icon = {
            "done": "✅", "in_progress": "🔄", "pending": "⬜",
            "gate_failed": "❌", "awaiting_human": "🔴"
        }.get(status, "❓")

        print(f"  {status_icon} Phase {pid}: {p['name']:20s}  {gate}  {status:16s} {marker}")

        if p["gate_passed"] is False:
            print(f"     Gate: FAILED — {p.get('gate_output', '')[:120]}")
        elif p["gate_passed"] is True:
            print(f"     Gate: passed")

    print()

    if current:
        p = state["phases"][str(current)]
        print(f"Next action: Phase {current} — {p['name']} ({_gate_symbol(p['human_gate'])})")
        if p["human_gate"] == "hard":
            print(f"⚠️  This is a human gate. Finish phase work, then human must approve.")
    else:
        print("All phases complete. 🎉")


# ── human-approve ────────────────────────────────────────────────────

def cmd_human_approve(phase_id=None):
    """Human signals they've reviewed the phase output. Allows continuation."""
    state = _load_state()
    if state is None:
        print(f"❌ No workflow state file found.")
        sys.exit(4)

    if phase_id is None:
        phase_id = _current_phase(state)
        if phase_id is None:
            print("✅ All phases complete.")
            sys.exit(0)
    else:
        phase_id = int(phase_id)

    phase = state["phases"].get(str(phase_id))
    if phase is None:
        print(f"❌ Phase {phase_id} does not exist.")
        sys.exit(3)

    if phase["human_gate"] != "hard":
        print(f"⚠️  Phase {phase_id} is {_gate_symbol(phase['human_gate'])} — no human approval needed.")
        sys.exit(0)

    if phase["status"] != "awaiting_human":
        print(f"⚠️  Phase {phase_id} status is '{phase['status']}', not 'awaiting_human'. Run checkpoint first.")
        sys.exit(1)

    phase["status"] = "done"
    phase["gate_passed"] = True
    phase["completed"] = _ts()
    phase["gate_output"] = f"Human approved at {_ts()}"
    _save_state(state)

    print(f"\n  ✅ Human approved — Phase {phase_id} ('{phase['name']}') marked done")

    next_id = phase_id + 1
    if str(next_id) in state["phases"]:
        next_phase = state["phases"][str(next_id)]
        next_phase["status"] = "pending"
        _save_state(state)
        print(f"  Next: Phase {next_id} — {next_phase['name']} ({_gate_symbol(next_phase['human_gate'])})")
    else:
        print(f"  🎉 ALL PHASES COMPLETE")

    sys.exit(0)


# ── list-gates ───────────────────────────────────────────────────────

def cmd_list_gates():
    """Show all phases with their gate types and status."""
    state = _load_state()
    if state is None:
        print("No workflow active.")
        sys.exit(0)

    print(f"\n═══ Human Gates — {state['workflow']} ═══\n")
    for pid in sorted(state["phases"].keys(), key=int):
        p = state["phases"][pid]
        if p["human_gate"] != "auto":
            icon = {"hard": "🔴 STOP", "soft": "🟡 FLAG"}.get(p["human_gate"], "⚪")
            status_icon = {"awaiting_human": "⏳ WAITING", "done": "✅ approved", "pending": "⬜ not reached"}.get(p["status"], f"   {p['status']}")
            print(f"  Phase {pid}: {p['name']:20s}  {icon}  {status_icon}")
    print()


# ── main ─────────────────────────────────────────────────────────────

USAGE = """workflow_guard.py — Phase enforcement for AI agent workflows

USAGE:
  python3 workflow_guard.py init <workflow.json>
  python3 workflow_guard.py checkpoint [--phase N]
  python3 workflow_guard.py complete [--phase N]
  python3 workflow_guard.py status
  python3 workflow_guard.py human-approve [--phase N]
  python3 workflow_guard.py list-gates

See README for workflow.json schema and full documentation."""


def main():
    if len(sys.argv) < 2:
        print(USAGE)
        sys.exit(0)

    cmd = sys.argv[1]
    args = sys.argv[2:]

    # Parse --phase N from anywhere in args
    phase_id = None
    cleaned_args = []
    skip_human = False
    for i, a in enumerate(args):
        if a == "--phase" and i + 1 < len(args):
            phase_id = int(args[i + 1])
        elif a == "--skip-human-gate":
            skip_human = True
        elif i == 0 or args[i - 1] != "--phase":
            cleaned_args.append(a)

    if cmd == "init":
        if not cleaned_args:
            print("❌ Usage: workflow_guard.py init <workflow.json>")
            sys.exit(1)
        cmd_init(cleaned_args[0])

    elif cmd == "checkpoint":
        cmd_checkpoint(phase_id, skip_human_gate=skip_human)

    elif cmd == "complete":
        cmd_complete(phase_id)

    elif cmd == "status":
        cmd_status()

    elif cmd == "human-approve":
        cmd_human_approve(phase_id)

    elif cmd == "list-gates":
        cmd_list_gates()

    else:
        print(f"❌ Unknown command: {cmd}")
        print(USAGE)
        sys.exit(1)


if __name__ == "__main__":
    main()
