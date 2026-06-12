# commerce-one 项目总纲

## 最终目标

建设一个本地运行的电商市场情报处理框架：把平台导出、采集数据、SKU、评论、竞品变化、后台经营数据和运营判断串成一条可追踪、可复核、可恢复的本地处理链。

## 不是这些

- 不是单一爬虫。
- 不是只服务烧烤纸的临时工具。
- 不是聊天里的分析报告生成器。
- 不是一上来就分布式、上云、上复杂后台。

## 第一版边界

- 本地 Python 包：`src/commerce_one/`
- SQLite 事实库。
- CSV/TSV 本地导入。
- staging 暂存层。
- task/run/event 审计脊柱。
- 烧烤纸作为第一个 category/target 验证。
- HTML cockpit 先作为可视化投影。

## 不可偏移原则

- 数据库行是事实源。
- HTML/Markdown/Obsidian 是投影。
- AI 只读压缩摘要，不读全量原始表。
- 每个执行入口必须留下 task/run/event。
- 类目规则不进入 core。
- 平台字段不污染 canonical contract。
- 遇不确定字段，先 staging 和 review，不强猜。

## 当前施工阶段

MVP-1：本地数据进入 staging，并建立后续映射、校验、晋升的最小闭环。
