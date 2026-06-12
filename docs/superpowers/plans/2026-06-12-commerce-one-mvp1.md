# commerce-one MVP-1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the first local, testable `commerce_one` slice: SQLite schema bootstrap, task/run/event audit spine, CSV staging import, and paper consumables price normalization.

**Architecture:** Implement `commerce_one` as a separate Python package so it does not pollute the existing DouK downloader modules. The first slice uses only the Python standard library and SQLite. Tests drive public behavior through small services: schema bootstrap, executor run audit, CSV parser, and paper price metrics.

**Tech Stack:** Python 3.12, `sqlite3`, `csv`, `dataclasses`, `pytest`.

---

## File Structure

- Create `commerce_one/__init__.py`: package marker and version.
- Create `commerce_one/core/__init__.py`: core package marker.
- Create `commerce_one/core/db.py`: SQLite connection helper and schema bootstrap.
- Create `commerce_one/core/executor.py`: task/run/event audit spine.
- Create `commerce_one/importers/__init__.py`: importers package marker.
- Create `commerce_one/importers/delimited.py`: CSV/TSV parser and staging importer.
- Create `commerce_one/category_plugins/__init__.py`: plugin package marker.
- Create `commerce_one/category_plugins/paper_consumables.py`: paper spec parsing and price metrics.
- Create `tests/commerce_one/test_db.py`: schema bootstrap tests.
- Create `tests/commerce_one/test_executor.py`: task/run/event tests.
- Create `tests/commerce_one/test_delimited_importer.py`: local CSV staging tests.
- Create `tests/commerce_one/test_paper_consumables.py`: `42克` and price metric tests.

## Task 1: SQLite Schema Bootstrap

**Files:**
- Create: `commerce_one/core/db.py`
- Test: `tests/commerce_one/test_db.py`

- [ ] **Step 1: Write failing schema test**

```python
from commerce_one.core.db import connect, initialize_schema


def test_initialize_schema_creates_core_tables(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"

    with connect(db_path) as conn:
        initialize_schema(conn)
        rows = conn.execute(
            "select name from sqlite_master where type = 'table'"
        ).fetchall()

    table_names = {row["name"] for row in rows}
    assert {"tasks", "runs", "events", "raw_assets", "staging_rows"} <= table_names
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest tests/commerce_one/test_db.py -q`

Expected: FAIL because `commerce_one.core.db` does not exist.

- [ ] **Step 3: Implement minimal schema bootstrap**

Create `connect(path)` returning a row-factory SQLite connection. Create `initialize_schema(conn)` with tables: `tasks`, `runs`, `events`, `raw_assets`, `staging_rows`.

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest tests/commerce_one/test_db.py -q`

Expected: PASS.

## Task 2: Task / Run / Event Spine

**Files:**
- Create: `commerce_one/core/executor.py`
- Test: `tests/commerce_one/test_executor.py`

- [ ] **Step 1: Write failing executor test**

```python
from commerce_one.core.db import connect, initialize_schema
from commerce_one.core.executor import TaskExecutor


def test_executor_records_successful_run_and_events(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    with connect(db_path) as conn:
        initialize_schema(conn)
        executor = TaskExecutor(conn)
        task_id = executor.create_task("fixture_import", {"file": "sample.csv"})

        run_id = executor.run_task(task_id, lambda run: {"rows": 3})

        run = conn.execute("select * from runs where id = ?", (run_id,)).fetchone()
        events = conn.execute(
            "select type from events where ref_kind = 'run' and ref_id = ? order by id",
            (run_id,),
        ).fetchall()

    assert run["status"] == "succeeded"
    assert run["result_summary_json"] == '{"rows":3}'
    assert [event["type"] for event in events] == ["run.started", "run.succeeded"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest tests/commerce_one/test_executor.py -q`

Expected: FAIL because `TaskExecutor` does not exist.

- [ ] **Step 3: Implement minimal executor**

Implement `create_task`, `emit_event`, and `run_task`. `run_task` creates a run, emits started/succeeded/failed events, stores compact JSON result summaries, and commits changes.

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest tests/commerce_one/test_executor.py -q`

Expected: PASS.

## Task 3: Local CSV/TSV Staging Import

**Files:**
- Create: `commerce_one/importers/delimited.py`
- Test: `tests/commerce_one/test_delimited_importer.py`

- [ ] **Step 1: Write failing importer test**

```python
from commerce_one.core.db import connect, initialize_schema
from commerce_one.importers.delimited import import_delimited_text


def test_import_delimited_text_stages_rows_and_headers(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    text = "商品标题,价格,销量\\n烧烤纸 42克 500张,12.8,100+\\n"

    with connect(db_path) as conn:
        initialize_schema(conn)
        result = import_delimited_text(
            conn,
            source_name="sample.csv",
            text=text,
            data_kind="market",
        )
        staged = conn.execute("select * from staging_rows").fetchall()

    assert result.headers == ["商品标题", "价格", "销量"]
    assert result.row_count == 1
    assert staged[0]["row_json"] == '{"商品标题":"烧烤纸 42克 500张","价格":"12.8","销量":"100+"}'
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest tests/commerce_one/test_delimited_importer.py -q`

Expected: FAIL because importer does not exist.

- [ ] **Step 3: Implement minimal importer**

Use `csv.DictReader`, auto-detect comma vs tab, insert each data row into `staging_rows`, and return an `ImportResult(headers, row_count, data_kind)`.

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest tests/commerce_one/test_delimited_importer.py -q`

Expected: PASS.

## Task 4: Paper Consumables Price Metrics

**Files:**
- Create: `commerce_one/category_plugins/paper_consumables.py`
- Test: `tests/commerce_one/test_paper_consumables.py`

- [ ] **Step 1: Write failing plugin tests**

```python
from commerce_one.category_plugins.paper_consumables import (
    compute_price_metrics,
    parse_paper_spec,
)


def test_parse_paper_spec_treats_42_grams_as_gsm_by_default():
    spec = parse_paper_spec("烧烤纸 42克 30x20cm 500张")

    assert spec.gsm == 42
    assert spec.sheet_weight_g is None
    assert spec.width_cm == 30
    assert spec.height_cm == 20
    assert spec.sheets_count == 500


def test_compute_price_metrics_uses_area_and_theoretical_weight():
    spec = parse_paper_spec("烧烤纸 42克 30x20cm 500张")

    metrics = compute_price_metrics(spec, price=12.6)

    assert metrics["unit_price_per_sheet"] == 0.0252
    assert metrics["price_per_100_sheets"] == 2.52
    assert metrics["total_area_m2"] == 30.0
    assert metrics["price_per_m2"] == 0.42
    assert metrics["estimated_total_weight_g"] == 1260.0
    assert metrics["price_per_kg"] == 10.0
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest tests/commerce_one/test_paper_consumables.py -q`

Expected: FAIL because plugin does not exist.

- [ ] **Step 3: Implement minimal parser and metrics**

Parse `42克`, `30x20cm`, and `500张`. Treat `42克` as gsm unless the title contains `单张42克` or `一张42克`. Compute only metrics whose required fields exist.

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest tests/commerce_one/test_paper_consumables.py -q`

Expected: PASS.

## Task 5: Verification

**Files:**
- No new files.

- [ ] **Step 1: Run focused test suite**

Run: `python3 -m pytest tests/commerce_one -q`

Expected: all `commerce_one` tests pass.

- [ ] **Step 2: Inspect git status**

Run: `git status --short`

Expected: only `commerce_one/`, `tests/commerce_one/`, and this plan are changed, plus the pre-existing untracked `pdd_knowledge_pipeline/`.

## Self-Review

Spec coverage: This plan covers MVP-1 foundations: local package, SQLite schema, task/run/event audit spine, local data staging, and paper price normalization. It intentionally excludes Playwright, AI calls, full dashboard binding, and backend CSV joins; those belong to later MVP tasks.

Placeholder scan: No placeholder instructions remain.

Type consistency: Public functions referenced by tests are defined in the corresponding implementation tasks.
