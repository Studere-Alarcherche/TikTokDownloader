from __future__ import annotations

from html import escape
import json
from pathlib import Path
from urllib.parse import parse_qs
import re
import sqlite3
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from commerce_one.core.db import connect, initialize_schema
from commerce_one.judgment.decision_card import (
    DecisionCardInput,
    EvidenceItem,
    GapItem,
    build_decision_card,
    save_decision_card,
)
from commerce_one.judgment.rule_guard import RuleGuardInput
from commerce_one.knowledge.local_library import (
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
            if app.state.knowledge_root:
                sync_local_knowledge(conn, app.state.knowledge_root)
            cards = list_recent_decision_cards(conn)
            knowledge_counts = list_knowledge_layer_counts(conn)
        return render_decision_cards_page(cards, knowledge_counts=knowledge_counts)

    @app.get("/knowledge/search")
    def knowledge_search(q: str, limit: int = 8) -> dict[str, object]:
        with connect(app.state.db_path) as conn:
            initialize_schema(conn)
            if app.state.knowledge_root:
                sync_local_knowledge(conn, app.state.knowledge_root)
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
        target_id = _form_value(form, "target_id", "manual")
        own_link_id = _form_value(form, "own_link_id", "link")
        phenomenon = _form_value(form, "phenomenon", "")
        has_profit = "has_profit" in form
        has_sku_mix = "has_sku_mix" in form
        has_recent_actions = "has_recent_actions" in form
        with connect(app.state.db_path) as conn:
            initialize_schema(conn)
            if app.state.knowledge_root:
                sync_local_knowledge(conn, app.state.knowledge_root)
            retrieved_knowledge = retrieve_knowledge(conn, query=phenomenon, limit=4)
            card = build_decision_card(
                DecisionCardInput(
                    target_id=target_id,
                    own_link_id=own_link_id,
                    problem_type="manual_diagnosis",
                    judgment=_manual_judgment(),
                    evidence=[
                        EvidenceItem(source="manual_input", summary=phenomenon)
                    ],
                    gaps=_manual_gaps(
                        has_profit=has_profit,
                        has_sku_mix=has_sku_mix,
                        has_recent_actions=has_recent_actions,
                    ),
                    proposed_actions=[],
                    rule_context=RuleGuardInput(
                        has_profit=has_profit,
                        has_sku_mix=has_sku_mix,
                        has_recent_actions=has_recent_actions,
                    ),
                    knowledge_cards=[],
                    review_after_hours=48,
                    retrieved_knowledge=retrieved_knowledge,
                )
            )
            save_decision_card(conn, card)
        return RedirectResponse("/", status_code=303)

    return app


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
    return [json.loads(row["payload_json"]) for row in rows]


def render_decision_cards_page(
    cards: list[dict[str, Any]], *, knowledge_counts: dict[str, int] | None = None
) -> str:
    knowledge_counts = knowledge_counts or {}
    body = "\n".join(_render_card(card) for card in cards)
    if not body:
        body = '<section class="empty">暂无 decision cards。</section>'
    knowledge_total = sum(knowledge_counts.values())
    knowledge_layers = " · ".join(
        f"{escape(layer)} {count}" for layer, count in knowledge_counts.items()
    )
    knowledge_status = (
        f"本地知识库：已连接 {knowledge_total} 份文档"
        if knowledge_total
        else "本地知识库：未连接"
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
    .knowledge-status {{
      display: grid;
      grid-template-columns: 1fr auto;
      gap: 16px;
      padding: 12px 0;
      margin-bottom: 22px;
      border-bottom: 1px solid var(--line);
      color: var(--muted);
      font-size: 13px;
    }}
    .knowledge-status strong {{
      color: var(--text);
      font-weight: 500;
    }}
    .intake {{
      display: grid;
      gap: 12px;
      border: 1px solid var(--line);
      background: var(--panel);
      padding: 14px;
      margin-bottom: 14px;
    }}
    .intake-grid {{
      display: grid;
      grid-template-columns: 160px 160px 1fr;
      gap: 10px;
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
    .empty {{
      border: 1px solid var(--line);
      padding: 24px;
      color: var(--muted);
      background: var(--panel);
    }}
    @media (max-width: 960px) {{
      header,
      .card-head,
      .knowledge-status,
      .intake-grid {{
        grid-template-columns: 1fr;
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
    }}
  </style>
</head>
<body>
  <main>
    <header>
      <h1>commerce-one 行动卡</h1>
      <div class="count">decision_cards: {len(cards)}</div>
    </header>
    <section class="knowledge-status">
      <strong>{knowledge_status}</strong>
      <span>{knowledge_layers}</span>
    </section>
    {_render_intake_form()}
    <div class="cards">
      {body}
    </div>
  </main>
</body>
</html>"""


def _render_intake_form() -> str:
    return """<section class="intake">
<form method="post" action="/decision-cards">
  <div class="intake-grid">
    <label>对象
      <input name="target_id" value="manual">
    </label>
    <label>链接
      <input name="own_link_id" value="link-a">
    </label>
    <label>现象
      <textarea name="phenomenon" required placeholder="近3天曝光下降，点击率稳定，转化率下降，竞品降价，利润未知"></textarea>
    </label>
  </div>
  <div class="check-row">
    <label><input type="checkbox" name="has_profit"> 已有利润</label>
    <label><input type="checkbox" name="has_sku_mix"> 已有 SKU 成交结构</label>
    <label><input type="checkbox" name="has_recent_actions"> 已有最近操作记录</label>
    <button type="submit">生成行动卡</button>
  </div>
</form>
</section>"""


def _manual_judgment() -> str:
    return "当前不做强动作，先补齐关键证据。"


def _manual_gaps(
    *, has_profit: bool, has_sku_mix: bool, has_recent_actions: bool
) -> list[GapItem]:
    gaps = []
    if not has_profit:
        gaps.append(
            GapItem(
                field="profit",
                reason="利润未知，不能判断是否继续烧、放量或提投产。",
            )
        )
    if not has_sku_mix:
        gaps.append(
            GapItem(
                field="sku_mix",
                reason="SKU 成交结构缺失，不能判断低价 SKU 或主销 SKU 是否被影响。",
            )
        )
    if not has_recent_actions:
        gaps.append(
            GapItem(
                field="recent_actions",
                reason="最近操作记录缺失，不能判断变化是否由人为动作造成。",
            )
        )
    return gaps


def _form_value(
    form: dict[str, list[str]], key: str, default: str = ""
) -> str:
    values = form.get(key)
    if not values:
        return default
    value = values[0].strip()
    return value if value else default


def _render_card(card: dict[str, Any]) -> str:
    return f"""<article>
  <div class="card-head">
    <div>{escape(str(card.get("judgment", "")))}</div>
    <div class="ids">{escape(str(card.get("target_id", "")))} / {escape(str(card.get("own_link_id", "")))}</div>
  </div>
  <div class="section-grid">
    {_render_section("判断", card.get("judgment", ""))}
    {_render_section("证据", _items(card.get("evidence", []), "summary"))}
    {_render_section("缺口", _items(card.get("gaps", []), "reason"))}
    {_render_section("动作", card.get("recommended_action", ""))}
    {_render_section("禁止", _plain_items(card.get("forbidden_actions", [])), risk=True)}
    {_render_section("回看", _review_text(card.get("review_plan", {})))}
    {_render_section("依据", _basis_items(card.get("basis", [])), section_class="basis")}
  </div>
</article>"""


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
    values = [escape(str(item.get(key, ""))) for item in items if isinstance(item, dict)]
    return _list(values)


def _plain_items(items: object) -> str:
    if not isinstance(items, list) or not items:
        return ""
    return _list([escape(str(item)) for item in items])


def _basis_items(items: object) -> str:
    if not isinstance(items, list) or not items:
        return ""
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
    return _list(values, class_name="basis-list")


def _review_text(review_plan: object) -> str:
    if not isinstance(review_plan, dict):
        return ""
    hours = review_plan.get("review_after_hours")
    if hours is None:
        return ""
    return escape(f"{hours} 小时后回看")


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
    return f"<ul{class_attr}>" + "".join(f"<li>{value}</li>" for value in values) + "</ul>"
