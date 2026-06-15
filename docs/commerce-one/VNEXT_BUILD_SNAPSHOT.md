# commerce-one vNext Build Snapshot

## 最终愿景

做一个本地运行的极简经营总控台，前端只给你“现在该做什么”，后台连接数据、知识、计算、采集、回看和验收系统。

## 当前成果

Context-to-Artifact vNext 已把原来的固定判断工作台升级为一条可审计编译链：

```text
Raw Material
  -> Material Card -> Context Packet -> Canonical Artifact
  -> Confirmation -> Case Unit -> Case Unit 候选
```

这条链的目的不是做另一个数据分析 App，而是把临时材料、表格摘要、截图文字、复盘备注和开放问题压缩成可确认、可回看、可治理的经营判断材料。

## 节点记录

- 节点 41：Context-to-Artifact vNext 契约冻结。
- 节点 42：File Governance Guard。
- 节点 43：Material Card Compiler。
- 节点 44：Context Packet Builder。
- 节点 44b：Clarification Gate 显式恢复。
- 节点 45：Canonical Artifact Wrapper。
- 节点 46：Confirmation + Case Unit Archive。
- 节点 47：Context-to-Artifact Web Shell。
- 节点 48：Case Unit Web Confirmation。
- 节点 49：Case Unit Governance Queue。
- 节点 50：vNext Build Snapshot。

## 入口

- 本地工作台：`http://127.0.0.1:8777/`
- 服务入口：`commerce_one.web.server:app`
- 日常手册：`docs/commerce-one/DAILY_RUNBOOK.md`
- 当前状态：`docs/commerce-one/STATUS.md`
- vNext 设计：`docs/commerce-one/CONTEXT_TO_ARTIFACT_VNEXT.md`

## 事实源

SQLite 是事实源。HTML、OpenDesign、Markdown 和页面卡片都只是投影。

当前事实表包括：

- `knowledge_documents`
- `knowledge_index_runs`
- `decision_cards`
- `decision_reviews`
- `rule_review_notes`
- `knowledge_source_review_notes`
- `rule_candidate_processing`
- `case_units`
- `case_unit_review_notes`

## 临时材料怎么走

1. 用户把材料和问题放进“开放输入”。
2. 系统先生成 `Material Card -> Context Packet -> Canonical Artifact` 预览。
3. 澄清不足时只显示澄清提示，不生成成品。
4. 用户确认后才写入 `case_units`。
5. Case Unit 候选可被标记为暂缓、已复盘或知识候选。
6. Case Unit 不自动进入正式知识库。

## 禁止项

- 不做平台自动化。
- 不做爬虫。
- 不绕过登录或验证码。
- 不让前端成为事实源。
- 不让 OpenDesign 参与判断逻辑。
- 不把未确认输出写入正式知识库。
- 不让 Case Unit 自动进入正式知识库。
- 不让新知识直接污染 active 索引。

## 验证命令

```bash
uv run pytest tests/commerce_one -q
```

当前验收目标：

- 全量测试通过。
- 工作台能显示开放输入、快速诊断、回看队列和治理复盘。
- 清晰问题可以确认进入 Case Unit。
- 模糊问题不能绕过澄清门。
- Case Unit 候选只进入治理队列，不写入 `knowledge_documents`。
- 真实知识库保持 active/candidate 双槽和保留案例验收。

## 下一阶段

下一阶段不应该直接扩大功能面。建议先用真实链接跑 5 到 10 个 Case Unit 和 Decision Card 回看样本，然后再做：

- Case Unit 差异对比。
- 知识候选草案导出。
- 规则修订草案。
- OpenDesign 只读渲染模板。
- 多目标市场包。

所有新增能力都必须继续遵守：先 canonical，再投影；先候选，再验收；先人工确认，再进入知识。
