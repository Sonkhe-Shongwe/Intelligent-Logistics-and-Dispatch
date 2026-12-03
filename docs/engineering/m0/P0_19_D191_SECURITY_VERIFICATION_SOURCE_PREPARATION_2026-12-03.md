# P0.19 | D-191 quarantine security verification source preparation

3 December 2026. Basis main 2dde28749b1230e19aa15a6f056a8d4f8eab0989, tree 894915b7b37a3b25f52a3ec6d0c7f4e8b5d3f31b; D-190 consumed; no new local invocation or traffic. D-191 explicit approval recorded. P0.19 NOT_RUN; P0 18/20 = 90%, P0-E 2/4.

## Authorised scope

I approve preparation and one bounded P0.19 V01–V06 quarantine security verification operation under the existing verification plan, including official vulnerability metadata retrieval and normal certificate chain and revocation verification. Preserve strict R0, RemoteSigned, existing trust settings, all caps and security holds. No further package acquisition, installation, restore, build or host activation.

One private local review operation, not a build or installation. [Approved verification plan](P0_19_QUARANTINE_SECURITY_VERIFICATION_PLAN_2026-12-03.md) remains normative, including exact archive, network, scratch and time bounds. No new approval is required for corrective preparation within D-191. No owner action is issued by this checkpoint.

## Actual source preparation and checks

- Read actual main, prior acquisition marker/receipt, D-118 historical signature receipt, historical archive inspector and stage-B import inventory, and approved cloud workflow. Main tree has 470 entries and no .github/workflows files; no CI activation.
- 13/13 exact package identities, archive sizes, raw SHA512 and signed-content SHA512 pins cross-matched against actual D-118 receipt; total 31,104,361 bytes. Nine distinct build-document SHA256 pins from historical stage B; one known EF analyser exclusion; exact win-x64 native SQLite library SHA256 922ab7ff7e47ef2694ca5f62adbefcc44c637bf5d082488c286816ed5d06363f. Reuse historical certificate fingerprints only for these exact unchanged archive identities, not as claims about latest signer rotation.
- Draft source candidate covers V01 existing quarantine receipt/set/ACL/rehash, V02 bounded streamed archive inventory and historical import/native pin matching, V03 installed SDK paths/provenance checks, V04 isolated config and fixed signature command, V05 vulnerability-only service discovery/page bounds and exact stable-version range evaluation, and V06 evidence consolidation. The draft is deliberately disabled by an unconditional source-only throw. It must not be executed.
- 30 prepared range fixture cases (20 inclusion/exclusion, 10 rejection), not run. Manifest/range source and interactive draft are exact Git blobs below. No PowerShell parse, compile, test, Windows SDK invocation, local inspection, HTTP feed probe, signature check, installation, restore, build, package execution or host activation in this turn.
- Public method documentation reviewed: https://learn.microsoft.com/en-us/nuget/api/vulnerability-info (all 1–16 advertised pages additively); https://learn.microsoft.com/en-us/nuget/concepts/package-versioning (NuGet interval and version normalisation); https://learn.microsoft.com/en-us/dotnet/core/tools/dotnet-nuget-verify (.NET 10 signed content hash and isolated config). No advisory endpoint probed.

| Source artifact | Exact Git blob |
| --- | --- |
| [Frozen inputs and limits](../../../proofs/m0/p019-verification/D191_VERIFICATION_INPUTS.json) | 877937375d8ce281162cb9cf61780f682cf40498 |
| [Range source/fixtures, non-executable](../../../proofs/m0/p019-verification/D191_NUGET_RANGE_SOURCE_ONLY.txt) | 3b38f91c6ee5e13b39211abc4a0aaccaf1e0a501 |
| [Guard-disabled interactive draft](../../../proofs/m0/p019-verification/D191_VERIFY_INTERACTIVE_SOURCE_ONLY.txt) | 4af74c54928808e0ff8667a28fa5e7ecf81fb105 |
| [Prepared write-ahead](../../../proofs/m0/p019-verification/D191_VERIFICATION_WRITE_AHEAD.json) | separately verified upon publication |

## Material pre-issue holds

1. Windows PowerShell 5.1 and dotnet are not available in the current Linux execution environment; no PowerShell AST parse or runtime self-test has been performed.
2. Current synchronous Get-AuthenticodeSignature and filesystem/ACL calls are checked before/after but not under an interruptible hard session supervisor. Do not issue until the approved 1500-second total bound is enforced for the consequential tool/trust path; do not bypass revocation or add a policy exception.
3. V03 draft lacks explicit PE x64 machine verification for dotnet host, hostfxr, hostpolicy and coreclr. Protected ancestry and signer metadata are not the same as verified executable architecture or complete SDK provenance. Complete guard review before invocation.
4. V05 draft uses a purpose-built stable-pin NuGet interval evaluator; 30 fixture cases are prepared, not executed. Independently validate exact stable-version semantics including normalisation, prerelease, malformed and unsupported ranges. PowerShell ConvertFrom-Json duplicate-key behaviour and full page/schema/freshness handling need fail-closed review; do not claim complete advisory coverage.
5. V04 tool output and V05 network data are bounded in draft; temporary disk usage is checked after tool calls, not continuously, and normal OS chain traffic is not counted by application GET limits. Complete per-process storage/deadline controls and explicit limitation handling before issue.
6. Receipt currently records all entry hashes and retained text but needs final notice/licence/native exclusion disposition review; no blanket dependency admission. Material warnings and advisory matches must remain held/reviewed.

These are source-review findings, not observed owner-machine failures. A source-only preparation checkpoint does not consume the approved operation. No command or unguarded download supplied. Continue exact guard/compatibility preparation autonomously within D-191; choose a simpler complete reviewed path if possible without expanding permission or executing acquired code. If a strict bound cannot be met, report that concrete limitation before a command rather than silently relax it.

After source review, prepare exact non-replayable activation, publish write-ahead, independently verify source and handoff, then issue one Administrator Windows PowerShell-compatible local operation. Reconcile actual result before any TLS, Python/privilege, locked restore/build or R01–09 physical proof. Preserve private D-190 quarantine and all P0.17/rights holds. No M1, release or deployment clearance. R0 additional expenditure.
