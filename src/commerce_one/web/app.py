from __future__ import annotations

from html import escape
import json
from pathlib import Path
import sqlite3
from typing import Any

from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from commerce_one.core.db import connect, initialize_schema


def create_app(db_path: str | Path) -> FastAPI:
    app = FastAPI(title="commerce-one")
    app.state.db_path = Path(db_path)

    @app.get("/", response_class=HTMLResponse)
    def home() -> str:
        with connect(app.state.db_path) as conn:
            initialize_schema(conn)
            cards = list_recent_decision_cards(conn)
        return render_decision_cards_page(cards)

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


def render_decision_cards_page(cards: list[dict[str, Any]]) -> str:
    body = "\n".join(_render_card(card) for card in cards)
    if not body:
        body = '<section class="empty">暂无 decision cards。</section>'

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
      grid-template-columns: repeat(7, minmax(0, 1fr));
      border-top: 1px solid var(--line);
    }}
    .section {{
      min-height: 128px;
      padding: 12px;
      border-right: 1px solid var(--line);
    }}
    .section:last-child {{
      border-right: 0;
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
    }}
  </style>
</head>
<body>
  <main>
    <header>
      <h1>commerce-one 行动卡</h1>
      <div class="count">decision_cards: {len(cards)}</div>
    </header>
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
    {_render_section("依据", _basis_items(card.get("basis", [])))}
  </div>
</article>"""


def _render_section(label: str, content: str, *, risk: bool = False) -> str:
    risk_class = " risk" if risk else ""
    return f"""<section class="section">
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
        card_id = item.get("knowledge_card_id", "")
        title = item.get("title", "")
        values.append(escape(f"{card_id} {title}".strip()))
    return _list(values)


def _review_text(review_plan: object) -> str:
    if not isinstance(review_plan, dict):
        return ""
    hours = review_plan.get("review_after_hours")
    if hours is None:
        return ""
    return escape(f"{hours} 小时后回看")


def _list(values: list[str]) -> str:
    if not values:
        return ""
    return "<ul>" + "".join(f"<li>{value}</li>" for value in values) + "</ul>"
