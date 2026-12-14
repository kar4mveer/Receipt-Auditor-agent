import csv
import io

from bill_agent.web import csv_bytes, process_uploaded_files, value_table_rows


class FakeUpload:
    def __init__(self, name, data=b"fake-image"):
        self.name = name
        self._data = data

    def getvalue(self):
        return self._data


class FakeReader:
    def read(self, path, mismatch=None):
        if path.name.endswith("review.png"):
            return {"subtotal": "100", "total": "120"}
        return {"subtotal": "100", "discount": "0", "tax": "5", "tip": "0", "rounding": "0", "total": "105"}


def test_uploaded_files_return_tables_csvs_and_image_bytes():
    result = process_uploaded_files(
        [FakeUpload("verified.png"), FakeUpload("review.png")],
        reader=FakeReader(),
    )

    assert result["accepted"][0]["status"] == "accepted"
    assert result["accepted"][0]["image_bytes"] == b"fake-image"
    assert result["review"][0]["status"] == "needs_review"
    assert result["review"][0]["review reason"] == "Expected 100.00, bill shows 120.00 (difference 20.00)"

    expense_rows = list(csv.DictReader(io.StringIO(result["expenses_csv"].decode())))
    review_rows = list(csv.DictReader(io.StringIO(result["review_csv"].decode())))
    assert expense_rows[0]["total"] == "105"
    assert review_rows[0]["source_photo"].endswith("review.png")


def test_uploaded_processing_reports_progress_and_does_not_retain_paths(tmp_path):
    messages = []
    result = process_uploaded_files([FakeUpload("bill.png")], reader=FakeReader(), progress=messages.append)

    assert any(message.startswith("[1/1]") for message in messages)
    assert result["accepted"][0]["source_photo"] == "bill.png"


def test_value_table_rows_is_two_columns_and_hides_image_bytes():
    rows = value_table_rows({"vendor": "Example", "total": "105", "image_bytes": b"image"})
    assert rows == [
        {"Field": "vendor", "Value": "Example"},
        {"Field": "total", "Value": "105"},
    ]


def test_category_change_updates_download_csv_without_reprocessing():
    result = process_uploaded_files([FakeUpload("bill.png")], reader=FakeReader())
    result["accepted"][0]["category"] = "restaurant"
    result["review"].append({"source_photo": "review.png", "category": "grocery", "status": "needs_review"})
    csv_text = csv_bytes(result["accepted"], ["category", "total"]).decode("utf-8")
    assert "restaurant" in csv_text
    review_csv_text = csv_bytes(result["review"], ["source_photo", "category", "status"]).decode("utf-8")
    assert "grocery" in review_csv_text
