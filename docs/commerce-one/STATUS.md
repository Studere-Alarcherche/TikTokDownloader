# STATUS

## 当前状态

当前节点：`07 暂存校验`

上一节点：`06 字段映射建议`

验证证据：

```bash
uv run pytest tests/commerce_one -q
# 9 passed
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

## 下一步

实现暂存校验：

- 检查必需字段是否已映射。
- 检查 staging 行里的关键字段是否为空。
- 标记未知字段和低置信度映射。
- 输出 review hints，不直接阻止用户继续。

## 阻塞

无。

## 是否需要用户输入

暂时不需要。等校验规则要贴近真实平台导出时，需要用户提供一份真实 CSV/后台导出样本。
