from __future__ import annotations

from dataclasses import dataclass
import re
import sqlite3


ROUTE_RULES = [
    (
        "数据诊断",
        ("曝光", "点击", "点击率", "转化", "转化率", "花费", "订单", "数据"),
    ),
    (
        "定价利润",
        ("利润", "毛利", "保本", "亏损", "价格", "降价", "客单", "竞品"),
    ),
    (
        "链接生命周期",
        ("阶段", "冷启动", "沉淀", "拓池", "衰败", "断流", "掉量", "投产", "放量"),
    ),
    (
        "推广与投产",
        ("投产", "推广", "出价", "限额", "付费", "烧", "放量"),
    ),
    (
        "商品内功",
        ("主图", "轮播图", "SKU", "规格", "详情", "承接", "低价引流"),
    ),
    (
        "选品类目与竞争",
        ("竞品", "同行", "赛道", "类目", "比价"),
    ),
    (
        "风险与经营边界",
        ("止损", "车损", "货损", "风险", "亏损", "现金流"),
    ),
]

DOMAIN_TERMS = tuple(
    dict.fromkeys(term for _topic, terms in ROUTE_RULES for term in terms)
)

LAYER_WEIGHTS = {
    "router": 55,
    "pack": 50,
    "guard": 45,
    "sop": 40,
    "skill": 35,
    "concept": 30,
    "metric": 28,
    "rule": 25,
    "stable_logic": 20,
    "methodology": 15,
    "core": 10,
    "output": 5,
    "temporal_rule": -50,
}

STRUCTURED_LAYERS = {
    "router",
    "pack",
    "guard",
    "concept",
    "metric",
    "rule",
    "core",
    "output",
}


@dataclass(frozen=True)
class ProblemRoute:
    topics: list[str]
    terms: list[str]

    def as_dict(self) -> dict[str, list[str]]:
        return {"topics": self.topics, "terms": self.terms}


@dataclass(frozen=True)
class RetrievedKnowledge:
    document_id: str
    layer: str
    title: str
    topic: str
    status: str
    snippet: str
    source_path: str
    score: int
    matched_terms: list[str]
    is_temporal: bool

    def as_dict(self) -> dict[str, object]:
        return {
            "document_id": self.document_id,
            "layer": self.layer,
            "title": self.title,
            "topic": self.topic,
            "status": self.status,
            "snippet": self.snippet,
            "source_path": self.source_path,
            "score": self.score,
            "matched_terms": self.matched_terms,
            "is_temporal": self.is_temporal,
        }


def route_problem(query: str) -> ProblemRoute:
    topics = []
    for topic, terms in ROUTE_RULES:
        if any(term in query for term in terms):
            topics.append(topic)
    matched_terms = [term for term in DOMAIN_TERMS if term in query]
    return ProblemRoute(topics=topics, terms=matched_terms)


def retrieve_knowledge(
    conn: sqlite3.Connection,
    *,
    query: str,
    limit: int = 8,
    index_slot: str = "active",
) -> list[RetrievedKnowledge]:
    route = route_problem(query)
    if not route.topics and not route.terms:
        return []

    rows = conn.execute(
        """
        select id, layer, title, topic, status, body, source_path
        from knowledge_documents
        where index_slot = ?
        """,
        (index_slot,),
    ).fetchall()

    results = []
    for row in rows:
        matched_terms = [
            term
            for term in route.terms
            if term in row["title"] or term in row["topic"] or term in row["body"]
        ]
        topic_matched = row["topic"] in route.topics
        if (
            row["layer"] in STRUCTURED_LAYERS
            and not matched_terms
            and not topic_matched
        ):
            continue
        score = LAYER_WEIGHTS.get(row["layer"], 0)
        if topic_matched:
            score += 30
        for term in matched_terms:
            if term in row["title"]:
                score += 15
            if term in row["topic"]:
                score += 10
            if term in row["body"]:
                score += 3

        if score <= 0:
            continue
        results.append(
            RetrievedKnowledge(
                document_id=row["id"],
                layer=row["layer"],
                title=row["title"],
                topic=row["topic"],
                status=row["status"],
                snippet=_snippet(row["body"]),
                source_path=row["source_path"],
                score=score,
                matched_terms=matched_terms,
                is_temporal=row["layer"] == "temporal_rule",
            )
        )

    results.sort(key=lambda item: (-item.score, item.layer, item.title))
    return _select_layer_diverse_results(results, limit)


def _select_layer_diverse_results(
    results: list[RetrievedKnowledge], limit: int
) -> list[RetrievedKnowledge]:
    if limit <= 0:
        return []
    preferred_layers = (
        "router",
        "pack",
        "guard",
        "skill",
        "concept",
        "metric",
        "rule",
        "output",
    )
    selected = []
    selected_ids = set()
    for layer in preferred_layers:
        candidate = next((item for item in results if item.layer == layer), None)
        if candidate is None:
            continue
        selected.append(candidate)
        selected_ids.add(candidate.document_id)
        if len(selected) == limit:
            return selected
    for item in results:
        if item.document_id in selected_ids:
            continue
        selected.append(item)
        if len(selected) == limit:
            break
    return selected


def _snippet(body: str, limit: int = 220) -> str:
    text = re.sub(r"\[\[([^]|]+)\|([^]]+)\]\]", r"\2", body)
    text = re.sub(r"[#>*`_-]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit]
