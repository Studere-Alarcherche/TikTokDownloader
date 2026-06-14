# Judgment Context Forbidden Boundary Alignment Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Feed confirmed Decision Card forbidden actions into judgment context before fallback knowledge-snippet inference.

**Architecture:** Extend `build_judgment_context` with an optional `explicit_forbidden_boundaries` list. Decision Card passes its already-deduplicated `forbidden_actions` into that function when serializing payloads.

**Tech Stack:** Python dataclasses, pytest.

---

## Task 1: Context Explicit Forbidden Boundary Tests

**Files:**
- Modify: `tests/commerce_one/test_judgment_context.py`
- Modify: `src/commerce_one/judgment/context.py`

- [ ] Add a failing test proving explicit forbidden boundaries appear before inferred boundaries.
- [ ] Run `uv run pytest tests/commerce_one/test_judgment_context.py -q`; expect failure because `explicit_forbidden_boundaries` is not accepted.
- [ ] Update `build_judgment_context` to accept `explicit_forbidden_boundaries: list[str] | None = None`.
- [ ] Append explicit boundaries before processing retrieved knowledge.
- [ ] Run `uv run pytest tests/commerce_one/test_judgment_context.py -q`; expect pass.

## Task 2: Decision Card Payload Tests

**Files:**
- Modify: `tests/commerce_one/test_decision_card.py`
- Modify: `src/commerce_one/judgment/decision_card.py`

- [ ] Add a failing test proving a business forbidden action enters `payload["judgment_context"]["forbidden_boundaries"]`.
- [ ] Run the targeted test; expect the explicit boundary to be missing.
- [ ] Update `DecisionCard.as_dict()` to pass `self.forbidden_actions`.
- [ ] Run `uv run pytest tests/commerce_one/test_decision_card.py -q`; expect pass.

## Task 3: Docs And Verification

**Files:**
- Modify: `docs/commerce-one/STATUS.md`

- [ ] Update status with node 33.
- [ ] Run `uv run pytest tests/commerce_one -q`.
- [ ] Commit node 33 files only; do not stage unrelated deleted files.
