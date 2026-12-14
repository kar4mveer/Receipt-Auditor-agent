"""Command-line entry point for processing a folder of bill images."""

from __future__ import annotations

import argparse

from .codex_reader import process_folder


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract bill images through read-only Codex calls")
    parser.add_argument("--input-dir", required=True)
    parser.add_argument("--expenses-csv", required=True)
    parser.add_argument("--review-csv", required=True)
    parser.add_argument("--debug", action="store_true", help="save raw Codex replies under outputs/codex_debug")
    args = parser.parse_args()
    process_folder(args.input_dir, args.expenses_csv, args.review_csv, debug_dir="outputs/codex_debug" if args.debug else None)


if __name__ == "__main__":
    main()

