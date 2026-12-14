# Receipt Auditor — Problem

## User problem

The user needs a small, solo-built Windows Python tool that turns photos of Indian bills into structured expense records without silently inventing missing information. The first target is 5–10 bills per week, mostly from:

- Restaurants
- Grocery purchases
- Travel
- Fuel

The tool should read a bill photo, validate that the extracted monetary fields add up, retry extraction or validation when needed, and produce CSV output suitable for expense tracking.

## Core risks

- OCR may misread digits, decimal points, dates, vendor names, or tax fields.
- Indian bills may contain GST components, discounts, tips, rounding, or multiple tax lines.
- A bill may be blurry, cropped, rotated, obstructed, or otherwise unreadable.
- A total may not reconcile with the extracted subtotal, discount, tax, tip, and rounding.
- The same photo or bill may be submitted more than once.
- Missing information must remain missing; the agent must never guess.
- Original photos must remain unchanged and in place.

## Desired outcome

For each readable bill, create one structured expense row with explicit status and review information. For unreadable bills or unresolved arithmetic mismatches, create a row in `receipt_auditor_needs_review.csv` with a reason. Flag possible duplicates for review.

## Scope for this two-day build

### In scope

- Bill-photo intake on Windows.
- Extraction of the agreed expense fields.
- INR as the default currency when currency is not otherwise established, subject to the safety rules in `SPEC.md`.
- Arithmetic consistency checks.
- Up to two retries for amount mismatches.
- Review output for unreadable or unresolved bills.
- Duplicate detection/flagging.
- CSV export.

### Out of scope for the initial version

- Automatic payment, reimbursement, accounting-system posting, or tax filing.
- Editing, moving, or deleting source photos.
- Filling in unknown values from assumptions or external lookups.
- Broad business-logic support for every country, currency, or bill format.

