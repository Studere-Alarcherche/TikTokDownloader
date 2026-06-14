from __future__ import annotations

from dataclasses import dataclass

from commerce_one.judgment.rule_guard import ProposedAction
from commerce_one.judgment.structured_input import CompiledDiagnosis


COMMON_FORBIDDEN = ["不要同时改图、改价、改 SKU、改投产"]


@dataclass(frozen=True)
class DiagnosisResult:
    rule_id: str
    judgment: str
    proposed_actions: list[ProposedAction]
    forbidden_actions: list[str]
    match_reasons: list[str]


def diagnose_combination(compiled: CompiledDiagnosis) -> DiagnosisResult:
    trends = compiled.trends
    search_text = compiled.search_text

    if _has_competitor_price_drop(search_text) and _has_raised_roi(search_text):
        return DiagnosisResult(
            rule_id="D-04",
            judgment="当前更像价格压力与投产调整后的规模收缩混合状态。",
            proposed_actions=[
                ProposedAction(
                    action_type="test_primary_sku_offer",
                    text="补齐利润和 SKU 结构后，只测试一个主销 SKU 的价格或优惠承接。",
                    primary_variable="primary_sku_offer",
                    observation_window="48h",
                    rollback_condition="转化率或单笔利润继续下降",
                )
            ],
            forbidden_actions=COMMON_FORBIDDEN
            + ["利润未知时不要继续烧、放量或提投产"],
            match_reasons=[
                "竞品变化包含降价",
                "最近动作包含提高投产",
            ],
        )

    if trends["ctr"] == "flat" and trends["conversion"] == "down":
        return DiagnosisResult(
            rule_id="D-01",
            judgment="当前更像点击后的价格、SKU 或详情承接压力，不优先判断主图问题。",
            proposed_actions=[
                ProposedAction(
                    action_type="inspect_post_click_conversion",
                    text="先检查 SKU 承接、价格和详情，只验证一个主要变量。",
                    primary_variable="post_click_conversion",
                    observation_window="48h",
                    rollback_condition="转化率继续下降",
                )
            ],
            forbidden_actions=COMMON_FORBIDDEN + ["不要优先改主图"],
            match_reasons=["点击率稳定", "转化率下降"],
        )

    if (
        trends["impressions"] == "down"
        and trends["spend"] == "down"
        and trends["ctr"] == "flat"
    ):
        return DiagnosisResult(
            rule_id="D-02",
            judgment="当前更像曝光和花费同步下降造成的规模收缩，不能直接判定链接衰败。",
            proposed_actions=[
                ProposedAction(
                    action_type="collect_scale_contraction_evidence",
                    text="先补齐行业、竞品和最近动作对照，再判断是否需要调整推广。",
                    primary_variable="external_and_action_evidence",
                    observation_window="48h",
                    rollback_condition="补证据后不支持规模收缩假设",
                )
            ],
            forbidden_actions=COMMON_FORBIDDEN
            + ["不要因为掉量直接判衰败", "不要直接降投产续命"],
            match_reasons=["曝光下降", "花费下降", "点击率稳定"],
        )

    if trends["ctr"] == "down" and trends["conversion"] == "flat":
        return DiagnosisResult(
            rule_id="D-03",
            judgment="当前优先检查主图或流量匹配，不先判断价格承接问题。",
            proposed_actions=[
                ProposedAction(
                    action_type="inspect_click_quality",
                    text="先检查主图点击表现和流量词匹配，只验证一个主要变量。",
                    primary_variable="click_quality",
                    observation_window="48h",
                    rollback_condition="点击率继续下降",
                )
            ],
            forbidden_actions=COMMON_FORBIDDEN + ["不要优先改价"],
            match_reasons=["点击率下降", "转化率稳定"],
        )

    return DiagnosisResult(
        rule_id="D-00",
        judgment="当前不做强动作，先补齐关键证据。",
        proposed_actions=[],
        forbidden_actions=COMMON_FORBIDDEN,
        match_reasons=["未命中已定义的组合规则"],
    )


def _has_competitor_price_drop(text: str) -> bool:
    return "竞品" in text and "降价" in text


def _has_raised_roi(text: str) -> bool:
    return "投产" in text and any(word in text for word in ("提高", "提过", "调高"))
