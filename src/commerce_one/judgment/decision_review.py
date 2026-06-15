from __future__ import annotations

from dataclasses import dataclass
import sqlite3
from uuid import uuid4


REVIEW_OUTCOMES = {"improved", "unchanged", "worse", "inconclusive"}
RULE_REVIEW_STATUSES = {
    "continue_observing",
    "needs_more_samples",
    "possibly_too_broad",
    "revision_candidate",
}
RULE_CANDIDATE_PROCESSING_STATUSES = {
    "deferred",
    "reviewed",
    "draft_created",
}
KNOWLEDGE_SOURCE_REVIEW_STATUSES = {
    "continue_using",
    "needs_more_samples",
    "possibly_outdated",
    "revision_candidate",
}
CASE_UNIT_REVIEW_STATUSES = {
    "deferred",
    "reviewed",
    "knowledge_candidate",
}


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


@dataclass(frozen=True)
class RuleEffectReportRow:
    rule_id: str
    total_reviews: int
    improved_count: int
    unchanged_count: int
    worse_count: int
    inconclusive_count: int
    latest_reviewed_at: str
    sample_status: str


@dataclass(frozen=True)
class KnowledgeSourceReviewReportRow:
    document_id: str
    title: str
    layer: str
    source_path: str
    total_reviews: int
    improved_count: int
    unchanged_count: int
    worse_count: int
    inconclusive_count: int
    latest_reviewed_at: str
    sample_status: str


@dataclass(frozen=True)
class KnowledgeSourceReviewNoteInput:
    document_id: str
    review_status: str
    note: str = ""


@dataclass(frozen=True)
class KnowledgeSourceReviewNote:
    id: str
    document_id: str
    review_status: str
    note: str
    created_at: str


@dataclass(frozen=True)
class RuleReviewNoteInput:
    rule_id: str
    review_status: str
    note: str = ""


@dataclass(frozen=True)
class RuleReviewNote:
    id: str
    rule_id: str
    review_status: str
    note: str
    created_at: str


@dataclass(frozen=True)
class RuleCandidateProcessingInput:
    rule_id: str
    processing_status: str
    note: str = ""


@dataclass(frozen=True)
class RuleCandidateProcessing:
    id: str
    rule_id: str
    processing_status: str
    note: str
    created_at: str


@dataclass(frozen=True)
class CaseUnitReviewNoteInput:
    case_id: str
    review_status: str
    note: str = ""


@dataclass(frozen=True)
class CaseUnitReviewNote:
    id: str
    case_id: str
    review_status: str
    note: str
    created_at: str


@dataclass(frozen=True)
class RuleRevisionCandidate:
    rule_id: str
    total_reviews: int
    improved_count: int
    unchanged_count: int
    worse_count: int
    inconclusive_count: int
    sample_status: str
    note: str
    note_created_at: str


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
        raise ValueError(f"decision card not found: {review_input.decision_card_id}")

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


def list_rule_effect_report(
    conn: sqlite3.Connection,
) -> list[RuleEffectReportRow]:
    rows = conn.execute(
        """
        select
          coalesce(
            json_extract(decision_cards.payload_json, '$.diagnosis_rule_id'),
            'D-00'
          ) as rule_id,
          count(*) as total_reviews,
          sum(case when decision_reviews.outcome = 'improved' then 1 else 0 end)
            as improved_count,
          sum(case when decision_reviews.outcome = 'unchanged' then 1 else 0 end)
            as unchanged_count,
          sum(case when decision_reviews.outcome = 'worse' then 1 else 0 end)
            as worse_count,
          sum(case when decision_reviews.outcome = 'inconclusive' then 1 else 0 end)
            as inconclusive_count,
          max(decision_reviews.reviewed_at) as latest_reviewed_at
        from decision_reviews
        join decision_cards
          on decision_cards.id = decision_reviews.decision_card_id
        group by rule_id
        order by total_reviews desc, latest_reviewed_at desc, rule_id asc
        """
    ).fetchall()

    return [
        RuleEffectReportRow(
            rule_id=row["rule_id"],
            total_reviews=row["total_reviews"],
            improved_count=row["improved_count"],
            unchanged_count=row["unchanged_count"],
            worse_count=row["worse_count"],
            inconclusive_count=row["inconclusive_count"],
            latest_reviewed_at=row["latest_reviewed_at"],
            sample_status="样本不足" if row["total_reviews"] < 5 else "可观察",
        )
        for row in rows
    ]


def list_knowledge_source_review_report(
    conn: sqlite3.Connection,
) -> list[KnowledgeSourceReviewReportRow]:
    rows = conn.execute(
        """
        select
          json_extract(source.value, '$.document_id') as document_id,
          json_extract(source.value, '$.title') as title,
          json_extract(source.value, '$.layer') as layer,
          json_extract(source.value, '$.source_path') as source_path,
          count(*) as total_reviews,
          sum(case when decision_reviews.outcome = 'improved' then 1 else 0 end)
            as improved_count,
          sum(case when decision_reviews.outcome = 'unchanged' then 1 else 0 end)
            as unchanged_count,
          sum(case when decision_reviews.outcome = 'worse' then 1 else 0 end)
            as worse_count,
          sum(case when decision_reviews.outcome = 'inconclusive' then 1 else 0 end)
            as inconclusive_count,
          max(decision_reviews.reviewed_at) as latest_reviewed_at
        from decision_reviews
        join decision_cards
          on decision_cards.id = decision_reviews.decision_card_id
        join json_each(
          decision_cards.payload_json,
          '$.judgment_context.source_refs'
        ) as source
        where coalesce(
          json_extract(source.value, '$.document_id'),
          ''
        ) != ''
        group by document_id, title, layer, source_path
        order by total_reviews desc, latest_reviewed_at desc, document_id asc
        """
    ).fetchall()

    return [
        KnowledgeSourceReviewReportRow(
            document_id=row["document_id"],
            title=row["title"] or "",
            layer=row["layer"] or "",
            source_path=row["source_path"] or "",
            total_reviews=row["total_reviews"],
            improved_count=row["improved_count"],
            unchanged_count=row["unchanged_count"],
            worse_count=row["worse_count"],
            inconclusive_count=row["inconclusive_count"],
            latest_reviewed_at=row["latest_reviewed_at"],
            sample_status="样本不足" if row["total_reviews"] < 5 else "可观察",
        )
        for row in rows
    ]


def save_knowledge_source_review_note(
    conn: sqlite3.Connection, note_input: KnowledgeSourceReviewNoteInput
) -> str:
    document_id = note_input.document_id.strip()
    if not document_id:
        raise ValueError("document id is required")
    if note_input.review_status not in KNOWLEDGE_SOURCE_REVIEW_STATUSES:
        raise ValueError(
            f"unsupported knowledge source review status: {note_input.review_status}"
        )

    note_id = f"ksrn_{uuid4().hex}"
    conn.execute(
        """
        insert into knowledge_source_review_notes (
          id,
          document_id,
          review_status,
          note
        ) values (?, ?, ?, ?)
        """,
        (
            note_id,
            document_id,
            note_input.review_status,
            note_input.note.strip(),
        ),
    )
    conn.commit()
    return note_id


def list_latest_knowledge_source_review_notes(
    conn: sqlite3.Connection, document_ids: list[str]
) -> dict[str, KnowledgeSourceReviewNote]:
    clean_ids = [
        document_id.strip() for document_id in document_ids if document_id.strip()
    ]
    if not clean_ids:
        return {}
    placeholders = ", ".join("?" for _ in clean_ids)
    rows = conn.execute(
        f"""
        select
          id,
          document_id,
          review_status,
          note,
          created_at
        from knowledge_source_review_notes
        where document_id in ({placeholders})
        order by created_at desc, rowid desc
        """,
        clean_ids,
    ).fetchall()

    latest = {}
    for row in rows:
        document_id = row["document_id"]
        if document_id in latest:
            continue
        latest[document_id] = KnowledgeSourceReviewNote(
            id=row["id"],
            document_id=document_id,
            review_status=row["review_status"],
            note=row["note"],
            created_at=row["created_at"],
        )
    return latest


def save_rule_review_note(
    conn: sqlite3.Connection, note_input: RuleReviewNoteInput
) -> str:
    rule_id = note_input.rule_id.strip()
    if not rule_id:
        raise ValueError("rule id is required")
    if note_input.review_status not in RULE_REVIEW_STATUSES:
        raise ValueError(f"unsupported rule review status: {note_input.review_status}")

    note_id = f"rrn_{uuid4().hex}"
    conn.execute(
        """
        insert into rule_review_notes (
          id,
          rule_id,
          review_status,
          note
        ) values (?, ?, ?, ?)
        """,
        (
            note_id,
            rule_id,
            note_input.review_status,
            note_input.note.strip(),
        ),
    )
    conn.commit()
    return note_id


def list_latest_rule_review_notes(
    conn: sqlite3.Connection, rule_ids: list[str]
) -> dict[str, RuleReviewNote]:
    clean_rule_ids = [rule_id.strip() for rule_id in rule_ids if rule_id.strip()]
    if not clean_rule_ids:
        return {}
    placeholders = ", ".join("?" for _ in clean_rule_ids)
    rows = conn.execute(
        f"""
        select
          id,
          rule_id,
          review_status,
          note,
          created_at
        from rule_review_notes
        where rule_id in ({placeholders})
        order by created_at desc, rowid desc
        """,
        clean_rule_ids,
    ).fetchall()

    latest: dict[str, RuleReviewNote] = {}
    for row in rows:
        rule_id = row["rule_id"]
        if rule_id in latest:
            continue
        latest[rule_id] = RuleReviewNote(
            id=row["id"],
            rule_id=rule_id,
            review_status=row["review_status"],
            note=row["note"],
            created_at=row["created_at"],
        )
    return latest


def save_rule_candidate_processing(
    conn: sqlite3.Connection, processing_input: RuleCandidateProcessingInput
) -> str:
    rule_id = processing_input.rule_id.strip()
    if not rule_id:
        raise ValueError("rule id is required")
    if processing_input.processing_status not in RULE_CANDIDATE_PROCESSING_STATUSES:
        raise ValueError(
            "unsupported rule candidate processing status: "
            f"{processing_input.processing_status}"
        )

    processing_id = f"rcp_{uuid4().hex}"
    conn.execute(
        """
        insert into rule_candidate_processing (
          id,
          rule_id,
          processing_status,
          note
        ) values (?, ?, ?, ?)
        """,
        (
            processing_id,
            rule_id,
            processing_input.processing_status,
            processing_input.note.strip(),
        ),
    )
    conn.commit()
    return processing_id


def list_latest_rule_candidate_processing(
    conn: sqlite3.Connection, rule_ids: list[str]
) -> dict[str, RuleCandidateProcessing]:
    clean_rule_ids = [rule_id.strip() for rule_id in rule_ids if rule_id.strip()]
    if not clean_rule_ids:
        return {}
    placeholders = ", ".join("?" for _ in clean_rule_ids)
    rows = conn.execute(
        f"""
        select
          id,
          rule_id,
          processing_status,
          note,
          created_at
        from rule_candidate_processing
        where rule_id in ({placeholders})
        order by created_at desc, rowid desc
        """,
        clean_rule_ids,
    ).fetchall()

    latest: dict[str, RuleCandidateProcessing] = {}
    for row in rows:
        rule_id = row["rule_id"]
        if rule_id in latest:
            continue
        latest[rule_id] = RuleCandidateProcessing(
            id=row["id"],
            rule_id=rule_id,
            processing_status=row["processing_status"],
            note=row["note"],
            created_at=row["created_at"],
        )
    return latest


def save_case_unit_review_note(
    conn: sqlite3.Connection, note_input: CaseUnitReviewNoteInput
) -> str:
    case_id = note_input.case_id.strip()
    if not case_id:
        raise ValueError("case id is required")
    if note_input.review_status not in CASE_UNIT_REVIEW_STATUSES:
        raise ValueError(
            f"unsupported case unit review status: {note_input.review_status}"
        )

    note_id = f"cur_{uuid4().hex}"
    conn.execute(
        """
        insert into case_unit_review_notes (
          id,
          case_id,
          review_status,
          note
        ) values (?, ?, ?, ?)
        """,
        (
            note_id,
            case_id,
            note_input.review_status,
            note_input.note.strip(),
        ),
    )
    conn.commit()
    return note_id


def list_latest_case_unit_review_notes(
    conn: sqlite3.Connection, case_ids: list[str]
) -> dict[str, CaseUnitReviewNote]:
    clean_case_ids = [case_id.strip() for case_id in case_ids if case_id.strip()]
    if not clean_case_ids:
        return {}
    placeholders = ", ".join("?" for _ in clean_case_ids)
    rows = conn.execute(
        f"""
        select
          id,
          case_id,
          review_status,
          note,
          created_at
        from case_unit_review_notes
        where case_id in ({placeholders})
        order by created_at desc, rowid desc
        """,
        clean_case_ids,
    ).fetchall()

    latest: dict[str, CaseUnitReviewNote] = {}
    for row in rows:
        case_id = row["case_id"]
        if case_id in latest:
            continue
        latest[case_id] = CaseUnitReviewNote(
            id=row["id"],
            case_id=case_id,
            review_status=row["review_status"],
            note=row["note"],
            created_at=row["created_at"],
        )
    return latest


def list_rule_revision_candidates(
    conn: sqlite3.Connection,
) -> list[RuleRevisionCandidate]:
    rows = conn.execute(
        """
        with latest_notes as (
          select
            id,
            rule_id,
            review_status,
            note,
            created_at,
            row_number() over (
              partition by rule_id
              order by created_at desc, rowid desc
            ) as rn
          from rule_review_notes
        ),
        review_counts as (
          select
            coalesce(
              json_extract(decision_cards.payload_json, '$.diagnosis_rule_id'),
              'D-00'
            ) as rule_id,
            count(*) as total_reviews,
            sum(case when decision_reviews.outcome = 'improved' then 1 else 0 end)
              as improved_count,
            sum(case when decision_reviews.outcome = 'unchanged' then 1 else 0 end)
              as unchanged_count,
            sum(case when decision_reviews.outcome = 'worse' then 1 else 0 end)
              as worse_count,
            sum(case when decision_reviews.outcome = 'inconclusive' then 1 else 0 end)
              as inconclusive_count
          from decision_reviews
          join decision_cards
            on decision_cards.id = decision_reviews.decision_card_id
          group by rule_id
        )
        select
          latest_notes.rule_id,
          coalesce(review_counts.total_reviews, 0) as total_reviews,
          coalesce(review_counts.improved_count, 0) as improved_count,
          coalesce(review_counts.unchanged_count, 0) as unchanged_count,
          coalesce(review_counts.worse_count, 0) as worse_count,
          coalesce(review_counts.inconclusive_count, 0) as inconclusive_count,
          latest_notes.note,
          latest_notes.created_at as note_created_at
        from latest_notes
        left join review_counts
          on review_counts.rule_id = latest_notes.rule_id
        where latest_notes.rn = 1
          and latest_notes.review_status = 'revision_candidate'
        order by latest_notes.created_at desc, latest_notes.rule_id asc
        """
    ).fetchall()

    return [
        RuleRevisionCandidate(
            rule_id=row["rule_id"],
            total_reviews=row["total_reviews"],
            improved_count=row["improved_count"],
            unchanged_count=row["unchanged_count"],
            worse_count=row["worse_count"],
            inconclusive_count=row["inconclusive_count"],
            sample_status="样本不足" if row["total_reviews"] < 5 else "可观察",
            note=row["note"],
            note_created_at=row["note_created_at"],
        )
        for row in rows
    ]
