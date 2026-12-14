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

