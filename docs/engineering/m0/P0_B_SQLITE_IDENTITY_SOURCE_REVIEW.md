# P0.09 | SQLite-backed Identity disposable source review

29 November 2026. D-117 explicit source-only owner approval at main 6d559e55f23f73739e0c32adc016ac1557e13b8d. No acquisition, restore, build, test, installation, CI activation, deployment, owner-device changes or M1. D-115 conditional SQLite direction, D-114 and D-116 unchanged. P0.09 NOT_RUN, P0 8/20 (40%), P0-B 3/4. Prior PostgreSQL I01–09 and SQLite DB01–09 receipts preserved; no duplicate or transferred credit.

## 1. Exact source publication (verified, not executed)

[Isolated branch](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/tree/qa/p0-09-sqlite-identity-source-20261129) at [source f48b111441210b48391f51ef8ee6363f232b668e](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/commit/f48b111441210b48391f51ef8ee6363f232b668e); tree fe31f6ac5d0f1b120426ab9df3432419513e15ac, direct parent 6d559e55f23f73739e0c32adc016ac1557e13b8d. Recursive tree comparison independently verified all pre-existing blobs unchanged, four new files only, no workflows. No source merged to main. All nine case identifiers match JSON fixture. Source runner intentionally terminates with SOURCE_ONLY before acquisition, self-tests or execution even if environment gates satisfied. This is not an execution-ready activation; no command issued, no operation consumed. Source inspection is not compilation or a source self-test.

| New proof file (proofs/m0/) | Git blob | Bytes |
| --- | --- | ---: |
| identity_p09_sqlite_harness.cs | 10c4685e92d2fb354b60ca277b810f8c79462582 | 26541 |
| identity_p09_sqlite_fixture.json | 0ed4a5e1993356a83a459bc9266b14d270f8441b | 1239 |
| identity_p09_sqlite_runtime_ci.py | 6db4306ad82a376b6ea1d9bc470e59ed1c1fb3d2 | 7201 |
| identity_p09_sqlite_stage_b.py | 55fd40bacacf87bae4f482c9443f2c78f8e92fed | 12485 |

Adapted exact corrected PostgreSQL harness at 7d82afc4bb024c2dd60a4413cfa5d26d6dd2b58b, blob 87ff479582518560d74fb048f041aaab1fd0ba6b; fixture 8bff5ac63a76bdd33c0dbc7cc7b040987a7333a3. P0.07 CI wrapper 5dd1786d1435d355e97d8dfe673173da2d1e8f16 and stage B 81a0795f78fde9867096209f796e0fa68b10476c adapted into distinct new files. [Historical Identity plan](P0_B_IDENTITY_PROOF_PLAN.md), [TLS receipt](P0_B_IDENTITY_TLS_RECEIPT.json), [SQLite runtime proof](P0_B_SQLITE_RUNTIME_PROOF.md), [SQLite receipt](P0_B_SQLITE_RUNTIME_CI_RECEIPT.json). No secrets or real data introduced.

## 2. Exact input and import review

Use existing graph at net10.0/win-x64; six direct pins and 13 unique resolved package identities; no additional package. All 13 signed content hashes and raw SHA512 values are preserved in historical SQLite receipt and stage A RAW map. Lock blob 914b02a5e07b4ad73a883809ca7ea3318b213369, historical receipt lock SHA256 25d9f9dd050ee96dd691f2e3d0538b254c1e308420dfefa957f1139853479e4e. Historical SDK 10.0.404 and runtime 10.0.15; exact native SQLite 3.54.1 source ID 2026-10-16 14:45:20 555e07ef33f69a0957d24d8e555b702464a131d6f1607f4c3c1e4551e8e6ca76, loaded native SHA256 922ab7ff7e47ef2694ca5f62adbefcc44c637bf5d082488c286816ed5d06363f. Microsoft EF/Identity EF/Data.Sqlite/DependencyModel 10.0.15; SQLitePCLRaw bundle/config/core/provider 3.0.5. Actual previous archived bytes 31,104,361 and observed temporary bytes 118,927,057; prior caches deleted, new temporary acquisition would be necessary, not prior-proof rerun.

| Unchanged input/helper (proofs/m0/) | Exact Git blob |
| --- | --- |
| database_archive_probe.py | 4b2b8caffe3f5d2ac6c06f5d18dde007e3800c2c |
| database_candidate_pins.json | 28ce057057845257e3c6a8ee2114ab1786e3c0b5 |
| database_fixture.json | 0ef491236fef19b7b110284ff7edccf22821900b |
| database_restore_probe.py | 1e8aa1d75caf7d7f1af7b078a4527ec1adacbf3e |
| database_sqlite_recovery_probe.py | e7d4225780c9a003d13456c6d28647ca8db286c8 |
| sqlite_restore_observed_lock.json | 914b02a5e07b4ad73a883809ca7ea3318b213369 |
| sqlite_runtime_stage_a.py | e531f369864d2d94c9305a9a0555ed70e621a791 |

Inherited stage A verifies official flat-container archives against prior raw and signed content identity, exact 13, bounded text inspection; stage B exact local feed, no reparse links, 9 reviewed build document hashes and sole known EF analyzer removed, locked restore and official audit source, generated NuGet imports allowlisted and hashed, full assets graph and restored hashes checked before build, SDK pin, warnings-as-errors, native output hash from reviewed feed plus exact prior native SHA256. Reused explicit FrameworkReference Microsoft.AspNetCore.App, no new web SDK dependency. Prior actual imported assets EF Core props and SQLite net9.0 targets. Future activation must pin full recursive source tree (including all imported helper/receipt files), exact runner/marker and all inputs; this table is selected material pins, not an exhaustive new activation manifest. Review inherited helpers and all generated build imports again; no changed terms accepted.

Public read-only recheck: SQLite chronology/changes identifies 3.54.1 and matching source ID; .NET 10.0.15 release note indexed confirms Identity EF package, not fresh runtime verification; public repo metadata private=false, default main; GitHub standard public runner free compute terms rechecked. No fresh authoritative NuGet audit feed retrieval, package signature check, native CVE clearance or archive inspection performed. Indexed advisory searches did not establish positive full clearance; fail closed on unavailable audit, changed hash/version/security/rights, or unresolved native applicability. No claim no vulnerabilities. Previously reviewed MIT, Apache-2.0 and SQLite public-domain terms remain feasibility-only, no redistribution certification.

## 3. Source adaptation and nine proof cases

SQLitePCL.Batteries_V2.Init and actual SqliteConnection; fresh empty owned data directory, no network DB, Pooling=false, ForeignKeys=true, 5s default timeout. Verify .NET 10.0.15/Windows x64 before run, SQLite native version/source/module count and loaded module path in application output, exact SHA256 before enabling WAL; verify WAL, integrity and foreign-key checks, verify actual EF provider. Disposable EnsureCreated schema as historic Identity (not migration proof), no production schema. Restart stops first web host, verifies DB then starts new host with same key ring and store; test original ticket and fact count. Native checks repeated in I09. All previous genuine Identity operations, scoped route guards, CSRF, cookie and stamp semantics retained. Temporary in-memory PKCS#12 with UserKeySet, no PersistKeySet or machine key/trust changes, DPAPI-protected file key ring, fixed loopback HTTPS with certificate pin, random synthetic passwords never logged. Preserve denial and unchanged fact counts. Runtime receipt must include nine distinct passed cases, cookie flags, temporary certificate import, exact native SHA256; wrapper checks reviewed inputs, actual exit and cleanup.

| Case | Expected evidence (NOT_RUN) |
| --- | --- |
| I01 | Actual correct/incorrect/unknown login, framework hash, secure cookie, authenticated scoped read |
| I02 | Anonymous 401, wrong role/admin-not-writer 403, authorised write and server actor |
| I03 | Cross-workspace read/job/export/reset/write and forged actor denied, fact count unchanged |
| I04 | Missing/invalid CSRF, wrong Host/Origin denied, unchanged facts |
| I05 | Persisted three-failure Identity lockout and actual HTTP 429 |
| I06 | Logout invalidates copied cookie through security stamp |
| I07 | Controlled server time rejects expired cookie |
| I08 | New host instance reads same protected key/store and ticket; no process or device reboot claim |
| I09 | Secure cookie attributes, encrypted key XML, user/role/grant/hash counts, loopback TLS and native DB integrity |

Preserved execution order I01–04, I06–09, I05 to avoid throttle contaminating other cases. Source-level review only, no runtime API compatibility or cleanup proven. Existing SQLite native import path and runtime pin can fail if runner changed; do not auto-relax. Source does not yet explicitly force synchronous FULL on every EF connection; I01–09 auth is not crash durability/physical load proof, D-115 broader recovery and spatial checks remain. No full session/facility/hub revocation, process restart, external TLS, live security, production or offline certification. Actual case failure stops, never marks unchecked cases passed. No guarantee temporary OS user-key cleanup beyond disposable runner; verify owned directory cleanup. Source runner hard stop intentional, must not be bypassed under D-117.

## 4. Source-only verification and readiness

Verified main unchanged during isolated publication, direct parent and exact four file additions, all old blobs and existing receipts unchanged, no workflows at source or main, nine harness/fixture IDs agree, SQLite provider and native identity checks present, no residual Npgsql/PGPASSWORD/PostgreSQL in adapted harness, stage B requires exactly nine pass cases, source runner hard-stop present. No scripts run, no syntax compilation or automated tests. Security review remains conditional; fresh exact audit and archive checks must occur only within subsequently approved scope. Preparation does not earn acceptance or certify execution.

## 5. Separate conditional execution proposal (OWNER APPROVAL REQUIRED)

Request only one R0 first-attempt standard public GitHub-hosted Windows x64 disposable P0.09 SQLite Identity proof on isolated branch qa/p0-09-sqlite-identity-source-20261129, using verified source f48b111441210b48391f51ef8ee6363f232b668e, same 13 pinned package identities and I01–09. If approved: minimally replace the intentional source-only hard-stop and D117 dummy approval value with a unique operation marker bound to exact source, branch, activation and first-attempt; review successor diff (runner gate only), verify all other source/input blobs unchanged, prepare exact successor source hash/tree and exhaustive source pins, verify all applicable workflow triggers, write-ahead operation record on main before any CI activation. Only then one unique push-triggered workflow and marker in a distinct activation commit, read-only permissions, pinned checkout with credentials not persisted, detached exact source, no general main/PR/schedule trigger, no reruns. No workflow currently created. If review identifies material defect or other required source change, stop for separate review rather than silently widen approval. No prior activation authority transfer.

Caps proposed unchanged historical 128 MiB aggregate compressed archive cap (retained feed plus cache accounted), 512 MiB monitored temporary threshold, >=2 GiB free scratch preflight, 600s bounded profile, 15-minute overall job, inherited individual 30/180/120/240s SDK/restore/build/runtime caps within profile, bounded logs and owned child termination/cleanup. These are monitored soft thresholds not strict kernel resource limits; verify archive download limit and monitor stage storage before build/runtime, no unbounded retries. Exact Windows x64 SDK 10.0.404, framework .NET 10.0.15, 13 signed/hashed packages, fresh official NuGet advisory retrieval including transitive audit low severity and fail on warnings/unavailability, locked restore to ephemeral local feed, reviewed imports/analyzer exclusion, native runtime version/source/hash and actual module path, all I01–09. No new package, unreviewed term, source compilation outside approved runner, production schema or owner-device operation. Current public metadata verified but recheck eligible runner, current terms, no storage charges/other matching triggers at activation; logs-only, no uploads, persistent cache or metered service, no billing/account changes. R0 additional expenditure target, no account billing audit. Prior D-109 PostgreSQL execution and D-117 source approval do not permit this run.

Expected terminal LAP_P09_SQLITE_IDENTITY_RECEIPT with exact run/attempt/source/activation binding, package/source/harness/fixture/lock hashes, selected native hash/source, all distinct cases, actual exit, shutdown/cleanup, bounded diagnostics; review actual run and receipt independently before granting five points. If failure or unknown, preserve precise receipt, reconcile and disarm without blind retry; new explicit approval for replacement. If all checks pass within applicable scope restore P0.09 five points (P0 9/20, P0-B 4/4); owner review separate. No full G17/G18 gate or phase advance. P0.10/11/12 holds and P0.13 runtime untested; physical P0.14/19 and D-115 spatial/recovery/load remain mandatory. No M1.
