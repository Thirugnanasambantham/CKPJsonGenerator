"""Streamlit review UI: upload CSV, review groups (HITL), finalize & export CKP JSON.

Pipeline: load CSV → normalize → filter noise → merge typing → group → score.
User overrides per-group action (include/review/ignore), then Finalize builds
steps, applies abstraction and pattern detection, and exports JSON.
Overrides are stored via learning_engine for future scoring.
"""

import json
import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

from app.abstraction_engine import abstract_steps, detect_repeating_patterns, merge_typing_sequences
from app.action_mapper import filter_noise
from app.ckp_builder import build_ckp_process
from app.context_grouper import group_events
from app.csv_loader import load_csv
from app.intelligent_filter import apply_intelligent_filter
from app.learning_engine import store_feedback
from app.models import EventGroup, NormalizedEvent
from app.normalizer import normalize_events
from app.step_builder import build_steps


def _events_to_df(events: list[NormalizedEvent]) -> pd.DataFrame:
    """Build a DataFrame for displaying events in a group (read-only table).

    Args:
        events: NormalizedEvent list for one group.

    Returns:
        DataFrame with columns timestamp, action, target, value.
    """
    rows = [
        {"timestamp": e.timestamp, "action": e.action, "target": e.target, "value": e.value or ""}
        for e in events
    ]
    return pd.DataFrame(rows)


def run() -> None:
    """Main entry: render upload, group list with overrides, finalize button, and export."""
    st.set_page_config(page_title="CKP Review", layout="wide")
    st.title("CKP Review — Group selection & export")

    # Session state: groups (from pipeline), process_name, export_json, overrides
    if "groups" not in st.session_state:
        st.session_state["groups"] = None
    if "process_name" not in st.session_state:
        st.session_state["process_name"] = "CKP Process"
    if "export_json" not in st.session_state:
        st.session_state["export_json"] = None
    if "uploaded_name" not in st.session_state:
        st.session_state["uploaded_name"] = None
    if "group_overrides" not in st.session_state:
        st.session_state["group_overrides"] = {}

    uploaded = st.file_uploader("Upload CSV", type=["csv"], help="Epiplex or compatible CSV")
    process_name = st.text_input("Process name", value=st.session_state["process_name"], key="process_name_input")
    st.session_state["process_name"] = process_name

    # On new file: run pipeline up to scoring, store groups, clear export and overrides
    if uploaded is not None:
        run_pipeline = st.session_state["uploaded_name"] != uploaded.name
        if run_pipeline:
            with tempfile.NamedTemporaryFile(mode="wb", suffix=".csv", delete=False) as tmp:
                tmp.write(uploaded.read())
                tmp_path = tmp.name
            try:
                df = load_csv(tmp_path)
            except (FileNotFoundError, ValueError) as e:
                st.error(str(e))
            else:
                events = normalize_events(df)
                events = filter_noise(events)
                events = merge_typing_sequences(events)
                if not events:
                    st.warning("No events remaining after filtering.")
                else:
                    groups = group_events(events)
                    groups = apply_intelligent_filter(groups)
                    st.session_state["groups"] = groups
                    st.session_state["uploaded_name"] = uploaded.name
                    st.session_state["export_json"] = None
                    st.session_state["group_overrides"] = {}
                    st.rerun()
            finally:
                Path(tmp_path).unlink(missing_ok=True)

    groups: list[EventGroup] | None = st.session_state["groups"]
    if groups is None or len(groups) == 0:
        st.info("Upload a CSV to run the pipeline and see groups.")
        return

    overrides: dict[int, str] = st.session_state["group_overrides"]

    # One expander per group: summary, override dropdown, events table
    st.subheader("Groups — override action then finalize")
    for g in groups:
        effective = overrides.get(g.group_id, g.recommended_action)
        with st.expander(
            f"**Group {g.group_id}** — {g.application} | {g.classification} | "
            f"confidence {g.confidence_score:.2f} | → {effective}"
        ):
            st.write("**Application:**", g.application)
            st.write("**Classification:**", g.classification)
            st.write("**Confidence score:**", f"{g.confidence_score:.2f}")
            st.write("**Recommended action:**", g.recommended_action)
            override = st.selectbox(
                "Override action",
                options=["include", "review", "ignore"],
                index=["include", "review", "ignore"].index(overrides.get(g.group_id, g.recommended_action)),
                key=f"override_{g.group_id}",
            )
            if override != overrides.get(g.group_id, g.recommended_action):
                st.session_state["group_overrides"] = {**st.session_state["group_overrides"], g.group_id: override}
                overrides = st.session_state["group_overrides"]
            st.write("**Events in this group:**")
            st.data_editor(_events_to_df(g.events), use_container_width=True, disabled=True)

    st.divider()
    # On Finalize: persist overrides as feedback, then build steps only from "include" groups
    if st.button("Finalize Group Selection", type="primary"):
        overrides = st.session_state.get("group_overrides", {})
        for g in groups:
            if g.group_id in overrides and overrides[g.group_id] != g.recommended_action:
                store_feedback(g, overrides[g.group_id])
        include_groups = [g for g in groups if overrides.get(g.group_id, g.recommended_action) == "include"]
        process_events = [ev for g in include_groups for ev in g.events]
        if not process_events:
            st.warning("No groups marked as include. Mark at least one group as 'include' to export.")
        else:
            steps = build_steps(process_events)
            steps = abstract_steps(steps)
            steps = detect_repeating_patterns(steps)
            process = build_ckp_process(steps, process_name)
            payload = process.model_dump()
            st.session_state["export_json"] = json.dumps(payload, indent=2, ensure_ascii=False)
            st.rerun()

    # After finalize: show JSON and download button
    export_json = st.session_state.get("export_json")
    if export_json:
        st.subheader("Exported CKP JSON")
        st.json(json.loads(export_json))
        st.download_button(
            label="Download JSON",
            data=export_json,
            file_name="ckp_process.json",
            mime="application/json",
            key="download_ckp",
        )


if __name__ == "__main__":
    run()
