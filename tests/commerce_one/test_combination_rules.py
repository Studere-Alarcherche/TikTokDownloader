from commerce_one.judgment.combination_rules import diagnose_combination
from commerce_one.judgment.structured_input import (
    StructuredDiagnosisInput,
    compile_structured_diagnosis,
)


def _compiled(
    *,
    impressions: str = "unknown",
    ctr: str = "unknown",
    conversion: str = "unknown",
    orders: str = "unknown",
    roi: str = "unknown",
    spend: str = "unknown",
    competitor_change: str = "",
    recent_action: str = "",
):
    return compile_structured_diagnosis(
        StructuredDiagnosisInput(
            target_id="target",
            own_link_id="link",
            sample_days="3",
            impressions_trend=impressions,
            ctr_trend=ctr,
            conversion_trend=conversion,
            orders_trend=orders,
            roi_trend=roi,
            spend_trend=spend,
            competitor_change=competitor_change,
            recent_action=recent_action,
            notes="",
            has_profit=False,
            has_sku_mix=False,
            has_recent_actions=bool(recent_action),
            has_competitor_evidence=bool(competitor_change),
        )
    )


def test_d04_mixed_price_and_roi_adjustment_has_highest_priority():
    result = diagnose_combination(
        _compiled(
            ctr="flat",
            conversion="down",
            competitor_change="同规格降价",
            recent_action="前两天提高投产",
        )
    )

    assert result.rule_id == "D-04"
    assert "价格压力" in result.judgment
    assert "投产调整" in result.judgment
    assert len(result.proposed_actions) == 1
    assert result.match_reasons == [
        "竞品变化包含降价",
        "最近动作包含提高投产",
    ]


def test_d01_stable_ctr_and_down_conversion_prioritizes_post_click_pressure():
    result = diagnose_combination(_compiled(ctr="flat", conversion="down"))

    assert result.rule_id == "D-01"
    assert "承接压力" in result.judgment
    assert "不要优先改主图" in result.forbidden_actions


def test_d02_impressions_and_spend_down_with_stable_ctr_is_scale_contraction():
    result = diagnose_combination(
        _compiled(impressions="down", spend="down", ctr="flat")
    )

    assert result.rule_id == "D-02"
    assert "规模收缩" in result.judgment
    assert "不要因为掉量直接判衰败" in result.forbidden_actions


def test_d03_down_ctr_and_stable_conversion_checks_creative_or_traffic_match():
    result = diagnose_combination(_compiled(ctr="down", conversion="flat"))

    assert result.rule_id == "D-03"
    assert "主图或流量匹配" in result.judgment
    assert "不要优先改价" in result.forbidden_actions


def test_d00_keeps_conservative_fallback():
    result = diagnose_combination(_compiled())

    assert result.rule_id == "D-00"
    assert result.proposed_actions == []
    assert result.judgment == "当前不做强动作，先补齐关键证据。"
    assert result.match_reasons == ["未命中已定义的组合规则"]
