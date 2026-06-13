# Decision Card Knowledge Basis Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将真实本地知识库检索结果接入判断卡依据，并在 Web 视图中提供可追溯来源。

**Architecture:** 保留现有 `KnowledgeCard` 硬护栏结构，在 `DecisionCardInput` 中增加可选的 `RetrievedKnowledge` 列表。判断卡只负责序列化和展示依据，不允许检索层生成业务判断。

**Tech Stack:** Python 3.12、dataclasses、SQLite、FastAPI、pytest

---

### Task 1: Decision Card Basis Model

**Files:**
- Modify: `tests/commerce_one/test_decision_card.py`
- Modify: `src/commerce_one/judgment/decision_card.py`

- [ ] **Step 1: Write the failing test**

新增测试，传入一条 `RetrievedKnowledge`，断言 `basis` 同时包含：

```python
assert payload["basis"][0]["basis_type"] == "guard"
assert payload["basis"][1]["basis_type"] == "local_knowledge"
assert payload["basis"][1]["source_path"] == "/knowledge/SK-04.md"
assert payload["basis"][1]["matched_terms"] == ["曝光", "转化率"]
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
uv run pytest tests/commerce_one/test_decision_card.py::test_build_decision_card_includes_local_knowledge_basis -q
```

Expected: FAIL because `DecisionCardInput` does not accept `retrieved_knowledge`.

- [ ] **Step 3: Write minimal implementation**

在 `DecisionCardInput` 和 `DecisionCard` 增加：

```python
retrieved_knowledge: list[RetrievedKnowledge] = field(default_factory=list)
```

将固定护栏与本地依据统一序列化到 `basis`，并分别标记 `guard` 和 `local_knowledge`。

- [ ] **Step 4: Run focused tests**

Run:

```bash
uv run pytest tests/commerce_one/test_decision_card.py -q
```

Expected: PASS.

### Task 2: Web Basis Rendering

**Files:**
- Modify: `tests/commerce_one/test_web_decision_cards.py`
- Modify: `src/commerce_one/web/app.py`

- [ ] **Step 1: Write the failing rendering test**

保存包含本地知识依据的判断卡，并断言首页响应包含：

```python
assert "SK-04 数据诊断" in response.text
assert "命中：曝光、转化率" in response.text
assert "/knowledge/SK-04.md" in response.text
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
uv run pytest tests/commerce_one/test_web_decision_cards.py -q
```

Expected: FAIL because `_basis_items` only renders `knowledge_card_id` and title.

- [ ] **Step 3: Write minimal renderer**

让 `_basis_items` 根据 `basis_type` 分支：

```python
if item.get("basis_type") == "local_knowledge":
    # Render layer, title, matched terms and source path.
```

所有动态内容继续通过 `html.escape` 转义。

- [ ] **Step 4: Run focused tests**

Run:

```bash
uv run pytest tests/commerce_one/test_web_decision_cards.py -q
```

Expected: PASS.

### Task 3: Verification And Project Ledger

**Files:**
- Modify: `docs/commerce-one/STATUS.md`
- Modify: `docs/commerce-one-progress.md`
- Modify: `docs/commerce-one/JUDGMENT_LAYER.md`

- [ ] **Step 1: Run full verification**

```bash
uv run pytest tests/commerce_one -q
PYTHONPATH=src uv run python -m compileall -q src/commerce_one
git diff --check
```

Expected: all tests pass, compile exits 0, diff check exits 0.

- [ ] **Step 2: Verify the running page**

Restart the local server and confirm `http://127.0.0.1:8765/` renders a saved decision card with real local knowledge basis.

- [ ] **Step 3: Update project ledgers**

记录节点 22 完成内容、验证命令和下一节点，不写未经运行验证的测试数量。

- [ ] **Step 4: Commit**

```bash
git add docs/superpowers/specs/2026-06-13-decision-card-knowledge-basis-design.md \
  docs/superpowers/plans/2026-06-13-decision-card-knowledge-basis.md \
  src/commerce_one/judgment/decision_card.py \
  src/commerce_one/web/app.py \
  tests/commerce_one/test_decision_card.py \
  tests/commerce_one/test_web_decision_cards.py \
  docs/commerce-one/STATUS.md \
  docs/commerce-one-progress.md \
  docs/commerce-one/JUDGMENT_LAYER.md
git commit -m "Connect knowledge basis to decision cards"
```

