# STATUS

## 当前状态

当前节点：`SKU canonical 晋升完成`

上一节点：`backend canonical 晋升`

验证证据：

```bash
uv run pytest tests/commerce_one -q
# 21 passed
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
- market canonical promotion。
- dashboard summary read model。
- CLI import-market command。
- HTML summary JSON reader。
- backend canonical promotion。
- SKU canonical promotion。

## 下一步

下一阶段建议：

- 再进入评论 canonical 晋升。
- 或接入真实 CSV 样本，校准字段映射。

## 阻塞

无。

## 是否需要用户输入

暂时不需要。若要校准真实拼多多/后台字段，需要用户提供真实 CSV 样本。
