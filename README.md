# T4 Document Review

While preparing returns, I spent a lot of time checking numbers in Cantax against the original slip. I wanted to know which fields a program could check twice and which ones still needed my attention. This independent Python project compares two readings of a Canadian T4 and gives the reviewer a queue of uncertain amounts.

[Interactive portfolio example](https://www.nicolastemporao.com/#t4) · [Decision rules](src/reconciler.py) · [Regression tests](tests/test_mapper.py)

![Local review queue showing a discrepancy on a fictional T4](docs/review.png)

## Try it in one minute

With Python 3.11 or newer, run this from the repository root. The local example has no third-party dependencies or API costs.

```sh
python -m src.review
```

Open [127.0.0.1:8174](http://127.0.0.1:8174). Choose **Needs review**. Box 16 has a disagreement. Box 22 has an unreadable label. Use the fictional slip amount to confirm a value, then export the decisions. Unresolved values are recorded as `null`. Undo lets you reopen a decision before exporting.

The demo supplies fictional readings to the actual reconciliation function. It does not run OCR. The review screen also accepts the pipeline's JSON files via the local file picker. Files are parsed in the browser. Only the six money fields are displayed. The exported JSON records original decisions and confirmations separately without changing the source file. Changes are in-memory until export.

## How extraction works

1. [Textract](src/textract_client.py) returns key-value pairs, lines and geometry. [Field mapping](src/t4_mapper.py) uses labels, numeric box identifiers and layout.
2. A [separate visual pass](src/ai_verifier.py) requests a structured reading from an OpenAI vision model. It receives the image without the OCR answer.
3. [Normalization](src/field_rules.py) handles split cents and thousands separators. A field needs matching values, a visible label, supporting text and high reported confidence. Otherwise it stays blank. Agreement can still be wrong.
4. [The pipeline](src/main.py) produces JSON, review records and a CSV. If the visual service is unavailable, the input stays in place for retry. The local reviewer can open files from `output/json` or `output/review`.

## Test the pipeline offline

```sh
python -m venv .venv
# Activate the virtual environment before installing dependencies.
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

Tests mock the external services. They cover conflicting values, damaged amounts, missing evidence, unavailable verification, review records, retry behaviour and evaluation metrics.

## Optional cloud run

Use only fictional, single-page PNG or JPEG slips. Configure AWS credentials outside the repository with Textract access and set `AWS_DEFAULT_REGION`, `OPENAI_API_KEY`, `OPENAI_MODEL` (a compatible vision model with structured outputs) and `OPENAI_REASONING_EFFORT` for your environment. Put the fictional file in `input/raw` and run `python -m src.main`. This sends document content to AWS and OpenAI and can incur charges. Never commit keys, logs, documents or generated outputs. PDF and TIFF cannot complete the visual pass.

## Limits

This is a review prototype, not tax-filing software or an integration with Cantax. It has not been validated on a representative set of returns. The [evaluator](src/evaluator.py) measures false acceptances separately from coverage. The next evaluation should use a held-out set of synthetic slips across layouts, scan quality and language, comparing OCR alone with the dual-reading approach. Unit-test counts are not extraction accuracy.
