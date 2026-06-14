# Judgment Context Evidence Alignment Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Feed confirmed Decision Card gaps into judgment context before fallback knowledge-snippet inference.

**Architecture:** Extend `build_judgment_context` with an optional `explicit_evidence_gaps` list. Decision Card passes `GapItem.reason` into that function when serializing payloads.

**Tech Stack:** Python dataclasses, pytest.

---

## Task 1: Context Explicit Gap Tests

**Files:**
- Modify: `tests/commerce_one/test_judgment_context.py`
- Modify: `src/commerce_one/judgment/context.py`

- [ ] Add a failing test proving explicit gaps appear before inferred gaps.
- [ ] Run `uv run pytest tests/commerce_one/test_judgment_context.py -q`; expect failure because `explicit_evidence_gaps` is not accepted.
- [ ] Update `build_judgment_context` to accept `explicit_evidence_gaps: list[str] | None = None`.
- [ ] Append explicit gaps before processing retrieved knowledge.
- [ ] Run `uv run pytest tests/commerce_one/test_judgment_context.py -q`; expect pass.

## Task 2: Decision Card Payload Tests

**Files:**
- Modify: `tests/commerce_one/test_decision_card.py`
- Modify: `src/commerce_one/judgment/decision_card.py`

- [ ] Add a failing test proving `GapItem.reason` enters `payload["judgment_context"]["evidence_gaps"]`.
- [ ] Run the targeted test; expect the explicit reason to be missing.
- [ ] Update `DecisionCard.as_dict()` to pass `[gap.reason for gap in self.gaps]`.
- [ ] Run `uv run pytest tests/commerce_one/test_decision_card.py -q`; expect pass.

## Task 3: Docs And Verification

**Files:**
- Modify: `docs/commerce-one/STATUS.md`

- [ ] Update status with node 32.
- [ ] Run `uv run pytest tests/commerce_one -q`.
- [ ] Commit node 32 files only; do not stage unrelated deleted files.
