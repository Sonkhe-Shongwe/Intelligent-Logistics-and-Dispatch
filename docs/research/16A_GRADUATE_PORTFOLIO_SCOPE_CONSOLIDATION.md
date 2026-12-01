# Batch 16A | Graduate portfolio scope consolidation

**Current interpretation notice (D-155, 1 December 2026):** Historical research preserved. Local interview core, online geographical services and explicit outage mode; no billing or mandatory public host. See [current directive](../specification/GEOSPATIAL_AND_R0_DIRECTIVE.md), [verification](../specification/VERIFICATION_AND_SECURITY.md) and [phase workflow](../specification/PHASE_WORKFLOW.md).

Date: 2026-11-28. Bounded package accepted for progression only after owner 'next'; live state governs. Internal synthesis of Batches 01–16, not a new external research survey or implementation. Owner clarified this is a graduate CV project to demonstrate in interviews, requested uncomplicated login and a controllable database, asked about easy deployment, and replied "okay i agree with you next" to the local-first, simple username/password, single deployable application and cloud-ready recommendation. Interpret this as approval of direction, acceptance of Batch 16 for progression only and authority for this consolidation. No provider selection, expenditure, deployment, prototype, installation or implementation approved.

## 1. Product objective and boundaries

D-084: graduate portfolio demonstration first, enterprise-inspired engineering with controlled fictional operations. D-085: revise D-053's no-authentication direction; simple genuine local username/password with seeded fictional accounts, no registration, email verification, OAuth, OTP or external authentication provider prerequisite. No mandatory external account setup remains binding. D-086: locally controllable data, one coherent deployable application and optional online demonstration with the same codebase; no required cloud database, identity provider or split frontend/backend hosting. Hosting is design readiness, not permission to deploy. D-054 brand and D-069 theme flexibility remain. No real customers, employee records, GPS fleet or real-road dispatch. Actual recruiter is a demonstration user, not an employee of a real company.

Keep the [company hypothesis](../company/PRODUCT_VISION.md) provisional: fictional own-product beverage distribution, national geography, 150 vehicles and 450 employees are scenario scale candidates rather than required load or confirmed facts. Prior B01–16 evidence remains useful. Historical auth/no-login assumptions are superseded where inconsistent; legal applicability and all unexecuted gates remain open.

## 2. Actors and use cases

One integrated control tower, not ten separate apps. Functional actors describe business responsibility; exact account roles and permission matrix remain proposals. A driver is simulated initially, not a real mobile user. The owner is the live demonstrator and an interviewer may observe or explore a separately controlled hosted demo.

| Actor | Candidate use cases | Portfolio focus |
| --- | --- | --- |
| Operations manager | UC-01 national overview, UC-12 compare plans, UC-13 performance | Showcase |
| Dispatcher | UC-02 live map, UC-03 create order, UC-04 optimise, UC-05 allocate, UC-11 recover | Showcase |
| Fleet manager | UC-08 maintain vehicles and availability | Supporting |
| Roster coordinator | UC-06 scheduling, UC-07 conflict detection | Showcase |
| Warehouse controller | UC-10 stock, shipment, load and receipt | Supporting |
| Finance analyst | UC-09 dynamic fuel/operating cost | Showcase |
| Simulation operator | UC-14 run working day, UC-15 replay/reset | Showcase |
| Driver | Record synthetic journey outcomes through simulation | Simulated |
| Administrator | Manage local seeded accounts, configuration and scoped reset/backup | Supporting |
| Auditor/viewer | Inspect audit trail and metrics | Optional |

Source: [B03 discovery](03_FUNCTIONAL_DISCOVERY.md), [requirements](03_FUNCTIONAL_REQUIREMENTS_CATALOGUE.md), [B14 UX](14_SCREEN_AND_INTERACTION_CATALOGUE.md). UC IDs here are demo shortlist references, not new approved FR IDs. Account roles may be fewer than business actors (e.g. manager, dispatcher, administrator); enforce actual server permissions if role-specific features are included. A cosmetic role switch is not authorisation. No public shared admin credentials.

## 3. Proposed scope and priorities

Preserve 92 proposed FR and 14 NFR in B03, not a commitment to implement all. Batch 18 must map accepted scope to stable FR IDs, rules, tests and deferred reasons. Proposed priority:

| Tier | Capability | Trace to previous research |
| --- | --- | --- |
| Showcase | Interactive national map, route/vehicle selection, filters and real-time synthetic movement | M02; B04/05/07 |
| Showcase | Feasible dispatch, manual/baseline vs optimised plan, explicit unserved orders, independent validator | M09; B05/06/13 |
| Showcase | Roster availability, qualification and overlapping-assignment rejection | M07/08; B10/13 |
| Showcase | Dynamic fuel and operating cost estimates, source/version and reconciliation | M11; B12/13 |
| Showcase | Breakdown, impacted deliveries, recovery plan and preserved history | M12/13; B06/07/13 |
| Showcase | Seeded simulation, accelerate/pause/step, replay and safe reset | M15; B07/11 |
| Supporting | Minimal company network, fleet, workforce, products, stock, order and shipment management | M03–08/10; B01/03/10/13 |
| Supporting | Command centre, analytics, audit, configuration, login and recovery | M01/14/16; B11/14–16 |
| Deferred | Real GPS, live driver/customer portal, full ERP/WMS/payroll/accounting, multi-tenant production, HA/distributed services, complex identity federation, mandatory paid integrations | B02/03/08/12/16 |

No downgrade to correctness: preserve stock custody, versioned plans, resource reservations, deterministic simulation, explicit unknown/unserved outcomes, currency precision, source attribution, transactional writes, idempotency and isolation. A complete workflow matters more than module count. Map coverage, truck legality and realistic scale remain unproven. Real-time simulation is not physical GPS or a calibrated digital twin.

## 4. Proposed interview walkthrough and evidence

Ten-minute illustrative sequence (not measured): 1 minute business introduction; 2 map and telemetry; 2 dispatch and constraints; 2 inject breakdown and recover; 1 fuel and cost comparison; 2 technical explanation. A short fallback should work without network or cloud credentials. Core golden path: launch -> sign in using a fictional local account -> inspect fleet/roster/orders -> compare feasible plans -> publish -> advance virtual clock -> inject breakdown -> reject unsafe replacement or publish validated recovery -> inspect cost and audit -> reset selected scenario safely. Also demonstrate invalid plan rejection, not only happy path. Show actual test/run receipts, benchmark conditions, limitations and code explanation. CV claims must follow implemented and verified evidence only.

Competencies: domain modelling/OOP (B03/10/13); algorithms and constraints (B05/06); transaction design (B10); APIs and async/realtime (B11); geospatial/UI (B04/14); testing, security and reproducibility (B15/16). Complement PilotODIN rather than duplicate analytics and ML. Proposed evaluation weights: engineering depth 30%, demonstration value 25%, feasibility 20%, business realism 15%, career relevance 10%. Qualitative rubric, not measured scores or approved weighting.

## 5. Deployment and database candidates

Leading simplicity candidate, not stack approval: React/TypeScript compiled and served by ASP.NET Core, C# modular monolith, ASP.NET Core Identity with cookie-based same-origin login, EF Core, SQLite local database, optional DB Browser for SQLite, Docker packaging candidate and a single hosting provider (Railway/Render comparator). Local launcher must start only owned dependencies, verify readiness, open UI, shut down safely. No external account required for local operation after setup; no claim of fully offline map/routing or self-contained installation before proof. One database file plus journals/related state and assets may exist; safe online backup or coordinated closed/checkpointed backup, never copy only a live main file blindly. One writable application instance with persistent storage is the initial hosted candidate; no autoscaling multiple independent SQLite writers or ephemeral disk. PostgreSQL/PostGIS remains first fallback when spatial queries, transaction/concurrency or workload tests justify it. Django/SQLite remains simpler alternative if C# integration fails, not a new selected stack. B09/B10 remain comparative evidence; their PostgreSQL-first assumptions need re-evaluation, not silent deletion. Database schema namespaces, RLS, exclusion constraints, spatial types/indexes and numeric/time semantics must be translated and verified for actual provider rather than assumed portable.

Map tiles/fonts/style and road graph assets may be separate local resources or processes, not separate paid services. Quantify footprint and compute before packaging; regional graph or bounded fixture may be appropriate only with explicit scope review, not falsely labelled nationwide routing. No map/routing provider selected. No host price verified here. Compare exact persistent volume, runtime RAM, CPU, disk, egress, backups, sleep/cold start, asset licensing and monthly cap in B17.

Security boundary: B16 no-login threat analysis retained as historical local baseline. Simple genuine local authentication and hosted readiness change threat assumptions. Use established framework password hashing/session, no custom crypto; no self-registration, real employee data or hard-coded credentials in Git/public demo. Enforce authorization, CSRF, session expiry, cookie settings and login rate limits; persistent key storage for hosted restarts; HTTPS on host; scope all read/write/subscription/reset actions. Hosted candidate must be isolated per visitor or read-only, with separately protected owner admin and bounded compute; anonymous public writes excluded. Hosting is optional; local loopback remains preferred for interview. No hosted service activated. Review B16 gates and add authentication/hosted isolation gates rather than declaring compliance. B16 legal and rights gaps remain open.

## 6. Batch 17 handoff and acceptance questions

| ID | Proposed proof / investigation | Evidence required before selection |
| --- | --- | --- |
| F17-01 | Local startup and login | Fresh target-machine setup, simple launcher, seeded accounts, no external auth dependency |
| F17-02 | Database provider fit | Identical SQLite and PostgreSQL candidate fixtures; foreign keys, transaction rollback, money/time, competing writes, no double booking, busy/retry behaviour, bounded telemetry throughput and backup/restore |
| F17-03 | Geospatial and routing | Actual graph/tiles sizes, import/build/startup footprint, route/matrix latency and coverage limitations, offline asset rights |
| F17-04 | Solver and simulation | Same seeded workload baseline vs improved plan, independent feasibility checks, unserved counts, latency, CPU/RAM and queue lag |
| F17-05 | Map and interaction | Target laptop viewport, WebGL capability, map/list consistency and real update responsiveness |
| F17-06 | Hosting | Same build, persistent data and keys, HTTPS, restart/redeploy/backup, isolation, rate limits, no public admin or writes without permission |
| F17-07 | Cost | Current official provider pricing, resource/currency assumptions, optional services and conservative monthly estimate, owner-approved budget before spending |
| F17-08 | Delivery | Vertical-slice milestones, dependency/effort range, interview rehearsals, evidence checklist, fallback demo |
| F17-09 | Security and rights | Applicable B16 gates plus login/logout, session/CSRF, failed login throttle, denied access, cross-scenario reset and hosted isolation; no real-data use |

All NOT_RUN. B17 research may document official sources and a measured proof plan; actual installs, acquisitions, prototypes, hosted tests and spend require separate explicit scope. No hardware/hosting performance, costs, legal compliance or completed application claim here.

## 7. Exit review

B01–16 evidence retained; B03, B09, B10, B11, B14, B15, B16 require future design reconciliation under the new scope. This consolidation is based on repository evidence and explicit owner direction, not a fresh external source audit. B16 closed for progression only; its unexecuted gates remain. Proposed feature tiers, actor/account mapping, stack choices and exact proof criteria await review. No existing FR IDs deleted. Next: owner accepts this bounded consolidation and authorises B17 research. B18 remains the master specification; implementation not authorised.

See [decisions](../DECISIONS.md), [risk register](../RISK_REGISTER.md), [master plan](MASTER_RESEARCH_PLAN.md), [live state](../../CONTINUATION_STATE.json).

## Progression receipt
Owner 'next' after B16A review authorises Batch 17 public research and accepts this bounded consolidation only. D-087–089 and exact actor/feature priorities remain PROPOSED; D-084–086 remain APPROVED. See [B17](17_TECHNICAL_FINANCIAL_AND_DELIVERY_FEASIBILITY.md). No implementation, installation, prototype, deployment or expenditure approved.
