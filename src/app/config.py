"""Application configuration."""

from typing import Any

# App classification for context grouping. Matching is case-insensitive.
APP_CLASSIFICATION: dict[str, list[str]] = {
    "PROCESS_APPS": ["chrome", "sap", "erp_app"],
    "SUPPORT_APPS": ["teams", "outlook", "notepad++"],
    "IGNORE_APPS": ["system"],
}


def get_config() -> dict[str, Any]:
    """Return application configuration. Placeholder for future settings."""
    return {}
