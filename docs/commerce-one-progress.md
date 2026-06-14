# commerce-one 工程进度账本

## 使用规则

每完成一个任务节点，或连续施工接近一小时，更新一次本文件并在对话中汇报。

每次汇报只回答六件事：

1. 当前在大地图哪个节点。
2. 已完成什么。
3. 这个节点有什么作用。
4. 为什么要这样做。
5. 验证证据是什么。
6. 是否需要用户提供材料。

如果不需要用户提供材料，明确写：`不需要用户提供材料`。

## 大地图

| 节点 | 状态 | 作用 | 验证证据 | 是否需要用户 |
|---|---|---|---|---|
| 00 设计文档 | done | 固定 commerce-one 的系统边界、架构和 MVP 路线 | `docs/commerce-one-design.md` 已提交 | 不需要用户提供材料 |
| 01 HTML 总览 | done | 让框架以 cockpit 形式可视化 | `docs/commerce-one-design.html` 已提交 | 不需要用户提供材料 |
| 02 本地数据预览 | done | 允许在 HTML 中选择 CSV/TSV 并本地预览字段与前 20 行 | `19ccfe1 Add local data import preview` | 不需要用户提供材料 |
| 03 SQLite 事实库骨架 | done | 建立 tasks、runs、events、raw_assets、staging_rows | `uv run pytest tests/commerce_one -q` 曾显示 5 passed | 不需要用户提供材料 |
| 04 task/run/event spine | done | 所有执行都有任务、运行和事件审计链 | `tests/commerce_one/test_executor.py` | 不需要用户提供材料 |
| 05 CSV/TSV staging importer | done | 把本地表格行写入 staging_rows | `tests/commerce_one/test_delimited_importer.py` | 不需要用户提供材料 |
| 06 paper_consumables 插件 | done | 支持烧烤纸规格解析和标准化价格计算 | `tests/commerce_one/test_paper_consumables.py` | 不需要用户提供材料 |
| 07 文件导入工作流 | done | 把实际文件路径导入 SQLite，并记录 task/run 审计 | `uv run pytest tests/commerce_one -q` 显示 6 passed | 不需要用户提供材料 |
| 08 字段映射 | done | 把 staging 字段映射到商品、SKU、评论或后台指标 | `uv run pytest tests/commerce_one -q` 显示 9 passed | 不需要用户提供材料 |
| 09 暂存校验 | done | 识别缺字段、空值、SKU 解析失败和后台指标缺口 | `uv run pytest tests/commerce_one -q` 显示 13 passed | 不需要用户提供材料 |
| 10 入库确认 | done | 将 staging 中确认过的数据晋升到 canonical tables | `uv run pytest tests/commerce_one -q` 显示 15 passed | 不需要用户提供材料 |
| 11 Dashboard 读取事实库 | done | 让 cockpit 读取 SQLite 中的真实 staging/canonical 数据 | `uv run pytest tests/commerce_one -q` 显示 16 passed | 不需要用户提供材料 |
| 12 CLI + summary JSON | done | 一条命令导入 market CSV、晋升、输出 summary JSON | `uv run pytest tests/commerce_one -q` 显示 17 passed | 不需要用户提供材料 |
| 13 HTML summary 读取 | done | HTML cockpit 可本地读取 summary JSON 并展示计数和最近商品 | HTMLParser OK；CLI summary JSON 验证通过 | 不需要用户提供材料 |
| 14 backend 晋升 | done | 后台 CSV staging rows 晋升到 backend_metrics | `uv run pytest tests/commerce_one -q` 显示 19 passed | 不需要用户提供材料 |
| 15 SKU 晋升 | done | SKU CSV staging rows 晋升到 sku_snapshots | `uv run pytest tests/commerce_one -q` 显示 21 passed | 不需要用户提供材料 |
| 16 Judgment Layer rule_guard | done | 把“证据不足不能强动作”的经营边界做成可测试护栏 | `uv run pytest tests/commerce_one -q` 显示 27 passed | 不需要用户提供材料 |
| 17 knowledge_cards | done | 把 R-01 到 R-09 的判断原则编译成可调用依据卡 | `uv run pytest tests/commerce_one -q` 显示 30 passed | 不需要用户提供材料 |
| 18 decision_card schema | done | 把判断、证据、缺口、动作、禁止、回看、依据固定成结构化输出 | `uv run pytest tests/commerce_one -q` 显示 33 passed | 不需要用户提供材料 |
| 19 Web App 行动卡渲染 | done | 本地页面读取 decision_cards 并按行动卡结构展示 | `uv run pytest tests/commerce_one -q` 显示 36 passed；Browser 检查 7 个区块顺序正确 | 不需要用户提供材料 |
| 20 真实运营知识库连接 | done | 将现有 Obsidian 方法论/SOP/Skills/稳定逻辑/平台规则接入只读索引 | `uv run pytest tests/commerce_one -q` 显示 39 passed；实际同步并去重 123 份文档 | 不需要用户提供材料 |
| 21 知识问题路由与检索 | done | 将运营现象路由到真实知识库主题，并按 SOP/Skill/稳定逻辑/时效规则排序 | `uv run pytest tests/commerce_one -q` 显示 42 passed；真实案例召回 SK-04、SK-03、SK-09、SK-01 | 不需要用户提供材料 |
| 22 Decision Card 真实知识依据 | done | 将检索到的真实 SOP/Skill/稳定逻辑作为判断卡依据，并显示命中词与源文件路径 | `uv run pytest tests/commerce_one -q` 显示 43 passed；Browser 验证行动卡显示 SK-04、SK-03、SK-09、SK-01 依据底账 | 不需要用户提供材料 |
| 23 手动经营现象输入闭环 | done | 在工作台录入经营现象，提交后检索真实知识库并生成 decision card | `uv run pytest tests/commerce_one -q` 显示 45 passed；Browser 提交真实风格案例后生成行动卡和 SK-04/SK-03/SK-09/SK-01 依据 | 不需要用户提供材料 |
| 24 结构化快速诊断条 | done | 将核心指标、经营边界、竞品变化和最近动作同屏录入，并编译成 Evidence/Gap/知识检索 | `uv run pytest tests/commerce_one -q` 显示 47 passed；Browser 在 1280px 与 390px 验证无横向溢出，真实召回 SK-04、SK-09、SK-01、SOP-05 | 不需要用户提供材料 |
| 25 首批组合诊断规则 | done | 将结构化指标组合编译成具体判断、单一主动作、禁止项和规则编号 | `uv run pytest tests/commerce_one -q` 显示 53 passed；Browser 验证 D-04 输出混合判断并召回 SK-06、F-010、F-009、SK-07 | 不需要用户提供材料 |

## 当前检查点

当前节点：`首批组合诊断规则完成`

目标：把明确的运营判断顺序做成可测试规则，让系统敢于正面回答，但不越过证据和风险边界。

当前状态：`D-04` 到 `D-00` 已按固定优先级运行；Decision Card 保存规则编号，并合并业务禁止项与 rule_guard 禁止项。

下一步：保存规则命中原因和回看结果，建立“判断 → 动作 → 结果 → 规则修正”的反馈闭环。

是否需要用户提供材料：不需要用户提供材料。
