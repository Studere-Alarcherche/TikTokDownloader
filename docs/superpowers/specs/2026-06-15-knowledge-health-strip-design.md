# Knowledge Health Strip Design

## Goal

Make the current knowledge adapter, active index, candidate state, and heldout
answer acceptance visible in the commerce-one workbench without displacing the
high-frequency diagnosis workflow.

## Chosen Layout

Use a compact validation strip directly below the page header and above the
structured diagnosis input.

The strip shows five fields:

1. adapter id;
2. manifest origin;
3. active document count;
4. candidate document count;
5. heldout case result count.

The strip also exposes one overall state:

- all checks passed;
- acceptance failed;
- connection failed;
- not connected.

The five individual heldout case names do not appear in the top strip. They
remain part of the engineering acceptance suite and can later appear in a
dedicated audit view.

## Visual Direction

Preserve the existing Industrial workbench language:

- warm black `#0B0C0A` and black panels;
- IBM Plex Mono / JetBrains Mono;
- 1 px structural borders;
- green `#00E676` only for healthy states;
- red `#FF3B30` only for failed states;
- no shadows, gradients, decorative cards, pills, or fabricated telemetry.

The signature move is a single horizontal system-validation band. Each metric
occupies a fixed grid cell so labels and tabular values remain immediately
scannable.

## Data Source

The page must not infer health from document count alone.

Read the latest `knowledge_index_runs` row associated with the current
knowledge root. The view model contains:

- `adapter_id`;
- `manifest_origin`;
- `source_format`;
- `status`;
- `document_count`;
- `active_count`;
- `candidate_count`;
- `acceptance_passed`;
- `acceptance_passed_count`;
- `acceptance_total_count`;
- `error_message`;
- `source_root`.

`acceptance_total_count` comes from
`DEFAULT_ANSWER_ACCEPTANCE_CASES`. A successful strict run reports `5 / 5`.

## Sync Behavior

The home page currently performs a non-strict knowledge sync. For manifests
that declare an acceptance suite, the configured knowledge root must use strict
acceptance:

```python
sync_local_knowledge(conn, root, require_acceptance=True)
```

This ensures the visible health state matches the actual promotion gate. A
failed candidate remains rejected and the previous active index remains
available.

Manifests with an empty acceptance suite, including the built-in legacy
Markdown adapter, continue to use normal sync. Their strip shows adapter,
origin, and index counts, while the heldout field displays `未配置`.

The page remains usable when strict sync fails. It renders:

- connection or acceptance failure;
- the error message;
- the existing active and candidate counts;
- no stale “all checks passed” state.

## Rendering

Desktop layout:

```text
knowledge status | adapter | origin | active | candidate | heldout
```

Mobile layout below 760 px:

- status spans the full width;
- remaining fields form a two-column grid;
- long adapter ids wrap inside their own cell;
- the page must not gain horizontal overflow.

The existing one-line knowledge status is replaced rather than duplicated.

## Accessibility And Content

- Use real text labels, not icons or Unicode status substitutes.
- Healthy and failed states must be communicated by text as well as color.
- Labels remain short and literal: `ADAPTER`, `来源`, `ACTIVE`, `CANDIDATE`,
  `保留案例`.
- Error text can wrap and must not obscure adjacent cells.

## Testing

Required automated checks:

1. A successful strict sync renders adapter id, manifest origin, active count,
   candidate count, and `5 / 5`.
2. A failed strict sync renders failure state and does not render “全部验收通过”.
3. An unconfigured app renders “未连接”.
4. Existing legacy Markdown knowledge roots remain visible without an answer
   acceptance count.
5. The latest run query distinguishes active and rejected runs.

Required browser checks:

- desktop viewport displays one compact strip above the diagnosis form;
- 390 px viewport has no horizontal page overflow;
- console contains no errors;
- existing diagnosis submission remains usable.

## Non-Goals

- No expandable case detail panel.
- No automatic retry button.
- No new navigation section.
- No historical run chart.
- No acceptance score or percentage.
- No changes to retrieval, diagnosis rules, or knowledge source files.
