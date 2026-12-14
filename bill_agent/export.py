"""CSV export for validated fake extracted records."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterable


COLUMNS = [
    "date", "vendor", "category", "subtotal", "discount", "GST/tax", "tip",
    "rounding", "total", "currency", "payment method", "status", "review reason",
]


def write_csv(path: str | Path, records: Iterable[dict], columns: list[str] | None = None) -> None:
    """Write records with the specified schema; missing values stay blank."""
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", newline="", encoding="utf-8") as handle:
        fieldnames = columns or COLUMNS
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for record in records:
            row = {column: record.get(column, "") for column in COLUMNS}
            writer.writerow(row)

