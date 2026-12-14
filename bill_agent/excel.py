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
from .review import REVIEW_WARNING, suggest_causes


EXCEL_COLUMNS = [
    "source_photo", "date", "vendor", "category", "subtotal", "discount", "GST/tax",
    "tip", "rounding", "total", "currency", "payment method", "Status", "review reason", "Possible cause (guess)",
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
        number = Decimal(str(value))
        return float(number) if number.is_finite() else None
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
        "Possible cause (guess)": record.get("Possible cause (guess)", ""),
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


REPORT_COLUMNS = [
    "Bill", "Vendor", "Date", "Printed total", "Expected total", "Difference (signed)",
    "Possible cause (guess)", "What to check", "Confidence", "Your decision",
]


def _review_report_row(record: dict) -> list[object]:
    hints = record.get("_cause_hints") or suggest_causes(record)
    expected = None
    printed = _amount_value(record.get("total", ""))
    subtotal = _amount_value(record.get("subtotal", ""))
    discount = _amount_value(record.get("discount", "")) or 0
    tax = _amount_value(record.get("GST/tax", record.get("tax", ""))) or 0
    tip = _amount_value(record.get("tip", "")) or 0
    rounding = _amount_value(record.get("rounding", "")) or 0
    if subtotal is not None:
        expected = subtotal - abs(discount) + tip + rounding if record.get("tax_inclusive") is True else subtotal - abs(discount) + tax + tip + rounding
    difference = (printed - expected) if printed is not None and expected is not None else None
    return [
        _safe_text(record.get("source_photo", "")),
        _safe_text(record.get("vendor", "")),
        _date_value(record.get("date", "")),
        printed,
        expected,
        difference,
        _safe_text("\n".join(hint["cause"] for hint in hints)),
        _safe_text("\n".join(hint["check"] for hint in hints)),
        _safe_text(", ".join(dict.fromkeys(hint["confidence"] for hint in hints))),
        "",
    ]


def build_review_report_bytes(review: Iterable[dict]) -> bytes:
    workbook = Workbook()
    report = workbook.active
    report.title = "Review report"
    report.append(REPORT_COLUMNS)
    for record in review:
        report.append(_review_report_row(record))
    _style_sheet(report, REPORT_COLUMNS)
    for row in report.iter_rows(min_row=2):
        for cell in row:
            if REPORT_COLUMNS[cell.column - 1] in {"Printed total", "Expected total", "Difference (signed)"}:
                cell.number_format = "0.00"
            if REPORT_COLUMNS[cell.column - 1] == "Date" and isinstance(cell.value, date):
                cell.number_format = "dd-mm-yyyy"
            if REPORT_COLUMNS[cell.column - 1] in {"Possible cause (guess)", "What to check"}:
                cell.alignment = Alignment(wrap_text=True, vertical="top")
    for column in (7, 8):
        report.column_dimensions[get_column_letter(column)].width = 48

    readme = workbook.create_sheet("Read me")
    readme.append(["Review report"])
    readme.append([REVIEW_WARNING])
    readme.append(["How guesses are made"])
    readme.append(["Rules compare extracted subtotal, discount, tax, tip, rounding, total, and fuel litres/rate. They do not verify the cause and do not use an LLM."])
    readme.column_dimensions["A"].width = 100
    for cell in readme[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="2563EB")
    readme.freeze_panes = "A2"
    for row in readme.iter_rows():
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")

    output = BytesIO()
    workbook.save(output)
    return output.getvalue()


def review_download_disabled(review: Iterable[dict]) -> bool:
    return not bool(list(review))


__all__ = ["build_excel_bytes", "build_review_report_bytes", "review_download_disabled"]
