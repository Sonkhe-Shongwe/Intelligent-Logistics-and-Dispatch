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

R1 source: [slice 30](../engineering/P6_MAP_FIRST_REFINEMENT_SLICE_30.md). R2 source: [slice 31](../engineering/P6_INTELLIGENT_DISPATCH_SLICE_31.md), [bounded hosted PASS](../continuation/BROWSER_CI_26_RESULT.json). R3 source: [slice 32](../engineering/P6_RESOURCES_ANALYTICS_SLICE_32.md), [bounded hosted PASS](../continuation/BROWSER_CI_27_RESULT.json). R1–R4 are refinement packages, not new P-series phases or additional acceptance points. [Live state](../../CONTINUATION_STATE.json) owns next work; [scorecard](../PROJECT_STATUS_CURRENT.md) owns earned acceptance. Prior [owner walkthrough](../continuation/P6_OWNER_WALKTHROUGH_OBSERVATIONS.md) is historical. R4 [consolidated handoff](../continuation/P6_LOCAL_HANDOFF_AND_RELEASE_READINESS.md) paused after owner-local publication, departure and tick 15; preserve committed state. Further product polish [slice 33](../engineering/P6_PRODUCT_EXPERIENCE_SLICE_33.md) within D243, then a renewed integrated handoff. Physical/visual/release evidence pending.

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

Implementation order after slice 33: [CI28 bounded PASS](../continuation/BROWSER_CI_28_RESULT.json) reconciled; refine planning and journey workflows as a coherent batch; refine resources and decision-led analytics; run proportionate integrated functional/visual review (actual renders only); consolidate owner rebuild and resume R4 from actual preserved state. Exact aesthetics remain reviewable. Do not demand repeated owner critiques for minor changes. No guarantee of subjective perfection, no new provider, assets, costs, population, schema or role authority.

[Slice 34](../engineering/P6_PRODUCT_EXPERIENCE_SLICE_34.md) implements task-led dispatch comparison and contextual journey action presentation; source verification only, no new acceptance.

[Slice 35](../engineering/P6_PRODUCT_EXPERIENCE_SLICE_35.md) integrates resource inspection and outcome-led BI; existing administration, custody, export and stable keys retained. [CI30 bounded PASS](../continuation/BROWSER_CI_30_RESULT.json) verifies integrated slice 34/35 assertions after correction of CI29. Actual visual entry now active under the consolidated owner handoff; actual render/physical evidence remains pending.

### Development-first follow-up (7 December 2026)

Owner directs multiple product improvement cycles before consolidated review. Prioritise the actual map-first viewport, a compact workspace header, coherent clock/status language, purposeful planning and journey interaction, usable resources and informative analytics. Use the existing synthetic browser harness to navigate, measure actual viewport layout and capture bounded authenticated fictional screenshots for developer review; no private owner screenshots or repeated owner rebuilds during routine refinement. Screenshot evidence is not subjective owner approval. [Slice 36](../engineering/P6_PRODUCT_EXPERIENCE_SLICE_36.md) starts the composition/status and automated visual-evidence improvement; additional product packages precede the next integrated test.

[Slice 37](../engineering/P6_PRODUCT_EXPERIENCE_SLICE_37.md) develops focused planning and single/multi journey action desks, with secondary records retained and automated scope/focus/capture checks. Verification pending.

[Slice 38](../engineering/P6_PRODUCT_EXPERIENCE_SLICE_38.md) adds focused resource/analytics workbenches, direct inspection and automated visual evidence relay. The combined slices 36–38 are ready for one integrated hosted verification batch; actual render and acceptance pending.

[CI31 actual render review](../continuation/BROWSER_CI_31_RESULT.json): 1366×600 passed map-first layout; 1024×600 missed the 52% map-top limit by 5px. Correct compact desktop spacing, capture both views before unchanged gate. Actual synthetic screenshot relay verified for first capture; remaining views not reached. No owner review.

[CI32 actual screenshot review](../continuation/BROWSER_CI_32_RESULT.json) verified all six captures and integrated tests. [Slice 39](../engineering/P6_PRODUCT_EXPERIENCE_SLICE_39.md) responds to the repeated workspace chrome and below-fold task controls. Preserve warning visibility, authorised data and all confirmation gates; further refinement and fresh automated evidence required.

[Slice 40](../engineering/P6_PRODUCT_EXPERIENCE_SLICE_40.md) adds mathematical local coordinate reference and persistent map key, raises primary operations actions and adds committed custody and exact journey board inspection. No new map provider or road claims. Integrated evidence pending.

[Slice 41](../engineering/P6_PRODUCT_EXPERIENCE_SLICE_41.md) analytical storytelling with comparable magnitude, exact origin scope and explicit evidence coverage. Combined slices 39–41 ready for integrated hosted verification; actual renders pending.

[CI33 actual visual review](../continuation/BROWSER_CI_33_RESULT.json) confirms functional pass and improved task visibility. [Slice 42](../engineering/P6_PRODUCT_EXPERIENCE_SLICE_42.md) prioritises actual record and chart visibility, retaining all safeguards. Further automated evidence pending.

[Slice 43](../engineering/P6_PRODUCT_EXPERIENCE_SLICE_43.md) adds actionable exception context, comparable preview evidence and committed movement, with bounded expanded synthetic visual coverage. Actual verification pending.

[Slice 44](../engineering/P6_PRODUCT_EXPERIENCE_SLICE_44.md) refines exception review with exact overdue order table and export scope, preserving the KPI cohort and read-only navigation. CI34 transport unresolved; no new request or verification claim.

[CI34 actual visual review](../continuation/BROWSER_CI_34_RESULT.json) confirms bounded functional pass and improved record/chart visibility. [Slice 45](../engineering/P6_PRODUCT_EXPERIENCE_SLICE_45.md) places decision evidence first, retains exact allocation keys with readable identities, keeps navigation available on scroll and corrects fulfilment composition. Runtime pending.

[Slice 46](../engineering/P6_PRODUCT_EXPERIENCE_SLICE_46.md) adds committed departure context, virtual milestones and exact action review with fresh confirmation after input edits. Compact decision footer preserves explicit event authority; runtime pending.

[Slice 47](../engineering/P6_PRODUCT_EXPERIENCE_SLICE_47.md) integrates selected map location demand with exact origin cohort/customer record drill, preserving KPI and export grain. Runtime pending.

[CI35 actual visual review](../continuation/BROWSER_CI_35_RESULT.json) verifies slices 44–46 within hosted scope. [Slice 48](../engineering/P6_PRODUCT_EXPERIENCE_SLICE_48.md) prioritises selected map context and provides focused allocation review with accessible detailed comparison evidence. Runtime pending.

[Slice 49](../engineering/P6_PRODUCT_EXPERIENCE_SLICE_49.md) reduces journey decision depth, retains authorised location selection on successful refresh and strengthens exact customer records/export verification. Runtime pending.

[CI36 actual visual review](../continuation/BROWSER_CI_36_RESULT.json) confirms slices 47–49 within hosted scope, nine of ten images. [Slice 50](../engineering/P6_PRODUCT_EXPERIENCE_SLICE_50.md) prioritises location selection and exact outstanding-record drill, correcting the bounded screenshot relay. Runtime pending.

[CI37 terminal PASS](../continuation/BROWSER_CI_37_RESULT.json) closes this developer-side refinement batch through slice 50. Ten actual synthetic images reviewed; location selector and selected facility drill, journey confirmation and allocation context demonstrated. Planning first-view strategy buttons and secondary selected-journey selector still require scroll. Consolidated R4 owner-local entry active via live state; actual owner visual, physical, provider and release acceptance remain pending.
