# Decision Review Ledger Design

## Goal

Add an auditable feedback loop to commerce-one without turning early review data into automatic rule changes.

The loop is:

```text
structured input -> diagnosis rule -> decision card -> action/review -> later aggregation
```

## Scope

This node adds:

- explicit rule match reasons to every combination diagnosis;
- persisted match reasons in each immutable Decision Card payload;
- an append-only `decision_reviews` ledger;
- a compact Web form for recording whether the action was executed and what happened;
- the latest review rendered beside the original review plan.

This node does not:

- overwrite a Decision Card after creation;
- score or rewrite diagnosis rules automatically;
- infer causality from a single review;
- add dashboards or broad analytics.

## Data Model

### Decision Card payload

Add:

```json
{
  "diagnosis_rule_id": "D-04",
  "match_reasons": [
    "竞品变化包含降价",
    "最近动作包含提高投产"
  ]
}
```

`match_reasons` describes observable conditions that selected the rule. It is not a second judgment and must not introduce unsupported causes.

### decision_reviews

Create an append-only table:

```sql
create table if not exists decision_reviews (
  id text primary key,
  decision_card_id text not null references decision_cards(id),
  outcome text not null check (
    outcome in ('improved', 'unchanged', 'worse', 'inconclusive')
  ),
  action_executed integer not null check (action_executed in (0, 1)),
  observed_metrics text not null default '',
  notes text not null default '',
  reviewed_at text not null default current_timestamp
);
```

Multiple reviews may reference one Decision Card. Old reviews are never updated or deleted by the Web workflow.

## Domain Interface

Create `commerce_one.judgment.decision_review` with:

- `DecisionReviewInput`
- `DecisionReview`
- `save_decision_review`
- `list_latest_decision_reviews`

The save function validates the outcome before writing. The list function accepts Decision Card IDs and returns the latest review keyed by card ID.

## Web Flow

Each Decision Card shows:

1. `命中原因` under the rule and judgment header.
2. The planned review time.
3. The latest saved review, when present.
4. A compact POST form:
   - outcome;
   - action executed checkbox;
   - observed metrics;
   - notes.

POST `/decision-cards/{decision_card_id}/reviews` validates and saves a new ledger row, then redirects to `/`.

Invalid outcomes return HTTP 400. A missing Decision Card returns HTTP 404 through the foreign-key/domain validation path.

## Rule Reasons

Each rule emits concise evidence conditions:

- `D-04`: competitor price drop; recently raised ROI.
- `D-01`: CTR flat; conversion down.
- `D-02`: impressions down; spend down; CTR flat.
- `D-03`: CTR down; conversion flat.
- `D-00`: no defined combination matched.

These reasons are persisted at card creation so later rule changes cannot rewrite historical explanations.

## Verification

- Unit tests prove every rule exposes its match reasons.
- Decision Card tests prove reasons are persisted in payload JSON.
- Review ledger tests prove schema, validation, append behavior, and latest-review selection.
- Web tests prove form rendering, POST persistence, latest review display, invalid outcome handling, and missing card handling.
- Full `tests/commerce_one` suite remains green.
