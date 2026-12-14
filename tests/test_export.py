import csv

from bill_agent.export import COLUMNS, write_csv


def test_csv_has_required_columns_and_blank_missing_values(tmp_path):
    destination = tmp_path / "expenses.csv"
    write_csv(destination, [{"date": "2026-12-14", "vendor": "Example", "total": "100", "status": "accepted"}])

    with destination.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))

    assert list(rows[0]) == COLUMNS
    assert rows[0]["currency"] == ""
    assert rows[0]["total"] == "100"


def test_csv_preserves_numeric_negative_values_but_escapes_text_formulas(tmp_path):
    destination = tmp_path / "safe.csv"
    write_csv(destination, [{"vendor": "=HYPERLINK(\"http://bad\")", "rounding": "-0.16", "total": "105"}])

    with destination.open(newline="", encoding="utf-8") as handle:
        row = next(csv.DictReader(handle))

    assert row["vendor"].startswith("'=HYPERLINK")
    assert row["rounding"] == "-0.16"


def test_csv_escapes_plus_prefixed_numeric_text(tmp_path):
    destination = tmp_path / "safe_plus.csv"
    write_csv(destination, [{"total": "+1"}])

    with destination.open(newline="", encoding="utf-8") as handle:
        row = next(csv.DictReader(handle))

    assert row["total"] == "'+1"


def test_review_csv_keeps_custom_source_photo_column(tmp_path):
    destination = tmp_path / "review.csv"
    write_csv(destination, [{"source_photo": "bill.png", "vendor": "Example", "status": "needs_review"}], columns=COLUMNS)

    with destination.open(newline="", encoding="utf-8") as handle:
        row = next(csv.DictReader(handle))

    assert row["source_photo"] == "bill.png"

