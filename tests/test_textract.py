import base64
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from src.ai_verifier import VERIFIED_FIELDS, verify_t4


class FakeResponses:
    def __init__(self, payload):
        self.payload = payload
        self.request = None

    def create(self, **kwargs):
        self.request = kwargs
        return SimpleNamespace(
            output_text=json.dumps(self.payload),
            id="resp_test",
            model="gpt-test-snapshot",
        )


class AiVerifierTests(unittest.TestCase):
    def payload(self):
        blank = {"value": "", "confidence": "none", "label_visible": False, "evidence": ""}
        return {"is_t4": True, "fields": {field: dict(blank) for field in VERIFIED_FIELDS}}

    def test_uses_correct_jpeg_mime_and_structured_schema(self):
        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory) / "slip.jpg"
            image.write_bytes(b"fake-jpeg")
            responses = FakeResponses(self.payload())
            client = SimpleNamespace(responses=responses)
            result = verify_t4(image, ["T4"], client=client)

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["response_id"], "resp_test")
        self.assertEqual(result["model"], "gpt-test-snapshot")
        image_url = responses.request["input"][0]["content"][1]["image_url"]
        self.assertTrue(image_url.startswith("data:image/jpeg;base64,"))
        self.assertEqual(base64.b64decode(image_url.split(",", 1)[1]), b"fake-jpeg")
        self.assertTrue(responses.request["text"]["format"]["strict"])

    def test_pdf_abstains_without_api_call(self):
        with tempfile.TemporaryDirectory() as directory:
            document = Path(directory) / "slip.pdf"
            document.write_bytes(b"%PDF")
            result = verify_t4(document, [], client=SimpleNamespace())
        self.assertEqual(result["status"], "unavailable")
        self.assertIn("supports PNG/JPEG/WebP only", result["error"])


if __name__ == "__main__":
    unittest.main()
