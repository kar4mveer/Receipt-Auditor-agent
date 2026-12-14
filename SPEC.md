# Receipt Auditor — Specification

## Inputs

- Bill photos supplied from a Windows-accessible folder.
- Supported initial bill types: restaurant, grocery, travel, and fuel bills from India.
- Expected volume: approximately 5–10 bills per week.
- Optional human review/correction for records placed in the review queue.

## Outputs

### Main CSV

One row per successfully processed bill, with exactly these logical columns:

```text
date,vendor,category,subtotal,discount,GST/tax,tip,rounding,total,currency,payment method,status,review reason
```

Rules:

- Missing values are blank.
- The default currency is INR, unless the bill clearly establishes another currency or a human supplies a correction.
- `category` should be one of the initial categories when supported by the bill; otherwise leave it blank or route for review rather than guessing.
- `status` must communicate the processing result, such as successful, duplicate_flag, or needs_review.
- `review reason` is blank for a clean successful row and populated when human attention is needed.

### Review CSV

`receipt_auditor_needs_review.csv` contains records that could not be safely accepted, including at least:

- A stable source-photo reference or filename.
- Any fields extracted with sufficient confidence to be useful.
- Blank fields where information is unavailable.
- A specific `review reason`, such as unreadable_photo, amount_mismatch_after_retries, missing_total, or possible_duplicate.
- A `status` indicating `needs_review`.

The review output must not replace or alter the original photo.

## Processing behavior

1. Discover bill photos from the configured input folder.
2. Read/extract visible bill information.
3. Normalize monetary values without losing the original meaning of the bill.
4. Check whether the amount components reconcile with the stated total, allowing for the bill’s explicit rounding field and the chosen currency precision.
5. If amounts do not match, retry extraction/validation up to two times.
6. If the mismatch remains, write the record to `receipt_auditor_needs_review.csv` with the mismatch reason.
7. If the photo is unreadable, write it to `receipt_auditor_needs_review.csv` with `unreadable_photo` or a more specific reason.
8. Check for possible duplicates and flag them; do not silently discard either source photo.
9. Export accepted records to the main CSV.

## Arithmetic check

For a normal bill, the reconciliation rule is:

```text
subtotal - discount + tax + tip + rounding = total
```

The comparison succeeds when the absolute difference is no more than Rs 1.00. The implementation must use decimal-safe monetary arithmetic and must document how a missing component is treated.

For safety, an amount component that is present but unreadable is not assumed to be zero. In the extraction contract, an omitted discount, tax, tip, or rounding line means the bill clearly does not show that line and is treated as numeric zero; an explicit `null` or blank value means it was expected but unreadable and routes to `receipt_auditor_needs_review.csv`.

The extractor must combine printed CGST and SGST (and other printed tax components) into the single `tax` field expected by the validator. A discount is a reduction whether printed as a positive or negative number; validation subtracts its absolute value.

For a tax-inclusive bill, the printed tax is informational and must not be added a second time. In that case, the validation base is the bill's already tax-inclusive subtotal (after discount, if the bill presents a separate discount), plus tip and rounding. If the bill's fields do not make clear whether subtotal already includes tax, route it to review instead of choosing an interpretation.

For fuel slips, when both litres and rate are printed, validate the printed fuel amount using:

```text
litres × rate = total
```

within Rs 1.00. If fuel litres/rate are absent, or if other charges make the amount ambiguous, use the normal formula only when its components are sufficiently explicit; otherwise route the bill to `receipt_auditor_needs_review.csv`.

If there is not enough information to perform a reliable check, route the bill to `receipt_auditor_needs_review.csv` with a specific reason such as `insufficient_amounts_to_verify`.

## Safety rules

- Never guess missing fields. Leave them blank or send the record for review.
- Never move, edit, rename, overwrite, or delete original photos.
- Never treat OCR output as verified until arithmetic and basic field checks pass.
- Preserve the source filename/path reference for traceability.
- Do not silently overwrite an existing CSV; define an explicit output/versioning policy before implementation.
- Do not silently discard possible duplicates; flag them.
- Keep retries bounded at two retries after the initial attempt.
- Do not use external enrichment to fill unknown bill facts unless the user explicitly adds that requirement.
- Store review reasons that explain what a human needs to check.

## Success checks

The implementation will be considered successful when a test set demonstrates that it can:

- Produce the requested CSV columns in the requested order.
- Keep missing values blank.
- Default currency to INR according to the documented rule.
- Correctly accept bills whose amounts reconcile.
- Detect an intentional mismatch and perform no more than two retries before review.
- Route an unreadable image to `receipt_auditor_needs_review.csv` with a useful reason.
- Flag a possible duplicate without deleting or altering either original photo.
- Leave every original photo unchanged and in its original location.
- Produce deterministic, inspectable output suitable for manual review.

