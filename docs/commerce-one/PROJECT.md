# commerce-one 项目总纲

## 最终目标

建设一个本地运行的私人电商运营判断中枢：把后台数据、SKU 利润、竞品证据、最近动作和 R-01 到 R-09 判断原则接到 Judgment Layer，输出可复核的行动卡。

## 不是这些

- 不是单一爬虫。
- 不是只服务烧烤纸的临时工具。
- 不是聊天里的分析报告生成器。
- 不是知识库问答工具。
- 不是 BI 看板。
- 不是只展示 R-01 到 R-09 引用的追引层。
- 不是一上来就分布式、上云、上复杂后台。

## 第一版边界

- 本地 Python 包：`src/commerce_one/`
- SQLite 事实库。
- CSV/TSV 本地导入。
- staging 暂存层。
- task/run/event 审计脊柱。
- 烧烤纸作为第一个 category/target 验证。
- HTML cockpit 先作为可视化投影。
- Judgment Layer 是架构中心。

## 不可偏移原则

- 数据库行是事实源。
- HTML/Markdown/Obsidian 是投影。
- 运营知识的主知识源是现有 Obsidian 拼多多运营知识库，不另造平行知识库。
- commerce-one 只建立可重建的只读知识索引，不反向改写知识库源文件。
- 方法论、SOP、Skills、稳定逻辑和平台规则进入主判断索引；原始文稿和抽取结果用于追溯。
- 手工 `seeds/knowledge_cards.json` 只承担系统硬护栏补丁，不代表完整运营知识。
- AI 只读压缩摘要，不读全量原始表。
- 每个执行入口必须留下 task/run/event。
- 类目规则不进入 core。
- 平台字段不污染 canonical contract。
- 遇不确定字段，先 staging 和 review，不强猜。
- 用户问“该怎么办”时，先给正面判断，再给依据。
- 证据不足时也要正面回答“不能做强动作，先补什么证据”。
- 知识库负责约束判断，不代替判断。

## 当前施工阶段

MVP-1：本地数据进入 staging，并建立映射、校验、晋升的最小闭环。

MVP-2：建立 Judgment Layer：真实知识库连接、规则护栏、检索路由、判断卡输出。

vNext：把系统从固定输入工作台升级为 Context-to-Artifact OS。现有 Judgment Layer 继续保留，但它成为下游判断成品生成器；新的前段主线是 Raw Material -> Material Card -> Context Packet -> Canonical Artifact -> Confirmation -> Case Unit。
