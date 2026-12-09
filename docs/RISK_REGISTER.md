# Preliminary risk register

**Current sequencing (D238–D240):** P0 historical 18/20 closed for sequencing, P1 accepted at bounded scope, P2 accepted at bounded scope, P3–P5 partially accepted; subsequent hosted evidence and physical gaps are separated in the scorecard. D241/D242/D243 map, identity and experience boundaries apply. Earlier startup restriction was resolved under D239 and owner demonstrated local launch/reopen. Address critical product/data/privacy/rights risks as introduced; defer noncritical hardening and broad release assurance to P5/P6. Prior M0-only and launch-controller holds below are historical. All existing risk IDs and substantive dispositions retained. [Pathway](specification/PHASE_WORKFLOW.md).

Navigation: use the [scorecard](PROJECT_STATUS_CURRENT.md) for acceptance and [live state](../CONTINUATION_STATE.json) for active work. D245 routing distribution remains held; D246 partial A1/A2 observations do not establish physical scale or final product acceptance. The D246 follow-up pauses owner testing until end-stage. No risk ID is closed by documentation alignment.

These are prospective risks and dated observed feasibility indicators, not automatically observed product defects. Severity is provisional. Risk status remains OPEN until resolved with documented proof. The current disposition below supersedes stale historical readiness statements without erasing them.

| ID | Risk | Potential severity | Investigation |
| --- | --- | --- | --- |
| R-01 | Passenger-car routing or missing truck restrictions produces unsafe plans | Critical | 04-06, 16 |
| R-02 | Infeasible dispatch, double-booked driver/vehicle, invalid working hours or cargo overload | Critical | 06, 10, 13 |
| R-03 | Inconsistent inventory reservation, delivery and cost transactions | Critical | 10, 13 |
| R-04 | Simulated telemetry confused with real data or stale position shown as current | Critical | 07, 11, 14 |
| R-05 | Employee location privacy and unauthorised access | Critical | 16 |
| R-06 | Map, routing, traffic or geocoding quotas, licensing and fees | High | 04, 05, 12 |
| R-07 | South African road, toll, fuel or other external data inaccurate or incomplete | High | 05, 12 |
| R-08 | Unrealistic fuel model or untraceable estimate vs actual cost | High | 07, 12, 13 |
| R-09 | Event reordering, duplicate updates, network loss or stale UI | High | 07, 11, 15 |
| R-10 | Scope expands into full ERP and overwhelms solo developer | High | 03, 08, 17 |
| R-11 | Hardware, national routing graph, tile and telemetry storage limits | High | 04, 05, 07, 17 |
| R-12 | Dependency, deployment, demonstration and hosting complexity | High | 09, 15-17 |
| R-13 | Unrealistic synthetic company operations or unreproducible benchmarks | High | 01, 07, 13, 17 |
| R-14 | Optimisation objective penalises safety or hides unserved orders | Critical | 06, 13 |
| R-15 | Dark interface uses colour alone for operational status or map unreadable | High | 04, 14 |
| R-16 | Branding conflicts or unlicensed assets | Medium | 14, 16 |
| R-17 | Batch/expiry or physical custody lost across delivery, partial acceptance, transfer or return | Critical | 01, 03, 10, 13 |
| R-18 | Trailer, loading dock, shift and multi-day resource assumptions create impossible dispatch plans | High | 01, 06, 10, 13 |
| R-19 | Food hygiene/handling and driver credential policies not validated | Critical | 01, 13, 16 |
| R-20 | Fuel purchases, consumption, estimated costs and actual cost recognition conflated | High | 01, 12, 13 |
| R-21 | Licence incompatibility or uncredited copied project undermines distribution and independent portfolio evidence | High | 02, 09, 15, 16 |
| R-22 | Commercial vendor feature claims or subscription/region restrictions mistaken for available integration | High | 02, 04, 05, 12, 17 |
| R-23 | Overlapping routes, stale positions or inconsistent map/list filters mislead dispatcher | High | 02, 04, 11, 14 |
| R-24 | Optimisation proposal published without independent constraint or state-version validation | Critical | 02, 06, 10, 13 |
| R-25 | Core feature breadth exceeds solo development feasibility | High | 03,08,17 |
| R-26 | Confused state ownership across order/shipment/trip/stop and stock custody | Critical | 03,10,13 |
| R-27 | Unknown/stale/estimated data presented as measured zero or current | High | 03,04,07,11,12,13 |
| R-28 | Simulation reset, replay or event contamination crosses run/environment boundaries | Critical | 03,07,10,16 |
| R-29 | Untraceable or unverifiable requirements lead to false acceptance claims | High | 03,15,18 |
| R-30 | Basemap provider unavailable or incompatible tile/style schema | High | 04,09,12,17 |
| R-31 | Tile/data/style/font licence or prohibited offline caching | High | 04,14,16 |
| R-32 | GPU/browser performance, route geometry and resource leaks | High | 04,11,14,17 |
| R-33 | Swapped coordinates/CRS, display animation or geodesic distance mistaken for actual routed travel | Critical | 04,05,07,10,13 |
| R-34 | Regional archive, range/CORS or remote style assets prevent offline demonstration | High | 04,09,17 |
| R-35 | Third-party map/geocoder requests expose sensitive location data or unauthorised overlay | Critical | 04,11,12,16 |
| R-36 | Generic truck dimensions or soft restriction penalties allow unsuitable route | Critical | 05,06,13,16 |
| R-37 | Missing road restrictions or returned violation notes mistaken for legal route | Critical | 05,16,17 |
| R-38 | Directional matrix and actual route differ in profile, graph, time or constraint assumptions | Critical | 05,06,10,13 |
| R-39 | Routing graph build, storage or runtime exceeds target hardware | High | 05,09,17 |
| R-40 | Wrong toll class, plaza crossing or tariff version corrupts estimate | High | 05,12,13 |
| R-41 | Map matching, border policy or closure handling masks route deviation or unsafe plan | Critical | 05,07,11,16 |
| R-42 | Cost or penalty weighting hides unserved high-priority demand or safety violation | Critical | 06,13,15 |
| R-43 | Multiple solver vehicle combinations share a driver/trailer or stock reservation | Critical | 06,10,13 |
| R-44 | Integer scaling/rounding or overflow invalidates constraint or cost model | High | 06,10,13,15 |
| R-45 | Unfair comparison, cherry-picked runs or misleading optimality status | High | 06,15,17 |
| R-46 | Recovery churn or changed plan rewrites completed work or loses cargo custody | Critical | 06,07,10,13 |
| R-47 | Solver native package, model complexity or enterprise-only features prevent viable release | High | 06,09,17 |
| R-48 | Virtual/wall clock confusion or speed-dependent business results | High | 07,11,15 |
| R-49 | Non-deterministic event/seed/solver or mismatched exogenous inputs invalidates comparisons | High | 06,07,15,17 |
| R-50 | Checkpoint omits queue/RNG/cursor or restores ledger and side effects inconsistently | Critical | 07,10,11,15,16 |
| R-51 | Fictional model or simulated observations mistaken for actual operations | High | 07,12,14,17 |
| R-52 | Accelerated simulation amplifies telemetry/backlog/storage beyond capacity | High | 07,10,11,17 |
| R-53 | Cosmetic movement or superseded route corrupts distance, fuel or delivery | Critical | 07,10,13 |
| R-54 | Scheduler bypasses domain invariants or simulation affects unrelated environment | Critical | 07,08,10,16 |
| R-55 | Endless event cascade, deadlock or stale solver result blocks or corrupts run | High | 07,11,15 |
| R-56 | Circular module dependencies or private data access erode domain boundaries | High | 08,09,10,15 |
| R-57 | Partial cross-module commits violate hard stock and resource invariants | Critical | 08,10,13,15 |
| R-58 | CPU/native solver or accelerated scheduler starves API and database | High | 08,09,11,17 |
| R-59 | Job lease/retry or competing scheduler writers duplicate operational effects | Critical | 08,10,11,15 |
| R-60 | Local/hosted/desktop profile divergence or premature installer scope | High | 08,09,14,17 |
| R-61 | Startup, schema migration, persistent volume or graph version mismatch prevents safe recovery | High | 08,10,15,16,17 |
| R-62 | Local or hosted demo exposes privileged interfaces, secrets or unrelated scenario data | Critical | 08,11,16 |
| R-63 | Premature microservices, brokers or excessive abstractions exceed development capacity | High | 08,09,15,17 |
| R-64 | Native solver runtime, OS or architecture mismatch prevents execution | High | 09,15,17 |
| R-65 | Unsupported runtime or incompatible ORM, database or extension versions | High | 09,10,15,17 |
| R-66 | Excessive language, framework and tooling learning burden | High | 09,17,18 |
| R-67 | ORM hides spatial units, transactional locking or inefficient queries | Critical | 09,10,13,15 |
| R-68 | Client cache, realtime state or map lifecycle diverges from authoritative records | High | 09,11,14,15 |
| R-69 | Dependency vulnerability, licence tier or tooling/hosting terms undermine distribution | High | 09,15,16,17 |
| R-70 | Historical developer usage survey mistaken for job demand or hiring guarantee | High | 09,18 |
| R-71 | Subjective weighted matrix treated as measured proof despite unknown proficiency and hardware | High | 09,17,18 |
| R-72 | Cross-workspace foreign keys or unscoped writes leak operational records | Critical | 10,11,16 |
| R-73 | Concurrent cross-row stock or resource checks permit overselling or write skew | Critical | 10,13,15 |
| R-74 | Custody and fulfilment confusion or destructive corrections lose cargo accountability | Critical | 10,13,15 |
| R-75 | Plan revision pointer or historical execution inconsistency | Critical | 10,11,13 |
| R-76 | Partitioned uniqueness, delayed telemetry or retention corrupts deduplication/replay | High | 10,11,17 |
| R-77 | Numeric, temporal or spatial units and price versions drift | Critical | 10,12,13 |
| R-78 | Migration, backup or runtime checkpoint mismatch prevents reliable recovery | High | 10,15,16 |
| R-79 | RLS owner bypass or pooled context leakage creates false security | Critical | 10,11,16 |
| R-80 | Schema breadth and index overhead exceed solo/hardware feasibility | High | 10,17,18 |
| R-81 | No-login local profile unintentionally exposed as publicly writable or simulated role switch mistaken for access control | Critical | 11,14,16,17 |
| R-82 | Snapshot/stream race, stale cursor or filtered sequence misinterpretation | High | 11,14,15 |
| R-83 | Retry duplicates business effects or stale worker overwrites valid result | Critical | 11,13,15 |
| R-84 | Unbounded client/worker buffers or reconnect storm | High | 11,14,17 |
| R-85 | Cross-origin or externally exposed mutation in no-login local profile | Critical | 11,16,17 |
| R-86 | DTO/event version or numeric precision incompatibility | High | 11,15 |
| R-87 | Misleading success/readiness or secret leakage in diagnostics | High | 11,15,16 |
| R-88 | Fuel grade, zone, wholesale/retail basis or units corrupt cost | Critical | 12,13,15 |
| R-89 | Conflicting toll sources or incorrect class/crossing/discount | Critical | 12,13,15 |
| R-90 | Optional provider account, quota, licence or cost becomes mandatory | High | 12,16,17 |
| R-91 | Stale or unmatched traffic/weather treated as reliable safety signal | Critical | 12,13,16 |
| R-92 | Geocoding, POI or boundary completeness/licence misrepresented | High | 12,14,16 |
| R-93 | Actual vs synthetic source or clock conflation | High | 12,13,14 |
| R-94 | External fetch, credential/privacy exposure or unbounded polling | High | 12,16,17 |
| R-95 | Unpinned external source breaks replay or offline claim | High | 12,15,17 |
| R-96 | Incorrect statutory regime or outdated legal wording hard-coded as current law | Critical | 13,16 |
| R-97 | Driving time confused with duty/rest and unsafe employee scheduling | Critical | 13,16 |
| R-98 | Payload capacity mistaken for legal axle/load placement or volumetric feasibility | Critical | 13,16 |
| R-99 | Lot expiry, contamination, recall or return disposition undermines custody and safety | Critical | 13,15,16 |
| R-100 | Invalid lifecycle transition, geofence-only delivery or premature trip closure | Critical | 13,15 |
| R-101 | Fuel, labour, maintenance and cash cost bases conflated or double counted | High | 13,15 |
| R-102 | KPI denominators, cancellation or incomplete cohorts bias reported performance | High | 13,14,15 |
| R-103 | Rule breadth, ambiguous policy versions or simulated operator bypass exceed feasibility | High | 13,15,17,18 |
| R-104 | Excessive branding, whitespace or density obscures operational hierarchy | High | 14,15,17 |
| R-105 | Low contrast, map-only or drag-only interaction blocks accessible tasks | High | 14,15 |
| R-106 | Map/list/filter/viewport or workspace selection diverges | High | 14,15 |
| R-107 | Live interface misrepresents stale, paused, estimated or simulated state | High | 14,15 |
| R-108 | Ambiguous confirmation or invalid/destructive command path corrupts state | Critical | 14,15,16 |
| R-109 | Theme variants, screen count or premium UI features exceed feasibility | High | 14,17,18 |
| R-110 | Unverified font, icon, map style or component asset licence | High | 14,16,17 |
| R-111 | Mocked infrastructure or superficial coverage hides real invariant failures | Critical | 15,17 |
| R-112 | Flaky tests, shared fixtures or weak oracle produce false pass | High | 15,17 |
| R-113 | Untrusted CI action, dependency drift or secret exposure | Critical | 15,16 |
| R-114 | Unbounded CI costs or excessive QA complexity impede delivery | High | 15,17 |
| R-115 | Biased benchmark or incomparable service/cost results misrepresented | High | 15,17,18 |
| R-116 | Migration or test cleanup targets actual workspace or unverified restore | Critical | 15,16 |
| R-117 | Generated code not independently understood or defensible | High | 15,18 |
| R-118 | Skipped, failed or unexecuted checks misrepresented as release readiness | Critical | 15,17,18 |
| R-119 | Loopback, container or browser cross-origin exposure enables unintended mutation | Critical | 16,17 |
| R-120 | Untrusted import/export or external provider access compromises local integrity | High | 16,17 |
| R-121 | Real personal/special data leaks or automated worker profiling enters synthetic scope | Critical | 16,18 |
| R-122 | Incorrect statutory applicability, amendment or commencement represented as law | Critical | 16,18 |
| R-123 | Dependency, map/database or asset redistribution violates rights | High | 16,17,18 |
| R-124 | Corrupt or mismatched backup, wrong restore target or missing assets | Critical | 16,17 |
| R-125 | Trusted local machine and simulated actor misrepresented as authenticated security | High | 16,18 |
| R-126 | Unexecuted security checks or unresolved legal gaps misrepresented as compliance | Critical | 16,18 |

Batch 01 evidence and preliminary mitigations: [domain report](research/01_LOGISTICS_DOMAIN_RESEARCH.md). Likelihood and accountable roles remain unmeasured/proposed; all risks remain open.

For each later update include likelihood, consequence, mitigation owner, evidence and residual risk. Do not close because an approach is merely proposed.

Batch 02 preliminary mitigations: [competitor report](research/02_COMPETITOR_AND_SIMILAR_PROJECT_RESEARCH.md). Proposed responsible roles: engineering lead for licences/integration/consistency, dispatch domain owner for plan validation; likelihood and residual risk unmeasured. All remain open.

Batch 03 preliminary mitigations: [functional discovery](research/03_FUNCTIONAL_DISCOVERY.md) and [requirements catalogue](research/03_FUNCTIONAL_REQUIREMENTS_CATALOGUE.md). Proposed accountable roles: product owner for scope/requirements; domain engineer for state ownership and provenance; security/simulation engineer for isolation. Likelihood and residual risk not measured. All open.

Batch 04 proposed mitigations and acceptance gates: [map research](research/04_MAP_TECHNOLOGIES_AND_GEOSPATIAL_ENGINEERING.md). Proposed accountable roles: geospatial engineering for data/rendering/offline, security for scope/privacy, product owner for provider choice and budget. Likelihood and residual risk unmeasured; all open.

Batch 05 proposed mitigations and proof gates: [routing report](research/05_ROUTING_ENGINES_AND_ROAD_NETWORKS.md). Routing engineer for profile/data/graph; dispatch domain owner for safety and plan validation; finance/domain owner for tariffs; security owner for external data. Likelihood and residual risk unmeasured, all open.

Batch 06 proposed mitigations and gates: [algorithms report](research/06_ALGORITHMS_AND_INTELLIGENT_DISPATCH.md). Proposed roles optimisation/domain engineer, finance/operations policy owner and independent QA. Likelihood and residual risk unmeasured; all open.

Batch 07 mitigations and proof gates: [simulation report](research/07_REAL_TIME_SIMULATION_AND_DIGITAL_TWIN.md). Proposed simulation/domain, data/QA and security owners; likelihood and residual risk unmeasured, all open.

Batch 08 mitigations and gates: [architecture report](research/08_APPLICATION_ARCHITECTURE_AND_SYSTEM_DESIGN.md). Proposed architecture/domain, platform/security and QA owners; likelihood and residual risk unmeasured, all open.

Batch 09 mitigations and proof gates: [technology stack report](research/09_OPTIMAL_TECHNOLOGY_STACK.md). Proposed architecture/domain, QA/security and product owner responsibilities; likelihood and residual risk unmeasured, all open.

Batch 10 mitigations and gates: [database report](research/10_DATABASE_ENGINEERING_AND_DOMAIN_MODELLING.md). Proposed data/domain, QA and security roles; likelihood/residual risk unmeasured, all open.

Historical D-053 mitigation, superseded by D-085: local-only loopback profile, genuine authenticated principal and synthetic actor attribution, server-side role/workspace scoping and protected secrets. No public writable deployment without separate authorisation and security assessment; read-only hosted demo is a potential later option, not approved. Risk open, not an observed defect.

Batch 11 mitigations and gates: [communication report](research/11_APIS_BACKGROUND_OPERATIONS_AND_REALTIME_COMMUNICATION.md). All prospective, open, unmeasured.

Batch 12 mitigations and gates: [external data report](research/12_SOUTH_AFRICAN_EXTERNAL_DATA_AND_INTEGRATIONS.md). All prospective, open and unmeasured.

Batch 13 mitigations and gates: [operational rules](research/13_OPERATIONAL_BUSINESS_RULES.md). All prospective, open and unmeasured.

Batch 14 mitigations and gates: [UX research](research/14_UI_UX_AND_DESIGN_SYSTEM.md). All prospective and open; token contrast arithmetic is not rendered accessibility proof.

Batch 15 mitigations and gates: [quality report](research/15_ENGINEERING_BEST_PRACTICES_AND_QUALITY_ASSURANCE.md). All prospective/open, no test or release evidence.

Batch 16 mitigations and gates: [security report](research/16_SECURITY_PRIVACY_LEGAL_AND_LICENSING.md) and [threat catalogue](research/16_THREAT_AND_COMPLIANCE_CATALOGUE.md). All open and unmeasured.

Batch 16A scope amendment: D-085 replaces no-login assumption; D-086 adds optional hosted readiness. R-119/R-125 retain loopback/local trust risk but require actual login/session and hosted isolation checks if applicable. R-124 recovery must follow selected database provider. Additional prospective risks: SQLite write contention or incompatible spatial/constraint semantics (F17-02); hosted ephemeral data or lost authentication keys, shared visitor state or public admin exposure (F17-06); graph/assets exceed laptop/hosting resource budget (F17-03/07); excessive graduate scope or unreliable demo (F17-08). All open; see [consolidation](research/16A_GRADUATE_PORTFOLIO_SCOPE_CONSOLIDATION.md).

## Batch 17 feasibility risks (all OPEN)

| ID | Risk | Impact | Gate |
| --- | --- | --- | --- |
| R-127 | Native SQLite WAL corruption bug or unpatched transitive binary | Critical | G17-03 |
| R-128 | SQLite write contention, incompatible types/constraints or unbounded WAL | Critical | G17-03/04 |
| R-129 | Local graph/tiles or native runtime exceeds laptop/disk/compatibility limits | High | G17-01/05/06/09 |
| R-130 | Hosted persistent volume/keys lost, visitor/admin isolation or proxy failure | Critical | G17-10 |
| R-131 | Metered compute/egress/volume costs exceed owner cap | High | G17-11 |
| R-132 | Solo scope, learning and demo reliability exceed available time | High | G17-12 |
| R-133 | Generic library styling or disconnected screen design weakens portfolio demonstration | High (proposed) | G14-01/13, G18-04 |
| R-134 | Overlapping libraries, excessive motion or unverified premium components increase complexity, cost or accessibility risk | High (proposed) | G14-06/07/08/13, G18-04 |
| R-135 | Historical assumptions, scope or authority misinterpreted as approval | High (proposed) | Current specification and owner decision gate |
| R-136 | Free hosting suspension, overrun, ephemeral state or remote DB quota | High (proposed) | G17-10/11, G18-03/05 |
| R-137 | PWA caches private/stale data or implies unsupported offline operation | Critical (proposed) | G18-01, AUTH-03/04 |
| R-138 | Synthetic asset duplication, inconsistency, rights, allowance or size | High (proposed) | G18-04 |
| R-139 | Free provider changes terms, introduces billing or ceases service | High | D-155, G17-06/11, G18-03 |
| R-140 | Hosted route quotas, HGV matrix limits or key leakage block valid plans | Critical | D-155, G17-05/07 |
| R-141 | Remote style/TileJSON/resource redirect, viewport leakage or unavailable map causes privacy/security or misleading UI | Critical | D-155, G17-06, G16 |
| R-142 | Provider result reuse/attribution/share-alike terms or changing route data invalidate reproducibility | High | D-155, G17-05/11, G18-05 |

Mitigations and proof plan: [Batch 17](research/17_TECHNICAL_FINANCIAL_AND_DELIVERY_FEASIBILITY.md). No observed defects, residual likelihood unmeasured.

D-096 aesthetic amendment: R-104/109/110 remain open; additional R-133 (generic library skins or disconnected screen design undermine portfolio demonstration) and R-134 (overlapping libraries, excessive motion or unverified premium packages increase bundle/maintenance/cost and impair accessibility). Mitigate via one coherent token system, task-specific visual directions, owner review, rendered responsive/keyboard and map performance tests, exact dependency/asset rights checks. [B14 amendment](research/14_UI_UX_AND_DESIGN_SYSTEM.md#11-owner-design-direction-amendment-d-096-2026-11-28). Prospective, unmeasured.

Batch 18 synthesis: R-135 prospective scope/authority ambiguity or treating historical no-login/PostgreSQL assumptions and research closure as implementation approval. Mitigate via [master blueprint](research/18_MASTER_RECONSTRUCTION_BLUEPRINT.md), per-FR scope/acceptance matrix, decision register, explicit M0 authority, provider-specific gate reconciliation and actual receipts. All prior open risks remain; no new observed defects or measured residual risk.

Batch 18 addendum: R-136 free hosting suspension/overrun/ephemeral state or remote DB quota; R-137 PWA caching private/stale state or mistaken offline promise; R-138 asset duplication, inconsistency, rights, generation allowance and bundle/egress size. All OPEN, prospective. G18-01–05 and [addendum](research/18_DELIVERY_COST_AND_SYNTHETIC_ASSET_ADDENDUM.md). No actual test.

## Current risk governance

All 138 numbered risks remain OPEN unless subsequently closed with actual evidence; originally prospective risks may now have observed indicators or proof blockers, without measured residual likelihood or closure. New rows R-133–138 are normalised; prior narrative remains provenance. R-128/R-130/R-131 overlap R-136 on free-host database limits; assess together, do not count as observed defects. R-129 and R-138 share asset footprint checks; R-132/R-135 share scope governance; R-133/R-134 depend on visual and accessibility review. Proposed accountable roles: owner for scope, budget, provider, design and distribution decisions; engineering for proof and mitigation, owner reviews closure. See [verification](specification/VERIFICATION_AND_SECURITY.md). No measured likelihood or risk closure.

29 November 2026: R-113/114 mitigation refinement under D-106/107/108: public repository visibility verified, standard public GitHub-hosted runner compute free; initial logs-only/no persistent artifact/cache lane, exact one-use source/marker binding, least privilege, reviewed actions and bounded execution. Public log confidentiality risk requires synthetic inputs, sanitised output and no secrets. All risks remain OPEN; at that historical policy checkpoint no CI activation or residual measurement. See [engineering policy](continuation/CLOUD_ENGINEERING_WORKFLOW.md).

## Observed feasibility risk indicators (29 November 2026)

R-129/R-32: owner Windows usable RAM 7.8 GiB, observed available 0.69–0.89 GiB at recent diagnostics; 2 GiB was an unsuccessful diagnostic target, not a new requirement. Existing WSL2 started successfully for lightweight checks; guest free memory is not extra physical RAM. Heavy local compilation, graph building and full joint workload not established. Retain G17-09/P0.14/P0.19 and original >=1 GiB available target under representative workload pending explicit review; no claim of fitness or infeasibility solely from idle snapshot. Investigate bounded caches, disk-backed data, browser/worker limits, DB alternatives and demand-driven routing/solver scheduling; measure actual memory, commit, paging and responsiveness. R-127/R-135: bounded database/provider and Identity results do not clear full deployment rights or security; routing distribution B1 held, advisory and signed dependency closure unresolved. R-113/114: consumed CI operations reconciled, no active operation or fresh authority inferred. R-66/R-132: repeated static work has not produced routing runtime; avoid unchanged evidence loops. See [hardware-aware review](engineering/m0/HARDWARE_AWARE_FEASIBILITY_REVIEW.md), [inventory](engineering/m0/M0_TARGET_INVENTORY_RECEIPT.md) and [controlled-build design](engineering/m0/P0_C_ROUTING_CONTROLLED_SOURCE_BUILD_DESIGN.md). No risk closure, new IDs or binding design decision.

## Observed feasibility risk indicators (30 November 2026)

D-142 native diagnostic and actual integrated short pilot/1x/10x/60x sustained proofs demonstrate hosted foreground, ownership and cleanup at tested scope. Prior startup, focus and CIM failures remain documented in the [failure-chain review](engineering/m0/P0_D142_BROWSER_FAILURE_ROOT_CAUSE_REVIEW.md). All three hosted sustained lanes passed at bounded synthetic scope; actual physical joint workload, full production throughput and resource headroom remain unverified. R-129/R-32 physical Windows headroom remains open; hosted evidence does not substitute. R-113/114 all three sustained lanes consumed/disarmed; no next activation. R-127/R-135 exact proof-use security and package integrity passed at recorded scope, not production redistribution or complete security clearance. Routing/map/solver and local/offline remain held. No risk closure or new IDs. [1x receipt](engineering/m0/P0_D142_S10_LOAD1_RECEIPT.json), [10x receipt](engineering/m0/P0_D142_S10_LOAD10_RECEIPT.json), [60x receipt](engineering/m0/P0_D142_S10_LOAD60_RECEIPT.json).


## D-155 risk disposition (1 December 2026)

[Directive](specification/GEOSPATIAL_AND_R0_DIRECTIVE.md). R-06/11/30/31/34/35/41/69/95/123/136/137 open; offline graph/tile storage risk deferred, not closed. R-139–142 open: reject billing dependency, verify current terms/entitlement before service use, exact HTTPS allowlist, server-only personal API key, fictional coordinates, bounded quotas, no paid or car/straight-line fallback. Visible attribution, explicit stale/unavailable, accessible list, validated profile/matrix and permitted retention only. No live provider/physical/runtime/rights clearance.

## Workspace evidence retention and owner burden (1 December 2026)

Task05 online rendering and receipt transport observed, final browser evidence absent at timeout. Owner reports excessive manual testing. D-161 [split method](continuation/WORKSPACE_V21_S2_AUTOMATION_REFINEMENT.md) and [offline regression](continuation/WORKSPACE_V21_SPLIT_OFFLINE_RECEIPT.json) mitigate burden and deadline-evidence risks at source/fixture scope only. Physical timing and live recovery remain open; no provider outage inferred, no risk closure or hosting clearance.

## Current risk disposition (3 December 2026)

| Risk group | Evidence and mitigation | Residual / next dependency |
| --- | --- | --- |
| R-01/R-02/R-140 | [D-169](engineering/m0/P0_10_D169_ACCEPTANCE_AND_P0_12_DISPOSITION_2026-12-02.md) accepted default routing estimates and separately fictional restriction cases; [D-170](engineering/m0/P0_12_D170_ACCEPTANCE_AND_P0_14_JOINT_PROPOSAL_2026-12-02.md) accepted bounded managed solver | Actual custom road restrictions held, no real dispatch legality, independent hard validator and broader workloads retained |
| R-06/R-139/R-142 | Owner-reported free Basic entitlement, default routing parity, stated quotas; conditional provider direction only | Current terms, actual enforcement, retention/share-alike and no-billing recheck remain; P0.17 bounded inventory and P0.18 approved local-only deferral PASS, not provider/release clearance |
| R-32/R-129 | [D-177](engineering/m0/P0_14_D177_OWNER_RESULT_2026-12-03.md) actual local joint workload, 2.031GiB minimum, no sustained paging-related stall evidenced; [D-178](engineering/m0/P0_14_D178_ACCEPTANCE_AND_P0_16_PREPARATION_2026-12-03.md) accepted bounded scope | Normal environment variability, broader database/simulation/integrated workload and hosted delay remain open; no universal hardware guarantee or RAM purchase inferred |
| R-127/R-135 | Native OR-Tools security hold retained, managed dependency-free alternative; exact D-177 cache/advisory/one-shot gate passed at bounded scope, consumed | No native acquisition, unverified package, automatic execution or production security clearance |
| R-113/R-114/R-132 | Historical workflows reconciled; S2/B/C1 and all six joint operations consumed | Keep assurance proportionate; no replay; preserve failure receipts, exact approval before new physical/provider runs; D-179 retry02 consumed, no retry without explicit revised method approval |
| R-130/R-131/R-136/R-137/R-138 | Local-first core and no-billing direction, P0.15 visual proof | P0.16 bounded sample accepted (16 assets/32 variants, actual browser/fallback); prior failed and held generation evidence retained; binary publication pending. P0.17 bounded inventory accepted with rights/security/privacy release holds; P0.18 local-only deferral accepted, no host admitted. P0.19 actual recovery and P0.20 final packet outstanding. |

No risk closure or measured residual likelihood claimed. [Scorecard](PROJECT_STATUS_CURRENT.md) controls acceptance; [live state](../CONTINUATION_STATE.json) controls authority. Historical narratives remain evidence.

## D-193 delivery risk disposition (3 December 2026)

R-10/R-12/R-25/R-63/R-66/R-132: [delivery policy](continuation/DELIVERY_EXECUTION_POLICY.md) addresses excessive feasibility tooling, repeated owner handoffs, documentation growth and delayed integration. Evidence at audit baseline: 39 P0.19-related files, 846-line issued command, nine commits after archive acquisition and no actual local recovery result. This is a process risk, not a demonstrated product runtime defect. Retain original functional and security holds; do not infer risk closure. At the D-193 audit basis, D-191 was pending; no new operation or M1 authority.

## D-197 delivery and technology drift (5 December 2026)

R-10/R-12/R-25/R-63/R-66/R-132: repeated assurance work and version churn threaten the graduate portfolio delivery objective. [Stable toolchain policy](continuation/DELIVERY_EXECUTION_POLICY.md) requires demonstrated necessity, actual exposure and minimal change. P0.19: D-191 consumed/reconciled; D-194/D-195 approved/unissued; D-196 paused/unconsumed. Prior download-link request superseded by necessity review. No inference of existing Python safety, package/runtime admission or risk closure; exact security/rights/privilege holds and release requirements remain. No new risk ID, no new execution or phase authority.

## D-215 | Deferred physical recovery and document health (5 December 2026)

D213 earlier-source compile passed at owner-reported evidence scope. D214 retired unexecuted at owner direction; P0.19 physical R01–09 remains NOT_RUN and P0.20 OPEN. No risk closure or new execution authority. [Live state](../CONTINUATION_STATE.json) controls current routing; [document health V3](continuation/DOCUMENT_HEALTH_V3.md) addresses recursive history and stale instructions. D202 unknown child exit remains historical and unresolved as to actual exit.

## Current implementation risk overlay | 7 December 2026

No risk closed by this update. Earlier overlay retained at [audit basis](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/blob/7f961604c685ce494ffe4012dd2bff70350541dc/docs/RISK_REGISTER.md). Current evidence and remaining exposure:

| Existing risk | Verified mitigation and remaining action |
| --- | --- |
| R-02/R-03/R-09/R-17/R-26/R-46 | Integration CI20 covers retained custody, replay, booking, repair and handover plus publish integrity; retained browser recovery and independent hosted restart/restore verified. Physical owner database upgrade, outage/reconnect and integrated recovery remain. |
| R-01/R-06/R-07/R-14/R-23/R-33/R-36–38 | D241 local MapLibre overlay verified; Browser CI15 failed the multi-stop position assertion, corrected and verified in CI16 with later retained checks. D243 central map introduces integration risks; intermittent owner renderer unavailability recovered after refresh, cause not established. Slice 33 retains renderer on successful refresh; [CI28 bounded PASS](continuation/BROWSER_CI_28_RESULT.json) reconciled; actual owner renderer reliability unverified. Current hosted result belongs to live state. Scenario links are not roads; actual live basemap, routing rights/profile, directional geometry and truck suitability remain. |
| R-04/R-08/R-20/R-27 | Committed simulation, pause and replacement preserve movement/cost. Multi-stop cost retains original planned rate; Browser CI18/19 verified unified BI/recovery and versioned cost at bounded scope. Full actual-vs-estimated and comparable utilisation remain. No measured GPS/fuel claim. |
| R-10/R-11/R-13/R-32/R-129 | Hosted national 450 employees/150 powered assets, 100 journeys and browser scale verified. Physical target device, full realistic identity, workload and visual assets remain. |
| R-05/R-12/R-16/R-21/R-31/R-35 | Preserve scoped auth, privacy, provider rights and R0; D242 naming and visual identity must not use real personal records or unapproved assets. Final rights, security/privacy review and release remain open. |
| R-10/R-13/R-15/R-23/R-25/R-51 | Owner observed disjointed intimidating UI and repetitive identities; after successful publication/departure/tick 15 still found complexity and aesthetics inadequate. R-133 generic/disconnected design now has an observed indicator, not closure. D243 [product quality review](specification/MAP_FIRST_EXPERIENCE.md#product-quality-review) and slice 33 address hierarchy/workflow; actual visual/usability evidence remains pending. Avoid ERP scope creep, arbitrary role/fleet changes or implied real telemetry. |
| R-29/R-132 | Keep current state and scorecard concise, exact receipts preserved, no credit for source-only work. Consolidated owner testing under D240. |

[Current scorecard](PROJECT_STATUS_CURRENT.md) | [audit](continuation/DOCUMENT_AUDIT_2026-12-07.md). R0 additional recorded expenditure, not billing audit.

## Pinnacle risk overlay | 8 December 2026

No risk closed. R-01/R-06/R-07/R-11: road geometry adds graph resource/rights, truck profile completeness and route-version continuity risks; no acquisition. R-02/R-03/R-09/R-14/R-17: automation requires freshness, independent validation, approval, audit and no replay. R-10/R-12/R-25/R-133: owner still finds aesthetic ceiling inadequate after CI37; avoid cosmetic churn and uncontrolled scope. R-04/R-15: path animation must not imply GPS; accessible contrast, labels and reduced motion. [Research](research/20_PINNACLE_PRODUCT_AND_ROUTING_RESEARCH_2026-12-08.md) and [blueprint](specification/PINNACLE_PRODUCT_BLUEPRINT.md). No risk ID or release status changed.

## D252 | Proportionate security overlay (9 December 2026)

[Approved disposition](engineering/D252_PROPORTIONATE_SECURITY_REVIEW_2026-12-09.md) reviews R-10/R-12/R-25/R-63/R-66/R-132 process overhead and R-69/R-113/R-123/R-126/R-127/R-135 dependency/rights/security risks. Exact Valhalla Windows distribution is a conditional offline-development candidate, subject to actual isolation, lawful use, material authority and graph input prerequisites, not blanket security cleared; release remains held. SQLite concurrent WAL and curl network attack paths constrained by proposed actual use, not presumed absent. Unknown native advisory details alone do not prohibit unrelated development; no uncontained material risk accepted. Native OR-Tools unnecessary/deferred. P0.17 full release inventory and affected-use obligations retained. Existing selected app stack, essential auth/privacy/integrity, R0, D249 consumed journal and owner testing pause retained. No risk ID closed, no risk likelihood measured, no new acquisition/operation. Do not repeat security investigations without material new evidence.

## D256 | Actual routing and stop-join evidence (9 December 2026)

R-01/R-02/R-06/R-07/R-11: [routing evidence index](engineering/MX_06_ROUTING_EVIDENCE_INDEX_2026-12-09.md) records rounded supplied coverage, incomplete relations, missing speed tags, seven invalid independent stop joins and three unreachable high-profile sequences under the conservative model. Geometric retrace detection is a bounded synthetic mitigation, not full turn legality or operational risk closure. CI99 overall success with direct reversal marker relay held. No risk ID closed. No further acquisition, Overpass or native Valhalla; manual pause and release hold retained.
