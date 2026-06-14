# Commerce-One Workbench UI Redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rebuild the commerce-one page hierarchy and typography as a Chinese-first operational workbench without changing its business or form contracts.

**Architecture:** Keep the existing FastAPI server-rendered HTML architecture. Refactor only rendering order, semantic wrappers, disclosure structure, and CSS tokens in `commerce_one.web.app`; preserve every endpoint, form field, payload, and database behavior.

**Tech Stack:** Python 3.12, FastAPI, server-rendered HTML/CSS, native `details` disclosures, pytest, Ruff, in-app Browser.

---

### Task 1: Lock The New Page Contract

**Files:**
- Modify: `tests/commerce_one/test_web_decision_cards.py`

- [x] Add a failing rendering test that requires `经营判断工作台`, the Chinese system font stack, a separate monospace utility, 14 px body text, and no global IBM Plex Mono.
- [x] Add a failing hierarchy test that requires the diagnosis form before decision cards and the `治理与复盘` area after decision cards.
- [x] Add a failing decision-card test that requires judgment, action, prohibition, and review to render before evidence, gaps, and basis.
- [x] Add a failing governance test that requires accessible native disclosures for revision candidates, source review, and rule review.
- [x] Run:

```bash
uv run pytest tests/commerce_one/test_web_decision_cards.py -q
```

Expected: the new assertions fail against the current Industrial page.

### Task 2: Recompose The Workbench

**Files:**
- Modify: `src/commerce_one/web/app.py`
- Modify: `tests/commerce_one/test_web_decision_cards.py`

- [x] Replace the header with product name, `经营判断工作台`, and quiet card-count metadata.
- [x] Render the quick diagnosis first, cards second, and a final `_render_governance_area` containing the three existing governance reports.
- [x] Wrap governance modules in native `details` elements; open revision candidates only when rows exist.
- [x] Preserve report tables, empty messages, form actions, field names, and submitted values.
- [x] Run the focused tests until the page hierarchy contract passes.

### Task 3: Rebuild Decision Card Priority

**Files:**
- Modify: `src/commerce_one/web/app.py`
- Modify: `tests/commerce_one/test_web_decision_cards.py`

- [x] Replace the equal six-column section grid with an `action-rail`.
- [x] Render visible sections in this exact order:

```text
判断 -> 动作 -> 禁止 -> 回看 -> 证据 -> 缺口 -> 依据
```

- [x] Give judgment and action primary classes; keep rule IDs, match reasons, source IDs, and paths in technical monospace styling.
- [x] Put evidence, gaps, and basis in native disclosure sections without removing their content.
- [x] Keep the decision review form visible and fully functional.
- [x] Run focused tests.

### Task 4: Apply Chinese-First Visual Tokens

**Files:**
- Modify: `src/commerce_one/web/app.py`
- Modify: `tests/commerce_one/test_web_decision_cards.py`

- [x] Replace dark Industrial tokens with cool-gray page, white work surfaces, near-black text, gray metadata, restrained green action state, red risk state, and blue focus outline.
- [x] Set the body to the local Chinese system font stack and isolate technical values in `.mono`.
- [x] Use four type levels: 24/32, 16/24, 14/22, and 12/18; remove 10 px Chinese text.
- [x] Use a 4 px radius, sparse borders, 4 px spacing increments, stable 36 px controls, and a filled green primary submit button.
- [x] Keep segmented controls dimensionally stable and add hover, active, focus-visible, and disabled states.
- [x] Implement responsive layouts for 960 px, 768 px, and 390 px without horizontal overflow.
- [x] Run focused tests, Ruff, and compile checks.

### Task 5: Verify Real Workflows

**Files:**
- Modify: `docs/commerce-one/STATUS.md`
- Modify: `docs/commerce-one-progress.md`

- [x] Run:

```bash
uv run pytest tests/commerce_one -q
uvx ruff format --check src/commerce_one/web/app.py tests/commerce_one/test_web_decision_cards.py
uvx ruff check src/commerce_one/web/app.py tests/commerce_one/test_web_decision_cards.py
uv run python -m compileall -q src/commerce_one tests/commerce_one
git diff --check
```

- [x] Start the app against the real `AI经营判断核心`.
- [x] In Browser verify desktop, 768 x 1024, and 390 x 844.
- [x] Confirm no horizontal overflow, no console errors, visible keyboard focus, successful diagnosis submission, and usable review submission.
- [x] Update the ledgers with node 41, the actual test count, and the verified viewport evidence.
- [x] Commit only the UI redesign files and project ledgers.
