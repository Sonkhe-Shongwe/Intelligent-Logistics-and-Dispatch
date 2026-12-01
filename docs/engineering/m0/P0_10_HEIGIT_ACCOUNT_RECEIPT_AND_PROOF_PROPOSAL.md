# P0.10 | HeiGIT account admission receipt and staged proof proposal

1 December 2026. Baseline a9f71a91ac1bc0192f589ba996ce18afe78a0972. [D-164 admission](P0_10_HEIGIT_ADMISSION_REVIEW_2026-12-01.md), [owner plans/terms](P0_10_HEIGIT_PLAN_TERMS_OWNER_REVIEW.md), [D-155](../../specification/GEOSPATIAL_AND_R0_DIRECTIVE.md). This is an owner-evidence reconciliation and proposed next bounded preparation, not a new execution approval.

## Owner evidence (sanitised transcription)

Owner independently completed registration before requested read-only signup inspection; assistant did not create account, accept terms, generate credentials or execute requests. First screenshot shows account management API Key tab, Basic Key masked, creation displayed 01 Dec 2026 22:17, key never expires, separate Request Upgrade control. Two subsequent screenshots show Remaining Key Quotas. Owner explicitly confirmed: "Registration was completely free. No payment details, billing activation or paid trial were required." Do not repeat registration or key generation. No image, key fragment, token, personal identifier or credential retained in Git. Screenshots owner-supplied, not an independent authenticated session or billing audit.

| Endpoint | Remaining / allocated | Per minute |
| --- | --- | --- |
| Directions V2 | 2000/2000 | 40 |
| Export V2 | 100/100 | 5 |
| Isochrones V2 | 500/500 | 20 |
| Matrix V2 | 500/500 | 40 |
| Snap V2 | 2000/2000 | 100 |
| Elevation | 2000/2000 | 40 |
| Geocoding | 3000/3000 | 100 |
| Optimization | 500/500 | 40 |
| POIs | 500/500 | 60 |

Quota table matches previously captured Standard public plan; remaining balance displayed at capture, not proof of historical zero traffic or live current balance. Owner-confirmed no-billing registration gate cleared at this scope; public terms previously describe errors/blocks on quota excess. No paid path may be enabled. Account entitlement not independently authenticated; recheck before a later live run and stop if changed. Actual HGV matrix support, regional/national coverage, parity, quota enforcement, retention/reuse remain unverified. No P0.10 PASS, P0.17/P0.18 remain open. No claim of provider adoption or SLA.

## Proposed staged proof (not authorised for execution)

Portfolio scope: 150 synthetic assets visualised separately from 25-order/12-vehicle dispatch; 3 effective profiles only if genuinely equivalent per profile. Existing 108-call illustrative full-matrix calculation, no per-tick requests, licensed/fresh reuse only. Do not implement quota exhaustion tests by intentionally consuming quota. Use local mock 403/429 and no-retry tests.

Stage A preparation (requested approval): design and write one isolated owner-local proof adapter using existing Python standard library, no new dependencies, no deployment, no public CI credentials. Freeze request bodies, synthetic non-personal coordinates, exact host/path, finite response schema, metric units, snap-distance checks, directional order, predeclared parity tolerances and expected failure conditions. Review actual matrix option schema (publisher [matrix](https://giscience.github.io/openrouteservice/api-reference/endpoints/matrix/) and [directions options](https://giscience.github.io/openrouteservice/api-reference/endpoints/directions/routing-options) read 1 Dec 2026); docs distinguish profiles and metrics from advanced HGV options. Do not assume a matrix option is accepted or enforced. Identify independently documented restriction-sensitive public road cases and control pairs, freeze evidence IDs, date, graph/version and exact coordinates; if no credible case found, hold HGV proof. Review retention/licence before storing provider-derived data. Local fixed mocked responses and transport/error/credential-redaction regression only; no live service, new acquisition or CI without specific authority.

Stage B initial smoke (future separate activation): two fictional public-road locations in Gauteng (exact points to be frozen before execution), car and default HGV, one 2x2 matrix and two directional routes per profile, maximum 2 matrix + 4 directions attempts, 6 total. Check HTTP success, shape, finite nonnegative metres/seconds, diagonal and directional order, snap/geometry and declared tolerances. No forced symmetry. At most 1 request every 3 seconds across endpoints, 20s/request, 1MiB/response, 180s total, no retries, redirects or automatic fallback. Stop on unexpected response, 401/403/429, unsupported profile/options, nonfinite/invalid values, cap or privacy failure. A smoke pass does not establish arbitrary truck restrictions or full P0.10.

Stage C later exact review: independently evidenced restrictive vs unrestricted HGV pairs (height/weight/access as applicable), matched directions/matrix options in both directions, regional and national coverage/limit disposition. Proposed ceiling 12 matrix + 24 directions attempts, 36 total; not an activated budget. Freeze exact case list, request schema, profiles, tolerances, source facts and caps before approval. Require genuine restriction-sensitive controls, not just echoed parameters. If unsupported/unchanged where independent evidence requires difference, hold P0.10 and review lawful directions-derived cost alternative or reserve; no silent car substitute.

Credential handling: owner controls existing key; never paste into chat, Git, CLI args, browser URL or public CI; proposed foreground local process-only secret input with no echo and Authorization header, TLS exact host, no telemetry of headers or request credentials. Sanitised receipt with only permitted metrics/status/provenance, not full raw provider payload or persistent cache; verify applicable terms first. Preserve no replay and write-ahead exact activation/receipt under existing protocol. No command issued, no active manifest change.

Next: owner approve Stage A source preparation and fixed offline regression (no CI unless separately exact-authorised), then review actual source and fixture evidence before seeking distinct Stage B authority. P0 12/20 60%, P0-C 2/5 40%, research 19/19, historical packages 4/9. P0.12 native hold unchanged. No new source implementation, no service calls by assistant, R0 additional expenditure at owner-confirmed scope; no M1.
