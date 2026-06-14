# Adaptive Knowledge Evolution Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the stale Markdown-only connection with a versioned,
validated, YAML-aware knowledge ingestion contract.

**Architecture:** Detect the source format, adapt it to canonical documents,
validate the complete candidate in memory, then atomically replace the active
SQLite index. Retrieval remains isolated from source format.

**Tech Stack:** Python 3.12, PyYAML, SQLite, FastAPI, pytest.

---

### Task 1: YAML Adapter

**Files:**
- Modify: `pyproject.toml`
- Modify: `uv.lock`
- Modify: `src/commerce_one/knowledge/local_library.py`
- Modify: `src/commerce_one/knowledge/retrieval.py`
- Test: `tests/commerce_one/test_local_knowledge.py`

- [ ] Confirm the YAML adapter test fails with zero indexed documents.
- [ ] Add PyYAML.
- [ ] Implement format detection and canonical extraction.
- [ ] Validate the candidate before replacing the active index.
- [ ] Add weights for router, pack, guard, concept, and output layers.
- [ ] Run focused knowledge tests.

### Task 2: Real Source And Health Status

**Files:**
- Modify: `src/commerce_one/web/server.py`
- Modify: `src/commerce_one/web/app.py`
- Test: `tests/commerce_one/test_web_decision_cards.py`

- [ ] Change the default source to `AI经营判断核心`.
- [ ] Return source format, root path, count, and synchronization time.
- [ ] Render connection health instead of a count-only status.
- [ ] Test missing and valid source states.

### Task 3: Acceptance Gate

**Files:**
- Modify: `tests/commerce_one/test_local_knowledge.py`
- Modify: `docs/commerce-one/STATUS.md`

- [ ] Sync the real local YAML core into an isolated database.
- [ ] Verify key queries retrieve router, guard, pack, and skill layers.
- [ ] Record the migration and the controlled evolution boundary.
- [ ] Run the complete commerce-one suite and browser verification.
