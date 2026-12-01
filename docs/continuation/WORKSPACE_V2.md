# Workspace V2 | D-159

**Offline regression PASS; fixed local diagnostic READY. S2 suspended.** D-159: Owner approves Local-to-GitHub Workspace V2 upgrade, maximum engineering autonomy, minimum owner involvement, controlled automated execution and receipt publication, strict R0 and preservation of existing work. Suspend D-158 S2 until workspace upgrade verified; recover any previously executed receipt without replay. Authorises bounded engineering infrastructure, exact fixed-adapter task manifests, foreground local diagnostic pilot and schema-limited receipt-only publication to an isolated branch using existing Git authentication; offline standard public Windows x64 CI regression with disposable local bare Git remotes and no external package/provider traffic. No background agent, self-hosted runner, arbitrary remote command execution, auto-stage/push of owner work, force, automatic merge, new credentials/accounts/installation, paid service, S2 execution, product implementation, deployment or M1. Subsequent task adapters require exact separately applicable task authority and reviewed source.

## Workflow

ChatGPT prepares exact source and manifest on GitHub. Standard public hosted Windows CI validates offline fixtures. The owner uses the existing clean `main` checkout, normal V1 sync and one foreground `py -3 -B scripts/workspace.py run`. V2 fetches live main, validates READY state, fixed task ID/adapter, source ancestry/tree, exact runner blob (LF or exact CRLF conversion), and no workflows in receipt base. It does not execute a shell command supplied by a manifest. Initial adapter only reads safe Windows/x64 Python and Git version, presence of Node/.NET, and clean main; no paths, user identity, raw output, env, secrets, real data, packages or provider calls. GitHub only. Publication uses existing Git credentials; never ask owner for token. If authentication is unavailable, stop and preserve local journal.

A unique ignored `.runtime/workspace/D159-LOCAL-DIAGNOSTIC-01` journal records start before diagnostic; receipt and commit written exclusively, publication lock retained on unknown outcome. A second run checks remote receipt first and never reruns a consumed task. Unknown local outcome stops. No scheduled/background processes. No change to main worktree/index/branch: Git receipt object/commit created with temporary index, synthetic public commit identity, one exact JSON path added to immutable source parent, non-force push to `refs/heads/receipts/workspace/d159-local-diagnostic-01`, verify remote SHA and actual receipt content. No automatic merge or acceptance. Existing local hooks/unsafe config stop instead of bypass. Git object/ref metadata and ignored journal are intentional local changes. Owner can use status to inspect live readiness. Only approved fixed diagnostic schema can be published, not arbitrary files or raw test logs. Public receipt can be reviewed by connector; owner should not upload raw logs. Actual local GitHub authentication and push remain unverified. This is not a full remote execution agent or S2 adapter; subsequent adapter work requires reviewed scope.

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
