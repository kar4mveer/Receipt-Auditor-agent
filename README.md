# Receipt Auditor

**Demo video:** https://youtu.be/NAxgkN98KlY

Repository: https://github.com/kar4mveer/Receipt-Auditor-agent (repo name: receipt-auditor-agent)

## What it does

Receipt Auditor reads receipt images through Codex, checks whether the amounts reconcile, and exports expense records.
It retries mismatches and sends unresolved or unreadable bills to Needs review with a reason.
Missing values are not guessed.

## Setup

Use Python 3.12 on Windows and a signed-in Codex CLI available on `PATH`.

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address localhost
```

The app was tested on Streamlit 1.68.0.

## Try it

The `samples/` directory contains 20 fake sample bills. Upload them in the app and press **Process**. Some bills may land in **Needs review** with a reason.

## Limits

Images are sent to Codex for reading. The app has been tested only on computer-generated bills, not real photographed bills. It runs on localhost only; there is no hosted URL.

Future ideas: Accounts and larger batches

## What it does

Receipt Auditor reads receipt images through Codex, checks whether the amounts reconcile, and exports expense records.
It retries mismatches and sends unresolved or unreadable bills to Needs review with a reason.
Missing values are not guessed.

## Setup

Use Python 3.12 on Windows and a signed-in Codex CLI available on `PATH`.

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address localhost
```

The app was tested on Streamlit 1.68.0.

## Try it

The `samples/` directory contains 20 fake sample bills. Upload them in the app and press **Process**. Some bills may land in **Needs review** with a reason.

## Limits

Images are sent to Codex for reading. The app has been tested only on computer-generated bills, not real photographed bills. It runs on localhost only; there is no hosted URL.

Future ideas: Accounts and larger batches
