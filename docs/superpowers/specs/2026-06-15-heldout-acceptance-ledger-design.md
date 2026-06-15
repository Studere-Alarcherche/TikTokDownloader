# Heldout Acceptance Ledger Design

## Goal

Make the five retained answer-quality cases inspectable from the workbench
without turning acceptance into a score or allowing the UI to modify knowledge.

## Data Contract

Strict knowledge synchronization stores an `acceptance_json` payload with:

- `errors`: all structural and answer-quality errors;
- `cases`: one frozen record for every configured retained case.

Each case record contains:

- `case_id`;
- `title`;
- `status`: `passed`, `failed`, or `not_run`;
- `expected_rule_id`;
- `diagnosis_rule_id`;
- `errors`;
- `retrieved_layers`.

When structural acceptance fails, answer-quality cases are not executed. All
configured cases are stored as `not_run` with a clear structural-gate reason.

Legacy adapters without an acceptance suite keep an empty case list.

Old runs without case records remain readable and show that details were not
recorded. The UI must not fabricate individual success from a historical total.

## Workbench Rendering

Add one native disclosure section directly below knowledge health:

```text
保留案例明细 · 5 条
```

The section is collapsed by default. Each row displays:

- Chinese case title;
- case ID in monospace;
- expected rule and actual rule;
- passed, failed, or not-run text;
- retrieved knowledge layers;
- failure reason when present.

The section is read-only. It has no retry, promote, edit, or automatic repair
control.

## Visual Rules

- Reuse the Chinese-first workbench typography.
- Use green only for passed, red only for failed, and neutral gray for not-run.
- Keep the list flat with separators, not nested cards.
- At 390 px, metadata wraps within the row and does not create horizontal
  overflow.

## Testing

Automated tests cover:

1. successful strict sync stores five passed case records;
2. answer-quality rejection stores the failed case details;
3. structural rejection stores five not-run records;
4. health read model parses stored case details;
5. workbench renders successful and rejected case ledgers;
6. legacy and unconfigured knowledge roots do not render a false case ledger.

Browser checks use the real `AI经营判断核心` and verify:

- five passed cases are visible after expansion;
- 1280 px and 390 px layouts do not overflow;
- the console contains no errors;
- diagnosis submission remains usable.

## Non-Goals

- No percentage score.
- No trend chart.
- No historical run browser.
- No automatic retry or repair.
- No modification of acceptance expectations from the Web UI.
- No new database table.
