from datetime import date
from io import BytesIO

from openpyxl import load_workbook

from bill_agent.excel import build_excel_bytes


def _records():
    accepted = [
        {"source_photo": "bill_01.png", "date": "12-12-2026", "vendor": "Cafe", "category": "restaurant", "subtotal": "100", "discount": "0", "tax": "5", "total": "105", "currency": "INR", "status": "accepted", "review reason": ""},
        {"source_photo": "bill_02.png", "date": "2026-12-13", "vendor": "Store", "category": "grocery", "subtotal": "200", "discount": "0", "tax": "0", "total": "200.5", "currency": "INR", "status": "accepted", "review reason": ""},
    ]
    review = [{"source_photo": "bill_03.png", "date": "14/12/2026", "vendor": "=BAD()", "category": "uncategorized", "subtotal": "300", "total": "301", "currency": "INR", "status": "needs_review", "review reason": "amount mismatch"}]
    return accepted, review


def test_xlsx_sheets_headers_freeze_dates_amounts_summary_and_injection():
    accepted, review = _records()
    workbook = load_workbook(BytesIO(build_excel_bytes(accepted, review)))

    assert workbook.sheetnames == ["All transactions", "Verified", "Needs review", "Category summary"]
    all_sheet = workbook["All transactions"]
    assert all_sheet.freeze_panes == "A2"
    assert all_sheet.auto_filter.ref.startswith("A1:")
    assert all_sheet["B2"].value.date() == date(2026, 12, 12)
    assert all_sheet["B2"].number_format == "dd-mm-yyyy"
    assert all_sheet["J3"].value == 200.5
    assert all_sheet["J3"].number_format == "0.00"
    assert all_sheet["C4"].value == "'=BAD()"
    assert all_sheet["A1"].font.bold

    summary = workbook["Category summary"]
    rows = {summary.cell(row, 1).value: (summary.cell(row, 2).value, summary.cell(row, 3).value) for row in range(2, summary.max_row + 1)}
    assert rows["restaurant"] == (1, 105.0)
    assert rows["grocery"] == (1, 200.5)
    assert rows["Grand total"] == (2, 305.5)
