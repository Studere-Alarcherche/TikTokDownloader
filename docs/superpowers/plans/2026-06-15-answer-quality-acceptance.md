# Answer Quality Acceptance Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add deterministic real-case answer quality acceptance for knowledge upgrades.

**Architecture:** Build Decision Cards from fixed structured diagnosis cases and validate the output contract. Wire this validator into strict candidate knowledge promotion after structural acceptance.

**Tech Stack:** Python 3.12, SQLite, pytest, existing commerce-one judgment and knowledge modules.

---

### Task 1: Standalone Answer Acceptance

**Files:**
- Create: `src/commerce_one/judgment/answer_acceptance.py`
- Create: `tests/commerce_one/test_answer_acceptance.py`

- [ ] Add a failing test for a mixed competitor-price-drop and ROI-raise case.
- [ ] Add a failing test for missing required basis layers.
- [ ] Implement dataclasses for cases, expectations, and results.
- [ ] Implement deterministic Decision Card validation.
- [ ] Run focused tests.

### Task 2: Candidate Promotion Gate Integration

**Files:**
- Modify: `src/commerce_one/knowledge/local_library.py`
- Modify: `src/commerce_one/judgment/answer_acceptance.py`
- Modify: `tests/commerce_one/test_local_knowledge.py`

- [ ] Add a failing test where structural acceptance passes but answer quality fails.
- [ ] Allow answer acceptance to read a requested knowledge index slot.
- [ ] Run answer acceptance against `candidate` during strict sync.
- [ ] Record answer quality failures in rejected run messages.

### Task 3: Docs And Verification

**Files:**
- Modify: `docs/commerce-one/STATUS.md`
- Modify: `docs/commerce-one-progress.md`

- [ ] Update current node and progress percentage.
- [ ] Run the real `AI经营判断核心` strict acceptance.
- [ ] Run full tests and formatting checks.
- [ ] Commit only node 37 files.
