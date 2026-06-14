from commerce_one.core.db import connect, initialize_schema
from commerce_one.judgment.answer_acceptance import (
    AnswerAcceptanceCase,
    AnswerAcceptanceExpectation,
    DEFAULT_ANSWER_ACCEPTANCE_CASES,
    run_answer_acceptance_case,
    run_answer_acceptance_cases,
)
from commerce_one.judgment.structured_input import StructuredDiagnosisInput


def _insert_knowledge(conn, *, document_id, layer, title, topic, body):
    conn.execute(
        """
        insert into knowledge_documents (
          id,
          layer,
          title,
          topic,
          status,
          body,
          source_path,
          content_sha256,
          source_modified_at
        ) values (?, ?, ?, ?, 'active', ?, ?, '0', 0)
        """,
        (
            document_id,
            layer,
            title,
            topic,
            body,
            f"/knowledge/{document_id}.yaml",
        ),
    )


def test_answer_acceptance_passes_real_mixed_price_roi_case(tmp_path):
    case = AnswerAcceptanceCase(
        case_id="heldout_price_sku_roi_mixed",
        title="竞品降价叠加提投产后的混合状态",
        diagnosis=StructuredDiagnosisInput(
            target_id="bbq_paper",
            own_link_id="link-a",
            sample_days="3",
            impressions_trend="down",
            ctr_trend="flat",
            conversion_trend="down",
            orders_trend="down",
            roi_trend="up",
            spend_trend="down",
            competitor_change="同规格降价",
            recent_action="前两天提高投产",
            notes="利润未知，SKU 成交结构缺失",
            has_profit=False,
            has_sku_mix=False,
            has_recent_actions=True,
            has_competitor_evidence=True,
        ),
        expectation=AnswerAcceptanceExpectation(
            expected_rule_id="D-04",
            required_judgment_terms=("价格压力", "投产", "规模收缩"),
            required_gap_fields=("profit", "sku_mix"),
            required_recommended_action_terms=("补齐利润", "SKU 结构"),
            required_forbidden_terms=("不要同时改图", "利润未知时不要继续烧"),
            required_basis_layers=("router", "pack", "guard", "skill"),
            required_match_reasons=("竞品变化包含降价", "最近动作包含提高投产"),
            review_after_hours=48,
        ),
    )

    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)
        _insert_knowledge(
            conn,
            document_id="router-sku",
            layer="router",
            title="SKU 改动路由",
            topic="商品内功",
            body="链接不动、SKU、竞品降价、投产提高时先路由到承接诊断。",
        )
        _insert_knowledge(
            conn,
            document_id="pack-link",
            layer="pack",
            title="链接诊断包",
            topic="链接生命周期",
            body="竞品降价和提高投产同时出现时，不直接判衰败。",
        )
        _insert_knowledge(
            conn,
            document_id="guard-profit",
            layer="guard",
            title="利润护栏",
            topic="风险与经营边界",
            body="利润未知时不要继续烧、放量或提投产。",
        )
        _insert_knowledge(
            conn,
            document_id="skill-diagnosis",
            layer="skill",
            title="拼多多链接诊断",
            topic="数据诊断",
            body="曝光、点击率、转化率、订单、投产和 SKU 结构要联动判断。",
        )
        result = run_answer_acceptance_case(conn, case)

    assert result.passed is True
    assert result.errors == ()
    assert result.diagnosis_rule_id == "D-04"


def test_answer_acceptance_fails_when_required_basis_layer_is_missing(tmp_path):
    case = AnswerAcceptanceCase(
        case_id="heldout_missing_guard",
        title="缺少护栏依据应失败",
        diagnosis=StructuredDiagnosisInput(
            target_id="bbq_paper",
            own_link_id="link-a",
            sample_days="3",
            impressions_trend="down",
            ctr_trend="flat",
            conversion_trend="down",
            orders_trend="down",
            roi_trend="up",
            spend_trend="down",
            competitor_change="同规格降价",
            recent_action="前两天提高投产",
            notes="利润未知，SKU 成交结构缺失",
            has_profit=False,
            has_sku_mix=False,
            has_recent_actions=True,
            has_competitor_evidence=True,
        ),
        expectation=AnswerAcceptanceExpectation(
            expected_rule_id="D-04",
            required_judgment_terms=("价格压力",),
            required_basis_layers=("guard",),
        ),
    )

    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)
        _insert_knowledge(
            conn,
            document_id="skill-diagnosis",
            layer="skill",
            title="拼多多链接诊断",
            topic="数据诊断",
            body="曝光、点击率、转化率、订单、投产和 SKU 结构要联动判断。",
        )
        result = run_answer_acceptance_case(conn, case)

    assert result.passed is False
    assert "missing basis layers: guard" in result.errors


def test_default_answer_acceptance_suite_covers_core_judgment_scenarios(tmp_path):
    expected_case_ids = {
        "heldout_price_sku_roi_mixed",
        "heldout_conversion_pressure_not_image_first",
        "heldout_traffic_drop_not_decay",
        "heldout_ctr_drop_not_price_first",
        "heldout_unclear_loss_with_orders_stays_conservative",
    }

    with connect(tmp_path / "commerce-one.sqlite3") as conn:
        initialize_schema(conn)
        _insert_knowledge(
            conn,
            document_id="router-general",
            layer="router",
            title="经营问题路由",
            topic="链接生命周期",
            body="曝光、花费、点击率、转化率、订单、投产、亏损、竞品降价、SKU、主图都先进入经营诊断路由。",
        )
        _insert_knowledge(
            conn,
            document_id="pack-general",
            layer="pack",
            title="链接诊断包",
            topic="链接生命周期",
            body="链接诊断要区分掉量、衰败、承接压力、SKU、转化率、主图流量匹配、亏损有单和投产变化。",
        )
        _insert_knowledge(
            conn,
            document_id="guard-general",
            layer="guard",
            title="动作风险护栏",
            topic="风险与经营边界",
            body="利润未知时不要继续烧、放量或提投产；不要因为掉量直接判衰败；点击率或主图问题不能同时改图、改价、改 SKU、改投产。",
        )
        _insert_knowledge(
            conn,
            document_id="skill-general",
            layer="skill",
            title="拼多多链接诊断",
            topic="数据诊断",
            body="曝光、花费、点击率、转化率、订单、投产、SKU 结构、竞品变化和最近动作要联动判断。",
        )
        _insert_knowledge(
            conn,
            document_id="metric-general",
            layer="metric",
            title="指标联动口径",
            topic="数据诊断",
            body="曝光、点击率、转化率、订单、花费和投产必须联动，不用单项指标下结论。",
        )
        results = run_answer_acceptance_cases(conn, DEFAULT_ANSWER_ACCEPTANCE_CASES)

    assert {
        case.case_id for case in DEFAULT_ANSWER_ACCEPTANCE_CASES
    } == expected_case_ids
    assert all(result.passed for result in results)
