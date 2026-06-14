# Knowledge Source Review Notes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add append-only human review notes to each knowledge source review row.

**Architecture:** Extend the existing decision review domain with a dedicated
knowledge source note ledger. Attach the latest note in the Web read model and
render it beside the immutable source outcome counts.

**Tech Stack:** Python 3.12, SQLite, FastAPI, server-rendered HTML, pytest.

---

### Task 1: Domain Ledger

**Files:**
- Modify: `src/commerce_one/core/db.py`
- Modify: `src/commerce_one/judgment/decision_review.py`
- Test: `tests/commerce_one/test_decision_review.py`

- [ ] Add failing tests for schema creation, append-only writes, latest-note
  selection, invalid status, and empty document ID.
- [ ] Run the focused tests and confirm they fail because the new table and API
  are missing.
- [ ] Add `knowledge_source_review_notes`, input/output dataclasses, save
  validation, and latest-note lookup.
- [ ] Run the focused tests and confirm they pass.

### Task 2: Web Read And Write Flow

**Files:**
- Modify: `src/commerce_one/web/app.py`
- Test: `tests/commerce_one/test_web_decision_cards.py`

- [ ] Add failing tests for latest-note rendering, the source review form, POST
  redirect, and invalid input.
- [ ] Run the focused tests and confirm they fail for the missing endpoint and
  view fields.
- [ ] Attach latest source notes to report rows, add the POST endpoint, and
  render the two new columns.
- [ ] Run the focused tests and confirm they pass.

### Task 3: Progress And Verification

**Files:**
- Modify: `docs/commerce-one/STATUS.md`

- [ ] Record node 35, the five-domain percentage method, and overall progress
  at 80%.
- [ ] Run `uv run pytest tests/commerce_one -q`.
- [ ] Verify the page at desktop and 390px widths with no horizontal overflow
  and no browser console errors.
- [ ] Stage only node 35 files and commit them.
