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
| 26 判断回看闭环 | done | 保存动作执行和改善/持平/恶化结果 | Decision Card 回看可追加且不覆盖原判断 | 不需要用户提供材料 |
| 27 规则效果报告 | done | 按规则汇总后续结果，但不计算胜率或自动改规则 | Web 显示只读规则回看 | 不需要用户提供材料 |
| 28 规则人工复盘 | done | 将事实统计与人工规则判断分离 | `rule_review_notes` 追加式账本 | 不需要用户提供材料 |
| 29 规则修订候选 | done | 把人工标记的候选规则放入治理队列 | Web 显示只读修订候选 | 不需要用户提供材料 |
| 30 候选处理记录 | done | 保存暂缓、已复盘、已形成草案等治理进度 | `c2cdd4f`；78 tests passed | 不需要用户提供材料 |
| 31 Judgment Context | done | 将知识检索压缩成原则、边界、缺口和来源底账 | `bfbf34d` | 不需要用户提供材料 |
| 32 显式证据缺口对齐 | done | 优先使用行动卡确认的缺口，减少文稿词汇误推断 | `07c2d8c` | 不需要用户提供材料 |
| 33 显式禁止边界对齐 | done | 优先使用 rule_guard 和诊断规则确认的禁止动作 | `a9576da` | 不需要用户提供材料 |
| 34 知识来源结果关联 | done | 将冻结知识来源与后续改善/恶化结果关联 | `a66c7fa`；88 tests passed | 不需要用户提供材料 |
| 35 自适应知识连接与来源复盘 | done | 接入 YAML 判断核心，压缩为 829 个知识单元，并增加人工来源治理 | 98 tests passed；桌面与 390px Browser 验证无溢出和 console error | 不需要用户提供材料 |
| 36 候选/活动索引双槽 | done | 新知识先进入 candidate，通过验收后再提升为 active，失败不污染当前判断 | 100 tests passed；真实核心 strict acceptance 通过，829 active / 0 candidate | 不需要用户提供材料 |
| 37 真实案例答案质量验收 | done | 将结构化经营案例跑成 Decision Card，并校验判断、缺口、动作、禁止、依据和回看窗口 | 103 tests passed；真实核心 answer acceptance 通过，829 active / 0 candidate | 不需要用户提供材料 |
| 38 真实案例保留验收集扩展 | done | 将默认答案验收从 1 个案例扩展到 5 个核心误判场景 | 104 tests passed；真实核心 expanded answer suite 通过，829 active / 0 candidate | 不需要用户提供材料 |
| 39 知识适配器 Manifest | done | 让目录和格式变化通过显式解析契约接入，不修改检索和判断核心 | 112 tests passed；真实核心使用内置 adapter，829 active / 0 candidate | 不需要用户提供材料 |
| 40 知识健康状态条 | done | 在工作台直接显示 adapter、来源、active/candidate 和保留案例验收，不用从日志推断知识是否可用 | 116 tests passed；真实核心显示 829 active / 0 candidate / 5 of 5；桌面与 390px Browser 无横向溢出、console 无 error，诊断提交生成 D-04 | 不需要用户提供材料 |
| 41 中文经营判断工作台 | done | 让诊断、判断、动作和回看成为主流程，把证据与治理降为可展开审计层 | 119 tests passed；真实核心 829 active / 0 candidate / 5 of 5；1280、768、390 px 无横向溢出，console 无 error，诊断与回看提交可用 | 不需要用户提供材料 |
| 42 保留案例验收底账 | done | 将 5 / 5 总数下钻为逐案例、逐规则、逐错误的只读验收记录 | 121 tests passed；真实核心五条案例全部通过；1280 与 390 px 无横向溢出，console 无 error，诊断提交可用 | 不需要用户提供材料 |
| 43 日常使用收口 | done | 在工作台显示最近判断、待回看、已回看，并在每张行动卡标出回看状态 | 123 tests passed；真实核心 829 active / 0 candidate / 5 of 5；1280 与 390 px 无横向溢出，console 无 error，诊断和回看可用 | 不需要用户提供材料 |
| 44 知识版本历史 | done | 将最近知识索引运行展示为只读升级账本，区分已启用、候选和拒绝 | 125 tests passed；真实核心显示知识版本历史；1280 与 390 px 无横向溢出，console 无 error | 不需要用户提供材料 |
| 45 MVP 日常运行入口 | done | 在工作台固定每日使用路径，并补充日常运行手册 | 127 tests passed；真实核心显示 MVP 就绪和下一步提示；1280 与 390 px 无横向溢出，console 无 error | 不需要用户提供材料 |
| 46 入口重排与内联手册 | done | 将单页工作台入口拆成使用手册、快速诊断、回看队列、治理复盘四个并列功能项 | 129 tests passed；真实核心显示四入口和怎么使用；1280 与 390 px 无横向溢出，console 无 error | 不需要用户提供材料 |
| 52 Chat-first 工作台外壳 | done | 将网页降级为展示板，明确对话才是总入口，OpenDesign 只做渲染参考 | `f34bf3e`；169 tests passed；`/context-packets` 跳回开放输入锚点 | 不需要用户提供材料 |
| 53 干净初始态 | done | 清零预备状态，无真实输入时只提示流程和使用办法，不展示假案例、空回看或空治理 | `f840fc2`；169 tests passed；本地 DB 行动卡/回看/Case Unit 已清零 | 不需要用户提供材料 |

## 当前检查点

当前节点：`干净初始态完成`

整体 MVP 进度：`100%`

目标：让网页只做干净流程投影；没有真实输入时，不展示任何预备案例、空回看或空治理。

当前状态：工作台显示 `等待材料`、`把材料丢进来`、`对话交接`、`怎么使用` 和必要输入框；真实行动卡出现后才显示回看，真实候选出现后才显示治理。

下一步：用真实链接、截图文字或表格摘要跑 5 到 10 个 Case Unit / Decision Card 回看样本；样本稳定后再设计规则修订草案。

是否需要用户提供材料：不需要用户提供材料。
