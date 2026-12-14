"""Testable Streamlit-facing processing helpers.

Uploaded files are copied to a temporary directory and are not retained.
"""

from __future__ import annotations

import csv
import io
import tempfile
from pathlib import Path
from typing import Callable, Iterable

from .codex_reader import CATEGORY_OPTIONS, CodexReader, _process_images, original_filename
from .export import COLUMNS, safe_csv_value


def process_uploaded_files(uploaded_files: Iterable[object], reader: CodexReader | None = None, progress: Callable[[str], None] = lambda _message: None) -> dict:
    """Process Streamlit UploadedFile-like objects without retaining uploads."""
    with tempfile.TemporaryDirectory(prefix="bill_agent_uploads_") as temp_name:
        temp_dir = Path(temp_name)
        image_bytes: dict[str, bytes] = {}
        paths = []
        for index, uploaded in enumerate(uploaded_files):
            name = Path(str(getattr(uploaded, "name", f"bill_{index}.png"))).name
            suffix = Path(name).suffix.lower() or ".png"
            path = temp_dir / f"{index:04d}_{name}"
            data = uploaded.getvalue() if hasattr(uploaded, "getvalue") else uploaded.getbuffer().tobytes()
            path.write_bytes(data)
            image_bytes[str(path)] = data
            paths.append(path)

        active_reader = reader or CodexReader()
        accepted, review = _process_images(paths, active_reader, progress)
        for record in [*accepted, *review]:
            source = record.get("_source_path", record.get("source_photo", ""))
            if source in image_bytes:
                record["image_bytes"] = image_bytes[source]
            record["source_photo"] = original_filename(source) if source else ""
            record.pop("_source_path", None)

        return {
            "accepted": accepted,
            "review": review,
            "expenses_csv": csv_bytes(accepted, COLUMNS),
            "review_csv": csv_bytes(review, COLUMNS),
        }


def csv_bytes(records: Iterable[dict], columns: list[str]) -> bytes:
    stream = io.StringIO(newline="")
    write_csv_to_stream(stream, records, columns)
    return stream.getvalue().encode("utf-8")


def write_csv_to_stream(stream: io.StringIO, records: Iterable[dict], columns: list[str]) -> None:
    import csv

    writer = csv.DictWriter(stream, fieldnames=columns, extrasaction="ignore")
    writer.writeheader()
    for record in records:
        writer.writerow({column: safe_csv_value(record.get(column, ""), column) for column in columns})


def value_table_rows(record: dict) -> list[dict[str, object]]:
    """Convert extracted values to the simple two-column UI shape."""
    return [
        {"Field": key, "Value": value}
        for key, value in record.items()
        if key != "image_bytes"
    ]


def set_category(record: dict, category: str) -> None:
    if category in CATEGORY_OPTIONS:
        record["category"] = category

