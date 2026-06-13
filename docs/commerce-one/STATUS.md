# STATUS

## 当前状态

当前节点：`decision_card schema 完成`

上一节点：`knowledge_cards 种子与查询完成`

验证证据：

```bash
uv run pytest tests/commerce_one -q
# 33 passed
```

## 已完成

- 设计文档和 HTML cockpit 投影。
- 本地 CSV/TSV 预览。
- SQLite schema bootstrap。
- task/run/event executor。
- CSV/TSV staging importer。
- paper_consumables 插件。
- file import workflow。
- 本地进度账本。
- field mapping suggestions。
- staging validation。
- market canonical promotion。
- dashboard summary read model。
- CLI import-market command。
- HTML summary JSON reader。
- backend canonical promotion。
- SKU canonical promotion。
- Judgment Layer 方向文档。
- rule_guard 最小护栏：
  - 缺利润时禁止强投放动作。
  - 缺 SKU 成交结构时禁止判断低价 SKU 污染。
  - 缺最近操作记录时禁止归因人为动作。
  - 样本周期不足时禁止洗链接等强动作。
  - 多变量动作标记高风险。
  - 动作缺回看或回退条件时标记不可执行。
- knowledge_cards 最小闭环：
  - `knowledge_cards` SQLite 表。
  - `seeds/knowledge_cards.json` 初始判断依据卡。
  - `import_knowledge_cards` 幂等导入。
  - `query_knowledge_cards` 按 `problem_type` 查询。
- decision_card 最小闭环：
  - `decision_cards` SQLite 表。
  - 固定输出顺序：判断、证据、缺口、动作、禁止、回看、依据。
  - `build_decision_card` 接入 `rule_guard` 和 `knowledge_cards`。
  - `save_decision_card` 保存结构化 JSON payload。

## 下一步

下一阶段建议：

- 做本地 Web App 的行动卡渲染页。
- 先展示最近 decision_cards，不做复杂 BI。
- 暂停继续堆数据表，避免系统变成 BI。

## 阻塞

无。

## 是否需要用户输入

暂时不需要。当前先用你提供的判断原则做工程化护栏。
