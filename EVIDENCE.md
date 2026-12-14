# Bill-to-Expense Agent — Evidence

## Status

Scaffold and the first build slice have been implemented using fake extracted records only. No OCR or real bill photos have been processed.

## User-provided requirements

The following are requirements supplied by the user, not test evidence:

- Primary bill types: restaurant, grocery, travel, and fuel bills from India.
- Expected volume: approximately 5–10 bills per week.
- Required CSV columns: date, vendor, category, subtotal, discount, GST/tax, tip, rounding, total, currency, payment method, status, review reason.
- Missing values must remain blank; the agent must never guess.
- Default currency: INR.
- Amount mismatches receive up to two retries.
- Unreadable photos and unresolved mismatches go to `needs_review.csv` with a reason.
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
