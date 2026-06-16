# commerce-one Materials Inbox

这个目录专门接收用户交给 commerce-one 的本地经营材料。

## 怎么用

1. 把原始文件放进 `00_inbox/`。
2. 在对话里告诉 AI：
   - 这个文件是什么；
   - 要判断什么问题；
   - 时间范围；
   - 对象是链接、SKU、店铺、竞品还是复盘记录。
3. AI 只读取原始材料，不直接改写原始文件。
4. AI 处理后的中间材料放入 `10_processing/`。
5. 用户确认后，才把可沉淀材料放入 `20_confirmed/`。
6. 过期或已处理完的材料移入 `90_archive/`。

## 目录规则

- `00_inbox/`：原始材料入口。用户放文件，AI 默认只读。
- `10_processing/`：AI 生成的 Material Card、Context Packet、摘要或临时转换结果。
- `20_confirmed/`：用户确认过、允许作为 Case Unit 或知识候选来源的材料。
- `90_archive/`：已处理、过期或暂不使用的材料。

## 文件治理

- raw files are immutable.
- 每个 artifact 必须有 `source_refs`。
- 未确认输出不得进入正式知识库。
- OpenDesign、HTML、PPT 只做投影，不做事实源。
- SQLite 仍是系统事实库：`data/commerce-one.sqlite3`。

## 建议命名

```text
YYYYMMDD_平台_对象_材料类型_简短说明.ext
```

示例：

```text
20260616_pdd_link-a_backend-metrics_3day-drop.csv
20260616_pdd_competitor_bbq-paper_price-screenshot.txt
20260616_pdd_link-a_review_after-action.md
```

真实经营数据默认不提交到 git；本目录只提交结构和说明。
