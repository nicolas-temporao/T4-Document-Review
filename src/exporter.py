from pathlib import Path
import json
import os
import tempfile
from datetime import datetime, timezone

import pandas as pd


def _atomic_write_text(output_path: Path, text: str) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temp_name = tempfile.mkstemp(dir=output_path.parent, suffix=".tmp")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
        os.replace(temp_name, output_path)
    except Exception:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def export_json(output_path: Path, data: dict) -> None:
    _atomic_write_text(output_path, json.dumps(data, indent=2, ensure_ascii=False))


def export_csv_row(csv_path: Path, row: dict) -> None:
    """Upsert by source file so retries cannot duplicate a person's T4."""
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    new = pd.DataFrame([row])
    if csv_path.exists():
        try:
            existing = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
        except pd.errors.ParserError:
            # Pre-v2 versions appended rows after the schema changed. Preserve that
            # file for audit/recovery and begin a valid v2 CSV.
            timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            backup = csv_path.with_name(
                f"{csv_path.stem}.legacy-{timestamp}{csv_path.suffix}"
            )
            counter = 1
            while backup.exists():
                backup = csv_path.with_name(
                    f"{csv_path.stem}.legacy-{timestamp}-{counter}{csv_path.suffix}"
                )
                counter += 1
            csv_path.replace(backup)
            combined = new
        else:
            if "source_file" in existing.columns and row.get("source_file"):
                existing = existing[existing["source_file"] != row["source_file"]]
            combined = pd.concat([existing, new], ignore_index=True, sort=False)
    else:
        combined = new
    _atomic_write_text(csv_path, combined.to_csv(index=False))


def export_review_json(output_path: Path, data: dict) -> None:
    export_json(output_path, data)


def remove_review_json(output_path: Path) -> None:
    if output_path.exists():
        output_path.unlink()
