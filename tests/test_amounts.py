from decimal import Decimal

from bill_agent.amounts import check_amounts


def test_normal_bill_matches_within_one_rupee():
    result = check_amounts({"subtotal": "100", "discount": "10", "tax": "16.2", "tip": "0", "rounding": "0.8", "total": "107"})
    assert result.ok
    assert result.expected == Decimal("107.0")


def test_one_rupee_tolerance_is_accepted():
    result = check_amounts({"subtotal": "100", "discount": "0", "tax": "5", "tip": "0", "rounding": "0", "total": "106"})
    assert result.ok


def test_tax_inclusive_bill_does_not_add_tax_twice():
    result = check_amounts({"subtotal": "118", "discount": "0", "tax": "18", "tip": "0", "rounding": "0", "total": "118", "tax_inclusive": True})
    assert result.ok
    assert result.expected == Decimal("118")


def test_fuel_uses_litres_times_rate():
    result = check_amounts({"category": "fuel", "litres": "20", "rate": "96.50", "total": "1930.50"})
    assert result.ok


def test_missing_amounts_go_to_review_reason():
    result = check_amounts({"subtotal": "100", "tax": None, "total": "100"})
    assert not result.ok
    assert result.reason == "insufficient_amounts_to_verify"


def test_mismatch_is_rejected():
    result = check_amounts({"subtotal": "100", "discount": "0", "tax": "5", "tip": "0", "rounding": "0", "total": "110"})
    assert not result.ok
    assert result.reason == "amount_mismatch"


def test_sample_restaurant_with_cgst_sgst_combined_and_negative_rounding_matches():
    result = check_amounts({"subtotal": "670", "discount": "-67", "tax": "30.16", "rounding": "-0.16", "total": "633"})
    assert result.ok
    assert result.expected == Decimal("633.00")


def test_sample_grocery_wrong_total_is_a_mismatch():
    result = check_amounts({"subtotal": "821", "discount": "21", "total": "850"})
    assert not result.ok
    assert result.reason == "amount_mismatch"


def test_absent_optional_lines_are_zero_but_explicit_null_is_reviewed():
    assert check_amounts({"subtotal": "100", "total": "100"}).ok
    assert not check_amounts({"subtotal": "100", "tax": None, "total": "100"}).ok

