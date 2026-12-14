"""Local Streamlit UI for the Bill-to-Expense Agent."""

from __future__ import annotations

import base64
import html
import mimetypes
import re
import time
import uuid
from decimal import Decimal, InvalidOperation
from pathlib import Path

import streamlit as st

from bill_agent.codex_reader import CATEGORY_OPTIONS, CodexReader
from bill_agent.excel import build_excel_bytes
from bill_agent.excel import build_review_report_bytes, review_download_disabled
from bill_agent.review import REVIEW_WARNING, suggest_causes
from bill_agent.ui_state import CATEGORY_CHOICES, apply_category_overrides, amount_value, category_counts, editor_overrides, filter_records, parse_bill_date, reset_run_state, sort_records, spend_by_category, stable_bill_id
from bill_agent.ui import MAX_UPLOADS, build_game_html, compact_total_text, elapsed_seconds, format_amount
from bill_agent.web import csv_bytes, process_uploaded_files, value_table_rows
from bill_agent.export import COLUMNS


DISPLAY_AMOUNT_FIELDS = {"subtotal", "discount", "GST/tax", "tip", "rounding", "total"}
RESULT_SUMMARY_FIELDS = {"date", "vendor", "category", "total"}
RESULT_HIDDEN_FIELDS = {"status", "review reason", "Possible cause (guess)", "source_photo", "image_bytes", "_cause_hints", *RESULT_SUMMARY_FIELDS}
THUMBNAIL_LIMIT = 6

st.set_page_config(page_title="Bill-to-Expense Agent", layout="wide")

UI_CSS = """
<style>
/* Light, explicit card colours: do not inherit dark browser/theme text. */
.app-header { padding: .25rem 0 .9rem; }
.app-header h1 { margin: 0; color: #172033; letter-spacing: -.03em; }
.app-header p { margin: .25rem 0 0; color: #526071; }
.hero { border: 1px solid #cfe0ff; border-radius: 18px; padding: 1.25rem 1.4rem; margin-bottom: 1.2rem; color: #172033; background: linear-gradient(120deg, #eaf3ff 0%, #f6faff 55%, #eef6ff 100%); }
.hero h1 { margin: 0; color: #172033; }
.hero p { margin: .25rem 0 .9rem; color: #45556b; }
.steps { display: grid; grid-template-columns: repeat(4, 1fr); gap: .5rem; }
.step-chip { color: #24436d; background: rgba(255,255,255,.75); border: 1px solid #cfe0ff; border-radius: 999px; padding: .45rem .65rem; text-align: center; font-size: .84rem; font-weight: 700; }
.thumb-strip { display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: .55rem; margin: .5rem 0 1rem; }
.thumb-card { min-width: 0; border: 1px solid #dbe3ee; border-radius: 10px; padding: .35rem; background: #ffffff; color: #172033; box-shadow: 0 2px 10px rgba(31,41,55,.08); }
.thumb-card.current { border: 2px solid #2563eb; padding: .29rem; box-shadow: 0 0 0 3px rgba(37,99,235,.14); }
.thumb-frame { position: relative; height: 150px; overflow: hidden; display: flex; align-items: center; justify-content: center; background: #f1f5f9; border-radius: 7px; }
.thumb-frame img { width: 100%; height: 150px; object-fit: contain; display: block; }
.thumb-card .name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: #243044; font-size: .76rem; margin-top: .3rem; }
.thumb-card .state { font-size: .72rem; font-weight: 700; margin-top: .15rem; }
.state-waiting { color: #64748b; }
.state-scanning { color: #1d4ed8; }
.state-verified { color: #16803c; }
.state-review { color: #a16207; }
.scan-line { position: absolute; left: 0; right: 0; top: 0; height: 3px; background: #38bdf8; box-shadow: 0 0 12px 3px rgba(56,189,248,.8); animation: scan-up-down 2.2s ease-in-out infinite alternate; }
@keyframes scan-up-down { from { top: 0; } to { top: calc(100% - 3px); } }
@media (prefers-reduced-motion: reduce) { .scan-line { animation: none; top: 50%; } }
.more-label { align-self: center; color: #526071; font-weight: 700; text-align: center; }
.summary-grid { display: grid; grid-template-columns: repeat(4, 1fr); align-items: stretch; gap: .75rem; }
.summary-card { display: flex; flex-direction: column; box-sizing: border-box; height: 100%; min-height: 128px; overflow: hidden; padding: 16px 16px 18px; border-radius: 14px; background: #ffffff; color: #172033; box-shadow: 0 4px 16px rgba(31,41,55,.09); border: 1px solid #dbe3ee; user-select: none; }
.summary-card.processed { border-top: 4px solid #2563eb; }
.summary-card.verified { border-top: 4px solid #16a34a; }
.summary-card.review { border-top: 4px solid #d97706; }
.summary-card.total { border-top: 4px solid #9333ea; }
.summary-card .icon { color: #334155; font-size: 1.35rem; }
.summary-card .label { color: #64748b; font-size: .82rem; margin-top: .2rem; }
.summary-card .value { color: #172033; font-size: 1.45rem; font-weight: 800; margin-top: .12rem; }
.summary-card .caption { color: #64748b; font-size: 12px; line-height: 1.3; margin-top: auto; }
.result-card { border-radius: 14px; padding: .9rem; background: #ffffff; color: #172033; box-shadow: 0 3px 14px rgba(31,41,55,.08); border: 1px solid #dbe3ee; margin-bottom: .85rem; }
.result-header { display: flex; align-items: center; justify-content: space-between; gap: .7rem; margin-bottom: .75rem; color: #172033; }
.result-name { font-weight: 800; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.result-frame { width: fit-content; max-width: 100%; height: auto; display: inline-flex; align-items: center; justify-content: center; overflow: hidden; background: #f1f5f9; border-radius: 9px; }
.result-frame img { max-width: 100%; max-height: 260px; width: auto; height: auto; object-fit: contain; display: block; }
.badge { display: inline-block; border-radius: 999px; padding: .25rem .7rem; font-weight: 700; white-space: nowrap; }
.category-chip { display: inline-block; color: #24436d; background: #eaf3ff; border: 1px solid #cfe0ff; border-radius: 999px; padding: .2rem .55rem; font-size: .78rem; font-weight: 800; }
.verified-badge { color: #116329; background: #d9f7df; }
.review-badge { color: #8a5700; background: #fff0c2; }
.reason-box { color: #7a4c00; background: #fff7df; border: 1px solid #f2d28b; border-radius: 9px; padding: .6rem .7rem; margin-bottom: .7rem; }
.category-missing { display:inline-block; color:#8a5700; background:#fff0c2; border:1px solid #f2d28b; border-radius:999px; padding:.2rem .55rem; font-size:.78rem; font-weight:700; margin-bottom:.55rem; }
.vendor-missing { color:#7b8798; font-style:italic; }
.empty-state { border: 1px dashed #b9c8dc; border-radius: 16px; padding: 1.5rem; background: #ffffff; color: #172033; text-align: center; }
.empty-state h3 { margin: 0; color: #172033; }
.empty-state p { color: #526071; margin: .35rem 0 1rem; }
.empty-points { display: grid; grid-template-columns: repeat(3, 1fr); gap: .65rem; text-align: left; }
.empty-point { border: 1px solid #dbe3ee; border-radius: 10px; padding: .75rem; background: #f8fafc; color: #243044; font-size: .86rem; }
.download-row { border-radius: 12px; padding: .65rem; background: #ffffff; color: #172033; box-shadow: 0 3px 14px rgba(31,41,55,.08); border: 1px solid #dbe3ee; }
.footer { color: #64748b; text-align: center; font-size: .78rem; padding: 1.2rem 0 .3rem; }
@media (max-width: 800px) { .thumb-strip { grid-template-columns: repeat(3, minmax(0, 1fr)); } .steps, .empty-points { grid-template-columns: 1fr 1fr; } }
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
        visible, hidden = items, 0
    else:
        current_index = next((index for index, item in enumerate(items) if item[0] == current_key), 0)
        start = max(0, min(current_index - 2, len(items) - THUMBNAIL_LIMIT))
        visible, hidden = items[start:start + THUMBNAIL_LIMIT], len(items) - THUMBNAIL_LIMIT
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


def _result_photo(name: str, data: bytes) -> str:
    return f'<div class="result-frame"><img src="{_image_data_uri(name, data)}" alt="{_safe_text(name)}"></div>'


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
        if row["Field"] in RESULT_HIDDEN_FIELDS:
            continue
        if row["Value"] in (None, ""):
            continue
        if row["Field"] in DISPLAY_AMOUNT_FIELDS:
            try:
                row["Value"] = format_amount(row["Value"])
            except (InvalidOperation, ValueError):
                pass
        rows.append(row)
    return rows


def _review_hint_html(record: dict) -> str:
    hints = record.get("_cause_hints") or suggest_causes(record)
    items = "".join(f'<li><strong>{_safe_text(hint["cause"])}</strong><br><span>Check: {_safe_text(hint["check"])}</span> <em>({ _safe_text(hint["confidence"]) })</em></li>' for hint in hints)
    return f'<div class="reason-box"><strong>Possible cause (guess)</strong><ul>{items}</ul><small><em>{_safe_text(REVIEW_WARNING)}</em></small></div>'


def _sidebar() -> None:
    with st.sidebar:
        st.markdown("## How it works")
        st.markdown("1. Upload bill photos\n2. Codex reads each bill\n3. Amounts are checked\n4. Download the CSVs")
        st.markdown("### Supported bills")
        st.markdown("Restaurant · Grocery · Travel · Fuel")
        st.markdown("### Privacy")
        st.caption("Runs on localhost. Uploaded images are copied temporarily for processing; originals are never changed.")


st.markdown(UI_CSS, unsafe_allow_html=True)
_sidebar()
st.markdown('<div class="hero"><h1>Bill-to-Expense Agent</h1><p>Turn bill photos into reviewable, validated expense records.</p><div class="steps"><div class="step-chip">1 · Upload</div><div class="step-chip">2 · Scan</div><div class="step-chip">3 · Verify</div><div class="step-chip">4 · Download</div></div></div>', unsafe_allow_html=True)
st.info("Images are sent to Codex for extraction. Use this app only on localhost and do not upload bills you are not authorized to process.")

uploads = st.file_uploader("Upload bill images", type=["jpg", "jpeg", "png", "webp", "bmp", "heic"], accept_multiple_files=True)
too_many_uploads = bool(uploads and len(uploads) > MAX_UPLOADS)
if too_many_uploads:
    st.error("Please upload no more than 20 bill photos.")
elif uploads and len(uploads) > 10:
    st.warning("Large batch: about 30 seconds per mismatched bill, may take several minutes.")

game_rendered_this_run = False
if st.button("Process", type="primary", disabled=not uploads or too_many_uploads):
    st.session_state["game_visible"] = True
    st.session_state["game_run_id"] = uuid.uuid4().hex
    st.session_state["game_ready"] = False
    st.session_state.update(reset_run_state(st.session_state["game_run_id"]))
    game_rendered_this_run = True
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
    current = {"key": None, "started": 0.0}

    def render_thumbnails() -> None:
        scan_placeholder.markdown(_thumbnail_strip(upload_items, states, current["key"]), unsafe_allow_html=True)

    def show_step(path: Path, step: str) -> None:
        key = path.name
        if key != current["key"]:
            current["started"] = time.perf_counter()
        current["key"] = key
        elapsed = elapsed_seconds(current["started"], time.perf_counter())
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
            key = match.group(1)
            if key != current["key"]:
                current["started"] = time.perf_counter()
            current["key"] = key
        if message.startswith("  ->") and current["key"]:
            states[current["key"]] = {"label": "Needs review", "class": "review"} if "needs_review" in message else {"label": "Verified", "class": "verified"}
        render_thumbnails()

    render_thumbnails()
    game_placeholder = st.empty()
    with game_placeholder:
        st.components.v1.html(build_game_html(run_id=st.session_state["game_run_id"]), height=290, scrolling=False)
    with st.status("Processing bills…", expanded=False):
        result = process_uploaded_files(uploads, reader=UiReader(CodexReader()), progress=progress)
    st.success("Results are ready")
    st.toast("Results are ready")
    current["key"] = None
    render_thumbnails()
    for record in [*result["accepted"], *result["review"]]:
        record["_bill_id"] = stable_bill_id(record.get("source_photo", ""), record.get("image_bytes", b""))
        record["_base_category"] = record.get("category", "uncategorized")
    st.session_state["bill_result"] = result

result = st.session_state.get("bill_result")
if result:
    if st.session_state.get("game_visible") and not game_rendered_this_run:
        st.components.v1.html(build_game_html(run_id=st.session_state.get("game_run_id", "default"), ready=True), height=290, scrolling=False)
    if st.session_state.get("game_visible"):
        st.markdown('<div id="results-ready-marker" style="display:none"></div>', unsafe_allow_html=True)

    st.markdown('<div id="summary-anchor"></div>', unsafe_allow_html=True)
    accepted = result["accepted"]
    review = result["review"]
    all_records = [*accepted, *review]
    overrides = st.session_state.setdefault("category_overrides", {})
    for index, row in enumerate(all_records):
        if "_bill_id" not in row:
            row["_bill_id"] = stable_bill_id(row.get("source_photo", f"bill_{index}"), row.get("image_bytes", b""))
        row.setdefault("_base_category", row.get("category", "uncategorized"))
    apply_category_overrides(all_records, overrides)

    edit_key = f"edit_categories_{st.session_state.get('game_run_id', 'default')}"

    def _sync_editor_overrides() -> None:
        editor_state = st.session_state.get(edit_key, {})
        changed = editor_state.get("edited_rows", {}) if isinstance(editor_state, dict) else {}
        updated = dict(st.session_state.get("category_overrides", {}))
        for row_index, changes in changed.items():
            if isinstance(changes, dict) and changes.get("Category") in CATEGORY_CHOICES:
                updated[all_records[int(row_index)]["_bill_id"]] = changes["Category"]
        st.session_state["category_overrides"] = updated
        apply_category_overrides(all_records, updated)

    st.subheader("Summary")
    cards = [
        ("processed", "🧾", "Bills processed", len(all_records), ""),
        ("verified", "✅", "Verified", len(accepted), ""),
        ("review", "⚠️", "Needs review", len(review), ""),
        ("total", "₹", "Total verified", f"₹{format_amount(_verified_total(accepted))}", "Rs, verified bills only"),
    ]
    summary_html = [f'<div class="summary-card {kind}"><div class="icon">{_safe_text(icon)}</div><div class="label">{_safe_text(label)}</div><div class="value">{_safe_text(value)}</div><div class="caption">{_safe_text(caption)}</div></div>' for kind, icon, label, value, caption in cards]
    st.markdown(f'<div class="summary-grid">{"".join(summary_html)}</div>', unsafe_allow_html=True)

    spend = spend_by_category(accepted)
    if spend:
        st.markdown("#### Spend by category")
        st.bar_chart({category: float(total) for category, total in spend.items()})

    st.subheader("Results")
    run_id = st.session_state.get("game_run_id", "default")
    with st.container(border=True):
        st.markdown("**Filter and sort**")
        search = st.text_input("Search vendor or filename", key=f"search_{run_id}")
        status_filter = st.selectbox("Status", ["All", "Verified", "Needs review"], key=f"status_{run_id}")
        counts = category_counts(all_records)
        selected_categories = st.multiselect("Category", list(CATEGORY_CHOICES), format_func=lambda value: f"{value} ({counts.get(value, 0)})", key=f"categories_{run_id}")
        totals = [amount_value(row.get("total")) for row in all_records]
        totals = [value for value in totals if value is not None]
        amount_range = None
        if totals and min(totals) != max(totals):
            selected_amounts = st.slider("Amount range", float(min(totals)), float(max(totals)), (float(min(totals)), float(max(totals))), step=0.01, key=f"amount_{run_id}")
            amount_range = (Decimal(str(selected_amounts[0])), Decimal(str(selected_amounts[1])))
        valid_dates = [parsed for parsed in (parse_bill_date(row.get("date")) for row in all_records) if parsed is not None]
        date_range = None
        date_filter_active = False
        if valid_dates:
            default_dates = (min(valid_dates), max(valid_dates))
            selected_dates = st.date_input("Date range", value=default_dates, key=f"dates_{run_id}")
            if isinstance(selected_dates, (tuple, list)) and len(selected_dates) == 2:
                date_range = (selected_dates[0], selected_dates[1])
                date_filter_active = date_range != default_dates
            st.caption(f"{sum(parse_bill_date(row.get('date')) is None for row in all_records)} bills have no readable date")
        else:
            st.caption(f"{len(all_records)} bills have no readable date")
        sort_by = st.selectbox("Sort by", ["Original order", "Amount: low to high", "Amount: high to low", "Date: newest first", "Date: oldest first", "Vendor: A to Z"], key=f"sort_{run_id}")
        if st.button("Clear filters", key=f"clear_{run_id}"):
            for key in (f"search_{run_id}", f"status_{run_id}", f"categories_{run_id}", f"amount_{run_id}", f"dates_{run_id}", f"sort_{run_id}"):
                st.session_state.pop(key, None)
            st.rerun()

    visible = filter_records(all_records, search, status_filter, set(selected_categories), amount_range, date_range, date_filter_active)
    visible = sort_records(visible, sort_by)
    st.caption(f"Showing {len(visible)} of {len(all_records)} bills")

    with st.expander("Edit categories", expanded=False):
        editor_rows = [{"Bill": row.get("source_photo", ""), "Vendor": row.get("vendor", "") or "Vendor not read", "Total": format_amount(row.get("total", "")), "Category": row.get("category", "uncategorized")} for row in all_records]
        edited_rows = st.data_editor(editor_rows, hide_index=True, disabled=["Bill", "Vendor", "Total"], column_config={"Category": st.column_config.SelectboxColumn("Category", options=list(CATEGORY_CHOICES), required=True)}, key=edit_key, on_change=_sync_editor_overrides)
        if isinstance(edited_rows, list):
            st.session_state["category_overrides"] = editor_overrides(all_records, edited_rows, st.session_state.get("category_overrides", {}))
            apply_category_overrides(all_records, st.session_state["category_overrides"])

    if not visible:
        st.info("No bills match these filters")
    else:
        for index, row in enumerate(visible):
            source_name = row.get("source_photo", f"bill {index + 1}")
            category = row.get("category", "uncategorized") or "uncategorized"
            category_chip = "category-missing" if category == "uncategorized" else "category-chip"
            badge = '<span class="badge verified-badge">Verified</span>' if row.get("status") in {"accepted", "duplicate_flag"} else '<span class="badge review-badge">Needs review</span>'
            with st.container(border=True):
                st.markdown(f'<div class="result-header"><span class="result-name">{_safe_text(source_name)}</span><span><span class="{category_chip}">{_safe_text(category)}</span> {badge}</span></div>', unsafe_allow_html=True)
                image_col, values_col = st.columns([1, 2])
                with image_col:
                    if row.get("image_bytes"):
                        st.markdown(_result_photo(source_name, row["image_bytes"]), unsafe_allow_html=True)
                with values_col:
                    verified = row.get("status") in {"accepted", "duplicate_flag"}
                    if not verified:
                        st.markdown(f'<div class="reason-box"><strong>Review reason</strong><br>{_safe_text(row.get("review reason", ""))}</div>', unsafe_allow_html=True)
                        st.markdown(_review_hint_html(row), unsafe_allow_html=True)
                    vendor = row.get("vendor", "") or "Vendor not read"
                    vendor_class = "vendor-missing" if not row.get("vendor", "") else ""
                    summary_text = f'<div style="color:#172033;margin-bottom:.45rem"><strong>{_safe_text(row.get("date", ""))}</strong><br><span class="{vendor_class}">{_safe_text(vendor)}</span><br><strong>{_safe_text(compact_total_text(row.get("total", "")))}</strong></div>'
                    st.markdown(summary_text, unsafe_allow_html=True)
                    with st.expander("Details", expanded=False):
                        st.table(_display_value_rows(row))

    result["expenses_csv"] = csv_bytes(accepted, COLUMNS)
    result["review_csv"] = csv_bytes(review, COLUMNS)
    result["excel_bytes"] = build_excel_bytes(accepted, review)
    result["review_report_bytes"] = build_review_report_bytes(review)
    with st.container(border=True):
        st.markdown('<strong>Downloads</strong>', unsafe_allow_html=True)
        st.caption("Downloads include all bills. Filters and sorting only change what is shown here.")
        download_col, review_download_col, excel_download_col, review_report_col = st.columns(4)
        with download_col:
            st.download_button("Download verified bills CSV", result["expenses_csv"], "expenses.csv", "text/csv", width="stretch")
        with review_download_col:
            st.download_button("Download needs review CSV", result["review_csv"], "needs_review.csv", "text/csv", width="stretch")
        with excel_download_col:
            st.download_button("Download Excel (.xlsx)", result["excel_bytes"], "expenses.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", width="stretch")
        with review_report_col:
            if not review:
                st.caption("No bills need review")
            st.download_button("Download review report (.xlsx)", result["review_report_bytes"], "review_report.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", width="stretch", disabled=review_download_disabled(review))
else:
    st.markdown('<div class="empty-state"><h3>Drop 1-20 bill photos above to start</h3><p>We will scan, verify the math, and prepare reviewable CSVs.</p><div class="empty-points"><div class="empty-point"><strong>Math check</strong><br>Within Rs 1</div><div class="empty-point"><strong>Retries max 2</strong><br>Then review</div><div class="empty-point"><strong>Originals never changed</strong><br>Safe local workflow</div></div></div>', unsafe_allow_html=True)

st.markdown('<div class="footer">Built with Codex · runs on localhost</div>', unsafe_allow_html=True)
