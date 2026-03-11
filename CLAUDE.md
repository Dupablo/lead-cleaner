# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

**Lead Cleaner** — a single-file Streamlit app that cleans lead spreadsheets by ensuring `Contact1Phone_1` contains a mobile number. Supports CSV, XLSX, and XLS files.

## Commands

```bash
# Setup
python -m venv venv
source venv/Scripts/activate   # Windows Git Bash
pip install -r requirements.txt

# Run
streamlit run app.py
# Runs on http://localhost:8501
# Use --server.headless true for non-interactive environments
```

## Architecture

Single-file app (`app.py`, ~230 lines). No tests, no build step. Excel files with multiple sheets show a sheet selector before processing.

### Core Logic (`process_rows`)
For each row:
1. If `Contact1Phone_1_Type` is already "mobile" → keep as-is
2. Otherwise, scan other phone slots in priority order (Contact1Phone_2 → Contact1Phone_3 → Contact2Phone_1 → ...) for one with type "mobile"
3. If found → copy that phone number into `Contact1Phone_1` and set `Contact1Phone_1_Type` to "mobile"
4. If no mobile found anywhere → delete the row

### Key Functions
- `find_phone_pairs(df)` — regex-matches all `Contact#Phone_#_Type` columns, pairs them with their phone number column, sorts by (contact_num, phone_num)
- `process_rows(df, phone_pairs)` — swap-or-delete logic, returns cleaned DataFrame + metrics dict
- `load_file()` — reads all values as `dtype=str` to prevent type coercion; strips whitespace from column headers
- `normalize_val()` — trims + lowercases a single cell for comparison

### Key Constants
- `PHONE_TYPE_RE` — regex matching `Contact#Phone_#_Type` column names
- `NON_MOBILE` — set of values treated as non-mobile: blank, nan, none, null, unknown, residential, res, landline, land line

## Workflow

Commit work to Git and push to GitHub regularly — after completing each meaningful change or logical unit of work. Use clean, descriptive commit messages. Never leave work uncommitted; we should never lose progress.

### State Management
Uses `st.session_state` keyed by `file_id` (name + size). State resets when a new file is uploaded. Processed results persist across Streamlit reruns until a new file is uploaded.
