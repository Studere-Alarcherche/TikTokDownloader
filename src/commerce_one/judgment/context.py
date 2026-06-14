from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from commerce_one.knowledge.retrieval import RetrievedKnowledge


PRINCIPLE_LAYERS = {
    "sop",
    "skill",
    "concept",
    "rule",
    "pack",
    "stable_logic",
    "methodology",
}


@dataclass(frozen=True)
class JudgmentPrinciple:
    document_id: str
    title: str
    layer: str
    topic: str
    summary: str

    def as_dict(self) -> dict[str, str]:
        return {
            "document_id": self.document_id,
            "title": self.title,
            "layer": self.layer,
            "topic": self.topic,
            "summary": self.summary,
        }


@dataclass(frozen=True)
class JudgmentSourceRef:
    document_id: str
    title: str
    layer: str
    topic: str
    matched_terms: list[str]
    source_path: str

    def as_dict(self) -> dict[str, object]:
        return {
            "document_id": self.document_id,
            "title": self.title,
            "layer": self.layer,
            "topic": self.topic,
            "matched_terms": self.matched_terms,
            "source_path": self.source_path,
        }


@dataclass(frozen=True)
class JudgmentContext:
    topics: list[str]
    principles: list[JudgmentPrinciple]
    forbidden_boundaries: list[str]
    evidence_gaps: list[str]
    source_refs: list[JudgmentSourceRef]
    temporal_warnings: list[str]

    def as_dict(self) -> dict[str, object]:
        return {
            "topics": self.topics,
            "principles": [principle.as_dict() for principle in self.principles],
            "forbidden_boundaries": self.forbidden_boundaries,
            "evidence_gaps": self.evidence_gaps,
            "source_refs": [source_ref.as_dict() for source_ref in self.source_refs],
            "temporal_warnings": self.temporal_warnings,
        }


def build_judgment_context(
    retrieved_knowledge: list[RetrievedKnowledge],
    *,
    explicit_evidence_gaps: list[str] | None = None,
    explicit_forbidden_boundaries: list[str] | None = None,
) -> JudgmentContext:
    topics: list[str] = []
    principles: list[JudgmentPrinciple] = []
    forbidden_boundaries: list[str] = []
    evidence_gaps: list[str] = []
    source_refs: list[JudgmentSourceRef] = []
    temporal_warnings: list[str] = []

    for boundary in explicit_forbidden_boundaries or []:
        clean_boundary = boundary.strip()
        if clean_boundary:
            _append_unique(forbidden_boundaries, clean_boundary)

    for gap in explicit_evidence_gaps or []:
        clean_gap = gap.strip()
        if clean_gap:
            _append_unique(evidence_gaps, clean_gap)

    for item in retrieved_knowledge:
        if item.topic and item.topic not in topics:
            topics.append(item.topic)

        source_refs.append(
            JudgmentSourceRef(
                document_id=item.document_id,
                title=item.title,
                layer=item.layer,
                topic=item.topic,
                matched_terms=item.matched_terms,
                source_path=item.source_path,
            )
        )

        if item.is_temporal:
            _append_unique(
                temporal_warnings,
                (
                    f"{Path(item.source_path).name} 是时效材料，"
                    "使用前需要复核当前平台状态。"
                ),
            )
        elif item.layer in PRINCIPLE_LAYERS:
            principles.append(
                JudgmentPrinciple(
                    document_id=item.document_id,
                    title=item.title,
                    layer=item.layer,
                    topic=item.topic,
                    summary=item.snippet,
                )
            )

        searchable_text = " ".join(
            [
                item.title,
                item.topic,
                item.status,
                item.snippet,
                " ".join(item.matched_terms),
            ]
        )
        _append_boundaries_and_gaps(
            searchable_text,
            forbidden_boundaries=forbidden_boundaries,
            evidence_gaps=evidence_gaps,
        )

    return JudgmentContext(
        topics=topics,
        principles=principles,
        forbidden_boundaries=forbidden_boundaries,
        evidence_gaps=evidence_gaps,
        source_refs=source_refs,
        temporal_warnings=temporal_warnings,
    )


def _append_boundaries_and_gaps(
    text: str, *, forbidden_boundaries: list[str], evidence_gaps: list[str]
) -> None:
    if "利润" in text:
        _append_unique(
            forbidden_boundaries,
            "利润未知时不能给继续烧、放量或提投产结论。",
        )
        _append_unique(evidence_gaps, "缺少利润时不能判断是否值得扩大投入。")
    if "SKU" in text or "低价引流" in text or "主销" in text:
        _append_unique(
            evidence_gaps,
            "缺少 SKU 成交结构时不能判断低价 SKU 或主销 SKU 是否被影响。",
        )
    if "最近操作" in text or "最近动作" in text:
        _append_unique(
            evidence_gaps,
            "缺少最近操作记录时不能判断数据变化是否由人为动作造成。",
        )
    if "竞品" in text or "同行" in text or "比价" in text:
        _append_unique(
            evidence_gaps,
            "缺少竞品同规格证据时不能确认外部价格参照是否变化。",
        )


def _append_unique(values: list[str], value: str) -> None:
    if value not in values:
        values.append(value)
