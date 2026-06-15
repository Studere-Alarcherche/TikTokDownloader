from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from commerce_one.intake.material_card import MaterialCard


@dataclass(frozen=True)
class ContextPacket:
    packet_id: str
    question_type: str
    target_entity: str
    refined_problem: str
    materials: list[dict[str, Any]]
    evidence_summary: list[str]
    missing_evidence: list[str]
    routing: dict[str, Any]
    governance: dict[str, Any]
    trace: dict[str, Any]

    def as_dict(self) -> dict[str, Any]:
        return {
            "packet_id": self.packet_id,
            "question_type": self.question_type,
            "target_entity": self.target_entity,
            "refined_problem": self.refined_problem,
            "materials": self.materials,
            "evidence_summary": self.evidence_summary,
            "missing_evidence": self.missing_evidence,
            "routing": self.routing,
            "governance": self.governance,
            "trace": self.trace,
        }


def build_context_packet(
    question: str,
    material_cards: list[MaterialCard],
    *,
    packet_id: str,
) -> ContextPacket:
    question_type = _classify_question(question)
    missing_evidence = _missing_evidence_for(question_type)
    return ContextPacket(
        packet_id=packet_id,
        question_type=question_type,
        target_entity="unknown",
        refined_problem=question.strip(),
        materials=[card.as_dict() for card in material_cards],
        evidence_summary=_evidence_summary(material_cards),
        missing_evidence=missing_evidence,
        routing=_routing_for(question_type),
        governance=_governance_for(missing_evidence),
        trace={
            "source_refs": [card.source_ref for card in material_cards],
            "material_count": len(material_cards),
        },
    )


def _classify_question(question: str) -> str:
    text = question.strip()
    if any(word in text for word in ("总结", "归纳", "摘要")):
        return "summarization"
    if any(word in text for word in ("要不要", "该不该", "能不能", "怎么办")):
        return "action_judgment"
    return "diagnosis"


def _missing_evidence_for(question_type: str) -> list[str]:
    if question_type == "action_judgment":
        return ["利润", "SKU 成交结构", "最近操作记录"]
    if question_type == "diagnosis":
        return ["竞品变化", "最近操作记录"]
    return []


def _routing_for(question_type: str) -> dict[str, str]:
    if question_type == "summarization":
        return {
            "primary_artifact": "html",
            "canonical_artifact": "summary_json",
        }
    return {
        "primary_artifact": "decision_card",
        "canonical_artifact": "decision_card_json",
    }


def _governance_for(missing_evidence: list[str]) -> dict[str, Any]:
    return {
        "risk_level": "medium" if missing_evidence else "low",
        "human_approval_required": bool(missing_evidence),
        "forbidden_outputs": (
            ["strong_action_without_required_evidence"] if missing_evidence else []
        ),
    }


def _evidence_summary(material_cards: list[MaterialCard]) -> list[str]:
    if not material_cards:
        return ["未提供材料，仅有临时问题"]
    return [
        f"已提供 {card.material_type} 材料：{card.source_ref}"
        for card in material_cards
    ]
