"""
verify.py

Structural verification: do the atomic rules parsed from the CFR markdown
match the expected parent -> child-letter structure?

Exits non-zero on failure so CI fails loudly.
"""
import argparse
import json
import sys

from forensick import forensick_event

parser = argparse.ArgumentParser(description="Verify requirement structure")
parser.add_argument("--requirements", "-r", required=True)
parser.add_argument("--structure", "-s", required=True)
args = parser.parse_args()

with open(args.requirements) as f:
    requirements = json.load(f)
with open(args.structure) as f:
    expected = json.load(f)

actual_ids = {r["requirement_id"] for r in requirements}

errors: list[str] = []
for parent, expected_children in expected.items():
    for c in expected_children:
        rid = f"{parent}{c}"
        if rid not in actual_ids:
            errors.append(f"MISSING {rid}")

if errors:
    forensick_event("verification_failed",
                    f"{len(errors)} structural errors",
                    level="ERROR", extra={"errors": errors})
    for e in errors:
        print(e)
    sys.exit(1)

forensick_event("verification_passed",
                f"All {sum(len(v) for v in expected.values())} expected rules present")
print("Verification PASSED")
