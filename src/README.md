# CKP JSON Generator

Convert Epiplex/CSV recordings into **CKP (orchestrator) process JSON** with normalization, grouping, human-in-the-loop review, step abstraction, and pattern detection.

---

## Features

| Layer | Feature | Description |
|-------|---------|-------------|
| **Input** | CSV load | Load and validate CSV; strip column names; reject empty files |
| **Normalize** | Event normalization | Map web (browser, url, element_id/xpath) or desktop (application, window_title, control_name) to `NormalizedEvent`; lowercase actions |
| **Noise filter** | Action filter | Remove `mousemove`, `hover`; deduplicate consecutive same action/target within 300 ms |
| **Abstraction** | Typing merge | Merge consecutive `type` actions on the same target into one event (earliest timestamp, concatenated value) |
| **Grouping** | Context groups | Group by same application + same window/URL; split on idle gap > 2 min; classify process / support / ignore via `APP_CLASSIFICATION` |
| **Intelligent filter** | Scoring | Score groups: process → 0.9 / include, support → 0.6 / review, ignore → 0.2 / ignore |
| **HITL** | Group review UI | Streamlit UI: override per-group action (include/review/ignore), expand to see events, finalize to build CKP |
| **Steps** | CKP steps | Convert events to `CKPStep` (step_id, platform, action, target `{identifier, type}`, value) |
| **Abstraction** | Rule-based | LOGIN pattern: type→user + type→pass + click→login/submit → single `login` step with `username_field`, `password_field` |
| **Pattern** | Repeats | Consecutive repeating block (≥3 steps, ≥2 repeats) → single `repeat_block` step with `repeat_count` |
| **Output** | CKP process | Build `CKPProcess` (process_name, environment_type, steps, metadata); export JSON |
| **Learning** | Feedback | On finalize, store overrides to `feedback.json` (application, classification_before/after, timestamp) for future scoring |

---

## Design Approach

### Pipeline (single flow)

The pipeline is a linear sequence; the UI stops before step building to allow human override, then continues.

```
CSV
  → Normalize (events)
  → Filter noise (mousemove, hover, 300 ms duplicates)
  → Merge typing sequences (same target, same app)
  → Group (app + window_or_url + idle > 2 min)
  → Intelligent filter (score → recommended_action)
  → [CLI: auto-include by score | UI: HITL override]
  → Step builder (events → CKPStep list)
  → Abstract steps (e.g. LOGIN)
  → Detect repeating patterns (repeat_block)
  → CKP builder (CKPProcess)
  → [UI only: Learning store for overrides]
  → JSON output
```

### Design principles

- **Layered**: Each stage has a single responsibility (load, normalize, filter, group, score, build steps, abstract, detect patterns, build CKP).
- **Typed**: Pydantic models for events, groups, steps, and CKP; typing used throughout.
- **Deterministic**: No ML; rule-based grouping, scoring, and pattern detection; exact signature match for repeats.
- **HITL-first**: UI shows groups and recommended actions; user overrides before finalizing; overrides stored for future learning.
- **CKP-aligned**: Output shape matches [CKP file format](https://github.com/karuppusamym/ckp_file) (procedure, workflow_graph, steps with action/target/value).

### Key modules

- **app/csv_loader.py** — Load CSV, validate exists/non-empty, strip column names.
- **app/normalizer.py** — `detect_environment` (url → web), `normalize_events` (row → `NormalizedEvent`).
- **app/action_mapper.py** — `filter_noise` (noise actions + 300 ms consecutive dedup).
- **app/abstraction_engine.py** — `merge_typing_sequences`, `abstract_steps` (LOGIN), `detect_repeating_patterns`.
- **app/context_grouper.py** — `group_events` (app + window + idle 2 min); classification via config.
- **app/intelligent_filter.py** — `score_group`, `apply_intelligent_filter` (process/support/ignore → score + recommended_action).
- **app/step_builder.py** — `build_steps` (events → `CKPStep` with target `{identifier, type}`).
- **app/ckp_builder.py** — `build_ckp_process` (steps + process_name → `CKPProcess`; hybrid if web+desktop).
- **app/learning_engine.py** — `store_feedback`, `load_feedback` (feedback.json).
- **app/models.py** — `NormalizedEvent`, `EventGroup`, `CKPStep`, `CKPProcess`, and full CKP schema models.
- **app/config.py** — `APP_CLASSIFICATION` (process/support/ignore app lists; case-insensitive).

---

## Requirements

- Python 3.10+
- Dependencies: `pandas`, `pydantic`, `streamlit` (see `requirements.txt`)

---

## Quick start

```bash
cd src
pip install -r requirements.txt
# CLI
python main.py --input sample_data/sample.csv --output out.json --process-name "My Process"
# UI
streamlit run ui/review_app.py
```

---

## Documentation

- **[User Guide](USER_GUIDE.md)** — Using the CLI and Streamlit UI; CSV format; output and feedback.
- **[Developer Guide](DEVELOPER_GUIDE.md)** — Setup, project structure, running tests, extending (config, patterns, learning).
- **[CKP format reference](docs/ckp_format_reference.md)** — CKP schema and links to the official reference.

---

## Project structure

```
src/
├── app/
│   ├── __init__.py
│   ├── config.py           # APP_CLASSIFICATION
│   ├── models.py           # NormalizedEvent, EventGroup, CKPStep, CKPProcess, CKP schema
│   ├── csv_loader.py       # load_csv
│   ├── normalizer.py       # detect_environment, normalize_events
│   ├── action_mapper.py    # filter_noise
│   ├── abstraction_engine.py # merge_typing_sequences, abstract_steps, detect_repeating_patterns
│   ├── context_grouper.py  # group_events (app + window + idle)
│   ├── intelligent_filter.py # score_group, apply_intelligent_filter
│   ├── step_builder.py     # build_steps
│   ├── ckp_builder.py      # build_ckp_process
│   ├── learning_engine.py  # store_feedback, load_feedback
│   ├── validator.py
│   └── utils.py
├── ui/
│   └── review_app.py       # Streamlit HITL group review
├── docs/
│   └── ckp_format_reference.md
├── sample_data/
│   └── sample.csv
├── main.py                 # CLI entry
├── requirements.txt
├── README.md
├── USER_GUIDE.md
└── DEVELOPER_GUIDE.md
```
