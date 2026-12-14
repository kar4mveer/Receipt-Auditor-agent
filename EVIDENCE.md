# Receipt Auditor — Evidence

## Status

The implementation, local web app, tests, and Windows test automation are present. Real bill-processing outcomes below are explicitly marked as user-reported.

## User-provided requirements

The following are requirements supplied by the user, not test evidence:

- Primary bill types: restaurant, grocery, travel, and fuel bills from India.
- Expected volume: approximately 5–10 bills per week.
- Required CSV columns: date, vendor, category, subtotal, discount, GST/tax, tip, rounding, total, currency, payment method, status, review reason.
- Missing values must remain blank; the agent must never guess.
- Default currency: INR.
- Amount mismatches receive up to two retries.
- Unreadable photos and unresolved mismatches go to `receipt_auditor_needs_review.csv` with a reason.
- Original photos must not be moved, edited, or deleted.
- Possible duplicates must be flagged.

## Evidence to collect later

When implementation is authorized, record dated observations for:

- CSV header and column-order check.
- Clean-bill arithmetic reconciliation.
- Intentional mismatch and retry-count check.
- Unreadable-photo routing and review reason.
- Missing-field behavior.
- Duplicate-flag behavior.
- Before/after hashes or equivalent checks proving source photos were not changed.
- Output behavior when files already exist.

## Evidence policy

Do not fill this file with invented sample results, assumed accuracy rates, or claims that a check passed without running it.

## Observed results

- 2026-12-14: `python --version` reported Python 3.12.10.
- 2026-12-14: `pytest --version` reported pytest 9.2.0.
- 2026-12-14: `pytest -q` completed with `7 passed, 1 warning in 0.33s`.
- The warning was `PytestRemovedIn10Warning` from the installed `anyio` pytest plugin; it did not fail the tests.
- The passing tests cover normal reconciliation, the Rs 1 tolerance, tax-inclusive bills without double-adding tax, fuel litres × rate, insufficient amounts, mismatches, required CSV columns, and blank missing CSV values.
- Before the final passing run, one test exposed that blank amount components were being treated as zero. The implementation was corrected so missing formula components now return `insufficient_amounts_to_verify` instead of being guessed.
- 2026-12-14: `pytest -q` after the Codex reader and folder processor changes completed with `11 passed, 1 warning in 0.38s`.
- The 11 passing tests include fake Codex response validation, UTF-8 stdin and required read-only Codex flags, two mismatch retries, review routing, duplicate flagging, and source-photo preservation checks.
- No real bill image was processed and no live Codex extraction call was made during this build slice.
- 2026-12-14: After debugging the sample-bill failure, `pytest -q` completed with `16 passed, 1 warning in 0.43s`.
- The new passing regression tests cover the stated restaurant values (670, -67, 30.16, -0.16, 633), the stated grocery mismatch (821, 21, 850), the CGST+SGST-to-`tax` contract, optional-line zero handling, explicit unreadable values, and raw-reply debug saving.
- 2026-12-14: No live `codex exec` call was made while debugging; all new reader tests used fake Codex responses.
- 2026-12-14: User reported that the real run accepted `sample_restaurant_correct.png` and routed `sample_grocery_wrong_total.png` to review with `amount_mismatch`.
- 2026-12-14: User reported a web-run bug where a mismatch review row lost Codex-extracted date, vendor, subtotal, discount, and total values.
- Fix: review rows now retain the last extracted values; mismatch reasons include formatted expected amount, bill amount, and difference. Currency `Rs` is normalized to `INR`, and exported discounts are positive.
- 2026-12-14: Full `pytest -q` after the fix completed with `20 passed, 1 warning in 0.35s`.
- The new tests verify review values and CSV retention, the specific mismatch reason, `Rs`/`INR` normalization, positive discounts, and the two-column image-side value table.
- 2026-12-14: User reported that both sample bills work in the real web app after the review-value fix.

## Eight-stage delivery record

The original request names nine work labels (Understand, Plan, Scaffold, Build, Test, Debug, Review, Release, and Automate); all nine are recorded here so none is omitted.

- Understand — complete from the user's bill types, volume, CSV fields, retry policy, and photo-safety requirements.
- Plan — complete in `PROBLEM.md`, `SPEC.md`, and `AGENTS.md`.
- Scaffold — complete: Python package, tests, requirements, folders, `.gitignore`, and Git repository.
- Build — complete for amount checks, CSV export, Codex image wrapper, folder processing, and Streamlit UI.
- Test — complete for the current code: `pytest -q` reported `23 passed, 1 warning in 0.44s`; `py_compile` completed without an error. The warning is the installed `anyio` plugin's `PytestRemovedIn10Warning`.
- Test — 8 computer-generated bills: 5 verified, 3 needs_review (printed totals did not match line items: 557 vs 587, 800 vs 846, 893 vs 913). Found blank category on 2 bills and blank vendor on 1 bill. Travel 1 bill, fuel 0 bills tested. No real photographed bill tested yet.
- Debug — complete for the reported review-value/category issues; the user reported both sample bills then worked in the real web app.
- Review — complete for this pass: serious findings fixed were CSV formula-injection exposure and loss of the custom `source_photo` review column. Category ambiguity now prompts for a user choice. No live Codex call was made during this review.
- Release — not performed; there is no packaged release or deployment evidence.
- Automate — complete for CI: `.github/workflows/tests.yml` installs `requirements.txt` on Windows and runs `pytest -q` on every push. No CI run result is recorded yet.

## Model and reasoning record

- User reported building with `5.6 Luna Medium` in the Codex app.
- The application's extraction calls use low reasoning (`model_reasoning_effort=low`). No other reasoning level is claimed.
- This work session did not call `codex exec`.

## Code-review findings

- Fixed: CSV fields originating from bill text could be interpreted as spreadsheet formulas. Export now prefixes dangerous text with an apostrophe while preserving numeric amount fields.
- Fixed: file-based review CSV writing ignored custom columns, which could drop `source_photo`. Rows now use the selected fieldnames.
- Fixed: blank category was left without an explicit user-choice path. The UI asks for exactly `restaurant`, `grocery`, `travel`, `fuel`, or `other`; unclear values are not guessed.
- Documented, not changed: opt-in debug replies can contain bill data and remain on disk under ignored `outputs/codex_debug`; README warns to keep them private.
- Speed fix: if a retry returns the same canonical amount values as the preceding read, processing stops retrying and routes the bill to review; terminal progress now includes elapsed seconds per bill.
- 2026-12-14: Tests after the speed/category/display changes completed with `25 passed, 1 warning in 0.51s` (the warning remains the installed `anyio` plugin's `PytestRemovedIn10Warning`).
- 2026-12-14: UI polish updated the scanning view, summary cards, compact result cards, empty-field display, theme, and download row without changing extraction, validation, or CSV behavior.
- 2026-12-14: UI contrast/layout polish added explicit light card colours, the hero/empty/sidebar/footer sections, compact result cards, and the light-grey centred photo panels; processing behaviour remained unchanged.
- 2026-12-14: Timer debug evidence: the UI progress callback marked a bill current without initializing its start time, so elapsed time was measured from zero; the fix initializes each bill with `time.perf_counter()` and uses the same monotonic clock for UI elapsed calculations.
- 2026-12-14: UI polish added the self-contained waiting game, six-up thumbnail states, compact result Details expanders, and results-ready feedback without changing extraction or validation logic.
- 2026-12-14: fixed game spawn bug, summary tile overflow and total formatting found during manual UI review.
- 2026-12-14: game restart did not start the run; found in manual review.
- 2026-12-14: game now pauses on results ready with See results / Continue / Hide options.
- 2026-12-14: Category dropdown reruns can rebuild the Streamlit iframe; the UI reuses the run id and browser session storage, but no claim of iframe continuity is made.
- 2026-12-14: Excel export added with four formatted sheets, formula-text protection, user-selected categories, and a 20-bill upload limit with large-batch messaging.
- 2026-12-14: The available debug folder contained no raw output for bill_06 or bill_12, so their specific Codex omission/null causes cannot be verified; the app now uses `uncategorized` and `Vendor not read` fallbacks.
- 2026-12-14: Full test run after the category, filename, Excel, and upload-limit changes completed with `32 passed, 1 warning in 1.12s`.
- 2026-12-14: Added rule-based review hints (guesses, not verified) and a review-only Excel; tested on 557 vs 587, 893 vs 913, 800 vs 846. No accuracy claimed.
- 2026-12-14: Full test run after the review-hint and review-report changes completed with `37 passed, 1 warning in 2.67s`.
- 2026-12-14: Fixed stale category state across runs (bill_11 showed grocery, found in manual review); added filter and sort panel, one category edit table and spend chart.
- 2026-12-14: Chart bars now show share of total spend; game distance slowed; HUD moved live score to top.
- 2026-12-14: Fixed Spend by category bar fill rendering and updated labels to category/total amount without percentages.
- 2026-12-14: Renamed the app to Receipt Auditor across the UI, documentation, workflow, and download filenames; behavior unchanged.
- 2026-12-14: Updated the Receipt Auditor hero heading and subtitle while preserving the four step pills.
- 2026-12-14: Fixed QA-audit defects for non-finite amounts, retry preservation, strict JSON booleans, CSV injection, spend-state guards, and tax-inclusive review exports; added deterministic extraction fixtures.
- 2026-12-14: Game: distance, roar every 100 m (Web Audio), saved best and record banner; simplified filter/sort to category filter + 4 sorts; compact spend chart. localStorage persistence inside the embedded component not verified across browsers.
