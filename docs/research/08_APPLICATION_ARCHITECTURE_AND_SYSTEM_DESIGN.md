# Batch 08 | Application architecture and system design

**Current interpretation notice (D-155, 1 December 2026):** Historical research preserved. Local-first core, internet-enabled geographic adapters; no mandatory offline geography or billing. See [current directive](../specification/GEOSPATIAL_AND_R0_DIRECTIVE.md), [verification](../specification/VERIFICATION_AND_SECURITY.md) and [phase workflow](../specification/PHASE_WORKFLOW.md).

Date: 2026-11-28. Status: bounded package accepted for progression 2026-11-28 by owner 'next' following Batch 08 review and Batch 09 preview; live state governs status; no proposed decisions approved. Owner "next" after Batch 07 review and Batch 08 preview interpreted as acceptance of bounded Batch 07 research for progression and authorisation of Batch 08 only. No architecture, stack, deployment, provider, prototype or spending approved.

## 1. Scope and drivers

D-002–004 owner direction: own-product national logistics, vehicles, roster, dynamic fuel and rich map, dark Ace of Spades. [Functional catalogue](03_FUNCTIONAL_REQUIREMENTS_CATALOGUE.md) proposes 16 modules, 92 FR and 14 NFR; architecture must address atomic resource/stock commitments, independent dispatch validation, source provenance, recoverable simulation, responsive map, security scope, maintainability and reproducible demo. [Batch 04](04_MAP_TECHNOLOGIES_AND_GEOSPATIAL_ENGINEERING.md), [Batch 05](05_ROUTING_ENGINES_AND_ROAD_NETWORKS.md), [Batch 06](06_ALGORITHMS_AND_INTELLIGENT_DISPATCH.md), [Batch 07](07_REAL_TIME_SIMULATION_AND_DIGITAL_TWIN.md) propose external geospatial/routing/solver boundaries and durable event processing. No physical company, production SLA, budget, team or hardware benchmark. Target scale 150 powered assets, 100 active routes and 450 employees remains illustrative. Solo portfolio developer, graduate engineering evidence, reasonable operational burden and independent repeatable demonstration matter more than fashionable infrastructure. Criteria prioritise correctness and maintainability, then feasible deployment and performance, then independent scaling and optional growth. No numeric scoring without measured input. S-118–138 are 21 opened architecture references in [source register](../SOURCE_REGISTER.md); earlier S-106,108,112 patterns retained. No implementation or tests.

## 2. Architecture alternatives

| Alternative | Benefits | Trade-offs / fit |
| --- | --- | --- |
| Unstructured or layer-only monolith | One deployment, direct calls and transactions | Shared models and generic controllers/services/repositories can couple unrelated domains; reject unbounded shared logic |
| Modular monolith | Business modules with explicit public contracts, local calls, one transactional core and coordinated release | Module boundaries require enforcement; shared runtime faults; first choice for core |
| Microservices | Independent lifecycle, scaling, ownership and isolation | Service discovery, network failure, distributed consistency, versioning, tracing, deployment and operational overhead; no separate team or proven scaling need, defer |
| Event-driven design | Decouples projections, telemetry, jobs and notifications | Duplicates, ordering, lag, retries; use selectively within core and across process boundaries, not an alternative to all synchronous calls |
| Web-queue-worker | Responsive web API, bounded durable long-running work outside request path | Extra worker lifecycle, leases and queue observability; strong complementary pattern |
| Serverless functions | Useful for bounded stateless tasks/static hosting | Runtime limits and persistent scheduler/graph/native solver constraints, network and costs to verify; not default core |
| Modular core plus computational sidecars | Local business invariants, isolate CPU/native processes and replace provider | Process startup, health, transport and resource budgets; proposed target |

S-118 practitioner monolith-first argument, S-119 documented microservice trade-offs, S-132 worker architecture. These are patterns, not proof of performance. A modular monolith describes the business core, not a requirement that renderer, database or routing engine execute in one process. A separate worker using the same release and business contracts is not automatically a microservice. Avoid a distributed monolith (independently running components requiring lockstep synchronous calls and shared undocumented tables). No Kubernetes, Kafka, service mesh, separate database per UI module or cloud-native dependency unless measured need. Use explicit extraction criteria: sustained measured bottleneck after tuning, separate operational/security lifecycle, mature stable boundary, independent scale or fault-isolation need, and proven deploy/test/recovery cost. Do not distribute a hard invariant solely for architectural fashion.

## 3. System context and container views (C4-inspired, proposed)

S-123 distinguishes context, containers and components. Here container means an application/data store, not necessarily Docker. Mermaid diagrams are conceptual, no actual deployed components.

### Context

```mermaid
flowchart LR
  O[Operations and dispatch staff] --> L[Lapioche control tower]
  F[Fleet, roster, warehouse and finance staff] --> L
  S[Simulation operator and auditor] --> L
  L --> R[Road routing / matrix provider]
  L --> B[Licensed map tiles and styles]
  L -. optional .-> X[Fuel, toll, weather or telemetry source]
  L -. future interface .-> E[External ERP / WMS]
```

No actual employees or customers; external integrations subject to authority/coverage/rights. Map tile requests originate from browser or controlled tile serving layer; no confidential cargo/driver metadata to public tile provider. Driver interface future or synthetic controls initially.

### Runtime/container candidate

```mermaid
flowchart TB
  U[Browser control tower] -->|Commands and queries| A[Modular backend API]
  A -->|Authorised snapshots and deltas| U
  U -->|Tiles and assets| T[Map tile origin / local archive server]
  A -->|Transactions, job records, outbox| D[(Relational spatial database)]
  W[Bounded job worker] -->|Claim jobs / submit results through contracts| D
  W -->|Route and matrix requests| R[Routing engine sidecar]
  W -->|Immutable problem / candidate result| V[Optimiser process or library]
  S[Durable simulation scheduler] -->|Validated commands| A
  S -->|Queue and clock via core persistence| D
  A -->|Approved adapter calls| E[External providers, optional]
```

Arrows represent logical interaction, not unrestricted table access. Worker and scheduler may share application library/transaction layer when same release or invoke authenticated internal commands if isolated; only owning modules write authoritative tables. Worker may claim owned job rows, never publish plans directly. Scheduler queue persistence through simulation owner, never bypass stock/fleet/roster logic. Same process vs dedicated worker decided by proof; no new broker required. Browser never connects directly to database or unrestricted route endpoint. Solver does not hold credentials to alter operational state. Tile origin can be local asset server or licensed external service. Backend may serve compiled static UI same origin for low-complexity local and hosted profiles. Transport and schema details Batch 10/11.

## 4. Bounded contexts and ownership

S-120/121 business capabilities, ubiquitous language, entities and aggregate boundaries inform this grouping. Bounded context is a semantic boundary, not necessarily a process. Map 16 modules to 10 candidate groupings; not an approved schema.

| Context | Modules | Authoritative responsibilities / exposed contracts |
| --- | --- | --- |
| Network | M03 | Facility/customer/location IDs, operating windows, service areas; location lookup |
| Distribution | M04, M05 | SKU/lot, stock/custody ledger, reservation, order and shipment demand; reserve/release/receive/allocate |
| Fleet | M06, M12 | Vehicle/trailer specs, inspection and maintenance eligibility; eligibility and asset status |
| Workforce | M07, M08 | Employee, credentials, shifts, leave and resource availability; qualification and roster checks |
| Planning | M09 | Immutable planning snapshot, candidate, validation and plan versions; propose/approve/publish |
| Execution | M10 | Trip, manifest, leg/stop progress, delivery outcome, proof and handover; depart/record outcome/close |
| Cost | M11 | Fuel/toll versions, consumption/receipt, estimated/accrued/reconciled ledger; evaluate and reconcile |
| Exceptions | M13 | Incident lifecycle, affected records, recovery coordination; acknowledge/propose/resolve |
| Simulation | M15 | Scenario, run clock, scheduled queue, RNG state, checkpoint; invoke same domain commands |
| Platform and views | M01,M02,M14,M16 | Identity, permissions, config/audit and derived map/KPI queries; views own no source business facts; separate internal identity vs view components |

Candidate aggregate roots: Order, StockReservation/lot balance or custody account, Vehicle, Trailer, DriverCredential/Shift, ResourceAssignment, PlanVersion, Trip, Incident, CostEntry and SimulationRun. Aggregate boundaries and concurrency design need Batch 10/13; avoid one giant Company aggregate. Use identities across contexts and explicit immutable DTOs or query results. Separate vehicle master availability/maintenance from committed assignment ownership; proposed shared reservation ledger owned by Planning/Execution resource-commitment component; Fleet and Workforce expose eligibility, not duplicate authoritative schedules. Define exact owner for each fact before schema. Distribution owns quantity ledger, Execution owns delivery outcome, Cost owns financial ledger. Projections are derived and can lag; cannot authorise operations. Ubiquitous terms order, shipment, load, plan, trip, stop, leg, actual vs estimated vs simulated must keep distinct meanings from B01/03. Do not expose ORM entity graphs across modules.

## 5. Internal architecture and dependency rules

S-122 ports/adapters and S-131 inward source dependency rule guide pragmatic design. Organise by business feature, inside feature use domain model/rules where complex, application use cases and ports, infrastructure adapters, transport/UI mapping. Composition root wires concrete dependencies. Domain code independent of HTTP, ORM, browser, map, external engine and system clock. Application layer coordinates policy, authorisation, transaction boundaries and module contracts. Infrastructure implements persistence/routing/solver/clock/event ports; transport maps validated request/response and auth context, no domain rules duplicated in controllers. Dependency source direction: outer -> inner, public module contracts only, no cycles, no import of another module internals. Do not mandate four empty layers for simple lookup CRUD, generic repository for every table, interface for every class, or abstraction before genuine variability/testability. Functional code acceptable for pure calculations; OOP for identity/lifecycle and invariants where helpful. SOLID as design guidance, not class-count target.

```mermaid
flowchart LR
  C[HTTP / simulation / CLI adapter] --> P[Application use cases and ports]
  P --> M[Domain model and rules]
  I[Database / route / solver adapter] --> P
  I --> M
```

Runtime calls can flow out through a port implemented in infrastructure; source code dependencies still inward. Candidate ports: Clock, RouteProvider, MatrixProvider, Optimiser, PriceSource, TelemetrySource, StockAvailability, ResourceEligibility, JobStore, EventPublisher; typed outcomes, no provider-specific SDK DTO leaking into domain. Use test fakes for domain/unit tests and contract tests against actual adapters before claiming compatibility. External providers require separate rate/timeout/rights. Shared kernel only stable IDs, units/time/value types and minimal errors/event contract; not generic utils dumping ground. Avoid premature base classes. Architecture tests enforce imports/dependency graph, ownership and adapter contracts; language-specific tool selection in 09/15.

## 6. Transactional workflows and consistency

Single relational database with module-owned tables/schemas, restricted access through module contracts; PostgreSQL/PostGIS candidate only. S-135 atomic transaction semantics; exact isolation/locking/constraints in 10. A cross-module orchestrating application use case is permitted to coordinate one local transaction for non-negotiable invariants; avoid distributed saga compensation for stock/driver double booking in initial core. DDD aggregates guide model, not a rule forbidding explicitly necessary local multi-aggregate transaction. Never hold locks during routing/solver network calls.

Dispatch publication dynamic view:
```mermaid
sequenceDiagram
  participant U as Dispatcher
  participant A as Planning API
  participant W as Worker
  participant R as Routing / solver
  participant D as Database
  U->>A: Request plan from input snapshot
  A->>D: Store immutable input and queued job
  A-->>U: Job ID
  W->>D: Claim job with lease
  W->>R: Matrix and candidate calculation
  R-->>W: Candidate and native status
  W->>A: Submit versioned result
  A->>D: Store independently evaluated candidate
  A-->>U: Candidate ready for review
  U->>A: Approve candidate + expected version
  A->>D: Begin, recheck current constraints, reserve stock/resources, publish, outbox
  alt All constraints and versions valid
    D-->>A: Commit
    A-->>U: Published plan ID/version
  else Conflict or failed validation
    D-->>A: Rollback
    A-->>U: Explicit conflict / invalid plan
  end
```

Validation before transaction may compute route/cost, then transaction rechecks versions and dynamic hard facts; if graph/price/eligibility change, policy determines stale rejection and re-evaluation. Atomically reserve order quantity, lot and asset/driver/trailer intervals and publish plan version/audit/outbox. No separate later commit for required reservations. Delivery outcome + stock custody movement + order accepted quantity and mandatory audit transaction; analytics notification asynchronous. Breakdown: block asset and record affected trip/incident atomically where possible, then long-running recovery proposal async; handover explicit, no compensating fake receipt. Choose authoritative synchronous transaction for hard facts, asynchronous projections for noncritical analytics, map and notifications. S-108 outbox retained: transaction includes event, publisher can redeliver, consumers deduplicate; do not claim exactly-once transport. S-106 selective event sourcing; current-state tables authoritative, event journal for audit/replay where required; no whole-system CQRS, read models only where useful. Derived map may display old plan with freshness/version, never approve stale plan. No two-phase distributed commit in candidate. SQL constraints, optimistic version, deterministic lock order and bounded retry to verify 10.

## 7. Worker lifecycle, real-time state and failure isolation

Use durable jobs with immutable input hash/run ID, ownership, state, lease/fence token, attempts, deadline/cancellation, result receipt and idempotency. Status queued/running/succeeded/failed/cancelled/stale, domain solver status separate. Claim by atomic DB operation, lease renew and expired claim recovery; late worker result rejected with fencing/version. Bounded worker pool and job admission, per-run quotas, queue age and backlog, separate CPU-heavy solver/routing work from API; no indefinite request thread, no unbounded threads or retry. CPU-bound native solver may need dedicated process for memory, crash and cancellation isolation; benchmark process versus library in 09/17. Database job queue initially candidate, use broker only if measured bottleneck/delivery topology justifies. Worker cannot overwrite operational state; commands validated by core. Scheduler single writer per run, pace and checkpoint per B07; may share worker binary but separate workload pool and lease to avoid starving commands. No browser-based virtual clock authority.

S-124/132 queue load levelling; S-125/133 circuit breakers and bulkheads. Timeout remote routing, bounded retry only for retryable/idempotent calls, jitter/backoff, circuit breaker for failing external dependency; no retry hard invalid inputs, no car/straight-line fallback. Resource limits reserve headroom for API/database, separate graph build from active demo. Flow control for 30 samples/virtual second, potential 1800/wall second at 60x; batch/coalesce display-only deltas, keep critical facts durable, slow virtual clock on backlog. Bounded live subscription queues, authorised snapshot with consistent cursor then deltas, sequence/version reconciliation, reconnect and explicit resync; transport choice deferred 11. S-137 telemetry: structured logs, metrics and trace correlation from command through job, routing and commit; run ID, plan/job/event IDs, duration/errors, queue depth/lag, DB pool and actual virtual speed; no secrets, precise sensitive location or unnecessary payload in logs. OpenTelemetry optional after scope measurement, not mandatory collector/backend stack. Technical logs distinct from business audit.

| Failure | Required behaviour |
| --- | --- |
| Routing unavailable | Existing published plan/history stays visible; new dependent plans blocked/unknown; retry bounded |
| Optimiser crash/timeout | Job failed or validated incumbent explicitly labelled, manual feasible workflow remains available where dependencies healthy |
| Scheduler crash | Recover durable event queue and checkpoint; resume paused, no time catch-up |
| Tile service outage / GPU context loss | Accessible operational list/details retained, map unavailable/stale |
| Database unavailable | No fake successful write; API not ready, show disconnected/read-only cached data only if authorised and marked stale |
| Browser/network disconnect | Server policy controls run; reconnect snapshot/deltas, no repeated mutation |
| Worker duplicate or stale completion | Fencing/version and idempotency reject duplicate effects |
| External data provider outage | Last verified inputs with freshness if policy permits; unknown not zero; no unsafe plan |

Single-host/database remains failure domain; process separation is not high availability. Backup/restore, disaster recovery, RPO/RTO and security review in 16/17. No production resilience claim.

## 8. User interface and deployment forms

| Form | Fit and limitations |
| --- | --- |
| Browser-based web application | Leading candidate: MapLibre ecosystem, multiple roles, shareable demo, central state, familiar web stack. Requires suitable browser/GPU and backend, not automatically offline. |
| Browser UI served locally | Same UI and core on target laptop or local host; loopback-only demo can operate without internet if all assets/data/routing/solver local. Setup and runtime hardware still required. |
| Hosted web | Recruiter access and multi-user demo; server budget, persistent workers/storage, rate limits, auth, isolation and map/routing rights. Small hosted fixture may differ from full local demo and must label scope. |
| PWA | Cached UI/install-like experience; service worker lifecycle browser-controlled (S-138), not continuous company simulation or full offline domain authority. Optional read-only cached assets subject to rights. |
| Native desktop UI | Local operation but map renderer/web integration and duplicate UI/packaging burden; no demonstrated benefit for core. |
| Electron wrapper | Web UI in desktop shell, bundled Chromium and native IPC; S-127 requires sandboxing/context isolation, narrow IPC, no Node integration for untrusted content. Packaging size and updates unmeasured. |
| Tauri wrapper | OS WebView and native core/capability IPC S-128/129; potential wrapper, OS webview/GPU variability and Rust/toolchain/sidecars/signing burden unmeasured. |
| Browser-only static app | Cannot own durable concurrent business transactions and server scheduler as required; limited UI prototype only. |

Recommend web-first responsive desktop-class browser workspace with same backend deployable locally and optionally hosted. Do not commit to installer, PWA, Electron or Tauri before proof. No desktop duplication, no permanent browser background worker. Initial local single-user demonstration can still use synthetic role logins and validate permission boundaries; no public anonymous mutation. Localhost not inherently secure: loopback bind, origin/CSRF policy, authenticated commands, no arbitrary file access or external exposed DB/routing port. Hosted same-origin HTTPS, auth and scoped sessions, secrets server-side, no privileged public demo; isolate each user scenario or use read-only demo until resource limits and reset tested. Cloud vs local profiles share code and migrations, not silent feature divergence. Public demo availability and budget not approved.

## 9. Infrastructure, packaging and repository plan

Candidate monorepo, one coherent release and version lock: apps/web, apps/api (composition and HTTP), domain/application modules (language-appropriate feature folders), workers (entrypoints and computation), adapters (route/solver/price/telemetry and persistence), contracts, migrations, tests (unit/integration/contract/e2e/benchmark), ops (compose/config/runbooks), docs, fixtures (small synthetic), scripts (repeatable setup). This is a conceptual layout, not directories created. Use stack-native conventions, avoid separate duplicate source packages and premature code generation. Keep data archives/graph/large benchmark outputs out of normal Git; manifest hashes/version/license and approved storage/retrieval. Never commit credentials or real personal records. S-136 concise decision records, existing D-register remains single register; approved architecture decisions can link detailed ADR when justified, no redundant competing ledger.

Deployment profile candidate: API+compiled UI, relational spatial DB with durable volume, worker/scheduler, local routing service with prebuilt graph, tile origin/archives. Docker Compose S-126/134 candidate for repeatable dev and single-host demo; healthchecks, readiness (schema and necessary dependencies), liveness (process), migration once with lock, startup ordering, clean shutdown/drain, durable volumes, pinned image digests and graph checksums. Compose does not guarantee availability or eliminate platform-specific overhead. Alternative native scripts/local services if measured Windows/Docker/WSL overhead or licensing unacceptable. No Kubernetes, Redis, external broker, cache, cloud, container registry or CI service committed. Separate dev/test/demo databases and credentials; disposable tests, explicit demo reset scope. Env-specific config outside source S-130; secrets via suitable store or injected secret, redact diagnostics; no client secret. Minimise port exposure, loopback local and private service network, least privilege DB accounts, provider allowlist/timeout. Backup and restore runbooks, clean upgrade/version compatibility and rollback policy; DB migrations may require forward fix/restore rather than blind binary rollback. Host resources actual target unknown, measure cold startup, RSS/CPU/disk/GPU, graph build/serve, idle/active costs, local setup friction and packaging; 09/17. No downloads, setup, deployment or tests run.

## 10. Proof gates and trade-offs

| Gate | Proposed acceptance evidence | Trace |
| --- | --- | --- |
| G08-01 | Context/container/ownership and FR mapping reviewed; every authoritative fact has one owner, no module equals mandatory service | NFR-11, FR-01–16 |
| G08-02 | Dependency graph tests reject cycles, domain->framework imports and private module access; simple use case tested without provider/DB | NFR-11 |
| G08-03 | Publish valid plan atomically; fault injection and concurrent stale approvals no partial stock/resource writes | FR-09-04/05, NFR-01/05 |
| G08-04 | Delivery/custody/order update atomic; projection lag and duplicate notification no duplicate mutation | FR-04-04, FR-10-03, NFR-05 |
| G08-05 | Worker lease/cancel/crash/timeout/stale result, no direct business mutation and API remains responsive under bounded solve load | NFR-04/09/10 |
| G08-06 | Replace route/solver/clock test adapter through same port, contract and failure semantics; no real provider assumption | NFR-09/11 |
| G08-07 | Simulation restart/pause and shared command validation, no cross-run write or duplicate clock owner | FR-15-01–05 |
| G08-08 | Map snapshot/deltas with permission scope, reconnect and bounded backpressure under 1x/60x; map failure table fallback | FR-02-02/05/06, NFR-02/03/06/09 |
| G08-09 | Local fresh setup and restart with pinned configs/volumes/migrations; no internet proof only if all required assets/services local | NFR-05/12 |
| G08-10 | Hosted or local profile security, secret handling, blocked direct service access, negative auth tests, reset isolation | NFR-06/14 |
| G08-11 | Trace one dispatch/incident through command/job/commit/notification with metrics/logs and no secret leakage | NFR-10 |
| G08-12 | Measure target resource budget, UI latency, graph/solver/scheduler and startup; compare library vs process and local vs hosted with equal scope | NFR-02/03/04/12 |
| G08-13 | Restore from backup and version compatibility, failed migration/startup explicit, documented recovery; no HA claim from single host | NFR-05/09/12 |

Gates planned only. For G08-01 trace module IDs M01–16; individual requirements in catalogue, not a single FR-01–16 ID range. Thresholds inherited B03 provisional; proof in 15–17. Do not extract services without evidence and explicit approval.

## 11. Risks and decisions

R-56 module boundaries erode into shared data and circular dependencies; enforce contracts and ownership tests. R-57 incorrect transaction boundaries cause partial cross-module commits; orchestrate local atomic hard invariants and version rechecks. R-58 CPU/native worker or accelerated simulation starves API/database; bounded pools, admission, resource measurements. R-59 job leases/retries or scheduler duplicate ownership corrupt state; fencing and idempotency. R-60 web/desktop/local/hosted divergence and installer scope; web-first shared deployment and explicit profile proof. R-61 startup/migration/volume/graph mismatch and unverified rollback; version manifest, readiness and recovery tests. R-62 local or hosted demo insecure by default, leaks secrets/cross-run state; authenticated scoped APIs, private network, least privilege. R-63 premature microservices/brokers or excessive clean layers overwhelm development; evidence-based extraction and pragmatic module design. Proposed accountability domain/architecture engineer, platform/security and QA; likelihood/residual risk unmeasured, all open.

D-038 propose modular monolith business core with bounded compute workers and provider adapters, no premature microservices. D-039 propose business context ownership and inward dependency rules with feature-based structure, pragmatic DDD/ports. D-040 propose local atomic domain transactions, durable jobs/journal/outbox and selective async projections, independent validation. D-041 propose browser-first, local and optional hosted profiles with same core, defer desktop wrapper. D-042 propose monorepo/coordinated release, Compose/native setup alternatives and 13 proof gates before final infrastructure commitments.

## 12. Evidence limits and continuation

21 new opened references; initial bulkhead fetch failed then alternate en-us URL succeeded. Microsoft and Docker guidance are architectural references, not endorsements of those platforms. PostgreSQL current docs resolve to version 19, not chosen. Electron/Tauri latest/v2 pages mutable; exact versions and licences pending. No native packaging, webview/GPU, database isolation, provider, cost, real traffic, measured performance, runtime tests, stakeholder interviews or deployment proof. No code, data acquisition, services activated or purchases. Diagrams are proposed and must be reconciled with approved requirements/architecture after feasibility. Batch 08 ready for owner review. Next Batch 09 technology stack comparison: Java/Spring Boot, C#/.NET, Python/FastAPI or Django, TypeScript/Node, frontend options, database, native solver integration, development/testing tooling, career alignment, support/licensing, hardware and deployment. No stack selection until evidence and owner decision. See [decisions](../DECISIONS.md), [risks](../RISK_REGISTER.md), [live state](../../CONTINUATION_STATE.json).


## 13. Progression receipt

Owner 'next' after Batch 08 review and Batch 09 preview interpreted as acceptance of bounded research for progression and authorisation of Batch 09 only. D-038–042 remain PROPOSED. See [Batch 09](09_OPTIMAL_TECHNOLOGY_STACK.md).
