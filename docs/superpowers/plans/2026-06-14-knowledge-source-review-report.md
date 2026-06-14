# Knowledge Source Review Report Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a read-only report linking frozen local knowledge sources to later Decision Card review outcomes.

**Architecture:** Expand `judgment_context.source_refs` from Decision Card JSON using SQLite `json_each`, join to `decision_reviews`, and aggregate by source document. Render the rows in the existing Industrial governance area.

**Tech Stack:** SQLite JSON1, Python dataclasses, FastAPI HTML, pytest.

---

## Task 1: Domain Report

**Files:**
- Modify: `tests/commerce_one/test_decision_review.py`
- Modify: `src/commerce_one/judgment/decision_review.py`

- [ ] Add a failing test for two reviewed cards using the same source.
- [ ] Add a failing test proving old cards without source refs are ignored.
- [ ] Run the targeted tests and confirm `list_knowledge_source_review_report` is missing.
- [ ] Add `KnowledgeSourceReviewReportRow`.
- [ ] Implement `list_knowledge_source_review_report`.
- [ ] Run decision-review tests and confirm pass.

## Task 2: Web Report

**Files:**
- Modify: `tests/commerce_one/test_web_decision_cards.py`
- Modify: `src/commerce_one/web/app.py`

- [ ] Add a failing Web test for `依据回看`, source title, counts, and sample status.
- [ ] Add an empty-state assertion.
- [ ] Run targeted tests and confirm failure.
- [ ] Load the report in `home`.
- [ ] Render a compact read-only table before `规则回看`.
- [ ] Run Web tests and confirm pass.

## Task 3: Docs And Verification

**Files:**
- Modify: `docs/commerce-one/STATUS.md`

- [ ] Update the current node and next step.
- [ ] Run `uv run pytest tests/commerce_one -q`.
- [ ] Browser verify desktop and 390px widths.
- [ ] Commit only node 34 files.
