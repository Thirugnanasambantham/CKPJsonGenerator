# CKP JSON Generator — User Guide

This guide explains how to use the CKP JSON Generator as an end user: running the CLI, using the Streamlit review UI, preparing your CSV, and understanding the output.

---

## 1. Setup (one-time)

### Requirements

- **Python 3.10 or newer** installed on your machine.
- Terminal (command prompt / PowerShell on Windows, Terminal on macOS/Linux).

### Install dependencies

Open a terminal, go to the project folder, and install the required packages:

```bash
cd path/to/CKPJsonGenerator/src
pip install -r requirements.txt
```

This installs `pandas`, `pydantic`, and `streamlit`.

---

## 2. Using the command line (CLI)

Use the CLI when you want to convert a CSV file to CKP JSON without reviewing groups. The tool will use default rules to include only “process” groups and produce the JSON file.

### Command

```bash
python main.py --input <path-to-csv> --output <path-to-json> [--process-name "Name"]
```

### Arguments

| Argument | Required | Description |
|----------|----------|-------------|
| `--input` | Yes | Path to your input CSV file (e.g. `sample_data/sample.csv` or `C:\Data\recording.csv`). |
| `--output` | Yes | Path where the CKP JSON file will be written (e.g. `out.json`). Parent folders are created if needed. |
| `--process-name` | No | Name of the process in the output. Default: `"CKP Process"`. |

### Examples

```bash
# Basic run with sample file
python main.py --input sample_data/sample.csv --output out.json

# Custom process name
python main.py --input recordings/may2024.csv --output ckp/may_process.json --process-name "May Invoice Process"
```

### What the CLI does

1. Loads and validates the CSV.
2. Normalizes events (web vs desktop columns).
3. Removes noise (e.g. mousemove, hover) and merges consecutive typing on the same target.
4. Groups events by application and window/URL (and splits on idle gaps > 2 minutes).
5. Scores groups (process → include, support → review, ignore → ignore).
6. Uses only groups with recommended action **include** to build steps.
7. Applies rule-based abstraction (e.g. LOGIN pattern) and repeating-pattern detection.
8. Writes the CKP process JSON to the path you gave with `--output`.

### Output on screen

- A line like: `Groups: N total, X include (by score), Y support`
- Support groups are listed to stderr (e.g. `[support] group 2: Teams (5 events)`).
- Final line: `Wrote &lt;total_steps&gt; steps to &lt;output path&gt;`.

---

## 3. Using the Streamlit review UI (recommended)

The Streamlit UI lets you **review groups**, **override** the recommended action (include / review / ignore), and **then** generate and download the CKP JSON. Your overrides are saved for future learning.

### Start the UI

From the `src` folder:

```bash
streamlit run ui/review_app.py
```

Your browser will open (or go to the URL shown in the terminal, usually `http://localhost:8501`).

### Steps in the UI

1. **Upload CSV**  
   Use the file uploader to select your Epiplex (or compatible) CSV file.

2. **Process name**  
   Optionally change the “Process name” (used in the exported CKP JSON).

3. **Review groups**  
   After upload, you see one expandable block per **group** (same application + same window/URL, split by idle > 2 min). For each group you see:
   - Group ID, application, classification (process / support / ignore)
   - Confidence score and recommended action (include / review / ignore)

4. **Override action**  
   Use the **“Override action”** dropdown for any group to choose:
   - **include** — this group’s events will be used to build CKP steps.
   - **review** — by default not included; use “include” if you want it.
   - **ignore** — exclude from the CKP.

   Default is the recommended action; change it only when you disagree.

5. **Expand a group**  
   Click a group to expand and see the **events table** (timestamp, action, target, value) inside that group.

6. **Finalize**  
   When you’re happy with the choices, click **“Finalize Group Selection”**.
   - Only groups with effective action **include** are used.
   - Steps are built, abstracted (e.g. LOGIN), and repeating patterns are detected.
   - The CKP JSON is generated and shown on the page.
   - If you had overridden any group’s action, that feedback is stored in `feedback.json` (in the current working directory) for future use.

7. **Download**  
   Use **“Download JSON”** to save the CKP process JSON file (e.g. `ckp_process.json`).

### Where feedback is stored

- When you **override** a group’s action and then **Finalize**, the app appends a record to **`feedback.json`** (same folder as where you ran `streamlit run`).
- Each record includes: application, classification before/after, and timestamp. This file is used later to improve scoring (see developer docs).

---

## 4. Input CSV format

The tool supports **web** and **desktop** recordings. It decides “web” if a column named **`url`** exists; otherwise it treats the file as **desktop**.

### Web (when `url` column exists)

| Column (typical) | Use |
|------------------|-----|
| `url` | Window/URL for the event. |
| `browser` | Application name (e.g. Chrome). |
| `action` | Action (e.g. click, type). Converted to lowercase. |
| `element_id` or `element_xpath` | Target (element_id preferred if both present). |
| `timestamp` | Optional. |
| `value` | Optional (e.g. typed text). |
| `target_type` | Optional. |

### Desktop (no `url` column)

| Column (typical) | Use |
|------------------|-----|
| `application` | Application name. |
| `window_title` | Window or context. |
| `action` | Action (e.g. click, type). Converted to lowercase. |
| `control_name` | Target control. |
| `timestamp`, `value`, `target_type` | Optional, as above. |

- Column names are **trimmed** (leading/trailing spaces removed).
- The file must **exist**, be a **file** (not a directory), and **non-empty**; otherwise the tool reports an error.

---

## 5. Output: CKP process JSON

The generated JSON is a **CKP process** object, compatible with the [CKP file format](https://github.com/karuppusamym/ckp_file). It includes:

- **process_name** — From your input (CLI: `--process-name`; UI: Process name field).
- **environment_type** — `"web"`, `"desktop"`, or `"hybrid"` (if both appear in steps).
- **steps** — List of steps. Each step has:
  - `step_id`, `platform`, `action`
  - `target` (e.g. `{"identifier": "...", "type": "..."}`)
  - `value` when relevant (e.g. typed text, or for `login` / `repeat_block` abstractions).
- **metadata** — Includes `source: "epiplex_recorder"`, `total_steps`, `version: "1.0"`.

Abstracted steps you may see:

- **login** — One step replacing type→user, type→pass, click→login/submit.
- **repeat_block** — One step replacing a block of steps that repeated N times (e.g. `repeat_count: 3`).

---

## 6. Troubleshooting

| Issue | What to do |
|-------|------------|
| “CSV file not found” | Check the path; use quotes if it contains spaces. |
| “CSV file is empty” | Ensure the file has at least one data row and column names. |
| “No events remaining after filtering” | CSV may have only noise actions or no rows; check columns (action, url or application/window_title, etc.). |
| “No groups with recommended_action 'include'” | All groups were classified support/ignore. Add your app to `APP_CLASSIFICATION` “process” list (see Developer Guide) or use the UI to override groups to “include”. |
| UI doesn’t show groups | Re-upload the CSV; ensure the file has the expected columns. |
| Download doesn’t start | Use “Finalize Group Selection” first; then “Download JSON” should appear and work. |

---

## 7. Quick reference

| Goal | Action |
|------|--------|
| Convert CSV to CKP without review | `python main.py --input file.csv --output out.json` |
| Review and override groups, then export | Run `streamlit run ui/review_app.py`, upload CSV, set overrides, Finalize, Download. |
| Set process name (CLI) | Add `--process-name "My Process"`. |
| See all CLI options | `python main.py --help`. |

For setup details, project layout, and how to change app lists or add new patterns, see the **[Developer Guide](DEVELOPER_GUIDE.md)**.
