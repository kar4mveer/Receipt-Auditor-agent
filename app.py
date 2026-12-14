"""Local Streamlit UI for the Bill-to-Expense Agent."""

from __future__ import annotations

import base64
import html
import mimetypes
import re
import time
from decimal import Decimal, InvalidOperation
from pathlib import Path

import streamlit as st

from bill_agent.codex_reader import CATEGORY_OPTIONS, CodexReader
from bill_agent.web import csv_bytes, process_uploaded_files, value_table_rows


DISPLAY_AMOUNT_FIELDS = {"subtotal", "discount", "GST/tax", "tip", "rounding", "total"}
THUMBNAIL_LIMIT = 6


st.set_page_config(page_title="Bill-to-Expense Agent", layout="wide")

UI_CSS = """
<style>
.app-header { padding: .35rem 0 1rem; }
.app-header h1 { margin: 0; letter-spacing: -.03em; }
.app-header p { margin: .25rem 0 0; color: #5b6472; }
.thumb-strip { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: .55rem; margin: .5rem 0 1rem; }
.thumb-card { min-width: 0; border: 2px solid transparent; border-radius: 10px; padding: .35rem; background: #fff; box-shadow: 0 2px 10px rgba(31, 41, 55, .08); }
.thumb-card.current { border-color: #2563eb; box-shadow: 0 0 0 3px rgba(37, 99, 235, .16); }
.thumb-frame { position: relative; height: 150px; overflow: hidden; display: flex; align-items: center; justify-content: center; background: transparent; border-radius: 7px; }
.thumb-frame img { width: 100%; height: 150px; object-fit: contain; display: block; }
.thumb-card .name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: .76rem; margin-top: .3rem; }
.thumb-card .state { font-size: .72rem; font-weight: 700; margin-top: .15rem; }
.state-waiting { color: #64748b; }
.state-scanning { color: #2563eb; }
.state-verified { color: #16803c; }
.state-review { color: #a16207; }
.scan-line { position: absolute; left: 0; right: 0; top: 0; height: 3px; background: #38bdf8; box-shadow: 0 0 12px 3px rgba(56, 189, 248, .8); animation: scan-up-down 2.2s ease-in-out infinite alternate; }
@keyframes scan-up-down { from { top: 0; } to { top: calc(100% - 3px); } }
@media (prefers-reduced-motion: reduce) { .scan-line { animation: none; top: 50%; } }
.more-label { align-self: center; color: #64748b; font-weight: 700; text-align: center; }
.summary-card { border-radius: 14px; padding: .85rem 1rem; background: #fff; box-shadow: 0 4px 16px rgba(31, 41, 55, .09); border: 1px solid #e5e7eb; }
.summary-card .icon { font-size: 1.35rem; }
.summary-card .label { color: #64748b; font-size: .82rem; margin-top: .2rem; }
.summary-card .value { font-size: 1.45rem; font-weight: 750; margin-top: .12rem; }
.result-card { border-radius: 14px; padding: .75rem; background: #fff; box-shadow: 0 3px 14px rgba(31, 41, 55, .08); border: 1px solid #e5e7eb; }
.result-frame { height: 260px; display: flex; align-items: center; justify-content: center; overflow: hidden; background: transparent; border-radius: 9px; }
.result-frame img { width: 100%; height: 260px; object-fit: contain; display: block; }
.badge { display: inline-block; border-radius: 999px; padding: .25rem .7rem; font-weight: 700; }
.verified { color: #0b5d1e; background: #b9efc5; }
.review { color: #704d00; background: #ffe2a3; }
.reason { margin-top: .35rem; }
.download-row { border-radius: 12px; padding: .65rem; background: #fff; box-shadow: 0 3px 14px rgba(31, 41, 55, .08); border: 1px solid #e5e7eb; }
@media (prefers-color-scheme: dark) {
  .app-header p, .more-label, .summary-card .label { color: #aeb8c6; }
  .thumb-card, .summary-card, .result-card, .download-row { background: #18212f; border-color: #334155; }
  .state-waiting { color: #aeb8c6; }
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


def _thumbnail_strip(items: list[tuple[str, str, bytes]], states: dict[str, dict[str, str]], current_key: str | None) -> str:
    if not items:
        return ""
    if len(items) <= THUMBNAIL_LIMIT:
        visible = items
        hidden = 0
    else:
        current_index = next((index for index, item in enumerate(items) if item[0] == current_key), 0)
        start = max(0, min(current_index - 2, len(items) - THUMBNAIL_LIMIT))
        visible = items[start:start + THUMBNAIL_LIMIT]
        hidden = len(items) - len(visible)

    cards = []
    for key, name, data in visible:
        state = states.get(key, {"label": "waiting", "class": "waiting"})
        current_class = " current" if key == current_key else ""
        line = '<div class="scan-line"></div>' if state["class"] == "scanning" and key == current_key else ""
        cards.append(
            f'<div class="thumb-card{current_class}">'
            f'<div class="thumb-frame"><img src="{_image_data_uri(name, data)}" alt="{_safe_text(name)}">{line}</div>'
            f'<div class="name">{_safe_text(name)}</div>'
            f'<div class="state state-{_safe_text(state["class"])}">{_safe_text(state["label"])}</div>'
            '</div>'
        )
    if hidden:
        cards.append(f'<div class="more-label">+{hidden} more</div>')
    return f'<div class="thumb-strip">{"".join(cards)}</div>'


def _done_card(name: str, data: bytes, verified: bool, reason: str = "") -> str:
    safe_name = _safe_text(name)
    safe_reason = _safe_text(reason)
    badge = '<span class="badge verified">Verified</span>' if verified else f'<span class="badge review">Needs review</span><div class="reason">{safe_reason}</div>'
    return (
        '<div class="result-card">'
        f'<div class="result-frame"><img src="{_image_data_uri(name, data)}" alt="{safe_name}"></div>'
        f'<div style="margin-top:.55rem"><strong>{safe_name}</strong><div style="margin-top:.3rem">{badge}</div></div>'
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
    rows = []
    for row in value_table_rows(record):
        if row["Value"] in (None, ""):
            continue
        if row["Field"] in DISPLAY_AMOUNT_FIELDS:
            try:
                row["Value"] = f"{Decimal(str(row['Value'])):.2f}"
            except (InvalidOperation, ValueError):
                pass
        rows.append(row)
    return rows


st.markdown(UI_CSS, unsafe_allow_html=True)
st.markdown('<div class="app-header"><h1>Bill-to-Expense Agent</h1><p>Turn bill photos into reviewable, validated expense records.</p></div>', unsafe_allow_html=True)
st.info("Images are sent to Codex for extraction. Use this app only on localhost and do not upload bills you are not authorized to process.")

uploads = st.file_uploader("Upload bill images", type=["jpg", "jpeg", "png", "webp", "bmp", "heic"], accept_multiple_files=True)

if st.button("Process", type="primary", disabled=not uploads):
    upload_images: dict[str, bytes] = {}
    upload_items: list[tuple[str, str, bytes]] = []
    for index, uploaded in enumerate(uploads):
        safe_name = Path(str(getattr(uploaded, "name", f"bill_{index}.png"))).name
        key = f"{index:04d}_{safe_name}"
        data = uploaded.getvalue()
        upload_images[key] = data
        upload_items.append((key, safe_name, data))

    scan_placeholder = st.empty()
    states = {key: {"label": "waiting", "class": "waiting"} for key, _, _ in upload_items}
    current = {"key": None, "name": "", "started": 0.0}

    def render_thumbnails() -> None:
        scan_placeholder.markdown(_thumbnail_strip(upload_items, states, current["key"]), unsafe_allow_html=True)

    def show_step(path: Path, step: str) -> None:
        key = path.name
        display_name = key.split("_", 1)[1] if "_" in key else key
        if key != current["key"]:
            current["started"] = time.perf_counter()
        current["key"] = key
        current["name"] = display_name
        elapsed = time.perf_counter() - current["started"]
        states[key] = {"label": f"scanning · {elapsed:.1f}s", "class": "scanning"}
        render_thumbnails()

    class UiReader:
        def __init__(self, reader: CodexReader):
            self.reader = reader

        def read(self, path: Path, mismatch: str | None = None) -> dict:
            show_step(path, "Retrying" if mismatch else "Reading bill")
            result = self.reader.read(path, mismatch)
            show_step(path, "Checking amounts")
            return result

    def progress(message: str) -> None:
        match = re.search(r"\]\s+(\S+)", message) if message.startswith("[") else None
        if match and match.group(1) in states:
            current["key"] = match.group(1)
        if message.startswith("  ->") and current["key"]:
            if "needs_review" in message:
                states[current["key"]] = {"label": "Needs review", "class": "review"}
            else:
                states[current["key"]] = {"label": "Verified", "class": "verified"}
        render_thumbnails()

    render_thumbnails()
    with st.status("Processing bills…", expanded=True):
        result = process_uploaded_files(uploads, reader=UiReader(CodexReader()), progress=progress)
    current["key"] = None
    render_thumbnails()
    st.session_state["bill_result"] = result

result = st.session_state.get("bill_result")
if result:
    accepted = result["accepted"]
    review = result["review"]

    st.subheader("Summary")
    summary = st.columns(4)
    cards = [
        ("🧾", "Bills processed", len(accepted) + len(review)),
        ("✅", "Verified", len(accepted)),
        ("⚠️", "Needs review", len(review)),
        ("₹", "Total verified", f"₹{_verified_total(accepted):,.2f}"),
    ]
    for column, (icon, label, value) in zip(summary, cards):
        with column:
            st.markdown(f'<div class="summary-card"><div class="icon">{_safe_text(icon)}</div><div class="label">{_safe_text(label)}</div><div class="value">{_safe_text(value)}</div></div>', unsafe_allow_html=True)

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
                        st.markdown(_done_card(source_name, row["image_bytes"], verified, row.get("review reason", "")), unsafe_allow_html=True)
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

    with st.container(border=True):
        st.markdown('<strong>Downloads</strong>', unsafe_allow_html=True)
        download_col, review_download_col = st.columns(2)
        with download_col:
            st.download_button("Download verified bills CSV", result["expenses_csv"], "expenses.csv", "text/csv", width="stretch")
        with review_download_col:
            st.download_button("Download needs review CSV", result["review_csv"], "needs_review.csv", "text/csv", width="stretch")
