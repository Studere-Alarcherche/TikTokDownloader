# Knowledge Health Strip Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Render a compact, truthful knowledge health strip in the commerce-one workbench.

**Architecture:** Add a read-only knowledge health view model backed by `knowledge_index_runs` and current active/candidate counts. The home route performs strict sync only when the resolved manifest declares an acceptance suite, then passes the view model to the existing server-rendered Industrial UI.

**Tech Stack:** Python 3.12, SQLite, FastAPI, server-rendered HTML/CSS, pytest, Browser verification.

---

### Task 1: Knowledge Health Read Model

**Files:**
- Modify: `src/commerce_one/knowledge/local_library.py`
- Modify: `tests/commerce_one/test_local_knowledge.py`

- [x] Add failing tests for latest active and rejected run health.
- [x] Add a `KnowledgeHealth` dataclass and `get_knowledge_health`.
- [x] Read adapter, manifest origin, format, run status, active/candidate counts,
  acceptance status, error, and source root.
- [x] Run focused tests.

### Task 2: Strict Home Sync

**Files:**
- Modify: `src/commerce_one/web/app.py`
- Modify: `tests/commerce_one/test_web_decision_cards.py`

- [x] Add a failing test that the AI judgment home page renders `5 / 5`.
- [x] Add a failing test for rejected strict sync without stale healthy text.
- [x] Resolve the manifest before home sync.
- [x] Use strict sync only when `acceptance_suite_id` is configured.
- [x] Keep legacy Markdown sync non-strict and show `未配置`.
- [x] Run focused web tests.

### Task 3: Compact Industrial Strip

**Files:**
- Modify: `src/commerce_one/web/app.py`
- Modify: `tests/commerce_one/test_web_decision_cards.py`

- [x] Replace the one-line status with a six-cell validation strip.
- [x] Render literal labels: `ADAPTER`, `来源`, `ACTIVE`, `CANDIDATE`,
  `保留案例`.
- [x] Add healthy, failed, and disconnected text states.
- [x] Add responsive two-column mobile collapse without horizontal overflow.
- [x] Run focused rendering tests.

### Task 4: Verification And Project Ledger

**Files:**
- Modify: `docs/commerce-one/STATUS.md`
- Modify: `docs/commerce-one-progress.md`

- [x] Run available static checks and the full test suite.
- [x] Start the real local app against `AI经营判断核心`.
- [x] Verify desktop and 390 px layouts in Browser.
- [x] Verify console has no errors and diagnosis submission remains usable.
- [x] Update node 40 and actual test count.
- [x] Commit only node 40 files.
