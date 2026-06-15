from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from commerce_one.context_packets.clarification import clarify_question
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
    clarification: dict[str, Any] = field(default_factory=dict)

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
            "clarification": self.clarification,
        }


def build_context_packet(
    question: str,
    material_cards: list[MaterialCard],
    *,
    packet_id: str,
) -> ContextPacket:
    clarification = clarify_question(question, material_cards=material_cards)
    return ContextPacket(
        packet_id=packet_id,
        question_type=clarification.question_type,
        target_entity="unknown",
        refined_problem=clarification.refined_problem,
        materials=[card.as_dict() for card in material_cards],
        evidence_summary=_evidence_summary(material_cards),
        missing_evidence=clarification.missing_evidence,
        routing=_routing_for(clarification.question_type),
        governance=_governance_for(clarification),
        trace={
            "source_refs": [card.source_ref for card in material_cards],
            "material_count": len(material_cards),
        },
        clarification=clarification.as_dict(),
    )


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


def _governance_for(clarification: Any) -> dict[str, Any]:
    missing_evidence = clarification.missing_evidence
    is_blocked = clarification.is_blocked
    return {
        "risk_level": "high" if is_blocked else "medium" if missing_evidence else "low",
        "human_approval_required": is_blocked or bool(missing_evidence),
        "forbidden_outputs": (
            ["artifact_generation_before_clarification"]
            if is_blocked
            else ["strong_action_without_required_evidence"]
            if missing_evidence
            else []
        ),
    }


def _evidence_summary(material_cards: list[MaterialCard]) -> list[str]:
    if not material_cards:
        return ["未提供材料，仅有临时问题"]
    return [
        f"已提供 {card.material_type} 材料：{card.source_ref}"
        for card in material_cards
    ]
