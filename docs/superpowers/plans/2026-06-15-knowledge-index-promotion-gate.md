# Knowledge Index Promotion Gate Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add active/candidate knowledge index promotion with an optional strict acceptance gate.

**Architecture:** Keep the existing adapter output as canonical documents, but insert them into a candidate slot first. Retrieval defaults to active documents. Promotion is atomic and acceptance failure preserves active documents.

**Tech Stack:** Python 3.12, SQLite, pytest, existing commerce-one knowledge adapter.

---

### Task 1: Schema And Active Retrieval

**Files:**
- Modify: `src/commerce_one/core/db.py`
- Modify: `src/commerce_one/knowledge/retrieval.py`
- Test: `tests/commerce_one/test_local_knowledge.py`
- Test: `tests/commerce_one/test_knowledge_retrieval.py`

- [ ] Add failing tests for `knowledge_index_runs`, `index_slot`, and active-only retrieval.
- [ ] Implement schema migration and active-slot filtering.
- [ ] Run focused tests.

### Task 2: Candidate Promotion

**Files:**
- Modify: `src/commerce_one/knowledge/local_library.py`
- Test: `tests/commerce_one/test_local_knowledge.py`

- [ ] Add failing tests that sync inserts candidate docs then promotes to active.
- [ ] Implement run ledger creation, candidate insertion, and active promotion.
- [ ] Run focused tests.

### Task 3: Strict Acceptance Gate

**Files:**
- Modify: `src/commerce_one/knowledge/local_library.py`
- Test: `tests/commerce_one/test_local_knowledge.py`

- [ ] Add failing tests where strict acceptance rejects an incomplete candidate.
- [ ] Implement acceptance case evaluation and rejected-run recording.
- [ ] Verify active docs remain intact after rejection.

### Task 4: Docs And Verification

**Files:**
- Modify: `docs/commerce-one/STATUS.md`
- Modify: `docs/commerce-one-progress.md`

- [ ] Update node 36 and progress percentage.
- [ ] Run full tests and formatting checks.
- [ ] Commit only node 36 files.
