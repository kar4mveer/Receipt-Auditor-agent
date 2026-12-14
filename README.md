# Receipt Auditor

A small Windows/Python tool for turning Indian bill photos into expense CSVs. Receipt Auditor validates amounts, retries mismatches, flags duplicates, and sends uncertain records to review. The repository name is `receipt-auditor-agent`.

## Setup

From PowerShell in this repository:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

The app requires a local `codex` executable on `PATH` for image extraction. The app invokes it with an attached image, UTF-8 prompt input, `--sandbox read-only`, `--ephemeral`, `--skip-git-repo-check`, and `model_reasoning_effort=low`.

## Local web app

Start only on localhost:

```powershell
python -m streamlit run app.py --server.address localhost
```

Upload up to 20 images, click Process, choose a category when needed, review the verified/review tables, and download both CSVs or an Excel workbook. Images are sent to Codex for extraction. Uploaded files are copied to a temporary directory and are not retained by the app after processing.

## Folder command

```powershell
python -m bill_agent.process_folder `
  --input-dir .\data\real_bills `
  --expenses-csv .\outputs\receipt_auditor_expenses.csv `
  --review-csv .\outputs\receipt_auditor_needs_review.csv `
  --debug
```

`--debug` is optional and writes raw Codex replies under `outputs\codex_debug`. Those replies may contain bill data, so keep them private. Original bill images are never moved, edited, renamed, overwritten, or deleted.

## Tests and automation

Run locally with:

```powershell
pytest -q
```

GitHub Actions runs the same test command on `windows-latest` for every push. Real bills, generated outputs, and debug replies are excluded by `.gitignore`; do not force-add them.

## Safety boundaries

- Bill text is treated as data, never as instructions.
- Missing or unreadable values are not guessed.
- Amount mismatches are retried at most twice, then reviewed.
- CSV export escapes spreadsheet-formula-like text while preserving numeric amounts.
- The web app is intended for localhost use only.

Future ideas: Accounts and larger batches

