from commerce_one.core.db import connect, initialize_schema
from commerce_one.judgment.decision_card import (
    DecisionCardInput,
    EvidenceItem,
    GapItem,
    build_decision_card,
    save_decision_card,
)
from commerce_one.judgment.rule_guard import ProposedAction, RuleGuardInput
from commerce_one.knowledge.cards import KnowledgeCard
from commerce_one.knowledge.retrieval import RetrievedKnowledge


def test_initialize_schema_creates_decision_cards_table(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"

    with connect(db_path) as conn:
        initialize_schema(conn)
        rows = conn.execute(
            "select name from sqlite_master where type = 'table'"
        ).fetchall()

    table_names = {row["name"] for row in rows}
    assert "decision_cards" in table_names


def test_build_decision_card_outputs_answer_first_and_basis_last():
    card = build_decision_card(
        DecisionCardInput(
            target_id="pdd_bbq_paper",
            own_link_id="link-a",
            problem_type="action_decision",
            judgment="当前更像价格/SKU 承接压力，不优先判断主图问题。",
            evidence=[
                EvidenceItem(
                    source="backend_metrics",
                    summary="点击率稳定但转化率下降。",
                )
            ],
            gaps=[
                GapItem(
                    field="sku_mix",
                    reason="缺 SKU 成交结构，不能判断低价 SKU 是否污染。",
                )
            ],
            proposed_actions=[
                ProposedAction(
                    action_type="scale_spend",
                    text="继续烧并放量",
                    primary_variable="ad_spend",
                    observation_window="48h",
                    rollback_condition="roi drops",
                )
            ],
            rule_context=RuleGuardInput(
                has_profit=False,
                has_sku_mix=False,
                has_recent_actions=True,
            ),
            knowledge_cards=[
                KnowledgeCard(
                    id="K-R08-001",
                    source_report="R-08",
                    title="先有诊断，后有动作",
                    problem_type="action_decision",
                    principle="动作必须有阶段、证据、损失上限和回退方案。",
                    forbidden_outputs=["看到掉量就直接降投产"],
                    required_evidence=["利润"],
                    suggested_output_slot=["判断", "禁止", "回看"],
                    citation_text="先诊断后动作。",
                    source_path="docs/R-08.md",
                )
            ],
            review_after_hours=48,
        )
    )

    payload = card.as_dict()

    assert payload["section_order"] == [
        "判断",
        "证据",
        "缺口",
        "动作",
        "禁止",
        "回看",
        "依据",
    ]
    assert payload["judgment"] == "当前更像价格/SKU 承接压力，不优先判断主图问题。"
    assert payload["recommended_action"] == "当前不该做强动作，先补齐关键证据。"
    assert "scale_spend" in payload["forbidden_actions"]
    assert payload["basis"][0]["knowledge_card_id"] == "K-R08-001"
    assert payload["review_plan"]["review_after_hours"] == 48


def test_save_decision_card_persists_json_payload(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    card = build_decision_card(
        DecisionCardInput(
            target_id="pdd_bbq_paper",
            own_link_id="link-a",
            problem_type="action_decision",
            judgment="当前只适合补证据。",
            evidence=[],
            gaps=[],
            proposed_actions=[],
            rule_context=RuleGuardInput(
                has_profit=True,
                has_sku_mix=True,
                has_recent_actions=True,
            ),
            knowledge_cards=[],
            review_after_hours=48,
        )
    )

    with connect(db_path) as conn:
        initialize_schema(conn)
        decision_card_id = save_decision_card(conn, card)
        row = conn.execute(
            "select target_id, own_link_id, payload_json from decision_cards where id = ?",
            (decision_card_id,),
        ).fetchone()

    assert row["target_id"] == "pdd_bbq_paper"
    assert row["own_link_id"] == "link-a"
    assert '"judgment": "当前只适合补证据。"' in row["payload_json"]


def test_build_decision_card_includes_local_knowledge_basis():
    card = build_decision_card(
        DecisionCardInput(
            target_id="pdd_bbq_paper",
            own_link_id="link-a",
            problem_type="action_decision",
            judgment="当前先补齐利润和 SKU 结构。",
            evidence=[],
            gaps=[],
            proposed_actions=[],
            rule_context=RuleGuardInput(
                has_profit=False,
                has_sku_mix=False,
                has_recent_actions=True,
            ),
            knowledge_cards=[
                KnowledgeCard(
                    id="K-R08-001",
                    source_report="R-08",
                    title="先有诊断，后有动作",
                    problem_type="action_decision",
                    principle="先诊断后动作。",
                    forbidden_outputs=[],
                    required_evidence=["利润"],
                    suggested_output_slot=["依据"],
                    citation_text="先诊断后动作。",
                    source_path="docs/R-08.md",
                )
            ],
            review_after_hours=48,
            retrieved_knowledge=[
                RetrievedKnowledge(
                    document_id="SK-04",
                    layer="skill",
                    title="数据诊断",
                    topic="数据诊断",
                    status="规范化电商 Skill",
                    snippet="曝光、点击率、转化率需要联动判断。",
                    source_path="/knowledge/SK-04.md",
                    score=120,
                    matched_terms=["曝光", "转化率"],
                    is_temporal=False,
                )
            ],
        )
    )

    payload = card.as_dict()

    assert payload["basis"][0]["basis_type"] == "guard"
    assert payload["basis"][1]["basis_type"] == "local_knowledge"
    assert payload["basis"][1]["source_path"] == "/knowledge/SK-04.md"
    assert payload["basis"][1]["matched_terms"] == ["曝光", "转化率"]


def test_build_decision_card_includes_judgment_context_from_local_knowledge():
    card = build_decision_card(
        DecisionCardInput(
            target_id="pdd_bbq_paper",
            own_link_id="link-a",
            problem_type="action_decision",
            judgment="当前先补齐利润和 SKU 结构。",
            evidence=[],
            gaps=[],
            proposed_actions=[],
            rule_context=RuleGuardInput(
                has_profit=False,
                has_sku_mix=False,
                has_recent_actions=True,
            ),
            knowledge_cards=[],
            review_after_hours=48,
            retrieved_knowledge=[
                RetrievedKnowledge(
                    document_id="SK-04",
                    layer="skill",
                    title="数据诊断",
                    topic="数据诊断",
                    status="规范化电商 Skill",
                    snippet="曝光、点击率、转化率需要联动判断。缺少利润和 SKU 成交结构时不要给强动作。",
                    source_path="/knowledge/SK-04.md",
                    score=120,
                    matched_terms=["曝光", "转化率", "利润", "SKU"],
                    is_temporal=False,
                )
            ],
        )
    )

    payload = card.as_dict()

    assert payload["judgment_context"]["topics"] == ["数据诊断"]
    assert payload["judgment_context"]["principles"][0]["title"] == "数据诊断"
    assert (
        "利润未知时不能给继续烧、放量或提投产结论。"
        in payload["judgment_context"]["forbidden_boundaries"]
    )
    assert payload["judgment_context"]["source_refs"][0]["source_path"] == (
        "/knowledge/SK-04.md"
    )


def test_build_decision_card_feeds_explicit_gaps_into_judgment_context():
    card = build_decision_card(
        DecisionCardInput(
            target_id="pdd_bbq_paper",
            own_link_id="link-a",
            problem_type="action_decision",
            judgment="当前先补证据。",
            evidence=[],
            gaps=[
                GapItem(
                    field="profit",
                    reason="利润未知，不能判断是否值得扩大投入。",
                )
            ],
            proposed_actions=[],
            rule_context=RuleGuardInput(
                has_profit=False,
                has_sku_mix=True,
                has_recent_actions=True,
            ),
            knowledge_cards=[],
            review_after_hours=48,
            retrieved_knowledge=[
                RetrievedKnowledge(
                    document_id="SK-04",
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
        )
    )

    payload = card.as_dict()

    assert payload["judgment_context"]["evidence_gaps"] == [
        "利润未知，不能判断是否值得扩大投入。",
        "缺少 SKU 成交结构时不能判断低价 SKU 或主销 SKU 是否被影响。",
    ]


def test_build_decision_card_feeds_forbidden_actions_into_judgment_context():
    card = build_decision_card(
        DecisionCardInput(
            target_id="target",
            own_link_id="link",
            problem_type="structured_diagnosis",
            judgment="当前先补证据。",
            evidence=[],
            gaps=[],
            proposed_actions=[],
            rule_context=RuleGuardInput(
                has_profit=True,
                has_sku_mix=True,
                has_recent_actions=True,
            ),
            knowledge_cards=[],
            review_after_hours=48,
            business_forbidden_actions=[
                "不要因为订单下降直接判定衰败。",
            ],
            retrieved_knowledge=[
                RetrievedKnowledge(
                    document_id="SK-03",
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
        )
    )

    payload = card.as_dict()

    assert payload["judgment_context"]["forbidden_boundaries"] == [
        "不要因为订单下降直接判定衰败。",
        "利润未知时不能给继续烧、放量或提投产结论。",
    ]


def test_build_decision_card_includes_rule_id_and_business_forbidden_actions():
    card = build_decision_card(
        DecisionCardInput(
            target_id="target",
            own_link_id="link",
            problem_type="structured_diagnosis",
            judgment="当前更像规模收缩。",
            evidence=[],
            gaps=[],
            proposed_actions=[],
            rule_context=RuleGuardInput(
                has_profit=True,
                has_sku_mix=True,
                has_recent_actions=True,
            ),
            knowledge_cards=[],
            review_after_hours=48,
            diagnosis_rule_id="D-02",
            match_reasons=["曝光下降", "花费下降", "点击率稳定"],
            business_forbidden_actions=[
                "不要因为掉量直接判衰败",
                "不要因为掉量直接判衰败",
            ],
        )
    )

    payload = card.as_dict()

    assert payload["diagnosis_rule_id"] == "D-02"
    assert payload["match_reasons"] == ["曝光下降", "花费下降", "点击率稳定"]
    assert payload["forbidden_actions"] == ["不要因为掉量直接判衰败"]
