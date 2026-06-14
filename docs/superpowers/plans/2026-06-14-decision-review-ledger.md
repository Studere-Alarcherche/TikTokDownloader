# Decision Review Ledger Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Persist diagnosis match reasons and add an append-only 48-hour review ledger to each Decision Card.

**Architecture:** Combination rules emit observable match reasons that are copied into immutable Decision Card JSON. Reviews live in a separate SQLite table and are appended through a small domain module and FastAPI POST route; the home read model joins only the latest review for display.

**Tech Stack:** Python 3.12, dataclasses, SQLite, FastAPI, pytest

---

### Task 1: Persist rule match reasons

**Files:**
- Modify: `src/commerce_one/judgment/combination_rules.py`
- Modify: `src/commerce_one/judgment/decision_card.py`
- Test: `tests/commerce_one/test_combination_rules.py`
- Test: `tests/commerce_one/test_decision_card.py`

- [ ] **Step 1: Write failing rule and Decision Card tests**

Assert `D-04` returns:

```python
assert result.match_reasons == [
    "竞品变化包含降价",
    "最近动作包含提高投产",
]
```

Build a Decision Card with `match_reasons=["点击率稳定", "转化率下降"]` and assert:

```python
assert payload["match_reasons"] == ["点击率稳定", "转化率下降"]
```

- [ ] **Step 2: Run tests and verify RED**

Run:

```bash
uv run pytest tests/commerce_one/test_combination_rules.py tests/commerce_one/test_decision_card.py -q
```

Expected: failure because `DiagnosisResult` and `DecisionCardInput` do not expose `match_reasons`.

- [ ] **Step 3: Add minimal match-reason fields**

Add `match_reasons: list[str]` to `DiagnosisResult`, populate it for `D-00` through `D-04`, and add a defaulted `match_reasons` field to Decision Card input/output. Include it in `as_dict()`.

- [ ] **Step 4: Run tests and verify GREEN**

Run the Task 1 command. Expected: all selected tests pass.

### Task 2: Add append-only review persistence

**Files:**
- Modify: `src/commerce_one/core/db.py`
- Create: `src/commerce_one/judgment/decision_review.py`
- Create: `tests/commerce_one/test_decision_review.py`

- [ ] **Step 1: Write failing schema and domain tests**

Cover:

```python
assert "decision_reviews" in table_names
assert save_decision_review(conn, first_review).startswith("dr_")
assert len(rows_for_card) == 2
assert latest[card_id].outcome == "improved"
```

Also assert an unsupported outcome raises `ValueError` and a missing Decision Card raises `ValueError`.

- [ ] **Step 2: Run test and verify RED**

Run:

```bash
uv run pytest tests/commerce_one/test_decision_review.py -q
```

Expected: import/schema failure because the module and table do not exist.

- [ ] **Step 3: Implement the ledger**

Add the schema from the design document. Implement immutable input/output dataclasses, explicit outcome validation, Decision Card existence validation, append-only insertion, and latest-review lookup using ordered rows.

- [ ] **Step 4: Run test and verify GREEN**

Run the Task 2 command. Expected: all review persistence tests pass.

### Task 3: Add the Web review workflow

**Files:**
- Modify: `src/commerce_one/web/app.py`
- Modify: `tests/commerce_one/test_web_decision_cards.py`

- [ ] **Step 1: Write failing Web tests**

Assert the home page contains:

```python
assert f'action="/decision-cards/{card.id}/reviews"' in response.text
assert "命中原因" in response.text
```

POST a review and assert:

```python
assert response.status_code == 303
assert "结果：改善" in client.get("/").text
```

Also assert invalid outcome returns 400 and an unknown card returns 404.

- [ ] **Step 2: Run test and verify RED**

Run:

```bash
uv run pytest tests/commerce_one/test_web_decision_cards.py -q
```

Expected: failures because no review route or rendered review form exists.

- [ ] **Step 3: Implement route and rendering**

Pass diagnosis reasons into `DecisionCardInput`. Load latest reviews with recent cards. Render match reasons, latest review labels, and the compact POST form. Map invalid domain input to 400 and missing cards to 404.

- [ ] **Step 4: Run test and verify GREEN**

Run the Task 3 command. Expected: all Web tests pass.

### Task 4: Document and verify the completed node

**Files:**
- Modify: `docs/commerce-one/STATUS.md`

- [ ] **Step 1: Update project status**

Record:

- match reasons are auditable fields;
- review rows are append-only;
- the Web App can record and display latest outcomes;
- no automatic rule mutation exists.

- [ ] **Step 2: Run the full commerce-one suite**

Run:

```bash
uv run pytest tests/commerce_one -q
```

Expected: all tests pass.

- [ ] **Step 3: Verify the browser flow**

Start the local server, create a diagnosis, submit a review, and confirm the original card plus latest review render without horizontal overflow at desktop and 390px widths.

- [ ] **Step 4: Commit only node 26 files**

Stage only the files named in this plan. Do not stage unrelated `pdd_knowledge_pipeline` changes or the unrelated deleted specification.
