# Package 02 | Original requirement-to-source and test index

8 December 2026. Exact audited baseline 7c909bd9a5b473287fd860d4595ff28433e25761; initial application subtree dbfc0141547c97c733fef78246fa1aec7009c8e8. All 106 IDs are indexed individually against the unchanged [traceability contract](../specification/REQUIREMENTS_TRACEABILITY.md). This is a source/evidence navigation and gap register, not a second acceptance ledger or exhaustive test audit. Source inspected at module and selected predicate/assertion scope; some related markers were inspected by name only. All evidence references are candidates or bounded earlier observations, not automatic AT passes. The [scorecard](../PROJECT_STATUS_CURRENT.md) alone owns earned exits. Original clause text, scope allocation and decisions unchanged.

## Module and oracle index

All source links refer to the audited application tree; oracle IDs refer to existing C# synthetic or browser test groups in [CiAcceptanceGates](../../src/LaPioche.Recovery/CiAcceptanceGates.cs), [CiSynthetic](../../src/LaPioche.Recovery/CiSynthetic.cs), [national](../../src/LaPioche.Recovery/CiNationalOperational.cs), [scale](../../src/LaPioche.Recovery/CiNationalScale.cs), [HTTP](../../src/LaPioche.Recovery/CiOperationalHttp.cs), [process](../../src/LaPioche.Recovery/CiOperationalProcess.cs), and [browser](../../src/LaPioche.Recovery/ci-shell-browser.mjs). [CI80](../continuation/BROWSER_CI_80_RESULT.json) and [IC24](../continuation/INTEGRATION_CI_24_RESULT.json) are exact earlier evidence, not proof of the new source. Historical related CI evidence belongs to scorecard.

| Group | Source navigation | Related oracle groups |
| --- | --- | --- |
| 10 | [ShipmentExecution.cs](../../src/LaPioche.Recovery/ShipmentExecution.cs), [JourneySimulation.cs](../../src/LaPioche.Recovery/JourneySimulation.cs), [MultiStopExecution.cs](../../src/LaPioche.Recovery/MultiStopExecution.cs) | C02, N04, H04, L10–L12 |
| 11 | [OperationalCosts.cs](../../src/LaPioche.Recovery/OperationalCosts.cs), [OperationalDispatch.cs](../../src/LaPioche.Recovery/OperationalDispatch.cs), [JourneySimulation.cs](../../src/LaPioche.Recovery/JourneySimulation.cs), [OperationalAnalytics.cs](../../src/LaPioche.Recovery/OperationalAnalytics.cs) | D01, C02, L09/L10, O05, M08 |
| 12 | [OperationalResources.cs](../../src/LaPioche.Recovery/OperationalResources.cs), [JourneySimulation.cs](../../src/LaPioche.Recovery/JourneySimulation.cs), [MultiStopExecution.cs](../../src/LaPioche.Recovery/MultiStopExecution.cs) | B01, R01 resource, N04, L11/L12 |
| 13 | [JourneySimulation.cs](../../src/LaPioche.Recovery/JourneySimulation.cs), [JourneyHandover.cs](../../src/LaPioche.Recovery/JourneyHandover.cs), [MultiStopExecution.cs](../../src/LaPioche.Recovery/MultiStopExecution.cs), [web/ui.js](../../src/LaPioche.Recovery/web/ui.js) | N04, H04, L11/L12, M04/M05 |
| 14 | [OperationalAnalytics.cs](../../src/LaPioche.Recovery/OperationalAnalytics.cs), [OperationalCosts.cs](../../src/LaPioche.Recovery/OperationalCosts.cs), [web/workspace-projections.js](../../src/LaPioche.Recovery/web/workspace-projections.js), [web/ui.js](../../src/LaPioche.Recovery/web/ui.js) | C02, N05, O02/O03/O05, M07/M08 |
| 15 | [JourneySimulation.cs](../../src/LaPioche.Recovery/JourneySimulation.cs), [MultiStopExecution.cs](../../src/LaPioche.Recovery/MultiStopExecution.cs), [RecoveryStore.cs](../../src/LaPioche.Recovery/RecoveryStore.cs), [OperationalBackup.cs](../../src/LaPioche.Recovery/OperationalBackup.cs) | L03–L05, O04, N04/N06, R01–R04 process |
| 16 | [Program.cs](../../src/LaPioche.Recovery/Program.cs), [ConventionalRuntime.cs](../../src/LaPioche.Recovery/ConventionalRuntime.cs), [RecoveryStore.cs](../../src/LaPioche.Recovery/RecoveryStore.cs), [OperationalBackup.cs](../../src/LaPioche.Recovery/OperationalBackup.cs), [OperationalBasemap.cs](../../src/LaPioche.Recovery/OperationalBasemap.cs) | D205 auth/schema, H01/H02/H06/H07, R01–R04 process |
| 01 | [OperationalAnalytics.cs](../../src/LaPioche.Recovery/OperationalAnalytics.cs), [web/ui.js](../../src/LaPioche.Recovery/web/ui.js), [web/workspace-requests.js](../../src/LaPioche.Recovery/web/workspace-requests.js) | O02, MX05_NORMAL_STALE_ORACLE, MX01_CONTEXT_CONTINUITY |
| 02 | [IntelligentDispatch.cs](../../src/LaPioche.Recovery/IntelligentDispatch.cs), [OperationalBasemap.cs](../../src/LaPioche.Recovery/OperationalBasemap.cs), [web/operational-map.mjs](../../src/LaPioche.Recovery/web/operational-map.mjs), [web/workspace-projections.js](../../src/LaPioche.Recovery/web/workspace-projections.js), [web/ui.js](../../src/LaPioche.Recovery/web/ui.js) | O06/O07, S04/S05, MX01_CONTEXT_CONTINUITY; CI68/69 synthetic only |
| 03 | [OperationsDirectory.cs](../../src/LaPioche.Recovery/OperationsDirectory.cs), [CustomerReference.cs](../../src/LaPioche.Recovery/CustomerReference.cs), [OperationalDispatch.cs](../../src/LaPioche.Recovery/OperationalDispatch.cs) | D221/D225 constraints; B01, H01 |
| 04 | [Inventory.cs](../../src/LaPioche.Recovery/Inventory.cs), [InventoryNetwork.cs](../../src/LaPioche.Recovery/InventoryNetwork.cs), [OperationalDispatch.cs](../../src/LaPioche.Recovery/OperationalDispatch.cs), [ShipmentExecution.cs](../../src/LaPioche.Recovery/ShipmentExecution.cs) | C01/C02, L10, H04, CI80 ledger |
| 05 | [OperationalDispatch.cs](../../src/LaPioche.Recovery/OperationalDispatch.cs), [ShipmentExecution.cs](../../src/LaPioche.Recovery/ShipmentExecution.cs), [MultiStopExecution.cs](../../src/LaPioche.Recovery/MultiStopExecution.cs) | C01/C02, D01, L08/L10 |
| 06 | [FleetReference.cs](../../src/LaPioche.Recovery/FleetReference.cs), [OperationalResources.cs](../../src/LaPioche.Recovery/OperationalResources.cs), [OperationalDispatch.cs](../../src/LaPioche.Recovery/OperationalDispatch.cs) | B01/D01, D222, R01/R02 resource |
| 07 | [OperationsDirectory.cs](../../src/LaPioche.Recovery/OperationsDirectory.cs), [OperationalResources.cs](../../src/LaPioche.Recovery/OperationalResources.cs), [OperationalDispatch.cs](../../src/LaPioche.Recovery/OperationalDispatch.cs), [Program.cs](../../src/LaPioche.Recovery/Program.cs) | B01, D221, H01/H02 |
| 08 | [OperationalDispatch.cs](../../src/LaPioche.Recovery/OperationalDispatch.cs), [JourneyHandover.cs](../../src/LaPioche.Recovery/JourneyHandover.cs), [MultiStopExecution.cs](../../src/LaPioche.Recovery/MultiStopExecution.cs) | B01/D01, N04, L12 |
| 09 | [IntelligentDispatch.cs](../../src/LaPioche.Recovery/IntelligentDispatch.cs), [ConsolidationPreview.cs](../../src/LaPioche.Recovery/ConsolidationPreview.cs), [OperationalDispatch.cs](../../src/LaPioche.Recovery/OperationalDispatch.cs), [MultiStopExecution.cs](../../src/LaPioche.Recovery/MultiStopExecution.cs) | P3 C01/D01, N02/N03, L02/L06–L10, H03 |
| NFR | Cross-cutting source and exact build/verification contracts | IC24, CI80 and individual oracle groups above |

## Individual clauses and residual evidence

| Original ID | Preserved scope | Evidence boundary / next clause check |
| --- | --- | --- |
| FR-01-01 | C / BASE | Analytics groups and C02 independent split-order oracle; full KPI denominator matrix not established. |
| FR-01-02 | C / BASE | Request freshness and stale denial probes; actual feed disconnect/reconnect and stale value presentation not fully proved. |
| FR-01-03 | C / BASE | Exact key, scoped drill-down/context evidence; period retention across all routes not established. |
| FR-01-04 | A / DEFER | Original deferred criterion retained; no first-release AT pass or scope retirement. Related module index is navigation only. |
| FR-02-01 | C / BASE | Coordinate overlay and degraded local view; live basemap reliability and complete nine-province coordinate/attribution proof held. |
| FR-02-02 | C / BASE | Rapid filter and latest rendered IDs checked; broader combinations need exact clause matrix. |
| FR-02-03 | C / BASE | Map/list selected IDs and journey context checked; overlap disambiguation across actual road paths held. |
| FR-02-04 | C / BASE | Versioned journey recovery and labelled scenario links; actual road replan/version geometry unavailable. |
| FR-02-05 | C / BASE | Committed tick and stale request isolation; actual offline/reconnect event ordering not fully proved. |
| FR-02-06 | C / BASE | Keyboard return/reflow and sampled control contrast; selection-to-context tab sequence improved in this checkpoint; monochrome status and full keyboard map task held. |
| FR-02-07 | A / BOUNDED | Hosted filtering/replay and current counts; real user-agent zoom, full replay isolation evidence and bounded applicability remain. |
| FR-02-08 | P / DEFER | Original deferred criterion retained; no first-release AT pass or scope retirement. Related module index is navigation only. |
| FR-03-01 | C / BASE | Directory schema permits dual-purpose sites, separates province/region and bounds coordinates; individual negative assertion review pending. |
| FR-03-02 | C / BASE | Active customer and custody checked at order/publish; address/provenance clause incomplete. |
| FR-03-03 | C / BOUNDED | Order windows, active custody and shift screening exist; independent operating/loading window and disabled-origin fixture coverage not established. |
| FR-03-04 | A / DEFER | Original deferred criterion retained; no first-release AT pass or scope retirement. Related module index is navigation only. |
| FR-04-01 | C / BASE | CargoLimit and physical product dimensions used; missing dimensions and unit-conversion oracle not established. |
| FR-04-02 | C / BASE | Immediate transactions, balances and ledger; C02 aggregate conservation and CI80 fault path evidence, all movement types/negative balance clauses not individually certified. |
| FR-04-03 | C / BASE | C01 actual competing 60-case reservations, one 409; cancellation restores 100 cases/zero reserved. Bounded exact clause evidence, no new credit. |
| FR-04-04 | C / BASE | C02 6+4 split with 8 accepted/2 returned, L10 26+4 two-stop; exact 10/6/4 acceptance fixture not independently established. |
| FR-04-05 | A / DEFER | Original deferred criterion retained; no first-release AT pass or scope retirement. Related module index is navigation only. |
| FR-04-06 | P / DEFER | Original deferred criterion retained; no first-release AT pass or scope retirement. Related module index is navigation only. |
| FR-05-01 | C / BASE | C01 explicitly rejects zero quantity and invalid window; own-product business constraint documented, full invalid-input matrix not claimed. |
| FR-05-02 | C / BASE | C02 asserts requested 10, accepted 8, allocated 8, reserved 2 and BI grain; bounded exact evidence. |
| FR-05-03 | C / BASE | D01 rejects excess order, C01 rejects insufficient stock; complete concurrent publication permutations not certified. |
| FR-05-04 | C / BASE | C02 blocks cancellation after departure; optimiser C01 exposes unserved reasons. Full exception/return variants not individually certified. |
| FR-05-05 | A / DEFER | Original deferred criterion retained; no first-release AT pass or scope retirement. Related module index is navigation only. |
| FR-06-01 | C / BASE | Stable fleet keys and explicit compatible trailer pairing; reassignment/unknown safety attributes not fully tested. |
| FR-06-02 | C / BASE | B01 rejects maintenance and retains closed history; asset retirement history is not demonstrated. |
| FR-06-03 | C / BASE | D01 rejects overload, B01 rejects incompatible trailer with reason; broader vehicle classes not certified. |
| FR-06-04 | C / BOUNDED | OperationalVehicle nullable odometer and C02 unknown actual cost; assignment/history parity requires targeted verification. |
| FR-06-05 | A / DEFER | Original deferred criterion retained; no first-release AT pass or scope retirement. Related module index is navigation only. |
| FR-07-01 | C / BASE | Active reference fields and resource eligibility; inactive employee rejection/history exact test not established. |
| FR-07-02 | C / BASE | DriverAvailable and B01 unavailable/credential screening; legal rule applicability remains pending. |
| FR-07-03 | C / BOUNDED | Current W1 writer-only scope and denial checks; full Finance role roster field-level projection not established, material role changes held. |
| FR-07-04 | A / DEFER | Original deferred criterion retained; no first-release AT pass or scope retirement. Related module index is navigation only. |
| FR-08-01 | C / BASE | B01 overnight interval crosses date and unavailable driver rejected; bounded evidence. |
| FR-08-02 | C / BASE | B01 rejects shift overlap; D01 blocks overlapping bookings and booked resource changes. Concurrency variants still need clause mapping. |
| FR-08-03 | C / BASE | ValidateAndInsertPlan checks shift coverage; no statutory claim. Exact out-of-shift scenario evidence needs final review. |
| FR-08-04 | C / BASE | Cancel plan changes only published state before departure; historical references retained. Independent cancellation history and reservation parity PASS in IC25. |
| FR-08-05 | A / DEFER | Original deferred criterion retained; no first-release AT pass or scope retirement. Related module index is navigation only. |
| FR-08-06 | P / DEFER | Original deferred criterion retained; no first-release AT pass or scope retirement. Related module index is navigation only. |
| FR-09-01 | C / BASE | Insufficient stock rejected and explicit unserved; full user-facing shortage reasons require mapping. |
| FR-09-02 | C / BASE | P3 C01 repeats same fingerprint and checks explicit unserved/no-lane quantity; broader seed coverage pending. |
| FR-09-03 | C / BASE | Same candidate inputs, costs and explicit bounded search L07; no full performance guarantee. |
| FR-09-04 | C / BASE | P3 D01 rejects stale replay, H03 stale preview; actual road suitability and operational admission held. Fictional publication is not real-road approval. |
| FR-09-05 | C / BASE | Immediate transaction and resource overlap guard, C01 concurrent reservation; independent competing same-resource and same-order publication PASS in IC25. |
| FR-09-06 | C / BASE | Manual and optimiser share transaction-scoped validator; soft exception reason/permission workflow not fully established. |
| FR-09-07 | A / BOUNDED | L12/M05 handover preserves cargo and prior route context; actual future-stop road replan held. |
| FR-09-08 | P / DEFER | Original deferred criterion retained; no first-release AT pass or scope retirement. Related module index is navigation only. |
| FR-10-01 | C / BASE | C02 rejects departure quantity mismatch; browser inspection confirmation; full predeparture checklist variants pending. |
| FR-10-02 | C / BASE | Arrival vs acceptance and committed tick logic; late telemetry ordering/actual geofence not certified. |
| FR-10-03 | C / BOUNDED | C02 duplicate delivery idempotence and conflict rejection, outstanding and custody parity; bounded evidence. |
| FR-10-04 | C / BASE | C02 unresolved custody rejection and over-return rejection; exact four-case scenario and separate cost pending semantics not fully established. |
| FR-10-05 | C / BASE | Multi-route version/recovery source and L12/M05; actual road revision and original geometry history held. |
| FR-10-06 | A / DEFER | Original deferred criterion retained; no first-release AT pass or scope retirement. Related module index is navigation only. |
| FR-10-07 | P / DEFER | Original deferred criterion retained; no first-release AT pass or scope retirement. Related module index is navigation only. |
| FR-11-01 | C / BASE | Per-plan persisted price/rate and cost versions; independent price-history and zero-price rejection PASS in IC25. Missing price labelled unknown remains separate. |
| FR-11-02 | C / BASE | D01 checks 80 km fuel 25.6 L and R563.20. Exact 560 km reference oracle PASS in IC25: 179.2 L, R3942.40 at R22/L. |
| FR-11-03 | C / BASE | Committed simulation accrual and replay guards; actual stale source freeze and all duplicate telemetry variants held. |
| FR-11-04 | C / BASE | C02 asserts unknown actual; full refuel receipt vs measured consumption workflow not demonstrated. |
| FR-11-05 | C / BOUNDED | Versioned cost inputs and BI unknown ratio presentation; zero-distance and full cost oracle applicability pending. |
| FR-11-06 | A / DEFER | Original deferred criterion retained; no first-release AT pass or scope retirement. Related module index is navigation only. |
| FR-11-07 | P / DEFER | Original deferred criterion retained; no first-release AT pass or scope retirement. Related module index is navigation only. |
| FR-12-01 | C / BASE | Maintenance start blocks vehicle commit; active journey breakdown path N04. Affected plan review across all stages incomplete. |
| FR-12-02 | C / BASE | B01 generic availability rejected while maintenance open; maintenance completion leaves unavailable until explicit availability. |
| FR-12-03 | C / BASE | N04/L12 recovery and explicit handover; maintenance clearance not autonomous reallocation; full exception linkage review pending. |
| FR-12-04 | A / DEFER | Original deferred criterion retained; no first-release AT pass or scope retirement. Related module index is navigation only. |
| FR-12-05 | P / DEFER | Original deferred criterion retained; no first-release AT pass or scope retirement. Related module index is navigation only. |
| FR-13-01 | C / BASE | Operation replay guards and paused incident state; general duplicate exception linkage/no false resolution not established. |
| FR-13-02 | C / BASE | Server scope and contextual review; general acknowledge vs resolve lifecycle not independently established. |
| FR-13-03 | C / BASE | N04/L12/M05 breakdown and handover custody preservation; full operational road feasibility held. |
| FR-13-04 | C / BASE | Repair/reason/eligibility guards and history; general reopen and resolution-evidence contract not fully implemented/proved. |
| FR-13-05 | A / DEFER | Original deferred criterion retained; no first-release AT pass or scope retirement. Related module index is navigation only. |
| FR-14-01 | C / BOUNDED | C02 independent split grain and N05/L05 reopen; full numerator/denominator matrix not proved. |
| FR-14-02 | C / BASE | C02 null measured actual, planned/simulated cost distinctions; broader provenance/export review remains. |
| FR-14-03 | C / BASE | O02 filtered CSV and scoped UI; forbidden-field exclusion across all roles/exports remains open. |
| FR-14-04 | A / BOUNDED | P3 C01 deterministic comparison and O03 export; same input/cost assumptions and explicit unserved, broader trends conditional. |
| FR-14-05 | P / DEFER | Original deferred criterion retained; no first-release AT pass or scope retirement. Related module index is navigation only. |
| FR-15-01 | C / BASE | No authorised general destructive reset demonstrated; preserve isolation and require explicit scoped design decision if needed. |
| FR-15-02 | C / BASE | O04/S02 pacing and committed clock parity; actual device pause/reconnect held. |
| FR-15-03 | C / BASE | P3 deterministic comparison and L04 clock partition parity; full seed/config/provider reproduction not established. |
| FR-15-04 | C / BOUNDED | N04/L11/L12 breakdown/delay, bounded synthetic scenarios; no physical or live traffic claim. |
| FR-15-05 | C / BOUNDED | IC24 independent process recovery and isolated restore; physical owner-local restart/outage remains separate. |
| FR-15-06 | A / BOUNDED | Comparable optimisation and paired BI evidence; full matched seeded scenario/config receipt not established. |
| FR-15-07 | P / DEFER | Original deferred criterion retained; no first-release AT pass or scope retirement. Related module index is navigation only. |
| FR-16-01 | C / BASE | Identity login/secure cookies and H01/H02/H06 deny paths, prior owner login; full final security review held. |
| FR-16-02 | C / BASE | Cost version records and journey history; complete actor/reason audit for all mutations not established. |
| FR-16-03 | C / BASE | Cancellation restrictions and versioned append-only paths; explicit attempted delete across approved history not demonstrated. |
| FR-16-04 | C / BASE | Bounded basemap relay and redacted test logs; complete provider failure/privacy review not established. |
| FR-16-05 | C / BOUNDED | N06 and R04 isolated backup/restore; reset boundary and actual physical recovery held. |
| FR-16-06 | A / DEFER | Original deferred criterion retained; no first-release AT pass or scope retirement. Related module index is navigation only. |
| NFR-01 | NFR / BASE candidate | Independent bounded C01/C02/D01/L10 and recovery tests; full core invariant matrix not certified. |
| NFR-02 | NFR / BASE candidate | Hosted 150 powered/100 journeys and A1/A2 partial physical observations; target p95/scale and browser memory evidence held. |
| NFR-03 | NFR / BASE candidate | Versioned committed snapshot and hosted pacing; actual event-to-visible latency under burst/outage held. |
| NFR-04 | NFR / BASE candidate | Managed comparison and explicit search limit; historical small fixture evidence and national hosted checks; target budget/quality not fully signed off. |
| NFR-05 | NFR / BASE candidate | Immediate transactions and IC24 distinct process/restore, C01 race, IC25 competing publication and process recovery; physical outage and all fault boundaries held. |
| NFR-06 | NFR / BASE candidate | Loopback HTTPS, framework Identity, CSRF/role checks and private path controls; final scope/security/hosted review held. |
| NFR-07 | NFR / BASE candidate | CI53/71 core contrast/reflow/keyboard and reduced motion; CI84 actual 200% zoom/reflow and sampled controls PASS; compact navigation visual issue corrected and verified CI86; CI88 continuous representative keyboard tour PASS; CI89 14-state rendered visual audit PASS and bounded E2-04/E8-02 accepted; unvisited/native/icon states, full material keyboard tasks, monochrome and conformance held. |
| NFR-08 | NFR / BASE candidate | Fixture hash, persisted inputs and versions; full seed/config/external-data snapshot parity not demonstrated. |
| NFR-09 | NFR / BASE candidate | CI80 503/409 ledger failure and local map fallback; real provider/routing outage and physical reconnect held. |
| NFR-10 | NFR / BASE candidate | Recovery events, operation IDs and bounded numeric logs; comprehensive correlation and secret review held. |
| NFR-11 | NFR / BASE candidate | Modular monolith and request/projection helpers, locks and CI; large UI integration and legacy tooling review pending. |
| NFR-12 | NFR / BASE candidate | IC24 core publish and prior target observations; full reproducible device demo/rights and release held. |
| NFR-13 | NFR / BASE candidate | Scenario estimates, unknown actual, versioned cost and scoped CSV; complete provenance through all exports not established. |
| NFR-14 | NFR / BASE candidate | Invented identities, scope and private data; final POPIA retention/deletion/backup rights review held. |

106 unique IDs, 21 deferred FRs; 58 BASE, 13 BOUNDED, 21 DEFER FRs and 14 NFRs. No requirement altered or earned acceptance awarded. Distinguish exact C01/C02/B01/D01 and P3 C01/D01 assertions inspected from merely referenced markers. Original physical, rights, routing, human and final-release gates remain. Further targeted clause-level verification should be prioritised by material risk and product value, not blanket reruns. See [technical audit](PACKAGE_02_TECHNICAL_AUDIT_2026-12-08.md).
