"""Excel export for UI-selected bill records."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from io import BytesIO
from typing import Iterable

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .codex_reader import CATEGORY_OPTIONS


EXCEL_COLUMNS = [
    "source_photo", "date", "vendor", "category", "subtotal", "discount", "GST/tax",
    "tip", "rounding", "total", "currency", "payment method", "Status", "review reason",
]
AMOUNT_COLUMNS = {"subtotal", "discount", "GST/tax", "tip", "rounding", "total"}
TEXT_COLUMNS = set(EXCEL_COLUMNS) - AMOUNT_COLUMNS - {"date"}


def _date_value(value: object) -> object:
    if isinstance(value, (date, datetime)):
        return value
    text = str(value or "").strip()
    for pattern in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, pattern).date()
        except ValueError:
            pass
    return value


def _amount_value(value: object) -> object:
    if value in (None, ""):
        return None
    try:
        return float(Decimal(str(value)))
    except (InvalidOperation, ValueError, TypeError):
        return _safe_text(value)


def _safe_text(value: object) -> object:
    if value is None:
        return ""
    text = str(value)
    return "'" + text if text and text[0] in "=+-@" else text


def _excel_row(record: dict, status: str) -> list[object]:
    values = {
        "source_photo": record.get("source_photo", ""),
        "date": _date_value(record.get("date", "")),
        "vendor": record.get("vendor", ""),
        "category": record.get("category", "uncategorized") or "uncategorized",
        "subtotal": record.get("subtotal", ""),
        "discount": record.get("discount", ""),
        "GST/tax": record.get("GST/tax", ""),
        "tip": record.get("tip", ""),
        "rounding": record.get("rounding", ""),
        "total": record.get("total", ""),
        "currency": record.get("currency", "INR"),
        "payment method": record.get("payment method", ""),
        "Status": status,
        "review reason": record.get("review reason", ""),
    }
    return [_amount_value(values[column]) if column in AMOUNT_COLUMNS else (_safe_text(values[column]) if column in TEXT_COLUMNS else values[column]) for column in EXCEL_COLUMNS]


def _style_sheet(sheet, headers: list[str]) -> None:
    header_fill = PatternFill("solid", fgColor="2563EB")
    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{max(sheet.max_row, 1)}"
    for column_index, header in enumerate(headers, start=1):
        letter = get_column_letter(column_index)
        width = min(36, max(12, max(len(str(sheet.cell(row, column_index).value or "")) for row in range(1, sheet.max_row + 1)) + 2))
        sheet.column_dimensions[letter].width = width
    for row in sheet.iter_rows(min_row=2):
        for cell in row:
            if headers[cell.column - 1] in AMOUNT_COLUMNS:
                cell.number_format = "0.00"
            elif headers[cell.column - 1] == "date" and isinstance(cell.value, date):
                cell.number_format = "dd-mm-yyyy"


def _write_transactions(sheet, records: Iterable[dict], statuses: Iterable[str] | None = None) -> None:
    sheet.append(EXCEL_COLUMNS)
    status_values = list(statuses) if statuses is not None else []
    for index, record in enumerate(records):
        status = status_values[index] if index < len(status_values) else ("Verified" if record.get("status") in {"accepted", "duplicate_flag"} else "Needs review")
        sheet.append(_excel_row(record, status))
    _style_sheet(sheet, EXCEL_COLUMNS)


def build_excel_bytes(accepted: Iterable[dict], review: Iterable[dict]) -> bytes:
    accepted_rows = list(accepted)
    review_rows = list(review)
    workbook = Workbook()
    all_sheet = workbook.active
    all_sheet.title = "All transactions"
    _write_transactions(all_sheet, accepted_rows + review_rows, ["Verified"] * len(accepted_rows) + ["Needs review"] * len(review_rows))
    verified_sheet = workbook.create_sheet("Verified")
    _write_transactions(verified_sheet, accepted_rows, ["Verified"] * len(accepted_rows))
    review_sheet = workbook.create_sheet("Needs review")
    _write_transactions(review_sheet, review_rows, ["Needs review"] * len(review_rows))

    summary = workbook.create_sheet("Category summary")
    summary_headers = ["Category", "Bills", "Total amount"]
    summary.append(summary_headers)
    totals: dict[str, tuple[int, Decimal]] = {}
    for record in accepted_rows:
        category = str(record.get("category") or "uncategorized")
        amount = _amount_value(record.get("total", ""))
        total = Decimal(str(amount)) if isinstance(amount, (int, float)) else Decimal("0")
        count, current_total = totals.get(category, (0, Decimal("0")))
        totals[category] = (count + 1, current_total + total)
    for category in [*CATEGORY_OPTIONS, "uncategorized"]:
        if category in totals:
            count, total = totals[category]
            summary.append([_safe_text(category), count, float(total)])
    grand_total = sum((total for _, total in totals.values()), Decimal("0"))
    summary.append(["Grand total", sum(count for count, _ in totals.values()), float(grand_total)])
    _style_sheet(summary, summary_headers)
    for row in range(2, summary.max_row + 1):
        summary.cell(row, 3).number_format = "0.00"

    output = BytesIO()
    workbook.save(output)
    return output.getvalue()


__all__ = ["build_excel_bytes"]
