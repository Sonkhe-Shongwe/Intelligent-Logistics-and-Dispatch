# D243 | Map-first product experience

Current presentation and workflow specification, not an acceptance ledger. [Product vision](../company/PRODUCT_VISION.md) | [Decisions](../DECISIONS.md) | [Requirements](SOFTWARE_REQUIREMENTS.md) | [Phase pathway](PHASE_WORKFLOW.md). All 106 original requirements, acceptance clauses, 58 BASE/13 BOUNDED/21 DEFER FR allocation and 14 NFRs remain.

## Information architecture

| Area | Purpose | Supporting capabilities |
| --- | --- | --- |
| Control tower | Understand national operations and exceptions | Map, contextual site/journey selection, simulation clock, summary |
| Planning | Turn demand into valid dispatch | Reservations, strategy comparison, allocation, explicit approval, manual override |
| Resources | Manage delivery inputs | Fleet, workforce, facilities, customers, products and custody |
| Analytics | Explain outcomes | Service, cost, efficiency, recovery and exports |
| Settings | Maintain the workspace | Audit, connectivity, backup, disclosure |

All original 12 routes remain available. Primary navigation is not a list of backend tables. Context should carry safely across related workflows; no stale confirmation or automatic command may apply to a different assignment.

## Control tower contract

- After local sign-in show the national map, compact meaningful KPIs, source/freshness status and clear simulation labels. Distinct facility/customer/journey markers, accessible keyboard/list selection and explicit unknown positions.
- Select a site or active journey to inspect relevant committed facts. Movement comes from the existing simulation, not fabricated roads or GPS. Scenario connections remain labelled; actual road routing unavailable.
- Clock near map, with existing validated commands. Hidden page, navigation, access loss or uncertain response stops foreground pacing. No parallel clock or bypass.
- Local renderer may open automatically; online basemap remains explicit user action under D241. Coordinate/schematic/list fallback retained.
- Progressive disclosure, purposeful defaults, bounded tables, searchable selection, meaningful loading/empty/error states. Do not conceal unserved demand or eligibility problems. Precision-inspired styling, contrast, focus, responsive layout and reduced motion; final visual approval remains owner review.

## Integrated operator flow

Authenticate -> inspect map and exceptions -> review eligible demand/horizon -> compare baseline and improved candidates, consolidation alternatives, service/cost/assumptions and unserved cases -> explicitly approve validated publication -> start and monitor committed simulated journeys -> recover incident/repair/handover -> reconcile accepted/returned/outstanding stock -> inspect consistent BI and verify recovery. No guarantee of global optimality or road suitability. Manual overrides remain accessible, never bypass hard validation, permissions, versions or custody. Arrival is not acceptance.

## Refinement packages

| Package | Work | Evidence required |
| --- | --- | --- |
| R1 | Central map, five primary areas, context inspector, shared clock and initial naming | Default map, selection, committed movement, logout and all retained routes/regression |
| R2 | Intelligent dispatch and contextual journey actions | Demand-to-comparison-to-explicit-approval-to-monitored journey, independent validation, unserved and manual fallback |
| R3 | Resources, custody, analytics and identity | Stable IDs, natural names, usable filters/details, consistent stock/KPIs; review role/model/product changes separately |
| R4 | Consolidated acceptance | Latest-source database reopen, actual map/provider or degraded state, physical offline/reconnect, backup/isolated restore, workload, rights, actual visuals and two rehearsals |

R1–R3 and slices 33–50 are as-built evidence. [CI37](../continuation/BROWSER_CI_37_RESULT.json) passed with ten actual synthetic renders. Historical source chronology and failed attempts preserved at [immutable pre-audit version](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/blob/4ebb3ddda91e4149a2354a8a25aa96ef357aa127/docs/specification/MAP_FIRST_EXPERIENCE.md). R4 was renewed; D246 A1/A2 later produced partial observations. Remaining physical and human acceptance is paused until end-stage under the D246 follow-up. [Owner observations](../continuation/P6_R4_OWNER_OBSERVATIONS_2026-12-07.md).

## Invariants

One existing local application, private DB, framework authentication/permissions/CSRF, transaction rules, stable IDs and history. 450/150 scale and 143 optional visual slots retained. No material schema, population, eligibility, fleet category or role changes without review. No new provider, paid service, account, image generation, licence grant, deployment or release. D185/D238–D243 and strict R0 remain.

## Product quality review

Owner follow-up on 7 December 2026: the functioning application still feels overly complicated; aesthetics may be obscuring rational product critique. This is a product-maturity requirement within D243, not a new P-series exit or owner approval of exact styling. Source and hosted correctness do not demonstrate product quality. Preserve existing workflows and explicit approvals.

| Surface | Design target | Review evidence |
| --- | --- | --- |
| Global shell | Consistent brand, type, colour, spacing, controls and stable navigation. One dominant task per workspace; restrained secondary information. | Actual screenshots at the owner viewport and a narrower desktop viewport; readable hierarchy, no horizontal page overflow, keyboard/focus review. |
| Control tower | Map dominates; status, clock and selected journey actions nearby. Relevant metrics, status-consistent markers, clear degraded map and opt-in provider. | Default, selected moving/paused, missing position, local overlay and provider unavailable states; selection and refresh retain committed context. |
| Planning | Clear demand, compare, review, approve, publish and departures stages. Readable names with stable keys, essential unserved/eligibility facts, estimates and explicit confirmation. | Guided preview and publication on a suitable new demo case only if needed; retained server checks and no stale approvals. |
| Journey | Contextual actions based on current stage, meaningful progress/custody, recovery and next milestone; no irrelevant forms crowding main view. | Selected moving, paused, arrival, repair/handover and reconciled closure states; exact ID carried, no implicit mutation. |
| Resources | Search, filter and inspect meaningful records; administration and history progressively disclosed. | Counts, empty/filter results, unchanged workspace totals/choices and stable identities. |
| Analytics | Outcome-led service, custody, cost and recovery views; clear scope and provenance, accessible charts and export parity. | Compare known scenario totals, unknown/empty states and CSV keys; no invented measured savings. |
| Settings | Diagnostics, audit, connectivity and backup accessible but visually secondary. | Actual offline/reconnect and isolated restore, no reset or security bypass. |


## Current evolution

[Pinnacle blueprint](PINNACLE_PRODUCT_BLUEPRINT.md) proposes new information architecture, feature rationalisation, local automation and road-following geometry. This document owns the approved five-area D243 presentation baseline and dated as-built evidence, not a restriction on proposed future UX. Road-following geometry remains a target, not an available engine. No specific material scope or dependency approval inferred. Live state and scorecard own current status.

## As-built refinement checkpoint

[Migration checkpoint](../continuation/PINNACLE_MIGRATION_CHECKPOINT_2026-12-08.md) records the verified D243 vertical slice: map and clock, contextual inbox, assisted draft, departure/recovery review, explicit quantity assistance and scoped analytics. CI46 preserves prior thresholds; positive cost/recovery paths, human/physical and live-routing acceptance remain held. Five primary areas and original obligations retained.

CI47 subsequently verifies positive cost/recovery paths with unchanged cohort/server facts; [receipt](../continuation/BROWSER_CI_47_RESULT.json). No fresh visual inspection, physical or live-routing claim. D244 accountability is governed by the [scorecard](../PROJECT_STATUS_CURRENT.md).

Slice 58 source rationalises Resources navigation and exact reference-to-screening links without changing route keys, permissions or data. [Engineering checkpoint](../engineering/PINNACLE_RESOURCE_WORKFLOW_SLICE_58.md); runtime pending.

CI48 verifies slice 58, including direct Resources navigation and exact existing operational inspection without mutation; actual resources/tower renders reviewed. [Receipt](../continuation/BROWSER_CI_48_RESULT.json). Human and final visual review remain held.

Slice 59 source unifies shared visual primitives for the operational shell; [design package](../engineering/PINNACLE_DESIGN_PRIMITIVES_SLICE_59.md). Runtime/visual review pending; no new aesthetic acceptance.

CI50 accepted E2-02 shared primitives; [slice 60](../engineering/PINNACLE_WORKSPACE_COHERENCE_SLICE_60.md) aligns Settings header and navigation affordance; fresh evidence pending.

CI51 bounded workspace coherence verified; wide workbench images reviewed; narrow actual workbench review remains. [Receipt](../continuation/BROWSER_CI_51_RESULT.json) and [macro plan](../continuation/MACRO_EXECUTION_V2.md). No full aesthetic/physical acceptance.

[MX-01 integrated package](../engineering/MX_01_UNIFIED_OPERATIONAL_EXPERIENCE.md): narrow responsive refinements, explicit active journey selection continuity and expanded verification. No new runtime acceptance yet.


## Demonstration-first refinement direction

The default workspace should communicate what is happening, what needs attention and the next valid action at a glance. Keep tables for comparison, reconciliation, audit and bulk review; expose through purposeful drill-down, not default clutter. A demonstration should flow from national tower to selected journey, planning comparison, explicit approval, committed movement, incident response and outcome analytics without hunting across independent forms. Preserve truthful estimates and schematic labels while routing is held. Use original lightweight consistent iconography, stable focus and text labels, refined spacing and semantic state, no expensive decorative effects or redundant fetches. Measure actual screenshot hierarchy and scripted task transitions in isolated synthetic CI; do not treat scripted timing as human evidence. First source slice adds original decorative navigation symbols to existing links (including settings disclosure); no label/route/permission changes. [CI81](../continuation/BROWSER_CI_81_RESULT.json) verifies decorative icons and selected journey keyboard navigation; four actual captures inspected. [CI82](../continuation/BROWSER_CI_82_RESULT.json) verifies first-view planning and contextual location emphasis, trusted location drill and read-only parity; four actual tower images reviewed; retain general planning access without competing primary emphasis. No full visual or accessibility acceptance. No owner review until end-stage.

Narrow/zoom refinement: [CI84](../continuation/BROWSER_CI_84_RESULT.json) establishes genuine 200% page zoom and reveals a tall default navigation block. Keep the five areas, all twelve links and access-state disclosure; at narrow viewport use an accessible, explicitly toggled navigation menu, closed on route selection and reopened by keyboard return. Desktop navigation remains unchanged. [CI86](../continuation/BROWSER_CI_86_RESULT.json) PASS, all 30 close predicates, both native zoom captures reviewed with visible heading and operational content. Escape-to-disclosure focus and continuous read-only keyboard tour source ready.
