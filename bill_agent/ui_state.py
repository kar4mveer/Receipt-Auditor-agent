"""Pure display-state helpers for the Streamlit bill review UI."""

from __future__ import annotations

import hashlib
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Iterable


CATEGORY_CHOICES = ("restaurant", "grocery", "travel", "fuel", "other", "uncategorized")


def reset_run_state(run_id: str) -> dict[str, object]:
    """Return fresh per-run UI state so widgets cannot inherit old categories."""
    return {"category_overrides": {}, "filter_run_id": run_id}


def stable_bill_id(filename: str, content: bytes) -> str:
    digest = hashlib.sha256()
    digest.update(filename.encode("utf-8", errors="replace"))
    digest.update(b"\0")
    digest.update(content)
    return digest.hexdigest()


def parse_bill_date(value: object) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value or "").strip()
    for pattern in ("%d-%m-%Y", "%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, pattern).date()
        except ValueError:
            pass
    return None


def amount_value(value: object) -> Decimal | None:
    if value in (None, ""):
        return None
    try:
        number = Decimal(str(value))
        return number if number.is_finite() else None
    except (InvalidOperation, ValueError, TypeError):
        return None


def apply_category_overrides(records: list[dict], overrides: dict[str, str]) -> list[dict]:
    for record in records:
        bill_id = record.get("_bill_id")
        if bill_id in overrides:
            record["category"] = overrides[bill_id]
    return records


def category_counts(records: Iterable[dict]) -> dict[str, int]:
    counts = {category: 0 for category in CATEGORY_CHOICES}
    for record in records:
        category = str(record.get("category") or "uncategorized")
        counts[category if category in counts else "uncategorized"] += 1
    return counts


def _status(record: dict) -> str:
    return "Verified" if record.get("status") in {"accepted", "duplicate_flag"} else "Needs review"


def filter_records(records: list[dict], search: str = "", status: str = "All", categories: set[str] | None = None, amount_range: tuple[Decimal, Decimal] | None = None, date_range: tuple[date, date] | None = None, date_filter_active: bool = False) -> list[dict]:
    needle = search.casefold().strip()
    filtered = []
    for record in records:
        if needle and needle not in f"{record.get('vendor', '')} {record.get('source_photo', '')}".casefold():
            continue
        if status != "All" and _status(record) != status:
            continue
        category = str(record.get("category") or "uncategorized")
        if categories and category not in categories:
            continue
        total = amount_value(record.get("total"))
        if amount_range and (total is None or total < amount_range[0] or total > amount_range[1]):
            continue
        if date_filter_active and date_range:
            parsed = parse_bill_date(record.get("date"))
            if parsed is None or not (date_range[0] <= parsed <= date_range[1]):
                continue
        filtered.append(record)
    return filtered


def sort_records(records: list[dict], sort_by: str) -> list[dict]:
    indexed = list(enumerate(records))

    def amount_key(item):
        value = amount_value(item[1].get("total"))
        return (value is None, value if value is not None else Decimal("0"), item[0])

    def date_key(item):
        value = parse_bill_date(item[1].get("date"))
        return (value is None, value if value is not None else date.min, item[0])

    if sort_by in {"Default", "Original order"}:
        return [record for _, record in indexed]
    if sort_by == "Amount: low to high":
        indexed.sort(key=amount_key)
    elif sort_by == "Amount: high to low":
        indexed.sort(key=lambda item: (amount_key(item)[0], -(amount_key(item)[1]), item[0]))
    elif sort_by == "Date: newest first":
        indexed.sort(key=lambda item: (date_key(item)[0], -(date_key(item)[1].toordinal()), item[0]))
    elif sort_by == "Date: oldest first":
        indexed.sort(key=date_key)
    return [record for _, record in indexed]


def spend_by_category(records: Iterable[dict]) -> dict[str, Decimal]:
    totals = {category: Decimal("0") for category in CATEGORY_CHOICES}
    for record in records:
        if _status(record) != "Verified":
            continue
        category = str(record.get("category") or "uncategorized")
        category = category if category in totals else "uncategorized"
        total = amount_value(record.get("total"))
        if total is not None:
            totals[category] += total
    return {category: total for category, total in totals.items() if total != 0}


def compact_spend_rows(records: Iterable[dict], max_rows: int = 6) -> list[tuple[str, Decimal]]:
    """Return a compact, descending spend list with any remainder grouped as Other."""
    totals = sorted(spend_by_category(records).items(), key=lambda item: (-item[1], item[0]))
    if len(totals) <= max_rows:
        return totals
    keep = max(1, max_rows - 1)
    other = sum((value for _, value in totals[keep:]), Decimal("0"))
    return [*totals[:keep], ("Other", other)]


def editor_overrides(records: list[dict], edited_rows: Iterable[dict], current: dict[str, str]) -> dict[str, str]:
    updated = dict(current)
    for record, edited in zip(records, edited_rows):
        category = edited.get("Category")
        if category in CATEGORY_CHOICES:
            updated[record["_bill_id"]] = category
    return updated
