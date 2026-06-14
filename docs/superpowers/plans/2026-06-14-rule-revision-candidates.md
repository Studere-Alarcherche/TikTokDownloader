# Rule Revision Candidates Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a read-only Web list of rules whose latest human review note marks them as revision candidates.

**Architecture:** Reuse `rule_review_notes` as the source of manual rule governance state. Add one query in `commerce_one.judgment.decision_review`, then render the returned rows in the FastAPI home page above `规则回看`.

**Tech Stack:** Python 3.12, dataclasses, SQLite, FastAPI, pytest

---

### Task 1: Add candidate query

**Files:**
- Modify: `src/commerce_one/judgment/decision_review.py`
- Modify: `tests/commerce_one/test_decision_review.py`

- [ ] **Step 1: Write failing candidate tests**

Create reviewed `D-04`, mark it with:

```python
RuleReviewNoteInput(
    rule_id="D-04",
    review_status="revision_candidate",
    note="规则候选修订",
)
```

Assert:

```python
candidates[0].rule_id == "D-04"
candidates[0].total_reviews == 2
candidates[0].improved_count == 1
candidates[0].worse_count == 1
candidates[0].note == "规则候选修订"
```

Add a second test where `D-04` first gets `revision_candidate`, then later `continue_observing`; assert `list_rule_revision_candidates(conn) == []`.

Add a third test where `D-09` is marked `revision_candidate` without reviews; assert total reviews and counts are `0`.

- [ ] **Step 2: Run tests and verify RED**

Run:

```bash
uv run pytest tests/commerce_one/test_decision_review.py -q
```

Expected: import failure because `list_rule_revision_candidates` does not exist.

- [ ] **Step 3: Implement minimal candidate query**

Add `RuleRevisionCandidate`. Implement `list_rule_revision_candidates` by selecting latest notes per rule, filtering latest status to `revision_candidate`, and left joining aggregated review counts.

- [ ] **Step 4: Run tests and verify GREEN**

Run:

```bash
uv run pytest tests/commerce_one/test_decision_review.py -q
```

Expected: all decision review tests pass.

### Task 2: Render candidate section

**Files:**
- Modify: `src/commerce_one/web/app.py`
- Modify: `tests/commerce_one/test_web_decision_cards.py`

- [ ] **Step 1: Write failing Web tests**

For a fresh database assert:

```python
assert "修订候选" in response.text
assert "暂无修订候选。" in response.text
```

For a `D-04` candidate assert:

```python
assert "规则候选修订" in response.text
assert "D-04" in response.text
assert "修订候选" in response.text
```

- [ ] **Step 2: Run Web tests and verify RED**

Run:

```bash
uv run pytest tests/commerce_one/test_web_decision_cards.py -q
```

Expected: failure because the candidate section is not rendered.

- [ ] **Step 3: Implement rendering**

Load `list_rule_revision_candidates(conn)` in `home()`. Pass rows into `render_decision_cards_page`. Render a compact table above `规则回看`.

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

Record that node 29 adds a read-only candidate queue from latest `revision_candidate` notes and does not edit rules.

- [ ] **Step 2: Run full tests**

Run:

```bash
uv run pytest tests/commerce_one -q
```

Expected: all tests pass.

- [ ] **Step 3: Browser verification**

Start the app with a temporary database, create a D-04 reviewed card, mark D-04 as `候选修订`, and verify the `修订候选` section renders at desktop and 390px widths.

- [ ] **Step 4: Commit only node 29 files**

Stage only:

```text
docs/commerce-one/STATUS.md
docs/superpowers/specs/2026-06-14-rule-revision-candidates-design.md
docs/superpowers/plans/2026-06-14-rule-revision-candidates.md
src/commerce_one/judgment/decision_review.py
src/commerce_one/web/app.py
tests/commerce_one/test_decision_review.py
tests/commerce_one/test_web_decision_cards.py
```
