# Receipt Auditor QA bug report

Audit scope: `app.py`, amount validation, Codex response validation/retry flow, CSV/Excel exporters, UI state helpers, and `tests/`. Severe, risky, and medium findings below were fixed after the initial audit.

Current release posture: the project is locally runnable on Windows with dependencies from `requirements.txt` and `python -m streamlit run app.py --server.address localhost`. No hosted URL or independently observed GitHub Actions run is claimed.

## Critical / High

### H1 — Non-finite amounts can crash validation or bypass the intended review reason

**Status: Fixed.** Numeric parsing now rejects non-finite Decimal values and routes them to insufficient verification.

- File/function: `bill_agent/amounts.py: _money`, `check_amounts`
- Defect type: boundary / arithmetic / state safety
- Root cause: `Decimal("NaN")` and `Decimal("Infinity")` are accepted as values. Comparing a NaN difference with the Rs 1 tolerance raises `decimal.InvalidOperation`; Infinity becomes an `amount_mismatch` rather than an invalid/unverifiable amount.
- Reproduction: call `check_amounts` with subtotal `100`, all optional fields `0`, and total `NaN` or `Infinity`.
- Expected: return a safe `AmountCheck(ok=False, reason="insufficient_amounts_to_verify")` and keep the batch running.
- Actual: NaN raises; Infinity returns `amount_mismatch`.

### H2 — JSON validation accepts non-standard NaN and invalid `tax_inclusive` types

**Status: Fixed.** JSON response validation rejects non-finite floats and requires a real JSON boolean for `tax_inclusive`.

- File/function: `bill_agent/codex_reader.py: _validate_response`
- Defect type: parser / data integrity
- Root cause: Python's default `json.loads` accepts `NaN`, and all scalar fields are accepted as any string/number/bool rather than applying field-specific types. The validator therefore accepts `{"total": NaN}` and `{"tax_inclusive": "true"}`.
- Reproduction: call `_validate_response` with either JSON object.
- Expected: reject non-finite numeric values and reject a string where a boolean is required.
- Actual: both responses are accepted; the string flag later causes tax to be added twice by `check_amounts`.

### H3 — A later retry reader error discards the last usable extraction

**Status: Fixed.** Reader exceptions now preserve the latest extracted candidate for the review row.

- File/function: `bill_agent/codex_reader.py: _process_images`
- Defect type: retry state / data integrity
- Root cause: the `except (CodexExtractionError, OSError)` branch resets `last_extracted = {}` after an earlier mismatch already produced a populated extraction.
- Reproduction: first fake reader response contains vendor `Sample`, subtotal `100`, tax `5`, total `110`; second response raises `OSError`.
- Expected: route to review while retaining the last extracted values and a specific reader-error reason.
- Actual: review row has blank extracted fields.

### H4 — CSV formula-injection protection allows `+`-prefixed numeric text

**Status: Fixed.** CSV sanitization now escapes `+`, `=`, `@`, tab, and carriage-return prefixes; valid negative numeric fields remain numeric.

- File/function: `bill_agent/export.py: safe_csv_value`
- Defect type: data integrity / security
- Root cause: a value beginning with `+` is returned unchanged when `Decimal(text)` succeeds. Spreadsheet applications may interpret `+1` as a formula, even in a numeric column.
- Reproduction: export `{"total": "+1"}`.
- Expected: escape the value as text, for example `'+1`.
- Actual: CSV contains `+1` unchanged.

## Medium

### M1 — Review-report arithmetic disagrees with the validator for tax-inclusive bills

**Status: Fixed.** Review Excel now omits tax when `tax_inclusive` is strictly true.

- File/function: `bill_agent/excel.py: _review_report_row`
- Defect type: export / arithmetic consistency
- Root cause: the review report always adds GST/tax to subtotal minus discount and ignores `tax_inclusive`.
- Reproduction: subtotal `118`, tax `18`, total `118`, `tax_inclusive=True`.
- Expected: printed `118.00`, expected `118.00`, difference `0.00`.
- Actual: expected `136.00`, difference `-18.00`.

### M2 — Invalid numeric values can propagate into UI spend state

**Status: Fixed.** UI amount parsing and bar-width calculation reject non-finite values.

- File/function: `bill_agent/ui_state.py: amount_value`, `spend_by_category`, `compact_spend_rows`; `app.py` spend chart block
- Defect type: UI/rerun / data integrity
- Root cause: `Decimal("NaN")` is treated as a non-None amount and can enter verified spend totals. The chart assumes finite Decimal values.
- Reproduction: a verified record with total `NaN` produces `{'fuel': Decimal('NaN')}` from `spend_by_category`.
- Expected: malformed/non-finite amounts are excluded or routed to review before affecting KPIs/charts.
- Actual: the invalid value is retained in UI state; mixed-category sorting/rendering is not protected.

## Low / coverage risks

### L1 — Streamlit uses deprecated v1 HTML component calls

- File/function: `app.py` processing/game rendering blocks
- Defect type: UI/runtime compatibility
- Root cause: `st.components.v1.html` is still used for the embedded game.
- Reproduction: inspect the two `st.components.v1.html(...)` calls or run the app with a Streamlit version that emits deprecation warnings.
- Expected: no new deprecation warnings and a supported rendering API.
- Actual: the legacy v1 API remains; this was not changed because the audit request prohibited unrelated fixes.

### L2 — Duplicate detection is batch-local and byte-exact

- File/function: `bill_agent/codex_reader.py: _process_images`
- Defect type: state / coverage
- Root cause: `seen` is initialized inside one `_process_images` call and `_digest` compares raw bytes only.
- Reproduction: process the same bill in two separate batches, or resize/re-encode the same photo.
- Expected: behavior depends on the intended duplicate scope; if cross-batch or perceptual duplicates are required, they are not detected.
- Actual: only exact byte duplicates within the current batch are flagged.

### L3 — OCR/parser false-positive behavior is not directly testable here

**Status: Partially addressed.** Deterministic contract fixtures now cover dates, GST-like vendor text, invoice/bill numbers, quantities, fuel litres/rates, and rejection of uncontracted bill-number fields. No real OCR accuracy claim is made.

- Scope: Codex extraction prompt and response contract
- Defect type: parser coverage gap
- Root cause: there is no local OCR/parser implementation or real-image fixture for bill numbers, dates, phone/GST IDs, quantities, or fuel `qty × rate` text.
- Expected: fixture-based tests demonstrate these tokens are not mistaken for line items or totals.
- Actual: only prompt/JSON contract tests exist; no accuracy claim is made.

## Regression test result

Command: `python -m pytest -q`

Result after fixes: **64 passed, 0 failed, 0 warnings**. The known installed `anyio`/pytest deprecation warning is filtered in `pytest.ini`; no application warning remains.

Passing coverage includes Rs 1.00 tolerance boundaries, negative discount and rounding cases, non-finite rejection, strict booleans, retry state preservation, category fallback, retry limit/same-read stop, duplicate/source-photo preservation, deterministic date/GST/invoice/quantity/rate fixtures, UI chart share calculation and zero-total label handling, category filters/sorts, CSV schema/quoting/injection protection, and Excel tax-inclusive/date/amount checks.

Remaining low-risk items: the embedded game still uses the legacy `st.components.v1.html` API, and duplicate detection remains exact-byte and batch-local by design. These are documented follow-up items, not new accuracy claims.

