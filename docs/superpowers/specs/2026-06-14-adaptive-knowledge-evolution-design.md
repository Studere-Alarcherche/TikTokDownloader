# Adaptive Knowledge Evolution Design

## Goal

Make commerce-one accept an evolving local operations knowledge base without
silently reading stale data or allowing uncontrolled self-modification.

## Design Principles

The evolution loop follows the useful constraints from Microsoft SkillOpt:

1. learn from observed usage and review trajectories;
2. propose bounded changes instead of rewriting the whole system;
3. evaluate candidates against fixed acceptance cases;
4. adopt only a strictly better candidate;
5. preserve rejected changes and support rollback;
6. add no extra model calls to the normal judgment path.

For commerce-one, the optimized artifact is broader than one prompt. It can be
a knowledge adapter, compression rule, router entry, guard candidate, or Skill
candidate. Business rules and source documents still require explicit adoption.

## Architecture

```text
Knowledge source
  -> format detector
  -> versioned adapter
  -> structural extractor
  -> compressed canonical documents
  -> validation gate
  -> active SQLite index
  -> retrieval and Judgment Context
```

### Format Detector

Recognize supported contracts:

- `legacy_markdown_v1`
- `ai_judgment_yaml_v1`

An unknown or empty structure raises an explicit error. It must not preserve an
old index while presenting the source as connected.

### Versioned Adapters

Each adapter converts its source format to the same canonical knowledge
document contract:

- stable document ID
- layer
- title
- topic
- status
- compressed searchable body
- source path
- content hash
- source modification time

Adding a future format means adding one adapter and contract tests, not changing
retrieval or Decision Card code.

### Structural Extraction And Compression

YAML is parsed structurally. Top-level entity collections such as routers,
guards, concepts, metrics, rules, skills, and packs become separate canonical
documents where possible.

Compression keeps decision-bearing fields:

- IDs and names
- triggers and scenarios
- concepts and metrics
- required evidence
- guards and forbidden behavior
- actions and output requirements
- source anchors

It removes formatting noise and repeated key scaffolding. Compression is
deterministic, reviewable, and does not invent summaries.

### Validation Gate

Before replacing the active index:

- at least one canonical document must be produced;
- every document must have an ID, layer, title, body, and source path;
- IDs and source identities must be unique;
- required acceptance queries must retrieve router, guard, pack, and skill
  material;
- an invalid candidate leaves the previous active index untouched and reports
  the failure.

The initial implementation performs these checks synchronously. Candidate index
tables and scored held-out promotion are a later node.

## Evolution Loop

New factors enter through a staged loop:

```text
new source or variable
  -> detect
  -> extract
  -> compress
  -> compare with existing concepts
  -> propose add/delete/replace
  -> run acceptance cases
  -> human review when business behavior changes
  -> adopt or reject
```

The system may automatically rebuild a read-only index when source structure is
compatible. It may not automatically change operational conclusions, guards,
retrieval weights, or source files.

## Current Migration

The active source moved from:

`content/Operations/拼多多运营/知识库`

to:

`content/Operations/拼多多运营/AI经营判断核心`

The new source contains a YAML-first router, concept, guard, skill, pack, and
output contract. The external archive remains an evidence backtrace layer and
is not indexed into the default judgment context.

## Verification

- legacy Markdown adapter remains green;
- YAML adapter extracts canonical entities;
- stale rows are removed only after a valid candidate is built;
- unknown/empty formats fail explicitly;
- real local source produces router, guard, skill, and pack layers;
- acceptance queries retrieve the expected layers;
- Web status exposes active format, source path, document count, and sync time.
