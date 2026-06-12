# commerce-one 本地电商市场情报处理框架设计

## 1. 愿景与边界

`commerce-one` 不是单一爬虫，也不是某一个品类的运营小工具。它应被建设为一个本地运行、可扩展、低 Token 消耗、可复核、可定时监控的电商市场情报处理框架。

它的核心目标不是“抓到更多页面”，而是把采集、清洗、标准化、评论沉淀、竞品变化、后台联动、规则判断、页面投影串成一条稳定、可追踪、可恢复的处理链。

第一版坚持单机优先：

- 一个本地 Python 应用进程。
- 一个 SQLite 事实库。
- 一组原始资产目录。
- 一个 HTML cockpit。
- 可选 Markdown 或 Obsidian 投影。

不在第一版引入 MQ、微服务、分布式调度、云数据库或复杂账号体系。这样可以保持低维护、低成本、可人工接管。

本项目的事实源只能是数据库行和可校验原始资产。HTML、Markdown、Obsidian、日报、周报、AI 摘要都是投影，不反向污染事实源。

## 2. 从 institute-one 迁移什么

参考 `dmquant/institute-one` 时，真正值得迁移的不是金融分析师角色，而是它的执行脊柱：

- 单机。
- 单 Python 进程。
- 单 SQLite 文件。
- `executor` 作为唯一执行入口。
- `tasks` 或等价任务表作为审计主线。
- `events` 作为事件总线。
- `workflows/*.json` 作为可回灌数据库的流程定义。
- `scheduler` 只负责踢任务，不保存业务状态。
- Vault 或页面只是可重建投影。
- 冷却、失败、fallback、重启恢复必须持久化。
- 测试优先使用 echo/mock，不依赖真实模型配额或真实平台。

不应照搬的部分：

- 金融 analyst roster。
- 宏观、权益、固收等金融语义。
- 白板辩论式的金融研究组织方式。
- market data、paper book、fact-check、chain graph 等金融专用组件。

迁移后的主对象应从“分析师角色”变成：

- `platform`
- `target_pack`
- `research_target`
- `category_plugin`
- `keyword_pool`
- `competitor_watchlist`
- `backend_metrics`
- `ruleset`
- `market_signals`
- `ops_decisions`
- `review_queue`

## 3. 八层架构

建议采用八层模型：

```text
Execution Spine
Data Contract Layer
Platform Adapter Layer
Target Pack Layer
Category Plugin Layer
Signal Layer
Review Layer
Ops Decision & Projection Layer
```

### Execution Spine

负责数据库连接、配置、任务、运行、事件、调度、日志、失败恢复、审计和权限边界。

这层不允许出现任何“烧烤纸规则”“拼多多字段名”或具体平台 selector。它只知道如何接收任务、claim run、执行 handler、记录事件、处理失败、触发下游任务。

### Data Contract Layer

负责隔离平台字段、类目逻辑和决策输出。建议定义四类契约：

- `Raw Contract`：CSV、HTML、截图、raw text、页面元数据。
- `Canonical Contract`：标准化后的商品、SKU、评论、标题、图片、价格锚字段。
- `Metric Contract`：标准化价格、评论词频、变化指标、风险指标。
- `Decision Contract`：供 AI 和规则引擎读取的 `summary.json`，以及供 cockpit 读取的 `ops_decision.json`。

### Platform Adapter Layer

只负责两件事：

- 如何拿到平台信息。
- 如何把平台字段映射到 canonical contract。

平台特化只允许留在 `platforms/*`。采集器遇到登录、验证码、页面漂移、SKU 弹窗失败、评论分页中断时，必须返回 `needs_review`，不能静默跳过。

### Target Pack Layer

`target_pack` 是磁盘上的可版本化研究包，不是一次运行记录。

例如 `targets/pdd/bbq_paper` 表示“拼多多烧烤纸市场应该如何研究”。同一个 pack 可以被不同日期、不同关键词池、不同 watchlist 反复复用。

### Category Plugin Layer

负责类目特化解析和指标推导。纸类、板类、塑料收纳、3D 打印件的规格解析都放在这里，不进入 core，也不进入 platform adapter。

插件不确定时输出 `unknown` 和 `needs_review`，不要为了完整性强行猜测。

### Signal Layer

把标准化数据压缩成机器可消费的市场信号，例如：

- 同规格价格下移。
- 低价 SKU 疑似引流。
- 默认 SKU 变化。
- 评论风险词抬头。
- 新链接进入相同价格带。
- 我方 CVR 下滑但 CTR 稳定。

规则系统和 AI 摘要都应该读 signal，不直接读全量原始数据。

### Review Layer

人工复核必须是显式层，不是零散备注。以下情况进入 `review_queue`：

- 登录失效。
- 验证码。
- OCR 或截图兜底。
- 规格解析冲突。
- SKU 矩阵不完整。
- 评论抽样偏斜。
- 后台映射失败。
- selector 漂移。

### Ops Decision & Projection Layer

规则引擎和 AI 只读信号、摘要和必要证据引用。页面、Markdown、Obsidian 只读数据库和 JSON 投影，不回写事实表。

所有运营判断固定输出：

```json
{
  "judgment": "同规格价格带下移，我方主销 SKU 转化承压",
  "evidence": ["signal_id:42", "snapshot_id:117", "backend_metric_id:305"],
  "gaps": ["缺少最近 3 日广告分词数据"],
  "actions": ["检查默认 SKU 是否仍对齐市场主销规格"],
  "forbidden": ["不要同时改价格和主图"],
  "review": ["24 小时后回看 CVR 与退款率"]
}
```

## 4. 建议仓库骨架

当前仓库本体是 `DouK-Downloader`，已有抖音/TikTok 下载与采集能力。`commerce-one` 如果在此仓库内施工，应作为新增框架区域推进，不应把现有下载器直接改造成电商情报系统。

建议目标骨架：

```text
commerce-one/
  app/
    core/
      config.py
      db.py
      bus.py
      executor.py
      scheduler.py
      events.py
    contracts/
      raw.py
      canonical.py
      metrics.py
      decision.py
    platforms/
      pdd/
      taobao/
      douyin/
      1688/
      shopee/
    category_plugins/
      paper_consumables/
      board_goods/
      plastic_storage/
      3d_printed_goods/
      generic_goods/
    targets/
      pdd/
        bbq_paper/
    services/
      pricing/
      comments/
      monitoring/
      backend_join/
      decisions/
    rules/
    projections/
      html/
      markdown/
      obsidian/
    api/
    frontend/
  migrations/
  workflows/
  catalog/
  tests/
  raw_assets/
```

若后续决定独立成新仓库，骨架可以原样迁出。

## 5. 数据模型

第一版 schema 应分成六组。

### 目标配置

- `platforms`：平台代码、名称、时区、币种、adapter 名称、启用状态。
- `research_targets`：运行中的研究目标，绑定 platform、target pack、category plugin、状态、优先级。
- `keywords`：平台关键词池。
- `target_keywords`：某个 target 使用哪些关键词及其权重。

### 原始采集与执行

- `tasks`：持久任务定义。
- `task_dependencies`：任务依赖。
- `runs`：每次执行尝试。
- `errors`：归一化错误。
- `events`：事件总线和审计流。
- `raw_assets`：截图、HTML、CSV、raw text、导入文件等原始资产索引。
- `search_snapshots`：搜索结果快照。

关键设计：`tasks` 表示“要长期存在的任务定义”，`runs` 表示“某一次实际执行”。重跑不覆盖旧记录，而是新增 run。

### 商品标准化

- `products`：平台商品实体。
- `product_snapshots`：某次采集看到的商品状态。
- `title_keywords`：标题关键词。
- `image_assets`：主图、详情图、评论图等图片索引。

失败 run 不晋升 current snapshot，避免污染历史。

### SKU 与价格

- `sku_dimensions`
- `sku_options`
- `sku_combinations`
- `price_metrics`

价格不绑定商品展示价，而绑定完整 SKU path。`display_price` 只能作为展示字段，不直接进入决策。

### 评论资产

- `review_assets`
- `review_samples`
- `comment_signals`
- `comment_marketing_analysis`

评论不做真假判断。第一版只做分层抽样、词频、风险词、买点归纳和摘要压缩。

### 监控、后台联动与决策

- `competitor_watchlist`
- `market_signals`
- `own_backend_metrics`
- `link_health_summary`
- `market_backend_join`
- `ops_decisions`
- `review_queue`

市场数据与后台 CSV 联动时，不按商品名直接 join。应先生成 `comparable_key`，例如：

```text
category_plugin + size_bucket + gsm_bucket + count_bucket + shape + material
```

## 6. 任务循环

建议五条 durable loops：

### Market Scan Loop

按 target 和 keyword 扫描市场池，生成搜索快照、候选商品、基础市场信号。

### Competitor Watch Loop

只对 watchlist 做窄而深的详情、SKU、评论采集和 diff。

### Deep Dive Loop

对重点竞品、突变事件或人工指定对象跑深拆流程。

### Backend Health Loop

导入店铺后台 CSV，更新我方指标、链路健康和 market-backend join。

### Ops Decision Loop

当市场信号和后台联动都到齐后，生成 `summary.json`、`ops_decision.json` 和 dashboard 判断卡片。

每条 loop 都遵守同一执行规范：

```text
计划任务
依赖检查
claim run
写入 run-scoped staging 或 snapshot
生成 signals
触发下游任务
写成功或失败事件
必要时进入 review_queue
```

启动时必须做 orphan recovery：

- `queued` 或 `running` 但无活动执行器的 run，标记失败或重新入队。
- `review_required=true` 的半完成 run，进入 review queue。
- durable backlog 表做自恢复扫描。

## 7. 平台适配器

第一版平台优先级：

1. 拼多多 CSV 或 fixture 导入。
2. 拼多多搜索页 Playwright 采集。
3. 商品详情页采集。
4. SKU 弹窗采集。
5. 评论页采集。
6. 截图/OCR 兜底。
7. 手工 CSV 兜底。

不要反过来先攻复杂浏览器自动化。目标是先验证框架，不是先把采集做到极致。

建议统一接口：

```python
class CollectorIntent(TypedDict):
    intent: Literal[
        "csv_import",
        "search_results",
        "product_detail",
        "sku_matrix",
        "review_page",
        "screenshot_capture",
    ]
    target_id: str
    keyword: str | None
    product_id: str | None
    page_no: int | None
    options: dict


class CollectorResult(TypedDict):
    success: bool
    raw_assets: list[str]
    raw_text: str | None
    normalized_preview: dict
    warnings: list[str]
    needs_review: bool
    next_cursor: str | None
```

采集器负责返回原始资产和字段映射预览，不直接写最终业务判断。

## 8. 类目插件

统一插件接口：

```python
class CategoryPlugin(Protocol):
    plugin_key: str

    def match(self, target_pack_key: str) -> bool:
        raise NotImplementedError

    def parse_spec(self, title: str, sku_path: dict, attrs: dict) -> dict:
        raise NotImplementedError

    def normalize_dimensions(self, parsed: dict) -> dict:
        raise NotImplementedError

    def compute_price_metrics(self, parsed: dict, price: float) -> list[dict]:
        raise NotImplementedError

    def detect_sku_strategy(self, sku_rows: list[dict]) -> dict:
        raise NotImplementedError

    def derive_market_signals(self, snapshot_bundle: dict) -> list[dict]:
        raise NotImplementedError

    def review_hints(self, parsed: dict) -> list[str]:
        raise NotImplementedError
```

### paper_consumables

第一版重点支持烧烤纸、空气炸锅纸、烘焙纸。

解析字段：

- 张数。
- 尺寸。
- 形状。
- gsm。
- 单张价格。
- 每 100 张价格。
- 面积。
- 理论重量。
- 每公斤价格。

`42克` 默认解释为 `gsm = 42 g/m2`。只有页面明确写出“单张 42 克”或“一张 42 克”时，才解释为 `sheet_weight_g = 42`。

公式：

```text
area_per_sheet_m2 = width_cm * height_cm / 10000
estimated_weight_per_sheet_g = gsm * area_per_sheet_m2
estimated_total_weight_g = estimated_weight_per_sheet_g * sheets_count
unit_price_per_sheet = sku_price / sheets_count
price_per_100_sheets = unit_price_per_sheet * 100
total_area_m2 = area_per_sheet_m2 * sheets_count
price_per_m2 = sku_price / total_area_m2
price_per_kg = sku_price / (estimated_total_weight_g / 1000)
```

如果尺寸缺失，不推导面积。如果 gsm 缺失，不推导重量。如果张数缺失，不输出单张价格。

### 其他插件

- `board_goods`：长、宽、厚、材质、套装数、包边等。
- `plastic_storage`：容积、件数、尺寸体积、抽屉数、盖、轮、分格。
- `3d_printed_goods`：件数、材料、尺寸、壁厚、是否定制。
- `generic_goods`：只做最低限度解析，不做强推断。

## 9. Target Pack

烧烤纸 target pack 建议结构：

```text
targets/pdd/bbq_paper/
  target.yaml
  keywords.txt
  field_rules.yaml
  price_rules.yaml
  review_rules.yaml
  dashboard_config.yaml
  notes.md
  fixtures/
```

关键词分组：

- 通用词：烧烤纸、烤肉纸、烘焙吸油纸。
- 规格词：500张、1000张、30x20、40x60、42克、防油、不粘。
- 用途词：空气炸锅、烤箱、烧烤、烘焙、垫纸。
- 材质/卖点词：食品级、加厚、双面硅油、圆形、方形。
- 竞品词：从市场池回捞高频标题词新增。

验收不看采集链接数量，先看五件事：

- 能从样本数据稳定生成 SKU 矩阵。
- `42克` 规则不误判。
- 能输出标准化价格表并追溯公式。
- 评论只经摘要进入 AI，不喂全量。
- 能把一个市场变化与一条后台链路诊断放在同一 dashboard 上。

## 10. 价格、评论与竞品监控

### 标准化价格服务

`sku_combinations` 是唯一价格事实源。价格服务输出一组 `metric_code`：

- `per_item`
- `per_10_items`
- `per_100_sheets`
- `per_m2`
- `per_kg`
- `per_liter`
- `per_set`
- `per_bundle`
- `material_tier_adjusted_price`

同时输出：

- `bait_like`：展示价 SKU 是否疑似引流。
- `anchor_sku_candidate`：可能承担真实转化比较的主销 SKU。

第一版用启发式推断，并给 `confidence`。

### 评论资产系统

评论抽样分层：

- 最新评论。
- 图/视频评论。
- 追加评论。
- 疑似复购评论。
- 低星或风险词评论。

AI 只读摘要字段：

- `dominant_buy_reasons`
- `dominant_risks`
- `marketing_phrases`
- `sku_specific_feedback`
- `recency_shift`

### 竞品变化监控

快照对快照做 diff，不覆盖式更新。至少计算：

- `title_hash`
- `main_image_hash`
- `sku_matrix_hash`
- `review_asset_delta`
- `display_price_delta`
- `normalized_price_delta`
- `promo_badge_delta`

归一化成信号：

- `same_spec_price_down`
- `bait_sku_changed`
- `hot_sku_shifted`
- `review_risk_spike`
- `new_link_entered_band`
- `title_claim_changed`

## 11. AI Token 策略

本地计算优先：

- 规格解析。
- SKU 展开。
- 价格标准化。
- 词频。
- 风险词。
- 评论抽样。
- 快照 diff。
- 图片 hash。
- 标题关键词。
- 价格带分布。
- 后台 join。
- 规则前置筛选。

只交给 AI：

- 评论摘要压缩。
- 市场变化解释。
- 固定模板的运营判断。
- 日报或周报文字版。

`summary.json` 建议结构：

```json
{
  "target": {},
  "window": {},
  "market_pool_summary": {},
  "competitor_changes_top": [],
  "price_band_summary": {},
  "sku_anomalies_top": [],
  "comment_summary": {},
  "backend_join_summary": {},
  "review_queue_top": [],
  "evidence_refs": []
}
```

目标 Token 量级：单 target 单日几次摘要调用和一次决策调用，而不是每个商品、每条评论调用一次。

## 12. Dashboard

第一版 HTML cockpit 固定模块：

- 今日风险概览。
- 研究目标列表。
- 关键词市场池。
- 20-100 单链接池。
- 竞品基础表。
- SKU 矩阵表。
- 标准化价格表。
- 评论资产表。
- 评论风险词。
- 竞品变化。
- 我方后台数据。
- 运营判断卡片。
- 任务状态。
- 错误日志。
- 人工复核队列。

页面只读数据库、`summary.json` 和 `ops_decision.json`。不从页面直接改事实表。

## 13. MVP 实施计划

### MVP-1：本地框架跑通

目标：不用真实平台、不用真实模型，也能证明框架闭环。

范围：

1. 新建 `commerce-one/` 骨架。
2. 建立 SQLite migrations。
3. 实现 `core/db.py`。
4. 实现 task、run、event 执行脊柱。
5. 实现 fixture CSV 导入。
6. 实现 `paper_consumables` 插件。
7. 实现 `pdd/bbq_paper` target pack。
8. 实现 SKU 矩阵解析。
9. 实现标准化价格服务。
10. 实现评论抽样和 comment signals。
11. 实现 market signals。
12. 实现 mock AI summary 和 ops decision 输出。
13. 实现静态或轻量 HTML cockpit。
14. 建立 fixture 和 mock 测试。

验收：

- `pytest` 可在无外网、无模型配额下通过。
- 一个 fixture 市场样本能生成 SKU、价格、评论、信号、决策、dashboard。
- 所有结果能追溯到 run 和 raw asset。

### MVP-2：拼多多采集适配器

目标：接入真实或半真实拼多多数据，但仍保持 review-first。

范围：

1. 拼多多 CSV 导入。
2. Playwright 搜索页采集。
3. 商品详情页采集。
4. SKU 弹窗采集。
5. 评论页采集。
6. 登录/验证码 review queue。
7. 截图、HTML、raw text 落盘。
8. selector 漂移报警。

验收：

- 登录或验证码不会导致任务静默失败。
- 采集中断能进入 review queue。
- 成功 run 能产出与 fixture 同形的 canonical 数据。

### MVP-3：运营联动与监控

目标：让市场信号与我方后台指标进入同一判断系统。

范围：

1. 后台 CSV 导入。
2. `comparable_key` 生成。
3. 市场价格变化与 CTR/CVR/GMV/ROI 联动。
4. watchlist 竞品监控。
5. 每日市场扫描。
6. 决策卡片日报。
7. dashboard 增加任务状态、错误日志、复核队列。

验收：

- 没有后台数据时，只输出市场判断和观察建议。
- 有后台数据时，动作建议必须带证据、缺口、禁止项和回看计划。
- 一次只建议变更一个主要变量。

## 14. Codex 协作规则

如果使用两个 ChatGPT/Codex 账号协作，建议物理隔离 `CODEX_HOME`，再用 git worktree 隔离工作目录。

职责边界：

- 主账号：架构、schema、core、rules、dashboard、集成文档。
- 副账号：平台适配器、CSV 导入、Playwright、SKU/评论 fixtures、解析类测试。

单写者文件：

- `migrations/*`
- `commerce-one/app/core/db.py`
- `commerce-one/app/core/executor.py`
- `commerce-one/app/contracts/*`
- `commerce-one/app/frontend/*`
- `pyproject.toml`
- `AGENTS.md`

这些文件同一时间只能一个账号改，另一侧只做 review。

## 15. 工程纪律

建议后续写入 `AGENTS.md`：

1. 所有执行入口必须走 task/run spine。
2. 业务代码不得私自启动浏览器或模型调用。
3. 平台特化逻辑只能放在 `platforms/*`。
4. 类目特化逻辑只能放在 `category_plugins/*` 或 `targets/*`。
5. migrations 只追加新文件，不修改历史迁移。
6. HTML、Markdown、Obsidian 只读事实源和投影 JSON。
7. 规则输出必须包含判断、证据、缺口、动作、禁止、回看。
8. 登录、验证码、OCR、字段冲突进入 review queue。
9. 测试优先使用 fixtures 和 mocks。
10. 真实平台调试不能替代自动化测试。

## 16. 下一步

下一步不是直接写采集器，而是先执行 MVP-1：

1. 新建 `commerce-one/` 最小骨架。
2. 写第一批 migrations。
3. 写 task/run/event spine。
4. 用 fixture 数据跑通烧烤纸闭环。

只有当 fixture 闭环可测、可复核、可投影之后，再接入真实拼多多采集。
