# Expanded Answer Holdout Suite Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Expand deterministic answer acceptance from one heldout case to five core operating scenarios.

**Architecture:** Move the default case list into `answer_acceptance`, expose a batch runner, and keep knowledge promotion wired to that default suite.

**Tech Stack:** Python 3.12, SQLite, pytest, existing commerce-one judgment and knowledge modules.

---

### Task 1: Default Case Suite

**Files:**
- Modify: `src/commerce_one/judgment/answer_acceptance.py`
- Modify: `tests/commerce_one/test_answer_acceptance.py`

- [ ] Add a failing test that requires five default heldout cases.
- [ ] Add `DEFAULT_ANSWER_ACCEPTANCE_CASES`.
- [ ] Add `run_answer_acceptance_cases`.
- [ ] Verify all cases pass against a generic knowledge base.

### Task 2: Promotion Gate Reuse

**Files:**
- Modify: `src/commerce_one/knowledge/local_library.py`
- Test: `tests/commerce_one/test_local_knowledge.py`

- [ ] Remove duplicate local answer case definitions.
- [ ] Run strict candidate answer acceptance through the default suite.
- [ ] Verify rejected candidate behavior remains intact.

### Task 3: Docs And Verification

**Files:**
- Modify: `docs/commerce-one/STATUS.md`
- Modify: `docs/commerce-one-progress.md`

- [ ] Update node 38 and progress percentage.
- [ ] Run real `AI经营判断核心` strict acceptance.
- [ ] Run full tests and formatting checks.
- [ ] Commit only node 38 files.
