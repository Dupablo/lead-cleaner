# Lead Cleaner

Filter lead spreadsheets to keep only rows where `Contact1Phone_1_Type` is "mobile".

## Setup

```bash
cd lead-cleaner
python -m venv venv
source venv/Scripts/activate   # Windows Git Bash
# or: venv\Scripts\activate    # Windows CMD
# or: source venv/bin/activate # macOS/Linux
pip install -r requirements.txt
```

## Run

```bash
streamlit run app.py
```

The app opens at http://localhost:8501.

## Usage

1. Upload a CSV, XLSX, or XLS file containing lead data
2. If the file is Excel with multiple sheets, select the sheet to process
3. Click **Process**
4. Review the metrics (original rows, kept, removed with breakdown)
5. Preview the cleaned data
6. Click **Download Cleaned CSV** to save the result

## What it does

- Reads your lead file (all values kept as strings to prevent data corruption)
- Filters to keep only rows where `Contact1Phone_1_Type` equals "mobile" (case-insensitive)
- Shows a breakdown of removed rows: residential, landline, blank/null, other
- Outputs a CSV named `{original_name}_mobile_only.csv` with all original columns preserved
