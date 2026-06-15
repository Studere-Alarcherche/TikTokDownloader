import pytest

from commerce_one.artifacts.canonical import CanonicalArtifact
from commerce_one.artifacts.decision_card_adapter import decision_card_to_artifact


def test_decision_card_to_artifact_requires_source_refs():
    with pytest.raises(ValueError, match="source_refs required"):
        decision_card_to_artifact(
            {"judgment": "先补证据"},
            packet_id="CTX-001",
            source_refs=[],
            artifact_id="ART-001",
        )


def test_decision_card_to_artifact_preserves_payload():
    payload = {
        "judgment": "当前不做强动作",
        "recommended_actions": [{"action": "补利润"}],
    }

    artifact = decision_card_to_artifact(
        payload,
        packet_id="CTX-001",
        source_refs=["material:MAT-001"],
        artifact_id="ART-001",
    )

    assert artifact.artifact_id == "ART-001"
    assert artifact.artifact_type == "decision_card_json"
    assert artifact.packet_id == "CTX-001"
    assert artifact.status == "draft"
    assert artifact.payload == payload
    assert artifact.source_refs == ["material:MAT-001"]


def test_canonical_artifact_as_dict_is_stable():
    artifact = CanonicalArtifact(
        artifact_id="ART-001",
        artifact_type="decision_card_json",
        packet_id="CTX-001",
        status="draft",
        payload={"judgment": "先判断后动作"},
        source_refs=["material:MAT-001"],
        created_at="2026-06-15T00:00:00Z",
    )

    assert artifact.as_dict() == {
        "artifact_id": "ART-001",
        "artifact_type": "decision_card_json",
        "packet_id": "CTX-001",
        "status": "draft",
        "payload": {"judgment": "先判断后动作"},
        "source_refs": ["material:MAT-001"],
        "created_at": "2026-06-15T00:00:00Z",
    }
