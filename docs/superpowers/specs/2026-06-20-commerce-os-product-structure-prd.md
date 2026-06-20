# Commerce OS 产品结构 PRD

日期：2026-06-20
状态：Draft
关联原型：Open Design 项目 `c865893c-d2bc-4d92-96ae-5e185adab3c2` 的 `commerce-os-dashboard.html`

## Problem Statement

单人高频电商经营者现在的问题不是缺少单点工具，而是经营工作被拆散在平台后台、表格、竞品截图、广告报表、供应链记录、视觉素材、Agent 对话和财务账本之间。

这会导致四个核心问题：

- 选品判断和真实利润脱节，只看热度或销量代理信号，忽略成本、退款、广告和现金占用。
- 运营动作和确认边界混乱，Agent 可以给建议，但不能让系统自动上架、改价、投放或支付。
- 多平台经营缺少统一数据口径，淘宝/天猫、抖音、京东、拼多多、Amazon、Temu、Shopee、TikTok Shop 等平台字段各不相同。
- 原型、分析、报告、案例和知识库之间没有稳定转化路径，容易把未确认草稿误当成正式结论。

## Solution

建设一个本地优先的桌面应用：**Commerce OS 全域电商经营工作台**。

它不是某个平台的插件，而是一个本地经营 OS。平台只是 Adapter，所有平台数据先进入统一数据层，再进入 Dashboard、Agent、报告、案例库和确认队列。

首页为“今日工作 / 经营驾驶舱”，默认展示三条闭环：

- 选品闭环：市场雷达 / 选品评分 / 竞品洞察 / 商品方案 / 上架包
- 运营闭环：店铺同步 / 经营诊断 / 动作方案 / 人工确认 / 监控复盘
- 财务闭环：平台对账 / 成本分摊 / 利润核算 / 库存现金 / 预算预测

关键产品原则：

- 内部分析、分类、草稿、归因、报告可自动执行。
- 上架、改价、投放、预算、支付、正式归档必须人工确认。
- 演示数据、候选判断、未确认报告不能进入正式案例库。
- 所有经营判断必须能追溯数据来源、口径、时间窗口和影响范围。

## User Stories

1. As a solo ecommerce operator, I want one desktop dashboard for today's work, so that I can decide what to do without opening ten tools.
2. As a solo ecommerce operator, I want all platforms treated as adapters, so that I can compare Taobao, Douyin, JD, PDD, Amazon, Temu, Shopee, and TikTok Shop under one model.
3. As a solo ecommerce operator, I want a market radar view, so that I can detect rising categories, keywords, price bands, and campaign changes.
4. As a solo ecommerce operator, I want an opportunity scoring pipeline, so that I can rank product ideas by market signal, margin, evidence, and cash pressure.
5. As a solo ecommerce operator, I want competitor intelligence linked to each opportunity, so that I can see price, image, review, activity, and selling-point gaps before sampling.
6. As a solo ecommerce operator, I want product center records for supply chain, cost, SKU, and pricing, so that product decisions are not separated from actual economics.
7. As a solo ecommerce operator, I want visual studio briefs generated from product and competitor data, so that main images, detail pages, and listing drafts follow evidence.
8. As a solo ecommerce operator, I want ad and operation diagnostics, so that low ROI, budget pressure, conversion issues, and experiment results are visible together.
9. As a solo ecommerce operator, I want a finance center that reconciles revenue, fees, ads, refunds, inventory, and cash flow, so that I know whether a product is actually worth operating.
10. As a solo ecommerce operator, I want SKU, listing, store, and platform profit rollups, so that I can locate the real source of profit or loss.
11. As a solo ecommerce operator, I want a dashboard analysis entry, so that I can open visual analysis directly from the operating cockpit.
12. As a solo ecommerce operator, I want a local database catalog, so that I know which tables feed the current dashboard.
13. As a solo ecommerce operator, I want a metric dictionary, so that GMV, net GMV, contribution profit, cash days, ACOS, ROI, and refund rate have stable meanings.
14. As a solo ecommerce operator, I want a SQL/table exploration entry, so that I can inspect the data behind a dashboard without leaving the app.
15. As a solo ecommerce operator, I want source freshness displayed, so that I know whether a dashboard is live, imported, stale, draft, or blocked.
16. As a solo ecommerce operator, I want empty states that tell me how to connect data, so that missing adapters do not look like zero performance.
17. As a solo ecommerce operator, I want error states that explain source, impact, and next step, so that failed syncs can be recovered.
18. As a solo ecommerce operator, I want a local Agent registry, so that I can see Codex, Claude Code, OpenCode, and other agents with version, status, model, and permissions.
19. As a solo ecommerce operator, I want Agent tasks queued locally, so that long-running scans and reports are visible and cancellable.
20. As a solo ecommerce operator, I want Agent output marked as candidate until confirmed, so that draft analysis does not become formal knowledge by accident.
21. As a solo ecommerce operator, I want high-risk actions locked behind confirmation, so that the system cannot automatically spend money or change live listings.
22. As a solo ecommerce operator, I want the confirmation queue to show impact and evidence, so that I know why I am approving or rejecting an action.
23. As a solo ecommerce operator, I want report and case library candidates, so that useful decisions can be archived after review.
24. As a solo ecommerce operator, I want confirmed cases separated from draft outputs, so that the knowledge base stays reliable.
25. As a solo ecommerce operator, I want local-first storage, so that my reports, files, bills, screenshots, and analysis artifacts remain under my control.
26. As a solo ecommerce operator, I want BYOK or local CLI execution modes, so that I can choose cost, privacy, and model capabilities.
27. As a solo ecommerce operator, I want platform adapters isolated from core contracts, so that one platform's field names do not corrupt the product model.
28. As a solo ecommerce operator, I want cash pressure connected to product opportunities, so that I do not select products that look profitable but lock too much inventory cash.
29. As a solo ecommerce operator, I want operations and finance connected, so that ad budget changes are evaluated against profit and cash, not only ROI.
30. As a solo ecommerce operator, I want visual analysis and database entry in the same cockpit, so that dashboard exploration can lead directly to product, operation, and finance actions.

## Implementation Decisions

### 1. Application Shell

Build as a local desktop application, macOS first and Windows-compatible later.

Required shell surfaces:

- Left module navigation with all 11 primary modules visible.
- Top command bar for global search across products, platforms, agents, reports, dashboards, and data sources.
- Main workbench for today’s operating cockpit.
- Right context rail for Agent, finance, source, and evidence status.
- Confirmation queue for external actions.

The shell must support both:

- local agent execution through discovered CLI tools;
- external API/BYOK execution where local CLI is unavailable or intentionally disabled.

### 2. Primary Modules

The module list is fixed for the first product structure:

1. Today Work
2. Market Radar
3. Opportunity Center
4. Competitor Intelligence and Market Monitoring
5. Product Center
6. Visual Studio
7. Operations Center
8. Finance Center
9. Reports and Case Library
10. Agent Center
11. Data Access

Chinese UI labels can remain:

- 今日工作
- 市场雷达
- 选品中心
- 竞品情报与市场监控
- 商品中心
- 视觉工作室
- 运营中心
- 财务中心
- 报告与案例库
- Agent 中心
- 数据接入

### 3. Data Adapter Layer

Each ecommerce platform is an Adapter. Adapters normalize platform-specific fields into canonical objects.

Initial adapter candidates:

- Taobao / Tmall
- Douyin
- JD
- PDD
- Amazon
- Temu
- Shopee
- TikTok Shop
- CSV / Excel import
- Manual entry

Adapter responsibilities:

- authenticate or import data;
- map platform fields to canonical fields;
- record source tier and freshness;
- expose sync status and error states;
- never define the core product schema directly.

### 4. Canonical Data Model

Build around existing commerce-one field contracts and extend them for full-market ecommerce.

Core business entities:

- `store_group`
- `store`
- `listing`
- `sku`
- `ad_plan`
- `event`
- `order`
- `refund`
- `inventory_position`
- `cost_component`
- `competitor_listing`
- `market_signal`
- `visual_asset`
- `report_artifact`
- `agent_task`
- `confirmation_action`

Key grain rules:

- SKU is the lowest product economics grain.
- Listing aggregates SKU and visual/traffic behavior.
- Store aggregates listing, operation, and finance.
- Store group aggregates multi-store strategy.
- Platform is a dimension, not the root of the model.

### 5. Local Database Tables

The prototype’s database entry should map into a real local database catalog.

Minimum tables for MVP:

- `stores`
- `listings`
- `skus`
- `orders`
- `refunds`
- `ads_spend`
- `sku_costs`
- `inventory`
- `competitors`
- `market_signals`
- `visual_briefs`
- `reports`
- `agent_tasks`
- `confirmation_actions`
- `source_imports`
- `metric_dictionary`

Derived analytical mart:

- `commerce_mart`

`commerce_mart` should aggregate the fields needed for the default dashboard:

- date
- platform
- store_id
- listing_id
- sku_id
- category
- keyword
- gmv
- net_gmv
- orders
- units
- ad_spend
- refund_amount
- gross_profit
- contribution_profit
- gross_margin
- roi
- break_even_roi
- inventory_value
- cash_days
- opportunity_score
- evidence_status
- source_freshness

### 6. Metric Dictionary

The system must include a visible metric dictionary, not hidden calculations.

Initial required metrics:

- GMV
- Net GMV
- Orders
- Units
- Ad Spend
- CTR
- CVR
- ROI
- Refund Amount
- Refund Rate
- Settled GMV
- COGS
- Packaging Cost
- Shipping Cost
- Platform Fee
- Gross Profit
- Gross Margin
- Contribution Profit
- Break Even ROI
- Visible Price
- Paid Price
- SKU Mix Share
- Inventory Value
- Cash Days
- Opportunity Score
- Evidence Completeness

Metric dictionary fields:

- metric_id
- display_name
- definition
- formula
- grain
- dimensions
- allowed_source_tiers
- missing_data_behavior
- owner_module
- last_reviewed_at

### 7. Dashboard and Visual Analysis Entry

Dashboard entry is a primary product surface, not a secondary report export.

Required dashboard categories:

- Operating overview
- Opportunity analysis
- Competitor monitoring
- Finance reconciliation
- Ad and traffic diagnosis
- Inventory and cash pressure
- Report and case conversion

Dashboard default layout rules:

- summary first;
- movement over time second;
- breakdowns third;
- operational tables last;
- source freshness and caveats visible;
- filters limited to high-signal controls.

Default filters:

- date window
- platform
- store
- listing
- SKU
- category
- source freshness
- evidence status

### 8. Agent Registry

Commerce OS should scan local agent executables in a way similar to Open Design.

Agent registry fields:

- agent_id
- display_name
- executable_path
- version
- detected_status
- execution_mode
- model
- home/config directory
- capabilities
- permission_profile
- last_seen_at
- health_check_result

Initial agents:

- Codex CLI
- Claude Code
- OpenCode
- Gemini CLI
- Qwen Code
- Cursor Agent
- custom command adapter

Hermes must not be selected by default for this product unless the user explicitly enables it.

### 9. Agent Task Model

Agent tasks should be visible, resumable, and auditable.

Task fields:

- task_id
- agent_id
- module
- intent
- input_refs
- output_refs
- status
- started_at
- completed_at
- error_summary
- confidence
- requires_confirmation
- confirmation_action_id

Task statuses:

- queued
- running
- waiting_for_source
- waiting_for_user
- completed_candidate
- failed
- cancelled
- promoted

### 10. Confirmation Boundary

All external actions must go through `confirmation_actions`.

Actions requiring confirmation:

- publish listing
- edit listing
- change price
- change ad budget
- launch ad campaign
- pause ad campaign
- place supplier order
- pay supplier
- approve case-library promotion
- connect external account
- export sensitive report

Confirmation action fields:

- action_id
- action_type
- target_platform
- target_entity_id
- proposed_by_agent_task_id
- proposed_payload
- human_readable_summary
- evidence_refs
- estimated_impact
- risk_level
- status
- approved_by
- approved_at
- executed_at
- rollback_hint

Confirmation statuses:

- draft
- pending_review
- approved
- rejected
- executed
- failed
- expired

### 11. Source and Evidence Model

Every judgment must preserve source context.

Source tiers:

- S: self backend export
- A: authorized API or report
- B: official public page
- C: screenshot, review sample, or OCR
- D: third-party or manual inference

Evidence refs should include:

- source_id
- source_tier
- source_type
- captured_at
- entity_scope
- time_window
- file_or_url_ref
- extraction_method
- confidence
- caveat

### 12. Reports and Case Library

Reports are generated as candidate artifacts first.

Promotion rules:

- Candidate reports cannot enter the formal case library automatically.
- Promotion requires explicit human confirmation.
- Promoted cases must include data snapshot, evidence refs, decision, outcome, and caveats.
- Failed or rejected reports remain searchable but marked as unpromoted.

### 13. Visual Studio

Visual Studio should consume product, competitor, and finance context.

Inputs:

- target listing or opportunity
- competitor image evidence
- price band
- SKU ladder
- margin constraints
- platform format
- claim restrictions

Outputs:

- main image brief
- detail page structure
- listing copy draft
- image production task
- review checklist

Visual outputs are candidate assets until confirmed.

### 14. UI State Requirements

Every module should support:

- empty state;
- loading state;
- partial data state;
- source error state;
- permission blocked state;
- candidate output state;
- confirmed output state.

Error states must explain:

- what failed;
- which source or adapter failed;
- what downstream areas are affected;
- what the user can do next.

### 15. Local Storage and Artifact Governance

Local files must be first-class.

Required artifact types:

- CSV / Excel imports
- platform exports
- screenshots
- generated HTML prototypes
- visual briefs
- dashboard snapshots
- reports
- case candidates
- promoted cases
- logs

Artifacts need:

- artifact_id
- type
- path
- source
- module
- created_by
- created_at
- promotion_status
- linked_entities

## Testing Decisions

### Test Seams

The main testing seams should be product-level and workflow-level, not internal implementation details.

Preferred seams:

1. Adapter import to canonical data.
2. Canonical data to metric dictionary.
3. Metric dictionary to dashboard cards and charts.
4. Agent task to candidate output.
5. Candidate output to confirmation queue.
6. Confirmation queue to external action execution.
7. Report candidate to case-library promotion.
8. Source error to visible recovery state.

### Required Tests

- Adapter tests confirm platform fields map into canonical fields without redefining core contracts.
- Metric tests confirm GMV, net GMV, gross profit, contribution profit, ROI, refund rate, and cash days reconcile across grains.
- Dashboard tests confirm displayed KPIs match `commerce_mart` aggregates.
- Confirmation tests confirm high-risk actions cannot execute without approval.
- Agent task tests confirm draft outputs are marked as candidates.
- Artifact tests confirm unconfirmed reports do not enter the formal case library.
- Error-state tests confirm sync failures show source, impact, and next step.
- Empty-state tests confirm missing adapters show import/connect guidance instead of fake zeros.
- Permission tests confirm BYOK/API credentials are not exposed in UI logs.

### Manual QA Scenarios

1. Import a platform CSV with missing cost fields and confirm profit claims are blocked.
2. Connect an ad spend source and confirm ad cost appears in contribution profit.
3. Generate an opportunity analysis and confirm it enters candidate state.
4. Ask an Agent to propose a budget change and confirm it appears in the confirmation queue.
5. Reject a proposed price change and confirm no external write occurs.
6. Approve a report promotion and confirm the case library records evidence and caveats.
7. Simulate adapter failure and confirm the dashboard shows stale or blocked source status.

## Out of Scope

The following are out of scope for this PRD:

- Real platform API implementation.
- Payment execution.
- Production financial compliance and tax reporting.
- Full BI engine implementation.
- Multi-user collaboration.
- Cloud sync.
- Mobile app.
- Automated external actions without human confirmation.
- Promotion of demo data into formal case library.
- Marketplace scraping legality or anti-bot bypass design.

## Further Notes

The current HTML prototype is a product-direction artifact. Its numbers are mock data and must remain labeled as demonstration data until connected sources exist.

The first build should not try to support every platform deeply. It should build the local shell, canonical model, CSV import, dashboard entry, metric dictionary, Agent registry, and confirmation queue first. Platform adapters can then be added behind stable contracts.

Recommended MVP engineering order:

1. Desktop shell and local project storage.
2. Data access module with CSV import and source registry.
3. Canonical database and `commerce_mart`.
4. Metric dictionary.
5. Dashboard visual analysis entry.
6. Agent registry and task queue.
7. Confirmation queue.
8. Reports and candidate case library.
9. First platform adapter.
