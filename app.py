"""Local Streamlit UI for the Bill-to-Expense Agent."""

from __future__ import annotations

import streamlit as st

from bill_agent.web import process_uploaded_files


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
    st.subheader(f"Verified bills ({len(accepted)})")
    st.dataframe([{key: value for key, value in row.items() if key not in {"image_bytes", "source_photo"}} for row in accepted], use_container_width=True)
    for row in accepted:
        with st.container(border=True):
            image_col, values_col = st.columns([1, 2])
            with image_col:
                if row.get("image_bytes"):
                    st.image(row["image_bytes"], caption=row.get("source_photo", "bill"), use_container_width=True)
            with values_col:
                st.write({key: value for key, value in row.items() if key not in {"image_bytes"}})

    st.subheader(f"Needs review ({len(review)})")
    st.dataframe([{key: value for key, value in row.items() if key not in {"image_bytes"}} for row in review], use_container_width=True)
    for row in review:
        with st.container(border=True):
            image_col, values_col = st.columns([1, 2])
            with image_col:
                if row.get("image_bytes"):
                    st.image(row["image_bytes"], caption=row.get("source_photo", "bill"), use_container_width=True)
            with values_col:
                st.write({key: value for key, value in row.items() if key not in {"image_bytes"}})

    download_col, review_download_col = st.columns(2)
    with download_col:
        st.download_button("Download verified bills CSV", result["expenses_csv"], "expenses.csv", "text/csv")
    with review_download_col:
        st.download_button("Download needs review CSV", result["review_csv"], "needs_review.csv", "text/csv")
