"""Local Streamlit UI for the Bill-to-Expense Agent."""

from __future__ import annotations

import base64
import html
import mimetypes
import time
from decimal import Decimal, InvalidOperation
from pathlib import Path

import streamlit as st

from bill_agent.codex_reader import CATEGORY_OPTIONS, CodexReader
from bill_agent.web import csv_bytes, process_uploaded_files, value_table_rows


DISPLAY_AMOUNT_FIELDS = {"subtotal", "discount", "GST/tax", "tip", "rounding", "total"}


st.set_page_config(page_title="Bill-to-Expense Agent", layout="wide")

SCAN_CSS = """
<style>
.scan-card {
  border: 1px solid rgba(128, 128, 128, .35);
  border-radius: 12px;
  padding: .75rem;
  margin: .5rem 0 1rem;
  background: color-mix(in srgb, var(--background-color) 92%, var(--text-color));
}
.scan-frame {
  position: relative;
  overflow: hidden;
  border-radius: 8px;
  min-height: 180px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(128, 128, 128, .12);
}
.scan-frame img { max-width: 100%; max-height: 280px; object-fit: contain; }
.scan-line {
  position: absolute;
  left: 0;
  right: 0;
  top: 0;
  height: 3px;
  background: #44d7ff;
  box-shadow: 0 0 12px 3px rgba(68, 215, 255, .8);
  animation: scan-up-down 2.2s ease-in-out infinite alternate;
}
@keyframes scan-up-down { from { top: 0; } to { top: calc(100% - 3px); } }
@media (prefers-reduced-motion: reduce) {
  .scan-line { animation: none; top: 50%; }
}
.step { margin-top: .55rem; font-weight: 600; }
.badge { display: inline-block; border-radius: 999px; padding: .25rem .7rem; font-weight: 700; }
.verified { color: #0b5d1e; background: #b9efc5; }
.review { color: #704d00; background: #ffe2a3; }
@media (prefers-color-scheme: dark) {
  .verified { color: #b9efc5; background: #174c25; }
  .review { color: #ffe2a3; background: #5a430c; }
}
</style>
"""


def _safe_text(value: object) -> str:
    return html.escape(str(value or ""), quote=True)


def _image_data_uri(name: str, data: bytes) -> str:
    media_type = mimetypes.guess_type(name)[0] or "image/png"
    encoded = base64.b64encode(data).decode("ascii")
    return f"data:{media_type};base64,{encoded}"


def _scan_card(name: str, data: bytes, step: str) -> str:
    safe_name = _safe_text(name)
    safe_step = _safe_text(step)
    image_uri = _image_data_uri(name, data)
    return (
        '<div class="scan-card">'
        f'<div class="scan-frame"><img src="{image_uri}" alt="{safe_name}"><div class="scan-line"></div></div>'
        f'<div class="step">{safe_name}: {safe_step}</div>'
        '</div>'
    )


def _done_card(name: str, data: bytes, verified: bool, reason: str = "") -> str:
    safe_name = _safe_text(name)
    safe_reason = _safe_text(reason)
    image_uri = _image_data_uri(name, data)
    if verified:
        badge = '<span class="badge verified">Verified</span>'
    else:
        badge = f'<span class="badge review">Needs review</span><div>{safe_reason}</div>'
    return (
        '<div class="scan-card">'
        f'<div class="scan-frame"><img src="{image_uri}" alt="{safe_name}"></div>'
        f'<div class="step">{safe_name}: {badge}</div>'
        '</div>'
    )


def _verified_total(rows: list[dict]) -> Decimal:
    total = Decimal("0")
    for row in rows:
        try:
            total += Decimal(str(row.get("total", "")))
        except (InvalidOperation, ValueError):
            continue
    return total


def _display_value_rows(record: dict) -> list[dict[str, object]]:
    rows = value_table_rows(record)
    for row in rows:
        if row["Field"] in DISPLAY_AMOUNT_FIELDS and row["Value"] not in (None, ""):
            try:
                row["Value"] = f"{Decimal(str(row['Value'])):.2f}"
            except (InvalidOperation, ValueError):
                pass
    return rows


st.markdown(SCAN_CSS, unsafe_allow_html=True)
st.title("Bill-to-Expense Agent")
st.caption("Local review tool for Indian restaurant, grocery, travel, and fuel bills.")
st.info("Images are sent to Codex for extraction. Use this app only on localhost and do not upload bills you are not authorized to process.")

uploads = st.file_uploader("Upload bill images", type=["jpg", "jpeg", "png", "webp", "bmp", "heic"], accept_multiple_files=True)

if st.button("Process", type="primary", disabled=not uploads):
    upload_images: dict[str, bytes] = {}
    for index, uploaded in enumerate(uploads):
        safe_name = Path(str(getattr(uploaded, "name", f"bill_{index}.png"))).name
        upload_images[f"{index:04d}_{safe_name}"] = uploaded.getvalue()

    scan_placeholder = st.empty()
    current = {"name": "", "data": b"", "started": 0.0}

    def show_step(path: Path, step: str) -> None:
        source_name = path.name
        display_name = source_name.split("_", 1)[1] if "_" in source_name else source_name
        if display_name != current["name"]:
            current["started"] = time.perf_counter()
        current["name"] = display_name
        current["data"] = upload_images.get(source_name, b"")
        if current["data"]:
            elapsed = time.perf_counter() - current["started"]
            scan_placeholder.markdown(_scan_card(current["name"], current["data"], f"{step} · {elapsed:.1f}s"), unsafe_allow_html=True)

    class UiReader:
        def __init__(self, reader: CodexReader):
            self.reader = reader

        def read(self, path: Path, mismatch: str | None = None) -> dict:
            show_step(path, "Retrying" if mismatch else "Reading bill")
            result = self.reader.read(path, mismatch)
            show_step(path, "Checking amounts")
            return result

    def progress(message: str) -> None:
        if message.startswith("["):
            st.caption(_safe_text(message))
        elif message.startswith("  ->"):
            st.caption(_safe_text(message.strip()))

    with st.status("Processing bills…", expanded=True):
        result = process_uploaded_files(uploads, reader=UiReader(CodexReader()), progress=progress)
    if current["data"]:
        scan_placeholder.empty()
    st.session_state["bill_result"] = result

result = st.session_state.get("bill_result")
if result:
    accepted = result["accepted"]
    review = result["review"]

    st.subheader("Summary")
    summary = st.columns(4)
    summary[0].metric("Bills processed", len(accepted) + len(review))
    summary[1].metric("Verified", len(accepted))
    summary[2].metric("Needs review", len(review))
    summary[3].metric("Total verified", f"₹{_verified_total(accepted):,.2f}")

    st.subheader("Results")
    for rows, group in ((accepted, "accepted"), (review, "review")):
        for index, row in enumerate(rows):
            source_name = row.get("source_photo", f"bill {index + 1}")
            category_options = [""] + list(CATEGORY_OPTIONS)
            current_category = row.get("category", "")
            choice = st.selectbox(
                f"Category for {source_name}",
                category_options,
                index=category_options.index(current_category) if current_category in category_options else 0,
                format_func=lambda value: "Choose a category…" if value == "" else value,
                key=f"category_{group}_{index}_{source_name}",
            )
            row["category"] = choice

            with st.container(border=True):
                image_col, values_col = st.columns([1, 2])
                with image_col:
                    if row.get("image_bytes"):
                        verified = row.get("status") in {"accepted", "duplicate_flag"}
                        st.markdown(
                            _done_card(source_name, row["image_bytes"], verified, row.get("review reason", "")),
                            unsafe_allow_html=True,
                        )
                with values_col:
                    st.table(_display_value_rows(row))

    result["expenses_csv"] = csv_bytes(accepted, [
        "date", "vendor", "category", "subtotal", "discount", "GST/tax", "tip",
        "rounding", "total", "currency", "payment method", "status", "review reason",
    ])
    result["review_csv"] = csv_bytes(review, [
        "source_photo", "date", "vendor", "category", "subtotal", "discount", "GST/tax",
        "tip", "rounding", "total", "currency", "payment method", "status", "review reason",
    ])

    download_col, review_download_col = st.columns(2)
    with download_col:
        st.download_button("Download verified bills CSV", result["expenses_csv"], "expenses.csv", "text/csv")
    with review_download_col:
        st.download_button("Download needs review CSV", result["review_csv"], "needs_review.csv", "text/csv")
