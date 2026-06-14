from __future__ import annotations

from dataclasses import dataclass
import hashlib
from pathlib import Path
import re
import sqlite3
from typing import Any

import yaml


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


@dataclass(frozen=True)
class LocalKnowledgeSyncResult:
    indexed_count: int
    layer_counts: dict[str, int]
    source_format: str = ""
    source_root: str = ""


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
    conn: sqlite3.Connection, knowledge_root: str | Path
) -> LocalKnowledgeSyncResult:
    root = Path(knowledge_root).resolve()
    source_format = detect_knowledge_format(root)
    if source_format == "ai_judgment_yaml_v1":
        documents = _load_yaml_documents(root)
    else:
        documents = _load_legacy_markdown_documents(root)

    _validate_documents(documents)
    with conn:
        conn.execute("delete from knowledge_documents")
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
                  indexed_at
                ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, current_timestamp)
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
                ),
            )

    return LocalKnowledgeSyncResult(
        indexed_count=len(documents),
        layer_counts=list_knowledge_layer_counts(conn),
        source_format=source_format,
        source_root=str(root),
    )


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


def list_knowledge_layer_counts(conn: sqlite3.Connection) -> dict[str, int]:
    rows = conn.execute(
        """
        select layer, count(*) as count
        from knowledge_documents
        group by layer
        order by layer
        """
    ).fetchall()
    return {row["layer"]: row["count"] for row in rows}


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
