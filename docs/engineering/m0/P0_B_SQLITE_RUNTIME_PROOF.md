# P0-B | SQLite P0.07 target proof (approved, staged)

29 November 2026. Owner explicitly accepts the remaining reviewed selected dependency licence terms for bounded feasibility and approves preparation and execution of the R0 isolated SQLite P0.07 proof, including locked dependency acquisition, build-asset review and security validation before execution. Preserve all other approval boundaries.

The approved scope is feasibility only, not production schema, provider selection, Identity execution, PostgreSQL native acquisition, hosting or M1. [Combined dependency evidence](P0_B_PROVIDER_RESTORE_RECONCILIATION.md) records 13 selected SQLite identities, 7 PostgreSQL identities and 15 unique identities. Remaining reviewed terms accepted for feasibility, including MIT flags for EF Abstractions, EF Analyzers and Data.Sqlite.Core, DependencyModel MIT, PostgreSQL licence for Npgsql packages, Apache-2.0 wrapper packages, SQLite public-domain declaration. Preserve original applicable notices; no redistribution certification. B1 licence disposition resolved; build asset review pending. Previous administrator exception is limited to restore-only/static dependency preparation. Stage A performs only the already authorised kind of static acquisition and verification, with warning if elevated; no restore or package code execution. Stage B actual build/runtime requires normal non-elevated execution or separate explicit disposition; do not change UAC/policies or request elevation.

## Stage A: Acquire verified inputs and review build assets

[Stage A probe](../../../proofs/m0/sqlite_runtime_stage_a.py) freezes all 13 raw archive SHA512 values from reconciled receipts and requires their signed content hashes to match [observed SQLite lock](../../../proofs/m0/sqlite_restore_observed_lock.json). New acquisition is required because prior temporary caches were deleted and the purpose is runtime input staging, not repeating completed proof credit. Official flat-container HTTPS, existing SDK 10.0.404, strict signature config, no untrusted roots, 128 MiB aggregate archive cap, 512 MiB monitored temporary threshold, 600 s profile deadline (soft observed limits), existing data budget only. No NuGet restore, build, package extraction or runtime in this stage. Reads actual props/targets/project/scripts from ZIP in bounded text form; inventories executable assets in build/analyzer/tools/contentFiles paths. Does not disassemble analyzer or ordinary runtime DLLs. No asset automatically approved by receipt. Retains only exact signed archives and lock in one uniquely created TEMP folder, no credential, no binaries in Git; receipt contains folder basename only. On failure attempt owned folder cleanup and return partial receipt; no automatic retry. On successful stage A retain folder until stage B reconciliation and final cleanup; no other use. Do not remove folder prematurely. If missing later, report before reacquiring. Stage B verifies exact archive hashes again before use. No hidden restore or repeated downloads in stage A.

Expected 13 VERIFIED_FOR_STATIC_REVIEW records, 13 verifier exits 0, source self-test PASS_SOURCE_SELF_TEST_ONLY, REVIEW_REQUIRED and retained true; outer exit 0. Review exact text/hashes and imported target effects before stage B. New vulnerability audit must occur on locked replay before build; no fresh vulnerability result from stage A. Stage A self-test checks graph/hash syntax and synthetic ZIP text/executable inventory only, not actual Windows verification.

## B2 shared fixture and P0.07 execution design

Freeze [common fixture](../../../proofs/m0/database_fixture.json) as test contract, preserve original bytes and identities. New disposable EF Core harness will use the intended Microsoft.EntityFrameworkCore.Sqlite.Core + explicit bundle/native SQLite 3.54.1 via net10.0/win-x64. Use actual EF provider migrations/transactions and relational commands (raw SQL through the provider when justified); no Python sqlite3 as substitute. Verify actual loaded native version via SELECT sqlite_version(), patched version exact 3.54.1, foreign_keys enabled on every connection; choose WAL only after version check and verify journal_mode. Use fresh database per independent case, pooling disabled, bounded busy timeout and outer process timeout. Proposed harness schema (not production design): workspace, stock with composite key and nonnegative CHECK, resource with composite key, ledger referencing workspace/sku, commitment referencing workspace/resource with end > start CHECK and overlap prevention within same writer transaction (also database trigger for direct overlap attempt), command receipt composite workspace/command ID and canonical SHA256 payload, outbox linked to receipt, exact integer cents and UTC plus distinct virtual tick. No real data, no network-facing listener.

| Case | Required evidence |
| --- | --- |
| DB01 | Same local IDs in W-A/W-B; W-B-only parent cannot be referenced from W-A; actual FK violation, no partial write. |
| DB02 | Two separate connections/contexts released by barrier, 70 each from 100; one commit, explicit shortage after serialised writer operation, W-A 30/W-B 100 and ledger -70. |
| DB03 | Two separate writers race overlapping intervals; one commit, explicit conflict, W-B unaffected. |
| DB04 | Half-open adjacent intervals allowed, overlapping and zero/negative duration rejected; count and data verified. |
| DB05 | Same command/payload returns original receipt without additional stock/ledger/outbox effect; changed payload fails; concurrent identical requests on fresh fixture commit one effect. |
| DB06 | Inject failure after mutation before receipt/outbox, verify original canonical state; deliberately fail transactional migration and verify original schema and migration history/state retained. |
| DB07 | 12345 cents x 3 = 37035, UTC instant and virtual tick 3600 roundtrip without floating-point money. |
| DB08 | Provider-consistent SQLite backup API to distinct owned path, reopen and compare deterministic canonical digest across stock/ledger/commitments/receipt/outbox, FK and integrity checks, independent copy. |
| DB09 | Close/reopen, repeat DB02/03 and concurrent DB05 at least five fresh times each; bounded waits, report failures/busy/retries and elapsed time. |

Use same logical contract later for PostgreSQL; SQLite immediate transaction serialization may limit throughput and is not general concurrency scaling evidence. Record exact versions, per-case outcomes and durations, worker counts, busy/timeout outcomes, memory where feasible, disk and backup/restore time, canonical digests, cleanup. Report limitations and any failed case without acceptance. G17-09 full combined workload separate. P0.07 earned only after actual reviewed target proof satisfies full criterion.

## Stage B (not yet prepared or run)

After stage A receipt, inspect actual build documents and decide imports. Prepare exact C# harness and generated project in isolated temporary directory. Use retained local feed only for package acquisition, exact observed lock with locked-mode restore and official NuGet.org audit source; maintain strict repository signatures and hashes, warnings as errors, no unexpected graph. Do not fetch alternate versions. Any failure stop, retain output. Review generated imports and assets before build; disable package analyzer execution and remove analyzer items for bounded feasibility if reviewed and necessary, record proof scope. No uncontrolled MSBuild tasks; only reviewed required assets. Build without another restore and execute disposable harness only after all pre-build checks pass and non-elevated environment confirmed. Cleanup only owned temporary paths; no global package cache changes. No provider build/runtime has happened yet. No new approval needed within explicit approved scope except separate privilege decision if necessary. PostgreSQL native package remains out of scope and subject to separate verification/authority.

## Owner-local stage A handoff

Run once from existing clone. Normal PowerShell preferred; elevated static-only warning is recorded. Sync and source self-test first. Do not rerun prior restore or recovery scripts. If interrupted, recover existing LaPioche-Sqlite-P07-StageA receipt and staging basename before doing anything else. Attach JSON and terminal output; leave staging directory intact on success.

```powershell
py -3 scripts/repo_flow.py sync
if ($LASTEXITCODE -eq 0) {
    git rev-parse HEAD
    py -3 -B proofs/m0/sqlite_runtime_stage_a.py --self-test
    if ($LASTEXITCODE -eq 0) {
        $receipt = Join-Path $env:TEMP ("LaPioche-Sqlite-P07-StageA-" + [guid]::NewGuid().ToString() + ".json")
        py -3 -B proofs/m0/sqlite_runtime_stage_a.py | Set-Content -Path $receipt -Encoding UTF8
        $code = $LASTEXITCODE
        Write-Host "Exit code: $code"
        Write-Host "Receipt: $receipt"
        Set-Clipboard -Value $receipt
    }
}
```

P0 5/20 (25%), P0-B 0/4. Production source not started. No execution or additional expenditure by assistant; source self-test and actual stage A execution not yet observed. R0 additional cost target.
