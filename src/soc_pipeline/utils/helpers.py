"""Helper utilities for SOC pipeline."""

from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional


def ensure_path(path: str | Path, is_dir: bool = False) -> Path:
    """Ensure a path exists and return as Path object.

    Args:
        path: File or directory path
        is_dir: If True, create as directory; if False, create parent directory

    Returns:
        Resolved Path object

    Raises:
        ValueError: If path creation fails
    """
    path_obj = Path(path).resolve()

    try:
        if is_dir:
            path_obj.mkdir(parents=True, exist_ok=True)
        else:
            path_obj.parent.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        raise ValueError(f"Failed to create path {path}: {e}") from e

    return path_obj


def safe_get(data: dict[str, Any], key: str, default: Any = None) -> Any:
    """Safely get a value from a dict with dot notation.

    Args:
        data: Dictionary to search
        key: Key to retrieve (supports dot notation like 'user.name')
        default: Default value if key not found

    Returns:
        Value or default
    """
    keys = key.split(".")
    value = data

    for k in keys:
        if isinstance(value, dict):
            value = value.get(k)
            if value is None:
                return default
        else:
            return default

    return value if value is not None else default


def format_timestamp(dt: datetime) -> str:
    """Format datetime as ISO string.

    Args:
        dt: Datetime object

    Returns:
        ISO formatted string
    """
    return dt.isoformat() + "Z" if not str(dt).endswith("Z") else dt.isoformat()


def time_in_window(
    event_time: datetime, window_start: datetime, window_minutes: int = 60
) -> bool:
    """Check if event is within time window.

    Args:
        event_time: Event timestamp
        window_start: Window start time
        window_minutes: Window duration in minutes

    Returns:
        True if event is within window
    """
    window_end = window_start + timedelta(minutes=window_minutes)
    return window_start <= event_time <= window_end


def count_matches(text: str, patterns: list[str]) -> int:
    """Count how many patterns appear in text.

    Args:
        text: Text to search
        patterns: Patterns to find

    Returns:
        Count of matches
    """
    if not text:
        return 0
    return sum(1 for pattern in patterns if pattern.lower() in text.lower())
