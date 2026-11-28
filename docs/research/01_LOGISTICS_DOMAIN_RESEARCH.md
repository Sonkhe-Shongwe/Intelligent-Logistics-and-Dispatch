# Batch 01 | Logistics industry and domain research

Date: 2026-11-28. Status: bounded research package accepted for progression on 2026-11-28 (owner 'next' following review and Batch 02 preview); live state governs status. No proposed product decisions approved. Authorised by owner request "okay lets continue with the research" following checkpoint 79a9fb9. Scope: business operating model, not code, architecture selection or legal certification.

## 1. Questions and evidence boundaries

Can an own-product national distribution company provide a credible, rich engineering domain? What physical workflows and actors exist? What is the boundary between TMS, fleet, warehouse, ERP and workforce? What South African constraints affect operations? What assumptions need validation before functional discovery?

Owner-approved: Lapioche name, own goods, nationwide operations, vehicles/trucks, employee roster, dynamic fuel calculation, rich interactive filterable South African map with clickable routes, dark Ace of Spades theme. Beverage manufacturing and company size are working hypotheses only. No company interviews, physical fleet, real order history, external API calls, benchmarking, software implementation or legal review performed.

## 2. Industry evidence and model choice

- S-004 reports 11 CCBSA plants across six provinces, 73 local distribution partners and over 197,500 retail outlets. S-005 includes a different historical FAQ outlet figure; S-016 describes regional coverage. Counts and geography are not reconciled, and CCBSA is a partner-based bottling/distribution example, not proof of Lapioche's proposed own-fleet economics.
- S-006 and S-007 show a local beverage producer/distributor with listed facilities in Gauteng, KZN, Eastern Cape and Western Cape. National service does not require a depot in every province. Neither source establishes Lapioche's demand, staff ratios or payload assumptions.
- S-008 describes transport demand, resource planning, execution, costing and analytics. This supports a TMS-centred product with integrated fleet and roster capabilities; no vendor or stack selected.
- S-009 describes tracking events and associated data, item and location identifiers. Use event history and batch/location traceability; certification and external GS1 identifiers are not required for fictional demo. S-010 describes a historical returnable bottle pilot: reverse flows are credible, but returnable product lines are a proposed decision.
- S-015 calls for integrated performance indicators in SA logistics; motivates connected operational reporting rather than isolated metrics.

Alternatives: centralised distribution reduces facility coordination but increases long-distance delivery exposure; regionalised distribution improves local response at higher facility/staff/stock complexity; hybrid combines consolidated trunk runs with regional routes but requires transfer and inventory coordination. Recommend hybrid, configurable geography and internally operated fleet initially, with external carrier integration deferred. This is a recommendation, not approval.

## 3. Proposed company operating scenario

Fictional Lapioche Beverage Group, non-alcoholic shelf-stable packaged beverages (water, carbonated drinks, energy drinks, ambient juice only if suitable; cold-chain products deferred pending approval). HQ Johannesburg; proposed manufacturing sites Johannesburg and Durban; candidate distribution network Johannesburg, Durban, Cape Town, Gqeberha, Bloemfontein, Mbombela, Polokwane, Kimberley, Rustenburg (city-level fictional facilities, no exact real property addresses). Factory/DC co-location possible. Do not assume one centre per province is cost-optimal. Model regions, service territories and location roles separately from provinces; one facility can have multiple roles. Customers: supermarkets, wholesalers, hospitality and independent retailers; own products sold to third-party retailers, not hauling others' freight. User has not approved customer channels or industry explicitly.

Scenario parameters from brainstorming: 30 articulated tractor units, 50 rigid medium trucks, 50 delivery vans, 20 utility vehicles, 450 employees, two plants, nine DCs. Treat 150 powered vehicles separately from trailers; trailer count TBD. Utilities do not default to cargo dispatch. Do not assume payload, roadworthiness, temperature suitability, or legal limits from vehicle labels. Staff includes drivers, supervisors, depot staff and non-logistics roles; test roster coverage rather than equate total staff to drivers. Full-scale seed and smaller repeatable fixtures should share configurable schema. No real fleet exists.

Demand types: interfacility stock transfer/replenishment; regional wholesale deliveries; multi-stop local deliveries; reverse logistics (rejected/damaged stock and optional reusable assets); repositioning and support journeys. Long-haul can span days and involve handovers, rest, overnight parking and return legs. Choose exact policy later. No international cross-border, manufacturing scheduling, payroll, billing or public tracking in initial recommendation.

## 4. Actors and bounded responsibilities (proposed)

National operations manager monitors service/costs, priorities and approvals; regional dispatcher owns pending orders, plans, resource allocation and exception handling; depot/warehouse controller owns readiness, dock and cargo confirmations; fleet supervisor owns eligibility, inspection and maintenance restrictions; roster coordinator owns shifts, leave, qualifications and availability; driver receives assignment, records departures/arrivals, incidents and delivery outcome (interface TBD); finance analyst reconciles trip estimates to expenses; administrator manages permissions, configuration and audit. Synthetic employee roster for demo, no real identity/medical/criminal details. Managers cannot override hard safety rules. Segregate read/write roles and depot scope; detailed RBAC Batch 16.

## 5. End-to-end operating model

1. Demand captured: order lines, receiving location, priority, promised time window, quantities and product units. Transfers originate at internal facility; customer delivery ends at external receiving location.
2. Verify stock and readiness, reserve eligible quantity by lot/expiry and location; shortage stays visible; no phantom stock. Product holds block allocation.
3. Create transport requirements, consolidate/split shipment lines, schedule dock/handling time, compute load weight/volume/pallet requirements and vehicle/driver eligibility.
4. Generate feasible dispatch proposal; compare baseline vs improved solution, show unserved orders/reasons, travel/time/cost assumptions, and route version. Approve only against current stock/resource versions; revalidate on commit.
5. Pre-trip inspection and load confirmation; verify actual quantities and document discrepancies, lock manifest; record departure and stock custody transfer. Differentiate vehicle/driver assignment, shipment status and physical stock.
6. Journey execution: actual or simulated timestamped telemetry, last-known location freshness, stop events, estimate/actual fuel distinction, ETA updates, incidents and manual updates if offline. Never infer delivery from geofence alone.
7. Stop service: arrival, unloaded quantities, accepted/rejected/short items, delivery evidence, completion timestamp; partial delivery does not close remaining order lines.
8. Reverse/recovery: retain custody of rejected/undelivered products until return receipt or authorised disposal; quarantine damaged/expired goods; optional pallet/crate/returnable-bottle tracking and separate counts.
9. Trip closure: verify final return or approved terminal location, mileage, driver hours, remaining cargo, fuel purchases, tolls and expense receipts. Reconcile estimated, accrued and actual costs; record variance reasons. Release resources only when actually available.
10. Analytics: service, time, capacity, cost, resource utilisation, incident and return trends; denominators and source provenance explicit.

Distinct concepts: order = demand; shipment = allocated goods; load = physical cargo; trip = vehicle execution; stop = service point; leg = road segment between stops; route plan = versioned intended path/sequence; telemetry = observed or simulated location/time; delivery evidence = independently recorded outcome. Many orders per trip and split orders across trips are legitimate. Avoid single status field for all objects.

## 6. Domain boundaries

TMS/dispatch owns transport orders, plans, trips, resource assignments, delivery and exceptions. Fleet module owns powered vehicles/trailers, specifications, service eligibility and operational history. Roster module owns logistics availability/qualification, not HR payroll. Minimal inventory interface owns or mirrors location/SKU/lot availability and reservation/receipt movements for demo; decide authoritative stock model in 03/10. ERP retains sales pricing, procurement, payroll, financial accounting and manufacturing; WMS retains bin picking and physical warehouse processes. Represent external inputs through clear demo interfaces, not full ERP/WMS clones. Finance module handles operational cost ledger, not statutory accounts. A future driver/customer interface is separate from core control tower and not yet committed. S-008 is the conceptual reference.

## 7. South African considerations

- S-011: regulated petrol retail prices generally update monthly; diesel retail is not regulated, wholesale reference is published. Version fuel type/grade, region, effective dates, source and price basis. Store actual purchase litres/rand separately. Dynamic estimated consumption derives from journey movement, not live official price ticks. Formula for baseline litres: distance_km * L_per_100km / 100. Estimated fuel cost = litres * applicable estimate price; actual cost based on recorded consumption/purchase accounting, not necessarily same as fuel purchased during trip. Include idling, load, terrain uncertainty, return leg and refuelling feasibility later. No current price quoted.
- S-014: annual toll adjustment example; version toll tariffs by operator, vehicle class, effective dates and plaza/route mapping; route coverage and current tariff source research in 05/12.
- S-012: PrDP guidance includes goods vehicles above 3500 kg GVM. Check licence class/permit validity, vehicle compatibility and validity across journey. Working-hours/rest requirements and exemptions are unresolved until 16; do not invent SA driving hour limits.
- S-013: R638 food transport hygiene is listed by Department of Health; add inspection, contamination/temperature suitability and product handling as candidate domain constraints; verify detailed regulations in 16. Ambient shelf-stable scenario reduces cold-chain complexity, not food safety obligations.
- Road suitability, legal axle/combination limits, closures, congestion, vehicle security, connectivity loss, weather and safe parking are planning risks. No current road-by-road or crime hotspot evidence verified; no safety guarantee from routing engine. Security/access controls and incident response, not public disclosure of cargo or real vehicle locations.
- S-015 supports integrated metrics. National statistics are not company-level throughput. Search leads for Stats SA P7162, GAIN logistics cost model, UKZN road freight study and ASCM SCOR were encountered but full-page retrieval failed or was incomplete; do not use their statistics/benchmarks as verified findings. Obtain primary pages in later batches if material. No PDF was relied on.

## 8. KPI candidates and definitions (not measured)

| KPI | Proposed definition / caveat |
| --- | --- |
| On-time in-full (OTIF) | Due eligible orders delivered within promised window AND all required accepted units / due eligible orders; explicitly define cancellation and overdue exclusions, split orders aggregate across deliveries. |
| Order cycle time | Receipt of accepted demand to completed delivery, report median and tail; open orders separately. |
| Dispatch feasibility | Valid committed plans / plans committed; also show unserved order/quantity count, not hide behind percentage. |
| Fleet availability | Available-for-service vehicle-hours / scheduled fleet vehicle-hours; separate maintenance and reserved status. |
| Payload utilisation | Loaded weight / verified payload capacity per departure; also volume/pallet limit; do not average mixed ratios without denominator. |
| Empty running | Empty distance / total travelled distance; return and repositioning included. |
| Cost per km / delivered case | Reconciled transport cost / actual km or accepted cases; zero denominator not applicable; distinct estimated costs. |
| Fuel efficiency | Consumed litres / actual km * 100; distinguish measured vs inferred fuel. |
| ETA error | Actual stop arrival minus prior ETA at defined forecast horizon; report absolute error and bias. |
| Exception rate | Trips with recorded exceptions / started trips; distinguish incident severity and reason. |

No observed Lapioche values. Metric definition, time zone, baseline, units, inclusion rules and reproducible calculations mandatory in Batch 13/15.

## 9. Early scenario and acceptance ideas

A small fictional fixture: two depots, two truck classes plus vans, several drivers (one unavailable, one licence mismatch), one trailer, mixed weights/volumes, time-window orders, one partial delivery, one return and a stock hold. Run one trunk trip and one multi-stop local trip; later inject breakdown, late telemetry and duplicate delivery event. National fixture can expand to 150 powered vehicles and all nine provinces. No actual data generated or code run.

Domain invariants to test later: no negative available stock; quantities reserved once; weight/volume/pallet limits obeyed; no overlapping resource assignment; vehicle eligibility and driver credential valid at departure and during required interval; no route labelled truck-safe absent evidence; no departure without verified manifest; duplicate events do not double-decrement stock or duplicate costs; no silently completed undelivered line; maintain cargo conservation across transfers, returns and write-offs; incident and route replan preserve history; stale location marked unknown; fuel cost version and actual/estimated labels preserved. Future benchmark baseline must compare identical orders, resources, constraints and cost basis. Feasibility first, then cost/time/service improvement; no claimed optimality without solver evidence.

## 10. Risks and gaps

See central risk register; new risks include load/lot traceability, trailer/shift/dock modelling, stock custody and returns. No current fleet cost, demand distribution, duty/rest law, product handling specification, depot capacities, safety restrictions or real-world API coverage validated. No licences for external data or software assessed yet; cited web pages consulted for research only, not asset redistribution. Candidate route topology and scale are not justified as optimal. Need company scale scenarios, operating calendar, product units/weight/volume, depot throughput, demand patterns, acceptable budget and deployment model in future batches.

## 11. Recommendations for owner review

A. Confirm beverage manufacturing as the industry and hybrid own-fleet distribution model, or amend.
B. Keep 150 powered vehicles, 450 employees, two plants and nine depots as configurable illustrative target, not fixed operational requirement; smaller reproducible development fixture.
C. Focus core on transport control tower, fleet, logistics workforce, minimal stock/traceability, costs and exceptions; defer full ERP, payroll, manufacturing planning, detailed warehouse management and public tracking.
D. Include batch/expiry, partial delivery, reverse logistics, trailer and driver handover concepts; determine depth in Batch 03.
E. Use labelled simulated operating events for portfolio demo, with real geographic data subject to licence/coverage and external integration feasibility; real fleet and production use not claimed.

## 12. Exit review and continuation

Domain research evidence package prepared: primary corporate references, SAP domain stages, GS1 traceability, government fuel/permit/food hygiene/toll sources and CSIR metric context inspected; comparisons, operating model, risks, proposed invariants and open choices recorded. Limitations above remain. No implementation, technology selection or measurable validation performed. Batch 01 is REVIEW, not CLOSED until owner accepts. Next: review owner decisions and authorise Batch 02 commercial/open-source comparison; do not auto-start. See [source register](../SOURCE_REGISTER.md), [decision register](../DECISIONS.md), [risk register](../RISK_REGISTER.md), [live state](../../CONTINUATION_STATE.json).


## 13. Progression receipt

2026-11-28: owner said "next" following Batch 01 review and explicit Batch 02 preview. Interpreted as acceptance of bounded research for progression and instruction to research Batch 02. This does not approve company assumptions, architecture, scope, external integrations or implementation. D-010 through D-013 remain PROPOSED. See [Batch 02](02_COMPETITOR_AND_SIMILAR_PROJECT_RESEARCH.md).
