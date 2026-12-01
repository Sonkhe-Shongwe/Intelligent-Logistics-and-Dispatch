# Batch 03 | Proposed functional requirements catalogue

**Current interpretation notice (D-155, 1 December 2026):** Historical research preserved. Original FR/NFR and AT rows unchanged; current trace and verification govern D-155 delivery. See [current directive](../specification/GEOSPATIAL_AND_R0_DIRECTIVE.md), [verification](../specification/VERIFICATION_AND_SECURITY.md) and [phase workflow](../specification/PHASE_WORKFLOW.md).

> Historical research and candidate evidence. D-085 supersedes D-053/D-079 no-login assumptions; genuine seeded local authentication, server-side scoped permissions and no anonymous public writes now govern. D-104 renews PostgreSQL/SQLite comparison without selecting an engine. For current engineering interpretation and gate variants, read [specification v1.2](../specification/README.md) and [verification](../specification/VERIFICATION_AND_SECURITY.md). Original historical evidence and IDs retained; live state governs progress.

Date: 2026-11-28. All decomposed requirements and priorities are proposals unless explicitly traceable to owner direction D-001–D-004 at capability level. Nothing implemented or tested. C = coherent core candidate; A = advanced candidate; P = pinnacle/stretch candidate. Priorities are not delivery promises; Batch 17 determines feasibility. Acceptance column describes future verification, not observed results. B01/B02 refer to the previous reports, source IDs to the source register. Module identifiers are logical, not separate services. Stable FR IDs retained even if later deferred or superseded.

## M01 | Command Centre

Basis: D-003; B01 §8; B02 §5. Dependencies: M02,M05,M09,M10,M11,M13,M14.

| ID | Tier | Proposed behaviour | Acceptance evidence |
| --- | --- | --- | --- |
| FR-01-01 | C | Display fleet, delivery, exception and cost summaries for selected operational period and region. | Totals reconcile to the drill-down records and denominator; empty scope shows no data. |
| FR-01-02 | C | Show current operational clock, data source, last update and degraded service indicators. | Disconnect feed; stale values visibly labelled and not replaced by invented zeroes. |
| FR-01-03 | C | Open affected vehicles, orders or incidents from summary indicators. | Selection navigates to same authorised entity and retains period/scope. |
| FR-01-04 | A | Provide saved personal views and comparison between depots. | Switch users; saved view and permitted depot scope remain independent. |

## M02 | Live Operations Map

Basis: D-003; D-004; B02 S-019,S-020,S-026. Dependencies: M03,M06,M09,M10,M13,M15,M16.

| ID | Tier | Proposed behaviour | Acceptance evidence |
| --- | --- | --- | --- |
| FR-02-01 | C | Render licensed South African road geography, depot/customer markers, powered vehicles and route geometries with national-to-local zoom and pan. | Fixture spanning nine provinces displays correct coordinates and attributable source; unavailable map data triggers explicit fallback. |
| FR-02-02 | C | Filter by province/region, depot, asset class, driver, journey status, priority, incident and freshness; show matching map/list/count. | Combined filters produce same IDs across views; clear restores permitted set. |
| FR-02-03 | C | Click route, vehicle, facility or stop to display related trip, assignment, cargo summary, planned/remaining distance, ETA and status. | Select overlapping routes through disambiguation; list selection and map selection agree. |
| FR-02-04 | C | Distinguish planned, travelled, remaining, revised and unavailable routes by labels/styles, with timestamp and source. | Replan preserves original version; missing geometry is not drawn as verified road route. |
| FR-02-05 | C | Update positions as telemetry arrives; preserve selection and viewport, show last-known and unknown positions. | Older/duplicate event cannot move marker backwards in event time; disconnect marks stale; reconnect reconciles. |
| FR-02-06 | C | Provide keyboard-operable linked table/detail alternative, not colour-only status. | Complete selection/filter task without mouse; labels distinguish statuses in monochrome. |
| FR-02-07 | A | Add clustering, saved filters, layer controls, trip history/replay and geofence arrival suggestions. | Zoom/filters preserve asset totals; replay never changes live trip or stock. |
| FR-02-08 | P | Add licensed traffic/weather/tolls and alternative route overlays with source freshness. | Provider unavailable: disable overlay, retain usable core; no false live status. |

## M03 | Company Network

Basis: D-002; B01 §3–4. Dependencies: M04,M05,M06,M07,M16.

| ID | Tier | Proposed behaviour | Acceptance evidence |
| --- | --- | --- | --- |
| FR-03-01 | C | Maintain company, regions, facilities, facility roles, service territories and geographic coordinates. | One facility can be factory and DC; province distinct from operating region; invalid coordinates rejected. |
| FR-03-02 | C | Maintain fictional customers, delivery locations, receiving windows and handling restrictions. | Order must reference active receiving location; facility and customer addresses are labelled fictional. |
| FR-03-03 | C | Record facility operating windows and loading capability. | Plan outside site window is flagged; disabled facility cannot originate new trip. |
| FR-03-04 | A | Schedule capacity-limited loading bays and transfer corridors. | Two simultaneous bookings beyond dock capacity rejected. |

## M04 | Products and Inventory

Basis: B01 S-009,S-013; D-011,D-012. Dependencies: M03,M05,M09,M10,M13.

| ID | Tier | Proposed behaviour | Acceptance evidence |
| --- | --- | --- | --- |
| FR-04-01 | C | Maintain SKU, product units/conversions, weight, volume, lot/expiry and handling profile. | Invalid or absent required physical dimensions block allocation; conversion conserves quantities. |
| FR-04-02 | C | Maintain minimal demo stock ledger by facility, SKU, lot and custody state. | Opening balance plus movements reconciles to stock; negative available stock rejected. |
| FR-04-03 | C | Reserve/release stock atomically for order lines; exclude held or expired stock. | Concurrent reservation cannot allocate the same units twice; release only unused reservations. |
| FR-04-04 | C | Track loading, in-transit custody, acceptance, rejection, return receipt and authorised write-off. | For a ten-case load, six accepted plus four returned reconciles to ten; no unexplained disappearance. |
| FR-04-05 | A | Support configurable earliest-expiry-first selection and returnable packaging counts. | Hold/expiry constraints override selection; reusable packaging tracked separately. |
| FR-04-06 | P | Provide replenishment suggestions based on inventory/demand history. | Suggestion cannot silently create or reserve stock; forecast uncertainty recorded. |

## M05 | Orders and Shipments

Basis: D-002; B01 S-008; B02 S-029. Dependencies: M03,M04,M09,M10,M13.

| ID | Tier | Proposed behaviour | Acceptance evidence |
| --- | --- | --- | --- |
| FR-05-01 | C | Create internal transfer and own-product customer distribution orders with unique ID, line items, priority, source/destination and promised window. | Invalid quantities or delivery window rejected; no third-party freight assumed. |
| FR-05-02 | C | Track order and line-level fulfilment separately from shipment and trip. | One order split between two trips aggregates accepted quantity only. |
| FR-05-03 | C | Consolidate multiple orders into shipments/manifests and split eligible order lines. | Allocation never exceeds outstanding quantities or reserved stock. |
| FR-05-04 | C | Show shortages, unassigned demand, overdue orders and reasons; allow controlled cancellation. | Cancellation after departure requires exception/return workflow; unserved orders remain visible. |
| FR-05-05 | A | Validate bulk order import with preview, row errors and duplicate detection. | Import same reference twice does not duplicate demand. |

## M06 | Fleet Management

Basis: D-003; B01 §3,§7; B02 S-021. Dependencies: M03,M07,M08,M09,M10,M12.

| ID | Tier | Proposed behaviour | Acceptance evidence |
| --- | --- | --- | --- |
| FR-06-01 | C | Maintain powered assets and trailers independently with identifiers, type, home depot, fuel type, capacity and dimensions. | A trailer can be reassigned without duplicating its identity; unknown safety attributes block incompatible planning. |
| FR-06-02 | C | Distinguish availability, reservation, active assignment, maintenance and out-of-service. | Maintenance-blocked vehicle cannot be committed; historical asset remains traceable after retirement. |
| FR-06-03 | C | Check tractor/trailer compatibility and weight, volume, pallet and cargo eligibility. | Test overloaded or incompatible pair; rejection includes reason. |
| FR-06-04 | C | Expose asset profile, mileage, current assignment, last-seen telemetry, costs and inspection history. | Missing odometer/fuel sensor shown unknown; history does not overwrite current assignment. |
| FR-06-05 | A | Support utilisation history, repositioning and replacement asset comparison. | Replacement unavailable or insufficient capacity excluded with reason. |

## M07 | Workforce Management

Basis: D-003; B01 S-012; B02 S-021. Dependencies: M03,M08,M09,M10,M16.

| ID | Tier | Proposed behaviour | Acceptance evidence |
| --- | --- | --- | --- |
| FR-07-01 | C | Maintain synthetic employees, departments, roles, home depot and employment status. | Inactive employee excluded from new work; historic trips retain references. |
| FR-07-02 | C | Record driver licence class, PrDP where applicable, qualification validity and permitted vehicle categories. | Expired or incompatible credential blocks plan; legal rules marked pending Batch 16 validation. |
| FR-07-03 | C | Show assignment, shift and training/credential expiry summary according to access. | Finance viewer cannot access unnecessary private roster details. |
| FR-07-04 | A | Provide qualification expiry reminders and replacement candidate search. | Candidates filtered by date, depot and role; reminder does not renew credential. |

## M08 | Employee Roster

Basis: D-003; B01 §4,§7; R-02,R-18. Dependencies: M03,M06,M07,M09,M10.

| ID | Tier | Proposed behaviour | Acceptance evidence |
| --- | --- | --- | --- |
| FR-08-01 | C | Create and edit shift intervals, leave, breaks and availability using explicit time zone and dates. | Overnight shift crosses midnight correctly; unavailable employee rejected. |
| FR-08-02 | C | Show employee schedule by depot, role and time; link driver to trip assignment. | Simultaneous assignment conflict is highlighted and blocked at commit. |
| FR-08-03 | C | Validate qualification and shift coverage across trip including configured rest constraints. | Journey extending beyond permitted roster interval is rejected or split; no invented statutory limits. |
| FR-08-04 | C | Record approved changes and release assignment when operationally available. | Cancelling trip releases only its resource reservation; historical roster preserved. |
| FR-08-05 | A | Support planned multi-driver handover and crew coverage warnings. | Handover at eligible stop preserves trip; no overlapping duty or unassigned active leg. |
| FR-08-06 | P | Generate candidate roster under configurable demand and staffing constraints. | Unfilled shifts explicitly reported; approval and legal checks required. |

## M09 | Dispatch and Optimisation

Basis: D-002,D-003; B02 S-018,S-020,S-033. Dependencies: M03,M04,M05,M06,M07,M08,M11,M12.

| ID | Tier | Proposed behaviour | Acceptance evidence |
| --- | --- | --- | --- |
| FR-09-01 | C | Display pending demand, ready stock, eligible resources and delivery windows in planning workspace. | Select order with shortage; visible reason and no fake available stock. |
| FR-09-02 | C | Generate manual and reproducible simple baseline candidate plans; evaluate route distance/time, cost, constraints and unserved demand. | Identical fixture yields documented baseline; every omitted order has explicit status/reason. |
| FR-09-03 | C | Generate improved constraint-aware candidate using evaluated algorithm/solver and road data; keep alternatives and objective basis. | Compare same inputs, constraints and cost assumptions; timeout/partial result clearly shown. |
| FR-09-04 | C | Independently validate capacity, cargo, availability, qualifications, route suitability, stock and schedule before commitment. | Injected invalid or stale candidate cannot publish; unknown road suitability blocks operational approval. |
| FR-09-05 | C | Publish versioned plan with atomic reservations; preserve draft, rejected and superseded versions. | Two competing commits cannot double-book asset or reserve same stock; conflict prompts refresh. |
| FR-09-06 | C | Allow dispatcher edit and revalidate, show warnings/hard constraints separately. | Manual edit cannot bypass hard safety rules; soft exception needs reason and permission. |
| FR-09-07 | A | Compare recovery alternatives and route/vehicle trade-offs, multi-depot and multi-day planning. | Completed stops unchanged; future stops reassigned with new version and custody records. |
| FR-09-08 | P | Explore rolling-horizon optimisation and what-if cost/service weights. | Candidate remains advisory; no unsupported claim of global optimality or autonomous authority. |

## M10 | Journey Execution

Basis: B01 §5; B02 S-024,S-025,S-029. Dependencies: M02,M04,M05,M06,M08,M09,M11,M13.

| ID | Tier | Proposed behaviour | Acceptance evidence |
| --- | --- | --- | --- |
| FR-10-01 | C | Confirm inspection, load manifest, actual quantities and dispatch prerequisites before departure. | Missing inspection or quantity discrepancy blocks departure until resolved/revalidated. |
| FR-10-02 | C | Record departure, leg movement, stop arrival, service start/end and ETA with timestamp/source. | Arrival or geofence event alone cannot complete order; late telemetry does not regress status. |
| FR-10-03 | C | Capture accepted/rejected/short quantities and delivery evidence with identity, timestamp and reason. | Partial delivery leaves outstanding demand and remaining custody; duplicate receipt has no extra effect. |
| FR-10-04 | C | Record return/unloading, transfer custody and close trip only after disposition and resource release checks. | Trip with four unresolved cases cannot silently close; cost reconciliation may remain separately pending. |
| FR-10-05 | C | Display trip timeline, route version, actual distance, planned/actual progress and discrepancies. | Revised route retains historical execution and original plan. |
| FR-10-06 | A | Support driver-facing interface and offline queued evidence with conflict reconciliation. | Reconnect same offline event twice changes inventory once; conflicts reviewed. |
| FR-10-07 | P | External driver/customer tracking portals and real sensor integrations. | Separate scope, consent/access controls, provider evidence required. |

## M11 | Fuel and Cost Intelligence

Basis: D-003; B01 S-011,S-014; R-08,R-20. Dependencies: M06,M09,M10,M14.

| ID | Tier | Proposed behaviour | Acceptance evidence |
| --- | --- | --- | --- |
| FR-11-01 | C | Maintain petrol/diesel price versions with grade, region, effective date, basis, currency and source. | Price change does not retroactively overwrite prior estimate; missing price labelled unknown. |
| FR-11-02 | C | Calculate planned litres and cost from routed distance, vehicle efficiency and price version, including required return legs. | Illustrative 560 km at 32 L/100 km and R22/L yields 179.2 L and R3942.40; no live price claim. |
| FR-11-03 | C | Update accrued estimated fuel consumption/cost as valid journey distance increases; show remaining estimate and freshness. | Replay duplicate position does not accrue twice; stale source freezes accrual visibly. |
| FR-11-04 | C | Record actual fuel purchases, measured consumption if available, and estimate/actual/variance separately. | Refuel receipt cannot masquerade as measured trip consumption; missing actual stays unknown. |
| FR-11-05 | C | Record tolls, labour and maintenance allocation when applicable; show planned, accrued and reconciled cost ledger. | Totals reproduce from versioned inputs; zero-distance cost/km is not applicable. |
| FR-11-06 | A | Estimate load, idle and terrain influence and refuelling options with uncertainty. | Model assumptions and version visible; benchmark against synthetic truth or actual evidence, not guesses. |
| FR-11-07 | P | Integrate licensed current price/toll/fuel-card sources if feasible. | Provider unavailable uses labelled last verified or manual value, not invented live value. |

## M12 | Maintenance

Basis: B01 §7; B02 S-021; R-19. Dependencies: M06,M09,M10,M13.

| ID | Tier | Proposed behaviour | Acceptance evidence |
| --- | --- | --- | --- |
| FR-12-01 | C | Record inspection, defect severity, service history, due mileage/date and maintenance eligibility. | Blocking defect marks unavailable and triggers affected plan review. |
| FR-12-02 | C | Create and close work orders with odometer/date, findings and authorised clearance. | Unresolved safety defect cannot return to service via generic edit. |
| FR-12-03 | C | Record breakdown and affected journey/asset, estimated return-to-service and actual completion. | Incident opens exception; maintenance clearance does not automatically reassign trip. |
| FR-12-04 | A | Schedule maintenance alongside fleet availability; notify due service and analyse downtime. | Planned maintenance conflicts surfaced before dispatch; due threshold configurable. |
| FR-12-05 | P | Evaluate predictive maintenance only with meaningful data and evaluation. | Synthetic model labelled demonstration; no actual failure prediction claim. |

## M13 | Exception Management

Basis: B01 §5,§9; B02 S-024; R-14,R-24. Dependencies: M02,M04,M05,M06,M08,M09,M10,M12.

| ID | Tier | Proposed behaviour | Acceptance evidence |
| --- | --- | --- | --- |
| FR-13-01 | C | Create deduplicated exceptions for breakdown, late arrival, stale feed, stock shortage, rejection or eligibility failure. | Repeated event links same active exception; no false resolution from missing data. |
| FR-13-02 | C | Display severity, affected orders/assets, timestamp, source, owner and impact; acknowledge/assign. | Acknowledgement does not equal resolution; authorised scope enforced. |
| FR-13-03 | C | Support manual recovery and compare candidate replan for remaining work; validate and publish new version. | Breakdown preserves completed stops/cargo; no reallocation before documented handover feasibility. |
| FR-13-04 | C | Resolve with action, evidence and reason; retain history and residual impact. | Resolution without required evidence rejected; reopen with history. |
| FR-13-05 | A | Prioritise exceptions by SLA, service and cost impact and propose recovery actions. | Ranking explanation visible; dispatcher can reject recommendation. |

## M14 | Analytics and Reporting

Basis: B01 S-015,§8; B02 S-023. Dependencies: M01,M04,M05,M06,M08,M09,M10,M11,M12,M13.

| ID | Tier | Proposed behaviour | Acceptance evidence |
| --- | --- | --- | --- |
| FR-14-01 | C | Compute OTIF, overdue/unserved, fleet availability, payload utilisation, empty distance, fuel efficiency and cost/km from recorded events. | Fixture independently reconciles each numerator/denominator; split orders handled correctly. |
| FR-14-02 | C | Compare plan vs actual time, distance, cost and delivery outcome with scope and provenance. | No actual series fabricated; estimate visually distinct. |
| FR-14-03 | C | Filter period, depot, vehicle class and source; drill into underlying records and export authorised summary. | Export matches filtered rows and excludes forbidden fields. |
| FR-14-04 | A | Trend analysis, baseline vs improved dispatch metrics and exception/maintenance performance. | Comparison uses same demand and constraints; include solver runtime and unserved count. |
| FR-14-05 | P | Forecast demand and resource requirements with evaluated methods and uncertainty. | Holdout evaluation and baseline required; no unsupported prediction claims. |

## M15 | Simulation Centre

Basis: D-013; B01 §9; B02 §5–8. Dependencies: M03–M14,M16.

| ID | Tier | Proposed behaviour | Acceptance evidence |
| --- | --- | --- | --- |
| FR-15-01 | C | Create isolated fictional company scenario with seed, config, scenario clock and run ID. | Reset requires explicit confirmation and cannot affect other run or real records. |
| FR-15-02 | C | Start, pause, resume, single-step and accelerate simulated events, including route movement and fuel. | Pause freezes simulation clock and events; wall clock remains separate. |
| FR-15-03 | C | Generate canonical time-stamped positions, order/delivery and operational events from documented seed and scenario inputs. | Same deterministic inputs reproduce event sequence/outcome under defined solver/provider assumptions. |
| FR-15-04 | C | Inject breakdown, late delivery, stock shortage and duplicate/late telemetry to demonstrate recovery. | Scenario audit shows injected cause; no physical vehicle or live traffic claim. |
| FR-15-05 | C | Persist scenario checkpoint and replay history without mutating live state. | Restart restores approved scenario state or explicitly reports failed recovery. |
| FR-15-06 | A | Run paired baseline/improved scenarios, compare metrics and export reproducible receipt. | Same seed/config/inputs and constraint version; differences attributable and documented. |
| FR-15-07 | P | Evaluate richer stochastic demand and traffic models or real telemetry adapters. | Do not mix real and synthetic without explicit environment/source separation. |

## M16 | Administration

Basis: D-004; B01 §4; B02 §6; S-038. Dependencies: All.

| ID | Tier | Proposed behaviour | Acceptance evidence |
| --- | --- | --- | --- |
| FR-16-01 | C | Simple genuine local username/password sign-in using seeded fictional accounts; no mandatory external account, registration, email verification or OTP (D-085). Maintain workspace-scoped commands and attributable audit; exact role matrix proposed. | Local sign-in works without external identity setup; invalid login and unauthorised commands rejected; no public writable unauthenticated API. |
| FR-16-02 | C | Maintain authorised configuration versions for units, operational rules, source freshness and price assumptions. | Historical trip calculation uses original version; changes audit actor/reason. |
| FR-16-03 | C | Keep append-only audit events for consequential actions and corrections; retain links to affected records. | Attempted deletion of approved plan history blocked; corrections append new evidence. |
| FR-16-04 | C | Show source health, connection status, errors and safe recovery; do not expose secrets. | Provider failure no credentials in UI/logs; status remains truthful. |
| FR-16-05 | C | Support controlled backup, restoration and demo reset with explicit scope. | Restore fixture recovers expected records; reset cannot cross scenario boundaries. |
| FR-16-06 | A | Saved views, role-appropriate departmental views, scoped data export and configurable notifications; exact role matrix and account administration scope pending. | Views and exports respect workspace and applicable server permissions; cosmetic roles are not represented as security controls. |

## Non-functional requirements

Targets explicitly marked provisional are engineering hypotheses for measurement, not achieved results or owner-approved service levels. All other criteria remain proposed. No performance claims.

| ID | Area | Proposed criterion and verification | Basis / dependent batches |
| --- | --- | --- | --- |
| NFR-01 | Correctness | All core invariants pass positive and negative tests; no hard safety/stock/resource violation in committed fixtures. | B01 §9,R-01–03,R-14,R-24; 06,10,13,15 |
| NFR-02 | Map responsiveness | Provisional benchmark: 150 powered assets, 100 active routes, 1 position update per asset per 5 s; p95 filter/selection feedback <=500 ms on declared target machine after initial load; measure and revise in 04/17. | D-003,R-11,R-23; 04,14,17 |
| NFR-03 | Live update latency | Provisional p95 accepted event-to-visible latest state <=2 s under declared fixture, excluding labelled external network delay; test burst, disconnect and ordering; freshness thresholds TBD. | D-003,R-04,R-09; 07,11,17 |
| NFR-04 | Optimisation runtime | Provisional small fixture 25 orders/12 vehicles <=10 s for usable candidate; national fixture budget and quality threshold TBD in 06/17. Timeout explicit, no invalid plan. | D-003,R-14; 06,17 |
| NFR-05 | Durability | Committed plan, stock and delivery outcomes survive restart; duplicate and concurrent commands tested; transaction failure leaves no partial allocations. | R-02,R-03,R-09; 10,11,15 |
| NFR-06 | Security | Local-first authenticated profile: restrict network exposure, preserve workspace/entity scoping, least privilege, safe commands, established password/session security and secrets protection. Optional hosted profile requires HTTPS, protected admin, isolation, persistent keys and separate security review/deployment approval. | D-085/086,S-038,R-05,R-81; 11,16,16A,17 |
| NFR-07 | Accessibility | Propose WCAG 2.2 AA target for applicable web UI; keyboard, contrast, labels, non-colour cues, motion control, accessible status and linked table; evaluate applicability if desktop. | S-037,D-004,R-15; 14,15 |
| NFR-08 | Reproducibility | Record seed, time, input/config and version hashes, environment and external-data snapshots when permitted; repeat fixed scenario and compare meaningful outputs. | R-13; 07,15,17 |
| NFR-09 | Degraded operation | Map/provider/solver outage does not destroy committed state; explicit unavailable status, recover snapshot/delta; no silent straight-line route fallback. | R-06,R-07,R-09; 04,05,11,12 |
| NFR-10 | Observability | Correlate commands, events, job IDs and run IDs; record errors/latency/health without personal or secret data; demonstrate incident trace. | R-09,R-12; 11,15,16 |
| NFR-11 | Maintainability | Logical ownership and dependency rules, documented interfaces, automated tests/migrations and repeatable setup; no architecture style chosen yet. | D-014,D-016,R-10; 08,09,15 |
| NFR-12 | Deployment and cost | Reproducible bounded demo with documented hardware/storage/network, no undisclosed paid dependencies; actual limits and monthly cost ceiling TBD in 17. | R-06,R-11,R-12; 09,12,17 |
| NFR-13 | Data provenance | Label synthetic, measured, imported, estimated, stale and unknown distinctly; units/time/source/version retained; export same provenance. | D-003,D-013,R-04,R-20; 07,12,13 |
| NFR-14 | Privacy and retention | Synthetic identities for demo, scope sensitive data, define retention/deletion and backup access after POPIA review; no real tracking without authority. | R-05; 16 |

## Change control

Record parent decision, rationale, impact, dependency and acceptance evidence when changing any ID; preserve superseded IDs and trace links. Requirement coverage is not implementation completion. See [functional discovery](03_FUNCTIONAL_DISCOVERY.md), [decision register](../DECISIONS.md), [source register](../SOURCE_REGISTER.md).


## Owner scope amendment: D-053 (2026-11-28)

Owner explicitly rejects authentication/login setup for Lapioche initial release, citing House Price Intelligence setup friction. D-053 approves no mandatory login/authentication feature for initial local portfolio release. Local-only loopback, synthetic default operator, optional simulated departmental role selection (not access control), no public writable unauthenticated deployment are proposed safeguards. Keep workspace isolation, operational audit, data integrity, secrets protection and safe reset. Real multi-user authentication/authorisation deferred until separately authorised. Historical research remains evidence, not binding scope. FR-16-01/06 and NFR-06 are revised in place, retaining IDs; prior wording remains in Git history. Any older references to mandatory authentication/role login in discovery, architecture, technology, data design and verification gates are superseded for initial local scope. Security review and negative isolation tests remain mandatory before claims; no authentication implementation authorised.


## Owner scope amendment: D-069 (2026-11-28)

Mandatory dark theme D-004 superseded. Professional whitespace-oriented visual exploration permitted; exact palette, theme count and motif remain proposals. NFR-07 accessibility and FR-02 map usability remain unchanged in behaviour; their D-004 historical trace should now be read with D-069. No new mandatory UI library, theme, or screen implementation scope. See [Batch 14](14_UI_UX_AND_DESIGN_SYSTEM.md) and [screen catalogue](14_SCREEN_AND_INTERACTION_CATALOGUE.md).

## Owner scope amendment: D-084–086 (2026-11-28)
Graduate portfolio scope, simple genuine local login, local data control and cloud readiness supersede conflicting D-053 authentication wording. Earlier D-053 amendment is historical. FR-16-01/06 and NFR-06 revised with IDs and tiers preserved. Full role matrix, database, host and security gates remain proposals. See [Batch 16A](16A_GRADUATE_PORTFOLIO_SCOPE_CONSOLIDATION.md). No implementation or deployment approved.
