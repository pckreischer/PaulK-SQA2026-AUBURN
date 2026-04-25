"""
generate_test_cases.py

Produce test_cases.json from requirements.json filtered by the 10 selected
atomic rules in expected_structure.json. One minimal test case per selected
requirement.

Usage:
    python scripts/generate_test_cases.py \
        -r output/requirements.json \
        -s output/expected_structure.json \
        -o output/test_cases.json
"""
import argparse
import json
from pathlib import Path

from forensick import forensick_event  # local lightweight logger

parser = argparse.ArgumentParser(description="Generate minimal test cases")
parser.add_argument("--requirements", "-r", required=True)
parser.add_argument("--structure", "-s", required=True)
parser.add_argument("--output", "-o", required=True)
args = parser.parse_args()


def load_json(path: str):
    with open(path) as f:
        return json.load(f)


def selected_ids(structure: dict) -> list:
    """Expand {parent: [child-letter,...]} into full requirement IDs."""
    ids = []
    for parent, children in structure.items():
        for c in children:
            ids.append(f"{parent}{c}")
    return ids


def build_test_case(idx: int, req: dict) -> dict:
    desc = req["description"].rstrip(".")
    return {
        "test_case_id": f"TC-{idx:03d}",
        "requirement_id": req["requirement_id"],
        "description": f"Verify that {desc[0].lower() + desc[1:]}.",
    }


def main():
    requirements = load_json(args.requirements)
    structure = load_json(args.structure)

    target_ids = selected_ids(structure)
    forensick_event("selection", f"Selected {len(target_ids)} atomic rules",
                    extra={"selected": target_ids})

    # First occurrence per ID wins (handles duplicate IDs from reused A/B/C groups)
    by_id: dict = {}
    for req in requirements:
        by_id.setdefault(req["requirement_id"], req)

    cases = []
    missing = []
    for i, rid in enumerate(target_ids, start=1):
        req = by_id.get(rid)
        if not req:
            missing.append(rid)
            forensick_event("missing_requirement",
                            f"No requirement found for selected id {rid}",
                            level="WARN")
            continue
        cases.append(build_test_case(i, req))

    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w") as f:
        json.dump(cases, f, indent=2)

    forensick_event("generation_complete",
                    f"Wrote {len(cases)} test cases",
                    extra={"output": args.output, "missing": missing})
    print(f"Saved {len(cases)} test cases -> {args.output}")
    if missing:
        print(f"WARN: {len(missing)} selected IDs had no matching requirement: {missing}")


if __name__ == "__main__":
    main()
