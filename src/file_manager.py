from pathlib import Path
import shutil
from config.settings import SUPPORTED_EXTENSIONS


def ensure_directories(paths: list[Path]) -> None:
    for path in paths:
        path.mkdir(parents=True, exist_ok=True)


def get_input_files(input_dir: Path) -> list[Path]:
    if not input_dir.exists():
        return []

    files = []
    for file_path in input_dir.iterdir():
        if file_path.is_file() and file_path.suffix.lower() in SUPPORTED_EXTENSIONS:
            files.append(file_path)

    return sorted(files)


def move_to_processed(source_file: Path, processed_dir: Path) -> Path:
    processed_dir.mkdir(parents=True, exist_ok=True)
    destination = processed_dir / source_file.name
    if destination.exists():
        counter = 1
        while destination.exists():
            destination = processed_dir / (
                f"{source_file.stem}.duplicate-{counter}{source_file.suffix}"
            )
            counter += 1
    shutil.move(str(source_file), str(destination))
    return destination
