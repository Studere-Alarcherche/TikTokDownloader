# Rule Review Notes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add append-only human notes to the rule-effect report without changing diagnosis rules automatically.

**Architecture:** Store rule-level notes in a new SQLite table. Extend `commerce_one.judgment.decision_review` with save/latest lookup helpers, then render the latest note and a compact POST form inside the existing `规则回看` table.

**Tech Stack:** Python 3.12, dataclasses, SQLite, FastAPI, pytest

---

### Task 1: Add rule review note persistence

**Files:**
- Modify: `src/commerce_one/core/db.py`
- Modify: `src/commerce_one/judgment/decision_review.py`
- Modify: `tests/commerce_one/test_decision_review.py`

- [ ] **Step 1: Write failing persistence tests**

Add tests that assert:

```python
assert "rule_review_notes" in table_names
note_id = save_rule_review_note(
    conn,
    RuleReviewNoteInput(
        rule_id="D-04",
        review_status="needs_more_samples",
        note="还不能判断 D-04 是否过宽",
    ),
)
assert note_id.startswith("rrn_")
latest = list_latest_rule_review_notes(conn, ["D-04"])
assert latest["D-04"].review_status == "needs_more_samples"
```

Also assert invalid `review_status` and empty `rule_id` raise `ValueError`.

- [ ] **Step 2: Run tests and verify RED**

Run:

```bash
uv run pytest tests/commerce_one/test_decision_review.py -q
```

Expected: import or schema failure because rule note APIs do not exist.

- [ ] **Step 3: Implement minimal persistence**

Add the `rule_review_notes` schema. Add `RuleReviewNoteInput`, `RuleReviewNote`, `save_rule_review_note`, and `list_latest_rule_review_notes`.

- [ ] **Step 4: Run tests and verify GREEN**

Run:

```bash
uv run pytest tests/commerce_one/test_decision_review.py -q
```

Expected: all decision review tests pass.

### Task 2: Add Web note form and latest note display

**Files:**
- Modify: `src/commerce_one/web/app.py`
- Modify: `tests/commerce_one/test_web_decision_cards.py`

- [ ] **Step 1: Write failing Web tests**

Add a test that creates a `D-04` reviewed card, saves a rule note, and asserts:

```python
assert "人工复盘" in response.text
assert "需要补样本" in response.text
assert "还不能判断 D-04 是否过宽" in response.text
assert 'action="/rules/D-04/review-notes"' in response.text
```

Add a POST test:

```python
response = client.post(
    "/rules/D-04/review-notes",
    data={"review_status": "revision_candidate", "note": "规则候选修订"},
    follow_redirects=False,
)
assert response.status_code == 303
assert "候选修订" in client.get("/").text
```

- [ ] **Step 2: Run Web tests and verify RED**

Run:

```bash
uv run pytest tests/commerce_one/test_web_decision_cards.py -q
```

Expected: failure because note display and POST route do not exist.

- [ ] **Step 3: Implement Web flow**

Load latest rule notes for reported rules in `home()`. Attach `latest_note` to the row view model. Render note status, note text, and a compact form. Add `POST /rules/{rule_id}/review-notes`.

- [ ] **Step 4: Run Web tests and verify GREEN**

Run:

```bash
uv run pytest tests/commerce_one/test_web_decision_cards.py -q
```

Expected: all Web tests pass.

### Task 3: Document and verify

**Files:**
- Modify: `docs/commerce-one/STATUS.md`

- [ ] **Step 1: Update status**

Record that rule review notes are append-only, latest notes display in `规则回看`, and notes do not mutate rules.

- [ ] **Step 2: Run full tests**

Run:

```bash
uv run pytest tests/commerce_one -q
```

Expected: all tests pass.

- [ ] **Step 3: Browser verification**

Start the app with a temporary database, create a D-04 reviewed card, submit a rule note, and verify the report shows the latest note at desktop and 390px widths.

- [ ] **Step 4: Commit only node 28 files**

Stage only:

```text
docs/commerce-one/STATUS.md
docs/superpowers/specs/2026-06-14-rule-review-notes-design.md
docs/superpowers/plans/2026-06-14-rule-review-notes.md
src/commerce_one/core/db.py
src/commerce_one/judgment/decision_review.py
src/commerce_one/web/app.py
tests/commerce_one/test_decision_review.py
tests/commerce_one/test_web_decision_cards.py
```
