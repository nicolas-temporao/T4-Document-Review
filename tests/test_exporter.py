import tempfile
import unittest
from pathlib import Path

from src.exporter import export_csv_row, export_json, remove_review_json


class ExporterTests(unittest.TestCase):
    def test_csv_upserts_by_source_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "results.csv"
            export_csv_row(path, {"source_file": "one.png", "tax_year": "2024"})
            export_csv_row(path, {"source_file": "one.png", "tax_year": "2025"})
            lines = path.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 2)
        self.assertIn("2025", lines[1])

    def test_review_file_can_be_removed(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "review.json"
            export_json(path, {"needs_review": True})
            remove_review_json(path)
            self.assertFalse(path.exists())

    def test_malformed_legacy_csv_is_preserved_and_replaced(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "results.csv"
            path.write_text("a,b\n1,2\n3,4,5\n", encoding="utf-8")
            export_csv_row(path, {"source_file": "one.png", "tax_year": "2025"})
            backups = list(Path(directory).glob("results.legacy-*.csv"))
            new_lines = path.read_text(encoding="utf-8").splitlines()

            self.assertEqual(len(backups), 1)
            self.assertIn("3,4,5", backups[0].read_text(encoding="utf-8"))
            self.assertEqual(len(new_lines), 2)
            self.assertIn("one.png", new_lines[1])


if __name__ == "__main__":
    unittest.main()
