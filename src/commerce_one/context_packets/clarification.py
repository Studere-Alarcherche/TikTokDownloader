from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from commerce_one.intake.material_card import MaterialCard


@dataclass(frozen=True)
class ClarificationResult:
    question_type: str
    refined_problem: str
    target_entity: str
    is_blocked: bool
    prompts: list[str]
    assumptions: list[str]
    missing_evidence: list[str]

    def as_dict(self) -> dict[str, Any]:
        return {
            "question_type": self.question_type,
            "refined_problem": self.refined_problem,
            "target_entity": self.target_entity,
            "is_blocked": self.is_blocked,
            "prompts": self.prompts,
            "assumptions": self.assumptions,
            "missing_evidence": self.missing_evidence,
        }


def clarify_question(
    question: str, *, material_cards: list[MaterialCard]
) -> ClarificationResult:
    text = question.strip()
    if not text:
        return ClarificationResult(
            question_type="clarification_needed",
            refined_problem="",
            target_entity="unknown",
            is_blocked=True,
            prompts=["请先说明你要判断的对象和问题。"],
            assumptions=[],
            missing_evidence=[],
        )

    question_type = _classify_question(text)
    prompts = _blocking_prompts(text, material_cards)
    if prompts:
        return ClarificationResult(
            question_type="clarification_needed",
            refined_problem=text,
            target_entity="unknown",
            is_blocked=True,
            prompts=prompts[:3],
            assumptions=[],
            missing_evidence=[],
        )

    missing_evidence = _missing_evidence_for(question_type)
    return ClarificationResult(
        question_type=question_type,
        refined_problem=_refined_problem_for(text, question_type),
        target_entity="unknown",
        is_blocked=False,
        prompts=[],
        assumptions=_assumptions_for(missing_evidence),
        missing_evidence=missing_evidence,
    )


def _classify_question(question: str) -> str:
    if any(word in question for word in ("总结", "归纳", "摘要")):
        return "summarization"
    if any(word in question for word in ("要不要", "该不该", "能不能", "怎么办")):
        return "action_judgment"
    return "diagnosis"


def _blocking_prompts(question: str, material_cards: list[MaterialCard]) -> list[str]:
    vague_questions = {"看看", "帮我看看", "分析一下", "看一下"}
    if question not in vague_questions:
        return []
    prompts = [
        "你要判断的是哪条链接、哪个 SKU 或哪个店铺？",
        "你现在最关心的是掉量、转化、利润、投产还是竞品变化？",
        "你希望输出判断卡、总结页，还是后续要沉淀成案例？",
    ]
    if not material_cards:
        prompts[0] = "请先补一份截图、表格或文字现象，再说明判断对象。"
    return prompts


def _missing_evidence_for(question_type: str) -> list[str]:
    if question_type == "action_judgment":
        return ["利润", "SKU 成交结构", "最近操作记录"]
    if question_type == "diagnosis":
        return ["竞品变化", "最近操作记录"]
    return []


def _refined_problem_for(question: str, question_type: str) -> str:
    if question_type == "action_judgment" and "继续烧" in question:
        return "判断这条链接当前是否可以继续投入。"
    if question_type == "action_judgment":
        return "判断当前对象是否应该执行动作。"
    if question_type == "summarization":
        return "把已提供材料压缩成可读摘要。"
    return question


def _assumptions_for(missing_evidence: list[str]) -> list[str]:
    if not missing_evidence:
        return ["按当前材料继续。"]
    return ["在补齐缺口前不输出强动作。"]
