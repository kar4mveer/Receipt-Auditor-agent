from datetime import date
from io import BytesIO

from openpyxl import load_workbook

from bill_agent.excel import build_excel_bytes, build_review_report_bytes, review_download_disabled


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


def test_review_report_has_signed_difference_warning_and_disabled_state():
    review = [{"source_photo": "bill_02.png", "vendor": "=BAD()", "date": "12-12-2026", "subtotal": "557", "total": "587", "status": "needs_review", "review reason": "mismatch"}]
    workbook = load_workbook(BytesIO(build_review_report_bytes(review)))
    assert workbook.sheetnames == ["Review report", "Read me"]
    report = workbook["Review report"]
    assert [cell.value for cell in report[1]] == ["Bill", "Vendor", "Date", "Printed total", "Expected total", "Difference (signed)", "Possible cause (guess)", "What to check", "Confidence", "Your decision"]
    assert report.freeze_panes == "A2"
    assert report["D2"].value == 587.0
    assert report["E2"].value == 557.0
    assert report["F2"].value == 30.0
    assert report["F2"].number_format == "0.00"
    assert report["B2"].value == "'=BAD()"
    assert "automatic guesses" in str(workbook["Read me"]["A2"].value)
    assert review_download_disabled([])
    assert not review_download_disabled(review)


def test_review_report_respects_tax_inclusive_amounts():
    from bill_agent.excel import _review_report_row

    row = _review_report_row({"source_photo": "bill.png", "subtotal": "118", "discount": "0", "GST/tax": "18", "total": "118", "tax_inclusive": True})
    assert row[3] == 118.0
    assert row[4] == 118.0
    assert row[5] == 0.0
