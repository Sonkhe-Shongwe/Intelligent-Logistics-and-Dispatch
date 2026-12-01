# LaPioché Logistique | Batch 18 master reconstruction blueprint

**Current interpretation notice (D-155, 1 December 2026):** Historical research preserved. Historical blueprint preserved; current specification and D-155 supersede online/local delivery and provider assumptions only. See [current directive](../specification/GEOSPATIAL_AND_R0_DIRECTIVE.md), [verification](../specification/VERIFICATION_AND_SECURITY.md) and [phase workflow](../specification/PHASE_WORKFLOW.md).

Version: historical proposed v1.1 research baseline, 28 November 2026. Bounded research accepted; live state governs. For current engineering interpretation read [specification v1.2](../specification/README.md). Read [delivery, cost and synthetic asset addendum](18_DELIVERY_COST_AND_SYNTHETIC_ASSET_ADDENDUM.md) for latest D-101–105 direction and renewed database comparison. Owner "next" after B17 review and visual direction amendment authorises this consolidation and accepts B17 bounded research for progression only. This is a reconstruction guide for a future authorised implementation, not a finished application, signed stack, prototype or release. Current repository baseline is documentation-only at parent e7945bdefe01988463aa826e3045f78b504fbe68. The [decision register](../DECISIONS.md) owns approvals; [live state](../../CONTINUATION_STATE.json) owns progress. This blueprint, [requirements matrix](18_REQUIREMENTS_AND_ACCEPTANCE_MATRIX.md) and [implementation roadmap](18_IMPLEMENTATION_AND_DEMO_ROADMAP.md) synthesise the existing corpus; earlier reports remain detailed evidence, not competing live authority. No new external survey or revalidation of all 327 source entries. No implementation, paid service, external acquisition, design tool file, test, actual account or deployment authorised.

## 1. Product and authority

LaPioché is an internal intelligent logistics and dispatch control tower for a fictional company distributing its own products in South Africa. The graduate CV/interview audience is primary; realistic business simulation is the means of demonstrating software engineering depth, not an operational real fleet. Binding directions: D-002 own-product national distribution; D-003 vehicles, roster, dynamic fuel and rich filterable interactive SA map with clickable routes; D-054 spelling direction (working display LaPioché Logistique; exact accent/descriptor reviewable); D-069 professional spacious UI without mandatory dark; D-084 graduate demo; D-085 genuine uncomplicated local username/password with seeded fictional accounts; D-086 locally controlled data, single deployable, optional online hosting readiness; D-096 distinctive non-clichéd professional frontend, appropriate libraries encouraged. D-005 research/continuity governance persists. All detailed scope/technology proposals remain subject to owner review; this blueprint cannot approve itself.

Proposed fictional company: LaPioche Beverage Group, shelf-stable water, soft drinks, energy drinks and juice; Johannesburg HQ, two factories, nine DCs, 150 powered vehicles (30 articulated, 50 medium, 50 vans, 20 utility), 450 employees; retailer/wholesaler/restaurant fictional sites; separate trailers. Facility names, coordinates, stock/order mix, legal naming and exact numbers are seed configuration choices, not real company facts or measured scale. National geography must be recognisable and licensed. Start small reproducible fixture then expand nationally after proof. No physical GPS, actual employees/customer data, commercial fleet or legal truck-suitability claim. No full ERP/WMS, payroll, manufacturing, accounting, production multi-tenancy, native driver/customer portal, high-availability or mandatory live third-party feeds. Do not quietly remove the owner's nationwide/roster/fuel/map objectives to meet scope.

## 2. Actors, account roles and use cases

Business actors are not one-to-one account roles. One integrated app, not multiple frontends. Proposed minimal genuine accounts: administrator (configuration/backup/reset and owner control), operations manager (cross-module operational overview and authorised plan approval, planning/incident/roster/fleet/stock/cost commands), dispatcher (bounded operations: orders, planning draft/publish if delegated, execution and recovery, read eligible resources and costs), viewer if hosted read-only. Account credentials locally provisioned, not publicly committed. Authenticated principal determined by server, not supplied role or actor field. Business-specific role grants may expand only with approved permission matrix. Simulation operator capability granted to authorised local owner/manager; driver and other employees are synthetic entities, no mobile login. Audit distinguish actual local account, fictional business actor and simulated source. Proposed default deny, workspace scope plus explicit command grants; role view not security. No automatic manager bypass of hard constraints.

| Actor | Demo UC | Representative operation |
| --- | --- | --- |
| Operations manager | UC-01/12/13 | National overview, compare plans, analyse performance |
| Dispatcher | UC-02/03/04/05/11 | Live map, order, optimise/allocate, recover |
| Roster coordinator | UC-06/07 | Schedule and reject overlapping assignment |
| Fleet manager | UC-08 | Maintain availability/clearance |
| Finance analyst | UC-09 | Inspect fuel estimates and cost reconciliation |
| Warehouse controller | UC-10 | Reserve/load/receive and conserve stock |
| Simulation operator | UC-14/15 | Run, replay, reset |
| Driver | Synthetic execution | Travel and delivery outcome events |
| Administrator | Supporting | Scoped configuration, accounts and recovery |
| Auditor/viewer | Optional | Read operational history, no writes |

Mermaid context (conceptual, proposed):
```mermaid
flowchart LR
  Owner[Local demonstrator] --> UI[LaPioché control tower]
  Viewer[Optional hosted viewer] --> UI
  UI --> Core[Authenticated application and domain workflows]
  Core --> DB[(Controlled operational database)]
  Core --> Sim[Deterministic simulation]
  Core --> Solver[Optimisation adapter]
  Core --> Router[Private road routing adapter]
  UI --> Assets[Licensed map and style assets]
  Sim --> Core
  Core -. optional versioned imports .-> Ref[Fuel / toll / geographic reference data]
```

Core use case contract: UC-04/05 draft and optimise. Preconditions authenticated scoped actor, open demand, available stock, eligible vehicle/driver and versioned constraints/route input. Snapshot immutable inputs, request durable job, independently validate candidate, compare service and costs, display unserved reasons, publish only if current versions and invariant checks still pass, atomically reserve resources/stock and emit audit/outbox. Alternate path unsupported route, infeasible, timeout, conflict or stale candidate stays uncommitted with reason. UC-11 recovery freezes executed facts/custody, blocks asset, finds feasible replacement or reschedules, compares alternatives, validates and publishes revised version or explicit unserved, retains original history. UC-06/07 roster valid intervals/credentials/rest, reject overlap atomically. UC-14/15 simulation seeded isolated workspace, start/pause/step/accelerate, inject breakdown, replay read-only, reset via scoped new run. UC-09 cost version and distance, estimated vs purchased/measured/reconciled, no fake actual. Full task-flow references B03, B13, B14 and B16A, use-case-to-FR trace in [current specification](../specification/REQUIREMENTS_TRACEABILITY.md).

## 3. Functional scope and product architecture

The [matrix](18_REQUIREMENTS_AND_ACCEPTANCE_MATRIX.md) preserves all 92 FR and 14 NFR. Proposed 58 BASE, 13 BOUNDED and 21 DEFER; original tiers preserved, not blanket approval. First release is a vertical working flow: seed -> login -> map/inspect -> order and stock -> resource/roster -> compare manual/baseline and solver -> validate/publish -> simulate travel -> partial delivery or breakdown -> replan -> fuel/cost and KPI/audit -> checkpoint/replay/reset. Core business invariants and D-096 design quality mandatory as direction; exact feature depth pending approval.

| Module | Ownership / signature workspace |
| --- | --- |
| M01 Command Centre | Derived fleet/order/cost/incident summaries and drill-down |
| M02 Live Map | Scoped map/list selection, route layers, synthetic position |
| M03 Company Network | Facilities/regions/customers, operating and receiving windows |
| M04 Products & Inventory | SKU/lot, availability and custody ledger |
| M05 Orders & Shipments | Demand, allocations and fulfilment |
| M06 Fleet | Vehicle/trailer eligibility and assignment |
| M07 Workforce | Synthetic employees and credentials |
| M08 Roster | Duty, leave, interval commitments |
| M09 Dispatch | Candidate plan, immutable inputs, validation and atomic publish |
| M10 Journeys | Execution, stop outcomes, custody and close |
| M11 Fuel & Costs | Versioned price and cost ledger, estimate/actual distinction |
| M12 Maintenance | Inspection, defects, work orders and clearance |
| M13 Exceptions | Affected obligations and versioned recovery |
| M14 Analytics | Derived reproducible KPI and comparison |
| M15 Simulation | Run, clock, scheduler, event/checkpoint and injection |
| M16 Administration | Auth, configuration, scope, audit, health and backup |

No module equals a microservice or a separate database. Modular monolith first, domain/use-case layer owns invariants, infrastructure adapters implement storage/solver/router/import contracts, API maps DTOs and server policy, UI consumes typed API and projections. Keep pure domain independent of EF/HTTP/UI and actual provider implementations; no cross-module writes except explicit orchestration and one atomic unit-of-work for stock/resources/plan/outcome. Read projections for analytics/map, not mutation authority. Use dependency tests and review. Candidate repository layout (not created): src/LaPioche.Domain, Application, Infrastructure, Api; src/web; tests/domain, integration, e2e, benchmarks; scripts; docs; data fixture templates only. Runtime data, keys, generated map assets and logs outside Git; pinned SDK/package locks and version manifest when implemented. No build files yet.

## 4. Conditional technology baseline

| Concern | Leading candidate and reason | Proof / alternative |
| --- | --- | --- |
| Backend | .NET 10 LTS C# ASP.NET Core, typed domain and established framework | G17-01/07; Java or Django alternative if blocker, not simultaneous stacks |
| UI | React TypeScript/Vite, compiled same-origin served by backend | G17-01/06/09; no Node dev server needed in published app |
| Auth | ASP.NET Core Identity cookie login, seeded fictional accounts | G17-02; no external identity, custom crypto or registration |
| Data | EF Core + PostgreSQL/PostGIS renewed first proof candidate under D-104; patched SQLite simplicity alternative | G17-03/04, G18-02; neither selected |
| Communication | REST commands/queries, SignalR stream with cursor replay | Q15-13, G17-08; polling fallback noncritical |
| Road routing | Valhalla private adapter, licensed OSM source; local PMTiles map separately | G17-05/06; GraphHopper/OSRM evaluated per profile, fixed fixture fallback honestly scoped |
| Optimisation | Own deterministic baseline, OR-Tools .NET routing candidate, separate independent validator | G17-07; VROOM comparator; no solver global optimum claim |
| Simulation | Durable custom discrete-event scheduler using standard priority queue | G17-04/08 |
| Frontend design | D-097 Radix/shadcn adapted primitives, Tailwind semantic tokens, TanStack Table, ECharts, Lucide, selective Motion | Compare deeply themed MUI; virtualise/deck.gl only if measured; scheduler premium licence not assumed |
| Local delivery | Published native Windows app + launcher + browser, private router if needed | G17-01/05/09; Docker conditional |
| Hosted | One app instance on persistent storage, same code, private router if necessary | G17-10/11; Railway/Render compare or defer |

B17 reference costs illustrative R112.50–R945 Railway scenarios, R18/USD assumed, not exchange quote or spend cap. Local R0 hosting subscription excludes hardware/electricity/data. No provider account, actual deployment or spend. Exact versions and rights must be proven; use patched native SQLite version documented in B17, verify actual loaded version, not package label. D-091 supersedes earlier PostgreSQL-first recommendation *as a proposal*, not approved database selection. Do not implement both providers as production targets upfront.

## 5. Domain/data reconstruction

Use [B10 logical ERDs and relation dictionary](10_LOGICAL_DATA_MODEL.md), [B10 data engineering](10_DATABASE_ENGINEERING_AND_DOMAIN_MODELLING.md) and [B13 refinements](13_OPERATIONAL_BUSINESS_RULES.md) for detailed keys, lifecycle, additional entities and invariants; physical DDL not yet approved. Logical groups platform/network/distribution/fleet/workforce/planning/execution/cost/exceptions/simulation. B10 PostgreSQL-specific column types/schemas/constraints require provider adaptation.

```mermaid
erDiagram
  WORKSPACE ||--o{ FACILITY : scopes
  WORKSPACE ||--o{ USER_GRANT : scopes
  USER_ACCOUNT ||--o{ USER_GRANT : receives
  FACILITY ||--o{ STOCK_BALANCE : holds
  SKU ||--o{ LOT : identifies
  LOT ||--o{ STOCK_BALANCE : tracks
  ORDER_HEADER ||--|{ ORDER_LINE : contains
  ORDER_LINE ||--o{ STOCK_RESERVATION : reserves
  STOCK_BALANCE ||--o{ STOCK_RESERVATION : supports
  ORDER_LINE ||--o{ SHIPMENT_LINE : allocates
  SHIPMENT ||--|{ SHIPMENT_LINE : contains
  PLAN_VERSION ||--o{ TRIP : defines
  TRIP ||--o{ RESOURCE_COMMITMENT : reserves
  RESOURCE ||--o{ RESOURCE_COMMITMENT : assigned
  EMPLOYEE ||--o{ SHIFT : scheduled
  EMPLOYEE ||--o{ CREDENTIAL : holds
  TRIP ||--|{ STOP : visits
  TRIP ||--o{ LEG : traverses
  STOP ||--o{ DELIVERY_OUTCOME : records
  TRIP ||--o{ COST_ENTRY : accrues
  TRIP ||--o{ INCIDENT : affected
  WORKSPACE ||--o{ SIMULATION_EVENT : schedules
  WORKSPACE ||--o{ CHECKPOINT : recovers
```

Conceptual subset, not physical schema. Critical keys: workspace_id on operational facts; scoped unique IDs and composite FKs prevent cross-run link; unique receipt(workspace, command ID) + hash and actor intent; version counters; immutable plan versions and active pointer; resource commitment interval [start,end), distinguish resource kind, check overlap in write transaction; order line allocated quantities and lot/custody ledger with immutable movements; append-only outcome/cost/audit; job lease/fence, outbox/event IDs/cursors and checkpoint hash/RNG/sequence. Identity framework stores account credential hash, scope grant links user to workspace role/facility; D-085 supersedes B10 amendment deferring identity. No plaintext credentials. Use integer cents for posted money, explicit decimal or scaled integers for quantity/rates, ISO UTC/epoch plus virtual clock, canonical longitude/latitude and valid geometry; no floating money or unknown-as-zero. SQLite: per-connection FKs, short serialized write transaction and application-managed versions, no PostgreSQL schemas/RLS/exclusion assumed, WAL only patched and appropriate filesystem; no network/sync share. Evaluate read projections/indexes and bounded history. PostgreSQL fallback uses verified real provider integration tests. Data backups via proper backup API or coordinated closed snapshot plus asset/checkpoint manifest, not arbitrary copy of live main DB.

Lifecycle and invariants (detailed B03/B13): order draft/open/partial/fulfilled, cancellation limited to eligible outstanding; reservation held/consumed/released; plan draft/validated/published/superseded, stale/rejected never published; trip planned/ready/departed/in-progress/returned/closed, suspended disruption; stop arrival/service/outcome distinct from acceptance; asset eligibility independent of activity; incident open/ack/action/resolved; cost planned/accrued estimate, receipts and reconciliation distinct; simulation created/ready/running/paused/completed/failed/recovery-required. No negative inventory or duplicate allocation; conserved SKU/lot/custody, no incompatible/overlapping resources, no expired qualification or invalid capacity/known route restriction, no geofence inferred acceptance, no stale/invalid publish, no trip close before custody disposition/release. Business policy versioned and synthetic; legal applicability unresolved B16.

## 6. Algorithms, routing and simulation

Road network pathfinder (distance/time/geometry under profile) is not VRP solver (assignment and sequencing). Separate map archive, routing graph, directional matrix, solver and physical/simulated execution. Road adapter takes start/end, profile and actual combination dimensions/mass/axle/cargo assumptions, graph version, units and time; returns geometry, metres, seconds, provenance, status/restriction/unknown. No straight-line substitution for road path; no legal suitability guarantee. Use national map with honest regional proof/fixed fixture only under scope approval. Assets style/fonts/sprites/tiles local when rights allow; range requests and offline prove separately. Map selection stable ID, filters/list counts consistent, planned/remaining/travelled/revised/unknown styles. B04/05 details and route tests.

Planning immutable snapshot: demand/lot versions, vehicles/trailers/driver/credential/shift and availability, service/loading/receiving windows, directed matrices per combination where needed, rule/price/graph version, locked executed commitments. Own baseline deterministic greedy feasible insertion (evaluate candidate insertion, eligible resources, tie-break stable IDs), tiny exact enumeration oracle. OR-Tools candidate capacity/time windows and compatible assignment; hard constraints enforced independently against canonical route legs and actual load. Service-first objective, then weighted cost/distance/empty travel/vehicle usage per version; explicit unserved reasons and comparable scope; no improvement claim by silently dropping orders. Async job outside transaction, bounded timeout, valid candidate separate from proof of optimum; snapshot stale if facts change. Publish uses independent validation and atomic version checks. Recovery preserves accepted deliveries, actual duty/cost/distance and remaining custody; block defective asset, replace/reassign/delay only if legal synthetic policy and operational constraints satisfied, otherwise unserved. B06/13 own details.

Scheduler: stable (virtual due time, priority, sequence) queue, separate UTC audit, monotonic wall clock and virtual business time. Durable events, deterministic seeded exogenous tape, persisted RNG and cursor, checkpoint consistent with DB and assets. State transitions transactional, dedup immutable event IDs, stale-generation rejection, bounded retry/zero-delay guard. Pause at decision barriers, 1x/10x/60x proposed measured speed; no skipping durable business facts. Position interpolation only projection; 150 assets / 5 virtual seconds = 30 samples/s virtual, up to 1,800/s requested at 60x; coalesce latest positions and bound retention/queue, never discard delivery/cost facts. Replay read-only, new run from immutable seed, scoped reset confirmation. B07/11/17.

Fuel: planned litres = routed km × L/100km / 100, include return legs and versioned region/grade price; accrual from accepted progress, actual receipts/purchases separate, measured consumption only if evidence, idle/load optional model clearly estimated. Cost ledger separate estimated and reconciled components; no purchase double count; missing price/distance unknown. Independent Q15-16 fixture 500km at30L/100km +2L idle =>152L, R3344 at R22/L, purchase 200L R4400 separate. KPI basis from B13: OTIF on original due cohort, in-full, unserved, availability, utilisation, empty km, fuel/cost per km; source, denominator, period, version, N/A empty cohort; do not average ratios blindly. External references B12: versioned manual import and source manifest first; fuel/toll tariff conflict unresolved, traffic/weather optional, no mandatory integration or real-time price claim.

## 7. Interface and communication contract

B11 catalogue remains proposal; reconcile authentication first. Candidate routes: POST /api/v1/auth/login and logout (cookie/CSRF policy), GET /api/v1/auth/session; no self-registration. Scoped base /api/v1/workspaces/{workspaceId}: GET snapshot, vehicles, orders, trips/{id}/route, roster, inventory, costs; POST orders, planning-jobs, plans/{id}/publish, trips/{id}/depart, stops outcomes, incidents recovery-jobs, simulation commands/injections/checkpoints/branches; GET jobs/{id}, events?after=cursor; health endpoints minimal. Preserve original relative routes from B11 (outcomes nested trips/stops). API contract exact paths/DTOs to finalise at milestone; no implemented endpoint. Server checks role and scope on each query, command, export, job and hub subscribe; no client role trust. Server authoritative actor and expected version; command receipt idempotency key/hash + scoped result. 202 queued vs committed 200/201, 400 malformed, 401 unauthenticated, 403 denied or 404 concealed per policy, 409 conflict, 412 failed precondition, 422 invalid, 429 bounded admission, 503 unavailable. Typed problem details/correlation, no secret stack. No mutation GET. Long job lease/fence, compute outside DB transaction, stale completion cannot commit, cancellation bounded and honest. Retry only safe with same command ID.

SignalR /hubs/operations server-scoped subscription with stream/epoch/cursor, snapshot + watermark and buffered delta/catchup; no lost update race, dedup event ID, ignore old entity version, stale/unknown visible, reconnect resubscribe and catchup/full snapshot, discard old workspace responses. Reliable domain facts persisted; UI notifications not durability. Coalesce position projection and disconnect/resync slow subscriber; UI rendering not time authority. Use same-origin, restricted Host/Origin, private services and safe upload/import/export; no secrets in browser. B11 details and Q15/G17 proof.

## 8. Design and experience acceptance

D-069/096 binding. A premium product-specific, whitespace-aware, visually distinctive operational interface; not generic shadcn template, default Material UI or dashboard card mosaic. Design first, not after M5. Proposed directions for review before M1: (A) warm neutral editorial, ink/green restrained accent and elegant cartography; (B) cool precision light enterprise with rich map/operational density; (C) optional dark command-room exploration, not required second theme. Same synthetic content, compare information hierarchy, accessible contrast, task performance, feasibility and brand. Exact palette/fonts/logo remain open. Use suitable mature packages (D-097) and local licensed fonts/icons, theme tokens, avoid duplicate libraries and premium dependencies without approval.

UX14-01–20 candidate inventory (B14): sign-in, overview, map, company network, stock, orders, fleet, employees, roster, dispatch, journeys, fuel/cost, maintenance, exceptions, analytics, simulation, settings/health, replay, comparison and optional overlays. Persistent shell workspace/run clock/status/search, role-scoped nav, map-linked list/inspector; 1366x768 and 1920x1080 representative screens, responsive panels/map-list tabs, keyboard alternative, focus/contrast/reduced motion. Login polished branded entry, no registration/OTP. Dispatch demand/resource/compare/validation, roster timeline plus keyboard edit, journey ordered timeline, exception impact/recovery, costs variance and analytics charts plus underlying table, simulation control strip. Real loading/empty/failed/stale/unknown/paused/replay/disabled state and server-confirmed receipt; no invented data or disabled button as only security. Review 2–3 coherent visual directions and high-fidelity representative views before locking; rendered actual workflow screenshots and performance checks at each milestone. No visual mockups created or visual approval granted today. B14/D-097 detailed candidates and gates retained.

## 9. Security, recovery and release boundary

Local loopback-only authenticated same-origin app, framework Identity password hashing/cookie expiry/logout/rate limits/CSRF, server scope and role checks, private router/db, no public admin, no source secrets. No remote public writable unauthenticated profile. Optional hosted single instance with HTTPS, trusted forwarded headers/Host/Origin, persistent keys and volume, read-only public demo or explicitly approved isolated bounded visitor workspace, no shared admin; hosted only after separate deployment approval and G17-10/11. Synthetic fictional data only, not real employees or GPS, no legal/regulatory certification, no real notifications from simulations. B16 applicability matrix and licences open; exact code/dependency/native/asset SBOM, notices and redistribution rights before shipping; OSM attribution and separate graph/tiles/source manifests. Backup isolated restore, schema/source/asset/cursor/ledger/credential-key consistency and measured RTO/RPO scope. No actual password or licences selected, no public host.

## 10. Reconciliation, evidence and next decision

| Historical tension | Current resolution |
| --- | --- |
| Mandatory dark D-004 | Superseded D-069; D-096 visual quality binding, exact theme review |
| No login D-053 / D-079 | D-085 genuine local login; re-map G10/11/15/16 and Q15 variants, retain loopback/scope/no anonymous writes |
| PostgreSQL-first B09/10 vs B17 SQLite-first | D-104 renews PostgreSQL comparison for one local/remote engine; patched SQLite alternative; no selection |
| Commercial breadth | D-084 graduate demo and B16A; scoped first-release matrix, deferred features retained |
| Docker/hosting complexity | D-086 local-first, native published candidate; host only after measured need and explicit authority |
| National scale and offline promise | D-002/003 retained; G17-05/06/09 measurement; honest bounded fixture fallback and owner scope review |
| UI library vs simplicity | D-096 encourages mature packages; bundled library not additional mandatory service |

Evidence map: B01–03 domain/competitors/FR; B04–05 map/road; B06–07 algorithms/simulation; B08–11 architecture/stack/data/API; B12–13 external reference/rules; B14–16 UX/QA/security/legal; B16A graduate scope; B17 feasibility. [Index](../INDEX.md) links all; [source register](../SOURCE_REGISTER.md) 327 entries including cached/indexed-only limitations; not all links re-opened today. [Risk register](../RISK_REGISTER.md) prospective risks R-001–134 and amendments; unresolved hardware, native solver, graph footprint/rights, SQLite concurrency, hosting price, scope, security and visual design are material. [Roadmap](18_IMPLEMENTATION_AND_DEMO_ROADMAP.md) defines bounded stages, [matrix](18_REQUIREMENTS_AND_ACCEPTANCE_MATRIX.md) trace. All product gates NOT_RUN. No completion or compliance claims. No new sources added in synthesis.

D-098 proposes first-release requirement allocation and actor roles; D-099 conditional reconstruction architecture, provider-specific adaptations; D-100 design-first and evidence-driven milestones/acceptance. Exact company scale, role grants, schema, technology and visual language, budget, timeline, licensing all remain open. Owner review: accept/revise this bounded B18 research package, separately authorise M0 technical proofs and defined setup/acquisitions (if desired). No phase advancement on generic "next" alone after final research; explicit implementation/prototype authority needed. Research closure is not application readiness.

## 11. Owner amendment and closure receipt
Owner 'okay next' after realistic synthetic population, zero-cost remote DB/login and web/PWA discussion accepts bounded Batch 18 research and D-101–103 direction only. The [addendum](18_DELIVERY_COST_AND_SYNTHETIC_ASSET_ADDENDUM.md) governs delivery/asset/cost scope and D-104/105 proposals; SQLite-first text is prior comparative evidence, PostgreSQL renewed candidate, no physical selection. All requirements and existing gates preserved, new G18-01–05 proposed. All implementation, asset generation, provisioning and spending remain unauthorised. Research closed, not release-ready.
