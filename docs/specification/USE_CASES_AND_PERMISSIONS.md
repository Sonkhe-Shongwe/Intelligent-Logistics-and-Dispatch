# Use-case and permission specification | current v1.2 draft

D-155 [delivery](GEOSPATIAL_AND_R0_DIRECTIVE.md): map/fresh route requests may be unavailable; scoped local list/filter, committed facts and labelled fixture remain. UC-02/04/05/07/11/12/14 preserve route suitability and independent validation; no fabricated geometry or unsafe plan. Server-only route key and no role gains paid use or private egress.

15 principal demo use cases from B16A/B18, expanded as proposals for owner review. Business actors are responsibilities, not automatically login accounts. All commands require server-side scoped grant and expected versions; hard rules cannot be bypassed. Actor-to-FR mapping is explicit per requirement in [traceability](REQUIREMENTS_TRACEABILITY.md). Primary workflow contracts below; linked BR13 and proof references per requirement. These are retained target contracts. Bounded login, inventory and custody demonstrated locally; hosted tests cover planning, national optimisation, simulated journey and replacement recovery, analytics and local geographic overlay. Full role-specific permission matrix, individual AT coverage and physical integrated acceptance are not established. See [current scorecard](../PROJECT_STATUS_CURRENT.md).

## D243 presentation of existing use cases

The 15 contracts below, actor responsibilities, grants, trace IDs and negative flows remain unchanged. [Map-first experience](MAP_FIRST_EXPERIENCE.md) groups monitoring, selection and journey/recovery inspection around the central map; planning exposes demand-to-approval as a coherent workflow; resources surface workforce/fleet/custody; analytics and settings retain cost, audit and recovery. Navigation and orchestration do not grant new permissions or automatic command execution. Prefill only verified eligible inputs; explicit validation and confirmation remain required.

## UC-01 | Monitor national operations

Actor: Operations manager. Preconditions: Scoped authenticated reader; run exists.

Main flow: Select region/period; inspect delivery, fleet, cost and incident aggregates; drill into source record.

Alternative/negative flow: Missing or stale metrics labelled unknown; empty cohort N/A.

Postcondition: No state mutation; view scoped and provenance retained.

Trace: FR-01-01, FR-01-02, FR-01-03, FR-01-04, FR-14-01, FR-14-02, FR-14-03, FR-14-04, FR-14-05. Representative proof: G17-12; Q15-19. Per-FR rules and exact acceptance in matrix; related requirements are not all mandatory steps.

## UC-02 | Track vehicles and routes

Actor: Dispatcher. Preconditions: Scoped reader; licensed map or explicit fallback.

Main flow: Filter map/list; select vehicle/route; inspect assignment, source and ETA; update from snapshot/delta.

Alternative/negative flow: Unavailable tiles/route, stale cursor or unknown position; linked list remains usable.

Postcondition: Selection retained; no fabricated position.

Trace: FR-02-01, FR-02-02, FR-02-03, FR-02-04, FR-02-05, FR-02-06, FR-02-07, FR-02-08, FR-03-01, FR-03-02, FR-03-03, FR-03-04, FR-06-01, FR-06-02, FR-06-03, FR-06-04, FR-06-05, FR-10-01, FR-10-02, FR-10-03, FR-10-04, FR-10-05, FR-10-06, FR-10-07. Representative proof: G17-05/06/08; Q15-13/14/21. Per-FR rules and exact acceptance in matrix; related requirements are not all mandatory steps.

## UC-03 | Create distribution order

Actor: Dispatcher. Preconditions: Active fictional customer/facility, valid SKU and window.

Main flow: Validate unique command, line quantities and dates; create order; return committed receipt.

Alternative/negative flow: Invalid quantity/duplicate conflicting payload or outside scope rejected; shortage shown, no false fulfilment.

Postcondition: Open demand and audit recorded atomically.

Trace: FR-03-01, FR-03-02, FR-03-03, FR-03-04, FR-04-01, FR-04-02, FR-04-03, FR-04-04, FR-04-05, FR-04-06, FR-05-01, FR-05-02, FR-05-03, FR-05-04, FR-05-05. Representative proof: G13-06/07; Q15-05/09. Per-FR rules and exact acceptance in matrix; related requirements are not all mandatory steps.

## UC-04 | Optimise dispatch

Actor: Dispatcher. Preconditions: Open demand and versioned stock/resource/route inputs.

Main flow: Freeze snapshot; generate baseline and solver candidate; evaluate same scope; show unserved and constraints.

Alternative/negative flow: Timeout/unreachable/ineligible/stale explicit; no publication.

Postcondition: Immutable candidates and comparison evidence.

Trace: FR-04-01, FR-04-02, FR-04-03, FR-04-04, FR-04-05, FR-04-06, FR-05-01, FR-05-02, FR-05-03, FR-05-04, FR-05-05, FR-06-01, FR-06-02, FR-06-03, FR-06-04, FR-06-05, FR-07-01, FR-07-02, FR-07-03, FR-07-04, FR-08-01, FR-08-02, FR-08-03, FR-08-04, FR-08-05, FR-08-06, FR-09-01, FR-09-02, FR-09-03, FR-09-04, FR-09-05, FR-09-06, FR-09-07, FR-09-08. Representative proof: G17-07; Q15-01/02/14/26. Per-FR rules and exact acceptance in matrix; related requirements are not all mandatory steps.

## UC-05 | Allocate and publish plan

Actor: Dispatcher; manager approval where granted. Preconditions: Candidate independently validated; current versions.

Main flow: Review resource intervals and load; publish atomically with holds, commitments, audit and outbox.

Alternative/negative flow: Conflict/stale/ineligible -> reject or replan; no partial holds.

Postcondition: Published version and reserved stock/resources.

Trace: FR-04-01, FR-04-02, FR-04-03, FR-04-04, FR-04-05, FR-04-06, FR-05-01, FR-05-02, FR-05-03, FR-05-04, FR-05-05, FR-06-01, FR-06-02, FR-06-03, FR-06-04, FR-06-05, FR-07-01, FR-07-02, FR-07-03, FR-07-04, FR-08-01, FR-08-02, FR-08-03, FR-08-04, FR-08-05, FR-08-06, FR-09-01, FR-09-02, FR-09-03, FR-09-04, FR-09-05, FR-09-06, FR-09-07, FR-09-08, FR-10-01, FR-10-02, FR-10-03, FR-10-04, FR-10-05, FR-10-06, FR-10-07. Representative proof: G13-09; Q15-05/06/07. Per-FR rules and exact acceptance in matrix; related requirements are not all mandatory steps.

## UC-06 | Manage workforce schedules

Actor: Roster coordinator (manager account). Preconditions: Scoped employee and schedule grant.

Main flow: Create or edit shift/leave/break with time zone, review qualification and actual duty.

Alternative/negative flow: Invalid interval/absence/rest rejected with reason.

Postcondition: Versioned schedule and audit; no silent assignment deletion.

Trace: FR-07-01, FR-07-02, FR-07-03, FR-07-04, FR-08-01, FR-08-02, FR-08-03, FR-08-04, FR-08-05, FR-08-06. Representative proof: G13-02/03; Q15-03/06. Per-FR rules and exact acceptance in matrix; related requirements are not all mandatory steps.

## UC-07 | Detect assignment conflicts

Actor: Roster coordinator; dispatcher. Preconditions: Candidate assignment and current commitments.

Main flow: Validate whole interval, credentials, location and duty; show conflicting resource/time; retry feasible change.

Alternative/negative flow: Concurrent overlap rejected; touching intervals permitted.

Postcondition: Only feasible reservation; no override.

Trace: FR-06-01, FR-06-02, FR-06-03, FR-06-04, FR-06-05, FR-07-01, FR-07-02, FR-07-03, FR-07-04, FR-08-01, FR-08-02, FR-08-03, FR-08-04, FR-08-05, FR-08-06, FR-09-01, FR-09-02, FR-09-03, FR-09-04, FR-09-05, FR-09-06, FR-09-07, FR-09-08. Representative proof: G13-02/03/09; Q15-03/06/07. Per-FR rules and exact acceptance in matrix; related requirements are not all mandatory steps.

## UC-08 | Maintain fleet availability

Actor: Fleet manager (manager account). Preconditions: Scoped asset and maintenance grant.

Main flow: Inspect eligibility, record defect/work order, release only on clearance.

Alternative/negative flow: Blocking defect or invalid inspection prevents dispatch; active breakdown creates incident.

Postcondition: Asset eligibility and audit updated.

Trace: FR-06-01, FR-06-02, FR-06-03, FR-06-04, FR-06-05, FR-12-01, FR-12-02, FR-12-03, FR-12-04, FR-12-05, FR-13-01, FR-13-02, FR-13-03, FR-13-04, FR-13-05. Representative proof: G13-02/11; Q15-18. Per-FR rules and exact acceptance in matrix; related requirements are not all mandatory steps.

## UC-09 | Evaluate fuel and cost

Actor: Finance analyst (manager account). Preconditions: Versioned price and route facts.

Main flow: Select trip, inspect estimated litres/cost, purchases and variance; reconcile basis.

Alternative/negative flow: Unknown tariff/distance stays unknown; duplicates do not accrue twice.

Postcondition: Comparable ledger and provenance retained.

Trace: FR-11-01, FR-11-02, FR-11-03, FR-11-04, FR-11-05, FR-11-06, FR-11-07, FR-14-01, FR-14-02, FR-14-03, FR-14-04, FR-14-05. Representative proof: G13-12/13/14; Q15-16/17/19. Per-FR rules and exact acceptance in matrix; related requirements are not all mandatory steps.

## UC-10 | Manage stock and shipments

Actor: Warehouse controller (manager account). Preconditions: Eligible stock and authorised order.

Main flow: Reserve lot, create shipment, load and transfer custody, record accepted/rejected/return outcomes.

Alternative/negative flow: Shortage/hold/expiry/invalid outcome rejects or escalates; no double reservation.

Postcondition: Conserved custody and correct outstanding order.

Trace: FR-03-01, FR-03-02, FR-03-03, FR-03-04, FR-04-01, FR-04-02, FR-04-03, FR-04-04, FR-04-05, FR-04-06, FR-05-01, FR-05-02, FR-05-03, FR-05-04, FR-05-05, FR-10-01, FR-10-02, FR-10-03, FR-10-04, FR-10-05, FR-10-06, FR-10-07. Representative proof: G13-06/07/08/10; Q15-04/05/08. Per-FR rules and exact acceptance in matrix; related requirements are not all mandatory steps.

## UC-11 | Recover disrupted journey

Actor: Dispatcher; manager. Preconditions: Open incident and locked executed facts.

Main flow: Freeze failed asset, identify affected orders and remaining stock; compare recovery, validate, publish version or unserved.

Alternative/negative flow: No feasible replacement -> escalate; preserve prior facts and custody.

Postcondition: Recovery or explicit unresolved impact, audit history.

Trace: FR-06-01, FR-06-02, FR-06-03, FR-06-04, FR-06-05, FR-08-01, FR-08-02, FR-08-03, FR-08-04, FR-08-05, FR-08-06, FR-09-01, FR-09-02, FR-09-03, FR-09-04, FR-09-05, FR-09-06, FR-09-07, FR-09-08, FR-10-01, FR-10-02, FR-10-03, FR-10-04, FR-10-05, FR-10-06, FR-10-07, FR-12-01, FR-12-02, FR-12-03, FR-12-04, FR-12-05, FR-13-01, FR-13-02, FR-13-03, FR-13-04, FR-13-05. Representative proof: G13-11; Q15-07/18. Per-FR rules and exact acceptance in matrix; related requirements are not all mandatory steps.

## UC-12 | Compare baseline and improved plans

Actor: Operations manager. Preconditions: Same input seed, demand, versions and service cohort.

Main flow: Run paired scenarios; compare served, unserved, cost and runtime; export receipt.

Alternative/negative flow: Unequal cohort/timeout/unknown cost disclosed; no false improvement.

Postcondition: Read-only comparison and reproducible receipt.

Trace: FR-09-01, FR-09-02, FR-09-03, FR-09-04, FR-09-05, FR-09-06, FR-09-07, FR-09-08, FR-11-01, FR-11-02, FR-11-03, FR-11-04, FR-11-05, FR-11-06, FR-11-07, FR-14-01, FR-14-02, FR-14-03, FR-14-04, FR-14-05, FR-15-01, FR-15-02, FR-15-03, FR-15-04, FR-15-05, FR-15-06, FR-15-07. Representative proof: G13-17; G17-07/08; Q15-26. Per-FR rules and exact acceptance in matrix; related requirements are not all mandatory steps.

## UC-13 | Analyse operational KPIs

Actor: Operations manager; finance analyst. Preconditions: Recorded facts and declared cohort.

Main flow: Filter metrics; inspect denominators, scope and provenance; drill/export authorised records.

Alternative/negative flow: Missing basis/zero denominator -> N/A or incomplete, not zero.

Postcondition: Derived data agrees with source ledger.

Trace: FR-01-01, FR-01-02, FR-01-03, FR-01-04, FR-11-01, FR-11-02, FR-11-03, FR-11-04, FR-11-05, FR-11-06, FR-11-07, FR-14-01, FR-14-02, FR-14-03, FR-14-04, FR-14-05. Representative proof: G13-15/16; Q15-19. Per-FR rules and exact acceptance in matrix; related requirements are not all mandatory steps.

## UC-14 | Simulate a working day

Actor: Simulation operator (manager with grant). Preconditions: Seeded isolated run and valid config.

Main flow: Start/pause/step/speed; persist facts and project positions; inject bounded synthetic incident.

Alternative/negative flow: Queue lag slows virtual time; restart recovers committed facts; no real notifications.

Postcondition: Deterministic event history and clock.

Trace: FR-02-01, FR-02-02, FR-02-03, FR-02-04, FR-02-05, FR-02-06, FR-02-07, FR-02-08, FR-10-01, FR-10-02, FR-10-03, FR-10-04, FR-10-05, FR-10-06, FR-10-07, FR-11-01, FR-11-02, FR-11-03, FR-11-04, FR-11-05, FR-11-06, FR-11-07, FR-13-01, FR-13-02, FR-13-03, FR-13-04, FR-13-05, FR-15-01, FR-15-02, FR-15-03, FR-15-04, FR-15-05, FR-15-06, FR-15-07. Representative proof: G17-04/08; Q15-11/12/13/25. Per-FR rules and exact acceptance in matrix; related requirements are not all mandatory steps.

## UC-15 | Replay and reset scenario

Actor: Simulation operator; admin reset grant. Preconditions: Verified checkpoint/seed and scope.

Main flow: Replay read-only; preview scoped new run/reset; confirm and verify restored state.

Alternative/negative flow: Corrupt checkpoint/unauthorised scope -> reject; preserve existing run.

Postcondition: New isolated run or read-only history; audit/reset receipt.

Trace: FR-15-01, FR-15-02, FR-15-03, FR-15-04, FR-15-05, FR-15-06, FR-15-07, FR-16-01, FR-16-02, FR-16-03, FR-16-04, FR-16-05, FR-16-06. Representative proof: G17-08/12; Q15-12/22/24. Per-FR rules and exact acceptance in matrix; related requirements are not all mandatory steps.

## Proposed account grants (default deny)

A = owner administrator; M = operations manager; D = dispatcher; V = optional hosted viewer. Grant scoped to workspace and optional facility; operations manager combines fleet/roster/warehouse/finance responsibilities only where explicitly assigned. Admin is not automatic operational writer, and business actor attribution separate from account principal. Simulation events use service principal scoped to run, not interactive identity. V read-only sample only, not real or shared admin. No direct DB/browser writes.

| Operation group | A | M | D | V |
| --- | --- | --- | --- | --- |
| Sign in/out, own session | Own | Own | Own | Own if authenticated |
| Overview, map, fleet/roster/stock/order/cost read | Granted workspace | Granted | Granted | Sanitised sample |
| Create/edit orders; planning draft/jobs | Deny by default | Grant | Grant | Deny |
| Publish validated plan/recovery | Deny by default | Grant | Explicit delegated publish | Deny |
| Stock/custody outcome, shipment | Deny by default | Warehouse grant | Execution grant only | Deny |
| Roster and employee credential changes | Deny by default | Roster grant | Deny | Deny |
| Fleet/maintenance changes and clearance | Deny by default | Fleet grant | Report incident only | Deny |
| Price/config policy version | Admin config grant | Finance price grant | Deny | Deny |
| Incident acknowledge/recovery | Deny by default | Grant | Grant | Deny |
| Start/pause/step/inject simulation | Explicit run grant | Explicit run grant | Deny | Deny |
| Replay, comparison and export | Explicit read/export | Explicit read/export | Scoped operational read | Sanitised read only, export denied |
| Reset/new run, backup/restore | Explicit owner grant, confirm target | New run only if separately granted | Deny | Deny |
| Account provisioning/scope grants | Explicit owner grant | Deny | Deny | Deny |
| System health/audit | Restricted admin | Scoped audit/read | Own operational receipt | Sanitised health only |

All unspecified operations denied. Actual seeded account list and granular permission codes pending owner approval, not role escalation by UI selection. Negative tests: anonymous mutation, incorrect role, cross-facility/workspace ID, job/result/export access, forged actor, stale hub after logout/revocation, reset wrong scope. Denial yields no mutation; verify state/audit, not merely hidden controls. AUTH variants in [verification](VERIFICATION_AND_SECURITY.md).
