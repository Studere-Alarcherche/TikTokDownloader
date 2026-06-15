from commerce_one.context_packets.clarification import (
    ClarificationResult,
    clarify_question,
)
from commerce_one.intake.material_card import MaterialCard


def _material_card(material_id: str, material_type: str = "spreadsheet") -> MaterialCard:
    return MaterialCard(
        material_id=material_id,
        source_ref=f"material:{material_id}",
        source_path=f"/tmp/{material_id}.csv",
        source_sha256="a" * 64,
        mime="text/csv",
        material_type=material_type,
        modality=["text", "table"],
        extractors_used=["table_parser"],
        entities_guess={},
        confidence=0.8,
        needs_followup=["column_mapping"],
    )


def test_clarify_question_blocks_empty_question():
    result = clarify_question("", material_cards=[])

    assert result.is_blocked is True
    assert result.question_type == "clarification_needed"
    assert result.prompts == ["请先说明你要判断的对象和问题。"]


def test_clarify_question_limits_vague_prompts_to_three():
    result = clarify_question("帮我看看", material_cards=[_material_card("MAT-001")])

    assert result.is_blocked is True
    assert len(result.prompts) == 3
    assert "你要判断的是哪条链接、哪个 SKU 或哪个店铺？" in result.prompts


def test_clarify_question_allows_action_judgment_with_assumptions():
    result = clarify_question(
        "这条链接要不要继续烧？",
        material_cards=[_material_card("MAT-001")],
    )

    assert result.is_blocked is False
    assert result.question_type == "action_judgment"
    assert result.refined_problem == "判断这条链接当前是否可以继续投入。"
    assert "利润" in result.missing_evidence
    assert "在补齐缺口前不输出强动作。" in result.assumptions


def test_clarification_result_as_dict_is_stable():
    result = ClarificationResult(
        question_type="diagnosis",
        refined_problem="判断掉量原因。",
        target_entity="unknown",
        is_blocked=False,
        prompts=[],
        assumptions=["按当前材料继续。"],
        missing_evidence=["竞品变化"],
    )

    assert result.as_dict() == {
        "question_type": "diagnosis",
        "refined_problem": "判断掉量原因。",
        "target_entity": "unknown",
        "is_blocked": False,
        "prompts": [],
        "assumptions": ["按当前材料继续。"],
        "missing_evidence": ["竞品变化"],
    }
