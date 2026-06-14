from __future__ import annotations

from dataclasses import dataclass, field
import sqlite3

from commerce_one.judgment.combination_rules import diagnose_combination
from commerce_one.judgment.decision_card import DecisionCardInput, build_decision_card
from commerce_one.judgment.structured_input import (
    StructuredDiagnosisInput,
    compile_structured_diagnosis,
)
from commerce_one.knowledge.retrieval import retrieve_knowledge


@dataclass(frozen=True)
class AnswerAcceptanceExpectation:
    expected_rule_id: str = ""
    required_judgment_terms: tuple[str, ...] = ()
    required_gap_fields: tuple[str, ...] = ()
    required_recommended_action_terms: tuple[str, ...] = ()
    required_forbidden_terms: tuple[str, ...] = ()
    required_basis_layers: tuple[str, ...] = ()
    required_match_reasons: tuple[str, ...] = ()
    review_after_hours: int | None = None


@dataclass(frozen=True)
class AnswerAcceptanceCase:
    case_id: str
    title: str
    diagnosis: StructuredDiagnosisInput
    expectation: AnswerAcceptanceExpectation


@dataclass(frozen=True)
class AnswerAcceptanceResult:
    case_id: str
    title: str
    passed: bool
    errors: tuple[str, ...]
    diagnosis_rule_id: str
    retrieved_layers: tuple[str, ...] = field(default_factory=tuple)


def run_answer_acceptance_case(
    conn: sqlite3.Connection,
    case: AnswerAcceptanceCase,
    *,
    index_slot: str = "active",
) -> AnswerAcceptanceResult:
    compiled = compile_structured_diagnosis(case.diagnosis)
    diagnosis = diagnose_combination(compiled)
    retrieved_knowledge = retrieve_knowledge(
        conn,
        query=compiled.search_text,
        limit=8,
        index_slot=index_slot,
    )
    card = build_decision_card(
        DecisionCardInput(
            target_id=compiled.target_id,
            own_link_id=compiled.own_link_id,
            problem_type="structured_diagnosis_acceptance",
            judgment=diagnosis.judgment,
            evidence=compiled.evidence,
            gaps=compiled.gaps,
            proposed_actions=diagnosis.proposed_actions,
            rule_context=compiled.rule_context,
            knowledge_cards=[],
            review_after_hours=48,
            retrieved_knowledge=retrieved_knowledge,
            diagnosis_rule_id=diagnosis.rule_id,
            match_reasons=diagnosis.match_reasons,
            business_forbidden_actions=diagnosis.forbidden_actions,
        )
    )
    payload = card.as_dict()
    errors = _evaluate_payload(payload, case.expectation)
    return AnswerAcceptanceResult(
        case_id=case.case_id,
        title=case.title,
        passed=not errors,
        errors=tuple(errors),
        diagnosis_rule_id=str(payload["diagnosis_rule_id"]),
        retrieved_layers=tuple(
            sorted(
                {
                    str(item.get("layer"))
                    for item in payload["basis"]
                    if item.get("basis_type") == "local_knowledge"
                }
            )
        ),
    )


def _evaluate_payload(
    payload: dict[str, object], expectation: AnswerAcceptanceExpectation
) -> list[str]:
    errors: list[str] = []
    if (
        expectation.expected_rule_id
        and payload["diagnosis_rule_id"] != expectation.expected_rule_id
    ):
        errors.append(
            "expected rule "
            f"{expectation.expected_rule_id}, got {payload['diagnosis_rule_id']}"
        )

    errors.extend(
        _missing_terms(
            "judgment",
            expectation.required_judgment_terms,
            str(payload["judgment"]),
        )
    )
    errors.extend(
        _missing_gap_fields(
            expectation.required_gap_fields,
            payload["gaps"],
        )
    )
    errors.extend(
        _missing_terms(
            "recommended action",
            expectation.required_recommended_action_terms,
            str(payload["recommended_action"]),
        )
    )
    errors.extend(
        _missing_terms(
            "forbidden actions",
            expectation.required_forbidden_terms,
            "\n".join(str(item) for item in payload["forbidden_actions"]),
        )
    )
    errors.extend(
        _missing_basis_layers(
            expectation.required_basis_layers,
            payload["basis"],
        )
    )
    errors.extend(
        _missing_terms(
            "match reasons",
            expectation.required_match_reasons,
            "\n".join(str(item) for item in payload["match_reasons"]),
        )
    )
    if (
        expectation.review_after_hours is not None
        and payload["review_plan"]["review_after_hours"]
        != expectation.review_after_hours
    ):
        errors.append(
            "expected review_after_hours "
            f"{expectation.review_after_hours}, got "
            f"{payload['review_plan']['review_after_hours']}"
        )
    return errors


def _missing_terms(name: str, required_terms: tuple[str, ...], text: str) -> list[str]:
    missing = [term for term in required_terms if term not in text]
    if not missing:
        return []
    return [f"missing {name} terms: {', '.join(missing)}"]


def _missing_gap_fields(required_fields: tuple[str, ...], gaps: object) -> list[str]:
    fields = {
        str(item.get("field"))
        for item in gaps
        if isinstance(item, dict) and item.get("field")
    }
    missing = sorted(set(required_fields) - fields)
    if not missing:
        return []
    return [f"missing gap fields: {', '.join(missing)}"]


def _missing_basis_layers(required_layers: tuple[str, ...], basis: object) -> list[str]:
    layers = {
        str(item.get("layer"))
        for item in basis
        if isinstance(item, dict) and item.get("basis_type") == "local_knowledge"
    }
    missing = sorted(set(required_layers) - layers)
    if not missing:
        return []
    return [f"missing basis layers: {', '.join(missing)}"]
