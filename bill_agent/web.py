"""Testable Streamlit-facing processing helpers.

Uploaded files are copied to a temporary directory and are not retained.
"""

from __future__ import annotations

import csv
import io
import tempfile
from pathlib import Path
from typing import Callable, Iterable

from .codex_reader import CodexReader, _process_images
from .export import COLUMNS, write_csv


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
        expenses_buffer = io.StringIO(newline="")
        review_buffer = io.StringIO(newline="")
        write_csv_to_stream(expenses_buffer, accepted, COLUMNS)
        write_csv_to_stream(review_buffer, review, ["source_photo", *COLUMNS])

        for record in [*accepted, *review]:
            source = record.get("source_photo", "")
            if source in image_bytes:
                record["image_bytes"] = image_bytes[source]
            record["source_photo"] = Path(source).name if source else ""

        return {
            "accepted": accepted,
            "review": review,
            "expenses_csv": expenses_buffer.getvalue().encode("utf-8"),
            "review_csv": review_buffer.getvalue().encode("utf-8"),
        }


def write_csv_to_stream(stream: io.StringIO, records: Iterable[dict], columns: list[str]) -> None:
    import csv

    writer = csv.DictWriter(stream, fieldnames=columns, extrasaction="ignore")
    writer.writeheader()
    for record in records:
        writer.writerow({column: record.get(column, "") for column in columns})


def value_table_rows(record: dict) -> list[dict[str, object]]:
    """Convert extracted values to the simple two-column UI shape."""
    return [
        {"Field": key, "Value": value}
        for key, value in record.items()
        if key != "image_bytes"
    ]

