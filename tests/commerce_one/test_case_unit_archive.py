import json

import pytest

from commerce_one.archive.case_unit import (
    CaseUnitInput,
    build_case_unit,
    get_case_unit,
    save_case_unit,
)
from commerce_one.archive.confirmation import ArtifactConfirmation
from commerce_one.artifacts.canonical import CanonicalArtifact
from commerce_one.core.db import connect, initialize_schema


def _artifact(status: str = "draft") -> CanonicalArtifact:
    return CanonicalArtifact(
        artifact_id="ART-001",
        artifact_type="decision_card_json",
        packet_id="CTX-001",
        status=status,
        payload={
            "judgment": "当前不做强动作",
            "recommended_actions": [{"action": "补利润"}],
            "forbidden_actions": [{"action": "不要放量"}],
        },
        source_refs=["material:MAT-001"],
        created_at="2026-06-15T00:00:00Z",
    )


def test_build_case_unit_requires_confirmed_answer():
    confirmation = ArtifactConfirmation(
        artifact_id="ART-001",
        user_confirmed_problem=True,
        user_confirmed_answer=False,
        outcome_label="pending",
        note="问题确认，答案未确认",
    )

    with pytest.raises(ValueError, match="confirmed answer required"):
        build_case_unit(
            CaseUnitInput(
                case_id="CASE-001",
                artifact=_artifact(),
                confirmation=confirmation,
                problem="这条链接要不要动？",
                facts=["利润未知"],
                decision="先补利润",
                action_taken="未执行强动作",
                lesson="证据不足时先补经营边界",
            )
        )


def test_build_case_unit_keeps_source_refs_and_payload_summary():
    confirmation = ArtifactConfirmation(
        artifact_id="ART-001",
        user_confirmed_problem=True,
        user_confirmed_answer=True,
        outcome_label="review_pending",
        note="先按这个执行",
    )

    case_unit = build_case_unit(
        CaseUnitInput(
            case_id="CASE-001",
            artifact=_artifact(),
            confirmation=confirmation,
            problem="这条链接要不要动？",
            facts=["利润未知", "SKU 缺失"],
            decision="先补利润",
            action_taken="未执行强动作",
            lesson="证据不足时先补经营边界",
        )
    )

    assert case_unit.case_id == "CASE-001"
    assert case_unit.artifact_id == "ART-001"
    assert case_unit.packet_id == "CTX-001"
    assert case_unit.source_refs == ["material:MAT-001"]
    assert case_unit.confirmation["user_confirmed_answer"] is True
    assert case_unit.artifact_payload["judgment"] == "当前不做强动作"


def test_save_case_unit_persists_without_writing_knowledge_documents(tmp_path):
    db_path = tmp_path / "commerce-one.sqlite3"
    confirmation = ArtifactConfirmation(
        artifact_id="ART-001",
        user_confirmed_problem=True,
        user_confirmed_answer=True,
        outcome_label="review_pending",
    )
    case_unit = build_case_unit(
        CaseUnitInput(
            case_id="CASE-001",
            artifact=_artifact(),
            confirmation=confirmation,
            problem="这条链接要不要动？",
            facts=["利润未知"],
            decision="先补利润",
            action_taken="未执行强动作",
            lesson="证据不足时先补经营边界",
        )
    )

    with connect(db_path) as conn:
        initialize_schema(conn)
        knowledge_before = conn.execute(
            "select count(*) from knowledge_documents"
        ).fetchone()[0]
        save_case_unit(conn, case_unit)
        loaded = get_case_unit(conn, "CASE-001")
        knowledge_after = conn.execute(
            "select count(*) from knowledge_documents"
        ).fetchone()[0]

    assert loaded is not None
    assert loaded.case_id == "CASE-001"
    assert json.loads(loaded.facts_json) == ["利润未知"]
    assert knowledge_after == knowledge_before
