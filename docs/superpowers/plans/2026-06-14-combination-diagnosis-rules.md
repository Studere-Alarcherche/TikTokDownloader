# Combination Diagnosis Rules Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 用确定性组合规则把结构化指标转成具体判断、单一主动作和禁止项。

**Architecture:** 新建 `combination_rules.py`，只依赖 `CompiledDiagnosis` 和 `ProposedAction`。`DecisionCard` 增加规则编号与额外禁止项，Web POST 将规则结果接入现有护栏和知识依据流程。

**Tech Stack:** Python 3.12、dataclasses、pytest、FastAPI

---

### Task 1: Combination Rule Engine

**Files:**
- Create: `src/commerce_one/judgment/combination_rules.py`
- Create: `tests/commerce_one/test_combination_rules.py`

- [ ] Write failing tests for `D-04` through `D-00`, including mixed-rule priority.
- [ ] Run `uv run pytest tests/commerce_one/test_combination_rules.py -q` and verify import failure.
- [ ] Implement `DiagnosisResult` and `diagnose_combination`.
- [ ] Run focused tests and verify pass.

### Task 2: Decision Card Rule Metadata

**Files:**
- Modify: `src/commerce_one/judgment/decision_card.py`
- Modify: `tests/commerce_one/test_decision_card.py`

- [ ] Write a failing test requiring `diagnosis_rule_id` and additional business forbidden actions in `as_dict()`.
- [ ] Run the focused test and verify failure.
- [ ] Add optional input fields with backward-compatible defaults.
- [ ] Merge rule forbidden actions with guard forbidden actions without duplicates.
- [ ] Run decision-card tests.

### Task 3: Web Integration

**Files:**
- Modify: `src/commerce_one/web/app.py`
- Modify: `tests/commerce_one/test_web_decision_cards.py`

- [ ] Change the structured POST test to require `D-04`, mixed-state judgment, minimum action and business prohibition.
- [ ] Run the test and verify failure.
- [ ] Call `diagnose_combination(compiled)` and pass its result into `DecisionCardInput`.
- [ ] Render the rule ID beside the judgment.
- [ ] Run Web tests.

### Task 4: Verification And Ledger

**Files:**
- Modify: `docs/commerce-one/STATUS.md`
- Modify: `docs/commerce-one-progress.md`

- [ ] Run `uv run pytest tests/commerce_one -q`.
- [ ] Run `PYTHONPATH=src uv run python -m compileall -q src/commerce_one`.
- [ ] Run `git diff --check`.
- [ ] Verify a `D-04` case in the browser.
- [ ] Update node 25 ledger evidence.
- [ ] Commit only node 25 files with `git commit -m "Add combination diagnosis rules"`.
