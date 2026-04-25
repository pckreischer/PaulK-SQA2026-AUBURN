# scripts/generate_requirements.py
"""
Parse a CFR Markdown file into requirements.json and expected_structure.json.

Fixes vs. starter script:
  * Strips Markdown bullet characters and parenthesized enumerators
    ("- ", "(1) ", "(i) ") from descriptions so atomic rule text is clean.
  * Correctly assigns child letters based on the "-> <LETTER><digits?>" suffix
    in the markdown (e.g. A, B, A1, B10) instead of re-deriving from counting.
  * Emits expected_structure.json mapping parent requirement -> ordered list of
    top-level child letters that appeared under it.
"""
import json
import re
import argparse
from collections import OrderedDict

parser = argparse.ArgumentParser(description="Generate requirement JSON from CFR Markdown")
parser.add_argument("--input", "-i", required=True, help="Input Markdown file (.md)")
parser.add_argument("--output", "-o", required=True, help="Output requirements JSON file")
parser.add_argument("--cfr", "-c", required=True, help="CFR section (e.g., 21 CFR 117.130)")
parser.add_argument("--structure", "-s", default=None,
                    help="Output expected_structure.json file (default: alongside -o)")
args = parser.parse_args()

INPUT_MD = args.input
OUTPUT_JSON = args.output
CFR_SECTION = args.cfr
STRUCTURE_JSON = args.structure or (
    OUTPUT_JSON.rsplit("/", 1)[0] + "/expected_structure.json"
    if "/" in OUTPUT_JSON else "expected_structure.json"
)

with open(INPUT_MD, "r") as f:
    lines = [line.rstrip() for line in f if line.strip()]


def clean_description(raw: str) -> str:
    """Strip bullets and parenthesized enumerators from the rule description."""
    text = raw.strip()
    text = re.sub(r"^[-*+]\s*", "", text)                 # leading bullet
    text = re.sub(r"^\(\s*[A-Za-z0-9ivxIVX]+\s*\)\s*", "", text)  # "(1) ", "(i) "
    return text.strip()


requirements = []
structure = OrderedDict()  # parent_req -> list of top-level child letters (unique, ordered)
current_req = None

for line in lines:
    # Parent requirement header: "## (a) ... -> REQ-117.130-001"
    req_match = re.search(r"→\s*(REQ-[\d\.]+-\d+)", line)
    if req_match:
        current_req = req_match.group(1)
        structure.setdefault(current_req, [])
        continue

    # Atomic rule line: "something -> A" or "-> B10"
    atomic_match = re.search(r"→\s*([A-Z]\d*)\s*$", line)
    if atomic_match and current_req:
        suffix = atomic_match.group(1)
        description_raw = line[:atomic_match.start()].rstrip()
        description = clean_description(description_raw)

        if len(suffix) == 1:
            # Top-level child: ignore the markdown letter (sub-lists like (1) and
            # (2) reuse A/B/C and would collide). Assign the next free letter
            # under this parent so IDs stay unique.
            suffix = chr(ord("A") + len(structure[current_req]))
            structure[current_req].append(suffix)
            parent = current_req
        else:
            parent_letter = suffix[0]
            parent = f"{current_req}{parent_letter}"
            if parent_letter not in structure[current_req]:
                structure[current_req].append(parent_letter)

        requirement_id = f"{current_req}{suffix}"

        requirements.append({
            "requirement_id": requirement_id,
            "description": description,
            "source": CFR_SECTION,
            "parent": parent,
        })

with open(OUTPUT_JSON, "w") as f:
    json.dump(requirements, f, indent=2)

with open(STRUCTURE_JSON, "w") as f:
    json.dump(structure, f, indent=2)

print(f"Saved {len(requirements)} requirements -> {OUTPUT_JSON}")
print(f"Saved structure for {len(structure)} parents -> {STRUCTURE_JSON}")
