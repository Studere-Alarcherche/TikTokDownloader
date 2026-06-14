# Knowledge Adapter Manifest Design

## Goal

Allow commerce-one to absorb future knowledge-base directory and format changes
through an explicit adapter manifest without changing retrieval, judgment, or
promotion code.

## Decision

Use a hybrid manifest strategy:

1. If the knowledge root contains `commerce-one-adapter.yaml`, load and validate
   it.
2. Otherwise, use the built-in manifest for the detected source format.
3. Keep the current legacy Markdown and AI judgment YAML formats working without
   requiring immediate changes to the source knowledge base.

## Responsibility Boundary

The adapter manifest is an engineering parsing contract. It declares:

- manifest schema version;
- adapter id and source format;
- format detection markers;
- directory-to-layer mappings;
- special filename-to-layer overrides;
- included file extensions;
- ignored paths;
- canonical business entry files;
- answer acceptance suite id.

It does not contain:

- operating judgments;
- diagnosis rules;
- action guards;
- routing logic;
- source evidence;
- Decision Card wording.

Those remain in `database-core.yaml`, router, pack, guard, skill, output, and
evidence files.

## Manifest Shape

```yaml
schema_version: 1
adapter:
  id: pdd-ai-judgment-yaml-v1
  source_format: ai_judgment_yaml_v1

detection:
  required_files:
    - 00_core/database-core.yaml

files:
  include_extensions:
    - .yaml
  ignore_paths:
    - 00_source

layers:
  directories:
    00_core: core
    01_router: router
    02_concepts: concept
    03_rules: rule
    04_skills: skill
    05_output: output
    06_packs: pack
  filename_overrides:
    action-guards.yaml: guard
    rule-index.yaml: rule
    metric-index.yaml: metric

entries:
  business_core: 00_core/database-core.yaml
  ai_entry: 00_core/ai-entry.yaml
  output_contract: 05_output/diagnostic-card.yaml

acceptance:
  suite_id: default_answer_acceptance_v1
```

## Loading Flow

```text
resolve knowledge root
  -> if commerce-one-adapter.yaml exists:
       parse external manifest
       validate manifest contract
       verify detection markers
     else:
       detect known source format
       load built-in manifest
  -> extract canonical documents through manifest mappings
  -> validate canonical documents
  -> insert candidate index
  -> run structural acceptance
  -> run declared answer acceptance suite
  -> promote or reject
```

## Validation

An external manifest is rejected when:

- `schema_version` is unsupported;
- adapter id or source format is missing;
- directory layer mappings are empty;
- a mapped layer is unsupported;
- a required detection file is missing;
- an include extension is unsupported;
- the declared acceptance suite is unknown;
- a declared canonical entry path escapes the knowledge root.

Manifest failure occurs before candidate documents are inserted, so the active
index remains untouched.

## Built-In Compatibility

commerce-one ships built-in manifests for:

- `ai_judgment_yaml_v1`;
- `legacy_markdown_v1`.

The built-in AI judgment manifest mirrors the current directory and filename
mappings. The built-in legacy Markdown manifest mirrors the existing
methodology, SOP, skill, stable logic, and temporal rule directories.

Existing callers continue to use:

```python
sync_local_knowledge(conn, knowledge_root)
```

No new required argument is introduced.

## Data And Audit

`knowledge_index_runs.source_format` continues to store the source format.

The run ledger also records the resolved adapter id and manifest origin:

- `external`;
- `built_in`.

This makes each active index reproducible and explains which parsing contract
created it.

## Testing

Required tests:

1. Existing AI judgment knowledge root uses the built-in manifest.
2. Existing legacy Markdown knowledge root uses the built-in manifest.
3. An external manifest can map a renamed directory to an existing canonical
   layer.
4. Invalid external manifests fail before replacing active documents.
5. Unknown acceptance suites are rejected.
6. Real `AI经营判断核心` still produces 829 active documents and passes strict
   acceptance.

## Non-Goals

- No plugin discovery system.
- No arbitrary Python code in manifests.
- No automatic schema inference from unknown folders.
- No source knowledge rewriting.
- No automatic adapter generation.
- No change to retrieval scoring or Decision Card behavior.
