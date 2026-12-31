import base64
import json
import mimetypes
import os
from pathlib import Path

from config.settings import (
    AI_VERIFICATION_ENABLED,
    OPENAI_MODEL,
    OPENAI_REASONING_EFFORT,
)
from src.field_rules import VERIFIED_FIELDS


SUPPORTED_VISION_MIME_TYPES = {"image/png", "image/jpeg", "image/webp"}


def _field_schema() -> dict:
    return {
        "type": "object",
        "properties": {
            "value": {"type": "string"},
            "confidence": {"type": "string", "enum": ["high", "medium", "low", "none"]},
            "label_visible": {"type": "boolean"},
            "evidence": {"type": "string"},
        },
        "required": ["value", "confidence", "label_visible", "evidence"],
        "additionalProperties": False,
    }


def _response_schema() -> dict:
    return {
        "type": "object",
        "properties": {
            "is_t4": {"type": "boolean"},
            "fields": {
                "type": "object",
                "properties": {field: _field_schema() for field in VERIFIED_FIELDS},
                "required": list(VERIFIED_FIELDS),
                "additionalProperties": False,
            },
        },
        "required": ["is_t4", "fields"],
        "additionalProperties": False,
    }


def _data_url(path: Path) -> str:
    mime_type, _ = mimetypes.guess_type(path.name)
    if mime_type not in SUPPORTED_VISION_MIME_TYPES:
        raise ValueError(
            f"Visual verification supports PNG/JPEG/WebP only; got {mime_type or path.suffix}"
        )
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime_type};base64,{encoded}"


def verify_t4(image_path, textract_lines, client=None) -> dict:
    path = Path(image_path)
    if not AI_VERIFICATION_ENABLED:
        return {"status": "unavailable", "error": "AI verification is disabled", "fields": {}}

    try:
        image_url = _data_url(path)
    except (OSError, ValueError) as exc:
        return {"status": "unavailable", "error": str(exc), "fields": {}}

    if client is None:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            return {"status": "unavailable", "error": "OPENAI_API_KEY is not configured", "fields": {}}
        from openai import OpenAI
        client = OpenAI(api_key=api_key)

    prompt = (
        "Read this Canadian T4 independently. Transcribe a field only when its printed "
        "box number or label and the complete value are clearly visible and associated. "
        "Use an empty value and confidence 'none' for absent, obscured, ambiguous, or cut-off "
        "fields. Never infer a value from another field. Evidence must be a short literal "
        "description of the visible label and value; do not include reasoning. Do not assume "
        "that a box is present merely because it normally appears on a T4."
    )

    try:
        response = client.responses.create(
            model=OPENAI_MODEL,
            reasoning={"effort": OPENAI_REASONING_EFFORT},
            store=False,
            input=[{
                "role": "user",
                "content": [
                    {"type": "input_text", "text": prompt},
                    {"type": "input_image", "image_url": image_url, "detail": "original"},
                ],
            }],
            text={
                "format": {
                    "type": "json_schema",
                    "name": "t4_visual_verification",
                    "strict": True,
                    "schema": _response_schema(),
                }
            },
        )
        payload = json.loads(response.output_text)
    except Exception as exc:
        return {
            "status": "unavailable",
            "error": f"Visual verification failed: {type(exc).__name__}",
            "fields": {},
        }

    if not payload.get("is_t4"):
        return {"status": "unavailable", "error": "Document was not visually confirmed as a T4", "fields": {}}
    return {
        "status": "ok",
        "model": getattr(response, "model", OPENAI_MODEL),
        "response_id": getattr(response, "id", None),
        "fields": payload["fields"],
    }
