# Rule Review Notes Design

## Goal

Add a human review note layer to the rule-effect report. The operator can annotate a diagnosis rule after seeing review samples, while the system remains read-only and does not mutate rules automatically.

## Scope

This node adds:

- append-only `rule_review_notes`;
- a latest-note lookup keyed by `rule_id`;
- latest note display in `规则回看`;
- a compact note form per rule row;
- fixed review statuses that describe manual judgment state.

This node does not:

- rewrite `D-00` to `D-04`;
- create automatic rule recommendations;
- calculate success rates;
- treat a note as training data;
- attach notes to individual Decision Cards.

## Data Model

Create:

```sql
create table if not exists rule_review_notes (
  id text primary key,
  rule_id text not null,
  review_status text not null check (
    review_status in (
      'continue_observing',
      'needs_more_samples',
      'possibly_too_broad',
      'revision_candidate'
    )
  ),
  note text not null default '',
  created_at text not null default current_timestamp
);
```

Allowed statuses:

- `continue_observing`: 继续观察
- `needs_more_samples`: 需要补样本
- `possibly_too_broad`: 疑似规则过宽
- `revision_candidate`: 候选修订

Multiple notes may exist for one rule. The home page displays the latest note only.

## Domain Interface

Extend `commerce_one.judgment.decision_review` with:

```python
@dataclass(frozen=True)
class RuleReviewNoteInput:
    rule_id: str
    review_status: str
    note: str = ""

@dataclass(frozen=True)
class RuleReviewNote:
    id: str
    rule_id: str
    review_status: str
    note: str
    created_at: str
```

Add:

```python
def save_rule_review_note(conn, note_input) -> str
def list_latest_rule_review_notes(conn, rule_ids) -> dict[str, RuleReviewNote]
```

Invalid statuses raise `ValueError`. Empty `rule_id` raises `ValueError`.

## Web Interface

Each row in `规则回看` displays:

```text
人工复盘：需要补样本
备注：还不能判断 D-04 是否过宽
```

Each row also has a compact form:

- select review status;
- input note;
- submit button `记录备注`.

POST route:

```text
POST /rules/{rule_id}/review-notes
```

The route writes a note and redirects to `/`. Invalid input returns HTTP 400.

## Tests

- Schema includes `rule_review_notes`.
- Saving a valid note returns an ID and persists the row.
- Latest-note lookup returns the newest note per rule.
- Invalid status and empty rule ID are rejected.
- Web report displays latest manual note and form.
- Web POST writes a note and redirects.
- Full `tests/commerce_one` suite remains green.
