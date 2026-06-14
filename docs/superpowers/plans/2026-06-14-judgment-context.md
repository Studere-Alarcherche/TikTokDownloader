# Judgment Context Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a deterministic judgment-context layer that turns retrieved local knowledge into auditable context inside Decision Cards.

**Architecture:** Create a small judgment module that accepts `RetrievedKnowledge` rows and returns a serializable `JudgmentContext`. Wire it into `DecisionCard.as_dict()` and render it before the source ledger in the Web basis section.

**Tech Stack:** Python dataclasses, FastAPI HTML rendering, pytest.

---

## Files

- Create: `src/commerce_one/judgment/context.py`
- Test: `tests/commerce_one/test_judgment_context.py`
- Modify: `src/commerce_one/judgment/decision_card.py`
- Modify: `src/commerce_one/web/app.py`
- Modify: `tests/commerce_one/test_decision_card.py`
- Modify: `tests/commerce_one/test_web_decision_cards.py`
- Modify: `docs/commerce-one/STATUS.md`

## Task 1: Domain Context Builder

- [ ] Write failing tests in `tests/commerce_one/test_judgment_context.py`.
- [ ] Run `uv run pytest tests/commerce_one/test_judgment_context.py -q` and confirm import failure.
- [ ] Create `src/commerce_one/judgment/context.py`.
- [ ] Run the same test and confirm it passes.

Expected behaviors:

- Topics are unique and ordered by first appearance.
- SOP / Skill / stable logic documents become principles.
- Temporal documents produce warnings instead of principles.
- Snippets mentioning missing profit, SKU, recent action, or competitor evidence produce evidence gaps.
- Source refs keep document id, layer, title, matched terms, and source path.

## Task 2: Decision Card Payload

- [ ] Add failing test in `tests/commerce_one/test_decision_card.py`.
- [ ] Run the targeted test and confirm `judgment_context` is missing.
- [ ] Import `build_judgment_context` in `decision_card.py`.
- [ ] Add `judgment_context` to `DecisionCard.as_dict()`.
- [ ] Run targeted tests and confirm pass.

Expected payload:

```python
payload["judgment_context"]["topics"] == ["数据诊断"]
payload["judgment_context"]["principles"][0]["title"] == "数据诊断"
payload["judgment_context"]["source_refs"][0]["source_path"] == "/knowledge/SK-04.md"
```

## Task 3: Web Rendering

- [ ] Add failing Web test in `tests/commerce_one/test_web_decision_cards.py`.
- [ ] Run targeted test and confirm context strings are absent.
- [ ] Update `_basis_items` in `src/commerce_one/web/app.py` to render `judgment_context` first.
- [ ] Keep existing source ledger output below the context.
- [ ] Run targeted Web tests and confirm pass.

Expected visible strings:

- `判断上下文`
- `命中主题：数据诊断`
- `判断原则`
- `证据缺口`
- `来源底账`

## Task 4: Docs And Verification

- [ ] Update `docs/commerce-one/STATUS.md`.
- [ ] Run `uv run pytest tests/commerce_one -q`.
- [ ] Browser verify local page shows judgment context and has no 390px page overflow.
- [ ] Commit node 31 files only. Do not stage unrelated deleted files.
