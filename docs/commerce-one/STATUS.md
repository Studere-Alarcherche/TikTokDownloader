# STATUS

## 当前状态

当前节点：`Clean Workbench Empty State 完成`

上一节点：`Chat-first Workbench Shell 完成`

整体 MVP 进度：`100%`

Context-to-Artifact vNext 进度：`100%`

进度按能力域加权，不按提交数计算：

- 数据与 canonical facts：20% / 20%
- 本地知识连接：20% / 20%
- 判断与护栏：25% / 25%
- 回看与治理：20% / 20%
- 真实案例验收与日常使用收口：15% / 15%

验证证据：

```bash
uv run pytest tests/commerce_one -q
# 169 passed
```

## vNext 当前方向

- 保留现有 829 个本地知识单元、Judgment Layer、Decision Card、规则护栏和治理账本。
- 重做开放输入前段：Material Card、Context Packet、Canonical Artifact、Confirmation、Case Unit。
- 前端只作为 interaction shell；canonical JSON/YAML 先于 HTML/PPT/OpenDesign 渲染。
- 未确认输出不得进入正式知识库，原始材料不可变，每个 artifact 必须带 `source_refs`。

vNext 已完成节点：

- 节点 41：Context-to-Artifact vNext 契约冻结。
- 节点 42：File Governance Guard。
- 节点 43：Material Card Compiler。
- 节点 44：Context Packet Builder。
- 节点 44b：Clarification Gate 显式恢复。
- 节点 45：Canonical Artifact Wrapper。
- 节点 46：Confirmation + Case Unit Archive。
- 节点 47：Context-to-Artifact Web Shell。
- 节点 48：Case Unit Web Confirmation。
- 节点 49：Case Unit Governance Queue。
- 节点 50：vNext Build Snapshot。
- 节点 51：Chat-first Intake Protocol。
- 节点 52：Chat-first Workbench Shell。
- 节点 53：Clean Workbench Empty State。

当前方向修正：

- 用户入口回到 Chat-first：用户只需要丢材料、说目标、回答必要澄清和确认结果。
- 本地文件入口固定为 `data/materials/00_inbox/`；用户说明材料含义后，AI 按类型读取。
- AI 后台负责读取 `query-intake.yaml`、拆意图、路由 skill、套 guard、生成成品、归档候选。
- 前端只保留薄壳：状态、投影、待确认、待回看和治理队列。
- 给用户看的输出优先采用 PPT式成品，而不是长网页。
- 工作台空首页只提示流程和使用办法；没有真实输入时不显示行动卡、回看队列、空治理表或演示案例。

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
- Judgment Layer 方向文档。
- rule_guard 最小护栏：
  - 缺利润时禁止强投放动作。
  - 缺 SKU 成交结构时禁止判断低价 SKU 污染。
  - 缺最近操作记录时禁止归因人为动作。
  - 样本周期不足时禁止洗链接等强动作。
  - 多变量动作标记高风险。
  - 动作缺回看或回退条件时标记不可执行。
- knowledge_cards 最小闭环：
  - `knowledge_cards` SQLite 表。
  - `seeds/knowledge_cards.json` 初始判断依据卡。
  - `import_knowledge_cards` 幂等导入。
  - `query_knowledge_cards` 按 `problem_type` 查询。
- decision_card 最小闭环：
  - `decision_cards` SQLite 表。
  - 固定输出顺序：判断、证据、缺口、动作、禁止、回看、依据。
  - `build_decision_card` 接入 `rule_guard` 和 `knowledge_cards`。
  - `save_decision_card` 保存结构化 JSON payload。
- 本地 Web App 行动卡渲染：
  - FastAPI 入口 `commerce_one.web.server:app`。
  - 首页读取最近 `decision_cards`。
  - 页面按判断、证据、缺口、动作、禁止、回看、依据渲染。
  - Industrial 风格：黑底、等宽字体、1px 边框、绿色信号色。
- 真实运营知识库连接：
  - 主知识源指向现有 Obsidian 拼多多运营知识库。
  - `knowledge_documents` 保存可重建只读索引。
  - 已同步并去重 123 份主判断文档。
  - Web App 显示知识库连接状态和分层数量。
  - 临时样例 decision card 已从真实服务移除。
- 问题路由与检索：
  - 根据运营词汇路由到数据诊断、定价利润、链接生命周期等主题。
  - SOP 与 Skill 优先，稳定逻辑次之。
  - 平台时效规则保留但降权并标记 `is_temporal`。
  - `/knowledge/search` 返回来源路径、状态、命中词和分数。
  - 已用真实案例验证召回 SK-04、SK-03、SK-09、SK-01 和对应 SOP。
- Decision Card 真实知识依据：
  - `DecisionCardInput` 可接收 `RetrievedKnowledge`。
  - `basis` 同时区分固定护栏依据和本地知识库依据。
  - Web 行动卡显示知识编号、标题、层级、命中词和源文件路径。
  - 依据区改为横跨整张卡片的审计底账，避免长路径挤压执行区。
- 手动经营现象输入：
  - 首页新增经营现象输入区。
  - 支持填写对象、链接、现象。
  - 支持勾选利润、SKU 成交结构、最近操作记录是否已具备。
  - 提交后自动检索本地知识库，生成并保存 decision card。
  - 没有利润或 SKU 结构时，行动卡自动收缩为补证据，不给强动作。
- 结构化快速诊断条：
  - 对象、链接、观察周期同屏填写。
  - 曝光、点击率、转化率、订单、投产、花费使用升/降/平/未知分段控件。
  - 竞品变化、最近动作、补充现象独立记录。
  - 利润、SKU 结构、最近动作、竞品证据作为证据状态。
  - 结构化输入编译成检索文本、Evidence、Gap 和 RuleGuardInput。
  - 桌面与 390px 窄屏均无水平溢出。
- 首批组合诊断规则：
  - `D-04`：竞品降价叠加近期提投产，判断混合状态。
  - `D-01`：点击率稳定、转化下降，优先判断点击后承接压力。
  - `D-02`：曝光和花费同步下降、点击率稳定，优先判断规模收缩。
  - `D-03`：点击率下降、转化稳定，优先检查主图或流量匹配。
  - `D-00`：无组合命中时保持保守补证据。
  - 每条规则最多一个主动作，业务禁止项与 rule_guard 结果去重合并。
- 判断回看闭环：
  - 每条组合规则输出可观察的 `match_reasons`，随 Decision Card 冻结保存。
  - `decision_reviews` 作为独立追加式账本，不覆盖原判断或历史回看。
  - 回看记录包含改善、无变化、恶化、无法判断，以及动作是否执行、指标和备注。
  - Web 行动卡显示最新回看并保留继续追加入口。
  - 当前只积累审计数据，不根据少量结果自动修改组合规则。
- 规则效果只读报告：
  - 按 `diagnosis_rule_id` 汇总回看结果。
  - 显示回看数、改善、无变化、恶化、无法判断和最近回看时间。
  - 少于 5 条回看的规则标记为“样本不足”。
  - Web 首页新增“规则回看”，只展示事实统计，不显示胜率、不自动改规则。
- 规则人工复盘备注：
  - `rule_review_notes` 作为规则级追加式备注账本。
  - 备注绑定 `rule_id`，不绑定单张 Decision Card。
  - 支持继续观察、需要补样本、疑似规则过宽、候选修订四种人工状态。
  - Web 首页在“规则回看”里显示最新人工复盘，并可继续追加备注。
  - 人工备注只表达复盘判断，不自动修改 `D-00` 到 `D-04` 规则。
- 规则修订候选清单：
  - 只收集最新人工复盘状态为“候选修订”的规则。
  - Web 首页新增“修订候选”区块。
  - 候选行显示规则 ID、回看数、改善、恶化、无法判断、样本状态、最新备注和标记时间。
  - 后续备注如果改为继续观察、需要补样本或疑似规则过宽，规则会自动离开候选清单。
  - 当前仍是只读治理队列，不生成新规则、不改写组合规则。
- 候选规则人工处理记录：
  - `rule_candidate_processing` 作为候选规则级追加式处理账本。
  - 支持暂缓、已复盘、已形成修订草案三种人工处理状态。
  - Web 首页在“修订候选”里显示最新处理状态和处理备注。
  - 候选行可继续追加处理记录，最新记录用于当前展示。
  - 处理记录只表达人工治理进度，不生成新规则、不修改 `D-00` 到 `D-04`。
- Judgment Context 可审计上下文：
  - `build_judgment_context` 将本地知识库检索结果压缩成结构化判断上下文。
  - 上下文包含命中主题、判断原则、禁止边界、证据缺口、来源底账和时效风险。
  - Decision Card payload 冻结当次 `judgment_context`，便于之后回看判断依据。
  - Web 行动卡在“依据”区先显示判断上下文，再显示来源底账。
  - 当前只做确定性压缩，不调用外部模型、不改写知识库、不自动修改诊断规则。
- Judgment Context 与显式证据缺口对齐：
  - `build_judgment_context` 支持 `explicit_evidence_gaps`。
  - Decision Card 将自身 `GapItem.reason` 传入上下文。
  - 上下文证据缺口优先展示当前行动卡已确认的缺口，再补充知识库 snippet 推断。
  - 该节点减少“仅因知识文稿提到利润 / SKU 就生成当前缺口”的粗糙判断。
  - 当前仍保留 snippet 推断作为兜底，不改变规则命中和 Web 布局。
- Judgment Context 与显式禁止边界对齐：
  - `build_judgment_context` 支持 `explicit_forbidden_boundaries`。
  - Decision Card 将自身 `forbidden_actions` 传入上下文。
  - 上下文禁止边界优先展示 rule_guard 和组合诊断规则已确认的禁止动作。
  - 知识库 snippet 推断的禁止边界仍作为补充，排在显式边界之后。
  - 当前不翻译动作 ID、不改变 rule_guard 行为、不改变 Web 布局。
- 知识来源与回看结果关联：
  - `list_knowledge_source_review_report` 展开 Decision Card 冻结的 `judgment_context.source_refs`。
  - 按知识来源汇总改善、无变化、恶化、无法判断和最近回看时间。
  - 少于 5 条回看的知识来源标记为“样本不足”。
  - Web 首页新增只读“依据回看”，同时显示来源编号、标题、层级和源文件路径。
  - 当前不计算胜率、不评价知识好坏、不自动调整检索权重或修改知识库。
- 自适应知识连接：
  - 主知识源迁移到 `AI经营判断核心` YAML 数据库。
  - 自动识别 `legacy_markdown_v1` 和 `ai_judgment_yaml_v1`。
  - YAML 按 router、pack、guard、skill、concept、metric、rule 和 output
    拆成 canonical knowledge documents。
  - 真实知识库已从旧索引 123 条迁移为 829 个结构化知识单元。
  - 检索增加分层预算，避免大量 router 或 rule 挤掉 guard、pack 和 skill。
  - 候选解析和校验成功后才替换当前索引；损坏 YAML 不会覆盖有效索引。
  - Web 显示活动格式、真实路径和连接失败状态，不再用陈旧数量伪装已连接。
- 知识来源人工复盘：
  - `knowledge_source_review_notes` 作为来源级追加式人工备注账本。
  - 支持继续使用、需要补样本、疑似过时、候选修订四种状态。
  - 人工状态与事实回看统计分离，不自动改检索权重或知识原文。
  - `依据回看` 显示最新人工判断并允许继续追加记录。
- 受控进化原则：
  - 新因素先检测、提取、压缩和去重，再进入候选索引。
  - 只允许有边界的增删改候选，不允许整库自由重写。
  - 未来候选必须通过固定验收案例，并且严格优于当前版本才允许采用。
  - 被拒绝的候选保留原因，活动版本必须可回退。
- 候选索引与活动索引双槽：
  - `knowledge_documents` 支持 `active` 与 `candidate` 两个索引槽。
  - 默认检索只读取 active，candidate 不会污染当前判断。
  - `knowledge_index_runs` 记录每次知识升级的来源、格式、文档数、分层统计、验收结果和错误原因。
  - 同一个知识单元 ID 可同时存在于 active 和 candidate，主键改为 `(id, index_slot)`。
  - 严格验收失败时保留旧 active，candidate 和 rejected run 留作审计。
  - 真实 `AI经营判断核心` 已通过严格验收：829 个候选单元提升为 active。
- 真实案例答案质量验收：
  - 新增 `answer_acceptance`，把固定结构化经营案例跑成 Decision Card。
  - 验收项覆盖规则编号、判断关键词、证据缺口、推荐动作、禁止动作、依据层、命中理由和回看窗口。
  - 严格知识晋级先跑结构层验收，再跑答案质量验收。
  - 候选知识即使结构层齐全，缺少真实案例所需依据层也会被拒绝。
  - 当前首个保留案例覆盖“竞品降价 + 近期提投产 + 转化下降 + 利润未知 + SKU 缺失”的混合状态。
  - 真实 `AI经营判断核心` 已通过答案质量验收：829 active / 0 candidate。
- 真实案例保留验收集扩展：
  - 默认答案验收集从 1 个案例扩展到 5 个案例。
  - 覆盖竞品降价叠加提投产、点击率稳定但转化下降、曝光与花费同步下降、点击率下降但转化稳定、亏损有单但变量不清五类场景。
  - 每个案例检查最终 Decision Card，不只检查检索结果。
  - 验收项包括规则编号、判断关键词、证据缺口、推荐动作、禁止动作、依据层、命中理由和回看窗口。
  - 知识晋级门复用 `DEFAULT_ANSWER_ACCEPTANCE_CASES`，避免验收案例散落在同步模块里。
  - 真实 `AI经营判断核心` 已通过扩展验收：829 active / 0 candidate。
- 知识适配器 Manifest：
  - 新增独立 `adapter_manifest` 模块，负责知识结构解析契约，不承载业务判断。
  - 优先读取知识库根目录的 `commerce-one-adapter.yaml`，不存在时使用内置 manifest。
  - 内置兼容 `ai_judgment_yaml_v1` 和 `legacy_markdown_v1`，现有知识库无需迁移。
  - 外部 manifest 可声明目录到 canonical layer 的映射、文件扩展名、忽略路径、入口文件和验收套件。
  - 外部 manifest 会校验 schema、层级、扩展名、必需文件、验收套件和路径逃逸。
  - `knowledge_index_runs` 新增 `adapter_id` 与 `manifest_origin`，旧数据库通过加法迁移补齐。
  - 坏 manifest 在创建 candidate run 前失败，不会触碰当前 active。
  - 真实 `AI经营判断核心` 使用内置 `pdd-ai-judgment-yaml-v1`，严格验收后保持 829 active / 0 candidate。
- 知识健康状态条：
  - 工作台首页以六格只读状态条显示知识状态、adapter、manifest 来源、active、candidate 和保留案例验收。
  - manifest 声明默认答案验收集时执行严格同步；旧 Markdown 知识库保持非严格兼容，并明确显示“未配置”。
  - 区分全部验收通过、知识索引已连接、知识验收失败、本地知识库连接失败和未连接状态。
  - 真实 `AI经营判断核心` 显示 `pdd-ai-judgment-yaml-v1`、内置 manifest、829 active、0 candidate、5 / 5。
  - 桌面与 390px 窄屏均无横向溢出；浏览器控制台无错误；诊断提交仍可生成 `D-04` 行动卡。
- 中文经营判断工作台重构：
  - 页面顺序固定为知识健康、快速诊断、经营判断结果、治理与复盘。
  - 中文界面使用系统无衬线字体；规则 ID、数字和路径才使用等宽字体。
  - 正文基线改为 14 / 22 px，中文辅助信息不低于 12 px。
  - 行动卡按判断、动作、禁止、回看排序；证据、缺口和依据改为可展开审计层。
  - 修订候选、依据回看和规则回看收拢到原生折叠治理区。
  - 真实知识库保持 829 active、0 candidate、5 / 5；诊断和回看提交均验证可用。
  - 1280、768 和 390 px 均无横向溢出，平板指标两列、手机单列，控制台无错误，键盘焦点清晰。
- 保留案例验收底账：
  - 严格知识同步在 `acceptance_json` 冻结每条保留案例的标题、状态、预期规则、实际规则、错误和依据层。
  - 结构验收失败时，五条答案案例明确记录为“未运行”，不与答案失败混淆。
  - 工作台知识健康区新增只读折叠明细，逐条显示通过、失败或未运行。
  - 历史运行只有总数而无逐案例记录时，明确显示“该次运行未冻结逐案例明细”。
  - 真实 `AI经营判断核心` 五条案例全部通过；1280 和 390 px 无横向溢出；诊断提交与控制台均正常。
- 日常使用收口：
  - 工作台在行动卡前显示最近判断、待回看、已回看三项日常状态。
  - 每张行动卡头部显示待回看或已回看状态；已回看时同步显示改善、无变化、恶化或无法判断。
  - 空状态从技术占位改为操作提示：先录入链接现象，系统生成判断、动作、禁止和回看。
  - 该节点只增强日常扫描和回看入口，不改变诊断规则、知识检索或规则护栏。
- 知识版本历史：
  - `list_recent_knowledge_index_runs` 将最近知识索引运行压缩成只读摘要。
  - 工作台“治理与复盘”新增“知识版本历史”，显示运行 ID、状态、文档数、层级、验收数、创建时间、启用时间和错误。
  - 历史区能区分已启用、候选、拒绝，不自动回滚、不自动改写知识库。
  - 该节点让未来新文稿、新变量、新 adapter 接入时有版本账本，而不是只看当前状态。
- MVP 日常运行入口：
  - 工作台顶部新增“当前入口”，显示 `MVP 就绪` 或 `MVP 未就绪`。
  - 固定每日使用顺序：录入链接现象、只执行一个主动作、48 小时后回看。
  - 如果存在待回看行动卡，入口优先提示回看数量；否则提示积累真实回看样本。
  - 新增 `docs/commerce-one/DAILY_RUNBOOK.md`，把日常使用步骤、禁止边界和自适应升级规则写成可执行手册。
- 入口重排与内联手册：
  - 工作台保持单页结构，但入口拆成使用手册、快速诊断、回看队列、治理复盘四个并列功能项。
  - 页面内新增“怎么使用”区块，直接说明先看知识状态、录入链接现象、只执行一个主动作、48 小时后回看。
  - `docs/commerce-one/DAILY_RUNBOOK.md` 增加单页工作台说明和页面区域说明。
  - 该节点只优化入口和交互组织，不新增判断逻辑。
- Chat-first 工作台外壳：
  - 首页第一屏改为“把材料丢进来”，明确对话是总入口，网页只是展示板。
  - OpenDesign 只作为渲染和视觉参考，不参与判断逻辑。
  - 入口从复杂功能卡收敛为流程投影：材料、澄清、PPT式结果、人工确认。
  - `/context-packets` 直接回到首页开放输入锚点。
- 干净初始态：
  - 清零本地预备态：行动卡、回看、Case Unit 和处理备注。
  - 无真实输入时，页面顶部显示“等待材料”。
  - 无真实输入时，不渲染“当前判断”、最近判断 0、待回看 0、空治理表或空版本历史。
  - 只有生成真实行动卡或治理候选后，才显示回看队列和治理复盘。
  - 该节点减少假案例、空状态和重复规则对用户注意力的干扰。
- 本地材料入口：
  - 新增 `data/materials/` 作为原始经营材料入口。
  - `00_inbox/` 放用户交给 AI 的原始材料，AI 默认只读。
  - `10_processing/` 放 AI 中间摘要、Material Card、Context Packet。
  - `20_confirmed/` 放用户确认可沉淀的材料。
  - `90_archive/` 放已处理或暂不使用的材料。
  - 真实经营数据默认不提交到 git，只提交目录结构和说明。

## 下一步

下一阶段建议：

- 每天直接在对话里丢真实材料和问题；网页只作为流程提示、结果投影和确认入口。
- 有真实行动卡之后，再出现回看队列；有真实候选之后，再出现治理复盘。
- 等真实回看样本稳定后，再设计人工规则修订草案。
- 如需比较两个知识版本，再从当前“知识版本历史”升级为差异对比视图。

## 阻塞

无。

## 是否需要用户输入

暂时不需要。当前先用你提供的判断原则做工程化护栏。
