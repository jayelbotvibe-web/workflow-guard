#!/bin/bash
# gate_<thing>.sh — Exit 0 = pass. Exit 1 = fail.
# Template: copy this, fill in the checks, wire into your workflow phase.
# The agent runs it. Exit 0 = proceed. Exit 1 = fix and re-run. No judgment calls.
set -euo pipefail

errors=0
fail() { echo "  ❌ $1"; errors=$((errors + 1)); }
ok()   { echo "  ✅ $1"; }

# 1. Does the file exist?
# [ -f "output.file" ] && ok "file exists" || fail "file not found"

# 2. Is the structure valid?
# grep -q "REQUIRED_SECTION" output.file && ok "section present" || fail "missing section"

# 3. Does content match expected?
# grep -q "PLACEHOLDER" output.file && fail "placeholder found" || ok "no placeholders"

# 4. Are boundaries within limits?
# SIZE=$(stat -f%z output.file 2>/dev/null || stat -c%s output.file 2>/dev/null)
# [ "$SIZE" -gt 1024 ] && ok "size OK" || fail "file too small"

if [ "$errors" -eq 0 ]; then
    echo -e "\n✅ ALL CHECKS PASSED"
    exit 0
else
    echo -e "\n❌ $errors FAILURE(S)"
    exit 1
fi
