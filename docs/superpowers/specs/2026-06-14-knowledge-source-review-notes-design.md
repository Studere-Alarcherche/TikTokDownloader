# Knowledge Source Review Notes Design

## Goal

Add human review notes to the read-only knowledge source review report while
keeping statistical facts separate from human judgment.

## Boundary

- Notes bind to the frozen knowledge `document_id`.
- Notes are append-only; the report displays only the latest note.
- Supported statuses are `continue_using`, `needs_more_samples`,
  `possibly_outdated`, and `revision_candidate`.
- Notes do not change review counts, retrieval weights, source files, or
  Decision Cards.
- The feature does not create an automatic knowledge revision queue.

## Data Model

Create `knowledge_source_review_notes` with:

- `id`
- `document_id`
- `review_status`
- `note`
- `created_at`

The domain layer validates non-empty document IDs and the fixed status set.

## Web Flow

The home page attaches the latest note to each knowledge source report row.
The `依据回看` table adds:

- latest human review
- a compact form for appending another review

POST requests use
`/knowledge-sources/{document_id}/review-notes` and redirect to `/` after a
successful insert.

## Visual Direction

Keep the existing Industrial system: black surfaces, monospace type, one green
signal color, flat one-pixel borders, and tabular numbers. The differentiator
is the visible separation between immutable outcome counts and the adjacent
human judgment ledger.

## Progress Metric

Track overall MVP progress by five weighted capability domains rather than raw
node count:

- data and canonical facts: 20%
- local knowledge connection: 20%
- judgment and guardrails: 25%
- review and governance: 20%
- real-case acceptance and daily-use closure: 15%

Node 35 raises the durable project estimate from 78% to 80% by completing the
first human governance control for knowledge sources.

## Verification

- Schema creation test.
- Append-only and latest-note domain test.
- Invalid status and empty ID tests.
- Home rendering and POST endpoint tests.
- Full `tests/commerce_one` suite.
- Desktop and 390px browser verification with no console errors.
