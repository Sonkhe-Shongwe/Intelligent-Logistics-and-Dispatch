# Batch 09 | Optimal technology stack

**Current interpretation notice (D-155, 1 December 2026):** Historical research preserved. MapLibre/OpenFreeMap and conditional HeiGIT candidates supersede offline-only delivery. Remaining stack choices retain conditional status. See [current directive](../specification/GEOSPATIAL_AND_R0_DIRECTIVE.md), [verification](../specification/VERIFICATION_AND_SECURITY.md) and [phase workflow](../specification/PHASE_WORKFLOW.md).

Date: 2026-11-28. Status: bounded package accepted for progression 2026-11-28 by owner 'next' following Batch 09 review and Batch 10 preview; live state governs status; no proposed decisions approved. Owner "next" following Batch 08 review and Batch 09 preview authorises this research and acceptance of Batch 08 bounded package for progression only. No stack, package, purchase, prototype, deployment or implementation approved.

## 1. Scope and criteria

D-001–004 owner direction and D-014–042 proposals, [functional catalogue](03_FUNCTIONAL_REQUIREMENTS_CATALOGUE.md), [Batch 06](06_ALGORITHMS_AND_INTELLIGENT_DISPATCH.md), [Batch 07](07_REAL_TIME_SIMULATION_AND_DIGITAL_TWIN.md), [Batch 08](08_APPLICATION_ARCHITECTURE_AND_SYSTEM_DESIGN.md). Evaluate complete ecosystems for proposed web-first modular core, local transaction boundaries, map, heavy routing/solver jobs, durable simulation and reproducible demo. Career aim: complementary graduate software engineering portfolio, not a promise of employment or assumed skill. Company scale, hardware, actual developer proficiency, budget and implementation dates not approved. Sources S-139–176 (38 opened references) plus earlier map/routing/solver sources S-039–064, S-065–082, S-083–098 and architecture sources. Documentation evidence only. No benchmark or code execution. Never select a stack by popularity alone.

## 2. Backend alternatives

| Ecosystem | Coherent stack candidate | Benefits | Trade-offs |
| --- | --- | --- | --- |
| C# / .NET | ASP.NET Core, EF Core/Npgsql/NTS, SignalR, worker host, OR-Tools .NET | Typed domain, decimal, established DI/API/OpenAPI/worker lifecycle, direct native solver bindings and PostGIS integration | Native runtime/ABI and package compatibility, learning, explicit durable job/transaction semantics |
| Java | Spring Boot, Spring Modulith candidate, JPA/Hibernate Spatial or JDBC, WebSocket/SSE, OR-Tools Java or Timefold | Mature modular domain ecosystem, strong typing, direct solver options, explicit architecture verification | JVM and build/toolchain overhead to measure; JDK distribution/Boot/solver dependency compatibility, framework learning |
| Python | FastAPI, Pydantic, SQLAlchemy/Alembic, psycopg/GeoAlchemy candidate, worker process, OR-Tools Python | Rapid modelling, optimisation/data ecosystem, easy experimental code | Runtime typing discipline, CPU isolation and durable queue; FastAPI BackgroundTasks is not reliable long-running execution |
| Python alternative | Django, GeoDjango, Django ORM, API framework/worker | Integrated admin/auth/ORM and transaction support | Adapt to complex SPA, realtime and domain-centric workflows; avoid unnecessary admin-driven design |
| TypeScript / Node | NestJS, PostgreSQL driver/ORM or SQL, realtime gateway, worker process and VROOM/OR-Tools adapter | Shared language with UI, modular DI, async I/O | OR-Tools official installation list does not include JS; additional service/native integration or different solver; avoid blocking event loop |
| Go | HTTP service, explicit SQL driver, goroutines and separate optimiser adapter | Simple compiled service and concurrency facilities | Extra solver integration, less direct evidence for this career target, ecosystem choices and learning unverified |

S-139–159 document representative foundations, not all named libraries or exact compatibility. Do not treat compiled languages as guaranteed faster, or a Python wrapper around native C++ as inherently slower at solve time. Compare end-to-end and language-specific model construction. C# and Java both support object-oriented and functional techniques, neither guarantees correctness. Use one primary backend language, one frontend language; do not add Python merely because it is popular in data science. Existing Valhalla C++ service is an external boundary, not a mandate to learn C++. C# recommendation is independent of Microsoft cloud or SQL Server.

## 3. Weighted provisional decision matrix

Weights proposed: domain/transactional correctness and maintainability 25%; solver/geo integration 20%; realtime/worker model 15%; solo delivery/learning effort 15%; career relevance 15%; lifecycle/portability/licence predictability 10%. Scores 1 weak, 2 substantial gaps, 3 viable with additional work, 4 strong with caveats, 5 very strong documented fit. These are ordinal engineering judgements aggregated by sum(weight*score/5), not measured utility/performance, vacancy counts or owner preferences. Each candidate uses the same proposed React/MapLibre/PostgreSQL baseline where practical; no measured hardware comparison.

| Candidate | Domain 25 | Solver/geo 20 | Realtime 15 | Delivery 15 | Career 15 | Lifecycle 10 | Weighted /100 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C# / ASP.NET Core | 5 | 5 | 5 | 4 | 5 | 4 | 95 |
| Java / Spring Boot | 5 | 5 | 4 | 3 | 5 | 4 | 89 |
| Python / FastAPI | 4 | 5 | 4 | 5 | 4 | 4 | 87 |
| Python / Django | 4 | 5 | 3 | 4 | 4 | 4 | 81 |
| TypeScript / NestJS | 4 | 2 | 5 | 4 | 5 | 4 | 78 |
| Go | 4 | 2 | 4 | 3 | 3 | 4 | 66 |

Rationale: C#/Java both high domain and native solver fit; C# SignalR/worker ecosystem reduces custom integration, Java Modulith/Timefold can narrow or reverse lead if constraints or existing fluency dominate. Python strongest provisional iteration speed but more explicit type/runtime discipline; Django integrated admin not our main workflow. NestJS strong modular/real-time, reduced direct solver score, VROOM can improve if selected. Go viable but separate solver/portfolio relevance evidence weak. Career score 5 for C#/Java/TS is qualitative from limited BBD and OfferZen evidence, not a market-wide ranking; 4 for Python, 3 for Go reflects evidence strength and project career objective. All lifecycle scores 4 because exact lockfiles, dependencies and packaging unverified. Delivery score is general ecosystem judgement, not assessed user proficiency. Scores may reasonably vary one point per criterion (4–5 points for heavier weights). Sensitivity: if C# delivery falls from 4 to 2, score 89 ties Java; if solver/geo falls from 5 to 3 due to packaging or capabilities, score 87 ties FastAPI. If Python proficiency is high or Java is strategic requirement, revisit. Hard gate overrides ranking: native solver support, actual target hardware, licence/redistribution, required transaction and map/worker proof must pass. No approved winner. Recommend C# first proof, Java primary alternate, Python focused fallback, not a multi-language core.

## 4. Career alignment

S-175 BBD official graduate programme explicitly mentions C#, Java, JavaScript, databases and full-stack development as examples of exposure; no exclusive language requirement or 2028 intake guarantee. S-176 OfferZen 2025 report identifies ASP.NET narrowly leading respondent framework usage, with React and Node.js close, and growing backend interest in Spring Boot. Survey usage/preferences, self-selected community respondents, not job postings or demand statistics. 2026 OfferZen salary/benefits report surfaced but no equivalent framework breakdown verified; no claim that 2025 is latest available data. Electrum official Workable posting and Entelect graduate page returned cache misses; not counted as inspected evidence or proof of requirements. No vacancy search recommendation or application initiated. Candidate stack gives transferable evidence: statically typed business modelling, API/security, PostgreSQL/SQL, transactions, algorithms, concurrency, web UI, tests and deployment. Portfolio should demonstrate independently defensible implementation, not list unverified skills or results. Prior CV/pinnacle planning does not commit a language. No salary claims.

## 5. Recommended provisional full stack

| Layer | First candidate | Alternatives / boundaries |
| --- | --- | --- |
| Primary backend | C# on .NET 10 LTS, ASP.NET Core Web API | Java 21/25 supported OpenJDK distribution + compatible Spring Boot; Python FastAPI fallback |
| Domain | Feature-based modules, typed records/value objects, explicit invariants | No framework in domain, no generic repository for every table |
| API | REST JSON, ASP.NET Core OpenAPI, validated DTOs, typed client generation candidate | Protocol details 11 |
| Persistence | PostgreSQL 18 supported line + compatible stable PostGIS | 17 if extension/hosting compatibility requires; 19 only after compatibility proof |
| Data access | EF Core 10 + Npgsql 10 + NetTopologySuite | Parameterised SQL for specialised spatial/locking/bulk queries, migrations owned by core |
| Optimiser | OR-Tools .NET RoutingModel; CP-SAT candidate for roster | VROOM sidecar, Timefold on JVM alternate, native process isolation |
| Routing | Valhalla, pinned external service/graph | B05 alternatives behind RouteProvider |
| Simulation | C# explicit scheduler, PriorityQueue with deterministic composite priority, durable queue | SimSharp only if justified; simulation rules not coupled to framework |
| Background jobs | .NET Worker/BackgroundService with DB-backed lease/queue | Separate process for native solver if proof needs it; external broker deferred |
| Realtime | SignalR with authorised snapshot/delta recovery | SSE/WebSocket comparison Batch 11; no durable delivery by default |
| Frontend | React + TypeScript strict + Vite, supported Node LTS for build | Angular, Vue; no SSR required for private control tower |
| Map | MapLibre GL JS, GeoJSON operational layers, OpenFreeMap exploratory / PMTiles local archive | deck.gl only if measured need; prior B04 licence/asset gates |
| UI | Material UI core theme candidate, custom dark tokens and semantic CSS | Accessible headless components or other library after 14; avoid paid grid features without licence |
| Client server state | TanStack Query, local UI state; explicit live store/delta integration | No Redux or other global store unless complexity requires |
| Charts | Apache ECharts candidate; semantic data table alternative | Other chart libraries after UX needs; no duplicated metric calculations |
| Security | ASP.NET Core Identity or established OIDC provider candidate; server policies/scoped auth | Exact auth/session/CSRF approach 16, no custom password crypto |
| Testing | xUnit candidate, ASP.NET integration harness, PostgreSQL/PostGIS via Testcontainers or isolated local DB, Playwright, frontend unit test runner candidate Vitest | Exact versions/test strategy 15; test real database semantics |
| Development | VS Code + dotnet CLI or Visual Studio if eligible, Git/GitHub, npm lockfile | IDE licence/availability unverified; avoid required paid tools |
| Deployment | Docker Compose or native local services; same-origin compiled SPA served with backend or reverse proxy | Private local/hosted profiles, no cloud/installer selected |
| Diagnostics | Structured logging/metrics, OpenTelemetry candidate | No mandatory collector or paid monitoring |

No exact patch pinning now because package compatibility and implementation timing unknown. S-139 official policy updated Nov 10 2026 lists .NET 10 LTS active until Nov 14 2028 and .NET 8/9 out of support Nov 10 2026. Choose supported servicing patch at build; no need to chase new major .NET 11 just for novelty; re-evaluate support as delivery date approaches. S-141 cached NuGet 9.15.6755 targets .NET 8 or higher per metadata, not evidence runtime works on .NET 10 Windows/Linux; S-142 Windows docs require x64 VC++ redistributable and contain old SDK examples. Don't install unsupported SDK merely to follow outdated instructions. Test exact managed/native package RID (win-x64, linux-x64, target architecture), glibc/musl, native load, cancellation, architecture and licences; default Linux base compatible with native dependencies rather than Alpine assumption. S-145/146 EF/Npgsql 10 and NTS candidate; use explicit CRS/units, geography where needed, verify SQL translation rather than assume in-memory geometry gives metres. S-168 PostgreSQL 18 supported to November 2030; new 19 not mandatory; S-169 development manual is not stable release selection. Verify actual PostGIS/GEOS/PROJ and image compatibility. S-157 Node 24 and 26 listed LTS; choose one supported by exact Vite/React dependencies; Node is build-time only if static SPA served by backend. No prerelease production dependency. No package downloaded.

## 6. Frontend and UI engineering

React candidate fits rich component-based map and dense operational workspace, broad ecosystem and SA evidence S-160/176. Angular strong integrated architecture, typed templates/DI and formal release cadence S-161; good alternate if structure outweighs learning. Vue component/reactivity model S-162 good ergonomic alternate, less direct local evidence here. Svelte/SvelteKit and Blazor considered but not researched at primary-doc depth; defer rather than claim inferior. Next.js SSR/SEO not a requirement for private authenticated dashboard; Vite SPA reduces server runtime count. TypeScript strict (S-164), runtime validation at API boundary still necessary, no any escape for domain contracts. Define stable typed DTO and generate or verify client contract, no duplicate hand-maintained divergent schemas.

MapLibre imperative map lifecycle managed by a small adapter/component: one map instance, event cleanup, layer/style reattachment, stable IDs and selection, batched deltas and independent animation, not React re-render every position. Query cache handles server snapshots; live updates applied to bounded map store/projection with versions, reconnect/resync; cache is not authority. Material UI dark theme S-166 provides foundation but exact Lapioche design tokens, accessibility, table/virtualisation, keyboard and reduced motion in 14; verify MUI X tier before choosing grid features. ECharts S-167 potential time-series/comparison, include accessible text/table and server-derived KPI values. Avoid unnecessary dependency stack, duplicate chart and CSS libraries. Frontend tests for filter selection, stale state, permission-sensitive UI, route overlap and error/empty/loading, Playwright browser flow; server enforces access regardless of hidden controls.

## 7. Backend and data design consequences

ASP.NET Core DI composition root, feature-oriented projects/folders with dependency checks, application use cases and domain value objects. EF Core scoped DbContext per unit of work, never share across concurrent worker operations; transaction scope orchestrates stock/resource/plan and delivery/custody; explicit lock/version/isolation and retry design 10. S-147 manual transactions and execution-strategy caveats; do not retry arbitrary non-idempotent side effects. Use database constraints and independent validation, not ORM alone. Exact numeric money (decimal and documented rounding; solver scaled integer), explicit timestamps/UTC and virtual time, coordinates canonical lon/lat, physical units, no floating-point currency. SQL for geospatial/indexed/conditional writes when ORM insufficient, parameterised, query plan inspected. No NoSQL source-of-truth or separate analytics warehouse needed initially. MySQL/SQL Server viable relational alternatives; PostgreSQL selected for first evaluation because prior PostGIS and open deployment fit, not a comparative performance proof. SQLite good small isolated fixture/test utility, not substitute for actual PostgreSQL integration tests or full multi-user geospatial operations.

Worker host uses IHostedService/BackgroundService lifecycle (S-143) and cooperative cancellation, with durable database jobs and per-run fenced ownership from B07/B08. Unexpected stop may bypass shutdown hook, so persist each committed fact. CPU-heavy native solver isolated in bounded worker/process, no Task.Run per API request or unbounded parallelism. SignalR S-144 supports negotiation but reconnect, auth revocation, durable cursor, queue cap and snapshot semantics application-owned. Candidate .NET solution with domain/application/infrastructure/API/worker/test projects as needed; don't create dozens of empty projects. Native binding packaging and language interoperability are hard gates. No separate Python service until requirement proven and owner approved. Java alternative can use Spring Modulith validation (S-150), choose compatible Boot and Java LTS distribution (S-149/151) and OR-Tools Java/Timefold; compare exact packages. FastAPI alternative requires separate durable worker and transaction handling (S-152/153), not background task alone. NestJS module boundaries S-155 and Node worker threads S-156, no official JS solver binding in S-140.

## 8. Licence, cost and reproducibility

Core candidates commonly open-source but no complete licence inventory yet; prior OR-Tools Apache-2.0, Valhalla MIT, MapLibre BSD-style and OSM ODbL records distinct. Verify actual package licence files/transitive notices and distribution obligations, PostGIS extension and data/tiles/fonts/icons, MUI premium grid features, dependency support terms; no claim all free for commercial deployment. Docker Desktop S-174 personal/education/noncommercial/qualifying small business free; larger professional use can require paid subscription. Actual developer and organisation use, not fictional 450-person company, governs licence. Docker Engine/Compose and Podman/native alternative terms separate. IDE licence eligibility, CI minutes/storage, hosted VM/DB/map egress and domain/TLS costs not verified. No purchase, free account or cloud service activated. Local open-source runtime can avoid mandatory paid API but hardware/storage/maintenance cost remains. Batch 17 cost model from measured graph/DB/worker and actual user machine; hardware RAM/storage/GPU and budget unknown. Do not invent monthly figure.

Reproducibility: pin runtime SDK, package lockfiles (NuGet lock/central versions candidate, npm lockfile), image tags/digests, DB extension/migrations, route/map asset checksums and solver versions; supported patch updates with test evidence. Keep secrets out of Git, environment-specific config, no client secret in Vite env; build/run scripts and health readiness; avoid large graph binaries in Git. Licence manifest/SBOM and automated vulnerability checks to evaluate 15/16. No arbitrary latest tag, unreviewed upgrades or native package installs during research.

## 9. Proposed proof gates (not executed)

| Gate | Evidence | Trace |
| --- | --- | --- |
| G09-01 | Verify supported runtime/package compatibility matrix and licence/notice inventory, exact stable versions and target OS/RID | NFR-11/12 |
| G09-02 | Minimal C# domain and API workflow with typed OpenAPI contract and invalid input tests; compare Java/Python only where decision-changing | NFR-01/11 |
| G09-03 | Load OR-Tools native package on target Windows and proposed Linux runtime, tiny exact Routing/CP-SAT fixture, cancellation/timeout and resource bounds | FR-09-02–04,NFR-04 |
| G09-04 | EF/Npgsql/PostGIS migration and spatial point/line/radius fixture, correct metre/CRS and SQL translation | FR-02-01/03,NFR-01 |
| G09-05 | Transactional stock/resource/plan concurrent conflict and rollback on real PostgreSQL; no duplicate reservation | FR-09-05,NFR-05 |
| G09-06 | Worker restart and durable leases; API responsiveness during CPU/native load; no double effect | FR-15-05,NFR-04/09 |
| G09-07 | SignalR or alternate live protocol with scoped auth, reconnect and delta/snapshot under bounded telemetry | FR-02-05,NFR-03/06 |
| G09-08 | React/MapLibre dark map proof with linked filter/list, clickable overlapping routes, accessible controls and state cleanup | FR-02-01–06,NFR-02/07 |
| G09-09 | Fresh clone, pinned dependency restore/build/test/migration/local start, backup/recovery and no secrets or unexpected paid dependencies | NFR-05/11/12 |
| G09-10 | Measure memory/CPU/disk, startup and graph/solver/simulation/map workloads on actual hardware; compare alternatives only on same fixture | NFR-02–04/12 |
| G09-11 | Test local vs hosted profile assumptions, static build and protected API, source/asset rights, cost envelope and optional offline claims | NFR-06/09/12/14 |
| G09-12 | Independent technical defence: explain domain, solver, transaction, UI and trade-offs; evidence-backed portfolio claims only | Project career objective |

No gate executed. Proposed proof sequence: native solver and DB compatibility early; small end-to-end vertical slice only after authorisation; map and simulation throughput, deployment/cost in 17. If C# hard gate fails, investigate packaging remedy or alternate stack, not quietly introduce another language. Score review on verified evidence and user learning preference.

## 10. Risks and decisions

R-64 native solver runtime/OS/RID mismatch; R-65 runtime/provider/extension version mismatch or unsupported SDK; R-66 stack and learning breadth exceeds solo capacity; R-67 ORM hides spatial units, locks or inefficient queries; R-68 client cache/realtime and map lifecycle diverge from authoritative state; R-69 licence tier/host/tooling terms or dependency vulnerability; R-70 career-survey usage mistaken for hiring guarantee; R-71 false precision in weighted matrix or missing user proficiency/hardware. Mitigations proof gates, compatibility matrix, pinned supported versions, minimal language count, real DB tests, scope/versioned updates, licence manifest and sensitivity review. Proposed architecture/domain, QA/security and product owner responsibilities; likelihood/residual risk unmeasured, all open.

D-043 propose first proof of C#/.NET 10 ASP.NET Core, Java primary alternative and FastAPI fallback; weighted matrix advisory. D-044 propose React/TypeScript/Vite with MapLibre, minimal server-state/UI/chart dependencies subject to UX/rights. D-045 propose PostgreSQL 18 + compatible PostGIS, EF Core/Npgsql 10/NTS, explicit SQL when justified. D-046 propose OR-Tools .NET and independent durable worker/scheduler, SignalR candidate; no unnecessary language/broker. D-047 propose version/compatibility/rights and 12 proof gates, local-first repeatable setup and evidence-based career framing. No binding decision.

## 11. Limitations and next task

38 opened sources, no full-page access to Electrum/Entelect, NestJS queue page and attempted stable PostGIS release page unavailable. OfferZen 2025 is historical respondent evidence, not present hiring demand; 2026 framework statistics not obtained. OR-Tools NuGet cache and older installation docs require exact runtime verification; PostGIS manual development snapshot, framework docs mutable. No measured hardware, user proficiency assessment, actual hiring outcomes, dependency-level licence audit, price quote, installation, prototype or implementation. Candidate stack subject to approval and later proof. Batch 09 ready for review; next Batch 10 database engineering and domain modelling: entity ownership, ERD, relational schema, spatial types/indexes, stock custody and concurrent reservations, transactions, job/event persistence, migrations, retention, backup and acceptance tests. See [decision register](../DECISIONS.md), [risk register](../RISK_REGISTER.md), [live state](../../CONTINUATION_STATE.json).


## 12. Progression receipt

Owner 'next' after Batch 09 review and Batch 10 preview interpreted as acceptance of bounded research for progression and authorisation of Batch 10 only. D-043–047 remain PROPOSED. See [Batch 10](10_DATABASE_ENGINEERING_AND_DOMAIN_MODELLING.md).
