# Context-to-Artifact vNext Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Re-center commerce-one around an open-input Context-to-Artifact OS while preserving the existing local knowledge index, Judgment Layer, Decision Card, review, and governance assets.

**Architecture:** Keep the current `src/commerce_one/knowledge`, `src/commerce_one/judgment`, SQLite, and FastAPI workbench as downstream assets. Add a contract-first front half: immutable raw intake, Material Cards, Context Packets, canonical artifacts, confirmation gates, and Case Units. The web UI remains a thin interaction shell; canonical JSON/YAML is the source for any HTML, PPT, or OpenDesign rendering.

**Tech Stack:** Python 3.12, SQLite, FastAPI, Pydantic-style dataclasses or typed stdlib models, pytest, existing `commerce_one` modules, optional OpenDesign MCP as a rendering layer only after its local daemon is healthy.

---

## Current Baseline

- Tests: `uv run pytest tests/commerce_one -q` passes with `129 passed`.
- Database: `data/commerce-one.sqlite3` exists.
- Knowledge index: `knowledge_documents` has 829 active local knowledge units from `AI经营判断核心`.
- Existing reusable modules:
  - `src/commerce_one/knowledge/`
  - `src/commerce_one/judgment/`
  - `src/commerce_one/importers/`
  - `src/commerce_one/validation/`
  - `src/commerce_one/core/db.py`
  - `src/commerce_one/web/app.py`
- Existing unrelated legacy modules must not become part of vNext:
  - `src/application/`
  - `src/encrypt/`
  - `src/downloader/`
  - `src/interface/`
  - `src/link/`
  - `src/storage/`

## OpenDesign Status

OpenDesign is configured in `/Users/apple/.codex/config.toml`:

```toml
[mcp_servers.open_design]
type = "stdio"
command = "/Users/apple/.codex/bin/open-design-mcp"
startup_timeout_sec = 30
```

The MCP server is installed but not currently healthy. The wrapper script requires a live Open Design desktop runtime and daemon URL. Current evidence:

- `runtime/desktop-root.json` points to a stale AppTranslocation path from 2026-06-09.
- `logs/daemon/latest.log` is empty.
- No Open Design daemon process is running.

Required user-side recovery before using it:

1. Start `/Applications/Open Design.app`.
2. Open a real Open Design project.
3. Return to Codex and retry listing `open_design` resources/tools.

Until then, vNext must not depend on OpenDesign for core logic.

## Reuse / Rebuild Map

### Reuse As-Is

- Local knowledge sync, adapter manifest, active/candidate slots.
- Knowledge retrieval and routing.
- Decision Card output contract: judgment, evidence, gaps, action, forbidden, review, basis.
- Rule guard and combination diagnosis.
- Review ledgers and governance reports.
- SQLite bootstrap pattern in `initialize_schema`.
- FastAPI local workbench as a rendering shell.

### Wrap And Reposition

- Current quick diagnosis form becomes one possible Context Packet input path, not the whole product.
- Current Decision Card becomes one canonical artifact type, not the only output.
- Current governance sections become review/promotion views for confirmed artifacts and cases.

### Rebuild

- Open material intake.
- Material Card contract.
- Context Packet contract.
- Canonical Artifact registry.
- Confirmation gate.
- Case Unit archive.
- File governance around immutable raw assets and source references.

## File Structure Target

```text
src/commerce_one/
  intake/
    material_card.py
    raw_registry.py
    recognizers.py
  context_packets/
    builder.py
    routing.py
  artifacts/
    canonical.py
    decision_card_adapter.py
  archive/
    confirmation.py
    case_unit.py
  governance/
    file_policy.py

tests/commerce_one/
  test_material_card.py
  test_context_packet.py
  test_canonical_artifact.py
  test_case_unit_archive.py
  test_file_governance.py

docs/commerce-one/
  CONTEXT_TO_ARTIFACT_VNEXT.md
```

Do not create a new top-level app or giant frontend.

## Contract Summary

### Material Card

One card per raw input item. It identifies the input without mutating it.

Required fields:

- `material_id`
- `source_ref`
- `source_path`
- `source_sha256`
- `mime`
- `material_type`
- `modality`
- `extractors_used`
- `entities_guess`
- `confidence`
- `needs_followup`

### Context Packet

One packet per user task. It compiles selected Material Cards, the refined problem, evidence, gaps, routing, governance, and trace.

Required fields:

- `packet_id`
- `question_type`
- `target_entity`
- `refined_problem`
- `materials`
- `evidence_summary`
- `missing_evidence`
- `routing`
- `governance`
- `trace.source_refs`

### Canonical Artifact

The durable JSON/YAML artifact before any HTML, PPT, or OpenDesign rendering.

Required fields:

- `artifact_id`
- `artifact_type`
- `packet_id`
- `status`
- `payload`
- `source_refs`
- `created_at`

### Case Unit

Confirmed judgment experience. This is where your operating lessons, failure points, and outcome labels are compressed.

Required fields:

- `case_id`
- `artifact_id`
- `packet_id`
- `problem`
- `facts`
- `decision`
- `action_taken`
- `outcome_label`
- `lesson`
- `source_refs`
- `confirmation`

### File Governance

- Raw files are immutable.
- Every artifact must have `source_refs`.
- Unconfirmed outputs stay out of `knowledge/`.
- Canonical JSON/YAML comes before HTML/PPT.
- Codex may only write inside task-specific allowed paths.

---

## Task 1: Freeze vNext Project Contract

**Goal:** Create the human-readable vNext spec that binds the current project to the Context-to-Artifact contracts.

**Allowed Paths:**

- `docs/commerce-one/CONTEXT_TO_ARTIFACT_VNEXT.md`
- `docs/commerce-one/PROJECT.md`
- `docs/commerce-one/STATUS.md`

**Forbidden Paths:**

- `/Users/apple/Documents/Proustian/content/Operations/拼多多运营/AI经营判断核心/**`
- `src/**`
- `data/**`
- `knowledge/**`

**Expected Outputs:**

- A concise design doc stating the new architecture, reuse/rebuild map, contracts, V0 scope, and no-build list.

**Acceptance Criteria:**

- Mentions all five contracts: Material Card, Context Packet, Canonical Artifact, Case Unit, File Governance.
- States that the frontend is only an interaction shell.
- States that existing 829-unit knowledge index is reused, not replaced.
- States that unconfirmed outputs must not enter formal knowledge.

**Rollback Plan:**

- Revert only the edited docs.
- No database or source changes are involved.

- [ ] **Step 1: Add the vNext design doc**

Create `docs/commerce-one/CONTEXT_TO_ARTIFACT_VNEXT.md` with these sections:

```markdown
# Context-to-Artifact vNext

## Final Vision

做一个本地运行的极简经营总控台，前端只给出“现在该做什么”，后台连接数据、知识、计算、采集、回看和验收系统。

## Direction Change

The current Judgment Desk remains valuable, but it becomes a downstream artifact renderer and governance cockpit. The new center is the contract chain:

Raw Material -> Material Card -> Context Packet -> Canonical Artifact -> Confirmation -> Case Unit -> Knowledge Candidate

## Reuse

- Existing local knowledge sync and active/candidate index.
- Existing Decision Card and rule guard.
- Existing review and governance ledgers.
- Existing FastAPI page as a thin shell.

## Rebuild

- Open input intake.
- Material Card compiler.
- Context Packet builder.
- Canonical artifact registry.
- Confirmation and Case Unit archive.

## Hard Rules

- Raw files are immutable.
- Every artifact must carry source_refs.
- Canonical JSON/YAML comes before HTML, PPT, or OpenDesign rendering.
- Unconfirmed outputs do not enter knowledge.
- No platform automation, scraping, login bypass, or captcha bypass in V0.
```

- [ ] **Step 2: Run no-code verification**

Run:

```bash
uv run pytest tests/commerce_one -q
```

Expected:

```text
129 passed
```

- [ ] **Step 3: Commit**

```bash
git add docs/commerce-one/CONTEXT_TO_ARTIFACT_VNEXT.md docs/commerce-one/PROJECT.md docs/commerce-one/STATUS.md
git commit -m "Document context-to-artifact vNext"
```

---

## Task 2: Add File Governance Guard

**Goal:** Add deterministic safeguards for raw immutability and source reference requirements before building intake.

**Allowed Paths:**

- `src/commerce_one/governance/file_policy.py`
- `src/commerce_one/governance/__init__.py`
- `tests/commerce_one/test_file_governance.py`
- `src/commerce_one/core/db.py`

**Forbidden Paths:**

- `data/**` except temporary test directories.
- `/Users/apple/Documents/Proustian/**`
- `src/application/**`
- `src/encrypt/**`
- `src/downloader/**`

**Expected Outputs:**

- `ensure_raw_path_is_append_only(path: Path) -> None`
- `require_source_refs(source_refs: list[str]) -> None`
- SQLite tables for canonical artifact metadata can be added only additively.

**Acceptance Criteria:**

- Empty `source_refs` raises `ValueError`.
- Missing raw file raises `ValueError`.
- Existing raw path overwrite attempt raises `ValueError`.
- Existing tests still pass.

**Rollback Plan:**

- Remove new governance module and tests.
- Revert only additive DB schema changes.

- [ ] **Step 1: Write failing tests**

Create `tests/commerce_one/test_file_governance.py`:

```python
from pathlib import Path

import pytest

from commerce_one.governance.file_policy import (
    ensure_new_raw_asset_path,
    require_source_refs,
)


def test_require_source_refs_rejects_empty_list():
    with pytest.raises(ValueError, match="source_refs required"):
        require_source_refs([])


def test_require_source_refs_accepts_non_empty_list():
    require_source_refs(["raw:MAT-001"])


def test_ensure_new_raw_asset_path_rejects_existing_file(tmp_path: Path):
    raw_file = tmp_path / "raw.csv"
    raw_file.write_text("a,b\n1,2\n", encoding="utf-8")

    with pytest.raises(ValueError, match="raw asset already exists"):
        ensure_new_raw_asset_path(raw_file)
```

- [ ] **Step 2: Run failing test**

```bash
uv run pytest tests/commerce_one/test_file_governance.py -q
```

Expected:

```text
ModuleNotFoundError
```

- [ ] **Step 3: Implement minimal module**

Create `src/commerce_one/governance/__init__.py` and `src/commerce_one/governance/file_policy.py`:

```python
from pathlib import Path


def require_source_refs(source_refs: list[str]) -> None:
    if not source_refs:
        raise ValueError("source_refs required")


def ensure_new_raw_asset_path(path: Path) -> None:
    if path.exists():
        raise ValueError(f"raw asset already exists: {path}")
```

- [ ] **Step 4: Verify**

```bash
uv run pytest tests/commerce_one/test_file_governance.py tests/commerce_one -q
```

Expected:

```text
130 passed
```

- [ ] **Step 5: Commit**

```bash
git add src/commerce_one/governance tests/commerce_one/test_file_governance.py
git commit -m "Add file governance guard"
```

---

## Task 3: Build Material Card Compiler

**Goal:** Compile raw files or ad-hoc text into Material Cards without modifying raw content.

**Allowed Paths:**

- `src/commerce_one/intake/material_card.py`
- `src/commerce_one/intake/__init__.py`
- `tests/commerce_one/test_material_card.py`

**Forbidden Paths:**

- `knowledge/**`
- `/Users/apple/Documents/Proustian/**`
- `src/commerce_one/knowledge/**`
- `src/commerce_one/judgment/**`

**Expected Outputs:**

- `MaterialCard`
- `compile_material_card(path: Path, material_id: str) -> MaterialCard`
- `compile_text_material(text: str, material_id: str) -> MaterialCard`

**Acceptance Criteria:**

- Computes SHA-256 for file inputs.
- Infers basic material types: screenshot, spreadsheet, rich_doc, pdf_report, ad_hoc_question, unknown.
- Every card includes a `source_ref`.

**Rollback Plan:**

- Delete `src/commerce_one/intake/` and its tests.
- No DB changes.

---

## Task 4: Build Context Packet Builder

**Goal:** Convert Material Cards plus the user question into a bounded Context Packet.

**Allowed Paths:**

- `src/commerce_one/context_packets/builder.py`
- `src/commerce_one/context_packets/__init__.py`
- `tests/commerce_one/test_context_packet.py`

**Forbidden Paths:**

- `src/commerce_one/web/app.py`
- `src/commerce_one/knowledge/**`
- `data/**`

**Expected Outputs:**

- `ContextPacket`
- `build_context_packet(question: str, material_cards: list[MaterialCard]) -> ContextPacket`

**Acceptance Criteria:**

- Context Packet contains `trace.source_refs`.
- Vague questions are classified as `diagnosis` or `action_judgment` using conservative rules.
- Missing evidence is explicit.

**Rollback Plan:**

- Delete `src/commerce_one/context_packets/` and tests.

---

## Task 5: Adapt Decision Card As Canonical Artifact

**Goal:** Wrap the existing Decision Card into the new Canonical Artifact contract without rewriting judgment logic.

**Allowed Paths:**

- `src/commerce_one/artifacts/canonical.py`
- `src/commerce_one/artifacts/decision_card_adapter.py`
- `src/commerce_one/artifacts/__init__.py`
- `tests/commerce_one/test_canonical_artifact.py`

**Forbidden Paths:**

- `src/commerce_one/judgment/rule_guard.py`
- `src/commerce_one/judgment/combination_rules.py`
- `src/commerce_one/knowledge/**`

**Expected Outputs:**

- `CanonicalArtifact`
- `decision_card_to_artifact(card_payload: dict, packet_id: str, source_refs: list[str])`

**Acceptance Criteria:**

- Empty `source_refs` is rejected.
- Artifact status starts as `draft`.
- Existing Decision Card output fields are preserved.

**Rollback Plan:**

- Delete `src/commerce_one/artifacts/` and tests.

---

## Task 6: Add Confirmation And Case Unit Archive

**Goal:** Store confirmed operating lessons as Case Units, separate from formal knowledge.

**Allowed Paths:**

- `src/commerce_one/archive/confirmation.py`
- `src/commerce_one/archive/case_unit.py`
- `src/commerce_one/archive/__init__.py`
- `src/commerce_one/core/db.py`
- `tests/commerce_one/test_case_unit_archive.py`

**Forbidden Paths:**

- `src/commerce_one/knowledge/**`
- `/Users/apple/Documents/Proustian/**`
- Any formal `knowledge/` directory.

**Expected Outputs:**

- Additive SQLite table `case_units`.
- Case Unit creation requires user confirmation.
- Unconfirmed artifacts cannot be archived as cases.

**Acceptance Criteria:**

- Confirmed artifact produces a Case Unit with `source_refs`.
- Unconfirmed artifact raises `ValueError`.
- Case Unit does not write to `knowledge_documents`.

**Rollback Plan:**

- Revert additive DB migration and archive files.
- Leave existing Decision Cards untouched.

---

## Task 7: Add Thin Web Shell For Context-to-Artifact

**Goal:** Expose the new flow without turning the UI into a giant app.

**Allowed Paths:**

- `src/commerce_one/web/app.py`
- `tests/commerce_one/test_web_app.py`

**Forbidden Paths:**

- `src/commerce_one/knowledge/**`
- `src/commerce_one/judgment/rule_guard.py`
- `src/commerce_one/judgment/combination_rules.py`
- Any new frontend framework.

**Expected Outputs:**

- A small section in the existing page:
  - material intake preview
  - refined problem
  - canonical artifact status
  - confirm/reject action

**Acceptance Criteria:**

- Existing quick diagnosis still works.
- Page states that HTML is a projection, not the fact source.
- No horizontal overflow at 390 px.
- Browser console has no errors.

**Rollback Plan:**

- Revert only `src/commerce_one/web/app.py` and its focused tests.

---

## Task 8: Recheck OpenDesign MCP And Add Renderer Stub Only If Healthy

**Goal:** Use OpenDesign as renderer only, not as judgment logic, and only after MCP handshake succeeds.

**Allowed Paths:**

- `docs/commerce-one/OPEN_DESIGN.md`
- `src/commerce_one/artifacts/open_design_renderer.py`
- `tests/commerce_one/test_open_design_renderer.py`

**Forbidden Paths:**

- Any core judgment or knowledge file.
- Raw business data directories.
- OpenDesign project files unless explicitly requested.

**Expected Outputs:**

- A renderer adapter that accepts canonical JSON.
- If OpenDesign is unavailable, the adapter reports `renderer_unavailable` without failing core flow.

**Acceptance Criteria:**

- `open_design` MCP resource listing succeeds before any renderer task is implemented.
- Renderer never reads raw files directly.
- Renderer has a test fallback when MCP is unavailable.

**Rollback Plan:**

- Delete OpenDesign renderer files.
- Core Context-to-Artifact flow remains usable.

## V0 Must Not Build

- No platform automation.
- No scraping.
- No login bypass.
- No captcha bypass.
- No giant all-in-one frontend.
- No automatic marketplace action.
- No auto-promotion into formal knowledge.
- No cloud default.
- No OpenDesign dependency for judgment logic.
- No direct raw file ingestion by the renderer.

## Execution Recommendation

Start with Task 1 and Task 2. Do not start UI work until Task 3 through Task 6 define the canonical path.
