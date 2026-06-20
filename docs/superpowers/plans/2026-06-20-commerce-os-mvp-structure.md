# Commerce OS MVP Structure Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the first testable Commerce OS core inside the existing Python project: canonical commerce database, metric dictionary, dashboard view model, local Agent registry, confirmation queue, and report promotion gates.

**Architecture:** Keep the current `commerce_one` Python package as the backend core. Add focused modules under `src/commerce_one/commerce_os/` and wire them into the existing SQLite helper in `src/commerce_one/core/db.py`. The UI prototype remains a static artifact for design direction; implementation starts with source-backed data contracts and testable view models.

**Tech Stack:** Python 3.12, SQLite, pytest, existing `commerce_one.core.db.connect`, no desktop shell framework yet.

---

## Scope Boundary

This plan intentionally does not build Electron/Tauri/native desktop. It creates the local core that a desktop shell can call later.

The MVP produces:

- canonical Commerce OS SQLite tables;
- CSV/import path into source imports and staging;
- metric dictionary loaded from code;
- `commerce_mart` query/view-model builder;
- dashboard entry view model matching the HTML prototype;
- local Agent registry scanner contract;
- confirmation queue for high-risk external actions;
- report candidate promotion gate.

## File Structure

Create:

- `src/commerce_one/commerce_os/__init__.py` - package boundary.
- `src/commerce_one/commerce_os/schema.py` - Commerce OS SQLite schema initializer.
- `src/commerce_one/commerce_os/metrics.py` - metric dictionary definitions and lookup helpers.
- `src/commerce_one/commerce_os/mart.py` - `commerce_mart` view model and aggregate queries.
- `src/commerce_one/commerce_os/dashboard.py` - dashboard entry cards, database catalog, chart summaries.
- `src/commerce_one/commerce_os/agents.py` - local Agent registry and PATH scanner.
- `src/commerce_one/commerce_os/confirmations.py` - confirmation action creation and approval/rejection rules.
- `src/commerce_one/commerce_os/reports.py` - candidate report and promotion gate rules.

Modify:

- `src/commerce_one/core/db.py` - call Commerce OS schema initializer from existing `initialize_schema`.
- `src/commerce_one/importers/workflow.py` - optionally record source import metadata when importing files.

Create tests:

- `tests/commerce_one/test_commerce_os_schema.py`
- `tests/commerce_one/test_commerce_os_metrics.py`
- `tests/commerce_one/test_commerce_os_mart.py`
- `tests/commerce_one/test_commerce_os_dashboard.py`
- `tests/commerce_one/test_commerce_os_agents.py`
- `tests/commerce_one/test_commerce_os_confirmations.py`
- `tests/commerce_one/test_commerce_os_reports.py`

---

### Task 1: Commerce OS Schema

**Files:**

- Create: `src/commerce_one/commerce_os/__init__.py`
- Create: `src/commerce_one/commerce_os/schema.py`
- Modify: `src/commerce_one/core/db.py`
- Test: `tests/commerce_one/test_commerce_os_schema.py`

- [ ] **Step 1: Write the failing schema test**

Create `tests/commerce_one/test_commerce_os_schema.py`:

```python
from commerce_one.core.db import connect, initialize_schema


def table_names(conn):
    rows = conn.execute(
        "select name from sqlite_master where type = 'table' order by name"
    ).fetchall()
    return {row["name"] for row in rows}


def test_initialize_schema_creates_commerce_os_tables(tmp_path):
    conn = connect(tmp_path / "commerce-os.sqlite3")

    initialize_schema(conn)

    assert {
        "commerce_stores",
        "commerce_listings",
        "commerce_skus",
        "commerce_orders",
        "commerce_refunds",
        "commerce_ads_spend",
        "commerce_sku_costs",
        "commerce_inventory",
        "commerce_competitors",
        "commerce_market_signals",
        "commerce_source_imports",
        "commerce_metric_dictionary",
        "commerce_agent_tasks",
        "commerce_confirmation_actions",
        "commerce_report_candidates",
    }.issubset(table_names(conn))
```

- [ ] **Step 2: Run the test and verify it fails**

Run:

```bash
.venv/bin/python -m pytest tests/commerce_one/test_commerce_os_schema.py -v
```

Expected: FAIL because Commerce OS tables do not exist.

- [ ] **Step 3: Create the Commerce OS package**

Create `src/commerce_one/commerce_os/__init__.py`:

```python
"""Commerce OS local-first ecommerce operating core."""
```

- [ ] **Step 4: Implement the schema initializer**

Create `src/commerce_one/commerce_os/schema.py`:

```python
import sqlite3


def initialize_commerce_os_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        create table if not exists commerce_stores (
          store_id text primary key,
          store_name text not null,
          platform text not null,
          store_group_id text not null default '',
          store_role text not null default '',
          risk_status text not null default '',
          created_at text not null default current_timestamp
        );

        create table if not exists commerce_listings (
          listing_id text primary key,
          store_id text not null references commerce_stores(store_id),
          title text not null,
          category text not null default '',
          listing_status text not null default '',
          lifecycle_stage text not null default '',
          created_at text not null default current_timestamp
        );

        create table if not exists commerce_skus (
          sku_id text primary key,
          listing_id text not null references commerce_listings(listing_id),
          sku_name text not null,
          sku_role text not null default '',
          visible_price real,
          paid_price real,
          created_at text not null default current_timestamp
        );

        create table if not exists commerce_orders (
          order_id text primary key,
          order_date text not null,
          platform text not null,
          store_id text not null,
          listing_id text not null,
          sku_id text not null,
          paid_amount real not null default 0,
          units integer not null default 0,
          source_import_id text not null default ''
        );

        create table if not exists commerce_refunds (
          refund_id text primary key,
          refund_date text not null,
          store_id text not null,
          listing_id text not null,
          sku_id text not null,
          refund_amount real not null default 0,
          source_import_id text not null default ''
        );

        create table if not exists commerce_ads_spend (
          ad_spend_id text primary key,
          spend_date text not null,
          platform text not null,
          store_id text not null,
          listing_id text not null,
          ad_plan_id text not null default '',
          ad_spend real not null default 0,
          ad_gmv real not null default 0,
          impressions integer not null default 0,
          clicks integer not null default 0,
          source_import_id text not null default ''
        );

        create table if not exists commerce_sku_costs (
          sku_id text primary key,
          cogs real not null default 0,
          packaging_cost real not null default 0,
          shipping_cost real not null default 0,
          platform_fee_rate real not null default 0,
          updated_at text not null default current_timestamp
        );

        create table if not exists commerce_inventory (
          inventory_id text primary key,
          snapshot_date text not null,
          store_id text not null,
          listing_id text not null,
          sku_id text not null,
          stock_quantity integer not null default 0,
          inventory_value real not null default 0,
          cash_days integer not null default 0
        );

        create table if not exists commerce_competitors (
          competitor_id text primary key,
          captured_at text not null,
          platform text not null,
          category text not null default '',
          keyword text not null default '',
          competitor_url text not null default '',
          visible_price real,
          sales_signal text not null default '',
          source_tier text not null default 'D'
        );

        create table if not exists commerce_market_signals (
          signal_id text primary key,
          signal_date text not null,
          platform text not null,
          category text not null default '',
          keyword text not null default '',
          signal_type text not null,
          signal_value real not null default 0,
          source_tier text not null default 'D'
        );

        create table if not exists commerce_source_imports (
          source_import_id text primary key,
          source_name text not null,
          source_kind text not null,
          source_tier text not null,
          freshness_status text not null default 'draft',
          imported_at text not null default current_timestamp,
          row_count integer not null default 0,
          caveat text not null default ''
        );

        create table if not exists commerce_metric_dictionary (
          metric_id text primary key,
          display_name text not null,
          definition text not null,
          formula text not null default '',
          grain text not null,
          missing_data_behavior text not null default ''
        );

        create table if not exists commerce_agent_tasks (
          task_id text primary key,
          agent_id text not null,
          module text not null,
          intent text not null,
          status text not null,
          output_ref text not null default '',
          requires_confirmation integer not null default 0,
          created_at text not null default current_timestamp
        );

        create table if not exists commerce_confirmation_actions (
          action_id text primary key,
          action_type text not null,
          target_platform text not null default '',
          target_entity_id text not null default '',
          proposed_by_task_id text not null default '',
          human_readable_summary text not null,
          risk_level text not null,
          status text not null,
          evidence_json text not null default '[]',
          created_at text not null default current_timestamp,
          approved_at text,
          executed_at text
        );

        create table if not exists commerce_report_candidates (
          report_id text primary key,
          title text not null,
          report_type text not null,
          artifact_ref text not null,
          promotion_status text not null,
          evidence_json text not null default '[]',
          created_at text not null default current_timestamp,
          promoted_at text
        );
        """
    )
```

- [ ] **Step 5: Wire schema into existing DB initialization**

Modify `src/commerce_one/core/db.py`:

```python
from pathlib import Path
import sqlite3
from typing import Union

from commerce_one.commerce_os.schema import initialize_commerce_os_schema
```

At the end of `initialize_schema(conn)` after the existing `conn.executescript(...)` call, add:

```python
    initialize_commerce_os_schema(conn)
```

- [ ] **Step 6: Run the schema test**

Run:

```bash
.venv/bin/python -m pytest tests/commerce_one/test_commerce_os_schema.py -v
```

Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add src/commerce_one/core/db.py src/commerce_one/commerce_os/__init__.py src/commerce_one/commerce_os/schema.py tests/commerce_one/test_commerce_os_schema.py
git commit -m "feat: add commerce os database schema"
```

---

### Task 2: Metric Dictionary

**Files:**

- Create: `src/commerce_one/commerce_os/metrics.py`
- Test: `tests/commerce_one/test_commerce_os_metrics.py`

- [ ] **Step 1: Write failing metric tests**

Create `tests/commerce_one/test_commerce_os_metrics.py`:

```python
from commerce_one.commerce_os.metrics import metric_by_id, metric_dictionary


def test_metric_dictionary_contains_finance_and_ad_metrics():
    metrics = {metric.metric_id: metric for metric in metric_dictionary()}

    assert metrics["gmv"].formula == "sum(paid_amount)"
    assert metrics["net_gmv"].formula == "gmv - refund_amount"
    assert metrics["contribution_profit"].formula == "gross_profit - ad_spend"
    assert metrics["roi"].formula == "ad_gmv / ad_spend"
    assert metrics["cash_days"].grain == "sku,listing,store"


def test_metric_lookup_fails_for_unknown_metric():
    assert metric_by_id("contribution_profit").display_name == "贡献利润"
    assert metric_by_id("unknown") is None
```

- [ ] **Step 2: Run the test and verify it fails**

Run:

```bash
.venv/bin/python -m pytest tests/commerce_one/test_commerce_os_metrics.py -v
```

Expected: FAIL because `commerce_one.commerce_os.metrics` does not exist.

- [ ] **Step 3: Implement metrics**

Create `src/commerce_one/commerce_os/metrics.py`:

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class MetricDefinition:
    metric_id: str
    display_name: str
    definition: str
    formula: str
    grain: str
    missing_data_behavior: str = ""


_METRICS = [
    MetricDefinition("gmv", "支付金额", "订单支付金额合计", "sum(paid_amount)", "store,listing,sku"),
    MetricDefinition("net_gmv", "净支付金额", "支付金额扣除退款", "gmv - refund_amount", "store,listing,sku"),
    MetricDefinition("orders", "订单数", "订单数量", "count(order_id)", "store,listing,sku"),
    MetricDefinition("units", "商品件数", "成交件数", "sum(units)", "listing,sku"),
    MetricDefinition("ad_spend", "广告费", "推广消耗合计", "sum(ad_spend)", "store,listing,ad_plan"),
    MetricDefinition("ad_gmv", "推广交易额", "广告归因成交金额", "sum(ad_gmv)", "store,listing,ad_plan"),
    MetricDefinition("roi", "投产比", "推广交易额除以广告费", "ad_gmv / ad_spend", "store,listing,ad_plan"),
    MetricDefinition("refund_amount", "退款金额", "退款金额合计", "sum(refund_amount)", "store,listing,sku"),
    MetricDefinition("gross_profit", "毛利", "净支付金额扣除商品、包装、运费和平台费", "net_gmv - cogs - packaging_cost - shipping_cost - platform_fee", "sku,listing,store", "output_gap_not_claim"),
    MetricDefinition("gross_margin", "毛利率", "毛利除以支付金额", "gross_profit / gmv", "sku,listing,store", "output_gap_not_claim"),
    MetricDefinition("contribution_profit", "贡献利润", "毛利扣除广告费", "gross_profit - ad_spend", "sku,listing,store", "output_gap_not_claim"),
    MetricDefinition("break_even_roi", "保本投产", "1 除以毛利率", "1 / gross_margin", "sku,listing", "output_gap_not_claim"),
    MetricDefinition("inventory_value", "库存价值", "当前库存占用金额", "sum(inventory_value)", "sku,listing,store"),
    MetricDefinition("cash_days", "现金占用天数", "库存与回款形成的现金占用天数", "max(cash_days)", "sku,listing,store"),
    MetricDefinition("opportunity_score", "机会评分", "市场信号、利润、证据和现金压力综合评分", "weighted_score", "opportunity"),
]


def metric_dictionary() -> list[MetricDefinition]:
    return list(_METRICS)


def metric_by_id(metric_id: str) -> MetricDefinition | None:
    return next((metric for metric in _METRICS if metric.metric_id == metric_id), None)
```

- [ ] **Step 4: Run the tests**

Run:

```bash
.venv/bin/python -m pytest tests/commerce_one/test_commerce_os_metrics.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/commerce_one/commerce_os/metrics.py tests/commerce_one/test_commerce_os_metrics.py
git commit -m "feat: add commerce os metric dictionary"
```

---

### Task 3: Commerce Mart Aggregates

**Files:**

- Create: `src/commerce_one/commerce_os/mart.py`
- Test: `tests/commerce_one/test_commerce_os_mart.py`

- [ ] **Step 1: Write failing mart test**

Create `tests/commerce_one/test_commerce_os_mart.py`:

```python
from commerce_one.core.db import connect, initialize_schema
from commerce_one.commerce_os.mart import build_commerce_mart_rows


def seed(conn):
    conn.execute("insert into commerce_stores (store_id, store_name, platform) values ('s1', '测试店', 'pdd')")
    conn.execute("insert into commerce_listings (listing_id, store_id, title, category) values ('l1', 's1', '反光贴', '骑行')")
    conn.execute("insert into commerce_skus (sku_id, listing_id, sku_name, paid_price) values ('sku1', 'l1', '3件套', 19.9)")
    conn.execute("insert into commerce_orders (order_id, order_date, platform, store_id, listing_id, sku_id, paid_amount, units) values ('o1', '2026-06-20', 'pdd', 's1', 'l1', 'sku1', 100, 5)")
    conn.execute("insert into commerce_refunds (refund_id, refund_date, store_id, listing_id, sku_id, refund_amount) values ('r1', '2026-06-20', 's1', 'l1', 'sku1', 10)")
    conn.execute("insert into commerce_ads_spend (ad_spend_id, spend_date, platform, store_id, listing_id, ad_spend, ad_gmv) values ('a1', '2026-06-20', 'pdd', 's1', 'l1', 20, 80)")
    conn.execute("insert into commerce_sku_costs (sku_id, cogs, packaging_cost, shipping_cost, platform_fee_rate) values ('sku1', 30, 5, 8, 0.02)")
    conn.execute("insert into commerce_inventory (inventory_id, snapshot_date, store_id, listing_id, sku_id, inventory_value, cash_days) values ('i1', '2026-06-20', 's1', 'l1', 'sku1', 300, 18)")
    conn.commit()


def test_build_commerce_mart_rows_calculates_profit_and_cash(tmp_path):
    conn = connect(tmp_path / "commerce-os.sqlite3")
    initialize_schema(conn)
    seed(conn)

    rows = build_commerce_mart_rows(conn)

    assert len(rows) == 1
    row = rows[0]
    assert row["platform"] == "pdd"
    assert row["listing_id"] == "l1"
    assert row["gmv"] == 100
    assert row["net_gmv"] == 90
    assert row["ad_spend"] == 20
    assert row["gross_profit"] == 45
    assert row["contribution_profit"] == 25
    assert row["cash_days"] == 18
```

- [ ] **Step 2: Run the test and verify it fails**

Run:

```bash
.venv/bin/python -m pytest tests/commerce_one/test_commerce_os_mart.py -v
```

Expected: FAIL because `commerce_one.commerce_os.mart` does not exist.

- [ ] **Step 3: Implement mart rows**

Create `src/commerce_one/commerce_os/mart.py`:

```python
import sqlite3
from typing import Any


def build_commerce_mart_rows(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        with order_rollup as (
          select
            order_date as date,
            platform,
            store_id,
            listing_id,
            sku_id,
            sum(paid_amount) as gmv,
            sum(units) as units,
            count(order_id) as orders
          from commerce_orders
          group by order_date, platform, store_id, listing_id, sku_id
        ),
        refund_rollup as (
          select
            refund_date as date,
            store_id,
            listing_id,
            sku_id,
            sum(refund_amount) as refund_amount
          from commerce_refunds
          group by refund_date, store_id, listing_id, sku_id
        ),
        ad_rollup as (
          select
            spend_date as date,
            platform,
            store_id,
            listing_id,
            sum(ad_spend) as ad_spend,
            sum(ad_gmv) as ad_gmv
          from commerce_ads_spend
          group by spend_date, platform, store_id, listing_id
        ),
        inventory_latest as (
          select
            store_id,
            listing_id,
            sku_id,
            max(inventory_value) as inventory_value,
            max(cash_days) as cash_days
          from commerce_inventory
          group by store_id, listing_id, sku_id
        )
        select
          o.date,
          o.platform,
          o.store_id,
          o.listing_id,
          o.sku_id,
          l.category,
          o.gmv,
          coalesce(r.refund_amount, 0) as refund_amount,
          o.gmv - coalesce(r.refund_amount, 0) as net_gmv,
          o.orders,
          o.units,
          coalesce(a.ad_spend, 0) as ad_spend,
          coalesce(a.ad_gmv, 0) as ad_gmv,
          coalesce(c.cogs, 0) as cogs,
          coalesce(c.packaging_cost, 0) as packaging_cost,
          coalesce(c.shipping_cost, 0) as shipping_cost,
          round(o.gmv * coalesce(c.platform_fee_rate, 0), 2) as platform_fee,
          (o.gmv - coalesce(r.refund_amount, 0) - coalesce(c.cogs, 0) - coalesce(c.packaging_cost, 0) - coalesce(c.shipping_cost, 0) - round(o.gmv * coalesce(c.platform_fee_rate, 0), 2)) as gross_profit,
          (o.gmv - coalesce(r.refund_amount, 0) - coalesce(c.cogs, 0) - coalesce(c.packaging_cost, 0) - coalesce(c.shipping_cost, 0) - round(o.gmv * coalesce(c.platform_fee_rate, 0), 2) - coalesce(a.ad_spend, 0)) as contribution_profit,
          coalesce(i.inventory_value, 0) as inventory_value,
          coalesce(i.cash_days, 0) as cash_days
        from order_rollup o
        join commerce_listings l on l.listing_id = o.listing_id
        left join refund_rollup r
          on r.date = o.date and r.store_id = o.store_id and r.listing_id = o.listing_id and r.sku_id = o.sku_id
        left join ad_rollup a
          on a.date = o.date and a.store_id = o.store_id and a.listing_id = o.listing_id
        left join commerce_sku_costs c on c.sku_id = o.sku_id
        left join inventory_latest i
          on i.store_id = o.store_id and i.listing_id = o.listing_id and i.sku_id = o.sku_id
        order by o.date, o.platform, o.store_id, o.listing_id, o.sku_id
        """
    ).fetchall()
    return [dict(row) for row in rows]
```

- [ ] **Step 4: Run the mart test**

Run:

```bash
.venv/bin/python -m pytest tests/commerce_one/test_commerce_os_mart.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/commerce_one/commerce_os/mart.py tests/commerce_one/test_commerce_os_mart.py
git commit -m "feat: add commerce os mart aggregates"
```

---

### Task 4: Dashboard Analysis Entry View Model

**Files:**

- Create: `src/commerce_one/commerce_os/dashboard.py`
- Test: `tests/commerce_one/test_commerce_os_dashboard.py`

- [ ] **Step 1: Write failing dashboard test**

Create `tests/commerce_one/test_commerce_os_dashboard.py`:

```python
from commerce_one.commerce_os.dashboard import build_dashboard_entry


def test_dashboard_entry_exposes_analysis_database_and_metric_dictionary():
    entry = build_dashboard_entry()

    assert [card["id"] for card in entry["dashboard_cards"]] == [
        "operating_overview",
        "opportunity_analysis",
        "competitor_monitoring",
        "finance_reconciliation",
    ]
    assert "orders" in entry["database_tables"]
    assert "ads_spend" in entry["database_tables"]
    assert "commerce_mart" in entry["database_tables"]
    assert "contribution_profit" in entry["metric_ids"]
    assert entry["source_states"] == ["live", "draft", "pull", "blocked"]
```

- [ ] **Step 2: Run the test and verify it fails**

Run:

```bash
.venv/bin/python -m pytest tests/commerce_one/test_commerce_os_dashboard.py -v
```

Expected: FAIL because dashboard module does not exist.

- [ ] **Step 3: Implement the dashboard view model**

Create `src/commerce_one/commerce_os/dashboard.py`:

```python
from commerce_one.commerce_os.metrics import metric_dictionary


def build_dashboard_entry() -> dict[str, object]:
    return {
        "dashboard_cards": [
            {
                "id": "operating_overview",
                "label": "经营总览看板",
                "description": "收入、广告费、利润、现金流、库存价值",
            },
            {
                "id": "opportunity_analysis",
                "label": "选品机会分析",
                "description": "市场信号、竞品密度、贡献利润、现金压力",
            },
            {
                "id": "competitor_monitoring",
                "label": "竞品监控面板",
                "description": "价格带、主图变化、活动节奏、评论风险",
            },
            {
                "id": "finance_reconciliation",
                "label": "财务对账面板",
                "description": "平台收入、退款、广告费、库存现金、差异归因",
            },
        ],
        "database_tables": [
            "stores",
            "listings",
            "skus",
            "orders",
            "refunds",
            "ads_spend",
            "sku_costs",
            "inventory",
            "competitors",
            "market_signals",
            "source_imports",
            "commerce_mart",
        ],
        "metric_ids": [metric.metric_id for metric in metric_dictionary()],
        "source_states": ["live", "draft", "pull", "blocked"],
        "default_filters": [
            "date_window",
            "platform",
            "store",
            "listing",
            "sku",
            "category",
            "source_freshness",
            "evidence_status",
        ],
    }
```

- [ ] **Step 4: Run the dashboard test**

Run:

```bash
.venv/bin/python -m pytest tests/commerce_one/test_commerce_os_dashboard.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/commerce_one/commerce_os/dashboard.py tests/commerce_one/test_commerce_os_dashboard.py
git commit -m "feat: add dashboard analysis entry model"
```

---

### Task 5: Local Agent Registry

**Files:**

- Create: `src/commerce_one/commerce_os/agents.py`
- Test: `tests/commerce_one/test_commerce_os_agents.py`

- [ ] **Step 1: Write failing agent registry tests**

Create `tests/commerce_one/test_commerce_os_agents.py`:

```python
from commerce_one.commerce_os.agents import AgentCandidate, detect_agents


def test_detect_agents_finds_known_executables_from_path(tmp_path):
    codex = tmp_path / "codex"
    codex.write_text("#!/bin/sh\nprintf 'codex-cli 0.142.0\\n'\n", encoding="utf-8")
    codex.chmod(0o755)

    agents = detect_agents(path_env=str(tmp_path))

    assert agents == [
        AgentCandidate(
            agent_id="codex",
            display_name="Codex CLI",
            executable_path=str(codex),
            detected_status="installed",
        )
    ]


def test_detect_agents_does_not_include_hermes_by_default(tmp_path):
    hermes = tmp_path / "hermes"
    hermes.write_text("#!/bin/sh\nprintf 'Hermes Agent\\n'\n", encoding="utf-8")
    hermes.chmod(0o755)

    assert detect_agents(path_env=str(tmp_path)) == []
```

- [ ] **Step 2: Run the test and verify it fails**

Run:

```bash
.venv/bin/python -m pytest tests/commerce_one/test_commerce_os_agents.py -v
```

Expected: FAIL because `commerce_one.commerce_os.agents` does not exist.

- [ ] **Step 3: Implement agent detection**

Create `src/commerce_one/commerce_os/agents.py`:

```python
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AgentCandidate:
    agent_id: str
    display_name: str
    executable_path: str
    detected_status: str


_DEFAULT_EXECUTABLES = {
    "codex": ("codex", "Codex CLI"),
    "claude": ("claude", "Claude Code"),
    "opencode": ("opencode", "OpenCode"),
    "gemini": ("gemini", "Gemini CLI"),
    "qwen": ("qwen", "Qwen Code"),
}


def detect_agents(*, path_env: str) -> list[AgentCandidate]:
    found: list[AgentCandidate] = []
    seen: set[str] = set()
    for directory in [Path(part) for part in path_env.split(":") if part]:
        for executable, (agent_id, display_name) in _DEFAULT_EXECUTABLES.items():
            candidate = directory / executable
            if agent_id in seen or not candidate.exists() or not candidate.is_file():
                continue
            if not _is_executable(candidate):
                continue
            found.append(
                AgentCandidate(
                    agent_id=agent_id,
                    display_name=display_name,
                    executable_path=str(candidate),
                    detected_status="installed",
                )
            )
            seen.add(agent_id)
    return found


def _is_executable(path: Path) -> bool:
    return bool(path.stat().st_mode & 0o111)
```

- [ ] **Step 4: Run the agent tests**

Run:

```bash
.venv/bin/python -m pytest tests/commerce_one/test_commerce_os_agents.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/commerce_one/commerce_os/agents.py tests/commerce_one/test_commerce_os_agents.py
git commit -m "feat: add local agent registry scanner"
```

---

### Task 6: Confirmation Queue

**Files:**

- Create: `src/commerce_one/commerce_os/confirmations.py`
- Test: `tests/commerce_one/test_commerce_os_confirmations.py`

- [ ] **Step 1: Write failing confirmation tests**

Create `tests/commerce_one/test_commerce_os_confirmations.py`:

```python
import pytest

from commerce_one.commerce_os.confirmations import (
    HIGH_RISK_ACTIONS,
    ConfirmationAction,
    approve_action,
    create_confirmation_action,
    execute_action,
)


def test_high_risk_actions_include_external_writes():
    assert {"publish_listing", "change_price", "change_ad_budget", "pay_supplier"}.issubset(HIGH_RISK_ACTIONS)


def test_high_risk_action_starts_pending_review():
    action = create_confirmation_action(
        action_id="a1",
        action_type="change_price",
        target_platform="pdd",
        target_entity_id="listing-1",
        summary="测试链接建议降价 3 元",
        risk_level="medium",
    )

    assert action.status == "pending_review"


def test_execute_requires_approval():
    action = ConfirmationAction(
        action_id="a1",
        action_type="change_price",
        target_platform="pdd",
        target_entity_id="listing-1",
        summary="测试链接建议降价 3 元",
        risk_level="medium",
        status="pending_review",
    )

    with pytest.raises(ValueError, match="must be approved"):
        execute_action(action)

    approved = approve_action(action)
    executed = execute_action(approved)
    assert executed.status == "executed"
```

- [ ] **Step 2: Run the test and verify it fails**

Run:

```bash
.venv/bin/python -m pytest tests/commerce_one/test_commerce_os_confirmations.py -v
```

Expected: FAIL because confirmation module does not exist.

- [ ] **Step 3: Implement confirmation rules**

Create `src/commerce_one/commerce_os/confirmations.py`:

```python
from dataclasses import dataclass, replace


HIGH_RISK_ACTIONS = {
    "publish_listing",
    "edit_listing",
    "change_price",
    "change_ad_budget",
    "launch_ad_campaign",
    "pause_ad_campaign",
    "place_supplier_order",
    "pay_supplier",
    "promote_case",
    "connect_external_account",
    "export_sensitive_report",
}


@dataclass(frozen=True)
class ConfirmationAction:
    action_id: str
    action_type: str
    target_platform: str
    target_entity_id: str
    summary: str
    risk_level: str
    status: str


def create_confirmation_action(
    *,
    action_id: str,
    action_type: str,
    target_platform: str,
    target_entity_id: str,
    summary: str,
    risk_level: str,
) -> ConfirmationAction:
    status = "pending_review" if action_type in HIGH_RISK_ACTIONS else "draft"
    return ConfirmationAction(
        action_id=action_id,
        action_type=action_type,
        target_platform=target_platform,
        target_entity_id=target_entity_id,
        summary=summary,
        risk_level=risk_level,
        status=status,
    )


def approve_action(action: ConfirmationAction) -> ConfirmationAction:
    if action.status not in {"pending_review", "draft"}:
        raise ValueError(f"cannot approve action with status {action.status}")
    return replace(action, status="approved")


def execute_action(action: ConfirmationAction) -> ConfirmationAction:
    if action.action_type in HIGH_RISK_ACTIONS and action.status != "approved":
        raise ValueError("high-risk action must be approved before execution")
    return replace(action, status="executed")
```

- [ ] **Step 4: Run confirmation tests**

Run:

```bash
.venv/bin/python -m pytest tests/commerce_one/test_commerce_os_confirmations.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/commerce_one/commerce_os/confirmations.py tests/commerce_one/test_commerce_os_confirmations.py
git commit -m "feat: add confirmation queue rules"
```

---

### Task 7: Report Candidate Promotion Gate

**Files:**

- Create: `src/commerce_one/commerce_os/reports.py`
- Test: `tests/commerce_one/test_commerce_os_reports.py`

- [ ] **Step 1: Write failing report promotion tests**

Create `tests/commerce_one/test_commerce_os_reports.py`:

```python
import pytest

from commerce_one.commerce_os.reports import ReportCandidate, promote_report


def test_report_candidate_cannot_promote_without_confirmation():
    candidate = ReportCandidate(
        report_id="r1",
        title="今日经营日报",
        artifact_ref="reports/r1.md",
        promotion_status="candidate",
        evidence_refs=["source-1"],
    )

    with pytest.raises(ValueError, match="requires explicit confirmation"):
        promote_report(candidate, confirmed=False)


def test_report_candidate_promotes_with_confirmation_and_evidence():
    candidate = ReportCandidate(
        report_id="r1",
        title="今日经营日报",
        artifact_ref="reports/r1.md",
        promotion_status="candidate",
        evidence_refs=["source-1"],
    )

    promoted = promote_report(candidate, confirmed=True)

    assert promoted.promotion_status == "promoted"
```

- [ ] **Step 2: Run the test and verify it fails**

Run:

```bash
.venv/bin/python -m pytest tests/commerce_one/test_commerce_os_reports.py -v
```

Expected: FAIL because reports module does not exist.

- [ ] **Step 3: Implement report promotion gate**

Create `src/commerce_one/commerce_os/reports.py`:

```python
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class ReportCandidate:
    report_id: str
    title: str
    artifact_ref: str
    promotion_status: str
    evidence_refs: list[str]


def promote_report(candidate: ReportCandidate, *, confirmed: bool) -> ReportCandidate:
    if not confirmed:
        raise ValueError("report promotion requires explicit confirmation")
    if not candidate.evidence_refs:
        raise ValueError("report promotion requires at least one evidence reference")
    if candidate.promotion_status != "candidate":
        raise ValueError(f"cannot promote report with status {candidate.promotion_status}")
    return replace(candidate, promotion_status="promoted")
```

- [ ] **Step 4: Run report tests**

Run:

```bash
.venv/bin/python -m pytest tests/commerce_one/test_commerce_os_reports.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/commerce_one/commerce_os/reports.py tests/commerce_one/test_commerce_os_reports.py
git commit -m "feat: add report promotion gate"
```

---

### Task 8: Integration Smoke Test

**Files:**

- Create: `tests/commerce_one/test_commerce_os_mvp_smoke.py`
- Modify: only files needed to fix integration failures.

- [ ] **Step 1: Write the smoke test**

Create `tests/commerce_one/test_commerce_os_mvp_smoke.py`:

```python
from commerce_one.core.db import connect, initialize_schema
from commerce_one.commerce_os.agents import detect_agents
from commerce_one.commerce_os.dashboard import build_dashboard_entry
from commerce_one.commerce_os.mart import build_commerce_mart_rows
from commerce_one.commerce_os.metrics import metric_by_id


def test_commerce_os_mvp_surfaces_are_importable_and_coherent(tmp_path):
    conn = connect(tmp_path / "commerce-os.sqlite3")
    initialize_schema(conn)

    entry = build_dashboard_entry()

    assert metric_by_id("contribution_profit") is not None
    assert "commerce_mart" in entry["database_tables"]
    assert build_commerce_mart_rows(conn) == []
    assert detect_agents(path_env="") == []
```

- [ ] **Step 2: Run the smoke test**

Run:

```bash
.venv/bin/python -m pytest tests/commerce_one/test_commerce_os_mvp_smoke.py -v
```

Expected: PASS.

- [ ] **Step 3: Run the focused Commerce OS suite**

Run:

```bash
.venv/bin/python -m pytest \
  tests/commerce_one/test_commerce_os_schema.py \
  tests/commerce_one/test_commerce_os_metrics.py \
  tests/commerce_one/test_commerce_os_mart.py \
  tests/commerce_one/test_commerce_os_dashboard.py \
  tests/commerce_one/test_commerce_os_agents.py \
  tests/commerce_one/test_commerce_os_confirmations.py \
  tests/commerce_one/test_commerce_os_reports.py \
  tests/commerce_one/test_commerce_os_mvp_smoke.py \
  -v
```

Expected: PASS.

- [ ] **Step 4: Run existing relevant tests**

Run:

```bash
.venv/bin/python -m pytest \
  tests/commerce_one/test_import_workflow.py \
  tests/commerce_one/test_field_mapping.py \
  tests/commerce_one/test_case_unit_archive.py \
  -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add tests/commerce_one/test_commerce_os_mvp_smoke.py
git commit -m "test: add commerce os mvp smoke coverage"
```

---

## Self-Review

Spec coverage:

- Product modules: covered by dashboard entry and future shell boundary.
- Local database: covered by schema and mart tasks.
- Metric dictionary: covered by Task 2.
- Dashboard visual analysis entry: covered by Task 4.
- Agent Registry: covered by Task 5.
- Confirmation boundary: covered by Task 6.
- Report/case promotion gate: covered by Task 7.
- Source/evidence model: partially covered by source imports and report evidence refs. Full source evidence objects should be a follow-up plan.
- Visual Studio: not implemented in MVP core. It depends on product and competitor context and should be a follow-up plan.
- Desktop shell: intentionally out of scope for this first implementation plan.

Placeholder scan:

- No unresolved placeholder markers.
- No generic “add tests” without test code.
- All new functions referenced by tests are defined in implementation steps.

Type consistency:

- `MetricDefinition`, `AgentCandidate`, `ConfirmationAction`, and `ReportCandidate` names are consistent across tests and implementation.
- `commerce_mart` is represented as a Python aggregate function first, not a persisted SQL view, to keep the MVP simple and testable.
