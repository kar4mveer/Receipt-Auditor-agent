"""CSV export for validated fake extracted records."""

from __future__ import annotations

import csv
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Iterable


COLUMNS = [
    "source_photo", "date", "vendor", "category", "subtotal", "discount", "GST/tax", "tip",
    "rounding", "total", "currency", "payment method", "status", "review reason", "Possible cause (guess)",
]

NUMERIC_COLUMNS = {"subtotal", "discount", "GST/tax", "tip", "rounding", "total"}


def safe_csv_value(value: object, column: str) -> object:
    """Prevent spreadsheet formula execution while preserving numeric fields."""
    if value is None:
        return ""
    text = str(value)
    if not text or text[0] not in "=+-@\t\r":
        return value
    if text[0] == "-" and column in NUMERIC_COLUMNS:
        try:
            Decimal(text)
            return value
        except InvalidOperation:
            pass
    return "'" + text


def write_csv(path: str | Path, records: Iterable[dict], columns: list[str] | None = None) -> None:
    """Write records with the specified schema; missing values stay blank."""
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", newline="", encoding="utf-8") as handle:
        fieldnames = columns or COLUMNS
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for record in records:
            row = {column: safe_csv_value(record.get(column, ""), column) for column in fieldnames}
            writer.writerow(row)

