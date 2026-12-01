# Migration handoff | 1 December 2026 | Workspace V2 and simplified S2

**Historical snapshot, superseded by the [split V2.1 handoff](MIGRATION_HANDOFF_2026-12-01_SPLIT_V21.md). Task02 consumed; do not run its commands.** The canonical repository is `Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch`, branch `main`. Pre-migration verified HEAD: `a1298907fd8c9907510e19865597af89f831d3a4`, tree `10e76ff16b8a72b1f0a074221f31624c31be1763`. Always resolve current HEAD before acting. Read [START_HERE](../../START_HERE.md), [AGENTS](../../AGENTS.md), [live state](../../CONTINUATION_STATE.json), [protocol](PROTOCOL.md), [cloud workflow](CLOUD_ENGINEERING_WORKFLOW.md), [scorecard](../PROJECT_STATUS_CURRENT.md), [workspace](WORKSPACE_V2.md), [current S2 adapter](WORKSPACE_S2_ADAPTER.md) and [active manifest](../../workspace/ACTIVE_TASK.json). Earlier [1 December handoff](MIGRATION_HANDOFF_2026-12-01.md) is historical, not current routing.

## Current scope and earned progress

- M0 feasibility/design authorised; P0 11/20 (55%). P0-A 5/5, P0-B 4/4, P0-C 1/5, P0-D 1/2, P0-E 0/4. Research 19/19; historical bounded packages 4/9. P1–P6 not started/unauthorised, no established denominators. G17/G18 full PASS 0. No production implementation or release certification.
- P0.11 remains PARTIAL: D-157 C4 synthetic S1 PASS, physical ordinary online S2 still unverified. No acceptance for workspace tooling or offline regression alone.
- Remaining P0 checks: P0.10 routing (terms/HGV/matrix hold), P0.11 S2, P0.12 native OR-Tools hold, P0.14 physical joint load, P0.16 fictional imagery, P0.17 rights inventory, P0.18 no-billing hosting or explicit local-only disposition, P0.19 local recovery/internet-off and P0.20 final decision packet.
- Strict R0; local-first core, approved online geography, offline geography deferred, no billing account/card/trial/overage, production/deployment/M1 not authorised. D-156 proportionate licensing; retain legitimate dependency/provider use, actual evidence and private-data protection.

## Workspace and operating decisions

D-159 Workspace V2 foundation verified by actual target diagnostic and isolated receipt publication: `987e994578bfac396588738aa281552d171c4ce2`. D-160: every owner-facing local command must support Administrator PowerShell. Do not ask for non-admin PowerShell. Owner additionally directed proportionate development security and minimum friction; prefer standard platform protections and avoid bespoke security mechanisms that block product progress. No blanket waiver of explicit safeguards. Keep maximum engineering autonomy, minimum owner involvement, controlled foreground execution, automatic sanitised receipt publication, preservation of work, British/South African English and no em dashes.

Prior direct D-158 handoff confirmed not run. First workspace S2 task `D158-S2-WORKSPACE-01` consumed with independently verified HELD receipt `2d6458db0105db5e7ce4a14a045a7eee4f1de91f`, error STANDARD_TOKEN_UNAVAILABLE, provider execution NOT_STARTED. [Actual owner receipt](D160_OWNER_TOKEN_HELD_RECEIPT.json). Restricted-token feasibility attempts created suitable token/child but DLL initialisation failed with 0xC0000142, reconciled and disarmed; see [first receipt](D160_RESTRICTED_TOKEN_OFFLINE_RECEIPT.json) and [C2 receipt](D160_RESTRICTED_TOKEN_C2_RECEIPT.json). Do not repeat native privilege experiments or historical task 01.

Current design: exact reviewed foreground Python loopback relay in Administrator PowerShell, existing everyday Chrome/Edge manually opens printed local address. No browser spawning, custom token creation, global proxy/profile changes, UAC modifications or installations. Ordinary browser use owner-attested, normal sandbox retained; no OS token or entire-browser network proof. Same-origin CSP, bounded official acquisition and provider relay, exact resource allowlist, fictional data, automatic schema-limited receipt retained.

## Verified latest offline operation

- Source `bb874b9ed92f31d9bdb18db7e9c2dcc984792dd5`, tree `d9882849413e07ebf753520794c0486455955c20`, runner blob `04fbfc342c16efc0d4a6336c9bca67bf0d14a4d9`. Seven adapter/proof pins in active manifest.
- Run 46661167020, job 142690787264, attempt 1, terminal SUCCESS; 267 source pins, Python/JS syntax, 14 workspace groups and 35 map/HTTP cases PASS. [Offline receipt](D158_S2_EXISTING_BROWSER_OFFLINE_RECEIPT.json). Activation `1f8326e162274b79c38a4b7b6d54d35e1bda7f7f`, QA branch `qa/p0-11-s2-existing-browser-20261201`, disarm `56d5f2c2234e93d3b4efe23406c48f3a42f5dfbb`. All reconciled; no active CI operation, no offline replay.
- Offline tests did not call the provider, acquire the package, launch an actual browser, or measure physical map performance. No new acceptance points.

## Next action: recover actual local evidence before issuing anything

Task `D158-S2-WORKSPACE-02` is READY; owner-local REQUESTED. S2 suspension lifted for this exact task. At pre-migration inspection the receipt ref returned 404 (not yet published); owner execution/outcome is **unknown**, not evidence of non-execution. Local checkout has not been newly inspected. Check the live isolated receipt ref `refs/heads/receipts/workspace/d158-s2-workspace-02` and path `workspace/receipts/D158-S2-WORKSPACE-02.json` first. If present, independently verify source parent, exact one-path diff, schema, manifest identity and actual proof; reconcile before any new action. Receipt manifest_head can be an earlier verified READY checkpoint with unchanged manifest/source, including `a1298907fd8c9907510e19865597af89f831d3a4` or the migration commit; check actual historical manifest at that head. If absent, establish whether owner ran the command, recover any local journal/receipt, and never replay an unknown or consumed operation. If owner confirms not run, use current handoff unchanged.

In existing LaPioché repository, **Administrator PowerShell**:

```powershell
py -3 scripts/repo_flow.py sync
if ($LASTEXITCODE -eq 0) {
    py -3 -B scripts/workspace.py run
}
```

Owner reads [provider terms](https://openfreemap.org/tos/) and [privacy policy](https://openfreemap.org/privacy/), types START, opens printed localhost URL in existing browser, clicks Start online and confirms visible geography/credit, completes 100 manual local interactions including keyboard Enter and map pointer, visits national/Cape Town/Durban and returns Gauteng, confirms each view, blocks provider and exercises local selection/filter, reconnects once, confirms map, finishes/saves evidence and closes only proof tab. One ordinary display session, max 10 min, 128 provider requests, 32 MiB aggregate/4 MiB per resource/20 s per request, no automated provider load, retries or sweep. No raw logs or credentials in chat/public repository. WORKSPACE_RECEIPT_PUBLISHED indicates publication only; actual map acceptance requires independent evidence review. If held or interrupted, preserve journal and reconcile, do not rerun.

## Migration rules

Live state governs. Do not launch new CI or repeat completed diagnostics merely because conversation changed. Continue within existing D-143 corrective authority for material corrections, preserving exact scope, original acceptance, R0, write-ahead/reconciliation/disarm. No new scope without approval. Use cloud-first engineering where meaningful, owner-local only where physically necessary. Verify and publish substantive checkpoints non-force. Do not assert that local work or unreturned receipts were backed up by a GitHub checkpoint.
