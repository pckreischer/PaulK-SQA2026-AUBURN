"""
llm_test_cases.py  -- Individual task

Generate test cases for 5 selected requirements using two local LLMs:
  * Mistral (full precision)    -- model tag configurable
  * Quantized Mistral (Q4_K_M / Q5 / Q8)

Runs both through Ollama's HTTP API (http://localhost:11434/api/generate) so
the same prompt hits each model. Writes:

  output/llm/mistral.json
  output/llm/mistral_quant.json
  output/llm/comparison.json   (coverage / correctness / completeness report)

Usage:
  python scripts/llm_test_cases.py \
      -r output/requirements.json \
      -s output/expected_structure.json \
      --model-full mistral:7b \
      --model-quant mistral:7b-instruct-q4_K_M \
      -o output/llm
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
import urllib.error
from pathlib import Path

REQUIRED_FIELDS = ["test_case_id", "requirement_id", "description",
                   "input_data", "expected_output"]

PROMPT_TEMPLATE = """You are a software QA engineer generating JSON test cases for
a regulatory requirement.

Requirement ID: {rid}
Requirement text: {desc}
Source: {source}

Produce exactly 1 JSON object (no prose, no markdown fences) with fields:
  test_case_id (string, unique, format TC-XXX-{rid})
  requirement_id (string, equal to "{rid}")
  description (string, what the test verifies)
  input_data (string, what input is provided)
  expected_output (string, expected result)
  steps (array of strings, optional)
  notes (string, optional)

Return only the JSON object."""


def ollama_generate(model: str, prompt: str, host: str = "http://localhost:11434") -> str:
    body = json.dumps({"model": model, "prompt": prompt, "stream": False}).encode()
    req = urllib.request.Request(
        f"{host}/api/generate",
        data=body,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            payload = json.loads(resp.read())
        return payload.get("response", "")
    except urllib.error.URLError as e:
        print(f"ERROR: cannot reach Ollama at {host}: {e}", file=sys.stderr)
        raise


def extract_json(text: str) -> dict | None:
    """Grab the first {...} block; models sometimes wrap it in prose or fences."""
    match = re.search(r"\{.*\}", text, flags=re.DOTALL)
    if not match:
        return None
    blob = match.group(0)
    try:
        return json.loads(blob)
    except json.JSONDecodeError:
        # Best-effort repair: strip trailing commas
        cleaned = re.sub(r",\s*([}\]])", r"\1", blob)
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            return None


def generate_for_model(model: str, reqs: list[dict]) -> list[dict]:
    results = []
    for r in reqs:
        prompt = PROMPT_TEMPLATE.format(
            rid=r["requirement_id"], desc=r["description"], source=r["source"]
        )
        print(f"[{model}] -> {r['requirement_id']}")
        raw = ollama_generate(model, prompt)
        parsed = extract_json(raw) or {"_raw": raw, "requirement_id": r["requirement_id"]}
        results.append(parsed)
    return results


def compare(full: list[dict], quant: list[dict], target_ids: list[str]) -> dict:
    def index(cases):
        idx = {}
        for c in cases:
            rid = c.get("requirement_id")
            if rid:
                idx.setdefault(rid, []).append(c)
        return idx

    full_idx = index(full)
    quant_idx = index(quant)

    report: dict = {"per_requirement": {}, "summary": {}}
    full_cov = full_corr = full_comp = 0
    quant_cov = quant_corr = quant_comp = 0

    for rid in target_ids:
        def assess(cases):
            if not cases:
                return {"coverage": False, "correctness": False, "completeness": False}
            c = cases[0]
            completeness = all(c.get(f) for f in REQUIRED_FIELDS)
            correctness = rid in ((c.get("description") or "") + (c.get("input_data") or "")) \
                          or c.get("requirement_id") == rid
            return {"coverage": True, "correctness": bool(correctness),
                    "completeness": completeness}

        f = assess(full_idx.get(rid, []))
        q = assess(quant_idx.get(rid, []))
        report["per_requirement"][rid] = {"mistral": f, "mistral_quant": q}
        full_cov += f["coverage"];  full_corr += f["correctness"];  full_comp += f["completeness"]
        quant_cov += q["coverage"]; quant_corr += q["correctness"]; quant_comp += q["completeness"]

    n = len(target_ids) or 1
    report["summary"] = {
        "mistral":       {"coverage": full_cov/n,  "correctness": full_corr/n,  "completeness": full_comp/n},
        "mistral_quant": {"coverage": quant_cov/n, "correctness": quant_corr/n, "completeness": quant_comp/n},
        "count": len(target_ids),
    }
    return report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--requirements", "-r", required=True)
    ap.add_argument("--structure", "-s", required=True)
    ap.add_argument("--model-full", default="mistral:7b")
    ap.add_argument("--model-quant", default="mistral:7b-instruct-q4_K_M")
    ap.add_argument("--output-dir", "-o", default="output/llm")
    ap.add_argument("--count", type=int, default=5, help="How many rules to test")
    args = ap.parse_args()

    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)

    with open(args.requirements) as f:
        requirements = json.load(f)
    with open(args.structure) as f:
        structure = json.load(f)

    # Take first N selected requirements
    target_ids = [f"{p}{c}" for p, cs in structure.items() for c in cs][: args.count]
    by_id = {r["requirement_id"]: r for r in requirements}
    reqs = [by_id[r] for r in target_ids if r in by_id]

    full = generate_for_model(args.model_full, reqs)
    (out / "mistral.json").write_text(json.dumps(full, indent=2))

    quant = generate_for_model(args.model_quant, reqs)
    (out / "mistral_quant.json").write_text(json.dumps(quant, indent=2))

    report = compare(full, quant, [r["requirement_id"] for r in reqs])
    (out / "comparison.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report["summary"], indent=2))


if __name__ == "__main__":
    main()
