"""Data normalization logic."""

from typing import List

import pandas as pd

from app.models import NormalizedEvent


def detect_environment(df: pd.DataFrame) -> str:
    """Detect environment from DataFrame columns.

    Returns "web" if a "url" column exists, otherwise "desktop".
    """
    if "url" in df.columns:
        return "web"
    return "desktop"


def normalize_events(df: pd.DataFrame) -> List[NormalizedEvent]:
    """Normalize each row into a NormalizedEvent.

    Web: browser → application, url → window_or_url, element_id or element_xpath → target.
    Desktop: application → application, window_title → window_or_url, control_name → target.
    Action is converted to lowercase. No filtering or abstraction.

    Args:
        df: DataFrame with columns per detect_environment (url → web else desktop).

    Returns:
        One NormalizedEvent per row; optional timestamp, target_type, value when columns present.
    """
    environment = detect_environment(df)
    events: List[NormalizedEvent] = []

    for _, row in df.iterrows():
        action = str(row.get("action", "")).lower()

        if environment == "web":
            application = str(row.get("browser", ""))
            window_or_url = str(row.get("url", ""))
            target = str(row.get("element_id", "") or row.get("element_xpath", ""))
        else:
            application = str(row.get("application", ""))
            window_or_url = str(row.get("window_title", ""))
            target = str(row.get("control_name", ""))

        timestamp = str(row.get("timestamp", "")) if "timestamp" in df.columns else ""
        target_type = (
            str(row["target_type"]) if "target_type" in df.columns and pd.notna(row.get("target_type")) else None
        )
        raw_value = row.get("value") if "value" in df.columns else None
        value = str(raw_value) if raw_value is not None and pd.notna(raw_value) else None

        events.append(
            NormalizedEvent(
                timestamp=timestamp,
                environment=environment,
                application=application,
                window_or_url=window_or_url,
                action=action,
                target=target,
                target_type=target_type,
                value=value,
                metadata={},
            )
        )

    return events
