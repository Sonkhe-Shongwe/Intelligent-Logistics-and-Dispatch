# Workspace V2 | D-159

**Historical foundation and evidence.** Current operation: [V2.1 implementation](WORKSPACE_V21_IMPLEMENTATION.md), [D-161 split method](WORKSPACE_V21_S2_AUTOMATION_REFINEMENT.md) and live state. Historical commands are not current instructions.

**Offline regression and actual owner-local diagnostic/publication PASS. Diagnostic manifest RECONCILED; S2 suspended pending prior outcome recovery and adapter verification.** D-159: Owner approves Local-to-GitHub Workspace V2 upgrade, maximum engineering autonomy, minimum owner involvement, controlled automated execution and receipt publication, strict R0 and preservation of existing work. Suspend D-158 S2 until workspace upgrade verified; recover any previously executed receipt without replay. Authorises bounded engineering infrastructure, exact fixed-adapter task manifests, foreground local diagnostic pilot and schema-limited receipt-only publication to an isolated branch using existing Git authentication; offline standard public Windows x64 CI regression with disposable local bare Git remotes and no external package/provider traffic. No background agent, self-hosted runner, arbitrary remote command execution, auto-stage/push of owner work, force, automatic merge, new credentials/accounts/installation, paid service, S2 execution, product implementation, deployment or M1. Subsequent task adapters require exact separately applicable task authority and reviewed source.

## Workflow

ChatGPT prepares exact source and manifest on GitHub. Standard public hosted Windows CI validates offline fixtures. The owner uses the existing clean `main` checkout, normal V1 sync and one foreground `py -3 -B scripts/workspace.py run`. V2 fetches live main, validates READY state, fixed task ID/adapter, source ancestry/tree, exact runner blob (LF or exact CRLF conversion), and no workflows in receipt base. It does not execute a shell command supplied by a manifest. Initial adapter only reads safe Windows/x64 Python and Git version, presence of Node/.NET, and clean main; no paths, user identity, raw output, env, secrets, real data, packages or provider calls. GitHub only. Publication uses existing Git credentials; never ask owner for token. If authentication is unavailable, stop and preserve local journal.

A unique ignored `.runtime/workspace/D159-LOCAL-DIAGNOSTIC-01` journal records start before diagnostic; receipt and commit written exclusively, publication lock retained on unknown outcome. A second run checks remote receipt first and never reruns a consumed task. Unknown local outcome stops. No scheduled/background processes. No change to main worktree/index/branch: Git receipt object/commit created with temporary index, synthetic public commit identity, one exact JSON path added to immutable source parent, non-force push to `refs/heads/receipts/workspace/d159-local-diagnostic-01`, verify remote SHA and actual receipt content. No automatic merge or acceptance. Existing local hooks/unsafe config stop instead of bypass. Git object/ref metadata and ignored journal are intentional local changes. Owner can use status to inspect live readiness. Only approved fixed diagnostic schema can be published, not arbitrary files or raw test logs. Public receipt can be reviewed by connector; owner should not upload raw logs. At the original preparation checkpoint, local authentication/push were unverified; subsequent diagnostic and S2 receipts verify scoped publication. This is not a full remote execution agent or S2 adapter; subsequent adapter work requires reviewed scope.

## Evidence and gates

Source 5caaa3755b1fdc672ddd8562e219852f14b3eac8, tree 9a25aee80814731f709e7b3652f7f68026351ad3, runner blob eb67aa6885dec826a6d71c2dff055755256558b1, tests blob 7201af66cfa33b153dba1d80fa9f190e7f8ebf78. [Runner](../../scripts/workspace.py), [tests](../../scripts/test_workspace.py), [manifest](../../workspace/ACTIVE_TASK.json). Seven unittest groups cover fixed manifest/receipt schemas, duplicate/oversize JSON, exclusive journal files, isolated Git receipt push/conflict and dirty-work preservation, live task fetch and idempotent publication with large state/CRLF and suspension, workflow hold. Actual offline CI passed, see receipt below. Standard public GitHub Windows runner [billing](https://docs.github.com/en/actions/concepts/billing-and-usage) and [runner reference](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) checked 1 December 2026; public metadata verified; logs only, no artifacts/caches, no new packages. No S2 traffic.

After terminal offline PASS and disarm, set manifest/state READY and hand off exact one-time local command. Verify real receipt branch, exact parent and one-path diff, schema/values, task identity/manifest head and source before marking local pilot verified. If prior S2 receipt already exists, preserve it and report; do not re-run S2. P0 score unchanged 55%, no new acceptance. V1 fallback retained.

## Actual offline result and one-time owner command

[Offline receipt](D159_WORKSPACE_OFFLINE_RECEIPT.json), run46647030976/job142640884288 first attempt success, 245 pins, AST and seven unittest groups PASS in 5.482s. Disarmed da1c51664ae244ccba2d5b375190e36e13cb9222. Real GitHub owner credentials/push not yet verified; tests used temporary local bare remotes. No S2 or acceptance points.

In the existing clean main checkout (not the temporary S2 folder), open normal PowerShell:

```powershell
py -3 scripts/repo_flow.py sync
if ($LASTEXITCODE -eq 0) { py -3 -B scripts/workspace.py run }
```

Expected `WORKSPACE_RECEIPT_PUBLISHED <commit>` or verified `WORKSPACE_ALREADY_PUBLISHED`. Then tell ChatGPT `next` so it can read the receipt branch directly. Do not send tokens, raw logs or personal paths. If `WORKSPACE_STOP` or sync failure, preserve state and report the short code; no forced sync, deleting journal or rerun. If D-158 S2 already ran, preserve its existing receipt and report before resumption; do not run S2 now.

## Actual owner-local verification

Owner-reported terminal screenshot: sync to 960cd1557fa0ca4d9f0c10cff7b7fd55fb9e16e2, 248 tracked files, 1493 internal links, 106 requirements, structural PASS. Independently retrieved [actual receipt](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/commit/987e994578bfac396588738aa281552d171c4ce2) from receipt branch. Verified exact source parent, one added JSON path, blob f15d98700829eaf80c2d8eac61c04adf8a8a4857, source/tree/runner/manifest identity and schema; Windows x64 Python 3.12.3, Git 2.55.0, Node and .NET present, clean main at start, diagnostic did not execute S2 or collect private data. Actual receipt-only GitHub publication PASS. No main mutation by local receipt commit. Diagnostic task consumed; do not repeat. The prior D-158 owner-local S2 handoff is still unknown, not disproven by the diagnostic's S2 flag. Reconcile with owner first, then verify a scoped S2 adapter before resumption. No P0 points, no background execution. Administrator PowerShell required for all owner-facing commands.

The owner subsequently confirmed the direct S2 command was not executed. [S2 workspace adapter](WORKSPACE_S2_ADAPTER.md) is the next fixed adapter; original diagnostic remains verified and consumed. No arbitrary task execution, no provider calls during offline regression, S2 remains suspended until gate review.

S2 adapter offline gate subsequently PASS; [current S2 owner-local instructions](WORKSPACE_S2_ADAPTER.md). Foundation pilot remains verified and consumed. Original D-158 direct command retired; only the new fixed workspace task is READY within original limits. No production or automatic provider execution.

## D-160 | Owner shell correction

D-160: All owner-facing local commands must be compatible with Administrator PowerShell; owner states normal PowerShell cannot be used. Do not request non-admin PowerShell. This is a shell/interface requirement, not authority to run untrusted code or a browser elevated. Where lower privilege is required, the reviewed workspace must launch the fixed child using an existing same-user, same-session, non-elevated medium-integrity token, verify actual token before resume and fail closed if unavailable. No UAC changes, new accounts/credentials, installation, persistent scheduled tasks, arbitrary commands, or elevated fallback. Strict R0 and D-158/D-159 boundaries retained.

The owner successfully synced to 67e4e7f89e3fba2717e04d257537a7b4c4d850ca; the `NONADMIN_REQUIRED` guard stopped before local journal creation, no S2 receipt branch exists. The same task is suspended pending offline correction verification. Exact native helper `scripts/workspace_privilege.py` selects a matching desktop or linked token, verifies same SID/session, non-elevation and medium integrity, creates a fresh console with the fixed Python proof, checks child token and dedicated kill-on-close job membership before resume, and waits for the child. No administrative browser fallback; if no suitable token or permissions are available, publish held evidence. Native API contract and regression tests do not prove actual device token availability. Microsoft references: [CreateProcessWithTokenW](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-createprocesswithtokenw), [UAC token model](https://learn.microsoft.com/en-us/windows/security/application-security/application-control/user-account-control/how-it-works). Source 9c911138cc0d71e9fa003dc47211203091b8b908, offline activation 86782a46f6cdf91551748901aeea14c580941049. No local rerun until manifest READY.

D-160 C2 offline PASS and owner-local admin-host task READY; see [current handoff](WORKSPACE_S2_ADAPTER.md#d-160-c2-verified-correction-and-active-owner-handoff). All future owner-facing commands must support Administrator PowerShell; least privilege remains an internal execution concern.

Current S2 replacement uses the existing owner-operated browser; see [adapter](WORKSPACE_S2_ADAPTER.md). No custom Windows token launch; keep Administrator PowerShell. The old receipt is consumed, new task is PREPARED pending offline regression. No new P0 points.

Existing-browser S2 replacement offline PASS; [current handoff](WORKSPACE_S2_ADAPTER.md#current-handoff-existing-browser-s2-ready). New task02 READY; old task01 consumed, Administrator PowerShell only, manual local URL in existing browser; automatic receipt publication retained.

## Automation research (1 December 2026)

[Workspace V3 research and incremental V2.1 proposal](WORKSPACE_V3_RESEARCH_PROPOSAL.md): proposal only. Preserve verified V2 foundation, reduce per-task source churn, prefer cloud-hosted routine tests and one foreground local invocation, retain all task authority and manual provider consent. No implementation, new task, settings change or acceptance.

[Workspace V2.1 stage 1 implementation](WORKSPACE_V21_IMPLEMENTATION.md): approved incremental candidate; diagnostic-only reusable task identities, new offline fixture tests pending. S2 remains suspended.

V2.1 Stage 1 offline PASS, see [implementation and evidence](WORKSPACE_V21_IMPLEMENTATION.md#stage-1-offline-verification). Benign physical pilot pending; S2 adapter not migrated. No new task enabled.
