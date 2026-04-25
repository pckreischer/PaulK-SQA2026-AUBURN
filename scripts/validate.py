"""
validate.py

Validation of generated test cases: required fields present, every selected
requirement is covered by at least one test case, and referenced requirement
IDs actually exist.
"""
import argparse
import json
import sys

from forensick import forensick_event

REQUIRED_FIELDS = ["test_case_id", "requirement_id", "description"]

parser = argparse.ArgumentParser(description="Validate generated test cases")
parser.add_argument("--requirements", "-r", required=True)
parser.add_argument("--structure", "-s", required=True)
parser.add_argument("--test-cases", "-t", required=True)
args = parser.parse_args()

with open(args.requirements) as f:
    requirements = json.load(f)
with open(args.structure) as f:
    structure = json.load(f)
with open(args.test_cases) as f:
    test_cases = json.load(f)

req_ids = {r["requirement_id"] for r in requirements}
selected = {f"{p}{c}" for p, cs in structure.items() for c in cs}
covered = {tc.get("requirement_id") for tc in test_cases}

errors: list[str] = []

for i, tc in enumerate(test_cases):
    for field in REQUIRED_FIELDS:
        if not tc.get(field):
            errors.append(f"test_cases[{i}] missing field '{field}'")
    if tc.get("requirement_id") and tc["requirement_id"] not in req_ids:
        errors.append(f"test_cases[{i}] references unknown requirement {tc['requirement_id']}")

uncovered = sorted(selected - covered)
for rid in uncovered:
    errors.append(f"No test case covers selected requirement {rid}")

if errors:
    forensick_event("validation_failed",
                    f"{len(errors)} validation errors",
                    level="ERROR", extra={"errors": errors})
    for e in errors:
        print(e)
    sys.exit(1)

forensick_event("validation_passed",
                f"{len(test_cases)} test cases validate against {len(selected)} selected rules")
print(f"Validation PASSED: {len(test_cases)} test cases, {len(selected)} requirements covered")
