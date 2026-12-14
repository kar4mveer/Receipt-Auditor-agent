"""Local Streamlit UI for the Bill-to-Expense Agent."""

from __future__ import annotations

import streamlit as st

from bill_agent.codex_reader import CATEGORY_OPTIONS
from bill_agent.web import csv_bytes, process_uploaded_files, value_table_rows


st.set_page_config(page_title="Bill-to-Expense Agent", layout="wide")
st.title("Bill-to-Expense Agent")
st.caption("Local review tool for Indian restaurant, grocery, travel, and fuel bills.")
st.info("Images are sent to Codex for extraction. Use this app only on localhost and do not upload bills you are not authorized to process.")

uploads = st.file_uploader("Upload bill images", type=["jpg", "jpeg", "png", "webp", "bmp", "heic"], accept_multiple_files=True)

if st.button("Process", type="primary", disabled=not uploads):
    progress_bar = st.progress(0, text="Starting…")
    progress_lines: list[str] = []
    total = len(uploads)

    def progress(message: str) -> None:
        progress_lines.append(message)
        if message.startswith("["):
            current = len([line for line in progress_lines if line.startswith("[")])
            progress_bar.progress(current / total, text=message)
        else:
            st.caption(message)

    with st.status("Processing bills…", expanded=True):
        result = process_uploaded_files(uploads, progress=progress)
    progress_bar.progress(1.0, text="Complete")
    st.session_state["bill_result"] = result

result = st.session_state.get("bill_result")
if result:
    accepted = result["accepted"]
    review = result["review"]

    def ask_for_categories(rows: list[dict], group: str) -> None:
        for index, row in enumerate(rows):
            current = row.get("category", "")
            options = [""] + list(CATEGORY_OPTIONS)
            selected = st.selectbox(
                f"Category for {row.get('source_photo', f'bill {index + 1}')}",
                options,
                index=options.index(current) if current in options else 0,
                format_func=lambda value: "Choose a category…" if value == "" else value,
                key=f"category_{group}_{index}_{row.get('source_photo', '')}",
            )
            row["category"] = selected

    st.subheader("Choose categories")
    st.caption("Choose one of restaurant, grocery, travel, fuel, or other when Codex could not determine it.")
    ask_for_categories(accepted, "accepted")
    ask_for_categories(review, "review")
    result["expenses_csv"] = csv_bytes(accepted, [
        "date", "vendor", "category", "subtotal", "discount", "GST/tax", "tip",
        "rounding", "total", "currency", "payment method", "status", "review reason",
    ])
    result["review_csv"] = csv_bytes(review, ["source_photo", "date", "vendor", "category", "subtotal", "discount", "GST/tax", "tip", "rounding", "total", "currency", "payment method", "status", "review reason"])
    st.subheader(f"Verified bills ({len(accepted)})")
    st.dataframe([{key: value for key, value in row.items() if key not in {"image_bytes", "source_photo"}} for row in accepted], width="stretch")
    for row in accepted:
        with st.container(border=True):
            image_col, values_col = st.columns([1, 2])
            with image_col:
                if row.get("image_bytes"):
                    st.image(row["image_bytes"], caption=row.get("source_photo", "bill"), width="stretch")
            with values_col:
                st.table(value_table_rows(row))

    st.subheader(f"Needs review ({len(review)})")
    st.dataframe([{key: value for key, value in row.items() if key not in {"image_bytes"}} for row in review], width="stretch")
    for row in review:
        with st.container(border=True):
            image_col, values_col = st.columns([1, 2])
            with image_col:
                if row.get("image_bytes"):
                    st.image(row["image_bytes"], caption=row.get("source_photo", "bill"), width="stretch")
            with values_col:
                st.table(value_table_rows(row))

    download_col, review_download_col = st.columns(2)
    with download_col:
        st.download_button("Download verified bills CSV", result["expenses_csv"], "expenses.csv", "text/csv")
    with review_download_col:
        st.download_button("Download needs review CSV", result["review_csv"], "needs_review.csv", "text/csv")
