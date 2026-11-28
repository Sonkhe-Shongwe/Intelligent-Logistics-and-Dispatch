# P0-B | Provider review and B1 handoff

28 November 2026. Historical initial B1 boundary: owner accepts P0-A and authorises bounded P0-B database/authentication preparation, R0, review and pin first. Subsequently seven direct archives authorised for static inspection only (see final checkpoint below). No restore, package execution, PostgreSQL acquisition/installation, service changes, database connection, hosted accounts, production code or M1. P0-A 5/5 owner accepted, P0 5/20, P0-B 0/4. Existing partial Python SQLite receipt remains separate.

## Exact candidate review

Public sources checked 28 November 2026. Search results and page fetches differ in freshness; no assumption of current resolved registry graph. Exact candidate versions below are proposed input for metadata retrieval, not approved packages or a lockfile.

| Candidate | Version | Evidence / outstanding |
| --- | --- | --- |
| PostgreSQL | 18.7 | [November maintenance release](https://www.postgresql.org/about/news/postgresql-187-1712-1616-1520-1425-and-19-rc-2-released-3442/); [19 release](https://www.postgresql.org/about/news/postgresql-19-released-3449/) 19 Nov. Prefer supported 18 branch for bounded maturity comparison, not final selection; [Windows distribution](https://www.postgresql.org/download/windows/) EDB offers installer and binary archive. Exact 18.7 x64 archive availability/hash/signature/licence and prerequisites not yet verified. [PostgreSQL licence](https://www.postgresql.org/about/licence/) permits free use with notice conditions. Prefer disposable binary archive if verified and owner approves, no persistent service or firewall modification. |
| EF Core / Relational | 10.0.15 | Align with existing runtime and SQLite/Identity patch generation; exact metadata of both requested |
| Npgsql.EntityFrameworkCore.PostgreSQL | 10.0.4 | [NuGet listing](https://www.nuget.org/packages/Npgsql.EntityFrameworkCore.PostgreSQL/10.0.4) indexed 20 Nov; direct fetch cache miss. Prior 10.0.3 page net10.0 and EF >=10.0.4 <11, cannot assume 10.0.4 same dependency range. Verify actual range and transitive Npgsql pin. |
| Microsoft.EntityFrameworkCore.Sqlite.Core | 10.0.15 | [NuGet listing](https://www.nuget.org/packages/Microsoft.EntityFrameworkCore.Sqlite.Core/10.0.15); explicit Core + bundle candidate to control native library; avoid duplicate/conflicting native providers. |
| SQLitePCLRaw.bundle_e_sqlite3 | 3.0.5 | [NuGet](https://www.nuget.org/packages/SQLitePCLRaw.bundle_e_sqlite3/3.0.5) Apache-2.0 library, declared SQLite >=3.53.4 and config >=3.0.5. Paid special builds/support excluded. |
| SQLite | 3.54.1 | [NuGet package listing](https://packages.nuget.org/packages/SQLite/) current indexed version, exact page cache miss. Verify actual package identity, licence, Windows binary, provider compatibility and source/integrity. [Microsoft custom SQLite guidance](https://learn.microsoft.com/en-us/dotnet/standard/data/sqlite/custom-versions) explains native provider control. [SQLite WAL bug](https://sqlite.org/wal.html) fixed in 3.51.3 with 3.44.6/3.50.7 backports. Require actually loaded patched native library before WAL proof. Do not infer native version from wrapper. |
| Microsoft.AspNetCore.Identity.EntityFrameworkCore | 10.0.15 | [NuGet listing](https://www.nuget.org/packages/Microsoft.AspNetCore.Identity.EntityFrameworkCore/10.0.15) indexed; full page cache miss. Use framework Identity and generated fictional credentials, not custom hashing. |

No security audit, licence clearance of full graph, NuGet content hash, archive verification or compatibility PASS yet. After metadata, review official source, exact dependency constraints, licence/advisories, package signatures where applicable, native graph, compatible EF/Identity versions. Only after specific acquisition authority resolve in isolated cache, generate per-provider packages.lock.json with exact versions/content hashes, inspect graph/audit before executing build/package code; use locked restore thereafter. No automatic upgrade or workaround for audit/restore errors. PostgreSQL archive prerequisite and process controls reviewed separately. PostGIS spatial extension not part of initial transactional fixture; if later needed, separately verify installation and parity.

## Common fixture and test discipline

[Shared synthetic fixture](../../../proofs/m0/database_fixture.json) is a proposed reproducible input/expected outcomes catalogue, not DDL or application implementation. Same logical operations, data, barriers, timeouts, negative cases and canonical expected state across providers; provider-specific transactions/constraints may differ but cannot weaken outcomes. Fresh independent fixture per case, five repeated race pairs; stock ledger and command receipt/outbox inspected after rollback, restore into separate owned location, no real data. Use PostgreSQL row/resource locking or exclusion and SQLite short immediate transactions; test actual semantics. No full performance claim from small fixture. Identity checks separate from engine comparison, same-origin genuine login, generated credentials never exported, deny by default and validate scoped grants. Exact proof code remains pending.

## Owner read-only handoff

[database_metadata_probe.py](../../../proofs/m0/database_metadata_probe.py) enumerates PATH presence, conventional PostgreSQL version-directory presence and service statuses (no service names, credentials, full local paths or database connections); reports Python's SQLite runtime only as historical comparison, not intended .NET native proof. Queries seven exact public NuGet registration/catalog metadata records using HTTPS, no nupkg download, restore, or package execution. Source prepared, not yet run on Windows. Metadata may omit advisory, licence or package hash fields; absence is not clearance. Registration endpoint or cache/network failure recorded per package. No install if output partial. Owner syncs and runs once, returns JSON and exit. Then reconcile metadata and obtain specific bounded acquisition authority if required. 

## B1 metadata result received

[Full metadata receipt](P0_B_PROVIDER_METADATA_RECEIPT.json) reconciled: 7/7, exact script CRLF hash, sync and exit verified at owner-reported scope. Direct dependency ranges compatible, SQLite package licence unresolved, no transitive audit/restore or native runtime. [Acquisition boundary](P0_B_ACQUISITION_SCOPE.md) records the static package inspection, subsequently explicitly authorised. Do not repeat the inventory. No acceptance delta.

Static direct archive inspection explicitly authorised and prepared; see [acquisition scope](P0_B_ACQUISITION_SCOPE.md). Sandbox DNS unavailable; command issued to owner, outcome unconfirmed. No restore or transitive acquisition authorised.

## Static archive inspection reconciled

[Archive inspection report](P0_B_ARCHIVE_INSPECTION_REPORT.md) supersedes the earlier pending receipt wording: all seven static inspections received and reconciled. SQLite public-domain declaration identified; x64 PE present; four direct MIT licence acceptance flags and full graph review remain. Await bounded restore-only authority. No repeat or acceptance delta.
