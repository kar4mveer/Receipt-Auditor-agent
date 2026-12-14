"""Deterministic, non-LLM hints for bills routed to manual review."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation


REVIEW_WARNING = "These are automatic guesses and may be wrong. Please check the original bill."


def _decimal(value: object) -> Decimal | None:
    if value in (None, ""):
        return None
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return None


def _record_value(record: dict, name: str) -> object:
    if name == "tax" and "tax" not in record:
        return record.get("GST/tax", "")
    return record.get(name, "")


def _one_digit_difference(expected: Decimal, printed: Decimal) -> bool:
    left = "".join(ch for ch in f"{expected:.2f}" if ch.isdigit()).lstrip("0")
    right = "".join(ch for ch in f"{printed:.2f}" if ch.isdigit()).lstrip("0")
    return len(left) == len(right) and sum(a != b for a, b in zip(left, right)) == 1


def _add(hints: list[dict], cause: str, check: str, confidence: str = "Medium") -> None:
    if cause not in {hint["cause"] for hint in hints} and len(hints) < 3:
        hints.append({"cause": cause, "check": check, "confidence": confidence if confidence in {"Low", "Medium"} else "Medium"})


def suggest_causes(record: dict) -> list[dict[str, str]]:
    """Return up to three cautious, rule-based possible causes."""
    hints: list[dict[str, str]] = []
    subtotal = _decimal(_record_value(record, "subtotal"))
    discount = _decimal(_record_value(record, "discount"))
    tax = _decimal(_record_value(record, "tax"))
    tip = _decimal(_record_value(record, "tip"))
    rounding = _decimal(_record_value(record, "rounding"))
    printed = _decimal(_record_value(record, "total"))
    litres = _decimal(_record_value(record, "litres"))
    rate = _decimal(_record_value(record, "rate"))

    if str(record.get("category", "")).casefold() == "fuel" and litres is not None and rate is not None and printed is not None:
        fuel_expected = litres * rate
        if abs(fuel_expected - printed) > Decimal("1"):
            _add(hints, "Litres or rate may be misread.", "Check the printed litres, rate, and fuel amount.")

    needed = (("subtotal", subtotal), ("total", printed))
    for field, value in needed:
        if value is None:
            _add(hints, f"Field {field} was not read, check the photo.", f"Check the {field} field on the original bill.", "Low")

    if subtotal is None or printed is None:
        if not hints:
            _add(hints, "Cause unclear, check the photo manually.", "Check all amount fields on the original bill.", "Low")
        return hints[:3]

    discount_value = abs(discount or Decimal("0"))
    tax_value = tax or Decimal("0")
    tip_value = tip or Decimal("0")
    rounding_value = rounding or Decimal("0")
    expected = subtotal - discount_value + tax_value + tip_value + rounding_value
    difference = printed - expected

    if abs(difference) > Decimal("1"):
        if difference > 0:
            _add(hints, "A charge may be missing from the extracted fields (service charge, packing, delivery, tip), or a line item was not read.", "Check for service charge, packing, delivery, tip, and unread line items.")
        else:
            _add(hints, "A discount or coupon may be applied but not read, or the printed total has a typo.", "Check discounts, coupons, and the printed total.")
        if _one_digit_difference(expected, printed):
            _add(hints, "One digit may be misread in the total or a line item.", "Compare each digit in the total and amount lines with the photo.", "Low")

    if discount_value > 0 and printed == subtotal:
        _add(hints, "Discount is listed but may not be applied in the printed total.", "Check whether the discount was subtracted from the printed total.")
    if discount_value > 0 and abs(abs(difference) - discount_value) <= Decimal("1"):
        _add(hints, "Discount may be double counted or not applied.", "Reconcile the discount exactly once.")
    if tax_value > 0 and (abs(abs(difference) - tax_value) <= Decimal("1") or abs(abs(difference) - tax_value / 2) <= Decimal("1")):
        _add(hints, "Tax may be counted twice or left out (check CGST and SGST).", "Check CGST and SGST and whether tax is already included.")
    if tip_value > 0 and abs(abs(difference) - tip_value) <= Decimal("1"):
        _add(hints, "Tip may be missing or double counted.", "Check the printed tip and whether it is included in total.")
    if not hints:
        _add(hints, "Cause unclear, check the photo manually.", "Check all line items and the printed total.", "Low")
    return hints[:3]


__all__ = ["REVIEW_WARNING", "suggest_causes"]
