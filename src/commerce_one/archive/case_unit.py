from __future__ import annotations

from dataclasses import dataclass
import json
import sqlite3
from typing import Any

from commerce_one.archive.confirmation import ArtifactConfirmation
from commerce_one.artifacts.canonical import CanonicalArtifact
from commerce_one.governance.file_policy import require_source_refs


@dataclass(frozen=True)
class CaseUnitInput:
    case_id: str
    artifact: CanonicalArtifact
    confirmation: ArtifactConfirmation
    problem: str
    facts: list[str]
    decision: str
    action_taken: str
    lesson: str


@dataclass(frozen=True)
class CaseUnit:
    case_id: str
    artifact_id: str
    packet_id: str
    problem: str
    facts: list[str]
    decision: str
    action_taken: str
    outcome_label: str
    lesson: str
    source_refs: list[str]
    confirmation: dict[str, Any]
    artifact_payload: dict[str, Any]

    def as_dict(self) -> dict[str, Any]:
        return {
            "case_id": self.case_id,
            "artifact_id": self.artifact_id,
            "packet_id": self.packet_id,
            "problem": self.problem,
            "facts": self.facts,
            "decision": self.decision,
            "action_taken": self.action_taken,
            "outcome_label": self.outcome_label,
            "lesson": self.lesson,
            "source_refs": self.source_refs,
            "confirmation": self.confirmation,
            "artifact_payload": self.artifact_payload,
        }


@dataclass(frozen=True)
class StoredCaseUnit:
    case_id: str
    artifact_id: str
    packet_id: str
    problem: str
    facts_json: str
    decision: str
    action_taken: str
    outcome_label: str
    lesson: str
    source_refs_json: str
    confirmation_json: str
    artifact_payload_json: str
    created_at: str


def build_case_unit(case_input: CaseUnitInput) -> CaseUnit:
    if not case_input.confirmation.user_confirmed_answer:
        raise ValueError("confirmed answer required before creating a Case Unit")
    require_source_refs(case_input.artifact.source_refs)
    return CaseUnit(
        case_id=case_input.case_id,
        artifact_id=case_input.artifact.artifact_id,
        packet_id=case_input.artifact.packet_id,
        problem=case_input.problem.strip(),
        facts=[fact.strip() for fact in case_input.facts if fact.strip()],
        decision=case_input.decision.strip(),
        action_taken=case_input.action_taken.strip(),
        outcome_label=case_input.confirmation.outcome_label,
        lesson=case_input.lesson.strip(),
        source_refs=case_input.artifact.source_refs,
        confirmation=case_input.confirmation.as_dict(),
        artifact_payload=case_input.artifact.payload,
    )


def save_case_unit(conn: sqlite3.Connection, case_unit: CaseUnit) -> None:
    conn.execute(
        """
        insert into case_units (
          case_id,
          artifact_id,
          packet_id,
          problem,
          facts_json,
          decision,
          action_taken,
          outcome_label,
          lesson,
          source_refs_json,
          confirmation_json,
          artifact_payload_json
        ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            case_unit.case_id,
            case_unit.artifact_id,
            case_unit.packet_id,
            case_unit.problem,
            json.dumps(case_unit.facts, ensure_ascii=False),
            case_unit.decision,
            case_unit.action_taken,
            case_unit.outcome_label,
            case_unit.lesson,
            json.dumps(case_unit.source_refs, ensure_ascii=False),
            json.dumps(case_unit.confirmation, ensure_ascii=False),
            json.dumps(case_unit.artifact_payload, ensure_ascii=False),
        ),
    )
    conn.commit()


def get_case_unit(
    conn: sqlite3.Connection, case_id: str
) -> StoredCaseUnit | None:
    row = conn.execute(
        """
        select
          case_id,
          artifact_id,
          packet_id,
          problem,
          facts_json,
          decision,
          action_taken,
          outcome_label,
          lesson,
          source_refs_json,
          confirmation_json,
          artifact_payload_json,
          created_at
        from case_units
        where case_id = ?
        """,
        (case_id,),
    ).fetchone()
    if row is None:
        return None
    return StoredCaseUnit(
        case_id=row["case_id"],
        artifact_id=row["artifact_id"],
        packet_id=row["packet_id"],
        problem=row["problem"],
        facts_json=row["facts_json"],
        decision=row["decision"],
        action_taken=row["action_taken"],
        outcome_label=row["outcome_label"],
        lesson=row["lesson"],
        source_refs_json=row["source_refs_json"],
        confirmation_json=row["confirmation_json"],
        artifact_payload_json=row["artifact_payload_json"],
        created_at=row["created_at"],
    )

