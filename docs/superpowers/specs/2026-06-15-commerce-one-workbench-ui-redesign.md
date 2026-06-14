# Commerce-One Workbench UI Redesign

## Goal

Turn the current server-rendered page into a Chinese-first operating workbench
for frequent Pinduoduo diagnosis.

The redesign must improve readability, task priority, and long-session comfort
without changing diagnosis fields, route behavior, knowledge synchronization,
decision rules, review ledgers, or stored payloads.

## Product Position

Commerce-one is not a generic BI dashboard and not a chat interface.

Its primary workflow is:

```text
record operating signals
-> receive a direct judgment
-> execute one main action
-> avoid prohibited actions
-> review the result later
```

Knowledge health, evidence sources, and rule governance support that workflow.
They must remain inspectable without competing with the primary task.

## Design References

The redesign combines selected principles rather than copying one product:

- Feishu Base: quiet Chinese product typography, compact controls, restrained
  separators, and business-system density;
- Shopify Admin: one obvious primary task and responsive layout based on task
  complexity;
- Hex: answers grounded in visible shared context and inspectable sources;
- Metabase AI: show the answer first, then expose definitions and evidence;
- Linear: efficient scanning and subdued secondary information;
- Sensors Analytics: clear operational hierarchy and drill-down separation.

The visual implementation remains specific to commerce-one. It must not become
a generic template, chart dashboard, or collection of decorative cards.

## Visual Direction

Use a Chinese-first operational surface:

- page background: cool light gray;
- main working surfaces: white;
- primary text: near-black neutral;
- secondary text: cool gray;
- success and executable state: one restrained green;
- risk and prohibited state: red;
- focus state: a clear blue outline may be used only for keyboard and form
  focus;
- borders: sparse neutral separators;
- shadows: none, except an optional subtle elevation for a sticky control
  surface if required by usability;
- corner radius: 4 px throughout;
- no gradients, glass effects, oversized marketing headings, decorative
  illustrations, or pill-shaped text containers.

The distinctive move is a vertically ordered decision rail:

```text
current judgment
main action
prohibited actions
review window
```

This rail must be visually understandable before the user reads supporting
evidence.

## Typography

### Interface Font

Chinese interface text uses the local system stack:

```css
-apple-system,
BlinkMacSystemFont,
"PingFang SC",
"Hiragino Sans GB",
"Microsoft YaHei",
"Noto Sans CJK SC",
sans-serif
```

The implementation must not download an external font. The current target is a
local Mac, and the system already provides suitable Chinese screen fonts.

### Monospace Font

Monospace is restricted to:

- rule identifiers;
- adapter identifiers;
- document counts and operational metrics;
- source paths;
- frozen technical payload values.

Use:

```css
"SFMono-Regular", Menlo, Consolas, monospace
```

Long Chinese paragraphs, labels, buttons, judgment text, evidence, and actions
must not use a monospace font.

### Type Scale

Use four main levels:

| Role | Size / line height | Weight |
|---|---:|---:|
| Page title | 24 / 32 px | 600 |
| Judgment and section title | 16 / 24 px | 600 |
| Body, labels, controls | 14 / 22 px | 400 or 500 |
| Secondary metadata | 12 / 18 px | 400 |

No visible Chinese interface text may be smaller than 12 px.

Letter spacing remains `0`. Chinese headings must not use artificial uppercase
tracking or decorative spacing.

## Page Architecture

Desktop order:

1. compact page header;
2. knowledge health summary;
3. structured quick diagnosis;
4. latest decision card and earlier decision cards;
5. governance area.

The diagnosis and latest decision must remain visible before governance
reports.

### Header

The header contains:

- product name: `commerce-one`;
- page name: `经营判断工作台`;
- decision card count as quiet metadata.

The count must not look like a primary button.

### Knowledge Health

Replace the current six-cell table appearance with one compact status surface.

Primary line:

```text
知识库可用 · 829 active · 保留案例 5 / 5
```

Secondary details:

- adapter;
- manifest origin;
- candidate count;
- source root.

Healthy, rejected, failed, legacy, and disconnected states must remain
distinguishable through text, not color alone.

Technical details may wrap or move to a disclosure element on narrow screens.

### Structured Diagnosis

The diagnosis form is the primary workspace.

Desktop:

- identity fields form one compact row;
- six metric trends use stable segmented controls;
- context fields form a second grouped area;
- evidence availability uses checkboxes;
- the submit action is right aligned and visually primary.

Mobile:

- fields collapse to one column;
- trend controls remain four equal stable segments;
- the submit action becomes full width;
- no text or control may cause horizontal page overflow.

The redesign must preserve every form field name, value, default, method, and
action URL.

### Decision Card

The latest decision card receives stronger visual priority than historical
cards.

Its visible order is:

1. judgment;
2. one main action;
3. prohibited actions;
4. review window;
5. evidence;
6. gaps;
7. judgment context and source ledger;
8. review form and prior review.

Judgment and action use normal Chinese sans typography. Rule ID, match reasons,
knowledge IDs, and source paths use restrained technical styling.

The current six equal columns are removed. Equal columns incorrectly imply that
all sections have the same operational importance.

Evidence and source material remain fully available but may use collapsible
native disclosure sections where this reduces initial visual load.

### Governance Area

The following modules move below decision cards:

- revision candidates;
- knowledge source review;
- rule effect review.

They appear under one `治理与复盘` area. Each module is collapsed by default
when it has no urgent content.

A revision candidate with an unresolved status may remain expanded. This is a
presentation rule only and must not change governance data.

Tables remain usable for genuinely tabular reports. Empty reports use one
compact empty row rather than a full bordered panel.

## Spacing And Layout

Use a 4 px base spacing grid.

Core spacing values:

- 4 px: inline micro gap;
- 8 px: control and metadata gap;
- 12 px: compact group padding;
- 16 px: normal group padding;
- 24 px: section separation;
- 32 px: major workflow separation.

Desktop content width is capped near 1280 px. Long judgment text uses a readable
line length instead of stretching across the full viewport.

Borders indicate actual structure:

- outer working surface;
- section boundary;
- table row or column boundary where comparison requires it.

Do not border every label, paragraph, and metadata block.

## Controls And States

- Input height: 36 px minimum.
- Primary submit control: filled green with dark readable text.
- Secondary commands: neutral border or text treatment.
- All controls require visible hover, active, focus-visible, and disabled
  states.
- Active feedback may translate by 1 px; no decorative animation is needed.
- Checkboxes retain familiar checkbox behavior.
- Segmented controls retain equal dimensions across all states.
- Error and failed states use readable inline text.
- Empty states state what is absent without marketing copy.

## Accessibility

- Body text contrast must meet WCAG AA.
- Focus-visible outlines must remain obvious.
- Color never carries state alone.
- Existing labels and semantic form associations remain intact.
- Native `details` and `summary` should be preferred for disclosure behavior.
- The page must remain usable with keyboard navigation.
- Reduced-motion users receive a static interface.

## Responsive Requirements

Validate at:

- 1440 x 900;
- 1280 x 720;
- 768 x 1024;
- 390 x 844.

At 390 px:

- document scroll width equals viewport width;
- segmented controls do not resize when selected;
- adapter IDs and paths wrap without clipping;
- buttons do not wrap their labels;
- judgment and action sections appear before evidence and governance.

## Implementation Boundaries

This pass may:

- change HTML wrappers and ordering inside the page renderer;
- add native disclosure sections;
- replace CSS tokens and layout rules;
- add small rendering helpers;
- add rendering tests for hierarchy and accessibility labels.

This pass must not:

- change database schema;
- change diagnosis rules or guard behavior;
- change form field names or submitted values;
- change route paths;
- change knowledge synchronization or acceptance behavior;
- add a frontend framework or external font dependency;
- add charts without a real decision need;
- modify local knowledge source files.

## Verification

Automated checks must verify:

1. all existing commerce-one tests still pass;
2. the diagnosis form retains its field contract;
3. page source renders diagnosis before governance;
4. decision cards render judgment and action before evidence and source
   details;
5. knowledge health states remain present;
6. Chinese interface typography and monospace utility classes are separated;
7. governance disclosure sections remain accessible.

Browser checks must verify:

- desktop visual hierarchy;
- 390 px and 768 px layouts without horizontal overflow;
- successful diagnosis submission;
- decision card review submission remains usable;
- keyboard focus is visible;
- console contains no errors.

## Success Criteria

The redesign succeeds when a user can answer these questions within one glance:

1. Is the knowledge system currently usable?
2. Where do I enter the current operating situation?
3. What does the system think is happening?
4. What is the one action to take now?
5. What must I avoid?
6. When and how do I review the result?

Governance and source details must remain available without obstructing those
six answers.
