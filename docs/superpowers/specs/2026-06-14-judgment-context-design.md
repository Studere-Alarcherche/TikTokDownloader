# Judgment Context Design

## Goal

Turn local knowledge retrieval results into an auditable judgment context before they are rendered in a Decision Card.

This node makes the system's advantage clearer: the workbench is not another generic data analysis app. It uses the user's local operations knowledge base to constrain and explain judgments.

## Current Problem

Decision Cards currently store local knowledge as a flat `basis` list. That proves which documents were retrieved, but it does not show how the retrieved knowledge shaped the answer.

The user needs the workbench to answer first and then show the judgment support:

- Which topics were activated.
- Which stable principles matter.
- Which action boundaries are active.
- Which evidence gaps still block strong action.
- Which sources support the context.
- Whether any retrieved material is temporal and should be treated cautiously.

## Product Boundary

This node adds a deterministic compression layer. It does not call an LLM and does not rewrite the user's knowledge documents.

The context is derived only from:

- `RetrievedKnowledge.layer`
- `RetrievedKnowledge.topic`
- `RetrievedKnowledge.title`
- `RetrievedKnowledge.status`
- `RetrievedKnowledge.snippet`
- `RetrievedKnowledge.source_path`
- `RetrievedKnowledge.matched_terms`
- `RetrievedKnowledge.is_temporal`

## Output Shape

`judgment_context` is stored inside each Decision Card payload:

- `topics`: unique routed knowledge topics.
- `principles`: stable SOP / Skill / stable logic references that can support judgment.
- `forbidden_boundaries`: deterministic caution lines extracted from retrieved snippets and temporal flags.
- `evidence_gaps`: missing evidence signals inferred from matched terms and snippets.
- `source_refs`: compact source ledger for audit.
- `temporal_warnings`: temporal-rule warnings when retrieved documents are time-sensitive.

## Web Shape

The Decision Card keeps the answer-first order:

1. 判断
2. 证据
3. 缺口
4. 动作
5. 禁止
6. 回看
7. 判断上下文 / 依据

The basis section becomes more useful:

- Show judgment context first.
- Show source ledger after it.
- Keep real source paths available.

## Non-goals

- No automatic rule mutation.
- No generated rule drafts.
- No broad document summarization.
- No new external AI dependency.
- No BI scoring or success-rate ranking.

## Acceptance

- A new module builds judgment context from retrieved knowledge.
- Decision Card payload includes `judgment_context`.
- Existing flat `basis` source ledger remains available for audit.
- Web page renders topics, principles, boundaries, evidence gaps, source refs, and temporal warnings.
- Existing diagnosis behavior and rule selection stay unchanged.
- Full commerce-one tests pass.
