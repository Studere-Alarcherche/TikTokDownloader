from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import sqlite3
from typing import Any


@dataclass(frozen=True)
class KnowledgeCard:
    id: str
    source_report: str
    title: str
    problem_type: str
    principle: str
    forbidden_outputs: list[str]
    required_evidence: list[str]
    suggested_output_slot: list[str]
    citation_text: str
    source_path: str


@dataclass(frozen=True)
class KnowledgeCardImportResult:
    imported_count: int


def import_knowledge_cards(
    conn: sqlite3.Connection, seed_path: str | Path
) -> KnowledgeCardImportResult:
    raw_cards = json.loads(Path(seed_path).read_text(encoding="utf-8"))

    for raw_card in raw_cards:
        card = _normalize_card(raw_card)
        conn.execute(
            """
            insert into knowledge_cards (
              id,
              source_report,
              title,
              problem_type,
              principle,
              forbidden_outputs_json,
              required_evidence_json,
              suggested_output_slot_json,
              citation_text,
              source_path,
              updated_at
            ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, current_timestamp)
            on conflict(id) do update set
              source_report = excluded.source_report,
              title = excluded.title,
              problem_type = excluded.problem_type,
              principle = excluded.principle,
              forbidden_outputs_json = excluded.forbidden_outputs_json,
              required_evidence_json = excluded.required_evidence_json,
              suggested_output_slot_json = excluded.suggested_output_slot_json,
              citation_text = excluded.citation_text,
              source_path = excluded.source_path,
              updated_at = current_timestamp
            """,
            (
                card.id,
                card.source_report,
                card.title,
                card.problem_type,
                card.principle,
                json.dumps(card.forbidden_outputs, ensure_ascii=False),
                json.dumps(card.required_evidence, ensure_ascii=False),
                json.dumps(card.suggested_output_slot, ensure_ascii=False),
                card.citation_text,
                card.source_path,
            ),
        )
    conn.commit()

    return KnowledgeCardImportResult(imported_count=len(raw_cards))


def query_knowledge_cards(
    conn: sqlite3.Connection, *, problem_type: str
) -> list[KnowledgeCard]:
    rows = conn.execute(
        """
        select
          id,
          source_report,
          title,
          problem_type,
          principle,
          forbidden_outputs_json,
          required_evidence_json,
          suggested_output_slot_json,
          citation_text,
          source_path
        from knowledge_cards
        where problem_type = ?
        order by id
        """,
        (problem_type,),
    ).fetchall()

    return [_row_to_card(row) for row in rows]


def _normalize_card(raw_card: dict[str, Any]) -> KnowledgeCard:
    return KnowledgeCard(
        id=str(raw_card["id"]),
        source_report=str(raw_card["source_report"]),
        title=str(raw_card["title"]),
        problem_type=str(raw_card["problem_type"]),
        principle=str(raw_card["principle"]),
        forbidden_outputs=list(raw_card.get("forbidden_outputs", [])),
        required_evidence=list(raw_card.get("required_evidence", [])),
        suggested_output_slot=list(raw_card.get("suggested_output_slot", [])),
        citation_text=str(raw_card.get("citation_text", "")),
        source_path=str(raw_card.get("source_path", "")),
    )


def _row_to_card(row: sqlite3.Row) -> KnowledgeCard:
    return KnowledgeCard(
        id=row["id"],
        source_report=row["source_report"],
        title=row["title"],
        problem_type=row["problem_type"],
        principle=row["principle"],
        forbidden_outputs=json.loads(row["forbidden_outputs_json"]),
        required_evidence=json.loads(row["required_evidence_json"]),
        suggested_output_slot=json.loads(row["suggested_output_slot_json"]),
        citation_text=row["citation_text"],
        source_path=row["source_path"],
    )
