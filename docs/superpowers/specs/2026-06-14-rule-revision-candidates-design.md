# Rule Revision Candidates Design

## Goal

Add a read-only list of diagnosis rules whose latest human review note marks them as `revision_candidate`. The list gives the operator a focused queue for manual rule governance without changing any diagnosis rule automatically.

## Scope

This node adds:

- a candidate query derived from latest `rule_review_notes`;
- joined rule-effect counts from existing review data;
- a Web section named `修订候选`;
- an empty state when no rule is currently marked as a candidate.

This node does not:

- edit `D-00` to `D-04`;
- generate replacement rules;
- calculate success rates;
- treat notes as training data;
- create workflow states beyond the existing `revision_candidate` status.

## Candidate Definition

A rule is a revision candidate when its latest note in `rule_review_notes` has:

```text
review_status = revision_candidate
```

If a later note changes the same rule to `continue_observing`, `needs_more_samples`, or `possibly_too_broad`, the rule leaves the candidate list.

## Data Shape

Add:

```python
@dataclass(frozen=True)
class RuleRevisionCandidate:
    rule_id: str
    total_reviews: int
    improved_count: int
    unchanged_count: int
    worse_count: int
    inconclusive_count: int
    sample_status: str
    note: str
    note_created_at: str
```

Add:

```python
def list_rule_revision_candidates(conn: sqlite3.Connection) -> list[RuleRevisionCandidate]:
    ...
```

Rows are ordered by `note_created_at desc`, then `rule_id asc`.

Counts reuse the same rule-effect aggregation semantics:

- `total_reviews`
- `improved_count`
- `unchanged_count`
- `worse_count`
- `inconclusive_count`
- `sample_status`: `样本不足` for fewer than 5 reviews, else `可观察`

Rules with no review rows may still appear if manually marked candidate. Their counts are `0`, and `sample_status` is `样本不足`.

## Web Interface

Render `修订候选` above `规则回看`.

Columns:

```text
规则 | 回看数 | 改善 | 恶化 | 无法判断 | 状态 | 最新备注 | 标记时间
```

Empty state:

```text
暂无修订候选。
```

The section is factual. It does not recommend a fix or create a new rule.

## Tests

- Candidate query includes rules whose latest note is `revision_candidate`.
- Candidate query excludes rules whose latest note is no longer `revision_candidate`.
- Candidate query includes candidates with no review rows and zero counts.
- Web home renders the candidate section and empty state.
- Full `tests/commerce_one` suite remains green.
