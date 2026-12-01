# P0.10 and P0.12 | Connected readiness review

1 December 2026. Read-only continuation under D-155, D-156 and existing M0 authority from verified main ce1cec79a13474bab85fe590b6923404a850d9a4. [P0.11 combined acceptance](P0_11_COMBINED_PHYSICAL_ACCEPTANCE_REVIEW.md) retained; Task09 consumed. No new provider API request, key, signup, terms acceptance, package download, install, build, CI or runtime. No new acceptance points. P0 12/20 (60%), P0-C 2/5 (40%), R0.

## 1. HeiGIT openrouteservice: current read-only evidence

| Source inspected | Finding and limitation |
| --- | --- |
| [Public API entry](https://api.heigit.org/) and [publisher ORS 10.0 announcement](https://heigit.org/openrouteservice-10-0-0-amalthea-release-2/) | Free Standard key advertised after registration. Documentation only; no account entitlement, billing path or key verified. |
| [Current plan page](https://account.heigit.org/info/plans) | Web reader returns no readable lines. No current matrix/directions limits or no-payment signup evidence established. |
| [Current account terms](https://account.heigit.org/info/tos) | Web reader returns no readable lines. Commercial/demo use, persistence of results, derivation, redistribution, attribution and privacy conditions not closed. [Recent forum response](https://ask.openrouteservice.org/t/standard-plan-commercial-use-attribution-caching-and-licensing-questions/8137) directs users to account terms and plans, not authority to assume historical terms. |
| [Official FAQ](https://giscience.github.io/openrouteservice/frequently-asked-questions.html) | Person-bound API key, keep server-side; rolling 24h quota, minute and daily limits, dashboard for remaining quota. Illustrative directions 2000/day is not verified entitlement. |
| [Directions options](https://giscience.github.io/openrouteservice/api-reference/endpoints/directions/routing-options) | HGV vehicle type, dimensions, gross mass and axle load, hazmat and border options documented. Not proof matrix propagates them or actual South African restriction coverage. |
| [Hosted restrictions](https://giscience.github.io/openrouteservice/hosted-api-restrictions) | Search index reports 25 source-destination combinations for dynamic arguments (5x5); full page fetch unavailable. Historical 3500 ordinary cells/25 dynamic cells, 500 matrix/day and 40/min are reference only, not current account limits. |

D-155 strict no-billing admission remains unclosed. R0 is not merely a free quota. Do not register, accept terms, generate or disclose credentials, issue actual directions/matrix traffic, persist real results, or adopt the provider before the respective gates and fresh authority.

## 2. Material truck matrix question

Retained [exact v10.1.1 source analysis](P0_C_ROUTING_DISTRIBUTION_RECONCILIATION.md) shows common MatrixService option processing does not convert profile dimensions or vehicle type in the reviewed source, while RoutingService explicitly does. This is a credible source-level concern, not confirmation of the hosted deployment's version or runtime behaviour. Never infer that HGV directions imply dimension-sensitive matrix costs. In particular, an accepted JSON parameter or HTTP200 is not evidence of enforcement.

The frozen S25/12 solver fixture has 26 locations and three vehicle profiles. A full directional matrix is 676 entries per profile (2028 across three). A hypothetical five-source by five-destination dynamic cap would permit partition into 36 blocks per profile, 108 requests across three for a full square, before direction checks or further refresh. This is a conservative illustrative tiling calculation, not approved traffic or actual service cost. Diagonal/unknown handling, exact location cap, distinct depots, profile changes, road-data updates, reuse rights, quotas, resource limits and permissible cache behaviour must be validated first. Never multiply by simulation ticks or solver iterations.

## 3. Recommended staged next gate (proposal, no execution authority)

R0-readiness first: owner may inspect public plan and terms pages in existing ordinary browser without signup or API calls and share visible plan/quota/no-payment terms and data-use/attribution/retention clauses. Redact account identifiers, keys and private data. If the public text is inaccessible, report that rather than infer permission. Separately evaluate any registration requirement, applicable terms and no-billing conditions before asking for explicit account/key authority.

Only after documentary admission: prepare a separately reviewed bounded fictional-road case manifest and exact request budget, with coordinates and independent public road restriction evidence, not arbitrary real customer sites. Include:

- Regional forward/reverse paths, a known restriction-sensitive HGV pair with two documented compatible/incompatible profiles, a no-route/unknown case and verified geometry endpoints.
- Matching directed matrix vs directions, using identical profile options and evidence version, distance/time units and predeclared tolerance; inspect whether dimension/weight options materially change both where independent road evidence predicts a change. Reject silent fallback, unobservable restriction enforcement or unknown arcs.
- Representative interregional/national corridor tests and coverage/limit disposition, with explicit status for unsupported options and route-data gaps; not comprehensive national coverage.
- Record bounded service and local latencies separately, exact request and byte limits, attributable source/version, and explicit quota/timeout/degraded handling. No retries or paid fallback. No automatic public load testing, no requests until exact scope approved. Route-derived matrix may be considered only after a separately reviewed quota/performance/reuse design; otherwise retain labelled synthetic fixtures and hold P0.10.

Do not confuse road-engine feasibility with OR-Tools optimisation or award P0.10 for a single successful map or route.

## 4. Native OR-Tools disposition

Publisher [latest release API](https://api.github.com/repos/google/or-tools/releases/latest) independently returned stable v9.15, published 12 January 2026, assets 9.15.6755 including win-x64. [NuGet](https://www.nuget.org/packages/Google.OrTools/) still lists that version. No patched stable alternative found. [Stable dependency list](https://github.com/google/or-tools/blob/stable/Dependencies.txt) still references zlib 1.3.1; preserve the exact [B0 metadata and native security review](P0_12_B0_METADATA_SECURITY_REVIEW.md). [Ubuntu CVE-2026-27171](https://ubuntu.com/security/CVE-2026-27171) rates the CPU-consumption issue 2.9 Low, arising from API misuse. This contextualises severity, not a clearance or proof of shipped binary exploitability. Exact archive inclusion, patch composition, reachability, other native dependency advisories and rights remain unverified.

Retain [previous native alternatives review](P0_12_NATIVE_ALTERNATIVES_AND_MANAGED_PROOF_PROPOSAL.md): 10.0 RC has different APIs and further zlib considerations, not an approved substitute. No unchanged B0 replay or speculative archive transfer, native DLL substitution, prerelease adoption or source build. Prefer existing [managed reference evidence](P0_D145_MANAGED_ACCEPTANCE_REVIEW.md) 5/5 at bounded synthetic scope, same frozen T1/S25 and independent validator; 24/25 service, 60/62 cases, 89400m cheapest vs 154700m FIFO, zero hard violations. Native P0.12 not run. Retain a future reviewed patched stable candidate or explicit separately reviewed diagnostic/architecture decision; do not silently lower the native criterion.

## 5. Continuation

P0.10 NOT_RUN; P0.12 NOT_RUN; P0.11 PASS retained; P0.14 joint physical workload not run. Current action is public plan/terms evidence or an explicit inability to obtain it. No key generation or paid service. After this, decide whether a bounded route proof can be prepared, or continue independent P0 work while these gates remain held. No new source execution, no change to original business requirements, no production or M1. Historical research 19/19 and work packages 4/9 retained.

## Owner-supplied page text follow-up

[Plan and terms review](P0_10_HEIGIT_PLAN_TERMS_OWNER_REVIEW.md) supplements the earlier access limitation. Owner-provided current HeiGIT public plans and terms reviewed: Standard 0 EUR, Directions 2000/day 40/min, Matrix 500/day 40/min, other limits recorded; one account, quota errors/blocks, no personal-data transmission except account management, CC BY-SA 4.0 result licence and required attribution. Owner text not independent account entitlement or no-card/billing proof. Cache duration not specified; endpoint restrictions unreadable, matrix HGV propagation unverified. No signup, consent, key, API request, acquisition, CI or P0 credit. Next inspect registration without submission and confirm no billing; separate explicit account/key approval and owner consent before account creation, exact scoped runtime approval later. Native hold retained, P0 60%, R0.
