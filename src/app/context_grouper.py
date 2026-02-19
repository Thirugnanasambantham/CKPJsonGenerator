"""Context grouping: group consecutive events by application, window/URL, and idle gaps."""

from datetime import datetime
from typing import List

from app.config import APP_CLASSIFICATION
from app.models import EventGroup, NormalizedEvent

# Gap above this (ms) starts a new group (idle-time segmentation)
IDLE_MS_THRESHOLD = 2 * 60 * 1000  # 2 minutes


def _parse_timestamp_ms(ts: str) -> float | None:
    """Parse sortable timestamp string to milliseconds since epoch. Returns None if invalid."""
    if not ts or not ts.strip():
        return None
    try:
        dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
        return dt.timestamp() * 1000
    except (ValueError, TypeError):
        return None


def _classify_application(application: str) -> str:
    """Return classification: process, support, or ignore. Matching is case-insensitive."""
    key = (application or "").strip().lower()
    process = [a.lower() for a in APP_CLASSIFICATION.get("PROCESS_APPS", [])]
    support = [a.lower() for a in APP_CLASSIFICATION.get("SUPPORT_APPS", [])]
    ignore = [a.lower() for a in APP_CLASSIFICATION.get("IGNORE_APPS", [])]
    if key in ignore:
        return "ignore"
    if key in support:
        return "support"
    if key in process:
        return "process"
    return "process"


def group_events(events: List[NormalizedEvent]) -> List[EventGroup]:
    """Group consecutive events by same application, same window_or_url, and idle time.

    A new group is started when application/window changes or when the time gap
    between consecutive events exceeds IDLE_MS_THRESHOLD (default 2 minutes).
    Each group is assigned a classification (process, support, ignore) from
    APP_CLASSIFICATION. group_id is incremental from 1.

    Args:
        events: Normalized events in sequence order.

    Returns:
        List of EventGroup; each has group_id, application, environment,
        classification, and events. confidence_score/recommended_action are not set here.
    """
    if not events:
        return []

    groups: List[EventGroup] = []
    current_events: List[NormalizedEvent] = [events[0]]
    current_app = (events[0].application or "").strip()
    current_window = (events[0].window_or_url or "").strip()
    current_env = events[0].environment
    group_id = 1

    for ev in events[1:]:
        app = (ev.application or "").strip()
        window = (ev.window_or_url or "").strip()

        last_ms = _parse_timestamp_ms(current_events[-1].timestamp)
        curr_ms = _parse_timestamp_ms(ev.timestamp)
        idle_gap = (curr_ms - last_ms) if (last_ms is not None and curr_ms is not None) else None
        idle_exceeds = idle_gap is not None and idle_gap > IDLE_MS_THRESHOLD

        if (app == current_app and window == current_window) and not idle_exceeds:
            current_events.append(ev)
        else:
            classification = _classify_application(current_app)
            groups.append(
                EventGroup(
                    group_id=group_id,
                    application=current_app or "",
                    environment=current_env,
                    classification=classification,
                    events=current_events.copy(),
                )
            )
            group_id += 1
            current_events = [ev]
            current_app = app
            current_window = window
            current_env = ev.environment

    classification = _classify_application(current_app)
    groups.append(
        EventGroup(
            group_id=group_id,
            application=current_app or "",
            environment=current_env,
            classification=classification,
            events=current_events,
        )
    )
    return groups
