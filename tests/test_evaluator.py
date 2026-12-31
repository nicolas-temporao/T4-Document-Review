import json
import tempfile
import unittest
from pathlib import Path

from src.evaluator import evaluate_outputs


class EvaluatorTests(unittest.TestCase):
    def test_counts_false_accepts_and_abstentions_separately(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            truth = root / "truth.json"
            outputs = root / "outputs"
            outputs.mkdir()
            truth.write_text(json.dumps({"documents": {"one.png": {
                "tax_year": "2025",
                "province_of_employment": "ON",
                "box_14_employment_income": "100.00",
            }}}), encoding="utf-8")
            (outputs / "one.json").write_text(json.dumps({"mapped": {
                "tax_year": "2025",
                "province_of_employment": "QC",
                "box_14_employment_income": "",
            }}), encoding="utf-8")

            result = evaluate_outputs(truth, outputs)

        self.assertEqual(result["correct_accepts"], 1)
        self.assertEqual(result["false_accepts"], 1)
        self.assertEqual(result["abstentions"], 1)


if __name__ == "__main__":
    unittest.main()
