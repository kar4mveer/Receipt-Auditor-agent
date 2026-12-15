# Receipt Auditor — Codex Evidence Pack

Prepared: 2026-12-15 (Asia/Calcutta)

This pack records facts verified from the project files, Git history, local test runs, and statements in the project chat. Details not available are marked accordingly. No self-grade or score is included.

## 1. Project summary

Receipt Auditor is a Windows/Python Streamlit application for reading receipt images through Codex, checking bill arithmetic, routing unresolved or unreadable bills to Needs review, flagging possible duplicates, and exporting CSV/Excel records. It is intended for local use on localhost. The repository name is `receipt-auditor-agent` and the configured Git remote is `https://github.com/kar4mveer/Receipt-Auditor-agent.git`.

The documented safety rules are: never guess missing values; reconcile `subtotal - discount + tax + tip + rounding = total` within ±₹1.00; retry a mismatch at most twice after the initial read; never modify original images; and protect formula-like export text.

## 2. Eight lifecycle stages

### Understand

Captured the user problem, Indian restaurant/grocery/travel/fuel bill types, initial volume, required CSV fields, retry behavior, review routing, duplicate handling, and source-photo safety requirements.

Proof: `PROBLEM.md`, `SPEC.md`, `AGENTS.md`, and the initial project commits beginning with `cc3f726` on 2026-12-14.

### Plan

Defined the input/output contract, arithmetic rules, tax-inclusive handling, fuel litres × rate handling, missing-field policy, retry state, review reasons, duplicate flags, and verification strategy.

Proof: `PROBLEM.md`, `SPEC.md`, `AGENTS.md`.

### Build

Built amount validation, Codex image extraction wrapper, retry processing, CSV export, Excel export, rule-based review hints, category handling, stable UI state, Streamlit interface, and the embedded waiting game.

Proof: `bill_agent/amounts.py`, `bill_agent/codex_reader.py`, `bill_agent/export.py`, `bill_agent/excel.py`, `bill_agent/ui_state.py`, `bill_agent/ui.py`, `app.py`; commits including `b0ea555`, `e8b172f`, `09497ce`, `694bee0`, and `a5baa3c`.

### Test

Added deterministic tests for arithmetic tolerance, retries, non-finite values, strict JSON fields, CSV injection protection, Excel calculations, filters/sorts, spend bars, duplicate behavior, and UI contracts.

Proof: `tests/`, `pytest.ini`; local command `python -m pytest -q` recorded `64 passed in 1.28s`, 0 failures, and no warnings on 2026-12-14.

### Review

Performed a structured QA audit across arithmetic, parser contracts, retry state, Streamlit reruns, exports, privacy, file safety, and formula injection. Fixed the severe/risky/medium findings and documented remaining low-risk items.

Proof: `QA_REPORT.md`, commit `25138a9` (`Fix QA audit findings`).

### Document

Maintained the project working agreement, specification, problem statement, README, evidence pack, QA report, and repository/workflow naming. The README documents the local setup and explicitly states that no hosted URL is claimed.

Proof: `AGENTS.md`, `PROBLEM.md`, `SPEC.md`, `README.md`, `EVIDENCE.md`, `QA_REPORT.md`; commits `e070fb1`, `c2289fe`, and `c0bdacb`.

### Ship

Defined a local runnable release: install `requirements.txt`, use Python 3.12, and run `python -m streamlit run app.py --server.address localhost`. No hosted deployment or live URL is available in the project evidence.

User-reported GitHub releases: Release v1.0 (tag on `7eb23d9`) and Release v1.0.1 (tag on `6b5ddc7`, latest). The release/tag state was not independently fetched during this run.

Proof: `README.md`, `.streamlit/config.toml`, `requirements.txt`; local release status is documented in `README.md` and `QA_REPORT.md`.

### Automate

Added Windows GitHub Actions automation that installs `requirements.txt` and runs pytest on every push.

Proof: `.github/workflows/tests.yml`, created during the automation work and retained in the current repository. CI run statuses below are user-reported; run artifacts are not available in this local workspace.

## 3. Timeline of main prompts and responses

Exact timestamps for individual chat prompts and responses are not available. The following commit timestamps provide the verifiable project timeline in Asia/Calcutta time:

- 2026-12-14 14:53:19 — `cc3f726` Scaffold amount validation and CSV export.
- 2026-12-14 14:56:41 — `b0ea555` Add read-only Codex bill image processing.
- 2026-12-14 15:11:42 — `ff1d474` Fix bill amount extraction contract and debugging.
- 2026-12-14 15:44:04 — `e8b172f` Add local Streamlit bill review UI.
- 2026-12-14 16:01:55 — `c34a3a7` Preserve review values and normalize bill output.
- 2026-12-14 16:11:38 — `e12b49a` Review safety and automate Windows tests.
- 2026-12-14 16:20:56 — `62aabc1` Short-circuit repeated bill retries and show timings.
- 2026-12-14 17:14:15 — `8cec6e5` Keep waiting game visible after processing.
- 2026-12-14 17:36:53 — `09497ce` Add category fallbacks and Excel export.
- 2026-12-14 17:50:01 — `694bee0` Add rule-based review hints and review report.
- 2026-12-14 18:06:56 — `a5baa3c` Add stable category filters and spend chart.
- 2026-12-14 18:43:20 — `76f33dd` Fix spend category bar rendering.
- 2026-12-14 18:51:00 — `2d93e99` Rename app to Receipt Auditor.
- 2026-12-14 19:18:47 — `25138a9` Fix QA audit findings.
- 2026-12-14 19:53:09 — `e070fb1` Align submission documentation and clean artifacts.
- 2026-12-14 21:23:54 — `7eb23d9` Add sample bills for judges.
- 2026-12-14 21:35:47 — `f3a35c7` Add files via upload.
- 2026-12-15 12:58:17 — `c2289fe` Simplify Receipt Auditor README.
- 2026-12-15 13:04:24 — `6b5ddc7` Restore repository link in README.
- 2026-12-15 13:05:55 — `c0bdacb` Record README regression evidence.

The individual prompts that caused intermediate UI, extraction, QA, and documentation changes do not have independently available exact timestamps in this pack.

## Manual testing with real Codex extraction (user-run, from screenshots)

The following results were user-reported from screenshots and were not independently re-run by Codex:

- An 8-bill run gave 5 verified and 3 needs_review. The printed totals did not match line items for `557 vs 587`, `800 vs 846`, and `893 vs 913`.
- Fuel bills were verified using litres × rate.
- The Excel export opened in Excel with 4 sheets.
- A 4-bill run using bills 01, 02, 11, and 16 gave 3 verified and 1 needs_review. The review reason was `expected 557.00, bill shows 587.00`, and total verified spend was `Rs 2,205.00`.
- Bill 11's category came out `uncategorized`.

## 4. Models and reasoning effort

- Built with `5.6 Luna Medium` in the Codex app — user-reported and recorded in `EVIDENCE.md`.
- The application’s extraction calls use `model_reasoning_effort=low` — verified in `bill_agent/codex_reader.py` and the recorded command contract.
- No other model or reasoning level is claimed.
- Token counts are not available.

## 5. Codex capabilities used

- `AGENTS.md` project instructions and working agreement.
- Codex extraction integration using `codex exec` with read-only sandboxing, ephemeral mode, attached images, UTF-8 prompt input, skipped Git repository check, and low reasoning effort. The development session made no live `codex exec` call; the app's extraction was run live by the user during manual testing.
- Streamlit local UI development and testing.
- Deterministic pytest tests and regression tests.
- Git commit history and repository hygiene checks.
- GitHub Actions workflow definition for Windows test automation.
- QA audit and evidence documentation.

No external plugin, hosted deployment, or live GitHub Actions API result was used as independent evidence in this file.

## 6. Debug history

The following issues are recorded in the project chat history and/or `EVIDENCE.md`:

- The first run failed with `insufficient_amounts_to_verify`.
- A mismatch review initially lost extracted values, producing blank review rows.
- Category was blank on a verified bill; later stale category state showed the wrong category.
- Vendor was blank on one bill; the cause was not verified.
- A timer showed `4172s` because the wrong clock/start state was used.
- A game obstacle appeared on the lion.
- The game Restart control did not start a fresh run.
- Summary tile caption text overflowed.
- README simplification broke `test_receipt_auditor_rename_contract`; GitHub Actions run #5 went red and local pytest showed the same failure. The repository-name line was restored in commit `6b5ddc7`; the test was unchanged.

The causes and fixes are documented in the relevant commits, `EVIDENCE.md`, and `QA_REPORT.md`. Where the cause was not verified, this pack does not infer one.

## 7. Test and CI results

### Local

- Command: `python -m pytest -q`
- Result: **64 passed**, 0 failed, 0 warnings in the recorded post-fix run.

### GitHub Actions

The following statuses were supplied in the project chat history and are not independently re-fetched in this local evidence pack:

- Run #1: green.
- Run #2: green.
- Run #3: green.
- Run #4: green.
- Run #5: red, due to the README simplification breaking `test_receipt_auditor_rename_contract`.
- Run #6: green.
- Run #7: green.

## 8. Honest limits

- The project was tested on fake/computer-generated sample bills only, not real photographed bills.
- Some bills can have a blank category or vendor; the cause of those omissions is unverified.
- No OCR accuracy claim is made.
- No arithmetic accuracy claim beyond the tested deterministic rules is made.
- Duplicate detection is exact-byte and batch-local; no perceptual or cross-batch quality claim is made.
- The app is localhost-only in the documented release; no hosted URL is available.
- GitHub Actions is configured, but the run statuses above are user-reported and the workflow artifacts are not available in this workspace.
- Exact token counts and exact prompt/response timestamps are not available.
