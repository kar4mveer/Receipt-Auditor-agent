# Receipt Auditor — Agent Working Agreement

## Current phase

Only the Understand and Plan stages are authorized for this work. Do not add application code, OCR code, integrations, or automation yet.

## Product principles

- Accuracy and traceability are more important than maximizing automatic acceptance.
- Never guess. Missing information is represented as blank or sent to review.
- Original bill photos are immutable inputs.
- Every uncertain result must carry a review reason.
- Arithmetic validation is a safety gate, not merely a diagnostic.
- Duplicate detection flags records; it does not delete records.

## Build constraints

- Target environment: Windows.
- Language: Python.
- Solo delivery target: two days.
- Initial workload: 5–10 Indian bills per week.
- Initial bill categories: restaurant, grocery, travel, fuel.

## Planned stage boundaries

### Understand — complete

- Capture users, bill types, volume, required CSV schema, retry behavior, and source-photo safety requirements.

### Plan — current

- Establish the input/output contract, reconciliation rules, failure states, review workflow, duplicate-flagging behavior, and verification strategy.
- Decide implementation details only where they are needed to make the later build unambiguous.

### Scaffold, Build, Test, Debug, Review, Release, Automate — deferred

- These stages must not be performed until the user explicitly proceeds.
- In particular, do not create executable code or scheduled automation during this Understand/Plan pass.

## Evidence discipline

- Record actual test observations in `EVIDENCE.md`.
- Do not claim OCR accuracy, arithmetic accuracy, duplicate-detection quality, or photo immutability until observed and recorded.
- Keep assumptions visibly separate from verified facts.

