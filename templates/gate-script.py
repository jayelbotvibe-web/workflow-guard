#!/usr/bin/env python3
"""check_<thing>.py — Exit 0 = pass. Exit 1 = fail.

Template: copy this, fill in the checks, wire into your workflow phase.
The agent runs it. Exit 0 = proceed. Exit 1 = fix and re-run. No judgment calls.
"""
import sys


def fail(msg: str) -> int:
    print(f"  ❌ {msg}")
    return 1


def ok(msg: str) -> int:
    print(f"  ✅ {msg}")
    return 0


def main():
    errors = 0

    # 1. Does the file exist?
    # errors += fail("output not found") if not os.path.exists(path) else ok("file exists")

    # 2. Is the structure valid?
    # errors += fail("missing required section") if ... else ok("structure valid")

    # 3. Does content match expected?
    # errors += fail("placeholder text found") if ... else ok("no placeholders")

    # 4. Are boundaries within limits?
    # errors += fail("file too small") if ... else ok("size OK")

    print(f"\n{'✅ ALL CHECKS PASSED' if errors == 0 else f'❌ {errors} FAILURE(S)'}")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
