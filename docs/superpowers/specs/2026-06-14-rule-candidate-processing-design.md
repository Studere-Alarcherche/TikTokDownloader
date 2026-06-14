# Rule Candidate Processing Design

## Goal

Add an append-only human processing ledger for rule revision candidates.

This node does not revise diagnosis rules. It records where a candidate rule is in the manual governance workflow:

- `deferred`: 暂缓
- `reviewed`: 已复盘
- `draft_created`: 已形成修订草案

## Product Boundary

The current system can identify rules whose latest manual review note is `revision_candidate`. That is only a queue. It does not yet show whether the candidate has been handled.

This node adds a second layer:

1. Keep the candidate queue driven by `rule_review_notes`.
2. Add processing records bound to `rule_id`.
3. Show latest processing status beside each candidate.
4. Allow appending a processing note from the Web workbench.

## Non-goals

- Do not mutate `D-00` to `D-04`.
- Do not generate rule drafts automatically.
- Do not change diagnosis output.
- Do not add BI-style success-rate ranking.

## Data Model

Table: `rule_candidate_processing`

- `id`
- `rule_id`
- `processing_status`
- `note`
- `created_at`

Records are append-only. The Web page displays the latest record per candidate rule.

## Acceptance

- Schema initializes the new table.
- Domain layer can append and fetch latest candidate processing records.
- Invalid status and empty rule ID are rejected.
- Candidate section renders latest processing status and note.
- Candidate section can submit a new processing record.
- Full commerce-one tests pass.
