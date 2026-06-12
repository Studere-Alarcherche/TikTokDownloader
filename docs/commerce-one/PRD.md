# commerce-one PRD

## 用户问题

用户有平台导出、运营表、评论样本、竞品观察等零散数据，但缺少一个本地中转站来完成：

- 看懂字段。
- 归类数据来源。
- 暂存原始行。
- 标记缺口。
- 映射到商品、SKU、评论、后台指标。
- 最终生成可追溯运营判断。

## 核心用户工作流

```text
选择本地 CSV/TSV/Excel
→ 预览字段和样本行
→ 系统建议数据类型
→ 系统建议字段映射
→ 写入 staging
→ 暂存校验
→ 人工确认
→ 晋升 canonical tables
→ Dashboard 读取事实库
→ 规则/AI 输出判断卡片
```

## MVP-1 必须支持

- SQLite schema 初始化。
- task/run/event 审计。
- 本地 CSV/TSV 导入 staging。
- 纸类耗材规格解析。
- 烧烤纸标准化价格计算。
- 文件导入工作流。
- 进度账本。

## MVP-1 不做

- Playwright 真实平台采集。
- 自动验证码处理。
- 完整前端应用。
- AI 长报告。
- 多账号协作。
- 云同步。

## 成功标准

- 用户给一个本地文件路径，系统能导入 SQLite staging。
- 每次导入都有 task/run/event。
- staging 数据不直接污染 canonical tables。
- 字段映射前允许人工检查。
- 测试能在无外网、无真实模型配额下通过。
