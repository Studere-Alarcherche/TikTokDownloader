from fastapi.testclient import TestClient

from commerce_one.core.db import connect, initialize_schema
from commerce_one.judgment.decision_card import (
    DecisionCardInput,
    EvidenceItem,
    GapItem,
    build_decision_card,
    save_decision_card,
)
from commerce_one.judgment.decision_review import (
    CaseUnitReviewNoteInput,
    DecisionReviewInput,
    KnowledgeSourceReviewNoteInput,
    RuleCandidateProcessingInput,
    RuleReviewNoteInput,
    save_case_unit_review_note,
    save_knowledge_source_review_note,
    save_rule_candidate_processing,
    save_rule_review_note,
    save_decision_review,
)
from commerce_one.judgment.rule_guard import ProposedAction, RuleGuardInput
from commerce_one.knowledge.cards import KnowledgeCard
from commerce_one.knowledge.retrieval import RetrievedKnowledge
from commerce_one.web.app import create_app, render_decision_cards_page


def _write_strict_ai_knowledge(root):
    for dirname in (
        "00_core",
        "01_router",
        "02_concepts",
        "03_rules",
        "04_skills",
        "06_packs",
    ):
        (root / dirname).mkdir(parents=True)
    broad_terms = (
        "链接不动 改SKU 曝光 花费 下降 衰败 投产 放量 点击率 转化率 "
        "订单 亏损 竞品 降价 主图 SKU 最近动作"
    )
    (root / "00_core" / "database-core.yaml").write_text(
        "---\ndatabase_core:\n  id: pdd-ai-first-judgement-core\n",
        encoding="utf-8",
    )
    (root / "01_router" / "router-index.yaml").write_text(
        f"---\nrouters:\n- id: all_routes\n  query_triggers: [{broad_terms}]\n",
        encoding="utf-8",
    )
    (root / "02_concepts" / "metric-index.yaml").write_text(
        f"---\nmetrics:\n- id: linked_metrics\n  definition: {broad_terms}\n",
        encoding="utf-8",
    )
    (root / "03_rules" / "action-guards.yaml").write_text(
        f"---\nguards:\n- id: all_guards\n  rule: {broad_terms}\n",
        encoding="utf-8",
    )
    (root / "03_rules" / "rule-index.yaml").write_text(
        f"---\nrules:\n- id: all_rules\n  rule: {broad_terms}\n",
        encoding="utf-8",
    )
    (root / "04_skills" / "pdd-link-diagnosis.skill.yaml").write_text(
        f"""---
skill:
  id: pdd-link-diagnosis
  name: 拼多多链接诊断
  scenario: link_diagnosis
query_terms:
- {broad_terms}
""",
        encoding="utf-8",
    )
    (root / "06_packs" / "link-diagnosis.pack.yaml").write_text(
        f"""---
pack:
  id: link-diagnosis
  scenario: 拼多多链接诊断
query_terms:
- {broad_terms}
""",
        encoding="utf-8",
    )


def test_home_page_renders_recent_decision_card_without_bi_dashboard(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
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
                    forbidden_outputs=[],
                    required_evidence=[],
                    suggested_output_slot=[],
                    citation_text="先诊断后动作。",
                    source_path="docs/R-08.md",
                )
            ],
            review_after_hours=48,
            diagnosis_rule_id="D-01",
            match_reasons=["点击率稳定", "转化率下降"],
            retrieved_knowledge=[
                RetrievedKnowledge(
                    document_id="2bbcede25454d4162b44487524ba86a6d",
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

    with connect(db_path) as conn:
        initialize_schema(conn)
        save_decision_card(conn, card)

    response = TestClient(create_app(db_path)).get("/")

    assert response.status_code == 200
    assert "当前更像价格/SKU 承接压力，不优先判断主图问题。" in response.text
    assert "当前不该做强动作，先补齐关键证据。" in response.text
    assert "K-R08-001" in response.text
    assert "SK-04 数据诊断" in response.text
    assert "命中：曝光、转化率" in response.text
    assert "判断上下文" in response.text
    assert "命中主题：数据诊断" in response.text
    assert "判断原则" in response.text
    assert "来源底账" in response.text
    assert "/knowledge/SK-04.md" in response.text
    assert "<summary>依据</summary>" in response.text
    assert "scale_spend" in response.text
    assert "命中原因" in response.text
    assert "点击率稳定" in response.text
    assert f'action="/decision-cards/{card.id}/reviews"' in response.text
    assert "BI" not in response.text


def test_home_page_empty_state_guides_first_diagnosis(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    with connect(db_path) as conn:
        initialize_schema(conn)

    response = TestClient(create_app(db_path)).get("/")

    assert response.status_code == 200
    assert "等待材料" in response.text
    assert "把材料丢进来" in response.text
    assert "对话交接" in response.text
    assert "最近判断 0" not in response.text
    assert "待回看 0" not in response.text
    assert "已回看 0" not in response.text
    assert "当前判断" not in response.text
    assert "暂无 decision cards" not in response.text


def test_home_page_renders_mvp_operating_entry(tmp_path):
    page = render_decision_cards_page(
        [],
        knowledge_health={
            "status": "active",
            "acceptance_passed": True,
            "acceptance_passed_count": 5,
            "acceptance_total_count": 5,
        },
    )

    assert "MVP 就绪" in page
    assert "当前入口" in page
    assert "1 录入链接现象" in page
    assert "2 只执行一个主动作" in page
    assert "3 48 小时后回看" in page
    assert "下一步：积累真实回看样本" in page


def test_home_page_separates_single_page_features_at_entry(tmp_path):
    page = render_decision_cards_page(
        [],
        knowledge_health={
            "status": "active",
            "acceptance_passed": True,
            "acceptance_passed_count": 5,
            "acceptance_total_count": 5,
        },
    )

    assert "单页工作台" in page
    assert "开放输入" in page
    assert "使用手册" in page
    assert "快速诊断" in page
    assert "回看队列" not in page
    assert "治理复盘" not in page
    assert 'href="#context-artifact-shell"' in page
    assert 'href="#usage-guide"' in page
    assert 'href="#diagnosis-title"' in page
    assert 'href="#decision-cards"' not in page
    assert 'href="#governance-title"' not in page


def test_home_page_renders_ppt_style_chat_first_hero(tmp_path):
    page = render_decision_cards_page(
        [],
        knowledge_health={
            "status": "active",
            "acceptance_passed": True,
            "acceptance_passed_count": 5,
            "acceptance_total_count": 5,
        },
    )

    assert 'class="workbench-hero"' in page
    assert "把材料丢进来" in page
    assert "AI 负责读材料、澄清、输出和归档" in page
    assert "PPT式结果" in page
    assert "人工确认" in page
    assert "后台处理" in page


def test_get_context_packets_redirects_to_open_input(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    with connect(db_path) as conn:
        initialize_schema(conn)

    response = TestClient(create_app(db_path)).get(
        "/context-packets",
        follow_redirects=False,
    )

    assert response.status_code == 307
    assert response.headers["location"] == "/#context-artifact-shell"


def test_home_page_renders_compact_usage_manual(tmp_path):
    page = render_decision_cards_page([])

    assert 'id="usage-guide"' in page
    assert "怎么使用" in page
    assert "先看知识状态" in page
    assert "录入当前链接现象" in page
    assert "只执行一个主动作" in page
    assert "48 小时后记录回看" in page


def test_home_page_operating_entry_prioritizes_pending_reviews(tmp_path):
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
                has_profit=False,
                has_sku_mix=False,
                has_recent_actions=True,
            ),
            knowledge_cards=[],
            review_after_hours=48,
        )
    )

    page = render_decision_cards_page(
        [card.as_dict()],
        knowledge_health={
            "status": "active",
            "acceptance_passed": True,
            "acceptance_passed_count": 5,
            "acceptance_total_count": 5,
        },
    )

    assert "下一步：优先回看 1 张待回看" in page


def test_home_page_summarizes_pending_and_reviewed_decision_cards(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    pending_card = build_decision_card(
        DecisionCardInput(
            target_id="pending-target",
            own_link_id="pending-link",
            problem_type="structured_diagnosis",
            judgment="当前先补证据。",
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
        )
    )
    reviewed_card = build_decision_card(
        DecisionCardInput(
            target_id="reviewed-target",
            own_link_id="reviewed-link",
            problem_type="structured_diagnosis",
            judgment="当前可以小动作验证。",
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
        save_decision_card(conn, pending_card)
        save_decision_card(conn, reviewed_card)
        save_decision_review(
            conn,
            DecisionReviewInput(
                decision_card_id=reviewed_card.id,
                outcome="improved",
                action_executed=True,
                observed_metrics="转化率回升",
                notes="动作有效",
            ),
        )

    response = TestClient(create_app(db_path)).get("/")

    assert response.status_code == 200
    assert "最近判断 2" in response.text
    assert "待回看 1" in response.text
    assert "已回看 1" in response.text
    assert "待回看" in response.text
    assert "已回看 · 改善" in response.text


def test_home_page_uses_chinese_first_workbench_tokens(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"

    with connect(db_path) as conn:
        initialize_schema(conn)

    response = TestClient(create_app(db_path)).get("/")

    assert response.status_code == 200
    assert "经营判断工作台" in response.text
    assert '"PingFang SC"' in response.text
    assert '"Hiragino Sans GB"' in response.text
    assert '"SFMono-Regular"' in response.text
    assert "font-size: 14px" in response.text
    assert "--surface: #ffffff;" in response.text
    assert "background-size: 56px 56px;" in response.text
    assert "--accent: #002fa7;" in response.text
    assert 'font-family: "IBM Plex Mono"' not in response.text
    assert "暂无依据回看数据。" not in response.text
    assert "暂无规则回看数据。" not in response.text
    assert "修订候选" not in response.text
    assert "暂无修订候选。" not in response.text


def test_home_page_hides_result_and_governance_sections_until_real_input(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    with connect(db_path) as conn:
        initialize_schema(conn)

    response = TestClient(create_app(db_path)).get("/")

    diagnosis_position = response.text.index('aria-labelledby="diagnosis-title"')

    assert diagnosis_position > response.text.index("对话交接")
    assert 'aria-label="经营判断结果"' not in response.text
    assert "治理与复盘" not in response.text


def test_decision_card_prioritizes_action_rail_before_supporting_details(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    card = build_decision_card(
        DecisionCardInput(
            target_id="target",
            own_link_id="link",
            problem_type="structured_diagnosis",
            judgment="先判断当前状态。",
            evidence=[EvidenceItem(source="metrics", summary="这是证据。")],
            gaps=[GapItem(field="profit", reason="这是缺口。")],
            proposed_actions=[],
            rule_context=RuleGuardInput(
                has_profit=False,
                has_sku_mix=True,
                has_recent_actions=True,
            ),
            knowledge_cards=[],
            review_after_hours=48,
        )
    )
    with connect(db_path) as conn:
        initialize_schema(conn)
        save_decision_card(conn, card)

    response = TestClient(create_app(db_path)).get("/")
    card_html = response.text[response.text.index('<article class="decision-card') :]

    assert card_html.index('<div class="label">判断</div>') < card_html.index(
        '<div class="label">动作</div>'
    )
    assert card_html.index('<div class="label">动作</div>') < card_html.index(
        '<div class="label">禁止</div>'
    )
    assert card_html.index('<div class="label">禁止</div>') < card_html.index(
        '<div class="label">回看</div>'
    )
    assert card_html.index('<div class="label">回看</div>') < card_html.index(
        "<summary>证据</summary>"
    )
    assert card_html.index("<summary>证据</summary>") < card_html.index(
        "<summary>缺口</summary>"
    )
    assert card_html.index("<summary>缺口</summary>") < card_html.index(
        "<summary>依据</summary>"
    )
    assert '<details class="support-detail">' in card_html


def test_governance_reports_use_accessible_native_disclosures(tmp_path):
    page = render_decision_cards_page(
        [
            {
                "id": "dc-test",
                "target_id": "manual",
                "own_link_id": "link-a",
                "judgment": "等待真实回看。",
                "diagnosis_rule_id": "D-00",
                "match_reasons": [],
                "evidence": [],
                "gaps": [],
                "proposed_actions": [],
                "business_forbidden_actions": [],
                "knowledge_cards": [],
                "retrieved_knowledge": [],
            }
        ]
    )

    assert '<section class="governance" aria-labelledby="governance-title">' in (
        page
    )
    assert page.count('<details class="governance-module"') == 5
    assert "<summary>Case Unit 候选" in page
    assert "<summary>修订候选" in page
    assert "<summary>知识版本历史" in page
    assert "<summary>依据回看" in page
    assert "<summary>规则回看" in page


def test_home_page_renders_rule_effect_report(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    card = build_decision_card(
        DecisionCardInput(
            target_id="target",
            own_link_id="link",
            problem_type="structured_diagnosis",
            judgment="当前更像混合状态。",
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
            diagnosis_rule_id="D-04",
            match_reasons=["竞品变化包含降价", "最近动作包含提高投产"],
        )
    )
    with connect(db_path) as conn:
        initialize_schema(conn)
        save_decision_card(conn, card)
        save_decision_review(
            conn,
            DecisionReviewInput(
                decision_card_id=card.id,
                outcome="improved",
                action_executed=True,
            ),
        )
        save_decision_review(
            conn,
            DecisionReviewInput(
                decision_card_id=card.id,
                outcome="worse",
                action_executed=True,
            ),
        )
        save_rule_review_note(
            conn,
            RuleReviewNoteInput(
                rule_id="D-04",
                review_status="needs_more_samples",
                note="还不能判断 D-04 是否过宽",
            ),
        )

    response = TestClient(create_app(db_path)).get("/")

    assert response.status_code == 200
    assert "规则回看" in response.text
    assert "D-04" in response.text
    assert "回看数" in response.text
    assert "改善" in response.text
    assert "恶化" in response.text
    assert "样本不足" in response.text
    assert "人工复盘" in response.text
    assert "需要补样本" in response.text
    assert "还不能判断 D-04 是否过宽" in response.text
    assert 'action="/rules/D-04/review-notes"' in response.text


def test_home_page_renders_knowledge_source_review_report(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    card = build_decision_card(
        DecisionCardInput(
            target_id="target",
            own_link_id="link",
            problem_type="structured_diagnosis",
            judgment="当前先观察。",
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
    with connect(db_path) as conn:
        initialize_schema(conn)
        save_decision_card(conn, card)
        save_decision_review(
            conn,
            DecisionReviewInput(
                decision_card_id=card.id,
                outcome="improved",
                action_executed=True,
            ),
        )

    response = TestClient(create_app(db_path)).get("/")

    assert response.status_code == 200
    assert "依据回看" in response.text
    assert "SK-04 数据诊断" in response.text
    assert "/knowledge/SK-04.md" in response.text
    assert "回看数" in response.text
    assert "改善" in response.text
    assert "样本不足" in response.text


def test_home_page_renders_knowledge_source_review_note_and_form(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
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
            retrieved_knowledge=[
                RetrievedKnowledge(
                    document_id="source-04",
                    layer="stable",
                    title="数据诊断",
                    topic="数据诊断",
                    status="稳定逻辑",
                    snippet="不能只看单项指标。",
                    source_path="/knowledge/SK-04.md",
                    matched_terms=["转化率"],
                    score=8,
                    is_temporal=False,
                )
            ],
        )
    )
    with connect(db_path) as conn:
        initialize_schema(conn)
        save_decision_card(conn, card)
        save_decision_review(
            conn,
            DecisionReviewInput(
                decision_card_id=card.id,
                outcome="improved",
                action_executed=True,
            ),
        )
        save_knowledge_source_review_note(
            conn,
            KnowledgeSourceReviewNoteInput(
                document_id="source-04",
                review_status="possibly_outdated",
                note="平台规则需要重新核对",
            ),
        )

    response = TestClient(create_app(db_path)).get("/")

    assert response.status_code == 200
    assert "人工复盘：疑似过时" in response.text
    assert "平台规则需要重新核对" in response.text
    assert 'action="/knowledge-sources/source-04/review-notes"' in response.text


def test_post_knowledge_source_review_note_appends_and_renders_latest(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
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
            retrieved_knowledge=[
                RetrievedKnowledge(
                    document_id="source-04",
                    layer="stable",
                    title="数据诊断",
                    topic="数据诊断",
                    status="稳定逻辑",
                    snippet="不能只看单项指标。",
                    source_path="/knowledge/SK-04.md",
                    matched_terms=["转化率"],
                    score=8,
                    is_temporal=False,
                )
            ],
        )
    )
    with connect(db_path) as conn:
        initialize_schema(conn)
        save_decision_card(conn, card)
        save_decision_review(
            conn,
            DecisionReviewInput(
                decision_card_id=card.id,
                outcome="improved",
                action_executed=True,
            ),
        )

    client = TestClient(create_app(db_path))
    response = client.post(
        "/knowledge-sources/source-04/review-notes",
        data={
            "review_status": "revision_candidate",
            "note": "候选修订知识文稿",
        },
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert response.headers["location"] == "/"
    home = client.get("/")
    assert "人工复盘：候选修订" in home.text
    assert "候选修订知识文稿" in home.text


def test_post_knowledge_source_review_note_rejects_invalid_input(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    with connect(db_path) as conn:
        initialize_schema(conn)

    response = TestClient(create_app(db_path)).post(
        "/knowledge-sources/source-04/review-notes",
        data={"review_status": "auto_reweight"},
    )

    assert response.status_code == 400


def test_home_page_renders_rule_revision_candidates(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    card = build_decision_card(
        DecisionCardInput(
            target_id="target",
            own_link_id="link",
            problem_type="structured_diagnosis",
            judgment="当前更像混合状态。",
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
            diagnosis_rule_id="D-04",
            match_reasons=["竞品变化包含降价", "最近动作包含提高投产"],
        )
    )
    with connect(db_path) as conn:
        initialize_schema(conn)
        save_decision_card(conn, card)
        save_decision_review(
            conn,
            DecisionReviewInput(
                decision_card_id=card.id,
                outcome="worse",
                action_executed=True,
            ),
        )
        save_rule_review_note(
            conn,
            RuleReviewNoteInput(
                rule_id="D-04",
                review_status="revision_candidate",
                note="规则候选修订",
            ),
        )

    response = TestClient(create_app(db_path)).get("/")

    assert response.status_code == 200
    assert "修订候选" in response.text
    assert "D-04" in response.text
    assert "规则候选修订" in response.text
    assert "恶化" in response.text
    assert "样本不足" in response.text
    assert 'action="/rules/D-04/candidate-processing"' in response.text


def test_home_page_renders_rule_candidate_processing(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    with connect(db_path) as conn:
        initialize_schema(conn)
        save_rule_review_note(
            conn,
            RuleReviewNoteInput(
                rule_id="D-04",
                review_status="revision_candidate",
                note="规则候选修订",
            ),
        )
        save_rule_candidate_processing(
            conn,
            RuleCandidateProcessingInput(
                rule_id="D-04",
                processing_status="reviewed",
                note="已经人工复盘",
            ),
        )

    response = TestClient(create_app(db_path)).get("/")

    assert response.status_code == 200
    assert "处理状态" in response.text
    assert "已复盘" in response.text
    assert "已经人工复盘" in response.text
    assert 'action="/rules/D-04/candidate-processing"' in response.text


def test_post_rule_review_note_appends_and_renders_latest_note(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    card = build_decision_card(
        DecisionCardInput(
            target_id="target",
            own_link_id="link",
            problem_type="structured_diagnosis",
            judgment="当前更像混合状态。",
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
            diagnosis_rule_id="D-04",
            match_reasons=["竞品变化包含降价", "最近动作包含提高投产"],
        )
    )
    with connect(db_path) as conn:
        initialize_schema(conn)
        save_decision_card(conn, card)
        save_decision_review(
            conn,
            DecisionReviewInput(
                decision_card_id=card.id,
                outcome="improved",
                action_executed=True,
            ),
        )

    client = TestClient(create_app(db_path))
    response = client.post(
        "/rules/D-04/review-notes",
        data={"review_status": "revision_candidate", "note": "规则候选修订"},
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert response.headers["location"] == "/"
    home = client.get("/")
    assert "候选修订" in home.text
    assert "规则候选修订" in home.text


def test_post_rule_candidate_processing_appends_and_renders_latest_status(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    with connect(db_path) as conn:
        initialize_schema(conn)
        save_rule_review_note(
            conn,
            RuleReviewNoteInput(
                rule_id="D-04",
                review_status="revision_candidate",
                note="规则候选修订",
            ),
        )

    client = TestClient(create_app(db_path))
    response = client.post(
        "/rules/D-04/candidate-processing",
        data={
            "processing_status": "draft_created",
            "note": "已形成修订草案",
        },
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert response.headers["location"] == "/"
    home = client.get("/")
    assert "已形成修订草案" in home.text
    assert "处理记录：已形成修订草案" in home.text


def test_post_rule_candidate_processing_rejects_invalid_input(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    with connect(db_path) as conn:
        initialize_schema(conn)

    response = TestClient(create_app(db_path)).post(
        "/rules/D-04/candidate-processing",
        data={"processing_status": "auto_rewrite"},
    )

    assert response.status_code == 400


def test_home_page_renders_case_unit_governance_queue(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    client = TestClient(create_app(db_path))
    client.post(
        "/case-units",
        data={
            "material_text": "近3天曝光下降，点击率稳定，转化率下降。",
            "question": "这条链接要不要继续烧？",
            "action_taken": "先补利润和 SKU 成交结构，今天不放量。",
            "lesson": "证据不足时只做补证据动作。",
            "outcome_label": "review_pending",
        },
    )
    with connect(db_path) as conn:
        initialize_schema(conn)
        save_case_unit_review_note(
            conn,
            CaseUnitReviewNoteInput(
                case_id="CASE-WEB-001",
                review_status="knowledge_candidate",
                note="可以整理成知识候选",
            ),
        )

    response = client.get("/")

    assert response.status_code == 200
    assert "Case Unit 候选" in response.text
    assert "CASE-WEB-001" in response.text
    assert "判断这条链接当前是否可以继续投入。" in response.text
    assert "证据不足时只做补证据动作。" in response.text
    assert "治理状态：知识候选" in response.text
    assert "可以整理成知识候选" in response.text
    assert 'action="/case-units/CASE-WEB-001/review-notes"' in response.text


def test_post_case_unit_review_note_appends_and_renders_latest_status(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    client = TestClient(create_app(db_path))
    client.post(
        "/case-units",
        data={
            "material_text": "近3天曝光下降，点击率稳定，转化率下降。",
            "question": "这条链接要不要继续烧？",
            "action_taken": "先补利润和 SKU 成交结构，今天不放量。",
            "lesson": "证据不足时只做补证据动作。",
            "outcome_label": "review_pending",
        },
    )

    response = client.post(
        "/case-units/CASE-WEB-001/review-notes",
        data={
            "review_status": "reviewed",
            "note": "已经复盘，暂不进入正式知识库",
        },
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert response.headers["location"] == "/"
    home = client.get("/")
    assert "治理状态：已复盘" in home.text
    assert "已经复盘，暂不进入正式知识库" in home.text


def test_post_case_unit_review_note_rejects_invalid_status(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    with connect(db_path) as conn:
        initialize_schema(conn)

    response = TestClient(create_app(db_path)).post(
        "/case-units/CASE-WEB-001/review-notes",
        data={"review_status": "auto_promote_to_knowledge"},
    )

    assert response.status_code == 400


def test_post_rule_review_note_rejects_invalid_input(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    with connect(db_path) as conn:
        initialize_schema(conn)

    response = TestClient(create_app(db_path)).post(
        "/rules/D-04/review-notes",
        data={"review_status": "auto_fix"},
    )

    assert response.status_code == 400


def test_home_page_syncs_and_reports_local_knowledge_library(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    knowledge_root = tmp_path / "知识库"
    sop_dir = knowledge_root / "06-底层逻辑与SOP"
    sop_dir.mkdir(parents=True)
    (sop_dir / "SOP-06-数据诊断.md").write_text(
        """---
title: "数据诊断｜可复用SOP"
topic: "数据诊断"
status: "可复用SOP"
---
# 数据诊断
""",
        encoding="utf-8",
    )

    response = TestClient(create_app(db_path, knowledge_root=knowledge_root)).get("/")

    assert response.status_code == 200
    assert "知识索引已连接" in response.text
    assert "pdd-legacy-markdown-v1" in response.text
    assert "内置 manifest" in response.text
    assert ">1<" in response.text
    assert "未配置" in response.text
    assert "sop 1" in response.text
    assert str(knowledge_root) in response.text
    assert "保留案例明细" not in response.text


def test_home_page_reports_ai_judgment_yaml_connection(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    knowledge_root = tmp_path / "AI经营判断核心"
    _write_strict_ai_knowledge(knowledge_root)

    response = TestClient(create_app(db_path, knowledge_root=knowledge_root)).get("/")

    assert response.status_code == 200
    assert "全部验收通过" in response.text
    assert "pdd-ai-judgment-yaml-v1" in response.text
    assert "内置 manifest" in response.text
    assert ">7<" in response.text
    assert ">0<" in response.text
    assert "5 / 5" in response.text
    assert "保留案例明细" in response.text
    assert "知识版本历史" not in response.text
    assert "已启用" not in response.text
    assert "pdd-ai-judgment-yaml-v1" in response.text
    assert "竞品降价叠加提投产后的混合状态" in response.text
    assert "点击率稳定但转化下降时不优先改主图" in response.text
    assert "曝光和花费同步下降不能直接判衰败" in response.text
    assert "点击率下降但转化稳定时不优先改价" in response.text
    assert "亏损有单但变量不清时保持保守" in response.text
    assert response.text.count('class="acceptance-status passed"') == 5


def test_home_page_renders_knowledge_index_run_history(tmp_path):
    page = render_decision_cards_page(
        [
            {
                "id": "dc-test",
                "target_id": "manual",
                "own_link_id": "link-a",
                "judgment": "等待真实回看。",
                "diagnosis_rule_id": "D-00",
                "match_reasons": [],
                "evidence": [],
                "gaps": [],
                "proposed_actions": [],
                "business_forbidden_actions": [],
                "knowledge_cards": [],
                "retrieved_knowledge": [],
            }
        ],
        knowledge_run_history=[
            {
                "run_id": "kir_rejected",
                "source_format": "ai_judgment_yaml_v2",
                "adapter_id": "custom-v2",
                "manifest_origin": "external",
                "status": "rejected",
                "document_count": 4,
                "layer_counts": {"router": 2},
                "acceptance_passed_count": 0,
                "acceptance_total_count": 5,
                "error_message": "missing guard",
                "created_at": "2026-06-15 11:00:00",
                "activated_at": "",
            },
            {
                "run_id": "kir_active",
                "source_format": "ai_judgment_yaml_v1",
                "adapter_id": "pdd-ai-judgment-yaml-v1",
                "manifest_origin": "built_in",
                "status": "active",
                "document_count": 829,
                "layer_counts": {"guard": 14, "skill": 18},
                "acceptance_passed_count": 5,
                "acceptance_total_count": 5,
                "error_message": "",
                "created_at": "2026-06-15 10:00:00",
                "activated_at": "2026-06-15 10:01:00",
            },
        ],
    )

    assert "知识版本历史" in page
    assert "kir_rejected" in page
    assert "拒绝" in page
    assert "missing guard" in page
    assert "0 / 5" in page
    assert "kir_active" in page
    assert "已启用" in page
    assert "829" in page
    assert "guard 14 · skill 18" in page


def test_home_page_reports_rejected_strict_knowledge_sync(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    knowledge_root = tmp_path / "AI经营判断核心"
    core_dir = knowledge_root / "00_core"
    router_dir = knowledge_root / "01_router"
    core_dir.mkdir(parents=True)
    router_dir.mkdir(parents=True)
    (core_dir / "database-core.yaml").write_text(
        "---\ndatabase_core:\n  id: incomplete\n",
        encoding="utf-8",
    )
    (router_dir / "router-index.yaml").write_text(
        "---\nrouters:\n- id: traffic_drop\n  query_triggers: [掉量]\n",
        encoding="utf-8",
    )

    response = TestClient(create_app(db_path, knowledge_root=knowledge_root)).get("/")

    assert response.status_code == 200
    assert "知识验收失败" in response.text
    assert "全部验收通过" not in response.text
    assert "CANDIDATE" in response.text
    assert ">2<" in response.text
    assert "保留案例明细" in response.text
    assert response.text.count('class="acceptance-status not-run"') == 5
    assert "结构验收未通过，未运行答案验收" in response.text


def test_home_page_reports_invalid_knowledge_connection_without_stale_count(
    tmp_path,
):
    db_path = tmp_path / "commerce-one.sqlite3"
    missing_root = tmp_path / "missing"
    with connect(db_path) as conn:
        initialize_schema(conn)
        conn.execute(
            """
            insert into knowledge_documents (
              id, layer, title, body, source_path, content_sha256,
              source_modified_at
            ) values (
              'stale', 'skill', '旧知识', '旧内容',
              '/missing/旧知识.md', 'old', 0
            )
            """
        )
        conn.commit()

    response = TestClient(create_app(db_path, knowledge_root=missing_root)).get("/")

    assert response.status_code == 200
    assert "本地知识库连接失败" in response.text
    assert "知识索引已连接" not in response.text
    assert str(missing_root) in response.text


def test_home_page_reports_unconfigured_knowledge_library(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"

    response = TestClient(create_app(db_path)).get("/")

    assert response.status_code == 200
    assert "本地知识库未连接" in response.text
    assert 'aria-label="知识健康状态"' in response.text
    assert "保留案例明细" not in response.text


def test_acceptance_ledger_marks_historical_run_without_case_records():
    page = render_decision_cards_page(
        [],
        knowledge_health={
            "status": "active",
            "acceptance_passed": True,
            "acceptance_passed_count": 5,
            "acceptance_total_count": 5,
            "acceptance_cases": [],
        },
    )

    assert "保留案例明细" in page
    assert "该次运行未冻结逐案例明细" in page
    assert 'class="acceptance-status passed"' not in page


def test_knowledge_search_endpoint_returns_routed_documents(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    knowledge_root = tmp_path / "知识库"
    sop_dir = knowledge_root / "06-底层逻辑与SOP"
    sop_dir.mkdir(parents=True)
    (sop_dir / "SOP-06-数据诊断.md").write_text(
        """---
title: "数据诊断｜可复用SOP"
topic: "数据诊断"
status: "可复用SOP"
---
# 数据诊断

曝光、点击率、转化率、花费和订单必须联动判断。
""",
        encoding="utf-8",
    )

    client = TestClient(create_app(db_path, knowledge_root=knowledge_root))
    response = client.get(
        "/knowledge/search",
        params={"q": "曝光下降，点击率稳定，转化率下降"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["route"]["topics"] == ["数据诊断"]
    assert payload["results"][0]["title"] == "数据诊断｜可复用SOP"


def test_home_page_renders_structured_diagnosis_form(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"

    with connect(db_path) as conn:
        initialize_schema(conn)

    response = TestClient(create_app(db_path)).get("/")

    assert response.status_code == 200
    assert '<form method="post" action="/decision-cards">' in response.text
    assert 'name="sample_days"' in response.text
    assert 'name="impressions_trend"' in response.text
    assert 'name="ctr_trend"' in response.text
    assert 'name="conversion_trend"' in response.text
    assert 'name="orders_trend"' in response.text
    assert 'name="roi_trend"' in response.text
    assert 'name="spend_trend"' in response.text
    assert 'name="competitor_change"' in response.text
    assert 'name="recent_action"' in response.text
    assert 'name="notes"' in response.text
    assert 'name="has_profit"' in response.text
    assert 'name="has_sku_mix"' in response.text
    assert 'name="has_recent_actions"' in response.text
    assert 'name="has_competitor_evidence"' in response.text


def test_home_page_renders_context_to_artifact_shell(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"

    with connect(db_path) as conn:
        initialize_schema(conn)

    response = TestClient(create_app(db_path)).get("/")

    assert response.status_code == 200
    assert 'id="context-artifact-shell"' in response.text
    assert 'method="post" action="/context-packets"' in response.text
    assert 'name="material_text"' in response.text
    assert 'name="question"' in response.text
    assert "开放输入" in response.text
    assert "澄清问题" in response.text
    assert "规范成品" in response.text
    assert "确认沉淀" in response.text
    assert "对话交接" in response.text
    assert "你只管给真实语境" in response.text
    assert "最多 5 层澄清" in response.text
    assert "确认后才进入 Case Unit" in response.text


def test_post_context_packet_preview_renders_draft_artifact(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    client = TestClient(create_app(db_path))

    response = client.post(
        "/context-packets",
        data={
            "material_text": "近3天曝光下降，点击率稳定，转化率下降。",
            "question": "这条链接要不要继续烧？",
        },
    )

    assert response.status_code == 200
    assert "Material Card" in response.text
    assert "MAT-WEB-001" in response.text
    assert "判断这条链接当前是否可以继续投入。" in response.text
    assert "decision_card_json" in response.text
    assert "draft" in response.text
    assert "canonical JSON/YAML 先于 HTML/PPT/OpenDesign" in response.text


def test_post_context_packet_preview_blocks_vague_question(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    client = TestClient(create_app(db_path))

    response = client.post(
        "/context-packets",
        data={
            "material_text": "后台截图里订单下降。",
            "question": "帮我看看",
        },
    )

    assert response.status_code == 200
    assert "需要先澄清" in response.text
    assert "你要判断的是哪条链接、哪个 SKU 或哪个店铺？" in response.text
    assert "artifact_generation_before_clarification" in response.text
    assert "未生成规范成品" in response.text


def test_post_case_unit_confirm_persists_preview_without_writing_knowledge(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    client = TestClient(create_app(db_path))

    response = client.post(
        "/case-units",
        data={
            "material_text": "近3天曝光下降，点击率稳定，转化率下降。",
            "question": "这条链接要不要继续烧？",
            "action_taken": "先补利润和 SKU 成交结构，今天不放量。",
            "lesson": "证据不足时只做补证据动作。",
            "outcome_label": "review_pending",
            "note": "用户确认可作为临时案例沉淀",
        },
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert response.headers["location"] == "/"
    with connect(db_path) as conn:
        initialize_schema(conn)
        case_row = conn.execute("select * from case_units").fetchone()
        knowledge_count = conn.execute(
            "select count(*) from knowledge_documents"
        ).fetchone()[0]

    assert case_row is not None
    assert case_row["case_id"] == "CASE-WEB-001"
    assert case_row["artifact_id"] == "ART-WEB-001"
    assert case_row["problem"] == "判断这条链接当前是否可以继续投入。"
    assert "今天不放量" in case_row["action_taken"]
    assert "证据不足" in case_row["lesson"]
    assert knowledge_count == 0

    home = client.get("/")
    assert "最新 Case Unit" in home.text
    assert "CASE-WEB-001" in home.text
    assert "判断这条链接当前是否可以继续投入。" in home.text
    assert "证据不足时只做补证据动作。" in home.text


def test_post_case_unit_confirm_rejects_blocked_clarification(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    client = TestClient(create_app(db_path))

    response = client.post(
        "/case-units",
        data={
            "material_text": "后台截图里订单下降。",
            "question": "帮我看看",
            "action_taken": "先放量",
            "lesson": "不应该沉淀",
            "outcome_label": "review_pending",
        },
    )

    assert response.status_code == 400
    assert "clarification required before creating case unit" in response.text
    with connect(db_path) as conn:
        initialize_schema(conn)
        case_count = conn.execute("select count(*) from case_units").fetchone()[0]
    assert case_count == 0


def test_post_structured_diagnosis_creates_decision_card(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    knowledge_root = tmp_path / "知识库"
    skill_dir = knowledge_root / "04-Skills"
    skill_dir.mkdir(parents=True)
    (skill_dir / "SK-04-数据诊断.md").write_text(
        """---
title: "数据诊断"
topic: "数据诊断"
status: "规范化电商 Skill"
---
# 数据诊断

曝光、点击率、转化率、订单需要联动判断。
""",
        encoding="utf-8",
    )

    client = TestClient(create_app(db_path, knowledge_root=knowledge_root))
    response = client.post(
        "/decision-cards",
        data={
            "target_id": "bbq-paper",
            "own_link_id": "link-a",
            "sample_days": "3",
            "impressions_trend": "down",
            "ctr_trend": "flat",
            "conversion_trend": "down",
            "orders_trend": "down",
            "roi_trend": "up",
            "spend_trend": "unknown",
            "competitor_change": "同规格降价",
            "recent_action": "前两天提过投产",
            "notes": "主图未改",
            "has_recent_actions": "on",
            "has_competitor_evidence": "on",
        },
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert response.headers["location"] == "/"

    home = client.get("/")
    assert "bbq-paper / link-a" in home.text
    assert "D-04" in home.text
    assert "价格压力与投产调整后的规模收缩混合状态" in home.text
    assert "只测试一个主销 SKU 的价格或优惠承接" in home.text
    assert "利润未知时不要继续烧、放量或提投产" in home.text
    assert "近3天曝光下降" in home.text
    assert "近3天点击率稳定" in home.text
    assert "近3天转化率下降" in home.text
    assert "竞品同规格降价" in home.text
    assert "最近动作前两天提过投产" in home.text
    assert "利润未知，不能判断是否继续烧、放量或提投产。" in home.text
    assert "SKU 成交结构缺失，不能判断低价 SKU 或主销 SKU 是否被影响。" in home.text
    assert "SK-04 数据诊断" in home.text
    assert "竞品变化包含降价" in home.text
    assert "最近动作包含提高投产" in home.text


def test_post_review_appends_and_renders_latest_result(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    card = build_decision_card(
        DecisionCardInput(
            target_id="target",
            own_link_id="link",
            problem_type="structured_diagnosis",
            judgment="当前先观察。",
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
            match_reasons=["未命中已定义的组合规则"],
        )
    )
    with connect(db_path) as conn:
        initialize_schema(conn)
        save_decision_card(conn, card)

    client = TestClient(create_app(db_path))
    response = client.post(
        f"/decision-cards/{card.id}/reviews",
        data={
            "outcome": "improved",
            "action_executed": "on",
            "observed_metrics": "转化率回升 8%",
            "notes": "只调整主销 SKU 优惠",
        },
        follow_redirects=False,
    )

    assert response.status_code == 303
    assert response.headers["location"] == "/"
    home = client.get("/")
    assert "结果：改善" in home.text
    assert "动作：已执行" in home.text
    assert "转化率回升 8%" in home.text
    assert "只调整主销 SKU 优惠" in home.text


def test_post_review_rejects_invalid_outcome(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    with connect(db_path) as conn:
        initialize_schema(conn)
        conn.execute(
            """
            insert into decision_cards (
              id, target_id, own_link_id, problem_type, payload_json
            ) values ('dc_test', 'target', 'link', 'test', '{}')
            """
        )
        conn.commit()

    response = TestClient(create_app(db_path)).post(
        "/decision-cards/dc_test/reviews",
        data={"outcome": "great"},
    )

    assert response.status_code == 400


def test_post_review_rejects_missing_decision_card(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    with connect(db_path) as conn:
        initialize_schema(conn)

    response = TestClient(create_app(db_path)).post(
        "/decision-cards/dc_missing/reviews",
        data={"outcome": "inconclusive"},
    )

    assert response.status_code == 404
