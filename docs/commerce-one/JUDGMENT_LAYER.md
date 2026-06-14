# Judgment Layer

## 核心纠偏

`commerce-one` 不是“数据工具 + 知识库问答”的组合。

最终产品是：

```text
Evidence Layer
+ Knowledge Layer
+ Judgment Layer
+ Local Web App
```

用户问“这条链接该怎么办”时，系统必须先正面回答：

- 当前更像什么状态。
- 现在能不能动。
- 如果动，优先动什么。
- 不该动什么。
- 缺什么证据。
- 几天后看什么结果。
- 判断依据来自哪些知识卡。

知识库不能代替判断。知识库只负责约束判断边界、动作排序和解释压舱。

## 四层结构

### 1. Evidence Layer

记录现实发生了什么：

- 后台 CSV。
- 推广 CSV。
- SKU 利润表。
- 竞品候选。
- 竞品截图。
- 竞品 SKU 核验。
- 最近动作记录。
- 人工备注。

它回答：现实中发生了什么。

### 2. Knowledge Layer

把 R-01 到 R-09 编译成可调用知识卡，而不是每次把长文丢给模型。

当前真实主知识源：

```text
/Users/apple/Documents/Proustian/content/Operations/拼多多运营/AI经营判断核心
```

知识层级：

```text
07-运营底层方法论
→ 06-底层逻辑与SOP
→ 04-Skills
→ _索引/稳定逻辑
→ _索引/平台规则
→ 03-文稿 / extraction_results 追溯
```

知识卡示例：

```text
K-R08-001：先诊断后动作
K-R08-002：一次只验证一个主要变量
K-R07-001：先判断阶段再决定放量/提投产
K-R05-001：不能只看单项指标下结论
K-R04-001：能花钱不等于能盈利
```

### 3. Judgment Layer

连接 Evidence Layer 和 Knowledge Layer，输出判断卡。

输出顺序固定：

```text
判断
证据
缺口
动作
禁止
回看
依据
```

这层由三部分组成：

- 规则护栏。
- 诊断路由。
- 解释文本生成。

规则护栏优先级最高。

### 4. Local Web App

网页展示行动卡，而不是展示知识库匹配结果。

页面重点：

- 当前建议。
- 原因。
- 缺口。
- 禁止动作。
- 回看计划。
- 依据知识卡。

## Rule Guard 第一版

先实现这些硬护栏：

| 条件 | 禁止 |
|---|---|
| 缺少利润 | 继续烧、放量、提投产 |
| 缺少 SKU 成交结构 | 判断低价 SKU 污染 |
| 缺少最近操作记录 | 判断数据变化由人为动作造成 |
| 样本周期不足 | 洗链接、猛降缓升、大幅拉扯 |
| 同时改多个变量 | 标记高风险 |
| 动作缺少回看/回退 | 标记不可执行 |

## 正确回答格式

即使证据不足，也必须正面回答：

```text
当前不该做强动作。
最小动作是补 X 和 Y。
在补齐前禁止 A/B/C。
```

这不是回避，是边界判断。

## Knowledge Cards 第一版

`seeds/knowledge_cards.json` 不再承担完整知识库角色，只保留最常触发的系统硬护栏：

- `action_decision`：是否能动、怎么动、不该怎么动。
- `data_diagnosis`：指标变化如何解释，缺什么不能下结论。
- `stage_judgment`：当前阶段决定动作边界。
- `profit_boundary`：利润未知时禁止强投入。
- `portfolio_decision`：单链接判断要回到店铺资源系统。

当前 seed 文件：

```text
seeds/knowledge_cards.json
```

工程原则：

- 先人工维护 seed，不让 AI 自动改写 R-01 到 R-09。
- Judgment Layer 优先检索本地运营知识库，seed 只补充不可突破的硬边界。
- 网页展示知识卡标题和摘要，不展示长篇原文。

## 本地知识库连接

commerce-one 使用只读索引：

- 源文件保持在 Obsidian 知识库。
- SQLite `knowledge_documents` 保存正文、层级、topic、status、来源路径、mtime 和内容哈希。
- 每次同步幂等更新，不改变源文稿。
- 主索引只纳入方法论、SOP、Skills、稳定逻辑和平台规则。
- 301 篇清洗文稿和 extraction results 保持追溯用途，不直接参与第一轮判断召回。

当前真实索引结果：

```text
methodology     5
skill          16
sop            12
stable_logic   34
temporal_rule  56
total         123
```

## 问题路由与检索

第一版使用确定性路由，不先引入向量数据库。

路由输入：

```text
经营问题文本
```

路由输出：

- 主题：数据诊断、定价利润、链接生命周期、推广与投产、商品内功、选品竞争、风险边界。
- 命中运营词：曝光、点击率、转化率、利润、竞品、投产、SKU 等。

检索优先级：

```text
SOP / Skill
→ 稳定逻辑
→ 方法论
→ 平台时效规则
```

平台时效规则不会被删除，但会降权并标记：

```json
{
  "is_temporal": true
}
```

本地 API：

```text
GET /knowledge/search?q=曝光下降，点击率稳定，转化率下降
```

每条结果保留：

- 标题、topic、layer、status。
- 命中词和评分。
- 正文摘要。
- Obsidian 源文件绝对路径。

## Decision Card 第一版

第一版判断卡先固定结构，不追求智能生成。

固定输出顺序：

```text
判断
证据
缺口
动作
禁止
回看
依据
```

工程输入：

- 人工或规则给出的正面判断文本。
- Evidence Layer 摘要。
- 缺口列表。
- ProposedAction 列表。
- RuleGuardInput。
- KnowledgeCard 列表。

工程输出：

- `DecisionCard.as_dict()`：供 CLI、Web App、未来 AI 叙述层使用。
- `decision_cards.payload_json`：可持久化、可复盘。

当前原则：

- `rule_guard` 不通过时，推荐动作自动收缩为“先补齐关键证据”。
- knowledge cards 放在依据区，不抢占判断区。
- 判断卡先回答“怎么办”，再解释“依据是什么”。

## Web App 第一版

第一版本地页面只做一件事：显示最近的 `decision_cards`。

启动方式：

```bash
COMMERCE_ONE_DB=/path/to/commerce-one.sqlite3 PYTHONPATH=src uv run uvicorn commerce_one.web.server:app --host 127.0.0.1 --port 8765
```

页面结构：

- 标题：`commerce-one 行动卡`。
- 计数：当前展示的 `decision_cards` 数量。
- 行动卡：按判断、证据、缺口、动作、禁止、回看、依据七段展示。

设计边界：

- 页面不是 BI 看板。
- 页面不展示知识库全文。
- 页面不造假数据；没有 decision card 时显示空状态。

## Decision Card 真实知识依据

判断卡现在支持两类依据：

- `guard`：固定护栏依据，来自手写的高风险规则卡。
- `local_knowledge`：真实本地知识库依据，来自 `knowledge_documents` 的检索结果。

本地依据必须保留：

- 知识编号或源文件编号，例如 `SK-04`。
- 标题、layer、topic。
- 命中词。
- 源文件路径。
- 是否时效规则。

展示顺序仍然是：

```text
先给判断
再给动作与禁止
最后给依据底账
```

Web 工作台参考高密度内部工具和项目管理工作台的结构：上方保留关键执行区，依据区横跨整张卡片作为审计底账。这样既能让用户快速看“现在怎么办”，也能追溯这个判断受哪些本地知识约束。
