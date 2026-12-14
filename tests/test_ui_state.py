from datetime import date
from decimal import Decimal
from pathlib import Path

from bill_agent.ui_state import apply_category_overrides, compact_spend_rows, filter_records, reset_run_state, sort_records, spend_by_category, stable_bill_id


def records():
    return [
        {"_bill_id": "a", "source_photo": "alpha.png", "vendor": "Cafe", "category": "restaurant", "total": "100", "date": "12-12-2026", "status": "accepted"},
        {"_bill_id": "b", "source_photo": "beta.png", "vendor": "Store", "category": "grocery", "total": "200", "date": "13-12-2026", "status": "needs_review"},
        {"_bill_id": "c", "source_photo": "gamma.png", "vendor": "Travel Co", "category": "travel", "total": "", "date": "", "status": "accepted"},
    ]


def test_stable_id_uses_filename_and_content_not_order():
    assert stable_bill_id("bill.png", b"x") == stable_bill_id("bill.png", b"x")
    assert stable_bill_id("bill.png", b"x") != stable_bill_id("other.png", b"x")
    assert stable_bill_id("bill.png", b"x") != stable_bill_id("bill.png", b"y")
    assert [row["_bill_id"] for row in sort_records(records(), "Amount: high to low")] != []


def test_new_run_clears_category_overrides_and_uses_new_filter_namespace():
    state = reset_run_state("new-run")
    assert state == {"category_overrides": {}, "filter_run_id": "new-run"}


def test_overrides_and_filters_use_edited_category():
    rows = records()
    apply_category_overrides(rows, {"a": "grocery"})
    assert filter_records(rows, categories={"grocery"})[0]["_bill_id"] == "a"
    assert filter_records(rows, search="travel co")[0]["_bill_id"] == "c"
    assert filter_records(rows, status="Needs review")[0]["_bill_id"] == "b"
    assert filter_records(rows, amount_range=(Decimal("150"), Decimal("250")))[0]["_bill_id"] == "b"
    assert filter_records(rows, date_range=(date(2026, 12, 13), date(2026, 12, 13)), date_filter_active=True)[0]["_bill_id"] == "b"
    assert len(filter_records(rows, date_range=(date(2026, 12, 13), date(2026, 12, 13)), date_filter_active=False)) == 3


def test_sort_options_are_stable_and_missing_values_go_last():
    rows = records()
    assert [r["_bill_id"] for r in sort_records(rows, "Original order")] == ["a", "b", "c"]
    assert [r["_bill_id"] for r in sort_records(rows, "Amount: low to high")] == ["a", "b", "c"]
    assert [r["_bill_id"] for r in sort_records(rows, "Amount: high to low")] == ["b", "a", "c"]
    assert [r["_bill_id"] for r in sort_records(rows, "Date: newest first")] == ["b", "a", "c"]
    assert [r["_bill_id"] for r in sort_records(rows, "Date: oldest first")] == ["a", "b", "c"]
    assert [r["_bill_id"] for r in sort_records(rows, "Default")] == ["a", "b", "c"]


def test_spend_chart_totals_use_verified_edited_categories_only():
    rows = records()
    apply_category_overrides(rows, {"a": "grocery"})
    assert spend_by_category(rows) == {"grocery": Decimal("100")}


def test_compact_spend_rows_sorts_and_groups_remainder():
    rows = []
    for index, category in enumerate(("restaurant", "grocery", "travel", "fuel", "other", "uncategorized")):
        rows.append({"_bill_id": str(index), "category": category, "total": str(600 - index * 50), "status": "accepted"})
    compact = compact_spend_rows(rows, max_rows=5)
    assert len(compact) == 5
    assert compact[0] == ("restaurant", Decimal("600"))
    assert compact[-1][0] == "Other"
    assert sum(value for _, value in compact) == sum(Decimal(str(600 - i * 50)) for i in range(6))


def test_app_has_no_per_card_category_widget():
    source = Path("app.py").read_text(encoding="utf-8")
    assert "category_card" not in source
