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
| 07 暂存校验 | done | 识别缺字段、空值、解析失败 |
| 08 canonical 晋升 | done | 把确认过的 staging 行写入正式事实表 |
| 09 Dashboard 读取事实库 | done | HTML/cockpit 显示真实 DB 状态 |

## 当前状态

MVP-1 后端闭环完成。

完成函数：

```python
build_dashboard_summary(conn) -> DashboardSummary
```

第一版输出 JSON-ready summary，尚未做前端动态绑定。

## 已追加节点

节点 10：CLI 和 summary JSON 导出。

目标：用户可以用一条命令完成文件导入、market 晋升、summary 输出。

状态：done。

运行方式：

```bash
PYTHONPATH=src uv run python -m commerce_one.cli import-market \
  --db /tmp/commerce-one.sqlite3 \
  --file /path/to/market.csv \
  --summary /tmp/commerce-one-summary.json
```

## 推荐下一阶段

节点 11：HTML cockpit 读取 summary JSON。
