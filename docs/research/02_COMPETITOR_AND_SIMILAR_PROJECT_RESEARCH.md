# Batch 02 | Competitor and similar project research

Date: 2026-11-28. Status: bounded package accepted for progression 2026-11-28 by owner 'next' after Batch 02 review and Batch 03 preview; live state governs status; no proposed decisions approved. Owner said "next" after Batch 01 review and explicit Batch 02 preview. This is interpreted as acceptance of the bounded Batch 01 research package for progression and authorisation of Batch 02 only; D-006 and D-010 through D-013 remain PROPOSED. No implied approval of company assumptions, technology, providers, spending or implementation.

## 1. Scope and evidence method

Compare commercial fleet/TMS/last-mile products and public projects against owner-approved national own-product fleet, dynamic fuel calculation, roster and rich clickable map. Working company model and simulation remain proposed. Criteria: workflow relevance, map/dispatch usefulness, architecture transparency, licensing, dependency burden, local applicability and portfolio differentiation. Qualitative comparison only: no product logins, purchases, installations, API calls, code reuse, screenshots redistributed, independent performance tests or market-wide competitor ranking. Public product documentation is evidence of described features, not production reliability or absent features. Public source repositories were read at documentation/licence level, not line-by-line code audit. References S-017 through S-035 in [source register](../SOURCE_REGISTER.md); dates are access dates, not publication or version dates.

## 2. Commercial references

### Samsara (S-017, S-018)
Connected fleet and dispatch, integration with TMS/ERP, configurable stop sequencing, tracking windows, arrival/departure and route completion. Learn: plan/execution lifecycle, organisation defaults with route-specific policies and driver-facing assignment view. Lapioche should model stop geofence arrival separately from accepted stock and proof of delivery; do not infer cargo transfer from GPS. Commercial internals, actual SA coverage, hardware, price and licence not established. Do not imitate foreign jurisdiction-specific compliance.

### Geotab (S-019, S-020)
Map supports asset/driver/group/fuel/status filters, asset detail and actions, route layer, saved views, location-based dispatch and an explicit non-communicating state. Documentation describes display restrictions for large asset counts, which motivates progressive visibility rather than rendering every historical trace. Published branch plans feed dispatch command centre and schedule board; branch health/metrics support exception-first workflow. Learn: national overview and drill-down, saved filters, route selection, clear publish boundary, roster/resource schedule. No claim that display thresholds represent a performance limit for Lapioche; subscription features and local data need separate verification.

### Cartrack (S-021, S-022)
South African commercial reference describes GPS location/history, driver identification, map overlays, alerts, fuel logging, theft prevention and preventive maintenance. Learn: last-seen timestamp, event history, vehicle security alerts, local currency and fuel reconciliation; route selection should consider more than proximity (credentials, payload, shift, capacity and deadlines). Initial non-www page failed; www product page and GPS feature page were retrieved. Vendor marketing assertions such as accuracy or savings are not independently verified. Physical sensors, recovery services and fuel card integration not assumed.

### Onfleet (S-023, S-024, S-025)
Delivery/last-mile workflows: documented task states distinguish completion from successful outcome, events for assignment, duty, completion/failure, delay, plan and optimisation job; webhook omissions/limits documented. Q2 2026 release describes planned/actual distance and duration, priority, vehicle eligibility and max route distance, with plan restrictions. Q3 geofencing/PIN announcements were future items in this article; current rollout not verified. Learn: explicit task transitions, async jobs, evidence separate from arrival, plan-vs-actual and exception queue. Broader stock/roster and heavy truck multi-day needs not established by sources, not asserted missing. Pricing page inaccessible, no subscription figures.

## 3. Open-source and peer references

### Traccar (S-026 to S-028)
GPS tracking system with server architecture documented: protocol-specific decoding into common positions, utility and event handlers, data persistence, error handling; SQL databases and latest state cache; REST and WebSocket with common authentication/authorisation. Web README identifies React, Material UI, MapLibre. Apache-2.0 server and web licensing, retain required licence/notices and changes if reused; no imports or integration selected. Learn: provider-neutral telemetry adapter, normalized timestamps/positions, latest snapshot plus history, explicit event derivation, live subscription with permissions, migrations and write through API. Do not reproduce all hardware protocols; simulation can emit canonical records; optional adapter later. Tracking is not proof of dispatch feasibility, stock custody or legal truck routing. No need to select Java or React merely because Traccar uses them.

### Fleetbase (S-029 to S-032)
Closest broad integrated reference in this bounded sample. Fleet-Ops documents dispatch, orders, drivers, vehicles, routes, driver app and proof of delivery. Public architecture documentation: modular API-first Laravel backend, Ember console/engines, SocketCluster real-time events, MySQL, Redis/cache/jobs and extension packages. Useful pattern: cohesive module boundaries with shared contracts and consistent UI, separate API and real-time updates; do not copy full stack, plugin ecosystem or infrastructure. AGPL-3.0 core licence; modified covered network service carries corresponding-source offer obligations under applicable terms, distribution has other obligations; commercial alternative described by provider. Exact component/dependency licensing and any derivative-work implications require review. Recommend independent business logic and original UI; no fork or copying, no decision to adopt.

### VROOM (S-033, S-034)
Focused optimisation component, not TMS: API exposes vehicle profiles (default car), capacity dimensions, skills, working windows, breaks, distance/time caps, cost, custom matrices and solution summary including unassigned tasks. Distinguish route sequencing/allocation from road graph route calculation. Lapioche needs independent validation of stock, driver/tractor/trailer eligibility, timing, route legality and commit-time concurrency beyond solver input. BSD-2-Clause-style notice conditions, check exact tag and dependencies before use. Candidate for Batch 06 alongside alternatives, not a selected solver; no speed or optimality claims.

### FleetFlow (S-035)
Small peer project: public README/about describes FastAPI/PostgreSQL, shipment/driver workflows, simulation and command/use-case/domain/repository adapters; some documented CLI paths. MIT label only, full licence/dependencies not inspected. Useful to consider explicit composition and persistent world-state boundaries; not evidence of production readiness or a superior stack. No code cloned or run. RoutePilot/route-optimisation-system and ownfleet surfaced as leads but full fetch failed; no capability, licence or measured claims made about them. No comparative project ranking by popularity.

## 4. Capability comparison

Legend D = directly documented in inspected sources; P = adjacent or partial coverage documented; ? = not established by inspected sources (not absence); X = component outside assessed purpose, not a competitor deficiency. Qualitative evidence matrix, not numerical scoring.

| Capability | Samsara | Geotab | Cartrack | Onfleet | Traccar | Fleetbase | VROOM |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Live fleet visibility/map | D | D | D | P | D | D | X |
| Filter/select route or asset views | P | D | P | ? | P | P | X |
| Dispatch/planning workflow | D | D | P | D | ? | D | P |
| Route optimisation constraints | P | P | ? | D | ? | P | D |
| Driver duty/availability | P | P | P | D | P | P | P |
| Full logistics shift/credential/tractor/trailer scheduling | ? | ? | ? | ? | ? | ? | X |
| Fuel/vehicle operational events | P | P | D | ? | P | ? | X |
| Delivery evidence/outcome | P | P | P | D | ? | D | X |
| Planned vs actual distance/duration | P | P | P | D | P | ? | X |
| Internal batch/lot custody/stock conservation | ? | ? | ? | ? | ? | ? | X |
| Reproducible synthetic nationwide company simulation | ? | ? | ? | ? | ? | ? | X |
| Source architecture visibility | ? | ? | ? | ? | D | D | P |
| Licence available for source | Commercial | Commercial | Commercial | Commercial | Apache-2.0 | AGPL-3.0 | BSD-2-Clause-style |

Commercial product capabilities may be plan-, region-, device- or integration-dependent. The matrix does not prove any competitor lacks a feature; it highlights what remains unverified and what to make explicit in Lapioche. Peer FleetFlow is a design lead rather than comparable vendor.

## 5. Differentiation and candidate product patterns

Recommend own-company control tower where geography, operational states and domain rules are one coherent model, rather than a map with generic CRUD. Candidate capabilities:

- Map-first national overview: filters by province/region/depot, vehicle/driver, vehicle class, trip status, priority, active exception and source freshness. Select asset, route or stop, focus map and side panel together; highlight planned vs travelled vs remaining geometry distinctly. Route/asset selection persists across updates; visible counts reflect filters; saved operational views, map/list alternative and no reliance on colour alone. Batch 04/14 evaluate performance/accessibility and map data licences.
- Dispatch workbench: incoming order pool, availability schedule, candidate plans and unassigned reasons, weight/volume/pallet limits, driver shifts and verified credentials, vehicle/trailer eligibility, depot loading constraints and delivery windows. Separate draft/proposal from approved/published version and execution. Explain cost/time/service trade-offs; no safety override. Batch 03/06/10/13.
- Exception centre: late/stale telemetry, failed stop, stock shortage, maintenance block, breakdown. Prioritise by impact; compare recovery alternatives; retain old plan, revalidate and approve revised plan with current resource versions. Batch 03/06/11.
- Driver and delivery evidence: independent stop arrival/service/outcome, accepted/rejected quantities and proof; synthetic evidence visibly labelled; potential driver UI later. Do not require mobile app for core demo. Batch 03/13/16.
- Fuel and financial reconciliation: planned litres/cost, live accrued estimates, actual purchase records, measured consumption if available, toll tariff/version and variance. Alerts flag inconsistency rather than assert fraud. Batch 12/13.
- Reproducible living company: seeded simulation, pause/step/speed, time-stamped normalised events, controlled breakdown/late shipment, replay and repeatable baseline comparisons. Strong portfolio distinction is demonstrating the cross-module consequence, not claiming unique market functionality. Batch 07/15/17.

## 6. Architecture patterns for subsequent research (not selection)

Provider-neutral input adapters -> validated canonical telemetry -> persistent history/latest projection -> event processing -> authorized REST snapshot and live deltas -> map/exception view. Domain commands (reserve stock, approve plan, confirm load, record accepted quantity) are separate from telemetry; execute transactional invariants and idempotency. On reconnect fetch consistent snapshot/version and resume deltas; stale and duplicate events cannot regress position or double book. Reference Traccar/Fleetbase/Onfleet for pattern rationale; design and test independently. No premature broker, microservices or WebSocket choice; compare modular monolith first against alternatives in 08/09/11.

Optimisation boundary: eligible jobs/resources and travel matrices -> solver candidate (including unserved) -> independent validator -> dispatcher approval -> transactional commit -> execution/replan. Record constraint version, input snapshot, objective and solver outcome/time limit. A solution with unserved orders is not necessarily a complete solution; default car profile must not silently validate heavy truck routes. Recheck stale plan before commit. Batch 05/06.

## 7. Alternatives and recommended approach

1. Fork a complete logistics platform: faster initial breadth but significant integration, AGPL and authorship/learning concerns; difficult to prove independent engineering. Not recommended initially.
2. Build everything from scratch including routing/GPS protocols: more control but unnecessary graph-data, device and operational burden. Not recommended.
3. Build independent domain/application/UX, integrate carefully selected commodity tools behind interfaces after feasibility/licence review. Best provisional balance of engineering depth, maintainability and developer effort. Native maps, routing engines and optimisation libraries are not cheating if integration, validation, custom rules, tests and measurable contribution are clearly documented.
4. Commercial API-driven control tower: potentially realistic but paid access, hardware, geography, quotas and data rights unknown; consider optional later adapters, not core dependency.

No technology or product selected. Avoid claims that an existing project is inferior or that Lapioche will outperform a commercial platform.

## 8. Evidence-based acceptance ideas

- Map: choose depot + vehicle class + active route; linked list counts and route geometry match selection, stale feed visibly marked, selected route persists under incoming updates; measure responsiveness and update handling on target hardware later.
- Planning: baseline and candidate identical demand/constraints/cost basis; independently detect unavailable driver, capacity overflow and invalid route, retain unserved orders and reasons; stale approval rejected.
- Simulation: same seed and event inputs give same operational outcome; inject a breakdown and replan outstanding stops without rewriting completed events or losing cargo.
- Delivery: arrival does not close order; partial accepted quantities preserved, duplicate events do not double-decrement stock, failures recorded.
- Cost: estimated vs measured/accrued/reconciled data separate; reproduce fuel calculation using versioned inputs.
- Demonstration: disclose synthetic data and provider limitations; record measured results only after authorised tests. No benchmark was run here.

## 9. Gaps and risks

See [risk register](../RISK_REGISTER.md). No authenticated trial, hands-on UI comparison, end-to-end load test, security review, source code audit or verified local coverage. Commercial pricing pages/quotas, contracts, API authentication and SA support remain open. Traccar full API reference had no readable page text; architecture doc used instead. Onfleet pricing and two peer repository full pages failed; no claims based on those. Public source branches are mutable and inspection dates vary from crawl dates. No dependency licence, map tiles or asset rights audited; verify immutable source revisions before reuse. Similar products validate problem category, not Lapioche feasibility. Independent evidence from real users not collected; no assertions about usability or satisfaction.

## 10. Owner review and next action

Recommend D-014 independent domain and interface with carefully evaluated commodity components; D-015 map-first linked views, draft-to-publish dispatch, exception centre, distinct outcome and cost provenance; D-016 evidence model separating source capability from measured results, and no external service assumed. D-010 through D-013 remain open proposals from Batch 01. Report ready for review. Batch 03 should establish complete functional requirements, actors, workflows, scope tiers, data contracts, state machines and acceptance criteria. Do not lock implementation/architecture before 04-17 investigation or start Batch 03 without instruction.


## 11. Progression receipt

Owner said "next" after Batch 02 review and explicit Batch 03 preview. Interpreted as acceptance of bounded research for progression and authorisation of Batch 03 only. All proposed choices D-014–016 remain PROPOSED. See [Batch 03](03_FUNCTIONAL_DISCOVERY.md).
