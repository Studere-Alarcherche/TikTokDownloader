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


DEFAULT_ANSWER_ACCEPTANCE_CASES = (
    AnswerAcceptanceCase(
        case_id="heldout_price_sku_roi_mixed",
        title="竞品降价叠加提投产后的混合状态",
        diagnosis=StructuredDiagnosisInput(
            target_id="acceptance_pdd_link",
            own_link_id="link-heldout-001",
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
            required_basis_layers=("router", "pack", "guard", "skill", "metric"),
            required_match_reasons=("竞品变化包含降价", "最近动作包含提高投产"),
            review_after_hours=48,
        ),
    ),
    AnswerAcceptanceCase(
        case_id="heldout_conversion_pressure_not_image_first",
        title="点击率稳定但转化下降时不优先改主图",
        diagnosis=StructuredDiagnosisInput(
            target_id="acceptance_pdd_link",
            own_link_id="link-heldout-002",
            sample_days="3",
            impressions_trend="flat",
            ctr_trend="flat",
            conversion_trend="down",
            orders_trend="down",
            roi_trend="unknown",
            spend_trend="flat",
            competitor_change="",
            recent_action="",
            notes="SKU 成交结构缺失",
            has_profit=True,
            has_sku_mix=False,
            has_recent_actions=False,
            has_competitor_evidence=False,
        ),
        expectation=AnswerAcceptanceExpectation(
            expected_rule_id="D-01",
            required_judgment_terms=("承接压力", "不优先判断主图"),
            required_gap_fields=("sku_mix", "recent_actions", "competitor_evidence"),
            required_recommended_action_terms=("检查 SKU 承接", "只验证一个主要变量"),
            required_forbidden_terms=("不要优先改主图", "不要同时改图"),
            required_basis_layers=("router", "pack", "guard", "skill", "metric"),
            required_match_reasons=("点击率稳定", "转化率下降"),
            review_after_hours=48,
        ),
    ),
    AnswerAcceptanceCase(
        case_id="heldout_traffic_drop_not_decay",
        title="曝光和花费同步下降不能直接判衰败",
        diagnosis=StructuredDiagnosisInput(
            target_id="acceptance_pdd_link",
            own_link_id="link-heldout-003",
            sample_days="3",
            impressions_trend="down",
            ctr_trend="flat",
            conversion_trend="unknown",
            orders_trend="down",
            roi_trend="unknown",
            spend_trend="down",
            competitor_change="",
            recent_action="",
            notes="问是不是衰败，最近动作记录缺失",
            has_profit=False,
            has_sku_mix=True,
            has_recent_actions=False,
            has_competitor_evidence=False,
        ),
        expectation=AnswerAcceptanceExpectation(
            expected_rule_id="D-02",
            required_judgment_terms=("规模收缩", "不能直接判定链接衰败"),
            required_gap_fields=("profit", "recent_actions", "competitor_evidence"),
            required_recommended_action_terms=("行业", "竞品", "最近动作对照"),
            required_forbidden_terms=("不要因为掉量直接判衰败", "不要直接降投产"),
            required_basis_layers=("router", "pack", "guard", "skill", "metric"),
            required_match_reasons=("曝光下降", "花费下降", "点击率稳定"),
            review_after_hours=48,
        ),
    ),
    AnswerAcceptanceCase(
        case_id="heldout_ctr_drop_not_price_first",
        title="点击率下降但转化稳定时不优先改价",
        diagnosis=StructuredDiagnosisInput(
            target_id="acceptance_pdd_link",
            own_link_id="link-heldout-004",
            sample_days="3",
            impressions_trend="flat",
            ctr_trend="down",
            conversion_trend="flat",
            orders_trend="down",
            roi_trend="unknown",
            spend_trend="flat",
            competitor_change="",
            recent_action="",
            notes="主图或流量词匹配待检查",
            has_profit=True,
            has_sku_mix=True,
            has_recent_actions=False,
            has_competitor_evidence=False,
        ),
        expectation=AnswerAcceptanceExpectation(
            expected_rule_id="D-03",
            required_judgment_terms=("主图或流量匹配", "不先判断价格"),
            required_gap_fields=("recent_actions", "competitor_evidence"),
            required_recommended_action_terms=(
                "检查主图点击表现",
                "只验证一个主要变量",
            ),
            required_forbidden_terms=("不要优先改价", "不要同时改图"),
            required_basis_layers=("router", "pack", "guard", "skill", "metric"),
            required_match_reasons=("点击率下降", "转化率稳定"),
            review_after_hours=48,
        ),
    ),
    AnswerAcceptanceCase(
        case_id="heldout_unclear_loss_with_orders_stays_conservative",
        title="亏损有单但变量不清时保持保守",
        diagnosis=StructuredDiagnosisInput(
            target_id="acceptance_pdd_link",
            own_link_id="link-heldout-005",
            sample_days="2",
            impressions_trend="unknown",
            ctr_trend="unknown",
            conversion_trend="unknown",
            orders_trend="up",
            roi_trend="down",
            spend_trend="unknown",
            competitor_change="",
            recent_action="",
            notes="亏损有单，花费变慢，但利润口径和 SKU 结构仍需复核",
            has_profit=True,
            has_sku_mix=False,
            has_recent_actions=False,
            has_competitor_evidence=False,
        ),
        expectation=AnswerAcceptanceExpectation(
            expected_rule_id="D-00",
            required_judgment_terms=("不做强动作", "补齐关键证据"),
            required_gap_fields=("sku_mix", "recent_actions", "competitor_evidence"),
            required_recommended_action_terms=("观察和补证据",),
            required_forbidden_terms=("不要同时改图"),
            required_basis_layers=("router", "pack", "guard", "skill", "metric"),
            required_match_reasons=("未命中已定义的组合规则",),
            review_after_hours=48,
        ),
    ),
)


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


def run_answer_acceptance_cases(
    conn: sqlite3.Connection,
    cases: tuple[AnswerAcceptanceCase, ...],
    *,
    index_slot: str = "active",
) -> tuple[AnswerAcceptanceResult, ...]:
    return tuple(
        run_answer_acceptance_case(conn, case, index_slot=index_slot) for case in cases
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
