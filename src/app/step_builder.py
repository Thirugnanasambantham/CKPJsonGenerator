"""Step building logic."""

from typing import Any, List

from app.models import CKPStep, NormalizedEvent


def build_steps(events: List[NormalizedEvent]) -> List[CKPStep]:
    """Convert normalized events into CKP steps.

    Sequential step_id from 1, platform from environment, action from event.
    Target is a dict with "identifier" and "type". Value included only if present.
    No grouping or abstraction.

    Args:
        events: Normalized events (e.g. from include groups only).

    Returns:
        List of CKPStep with step_id 1..N, platform, action, target dict, optional value.
    """
    steps: List[CKPStep] = []
    for i, ev in enumerate(events, start=1):
        target: dict[str, Any] = {
            "identifier": ev.target,
            "type": ev.target_type,
        }
        kwargs: dict[str, Any] = {
            "step_id": str(i),
            "platform": ev.environment,
            "action": ev.action,
            "target": target,
        }
        if ev.value is not None:
            kwargs["value"] = ev.value
        steps.append(CKPStep(**kwargs))
    return steps
