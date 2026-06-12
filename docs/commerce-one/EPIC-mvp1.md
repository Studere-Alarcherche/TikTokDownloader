# EPIC: MVP-1 本地数据中转站

## 目标

把 `commerce-one` 从设计图推进到可运行的本地数据中转站。

## 节点地图

| 节点 | 状态 | 作用 |
|---|---|---|
| 01 SQLite 事实库骨架 | done | 提供 tasks/runs/events/raw_assets/staging_rows |
| 02 task/run/event spine | done | 所有执行可审计 |
| 03 CSV/TSV staging importer | done | 本地文本表格进入 staging |
| 04 paper_consumables 插件 | done | 验证烧烤纸规格和标准化价格 |
| 05 文件导入工作流 | done | 文件路径到 SQLite staging 的完整入口 |
| 06 字段映射建议 | done | 给 staging headers 生成目标字段建议 |
| 07 暂存校验 | next | 识别缺字段、空值、解析失败 |
| 08 canonical 晋升 | pending | 把确认过的 staging 行写入正式事实表 |
| 09 Dashboard 读取事实库 | pending | HTML/cockpit 显示真实 DB 状态 |

## 当前 next

节点 07：暂存校验。

目标函数：

```python
validate_staging_row(row: dict[str, str], mapping: MappingSuggestion, data_kind: str) -> ValidationResult
```

第一版只检查必需字段、空值和未识别字段，不做 AI。
