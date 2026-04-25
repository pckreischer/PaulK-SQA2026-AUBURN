# How to Run

Pipeline is driven by `.github/workflows/cfr-vv.yml` on every push/PR, and can
be run locally with the same commands:

```bash
# Task 1 — parse CFR markdown
python scripts/generate_requirements.py \
  -i "Input CFR File/CFR-117.130.md" \
  -o output/requirements.json \
  -s output/expected_structure_full.json \
  -c "21 CFR 117.130"

# Task 2 — generate minimal test cases from the 10 selected rules
python scripts/generate_test_cases.py \
  -r output/requirements.json \
  -s output/expected_structure.json \
  -o output/test_cases.json

# Task 3 — verification & validation (exit non-zero on failure)
python scripts/verify.py   -r output/requirements.json -s output/expected_structure.json
python scripts/validate.py -r output/requirements.json -s output/expected_structure.json -t output/test_cases.json
```

`forensick.log` (JSON-lines) records events from five integration points
(Task 4):

1. `selection` — which atomic rules were picked
2. `missing_requirement` — selected id with no matching requirement
3. `generation_complete` — test cases written
4. `verification_passed` / `verification_failed` — structural check
5. `validation_passed` / `validation_failed` — coverage + field check

## Individual task (LLM test cases)

Requires [Ollama](https://ollama.com) running locally with both a full-precision
and a quantized Mistral model pulled:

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

Outputs per-model test cases and `comparison.json` with coverage,
correctness, and completeness scores for each requirement.
