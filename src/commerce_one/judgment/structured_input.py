from __future__ import annotations

from dataclasses import dataclass

from commerce_one.judgment.decision_card import EvidenceItem, GapItem
from commerce_one.judgment.rule_guard import RuleGuardInput


TREND_LABELS = {
    "up": "上升",
    "down": "下降",
    "flat": "稳定",
    "unknown": "未知",
}

METRIC_LABELS = {
    "impressions": "曝光",
    "ctr": "点击率",
    "conversion": "转化率",
    "orders": "订单",
    "roi": "投产",
    "spend": "花费",
}


@dataclass(frozen=True)
class StructuredDiagnosisInput:
    target_id: str
    own_link_id: str
    sample_days: str
    impressions_trend: str
    ctr_trend: str
    conversion_trend: str
    orders_trend: str
    roi_trend: str
    spend_trend: str
    competitor_change: str
    recent_action: str
    notes: str
    has_profit: bool
    has_sku_mix: bool
    has_recent_actions: bool
    has_competitor_evidence: bool


@dataclass(frozen=True)
class CompiledDiagnosis:
    target_id: str
    own_link_id: str
    sample_days: int
    trends: dict[str, str]
    search_text: str
    evidence: list[EvidenceItem]
    gaps: list[GapItem]
    rule_context: RuleGuardInput


def compile_structured_diagnosis(
    diagnosis: StructuredDiagnosisInput,
) -> CompiledDiagnosis:
    sample_days = _sample_days(diagnosis.sample_days)
    trends = {
        "impressions": _trend(diagnosis.impressions_trend),
        "ctr": _trend(diagnosis.ctr_trend),
        "conversion": _trend(diagnosis.conversion_trend),
        "orders": _trend(diagnosis.orders_trend),
        "roi": _trend(diagnosis.roi_trend),
        "spend": _trend(diagnosis.spend_trend),
    }
    evidence = _evidence(diagnosis, sample_days, trends)
    gaps = _gaps(diagnosis)
    search_parts = [item.summary for item in evidence]

    return CompiledDiagnosis(
        target_id=diagnosis.target_id.strip() or "manual",
        own_link_id=diagnosis.own_link_id.strip() or "link",
        sample_days=sample_days,
        trends=trends,
        search_text="；".join(search_parts),
        evidence=evidence,
        gaps=gaps,
        rule_context=RuleGuardInput(
            has_profit=diagnosis.has_profit,
            has_sku_mix=diagnosis.has_sku_mix,
            has_recent_actions=diagnosis.has_recent_actions,
            sample_days=sample_days,
        ),
    )


def _sample_days(value: str) -> int:
    try:
        days = int(value)
    except (TypeError, ValueError):
        return 3
    return days if days > 0 else 3


def _trend(value: str) -> str:
    return value if value in TREND_LABELS else "unknown"


def _evidence(
    diagnosis: StructuredDiagnosisInput,
    sample_days: int,
    trends: dict[str, str],
) -> list[EvidenceItem]:
    evidence = []
    for metric, trend in trends.items():
        if trend == "unknown":
            continue
        evidence.append(
            EvidenceItem(
                source=f"structured_{metric}",
                summary=f"近{sample_days}天{METRIC_LABELS[metric]}{TREND_LABELS[trend]}",
            )
        )
    if diagnosis.competitor_change.strip():
        evidence.append(
            EvidenceItem(
                source="competitor_change",
                summary=f"竞品{diagnosis.competitor_change.strip()}",
            )
        )
    if diagnosis.recent_action.strip():
        evidence.append(
            EvidenceItem(
                source="recent_action",
                summary=f"最近动作{diagnosis.recent_action.strip()}",
            )
        )
    if diagnosis.notes.strip():
        evidence.append(
            EvidenceItem(
                source="manual_notes",
                summary=diagnosis.notes.strip(),
            )
        )
    return evidence


def _gaps(diagnosis: StructuredDiagnosisInput) -> list[GapItem]:
    gaps = []
    if not diagnosis.has_profit:
        gaps.append(
            GapItem(
                field="profit",
                reason="利润未知，不能判断是否继续烧、放量或提投产。",
            )
        )
    if not diagnosis.has_sku_mix:
        gaps.append(
            GapItem(
                field="sku_mix",
                reason="SKU 成交结构缺失，不能判断低价 SKU 或主销 SKU 是否被影响。",
            )
        )
    if not diagnosis.has_recent_actions:
        gaps.append(
            GapItem(
                field="recent_actions",
                reason="最近操作记录缺失，不能判断变化是否由人为动作造成。",
            )
        )
    if not diagnosis.has_competitor_evidence:
        gaps.append(
            GapItem(
                field="competitor_evidence",
                reason="竞品证据缺失，不能确认外部价格或规格变化。",
            )
        )
    return gaps
