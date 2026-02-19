"""CLI entry point: CSV → normalized events → filtered → grouped → CKP steps → CKP process → JSON.

Pipeline: load_csv → normalize_events → filter_noise → merge_typing_sequences
→ group_events → apply_intelligent_filter → build_steps → abstract_steps
→ detect_repeating_patterns → build_ckp_process → write JSON.
"""

import argparse
import json
import sys
from pathlib import Path

from app.abstraction_engine import abstract_steps, detect_repeating_patterns, merge_typing_sequences
from app.action_mapper import filter_noise
from app.ckp_builder import build_ckp_process
from app.context_grouper import group_events
from app.csv_loader import load_csv
from app.intelligent_filter import apply_intelligent_filter
from app.normalizer import normalize_events
from app.step_builder import build_steps


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Convert Epiplex/CSV recordings to CKP process JSON.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--input",
        required=True,
        metavar="PATH",
        help="Path to input CSV file.",
    )
    parser.add_argument(
        "--output",
        required=True,
        metavar="PATH",
        help="Path to output JSON file.",
    )
    parser.add_argument(
        "--process-name",
        default="CKP Process",
        metavar="NAME",
        help="Name of the generated CKP process.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    try:
        df = load_csv(args.input)
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    events = normalize_events(df)
    events = filter_noise(events)
    events = merge_typing_sequences(events)

    if not events:
        print("Error: No events remaining after loading and filtering.", file=sys.stderr)
        sys.exit(1)

    groups = group_events(events)
    groups = apply_intelligent_filter(groups)
    total_groups = len(groups)
    include_groups = [g for g in groups if g.recommended_action == "include"]
    support_groups = [g for g in groups if g.classification == "support"]

    print(f"Groups: {total_groups} total, {len(include_groups)} include (by score), {len(support_groups)} support")
    if support_groups:
        for g in support_groups:
            print(f"  [support] group {g.group_id}: {g.application} ({len(g.events)} events)", file=sys.stderr)

    process_events = [ev for g in include_groups for ev in g.events]
    if not process_events:
        print("Error: No groups with recommended_action 'include' to build steps from.", file=sys.stderr)
        sys.exit(1)

    steps = build_steps(process_events)
    steps = abstract_steps(steps)
    steps = detect_repeating_patterns(steps)
    process = build_ckp_process(steps, args.process_name)

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(process.model_dump(), f, indent=2, ensure_ascii=False)

    print(f"Wrote {process.metadata['total_steps']} steps to {out_path}")


if __name__ == "__main__":
    main()
