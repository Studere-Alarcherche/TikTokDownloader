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

from commerce_one.archive.case_unit import (
    CaseUnitInput,
    build_case_unit,
    save_case_unit,
)
from commerce_one.archive.confirmation import ArtifactConfirmation
from commerce_one.artifacts.decision_card_adapter import decision_card_to_artifact
from commerce_one.context_packets.builder import build_context_packet
from commerce_one.core.db import connect, initialize_schema
from commerce_one.intake.material_card import compile_text_material
from commerce_one.judgment.decision_card import (
    DecisionCardInput,
    build_decision_card,
    save_decision_card,
)
from commerce_one.judgment.decision_review import (
    CaseUnitReviewNoteInput,
    DecisionReviewInput,
    KnowledgeSourceReviewNoteInput,
    RuleCandidateProcessingInput,
    RuleReviewNoteInput,
    list_latest_case_unit_review_notes,
    list_latest_decision_reviews,
    list_latest_knowledge_source_review_notes,
    list_latest_rule_candidate_processing,
    list_latest_rule_review_notes,
    list_knowledge_source_review_report,
    list_rule_effect_report,
    list_rule_revision_candidates,
    save_case_unit_review_note,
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
    list_recent_knowledge_index_runs,
    sync_local_knowledge,
)
from commerce_one.knowledge.retrieval import retrieve_knowledge, route_problem


def create_app(
    db_path: str | Path, *, knowledge_root: str | Path | None = None
) -> FastAPI:
    app = FastAPI(title="commerce-one")
    app.state.db_path = Path(db_path)
    app.state.knowledge_root = Path(knowledge_root) if knowledge_root else None

    def _home_page(context_preview: dict[str, Any] | None = None) -> str:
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
            latest_case_unit = get_latest_case_unit(conn)
            case_unit_candidates = attach_latest_case_unit_review_notes(
                conn, list_recent_case_units(conn)
            )
            knowledge_counts = (
                list_knowledge_layer_counts(conn)
                if knowledge_health.get("status") in {"active", "rejected"}
                else {}
            )
            knowledge_run_history = []
            knowledge_root = str(knowledge_health.get("root") or "")
            if knowledge_root:
                knowledge_run_history = [
                    {
                        "run_id": run.run_id,
                        "source_format": run.source_format,
                        "adapter_id": run.adapter_id,
                        "manifest_origin": run.manifest_origin,
                        "status": run.status,
                        "document_count": run.document_count,
                        "layer_counts": run.layer_counts,
                        "acceptance_passed_count": run.acceptance_passed_count,
                        "acceptance_total_count": run.acceptance_total_count,
                        "error_message": run.error_message,
                        "created_at": run.created_at,
                        "activated_at": run.activated_at,
                    }
                    for run in list_recent_knowledge_index_runs(
                        conn,
                        source_root=knowledge_root,
                    )
                ]
        return render_decision_cards_page(
            cards,
            knowledge_counts=knowledge_counts,
            knowledge_health=knowledge_health,
            knowledge_source_review_report=knowledge_source_review_report,
            rule_effect_report=rule_effect_report,
            rule_revision_candidates=rule_revision_candidates,
            knowledge_run_history=knowledge_run_history,
            context_preview=context_preview,
            latest_case_unit=latest_case_unit,
            case_unit_candidates=case_unit_candidates,
        )

    @app.get("/", response_class=HTMLResponse)
    def home() -> str:
        return _home_page()

    @app.get("/context-packets")
    def context_packets_entry() -> RedirectResponse:
        return RedirectResponse("/#context-artifact-shell")

    @app.post("/context-packets", response_class=HTMLResponse)
    async def preview_context_packet(request: Request) -> str:
        form = parse_qs((await request.body()).decode("utf-8"))
        return _home_page(_build_context_preview(form))

    @app.post("/case-units")
    async def confirm_case_unit(request: Request) -> RedirectResponse:
        form = parse_qs((await request.body()).decode("utf-8"))
        with connect(app.state.db_path) as conn:
            initialize_schema(conn)
            case_unit = _build_case_unit_from_form(conn, form)
            save_case_unit(conn, case_unit)
        return RedirectResponse("/", status_code=303)

    @app.post("/case-units/{case_id}/review-notes")
    async def create_case_unit_review_note(
        case_id: str, request: Request
    ) -> RedirectResponse:
        form = parse_qs((await request.body()).decode("utf-8"))
        note_input = CaseUnitReviewNoteInput(
            case_id=case_id,
            review_status=_form_value(form, "review_status"),
            note=_form_value(form, "note"),
        )
        with connect(app.state.db_path) as conn:
            initialize_schema(conn)
            try:
                save_case_unit_review_note(conn, note_input)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
        return RedirectResponse("/", status_code=303)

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
            "acceptance_cases": [],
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
        "acceptance_cases": [
            {
                "case_id": case.case_id,
                "title": case.title,
                "status": case.status,
                "expected_rule_id": case.expected_rule_id,
                "diagnosis_rule_id": case.diagnosis_rule_id,
                "errors": list(case.errors),
                "retrieved_layers": list(case.retrieved_layers),
            }
            for case in health.acceptance_cases
        ],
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


def list_recent_case_units(
    conn: sqlite3.Connection, *, limit: int = 8
) -> list[dict[str, Any]]:
    rows = conn.execute(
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
          created_at
        from case_units
        order by created_at desc, rowid desc
        limit ?
        """,
        (limit,),
    ).fetchall()
    return [
        {
            "case_id": row["case_id"],
            "artifact_id": row["artifact_id"],
            "packet_id": row["packet_id"],
            "problem": row["problem"],
            "facts": json.loads(row["facts_json"]),
            "decision": row["decision"],
            "action_taken": row["action_taken"],
            "outcome_label": row["outcome_label"],
            "lesson": row["lesson"],
            "source_refs": json.loads(row["source_refs_json"]),
            "created_at": row["created_at"],
        }
        for row in rows
    ]


def attach_latest_case_unit_review_notes(
    conn: sqlite3.Connection, rows: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    latest_notes = list_latest_case_unit_review_notes(
        conn, [str(row.get("case_id", "")) for row in rows]
    )
    view_rows: list[dict[str, Any]] = []
    for row in rows:
        view_row = dict(row)
        latest_note = latest_notes.get(str(row.get("case_id", "")))
        view_row["latest_review_note"] = None
        if latest_note is not None:
            view_row["latest_review_note"] = {
                "review_status": latest_note.review_status,
                "note": latest_note.note,
                "created_at": latest_note.created_at,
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
    knowledge_run_history: list[Any] | None = None,
    context_preview: dict[str, Any] | None = None,
    latest_case_unit: dict[str, Any] | None = None,
    case_unit_candidates: list[Any] | None = None,
) -> str:
    knowledge_counts = knowledge_counts or {}
    knowledge_health = knowledge_health or {}
    knowledge_source_review_report = knowledge_source_review_report or []
    rule_effect_report = rule_effect_report or []
    rule_revision_candidates = rule_revision_candidates or []
    knowledge_run_history = knowledge_run_history or []
    case_unit_candidates = case_unit_candidates or []
    header_state = f"行动卡 {len(cards)}" if cards else "等待材料"
    cards_section = _render_cards_section(cards)
    daily_status = _render_daily_status(cards) if cards else ""
    knowledge_strip = _render_knowledge_health_strip(
        knowledge_health,
        knowledge_counts,
    )
    acceptance_ledger = _render_acceptance_ledger(knowledge_health)
    workbench_hero = _render_workbench_hero(knowledge_health, cards)
    show_governance = _should_render_governance(
        cards,
        case_unit_candidates,
        rule_revision_candidates,
        rule_effect_report,
    )
    feature_entry = _render_feature_entry(cards, show_governance=show_governance)
    usage_guide = _render_usage_guide()
    context_shell = _render_context_artifact_shell(context_preview, latest_case_unit)
    governance_area = (
        _render_governance_area(
            case_unit_candidates,
            rule_revision_candidates,
            knowledge_source_review_report,
            rule_effect_report,
            knowledge_run_history,
        )
        if show_governance
        else ""
    )

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>commerce-one 经营判断工作台</title>
  <style>
    :root {{
      color-scheme: light;
      --surface: #ffffff;
      --panel: #ffffff;
      --panel-subtle: #f7f7f8;
      --line: #d8dde3;
      --line-strong: #17202a;
      --text: #111827;
      --muted: #5f6b7a;
      --accent: #002fa7;
      --signal: #14804a;
      --signal-bg: #e7f6ed;
      --risk: #c5352b;
      --risk-bg: #fff0ee;
      --focus: #002fa7;
    }}
    * {{
      box-sizing: border-box;
    }}
    html {{
      background: var(--surface);
    }}
    body {{
      margin: 0;
      background:
        linear-gradient(90deg, rgba(17, 24, 39, .035) 1px, transparent 1px),
        linear-gradient(180deg, rgba(17, 24, 39, .035) 1px, transparent 1px),
        var(--surface);
      background-size: 56px 56px;
      color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "PingFang SC",
        "Hiragino Sans GB", "Microsoft YaHei", "Noto Sans CJK SC", sans-serif;
      font-size: 14px;
      line-height: 22px;
      text-rendering: optimizeLegibility;
    }}
    main {{
      max-width: 1180px;
      margin: 0 auto;
      padding: 24px 24px 64px;
    }}
    .mono {{
      font-family: "SFMono-Regular", Menlo, Consolas, monospace;
      font-variant-numeric: tabular-nums;
    }}
    header {{
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 24px;
      align-items: center;
      margin-bottom: 18px;
      border-bottom: 2px solid var(--line-strong);
      padding-bottom: 18px;
    }}
    .brand {{
      display: flex;
      gap: 12px;
      align-items: baseline;
      min-width: 0;
    }}
    .product-name {{
      color: var(--muted);
      font-size: 12px;
      line-height: 18px;
    }}
    h1 {{
      margin: 0;
      font-size: clamp(28px, 4vw, 48px);
      line-height: 1.04;
      font-weight: 600;
      letter-spacing: 0;
    }}
    .count {{
      color: var(--muted);
      font-size: 12px;
      line-height: 18px;
      white-space: nowrap;
    }}
    .knowledge-health {{
      display: grid;
      grid-template-columns: minmax(260px, 1.7fr) repeat(5, minmax(100px, .7fr));
      margin-bottom: 16px;
      border: 1px solid var(--line);
      border-radius: 4px;
      background: var(--panel);
      overflow: hidden;
    }}
    .health-cell {{
      min-width: 0;
      padding: 12px 16px;
      border-right: 1px solid var(--line);
    }}
    .health-cell:last-child {{
      border-right: 0;
    }}
    .health-label {{
      display: block;
      margin-bottom: 4px;
      color: var(--muted);
      font-size: 12px;
      line-height: 18px;
    }}
    .health-value {{
      display: block;
      color: var(--text);
      font-size: 14px;
      font-weight: 600;
      line-height: 22px;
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
      margin-top: 4px;
      color: var(--muted);
      font-size: 12px;
      line-height: 18px;
      overflow-wrap: anywhere;
    }}
    .acceptance-ledger {{
      margin: -12px 0 24px;
      border: 1px solid var(--line);
      border-radius: 4px;
      background: var(--panel);
      overflow: hidden;
    }}
    .acceptance-ledger > summary {{
      padding: 12px 16px;
    }}
    .acceptance-list {{
      border-top: 1px solid var(--line);
    }}
    .acceptance-row {{
      display: grid;
      grid-template-columns: minmax(220px, 1.5fr) minmax(180px, .8fr) auto;
      gap: 16px;
      align-items: start;
      padding: 12px 16px;
      border-bottom: 1px solid var(--line);
    }}
    .acceptance-row:last-child {{
      border-bottom: 0;
    }}
    .acceptance-title {{
      display: block;
      font-weight: 600;
    }}
    .acceptance-id,
    .acceptance-meta,
    .acceptance-error {{
      display: block;
      margin-top: 2px;
      color: var(--muted);
      font-size: 12px;
      line-height: 18px;
      overflow-wrap: anywhere;
    }}
    .acceptance-error {{
      color: var(--risk);
    }}
    .acceptance-status {{
      white-space: nowrap;
      font-weight: 600;
    }}
    .acceptance-status.passed {{
      color: var(--signal);
    }}
    .acceptance-status.failed {{
      color: var(--risk);
    }}
    .acceptance-status.not-run {{
      color: var(--muted);
    }}
    .workbench-hero {{
      display: grid;
      grid-template-columns: minmax(0, 1.35fr) minmax(320px, .85fr);
      gap: 1px;
      margin-bottom: 16px;
      border: 2px solid var(--line-strong);
      border-radius: 4px;
      background: var(--line-strong);
      overflow: hidden;
    }}
    .hero-copy,
    .hero-status-panel {{
      min-width: 0;
      background: var(--panel);
      padding: 22px;
    }}
    .hero-copy {{
      display: grid;
      gap: 14px;
      align-content: start;
    }}
    .hero-kicker {{
      color: var(--accent);
      font-size: 12px;
      line-height: 18px;
      font-weight: 700;
      letter-spacing: .08em;
      text-transform: uppercase;
    }}
    .hero-title {{
      margin: 0;
      max-width: 720px;
      font-size: clamp(32px, 5.4vw, 64px);
      line-height: .98;
      font-weight: 650;
      letter-spacing: 0;
    }}
    .hero-deck {{
      max-width: 720px;
      margin: 0;
      color: var(--muted);
      font-size: 16px;
      line-height: 26px;
    }}
    .hero-path {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 1px;
      margin-top: 4px;
      border: 1px solid var(--line);
      background: var(--line);
      overflow: hidden;
    }}
    .hero-path-cell {{
      display: grid;
      gap: 5px;
      min-width: 0;
      padding: 12px;
      background: var(--panel-subtle);
    }}
    .hero-path-no {{
      color: var(--accent);
      font-size: 12px;
      line-height: 18px;
      font-weight: 700;
    }}
    .hero-path-title {{
      color: var(--text);
      font-weight: 650;
    }}
    .hero-path-note {{
      color: var(--muted);
      font-size: 12px;
      line-height: 18px;
      overflow-wrap: anywhere;
    }}
    .hero-status-panel {{
      display: grid;
      align-content: start;
      gap: 12px;
      background: var(--panel-subtle);
    }}
    .hero-status-row {{
      display: grid;
      gap: 3px;
      border-top: 1px solid var(--line);
      padding-top: 10px;
    }}
    .hero-status-label {{
      color: var(--muted);
      font-size: 12px;
      line-height: 18px;
    }}
    .hero-status-value {{
      color: var(--text);
      font-weight: 650;
      overflow-wrap: anywhere;
    }}
    .hero-status-value.ok {{
      color: var(--signal);
    }}
    .hero-status-value.failed {{
      color: var(--risk);
    }}
    .operating-entry {{
      display: grid;
      grid-template-columns: minmax(180px, .9fr) repeat(3, minmax(0, 1fr)) minmax(220px, 1.1fr);
      gap: 1px;
      margin-bottom: 12px;
      border: 2px solid var(--line-strong);
      border-radius: 4px;
      background: var(--line);
      overflow: hidden;
    }}
    .operating-cell {{
      min-width: 0;
      padding: 12px 14px;
      background: var(--panel);
    }}
    .operating-label {{
      display: block;
      color: var(--muted);
      font-size: 12px;
      line-height: 18px;
    }}
    .operating-value {{
      display: block;
      margin-top: 2px;
      color: var(--text);
      font-weight: 600;
      line-height: 22px;
      overflow-wrap: anywhere;
    }}
    .operating-value.ok {{
      color: var(--signal);
    }}
    .operating-value.failed {{
      color: var(--risk);
    }}
    .feature-entry {{
      display: flex;
      flex-wrap: wrap;
      gap: 0;
      margin-bottom: 16px;
      border: 1px solid var(--line);
      border-radius: 4px;
      background: var(--panel);
      padding: 6px;
      overflow: hidden;
    }}
    .feature-link {{
      display: grid;
      gap: 6px;
      min-width: 150px;
      flex: 1 1 150px;
      padding: 10px 12px;
      background: var(--panel);
      color: var(--text);
      text-decoration: none;
      border-radius: 3px;
    }}
    .feature-link:hover {{
      color: var(--accent);
      background: var(--panel-subtle);
    }}
    .feature-title {{
      display: block;
      font-size: 14px;
      line-height: 22px;
      font-weight: 600;
    }}
    .feature-meta {{
      display: block;
      color: var(--muted);
      font-size: 12px;
      line-height: 18px;
      overflow-wrap: anywhere;
    }}
    .usage-guide {{
      display: grid;
      gap: 14px;
      margin-bottom: 16px;
      border: 1px solid var(--line);
      border-radius: 4px;
      background: var(--panel);
      padding: 18px 20px;
    }}
    .usage-guide h2 {{
      margin: 0;
      font-size: 16px;
      line-height: 24px;
      font-weight: 600;
    }}
    .usage-steps {{
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 10px;
      margin: 0;
      padding: 0;
      list-style: none;
    }}
    .usage-steps li {{
      display: grid;
      gap: 4px;
      margin: 0;
      border-top: 1px solid var(--line);
      padding-top: 10px;
    }}
    .context-shell {{
      display: grid;
      gap: 16px;
      margin-bottom: 16px;
      scroll-margin-top: 24px;
      border: 2px solid var(--line-strong);
      border-radius: 4px;
      background: var(--panel);
      padding: 20px;
    }}
    .handoff-board {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 1px;
      border: 1px solid var(--line);
      background: var(--line);
      overflow: hidden;
    }}
    .handoff-cell {{
      display: grid;
      gap: 6px;
      min-width: 0;
      padding: 14px;
      background: var(--panel-subtle);
    }}
    .handoff-label {{
      color: var(--accent);
      font-size: 12px;
      line-height: 18px;
      font-weight: 700;
    }}
    .handoff-title {{
      color: var(--text);
      font-weight: 650;
    }}
    .handoff-note {{
      color: var(--muted);
      font-size: 12px;
      line-height: 18px;
      overflow-wrap: anywhere;
    }}
    .context-form {{
      display: grid;
      gap: 12px;
    }}
    .context-form-grid {{
      display: grid;
      grid-template-columns: minmax(0, 1.2fr) minmax(0, 1fr);
      gap: 12px;
    }}
    .context-flow {{
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 1px;
      border: 1px solid var(--line);
      background: var(--line);
      overflow: hidden;
    }}
    .context-flow-cell {{
      min-width: 0;
      padding: 12px;
      background: var(--panel-subtle);
    }}
    .context-flow-label {{
      display: block;
      color: var(--muted);
      font-size: 12px;
      line-height: 18px;
    }}
    .context-flow-value {{
      display: block;
      margin-top: 3px;
      color: var(--text);
      font-weight: 600;
      overflow-wrap: anywhere;
    }}
    .context-preview {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 1px;
      border: 1px solid var(--line);
      background: var(--line);
      overflow: hidden;
    }}
    .context-preview-cell {{
      min-width: 0;
      padding: 12px;
      background: var(--panel);
    }}
    .context-preview-cell.blocked {{
      background: var(--risk-bg);
    }}
    .status-badge {{
      display: inline-flex;
      align-items: center;
      width: fit-content;
      min-height: 24px;
      border: 1px solid var(--line);
      border-radius: 999px;
      padding: 2px 10px;
      color: var(--muted);
      background: var(--panel-subtle);
      font-size: 12px;
      line-height: 18px;
      font-weight: 600;
    }}
    .status-badge.ok {{
      color: var(--signal);
      border-color: #b8dfc8;
      background: var(--signal-bg);
    }}
    .status-badge.blocked {{
      color: var(--risk);
      border-color: #e8b7b1;
      background: var(--risk-bg);
    }}
    .usage-step-no {{
      color: var(--signal);
      font-weight: 600;
    }}
    .intake {{
      display: grid;
      gap: 16px;
      border: 1px solid var(--line);
      border-radius: 4px;
      background: var(--panel);
      padding: 20px;
      margin-bottom: 32px;
    }}
    .section-heading {{
      display: flex;
      justify-content: space-between;
      gap: 16px;
      align-items: baseline;
      margin-bottom: 16px;
    }}
    .section-heading h2 {{
      margin: 0;
      font-size: 16px;
      line-height: 24px;
      font-weight: 600;
    }}
    .section-note {{
      color: var(--muted);
      font-size: 12px;
      line-height: 18px;
    }}
    .rule-report {{
      min-width: 0;
    }}
    .revision-candidates {{
      min-width: 0;
    }}
    .revision-candidates-head {{
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 12px;
      padding: 12px 16px;
      border-bottom: 1px solid var(--line);
    }}
    .revision-candidates-title {{
      font-size: 14px;
      font-weight: 600;
    }}
    .revision-candidates-note {{
      color: var(--muted);
      font-size: 12px;
      line-height: 18px;
      text-align: right;
    }}
    .revision-candidates-empty {{
      padding: 12px 16px;
      color: var(--muted);
      font-size: 14px;
    }}
    .rule-report-head {{
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 12px;
      padding: 12px 16px;
      border-bottom: 1px solid var(--line);
    }}
    .rule-report-title {{
      font-size: 14px;
      font-weight: 600;
    }}
    .rule-report-note {{
      color: var(--muted);
      font-size: 12px;
      line-height: 18px;
      text-align: right;
    }}
    .rule-report-table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 12px;
      line-height: 18px;
    }}
    .rule-report-table th,
    .rule-report-table td {{
      border-right: 1px solid var(--line);
      border-bottom: 1px solid var(--line);
      padding: 10px 12px;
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
      line-height: 18px;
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
      background: var(--panel);
      color: var(--text);
      font: inherit;
      min-height: 36px;
      padding: 7px 10px;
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
      padding: 12px 16px;
      color: var(--muted);
      font-size: 14px;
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
      line-height: 18px;
    }}
    input,
    textarea,
    button {{
      width: 100%;
      border: 1px solid var(--line);
      border-radius: 4px;
      background: var(--panel);
      color: var(--text);
      font: inherit;
      min-height: 36px;
      padding: 7px 10px;
    }}
    textarea {{
      min-height: 82px;
      resize: vertical;
    }}
    input:hover,
    textarea:hover,
    select:hover {{
      border-color: var(--line-strong);
    }}
    input:focus-visible,
    textarea:focus-visible,
    select:focus-visible,
    button:focus-visible,
    summary:focus-visible {{
      outline: 2px solid var(--focus);
      outline-offset: 2px;
    }}
    input:disabled,
    textarea:disabled,
    select:disabled,
    button:disabled {{
      cursor: not-allowed;
      opacity: .55;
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
      border-radius: 4px;
      padding: 10px;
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
      border-radius: 3px;
      color: var(--muted);
      font-size: 12px;
      line-height: 18px;
    }}
    .segmented input:checked + span {{
      color: var(--signal);
      background: var(--signal-bg);
      border-color: var(--signal);
      font-weight: 600;
    }}
    button {{
      width: auto;
      min-height: 36px;
      color: #ffffff;
      background: var(--accent);
      border-color: var(--accent);
      font-weight: 600;
      cursor: pointer;
    }}
    button:hover {{
      filter: brightness(.94);
    }}
    button:active {{
      transform: translateY(1px);
    }}
    .daily-strip {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 1px;
      margin-bottom: 20px;
      border: 1px solid var(--line);
      border-radius: 4px;
      background: var(--line);
      overflow: hidden;
    }}
    .daily-cell {{
      min-width: 0;
      padding: 12px 14px;
      background: var(--panel);
      color: var(--muted);
      font-size: 12px;
      line-height: 18px;
    }}
    .daily-cell strong {{
      display: block;
      margin-top: 2px;
      color: var(--text);
      font-size: 18px;
      line-height: 24px;
      font-weight: 600;
    }}
    .cards {{
      display: grid;
      gap: 20px;
      margin-bottom: 32px;
    }}
    .decision-card {{
      border: 1px solid var(--line);
      border-radius: 4px;
      background: var(--panel);
      overflow: hidden;
    }}
    .card-head {{
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 16px;
      padding: 16px 20px;
      border-bottom: 1px solid var(--line);
    }}
    .card-kicker {{
      color: var(--muted);
      font-size: 12px;
      line-height: 18px;
      margin-bottom: 4px;
    }}
    .ids {{
      color: var(--muted);
      font-size: 12px;
      line-height: 18px;
      overflow-wrap: anywhere;
    }}
    .card-side {{
      display: grid;
      justify-items: end;
      gap: 8px;
      align-content: start;
    }}
    .card-state {{
      display: inline-flex;
      align-items: center;
      min-height: 24px;
      max-width: 100%;
      border: 1px solid var(--line);
      border-radius: 999px;
      padding: 2px 10px;
      color: var(--muted);
      background: var(--panel-subtle);
      font-size: 12px;
      line-height: 18px;
      font-weight: 600;
      white-space: nowrap;
    }}
    .card-state.reviewed {{
      color: var(--signal);
      border-color: #b8dfc8;
      background: var(--signal-bg);
    }}
    .card-state.pending {{
      color: #8a5a00;
      border-color: #ead39c;
      background: #fff7df;
    }}
    .rule-id {{
      color: var(--signal);
      margin-right: 8px;
    }}
    .match-reasons {{
      margin-top: 9px;
      color: var(--muted);
      font-size: 12px;
      line-height: 18px;
    }}
    .action-rail {{
      display: grid;
      grid-template-columns: minmax(0, 1.35fr) minmax(0, 1fr);
    }}
    .decision-primary {{
      padding: 20px;
      border-right: 1px solid var(--line);
      border-bottom: 1px solid var(--line);
    }}
    .decision-primary.action {{
      border-right: 0;
      background: var(--signal-bg);
    }}
    .decision-secondary {{
      padding: 16px 20px;
      border-bottom: 1px solid var(--line);
    }}
    .label {{
      color: var(--muted);
      font-size: 12px;
      line-height: 18px;
      margin-bottom: 6px;
    }}
    .value {{
      font-size: 14px;
      line-height: 22px;
      overflow-wrap: anywhere;
    }}
    .decision-primary .value {{
      font-size: 16px;
      line-height: 24px;
      font-weight: 600;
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
      border-radius: 4px;
      padding: 12px;
      background: var(--panel-subtle);
    }}
    .judgment-context {{
      display: grid;
      gap: 10px;
      margin-bottom: 12px;
    }}
    .context-block {{
      border: 1px solid var(--line);
      border-radius: 4px;
      background: var(--panel-subtle);
      padding: 12px;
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
      line-height: 18px;
    }}
    .basis-path {{
      margin-top: 6px;
      overflow-wrap: anywhere;
    }}
    .risk {{
      color: var(--risk);
    }}
    .risk-surface {{
      background: var(--risk-bg);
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
      border-radius: 4px;
      background: var(--panel);
      color: var(--text);
      font: inherit;
      min-height: 36px;
      padding: 7px 10px;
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
      display: grid;
      gap: 6px;
      padding: 20px;
      color: var(--muted);
      background: var(--panel-subtle);
      border: 1px dashed var(--line-strong);
      border-radius: 4px;
    }}
    .empty strong {{
      color: var(--text);
    }}
    .support-detail,
    .governance-module {{
      border-bottom: 1px solid var(--line);
      background: var(--panel);
    }}
    .support-detail:last-child,
    .governance-module:last-child {{
      border-bottom: 0;
    }}
    summary {{
      display: flex;
      justify-content: space-between;
      gap: 16px;
      align-items: center;
      padding: 12px 20px;
      cursor: pointer;
      color: var(--text);
      font-size: 14px;
      line-height: 22px;
      font-weight: 500;
      list-style: none;
    }}
    summary::-webkit-details-marker {{
      display: none;
    }}
    summary::after {{
      content: "展开";
      color: var(--muted);
      font-size: 12px;
      line-height: 18px;
      font-weight: 400;
    }}
    details[open] > summary::after {{
      content: "收起";
    }}
    .support-content {{
      padding: 0 20px 16px;
    }}
    .governance {{
      border: 1px solid var(--line);
      border-radius: 4px;
      background: var(--panel);
      overflow: hidden;
    }}
    .governance > .section-heading {{
      margin: 0;
      padding: 16px 20px;
      border-bottom: 1px solid var(--line);
    }}
    .governance-module > summary {{
      padding: 14px 20px;
    }}
    .governance-content {{
      overflow-x: auto;
      border-top: 1px solid var(--line);
    }}
    @media (max-width: 960px) {{
      header,
      .workbench-hero,
      .card-head,
      .rule-report-head,
      .revision-candidates-head,
      .context-grid {{
        grid-template-columns: 1fr;
      }}
      .metrics-grid {{
        grid-template-columns: repeat(2, minmax(0, 1fr));
      }}
      .brand {{
        display: block;
      }}
      .knowledge-health {{
        grid-template-columns: 1fr 1fr;
      }}
      .operating-entry {{
        grid-template-columns: 1fr 1fr;
      }}
      .hero-path,
      .handoff-board,
      .feature-entry,
      .usage-steps,
      .context-form-grid,
      .context-flow,
      .context-preview {{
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
      .action-rail {{
        grid-template-columns: 1fr;
      }}
      .decision-primary {{
        border-right: 0;
        border-bottom: 1px solid var(--line);
      }}
      .rule-report {{
        overflow-x: auto;
      }}
      .revision-candidates {{
        overflow-x: auto;
      }}
    }}
    @media (max-width: 768px) {{
      main {{
        padding: 20px 16px 48px;
      }}
      header {{
        grid-template-columns: 1fr;
        gap: 4px;
      }}
      .count {{
        white-space: normal;
      }}
      .identity-grid {{
        grid-template-columns: 1fr 1fr;
      }}
      .acceptance-row {{
        grid-template-columns: 1fr;
        gap: 4px;
      }}
      .intake {{
        padding: 16px;
      }}
      .section-heading {{
        display: block;
      }}
      .section-note {{
        margin-top: 4px;
      }}
      .check-row {{
        display: grid;
        grid-template-columns: 1fr;
        gap: 10px;
      }}
      .check-row button {{
        width: 100%;
      }}
      .card-head {{
        grid-template-columns: 1fr;
      }}
      .card-side {{
        justify-items: start;
      }}
    }}
    @media (max-width: 430px) {{
      main {{
        padding-inline: 12px;
      }}
      .knowledge-health {{
        grid-template-columns: 1fr 1fr;
      }}
      .daily-strip {{
        grid-template-columns: 1fr;
      }}
      .operating-entry {{
        grid-template-columns: 1fr;
      }}
      .hero-path,
      .handoff-board,
      .feature-entry,
      .usage-steps,
      .context-form-grid,
      .context-flow,
      .context-preview {{
        grid-template-columns: 1fr;
      }}
      .identity-grid,
      .metrics-grid {{
        grid-template-columns: 1fr;
      }}
      .feature-link {{
        flex-basis: 100%;
      }}
      .health-cell {{
        padding: 10px 12px;
      }}
      .segmented {{
        gap: 4px;
      }}
      summary {{
        padding-inline: 16px;
      }}
      .decision-primary,
      .decision-secondary {{
        padding: 16px;
      }}
      .support-content {{
        padding-inline: 16px;
      }}
    }}
    @media (prefers-reduced-motion: reduce) {{
      *,
      *::before,
      *::after {{
        scroll-behavior: auto !important;
        transition: none !important;
      }}
    }}
  </style>
</head>
<body>
  <main>
    <header>
      <div class="brand">
        <span class="product-name mono">commerce-one</span>
        <h1>经营判断工作台</h1>
      </div>
      <div class="count mono">{header_state}</div>
    </header>
    {workbench_hero}
    {knowledge_strip}
    {acceptance_ledger}
    {feature_entry}
    {context_shell}
    {usage_guide}
    {_render_intake_form()}
    {daily_status}
    {cards_section}
    {governance_area}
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
  <strong class="health-value {value_class} mono">{escape(value)}</strong>
  {detail_html}
</div>"""
        )
    return (
        '<section class="knowledge-health" aria-label="知识健康状态">'
        + "".join(rendered_cells)
        + "</section>"
    )


def _render_acceptance_ledger(health: dict[str, object]) -> str:
    cases = health.get("acceptance_cases")
    acceptance_total = int(health.get("acceptance_total_count") or 0)
    if not acceptance_total:
        return ""
    if not isinstance(cases, list) or not cases:
        return """<details class="acceptance-ledger">
  <summary>保留案例明细 <span class="section-note">历史运行</span></summary>
  <div class="acceptance-list">
    <div class="revision-candidates-empty">该次运行未冻结逐案例明细。</div>
  </div>
</details>"""

    rows = []
    status_labels = {
        "passed": "通过",
        "failed": "失败",
        "not_run": "未运行",
    }
    status_classes = {
        "passed": "passed",
        "failed": "failed",
        "not_run": "not-run",
    }
    for case in cases:
        if not isinstance(case, dict):
            continue
        status = str(case.get("status") or "not_run")
        expected_rule = str(case.get("expected_rule_id") or "未配置")
        actual_rule = str(case.get("diagnosis_rule_id") or "未运行")
        layers = case.get("retrieved_layers")
        layer_text = (
            "、".join(str(layer) for layer in layers)
            if isinstance(layers, list) and layers
            else "无"
        )
        errors = case.get("errors")
        error_html = ""
        if isinstance(errors, list) and errors:
            error_html = (
                '<span class="acceptance-error">'
                + escape("；".join(str(error) for error in errors))
                + "</span>"
            )
        rows.append(
            f"""<div class="acceptance-row">
  <div>
    <span class="acceptance-title">{escape(str(case.get("title") or ""))}</span>
    <span class="acceptance-id mono">{escape(str(case.get("case_id") or ""))}</span>
  </div>
  <div>
    <span class="acceptance-meta mono">预期 {escape(expected_rule)} · 实际 {escape(actual_rule)}</span>
    <span class="acceptance-meta">依据层：{escape(layer_text)}</span>
    {error_html}
  </div>
  <span class="acceptance-status {status_classes.get(status, "not-run")}">{status_labels.get(status, "未运行")}</span>
</div>"""
        )
    if not rows:
        return ""
    return f"""<details class="acceptance-ledger">
  <summary>保留案例明细 <span class="section-note">{len(rows)} 条</span></summary>
  <div class="acceptance-list">{"".join(rows)}</div>
</details>"""


def _build_context_preview(form: dict[str, list[str]]) -> dict[str, Any]:
    material_text = _form_value(form, "material_text")
    question = _form_value(form, "question")
    source_text = material_text or question
    material_cards = (
        [compile_text_material(source_text, material_id="MAT-WEB-001")]
        if source_text
        else []
    )
    packet = build_context_packet(
        question,
        material_cards=material_cards,
        packet_id="CTX-WEB-001",
    )
    artifact = None
    clarification = packet.clarification
    if not clarification.get("is_blocked"):
        artifact = decision_card_to_artifact(
            {
                "refined_problem": packet.refined_problem,
                "question_type": packet.question_type,
                "missing_evidence": packet.missing_evidence,
                "routing": packet.routing,
                "status": "preview_only",
            },
            packet_id=packet.packet_id,
            source_refs=list(packet.trace.get("source_refs") or []),
            artifact_id="ART-WEB-001",
        ).as_dict()
    return {
        "material_text": material_text,
        "question": question,
        "material_cards": [card.as_dict() for card in material_cards],
        "context_packet": packet.as_dict(),
        "artifact": artifact,
    }


def _build_case_unit_from_form(
    conn: sqlite3.Connection, form: dict[str, list[str]]
) -> Any:
    material_text = _form_value(form, "material_text")
    question = _form_value(form, "question")
    source_text = material_text or question
    material_cards = (
        [compile_text_material(source_text, material_id="MAT-WEB-001")]
        if source_text
        else []
    )
    packet = build_context_packet(
        question,
        material_cards=material_cards,
        packet_id="CTX-WEB-001",
    )
    if packet.clarification.get("is_blocked"):
        raise HTTPException(
            status_code=400,
            detail="clarification required before creating case unit",
        )
    artifact = decision_card_to_artifact(
        {
            "refined_problem": packet.refined_problem,
            "question_type": packet.question_type,
            "missing_evidence": packet.missing_evidence,
            "routing": packet.routing,
            "status": "preview_only",
        },
        packet_id=packet.packet_id,
        source_refs=list(packet.trace.get("source_refs") or []),
        artifact_id="ART-WEB-001",
    )
    confirmation = ArtifactConfirmation(
        artifact_id=artifact.artifact_id,
        user_confirmed_problem=True,
        user_confirmed_answer=True,
        outcome_label=_form_value(form, "outcome_label") or "review_pending",
        note=_form_value(form, "note"),
    )
    return build_case_unit(
        CaseUnitInput(
            case_id=_next_case_id(conn),
            artifact=artifact,
            confirmation=confirmation,
            problem=packet.refined_problem,
            facts=packet.evidence_summary,
            decision="已确认进入临时 Case Unit，等待后续回看。",
            action_taken=_form_value(form, "action_taken"),
            lesson=_form_value(form, "lesson"),
        )
    )


def _next_case_id(conn: sqlite3.Connection) -> str:
    row = conn.execute("select count(*) from case_units").fetchone()
    return f"CASE-WEB-{int(row[0]) + 1:03d}"


def get_latest_case_unit(conn: sqlite3.Connection) -> dict[str, Any] | None:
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
          created_at
        from case_units
        order by created_at desc, rowid desc
        limit 1
        """
    ).fetchone()
    if row is None:
        return None
    return {
        "case_id": row["case_id"],
        "artifact_id": row["artifact_id"],
        "packet_id": row["packet_id"],
        "problem": row["problem"],
        "facts": json.loads(row["facts_json"]),
        "decision": row["decision"],
        "action_taken": row["action_taken"],
        "outcome_label": row["outcome_label"],
        "lesson": row["lesson"],
        "source_refs": json.loads(row["source_refs_json"]),
        "confirmation": json.loads(row["confirmation_json"]),
        "created_at": row["created_at"],
    }


def _render_context_artifact_shell(
    context_preview: dict[str, Any] | None,
    latest_case_unit: dict[str, Any] | None = None,
) -> str:
    preview_html = (
        _render_context_preview(context_preview)
        if context_preview
        else _render_context_empty_preview()
    )
    latest_case_html = _render_latest_case_unit(latest_case_unit)
    return f"""<section id="context-artifact-shell" class="context-shell" aria-labelledby="context-artifact-title">
  <div class="section-heading">
    <h2 id="context-artifact-title">对话交接</h2>
    <span class="section-note">你只管给真实语境；AI 先澄清，再压缩成可确认结果；canonical JSON/YAML 先于 HTML/PPT/OpenDesign</span>
  </div>
  {_render_handoff_board()}
  <form class="context-form" method="post" action="/context-packets">
    <div class="context-form-grid">
      <label>材料
        <textarea name="material_text" placeholder="粘贴表格摘要、截图文字、复盘备注或临时材料"></textarea>
      </label>
      <label>问题
        <textarea name="question" placeholder="例如：这条链接要不要继续烧？"></textarea>
      </label>
    </div>
    <div class="check-row">
      <button type="submit">生成上下文预览</button>
      <span class="section-note">预览不写入知识库；确认后才进入 Case Unit。</span>
    </div>
  </form>
  <div class="context-flow" aria-label="Context-to-Artifact 编译轨">
    {_context_flow_cell("01", "开放输入", "材料先进入 Material Card")}
    {_context_flow_cell("02", "澄清问题", "最多 5 层澄清，证据不够就停")}
    {_context_flow_cell("03", "规范成品", "先生成 canonical artifact")}
    {_context_flow_cell("04", "确认沉淀", "确认后进入 Case Unit")}
  </div>
  {preview_html}
  {latest_case_html}
</section>"""


def _render_handoff_board() -> str:
    items = (
        (
            "你",
            "给真实语境",
            "直接在对话里丢数据、截图描述、表格、失败经验和问题，不需要先选分类。",
        ),
        (
            "AI",
            "澄清并压缩",
            "最多 5 层澄清；把材料压成 Material Card、Context Packet 和规范成品。",
        ),
        (
            "人工",
            "确认后沉淀",
            "你确认有用，才进入 Case Unit；未确认内容不进正式知识库。",
        ),
    )
    cells = []
    for label, title, note in items:
        cells.append(
            f"""<div class="handoff-cell">
  <span class="handoff-label mono">{escape(label)}</span>
  <strong class="handoff-title">{escape(title)}</strong>
  <span class="handoff-note">{escape(note)}</span>
</div>"""
        )
    return f'<div class="handoff-board" aria-label="对话交接">{"".join(cells)}</div>'


def _context_flow_cell(step: str, title: str, value: str) -> str:
    return f"""<div class="context-flow-cell">
  <span class="context-flow-label mono">{escape(step)} · {escape(title)}</span>
  <strong class="context-flow-value">{escape(value)}</strong>
</div>"""


def _render_context_empty_preview() -> str:
    return """<div class="context-preview" aria-label="上下文预览">
  <div class="context-preview-cell">
    <span class="label">Material Card</span>
    <span class="value">等待输入材料</span>
  </div>
  <div class="context-preview-cell">
    <span class="label">Clarification Gate</span>
    <span class="value">等待问题</span>
  </div>
  <div class="context-preview-cell">
    <span class="label">Canonical Artifact</span>
    <span class="value">未生成规范成品</span>
  </div>
</div>"""


def _render_context_preview(context_preview: dict[str, Any]) -> str:
    packet = context_preview.get("context_packet") or {}
    artifact = context_preview.get("artifact")
    material_cards = context_preview.get("material_cards") or []
    first_material = material_cards[0] if material_cards else {}
    clarification = packet.get("clarification") or {}
    blocked = bool(clarification.get("is_blocked"))
    prompts = clarification.get("prompts") or []
    missing = packet.get("missing_evidence") or []
    if isinstance(artifact, dict):
        artifact_text = (
            f"{escape(str(artifact.get('artifact_type')))} · "
            f"{escape(str(artifact.get('status')))}"
        )
    else:
        artifact_text = "未生成规范成品"
    prompt_html = _list(prompts) if prompts else ""
    missing_html = _list(missing) if missing else ""
    forbidden = packet.get("governance", {}).get("forbidden_outputs", [])
    confirmation_form = (
        _render_case_unit_confirmation_form(context_preview)
        if isinstance(artifact, dict) and not blocked
        else ""
    )
    return f"""<div class="context-preview" aria-label="上下文预览">
  <div class="context-preview-cell">
    <span class="label">Material Card</span>
    <span class="value mono">{escape(str(first_material.get("material_id", "无材料")))}</span>
    <span class="basis-meta">{escape(str(first_material.get("material_type", "")))}</span>
  </div>
  <div class="context-preview-cell{" blocked" if blocked else ""}">
    <span class="label">Clarification Gate</span>
    <span class="status-badge {"blocked" if blocked else "ok"}">{"需要先澄清" if blocked else "可继续"}</span>
    <div class="value">{escape(str(packet.get("refined_problem") or "等待问题"))}</div>
    {prompt_html}
    {missing_html}
  </div>
  <div class="context-preview-cell">
    <span class="label">Canonical Artifact</span>
    <span class="value mono">{artifact_text}</span>
    <span class="basis-meta">{escape(", ".join(str(item) for item in forbidden))}</span>
  </div>
</div>
{confirmation_form}"""


def _render_case_unit_confirmation_form(context_preview: dict[str, Any]) -> str:
    material_text = escape(str(context_preview.get("material_text") or ""), quote=True)
    question = escape(str(context_preview.get("question") or ""), quote=True)
    return f"""<form class="context-form" method="post" action="/case-units">
  <input type="hidden" name="material_text" value="{material_text}">
  <input type="hidden" name="question" value="{question}">
  <input type="hidden" name="outcome_label" value="review_pending">
  <div class="context-form-grid">
    <label>已采取或准备采取的动作
      <textarea name="action_taken" placeholder="例如：先补利润和 SKU 结构，今天不放量。"></textarea>
    </label>
    <label>沉淀成经验点
      <textarea name="lesson" placeholder="例如：证据不足时只做补证据动作。"></textarea>
    </label>
  </div>
  <label>确认备注
    <input name="note" placeholder="例如：用户确认作为临时案例，等待 48 小时回看">
  </label>
  <div class="check-row">
    <button type="submit">确认进入 Case Unit</button>
    <span class="section-note">只写入 case_units，不写入正式知识库。</span>
  </div>
</form>"""


def _render_latest_case_unit(latest_case_unit: dict[str, Any] | None) -> str:
    if not latest_case_unit:
        return ""
    facts = latest_case_unit.get("facts") or []
    source_refs = latest_case_unit.get("source_refs") or []
    return f"""<div class="context-preview" aria-label="最新 Case Unit">
  <div class="context-preview-cell">
    <span class="label">最新 Case Unit</span>
    <span class="value mono">{escape(str(latest_case_unit.get("case_id", "")))}</span>
    <span class="basis-meta">{escape(str(latest_case_unit.get("created_at", "")))}</span>
  </div>
  <div class="context-preview-cell">
    <span class="label">问题与动作</span>
    <span class="value">{escape(str(latest_case_unit.get("problem", "")))}</span>
    <span class="basis-meta">{escape(str(latest_case_unit.get("action_taken", "")))}</span>
  </div>
  <div class="context-preview-cell">
    <span class="label">经验压缩</span>
    <span class="value">{escape(str(latest_case_unit.get("lesson", "")))}</span>
    <span class="basis-meta">{escape(" / ".join(str(item) for item in facts + source_refs))}</span>
  </div>
</div>"""


def _render_intake_form() -> str:
    return f"""<section class="intake" aria-labelledby="diagnosis-title">
<div class="section-heading">
  <h2 id="diagnosis-title">快速诊断</h2>
  <span class="section-note">记录当前变化，生成一张可执行判断卡</span>
</div>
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


def _render_governance_area(
    case_unit_candidates: list[Any],
    revision_candidates: list[Any],
    knowledge_source_review_report: list[Any],
    rule_effect_report: list[Any],
    knowledge_run_history: list[Any],
) -> str:
    return f"""<section class="governance" aria-labelledby="governance-title">
  <div class="section-heading">
    <h2 id="governance-title">治理与复盘</h2>
    <span class="section-note">检查规则与知识来源，不影响当前判断</span>
  </div>
  {_render_case_unit_candidates(case_unit_candidates)}
  {_render_rule_revision_candidates(revision_candidates)}
  {_render_knowledge_run_history(knowledge_run_history)}
  {_render_knowledge_source_review_report(knowledge_source_review_report)}
  {_render_rule_effect_report(rule_effect_report)}
</section>"""


def _render_case_unit_candidates(rows: list[Any]) -> str:
    if not rows:
        table = '<div class="revision-candidates-empty">暂无 Case Unit 候选。</div>'
    else:
        body = "".join(
            f"""<tr>
  <td>{_render_case_unit_identity(row)}</td>
  <td>{escape(str(_row_value(row, "action_taken")))}</td>
  <td>{escape(str(_row_value(row, "lesson")))}</td>
  <td>{_render_latest_case_unit_review_note(_row_value(row, "latest_review_note"))}</td>
  <td>{_render_case_unit_review_note_form(str(_row_value(row, "case_id")))}</td>
</tr>"""
            for row in rows
        )
        table = f"""<table class="rule-report-table">
  <thead>
    <tr>
      <th>案例</th>
      <th>动作</th>
      <th>经验</th>
      <th>治理状态</th>
      <th>记录</th>
    </tr>
  </thead>
  <tbody>{body}</tbody>
</table>"""
    open_attribute = " open" if rows else ""
    return f"""<details class="governance-module"{open_attribute}>
  <summary>Case Unit 候选 <span class="section-note">经验候选，不自动进入知识库</span></summary>
  <div class="governance-content revision-candidates">{table}</div>
</details>"""


def _render_case_unit_identity(row: Any) -> str:
    case_id = str(_row_value(row, "case_id"))
    problem = str(_row_value(row, "problem"))
    created_at = str(_row_value(row, "created_at"))
    source_refs = _row_value(row, "source_refs") or []
    return f"""<div class="rule-note">
  <span class="rule-note-status mono">{escape(case_id)}</span>
  <span class="rule-note-text">{escape(problem)}</span>
  <span class="rule-note-text">{escape(created_at)}</span>
  <span class="rule-note-text">{escape(" / ".join(str(item) for item in source_refs))}</span>
</div>"""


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
    open_attribute = " open" if rows else ""
    return f"""<details class="governance-module"{open_attribute}>
  <summary>修订候选 <span class="section-note">只读清单，不生成新规则</span></summary>
  <div class="governance-content revision-candidates">{table}</div>
</details>"""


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
    return f"""<details class="governance-module">
  <summary>规则回看 <span class="section-note">只读统计，不自动改规则</span></summary>
  <div class="governance-content rule-report">{table}</div>
</details>"""


def _render_knowledge_run_history(rows: list[Any]) -> str:
    if not rows:
        table = '<div class="rule-report-empty">暂无知识版本历史。</div>'
    else:
        body = "".join(
            f"""<tr>
  <td>{_render_knowledge_run_identity(row)}</td>
  <td>{_knowledge_run_status_label(str(_row_value(row, "status")))}</td>
  <td class="mono">{_row_value(row, "document_count")}</td>
  <td>{_render_layer_counts(_row_value(row, "layer_counts"))}</td>
  <td class="mono">{_render_acceptance_count(row)}</td>
  <td>{escape(str(_row_value(row, "created_at")))}</td>
  <td>{escape(str(_row_value(row, "activated_at") or "未启用"))}</td>
  <td>{escape(str(_row_value(row, "error_message") or ""))}</td>
</tr>"""
            for row in rows
        )
        table = f"""<table class="rule-report-table">
  <thead>
    <tr>
      <th>运行</th>
      <th>状态</th>
      <th>文档</th>
      <th>层级</th>
      <th>验收</th>
      <th>创建时间</th>
      <th>启用时间</th>
      <th>错误</th>
    </tr>
  </thead>
  <tbody>{body}</tbody>
</table>"""
    return f"""<details class="governance-module">
  <summary>知识版本历史 <span class="section-note">只读升级账本，不自动回滚</span></summary>
  <div class="governance-content rule-report">{table}</div>
</details>"""


def _render_knowledge_run_identity(row: Any) -> str:
    run_id = str(_row_value(row, "run_id"))
    adapter_id = str(_row_value(row, "adapter_id"))
    source_format = str(_row_value(row, "source_format"))
    manifest_origin = {
        "built_in": "内置 manifest",
        "external": "外部 manifest",
    }.get(str(_row_value(row, "manifest_origin")), "未配置")
    return f"""<div class="rule-note">
  <span class="rule-note-status mono">{escape(run_id)}</span>
  <span class="rule-note-text">{escape(adapter_id)}</span>
  <span class="rule-note-text">{escape(f"{manifest_origin} · {source_format}")}</span>
</div>"""


def _knowledge_run_status_label(status: str) -> str:
    labels = {
        "active": "已启用",
        "candidate": "候选",
        "rejected": "拒绝",
    }
    return escape(labels.get(status, status or "未知"))


def _render_layer_counts(layer_counts: object) -> str:
    if not isinstance(layer_counts, dict) or not layer_counts:
        return ""
    return escape(
        " · ".join(f"{layer} {count}" for layer, count in layer_counts.items())
    )


def _render_acceptance_count(row: Any) -> str:
    total = int(_row_value(row, "acceptance_total_count") or 0)
    if not total:
        return "未配置"
    return f"{int(_row_value(row, 'acceptance_passed_count') or 0)} / {total}"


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
    return f"""<details class="governance-module">
  <summary>依据回看 <span class="section-note">只读事实，不评价知识好坏</span></summary>
  <div class="governance-content rule-report">{table}</div>
</details>"""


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


def _render_latest_case_unit_review_note(latest_note: object) -> str:
    if not isinstance(latest_note, dict):
        return '<div class="rule-note"><span class="rule-note-text">暂无治理记录</span></div>'
    status = _case_unit_review_status_label(str(latest_note.get("review_status", "")))
    note = escape(str(latest_note.get("note", "")))
    note_line = f'<span class="rule-note-text">治理记录：{note}</span>' if note else ""
    return f"""<div class="rule-note">
  <span class="rule-note-status">治理状态：{escape(status)}</span>
  {note_line}
</div>"""


def _render_case_unit_review_note_form(case_id: str) -> str:
    escaped_case_id = escape(case_id)
    return f"""<form class="rule-note-form" method="post" action="/case-units/{escaped_case_id}/review-notes">
  <select name="review_status" aria-label="Case Unit 治理状态">
    <option value="deferred">暂缓</option>
    <option value="reviewed">已复盘</option>
    <option value="knowledge_candidate">知识候选</option>
  </select>
  <input name="note" placeholder="治理备注">
  <button type="submit">记录状态</button>
</form>"""


def _case_unit_review_status_label(status: str) -> str:
    labels = {
        "deferred": "暂缓",
        "reviewed": "已复盘",
        "knowledge_candidate": "知识候选",
    }
    return labels.get(status, "暂缓")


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


def _render_workbench_hero(
    knowledge_health: dict[str, object],
    cards: list[dict[str, Any]],
) -> str:
    acceptance_total = int(knowledge_health.get("acceptance_total_count") or 0)
    acceptance_passed = bool(knowledge_health.get("acceptance_passed"))
    status = str(knowledge_health.get("status") or "not_connected")
    ready = status == "active" and (acceptance_passed or acceptance_total == 0)
    ready_text = "MVP 就绪" if ready else "MVP 未就绪"
    ready_class = "ok" if ready else "failed"
    pending_count = sum(
        1 for card in cards if not isinstance(card.get("latest_review"), dict)
    )
    next_step = (
        f"下一步：优先回看 {pending_count} 张待回看"
        if pending_count
        else "下一步：积累真实回看样本"
    )
    path_items = (
        (
            "01",
            "把材料丢进来",
            "在对话里给我数据、截图描述、问题和目标；网页只展示结果。",
        ),
        (
            "02",
            "PPT式结果",
            "AI 负责读材料、澄清、输出和归档，先给可读结论。",
        ),
        (
            "03",
            "人工确认",
            "你只确认判断是否采用、是否沉淀，不需要套复杂分类。",
        ),
    )
    path_html = []
    for number, title, note in path_items:
        path_html.append(
            f"""<div class="hero-path-cell">
  <span class="hero-path-no mono">{escape(number)}</span>
  <strong class="hero-path-title">{escape(title)}</strong>
  <span class="hero-path-note">{escape(note)}</span>
</div>"""
        )
    return f"""<section class="workbench-hero" aria-labelledby="workbench-hero-title">
  <div class="hero-copy">
    <span class="hero-kicker mono">Chat-first Commerce OS</span>
    <h2 id="workbench-hero-title" class="hero-title">把材料丢进来</h2>
    <p class="hero-deck">AI 负责读材料、澄清、输出和归档；你负责判断取舍。网页只是展示板，不是让你找功能、套框架的后台。</p>
    <div class="hero-path" aria-label="日常交互路径">{"".join(path_html)}</div>
  </div>
  <aside class="hero-status-panel" aria-label="后台处理">
    <span class="hero-kicker mono">后台处理</span>
    <div class="hero-status-row">
      <span class="hero-status-label">当前入口</span>
      <strong class="hero-status-value {ready_class}">{escape(ready_text)}</strong>
    </div>
    <div class="hero-status-row">
      <span class="hero-status-label">运行方式</span>
      <strong class="hero-status-value">1 录入链接现象 · 2 只执行一个主动作 · 3 48 小时后回看</strong>
    </div>
    <div class="hero-status-row">
      <span class="hero-status-label">下一步</span>
      <strong class="hero-status-value">{escape(next_step)}</strong>
    </div>
  </aside>
</section>"""


def _render_operating_entry(
    knowledge_health: dict[str, object],
    cards: list[dict[str, Any]],
) -> str:
    acceptance_total = int(knowledge_health.get("acceptance_total_count") or 0)
    acceptance_passed = bool(knowledge_health.get("acceptance_passed"))
    status = str(knowledge_health.get("status") or "not_connected")
    ready = status == "active" and (acceptance_passed or acceptance_total == 0)
    ready_text = "MVP 就绪" if ready else "MVP 未就绪"
    ready_class = "ok" if ready else "failed"
    pending_count = sum(
        1 for card in cards if not isinstance(card.get("latest_review"), dict)
    )
    next_step = (
        f"下一步：优先回看 {pending_count} 张待回看"
        if pending_count
        else "下一步：积累真实回看样本"
    )
    cells = (
        ("当前入口", ready_text, ready_class),
        ("1", "1 录入链接现象", ""),
        ("2", "2 只执行一个主动作", ""),
        ("3", "3 48 小时后回看", ""),
        ("下一步", next_step, ""),
    )
    rendered_cells = []
    for label, value, value_class in cells:
        rendered_cells.append(
            f"""<div class="operating-cell">
  <span class="operating-label">{escape(label)}</span>
  <strong class="operating-value {value_class}">{escape(value)}</strong>
</div>"""
        )
    return (
        '<section class="operating-entry" aria-label="MVP 日常运行入口">'
        + "".join(rendered_cells)
        + "</section>"
    )


def _render_feature_entry(
    cards: list[dict[str, Any]], *, show_governance: bool
) -> str:
    pending_count = sum(
        1 for card in cards if not isinstance(card.get("latest_review"), dict)
    )
    items = [
        (
            "#context-artifact-shell",
            "开放输入",
            "只在需要表单化时使用；日常入口仍是当前对话。",
        ),
        (
            "#usage-guide",
            "使用手册",
            "单页工作台：看结果、确认、回看。",
        ),
        (
            "#diagnosis-title",
            "快速诊断",
            "录入链接现象和关键指标，生成判断卡。",
        ),
    ]
    if cards:
        items.append(
            (
                "#decision-cards",
                "回看队列",
                f"待回看 {pending_count} 张，记录动作后的结果。",
            )
        )
    if show_governance:
        items.append(
            (
                "#governance-title",
                "治理复盘",
                "查看规则、知识来源和版本历史。",
            )
        )
    items = tuple(items)
    links = []
    for href, title, meta in items:
        links.append(
            f"""<a class="feature-link" href="{escape(href)}">
  <span class="feature-title">{escape(title)}</span>
  <span class="feature-meta">{escape(meta)}</span>
</a>"""
        )
    return (
        '<nav class="feature-entry" aria-label="功能入口">' + "".join(links) + "</nav>"
    )


def _render_usage_guide() -> str:
    steps = (
        ("01", "先看知识状态", "确认知识库已连接，并且保留案例验收通过。"),
        ("02", "录入当前链接现象", "只写当前最关键的指标变化、竞品变化和最近动作。"),
        ("03", "只执行一个主动作", "先读判断、动作、禁止和回看；证据不足时先补证据。"),
        (
            "04",
            "48 小时后记录回看",
            "填写改善、无变化、恶化或无法判断，并写入观察指标。",
        ),
    )
    items = []
    for step_no, title, text in steps:
        items.append(
            f"""<li>
  <span class="usage-step-no mono">{escape(step_no)}</span>
  <strong>{escape(title)}</strong>
  <span class="feature-meta">{escape(text)}</span>
</li>"""
        )
    return f"""<section id="usage-guide" class="usage-guide" aria-labelledby="usage-guide-title">
  <div class="section-heading">
    <h2 id="usage-guide-title">怎么使用</h2>
    <span class="section-note">一个页面，四个入口；所有判断都能回看</span>
  </div>
  <ol class="usage-steps">{"".join(items)}</ol>
</section>"""


def _render_daily_status(cards: list[dict[str, Any]]) -> str:
    reviewed_count = sum(
        1 for card in cards if isinstance(card.get("latest_review"), dict)
    )
    total = len(cards)
    pending_count = total - reviewed_count
    return f"""<section class="daily-strip" aria-label="日常使用状态">
  <div class="daily-cell"><span>最近判断 {total}</span><strong class="mono">{total}</strong></div>
  <div class="daily-cell"><span>待回看 {pending_count}</span><strong class="mono">{pending_count}</strong></div>
  <div class="daily-cell"><span>已回看 {reviewed_count}</span><strong class="mono">{reviewed_count}</strong></div>
</section>"""


def _render_cards_section(cards: list[dict[str, Any]]) -> str:
    if not cards:
        return ""
    body = "\n".join(_render_card(card) for card in cards)
    return f"""<section id="decision-cards" class="cards" aria-label="经营判断结果">
  {body}
</section>"""


def _should_render_governance(
    cards: list[dict[str, Any]],
    case_unit_candidates: list[Any],
    rule_revision_candidates: list[Any],
    rule_effect_report: list[Any],
) -> bool:
    return bool(
        cards
        or case_unit_candidates
        or rule_revision_candidates
        or rule_effect_report
    )


def _review_state(card: dict[str, Any]) -> dict[str, str]:
    latest_review = card.get("latest_review")
    if not isinstance(latest_review, dict):
        return {"label": "待回看", "class": "pending"}
    outcome_labels = {
        "improved": "改善",
        "unchanged": "无变化",
        "worse": "恶化",
        "inconclusive": "无法判断",
    }
    outcome = outcome_labels.get(str(latest_review.get("outcome", "")), "无法判断")
    return {"label": f"已回看 · {outcome}", "class": "reviewed"}


def _render_card(card: dict[str, Any]) -> str:
    review_state = _review_state(card)
    return f"""<article class="decision-card">
  <div class="card-head">
    <div>
      <div class="card-kicker">当前判断</div>
      <div><span class="rule-id mono">{
        escape(str(card.get("diagnosis_rule_id", "D-00")))
    }</span>{escape(str(card.get("judgment", "")))}</div>
      {_render_match_reasons(card.get("match_reasons", []))}
    </div>
    <div class="card-side">
      <span class="card-state {escape(review_state["class"])}">{
        escape(review_state["label"])
    }</span>
      <div class="ids mono">{escape(str(card.get("target_id", "")))} / {
        escape(str(card.get("own_link_id", "")))
    }</div>
    </div>
  </div>
  <div class="action-rail">
    {_render_decision_primary("判断", card.get("judgment", ""))}
    {
        _render_decision_primary(
            "动作",
            card.get("recommended_action", ""),
            section_class="action",
        )
    }
  </div>
  {
        _render_decision_secondary(
            "禁止",
            _plain_items(card.get("forbidden_actions", [])),
            risk=True,
        )
    }
  {_render_decision_secondary("回看", _render_review_panel(card))}
  {_render_support_detail("证据", _items(card.get("evidence", []), "summary"))}
  {_render_support_detail("缺口", _items(card.get("gaps", []), "reason"))}
  {_render_support_detail("依据", _basis_items(card))}
</article>"""


def _render_match_reasons(match_reasons: object) -> str:
    if not isinstance(match_reasons, list) or not match_reasons:
        return ""
    reasons = " · ".join(escape(str(reason)) for reason in match_reasons)
    return f'<div class="match-reasons">命中原因：{reasons}</div>'


def _render_decision_primary(
    label: str,
    content: str,
    *,
    section_class: str = "",
) -> str:
    class_name = f"decision-primary {section_class}".strip()
    return f"""<section class="{class_name}">
  <div class="label">{escape(label)}</div>
  <div class="value">{content}</div>
</section>"""


def _render_decision_secondary(label: str, content: str, *, risk: bool = False) -> str:
    risk_class = " risk" if risk else ""
    surface_class = " risk-surface" if risk else ""
    return f"""<section class="decision-secondary{surface_class}">
  <div class="label">{escape(label)}</div>
  <div class="value{risk_class}">{content}</div>
</section>"""


def _render_support_detail(label: str, content: str) -> str:
    return f"""<details class="support-detail">
  <summary>{escape(label)}</summary>
  <div class="support-content value">{content}</div>
</details>"""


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
