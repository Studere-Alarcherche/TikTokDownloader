from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import sqlite3
from typing import Any
from uuid import uuid4

import yaml

from commerce_one.judgment.answer_acceptance import (
    AnswerAcceptanceCase,
    AnswerAcceptanceExpectation,
    run_answer_acceptance_case,
)
from commerce_one.judgment.structured_input import StructuredDiagnosisInput


INDEXED_LAYERS = {
    "07-运营底层方法论": "methodology",
    "06-底层逻辑与SOP": "sop",
    "04-Skills": "skill",
    "_索引/稳定逻辑": "stable_logic",
    "_索引/平台规则": "temporal_rule",
}

YAML_LAYER_DIRS = {
    "00_core": "core",
    "01_router": "router",
    "02_concepts": "concept",
    "03_rules": "rule",
    "04_skills": "skill",
    "05_output": "output",
    "06_packs": "pack",
}

ACCEPTANCE_CASES = (
    {
        "query": "这个链接不动，要不要改SKU？",
        "required_layers": {"router", "pack", "guard", "skill"},
    },
    {
        "query": "近三天曝光和花费下降是不是衰败？",
        "required_layers": {"router", "guard", "rule"},
    },
    {
        "query": "全站投产高是不是可以放量？",
        "required_layers": {"pack", "guard", "skill"},
    },
)

ANSWER_ACCEPTANCE_CASES = (
    AnswerAcceptanceCase(
        case_id="heldout_price_sku_roi_mixed",
        title="竞品降价叠加提投产后的混合状态",
        diagnosis=StructuredDiagnosisInput(
            target_id="acceptance_pdd_link",
            own_link_id="link-heldout-001",
            sample_days="3",
            impressions_trend="down",
            ctr_trend="flat",
            conversion_trend="down",
            orders_trend="down",
            roi_trend="up",
            spend_trend="down",
            competitor_change="同规格降价",
            recent_action="前两天提高投产",
            notes="利润未知，SKU 成交结构缺失",
            has_profit=False,
            has_sku_mix=False,
            has_recent_actions=True,
            has_competitor_evidence=True,
        ),
        expectation=AnswerAcceptanceExpectation(
            expected_rule_id="D-04",
            required_judgment_terms=("价格压力", "投产", "规模收缩"),
            required_gap_fields=("profit", "sku_mix"),
            required_recommended_action_terms=("补齐利润", "SKU 结构"),
            required_forbidden_terms=("不要同时改图", "利润未知时不要继续烧"),
            required_basis_layers=("router", "pack", "guard", "skill", "metric"),
            required_match_reasons=("竞品变化包含降价", "最近动作包含提高投产"),
            review_after_hours=48,
        ),
    ),
)


@dataclass(frozen=True)
class LocalKnowledgeSyncResult:
    indexed_count: int
    layer_counts: dict[str, int]
    source_format: str = ""
    source_root: str = ""
    run_id: str = ""
    accepted: bool = True
    acceptance_errors: tuple[str, ...] = ()


@dataclass(frozen=True)
class CanonicalKnowledgeDocument:
    id: str
    layer: str
    title: str
    topic: str
    status: str
    body: str
    source_path: str
    source_fragment: str
    content_sha256: str
    source_modified_at: float


def sync_local_knowledge(
    conn: sqlite3.Connection,
    knowledge_root: str | Path,
    *,
    require_acceptance: bool = False,
) -> LocalKnowledgeSyncResult:
    root = Path(knowledge_root).resolve()
    source_format = detect_knowledge_format(root)
    if source_format == "ai_judgment_yaml_v1":
        documents = _load_yaml_documents(root)
    else:
        documents = _load_legacy_markdown_documents(root)

    _validate_documents(documents)
    run_id = f"kir_{uuid4().hex}"
    layer_counts = _layer_counts_for_documents(documents)
    acceptance_errors: list[str] = []
    rejected = False
    with conn:
        conn.execute(
            """
            insert into knowledge_index_runs (
              id,
              source_root,
              source_format,
              status,
              document_count,
              layer_counts_json
            ) values (?, ?, ?, 'candidate', ?, ?)
            """,
            (
                run_id,
                str(root),
                source_format,
                len(documents),
                json.dumps(layer_counts, ensure_ascii=False, sort_keys=True),
            ),
        )
        conn.execute("delete from knowledge_documents where index_slot = 'candidate'")
        _insert_documents(conn, documents, run_id=run_id, index_slot="candidate")

        if require_acceptance:
            acceptance_errors = evaluate_candidate_acceptance(conn)
            if not acceptance_errors:
                acceptance_errors = evaluate_candidate_answer_acceptance(conn)
            if acceptance_errors:
                rejected = True
                conn.execute(
                    """
                    update knowledge_index_runs
                    set status = 'rejected',
                        acceptance_json = ?,
                        error_message = ?
                    where id = ?
                    """,
                    (
                        json.dumps(
                            {"errors": acceptance_errors},
                            ensure_ascii=False,
                            sort_keys=True,
                        ),
                        "; ".join(acceptance_errors),
                        run_id,
                    ),
                )
        if not rejected:
            conn.execute("delete from knowledge_documents")
            _insert_documents(conn, documents, run_id=run_id, index_slot="active")
            conn.execute(
                """
                update knowledge_index_runs
                set status = 'active',
                    acceptance_json = ?,
                    activated_at = current_timestamp
                where id = ?
                """,
                (
                    json.dumps(
                        {"errors": acceptance_errors},
                        ensure_ascii=False,
                        sort_keys=True,
                    ),
                    run_id,
                ),
            )

    if rejected:
        raise ValueError(
            f"candidate knowledge index rejected: {'; '.join(acceptance_errors)}"
        )

    return LocalKnowledgeSyncResult(
        indexed_count=len(documents),
        layer_counts=list_knowledge_layer_counts(conn),
        source_format=source_format,
        source_root=str(root),
        run_id=run_id,
        accepted=True,
        acceptance_errors=tuple(acceptance_errors),
    )


def _insert_documents(
    conn: sqlite3.Connection,
    documents: list[CanonicalKnowledgeDocument],
    *,
    run_id: str,
    index_slot: str,
) -> None:
    for document in documents:
        conn.execute(
            """
            insert into knowledge_documents (
              id,
              layer,
              title,
              topic,
              status,
              body,
              source_path,
              source_fragment,
              content_sha256,
              source_modified_at,
              index_run_id,
              index_slot,
              indexed_at
            ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, current_timestamp)
            """,
            (
                document.id,
                document.layer,
                document.title,
                document.topic,
                document.status,
                document.body,
                document.source_path,
                document.source_fragment,
                document.content_sha256,
                document.source_modified_at,
                run_id,
                index_slot,
            ),
        )


def evaluate_candidate_acceptance(conn: sqlite3.Connection) -> list[str]:
    from commerce_one.knowledge.retrieval import retrieve_knowledge

    errors = []
    for case in ACCEPTANCE_CASES:
        results = retrieve_knowledge(
            conn,
            query=str(case["query"]),
            limit=8,
            index_slot="candidate",
        )
        layers = {result.layer for result in results}
        missing = set(case["required_layers"]) - layers
        if missing:
            errors.append(
                "missing required layers for "
                f"{case['query']}: {', '.join(sorted(missing))}"
            )
    return errors


def evaluate_candidate_answer_acceptance(conn: sqlite3.Connection) -> list[str]:
    errors = []
    for case in ANSWER_ACCEPTANCE_CASES:
        result = run_answer_acceptance_case(conn, case, index_slot="candidate")
        if result.passed:
            continue
        errors.append(
            f"answer acceptance failed for {case.case_id}: {'; '.join(result.errors)}"
        )
    return errors


def detect_knowledge_format(root: str | Path) -> str:
    resolved = Path(root).resolve()
    if not resolved.is_dir():
        raise ValueError(f"knowledge root not found: {resolved}")
    if (resolved / "00_core" / "database-core.yaml").is_file():
        return "ai_judgment_yaml_v1"
    if any(resolved.glob("**/*.yaml")):
        return "ai_judgment_yaml_v1"
    if any((resolved / relative_dir).is_dir() for relative_dir in INDEXED_LAYERS):
        return "legacy_markdown_v1"
    raise ValueError(f"unsupported knowledge format: {resolved}")


def _load_legacy_markdown_documents(
    root: Path,
) -> list[CanonicalKnowledgeDocument]:
    candidates: dict[tuple[str, str], tuple[Path, dict[str, str], str, str]] = {}

    for relative_dir, layer in INDEXED_LAYERS.items():
        directory = root / relative_dir
        if not directory.exists():
            continue
        for path in sorted(directory.glob("*.md")):
            if path.name == "index.md":
                continue
            text = path.read_text(encoding="utf-8")
            metadata, body = _parse_document(text)
            identity = _document_identity(layer, path, metadata)
            candidate = (path, metadata, body, text)
            current = candidates.get((layer, identity))
            if current is None or _path_priority(path) < _path_priority(current[0]):
                candidates[(layer, identity)] = candidate

    documents = []
    for (layer, identity), (path, metadata, body, text) in sorted(candidates.items()):
        title = metadata.get("title") or _first_heading(body) or path.stem
        document_id = hashlib.sha256(f"{layer}:{identity}".encode()).hexdigest()
        content_hash = hashlib.sha256(text.encode()).hexdigest()
        documents.append(
            CanonicalKnowledgeDocument(
                id=document_id,
                layer=layer,
                title=title,
                topic=metadata.get("topic", ""),
                status=metadata.get("status", ""),
                body=body,
                source_path=str(path.resolve()),
                source_fragment="",
                content_sha256=content_hash,
                source_modified_at=path.stat().st_mtime,
            )
        )
    return documents


def _load_yaml_documents(root: Path) -> list[CanonicalKnowledgeDocument]:
    documents = []
    for path in sorted(root.glob("**/*.yaml")):
        relative = path.relative_to(root)
        layer = YAML_LAYER_DIRS.get(relative.parts[0])
        if layer is None:
            continue
        text = path.read_text(encoding="utf-8")
        try:
            loaded_parts = [
                part for part in yaml.safe_load_all(text) if isinstance(part, dict)
            ]
        except yaml.YAMLError as error:
            raise ValueError(f"invalid YAML knowledge source: {path}") from error
        for part_index, loaded in enumerate(loaded_parts):
            entities = _yaml_entities(path, loaded)
            for entity_index, (entity, fallback_title) in enumerate(entities):
                title = _yaml_title(entity, fallback_title)
                identity = str(
                    entity.get("id")
                    or entity.get("skill_id")
                    or entity.get("name")
                    or f"{fallback_title}-{part_index}-{entity_index}"
                )
                entity_layer = _yaml_layer(layer, path)
                body = _flatten_yaml(entity)
                topic = str(
                    entity.get("topic")
                    or entity.get("scenario")
                    or entity.get("category")
                    or ""
                )
                status = str(entity.get("status") or "active")
                document_id = hashlib.sha256(
                    f"{entity_layer}:{relative}:{identity}".encode()
                ).hexdigest()
                documents.append(
                    CanonicalKnowledgeDocument(
                        id=document_id,
                        layer=entity_layer,
                        title=title,
                        topic=topic,
                        status=status,
                        body=body,
                        source_path=str(path.resolve()),
                        source_fragment=identity,
                        content_sha256=hashlib.sha256(
                            f"{text}\n{identity}".encode()
                        ).hexdigest(),
                        source_modified_at=path.stat().st_mtime,
                    )
                )
    return documents


def _yaml_entities(
    path: Path, loaded: dict[str, Any]
) -> list[tuple[dict[str, Any], str]]:
    stem = path.name.removesuffix(".yaml")
    if path.name.endswith((".skill.yaml", ".pack.yaml")):
        primary_key = "skill" if path.name.endswith(".skill.yaml") else "pack"
        primary = loaded.get(primary_key)
        if isinstance(primary, dict):
            return [({**loaded, **primary}, stem.split(".")[0])]

    entities = []
    for key, value in loaded.items():
        if (
            isinstance(value, list)
            and value
            and all(isinstance(item, dict) for item in value)
        ):
            entities.extend((item, key.rstrip("s")) for item in value)
    if entities:
        return entities

    for key, value in loaded.items():
        if isinstance(value, dict) and any(
            identity_key in value for identity_key in ("id", "name", "title")
        ):
            return [({**loaded, **value}, stem)]
    return [(loaded, stem)]


def _yaml_title(entity: dict[str, Any], fallback: str) -> str:
    return str(
        entity.get("name") or entity.get("title") or entity.get("id") or fallback
    )


def _yaml_layer(default_layer: str, path: Path) -> str:
    if path.name == "action-guards.yaml":
        return "guard"
    if path.name == "rule-index.yaml":
        return "rule"
    if path.name == "metric-index.yaml":
        return "metric"
    return default_layer


def _flatten_yaml(value: Any, *, prefix: str = "") -> str:
    lines = []
    if isinstance(value, dict):
        for key, nested in value.items():
            child_prefix = f"{prefix}.{key}" if prefix else str(key)
            lines.extend(_flatten_yaml(nested, prefix=child_prefix).splitlines())
    elif isinstance(value, list):
        for nested in value:
            lines.extend(_flatten_yaml(nested, prefix=prefix).splitlines())
    elif value is not None:
        label = f"{prefix}: " if prefix else ""
        lines.append(f"{label}{value}")
    return "\n".join(line for line in lines if line).strip()


def _validate_documents(documents: list[CanonicalKnowledgeDocument]) -> None:
    if not documents:
        raise ValueError("knowledge adapter produced no documents")
    ids = set()
    for document in documents:
        if not all(
            (
                document.id,
                document.layer,
                document.title,
                document.body,
                document.source_path,
            )
        ):
            raise ValueError(f"invalid canonical knowledge document: {document.title}")
        if document.id in ids:
            raise ValueError(f"duplicate knowledge document id: {document.id}")
        ids.add(document.id)


def list_knowledge_layer_counts(
    conn: sqlite3.Connection, *, index_slot: str = "active"
) -> dict[str, int]:
    rows = conn.execute(
        """
        select layer, count(*) as count
        from knowledge_documents
        where index_slot = ?
        group by layer
        order by layer
        """,
        (index_slot,),
    ).fetchall()
    return {row["layer"]: row["count"] for row in rows}


def _layer_counts_for_documents(
    documents: list[CanonicalKnowledgeDocument],
) -> dict[str, int]:
    counts: dict[str, int] = {}
    for document in documents:
        counts[document.layer] = counts.get(document.layer, 0) + 1
    return dict(sorted(counts.items()))


def _parse_document(text: str) -> tuple[dict[str, str], str]:
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}, text

    metadata = {}
    for line in text[4:end].splitlines():
        if ":" not in line or line.startswith((" ", "\t", "-")):
            continue
        key, value = line.split(":", 1)
        metadata[key.strip()] = value.strip().strip("\"'")
    return metadata, text[end + 5 :].lstrip()


def _first_heading(body: str) -> str:
    match = re.search(r"^#\s+(.+)$", body, flags=re.MULTILINE)
    return match.group(1).strip() if match else ""


def _document_identity(layer: str, path: Path, metadata: dict[str, str]) -> str:
    for key in ("skill_id", "fact_id", "temporal_id"):
        if metadata.get(key):
            return metadata[key]
    normalized_stem = re.sub(r"\s+\d+$", "", path.stem)
    return metadata.get("title") or normalized_stem or f"{layer}:{path.name}"


def _path_priority(path: Path) -> tuple[int, int, str]:
    has_copy_suffix = bool(re.search(r"\s+\d+$", path.stem))
    return (int(has_copy_suffix), len(path.name), path.name)
