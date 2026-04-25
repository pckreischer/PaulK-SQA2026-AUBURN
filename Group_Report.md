# Project Report

## What was built

I took the CFR markdown for 117.130 and ran it through a small Python pipeline that extracts atomic requirements, picks 10 of them, generates minimal test cases, and then verifies and validates everything in CI. The whole thing is wired up to GitHub Actions so it runs on every push. On top of that, I generated LLM test cases for 5 of those requirements using two local Mistral models and compared the results.

The pipeline scripts live under `scripts/`:

- `generate_requirements.py` parses the CFR markdown into `output/requirements.json` and `output/expected_structure_full.json`.
- `generate_test_cases.py` reads the 10 selected rules and writes `output/test_cases.json`.
- `verify.py` checks that every selected rule actually exists in `requirements.json`.
- `validate.py` checks that every selected rule has a test case with the required fields.
- `forensick.py` is a small JSON-lines event logger that produces `forensick.log`.
- `llm_test_cases.py` is the individual task — it runs both Mistral models and writes a comparison report.

## Task 0 — Repo and GitHub Action

The project lives at `PaulK-SQA2026-AUBURN` with a GitHub Action at `.github/workflows/cfr-vv.yml` modeled on Assignment 6. The workflow runs the parser, the test-case generator, verification, and validation on every push and PR, then uploads `output/` and `forensick.log` as artifacts.

## Task 1 — Extracting requirements

The provided starter only counted children sequentially, which broke on §117.130(b). The markdown there reuses letters A/B/C across two sub-lists — one for hazard categories, one for hazard origins — so a naive parser collapses six rules into three with duplicate IDs.

The fix was to ignore the markdown's letter labels for top-level children and assign the next free letter under each parent instead. Section (b) now cleanly expands to A through F across both sub-lists. Nested suffixes like A1, A2, B10 are kept as-is since they aren't ambiguous. The parser also strips bullet characters and parenthesized enumerators (like (1), (i)) from the descriptions so the rule text is clean.

The 10 selected rules in `output/expected_structure.json`:

```
REQ-117.130-001: A, B, C, F
REQ-117.130-002: A, B
REQ-117.130-003: A, A1, B, B1
```

## Task 2 — Minimal test cases

`generate_test_cases.py` reads `requirements.json` along with the 10 selected IDs and emits one test case per rule (`TC-001` through `TC-010`) with a short "Verify that …" description. It also flags any selected ID that doesn't have a matching requirement.

## Task 3 — Verification and validation

Verification (`verify.py`) confirms every selected rule actually exists in `requirements.json`. Validation (`validate.py`) confirms every selected rule has a test case and that each test case has the required fields. Both fail CI on any gap.

## Task 4 — Forensick integration

`forensick.py` writes one JSON record per event to `forensick.log`. The five integration points are: rule selection, missing-requirement detection, generation completion, verification pass/fail, and validation pass/fail. Reading the log gives a clean audit trail of what happened in a CI run without having to scan stdout.

## Individual task — LLM test case generation

For 5 of the 10 selected rules (REQ-117.130-001A, 001B, 001C, 001F, 002A), I generated test cases using two local models through Ollama: `mistral:7b` (full precision) and `mistral:7b-instruct-q4_K_M` (4-bit quantized). The same prompt went to both models. Outputs are in `output/llm/mistral.json`, `output/llm/mistral_quant.json`, and `output/llm/comparison.json`.

I scored each model on three things. Coverage is whether the model produced a test case for the requirement. Correctness is whether the test case actually references and tests that requirement. Completeness is whether all five required fields are present and non-empty.

Both models hit 100% on coverage and 100% on correctness. They diverged on completeness — full-precision Mistral landed at 80%, quantized at 40%.

The completeness gap came from a few places. On REQ-117.130-001C, the quantized model returned JSON keys with escaped underscores (`test\_case\_id`), which broke parsing — that test case got stored as a `_raw` blob. On REQ-117.130-001F and 001B, the quantized model returned valid JSON but left `input_data` empty. The full-precision model also slipped once (empty `input_data` on 001A), but otherwise filled every field with something meaningful.

Where they were similar: both models named the right requirement every time and the descriptions matched what the rule was actually asking. When they did fill in `steps` and `notes`, those were generally useful — the steps for 001B from full-precision Mistral were a real testable procedure.

A few things stood out comparing the two:

The quantized model held its own on understanding the task but degraded on producing well-formed structured output. For a regulatory pipeline that needs valid JSON with all the right fields, that's the more painful failure mode. JSON formatting was the biggest source of variance — the markdown-style escapes the quantized model sometimes injected made its outputs occasionally unparseable. A stricter prompt or JSON-mode-enforced API would help.

Both models also struggled with `input_data` for abstract requirements like "Hazard analysis must be written" — there's no obvious input to feed, so they either left it blank or invented one. That feels more like a prompt issue than a model issue.

If I were grading these as a human reviewer, I'd accept around 80% of the full-precision outputs as-is and around 40% of the quantized outputs. The rest would need a regen.

## What I learned

The CFR markdown reuses letters across sub-lists, which I wouldn't have caught without checking the JSON output side-by-side with the source. Re-deriving structure on my own was much more reliable than trusting the labels.

Verification and validation are easy to confuse early on. Verification asks whether the things you said you have are actually present. Validation asks whether the things you have actually do their job. Splitting them into two scripts made the distinction click.

Forensick logging is basically free insurance. Around five lines per integration point gave me a structured audit trail that made the GitHub Action output much easier to read than raw stdout.

Quantization tradeoffs are real but not catastrophic. The quantized Mistral was close to the full-precision model on whether it understood the task, but noticeably worse at producing structured output that downstream tools could consume. For anything that feeds a strict validator, that matters more than raw reasoning quality.

## Deliverables

- All scripts under `scripts/`
- Generated outputs under `output/` (including `output/llm/` for the individual task)
- Forensick log: `forensick.log`
- GitHub Action: `.github/workflows/cfr-vv.yml`
- Run instructions: `RUN.md`
