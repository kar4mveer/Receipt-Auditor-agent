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
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None


def check_amounts(record: dict) -> AmountCheck:
    """Check a fake extracted record without guessing missing amounts."""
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

    # Blank components are not silently treated as zero: absence is not
    # evidence that the bill contains no charge.
    components_to_require = required if record.get("tax_inclusive") is not True else ("subtotal", "discount", "tip", "rounding")
    for name in components_to_require:
        raw = record.get(name)
        if raw in (None, "") or values[name] is None:
            return AmountCheck(False, "insufficient_amounts_to_verify")

    # Tax is informational for tax-inclusive bills and is not part of the
    # reconciliation equation.
    values["tax"] = values["tax"] or Decimal("0")

    if record.get("tax_inclusive") is True:
        expected = values["subtotal"] - values["discount"] + values["tip"] + values["rounding"]
        reason_ok = "tax_inclusive_match"
    else:
        expected = (
            values["subtotal"]
            - values["discount"]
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

