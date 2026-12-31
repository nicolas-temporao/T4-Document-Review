import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import src.main as pipeline
from src.field_rules import VERIFIED_FIELDS


class FakeTextract:
    def analyze_document_forms(self, _path):
        return {"Blocks": [
            {"Id": "line1", "BlockType": "LINE", "Text": "2025"},
            {"Id": "word1", "BlockType": "WORD", "Text": "2025"},
        ]}


def verifier(_path, _lines):
    fields = {
        field: {"value": "", "confidence": "none", "label_visible": False, "evidence": ""}
        for field in VERIFIED_FIELDS
    }
    fields["tax_year"] = {
        "value": "2025",
        "confidence": "high",
        "label_visible": True,
        "evidence": "Year 2025 is visible",
    }
    return {"status": "ok", "model": "test-model", "fields": fields}


class PipelineIntegrationTests(unittest.TestCase):
    def test_offline_pipeline_writes_review_and_moves_source(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            raw = root / "raw"
            processed = root / "processed"
            json_dir = root / "json"
            csv_dir = root / "csv"
            review_dir = root / "review"
            raw.mkdir()
            source = raw / "sample.png"
            source.write_bytes(b"not-used-by-mocks")

            patches = [
                patch.object(pipeline, "INPUT_PROCESSED_DIR", processed),
                patch.object(pipeline, "OUTPUT_JSON_DIR", json_dir),
                patch.object(pipeline, "OUTPUT_CSV_DIR", csv_dir),
                patch.object(pipeline, "OUTPUT_REVIEW_DIR", review_dir),
            ]
            for active_patch in patches:
                active_patch.start()
            try:
                mapped, validation = pipeline.process_file(source, FakeTextract(), verifier)
            finally:
                for active_patch in reversed(patches):
                    active_patch.stop()

            self.assertEqual(mapped["tax_year"], "2025")
            self.assertTrue(validation["needs_review"])
            self.assertFalse(source.exists())
            self.assertTrue((processed / "sample.png").exists())
            self.assertTrue((review_dir / "sample_review.json").exists())
            debug = json.loads((json_dir / "sample.json").read_text(encoding="utf-8"))
            self.assertEqual(debug["decisions"]["tax_year"]["status"], "accepted")
            self.assertEqual(debug["audit"]["pipeline_version"], "2.1.0")
            self.assertEqual(len(debug["audit"]["source_sha256"]), 64)

    def test_verifier_outage_leaves_source_in_raw(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "sample.png"
            source.write_bytes(b"sample")

            def unavailable(_path, _lines):
                return {"status": "unavailable", "error": "temporary outage", "fields": {}}

            with self.assertRaises(pipeline.VerificationUnavailableError):
                pipeline.process_file(source, FakeTextract(), unavailable)
            self.assertTrue(source.exists())


if __name__ == "__main__":
    unittest.main()
