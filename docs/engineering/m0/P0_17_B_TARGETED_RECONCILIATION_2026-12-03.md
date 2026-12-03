# P0.17-B | Targeted licensing reconciliation and bounded disposition

3 December 2026; basis main 7cbe2b29af6518bda5eb90e4dff0c9a6ba846347. D-184, D-156. Documentary scope complete with explicit release holds; no release clearance or P0.17 acceptance. This supplements the [first B review](P0_17_B_LICENSING_REVIEW_2026-12-03.md), not a replacement for the original A inventory.

## SQLite exact declaration recovered

The [28 November signed-package reconciliation](P0_B_PROVIDER_RESTORE_RECONCILIATION.md) records the SQLite 3.54.1 public-domain declaration, all 13 selected SQLite and seven PostgreSQL inspection slices (15 unique managed/native package identities), and licence declarations for all 11 scoped rows previously null in A. The [P0.07 proof approval](P0_B_SQLITE_RUNTIME_PROOF.md) records the owner's explicit acceptance of remaining terms for bounded feasibility, including SQLite public domain. This is stronger historical evidence than a fresh registry search excerpt. Do not infer release redistribution authority. A's null values are historical input, not edited or rewritten.

The [D-118 actual Identity receipt](P0_B_SQLITE_IDENTITY_D118_RECEIPT.json) independently identifies exact package 3.54.1, 27581786 bytes, raw archive SHA512 rXvPt6zM1qg3cdynrl/X+Bz7Idgpe4TL/v65t3XfcsQ1ZaktBxhJAJEWEj0C+j5NO75F49PGegoSM0c5xqyRDg==, signed content SHA512 PVpXeQFwnsQ1vXFEiZR3JYYdzmsPLtxObig62uHVfeVOVX8hAemTpr3bRC1n+eVvrohV2BQ/fuQpXaj59uVnHw==, matching verifier content. Raw archive and signed content hashes are different measures, both matched their historical expected inputs, not a discrepancy. Actual native loaded SHA256 922ab7ff7e47ef2694ca5f62adbefcc44c637bf5d082488c286816ed5d06363f, SQLite version 3.54.1, source ID 2026-10-16 14:45:20 555e07ef33f69a0957d24d8e555b702464a131d6f1607f4c3c1e4551e8e6ca76. Historical integrity/runtime evidence only; not freshly executed.

The [publisher's 27 July 2026 package transition statement](https://system.data.sqlite.org/home/info/6d632410e77fa2e36aa0b847a62b83271d891b99) describes SQLite 3.53.4 as identical to SourceGear.sqlite3 then and intention to keep SQLite current; [exact 3.54.1 NuGet listing](https://www.nuget.org/packages/SQLite/3.54.1) indexed with License Info, but full page and attempted /License URL inaccessible, including alternate NuGet host. No fresh package bytes or exact licence document retrieved. Do not infer identical later contents solely from migration statement. Original SQLite public domain, package declaration historically verified; exact native notice/composition for actual release still held, especially any separately licensed bundled component. No evidence of a rights conflict in bounded proof; no new permission or licence clearance. Do not reacquire or replay historical proof for this documentation.

Existing [provider reconciliation](P0_B_PROVIDER_RESTORE_RECONCILIATION.md) also records exact Microsoft.Extensions.DependencyModel 10.0.15 THIRD-PARTY-NOTICES.TXT, 78041 bytes, SHA256 6d15e10a101c6bfff2ab4429ed061bf76c456fc4b23ad6b03e0d0f8377148a21, independently matched historically; original applicable notice must accompany actual distribution as required. This supplements first B's family-level Microsoft notice evidence. PostgreSQL core notice receipt and comparator exclusion unchanged.

## Frontend scope and explicit notice routing

A lock and historical installed receipt: 69 total, 24 observed installed, 45 not observed installed; three runtime candidates and 21 observed build/development entries. Exact observed list:

| Package | Version | Declared licence | Scope |
| --- | --- | --- | --- |
| @oxc-project/types | 0.160.0 | MIT | build_or_dev |
| @rolldown/binding-win32-x64-msvc | 1.3.4 | MIT | build_or_dev |
| @rolldown/pluginutils | 1.1.1 | MIT | build_or_dev |
| @types/react | 19.3.3 | MIT | build_or_dev |
| @types/react-dom | 19.3.0 | MIT | build_or_dev |
| @typescript/typescript-win32-x64 | 7.0.2 | Apache-2.0 | build_or_dev |
| csstype | 3.2.4 | MIT | build_or_dev |
| detect-libc | 2.1.2 | Apache-2.0 | build_or_dev |
| fdir | 6.5.0 | MIT | build_or_dev |
| lightningcss | 1.33.0 | MPL-2.0 | build_or_dev |
| lightningcss-win32-x64-msvc | 1.33.0 | MPL-2.0 | build_or_dev |
| nanoid | 3.3.20 | MIT | build_or_dev |
| napi-windows-process-start-time | 0.1.0 | MIT | build_or_dev |
| picocolors | 1.1.1 | ISC | build_or_dev |
| picomatch | 4.0.7 | MIT | build_or_dev |
| postcss | 8.5.34 | MIT | build_or_dev |
| react | 19.3.1 | MIT | runtime_candidate |
| react-dom | 19.3.1 | MIT | runtime_candidate |
| rolldown | 1.3.4 | MIT | build_or_dev |
| scheduler | 0.28.0 | MIT | runtime_candidate |
| source-map-js | 1.2.4 | BSD-3-Clause | build_or_dev |
| tinyglobby | 0.2.17 | MIT | build_or_dev |
| typescript | 7.0.2 | Apache-2.0 | build_or_dev |
| vite | 8.4.0 | MIT | build_or_dev |

React, React DOM and scheduler are the three runtime candidates; [scheduler 0.28.0 registry](https://www.npmjs.com/package/scheduler?activeTab=readme) confirms MIT exact metadata, previous B records React/React DOM. Retain all applicable MIT notices for actual delivered bundles; exact generated bundle contents and copyright notices remain release gates. The 21 observed build/development identities are not presumed shipped; explicitly inspect output and any developer distribution. 45 others not observed installed in Windows proof, not evidence of absence on all platforms. MPL Lightning CSS obligations from first B unchanged. No new dependency selection. No need to obtain all alternative platform binaries just to classify them. Exact source/copyright notice set for any later shipped subset must be verified before distribution.

MapLibre: preserve D-156 exact publisher notice reconciliation, 25 reachable and two possible embedded identities, exclude three graph-only alternatives. [MLT 1.3.0 registry search](https://www.npmjs.com/search?q=keywords%3Amaplibre) corroborates MIT OR Apache-2.0; [D-154](P0_D154_NESTED_PROVENANCE_COLLECTION_RECEIPT.json) already records exact pbf 5.2.0 BSD-3-Clause and MLT 1.3.0 metadata/integrity. No need to re-query settled identities; exact transitive copyright/notice set and actual release composition still open, not independent build attestation. Map service/data/font/style terms separate C/F.

## Disposition and next dependency

B documentary review is exhausted at current authorised scope, not full licence clearance. All 126 scoped records have declared-licence evidence from A plus recovered historical static declarations; preserve original A counts (11 unknown at its chosen input scope). Actual publisher/notice verification is not universal across transitive records. Hold distribution of native SQLite and any unverified actual shipped component until exact package notices/composition available; no new acquisition authorised. Treat future final distribution inventory and notice assembly as release-specific evidence, not grounds to repeat bounded feasibility. G must independently review original criteria and explicit unresolved exclusions; no advance of M0 or acceptance credit inferred from moving to independent C. Native OR-Tools remains excluded with material security hold. No change to own-code licence.

Proceed to C provider/data rights documentary review under standing scope, using existing [owner plan/terms](P0_10_HEIGIT_PLAN_TERMS_OWNER_REVIEW.md), [account evidence](P0_10_HEIGIT_ACCOUNT_RECEIPT_AND_PROOF_PROPOSAL.md), [map readiness](P0_11_ONLINE_MAP_READINESS_PROPOSAL.md), current public documentation, [B12](../../research/12_SOUTH_AFRICAN_EXTERNAL_DATA_AND_INTEGRATIONS.md) and D-155/D-169. Account/key already created and prior bounded operations consumed; no repeat or provider API calls. No new owner action, spending, CI, acquisition, install, execution or redistribution. P0 remains 16/20 (80%), P0-E 0/4, P0.17 PARTIAL. Source progress unchanged.
