"""Local Streamlit UI for Receipt Auditor."""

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
from bill_agent.ui_state import CATEGORY_CHOICES, apply_category_overrides, category_counts, compact_spend_rows, editor_overrides, filter_records, reset_run_state, sort_records, stable_bill_id
from bill_agent.ui import MAX_UPLOADS, build_game_html, compact_total_text, elapsed_seconds, format_amount, spend_bar_label, spend_bar_percent
from bill_agent.web import csv_bytes, process_uploaded_files, value_table_rows
from bill_agent.export import COLUMNS


DISPLAY_AMOUNT_FIELDS = {"subtotal", "discount", "GST/tax", "tip", "rounding", "total"}
RESULT_SUMMARY_FIELDS = {"date", "vendor", "category", "total"}
RESULT_HIDDEN_FIELDS = {"status", "review reason", "Possible cause (guess)", "source_photo", "image_bytes", "_cause_hints", *RESULT_SUMMARY_FIELDS}
THUMBNAIL_LIMIT = 6

st.set_page_config(page_title="Receipt Auditor", layout="wide")

UI_CSS = """
<style>
/* Light, explicit card colours: do not inherit dark browser/theme text. */
.app-header { padding: .25rem 0 .9rem; }
.app-header h1 { margin: 0; color: #172033; letter-spacing: -.03em; }
.app-header p { margin: .25rem 0 0; color: #526071; }
.hero { border: 1px solid #cfe0ff; border-radius: 18px; padding: 1.25rem 1.4rem; margin-bottom: 1.2rem; color: #172033; background: linear-gradient(120deg, #eaf3ff 0%, #f6faff 55%, #eef6ff 100%); }
.hero h1 { margin: 0; color: #172033; }
.hero p { margin: .25rem 0 .9rem; color: #45556b; }
.hero-tagline { margin: -.45rem 0 .9rem; color: #526071; }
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
.spend-card { max-height:220px; overflow:hidden; border:1px solid #dbe3ee; border-radius:12px; padding:.65rem .8rem; background:#fff; color:#172033; box-shadow:0 3px 12px rgba(31,41,55,.07); margin:.35rem 0 1rem; }
.spend-card h4 { margin:0; color:#172033; font-size:.95rem; } .spend-caption { color:#64748b; font-size:.75rem; margin:.1rem 0 .45rem; }
.spend-row { display:flex; align-items:center; gap:.45rem; margin:.28rem 0; font-size:.78rem; } .spend-label { flex:0 0 110px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; color:#334155; } .spend-track { display:block; flex:1; width:100%; height:14px; border-radius:999px; background:#e5e7eb; overflow:hidden; } .spend-fill { display:block; height:14px; min-width:0; border-radius:999px; background:#2563eb; } .spend-amount { flex:0 0 125px; text-align:right; color:#172033; font-variant-numeric:tabular-nums; }
@media (max-width: 800px) { .results-heading-row { display:block !important; } .results-controls { margin-top:.4rem; } }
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
        st.markdown("## Receipt Auditor")
        st.markdown("## How it works")
        st.markdown("1. Upload bill photos\n2. Codex reads each bill\n3. Amounts are checked\n4. Download the CSVs")
        st.markdown("### Supported bills")
        st.markdown("Restaurant · Grocery · Travel · Fuel")
        st.markdown("### Privacy")
        st.caption("Images are sent to Codex. Runs on localhost; uploaded images are temporary and originals are never changed.")


st.markdown(UI_CSS, unsafe_allow_html=True)
_sidebar()
st.markdown('<div class="hero"><h1>Doesn\'t just read receipts. Audits them.</h1><p>Bills ki photo daalo. Hisaab ready.</p><div class="hero-tagline">Reads your receipts, checks the math, and flags what looks wrong.</div><div class="steps"><div class="step-chip">1 · Upload</div><div class="step-chip">2 · Scan</div><div class="step-chip">3 · Verify</div><div class="step-chip">4 · Download</div></div></div>', unsafe_allow_html=True)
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

    spend_rows = compact_spend_rows(accepted)
    if spend_rows:
        verified_total = sum((total for _, total in spend_rows), Decimal("0"))
        chart_rows = "".join(
            f'<div class="spend-row"><span class="spend-label">{_safe_text(category)}</span>'
            f'<div class="spend-track"><div class="spend-fill" style="width:{max(1.5 if total > 0 else 0, spend_bar_percent(total, verified_total)):.2f}%"></div></div>'
            f'<span class="spend-amount">{spend_bar_label(total, verified_total)}</span></div>'
            for category, total in spend_rows
        )
        st.markdown(f'<div class="spend-card"><h4>Spend by category</h4><div class="spend-caption">Verified bills only</div>{chart_rows}</div>', unsafe_allow_html=True)

    run_id = st.session_state.get("game_run_id", "default")
    heading_col, controls_col = st.columns([1, 2])
    with heading_col:
        st.subheader("Results")
    with controls_col:
        counts = category_counts(all_records)
        filter_col, sort_col = st.columns(2)
        with filter_col:
            selected_categories = st.multiselect("Filter by category", list(CATEGORY_CHOICES), format_func=lambda value: f"{value} ({counts.get(value, 0)})", key=f"categories_{run_id}")
        with sort_col:
            sort_choice = st.selectbox("Sort by", ["Default", "Amount: low to high", "Amount: high to low", "Date: newest first", "Date: oldest first"], key=f"sort_{run_id}")

    visible = filter_records(all_records, categories=set(selected_categories))
    visible = sort_records(visible, "Original order" if sort_choice == "Default" else sort_choice)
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
            st.download_button("Download verified bills CSV", result["expenses_csv"], "receipt_auditor_expenses.csv", "text/csv", width="stretch")
        with review_download_col:
            st.download_button("Download needs review CSV", result["review_csv"], "receipt_auditor_needs_review.csv", "text/csv", width="stretch")
        with excel_download_col:
            st.download_button("Download Excel (.xlsx)", result["excel_bytes"], "receipt_auditor_expenses.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", width="stretch")
        with review_report_col:
            if not review:
                st.caption("No bills need review")
                st.download_button("Download review report (.xlsx)", result["review_report_bytes"], "receipt_auditor_review_report.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", width="stretch", disabled=review_download_disabled(review))
else:
    st.markdown('<div class="empty-state"><h3>Drop 1-20 bill photos above to start</h3><p>We will scan, verify the math, and prepare reviewable CSVs.</p><div class="empty-points"><div class="empty-point"><strong>Math check</strong><br>Within Rs 1</div><div class="empty-point"><strong>Retries max 2</strong><br>Then review</div><div class="empty-point"><strong>Originals never changed</strong><br>Safe local workflow</div></div></div>', unsafe_allow_html=True)

st.markdown('<div class="footer">Built with Codex · runs on localhost</div>', unsafe_allow_html=True)
