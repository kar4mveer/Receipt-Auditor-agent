from bill_agent.review import REVIEW_WARNING, suggest_causes


def _causes(record):
    return [hint["cause"] for hint in suggest_causes(record)]


def test_557_vs_587_has_higher_and_one_digit_hints():
    causes = _causes({"subtotal": "557", "total": "587"})
    assert any("charge may be missing" in cause for cause in causes)
    assert any("One digit may be misread" in cause for cause in causes)


def test_893_vs_913_has_higher_but_not_one_digit_hint():
    causes = _causes({"subtotal": "893", "total": "913"})
    assert any("charge may be missing" in cause for cause in causes)
    assert not any("One digit may be misread" in cause for cause in causes)


def test_discount_not_applied_hint():
    causes = _causes({"subtotal": "846", "discount": "46", "total": "846"})
    assert any("Discount is listed but may not be applied" in cause for cause in causes)


def test_confidence_is_never_high_and_warning_is_fixed():
    hints = suggest_causes({"subtotal": "557", "total": "587"})
    assert hints
    assert all(hint["confidence"] in {"Low", "Medium"} for hint in hints)
    assert "automatic guesses" in REVIEW_WARNING
