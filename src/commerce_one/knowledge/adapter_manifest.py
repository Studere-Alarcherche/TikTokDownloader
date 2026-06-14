from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


MANIFEST_FILENAME = "commerce-one-adapter.yaml"
SUPPORTED_SCHEMA_VERSION = 1
SUPPORTED_EXTENSIONS = {".md", ".yaml", ".yml"}
SUPPORTED_LAYERS = {
    "concept",
    "core",
    "guard",
    "methodology",
    "metric",
    "output",
    "pack",
    "router",
    "rule",
    "skill",
    "sop",
    "stable_logic",
    "temporal_rule",
}
SUPPORTED_ACCEPTANCE_SUITES = {"", "default_answer_acceptance_v1"}


@dataclass(frozen=True)
class KnowledgeAdapterManifest:
    adapter_id: str
    source_format: str
    origin: str
    directory_layers: dict[str, str]
    filename_overrides: dict[str, str]
    include_extensions: tuple[str, ...]
    ignore_paths: tuple[str, ...]
    required_files: tuple[str, ...]
    entries: dict[str, str]
    acceptance_suite_id: str


BUILT_IN_AI_JUDGMENT_MANIFEST = KnowledgeAdapterManifest(
    adapter_id="pdd-ai-judgment-yaml-v1",
    source_format="ai_judgment_yaml_v1",
    origin="built_in",
    directory_layers={
        "00_core": "core",
        "01_router": "router",
        "02_concepts": "concept",
        "03_rules": "rule",
        "04_skills": "skill",
        "05_output": "output",
        "06_packs": "pack",
    },
    filename_overrides={
        "action-guards.yaml": "guard",
        "rule-index.yaml": "rule",
        "metric-index.yaml": "metric",
    },
    include_extensions=(".yaml", ".yml"),
    ignore_paths=("00_source",),
    required_files=("00_core/database-core.yaml",),
    entries={
        "business_core": "00_core/database-core.yaml",
        "ai_entry": "00_core/ai-entry.yaml",
        "output_contract": "05_output/diagnostic-card.yaml",
    },
    acceptance_suite_id="default_answer_acceptance_v1",
)

BUILT_IN_LEGACY_MARKDOWN_MANIFEST = KnowledgeAdapterManifest(
    adapter_id="pdd-legacy-markdown-v1",
    source_format="legacy_markdown_v1",
    origin="built_in",
    directory_layers={
        "07-运营底层方法论": "methodology",
        "06-底层逻辑与SOP": "sop",
        "04-Skills": "skill",
        "_索引/稳定逻辑": "stable_logic",
        "_索引/平台规则": "temporal_rule",
    },
    filename_overrides={},
    include_extensions=(".md",),
    ignore_paths=(),
    required_files=(),
    entries={},
    acceptance_suite_id="",
)


def resolve_adapter_manifest(
    knowledge_root: str | Path,
) -> KnowledgeAdapterManifest:
    root = Path(knowledge_root).resolve()
    if not root.is_dir():
        raise ValueError(f"knowledge root not found: {root}")

    external_path = root / MANIFEST_FILENAME
    if external_path.is_file():
        return _load_external_manifest(root, external_path)
    if (root / "00_core" / "database-core.yaml").is_file():
        return BUILT_IN_AI_JUDGMENT_MANIFEST
    if any(
        (root / directory).is_dir()
        for directory in BUILT_IN_LEGACY_MARKDOWN_MANIFEST.directory_layers
    ):
        return BUILT_IN_LEGACY_MARKDOWN_MANIFEST
    if any(root.glob("**/*.yaml")) or any(root.glob("**/*.yml")):
        return BUILT_IN_AI_JUDGMENT_MANIFEST
    raise ValueError(f"unsupported knowledge format: {root}")


def _load_external_manifest(
    root: Path, manifest_path: Path
) -> KnowledgeAdapterManifest:
    try:
        loaded = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        raise ValueError(f"invalid adapter manifest YAML: {manifest_path}") from error
    if not isinstance(loaded, dict):
        raise ValueError("adapter manifest must be a mapping")
    if loaded.get("schema_version") != SUPPORTED_SCHEMA_VERSION:
        raise ValueError(
            f"unsupported adapter manifest schema: {loaded.get('schema_version')}"
        )

    adapter = _mapping(loaded, "adapter")
    files = _mapping(loaded, "files")
    layers = _mapping(loaded, "layers")
    detection = _mapping(loaded, "detection", required=False)
    acceptance = _mapping(loaded, "acceptance", required=False)
    entries = _string_mapping(loaded.get("entries", {}), "entries")

    adapter_id = _required_string(adapter, "id", "adapter")
    source_format = _required_string(adapter, "source_format", "adapter")
    directory_layers = _string_mapping(
        layers.get("directories", {}), "layers.directories"
    )
    if not directory_layers:
        raise ValueError("adapter manifest requires directory layer mappings")
    filename_overrides = _string_mapping(
        layers.get("filename_overrides", {}), "layers.filename_overrides"
    )
    _validate_layers(directory_layers, filename_overrides)

    include_extensions = _string_tuple(
        files.get("include_extensions", ()), "files.include_extensions"
    )
    if not include_extensions:
        raise ValueError("adapter manifest requires include extensions")
    unsupported_extensions = set(include_extensions) - SUPPORTED_EXTENSIONS
    if unsupported_extensions:
        raise ValueError(
            "unsupported include extensions: "
            f"{', '.join(sorted(unsupported_extensions))}"
        )

    ignore_paths = _string_tuple(files.get("ignore_paths", ()), "files.ignore_paths")
    required_files = _string_tuple(
        detection.get("required_files", ()), "detection.required_files"
    )
    acceptance_suite_id = str(acceptance.get("suite_id") or "")
    if acceptance_suite_id not in SUPPORTED_ACCEPTANCE_SUITES:
        raise ValueError(f"unsupported acceptance suite: {acceptance_suite_id}")

    for relative_path in (*required_files, *entries.values()):
        _resolve_safe_path(root, relative_path)
    for required_file in required_files:
        if not _resolve_safe_path(root, required_file).is_file():
            raise ValueError(f"required adapter file not found: {required_file}")

    return KnowledgeAdapterManifest(
        adapter_id=adapter_id,
        source_format=source_format,
        origin="external",
        directory_layers=directory_layers,
        filename_overrides=filename_overrides,
        include_extensions=include_extensions,
        ignore_paths=ignore_paths,
        required_files=required_files,
        entries=entries,
        acceptance_suite_id=acceptance_suite_id,
    )


def _mapping(
    value: dict[str, Any], key: str, *, required: bool = True
) -> dict[str, Any]:
    nested = value.get(key)
    if nested is None and not required:
        return {}
    if not isinstance(nested, dict):
        raise ValueError(f"adapter manifest {key} must be a mapping")
    return nested


def _required_string(value: dict[str, Any], key: str, section: str) -> str:
    result = value.get(key)
    if not isinstance(result, str) or not result.strip():
        raise ValueError(f"adapter manifest {section}.{key} is required")
    return result.strip()


def _string_mapping(value: Any, field: str) -> dict[str, str]:
    if not isinstance(value, dict):
        raise ValueError(f"adapter manifest {field} must be a mapping")
    result = {}
    for key, nested in value.items():
        if not isinstance(key, str) or not isinstance(nested, str):
            raise ValueError(f"adapter manifest {field} must contain strings")
        result[key.strip()] = nested.strip()
    return result


def _string_tuple(value: Any, field: str) -> tuple[str, ...]:
    if value is None:
        return ()
    if not isinstance(value, list | tuple):
        raise ValueError(f"adapter manifest {field} must be a list")
    if not all(isinstance(item, str) and item.strip() for item in value):
        raise ValueError(f"adapter manifest {field} must contain strings")
    return tuple(item.strip() for item in value)


def _validate_layers(
    directory_layers: dict[str, str], filename_overrides: dict[str, str]
) -> None:
    unsupported = (
        set(directory_layers.values()) | set(filename_overrides.values())
    ) - SUPPORTED_LAYERS
    if unsupported:
        raise ValueError(
            f"unsupported canonical layers: {', '.join(sorted(unsupported))}"
        )


def _resolve_safe_path(root: Path, relative_path: str) -> Path:
    candidate = (root / relative_path).resolve()
    if not candidate.is_relative_to(root):
        raise ValueError(f"adapter path escapes knowledge root: {relative_path}")
    return candidate
