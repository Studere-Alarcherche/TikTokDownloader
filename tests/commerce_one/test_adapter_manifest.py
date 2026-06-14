import pytest

from commerce_one.knowledge.adapter_manifest import resolve_adapter_manifest


def test_resolve_manifest_uses_builtin_ai_judgment_adapter(tmp_path):
    core_dir = tmp_path / "00_core"
    core_dir.mkdir()
    (core_dir / "database-core.yaml").write_text("---\n", encoding="utf-8")

    manifest = resolve_adapter_manifest(tmp_path)

    assert manifest.adapter_id == "pdd-ai-judgment-yaml-v1"
    assert manifest.source_format == "ai_judgment_yaml_v1"
    assert manifest.origin == "built_in"
    assert manifest.directory_layers["01_router"] == "router"
    assert manifest.filename_overrides["action-guards.yaml"] == "guard"
    assert manifest.acceptance_suite_id == "default_answer_acceptance_v1"


def test_resolve_manifest_uses_builtin_legacy_markdown_adapter(tmp_path):
    (tmp_path / "06-底层逻辑与SOP").mkdir()

    manifest = resolve_adapter_manifest(tmp_path)

    assert manifest.adapter_id == "pdd-legacy-markdown-v1"
    assert manifest.source_format == "legacy_markdown_v1"
    assert manifest.origin == "built_in"
    assert manifest.directory_layers["06-底层逻辑与SOP"] == "sop"
    assert manifest.include_extensions == (".md",)


def test_external_manifest_maps_renamed_directory(tmp_path):
    routes_dir = tmp_path / "routes_v2"
    routes_dir.mkdir()
    (routes_dir / "router.yaml").write_text("---\nrouters: []\n", encoding="utf-8")
    (tmp_path / "commerce-one-adapter.yaml").write_text(
        """---
schema_version: 1
adapter:
  id: pdd-ai-judgment-yaml-v2
  source_format: ai_judgment_yaml_v2
detection:
  required_files:
  - routes_v2/router.yaml
files:
  include_extensions:
  - .yaml
  ignore_paths: []
layers:
  directories:
    routes_v2: router
  filename_overrides: {}
entries:
  business_core: routes_v2/router.yaml
acceptance:
  suite_id: default_answer_acceptance_v1
""",
        encoding="utf-8",
    )

    manifest = resolve_adapter_manifest(tmp_path)

    assert manifest.adapter_id == "pdd-ai-judgment-yaml-v2"
    assert manifest.source_format == "ai_judgment_yaml_v2"
    assert manifest.origin == "external"
    assert manifest.directory_layers == {"routes_v2": "router"}
    assert manifest.entries["business_core"] == "routes_v2/router.yaml"


def test_external_manifest_rejects_unknown_acceptance_suite(tmp_path):
    (tmp_path / "routes_v2").mkdir()
    (tmp_path / "routes_v2" / "router.yaml").write_text("---\n", encoding="utf-8")
    (tmp_path / "commerce-one-adapter.yaml").write_text(
        """---
schema_version: 1
adapter:
  id: custom
  source_format: custom_yaml
detection:
  required_files:
  - routes_v2/router.yaml
files:
  include_extensions: [.yaml]
layers:
  directories:
    routes_v2: router
acceptance:
  suite_id: unknown_suite
""",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="unsupported acceptance suite"):
        resolve_adapter_manifest(tmp_path)


def test_external_manifest_rejects_entry_path_escape(tmp_path):
    (tmp_path / "routes_v2").mkdir()
    (tmp_path / "routes_v2" / "router.yaml").write_text("---\n", encoding="utf-8")
    (tmp_path / "commerce-one-adapter.yaml").write_text(
        """---
schema_version: 1
adapter:
  id: custom
  source_format: custom_yaml
detection:
  required_files:
  - routes_v2/router.yaml
files:
  include_extensions: [.yaml]
layers:
  directories:
    routes_v2: router
entries:
  business_core: ../outside.yaml
acceptance:
  suite_id: default_answer_acceptance_v1
""",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="escapes knowledge root"):
        resolve_adapter_manifest(tmp_path)
