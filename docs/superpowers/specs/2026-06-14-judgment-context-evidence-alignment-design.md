# Judgment Context Evidence Alignment Design

## Goal

Make `judgment_context.evidence_gaps` prefer confirmed Decision Card gaps over rough snippet inference.

## Problem

Node 31 added deterministic judgment context. Its evidence gaps are currently inferred from retrieved knowledge text. That is useful as a fallback, but too coarse:

- A knowledge snippet mentioning `利润` can create a profit gap even when the current card already has profit.
- A structured diagnosis may already know the exact missing evidence, but context cannot see it.

## Design

Keep `context.py` independent from Decision Card types.

Add an optional parameter:

```python
build_judgment_context(
    retrieved_knowledge,
    explicit_evidence_gaps=[...],
)
```

Rules:

- Explicit gaps are appended first.
- Snippet-inferred gaps are appended after explicit gaps.
- Duplicates are removed by exact text.
- Existing source refs, principles, topics, temporal warnings, and forbidden boundaries remain unchanged.

Decision Card passes its `GapItem.reason` values into `build_judgment_context`.

## Non-goals

- Do not remove snippet inference.
- Do not add another database table.
- Do not change Web layout.
- Do not alter diagnosis rule selection.

## Acceptance

- Context tests prove explicit gaps appear first.
- Decision Card payload includes explicit gap reasons in `judgment_context.evidence_gaps`.
- Existing judgment context behavior remains compatible.
- Full commerce-one tests pass.
