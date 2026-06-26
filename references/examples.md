# Real-World Example: SOC Alert Triage

**Repo:** https://github.com/MohitDholakiya/llm-soc-triage
**Domain:** Security Operations Center (SOC) alert triage
**Date analyzed:** June 2026

Workflow Guard isn't just for content production. This project applies the same three-layer principles to a completely different domain — proving the framework is general-purpose.

## The Mapping

| Workflow Guard | llm-soc-triage |
|---|---|
| Gate Script (pass/fail) | `TRIAGE_SCHEMA` — strict JSON schema. Any deviation = `TriageSchemaError`. LLM output never trusted raw. |
| Filesystem guard (phase order) | `data/KILL_SWITCH` — checked at every alert, even mid-batch. File exists = LLM bypassed. |
| Human gate (🔴 stop) | `confidence < 0.6` → `needs_human_review=True`. Analyst must 👍/👎. |
| Truth anchor | Audit log `kill_switch_audit.jsonl` — every arm/disarm recorded. |
| Verification evidence | Prompt bank seeded from human-approved 👍. Not vibes. |
| Deterministic fallback | Stub provider — keyword heuristics, no LLM needed. |

## Why It Works

- LLM output NEVER used directly — schema gate must pass first
- Kill switch checked at every single alert (same as "before every phase action")
- Human feedback built into the loop (👍 seeds the prompt bank)
- Deterministic fallback exists (stub mode, zero infra)
- Read-only design — fails safe, no side effects

## Gaps (vs full Workflow Guard)

- No explicit multi-phase structure (single pipeline)
- Verification embedded in code, not standalone gate scripts
- No session hygiene or contamination detection rules

## Key Takeaway

Same DNA: don't trust the LLM, verify with executable gates, give humans a kill switch. Whether you're rendering podcast audiograms or triaging security alerts — the pattern holds.
