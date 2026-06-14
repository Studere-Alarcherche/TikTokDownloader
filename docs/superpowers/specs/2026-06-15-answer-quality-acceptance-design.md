# Answer Quality Acceptance Design

## Goal

Move knowledge upgrade validation from structural retrieval only to repeatable
real-case answer quality checks.

## Boundary

- This gate does not call an external model.
- This gate does not rewrite diagnosis rules, guards, or source knowledge.
- This gate checks the deterministic Decision Card output against fixed
  acceptance expectations.
- Candidate knowledge can fail this gate even when router, pack, guard, skill,
  and rule layers are structurally present.

## Acceptance Case Contract

Each heldout case contains:

- structured diagnosis input
- expected diagnosis rule
- required judgment terms
- required evidence gap fields
- required recommended action terms
- required forbidden action terms
- required local knowledge basis layers
- required match reasons
- expected review window

The first case covers the core product promise:

```text
competitor price drop
+ recent ROI raise
+ CTR flat
+ conversion down
+ profit unknown
+ SKU mix missing
=> mixed price/SKU pressure and ROI-driven scale contraction,
   not direct decay, not image-first, not strong spend action.
```

## Candidate Promotion Integration

Strict knowledge acceptance now runs in two stages:

1. structural layer retrieval acceptance
2. answer quality acceptance

Stage 2 runs only if stage 1 passes. Failures are written into
`knowledge_index_runs.error_message` and the old active index remains intact.

## Verification

- The heldout case passes when the answer contains the required diagnosis,
  gaps, forbidden boundaries, source layers, match reasons, and review window.
- A candidate that passes structural acceptance but misses a required answer
  basis layer is rejected.
- The current real `AI经营判断核心` passes strict acceptance with 829 active
  documents and 0 candidate documents.
