# Batch 13 | Operational business rules, lifecycle and KPI definitions

> Historical research and candidate evidence. D-085 supersedes D-053/D-079 no-login assumptions; genuine seeded local authentication, server-side scoped permissions and no anonymous public writes now govern. D-104 renews PostgreSQL/SQLite comparison without selecting an engine. For current engineering interpretation and gate variants, read [specification v1.2](../specification/README.md) and [verification](../specification/VERIFICATION_AND_SECURITY.md). Original historical evidence and IDs retained; live state governs progress.

Date: 2026-11-28. Status: bounded package accepted for progression 2026-11-28 by owner 'next' following Batch 13 review and revised theme direction; live state governs status; no proposed policy approved. Owner "next" after Batch 12 review and Batch 13 preview authorises Batch 13 and bounded acceptance of Batch 12 for progression only. D-053 no mandatory login and D-054 working LaPioché Logistique branding remain. No new company policy, legal certification, real operation, implementation or payroll system approved.

## 1. Basis and boundaries

Owner direction D-002–004: own-product nationwide distribution, workforce, fuel and map. Fictional non-alcoholic shelf-stable beverage model and company scale are still proposals. [Functional catalogue](03_FUNCTIONAL_REQUIREMENTS_CATALOGUE.md), [logical model](10_LOGICAL_DATA_MODEL.md), [optimisation](06_ALGORITHMS_AND_INTELLIGENT_DISPATCH.md), [simulation](07_REAL_TIME_SIMULATION_AND_DIGITAL_TWIN.md), [external data](12_SOUTH_AFRICAN_EXTERNAL_DATA_AND_INTEGRATIONS.md) and [architecture](08_APPLICATION_ARCHITECTURE_AND_SYSTEM_DESIGN.md) support the rules below. New references S-232–244 retrieved (13), S-245 indexed only. S-232 original legislation vs S-233 historical amended consolidation explicitly distinguished; no comprehensive current legal opinion. All BR13 IDs are proposed rule IDs, not replacements for FR IDs. Classification H = hard invariant for synthetic operation; P = configurable proposed policy (hard when applicable); S = soft objective; legal applicability separately determined. Unknown critical evidence blocks publication under approved synthetic policy or is explicitly labelled unverified; no real-road safety claim. Use a versioned rule set with effective period, source, scope, units, approved status, reason code, severity and independently executable validator/test. No operator override of hard constraints. Manual and solver/simulation commands use same validator; simulated actors are audit attribution, not authentication.

## 2. Legal context and applicability

S-238 government guidance lists goods vehicles above 3500 kg GVM for PrDP, additional to ordinary licence. S-239 distinguishes rigid and articulated combinations by GVM/GCM; a rigid heavy licence alone cannot be assumed appropriate for a heavy articulated combination. Record credential class, scope, validity and status; no invented real ID. S-240 says heavy-load vehicles require annual roadworthiness testing before licence renewal. Model documents and effective validity, not blanket claim of certification. S-243 historical 2014 amendment text 330B/330C addresses load/axle mass records and goods declaration; applicability, current amendments and exact vehicle limits not verified. No axle/legal limit hard-coded from generic vehicle type. S-242 reg 13 general transport hygiene includes cleanliness and avoiding contamination even for packaged goods; some extra conditions for food not in sealed liquid/dustproof packaging. Confirm certificate of acceptability and exceptions, product-specific rules and amendments B16.

S-232 original BCEA sections 9/10/14/15 include ordinary hours and rest, but original overtime wording differs from 2004 consolidation S-233 (s10 amended to weekly overtime and 12-hour daily work cap under agreement, possible collective variation). S-233 general ordinary hours 45/week, 9/day for <=5 days or 8/day for >5, default meal after >5 continuous work hours and 12h daily/36h weekly rest, with statutory exceptions/agreements. Do not blindly deploy this historical text as current law. S-234 lists later amendments; S-235 2026 threshold notice reports R269900.90 annual earnings threshold effective 1 May 2026 excluding listed sections for above-threshold employees. Not exemption from general safety duty. S-236 main agreement clause 1 defines activities for hire or reward, verified page 5; own-account beverage manufacturer cannot be assumed in or out of NBCRFLI without legal scope determination. S-237 says 2026 amendments extended to non-parties within industry from 13 April 2026 to 28 Feb 2027; underlying Gazette not verified. Other applicable bargaining councils, road-specific driving/fatigue rules, holidays/night/overtime/allowances and employment arrangements unresolved B16. Never adopt foreign EU/US driver limits as SA law. Proposed synthetic fixture stricter simple daytime policy: 8 work hours/day, 40/week, no overtime, 60 min meal after at most 5 work hours, at least 12h daily and 36h weekly rest, continuous driving cap configurable with safe stopping and no assumed statutory value. 06:00–15:00 includes one hour genuine break, 8h work. These are fictional rules for demonstration only; no legal guarantee.

## 3. Workforce and roster rules

| Rule | Class | Constraint and failure behaviour |
| --- | --- | --- |
| BR13-01 | H | Employee active, relevant role, required credential class and validity cover whole assignment; missing/revoked/expired -> ineligible |
| BR13-02 | H | Duty and assignment intervals finite [start,end); no overlap, include loading, driving, required waiting, unloading, inspections and handover; actual rest means no duty |
| BR13-03 | P | Versioned daily/weekly work and rest, continuous drive and meal thresholds; assess prior duty before horizon and future commitments; no reset at midnight or depot boundary |
| BR13-04 | H | Leave/absence/unavailability blocks assignment; new absence during active assignment raises incident and recovery, no silently deleted shift |
| BR13-05 | P | Overtime/night work disabled in core fixture; advanced explicit agreements, allowance and labour regime only after B16; no payroll calculation claim |
| BR13-06 | H | Driver location/availability at departure, compatible combination and handover; no teleport or duplicate assignment |
| BR13-07 | S | Prefer equitable workload, familiar region and low overtime among feasible choices; no sensitive demographic optimisation |

Separate roster shift (scheduled duty), actual activity ledger (driving, loading, service, waiting, genuine break, off-duty) and resource commitment. Rest and availability derive from events, not colour. Count on-duty waiting even if wheels stopped unless verified break policy. Break must be at suitable stopping point; do not pause on arbitrary route edge or count loading as rest. Split long-haul trips into feasible duty periods and planned rest or validated driver change; vehicle/cargo remains committed until actual release. Shift crossing midnight grouped using rule-specific work day/week, not UTC date alone. Example 06:00–15:00 with 10:00–11:00 genuine break; 1h inspection/loading + 5h driving (split around break) + 2h unloading/return duty = 8h duty, no overtime; route ETA must include break. Candidate requiring 9h work rejected under synthetic cap even if cheap. Exact legal duty classification and driving cap pending.

## 4. Fleet, capacity and warehouse

| Rule | Class | Constraint and failure behaviour |
| --- | --- | --- |
| BR13-08 | H | Vehicle and trailer are distinct resources, compatible combination, valid specifications, rated capacity and coupling; unavailable or missing spec blocks |
| BR13-09 | H | At each leg compute loaded mass, volume and pallet footprint independently, including returns/packaging and pickups; no dimension exceeds limit |
| BR13-10 | H | Actual gross vehicle/combination and axle group/loading evidence, height/width/length and route restrictions checked; mass aggregate alone not proof of axle compliance |
| BR13-11 | H | Valid registration/roadworthiness and required inspection, no blocking defect, load secured and hygiene clearance; no dispatch on unknown critical synthetic evidence |
| BR13-12 | P | Facility and receiving windows, loading equipment, handling profile and dock capacity; hold or reject incompatible booking |
| BR13-13 | H | Load manifest matches reserved SKU/lot/quantity, vehicle and trip; actual loaded quantities checked before departure |
| BR13-14 | H | Route must respect truck profile and known restrictions; missing graph or unsuitable road is not replaced by straight line |
| BR13-15 | P | Maintenance date/odometer limits and fuel reserve from versioned vehicle policy; warning vs block configured, hard block cannot override |

Illustrative fixture not actual rated/legal capacity: rigid truck payload 8000kg, 36m3, 18 pallet spaces. 16 pallets each 450kg and 2m3 = 7200kg,32m3,16 spaces; 2 more each 450kg => 8100kg (over mass) although volume 36 and pallets18 pass. Conversely light bulky cargo can fail volume. Capacity evaluated at each stop (remaining plus pickup/return), no fixed average. Combination tare plus actual cargo/driver/fuel/equipment with consistent tare definition; avoid double counting included masses. Axle load distribution requires verified load placement/measurement; synthetic fixture may use explicitly labelled capacity envelope, not legal certificate. Do not claim pallet count means geometric packing feasibility. Load bay schedule with individual bay resource or interval capacity counter; one bay 08:00–09:00 and 09:00–10:00 allowed, overlapping exceeds one-bay capacity. Reserve capacity before departure, arrival waiting consumes duty and possibly fuel, no automatic instant loading. Core may use one simple bay queue; advanced multi-bay booking and packing model deferred if feasibility fails.

## 5. Stock and shipment rules

| Rule | Class | Constraint and failure behaviour |
| --- | --- | --- |
| BR13-16 | H | Integer base units, versioned conversion/spec, lot/SKU match; no negative, fractional case or unknown physical specification |
| BR13-17 | H | Available = on-hand minus active reservation in eligible account; reserved <= on-hand; no concurrent overselling |
| BR13-18 | P | FEFO earliest eligible expiry first, minimum remaining shelf life at expected delivery, held/recalled/damaged/expired ineligible; FIFO tie-break |
| BR13-19 | H | Reservation only commits quantity, load transfers custody; each movement same lot and equal positive debit/credit, explicit opening/write-off source/sink |
| BR13-20 | H | Outstanding order = requested minus valid cancellations minus accepted quantities; no accepted > requested minus cancellations; prevent double allocation |
| BR13-21 | H | Returns, rejected and short quantities distinct; rejection stays in trip custody until valid disposition, discrepancy not automatic write-off |
| BR13-22 | H | Lot recall/hold blocks new loading and identifies existing depot/trip/customer custody; historical deliveries retained, affected shipments raised as incidents |
| BR13-23 | H | Internal transfer requires source dispatch and receiving acceptance; destination cannot sell/allocate goods still in transit |
| BR13-24 | P | Return packaging separate reusable asset/quantity category, not automatically added to saleable product; defer complex deposit accounting |

GS1 S-244 event/key-data distinction informs record identity, what/where/when/why and custody. No formal GS1 or EPCIS conformance. Example SKU lot A expires in 5 days, B in 30, customer requires 7 days at arrival tomorrow: A ineligible despite FEFO, B candidate. 100 cases -> reserve 30 -> load 30 -> accept 24 -> rejected 6 returned quarantine: depot 70 available + 6 quarantine, customer 24, truck 0; total100 and order 6 outstanding. No immediate disposal/release from quarantine. Recall search includes accepted history, not only current warehouse. Split shipments conserve ordered and allocated quantities; immutable compensation corrections with reason and command ID. Reject duplicate delivery or movement receipt with different content. Physical transfer at recorded shared location/time and manifest update for breakdown; no teleport.

## 6. Dispatch and execution lifecycle

| Rule | Class | Constraint and failure behaviour |
| --- | --- | --- |
| BR13-25 | H | Candidate immutable snapshot includes demand, stock, eligibility, graph/profile, cost, time and policy versions; candidate not commitment |
| BR13-26 | H | Independent validation of final route legs, load state, windows, shift, credentials, resource, stock, fuel and required evidence; failed/unknown critical condition no publish |
| BR13-27 | S | Lexicographic feasible/service-first objective; priority demand and remaining service before cost/distance; explicit unserved reasons, no forced invalid plan |
| BR13-28 | H | Publish atomically with current versions, commitments, stock holds, audit/outbox; stale or overlapping plan rollback |
| BR13-29 | H | Departure requires published plan, manifest, inspection, valid active driver and sufficient feasible fuel plan; no departure from draft |
| BR13-30 | H | Arrived, servicing and outcome independent; GPS/geofence not proof of delivery; outcomes require quantities, timestamp and synthetic evidence |
| BR13-31 | H | Completed work immutable; supersede future plan only, preserve physical custody, elapsed duty and costs; reroute requires independent validation |
| BR13-32 | H | Trip closure requires all cargo accounted for, no unclosed stop/discrepancy lacking explicit disposition and resource release; order may remain open |

Candidate lifecycle state machines (not executable; no direct arbitrary status edits). Distinguish lifecycle state from derived eligibility and flags.
- Order: DRAFT -> OPEN -> PARTIALLY_FULFILLED -> FULFILLED; OPEN/PARTIALLY_FULFILLED -> CLOSED_WITH_CANCELLED_REMAINDER when all remainder legitimately cancelled; whole cancellation before commitment -> CANCELLED; hold/priority/overdue flags separate. FULFILLED only all noncancelled required accepted and cancellation history visible; for original-commit KPI cancellation never makes original full success. Partial acceptance with remaining units still open.
- Shipment: DRAFT -> ALLOCATED -> RESERVED -> LOADED -> IN_TRANSIT -> ACCOUNTED; release unused hold before loading; after loading use physical movement, not cancel stock away.
- Plan version: DRAFT -> VALIDATED -> PUBLISHED -> SUPERSEDED; DRAFT/VALIDATED -> REJECTED/STALE/CANCELLED. Publishing sets current pointer; historical versions immutable. Version change can alter future only.
- Trip: SCHEDULED -> LOADING -> READY -> IN_PROGRESS -> RETURNING (optional) -> CLOSED; IN_PROGRESS -> SUSPENDED -> IN_PROGRESS or RECOVERY_REQUIRED -> appropriate closure after custody; cancel only before departure with safe unload/release; postdeparture abandon needs explicit disposition.
- Stop: PLANNED -> ARRIVED -> SERVICING -> OUTCOME_RECORDED; outcome FULL/PARTIAL/REJECTED/FAILED plus quantities and reason; future planned stop may be SKIPPED by revision with unserved reason, never fabricated delivered.
- Resource master: ACTIVE/RETIRED; eligibility derived available/committed/in-use/blocked from commitments/defects/shift, not arbitrary duplicate field. Maintenance work order: OPEN -> IN_PROGRESS -> COMPLETED -> VERIFIED_CLEARANCE; defect BLOCKING persists until clearance, completed repair not clearance alone.
- Incident: OPEN -> ACKNOWLEDGED -> MITIGATING -> RESOLVED -> CLOSED; resolution requires evidence/remaining effects, reopen new related incident if recurrence. Duplicate event keyed to same active incident, no duplicate repair cost.
- Simulation: lifecycle B07, pause/step/reset scoped, shared domain commands. All transition guards repeated server-side with idempotency and expected version.

## 7. Fuel, maintenance and costs

| Rule | Class | Constraint and failure behaviour |
| --- | --- | --- |
| BR13-33 | H | Tank opening + refuels - consumption +/- approved corrections within 0..capacity; no negative or overflowing tank |
| BR13-34 | P | Planned distance and idling, configured efficiency and reserve; reachable compatible fuel stop with time/access constraints; no invented availability |
| BR13-35 | H | Fuel grade/zone/price basis/version and units explicit; estimate and purchase distinct, unknown not zero; historical version pinned |
| BR13-36 | H | Authoritative movement accrual only once per interval; no cost from duplicate GPS or animation; refuel recorded independently |
| BR13-37 | H | Toll actual/projected crossings with class, direction, tariff/effective date and unique occurrence; unknown tariff marks incomplete total |
| BR13-38 | H | Inspection/service by date or odometer; blocking defect or unsafe vehicle -> hold, no auto clearance; incident freezes movement and prompts recovery |
| BR13-39 | P | Synthetic labour cost = approved duty segments times versioned rate and applicable policy multipliers, no pay slip, tax, UIF or payroll system |
| BR13-40 | H | Separate planned/accrued/reconciled consumption cost, cash purchases and allocated expense; no double count; linked correction and currency/rounding policy |
| BR13-41 | P | Attributable maintenance cost actual repair or separate per-km reserve estimate, not both in same cost basis; shared overhead allocation explicit |
| BR13-42 | H | Reconciliation preserves missing components, variance basis/versions and evidence; no complete total or profit claim with missing cost/revenue |

Fuel litres = distance_km*effective_L_per_100km/100 + idle_hours*idle_L_per_hour. Example hypothetical 500 km at 30 L/100km plus 1h idle at 2 L/h = 152L; R22/L estimate R3344. Purchase 200L at R22 = R4400 cash receipt, not additional R4400 trip consumption expense. If opening 180L, consume 152L and refuel 200L in appropriate chronological order, closing 228L, capacity 400L; intermediate tank must also pass. In weighted-average inventory valuation optional later, opening/purchase values and consumed valuation needed; do not claim accounting-compliant valuation from estimate. Illustrative planned fuel3344 + toll500 + labour (8h x synthetic R100)800 + maintenance reserve (500km x R1.50)750 = R5394, R10.788/km -> R10.79/km, 600 accepted cases -> R8.99/case. Not real tariff or wage. If toll unknown, known subtotal R4894 not complete total. Planned vs reconciled comparison only same service scope and basis, actual minus plan positive unfavourable for cost. No revenue, margin, tax accounting or customer billing scope. Workload-based maintenance e.g. 10000km or 90 days illustrative, not manufacturer recommendations; earlier due wins, warning threshold configured, safety defect immediate block. Actual odometer validated against accepted movement. Scheduled future block vs active trip overrun handled via incident; no unsafe displacement.

## 8. KPI dictionary (proposed, independently reconciled)

All KPI outputs include workspace, cohort/period, original vs revised commitment, source/basis, numerator/denominator, completeness, as-of time, policy version. Empty denominator => N/A, never 0 or 100%; unknown/incomplete separately count. Aggregate numerators/denominators, not mean of regional percentages. Order due cohort uses original promised deadline within reporting period, evaluated at cutoff at or after deadline; exclude future not-yet-due, display late/unserved and open due as failures, cancellation separate (only documented customer-initiated cancellation before commitment may be excluded under explicit versioned policy and disclosed); operational cancellation remains failure. No silent removal of bad outcomes. Split delivery counts at order level once. Revised promise KPI separate, never replace original baseline.

| KPI ID | Definition | Grain and caveat |
| --- | --- | --- |
| KPI13-01 | OTIF = orders fully accepted within original promised window / eligible due orders *100 | All required lines and quantities, early outside hard window fails unless explicitly allowed; late full still fails original OTIF |
| KPI13-02 | In-full = fully accepted orders by cutoff / eligible due orders *100 | Separate on-time from full; cancelled remainder not full original |
| KPI13-03 | Fill rate = sum accepted by cutoff / sum original requested eligible quantities *100 | Base-unit conversion by SKU; aggregate cases only comparable; separate order metric |
| KPI13-04 | On-time delivery = due orders meeting agreed timing rule / eligible due orders *100 | Define full vs first accepted outcome; recommend final required accepted timestamp for order-level timing, report attempted stops separately |
| KPI13-05 | Unserved demand = outstanding eligible units and order count at cutoff | Distinguish not yet due vs overdue; no solver omission |
| KPI13-06 | Fleet availability = eligible serviceable asset-hours / scheduled fleet service-hours *100 | Includes assigned but serviceable; not same as free capacity; exclude retired assets by declared cohort |
| KPI13-07 | Fleet utilisation = occupied productive trip hours / serviceable scheduled asset-hours *100 | Separate maintenance, idle, waiting and productive definitions; no overlapping hours; off-shift trip flagged, not clipped silently |
| KPI13-08 | Payload utilisation = sum loaded kg*leg km / sum allowed payload kg*leg km *100 | Report volume and pallet separate; all executed legs including empty; undefined capacity excluded with coverage |
| KPI13-09 | Empty running = empty executed km / total executed km *100 | Cargo state at leg, return packaging explicit policy; not planned distance |
| KPI13-10 | Fuel efficiency = 100*sum consumed L / sum valid travelled km | L/100km; measured vs estimated separate, coverage, idle consumption included by declared policy |
| KPI13-11 | Cost/km = sum complete comparable trip cost / sum matching trip km | ZAR/km; basis and complete cohort, no averaging ratios |
| KPI13-12 | Cost/case = sum allocated comparable cost / accepted cases for same cohort | Zero delivery retains cost in totals, ratio N/A if zero accepted; no cost disappearance |
| KPI13-13 | Driver utilisation = productive duty hours / available roster work hours *100 | Distinct total duty, driving and rest; exclude approved absence explicitly |
| KPI13-14 | Order cycle time = final acceptance time minus order confirmed time | Completed cohort p50/p95/count; report open overdue age separately to avoid survivorship bias |
| KPI13-15 | ETA MAE = mean absolute(predicted arrival - recorded arrival) | Fixed prediction horizon/version and matched stops, missing estimates count separately |
| KPI13-16 | Incident recovery time = restoration timestamp minus incident opening | Unresolved age/count separate, p50/p95 with sample count |
| KPI13-17 | Maintenance downtime = blocked maintenance asset-hours / scheduled fleet service-hours *100 | Nonoverlap, planned vs unplanned separate |
| KPI13-18 | Dispatch improvement = (baseline comparable cost - candidate cost)/baseline cost *100 | Same demand, rules, resource snapshots, service and completeness; report unserved and hard violations, no claim measured |

Worked fixture: 10 eligible due orders, 7 full within window, 1 full late, 1 partial, 1 unserved => OTIF 70%, in-full 80%, overdue incomplete 2, not 7/8 or 7/7. If one original commitment was shortened after delay, revised metric separate. 300km loaded and 100km empty => empty 25%. 120L/400km =>30L/100km. 2 depots with 1/2 and 9/10 OTIF =>10/12=83.33%, not average 70%. SCOR S-245 indexed only: perfect order includes additional dimensions; no equivalence or certification claim. Compare strategy outputs on B06 frozen input and same hard constraints; service coverage first. Report costs and missing sources and simulator seed. No actual data or performance result.

## 9. Data-model refinements required before schema approval

B10 candidate catalogue is not final. Add explicit actual duty/activity ledger and shift policy/version and rest history; driver reassignment/handover on trip segment; dock individual resource or atomic capacity bucket; load mass/axle/hygiene evidence and inspection validity; credential class compatibility and synthetic actor instead of user account per D-053; recall/hold and return disposition; immutable original order commitment/cancellation reason; per-leg capacity/cargo snapshot, ETA prediction record, tariff crossing occurrence and reconciliation completeness; versioned KPI definitions/coverage. These are design gaps, not new table commitments. B18 reconcile scope and FR traceability, B16 legal rule applicability, B17 feasibility. Prefer smallest coherent slice then advanced. No actual schema edits, no account setup.

## 10. Verification gates (planned, unexecuted)
| Gate | Evidence |
| --- | --- |
| G13-01 | Rule version/effective scope and reason codes, missing critical evidence rejects, no hard override |
| G13-02 | Credential class/expiry/revocation and actual combination validation, no wrong driver |
| G13-03 | Shift/absence/overnight/prior-week duty and genuine breaks; long-haul rest/handover, no double booking |
| G13-04 | Three-dimensional capacity and per-leg pickup/return, axle evidence and known restriction rejects |
| G13-05 | Facility/dock queue and receiving window, waiting affects duty and ETA |
| G13-06 | FEFO with shelf-life/hold/recall, lot and conversion correctness |
| G13-07 | Atomic order/stock holds, split load, duplicate command and concurrent oversell |
| G13-08 | Partial/rejected/short/return/quarantine/transfer and handover conservation |
| G13-09 | Candidate publish independent validation and concurrent stale input rollback |
| G13-10 | Lifecycle invalid transitions, geofence not proof, close only with custody disposition |
| G13-11 | Breakdown recovery and maintenance clearance, prior facts and actual duty preserved |
| G13-12 | Fuel tank, movement accrual/idling, feasible refuel and price basis version |
| G13-13 | Toll class/directional crossing, repeated legitimate crossing, unknown total |
| G13-14 | Comparable cost basis, allocation/variance and rounding, no purchase double count |
| G13-15 | OTIF/fill/order cohort including late, partial, cancelled, unfinished and empty denominator |
| G13-16 | Fleet, workforce, fuel, cost and incident KPI weighted reconciliation/coverage |
| G13-17 | Deterministic scenario and baseline/solver comparison, identical obligation and no unsafe plan |
| G13-18 | Legal applicability review and synthetic labels, no false compliance/actual-data claims |

## 11. Decisions, risks and exit

D-064 propose versioned company rulebook with hard/soft separation, no unsafe override, legal regime review B16; D-065 propose roster duty/credential, resource/warehouse capacity and maintenance rules; D-066 propose FEFO, custody, state machines and immutable delivery/recovery evidence; D-067 propose fuel/financial basis, cost reconciliation and 18 KPI definitions; D-068 propose 18 gates and logical model gap reconciliation in B18. R-96 wrong legal regime/historical wording; R-97 duty/drive/rest misclassification; R-98 payload vs axle/volume/placement confusion; R-99 contamination/lot expiry/recall and returns misclassification; R-100 lifecycle loophole or unsafe closure; R-101 misleading cost basis/maintenance duplicate; R-102 biased KPI cohorts/denominators; R-103 rule breadth/ambiguous policy or UI bypass. All open, proposed domain/QA and legal review owners, no measured residual risk.

Limitations: 13 retrieved references, one indexed-only SCOR lead. BCEA historical versions not full current consolidation; NBCRFLI scope and extension source retrieved but full amendment/Gazette and other regimes not audited. PDF screenshot attempts for circular, 2014 road amendment and municipal R638 copy failed; official R638 reg13 visual succeeded; BCEA original and amended scope/ordinary hours and NBCRFLI scope visual checked. No real company stakeholder validation, statutory certification, wage/axle limit calibration, operating data, executable rules or tests. B13 ready for review. Next B14 UI/UX and dark Ace of Spades visual design: navigation, map-first workflows, responsive density, design tokens, accessibility and screen catalogue under D-053/054. See [decisions](../DECISIONS.md), [risks](../RISK_REGISTER.md), [sources](../SOURCE_REGISTER.md), [live state](../../CONTINUATION_STATE.json).


## 12. Progression receipt

Owner 'next' and explicit theme correction authorise Batch 14 only. D-064–068 remain PROPOSED. D-069 supersedes mandatory dark theme. See [Batch 14](14_UI_UX_AND_DESIGN_SYSTEM.md).
