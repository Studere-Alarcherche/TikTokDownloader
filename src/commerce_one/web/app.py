from __future__ import annotations

from html import escape
import json
from pathlib import Path
from urllib.parse import parse_qs
import re
import sqlite3
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from commerce_one.core.db import connect, initialize_schema
from commerce_one.judgment.decision_card import (
    DecisionCardInput,
    build_decision_card,
    save_decision_card,
)
from commerce_one.judgment.decision_review import (
    DecisionReviewInput,
    KnowledgeSourceReviewNoteInput,
    RuleCandidateProcessingInput,
    RuleReviewNoteInput,
    list_latest_decision_reviews,
    list_latest_knowledge_source_review_notes,
    list_latest_rule_candidate_processing,
    list_latest_rule_review_notes,
    list_knowledge_source_review_report,
    list_rule_effect_report,
    list_rule_revision_candidates,
    save_rule_candidate_processing,
    save_knowledge_source_review_note,
    save_rule_review_note,
    save_decision_review,
)
from commerce_one.judgment.combination_rules import diagnose_combination
from commerce_one.judgment.structured_input import (
    StructuredDiagnosisInput,
    compile_structured_diagnosis,
)
from commerce_one.judgment.answer_acceptance import DEFAULT_ANSWER_ACCEPTANCE_CASES
from commerce_one.knowledge.adapter_manifest import resolve_adapter_manifest
from commerce_one.knowledge.local_library import (
    KnowledgeHealth,
    LocalKnowledgeSyncResult,
    get_knowledge_health,
    list_knowledge_layer_counts,
    sync_local_knowledge,
)
from commerce_one.knowledge.retrieval import retrieve_knowledge, route_problem


def create_app(
    db_path: str | Path, *, knowledge_root: str | Path | None = None
) -> FastAPI:
    app = FastAPI(title="commerce-one")
    app.state.db_path = Path(db_path)
    app.state.knowledge_root = Path(knowledge_root) if knowledge_root else None

    @app.get("/", response_class=HTMLResponse)
    def home() -> str:
        with connect(app.state.db_path) as conn:
            initialize_schema(conn)
            knowledge_health = _sync_knowledge_health(
                conn,
                app.state.knowledge_root,
            )
            cards = list_recent_decision_cards(conn)
            knowledge_source_review_report = list_knowledge_source_review_report(conn)
            knowledge_source_review_report = (
                attach_latest_knowledge_source_review_notes(
                    conn, knowledge_source_review_report
                )
            )
            rule_effect_report = list_rule_effect_report(conn)
            rule_effect_report = attach_latest_rule_review_notes(
                conn, rule_effect_report
            )
            rule_revision_candidates = list_rule_revision_candidates(conn)
            rule_revision_candidates = attach_latest_rule_candidate_processing(
                conn, rule_revision_candidates
            )
            knowledge_counts = (
                list_knowledge_layer_counts(conn)
                if knowledge_health.get("status") in {"active", "rejected"}
                else {}
            )
        return render_decision_cards_page(
            cards,
            knowledge_counts=knowledge_counts,
            knowledge_health=knowledge_health,
            knowledge_source_review_report=knowledge_source_review_report,
            rule_effect_report=rule_effect_report,
            rule_revision_candidates=rule_revision_candidates,
        )

    @app.get("/knowledge/search")
    def knowledge_search(q: str, limit: int = 8) -> dict[str, object]:
        with connect(app.state.db_path) as conn:
            initialize_schema(conn)
            if app.state.knowledge_root:
                _require_knowledge_sync(conn, app.state.knowledge_root)
            results = retrieve_knowledge(conn, query=q, limit=min(max(limit, 1), 20))
        return {
            "query": q,
            "route": route_problem(q).as_dict(),
            "results": [result.as_dict() for result in results],
        }

    @app.post("/decision-cards")
    async def create_decision_card(
        request: Request,
    ) -> RedirectResponse:
        form = parse_qs((await request.body()).decode("utf-8"))
        compiled = compile_structured_diagnosis(
            StructuredDiagnosisInput(
                target_id=_form_value(form, "target_id", "manual"),
                own_link_id=_form_value(form, "own_link_id", "link"),
                sample_days=_form_value(form, "sample_days", "3"),
                impressions_trend=_form_value(form, "impressions_trend", "unknown"),
                ctr_trend=_form_value(form, "ctr_trend", "unknown"),
                conversion_trend=_form_value(form, "conversion_trend", "unknown"),
                orders_trend=_form_value(form, "orders_trend", "unknown"),
                roi_trend=_form_value(form, "roi_trend", "unknown"),
                spend_trend=_form_value(form, "spend_trend", "unknown"),
                competitor_change=_form_value(form, "competitor_change"),
                recent_action=_form_value(form, "recent_action"),
                notes=_form_value(form, "notes"),
                has_profit="has_profit" in form,
                has_sku_mix="has_sku_mix" in form,
                has_recent_actions="has_recent_actions" in form,
                has_competitor_evidence="has_competitor_evidence" in form,
            )
        )
        diagnosis = diagnose_combination(compiled)
        with connect(app.state.db_path) as conn:
            initialize_schema(conn)
            if app.state.knowledge_root:
                _require_knowledge_sync(conn, app.state.knowledge_root)
            retrieved_knowledge = retrieve_knowledge(
                conn, query=compiled.search_text, limit=4
            )
            card = build_decision_card(
                DecisionCardInput(
                    target_id=compiled.target_id,
                    own_link_id=compiled.own_link_id,
                    problem_type="structured_diagnosis",
                    judgment=diagnosis.judgment,
                    evidence=compiled.evidence,
                    gaps=compiled.gaps,
                    proposed_actions=diagnosis.proposed_actions,
                    rule_context=compiled.rule_context,
                    knowledge_cards=[],
                    review_after_hours=48,
                    retrieved_knowledge=retrieved_knowledge,
                    diagnosis_rule_id=diagnosis.rule_id,
                    match_reasons=diagnosis.match_reasons,
                    business_forbidden_actions=diagnosis.forbidden_actions,
                )
            )
            save_decision_card(conn, card)
        return RedirectResponse("/", status_code=303)

    @app.post("/decision-cards/{decision_card_id}/reviews")
    async def create_decision_review(
        decision_card_id: str, request: Request
    ) -> RedirectResponse:
        form = parse_qs((await request.body()).decode("utf-8"))
        review_input = DecisionReviewInput(
            decision_card_id=decision_card_id,
            outcome=_form_value(form, "outcome"),
            action_executed="action_executed" in form,
            observed_metrics=_form_value(form, "observed_metrics"),
            notes=_form_value(form, "notes"),
        )
        with connect(app.state.db_path) as conn:
            initialize_schema(conn)
            try:
                save_decision_review(conn, review_input)
            except ValueError as error:
                status_code = (
                    404 if str(error).startswith("decision card not found") else 400
                )
                raise HTTPException(
                    status_code=status_code, detail=str(error)
                ) from error
        return RedirectResponse("/", status_code=303)

    @app.post("/rules/{rule_id}/review-notes")
    async def create_rule_review_note(
        rule_id: str, request: Request
    ) -> RedirectResponse:
        form = parse_qs((await request.body()).decode("utf-8"))
        note_input = RuleReviewNoteInput(
            rule_id=rule_id,
            review_status=_form_value(form, "review_status"),
            note=_form_value(form, "note"),
        )
        with connect(app.state.db_path) as conn:
            initialize_schema(conn)
            try:
                save_rule_review_note(conn, note_input)
            except ValueError as error:
                raise HTTPException(status_code=400, detail=str(error)) from error
        return RedirectResponse("/", status_code=303)

    @app.post("/knowledge-sources/{document_id}/review-notes")
    async def create_knowledge_source_review_note(
        document_id: str, request: Request
    ) -> RedirectResponse:
        form = parse_qs((await request.body()).decode("utf-8"))
        note_input = KnowledgeSourceReviewNoteInput(
            document_id=document_id,
            review_status=_form_value(form, "review_status"),
            note=_form_value(form, "note"),
        )
        with connect(app.state.db_path) as conn:
            initialize_schema(conn)
            try:
                save_knowledge_source_review_note(conn, note_input)
            except ValueError as error:
                raise HTTPException(status_code=400, detail=str(error)) from error
        return RedirectResponse("/", status_code=303)

    @app.post("/rules/{rule_id}/candidate-processing")
    async def create_rule_candidate_processing(
        rule_id: str, request: Request
    ) -> RedirectResponse:
        form = parse_qs((await request.body()).decode("utf-8"))
        processing_input = RuleCandidateProcessingInput(
            rule_id=rule_id,
            processing_status=_form_value(form, "processing_status"),
            note=_form_value(form, "note"),
        )
        with connect(app.state.db_path) as conn:
            initialize_schema(conn)
            try:
                save_rule_candidate_processing(conn, processing_input)
            except ValueError as error:
                raise HTTPException(status_code=400, detail=str(error)) from error
        return RedirectResponse("/", status_code=303)

    return app


def _require_knowledge_sync(
    conn: sqlite3.Connection, knowledge_root: Path
) -> LocalKnowledgeSyncResult:
    try:
        return sync_local_knowledge(conn, knowledge_root)
    except (OSError, ValueError) as error:
        raise HTTPException(
            status_code=503,
            detail=f"knowledge sync failed: {error}",
        ) from error


def _sync_knowledge_health(
    conn: sqlite3.Connection,
    knowledge_root: Path | None,
) -> dict[str, object]:
    if knowledge_root is None:
        return _knowledge_health_payload(None, status="not_connected")

    resolved_root = str(knowledge_root.resolve())
    acceptance_total_count = 0
    try:
        manifest = resolve_adapter_manifest(knowledge_root)
        if manifest.acceptance_suite_id == "default_answer_acceptance_v1":
            acceptance_total_count = len(DEFAULT_ANSWER_ACCEPTANCE_CASES)
        sync_local_knowledge(
            conn,
            knowledge_root,
            require_acceptance=acceptance_total_count > 0,
        )
    except (OSError, ValueError) as error:
        health = get_knowledge_health(
            conn,
            source_root=resolved_root,
            acceptance_total_count=acceptance_total_count,
        )
        if health.status == "rejected":
            return _knowledge_health_payload(health)
        return _knowledge_health_payload(
            None,
            status="connection_failed",
            error_message=str(error),
            source_root=resolved_root,
        )

    health = get_knowledge_health(
        conn,
        source_root=resolved_root,
        acceptance_total_count=acceptance_total_count,
    )
    return _knowledge_health_payload(health)


def _knowledge_health_payload(
    health: KnowledgeHealth | None,
    *,
    status: str = "",
    error_message: str = "",
    source_root: str = "",
) -> dict[str, object]:
    if health is None:
        return {
            "status": status,
            "adapter_id": "",
            "manifest_origin": "",
            "format": "",
            "active_count": 0,
            "candidate_count": 0,
            "acceptance_passed": False,
            "acceptance_passed_count": 0,
            "acceptance_total_count": 0,
            "error_message": error_message,
            "root": source_root,
        }
    return {
        "status": health.status,
        "adapter_id": health.adapter_id,
        "manifest_origin": health.manifest_origin,
        "format": health.source_format,
        "active_count": health.active_count,
        "candidate_count": health.candidate_count,
        "acceptance_passed": health.acceptance_passed,
        "acceptance_passed_count": health.acceptance_passed_count,
        "acceptance_total_count": health.acceptance_total_count,
        "error_message": health.error_message,
        "root": health.source_root,
    }


def list_recent_decision_cards(
    conn: sqlite3.Connection, *, limit: int = 12
) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        select payload_json
        from decision_cards
        order by created_at desc, id desc
        limit ?
        """,
        (limit,),
    ).fetchall()
    cards = [json.loads(row["payload_json"]) for row in rows]
    latest_reviews = list_latest_decision_reviews(
        conn, [str(card.get("id", "")) for card in cards]
    )
    for card in cards:
        review = latest_reviews.get(str(card.get("id", "")))
        if review is None:
            continue
        card["latest_review"] = {
            "id": review.id,
            "outcome": review.outcome,
            "action_executed": review.action_executed,
            "observed_metrics": review.observed_metrics,
            "notes": review.notes,
            "reviewed_at": review.reviewed_at,
        }
    return cards


def attach_latest_rule_review_notes(
    conn: sqlite3.Connection, rows: list[Any]
) -> list[dict[str, Any]]:
    latest_notes = list_latest_rule_review_notes(
        conn, [str(row.rule_id) for row in rows]
    )
    view_rows = []
    for row in rows:
        latest_note = latest_notes.get(str(row.rule_id))
        view_row = {
            "rule_id": row.rule_id,
            "total_reviews": row.total_reviews,
            "improved_count": row.improved_count,
            "unchanged_count": row.unchanged_count,
            "worse_count": row.worse_count,
            "inconclusive_count": row.inconclusive_count,
            "latest_reviewed_at": row.latest_reviewed_at,
            "sample_status": row.sample_status,
            "latest_note": None,
        }
        if latest_note is not None:
            view_row["latest_note"] = {
                "review_status": latest_note.review_status,
                "note": latest_note.note,
                "created_at": latest_note.created_at,
            }
        view_rows.append(view_row)
    return view_rows


def attach_latest_knowledge_source_review_notes(
    conn: sqlite3.Connection, rows: list[Any]
) -> list[dict[str, Any]]:
    latest_notes = list_latest_knowledge_source_review_notes(
        conn, [str(row.document_id) for row in rows]
    )
    view_rows = []
    for row in rows:
        latest_note = latest_notes.get(str(row.document_id))
        view_row = {
            "document_id": row.document_id,
            "title": row.title,
            "layer": row.layer,
            "source_path": row.source_path,
            "total_reviews": row.total_reviews,
            "improved_count": row.improved_count,
            "unchanged_count": row.unchanged_count,
            "worse_count": row.worse_count,
            "inconclusive_count": row.inconclusive_count,
            "latest_reviewed_at": row.latest_reviewed_at,
            "sample_status": row.sample_status,
            "latest_note": None,
        }
        if latest_note is not None:
            view_row["latest_note"] = {
                "review_status": latest_note.review_status,
                "note": latest_note.note,
                "created_at": latest_note.created_at,
            }
        view_rows.append(view_row)
    return view_rows


def attach_latest_rule_candidate_processing(
    conn: sqlite3.Connection, rows: list[Any]
) -> list[dict[str, Any]]:
    latest_processing = list_latest_rule_candidate_processing(
        conn, [str(row.rule_id) for row in rows]
    )
    view_rows = []
    for row in rows:
        processing = latest_processing.get(str(row.rule_id))
        view_row = {
            "rule_id": row.rule_id,
            "total_reviews": row.total_reviews,
            "improved_count": row.improved_count,
            "unchanged_count": row.unchanged_count,
            "worse_count": row.worse_count,
            "inconclusive_count": row.inconclusive_count,
            "sample_status": row.sample_status,
            "note": row.note,
            "note_created_at": row.note_created_at,
            "latest_processing": None,
        }
        if processing is not None:
            view_row["latest_processing"] = {
                "processing_status": processing.processing_status,
                "note": processing.note,
                "created_at": processing.created_at,
            }
        view_rows.append(view_row)
    return view_rows


def render_decision_cards_page(
    cards: list[dict[str, Any]],
    *,
    knowledge_counts: dict[str, int] | None = None,
    knowledge_health: dict[str, object] | None = None,
    knowledge_source_review_report: list[Any] | None = None,
    rule_effect_report: list[Any] | None = None,
    rule_revision_candidates: list[Any] | None = None,
) -> str:
    knowledge_counts = knowledge_counts or {}
    knowledge_health = knowledge_health or {}
    knowledge_source_review_report = knowledge_source_review_report or []
    rule_effect_report = rule_effect_report or []
    rule_revision_candidates = rule_revision_candidates or []
    body = "\n".join(_render_card(card) for card in cards)
    if not body:
        body = '<section class="empty">暂无 decision cards。</section>'
    knowledge_strip = _render_knowledge_health_strip(
        knowledge_health,
        knowledge_counts,
    )

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>commerce-one 行动卡</title>
  <style>
    :root {{
      color-scheme: dark;
      --surface: #0B0C0A;
      --panel: #000000;
      --line: #2B2F2A;
      --text: #E7F1E8;
      --muted: #8E9A90;
      --signal: #00E676;
      --risk: #FF3B30;
    }}
    * {{
      box-sizing: border-box;
    }}
    body {{
      margin: 0;
      background: var(--surface);
      color: var(--text);
      font-family: "IBM Plex Mono", "JetBrains Mono", monospace;
      font-variant-numeric: tabular-nums;
    }}
    main {{
      max-width: 1180px;
      margin: 0 auto;
      padding: 32px 20px 56px;
    }}
    header {{
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 16px;
      align-items: end;
      border-bottom: 1px solid var(--line);
      padding-bottom: 18px;
      margin-bottom: 22px;
    }}
    h1 {{
      margin: 0;
      font-size: 28px;
      line-height: 1.1;
      font-weight: 700;
      letter-spacing: 0;
    }}
    .count {{
      color: var(--signal);
      border: 1px solid var(--signal);
      padding: 8px 10px;
      white-space: nowrap;
    }}
    .knowledge-health {{
      display: grid;
      grid-template-columns: minmax(220px, 1.4fr) repeat(5, minmax(92px, .7fr));
      margin-bottom: 22px;
      border-top: 1px solid var(--line);
      border-bottom: 1px solid var(--line);
      background: var(--panel);
    }}
    .health-cell {{
      min-width: 0;
      padding: 11px 12px;
      border-right: 1px solid var(--line);
    }}
    .health-cell:last-child {{
      border-right: 0;
    }}
    .health-label {{
      display: block;
      margin-bottom: 5px;
      color: var(--muted);
      font-size: 10px;
      line-height: 1.2;
    }}
    .health-value {{
      display: block;
      color: var(--text);
      font-size: 13px;
      font-weight: 500;
      line-height: 1.35;
      overflow-wrap: anywhere;
    }}
    .health-value.ok {{
      color: var(--signal);
    }}
    .health-value.failed {{
      color: var(--risk);
    }}
    .health-detail {{
      display: block;
      margin-top: 5px;
      color: var(--muted);
      font-size: 10px;
      line-height: 1.35;
      overflow-wrap: anywhere;
    }}
    .intake {{
      display: grid;
      gap: 12px;
      border: 1px solid var(--line);
      background: var(--panel);
      padding: 14px;
      margin-bottom: 14px;
    }}
    .rule-report {{
      border: 1px solid var(--line);
      background: var(--panel);
      margin-bottom: 14px;
    }}
    .revision-candidates {{
      border: 1px solid var(--line);
      background: var(--panel);
      margin-bottom: 14px;
    }}
    .revision-candidates-head {{
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 12px;
      padding: 12px 14px;
      border-bottom: 1px solid var(--line);
    }}
    .revision-candidates-title {{
      color: var(--signal);
      font-size: 13px;
    }}
    .revision-candidates-note {{
      color: var(--muted);
      font-size: 12px;
      text-align: right;
    }}
    .revision-candidates-empty {{
      padding: 12px 14px;
      color: var(--muted);
      font-size: 13px;
    }}
    .rule-report-head {{
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 12px;
      padding: 12px 14px;
      border-bottom: 1px solid var(--line);
    }}
    .rule-report-title {{
      color: var(--signal);
      font-size: 13px;
    }}
    .rule-report-note {{
      color: var(--muted);
      font-size: 12px;
      text-align: right;
    }}
    .rule-report-table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 12px;
    }}
    .rule-report-table th,
    .rule-report-table td {{
      border-right: 1px solid var(--line);
      border-bottom: 1px solid var(--line);
      padding: 9px 10px;
      text-align: left;
      white-space: nowrap;
    }}
    .rule-note {{
      display: grid;
      gap: 5px;
      white-space: normal;
      min-width: 220px;
    }}
    .rule-note-status {{
      color: var(--text);
    }}
    .rule-note-text {{
      color: var(--muted);
      line-height: 1.45;
      overflow-wrap: anywhere;
    }}
    .rule-note-form {{
      display: grid;
      gap: 6px;
      min-width: 220px;
    }}
    .rule-note-form select {{
      width: 100%;
      border: 1px solid var(--line);
      border-radius: 0;
      background: #050604;
      color: var(--text);
      font: inherit;
      padding: 8px;
    }}
    .rule-note-form input {{
      padding: 8px;
    }}
    .rule-note-form button {{
      width: 100%;
    }}
    .rule-report-table th:last-child,
    .rule-report-table td:last-child {{
      border-right: 0;
    }}
    .rule-report-table tr:last-child td {{
      border-bottom: 0;
    }}
    .rule-report-empty {{
      padding: 12px 14px;
      color: var(--muted);
      font-size: 13px;
    }}
    .identity-grid,
    .context-grid {{
      display: grid;
      grid-template-columns: 1fr 1fr 120px;
      gap: 10px;
    }}
    .context-grid {{
      grid-template-columns: 1fr 1fr 1.4fr;
      margin-top: 10px;
    }}
    .metrics-grid {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 8px;
      margin-top: 10px;
    }}
    label {{
      display: grid;
      gap: 6px;
      color: var(--muted);
      font-size: 12px;
    }}
    input,
    textarea,
    button {{
      width: 100%;
      border: 1px solid var(--line);
      border-radius: 0;
      background: #050604;
      color: var(--text);
      font: inherit;
      padding: 9px 10px;
    }}
    textarea {{
      min-height: 82px;
      resize: vertical;
    }}
    .check-row {{
      display: flex;
      flex-wrap: wrap;
      gap: 14px;
      align-items: center;
    }}
    .check-row label {{
      display: inline-flex;
      grid-template-columns: none;
      flex-direction: row;
      align-items: center;
      gap: 8px;
    }}
    input[type="checkbox"] {{
      width: auto;
    }}
    .trend-field {{
      min-width: 0;
      border: 1px solid var(--line);
      padding: 9px;
    }}
    .segmented {{
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 2px;
    }}
    .segmented label {{
      display: block;
      position: relative;
      cursor: pointer;
    }}
    .segmented input {{
      position: absolute;
      opacity: 0;
      pointer-events: none;
    }}
    .segmented span {{
      display: grid;
      place-items: center;
      min-height: 32px;
      border: 1px solid var(--line);
      color: var(--muted);
      font-size: 11px;
    }}
    .segmented input:checked + span {{
      color: var(--panel);
      background: var(--signal);
      border-color: var(--signal);
    }}
    button {{
      width: auto;
      color: var(--signal);
      border-color: var(--signal);
      cursor: pointer;
    }}
    .cards {{
      display: grid;
      gap: 14px;
    }}
    article {{
      border: 1px solid var(--line);
      background: var(--panel);
    }}
    .card-head {{
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 12px;
      padding: 14px;
      border-bottom: 1px solid var(--line);
    }}
    .ids {{
      color: var(--muted);
      font-size: 13px;
      overflow-wrap: anywhere;
    }}
    .rule-id {{
      color: var(--signal);
      margin-right: 8px;
    }}
    .match-reasons {{
      margin-top: 9px;
      color: var(--muted);
      font-size: 12px;
      line-height: 1.5;
    }}
    .section-grid {{
      display: grid;
      grid-template-columns: repeat(6, minmax(0, 1fr));
      border-top: 1px solid var(--line);
    }}
    .section {{
      min-height: 128px;
      padding: 12px;
      border-right: 1px solid var(--line);
    }}
    .section:nth-child(6n) {{
      border-right: 0;
    }}
    .section.basis {{
      grid-column: 1 / -1;
      min-height: auto;
      border-top: 1px solid var(--line);
      border-right: 0;
      background: #050604;
    }}
    .label {{
      color: var(--signal);
      font-size: 12px;
      margin-bottom: 10px;
    }}
    .value {{
      font-size: 13px;
      line-height: 1.55;
      overflow-wrap: anywhere;
    }}
    ul {{
      margin: 0;
      padding-left: 16px;
    }}
    li + li {{
      margin-top: 7px;
    }}
    .basis-list {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
      gap: 8px;
      padding-left: 0;
      list-style: none;
    }}
    .basis-list li {{
      margin: 0;
      border: 1px solid var(--line);
      padding: 10px;
      background: var(--panel);
    }}
    .judgment-context {{
      display: grid;
      gap: 10px;
      margin-bottom: 12px;
    }}
    .context-block {{
      border: 1px solid var(--line);
      background: var(--panel);
      padding: 10px;
    }}
    .context-label {{
      display: block;
      color: var(--signal);
      margin-bottom: 6px;
    }}
    .basis-title {{
      display: block;
      color: var(--text);
      margin-bottom: 6px;
    }}
    .basis-meta,
    .basis-path {{
      display: block;
      color: var(--muted);
      font-size: 12px;
      line-height: 1.45;
    }}
    .basis-path {{
      margin-top: 6px;
      overflow-wrap: anywhere;
    }}
    .risk {{
      color: var(--risk);
    }}
    .review-panel {{
      display: grid;
      gap: 10px;
    }}
    .latest-review {{
      display: grid;
      gap: 5px;
      border-left: 2px solid var(--signal);
      padding-left: 8px;
    }}
    .review-form {{
      display: grid;
      gap: 7px;
    }}
    .review-form select {{
      width: 100%;
      border: 1px solid var(--line);
      border-radius: 0;
      background: #050604;
      color: var(--text);
      font: inherit;
      padding: 8px;
    }}
    .review-form .executed {{
      display: flex;
      grid-template-columns: none;
      flex-direction: row;
      align-items: center;
      gap: 7px;
    }}
    .review-form button {{
      width: 100%;
    }}
    .empty {{
      border: 1px solid var(--line);
      padding: 24px;
      color: var(--muted);
      background: var(--panel);
    }}
    @media (max-width: 960px) {{
      header,
      .card-head,
      .rule-report-head,
      .revision-candidates-head,
      .identity-grid,
      .context-grid,
      .metrics-grid {{
        grid-template-columns: 1fr;
      }}
      .knowledge-health {{
        grid-template-columns: 1fr 1fr;
      }}
      .health-cell {{
        border-bottom: 1px solid var(--line);
      }}
      .health-cell:first-child {{
        grid-column: 1 / -1;
      }}
      .health-cell:nth-child(odd) {{
        border-right: 0;
      }}
      .health-cell:last-child {{
        grid-column: 1 / -1;
        border-bottom: 0;
      }}
      .section-grid {{
        grid-template-columns: 1fr;
      }}
      .section {{
        border-right: 0;
        border-bottom: 1px solid var(--line);
        min-height: auto;
      }}
      .section:last-child {{
        border-bottom: 0;
      }}
      .section.basis {{
        border-top: 0;
      }}
      .rule-report {{
        overflow-x: auto;
      }}
      .revision-candidates {{
        overflow-x: auto;
      }}
    }}
  </style>
</head>
<body>
  <main>
    <header>
      <h1>commerce-one 行动卡</h1>
      <div class="count">decision_cards: {len(cards)}</div>
    </header>
    {knowledge_strip}
    {_render_intake_form()}
    {_render_rule_revision_candidates(rule_revision_candidates)}
    {_render_knowledge_source_review_report(knowledge_source_review_report)}
    {_render_rule_effect_report(rule_effect_report)}
    <div class="cards">
      {body}
    </div>
  </main>
</body>
</html>"""


def _render_knowledge_health_strip(
    health: dict[str, object],
    knowledge_counts: dict[str, int],
) -> str:
    status = str(health.get("status") or "not_connected")
    acceptance_total = int(health.get("acceptance_total_count") or 0)
    acceptance_passed = bool(health.get("acceptance_passed"))
    if status == "active" and acceptance_passed:
        status_text = "全部验收通过"
        status_class = "ok"
    elif status == "active":
        status_text = "知识索引已连接"
        status_class = "ok"
    elif status == "rejected":
        status_text = "知识验收失败"
        status_class = "failed"
    elif status == "connection_failed":
        status_text = "本地知识库连接失败"
        status_class = "failed"
    else:
        status_text = "本地知识库未连接"
        status_class = ""

    origin = {
        "built_in": "内置 manifest",
        "external": "外部 manifest",
    }.get(str(health.get("manifest_origin") or ""), "未配置")
    acceptance_text = (
        f"{int(health.get('acceptance_passed_count') or 0)} / {acceptance_total}"
        if acceptance_total
        else "未配置"
    )
    layer_text = " · ".join(
        f"{layer} {count}" for layer, count in knowledge_counts.items()
    )
    detail = str(health.get("error_message") or "") or layer_text
    root = str(health.get("root") or "")
    if root:
        detail = " · ".join(item for item in (detail, root) if item)

    cells = (
        ("知识状态", status_text, status_class, detail),
        ("ADAPTER", str(health.get("adapter_id") or "未配置"), "", ""),
        ("来源", origin, "", str(health.get("format") or "")),
        ("ACTIVE", str(int(health.get("active_count") or 0)), "ok", ""),
        ("CANDIDATE", str(int(health.get("candidate_count") or 0)), "", ""),
        (
            "保留案例",
            acceptance_text,
            "ok" if acceptance_passed else ("failed" if acceptance_total else ""),
            "",
        ),
    )
    rendered_cells = []
    for label, value, value_class, cell_detail in cells:
        detail_html = (
            f'<span class="health-detail">{escape(cell_detail)}</span>'
            if cell_detail
            else ""
        )
        rendered_cells.append(
            f"""<div class="health-cell">
  <span class="health-label">{escape(label)}</span>
  <strong class="health-value {value_class}">{escape(value)}</strong>
  {detail_html}
</div>"""
        )
    return (
        '<section class="knowledge-health" aria-label="知识健康状态">'
        + "".join(rendered_cells)
        + "</section>"
    )


def _render_intake_form() -> str:
    return f"""<section class="intake">
<form method="post" action="/decision-cards">
  <div class="identity-grid">
    <label>对象
      <input name="target_id" value="manual">
    </label>
    <label>链接
      <input name="own_link_id" value="link-a">
    </label>
    <label>观察周期（天）
      <input name="sample_days" value="3" inputmode="numeric">
    </label>
  </div>
  <div class="metrics-grid">
    {_trend_control("曝光", "impressions_trend")}
    {_trend_control("点击率", "ctr_trend")}
    {_trend_control("转化率", "conversion_trend")}
    {_trend_control("订单", "orders_trend")}
    {_trend_control("投产", "roi_trend")}
    {_trend_control("花费", "spend_trend")}
  </div>
  <div class="context-grid">
    <label>竞品变化
      <input name="competitor_change" placeholder="同规格降价">
    </label>
    <label>最近动作
      <input name="recent_action" placeholder="前两天提过投产">
    </label>
    <label>补充现象
      <input name="notes" placeholder="主图未改；SKU 成交结构暂缺">
    </label>
  </div>
  <div class="check-row">
    <label><input type="checkbox" name="has_profit"> 已有利润</label>
    <label><input type="checkbox" name="has_sku_mix"> 已有 SKU 成交结构</label>
    <label><input type="checkbox" name="has_recent_actions"> 已有最近操作记录</label>
    <label><input type="checkbox" name="has_competitor_evidence"> 已有竞品证据</label>
    <button type="submit">生成行动卡</button>
  </div>
</form>
</section>"""


def _render_rule_revision_candidates(rows: list[Any]) -> str:
    if not rows:
        table = '<div class="revision-candidates-empty">暂无修订候选。</div>'
    else:
        body = "".join(
            f"""<tr>
  <td>{escape(str(_row_value(row, "rule_id")))}</td>
  <td>{_row_value(row, "total_reviews")}</td>
  <td>{_row_value(row, "improved_count")}</td>
  <td>{_row_value(row, "worse_count")}</td>
  <td>{_row_value(row, "inconclusive_count")}</td>
  <td>{escape(str(_row_value(row, "sample_status")))}</td>
  <td>{escape(str(_row_value(row, "note")))}</td>
  <td>{escape(str(_row_value(row, "note_created_at")))}</td>
  <td>{_render_latest_candidate_processing(_row_value(row, "latest_processing"))}</td>
  <td>{_render_candidate_processing_form(str(_row_value(row, "rule_id")))}</td>
</tr>"""
            for row in rows
        )
        table = f"""<table class="rule-report-table">
  <thead>
    <tr>
      <th>规则</th>
      <th>回看数</th>
      <th>改善</th>
      <th>恶化</th>
      <th>无法判断</th>
      <th>状态</th>
      <th>最新备注</th>
      <th>标记时间</th>
      <th>处理状态</th>
      <th>记录处理</th>
    </tr>
  </thead>
  <tbody>{body}</tbody>
</table>"""
    return f"""<section class="revision-candidates">
  <div class="revision-candidates-head">
    <div class="revision-candidates-title">修订候选</div>
    <div class="revision-candidates-note">只读清单，不生成新规则</div>
  </div>
  {table}
</section>"""


def _render_rule_effect_report(rows: list[Any]) -> str:
    if not rows:
        table = '<div class="rule-report-empty">暂无规则回看数据。</div>'
    else:
        body = "".join(
            f"""<tr>
  <td>{escape(str(_row_value(row, "rule_id")))}</td>
  <td>{_row_value(row, "total_reviews")}</td>
  <td>{_row_value(row, "improved_count")}</td>
  <td>{_row_value(row, "unchanged_count")}</td>
  <td>{_row_value(row, "worse_count")}</td>
  <td>{_row_value(row, "inconclusive_count")}</td>
  <td>{escape(str(_row_value(row, "sample_status")))}</td>
  <td>{escape(str(_row_value(row, "latest_reviewed_at")))}</td>
  <td>{_render_latest_rule_note(_row_value(row, "latest_note"))}</td>
  <td>{_render_rule_note_form(str(_row_value(row, "rule_id")))}</td>
</tr>"""
            for row in rows
        )
        table = f"""<table class="rule-report-table">
  <thead>
    <tr>
      <th>规则</th>
      <th>回看数</th>
      <th>改善</th>
      <th>无变化</th>
      <th>恶化</th>
      <th>无法判断</th>
      <th>状态</th>
      <th>最近回看</th>
      <th>人工复盘</th>
      <th>记录</th>
    </tr>
  </thead>
  <tbody>{body}</tbody>
</table>"""
    return f"""<section class="rule-report">
  <div class="rule-report-head">
    <div class="rule-report-title">规则回看</div>
    <div class="rule-report-note">只读统计，不自动改规则</div>
  </div>
  {table}
</section>"""


def _render_knowledge_source_review_report(rows: list[Any]) -> str:
    if not rows:
        table = '<div class="rule-report-empty">暂无依据回看数据。</div>'
    else:
        body = "".join(
            f"""<tr>
  <td>{_render_knowledge_source_identity(row)}</td>
  <td>{_row_value(row, "total_reviews")}</td>
  <td>{_row_value(row, "improved_count")}</td>
  <td>{_row_value(row, "unchanged_count")}</td>
  <td>{_row_value(row, "worse_count")}</td>
  <td>{_row_value(row, "inconclusive_count")}</td>
  <td>{escape(str(_row_value(row, "sample_status")))}</td>
  <td>{escape(str(_row_value(row, "latest_reviewed_at")))}</td>
  <td>{_render_latest_knowledge_source_note(_row_value(row, "latest_note"))}</td>
  <td>{_render_knowledge_source_note_form(str(_row_value(row, "document_id")))}</td>
</tr>"""
            for row in rows
        )
        table = f"""<table class="rule-report-table">
  <thead>
    <tr>
      <th>知识来源</th>
      <th>回看数</th>
      <th>改善</th>
      <th>无变化</th>
      <th>恶化</th>
      <th>无法判断</th>
      <th>状态</th>
      <th>最近回看</th>
      <th>人工复盘</th>
      <th>记录</th>
    </tr>
  </thead>
  <tbody>{body}</tbody>
</table>"""
    return f"""<section class="rule-report">
  <div class="rule-report-head">
    <div class="rule-report-title">依据回看</div>
    <div class="rule-report-note">只读事实，不评价知识好坏</div>
  </div>
  {table}
</section>"""


def _render_knowledge_source_identity(row: Any) -> str:
    document_id = str(_row_value(row, "document_id"))
    title = str(_row_value(row, "title"))
    layer = str(_row_value(row, "layer"))
    source_path = str(_row_value(row, "source_path"))
    source_ref = _source_ref(document_id, source_path)
    return f"""<div class="rule-note">
  <span class="rule-note-status">{escape(f"{source_ref} {title}".strip())}</span>
  <span class="rule-note-text">{escape(layer)}</span>
  <span class="rule-note-text">{escape(source_path)}</span>
</div>"""


def _render_latest_knowledge_source_note(latest_note: object) -> str:
    if not isinstance(latest_note, dict):
        return '<div class="rule-note"><span class="rule-note-text">暂无人工复盘</span></div>'
    status = _knowledge_source_note_status_label(
        str(latest_note.get("review_status", ""))
    )
    note = escape(str(latest_note.get("note", "")))
    note_line = f'<span class="rule-note-text">备注：{note}</span>' if note else ""
    return f"""<div class="rule-note">
  <span class="rule-note-status">人工复盘：{escape(status)}</span>
  {note_line}
</div>"""


def _render_knowledge_source_note_form(document_id: str) -> str:
    escaped_document_id = escape(document_id)
    return f"""<form class="rule-note-form" method="post" action="/knowledge-sources/{escaped_document_id}/review-notes">
  <select name="review_status" aria-label="知识来源人工复盘状态">
    <option value="continue_using">继续使用</option>
    <option value="needs_more_samples">需要补样本</option>
    <option value="possibly_outdated">疑似过时</option>
    <option value="revision_candidate">候选修订</option>
  </select>
  <input name="note" placeholder="人工备注">
  <button type="submit">记录备注</button>
</form>"""


def _knowledge_source_note_status_label(status: str) -> str:
    labels = {
        "continue_using": "继续使用",
        "needs_more_samples": "需要补样本",
        "possibly_outdated": "疑似过时",
        "revision_candidate": "候选修订",
    }
    return labels.get(status, "继续使用")


def _row_value(row: Any, key: str) -> Any:
    if isinstance(row, dict):
        return row.get(key, "")
    return getattr(row, key, "")


def _render_latest_rule_note(latest_note: object) -> str:
    if not isinstance(latest_note, dict):
        return '<div class="rule-note"><span class="rule-note-text">暂无人工复盘</span></div>'
    status = _rule_note_status_label(str(latest_note.get("review_status", "")))
    note = escape(str(latest_note.get("note", "")))
    note_line = f'<span class="rule-note-text">备注：{note}</span>' if note else ""
    return f"""<div class="rule-note">
  <span class="rule-note-status">人工复盘：{escape(status)}</span>
  {note_line}
</div>"""


def _render_rule_note_form(rule_id: str) -> str:
    escaped_rule_id = escape(rule_id)
    return f"""<form class="rule-note-form" method="post" action="/rules/{escaped_rule_id}/review-notes">
  <select name="review_status" aria-label="人工复盘状态">
    <option value="continue_observing">继续观察</option>
    <option value="needs_more_samples">需要补样本</option>
    <option value="possibly_too_broad">疑似规则过宽</option>
    <option value="revision_candidate">候选修订</option>
  </select>
  <input name="note" placeholder="人工备注">
  <button type="submit">记录备注</button>
</form>"""


def _render_latest_candidate_processing(latest_processing: object) -> str:
    if not isinstance(latest_processing, dict):
        return '<div class="rule-note"><span class="rule-note-text">暂无处理记录</span></div>'
    status = _candidate_processing_status_label(
        str(latest_processing.get("processing_status", ""))
    )
    note = escape(str(latest_processing.get("note", "")))
    note_line = f'<span class="rule-note-text">处理记录：{note}</span>' if note else ""
    return f"""<div class="rule-note">
  <span class="rule-note-status">处理状态：{escape(status)}</span>
  {note_line}
</div>"""


def _render_candidate_processing_form(rule_id: str) -> str:
    escaped_rule_id = escape(rule_id)
    return f"""<form class="rule-note-form" method="post" action="/rules/{escaped_rule_id}/candidate-processing">
  <select name="processing_status" aria-label="候选处理状态">
    <option value="deferred">暂缓</option>
    <option value="reviewed">已复盘</option>
    <option value="draft_created">已形成修订草案</option>
  </select>
  <input name="note" placeholder="处理备注">
  <button type="submit">记录处理</button>
</form>"""


def _candidate_processing_status_label(status: str) -> str:
    labels = {
        "deferred": "暂缓",
        "reviewed": "已复盘",
        "draft_created": "已形成修订草案",
    }
    return labels.get(status, "暂缓")


def _rule_note_status_label(status: str) -> str:
    labels = {
        "continue_observing": "继续观察",
        "needs_more_samples": "需要补样本",
        "possibly_too_broad": "疑似规则过宽",
        "revision_candidate": "候选修订",
    }
    return labels.get(status, "继续观察")


def _trend_control(label: str, name: str) -> str:
    options = [
        ("up", "升"),
        ("down", "降"),
        ("flat", "平"),
        ("unknown", "未知"),
    ]
    controls = []
    for value, text in options:
        checked = " checked" if value == "unknown" else ""
        controls.append(
            f'<label><input type="radio" name="{escape(name)}" '
            f'value="{value}"{checked}><span>{text}</span></label>'
        )
    return (
        f'<div class="trend-field"><span class="block-label">{escape(label)}</span>'
        f'<div class="segmented">{"".join(controls)}</div></div>'
    )


def _form_value(form: dict[str, list[str]], key: str, default: str = "") -> str:
    values = form.get(key)
    if not values:
        return default
    value = values[0].strip()
    return value if value else default


def _render_card(card: dict[str, Any]) -> str:
    return f"""<article>
  <div class="card-head">
    <div>
      <div><span class="rule-id">{escape(str(card.get("diagnosis_rule_id", "D-00")))}</span>{escape(str(card.get("judgment", "")))}</div>
      {_render_match_reasons(card.get("match_reasons", []))}
    </div>
    <div class="ids">{escape(str(card.get("target_id", "")))} / {escape(str(card.get("own_link_id", "")))}</div>
  </div>
  <div class="section-grid">
    {_render_section("判断", card.get("judgment", ""))}
    {_render_section("证据", _items(card.get("evidence", []), "summary"))}
    {_render_section("缺口", _items(card.get("gaps", []), "reason"))}
    {_render_section("动作", card.get("recommended_action", ""))}
    {_render_section("禁止", _plain_items(card.get("forbidden_actions", [])), risk=True)}
    {_render_section("回看", _render_review_panel(card))}
    {_render_section("依据", _basis_items(card), section_class="basis")}
  </div>
</article>"""


def _render_match_reasons(match_reasons: object) -> str:
    if not isinstance(match_reasons, list) or not match_reasons:
        return ""
    reasons = " · ".join(escape(str(reason)) for reason in match_reasons)
    return f'<div class="match-reasons">命中原因：{reasons}</div>'


def _render_section(
    label: str, content: str, *, risk: bool = False, section_class: str = ""
) -> str:
    risk_class = " risk" if risk else ""
    class_name = f"section {section_class}".strip()
    return f"""<section class="{class_name}">
  <div class="label">{escape(label)}</div>
  <div class="value{risk_class}">{content}</div>
</section>"""


def _items(items: object, key: str) -> str:
    if not isinstance(items, list) or not items:
        return ""
    values = [
        escape(str(item.get(key, ""))) for item in items if isinstance(item, dict)
    ]
    return _list(values)


def _plain_items(items: object) -> str:
    if not isinstance(items, list) or not items:
        return ""
    return _list([escape(str(item)) for item in items])


def _basis_items(card: dict[str, Any]) -> str:
    items = card.get("basis", [])
    if not isinstance(items, list) or not items:
        source_ledger = ""
    else:
        values = []
        for item in items:
            if not isinstance(item, dict):
                continue
            if item.get("basis_type") == "local_knowledge":
                document_id = item.get("document_id", "")
                title = item.get("title", "")
                layer = item.get("layer", "")
                matched_terms = item.get("matched_terms", [])
                source_path = item.get("source_path", "")
                source_ref = _source_ref(str(document_id), str(source_path))
                terms = "、".join(str(term) for term in matched_terms)
                values.append(
                    (
                        f'<span class="basis-title">{escape(f"{source_ref} {title}".strip())}</span>'
                        f'<span class="basis-meta">{escape(f"{layer} · 命中：{terms}")}</span>'
                        f'<span class="basis-path">{escape(str(source_path))}</span>'
                    )
                )
                continue
            card_id = item.get("knowledge_card_id", "")
            title = item.get("title", "")
            values.append(
                f'<span class="basis-title">{escape(f"{card_id} {title}".strip())}</span>'
            )
        source_ledger = (
            '<div class="context-block"><span class="context-label">来源底账</span>'
            f"{_list(values, class_name='basis-list')}</div>"
        )

    context = _render_judgment_context(card.get("judgment_context"))
    return context + source_ledger


def _render_judgment_context(context: object) -> str:
    if not isinstance(context, dict):
        return ""
    sections = []
    topics = context.get("topics")
    if isinstance(topics, list) and topics:
        sections.append(
            _context_block(
                "判断上下文",
                f"命中主题：{'、'.join(escape(str(topic)) for topic in topics)}",
            )
        )
    principles = context.get("principles")
    if isinstance(principles, list) and principles:
        values = []
        for principle in principles:
            if not isinstance(principle, dict):
                continue
            title = str(principle.get("title", ""))
            summary = str(principle.get("summary", ""))
            values.append(escape(f"{title}：{summary}"))
        sections.append(_context_block("判断原则", _list(values)))
    boundaries = context.get("forbidden_boundaries")
    if isinstance(boundaries, list) and boundaries:
        sections.append(
            _context_block(
                "禁止边界", _list([escape(str(item)) for item in boundaries])
            )
        )
    gaps = context.get("evidence_gaps")
    if isinstance(gaps, list) and gaps:
        sections.append(
            _context_block("证据缺口", _list([escape(str(item)) for item in gaps]))
        )
    warnings = context.get("temporal_warnings")
    if isinstance(warnings, list) and warnings:
        sections.append(
            _context_block("时效风险", _list([escape(str(item)) for item in warnings]))
        )
    if not sections:
        return ""
    return f'<div class="judgment-context">{"".join(sections)}</div>'


def _context_block(label: str, content: str) -> str:
    return f"""<div class="context-block">
  <span class="context-label">{escape(label)}</span>
  {content}
</div>"""


def _review_text(review_plan: object) -> str:
    if not isinstance(review_plan, dict):
        return ""
    hours = review_plan.get("review_after_hours")
    if hours is None:
        return ""
    return escape(f"{hours} 小时后回看")


def _render_review_panel(card: dict[str, Any]) -> str:
    card_id = escape(str(card.get("id", "")))
    plan = _review_text(card.get("review_plan", {}))
    latest = _render_latest_review(card.get("latest_review"))
    return f"""<div class="review-panel">
  <div>{plan}</div>
  {latest}
  <form class="review-form" method="post" action="/decision-cards/{card_id}/reviews">
    <select name="outcome" aria-label="回看结果">
      <option value="improved">改善</option>
      <option value="unchanged">无变化</option>
      <option value="worse">恶化</option>
      <option value="inconclusive">无法判断</option>
    </select>
    <label class="executed"><input type="checkbox" name="action_executed"> 已执行动作</label>
    <input name="observed_metrics" placeholder="观察指标">
    <input name="notes" placeholder="回看备注">
    <button type="submit">记录回看</button>
  </form>
</div>"""


def _render_latest_review(latest_review: object) -> str:
    if not isinstance(latest_review, dict):
        return ""
    outcome_labels = {
        "improved": "改善",
        "unchanged": "无变化",
        "worse": "恶化",
        "inconclusive": "无法判断",
    }
    outcome = outcome_labels.get(str(latest_review.get("outcome", "")), "无法判断")
    action = "已执行" if latest_review.get("action_executed") else "未执行"
    metrics = escape(str(latest_review.get("observed_metrics", "")))
    notes = escape(str(latest_review.get("notes", "")))
    details = "".join(
        f"<div>{label}：{value}</div>"
        for label, value in (("指标", metrics), ("备注", notes))
        if value
    )
    return f"""<div class="latest-review">
  <div>结果：{escape(outcome)}</div>
  <div>动作：{action}</div>
  {details}
</div>"""


def _source_ref(document_id: str, source_path: str) -> str:
    source_name = Path(source_path).name
    match = re.search(r"\b(?:SK|SOP|F|T)-\d+\b", source_name)
    if match:
        return match.group(0)
    return document_id


def _list(values: list[str], *, class_name: str = "") -> str:
    if not values:
        return ""
    class_attr = f' class="{escape(class_name)}"' if class_name else ""
    return (
        f"<ul{class_attr}>" + "".join(f"<li>{value}</li>" for value in values) + "</ul>"
    )
