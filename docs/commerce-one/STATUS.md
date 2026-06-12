# STATUS

## 当前状态

当前节点：`08 canonical 晋升`

上一节点：`07 暂存校验`

验证证据：

```bash
uv run pytest tests/commerce_one -q
# 13 passed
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

## 下一步

实现 canonical 晋升：

- 先建最小 canonical 表。
- 先支持 market rows 晋升到 product_snapshots。
- 只晋升校验通过的数据。
- 保留 source staging row 引用。

## 阻塞

无。

## 是否需要用户输入

暂时不需要。等 market/sku/backend 真实字段差异变大时，再请求用户提供真实 CSV 样本。
