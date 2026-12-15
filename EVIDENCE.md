# Receipt Auditor — Evidence Pack

## Evidence status

This pack separates verified local observations, user-reported observations, and requirements. No OCR accuracy, arithmetic accuracy, duplicate-detection quality, photo-immutability, hosted-availability, or CI-success claim is made without direct evidence.

## Verified local observations

- Python 3.12.10 and pytest 9.2.0 were reported in the development environment.
- The repository contains a Windows GitHub Actions workflow at `.github/workflows/tests.yml` that installs `requirements.txt` and runs pytest on pushes. A hosted CI run has not been observed here.
- The local test suite has recorded a final post-fix result of `64 passed in 0.95s`; the known anyio deprecation warning is filtered by `pytest.ini`.
- 2026-12-14: `python -m pytest -q` after the submission-document and workspace cleanup changes completed with `64 passed in 1.28s`, 0 failures, and no warnings.
- The test suite covers Rs 1.00 tolerance boundaries, negative discounts and rounding, tax-inclusive validation, fuel litres × rate, non-finite rejection, strict JSON booleans, retry limits and state preservation, duplicate/source-photo behavior, category fallback, UI filters/sorts and spend bars, CSV injection protection, and Excel exports.
- The app has a local runnable release path: `python -m pip install -r requirements.txt` followed by `python -m streamlit run app.py --server.address localhost`.
- The app uses read-only, ephemeral Codex extraction calls with an attached image, UTF-8 stdin, `--skip-git-repo-check`, and low reasoning effort.
- Generated bills, outputs, and debug replies are ignored by Git. No such files are tracked in the repository.

## User-reported observations

- The user reported that `sample_restaurant_correct.png` was accepted and `sample_grocery_wrong_total.png` was routed to review with `amount_mismatch`.
- The user reported that both sample bills worked in the real web app after review-value fixes.
- The user reported testing eight computer-generated bills: five verified and three needing review, with printed-total mismatches `557 vs 587`, `800 vs 846`, and `893 vs 913`; two blank categories and one blank vendor were observed; one travel bill and zero fuel bills were tested. No real photographed bill was tested.
- The user reported building with `5.6 Luna Medium` in the Codex app. This repository does not independently verify that model identity.

## Requirements recorded

- Initial workload: approximately 5–10 Indian restaurant, grocery, travel, and fuel bills per week.
- Missing values remain blank or route to review; the system never guesses.
- Reconciliation is `subtotal - discount + tax + tip + rounding = total` within ±₹1.00. Tax-inclusive bills must not add tax twice. Fuel slips may use litres × rate when printed.
- Mismatches receive at most two retries after the initial read, then route to `Needs review` with a reason.
- Original photos are not moved, edited, renamed, overwritten, or deleted.
- Possible duplicates are flagged rather than deleted.
- Images are sent to Codex for extraction; the app is intended for localhost use.

## Eight-stage lifecycle record

1. **Understand — complete.** User, bill types, volume, CSV schema, retry behavior, and photo-safety needs were captured.
2. **Plan — complete.** `PROBLEM.md`, `SPEC.md`, and this pack define inputs, outputs, reconciliation, failure states, review, duplicates, and verification.
3. **Build — complete.** Amount checks, Codex image wrapper, folder processing, CSV/Excel exports, review hints, and Streamlit UI are present.
4. **Test — complete locally.** Deterministic pytest coverage is present; the latest recorded local run passed 64 tests.
5. **Debug — complete for observed defects.** Retry preservation, category/vendor fallbacks, UI state, spend bars, non-finite values, CSV injection, and tax-inclusive review math were addressed.
   - README simplification broke test_receipt_auditor_rename_contract; GitHub Actions run #5 went red and local pytest showed the same failure; fixed by restoring the repo-name line in README (commit 6b5ddc7), test unchanged.
6. **Review — complete locally.** `QA_REPORT.md` records the defect audit, fixes, residual risks, and evidence boundaries.
7. **Release — local runnable release complete; hosted release not performed.** Setup, dependencies, localhost command, safety boundaries, and Windows workflow are documented in `README.md`. No public URL is claimed.
8. **Automate — workflow present; execution not independently observed.** `.github/workflows/tests.yml` runs pytest on Windows for every push.

## Model and reasoning record

- User-reported Codex app model: `5.6 Luna Medium`.
- Application extraction calls: `model_reasoning_effort=low`.
- No other reasoning level is claimed.
- No live `codex exec` call was made by this development session.
