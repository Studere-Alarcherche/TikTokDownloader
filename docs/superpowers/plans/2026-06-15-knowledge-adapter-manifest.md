# Knowledge Adapter Manifest Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add validated external and built-in knowledge adapter manifests without changing the public sync API.

**Architecture:** Create a focused `adapter_manifest.py` module that owns manifest models, built-in defaults, external YAML parsing, validation, and path safety. Refactor `local_library.py` to extract documents through the resolved manifest and record adapter audit metadata in `knowledge_index_runs`.

**Tech Stack:** Python 3.12, SQLite, PyYAML, pytest, existing commerce-one knowledge pipeline.

---

### Task 1: Manifest Resolution Contract

**Files:**
- Create: `src/commerce_one/knowledge/adapter_manifest.py`
- Create: `tests/commerce_one/test_adapter_manifest.py`

- [ ] **Step 1: Write failing built-in resolution tests**

```python
def test_resolve_manifest_uses_builtin_ai_judgment_adapter(tmp_path):
    (tmp_path / "00_core").mkdir()
    (tmp_path / "00_core" / "database-core.yaml").write_text("---\n")

    manifest = resolve_adapter_manifest(tmp_path)

    assert manifest.adapter_id == "pdd-ai-judgment-yaml-v1"
    assert manifest.origin == "built_in"
    assert manifest.directory_layers["01_router"] == "router"
```

- [ ] **Step 2: Run the test and verify missing module failure**

Run:

```bash
uv run pytest tests/commerce_one/test_adapter_manifest.py -q
```

Expected: collection fails because `adapter_manifest` does not exist.

- [ ] **Step 3: Implement immutable manifest models and built-in manifests**

Provide:

```python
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
```

Implement `resolve_adapter_manifest(root)` with built-in
`ai_judgment_yaml_v1` and `legacy_markdown_v1` definitions.

- [ ] **Step 4: Run focused tests**

Run:

```bash
uv run pytest tests/commerce_one/test_adapter_manifest.py -q
```

Expected: built-in manifest tests pass.

### Task 2: External Manifest Validation

**Files:**
- Modify: `src/commerce_one/knowledge/adapter_manifest.py`
- Modify: `tests/commerce_one/test_adapter_manifest.py`

- [ ] **Step 1: Write failing external mapping and validation tests**

Cover:

```python
def test_external_manifest_maps_renamed_directory(tmp_path):
    # commerce-one-adapter.yaml maps routes_v2 -> router
    ...

def test_external_manifest_rejects_unknown_acceptance_suite(tmp_path):
    ...

def test_external_manifest_rejects_entry_path_escape(tmp_path):
    ...
```

- [ ] **Step 2: Run tests and verify expected failures**

Run:

```bash
uv run pytest tests/commerce_one/test_adapter_manifest.py -q
```

Expected: external manifest tests fail because parsing and validation are absent.

- [ ] **Step 3: Implement safe external YAML parsing**

Validate:

- schema version `1`;
- adapter id and source format;
- non-empty directory mappings;
- supported canonical layers;
- supported extensions `.yaml`, `.yml`, `.md`;
- required files exist;
- entry paths stay under the root;
- acceptance suite is `default_answer_acceptance_v1` or empty.

- [ ] **Step 4: Run focused tests**

Run:

```bash
uv run pytest tests/commerce_one/test_adapter_manifest.py -q
```

Expected: all manifest resolution and validation tests pass.

### Task 3: Manifest-Driven Extraction And Audit

**Files:**
- Modify: `src/commerce_one/core/db.py`
- Modify: `src/commerce_one/knowledge/local_library.py`
- Modify: `tests/commerce_one/test_local_knowledge.py`

- [ ] **Step 1: Write failing integration tests**

Add tests proving:

- a renamed external YAML directory maps to `router`;
- sync result exposes `adapter_id` and `manifest_origin`;
- `knowledge_index_runs` records both fields;
- invalid manifest leaves current active documents untouched.

- [ ] **Step 2: Run integration tests and verify failures**

Run:

```bash
uv run pytest tests/commerce_one/test_local_knowledge.py -q
```

Expected: failures for missing adapter fields and hard-coded directory mapping.

- [ ] **Step 3: Add run-ledger migration**

Add non-null columns with legacy defaults:

```sql
adapter_id text not null default 'legacy',
manifest_origin text not null default 'built_in'
```

Use an additive `alter table` migration for existing databases.

- [ ] **Step 4: Refactor extraction to consume the manifest**

`sync_local_knowledge` resolves the manifest before document extraction.

YAML extraction uses:

- `directory_layers`;
- `filename_overrides`;
- `include_extensions`;
- `ignore_paths`.

Legacy Markdown extraction uses manifest directory mappings instead of
`INDEXED_LAYERS`.

- [ ] **Step 5: Run integration tests**

Run:

```bash
uv run pytest tests/commerce_one/test_adapter_manifest.py tests/commerce_one/test_local_knowledge.py -q
```

Expected: all focused tests pass.

### Task 4: Real Knowledge Verification And Project Ledger

**Files:**
- Modify: `docs/commerce-one/STATUS.md`
- Modify: `docs/commerce-one-progress.md`

- [ ] **Step 1: Run real strict sync**

Run strict acceptance against:

```text
/Users/apple/Documents/Proustian/content/Operations/拼多多运营/AI经营判断核心
```

Expected:

- adapter id `pdd-ai-judgment-yaml-v1`;
- manifest origin `built_in`;
- 829 active;
- 0 candidate;
- no acceptance errors.

- [ ] **Step 2: Run full verification**

```bash
uvx ruff format --check src/commerce_one tests/commerce_one
uvx ruff check src/commerce_one tests/commerce_one
uv run pytest tests/commerce_one -q
git diff --check
```

- [ ] **Step 3: Update status and progress**

Record node 39 completion, actual test count, real adapter resolution, and the
next node.

- [ ] **Step 4: Commit only node 39 files**

```bash
git add \
  docs/commerce-one/STATUS.md \
  docs/commerce-one-progress.md \
  docs/superpowers/plans/2026-06-15-knowledge-adapter-manifest.md \
  src/commerce_one/core/db.py \
  src/commerce_one/knowledge/adapter_manifest.py \
  src/commerce_one/knowledge/local_library.py \
  tests/commerce_one/test_adapter_manifest.py \
  tests/commerce_one/test_local_knowledge.py
git commit -m "Add knowledge adapter manifest"
```
