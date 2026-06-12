# STATUS

## 当前状态

当前节点：`06 字段映射建议`

上一节点：`05 文件导入工作流`

验证证据：

```bash
uv run pytest tests/commerce_one -q
# 6 passed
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

## 下一步

实现字段映射建议：

- 市场商品字段：标题、店铺、价格、销量、链接、商品 ID。
- SKU 字段：SKU 名称、尺寸、张数、gsm、价格、库存。
- 评论字段：评论内容、SKU、时间、图片数、追加标记。
- 后台字段：曝光、点击、CTR、访客、订单、GMV、ROI。

## 阻塞

无。

## 是否需要用户输入

暂时不需要。等进入真实字段映射优化时，需要用户提供一份真实 CSV/后台导出样本。
