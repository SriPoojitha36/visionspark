# Week 1: Structured Output AI Assistant

This practical builds an offline campus-question classifier for a fictional student service desk. It supports four categories: `library`, `exams`, `laboratory`, and `other`.

## Run

From the repository root:

```bash
python3 week01/w1.py
python3 -m unittest discover -s week01 -p 'test_*.py'
```

No third-party dependencies are required. Python 3.11 or 3.12 is recommended.

## Execution mode

The command runs in **MOCK** mode: `mock_classify()` uses deterministic keyword rules and does not call a language model, network, GPU, provider account, or external data source. The printed prompt is the artifact that a later provider adapter could submit. `validate()` is independent of the generation mechanism and can validate a future model response unchanged.

## Design

- Prompt construction separates instruction, optional few-shot examples, and JSON-serialized `USER_DATA`. This boundary clarifies that question text is data, although prompt text alone cannot mathematically prevent injection.
- JSON parsing converts text into a Python object. Schema checks then require exactly `category` and `reply`, an allowlisted category, and nonempty reply text.
- The mock provides language-like replies but is not actual language generation. Replies do not claim to know examination dates or fees; they direct the learner to an official notice.
- `test_records.csv` contains 12 evaluation messages, three per category. `held-out.csv` contains two independent test messages per category. The three few-shot examples are in `w1.py` and are not reused as held-out records.

## Known limitations

The keyword mock will misclassify ambiguous or novel wording, and prompt boundaries are not a security boundary. A real deployment would need an authenticated provider, independent source retrieval for dates/fees, authorization controls, privacy review, and broader evaluation data.

## Evidence

`evaluation.csv` records the observed outcomes for T01–T03. Deliberate invalid JSON, invalid categories, empty replies, extra fields, and non-object JSON are exercised by `test_w1.py` and `run_validation_checks()`.
