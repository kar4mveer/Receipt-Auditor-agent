import json
from pathlib import Path

import pytest

from bill_agent.codex_reader import CodexReader, process_folder


def test_reader_uses_utf8_stdin_and_safe_codex_flags(tmp_path):
    image = tmp_path / "bill.png"
    image.write_bytes(b"fake")
    calls = []

    def fake_run(command, **kwargs):
        calls.append((command, kwargs))
        return type("Result", (), {"returncode": 0, "stdout": json.dumps({"total": "10"}).encode()})()

    result = CodexReader(executable="codex", runner=fake_run).read(image)
    assert result["total"] == "10"
    command, kwargs = calls[0]
    assert "--image" in command and str(image) in command
    assert "--skip-git-repo-check" in command
    assert "--ephemeral" in command
    assert "--sandbox" in command and "read-only" in command
    assert "model_reasoning_effort=low" in command
    assert isinstance(kwargs["input"], bytes)
    assert b"JSON only" in kwargs["input"]


def test_prompt_names_validator_fields_and_tax_component_rule():
    from bill_agent.codex_reader import build_prompt

    prompt = build_prompt()
    for field in ("subtotal", "discount", "tax", "tip", "rounding", "total"):
        assert field in prompt
    assert "CGST + SGST" in prompt
    assert "numeric 0" in prompt
    assert "restaurant, grocery, travel, fuel, other" in prompt
    assert "bill or invoice numbers" in prompt
    assert "GST IDs" in prompt
    assert "quantities" in prompt
    assert "per-unit rates" in prompt


def test_extraction_fixture_keeps_date_and_fuel_measurements_as_named_fields():
    from bill_agent.codex_reader import _validate_response

    result = _validate_response(json.dumps({
        "date": "14-12-2026",
        "vendor": "Fuel Stop GST 27ABCDE1234F1Z5 invoice 9988",
        "category": "fuel",
        "litres": "10",
        "rate": "100",
        "total": "1000",
    }))
    assert result["date"] == "14-12-2026"
    assert result["litres"] == "10"
    assert result["rate"] == "100"
    assert "invoice_number" not in result


def test_extraction_rejects_uncontracted_bill_number_field():
    from bill_agent.codex_reader import CodexExtractionError, _validate_response

    with pytest.raises(CodexExtractionError):
        _validate_response('{"invoice_number": "9988", "total": "1000"}')


def test_category_is_normalized_to_allowed_value():
    from bill_agent.codex_reader import _csv_record

    assert _csv_record({"category": "Restaurant"}, "accepted")["category"] == "restaurant"
    assert _csv_record({"category": "groceries"}, "accepted")["category"] == "grocery"
    assert _csv_record({"category": "food"}, "accepted")["category"] == "restaurant"
    assert _csv_record({"category": "unknown place"}, "accepted")["category"] == "uncategorized"
    assert _csv_record({}, "accepted")["category"] == "uncategorized"


def test_original_filename_strips_processing_prefix():
    from bill_agent.codex_reader import original_filename

    assert original_filename("C:/tmp/0000_bill_06.png") == "bill_06.png"


def test_reader_debug_saves_raw_reply(tmp_path):
    image = tmp_path / "bill.png"
    image.write_bytes(b"fake")
    debug_dir = tmp_path / "debug"

    def fake_run(command, **kwargs):
        return type("Result", (), {"returncode": 0, "stdout": b'{"total": "10"}'})()

    CodexReader(executable="codex", runner=fake_run, debug_dir=debug_dir).read(image)
    assert (debug_dir / "bill.attempt1.txt").read_text(encoding="utf-8") == '{"total": "10"}'


def test_reader_rejects_non_json_and_unknown_keys(tmp_path):
    image = tmp_path / "bill.png"
    image.write_bytes(b"fake")

    def bad_run(command, **kwargs):
        return type("Result", (), {"returncode": 0, "stdout": b"not json"})()

    try:
        CodexReader(executable="codex", runner=bad_run).read(image)
    except Exception as exc:
        assert "valid_json" in str(exc)
    else:
        raise AssertionError("invalid JSON was accepted")


def test_reader_rejects_non_finite_json_numbers(tmp_path):
    from bill_agent.codex_reader import CodexExtractionError, _validate_response

    with pytest.raises(CodexExtractionError):
        _validate_response('{"total": NaN}')


def test_reader_rejects_string_tax_inclusive_flag(tmp_path):
    from bill_agent.codex_reader import CodexExtractionError, _validate_response

    with pytest.raises(CodexExtractionError):
        _validate_response('{"tax_inclusive": "true", "total": "10"}')


def test_folder_retries_mismatch_twice_and_reviews(tmp_path):
    image = tmp_path / "bill.png"
    image.write_bytes(b"fake")
    calls = []

    class FakeReader:
        def read(self, path, mismatch=None):
            calls.append(mismatch)
            total = str(110 + len(calls) - 1)
            return {"subtotal": "100", "discount": "0", "tax": "5", "tip": "0", "rounding": "0", "total": total}

    progress = []
    process_folder(tmp_path, tmp_path / "expenses.csv", tmp_path / "review.csv", FakeReader(), progress.append)
    assert len(calls) == 3
    assert calls[0] is None
    assert "expected 105" in calls[1]
    assert "expected 105" in calls[2]
    assert "needs_review" in progress[-1]
    assert progress[-1].endswith("s)")


def test_same_amount_retry_stops_early_and_reviews(tmp_path):
    image = tmp_path / "bill.png"
    image.write_bytes(b"fake")
    calls = []

    class FakeReader:
        def read(self, path, mismatch=None):
            calls.append(mismatch)
            return {"subtotal": "100", "discount": "0", "tax": "5", "tip": "0", "rounding": "0", "total": "110"}

    progress = []
    from bill_agent.codex_reader import process_folder

    process_folder(tmp_path, tmp_path / "expenses.csv", tmp_path / "review.csv", FakeReader(), progress.append)
    assert len(calls) == 2
    assert progress[-1].endswith("s)")


def test_review_keeps_values_and_uses_specific_reason_with_normalized_fields(tmp_path):
    image = tmp_path / "wrong.png"
    image.write_bytes(b"fake")

    class FakeReader:
        def read(self, path, mismatch=None):
            return {
                "date": "2026-12-14",
                "vendor": "Sample Grocery",
                "subtotal": "821",
                "discount": "-21",
                "currency": "Rs",
                "total": "850",
            }

    from bill_agent.web import process_uploaded_files

    class Upload:
        name = "wrong.png"

        def getvalue(self):
            return b"fake"

    result = process_uploaded_files([Upload()], reader=FakeReader())
    row = result["review"][0]
    assert row["date"] == "2026-12-14"
    assert row["vendor"] == "Sample Grocery"
    assert row["subtotal"] == "821"
    assert row["discount"] == "21"
    assert row["currency"] == "INR"
    assert row["total"] == "850"
    assert row["review reason"] == "Expected 800.00, bill shows 850.00 (difference 50.00)"
    csv_text = result["review_csv"].decode("utf-8")
    assert "Sample Grocery" in csv_text
    assert "Expected 800.00, bill shows 850.00 (difference 50.00)" in csv_text


def test_later_retry_reader_error_keeps_last_extracted_values(tmp_path):
    image = tmp_path / "wrong.png"
    image.write_bytes(b"fake")

    class FakeReader:
        calls = 0

        def read(self, path, mismatch=None):
            self.calls += 1
            if self.calls == 1:
                return {"date": "2026-12-14", "vendor": "Sample", "subtotal": "100", "discount": "0", "tax": "5", "tip": "0", "rounding": "0", "total": "110"}
            raise OSError("temporary reader failure")

    from bill_agent.web import process_uploaded_files

    class Upload:
        name = "wrong.png"

        def getvalue(self):
            return b"fake"

    result = process_uploaded_files([Upload()], reader=FakeReader())
    assert result["review"][0]["vendor"] == "Sample"
    assert result["review"][0]["subtotal"] == "100"


def test_folder_flags_exact_duplicate_and_keeps_original(tmp_path):
    first = tmp_path / "one.png"
    second = tmp_path / "two.png"
    first.write_bytes(b"same")
    second.write_bytes(b"same")

    class FakeReader:
        def read(self, path, mismatch=None):
            return {"subtotal": "100", "discount": "0", "tax": "5", "tip": "0", "rounding": "0", "total": "105"}

    progress = []
    process_folder(tmp_path, tmp_path / "expenses.csv", tmp_path / "review.csv", FakeReader(), progress.append)
    assert any("duplicate_flag" in line for line in progress)
    assert first.read_bytes() == b"same"
    assert second.read_bytes() == b"same"

