"""CKP structure builder."""

from typing import Any, List

from app.models import CKPProcess, CKPStep


def build_ckp_process(steps: List[CKPStep], process_name: str) -> CKPProcess:
    """Build a CKPProcess from steps and process name.

    environment_type is "hybrid" if steps include both web and desktop,
    otherwise the single platform (e.g. "web" or "desktop").
    metadata includes source, total_steps, and version.

    Args:
        steps: CKP steps (e.g. after abstraction and pattern detection).
        process_name: Display name for the process.

    Returns:
        CKPProcess with process_name, environment_type, steps, and metadata.
    """
    platforms = {s.platform for s in steps}
    if "web" in platforms and "desktop" in platforms:
        environment_type = "hybrid"
    elif platforms:
        environment_type = next(iter(platforms))
    else:
        environment_type = "web"

    metadata: dict[str, Any] = {
        "source": "epiplex_recorder",
        "total_steps": len(steps),
        "version": "1.0",
    }

    return CKPProcess(
        process_name=process_name,
        environment_type=environment_type,
        steps=steps,
        metadata=metadata,
    )


def build_ckp(data: Any) -> Any:
    """Build full CKP document (workflow_graph, etc.). Placeholder for future use."""
    return data
