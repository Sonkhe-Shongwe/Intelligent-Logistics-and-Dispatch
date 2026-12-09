# MX-06 | SA restriction-sensitive directions proof design

9 December 2026. D245/D155 and routing-first owner direction apply. Prepared design only, not execution authority. No application, account, key, road-data acquisition, provider request, material change or owner-local test. Keep CI93/IC26–28 verified source unchanged. Existing owner account evidence from 1 December remains historical; no current authenticated terms or retention clearance.

## Independent road controls

| ID | Independent evidence | Scope and disposition |
| --- | --- | --- |
| H01 | [City of Ekurhuleni, 16 October 2020](https://www.ekurhuleni.gov.za/press-releases/service-delivery/roads-and-transport/the-city-erects-road-signs-to-ensure-safety-in-the-roads/) states Elgin Road railway bridge, Birchleigh, has 3 m clearance. [2 December 2026 local report](https://www.citizen.co.za/kempton-express/news-headlines/local-news/2026/12/02/ward-15-clr-amanda-davison-has-raised-concern-over-the-elgin-bridge/) indexes ongoing project concern. | Primary height candidate. Exact current signage, road segment, approaches and coordinates not verified. Municipal notice read; recent report only indexed, full retrieval failed. |
| H02 | [City of Cape Town laser-warning notice, 2022](https://prd-wa-sa-digitas-coct-cecga8e9crbfajf3.southafricanorth-01.azurewebsites.net/media-and-news/muizenberg-truck-eater-bridge-s-insatiable-appetite-supressed/) indexed 2.5 m threshold on Atlantic Road rail crossing, Muizenberg; [2022 warning signage notice](https://www.capetown.gov.za/media-and-news/overhead-warning-signs-to-be-installed-along-atlantic-road-approach-to-muizenberg-railway-bridge/) corroborates height restriction. | Second regional height candidate. Municipal indexed text only, page opens unavailable. Exact current sign, segment, approaches and coordinates NOT_VERIFIED. |
| W01 | [South Coast Herald, 9 July 2026](https://www.citizen.co.za/south-coast-herald/news-headlines/local-news/2026/07/09/heavy-vehicles-banned-from-mzimkhulu-bridge-2/) reports 16 t limit at R102 Mzimkhulu River Bridge; [26 November report](https://www.citizen.co.za/south-coast-herald/news-headlines/local-news/2026/11/26/bridge-should-be-double-lane-by-december-11/) anticipates both lanes opening 11 December. | Excluded from initial proof: active rehabilitation, current limit and dates not independently confirmed by road authority. Do not use as stable weight oracle or assume reopening. |

No candidate ready for execution. Do not fabricate coordinates or infer a pass from a routing response that avoids a road for unrelated reasons. Before freezing exact cases, independently verify road-side coordinates on both sides, road/rail separation, exact restricted road segment and direction, current applicability and credible alternate paths, no private address or person. Use lawful public source metadata, no bulk OSM download or new provider calls. Record source and date, explicit licence/provenance. Prefer stable signs rather than transient works. Unknown tags do not prove unrestricted roads.

## Bounded paired design (proposed)

H01 and H02 each get two opposite directions and two otherwise identical fictional test profiles. These are deliberately isolated proof controls, not claimed actual fleet profiles. Initial hypothetical fixed inputs: vehicle_type hgv, height 2.2 m versus 3.5 m; same length 6 m, width 2.0 m, gross weight 3.5 t, axle load 2 t, hazmat false. Verify accepted semantics against exact hosted API before any request. Both use driving-hgv, identical preference, snap/radius policy and all other options, no avoidance polygon or pass-through waypoint forcing the result. Test one direction at a time, compare ordered paths rather than symmetry. Four requests per bridge, eight maximum initial attempts. No automatic retries. Remaining four under prior proposed ceiling of 12 are unallocated and require separately frozen evidence; do not spend them automatically. This is 0.4% of historical 2000 daily directions quota, not live entitlement. Minimum 3 seconds between attempts, 20 seconds maximum per request, 1 MiB response, no redirects. No matrix request: custom restriction propagation remains held in inspected ORS v10.1.2. No default car/HGV replay.

| Case | Endpoint direction | Height m | Predeclared expectation |
| --- | --- | ---: | --- |
| H01-L-F | A to B | 2.2 | If path crosses independently confirmed restricted segment, positive comparison established for forward direction; otherwise inconclusive. |
| H01-H-F | A to B | 3.5 | No path across restricted segment; alternate or explicit no route; crossing is failure. |
| H01-L-R | B to A | 2.2 | Same positive comparison independently in reverse. |
| H01-H-R | B to A | 3.5 | Same prohibited-segment check independently in reverse. |
| H02-L-F | A to B | 2.2 | Same positive comparison, Atlantic Road. |
| H02-H-F | A to B | 3.5 | Same prohibited-segment check, Atlantic Road. |
| H02-L-R | B to A | 2.2 | Same positive comparison independently in reverse. |
| H02-H-R | B to A | 3.5 | Same prohibited-segment check independently in reverse. |

Actual response cannot be judged using only a changed distance or echoed height. Match independently identified road-level segment to path geometry using explicit tolerance, topology and endpoint snap checks; account for grade-separated geometry and direction, verify no false crossing on adjacent/overlapping roads. No threshold chosen without actual verified segment/coordinate precision; freeze before activation. If positive control does not cross, pair is inconclusive, not PASS. High path crossing fails; unknown graph version, ambiguous snap, response schema, stale control or unknown restriction held. No claim of full truck legality, weight/width/axle/hazmat support from a height-only test. Weight and other positive/negative controls must follow for original gates.

## Scope, security and remaining blockers

Current Basic quota/no-billing, current binding terms and permitted temporary inspection/retention/reuse/attribution remain unverified. Request owner-side redacted account confirmation and applicable terms only if necessary; no secrets, key, personal identifiers, manual app testing or public CI credentials. Separate explicit execution authority required with fixed coordinates/request bodies, current limits, restricted transport, receipt and allowed retention. Proof design remains incomplete at exact endpoint stage; no runnable manifest. Retain existing solver, local-first data and labelled schematic movement; no default matrix substitution, provider activation, road engine installation, paid fallback, new CI or acceptance credit. E4-01/02 and P3-A/B remain open. R0 additional expenditure.
