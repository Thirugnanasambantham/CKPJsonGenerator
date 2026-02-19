"""Action mapping logic."""

from datetime import datetime
from typing import Any, List

from app.models import NormalizedEvent

# Actions to drop as noise (e.g. not meaningful for CKP steps)
NOISE_ACTIONS = frozenset({"mousemove", "hover"})

# Consecutive events with same action/target within this window (ms) are deduplicated
DUPLICATE_MS_THRESHOLD = 300


def _parse_timestamp_ms(ts: str) -> float | None:
    """Parse sortable timestamp string to milliseconds since epoch. Returns None if invalid."""
    if not ts or not ts.strip():
        return None
    try:
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        return dt.timestamp() * 1000
    except (ValueError, TypeError):
        return None


def filter_noise(events: List[NormalizedEvent]) -> List[NormalizedEvent]:
    """Remove noise and duplicate consecutive actions.

    - Drops events with action in NOISE_ACTIONS (e.g. mousemove, hover).
    - For consecutive events with the same action and target, keeps only the first
      if their timestamp difference is < 300ms (assumes sortable timestamp strings).

    Args:
        events: List of normalized events (assumed in time order).

    Returns:
        New list with noise removed and consecutive duplicates collapsed.
    """
    out: List[NormalizedEvent] = []
    for ev in events:
        if ev.action in NOISE_ACTIONS:
            continue
        if not out:
            out.append(ev)
            continue
        prev = out[-1]
        if prev.action != ev.action or prev.target != ev.target:
            out.append(ev)
            continue
        prev_ms = _parse_timestamp_ms(prev.timestamp)
        curr_ms = _parse_timestamp_ms(ev.timestamp)
        if prev_ms is None or curr_ms is None:
            out.append(ev)
            continue
        if curr_ms - prev_ms >= DUPLICATE_MS_THRESHOLD:
            out.append(ev)
    return out


def map_actions(data: Any) -> Any:
    """Map source actions to target format.

    Placeholder for future action mapping; currently returns input unchanged.
    """
    return data
