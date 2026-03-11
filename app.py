import re
from pathlib import Path

import pandas as pd
import streamlit as st

PHONE_TYPE_RE = re.compile(r"^(Contact(\d+)Phone_(\d+))_Type$", re.IGNORECASE)
NON_MOBILE = {"", "nan", "none", "null", "unknown", "residential", "res", "landline", "land line"}


def get_sheet_names(uploaded_file):
    """Return list of sheet names for Excel files, None for CSV."""
    name = uploaded_file.name.lower()
    if name.endswith(".xlsx"):
        import openpyxl
        wb = openpyxl.load_workbook(uploaded_file, read_only=True)
        sheets = wb.sheetnames
        wb.close()
        uploaded_file.seek(0)
        return sheets
    elif name.endswith(".xls"):
        import xlrd
        wb = xlrd.open_workbook(file_contents=uploaded_file.read())
        sheets = wb.sheet_names()
        uploaded_file.seek(0)
        return sheets
    return None


def load_file(uploaded_file, sheet_name=None):
    """Read uploaded file into a DataFrame with all values as strings."""
    name = uploaded_file.name.lower()
    if name.endswith(".csv"):
        df = pd.read_csv(uploaded_file, dtype=str, encoding_errors="replace")
    elif name.endswith(".xlsx"):
        df = pd.read_excel(uploaded_file, sheet_name=sheet_name, dtype=str, engine="openpyxl")
    elif name.endswith(".xls"):
        df = pd.read_excel(uploaded_file, sheet_name=sheet_name, dtype=str, engine="xlrd")
    else:
        raise ValueError(f"Unsupported file type: {uploaded_file.name}")
    uploaded_file.seek(0)
    df.columns = df.columns.str.strip()
    return df


def find_phone_pairs(df):
    """Find all (phone_col, type_col, contact_num, phone_num) tuples sorted by priority."""
    pairs = []
    for col in df.columns:
        m = PHONE_TYPE_RE.match(col)
        if m:
            phone_col = m.group(1)       # e.g. Contact1Phone_2
            contact_num = int(m.group(2))
            phone_num = int(m.group(3))
            if phone_col in df.columns:
                pairs.append((phone_col, col, contact_num, phone_num))
    pairs.sort(key=lambda x: (x[2], x[3]))
    return pairs


def normalize_val(val):
    """Normalize a single cell value for comparison."""
    if pd.isna(val):
        return ""
    return str(val).strip().lower()


def process_rows(df, phone_pairs):
    """Swap a mobile number into Contact1Phone_1 if needed, or delete the row.

    Returns (cleaned_df, metrics_dict).
    """
    primary_phone = "Contact1Phone_1"
    primary_type = "Contact1Phone_1_Type"

    # Candidate slots: everything except the primary, in priority order
    candidates = [(p, t) for p, t, cn, pn in phone_pairs if not (cn == 1 and pn == 1)]

    df = df.copy()
    keep_indices = []
    already_mobile = 0
    swapped = 0
    removed = 0

    for idx in df.index:
        ptype = normalize_val(df.at[idx, primary_type])
        if ptype == "mobile":
            keep_indices.append(idx)
            already_mobile += 1
            continue

        # Scan candidates for a mobile number to swap in
        found = False
        for phone_col, type_col in candidates:
            ctype = normalize_val(df.at[idx, type_col])
            if ctype == "mobile":
                df.at[idx, primary_phone] = df.at[idx, phone_col]
                df.at[idx, primary_type] = "mobile"
                keep_indices.append(idx)
                swapped += 1
                found = True
                break

        if not found:
            removed += 1

    cleaned = df.loc[keep_indices].reset_index(drop=True)
    return cleaned, {
        "total": len(df),
        "kept": already_mobile + swapped,
        "already_mobile": already_mobile,
        "swapped": swapped,
        "removed": removed,
    }


def generate_output_filename(original_name):
    """Generate output filename: {stem}_mobile_only.csv"""
    stem = Path(original_name).stem
    return f"{stem}_mobile_only.csv"


def main():
    st.set_page_config(page_title="Lead Cleaner", page_icon="🧹", layout="wide")
    st.title("Lead Cleaner")
    st.caption("Filter lead spreadsheets to keep only mobile phone contacts")

    uploaded_file = st.file_uploader(
        "Upload your lead file",
        type=["csv", "xlsx", "xls"],
        help="Supported formats: CSV, XLSX, XLS",
    )

    if uploaded_file is None:
        st.info("Upload a file to get started.")
        return

    # Reset session state when a new file is uploaded
    file_id = f"{uploaded_file.name}_{uploaded_file.size}"
    if st.session_state.get("file_id") != file_id:
        st.session_state["file_id"] = file_id
        for key in ["metrics", "phone_pairs", "filtered_df", "output_csv", "output_filename"]:
            st.session_state.pop(key, None)

    # Sheet selector for Excel files
    sheet_name = None
    sheets = get_sheet_names(uploaded_file)
    if sheets is not None:
        sheet_name = st.selectbox("Select sheet", sheets)

    # Process button
    if st.button("Process", type="primary"):
        with st.spinner("Processing file..."):
            df = load_file(uploaded_file, sheet_name)

            if df.empty:
                st.warning("The uploaded file has no data rows.")

            phone_pairs = find_phone_pairs(df)
            if not phone_pairs:
                st.error(
                    f"No `Contact#Phone_#_Type` columns (with matching phone columns) found.\n\n"
                    f"Available columns: {', '.join(f'`{c}`' for c in df.columns)}"
                )
                return

            # Require the primary slot
            has_primary = any(cn == 1 and pn == 1 for _, _, cn, pn in phone_pairs)
            if not has_primary:
                st.error(
                    "Column **`Contact1Phone_1_Type`** (and **`Contact1Phone_1`**) must exist in the file."
                )
                return

            filtered_df, metrics = process_rows(df, phone_pairs)
            output_filename = generate_output_filename(uploaded_file.name)
            output_csv = filtered_df.to_csv(index=False)

            st.session_state["metrics"] = metrics
            st.session_state["phone_pairs"] = phone_pairs
            st.session_state["filtered_df"] = filtered_df
            st.session_state["output_csv"] = output_csv
            st.session_state["output_filename"] = output_filename

    # Display results from session state
    if "metrics" not in st.session_state:
        return

    metrics = st.session_state["metrics"]
    phone_pairs = st.session_state["phone_pairs"]
    filtered_df = st.session_state["filtered_df"]
    output_csv = st.session_state["output_csv"]
    output_filename = st.session_state["output_filename"]

    st.divider()

    # Overall metrics
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Original Rows", metrics["total"])
    c2.metric("Kept", metrics["kept"])
    c3.metric("Already Mobile", metrics["already_mobile"])
    c4.metric("Removed", metrics["removed"])

    if metrics["swapped"] > 0:
        st.info(f"**{metrics['swapped']}** row(s) had a non-mobile primary phone — replaced with a mobile number from another slot.")

    pair_labels = [f"`{p}`" for p, _, _, _ in phone_pairs]
    st.caption(f"Scanned **{len(phone_pairs)}** phone slot(s): {', '.join(pair_labels)}")

    # Warnings
    if metrics["kept"] == 0:
        st.warning("No rows matched. The output file will contain only headers.")

    # Preview
    st.subheader("Cleaned Data Preview")
    st.dataframe(filtered_df, use_container_width=True)

    # Download
    st.download_button(
        label="Download Cleaned CSV",
        data=output_csv,
        file_name=output_filename,
        mime="text/csv",
        type="primary",
    )


if __name__ == "__main__":
    main()
