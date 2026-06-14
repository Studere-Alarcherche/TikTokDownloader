# Judgment Context Forbidden Boundary Alignment Design

## Goal

Make `judgment_context.forbidden_boundaries` prefer confirmed Decision Card forbidden actions over rough snippet inference.

## Problem

Node 31 added `forbidden_boundaries` inferred from retrieved knowledge snippets. That is useful as a fallback, but too coarse. The Decision Card already has a stronger source of truth:

- `rule_guard` forbidden actions.
- Combination-rule business forbidden actions.
- Deduplicated `DecisionCard.forbidden_actions`.

The context should show those confirmed boundaries first.

## Design

Keep `context.py` independent from Decision Card types.

Extend:

```python
build_judgment_context(
    retrieved_knowledge,
    explicit_evidence_gaps=[...],
    explicit_forbidden_boundaries=[...],
)
```

Rules:

- Explicit forbidden boundaries are appended first.
- Snippet-inferred forbidden boundaries are appended after explicit boundaries.
- Duplicates are removed by exact text.
- Empty values are ignored.
- Existing topics, principles, evidence gaps, source refs, and temporal warnings remain unchanged.

Decision Card passes `self.forbidden_actions` into `build_judgment_context`.

## Non-goals

- Do not translate action IDs into Chinese copy in this node.
- Do not change `rule_guard` behavior.
- Do not change Web layout.
- Do not add a database table.

## Acceptance

- Context tests prove explicit forbidden boundaries appear first.
- Decision Card payload includes its `forbidden_actions` in `judgment_context.forbidden_boundaries`.
- Existing judgment context behavior remains compatible.
- Full commerce-one tests pass.
