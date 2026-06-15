from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from commerce_one.artifacts.canonical import CanonicalArtifact
from commerce_one.governance.file_policy import require_source_refs


def decision_card_to_artifact(
    payload: dict[str, Any],
    *,
    packet_id: str,
    source_refs: list[str],
    artifact_id: str,
) -> CanonicalArtifact:
    require_source_refs(source_refs)
    return CanonicalArtifact(
        artifact_id=artifact_id,
        artifact_type="decision_card_json",
        packet_id=packet_id,
        status="draft",
        payload=payload,
        source_refs=source_refs,
        created_at=datetime.now(UTC).isoformat(),
    )
