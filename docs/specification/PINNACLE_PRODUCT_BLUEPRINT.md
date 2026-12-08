# LaPioché | Pinnacle product blueprint

8 December 2026. Owner direction: high aesthetics, automation and simplicity take precedence over feature quantity; addition, merger, restructuring and removal are ordinary design options. Road-following paths instead of straight scenario lines are a flagship target. This is the expanded design direction; D244 adopted its granular scoring separately. No approval of specific material deletions, framework, routing engine, new acquisition or autonomous material writes. [Research](../research/20_PINNACLE_PRODUCT_AND_ROUTING_RESEARCH_2026-12-08.md) | [Requirements](SOFTWARE_REQUIREMENTS.md) | [Live state](../../CONTINUATION_STATE.json).

## Product contract
Premium local-first national distribution command centre: what is happening, what needs attention, what action next. System prepares routine work, operator handles material decisions. One app, authentic invented company, private data, genuine login, stable records, custody conservation, eligibility, CSRF, idempotency, audit, truthful simulation and R0. Avoid full ERP. No GPS, legal road suitability, measured fuel or fabricated savings.

## Design
Historical discovery snapshot: HTML at the reviewed baseline had 36 tables, 22 forms and 33 disclosure elements (not simultaneously visible); these counts are not a current inventory. CI37 verified bounded functionality; owner questions aesthetics and clock interaction. Precision Intelligence working concept: original dark navy/porcelain surfaces, signal blue/teal, restrained amber/red with labels/shapes, semantic tokens, consistent icons, refined typography, tabular numbers, subtle depth, keyboard/focus, reduced motion. Explore premium dark map-led and accessible light alternatives on identical data. No new font or asset rights inferred. Target full-height map rather than dashboard chrome; selected objects and actionable exceptions dominate.

The six-workspace layout below is a proposal, not the approved five-area D243 baseline or a claim of implemented navigation. The demonstration-first narrative can be delivered within the retained five areas and contextual inbox; preserve route keys and accessible alternatives.

| Workspace | Purpose |
| --- | --- |
| Command centre | National map, compact status, playback, contextual object drawer and timeline |
| Dispatch | Automatically prepared draft, service/cost tradeoffs, unserved impact, approval and departures |
| Operations inbox | Deduplicated prioritised exceptions, reasons, recommendations and resolution history |
| Network & assets | Connected fleet, personnel, facility, customer, product and stock profiles |
| Intelligence | Service, costs, utilisation, region, inventory, recovery and scoped export |
| Settings | Policies, scenario, permissions, audit, connectivity and backup |

Global search/command palette, contextual actions, remembered selection/back navigation, keyboard/list parity. One main action per context. Tables retained where they support bulk comparison/audit/export.

## Feature rationalisation
| Existing surface | Proposal | Guard |
| --- | --- | --- |
| Independent overview/directory/fleet routes | Merge profiles and search | Preserve IDs, permissions, records and counts |
| Single-/two-stop forms | Unified state-driven journey inspector | Preserve stop outcomes, custody, handover and history |
| Manual tick and refresh | Playback, next event, controlled refresh | One committed clock, pause and fallback |
| Repeated selectors and IDs | Context selection, detail keys | Exact identity, audit and accessible lists |
| Manual planning | Automatic draft, advanced overrides | Independent validation, unserved evidence, explicit publish |
| Raw forms/tables | Focused drawers/dialogs | Preserve needed workflows and export parity |
| Legacy demo ledger | Candidate normal-UI retirement | Preserve historical data; map original requirements before permanent removal |
| Diagnostics/disclosures | Secondary settings/context | Never hide stale, unavailable or estimated states |
| Exception summaries | Actionable inbox | Version, deduplication, lifecycle and audit |
| Straight routes | Road geometry for supported routes | Honest unavailable/legacy schematic, no fabricated roads |
| New features | Autopilot, profiles, search, timeline, insights | Evidence of incremental utility before implementation |

E1 maps all original 106 IDs to retain/merge/replace/retire-proposed/defer-proposed, with replacement workflow, acceptance, dependency, data impact and specific decision. No original clause or data removed here. Routine refinement needs no repeated consent; material scope change explicitly decided.

## Automation
Manual mode remains possible. Assisted mode proposed default: derive read-only draft from versioned demand/resources/routes, debounce/cancel stale computations, show reasons and limits; revalidate before commit and invalidate stale approval. Autopilot proposed under separately approved bounded policy, beginning with reversible/read-only refresh, exception derivation, draft preparation and user-started simulated playback. Material publication, custody acceptance, transfers, reassignment, incident clearance, restore, permission/policy changes retain explicit authorised commands unless narrowly approved later. Audit actor, policy, input version, outcome; stop on access loss, conflict, unknown or uncertain write; no replay, parallel clocks or paid AI.

## Road geometry and simulation
Retain MapLibre and reviewed basemap. Proposed route adapter returns directed geometry, distance/duration, data/profile/version, snapping, availability/restriction uncertainty. Matrix, optimiser and execution use consistent versions. Retain route snapshots subject to licence and legacy committed data. Render selected route, completed/remaining segments, direction/waypoints, incident emphasis, clustering, optional follow camera and reduced motion. Interpolate cumulative path distance at committed fraction; animation never commits state. Multi-stop leg ordering, pause/resume and authorised versioned reroute preserve custody. Unknown route/restrictions block affected road plan; explicitly labelled schematic fallback only. Truck-aware estimates not real-road assurance. Valhalla evaluation candidate, not adopted. [Geospatial directive](GEOSPATIAL_AND_R0_DIRECTIVE.md). Present scenario day/time, play/pause/speed, next event and intelligent pause; no automatic delivery acceptance.

## Architecture and migration
Retain ASP.NET Core/.NET, SQLite operational SQL, EF Identity, validated domain commands and managed optimiser. Consider React/TypeScript/Vite or justified simpler component system after exact dependency/security/licence/R0 review. One canonical checkout and same-origin runtime, no separate delivery app. Design primitives and read-only prototypes first; integrate vertical workflows via existing APIs; parity gates for auth, commands, custody, legacy data, audit, offline and performance before retiring legacy surfaces. Non-destructive rollback, no database reset. No new runtime, graph, service or material schema without specific admission. Batch synthetic regression and real render review before owner acceptance.

## Excellence measurement reference (D244 adopted)
| Package | Weight within excellence | Demonstrable exit |
| --- | ---: | --- |
| E1 Definition | 10% | 106-ID disposition map, task baseline, approved scope/architecture boundaries |
| E2 Visual system | 12% | Tokens, components, representative renders, contrast/focus/motion and agreed direction |
| E3 Frontend foundation | 12% | Integrated shell, navigation and API/auth/error parity, build and regression |
| E4 Map/simulation | 18% | Road geometry, committed path motion, multi-stop/recovery, unavailable states and physical routing proof |
| E5 Automation/dispatch | 18% | Automatic draft, validated approval, exception inbox, freshness/restart/idempotency and no unauthorised writes |
| E6 Network/assets | 10% | Connected profiles, less duplicate navigation, custody/permissions/export parity |
| E7 Intelligence | 10% | Outcome-oriented charts, valid grain, comparisons, drill-through and unknown handling |
| E8 Integrated excellence | 10% | Measured simplicity, accessibility, performance, owner visual review, two rehearsals |

Weights sum to 100. Credit incremental demonstrated exits only; no double credit. Original P0 18/20 historical, P1–P6 16/23 = 69.5652% derived aggregate, not an official prior consolidated metric. Proposed consolidated score = 0.60 × original accepted fraction + 0.40 × excellence accepted fraction = 41.7391% at E=0. Historical illustrative 41.7% before D244; adopted granular measurement and bridge in [scorecard](../PROJECT_STATUS_CURRENT.md#d244-uniform-accountability-v10). No new material scope or provider admission. Preserve phase scores/release separately.

## Measures and acceptance
Measure task count, elapsed time, errors and manual entries on identical synthetic scenarios (inspect journey, prepare/publish, resolve incident, inspect demand, export). Proposed common actions ≤3 deliberate interactions where safe, ≥50% fewer routine manual entries relative to measured baseline, full-height map/no page horizontal overflow at 1024×600 and 1366×768, WCAG 2.2 AA target, clear error/empty/loading/stale states, realistic task completion without coaching. Retain original performance/scale and integrity tests; no claim of conformance until verified. Live state and [macro execution plan](../continuation/MACRO_EXECUTION_V2.md) determine task and handoff; this blueprint is the design contract, not an execution queue. Preserve existing committed records and consumed operations. Complete mapped rationalisation and routing admission investigation before material changes or acquisition. Apply [scope evolution and acceptance rules](../continuation/PROTOCOL.md#acceptance-and-scope-evolution). Blueprint remains design direction; D244 adopts measurement only, not material design choices.

## E1 definition checkpoint

[106-ID disposition, static and measured layout baseline, matched task protocol and admission recommendations](PINNACLE_E1_DEFINITION.md). All original allocation and criteria retained. Recommend five areas with contextual inbox and existing-shell-first vertical slice; six areas, material routing acquisition, new framework and unattended material writes not approved. Runtime interaction baseline and E1 exit remain open. See D244 scorecard for granular acceptance; whole E1 exit remains open.
