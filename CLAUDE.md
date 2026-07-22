# CLAUDE.md — workflow-guard

A phase-enforcement tool that stops AI agents skipping, merging, or reordering steps in a
multi-phase pipeline. You declare phases in a `workflow.json` (name, order, `human_gate`
level, optional executable `gate_script`, reference doc, output artifact). The agent runs a
`checkpoint` before each phase and `complete` after, with all state persisted to
`.workflow_state.json` on disk rather than held in the agent's memory.

Verification is by **gate-script exit code, never agent judgment**.

> **This is not a Claude Code tool.** There is no occurrence of "claude", "settings.json",
> "hook", "PreToolUse", or "UserPromptSubmit" anywhere in the repo. It installs as a
> **Hermes Agent** plugin: `hermes plugins install <repo-url> --enable`. `COMPACT.md` is
> offered for generic agent configs — AGENTS.md, .cursorrules, .clinerules,
> copilot-instructions.md — notably *not* CLAUDE.md.

**What it gates:** progression between phases. It blocks by returning a nonzero exit code
that the agent is *instructed by prose* to respect. There is no interception — compliance
is convention.

## Commands

**No build, no test suite, no lint, no CI.** Do not invent any.

```bash
python3 scripts/workflow_guard.py init <workflow.json>
python3 scripts/workflow_guard.py checkpoint [--phase N] [--skip-human-gate]
python3 scripts/workflow_guard.py complete [--phase N]
python3 scripts/workflow_guard.py status
python3 scripts/workflow_guard.py human-approve [--phase N]
python3 scripts/workflow_guard.py list-gates
```

(`--skip-human-gate` is parsed in `main()` but missing from the USAGE string.)

## The exit-code contract — this is the API

| code | meaning |
|---|---|
| 0 | proceed |
| 1 | verification failed — fix and re-run |
| 2 | hard human gate — **STOP and wait** |
| 3 | phase mismatch / wrong phase |
| 4 | state file missing or corrupt |

## Stack

Python 3, **stdlib only** (`json`, `sys`, `os`, `subprocess`, `datetime`). No
`requirements.txt`, `pyproject.toml`, or any packaging file. **Minimum Python version is
undeclared** — unknown, not assumed.

## Architecture

- `scripts/workflow_guard.py` (513 lines) — entry point and entire implementation:
  `cmd_init` (95), `cmd_checkpoint` (143), `cmd_complete` (255), `cmd_status` (339),
  `cmd_human_approve` (383), `cmd_list_gates` (433), `main` (465)
- `SKILL.md` (290 lines) — the Hermes skill; frontmatter `version: 4.0.0`
- `COMPACT.md` — 7 condensed rules for pasting into any agent config
- `templates/workflow-example.json` — the schema by example (`auto`/`soft`/`hard` gates,
  and a `null` gate_script)
- `templates/gate-script.py`, `templates/gate-script.sh` — gate skeletons
- `references/` — real-examples, examples, phase-reference-template
- `.workflow_state.json` — runtime state, written to CWD, gitignored

## Conventions

- Commands are `cmd_<verb>` functions; private helpers prefixed `_`
- Phase states are a string enum: `pending` → `in_progress` →
  `gate_failed`/`awaiting_human` → `done`
- Output uses emoji markers (`❌`, `═══` banners); 🔴 denotes hard human gates
- Errors surface as a printed message plus a specific `sys.exit` code — no exceptions reach
  the user
- Timestamps ISO-8601 with offset
- Only 2 commits, both semver-prefixed — too small a sample to call it a commit convention

## Gotchas

- **`shell=True` command execution.** Line 283-289 runs the `gate_script` string from
  `workflow.json` through the shell with a 120s timeout. **Anyone who can edit a
  workflow.json controls arbitrary shell execution.** State that plainly to users.
- `.workflow_state.json` resolves **relative to CWD** — run every command from the same
  directory or state silently appears missing (exit 4).
- State is gitignored, therefore local and non-portable, by design.
- Doc example paths assume the script and your gate scripts sit inside *your target
  project*, not this repo.
- No env vars, external services, credentials, or network access.
- **The tool cannot force compliance.** It only reports exit codes; the behavioral half of
  the guarantee lives in `SKILL.md` / `COMPACT.md` prose. Don't overstate it.

## State

Complete at v4.0.0, smallest and least-churned of the projects — **2 commits total**. No
CI, no tests, zero TODO/FIXME. Clean tree on `master`, synced.

**License is unknown** — there is no LICENSE file and the README states no license. Worth
resolving before promoting the repo anywhere.
