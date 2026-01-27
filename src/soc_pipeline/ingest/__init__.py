"""Data ingestion for SOC pipeline."""

import json
from pathlib import Path
from typing import Optional

from soc_pipeline.utils import get_logger

logger = get_logger(__name__)


def load_json_file(file_path: str | Path) -> list[dict]:
    """Load a JSON file containing a list of events.

    Args:
        file_path: Path to JSON file

    Returns:
        List of event dictionaries

    Raises:
        FileNotFoundError: If file doesn't exist
        json.JSONDecodeError: If file is not valid JSON
        ValueError: If JSON content is not a list
    """
    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise json.JSONDecodeError(f"Invalid JSON in {file_path}: {e.msg}", e.doc, e.pos) from e

    if not isinstance(data, list):
        raise ValueError(f"JSON file must contain a list, got {type(data).__name__}")

    logger.debug(f"Loaded {len(data)} events from {file_path}")
    return data


def load_jsonl_file(file_path: str | Path) -> list[dict]:
    """Load a JSONL file (one JSON object per line).

    Args:
        file_path: Path to JSONL file

    Returns:
        List of event dictionaries

    Raises:
        FileNotFoundError: If file doesn't exist
        json.JSONDecodeError: If a line is not valid JSON
    """
    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    events = []
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if not line:  # Skip empty lines
                    continue
                try:
                    event = json.loads(line)
                    if not isinstance(event, dict):
                        logger.warning(f"Line {line_num} is not a JSON object, skipping")
                        continue
                    events.append(event)
                except json.JSONDecodeError as e:
                    raise json.JSONDecodeError(
                        f"Invalid JSON at line {line_num} in {file_path}: {e.msg}", e.doc, e.pos
                    ) from e
    except UnicodeDecodeError as e:
        raise ValueError(f"File encoding error in {file_path}: {e}") from e

    logger.debug(f"Loaded {len(events)} events from {file_path}")
    return events


def load_events(
    file_path: str | Path, format: Optional[str] = None
) -> list[dict]:
    """Load events from a JSON or JSONL file.

    Args:
        file_path: Path to file
        format: File format ('json', 'jsonl', or None to auto-detect)

    Returns:
        List of event dictionaries

    Raises:
        FileNotFoundError: If file doesn't exist
        ValueError: If format cannot be determined or file format is invalid
    """
    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    # Auto-detect format if not specified
    if format is None:
        if file_path.suffix.lower() == ".jsonl":
            format = "jsonl"
        elif file_path.suffix.lower() == ".json":
            format = "json"
        else:
            raise ValueError(f"Cannot auto-detect format for file: {file_path}")

    format = format.lower()

    if format == "json":
        return load_json_file(file_path)
    elif format == "jsonl":
        return load_jsonl_file(file_path)
    else:
        raise ValueError(f"Unsupported format: {format}. Supported: 'json', 'jsonl'")


def load_dataset(
    dataset_path: str | Path, format: Optional[str] = None, pattern: str = "*"
) -> list[dict]:
    """Load all events from a dataset directory.

    Args:
        dataset_path: Path to dataset directory
        format: File format to load ('json', 'jsonl', or None to load both)
        pattern: Glob pattern for files to load (default: '*')

    Returns:
        Combined list of all events from matching files

    Raises:
        FileNotFoundError: If directory doesn't exist
    """
    dataset_path = Path(dataset_path)

    if not dataset_path.exists():
        raise FileNotFoundError(f"Dataset directory not found: {dataset_path}")

    if not dataset_path.is_dir():
        raise ValueError(f"Path is not a directory: {dataset_path}")

    all_events = []
    file_count = 0
    error_count = 0
    loaded_files = set()  # Track already loaded files

    # Determine which file extensions to load
    extensions = []
    if format is None:
        extensions = [".json", ".jsonl"]
    elif format.lower() == "json":
        extensions = [".json"]
    elif format.lower() == "jsonl":
        extensions = [".jsonl"]
    else:
        raise ValueError(f"Unsupported format: {format}")

    # Build glob patterns
    glob_patterns = []
    if pattern == "*":
        # Load from current and all subdirectories
        for ext in extensions:
            glob_patterns.append(f"**/*{ext}")
    else:
        # Use provided pattern with extensions
        for ext in extensions:
            if pattern.endswith(ext):
                glob_patterns.append(pattern)
            else:
                glob_patterns.append(f"{pattern}*{ext}")

    # Load files
    for glob_pattern in glob_patterns:
        for file_path in dataset_path.glob(glob_pattern):
            if not file_path.is_file():
                continue

            # Avoid loading same file twice
            file_key = str(file_path.resolve())
            if file_key in loaded_files:
                continue
            loaded_files.add(file_key)

            try:
                fmt = "jsonl" if file_path.suffix.lower() == ".jsonl" else "json"
                events = load_events(file_path, format=fmt)
                all_events.extend(events)
                file_count += 1
                logger.info(f"Loaded {len(events)} events from {file_path.name}")
            except (FileNotFoundError, json.JSONDecodeError, ValueError) as e:
                error_count += 1
                logger.error(f"Error loading {file_path.name}: {e}")

    logger.info(f"Loaded {len(all_events)} events from {file_count} files ({error_count} errors)")
    return all_events



__all__ = [
    "load_json_file",
    "load_jsonl_file",
    "load_events",
    "load_dataset",
]

