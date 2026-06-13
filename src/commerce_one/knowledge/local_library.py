from __future__ import annotations

from dataclasses import dataclass
import hashlib
from pathlib import Path
import re
import sqlite3


INDEXED_LAYERS = {
    "07-运营底层方法论": "methodology",
    "06-底层逻辑与SOP": "sop",
    "04-Skills": "skill",
    "_索引/稳定逻辑": "stable_logic",
    "_索引/平台规则": "temporal_rule",
}


@dataclass(frozen=True)
class LocalKnowledgeSyncResult:
    indexed_count: int
    layer_counts: dict[str, int]


def sync_local_knowledge(
    conn: sqlite3.Connection, knowledge_root: str | Path
) -> LocalKnowledgeSyncResult:
    root = Path(knowledge_root).resolve()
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
    for (layer, identity), (path, metadata, body, text) in sorted(
        candidates.items()
    ):
        title = metadata.get("title") or _first_heading(body) or path.stem
        document_id = hashlib.sha256(f"{layer}:{identity}".encode()).hexdigest()
        content_hash = hashlib.sha256(text.encode()).hexdigest()
        documents.append(
            (
                document_id,
                layer,
                title,
                metadata.get("topic", ""),
                metadata.get("status", ""),
                body,
                str(path.resolve()),
                content_hash,
                path.stat().st_mtime,
            )
        )

    conn.execute(
        "delete from knowledge_documents where source_path like ?",
        (f"{root}%",),
    )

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
              content_sha256,
              source_modified_at,
              indexed_at
            ) values (?, ?, ?, ?, ?, ?, ?, ?, ?, current_timestamp)
            on conflict(id) do update set
              layer = excluded.layer,
              title = excluded.title,
              topic = excluded.topic,
              status = excluded.status,
              body = excluded.body,
              source_path = excluded.source_path,
              content_sha256 = excluded.content_sha256,
              source_modified_at = excluded.source_modified_at,
              indexed_at = current_timestamp
            """,
            document,
        )
    conn.commit()

    return LocalKnowledgeSyncResult(
        indexed_count=len(documents),
        layer_counts=list_knowledge_layer_counts(conn),
    )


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


def _document_identity(
    layer: str, path: Path, metadata: dict[str, str]
) -> str:
    for key in ("skill_id", "fact_id", "temporal_id"):
        if metadata.get(key):
            return metadata[key]
    normalized_stem = re.sub(r"\s+\d+$", "", path.stem)
    return metadata.get("title") or normalized_stem or f"{layer}:{path.name}"


def _path_priority(path: Path) -> tuple[int, int, str]:
    has_copy_suffix = bool(re.search(r"\s+\d+$", path.stem))
    return (int(has_copy_suffix), len(path.name), path.name)
