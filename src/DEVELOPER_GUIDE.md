# CKP JSON Generator — Developer Guide

This guide covers setup, project structure, configuration, and how to extend the utility (new patterns, feedback integration, tests).

---

## 1. Environment setup

### Python version

- **Python 3.10+** is required (for type hints like `list[...]`, `tuple[str, str]`, and `float | None`).

Check your version:

```bash
python --version
```

### Virtual environment (recommended)

Create and use a virtual environment so dependencies stay isolated:

**Windows (PowerShell):**

```powershell
cd path\to\CKPJsonGenerator\src
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**Windows (cmd):**

```cmd
cd path\to\CKPJsonGenerator\src
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
```

**macOS / Linux:**

```bash
cd path/to/CKPJsonGenerator/src
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Dependencies

From the `src` directory:

```bash
pip install -r requirements.txt
```

| Package | Purpose |
|---------|---------|
| pandas | CSV load and DataFrames |
| pydantic | Models and validation |
| streamlit | Review UI |

No other system tools are required.

---

## 2. Project structure

```
src/
├── app/
│   ├── __init__.py
│   ├── config.py              # APP_CLASSIFICATION (process/support/ignore apps)
│   ├── models.py              # NormalizedEvent, EventGroup, CKPStep, CKPProcess, CKP schema
│   ├── csv_loader.py           # load_csv (validate, strip columns)
│   ├── normalizer.py           # detect_environment, normalize_events
│   ├── action_mapper.py        # filter_noise (noise actions + 300 ms dedup)
│   ├── abstraction_engine.py   # merge_typing_sequences, abstract_steps, detect_repeating_patterns
│   ├── context_grouper.py      # group_events (app + window + idle 2 min)
│   ├── intelligent_filter.py  # score_group, apply_intelligent_filter
│   ├── step_builder.py         # build_steps (events → CKPStep)
│   ├── ckp_builder.py          # build_ckp_process
│   ├── learning_engine.py      # store_feedback, load_feedback
│   ├── validator.py            # placeholder
│   └── utils.py                # placeholder
├── ui/
│   └── review_app.py           # Streamlit HITL UI
├── docs/
│   └── ckp_format_reference.md # CKP schema summary
├── sample_data/
│   └── sample.csv
├── main.py                     # CLI entry
├── requirements.txt
├── README.md
├── USER_GUIDE.md
└── DEVELOPER_GUIDE.md
```

### Running from the right directory

- **CLI:** Run from `src`: `python main.py --input ... --output ...`
- **Streamlit:** Run from `src`: `streamlit run ui/review_app.py`
- **Tests / scripts:** Run from `src` so that `app` and `ui` are importable.

---

## 3. Configuration

### App classification (`app/config.py`)

Groups are classified as **process**, **support**, or **ignore** based on the **application** name (case-insensitive). Configure the lists in `APP_CLASSIFICATION`:

```python
APP_CLASSIFICATION: dict[str, list[str]] = {
    "PROCESS_APPS": ["chrome", "sap", "erp_app"],   # → include (high confidence)
    "SUPPORT_APPS": ["teams", "outlook", "notepad++"],  # → review (medium)
    "IGNORE_APPS": ["system"],                      # → ignore (low)
}
```

- Add your main automation apps to `PROCESS_APPS`.
- Add helper/communication apps to `SUPPORT_APPS` so they appear as “review” and can be overridden in the UI.
- Add system/noise apps to `IGNORE_APPS`.

Matching is done on the normalized application string (trimmed, lowercased). If an app is not in any list, it is treated as **process** (default).

### Other constants

- **action_mapper.py:** `NOISE_ACTIONS` (e.g. mousemove, hover), `DUPLICATE_MS_THRESHOLD` (300).
- **context_grouper.py:** `IDLE_MS_THRESHOLD` (2 minutes) for splitting groups.

Change these in the respective modules if you need different behavior.

---

## 4. Pipeline and extension points

### Pipeline order (see also README)

1. Load CSV → normalize → filter noise → merge typing → group → score.
2. **CLI:** Include groups by `recommended_action == "include"` → build steps → abstract → detect patterns → build CKP → write JSON.
3. **UI:** Show groups and overrides → on Finalize, include by override → same step/abstract/pattern/CKP flow → store feedback for overrides → show JSON and download.

### Adding a new abstraction rule

In `app/abstraction_engine.py`, extend `abstract_steps()`:

- Before the “renumber” loop, add another pattern check (e.g. 3 or 4 consecutive steps).
- Match on `step.action` and `_target_contains(step, ...)` or `_get_identifier(step)`.
- When the pattern matches, append a single `CKPStep` (e.g. `action="my_pattern"`, `target=...`, `value=...`) and advance the index past the consumed steps.
- Keep the existing LOGIN logic and the final renumbering.

### Using feedback in scoring (future)

`app/learning_engine.py` provides:

- `load_feedback(file_path="feedback.json")` → list of dicts with `application`, `classification_before`, `classification_after`, `timestamp`.

To make scoring adaptive:

1. In `app/intelligent_filter.py`, call `load_feedback()` (e.g. at module load or at the start of `apply_intelligent_filter`).
2. For each group, if you have recent feedback for the same `application` and a `classification_after` (e.g. include), you can:
   - nudge `confidence_score`, or
   - set `recommended_action` from the majority of feedback for that app.
3. Do **not** modify the stored feedback file from the filter; only read it. Keep `store_feedback` in the UI (on Finalize) as the single writer.

### Adding a new CKP output shape

- **Models:** Extend `app/models.py` (e.g. new fields on `CKPStep` or a new step type) if the CKP schema allows.
- **Build:** In `app/step_builder.py` or `app/ckp_builder.py`, map your internal model to the new shape when building the final structure.
- **Reference:** See [CKP file format](https://github.com/karuppusamym/ckp_file) and `docs/ckp_format_reference.md`.

---

## 5. Testing

There are no automated test suites in the repo yet. You can run small checks manually.

### Quick smoke tests

From `src`:

```bash
# CSV load and pipeline
python main.py --input sample_data/sample.csv --output out.json --process-name "Test"

# Learning engine
python -c "
from app.learning_engine import load_feedback, store_feedback
from app.models import EventGroup, NormalizedEvent
e = NormalizedEvent(timestamp='', environment='web', application='X', window_or_url='', action='click', target='x')
g = EventGroup(group_id=1, application='Teams', environment='web', classification='support', events=[e])
store_feedback(g, 'include', 'test_fb.json')
assert len(load_feedback('test_fb.json')) == 1
print('OK')
"
```

### Adding pytest (optional)

If you add tests later:

```bash
pip install pytest
# e.g. tests/test_abstraction_engine.py, tests/test_learning_engine.py
pytest
```

Keep tests under a `tests/` directory and run them from `src` so `app` is on the path.

---

## 6. Code style and typing

- Use **type hints** for function arguments and return types (`List[...]`, `Optional[...]`, etc.).
- **Pydantic** is used for all core data (events, groups, steps, CKP); avoid ad-hoc dicts for these.
- Prefer **immutable defaults** (e.g. `Field(default_factory=list)` for lists/dicts in models).
- The codebase avoids ML; keep **rule-based** logic deterministic and simple.

---

## 7. Feedback file location

- **Default path:** `feedback.json` in the **current working directory** when the process runs.
- **CLI:** Same directory from which you run `python main.py` (CLI does not call `store_feedback`; only the UI does).
- **Streamlit:** Directory from which you run `streamlit run ui/review_app.py`.

To use a fixed path (e.g. under project or user data), pass `file_path` when calling `store_feedback` and `load_feedback` (e.g. from UI or a wrapper script).

---

## 8. References

- [CKP file format (GitHub)](https://github.com/karuppusamym/ckp_file) — Schema and sample workflow.
- **docs/ckp_format_reference.md** — Short summary of CKP structure used in this project.
- **README.md** — Feature list and design overview.
- **USER_GUIDE.md** — End-user usage and CSV format.
