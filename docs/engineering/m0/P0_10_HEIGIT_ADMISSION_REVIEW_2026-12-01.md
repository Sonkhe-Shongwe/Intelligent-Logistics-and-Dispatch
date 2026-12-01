# P0.10 | D-164 read-only HeiGIT admission review

1 December 2026. Baseline main 90ddbc90940b8c68e071800be09a042890a8d2da. [D-164](../../DECISIONS.md) approves conditional direction and public read-only admission. [D-155](../../specification/GEOSPATIAL_AND_R0_DIRECTIVE.md), [comparative review](P0_10_ROUTING_COMPARATIVE_FEASIBILITY_2026-12-01.md), [prior owner plans/terms](P0_10_HEIGIT_PLAN_TERMS_OWNER_REVIEW.md). No signup, credential, service call, cache, acquisition, CI, implementation or M1. R0.

## Public evidence accessed 1 December 2026

| Source | Finding | Limitation |
| --- | --- | --- |
| [Official API landing](https://api.heigit.org/) | Signup includes free Standard key | Not proof of no billing path |
| [Signup](https://account.heigit.org/signup), [plans](https://account.heigit.org/info/plans), [terms](https://account.heigit.org/info/tos) | Direct web retrieval had no readable content | Form/payment path not inspected, prior owner text retained |
| [Independent directory](https://fshy.ajam.dev/p/heigit/) | Indexed description reports no card | Secondary, not binding provider evidence |
| [Hosted restrictions](https://giscience.github.io/openrouteservice/hosted-api-restrictions) | Publisher indexed content recovered: 3500 ordinary and 25 dynamic origin-destination pairs per matrix, driving routes 6000 km, 50 waypoints, avoid area 150 km, alternative/round trip 100 km, optimisation 3 vehicles and 50 routes | Direct open cache miss; not account entitlement or runtime enforcement |
| [Directions options](https://giscience.github.io/openrouteservice/api-reference/endpoints/directions/routing-options) | HGV dimensions in metres, axleload/weight in tonnes, hazmat, vehicle type | Does not prove matrix restriction propagation |
| [Matrix documentation](https://giscience.github.io/openrouteservice/api-reference/endpoints/matrix/) | Source/destination indices, distance/time | No verified arbitrary HGV parameter enforcement |
| [Historical issue 2066](https://github.com/GIScience/openrouteservice/issues/2066) | 2025 v9.2.0 reported HGV matrix/directions discrepancy; closed with linked #2071 | Not proof of current bug or hosted fix |
| [Publisher FAQ](https://giscience.github.io/openrouteservice/frequently-asked-questions.html) | Rolling 24h quota, sliding minute window, daily 403/minute 429, remaining/reset headers, person-bound key server-side | Document version 9.7.1, actual account and runtime untested |

Owner plan evidence: Standard EUR0, 2000 directions/day, 500 matrix/day, 40/min each, CC BY-SA 4.0 result licence/attribution and quota errors/blocks. No-billing signup remains HOLD. No card, paid trial, billing-enabled account or overage allowed.

## Implications and later proof proposal

Conservative 5x5 partition of 26 locations over 3 effective profiles costs 108 calls (21.6% of 500/day), conditional on supported shapes and options. Four builds fit before reserve, not measured throughput. Reuse compatible versioned snapshots only after scope-specific retention/licence and freshness review; no per-tick calls. Provider-independent contract approved in direction only. No cache/adapter implementation. Keep directional costs, restriction inputs, source/version and explicit unavailable status. Do not infer HGV correctness from HTTP200 or profile echo.

Later proof: freeze independently evidenced restriction-sensitive pairs (light vs restricted HGV, both directions), matched matrix and directions options, graph date, snap context and predeclared tolerances; verify restriction-sensitive controls and reject unexplained equivalence. Follow with bounded fictional regional/national cases and quota disposition. Exact coordinates, profiles, expected facts, endpoint, caps and budget require separate review and authority. Stop on 403/429, unsupported options, unexpected profile or ambiguous restriction evidence; no retries/fallback. No execution budget approved. Native P0.12 hold unchanged.

## Next dependency

Owner open https://account.heigit.org/signup in ordinary browser without entering personal data, signing in, submitting or accepting terms. Return redacted screenshot or visible text of payment/card/billing/trial requirements and visible fields, never credentials. Absence on initial form does not alone prove no later billing. Separate consent and account-level verification before any service call; if billing required, hold and review reserve. P0.10 NOT_RUN; P0 12/20 (60%), P0-C 2/5 (40%), research 19/19, historical packages 4/9. No new runtime/source evidence.
