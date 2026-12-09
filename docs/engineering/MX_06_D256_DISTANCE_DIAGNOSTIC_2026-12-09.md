# MX-06 | D256 bounded distance reference diagnostic

9 December 2026. Exact owner-supplied extract reopened and SHA256 verified against [D256 receipt](MX_06_D256_BBBIKE_RESULT.json). [Prior topology diagnostic](MX_06_D256_TOPOLOGY_DIAGNOSTIC_2026-12-09.md) supplies provisional graph model. No new acquisition, Overpass, provider routing, native engine, private pilot read/refresh or owner testing. Raw data and actual path coordinates remain outside Git. Attribution OpenStreetMap contributors, ODbL 1.0; BBBike extract.

## Objective and verification contract

Distance-only diagnostic; fixed planar coordinates x=(lon-18.469)*111195*cos(-34.1068 degrees), y=(lat+34.1068)*111195. Edge weights are Euclidean lengths in metres. Not geodesic survey distance, travel time, fastest routing, generalized cost or full HGV legality. Keep the exact five-class conservative graph, incoming-way/prior-node/current-node state, same height/access/oneway/roundabout and mapped turn bans, no immediate reversals. Endpoint split is orthogonal projection onto the previously selected exact segment, 10m cap. This is independently calculated geometric placement, not engine snap identity. Ignore contributor attributes; do not extend outside the approved/delivered common rectangle. Missing internal roads, excluded road classes, incomplete relations, unknown axle count and broader HGV semantics remain unresolved; not a comprehensive access rule interpreter.

Comparison tolerance fixed in source before execution: 0.000001m for floating-point arithmetic only. Dijkstra computes each ordered pair; a separate synchronous Bellman-Ford state-transition relaxation calculates distance labels independently from each source on the same graph and weight model. Validate every reconstructed transition and independent math.fsum of segment lengths. Both methods share the graph and distance formula, so agreement tests algorithms not graph truth or provider parity. H02 direction-specific four-probe ordered corridor test uses existing 8m tolerance and high-profile 25m exclusion from both rail-crossing probe pairs; no new geometry or tolerance inferred. Crossing witness applies to a calculated path, not proof of road suitability. Original engine parity tolerance remains null.

Boundary lower bound: in this fixed planar metric, any continuous path from an interior snapped start to an interior snapped end leaving the rectangle has length at least the sum of their minimum perpendicular distances to its boundary (triangle inequality, nonnegative length). All selected paths are shorter than this bound; this rules out a shorter outside excursion under the same metric, not an omitted inside edge or time/cost shortcut. This is not a proof of global network completeness.

## Actual results

[Executed source](../../proofs/m0/muizenberg_distance_diagnostic.py) SHA256 5fc188430f00bd2845b657b0f31b5cb13bb125be3cf16153125c38a79f68604c, blob 5cacb04ab235f7788d99b3444c9614a55c51898c. Native Linux Python, exit 0 on exact supplied gzip; two development runs (initial diagnostic and direction-specific/sum reporting refinement). No new dependency. [Aggregate machine receipt](MX_06_D256_DISTANCE_RESULT.json). Graph edges 1809/1782 match prior topology. All 12 algorithm deltas exactly zero; maximum path-sum residual 2.2737367544323206e-13m. Three projection distances <=0.004603m. All 12 boundary lower bounds pass. Low-profile AB/CB eastbound and BA/BC westbound crossing witnesses; AC/CA avoid. High-profile all six zero restricted edges, no crossing witness, minimum rail-probe clearance 58.049m (rounded), all >25m. Numeric display rounded to 0.001m, not positional accuracy. No route geometry or private provider metrics published. No separate synthetic test suite in this checkpoint.

| Ordered arc | 2.2m distance (m) | 3.5m distance (m) |
| --- | ---: | ---: |
| AB | 310.706 | 1097.857 |
| BA | 317.274 | 860.080 |
| AC | 146.360 | 146.360 |
| CA | 305.876 | 305.876 |
| BC | 273.205 | 957.531 |
| CB | 202.711 | 1204.926 |

D251 choice sums computed from unrounded individual distances. ACB_RETURN smaller than ABC_RETURN and SEPARATE_RETURN for each height in this distance model. These are arithmetic sums of separately snapped directed legs; stop-to-stop turn/heading continuity, dispatch feasibility and cargo constraints not verified. They are not an itinerary optimum or measured fuel/time saving.

## Disposition and next

E4-01/02 still open: local diagnostic is not an independently approved full-profile matrix engine, provider distance/duration parity or production admission. Next resolve applicable in-extract omitted road/relation restrictions, shared stop-state continuity and objective mismatch (fastest provider vs distance reference); establish justified travel-time/weight model or scoped decision without waiving original criteria. No private pilot re-read or freshness assumption. If full parity cannot be obtained without material new authority, proceed on independently authorised application work rather than repeat this diagnostic. Strict R0, all 106 requirements and D244 scores unchanged, no app source, CI, further spending, or owner intervention. Potential +2.88 overall pp, earned 0.

[Ordered-stop continuity follow-up](MX_06_D256_STOP_CONTINUITY_2026-12-09.md) establishes seven of eight selected independent leg combinations have invalid stop joins; continuous low journeys require detours and high C-return combinations unreachable in conservative model. Do not treat leg sums as operational itinerary distances. Prior leg output unchanged, no duration/parity.
