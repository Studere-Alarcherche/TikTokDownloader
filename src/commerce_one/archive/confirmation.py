from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ArtifactConfirmation:
    artifact_id: str
    user_confirmed_problem: bool
    user_confirmed_answer: bool
    outcome_label: str
    note: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "artifact_id": self.artifact_id,
            "user_confirmed_problem": self.user_confirmed_problem,
            "user_confirmed_answer": self.user_confirmed_answer,
            "outcome_label": self.outcome_label,
            "note": self.note,
        }

