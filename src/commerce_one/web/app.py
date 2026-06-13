from __future__ import annotations

from html import escape
import json
from pathlib import Path
import re
import sqlite3
from typing import Any

from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from commerce_one.core.db import connect, initialize_schema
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
      .card-head {{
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
    <div class="cards">
      {body}
    </div>
  </main>
</body>
</html>"""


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
