# Rule Candidate Processing Plan

## Task 1: Domain Tests

Add tests for `rule_candidate_processing`:

- Schema creates the table.
- Saving a processing record returns an `rcp_` id.
- Latest processing record is selected per rule.
- Invalid processing status raises `ValueError`.
- Empty rule ID raises `ValueError`.

## Task 2: Domain Implementation

Implement:

- `RULE_CANDIDATE_PROCESSING_STATUSES`
- `RuleCandidateProcessingInput`
- `RuleCandidateProcessing`
- `save_rule_candidate_processing`
- `list_latest_rule_candidate_processing`

Add the SQLite table in `initialize_schema`.

## Task 3: Web Tests

Add tests for the candidate section:

- Existing latest processing status and note are rendered.
- Candidate processing form posts to `/rules/{rule_id}/candidate-processing`.
- Invalid input returns 400.

## Task 4: Web Implementation

Implement:

- `POST /rules/{rule_id}/candidate-processing`
- Candidate rows augmented with latest processing record.
- Candidate table columns for processing status and note.
- Compact append form in the candidate row.

## Task 5: Docs And Verification

Update `docs/commerce-one/STATUS.md`.

Run:

```bash
uv run pytest tests/commerce_one -q
```

Start a temporary local server and verify:

- Candidate processing can be submitted.
- Latest status appears in the candidate section.
- Mobile width has no horizontal page overflow.
