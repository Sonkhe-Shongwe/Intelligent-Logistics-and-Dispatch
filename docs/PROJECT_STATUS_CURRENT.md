# LaPioché Logistique | Current project status

28 November 2026. Owner requested PilotODIN P-style percentages and comprehensive transparent workflows. Reporting convention adapted from [PilotODIN current acceptance scorecard](https://github.com/Sonkhe-Shongwe/PilotODIN/blob/b8dcfec251e78509ad780ce1d247a2d717510d61/docs/PROJECT_STATUS_CURRENT.md#p4-engineering-scorecard) (active feature branch independently inspected; not PilotODIN main). Use its equal five-point checks, zero credit for unverified scope, separate source progress and separate owner signoff. The specific LaPioché checklist is a new proposed reporting baseline, not imported PilotODIN product criteria or new execution authority. [Live state](../CONTINUATION_STATE.json) owns actual task, operation and authority. This file owns earned engineering acceptance; do not maintain competing totals. [Phase workflow](specification/PHASE_WORKFLOW.md) owns proposed sequencing; existing M0–M6 identifiers remain stable.

## Phase ledger

| Phase | Existing milestone | Acceptance | Disposition |
| --- | --- | --- | --- |
| P0 | M0 feasibility/design | 9/20 (45%) | ACTIVE, M0 authorised |
| P1 | M1 application foundation | 0% (not started; checklist not yet baselined) | UNAUTHORISED |
| P2 | M2 core logistics | 0% (not started; checklist not yet baselined) | UNAUTHORISED |
| P3 | M3 dispatch and geospatial | 0% (not started; checklist not yet baselined) | UNAUTHORISED |
| P4 | M4 simulation and recovery | 0% (not started; checklist not yet baselined) | UNAUTHORISED |
| P5 | M5 analytics and quality | 0% (not started; checklist not yet baselined) | UNAUTHORISED |
| P6 | M6 demo and packaging | 0% (not started; checklist not yet baselined) | UNAUTHORISED |

Research 19/19 accepted (100%), separate from engineering; documentation remediation published with residual dependencies. Production application implementation not started, release not certified. Do not average phase percentages or research counts into an invented overall project completion percentage. Future phases require explicit per-check baseline before any earned scoring; 0% is a not-started indicator, not measured acceptance fraction.

## P0 engineering scorecard

Each check earns five points only when the stated result is evidenced at the stated scope. PASS = 5; OPEN/PARTIAL/NOT_RUN/BLOCKED/FAIL = 0. Retain failed and superseded evidence. Repeated tests receive no duplicate credit. If new evidence invalidates an earlier result, record regression and remove credit until restored. Changing denominator or acceptance scope requires explicit review and versioned reconciliation, not silently increasing score. P0.18 alternative disposition requires explicit owner approval and evidence; no fake hosted PASS. Owner signoff and unresolved blocking risks remain independent closure conditions even at 100%.

| Check | Required result and scope | Status | Evidence/dependency | Points |
| --- | --- | --- | --- | ---: |
| P0.01 | Target hardware/OS/tool inventory recorded, actual Windows owner output | PASS | [Inventory receipt](engineering/m0/M0_TARGET_INVENTORY_RECEIPT.md) | 5 |
| P0.02 | Actual Windows local checkout matches verified remote revision; clean index structural validation passes | PASS | [Checkout receipt](engineering/m0/M0_TARGET_INVENTORY_RECEIPT.md): 59 files, 488 links, 106 requirements | 5 |
| P0.03 | Actual Windows fast-forward sync of new checkpoint and structural revalidation; no forced changes | PASS | [Owner sync receipt](engineering/m0/M0_TARGET_INVENTORY_RECEIPT.md): 62 files, 508 links, 106 requirements, exact 9a4e1b2 | 5 |
| P0.04 | Exact .NET SDK/runtime architecture and usable Node/npm toolchain verified on target | PASS | [Post-install diagnostic](engineering/m0/M0_TARGET_INVENTORY_RECEIPT.md): SDK 10.0.404, ASP.NET 10.0.15, win-x64, Node 24.22.0, npm 11.19.1 | 5 |
| P0.05 | Approved native setup; disposable C#/React clean build and same-origin published startup | PASS | [Stage 1 receipt](engineering/m0/P0_A_NATIVE_WEB_STAGE1_RECEIPT.json): 11/11 PASS; [Stage 2 receipt](engineering/m0/P0_A_REACT_WEB_RECEIPT.json): 19/19 PASS, exact frozen graph, owner local revision reconciled | 5 |
| P0.06 | Actual candidate PostgreSQL scoped constraints, transactions, concurrent stock/interval, idempotency and isolated restore | PASS | [Exact hosted Windows x64 receipt](engineering/m0/P0_B_POSTGRESQL_RUNTIME_HANDLES_RECEIPT.json), run 46216078499: DB01–09 9/9, 15 additional races, verified server identity, stop and cleanup | 5 |
| P0.07 | Actual patched SQLite candidate through intended provider, same constraint/race/restore fixture | PASS | [Hosted actual EF/SQLite proof](engineering/m0/P0_B_SQLITE_RUNTIME_PROOF.md): DB01–09 9/9, SQLite 3.54.1 native hash verified, 15 additional races; [receipt](engineering/m0/P0_B_SQLITE_RUNTIME_CI_RECEIPT.json) | 5 |
| P0.08 | Comparable target provider measurements and decision-ready one-engine comparison, limitations and fallback | PASS | [Comparative evidence](engineering/m0/P0_B_PROVIDER_COMPARISON.md): same fixture, hosted Windows x64 image and managed framework; limits and conditional recommendation; not provider selection or physical load proof | 5 |
| P0.09 | Actual simple local login/logout, role/workspace denial, CSRF/throttle/session checks | PASS | [Actual hosted Windows x64 PostgreSQL Identity HTTPS proof](engineering/m0/P0_B_IDENTITY_TLS_RECEIPT.json), I01–09 9/9, run 46217799934; verified stop/cleanup | 5 |
| P0.10 | Licensed regional road graph, truck profile and directed matrix/route parity proof; national feasibility disposition | NOT_RUN | G17-05; [Stage A2 receipt](engineering/m0/P0_C_ROUTING_STATIC_A2_RECEIPT.json) and [distribution reconciliation](engineering/m0/P0_C_ROUTING_DISTRIBUTION_RECONCILIATION.md); exact OCI manifest/config and road HEAD verified, Stage A3 exact synthetic gate passed, partial layer inspection blocked MEMBER_PATH; no PBF/graph or runtime | 0 |
| P0.11 | Actual map rendering, linked list/filter/selection and unavailable/stale state, local assets and attribution | NOT_RUN | G17-06, G18-04 applicable | 0 |
| P0.12 | Native OR-Tools candidate tiny oracle and small 25/12 baseline comparison; independent validator zero hard violations | NOT_RUN | G17-07; same demand/service and explicit unserved | 0 |
| P0.13 | Disposable simulation scheduler/checkpoint proof, ordering/idempotency/reconnect and deterministic restart | NOT_RUN | G17-04/08 appropriate proof slice | 0 |
| P0.14 | Physical Windows joint proof workload resource/latency receipt, headroom and paging; honest scale limits | NOT_RUN | G17-09; inventory alone earns no credit here | 0 |
| P0.15 | Two or three coherent visual directions rendered on identical fictional data, representative login/map/dispatch/roster and review | PARTIAL | [Preserved schematic HTML](engineering/m0/design_exploration.html); render not verified | 0 |
| P0.16 | Bounded representative fictional portrait/livery sample, manifest linkage, optimisation, quality and rights review | NOT_RUN | G18-04; no images generated | 0 |
| P0.17 | Exact proposed dependency, asset/data and own-code rights/security/version inventory with unresolved items explicitly held | OPEN | B16/DA-09/10; no redistribution clearance | 0 |
| P0.18 | R0 hosted feasibility disposition: current free terms/quotas and measured bounded profile if authorised, or explicitly approved local-only defer with evidence of constraint | OPEN | G17-10/11, G18-03; Neon allowance unresolved; no host provisioned | 0 |
| P0.19 | Local proof launch/restart/offline after prerequisites prepared; recovery and no external mandatory identity; PWA scope/degraded behaviour documented | NOT_RUN | G17-01, G18-01 applicable proof; hosted PWA not implied | 0 |
| P0.20 | Final decision-ready proof packet: exact receipts, outstanding risks, selected candidate recommendation, scope/role/design/asset and M1 acceptance plan | OPEN | Requires preceding evidence; owner signoff remains separate | 0 |
| **Total** | **9/20 checks evidenced** | **ACTIVE** | **Owner phase signoff pending** | **45/100** |

## P0 package progress

These are projections of the same acceptance rows, not additional credits or source completion claims.

| Package | Scope | Historical ID | Checks | Earned | Status | Next dependency |
| --- | --- | --- | --- | --- | --- | --- |
| P0-A | Environment and local workflow | M0.1–M0.2 | P0.01–05 | 5/5 | ACCEPTANCE COMPLETE | [Acceptance report](engineering/m0/P0_A_ACCEPTANCE_REPORT.md); owner accepted |
| P0-B | Data and identity | M0.3–M0.4 | P0.06–09 | 4/4 | ACCEPTANCE COMPLETE | [P0.09 actual proof](engineering/m0/P0_B_IDENTITY_PROOF_PLAN.md); owner accepted (D-110) |
| P0-C | Geospatial, solver and simulation proof | M0.5 | P0.10–14 | 0/5 | ACTIVE | [Stage A2 actual receipt](engineering/m0/P0_C_ROUTING_STATIC_A2_RECEIPT.json); exact OCI metadata and road HEAD verified, Stage A3 static layer hold MEMBER_PATH, targeted diagnosis only; new authority required |
| P0-D | Visual and synthetic population | M0.6–M0.7 | P0.15–16 | 0/2 | PARTIAL | Two static visual directions; no rendered review or sample |
| P0-E | Rights, delivery and final feasibility | M0.8–M0.9 | P0.17–20 | 0/4 | OPEN | R0/rights/decision packet pending |

Historical M0 work-package inventory: 4/9 complete at bounded engineering package scope (M0.1–M0.4 owner accepted); M0.5 preparation active, M0.6 partial, remaining not complete. This is a work-package count (44.4%), not acceptance (45%). No implementation source percentage is meaningful yet; helper/probe code is not production app. Full G17/G18 gate PASS count remains zero. 

## Current work

P0-A owner accepted 5/5, P0-B owner accepted 4/4 under D-110. P0 9/20 (45%), P0-C 0/5. D-111 static run 46219608144 and D-112 static run 46221289770 consumed and disarmed. [Stage A2 review](engineering/m0/P0_C_ROUTING_DISTRIBUTION_RECONCILIATION.md) preserves manifest/config, first layer, exact road HEAD and TEXT_INVALID partial static failure; no full native/rights/security clearance, PBF or runtime. D-110 read-only targeted diagnosis and source correction preparation; new specific approval before any further acquisition or CI. No production/M1, R0 expected; no billing audit. [Live state](../CONTINUATION_STATE.json) governs next action.

## Required reporting at every substantive checkpoint

1. Phase/package/step and precise authorised scope; acceptance earned/total and percentage, previous vs current change, evidence ID and exact environment/source. 
2. Source/work-package progress separately with denominator and scope; if no source work, say so. Research separate.
3. Work performed vs planned, exact tests (passed/failed/skipped/not run), limitations and blockers; preserve failures and avoid adding totals across revisions.
4. GitHub verified commit/ref, actual local vs remote state if observed, operation status and cost. No unverified owner machine or hosted claims.
5. Next single actionable dependency; owner signoff/phase advancement and restricted operations remain separate. Recompute projection from scorecard after meaningful changes; do not award points for documentation or planning alone unless exact check explicitly requires it.

29 November 2026: D-106/107/108 [cloud-first engineering and R0 policy](continuation/CLOUD_ENGINEERING_WORKFLOW.md) exercised in first successful bounded public standard Windows CI proof. Logs-only, no artifact/cache, one-use activation disarmed, no settings change. P0.07 accepted at equivalent actual provider/RID scope; physical Windows P0.14 and local P0.19 unchanged. Original local sources and staged inputs preserved; no owner-device elevated runtime exception inferred.

## Stage A3 terminal update (29 November 2026)

[Stage A3 receipt](engineering/m0/P0_C_ROUTING_STATIC_A3_RECEIPT.json) and [reconciliation](engineering/m0/P0_C_ROUTING_DISTRIBUTION_RECONCILIATION.md): exact hosted 25-check synthetic gate passed, inspection advanced to layer 1 ordinal 4,282 then MEMBER_PATH hold; cleanup verified, no regional refresh, one-use workflow disarmed. D-113 consumed; no runtime/graph, P0 9/20 (45%), P0-C 0/5, no acceptance credit. D-110 read-only targeted diagnosis remains; fresh authority required before further acquisition/CI. Live state governs.

## Comprehensive static inspector audit (29 November 2026)

[Audit and guarded candidate](engineering/m0/P0_C_ROUTING_DISTRIBUTION_RECONCILIATION.md#12-d-110--comprehensive-static-inspector-compatibilitysecurity-audit): D-113 remains consumed; 32/32 isolated reproduced guard checks passed, exact 60-case candidate suite prepared NOT_RUN; no external archive acquisition or CI. P0.10 runtime NOT_RUN, P0 9/20 (45%), P0-C 0/5. No acceptance credit. Exact offline preflight and viable clearance-path review before any fresh specific owner authority. Live state governs.

## Exact offline inspector and distribution viability (29 November 2026)

[Exact offline receipt](engineering/m0/P0_C_ROUTING_OFFLINE_INSPECTOR_RECEIPT.json) and [viability review](engineering/m0/P0_C_ROUTING_DISTRIBUTION_RECONCILIATION.md#13-d-110--exact-offline-preflight-and-distribution-viability): published blob 176f99ad executed offline, Python 3.13.5, 60-check gate exit 0 and clean temporary workspace. No CI or external artifact acquisition. OCI further acquisition held on publisher provenance/SBOM, rights and exact parser security/isolation; controlled source-build feasibility design proposed. P0.10 actual routing NOT_RUN, P0 9/20 (45%), P0-C 0/5, no new acceptance credit. Live state governs.

## Controlled source-build design (29 November 2026)

[Design](engineering/m0/P0_C_ROUTING_CONTROLLED_SOURCE_BUILD_DESIGN.md): exact master/gitlink/registry pins and smaller one-shot CLI profile proposed; upstream workflow metadata informs resource planning, not cold build proof. Complete signed dependency lock, security, licence, provenance and resource fit OPEN. OCI held, B1 read-only closure next. No acquisition/install/build/CI or PBF/graph; P0.10 NOT_RUN, P0 9/20 (45%), P0-C 0/5; no new acceptance. Live state governs.

## Stage B1 bounded closure (29 November 2026)

[Controlled build design, section 9](engineering/m0/P0_C_ROUTING_CONTROLLED_SOURCE_BUILD_DESIGN.md#9-stage-b1-targeted-closure--terminal-preparation-disposition-29-november-2026): relevant pinned defensive source and four ancestor commits verified, 17/17 root licence documents located/read for classification; signed dependency lock, full rights/advisory applicability and R0 resource/isolation/retention held. No B2 execution. Proposed owner-approved preparation resequence P0.11 then P0.12/P0.13 while P0.10 NOT_RUN/held; original checks/order remain until decision. P0 9/20 (45%), P0-C 0/5, no new credit. Live state governs.
