"""Abstraction engine: merge typing sequences and rule-based step abstraction."""

from typing import Any, List

from app.models import CKPStep, NormalizedEvent


def _target_contains(step: CKPStep, *substrings: str) -> bool:
    """True if step target identifier (or str target) contains any substring, case-insensitive."""
    raw = step.target
    if isinstance(raw, dict):
        ident = raw.get("identifier") or ""
    else:
        ident = raw or ""
    text = str(ident).lower()
    return any(s.lower() in text for s in substrings)


def _get_identifier(step: CKPStep) -> str:
    """Step target as identifier string."""
    raw = step.target
    if isinstance(raw, dict):
        return str(raw.get("identifier", ""))
    return str(raw or "")


def _signature(step: CKPStep) -> tuple[str, str]:
    """Simplified signature for pattern matching: (action, target identifier)."""
    return (step.action, _get_identifier(step))


def merge_typing_sequences(events: List[NormalizedEvent]) -> List[NormalizedEvent]:
    """Merge consecutive type actions on the same target in the same application.

    For each run of events where action=="type", same target, same application,
    and consecutive in sequence: merge values into one string and keep the
    earliest timestamp. Other actions are left unchanged. Deterministic.

    Args:
        events: Normalized events in sequence order.

    Returns:
        New list; type runs collapsed to one event per run.
    """
    if not events:
        return []

    result: List[NormalizedEvent] = []
    i = 0
    while i < len(events):
        ev = events[i]
        if ev.action != "type":
            result.append(ev)
            i += 1
            continue
        run = [ev]
        j = i + 1
        while j < len(events):
            n = events[j]
            if n.action != "type" or n.target != ev.target or n.application != ev.application:
                break
            run.append(n)
            j += 1
        merged_value = "".join(e.value or "" for e in run)
        merged = run[0].model_copy(update={"value": merged_value if merged_value else None})
        result.append(merged)
        i = j
    return result


def abstract_steps(steps: List[CKPStep]) -> List[CKPStep]:
    """Apply rule-based abstractions (e.g. LOGIN pattern).

    Replaces matching 3-step sequences with a single step (e.g. action="login")
    and renumbers step_id to 1..N.

    Args:
        steps: CKP steps from build_steps.

    Returns:
        New list of CKPStep (possibly shorter); step_id renumbered.
    """
    if not steps or len(steps) < 3:
        return steps

    result: List[CKPStep] = []
    i = 0
    while i < len(steps):
        if i + 2 < len(steps):
            a, b, c = steps[i], steps[i + 1], steps[i + 2]
            # LOGIN: type→user, type→pass, click→login/submit
            if (
                a.action == "type"
                and _target_contains(a, "user")
                and b.action == "type"
                and _target_contains(b, "pass")
                and c.action == "click"
                and _target_contains(c, "login", "submit")
            ):
                username_val = a.value if isinstance(a.value, str) else ""
                # Mask password; keep username field selector and optional typed value
                value: dict[str, Any] = {
                    "username_field": _get_identifier(a),
                    "password_field": "****",
                }
                if username_val:
                    value["username_value"] = username_val
                result.append(
                    CKPStep(
                        step_id=a.step_id,
                        platform=a.platform,
                        action="login",
                        target={"identifier": "login_flow"},
                        value=value,
                    )
                )
                i += 3
                continue
        result.append(steps[i])
        i += 1

    # Renumber step_id 1, 2, 3, ...
    for k, s in enumerate(result, start=1):
        result[k - 1] = s.model_copy(update={"step_id": str(k)})
    return result


def detect_repeating_patterns(steps: List[CKPStep]) -> List[CKPStep]:
    """Detect consecutive repeating sequences (length >= 3) and replace with repeat_block steps.

    Uses exact match on (action + target identifier). Requires at least 2 full
    repeats of a block of length >= 3. No ML. Renumbers step_id at end.

    Args:
        steps: CKP steps (e.g. after abstract_steps).

    Returns:
        New list with repeated blocks replaced by single repeat_block steps.
    """
    if not steps or len(steps) < 6:
        return steps
    sigs = [_signature(s) for s in steps]
    result: List[CKPStep] = []
    i = 0
    block_num = 1
    while i < len(steps):
        found = False
        # Need at least 2 repeats of a block of length >= 3, so 2*period <= remaining
        max_period = (len(steps) - i) // 2
        for period in range(3, max_period + 1):
            base = sigs[i : i + period]
            count = 1
            while i + (count + 1) * period <= len(steps) and sigs[
                i + count * period : i + (count + 1) * period
            ] == base:
                count += 1
            if count >= 2:
                first = steps[i]
                result.append(
                    CKPStep(
                        step_id=first.step_id,
                        platform=first.platform,
                        action="repeat_block",
                        target={"identifier": f"block_{block_num}"},
                        value={"repeat_count": count},
                    )
                )
                block_num += 1
                i += period * count
                found = True
                break
        if not found:
            result.append(steps[i])
            i += 1
    for k, s in enumerate(result, start=1):
        result[k - 1] = s.model_copy(update={"step_id": str(k)})
    return result
