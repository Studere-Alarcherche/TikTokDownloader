from __future__ import annotations

from dataclasses import dataclass, field
import json
import sqlite3
from uuid import uuid4

from commerce_one.judgment.context import build_judgment_context
from commerce_one.judgment.rule_guard import (
    ProposedAction,
    RuleGuardInput,
    evaluate_actions,
)
from commerce_one.knowledge.cards import KnowledgeCard
from commerce_one.knowledge.retrieval import RetrievedKnowledge


SECTION_ORDER = ["判断", "证据", "缺口", "动作", "禁止", "回看", "依据"]


@dataclass(frozen=True)
class EvidenceItem:
    source: str
    summary: str


@dataclass(frozen=True)
class GapItem:
    field: str
    reason: str


@dataclass(frozen=True)
class DecisionCardInput:
    target_id: str
    own_link_id: str
    problem_type: str
    judgment: str
    evidence: list[EvidenceItem]
    gaps: list[GapItem]
    proposed_actions: list[ProposedAction]
    rule_context: RuleGuardInput
    knowledge_cards: list[KnowledgeCard]
    review_after_hours: int
    retrieved_knowledge: list[RetrievedKnowledge] = field(default_factory=list)
    diagnosis_rule_id: str = "D-00"
    match_reasons: list[str] = field(default_factory=list)
    business_forbidden_actions: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class DecisionCard:
    id: str
    target_id: str
    own_link_id: str
    problem_type: str
    section_order: list[str]
    judgment: str
    evidence: list[EvidenceItem]
    gaps: list[GapItem]
    recommended_action: str
    forbidden_actions: list[str]
    review_after_hours: int
    basis: list[KnowledgeCard]
    guard_violations: list[str]
    retrieved_knowledge: list[RetrievedKnowledge] = field(default_factory=list)
    diagnosis_rule_id: str = "D-00"
    match_reasons: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "target_id": self.target_id,
            "own_link_id": self.own_link_id,
            "problem_type": self.problem_type,
            "diagnosis_rule_id": self.diagnosis_rule_id,
            "match_reasons": self.match_reasons,
            "section_order": self.section_order,
            "judgment": self.judgment,
            "evidence": [
                {"source": item.source, "summary": item.summary}
                for item in self.evidence
            ],
            "gaps": [
                {"field": item.field, "reason": item.reason} for item in self.gaps
            ],
            "recommended_action": self.recommended_action,
            "forbidden_actions": self.forbidden_actions,
            "review_plan": {"review_after_hours": self.review_after_hours},
            "judgment_context": build_judgment_context(
                self.retrieved_knowledge,
                explicit_evidence_gaps=[gap.reason for gap in self.gaps],
                explicit_forbidden_boundaries=self.forbidden_actions,
            ).as_dict(),
            "basis": [
                {
                    "basis_type": "guard",
                    "knowledge_card_id": card.id,
                    "title": card.title,
                    "source_report": card.source_report,
                    "citation_text": card.citation_text,
                }
                for card in self.basis
            ]
            + [
                {
                    "basis_type": "local_knowledge",
                    "document_id": item.document_id,
                    "title": item.title,
                    "layer": item.layer,
                    "topic": item.topic,
                    "source_path": item.source_path,
                    "matched_terms": item.matched_terms,
                    "score": item.score,
                    "is_temporal": item.is_temporal,
                }
                for item in self.retrieved_knowledge
            ],
            "guard_violations": self.guard_violations,
        }


def build_decision_card(card_input: DecisionCardInput) -> DecisionCard:
    guard_result = evaluate_actions(
        card_input.rule_context, card_input.proposed_actions
    )
    recommended_action = _choose_recommended_action(
        card_input.proposed_actions, guard_result.allowed
    )

    return DecisionCard(
        id=f"dc_{uuid4().hex}",
        target_id=card_input.target_id,
        own_link_id=card_input.own_link_id,
        problem_type=card_input.problem_type,
        section_order=SECTION_ORDER,
        judgment=card_input.judgment,
        evidence=card_input.evidence,
        gaps=card_input.gaps,
        recommended_action=recommended_action,
        forbidden_actions=list(
            dict.fromkeys(
                guard_result.forbidden_actions
                + card_input.business_forbidden_actions
            )
        ),
        review_after_hours=card_input.review_after_hours,
        basis=card_input.knowledge_cards,
        guard_violations=guard_result.violations,
        retrieved_knowledge=card_input.retrieved_knowledge,
        diagnosis_rule_id=card_input.diagnosis_rule_id,
        match_reasons=card_input.match_reasons,
    )


def save_decision_card(conn: sqlite3.Connection, card: DecisionCard) -> str:
    conn.execute(
        """
        insert into decision_cards (
          id,
          target_id,
          own_link_id,
          problem_type,
          payload_json
        ) values (?, ?, ?, ?, ?)
        """,
        (
            card.id,
            card.target_id,
            card.own_link_id,
            card.problem_type,
            json.dumps(card.as_dict(), ensure_ascii=False),
        ),
    )
    conn.commit()
    return card.id


def _choose_recommended_action(
    proposed_actions: list[ProposedAction], guard_allowed: bool
) -> str:
    if not guard_allowed:
        return "当前不该做强动作，先补齐关键证据。"
    if proposed_actions:
        return proposed_actions[0].text
    return "当前只做观察和补证据，不执行经营动作。"
