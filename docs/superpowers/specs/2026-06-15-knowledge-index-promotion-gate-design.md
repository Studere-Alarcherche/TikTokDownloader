# Knowledge Index Promotion Gate Design

## Goal

Add an active/candidate knowledge index gate so new knowledge structures can be
tested before replacing the working index.

## Boundary

- Retrieval reads only `active` documents by default.
- Sync writes new documents into `candidate` first.
- Promotion changes candidate documents to active only after the candidate is
  structurally valid.
- Strict acceptance can reject a candidate without deleting the current active
  index.
- The system does not automatically change guards, diagnosis rules, or source
  files.

## Data Model

`knowledge_documents` gains:

- `index_run_id`
- `index_slot`: `active` or `candidate`

`knowledge_index_runs` records:

- source root and source format
- status: `candidate`, `active`, or `rejected`
- document count and layer counts
- acceptance result JSON
- error message
- timestamps

## Promotion Flow

```text
detect format
extract canonical documents
validate document contract
create candidate run
delete previous candidate docs
insert candidate docs
optional strict acceptance
if accepted:
  delete old active docs
  promote candidate docs to active
  mark run active
else:
  keep old active docs
  mark run rejected
```

## Acceptance Set

The first built-in acceptance cases check that core operating questions retrieve
the expected layers:

- SKU change question: router, pack, guard, skill
- traffic drop / decay question: router, guard, rule
- ROI / scale question: pack, guard, skill

This is a structural acceptance gate. It does not decide whether the business
answer is correct yet; that belongs to later real-case answer evaluation.

## Verification

- Existing sync callers still work.
- Successful sync promotes candidate docs to active.
- Retrieval defaults to active docs.
- Strict acceptance failure leaves previous active docs intact.
- Run ledger records active and rejected outcomes.
