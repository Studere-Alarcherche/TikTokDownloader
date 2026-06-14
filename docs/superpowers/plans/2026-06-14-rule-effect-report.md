# Rule Effect Report Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a read-only Web report that summarizes Decision Card review outcomes by diagnosis rule.

**Architecture:** Reuse the existing `decision_reviews` ledger and immutable Decision Card JSON payload. Add one domain query in `commerce_one.judgment.decision_review`, then pass its rows into the FastAPI home renderer above the Decision Cards.

**Tech Stack:** Python 3.12, dataclasses, SQLite JSON extraction, FastAPI, pytest

---

### Task 1: Add rule-effect aggregation

**Files:**
- Modify: `src/commerce_one/judgment/decision_review.py`
- Modify: `tests/commerce_one/test_decision_review.py`

- [ ] **Step 1: Write failing aggregation tests**

Add tests that create Decision Cards with payloads:

```python
{"id": "dc_d04_1", "diagnosis_rule_id": "D-04"}
{"id": "dc_d04_2", "diagnosis_rule_id": "D-04"}
{"id": "dc_d01_1", "diagnosis_rule_id": "D-01"}
```

Save reviews with outcomes `improved`, `worse`, and `inconclusive`. Assert:

```python
report[0].rule_id == "D-04"
report[0].total_reviews == 2
report[0].improved_count == 1
report[0].worse_count == 1
report[0].sample_status == "样本不足"
report[1].rule_id == "D-01"
```

Add a fallback test with payload `{}` and assert the row uses `D-00`.

- [ ] **Step 2: Run tests and verify RED**

Run:

```bash
uv run pytest tests/commerce_one/test_decision_review.py -q
```

Expected: import failure because `list_rule_effect_report` does not exist.

- [ ] **Step 3: Implement minimal aggregation**

Add `RuleEffectReportRow` and `list_rule_effect_report`. Use SQLite JSON extraction with `coalesce(json_extract(payload_json, '$.diagnosis_rule_id'), 'D-00')`.

- [ ] **Step 4: Run tests and verify GREEN**

Run:

```bash
uv run pytest tests/commerce_one/test_decision_review.py -q
```

Expected: all decision review tests pass.

### Task 2: Render report on the home page

**Files:**
- Modify: `src/commerce_one/web/app.py`
- Modify: `tests/commerce_one/test_web_decision_cards.py`

- [ ] **Step 1: Write failing Web tests**

Add one test that creates reviewed cards for `D-04` and asserts the home page contains:

```python
"规则回看"
"D-04"
"样本不足"
"改善"
"恶化"
```

Add one empty-state assertion for a fresh database:

```python
"暂无规则回看数据。"
```

- [ ] **Step 2: Run Web tests and verify RED**

Run:

```bash
uv run pytest tests/commerce_one/test_web_decision_cards.py -q
```

Expected: failure because the report is not loaded or rendered.

- [ ] **Step 3: Implement rendering**

Load `list_rule_effect_report(conn)` in `home()`. Pass `rule_effect_report` into `render_decision_cards_page`. Render a compact table above `.cards`.

- [ ] **Step 4: Run Web tests and verify GREEN**

Run:

```bash
uv run pytest tests/commerce_one/test_web_decision_cards.py -q
```

Expected: all Web tests pass.

### Task 3: Document and verify

**Files:**
- Modify: `docs/commerce-one/STATUS.md`

- [ ] **Step 1: Update project status**

Record that node 27 adds a read-only rule review report, marks samples below 5 as insufficient, and does not auto-update rules.

- [ ] **Step 2: Run full tests**

Run:

```bash
uv run pytest tests/commerce_one -q
```

Expected: all tests pass.

- [ ] **Step 3: Browser verification**

Start the app with a temporary SQLite DB, create reviewed Decision Cards, and verify the home page shows `规则回看` without horizontal overflow at desktop and 390px widths.

- [ ] **Step 4: Commit only node 27 files**

Stage only:

```text
docs/commerce-one/STATUS.md
docs/superpowers/specs/2026-06-14-rule-effect-report-design.md
docs/superpowers/plans/2026-06-14-rule-effect-report.md
src/commerce_one/judgment/decision_review.py
src/commerce_one/web/app.py
tests/commerce_one/test_decision_review.py
tests/commerce_one/test_web_decision_cards.py
```
