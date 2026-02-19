"""Learning engine: store and load human feedback for future scoring influence."""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, List

from app.models import EventGroup


def store_feedback(
    original_group: EventGroup,
    user_decision: str,
    file_path: str = "feedback.json",
) -> None:
    """Append one feedback record to the JSON file.

    Stores application, classification_before (from group), classification_after
    (user_decision), and timestamp (ISO UTC). Creates parent dirs if needed.
    If file exists, appends to existing list; otherwise starts new list.

    Args:
        original_group: The group the user overrode (application, classification).
        user_decision: Override value: "include", "review", or "ignore".
        file_path: Path to JSON file (default feedback.json in cwd).
    """
    record: dict[str, Any] = {
        "application": original_group.application,
        "classification_before": original_group.classification,
        "classification_after": user_decision,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    path = Path(file_path)
    existing: List[dict[str, Any]] = []
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                existing = data
        except (json.JSONDecodeError, OSError):
            existing = []
    existing.append(record)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(existing, f, indent=2, ensure_ascii=False)


def load_feedback(file_path: str = "feedback.json") -> List[dict]:
    """Load all feedback records from the JSON file.

    Each record has application, classification_before, classification_after, timestamp.
    Intended for future use in scoring (e.g. intelligent_filter).

    Args:
        file_path: Path to JSON file (default feedback.json in cwd).

    Returns:
        List of feedback dicts; empty list if file missing or invalid.
    """
    path = Path(file_path)
    if not path.exists():
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return data
        return []
    except (json.JSONDecodeError, OSError):
        return []
