# Context-to-Artifact vNext

## Final Vision

做一个本地运行的极简经营总控台，前端只给出“现在该做什么”，后台连接数据、知识、计算、采集、回看和验收系统。

## Direction Change

当前 Judgment Desk 不是废掉，而是降级为下游的判断成品渲染器和治理驾驶舱。vNext 的中心不再是固定表单或单页工作台，而是这条可审计编译链：

```text
Raw Material
  -> Material Card
  -> Context Packet
  -> Canonical Artifact
  -> Confirmation
  -> Case Unit
  -> Knowledge Candidate
```

这条链解决的核心问题是：真实经营输入经常来自截图、表格、文稿、临时问题和复盘备注。系统必须先接住材料，再压缩上下文，最后生成可确认、可回看、可沉淀的成品。

## Core Contracts

### Material Card

每份原始材料先编译成一张材料卡。材料卡只识别和登记材料，不直接下判断，也不改写原始文件。

最小字段：

- `material_id`
- `source_ref`
- `source_path`
- `source_sha256`
- `mime`
- `material_type`
- `modality`
- `extractors_used`
- `entities_guess`
- `confidence`
- `needs_followup`

### Context Packet

每次用户任务生成一个上下文包。它只收纳本次判断需要的材料、问题、证据、缺口、路由和审计 trace，不倾倒全量知识库。

最小字段：

- `packet_id`
- `question_type`
- `target_entity`
- `refined_problem`
- `materials`
- `evidence_summary`
- `missing_evidence`
- `routing`
- `governance`
- `trace.source_refs`

### Canonical Artifact

所有 HTML、PPT、OpenDesign 渲染之前，必须先生成规范 JSON/YAML 成品。漂亮页面不是事实源，canonical artifact 才是事实源。

最小字段：

- `artifact_id`
- `artifact_type`
- `packet_id`
- `status`
- `payload`
- `source_refs`
- `created_at`

### Case Unit

确认后的经营经验、失败点、动作结果和复盘结论沉淀为 Case Unit。它是后续经验候选和知识候选的来源。

最小字段：

- `case_id`
- `artifact_id`
- `packet_id`
- `problem`
- `facts`
- `decision`
- `action_taken`
- `outcome_label`
- `lesson`
- `source_refs`
- `confirmation`

### File Governance

文件治理优先级高于页面展示和模型输出。

- raw files are immutable.
- every artifact must carry `source_refs`.
- canonical JSON/YAML comes before HTML, PPT, or OpenDesign rendering.
- unconfirmed outputs do not enter formal knowledge.
- Codex may only write inside task-specific allowed paths.

## Reuse

继续复用这些现有资产：

- `src/commerce_one/knowledge/`：本地知识库同步、adapter manifest、active/candidate 双槽、保留案例验收。
- `src/commerce_one/judgment/`：Decision Card、rule guard、组合诊断、judgment context。
- `decision_reviews`、`rule_review_notes`、`knowledge_source_review_notes` 等追加式治理账本。
- `src/commerce_one/web/app.py`：本地工作台，但只作为 interaction shell。
- `data/commerce-one.sqlite3`：本地事实库。

## Rebuild

需要新建或重做的部分：

- open material intake.
- Material Card compiler.
- Context Packet builder.
- canonical artifact registry.
- confirmation gate.
- Case Unit archive.
- file governance guard.

## Frontend Boundary

前端只做四件事：

1. 接收材料。
2. 显示系统识别结果。
3. 展示 canonical artifact 的可读投影。
4. 记录确认、驳回、延后和复盘。

前端不保存业务真相，不承载知识库，不直接改规则，不直接读取全量原始经营数据。

## OpenDesign Boundary

OpenDesign 只能作为渲染层。它可以把 canonical artifact 渲染成 HTML、PDF 或 PPT，但不能直接读取 raw business data，也不能参与判断逻辑。

当前 OpenDesign MCP 已配置但 runtime 未就绪。使用前需要启动 `/Applications/Open Design.app` 并打开项目，让 daemon 刷新可调用状态。

## V0 Scope

V0 只做：

- 接住本地材料或临时文本。
- 生成 Material Card。
- 生成 Context Packet。
- 生成 `decision_card.json` 形式的 Canonical Artifact。
- 渲染为现有工作台中的极简判断卡。
- 记录用户确认。
- 确认后形成 Case Unit 候选。

## V0 Must Not Build

- no platform automation.
- no scraping.
- no login bypass.
- no captcha bypass.
- no giant all-in-one frontend.
- no automatic marketplace action.
- no auto-promotion into formal knowledge.
- no cloud default.
- no OpenDesign dependency for judgment logic.
- no renderer reading raw business data directly.

