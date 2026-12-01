# Batch 03 | Complete functional discovery

**Current interpretation notice (D-155, 1 December 2026):** Historical research preserved. National operational scope and original workflows retained; geographical services may degrade explicitly. See [current directive](../specification/GEOSPATIAL_AND_R0_DIRECTIVE.md), [verification](../specification/VERIFICATION_AND_SECURITY.md) and [phase workflow](../specification/PHASE_WORKFLOW.md).

Date: 2026-11-28. Status: bounded research package accepted for progression 2026-11-28 by owner 'nex' following review and Batch 04 preview; live state governs status; no proposed decisions approved. Owner "next" after Batch 02 review and Batch 03 preview interpreted as acceptance of Batch 02 bounded evidence for progression and authorisation of Batch 03, not approval of any proposed product or stack. No code, runtime tests, paid services, source reuse or deployment.

## 1. Scope, evidence and method

Question: how can the approved nationwide own-product fleet, roster, fuel and rich map become a coherent internal product with distinct actors, ownership and testable behaviour? This batch is requirements synthesis, not a new domain survey. [Batch 01](01_LOGISTICS_DOMAIN_RESEARCH.md) provides operating lifecycle, SA constraints and proposed company scenario; [Batch 02](02_COMPETITOR_AND_SIMILAR_PROJECT_RESEARCH.md) provides vendor and OSS workflow patterns. Owner decisions D-001–005 remain binding; D-006–016 remain proposals/open. Additional references inspected: S-036 NASA Appendix C traceable uniquely identified verifiable requirements; S-037 W3C WCAG 2.2 accessibility; S-038 OWASP ASVS overview for security verification. These are methodological references, not evidence of Lapioche compliance. No stakeholder interviews; company is fictional. Distinguish derived needs from owner direction and verification from implementation.

## 2. Product boundary and alternatives

Recommend an internal map-first transportation and distribution control tower with minimal stock custody and workforce eligibility. Alternative A: map-only tracker, low effort but misses own-product dispatch/cost/roster objectives. B: integrated bounded transport platform, high engineering value and coherent workflows; recommended. C: full ERP/WMS/HR/accounting/manufacturing, unrealistic breadth and duplicated responsibilities; defer. Core must be end-to-end rather than disconnected CRUD screens. External customer portals, native driver app, cold-chain, third-party freight, payroll, sales pricing, full warehouse bin management, tax accounting and manufacturing planning are not core; may be separate later projects. Product types, exact company size and site network remain working beverage hypothesis.

## 3. Module catalogue and tiers

The accompanying [requirements catalogue](03_FUNCTIONAL_REQUIREMENTS_CATALOGUE.md) contains 92 uniquely identified functional requirements across 16 logical modules (67 core, 16 advanced, 9 pinnacle/stretch) and 14 non-functional requirements with future acceptance criteria. These are proposed, not confirmed commitments or delivered functionality.

| Module | Responsibility and ownership |
| --- | --- |
| M01 Command Centre | Overview projection, not authoritative operational state |
| M02 Live Operations Map | Geospatial view and selection, not dispatch mutation by telemetry |
| M03 Company Network | Locations, regions and customer receiving profiles |
| M04 Products and Inventory | SKU/lot and minimal inventory/custody ledger for isolated demo |
| M05 Orders and Shipments | Demand, order lines and shipment allocation |
| M06 Fleet Management | Powered assets, trailers and static capabilities/availability projection |
| M07 Workforce Management | Logistics employee profiles and credential validity |
| M08 Employee Roster | Roster intervals, leave, resource reservations and coverage |
| M09 Dispatch and Optimisation | Candidate plan, independent validation and versioned approval/publication |
| M10 Journey Execution | Trip execution, stop outcomes, manifests and evidence |
| M11 Fuel and Cost Intelligence | Versioned fuel/toll/operating cost records and reconciliation |
| M12 Maintenance | Inspection/service/defect and maintenance eligibility |
| M13 Exception Management | Exceptions, impact, recovery coordination and resolution history |
| M14 Analytics and Reporting | Derived KPIs and reports with provenance |
| M15 Simulation Centre | Isolated seeded scenario clock and event generation |
| M16 Administration | Identity, permissions, configuration, audit and recovery governance |

Core is the minimum *coherent candidate* demonstrating order -> stock -> feasible dispatch -> live map -> delivery -> cost/exception -> reconciliation. Advanced improves operational realism (dock schedules, handovers, replay, comparisons); pinnacle is gated research (forecasting, external live feeds, rolling optimisation, richer simulations). Even core is large; slice by vertical workflow and validate effort in 17. Scope tier is separate from owner approval. No module is assumed a microservice.

## 4. Roles and authorisation proposal

| Actor | Read scope | Permitted commands (candidate) | Restrictions |
| --- | --- | --- | --- |
| National operations manager | National operational data | Approve plans/recovery, set operational priorities | Cannot bypass hard constraints or self-assert delivery evidence |
| Regional dispatcher | Assigned region/depot and connected journeys | Draft plan, allocate, submit/publish if delegated, manage exceptions | No role grants, credential or maintenance clearance edits |
| Warehouse controller | Assigned facility, relevant manifests/stock | Reserve/confirm loading/receipts/returns, discrepancy recording | No fake receipt or stock adjustment without reason |
| Fleet supervisor | Assigned assets/depot | Inspect, schedule service, block/clear with evidence | No driver qualification edits |
| Roster coordinator | Assigned workforce/depot | Edit roster/leave, maintain verified qualification records | No concurrent assignment bypass |
| Driver | Own assigned journey and necessary cargo/stops | Record checks, journey events, outcome and incident | No other drivers' private data or approval powers; interface TBD |
| Finance analyst | Authorised cost and journey summaries | Record expenses and reconcile with evidence | No physical delivery/stock or credential modification |
| Administrator | Configured scope and audit | Manage user access/configuration, approved backup/restore | Not universal business authority by default |
| Auditor/viewer | Explicit read-only scope | Export only if authorised | No mutations |
| Simulation operator | Selected synthetic run | Start/pause/step/inject/reset authorised run | No real-data mutation, reset scope explicit |

Role composition in a small demo is allowed only with explicit permission; server-side authorization, depot/object scope, audit and segregation for consequential changes. Policy detail in 16, role tests in 15. No real personal records.

## 5. Cross-module workflows

### W01 National replenishment
DC shortage or manual request (M03–05) -> reserve eligible lot (M04) -> create transport requirement -> select available truck/trailer/driver and roster (M06–09) -> validate route/price inputs -> approve/publish plan atomically -> inspection and loading -> execute route with M02 telemetry -> receiving confirmation -> stock custody transfer -> fuel/cost reconciliation -> analytics. If shortage or unavailable driver, order remains pending/unserved. Candidate auto-replenishment deferred.

### W02 Multi-stop local delivery
Combine eligible orders into one load; plan receiving windows/service time; approve; deliver sequentially. One stop partially accepts, rejected goods remain in custody. Remaining order lines stay open; replan or return; close trip after accounted custody and resource release. Actual and planned route versions remain linked.

### W03 Employee roster conflict
Roster coordinator records leave before dispatch; draft plan now invalid; independent validator rejects commit. If leave arises after published plan, exception created and supervisor finds replacement or reschedules. No silently reassigned driver on active journey. Overnight and multi-day intervals use explicit timestamps and policy.

### W04 Dynamic fuel
Versioned fuel price and vehicle consumption -> planned litres/cost for all routed legs -> telemetry-derived accrued estimate -> refuel receipts and measured consumption if present -> reconciled trip costs. Manual overrides with reason/source/version. Missing price/distance unknown, not zero. Live price integration separate from live calculation.

### W05 Breakdown/disruption
Vehicle blocked (M12), incident (M13), impacted stops/orders and cargo identified -> recovery proposals (M09), compare feasible replacement vs delay -> safe custody handover/receipt as applicable -> independently validate new plan/resource state -> authorised publish -> map/roster/cost updates -> preserve old plan and evidence. If no solution, report unserved and retain custody; never teleport cargo.

### W06 Source outage
Feed unavailable -> mark last-known timestamp/stale, disable unavailable overlay -> preserve active plan and confirmed stock -> queued authorised commands only if conflict handling defined -> restore snapshot/version and deltas -> deduplicate, audit. Map outage must not imply all vehicles stopped or erase orders.

### W07 Simulation benchmark
Select seed/config and isolated world -> create small demand/resource fixture -> baseline planning -> simulation clock and events -> inject failure -> measure -> repeat same input with improved candidate -> compare feasibility, service, cost, runtime and unserved demand. Replay read-only; reset confirmed and scoped.

## 6. State machines and invariants (proposed)

| Entity | Allowed normal progression and exception path |
| --- | --- |
| Order | DRAFT -> OPEN -> PARTIALLY_FULFILLED -> FULFILLED; CANCELLED only for eligible outstanding demand; blocked/overdue are derived flags, not substitute for fulfilment |
| Reservation | HELD -> CONSUMED at load or RELEASED; EXPIRED only if not physically loaded |
| Shipment | PLANNED -> ALLOCATED -> LOADED -> IN_TRANSIT -> DELIVERED/PARTIAL/RETURN_PENDING -> ACCOUNTED; preserve quantities by line |
| Plan version | DRAFT -> VALIDATED -> PUBLISHED -> SUPERSEDED; REJECTED/STALE -> new draft; validation not approval; published immutable version |
| Trip | PLANNED -> READY -> DEPARTED -> IN_PROGRESS -> RETURNED/TERMINATED -> CLOSED; disruption may mark suspended, not fake completion |
| Stop | PENDING -> ARRIVED -> SERVICING -> OUTCOME_RECORDED; accepted/partial/rejected/failed/skipped outcome separate; skip requires reason |
| Asset | AVAILABLE -> RESERVED -> ACTIVE -> AVAILABLE; maintenance/out-of-service orthogonal eligibility block; retirement preserves history |
| Shift | PLANNED -> ON_DUTY -> COMPLETED; leave/cancellation/version changes explicit; trip assignment separate |
| Incident | OPEN -> ACKNOWLEDGED -> ACTION_PENDING -> RESOLVED; reopen with new event |
| Cost | PLANNED_ESTIMATE -> ACCRUED_ESTIMATE; receipts/measured records separately -> RECONCILED -> CORRECTED by adjustment; estimates never become actuals by relabelling |
| Simulation run | CREATED -> RUNNING <-> PAUSED -> COMPLETED/FAILED; reset creates clean run or controlled reset receipt; replay no mutation |

Final transition guards, statutory rules, error codes and event schemas belong to 10/11/13. Invariants: no negative stock or duplicated reservation; conserved quantity by SKU/lot/custody; no overlapping resource commitments; verified eligibility; no trip starts without manifest/inspection; no accepted delivery inferred from geofence; no hard constraint override; old/duplicate event cannot regress latest state or double-count; no approval of stale candidate; every cost calculation versioned; audit actor/time/reason; no cross-run or unauthorized depot leakage. Not full formal state-machine specification yet.

## 7. Conceptual data and integration contracts

Stable IDs and explicit units. Core entities Company, Region, Facility, CustomerLocation, SKU, Lot, StockMovement, Reservation, Order/Line, Shipment/Line, Manifest, Vehicle, Trailer, Employee, Credential, Shift, Assignment, PlanVersion, Trip, Stop, Leg, PositionEvent, DeliveryOutcome, Incident, Inspection, WorkOrder, FuelPriceVersion, CostEntry, SimulationRun, User/Role/AuditEvent. Logical relationship: order lines many-to-many shipment lines via allocated quantity; trip contains ordered stops/legs, versioned plan and assignments; stock custody changes through ledger; vehicle/trailer/driver assignments interval-based; latest position projection from history; costs linked to trip and source version. No schema or persistence technology selected.

Command envelope candidate: command ID, actor, role/scope, target entity, expected version, timestamp, run/environment ID, payload, reason where applicable. Event envelope: stable event ID, source and source type, event/received timestamp, entity ID, run ID, sequence/version if applicable, units, provenance and payload. Position uses coordinate reference and longitude/latitude order explicitly; actual/estimated/simulated labels. Projection must not be authoritative for mutations. External contracts: routing returns geometry/time/distance/profile/limitations; geocoder returns coordinates/confidence/source; price source returns type/grade/region/effective period/basis; solver returns candidate routes/unassigned/status/objective; telemetry emits canonical event; stock interface returns availability and version. Exact schemas, errors, protocol and transport TBD 04–13. Never expose secret keys or actual personal data.

## 8. Proposed navigation and interactions

Operations: Command Centre, Live Map, Dispatch Workbench, Journeys, Exceptions. Resources: Fleet, Workforce, Roster, Maintenance. Distribution: Company Network, Products/Stock, Orders/Shipments. Intelligence: Fuel/Costs, Analytics, Simulation. Administration: permissions, settings, audit, source health. Map is central linked workspace; clicks route/vehicle/stop with contextual details and action entry points gated by role. Filters and table share same scope; no status communicated by colour alone. Dark Ace of Spades is approved identity direction, not final logo or palette. Screen layout and exact interactions in 14; map capability and licence in 04.

## 9. Test scenarios and traceability

| Scenario | Key FR IDs | Acceptance outcome |
| --- | --- | --- |
| T01 Happy path transfer | FR-04-02/03/04, FR-05-01/03, FR-09-04/05, FR-10-01/03/04 | Consistent stock custody, feasible published plan, completed delivery, reconciled trip |
| T02 Split and partial delivery | FR-05-02/03/04, FR-10-03/04 | Six accepted of ten, four returned/outstanding, no false closure |
| T03 Double booking / stale plan | FR-08-02/03, FR-09-04/05 | Competing commit rejected, no partial writes |
| T04 Rich live map | FR-02-01–06 | Click route, combined filter, late event, reconnect, correct list/marker and status |
| T05 Fuel example | FR-11-01–05 | Versioned 179.2 L and R3942.40 estimate for illustrative inputs; separate receipts |
| T06 Breakdown recovery | FR-12-03, FR-13-01–04, FR-09-04/05 | New valid plan or explicit unserved, old plan/stock retained |
| T07 Repeatable simulation | FR-15-01–06 | Repeat same deterministic fixture; isolate runs, replay no mutation |
| T08 Scope and audit | FR-16-01/03/05, NFR-06 | Forbidden read/write/subscription denied, audit retained, restore bounded |
| T09 Routing/provider unavailable | FR-02-04/05, FR-09-04, FR-16-04, NFR-09 | No fake route, no unsafe publication, source degradation clear |
| T10 Metrics | FR-14-01–04 | Recompute counts and costs from recorded events; compare same inputs |

All tests are planned, not executed. Acceptance criteria remain provisional where thresholds or SA policies unresolved. Source S-036 supports traceable requirements; S-037/S-038 motivate accessibility and security tests. For each implemented requirement later link test, exact source revision, actual result and residual gap. Benchmark environment and target hardware unverified.

## 10. Key gaps, risk and implementation slicing

New risk: excessive core breadth (R-25); state/ownership ambiguity (R-26); missing data treated as zero/current (R-27); cross-run contamination (R-28); untestable/unstable requirements (R-29). Mitigations: vertical slice, stable IDs and boundaries, explicit unknown/provenance, isolated run IDs and permission tests, review and measured acceptance. All likelihood/residual risk unmeasured. No actual implementation defects.

Proposed build sequencing for later review: V1 isolated small seed, network, assets/roster/stock/order, manual feasible trip with fuel and map; V2 constraint-aware planning with independent validation; V3 simulation with live movement and exceptions; V4 delivery/returns/cost reconciliation and reproducible metrics; V5 national scale, rich map UX, advanced features selected by feasibility. Security, tests, audit and documentation cross-cut each slice, not deferred to end. Sequence is hypothesis, not approved implementation roadmap. National map should be exercised early (04/05 proofs) before committing full stack.

Open: confirm beverage business and scale, fixture/demand distribution, depot policies, roster rules, transport/legal constraints, price/toll source, route coverage, maps and licences, target hardware, hosting budget, app form, driver interface, simulation versus actual integration, NFR thresholds and final scope. Technical dependencies: 04 map feasibility, 05 truck routing, 06 solver/constraints, 07 simulation, 08–11 system/stack/contracts, 12 external data, 13 business rules, 14 UX, 15 tests, 16 security/compliance, 17 measured feasibility, 18 consolidation. No need to pretend these are solved.

## 11. Recommendation and exit review

Recommend D-017 16 logical modules with independently traceable, tiered requirements; D-018 core vertical slice, full advanced/pinnacle contingent on research and owner approval; D-019 independent state transitions, domain ownership and separate synthetic/actual/estimated provenance; D-020 measurable NFR targets to calibrate during feasibility. Keep previous decisions open. Batch 03 proposed package ready for owner review; no implementation, compliance or performance achievement. Next Batch 04 geospatial/map technologies, only upon owner direction. Research references [source register](../SOURCE_REGISTER.md), risks [risk register](../RISK_REGISTER.md), status [live state](../../CONTINUATION_STATE.json).


## 12. Progression receipt

Owner 'nex' after Batch 03 review and Batch 04 preview interpreted as acceptance of bounded research for progression and authorisation of Batch 04 only. D-017–020 remain PROPOSED, as do detailed functional requirements. See [Batch 04](04_MAP_TECHNOLOGIES_AND_GEOSPATIAL_ENGINEERING.md).
