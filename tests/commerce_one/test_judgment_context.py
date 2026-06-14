from commerce_one.judgment.context import build_judgment_context
from commerce_one.knowledge.retrieval import RetrievedKnowledge


def test_build_judgment_context_compresses_retrieved_knowledge():
    context = build_judgment_context(
        [
            RetrievedKnowledge(
                document_id="doc_skill",
                layer="skill",
                title="数据诊断",
                topic="数据诊断",
                status="规范化电商 Skill",
                snippet="曝光、点击率、转化率需要联动判断。缺少利润和 SKU 成交结构时不要给强动作。",
                source_path="/knowledge/SK-04.md",
                score=120,
                matched_terms=["曝光", "转化率", "SKU", "利润"],
                is_temporal=False,
            ),
            RetrievedKnowledge(
                document_id="doc_temporal",
                layer="temporal_rule",
                title="平台规则变化",
                topic="数据诊断",
                status="时效规则",
                snippet="平台规则可能变化，需要复核当前规则。",
                source_path="/knowledge/T-01.md",
                score=20,
                matched_terms=["规则"],
                is_temporal=True,
            ),
        ]
    )

    assert context.as_dict()["topics"] == ["数据诊断"]
    assert context.as_dict()["principles"] == [
        {
            "document_id": "doc_skill",
            "title": "数据诊断",
            "layer": "skill",
            "topic": "数据诊断",
            "summary": "曝光、点击率、转化率需要联动判断。缺少利润和 SKU 成交结构时不要给强动作。",
        }
    ]
    assert "利润未知时不能给继续烧、放量或提投产结论。" in context.as_dict()[
        "forbidden_boundaries"
    ]
    assert "缺少 SKU 成交结构时不能判断低价 SKU 或主销 SKU 是否被影响。" in context.as_dict()[
        "evidence_gaps"
    ]
    assert context.as_dict()["source_refs"][0]["source_path"] == "/knowledge/SK-04.md"
    assert context.as_dict()["temporal_warnings"] == [
        "T-01.md 是时效材料，使用前需要复核当前平台状态。"
    ]


def test_build_judgment_context_returns_empty_serializable_context():
    context = build_judgment_context([])

    assert context.as_dict() == {
        "topics": [],
        "principles": [],
        "forbidden_boundaries": [],
        "evidence_gaps": [],
        "source_refs": [],
        "temporal_warnings": [],
    }


def test_build_judgment_context_prefers_explicit_evidence_gaps():
    context = build_judgment_context(
        [
            RetrievedKnowledge(
                document_id="doc_skill",
                layer="skill",
                title="数据诊断",
                topic="数据诊断",
                status="规范化电商 Skill",
                snippet="缺少 SKU 成交结构时不要判断低价引流。",
                source_path="/knowledge/SK-04.md",
                score=120,
                matched_terms=["SKU"],
                is_temporal=False,
            )
        ],
        explicit_evidence_gaps=["利润未知，不能判断是否值得扩大投入。"],
    )

    assert context.as_dict()["evidence_gaps"] == [
        "利润未知，不能判断是否值得扩大投入。",
        "缺少 SKU 成交结构时不能判断低价 SKU 或主销 SKU 是否被影响。",
    ]


def test_build_judgment_context_prefers_explicit_forbidden_boundaries():
    context = build_judgment_context(
        [
            RetrievedKnowledge(
                document_id="doc_skill",
                layer="skill",
                title="定价利润",
                topic="定价利润",
                status="规范化电商 Skill",
                snippet="利润未知时不要继续烧、放量或提投产。",
                source_path="/knowledge/SK-03.md",
                score=120,
                matched_terms=["利润"],
                is_temporal=False,
            )
        ],
        explicit_forbidden_boundaries=["不要在利润未知时继续放量。"],
    )

    assert context.as_dict()["forbidden_boundaries"] == [
        "不要在利润未知时继续放量。",
        "利润未知时不能给继续烧、放量或提投产结论。",
    ]
