from pathlib import Path
import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_RAW_DIR = BASE_DIR / "input" / "raw"
INPUT_PROCESSED_DIR = BASE_DIR / "input" / "processed"
INPUT_SAMPLES_DIR = BASE_DIR / "input" / "samples"

OUTPUT_JSON_DIR = BASE_DIR / "output" / "json"
OUTPUT_CSV_DIR = BASE_DIR / "output" / "csv"
OUTPUT_REVIEW_DIR = BASE_DIR / "output" / "review"
OUTPUT_LOGS_DIR = BASE_DIR / "output" / "logs"

AWS_REGION = os.getenv("AWS_DEFAULT_REGION", "ca-central-1")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-5.6-sol")
OPENAI_REASONING_EFFORT = os.getenv("OPENAI_REASONING_EFFORT", "high")
AI_VERIFICATION_ENABLED = os.getenv("AI_VERIFICATION_ENABLED", "true").lower() in {
    "1", "true", "yes", "on"
}

SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".pdf", ".tiff", ".tif"}

# Confidence threshold for fields you do not fully trust
MIN_CONFIDENCE = 80.0
