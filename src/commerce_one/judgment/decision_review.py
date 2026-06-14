from __future__ import annotations

from dataclasses import dataclass
import sqlite3
from uuid import uuid4


REVIEW_OUTCOMES = {"improved", "unchanged", "worse", "inconclusive"}


@dataclass(frozen=True)
class DecisionReviewInput:
    decision_card_id: str
    outcome: str
    action_executed: bool
    observed_metrics: str = ""
    notes: str = ""


@dataclass(frozen=True)
class DecisionReview:
    id: str
    decision_card_id: str
    outcome: str
    action_executed: bool
    observed_metrics: str
    notes: str
    reviewed_at: str


def save_decision_review(
    conn: sqlite3.Connection, review_input: DecisionReviewInput
) -> str:
    if review_input.outcome not in REVIEW_OUTCOMES:
        raise ValueError(f"unsupported review outcome: {review_input.outcome}")
    card_exists = conn.execute(
        "select 1 from decision_cards where id = ?",
        (review_input.decision_card_id,),
    ).fetchone()
    if card_exists is None:
        raise ValueError(
            f"decision card not found: {review_input.decision_card_id}"
        )

    review_id = f"dr_{uuid4().hex}"
    conn.execute(
        """
        insert into decision_reviews (
          id,
          decision_card_id,
          outcome,
          action_executed,
          observed_metrics,
          notes
        ) values (?, ?, ?, ?, ?, ?)
        """,
        (
            review_id,
            review_input.decision_card_id,
            review_input.outcome,
            int(review_input.action_executed),
            review_input.observed_metrics.strip(),
            review_input.notes.strip(),
        ),
    )
    conn.commit()
    return review_id


def list_latest_decision_reviews(
    conn: sqlite3.Connection, decision_card_ids: list[str]
) -> dict[str, DecisionReview]:
    if not decision_card_ids:
        return {}
    placeholders = ", ".join("?" for _ in decision_card_ids)
    rows = conn.execute(
        f"""
        select
          id,
          decision_card_id,
          outcome,
          action_executed,
          observed_metrics,
          notes,
          reviewed_at
        from decision_reviews
        where decision_card_id in ({placeholders})
        order by reviewed_at desc, rowid desc
        """,
        decision_card_ids,
    ).fetchall()

    latest: dict[str, DecisionReview] = {}
    for row in rows:
        card_id = row["decision_card_id"]
        if card_id in latest:
            continue
        latest[card_id] = DecisionReview(
            id=row["id"],
            decision_card_id=card_id,
            outcome=row["outcome"],
            action_executed=bool(row["action_executed"]),
            observed_metrics=row["observed_metrics"],
            notes=row["notes"],
            reviewed_at=row["reviewed_at"],
        )
    return latest
