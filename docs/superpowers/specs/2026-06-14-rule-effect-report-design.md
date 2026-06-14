# Rule Effect Report Design

## Goal

Add a read-only report that summarizes review outcomes by diagnosis rule. The report helps the operator decide which rules deserve manual review without letting small or noisy samples rewrite the judgment layer.

## Scope

This node adds:

- a query that groups `decision_reviews` by the source Decision Card's `diagnosis_rule_id`;
- outcome counts for `improved`, `unchanged`, `worse`, and `inconclusive`;
- latest review timestamp per rule;
- a sample warning when a rule has fewer than 5 reviews;
- a compact Web section named `规则回看`.

This node does not:

- calculate a success rate;
- rank rules as good or bad;
- mutate combination rules;
- infer causality from review outcomes;
- add broad BI charts.

## Data Source

Decision Cards already persist `diagnosis_rule_id` inside `payload_json`. Reviews point back to cards through `decision_reviews.decision_card_id`.

The report reads:

```text
decision_reviews
  -> decision_cards.payload_json
  -> $.diagnosis_rule_id
```

If an old card has no `diagnosis_rule_id`, the report uses `D-00`.

## Domain Interface

Extend `commerce_one.judgment.decision_review` with:

```python
@dataclass(frozen=True)
class RuleEffectReportRow:
    rule_id: str
    total_reviews: int
    improved_count: int
    unchanged_count: int
    worse_count: int
    inconclusive_count: int
    latest_reviewed_at: str
    sample_status: str
```

Add:

```python
def list_rule_effect_report(conn: sqlite3.Connection) -> list[RuleEffectReportRow]:
    ...
```

Rows are ordered by `total_reviews desc`, then `latest_reviewed_at desc`, then `rule_id asc`.

`sample_status` is:

- `样本不足` when `total_reviews < 5`;
- `可观察` when `total_reviews >= 5`.

## Web Interface

The home page renders `规则回看` above the cards:

```text
规则 | 回看数 | 改善 | 无变化 | 恶化 | 无法判断 | 状态 | 最近回看
```

When there is no review data, show:

```text
暂无规则回看数据。
```

The report is intentionally quiet and factual. It should not display success rate, conclusions, or recommendations.

## Tests

- Unit test report aggregation across at least two rules.
- Unit test missing `diagnosis_rule_id` falls back to `D-00`.
- Web test renders the report table.
- Web test renders the empty state.
- Full `tests/commerce_one` suite remains green.
