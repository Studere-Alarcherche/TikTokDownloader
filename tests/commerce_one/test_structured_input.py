from commerce_one.judgment.structured_input import (
    StructuredDiagnosisInput,
    compile_structured_diagnosis,
)


def test_structured_diagnosis_normalizes_trends_and_builds_search_text():
    diagnosis = StructuredDiagnosisInput(
        target_id="bbq-paper",
        own_link_id="link-a",
        sample_days="3",
        impressions_trend="down",
        ctr_trend="flat",
        conversion_trend="down",
        orders_trend="down",
        roi_trend="up",
        spend_trend="unknown",
        competitor_change="同规格降价",
        recent_action="前两天提过投产",
        notes="主图未改",
        has_profit=False,
        has_sku_mix=False,
        has_recent_actions=True,
        has_competitor_evidence=True,
    )

    compiled = compile_structured_diagnosis(diagnosis)

    assert compiled.sample_days == 3
    assert "曝光下降" in compiled.search_text
    assert "点击率稳定" in compiled.search_text
    assert "转化率下降" in compiled.search_text
    assert "竞品同规格降价" in compiled.search_text
    assert "最近动作前两天提过投产" in compiled.search_text
    assert compiled.rule_context.sample_days == 3


def test_structured_diagnosis_falls_back_and_reports_evidence_gaps():
    diagnosis = StructuredDiagnosisInput(
        target_id="",
        own_link_id="",
        sample_days="invalid",
        impressions_trend="unexpected",
        ctr_trend="unknown",
        conversion_trend="unknown",
        orders_trend="unknown",
        roi_trend="unknown",
        spend_trend="unknown",
        competitor_change="",
        recent_action="",
        notes="",
        has_profit=False,
        has_sku_mix=False,
        has_recent_actions=False,
        has_competitor_evidence=False,
    )

    compiled = compile_structured_diagnosis(diagnosis)

    assert compiled.sample_days == 3
    assert compiled.target_id == "manual"
    assert compiled.own_link_id == "link"
    assert compiled.trends["impressions"] == "unknown"
    assert [gap.field for gap in compiled.gaps] == [
        "profit",
        "sku_mix",
        "recent_actions",
        "competitor_evidence",
    ]
