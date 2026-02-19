"""Intelligent group filtering: score groups and recommend include/review/ignore."""

from typing import List

from app.models import EventGroup


def score_group(group: EventGroup) -> EventGroup:
    """Assign confidence_score and recommended_action from classification.

    process → 0.9, include
    support → 0.6, review
    ignore → 0.2, ignore

    Args:
        group: EventGroup with classification set (e.g. from group_events).

    Returns:
        New EventGroup with confidence_score and recommended_action set.
    """
    if group.classification == "process":
        return group.model_copy(update={"confidence_score": 0.9, "recommended_action": "include"})
    if group.classification == "support":
        return group.model_copy(update={"confidence_score": 0.6, "recommended_action": "review"})
    # ignore
    return group.model_copy(update={"confidence_score": 0.2, "recommended_action": "ignore"})


def apply_intelligent_filter(groups: List[EventGroup]) -> List[EventGroup]:
    """Score all groups with confidence and recommended action.

    Args:
        groups: List of EventGroup (e.g. from group_events).

    Returns:
        New list of EventGroup with confidence_score and recommended_action set.
    """
    return [score_group(g) for g in groups]
