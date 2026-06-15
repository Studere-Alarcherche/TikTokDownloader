from commerce_one.context_packets.builder import (
    ContextPacket,
    build_context_packet,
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


def test_build_context_packet_keeps_source_refs_and_materials():
    packet = build_context_packet(
        "这条链接现在要不要动？",
        material_cards=[_material_card("MAT-001")],
        packet_id="CTX-001",
    )

    assert packet.packet_id == "CTX-001"
    assert packet.question_type == "action_judgment"
    assert packet.refined_problem == "判断当前对象是否应该执行动作。"
    assert packet.clarification["refined_problem"] == "判断当前对象是否应该执行动作。"
    assert packet.materials[0]["material_id"] == "MAT-001"
    assert packet.trace["source_refs"] == ["material:MAT-001"]
    assert packet.routing["primary_artifact"] == "decision_card"
    assert packet.routing["canonical_artifact"] == "decision_card_json"


def test_build_context_packet_marks_missing_evidence_for_action_judgment():
    packet = build_context_packet(
        "要不要继续烧？",
        material_cards=[_material_card("MAT-001")],
        packet_id="CTX-002",
    )

    assert "利润" in packet.missing_evidence
    assert "SKU 成交结构" in packet.missing_evidence
    assert packet.governance["human_approval_required"] is True


def test_build_context_packet_exposes_clarification_gate_when_blocked():
    packet = build_context_packet(
        "帮我看看",
        material_cards=[_material_card("MAT-001")],
        packet_id="CTX-BLOCKED",
    )

    assert packet.question_type == "clarification_needed"
    assert packet.clarification["is_blocked"] is True
    assert len(packet.clarification["prompts"]) == 3
    assert packet.governance["forbidden_outputs"] == [
        "artifact_generation_before_clarification"
    ]


def test_build_context_packet_routes_summary_question():
    packet = build_context_packet(
        "帮我总结这份表格",
        material_cards=[_material_card("MAT-001")],
        packet_id="CTX-003",
    )

    assert packet.question_type == "summarization"
    assert packet.routing["primary_artifact"] == "html"
    assert packet.routing["canonical_artifact"] == "summary_json"


def test_context_packet_as_dict_is_stable():
    packet = ContextPacket(
        packet_id="CTX-001",
        question_type="diagnosis",
        target_entity="unknown",
        refined_problem="为什么掉量？",
        materials=[{"material_id": "MAT-001"}],
        evidence_summary=["已提供表格材料"],
        missing_evidence=["利润"],
        routing={
            "primary_artifact": "decision_card",
            "canonical_artifact": "decision_card_json",
        },
        governance={
            "risk_level": "medium",
            "human_approval_required": True,
            "forbidden_outputs": ["strong_action_without_profit"],
        },
        trace={"source_refs": ["material:MAT-001"]},
    )

    assert packet.as_dict()["trace"]["source_refs"] == ["material:MAT-001"]
