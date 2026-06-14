# Knowledge Source Review Report Design

## Goal

Associate frozen Judgment Context sources with later Decision Card review outcomes.

## Why

The workbench now records:

- Which local knowledge sources supported a judgment.
- Which diagnosis rule matched.
- What happened when the judgment was reviewed.

The missing link is a read-only view showing what happened after each knowledge source participated in a judgment. This supports future knowledge-quality review without pretending that small samples prove a document is good or bad.

## Design

Read existing data only:

- `decision_cards.payload_json`
- `$.judgment_context.source_refs`
- `decision_reviews`

Use SQLite `json_each` to expand source references and aggregate review outcomes by `document_id`.

Each report row contains:

- document id
- title
- layer
- source path
- total reviews
- improved count
- unchanged count
- worse count
- inconclusive count
- latest reviewed time
- sample status

Sample status follows the existing rule-effect report:

- fewer than 5 reviews: `样本不足`
- 5 or more: `可观察`

## Web

Add a compact `依据回看` section near `规则回看`.

The section is read-only:

- No win rate.
- No ranking.
- No automatic retrieval-weight change.
- No automatic knowledge-base edits.

## Non-goals

- Do not score knowledge documents.
- Do not infer causality from outcomes.
- Do not create a new table.
- Do not modify retrieval ordering.

## Acceptance

- Domain report aggregates outcomes by frozen `source_refs`.
- Cards without judgment context are ignored safely.
- Web renders the read-only report.
- Empty state is explicit.
- Full tests and 390px browser verification pass.
