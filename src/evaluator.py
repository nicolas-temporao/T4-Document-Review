import argparse
import json
from pathlib import Path

from src.field_rules import FILING_FIELDS, normalize_field


def evaluate_outputs(ground_truth_path: Path, output_dir: Path) -> dict:
    truth = json.loads(ground_truth_path.read_text(encoding="utf-8"))
    correct_accepts = 0
    false_accepts = 0
    abstentions = 0
    correct_blanks = 0
    expected_nonblank = 0
    details = []
    missing_documents = []

    for source_file, expected_fields in truth["documents"].items():
        output_path = output_dir / f"{Path(source_file).stem}.json"
        if not output_path.exists():
            missing_documents.append(source_file)
            continue
        actual_fields = json.loads(output_path.read_text(encoding="utf-8"))["mapped"]

        for field in FILING_FIELDS:
            expected = normalize_field(field, expected_fields.get(field, ""))
            actual = normalize_field(field, actual_fields.get(field, ""))
            if expected:
                expected_nonblank += 1
                if actual == expected:
                    correct_accepts += 1
                elif not actual:
                    abstentions += 1
                    details.append({
                        "source_file": source_file,
                        "field": field,
                        "kind": "abstention",
                        "expected": expected,
                        "actual": "",
                    })
                else:
                    false_accepts += 1
                    details.append({
                        "source_file": source_file,
                        "field": field,
                        "kind": "false_accept",
                        "expected": expected,
                        "actual": actual,
                    })
            elif actual:
                false_accepts += 1
                details.append({
                    "source_file": source_file,
                    "field": field,
                    "kind": "unexpected_value",
                    "expected": "",
                    "actual": actual,
                })
            else:
                correct_blanks += 1

    coverage = correct_accepts / expected_nonblank if expected_nonblank else 0.0
    return {
        "documents": len(truth["documents"]),
        "missing_documents": missing_documents,
        "expected_nonblank_fields": expected_nonblank,
        "correct_accepts": correct_accepts,
        "false_accepts": false_accepts,
        "abstentions": abstentions,
        "correct_blanks": correct_blanks,
        "correct_coverage": coverage,
        "details": details,
    }


def main():
    parser = argparse.ArgumentParser(description="Evaluate T4 outputs against reviewed ground truth")
    parser.add_argument("--ground-truth", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--max-false-accepts", type=int, default=0)
    parser.add_argument("--min-coverage", type=float, default=0.95)
    args = parser.parse_args()

    result = evaluate_outputs(args.ground_truth, args.output_dir)
    print(json.dumps(result, indent=2))
    passed = (
        not result["missing_documents"]
        and result["false_accepts"] <= args.max_false_accepts
        and result["correct_coverage"] >= args.min_coverage
    )
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
