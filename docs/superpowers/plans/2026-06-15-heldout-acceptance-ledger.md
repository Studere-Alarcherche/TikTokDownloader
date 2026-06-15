# Heldout Acceptance Ledger Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Persist and render per-case retained answer acceptance results.

**Architecture:** Extend the existing `acceptance_json` payload and `KnowledgeHealth` read model; do not add schema. Render a native read-only disclosure below the existing knowledge health strip.

**Tech Stack:** Python 3.12, SQLite JSON text, FastAPI server-rendered HTML, pytest, Ruff, Browser.

---

### Task 1: Persist Case Results

**Files:**
- Modify: `src/commerce_one/knowledge/local_library.py`
- Modify: `tests/commerce_one/test_local_knowledge.py`

- [x] Add failing tests for five passed records, failed answer records, and structural-gate `not_run` records.
- [x] Add an acceptance case record serializer.
- [x] Store `errors` and `cases` together for active and rejected runs.
- [x] Run focused local knowledge tests.

### Task 2: Extend Health Read Model

**Files:**
- Modify: `src/commerce_one/knowledge/local_library.py`
- Modify: `tests/commerce_one/test_local_knowledge.py`

- [x] Add `AcceptanceCaseHealth`.
- [x] Parse case records defensively from the latest run.
- [x] Preserve compatibility with old payloads that only contain `errors`.
- [x] Run focused tests.

### Task 3: Render The Ledger

**Files:**
- Modify: `src/commerce_one/web/app.py`
- Modify: `tests/commerce_one/test_web_decision_cards.py`

- [x] Pass case records through the knowledge health payload.
- [x] Render one collapsed `保留案例明细` disclosure below the health strip.
- [x] Render title, case ID, expected and actual rule, layers, status, and errors.
- [x] Do not render the ledger for legacy or unconfigured roots.
- [x] Add responsive flat-list styles and focused rendering tests.

### Task 4: Verify And Record Node 42

**Files:**
- Modify: `docs/commerce-one/STATUS.md`
- Modify: `docs/commerce-one-progress.md`

- [x] Run full pytest, Ruff, compileall, and diff checks.
- [x] Verify the real knowledge root at desktop and 390 px.
- [x] Expand the ledger and confirm five passed cases.
- [x] Confirm diagnosis submission and console remain clean.
- [x] Update progress and commit only node 42 files.
