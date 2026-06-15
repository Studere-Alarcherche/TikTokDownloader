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
    AnswerAcceptanceResult,
    DEFAULT_ANSWER_ACCEPTANCE_CASES,
    run_answer_acceptance_cases,
)
from commerce_one.knowledge.adapter_manifest import (
    KnowledgeAdapterManifest,
    resolve_adapter_manifest,
)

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


@dataclass(frozen=True)
class LocalKnowledgeSyncResult:
    indexed_count: int
    layer_counts: dict[str, int]
    source_format: str = ""
    source_root: str = ""
    run_id: str = ""
    adapter_id: str = ""
    manifest_origin: str = ""
    accepted: bool = True
    acceptance_errors: tuple[str, ...] = ()


@dataclass(frozen=True)
class KnowledgeHealth:
    adapter_id: str
    manifest_origin: str
    source_format: str
    status: str
    document_count: int
    active_count: int
    candidate_count: int
    acceptance_passed: bool
    acceptance_passed_count: int
    acceptance_total_count: int
    error_message: str
    source_root: str
    acceptance_cases: tuple[AcceptanceCaseHealth, ...] = ()


@dataclass(frozen=True)
class KnowledgeIndexRunSummary:
    run_id: str
    source_root: str
    source_format: str
    adapter_id: str
    manifest_origin: str
    status: str
    document_count: int
    layer_counts: dict[str, int]
    acceptance_passed_count: int
    acceptance_total_count: int
    error_message: str
    created_at: str
    activated_at: str


@dataclass(frozen=True)
class AcceptanceCaseHealth:
    case_id: str
    title: str
    status: str
    expected_rule_id: str
    diagnosis_rule_id: str
    errors: tuple[str, ...]
    retrieved_layers: tuple[str, ...]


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
    manifest = resolve_adapter_manifest(root)
    source_format = manifest.source_format
    if any(extension in {".yaml", ".yml"} for extension in manifest.include_extensions):
        documents = _load_yaml_documents(root, manifest)
    else:
        documents = _load_legacy_markdown_documents(root, manifest)

    _validate_documents(documents)
    run_id = f"kir_{uuid4().hex}"
    layer_counts = _layer_counts_for_documents(documents)
    acceptance_errors: list[str] = []
    acceptance_cases: list[dict[str, object]] = []
    rejected = False
    with conn:
        conn.execute(
            """
            insert into knowledge_index_runs (
              id,
              source_root,
              source_format,
              adapter_id,
              manifest_origin,
              status,
              document_count,
              layer_counts_json
            ) values (?, ?, ?, ?, ?, 'candidate', ?, ?)
            """,
            (
                run_id,
                str(root),
                source_format,
                manifest.adapter_id,
                manifest.origin,
                len(documents),
                json.dumps(layer_counts, ensure_ascii=False, sort_keys=True),
            ),
        )
        conn.execute("delete from knowledge_documents where index_slot = 'candidate'")
        _insert_documents(conn, documents, run_id=run_id, index_slot="candidate")

        if require_acceptance:
            acceptance_errors = evaluate_candidate_acceptance(conn)
            if acceptance_errors:
                acceptance_cases = _not_run_acceptance_cases(
                    "结构验收未通过，未运行答案验收"
                )
            elif manifest.acceptance_suite_id == "default_answer_acceptance_v1":
                answer_results = run_answer_acceptance_cases(
                    conn,
                    DEFAULT_ANSWER_ACCEPTANCE_CASES,
                    index_slot="candidate",
                )
                acceptance_cases = _serialize_acceptance_results(answer_results)
                acceptance_errors.extend(_answer_acceptance_errors(answer_results))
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
                            {
                                "errors": acceptance_errors,
                                "cases": acceptance_cases,
                            },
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
                        {
                            "errors": acceptance_errors,
                            "cases": acceptance_cases,
                        },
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
        adapter_id=manifest.adapter_id,
        manifest_origin=manifest.origin,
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
    results = run_answer_acceptance_cases(
        conn,
        DEFAULT_ANSWER_ACCEPTANCE_CASES,
        index_slot="candidate",
    )
    return _answer_acceptance_errors(results)


def _answer_acceptance_errors(
    results: tuple[AnswerAcceptanceResult, ...],
) -> list[str]:
    errors = []
    for result in results:
        if result.passed:
            continue
        errors.append(
            f"answer acceptance failed for {result.case_id}: {'; '.join(result.errors)}"
        )
    return errors


def _serialize_acceptance_results(
    results: tuple[AnswerAcceptanceResult, ...],
) -> list[dict[str, object]]:
    cases_by_id = {case.case_id: case for case in DEFAULT_ANSWER_ACCEPTANCE_CASES}
    return [
        {
            "case_id": result.case_id,
            "title": result.title,
            "status": "passed" if result.passed else "failed",
            "expected_rule_id": cases_by_id[
                result.case_id
            ].expectation.expected_rule_id,
            "diagnosis_rule_id": result.diagnosis_rule_id,
            "errors": list(result.errors),
            "retrieved_layers": list(result.retrieved_layers),
        }
        for result in results
    ]


def _not_run_acceptance_cases(reason: str) -> list[dict[str, object]]:
    return [
        {
            "case_id": case.case_id,
            "title": case.title,
            "status": "not_run",
            "expected_rule_id": case.expectation.expected_rule_id,
            "diagnosis_rule_id": "",
            "errors": [reason],
            "retrieved_layers": [],
        }
        for case in DEFAULT_ANSWER_ACCEPTANCE_CASES
    ]


def get_knowledge_health(
    conn: sqlite3.Connection,
    *,
    source_root: str,
    acceptance_total_count: int,
) -> KnowledgeHealth:
    row = conn.execute(
        """
        select
          adapter_id,
          manifest_origin,
          source_format,
          status,
          document_count,
          acceptance_json,
          error_message,
          source_root
        from knowledge_index_runs
        where source_root = ?
        order by created_at desc, id desc
        limit 1
        """,
        (source_root,),
    ).fetchone()
    counts = {
        item["index_slot"]: item["count"]
        for item in conn.execute(
            """
            select index_slot, count(*) as count
            from knowledge_documents
            group by index_slot
            """
        )
    }
    if row is None:
        return KnowledgeHealth(
            adapter_id="",
            manifest_origin="",
            source_format="",
            status="not_connected",
            document_count=0,
            active_count=counts.get("active", 0),
            candidate_count=counts.get("candidate", 0),
            acceptance_passed=False,
            acceptance_passed_count=0,
            acceptance_total_count=acceptance_total_count,
            error_message="",
            source_root=source_root,
            acceptance_cases=(),
        )

    acceptance = json.loads(row["acceptance_json"] or "{}")
    acceptance_errors = acceptance.get("errors", [])
    acceptance_cases = tuple(
        _acceptance_case_health(item)
        for item in acceptance.get("cases", [])
        if isinstance(item, dict)
    )
    acceptance_passed = (
        row["status"] == "active"
        and acceptance_total_count > 0
        and not acceptance_errors
    )
    return KnowledgeHealth(
        adapter_id=row["adapter_id"],
        manifest_origin=row["manifest_origin"],
        source_format=row["source_format"],
        status=row["status"],
        document_count=row["document_count"],
        active_count=counts.get("active", 0),
        candidate_count=counts.get("candidate", 0),
        acceptance_passed=acceptance_passed,
        acceptance_passed_count=(acceptance_total_count if acceptance_passed else 0),
        acceptance_total_count=acceptance_total_count,
        error_message=row["error_message"],
        source_root=row["source_root"],
        acceptance_cases=acceptance_cases,
    )


def list_recent_knowledge_index_runs(
    conn: sqlite3.Connection,
    *,
    source_root: str,
    limit: int = 5,
) -> list[KnowledgeIndexRunSummary]:
    rows = conn.execute(
        """
        select
          id,
          source_root,
          source_format,
          adapter_id,
          manifest_origin,
          status,
          document_count,
          layer_counts_json,
          acceptance_json,
          error_message,
          created_at,
          activated_at
        from knowledge_index_runs
        where source_root = ?
        order by created_at desc, id desc
        limit ?
        """,
        (source_root, limit),
    ).fetchall()
    return [_knowledge_run_summary(row) for row in rows]


def _knowledge_run_summary(row: sqlite3.Row) -> KnowledgeIndexRunSummary:
    layer_counts = json.loads(row["layer_counts_json"] or "{}")
    acceptance = json.loads(row["acceptance_json"] or "{}")
    cases = acceptance.get("cases", [])
    errors = acceptance.get("errors", [])
    passed_count = 0
    total_count = 0
    if isinstance(cases, list):
        total_count = len(cases)
        passed_count = sum(
            1
            for case in cases
            if isinstance(case, dict) and case.get("status") == "passed"
        )
    return KnowledgeIndexRunSummary(
        run_id=row["id"],
        source_root=row["source_root"],
        source_format=row["source_format"],
        adapter_id=row["adapter_id"],
        manifest_origin=row["manifest_origin"],
        status=row["status"],
        document_count=row["document_count"],
        layer_counts={
            str(layer): int(count)
            for layer, count in layer_counts.items()
            if isinstance(count, int)
        },
        acceptance_passed_count=(
            passed_count if not (isinstance(errors, list) and errors) else 0
        ),
        acceptance_total_count=total_count,
        error_message=row["error_message"],
        created_at=row["created_at"],
        activated_at=row["activated_at"] or "",
    )


def _acceptance_case_health(item: dict[str, object]) -> AcceptanceCaseHealth:
    errors = item.get("errors", [])
    retrieved_layers = item.get("retrieved_layers", [])
    return AcceptanceCaseHealth(
        case_id=str(item.get("case_id") or ""),
        title=str(item.get("title") or ""),
        status=str(item.get("status") or "not_run"),
        expected_rule_id=str(item.get("expected_rule_id") or ""),
        diagnosis_rule_id=str(item.get("diagnosis_rule_id") or ""),
        errors=tuple(str(error) for error in errors if error),
        retrieved_layers=tuple(str(layer) for layer in retrieved_layers if layer),
    )


def _load_legacy_markdown_documents(
    root: Path, manifest: KnowledgeAdapterManifest
) -> list[CanonicalKnowledgeDocument]:
    candidates: dict[tuple[str, str], tuple[Path, dict[str, str], str, str]] = {}

    for relative_dir, layer in manifest.directory_layers.items():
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


def _load_yaml_documents(
    root: Path, manifest: KnowledgeAdapterManifest
) -> list[CanonicalKnowledgeDocument]:
    documents = []
    paths = {
        path
        for extension in manifest.include_extensions
        for path in root.glob(f"**/*{extension}")
    }
    for path in sorted(paths):
        relative = path.relative_to(root)
        if _is_ignored_path(relative, manifest.ignore_paths):
            continue
        layer = _manifest_layer(relative, path.name, manifest)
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
                body = _flatten_yaml(entity)
                topic = str(
                    entity.get("topic")
                    or entity.get("scenario")
                    or entity.get("category")
                    or ""
                )
                status = str(entity.get("status") or "active")
                document_id = hashlib.sha256(
                    f"{layer}:{relative}:{identity}".encode()
                ).hexdigest()
                documents.append(
                    CanonicalKnowledgeDocument(
                        id=document_id,
                        layer=layer,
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


def _manifest_layer(
    relative: Path,
    filename: str,
    manifest: KnowledgeAdapterManifest,
) -> str | None:
    override = manifest.filename_overrides.get(filename)
    if override:
        return override
    relative_text = relative.as_posix()
    matches = [
        (directory, layer)
        for directory, layer in manifest.directory_layers.items()
        if relative_text == directory or relative_text.startswith(f"{directory}/")
    ]
    if not matches:
        return None
    return max(matches, key=lambda item: len(item[0]))[1]


def _is_ignored_path(relative: Path, ignored_paths: tuple[str, ...]) -> bool:
    relative_text = relative.as_posix()
    return any(
        relative_text == ignored or relative_text.startswith(f"{ignored}/")
        for ignored in ignored_paths
    )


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
