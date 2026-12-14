"""Amount validation for already-extracted bill fields.

This module deliberately does not perform OCR or read real bill photos.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Optional


TOLERANCE = Decimal("1.00")


@dataclass(frozen=True)
class AmountCheck:
    ok: bool
    reason: str
    expected: Optional[Decimal] = None
    actual: Optional[Decimal] = None
    difference: Optional[Decimal] = None


def _money(value: object) -> Optional[Decimal]:
    if value is None or value == "":
        return None
    try:
        number = Decimal(str(value))
        return number if number.is_finite() else None
    except (InvalidOperation, ValueError):
        return None


def check_amounts(record: dict) -> AmountCheck:
    """Check extracted amounts without changing numbers to force a match.

    An omitted optional line means the bill does not show that line and is
    safely treated as zero. An explicit null/blank means the line was present
    or expected but unreadable, so the bill is not verifiable.
    """
    total = _money(record.get("total"))
    if total is None:
        return AmountCheck(False, "insufficient_amounts_to_verify")

    category = str(record.get("category") or "").strip().lower()
    litres = _money(record.get("litres"))
    rate = _money(record.get("rate"))
    if category == "fuel" and litres is not None and rate is not None:
        expected = litres * rate
        difference = abs(expected - total)
        return AmountCheck(
            difference <= TOLERANCE,
            "fuel_litres_rate_match" if difference <= TOLERANCE else "amount_mismatch",
            expected,
            total,
            difference,
        )

    required = ("subtotal", "discount", "tax", "tip", "rounding")
    values = {name: _money(record.get(name)) for name in required}
    if values["subtotal"] is None:
        return AmountCheck(False, "insufficient_amounts_to_verify")

    for name in required[1:]:
        if name not in record:
            values[name] = Decimal("0")
        elif record[name] in (None, "") or values[name] is None:
            return AmountCheck(False, "insufficient_amounts_to_verify")

    if "tax_inclusive" in record and record["tax_inclusive"] is not None and type(record["tax_inclusive"]) is not bool:
        return AmountCheck(False, "insufficient_amounts_to_verify")

    # A discount is a reduction whether the bill prints it as 67 or -67.
    discount = abs(values["discount"])

    if record.get("tax_inclusive") is True:
        expected = values["subtotal"] - discount + values["tip"] + values["rounding"]
        reason_ok = "tax_inclusive_match"
    else:
        expected = (
            values["subtotal"]
            - discount
            + values["tax"]
            + values["tip"]
            + values["rounding"]
        )
        reason_ok = "amount_match"

    difference = abs(expected - total)
    return AmountCheck(
        difference <= TOLERANCE,
        reason_ok if difference <= TOLERANCE else "amount_mismatch",
        expected,
        total,
        difference,
    )

