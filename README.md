# CFR_TEST
Verification & Validation pipeline for 21 CFR atomic rules.

## Requirements

- Python 3.11+
- (Individual task only) [Ollama](https://ollama.com) running locally with Mistral models pulled

## Layout

```
Input CFR File/   CFR markdown source (e.g. CFR-117.130.md)
scripts/          Python scripts for each task
output/           Generated JSON artifacts (created on first run)
sample outputs/   Reference outputs to compare against
.github/workflows/cfr-vv.yml   CI pipeline
forensick.log     JSON-lines event log (Task 4)
```

## Run the full pipeline locally

From the repo root:

```bash
mkdir -p output

# Task 1 — parse CFR markdown into requirements + full structure
python scripts/generate_requirements.py \
  -i "Input CFR File/CFR-117.130.md" \
  -o output/requirements.json \
  -s output/expected_structure_full.json \
  -c "21 CFR 117.130"

# Task 2 — generate minimal test cases for the 10 selected rules
python scripts/generate_test_cases.py \
  -r output/requirements.json \
  -s output/expected_structure.json \
  -o output/test_cases.json

# Task 3 — verification (structure) and validation (coverage + fields)
python scripts/verify.py \
  -r output/requirements.json \
  -s output/expected_structure.json

python scripts/validate.py \
  -r output/requirements.json \
  -s output/expected_structure.json \
  -t output/test_cases.json
```

`verify.py` and `validate.py` exit non-zero on failure, which is what the CI job keys off of.

## Continuous integration

[.github/workflows/cfr-vv.yml](.github/workflows/cfr-vv.yml) runs the same four steps on every push to `main`, every PR, and on manual dispatch. Artifacts (`output/` and `forensick.log`) are uploaded from each run.

## Forensick log

[forensick.log](forensick.log) is appended to as JSON-lines from five integration points:

1. `selection` — which atomic rules were picked
2. `missing_requirement` — selected id with no matching requirement
3. `generation_complete` — test cases written
4. `verification_passed` / `verification_failed`
5. `validation_passed` / `validation_failed`

## Individual task — LLM-generated test cases

Requires Ollama with both a full-precision and a quantized Mistral model:

```bash
ollama pull mistral:7b
ollama pull mistral:7b-instruct-q4_K_M

python scripts/llm_test_cases.py \
  -r output/requirements.json \
  -s output/expected_structure.json \
  --model-full mistral:7b \
  --model-quant mistral:7b-instruct-q4_K_M \
  -o output/llm
```

This writes per-model test cases plus `comparison.json` with coverage, correctness, and completeness scores per requirement.
