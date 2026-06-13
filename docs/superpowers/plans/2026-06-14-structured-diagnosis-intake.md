# Structured Diagnosis Intake Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将工作台自由文本表单升级为结构化快速诊断条，并把指标变化编译成行动卡证据与知识库检索文本。

**Architecture:** 新建独立的 `structured_input.py`，负责规范化趋势、周期和证据状态，不让 Web 路由承担业务编译。Web 层只解析表单、调用编译器、检索知识库并保存 `DecisionCard`。

**Tech Stack:** Python 3.12、dataclasses、FastAPI、SQLite、pytest、原生 HTML/CSS

---

### Task 1: Structured Diagnosis Compiler

**Files:**
- Create: `src/commerce_one/judgment/structured_input.py`
- Create: `tests/commerce_one/test_structured_input.py`

- [ ] **Step 1: Write the failing normalization test**

```python
def test_structured_diagnosis_normalizes_trends_and_builds_search_text():
    diagnosis = StructuredDiagnosisInput(
        target_id="bbq-paper",
        own_link_id="link-a",
        sample_days="3",
        impressions_trend="down",
        ctr_trend="flat",
        conversion_trend="down",
        orders_trend="down",
        roi_trend="up",
        spend_trend="unknown",
        competitor_change="同规格降价",
        recent_action="前两天提过投产",
        notes="主图未改",
        has_profit=False,
        has_sku_mix=False,
        has_recent_actions=True,
        has_competitor_evidence=True,
    )
    compiled = compile_structured_diagnosis(diagnosis)
    assert compiled.sample_days == 3
    assert "曝光下降" in compiled.search_text
    assert "点击率稳定" in compiled.search_text
    assert "竞品同规格降价" in compiled.search_text
```

- [ ] **Step 2: Run the test and verify RED**

```bash
uv run pytest tests/commerce_one/test_structured_input.py -q
```

Expected: import failure because `structured_input.py` does not exist.

- [ ] **Step 3: Implement the compiler**

Create:

```python
@dataclass(frozen=True)
class StructuredDiagnosisInput:
    target_id: str
    own_link_id: str
    sample_days: str
    impressions_trend: str
    ctr_trend: str
    conversion_trend: str
    orders_trend: str
    roi_trend: str
    spend_trend: str
    competitor_change: str
    recent_action: str
    notes: str
    has_profit: bool
    has_sku_mix: bool
    has_recent_actions: bool
    has_competitor_evidence: bool


@dataclass(frozen=True)
class CompiledDiagnosis:
    sample_days: int
    search_text: str
    evidence: list[EvidenceItem]
    gaps: list[GapItem]
    rule_context: RuleGuardInput
```

Implement trend normalization with `up/down/flat/unknown`, a 3-day fallback, evidence generation, gap generation, and deterministic search text.

- [ ] **Step 4: Run focused tests**

```bash
uv run pytest tests/commerce_one/test_structured_input.py -q
```

Expected: PASS.

### Task 2: Quick Diagnosis Form

**Files:**
- Modify: `tests/commerce_one/test_web_decision_cards.py`
- Modify: `src/commerce_one/web/app.py`

- [ ] **Step 1: Write the failing form test**

Assert the homepage contains:

```python
assert 'name="sample_days"' in response.text
assert 'name="impressions_trend"' in response.text
assert 'name="ctr_trend"' in response.text
assert 'name="conversion_trend"' in response.text
assert 'name="orders_trend"' in response.text
assert 'name="roi_trend"' in response.text
assert 'name="spend_trend"' in response.text
assert 'name="competitor_change"' in response.text
assert 'name="recent_action"' in response.text
```

- [ ] **Step 2: Run the form test and verify RED**

```bash
uv run pytest tests/commerce_one/test_web_decision_cards.py::test_home_page_renders_structured_diagnosis_form -q
```

Expected: FAIL because the structured controls are absent.

- [ ] **Step 3: Implement the Industrial quick diagnosis bar**

Replace the single phenomenon textarea with:

- object, link, sample days;
- six segmented trend groups;
- competitor change and recent action;
- optional notes;
- four evidence-status checkboxes.

Use native radio inputs styled as segmented controls. Keep exact field names from Task 1.

- [ ] **Step 4: Run focused form tests**

```bash
uv run pytest tests/commerce_one/test_web_decision_cards.py -q
```

Expected: PASS.

### Task 3: POST Integration

**Files:**
- Modify: `tests/commerce_one/test_web_decision_cards.py`
- Modify: `src/commerce_one/web/app.py`

- [ ] **Step 1: Write the failing POST test**

Submit structured fields and assert the generated card includes:

```python
assert "曝光下降" in home.text
assert "点击率稳定" in home.text
assert "转化率下降" in home.text
assert "竞品同规格降价" in home.text
assert "利润未知" in home.text
assert "SK-04" in home.text
```

- [ ] **Step 2: Run the POST test and verify RED**

```bash
uv run pytest tests/commerce_one/test_web_decision_cards.py::test_post_structured_diagnosis_creates_decision_card -q
```

Expected: FAIL because POST still reads only `phenomenon`.

- [ ] **Step 3: Integrate the compiler**

Parse form values into `StructuredDiagnosisInput`, call `compile_structured_diagnosis`, use:

```python
retrieved_knowledge = retrieve_knowledge(
    conn,
    query=compiled.search_text,
    limit=4,
)
```

Pass compiled evidence, gaps, sample days and rule context to `DecisionCardInput`.

- [ ] **Step 4: Run all tests**

```bash
uv run pytest tests/commerce_one -q
PYTHONPATH=src uv run python -m compileall -q src/commerce_one
git diff --check
```

Expected: all tests pass and both checks exit 0.

### Task 4: Browser Verification And Ledger

**Files:**
- Modify: `docs/commerce-one/STATUS.md`
- Modify: `docs/commerce-one-progress.md`

- [ ] **Step 1: Start a temporary verification server**

Use a temporary SQLite database and the real Obsidian knowledge root.

- [ ] **Step 2: Verify desktop and narrow layouts**

Submit the approved A-form and verify:

- the structured fields remain readable;
- the generated card contains structured evidence;
- local knowledge basis still appears;
- narrow viewport wraps fields without overlap.

- [ ] **Step 3: Update project ledger**

Record node 24, fresh test count, Browser evidence, purpose and next node.

- [ ] **Step 4: Commit**

```bash
git add src/commerce_one/judgment/structured_input.py \
  src/commerce_one/web/app.py \
  tests/commerce_one/test_structured_input.py \
  tests/commerce_one/test_web_decision_cards.py \
  docs/commerce-one/STATUS.md \
  docs/commerce-one-progress.md \
  docs/superpowers/plans/2026-06-14-structured-diagnosis-intake.md
git commit -m "Add structured diagnosis intake"
```
