import json
import logging
from logging.handlers import RotatingFileHandler
import traceback
from datetime import datetime, timezone
import hashlib

from config.settings import (
    INPUT_RAW_DIR,
    INPUT_PROCESSED_DIR,
    OUTPUT_JSON_DIR,
    OUTPUT_CSV_DIR,
    OUTPUT_REVIEW_DIR,
    OUTPUT_LOGS_DIR,
)
from src.ai_verifier import verify_t4
from src.exporter import export_csv_row, export_json, export_review_json, remove_review_json
from src.file_manager import ensure_directories, get_input_files, move_to_processed
from src.geometry_extractors import apply_geometry_fallbacks
from src.geometry_parser import build_geometry_blocks
from src.parser import extract_form_key_values, extract_lines
from src.reconciler import reconcile_t4
from src.t4_mapper import map_t4_fields
from src.textract_client import TextractClient
from src.utils import stem_name
from src.validator import validate_t4_data
from src.version import PIPELINE_VERSION


class VerificationUnavailableError(RuntimeError):
    pass


def _logger():
    logger = logging.getLogger("t4_pipeline")
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        handler = RotatingFileHandler(
            OUTPUT_LOGS_DIR / "pipeline.log", maxBytes=2_000_000, backupCount=5, encoding="utf-8"
        )
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        logger.addHandler(handler)
    return logger


def process_file(file_path, textract, verifier=verify_t4):
    source_sha256 = hashlib.sha256(file_path.read_bytes()).hexdigest()
    started_at = datetime.now(timezone.utc)
    response = textract.analyze_document_forms(file_path)
    form_pairs = extract_form_key_values(response)
    lines = extract_lines(response)
    geometry_blocks = build_geometry_blocks(response)

    rule_mapping = map_t4_fields(form_pairs, lines)
    rule_mapping = apply_geometry_fallbacks(rule_mapping, geometry_blocks)
    verification = verifier(str(file_path), lines)
    if verification.get("status") != "ok":
        raise VerificationUnavailableError(
            verification.get("error", "Visual verification unavailable")
        )
    mapped, decisions = reconcile_t4(rule_mapping, verification)
    mapped["source_file"] = file_path.name
    validation = validate_t4_data(mapped, decisions)

    debug_path = OUTPUT_JSON_DIR / f"{stem_name(file_path)}.json"
    review_path = OUTPUT_REVIEW_DIR / f"{stem_name(file_path)}_review.json"
    completed_at = datetime.now(timezone.utc)
    audit = {
        "pipeline_version": PIPELINE_VERSION,
        "source_sha256": source_sha256,
        "started_at_utc": started_at.isoformat(),
        "completed_at_utc": completed_at.isoformat(),
        "textract_model_version": response.get("AnalyzeDocumentModelVersion"),
        "openai_model": verification.get("model"),
        "openai_response_id": verification.get("response_id"),
    }
    export_json(debug_path, {
        "audit": audit,
        "mapped": mapped,
        "validation": validation,
        "decisions": decisions,
        "verification_status": {
            "status": verification.get("status"),
            "model": verification.get("model"),
            "error": verification.get("error"),
            "response_id": verification.get("response_id"),
        },
        "form_pairs": form_pairs,
        "lines": lines,
    })
    export_csv_row(OUTPUT_CSV_DIR / "t4_results.csv", {
        **mapped,
        "filing_ready": validation["filing_ready"],
        "needs_review": validation["needs_review"],
        "review_notes": " | ".join(validation["review_notes"]),
        "warnings": " | ".join(validation["warnings"]),
    })

    if validation["needs_review"]:
        export_review_json(review_path, {
            "audit": audit,
            "mapped": mapped,
            "validation": validation,
            "decisions": decisions,
        })
    else:
        remove_review_json(review_path)

    move_to_processed(file_path, INPUT_PROCESSED_DIR)
    return mapped, validation


def main():
    ensure_directories([
        INPUT_RAW_DIR, INPUT_PROCESSED_DIR, OUTPUT_JSON_DIR, OUTPUT_CSV_DIR,
        OUTPUT_REVIEW_DIR, OUTPUT_LOGS_DIR,
    ])
    files = get_input_files(INPUT_RAW_DIR)
    if not files:
        print("No files found in input/raw")
        return 0

    logger = _logger()
    textract = TextractClient()
    failures = 0
    for file_path in files:
        print(f"Processing: {file_path.name}")
        try:
            _, validation = process_file(file_path, textract)
            if validation["needs_review"]:
                state = "REVIEW REQUIRED"
            elif validation["has_warnings"]:
                state = "VERIFIED WITH WARNINGS"
            else:
                state = "VERIFIED"
            print(f"Result: {state}")
            logger.info("Processed %s: %s", file_path.name, state)
        except Exception as exc:
            failures += 1
            print(f"ERROR processing {file_path.name}: {exc}")
            logger.error("Failed %s: %s\n%s", file_path.name, exc, traceback.format_exc())
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
