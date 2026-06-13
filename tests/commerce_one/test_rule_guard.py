from commerce_one.judgment.rule_guard import (
    ProposedAction,
    RuleGuardInput,
    evaluate_actions,
)


def test_rule_guard_blocks_strong_spend_actions_without_profit():
    result = evaluate_actions(
        RuleGuardInput(has_profit=False, has_sku_mix=True, has_recent_actions=True),
        [
            ProposedAction(
                action_type="scale_spend",
                text="继续烧并放量",
                primary_variable="ad_spend",
                observation_window="48h",
                rollback_condition="roi drops",
            )
        ],
    )

    assert result.allowed is False
    assert result.forbidden_actions == ["scale_spend"]
    assert "missing profit blocks scale_spend" in result.violations


def test_rule_guard_blocks_low_price_pollution_judgment_without_sku_mix():
    result = evaluate_actions(
        RuleGuardInput(has_profit=True, has_sku_mix=False, has_recent_actions=True),
        [
            ProposedAction(
                action_type="judge_low_price_sku_pollution",
                text="判断低价 SKU 污染",
                primary_variable="sku_mix",
                observation_window="3d",
                rollback_condition="not an action",
            )
        ],
    )

    assert result.allowed is False
    assert result.forbidden_actions == ["judge_low_price_sku_pollution"]
    assert "missing SKU mix blocks low price SKU pollution judgment" in result.violations


def test_rule_guard_marks_multi_variable_actions_high_risk():
    result = evaluate_actions(
        RuleGuardInput(has_profit=True, has_sku_mix=True, has_recent_actions=True),
        [
            ProposedAction(
                action_type="change_image",
                text="改主图",
                primary_variable="main_image",
                observation_window="48h",
                rollback_condition="ctr drops",
            ),
            ProposedAction(
                action_type="change_price",
                text="改价",
                primary_variable="price",
                observation_window="48h",
                rollback_condition="profit drops",
            ),
        ],
    )

    assert result.allowed is False
    assert "multiple primary variables in one decision is high risk" in result.violations


def test_rule_guard_requires_action_review_contract():
    result = evaluate_actions(
        RuleGuardInput(has_profit=True, has_sku_mix=True, has_recent_actions=True),
        [
            ProposedAction(
                action_type="single_sku_discount_test",
                text="只测试主销 SKU 优惠承接",
                primary_variable="main_sku_price",
                observation_window="",
                rollback_condition="",
            )
        ],
    )

    assert result.allowed is False
    assert "single_sku_discount_test missing observation_window" in result.violations
    assert "single_sku_discount_test missing rollback_condition" in result.violations


def test_rule_guard_blocks_human_action_attribution_without_recent_actions():
    result = evaluate_actions(
        RuleGuardInput(has_profit=True, has_sku_mix=True, has_recent_actions=False),
        [
            ProposedAction(
                action_type="attribute_change_to_recent_action",
                text="判断数据变化来自前天调投产",
                primary_variable="diagnosis",
                observation_window="48h",
                rollback_condition="not an action",
            )
        ],
    )

    assert result.allowed is False
    assert result.forbidden_actions == ["attribute_change_to_recent_action"]
    assert (
        "missing recent actions blocks human action attribution"
        in result.violations
    )


def test_rule_guard_blocks_aggressive_link_actions_with_short_sample():
    result = evaluate_actions(
        RuleGuardInput(
            has_profit=True,
            has_sku_mix=True,
            has_recent_actions=True,
            sample_days=2,
        ),
        [
            ProposedAction(
                action_type="wash_link",
                text="洗链接",
                primary_variable="link_strategy",
                observation_window="7d",
                rollback_condition="orders fail to recover",
            )
        ],
    )

    assert result.allowed is False
    assert result.forbidden_actions == ["wash_link"]
    assert "sample period too short blocks wash_link" in result.violations
