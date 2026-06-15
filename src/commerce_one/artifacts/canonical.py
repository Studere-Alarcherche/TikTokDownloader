from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class CanonicalArtifact:
    artifact_id: str
    artifact_type: str
    packet_id: str
    status: str
    payload: dict[str, Any]
    source_refs: list[str]
    created_at: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "artifact_id": self.artifact_id,
            "artifact_type": self.artifact_type,
            "packet_id": self.packet_id,
            "status": self.status,
            "payload": self.payload,
            "source_refs": self.source_refs,
            "created_at": self.created_at,
        }

