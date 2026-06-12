# DECISIONS

## 0001. 使用轻量本地 CCPM，而不是完整 GitHub Issues 工作流

日期：2026-06-13

决策：采用 `PROJECT / PRD / EPIC / STATUS / DECISIONS / tasks` 的本地文档层。

原因：

- 当前项目仍在本地 MVP 阶段。
- GitHub Issues 会增加同步和维护成本。
- 用户更需要防走偏、可追踪、低 token，而不是复杂协作。

## 0002. 停止每小时心跳

日期：2026-06-13

决策：删除每小时 heartbeat 自动化。

原因：

- 固定小时汇报 token 成本高。
- 节点完成、阻塞、需要用户纠偏时汇报更有效。

## 0003. 安装 Matt Pocock 精简 skills

日期：2026-06-13

决策：安装 `teach`、`grill-me`、`grill-with-docs`、`caveman`、`handoff`、`zoom-out`、`to-prd`。

原因：

- `teach` 支持长期语言学习。
- `grill-*` 用于需求逼问和防走偏。
- `caveman` 用于节省 token。
- `handoff` 用于跨线程/跨账号交接。
- `zoom-out` 用于回到大地图。
- `to-prd` 用于把想法固化为需求文档。

## 0004. 工程实现放在 src/commerce_one

日期：2026-06-13

决策：新系统实现放在 `src/commerce_one/`。

原因：

- 当前仓库已有 `src/` 源码布局。
- 避免污染原 DouK Downloader 模块。
