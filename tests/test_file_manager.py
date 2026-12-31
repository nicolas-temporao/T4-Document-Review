import tempfile
import unittest
from pathlib import Path

from src.file_manager import move_to_processed


class FileManagerTests(unittest.TestCase):
    def test_existing_processed_file_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            raw = root / "raw"
            processed = root / "processed"
            raw.mkdir()
            processed.mkdir()
            source = raw / "sample.png"
            existing = processed / "sample.png"
            source.write_bytes(b"new")
            existing.write_bytes(b"old")

            destination = move_to_processed(source, processed)

            self.assertEqual(existing.read_bytes(), b"old")
            self.assertEqual(destination.name, "sample.duplicate-1.png")
            self.assertEqual(destination.read_bytes(), b"new")


if __name__ == "__main__":
    unittest.main()
