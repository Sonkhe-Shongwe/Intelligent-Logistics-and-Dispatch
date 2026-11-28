# Preliminary risk register

These are prospective risks, not observed defects. Severity is provisional; refine using evidence. Risk status: OPEN until resolved with documented proof.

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

Batch 01 evidence and preliminary mitigations: [domain report](research/01_LOGISTICS_DOMAIN_RESEARCH.md). Likelihood and accountable roles remain unmeasured/proposed; all risks remain open.

For each later update include likelihood, consequence, mitigation owner, evidence and residual risk. Do not close because an approach is merely proposed.

Batch 02 preliminary mitigations: [competitor report](research/02_COMPETITOR_AND_SIMILAR_PROJECT_RESEARCH.md). Proposed responsible roles: engineering lead for licences/integration/consistency, dispatch domain owner for plan validation; likelihood and residual risk unmeasured. All remain open.
