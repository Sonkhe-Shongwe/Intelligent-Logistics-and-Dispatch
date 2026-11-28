# P0-B B1 | Approved restore-only proof handoff

28 November 2026. Owner instruction: "Owner explicitly approves bounded R0 isolated NuGet restore-only dependency resolution and auditing for both candidate providers, and accepts the reviewed MIT licence terms for the four direct Microsoft packages. Preserve all other approval boundaries." Applies to this bounded proof only. Four accepted direct MIT packages: Microsoft.EntityFrameworkCore, Microsoft.EntityFrameworkCore.Relational, Microsoft.EntityFrameworkCore.Sqlite.Core and Microsoft.AspNetCore.Identity.EntityFrameworkCore, all 10.0.15. Other package terms/redistribution and new transitive terms remain for review before subsequent use. No production or database runtime authority.

## Scope and controls

[Static receipt reconciliation](P0_B_ARCHIVE_INSPECTION_REPORT.md) is complete. [Frozen pins](../../../proofs/m0/database_candidate_pins.json) and [archive inspector](../../../proofs/m0/database_archive_probe.py) are reused without changes. [Restore probe](../../../proofs/m0/database_restore_probe.py) generates two isolated disposable SDK projects, sequential PostgreSQL then SQLite, net10.0/win-x64 framework-dependent plus ASP.NET Core framework reference. Direct PackageReference versions are exact closed ranges; graph resolution may select new transitive packages only inside this proof. Each profile receives fresh isolated package, HTTP, plugin, scratch and CLI/user-home directories; explicit NuGet config clears package/fallback/audit sources and permits official NuGet.org only. Signature validation required with the three documented NuGet repository SHA256 fingerprints (including the observed direct receipt certificate); no untrusted-root allowance or global trust/config modification. No owner credentials passed intentionally; subprocess uses a small Windows environment allowlist. Package source mapping explicit. NuGetAudit all, low and higher, warnings as errors, no ignore failed sources. No separate restore after package import, no build, run, test, publish or database commands. Fresh projects outside repository and directory/project extension imports disabled. The installed SDK/MSBuild still runs and extracts packages; this is not a hardened OS sandbox or zero code execution of tooling. No unreviewed package build target deliberately invoked. Standard non-elevated terminal preferred; see subsequent owner-approved privilege exception below.

Restore creates packages.lock.json and project.assets.json. Receipt includes full lock data, target package identities, raw archive and lock/cache hashes, source, per-package verifier output, nuspec licence/acceptance/notice/native/build-asset inventory using the existing bounded static inspector. Direct raw hashes must match frozen catalog pins; content hashes remain separately recorded. Strict graph/asset/cache equality and win-x64 target, exact direct graph; mismatch is a hold not automatic repair. Any warning/error, signature/source/hash issue, timeout or unexpected layout stops with partial evidence. No assertion of vulnerability absence beyond returned audit result, no licence acceptance of new transitive terms, no build or native runtime test. No package binaries are published. Review actual graph and build assets before later execution. Lockfiles are initial resolution, not yet locked-mode replay.

Limits: 600 seconds per profile, restore command 300 seconds, per-verifier 90 seconds, at most 80 resolved packages, monitored temporary size 512 MiB and observed nupkg files 128 MiB per profile; minimum 2 GiB free. Polls every 0.5 seconds, stops owned process tree on limit/timeout and checks again after command. These are observed soft storage/time limits, not hard filesystem/network quotas: transfers, retries, metadata, revocation and transient files may exceed observed archive bytes. NuGet.org and certificate checks can make network requests; no metered-cost guarantee. Owner should use existing unmetered/budgeted data or stop before running if unacceptable. Cleanup of each owned temporary directory reported; no automatic retry. If cleanup or stop fails, preserve receipt and reconcile. No actual Windows restore run or full target test yet.

Official references reviewed 28 November 2026: [dotnet restore](https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-restore), [NuGet audit](https://learn.microsoft.com/en-us/nuget/concepts/auditing-packages), [configuration and signer example](https://learn.microsoft.com/en-us/nuget/reference/nuget-config-file), [PackageReference](https://learn.microsoft.com/en-us/nuget/consume-packages/package-references-in-project-files), [MSBuild directory imports](https://learn.microsoft.com/en-us/visualstudio/msbuild/customize-by-directory). Repository fingerprint list follows documented example, not a guarantee all older package signatures are acceptable; failure remains a hold.

## Owner-local execution

The reviewed probe is prepared at this checkpoint; run once only after clean sync and source self-test, PowerShell in existing clone (see subsequent owner-approved privilege exception). Source self-test checks XML configuration and exact profiles offline, not runtime restore or full security. No restore was executed by assistant. On interruption recover existing receipt before sync/retry; if unsure list matching TEMP files first. Preserve original JSON and terminal output, inspect for private paths or credentials before sharing. Expected successful restore-only result REVIEW_REQUIRED / outer exit 0, two profiles REVIEW_REQUIRED with cleanup true. It earns zero P0 acceptance points. Any other outcome stop and return existing partial output; no retry.

```powershell
py -3 scripts/repo_flow.py sync
if ($LASTEXITCODE -eq 0) {
    git rev-parse HEAD
    py -3 -B proofs/m0/database_restore_probe.py --self-test
    if ($LASTEXITCODE -eq 0) {
        $receipt = Join-Path $env:TEMP ("LaPioche-Restore-" + [guid]::NewGuid().ToString() + ".json")
        py -3 -B proofs/m0/database_restore_probe.py | Set-Content -Path $receipt -Encoding UTF8
        $code = $LASTEXITCODE
        Write-Host "Exit code: $code"
        Write-Host "Receipt: $receipt"
        Set-Clipboard -Value $receipt
    }
}
```

No rerun of completed metadata or direct archive probe. P0 5/20, P0-B 0/4, R0 additional spend target. Owner-local execution is REQUESTED, outcome unconfirmed. Global operation NONE per protocol for normal owner-executed disposable proofs; no automatic retries. On receipt verify exact tested revision, source/inspector/pins SHA256 including CRLF, actual lock and audit evidence, package terms, signature and source records; preserve partial failures. Stop before build, actual provider execution, PostgreSQL native archive acquisition, service installation, deployment, M1.

## Failed precondition and controlled recovery, 28 November 2026

[Owner-uploaded failure receipt](P0_B_RESTORE_ADMIN_GUARD_FAILURE_RECEIPT.json) reconciled. FAIL, error "Use normal non-administrator Windows PowerShell", profiles empty, 0.004526 s elapsed. All three CRLF SHA256 values match pinned GitHub source, pins and inspector. Exact owner-local HEAD and outer exit not supplied; expected script exit 1, not independently observed. The source guard precedes SDK lookup, profile directory creation and restore; no provider acquisition, audit, lockfile, or runtime attempted. No acceptance delta. The previous run is resolved, not an unknown operation. No need to change or bypass safeguard. Approval remains applicable for one properly non-elevated run. Keep failed receipt; use new GUID for next receipt. Open PowerShell through Start without Run as administrator, or from normal Explorer; confirm role false before sync. If elevated again, stop, do not disable UAC or change policies.

```powershell
$isAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
Write-Host "Administrator: $isAdmin"
if (-not $isAdmin) {
    py -3 scripts/repo_flow.py sync
    if ($LASTEXITCODE -eq 0) {
        git rev-parse HEAD
        py -3 -B proofs/m0/database_restore_probe.py --self-test
        if ($LASTEXITCODE -eq 0) {
            $receipt = Join-Path $env:TEMP ("LaPioche-Restore-" + [guid]::NewGuid().ToString() + ".json")
            py -3 -B proofs/m0/database_restore_probe.py | Set-Content -Path $receipt -Encoding UTF8
            $code = $LASTEXITCODE
            Write-Host "Exit code: $code"
            Write-Host "Receipt: $receipt"
            Set-Clipboard -Value $receipt
        }
    }
} else {
    Write-Host "STOP: open non-administrator PowerShell."
}
```

No repeat of completed metadata or direct archive probe. Return full new JSON and terminal evidence; no automatic retry for new failure. Restore source and input blobs unchanged. P0 25%, P0-B 0%, R0 additional spend target.

## Current handoff: approved privilege warning exception, 28 November 2026

Owner explicitly approves changing the administrator restriction to a recorded warning for the bounded P0-B restore-only proof; preserve all other safeguards and proceed. Owner screenshots show elevated status persists when opening PowerShell normally; subsequent pre-check stopped before sync or probe execution. Prior failed receipt and recovery instructions above are historical and retained. The previous administrator restriction is superseded only for this bounded restore-only probe. No UAC, trust-store, execution-policy or machine settings changes approved. Windows platform remains mandatory. Script records administrator boolean and warning in receipt and prints warning to stderr; it does not request elevation. Running restore under elevation increases the potential impact of compromised tooling or dependencies; owner accepts this narrow operational adjustment, not a general privilege exception for later runtime proofs. All other source lines, direct pins, signer/audit restrictions, isolated caches, time/storage thresholds, failure/cleanup and no-build boundaries preserved. Source diff checked against previous source; no Windows execution or offline self-test by assistant observed. 

Run once in existing repository PowerShell (previous administrator pre-check no longer applicable). Use the following current command, not the historical recovery block. New receipt GUID; preserve previous failed receipt. Stop on any new failure and return actual output. If result unknown, recover receipt before retrying.

```powershell
py -3 scripts/repo_flow.py sync
if ($LASTEXITCODE -eq 0) {
    git rev-parse HEAD
    py -3 -B proofs/m0/database_restore_probe.py --self-test
    if ($LASTEXITCODE -eq 0) {
        $receipt = Join-Path $env:TEMP ("LaPioche-Restore-" + [guid]::NewGuid().ToString() + ".json")
        py -3 -B proofs/m0/database_restore_probe.py | Set-Content -Path $receipt -Encoding UTF8
        $code = $LASTEXITCODE
        Write-Host "Exit code: $code"
        Write-Host "Receipt: $receipt"
        Set-Clipboard -Value $receipt
    }
}
```

Expected REVIEW_REQUIRED, outer exit 0, two profiles REVIEW_REQUIRED and temporary cleanup true; administrator warning by itself is not a failure. No provider restore has yet been observed; no new acceptance points. P0 5/20, P0-B 0/4, R0 target. No build or native database execution.

## Current recovery after PostgreSQL partial success

[Partial receipt reconciliation](P0_B_POSTGRESQL_RESTORE_PARTIAL_REPORT.md) supersedes the previous both-profile restore handoff. PostgreSQL restore/audit succeeded; subsequent assistant hash check failed. Retain observed lock, recover only three unresolved transitive static inspections, reuse four matching prior direct static results, then first SQLite restore. No repeat of PostgreSQL restore. Updated probe executes this recovery automatically using the same latest sync/self-test/receipt command above. Expected two REVIEW_REQUIRED profiles, first mode RECOVER_STATIC_ONLY_NO_RESTORE, second FRESH_RESTORE. If receipt already exists recover before rerun; if any new failure stop. Do not execute historical variants. No authority or acceptance delta.

## Current recovery: both restores succeeded

[Combined reconciliation](P0_B_PROVIDER_RESTORE_RECONCILIATION.md) supersedes all earlier command blocks. Do not rerun either restore. [SQLite static recovery probe](../../../proofs/m0/database_sqlite_recovery_probe.py) acquires only the five missing selected dependencies. Prior PostgreSQL and eight reusable SQLite inspection slices retained; extra unselected 2.1.13 accounted for separately. Run once, same approved Windows environment, with the current command below; preserve all earlier receipts. Expected self-test selected 13/reuse 8/missing 5/unselected 1/restore_commands 0, then REVIEW_REQUIRED and exit 0, cleanup true; five new verifier passes. No new acceptance credit. Stop on failure; no blind retry.

```powershell
py -3 scripts/repo_flow.py sync
if ($LASTEXITCODE -eq 0) {
    git rev-parse HEAD
    py -3 -B proofs/m0/database_sqlite_recovery_probe.py --self-test
    if ($LASTEXITCODE -eq 0) {
        $receipt = Join-Path $env:TEMP ("LaPioche-Sqlite-Recovery-" + [guid]::NewGuid().ToString() + ".json")
        py -3 -B proofs/m0/database_sqlite_recovery_probe.py | Set-Content -Path $receipt -Encoding UTF8
        $code = $LASTEXITCODE
        Write-Host "Exit code: $code"
        Write-Host "Receipt: $receipt"
        Set-Clipboard -Value $receipt
    }
}
```

Original restore source unchanged. Source review only; new Python self-test and Windows recovery not yet executed by assistant. R0 additional-cost target, no application build, provider runtime or PostgreSQL engine acquisition.

## Final static recovery disposition

[Combined reconciliation](P0_B_PROVIDER_RESTORE_RECONCILIATION.md) records successful owner SQLite recovery: five new inspections, eight reused, 13/13; PostgreSQL 7/7 retained. All earlier run commands historical; no repeat. Await owner licence disposition and next bounded proof authority. No acceptance delta.
