# Task 006: 字段映射建议

## 大地图位置

MVP-1 / 节点 06

## 目标

给 staging 文件的 headers 生成字段映射建议，先服务四类数据：

- 市场商品/竞品数据。
- SKU 矩阵数据。
- 评论样本数据。
- 店铺后台数据。

## 为什么做

没有字段映射，中转站只能“存原始行”，不能进入后续校验、canonical 晋升和 dashboard。

## 第一版范围

- 输入：`headers: list[str]`, `data_kind: str`
- 输出：候选 canonical 字段、置信度、未识别字段。
- 不调用 AI。
- 不写数据库。

## 验证

新增测试：

```bash
uv run pytest tests/commerce_one/test_field_mapping.py -q
```

全量测试：

```bash
uv run pytest tests/commerce_one -q
```

## 是否需要用户材料

当前不需要。后续优化真实映射时，需要用户提供一份平台导出 CSV 或后台导出 CSV。
