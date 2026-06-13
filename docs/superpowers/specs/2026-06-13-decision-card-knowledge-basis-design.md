# Decision Card Knowledge Basis Design

## Goal

让判断卡直接携带本地运营知识库的检索依据，同时保持“业务判断在前、知识依据在后”的产品边界。

## Boundaries

- `KnowledgeCard` 继续承担固定风险护栏，不替换、不删除。
- `RetrievedKnowledge` 承担本地知识库依据，记录标题、层级、来源路径、命中词和匹配分数。
- 检索结果不能自动生成判断、动作或禁止项，只能解释和约束已经形成的判断。
- `temporal_rule` 只能作为辅助依据，不能排在稳定逻辑、SOP、Skill 之前。
- 判断卡没有检索依据时仍可正常生成，保持现有调用兼容。

## Data Flow

1. 上游根据运营现象形成查询文本。
2. `retrieve_knowledge` 从已同步的 `knowledge_documents` 中返回排序结果。
3. 调用方将结果作为 `retrieved_knowledge` 传给 `DecisionCardInput`。
4. `build_decision_card` 保留硬护栏卡，并将本地检索结果序列化到 `basis`。
5. Web 视图在“依据”区显示知识层级、标题、命中词和可追溯来源路径。

## Output Shape

每条本地依据包含：

- `document_id`
- `title`
- `layer`
- `topic`
- `source_path`
- `matched_terms`
- `score`
- `is_temporal`

固定护栏卡继续使用现有 `knowledge_card_id`、`source_report` 和 `citation_text` 字段。两类依据通过 `basis_type` 区分。

## Testing

- 单元测试验证判断卡同时序列化固定护栏与本地知识依据。
- Web 测试验证本地依据显示标题、层级、命中词和来源路径。
- 全量测试保证旧调用方不传 `retrieved_knowledge` 时行为不变。

