# Local-to-GitHub workflow | v1 (retained)

**Historical guarded Git helper reference.** The owner already has one working checkout. For routine development follow [canonical local development](LOCAL_DEVELOPMENT.md) and D238/D239/D240; do not use clone/setup or obsolete CI/Workspace directions below as live instructions.

D-159: [Workspace V2](WORKSPACE_V2.md) adds the bounded foreground task/receipt lane. V1 status/check/sync/push remains the normal guarded code workflow; no background push or automatic merge.

D-155 [current delivery](../specification/GEOSPATIAL_AND_R0_DIRECTIVE.md): local core with internet-enabled geography, no new billing path, actual local recovery and physical performance remain required; complete offline geography deferred. Git/device workflow unchanged.

Owner requested a local-to-GitHub repository flow and automation. Use the existing repository, not a new remote. GitHub remains authoritative for shared checkpoints; local checkout is the working copy. R0 additional subscription target. GitHub Desktop optional visual client; Git CLI and Python 3.9+ standard library required for the helper (no pip dependencies). Verify actual Windows tools before installing anything. No automatic background pushes, no scheduled work, no CI workflow enabled, no deployment. Historical local-first execution preference is superseded by D-106/107; [cloud-first policy](CLOUD_ENGINEERING_WORKFLOW.md) controls current routing. This document remains the safe local fallback and device-specific execution protocol.

## 1. First clone on Windows

Use GitHub Desktop File > Clone repository > URL, paste https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch.git, choose an unused local path such as C:\Projects\LaPioche, then clone. Or in PowerShell with Git already installed:

    git clone https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch.git C:\Projects\LaPioche
    Set-Location C:\Projects\LaPioche
    git status --short --branch
    git rev-parse HEAD
    py -3 --version
    py -3 scripts/repo_flow.py check

Do not clone into an existing populated folder, initialise a second repository, overwrite owner work or share credentials. If py is unavailable, use python with a verified compatible version. Do not change execution policy or install tools automatically. If clone fails, stop and inspect actual path/credentials locally.

## 2. Daily workflow

| Operation | Command | Behaviour |
| --- | --- | --- |
| Inspect | py -3 scripts/repo_flow.py status | Local branch and HEAD only, no fetch |
| Synchronise | py -3 scripts/repo_flow.py sync | Requires clean main, correct origin; fetch and fast-forward only; stops on dirty/ahead/diverged state |
| Validate | py -3 scripts/repo_flow.py check | Checks Git index (not unstaged edits); review and stage intended files first |
| Commit | git commit -m "Describe reviewed change" | Explicit user action only |
| Publish | py -3 scripts/repo_flow.py push | Requires clean main and remote ancestor, validates HEAD, non-force push and verifies remote SHA |

Before editing, sync and read START_HERE, live state and scoped references. Review git diff and git status. Stage specific reviewed files using git add <file> or GitHub Desktop selected files, not blindly git add .; run check, review git diff --cached, commit, push. For state checkpoints set checkpoint.parent_sha to pre-commit HEAD; authority, task status and evidence remain accurate. A pure helper status run requires no checkpoint. Commit identity and GitHub credentials managed by Git/credential manager or GitHub Desktop, never stored in repo or supplied to assistant. Avoid overlapping direct GitHub edits from chat and local edits; sync before each unit. If remote moves, preserve local commits, inspect diff and resolve deliberately; never reset --hard, force push or auto-stash. Unknown push outcome: inspect actual remote SHA, do not retry blindly. Do not bypass a pending operation via helper; reconcile under protocol first.

## 3. Automation boundaries and verification

[scripts/repo_flow.py](../../scripts/repo_flow.py) provides structural checks of tracked Markdown relative file targets (not fragments/external URLs), JSON parsing, state references/counts, pending operation and staged parent, requirement IDs/acceptance/tier/scope, sequential register IDs and sensitive filename guards. It is not a complete secret scanner, does not inspect commit history for sensitive content, and cannot authorise phase changes or prove product/security behaviour. Review every staged file, including hidden credentials in otherwise permitted files. .gitignore only prevents ordinary accidental staging; already tracked data still needs explicit remediation. No remote CI, hook auto-installation, cloud resources or dependency installation. GitHub Desktop optional UI may bypass checks; run the helper before publishing. Owner Windows checkout and fast-forward sync subsequently verified; actual local push remains untested (see dated receipts below). 

## 4. Initial helper evidence

Exact helper Git blob da8dfb5a5bb50a13ed95e5994273f37c2ed7b4cc, SHA256 05c0de8d883b209b36fe36e1388f9be9915382e7117212b362e8c1a5d03078e9. Executed Python 3.13.5, Git 2.47.3 in disposable Linux Git fixture; Python compile succeeded; clean index and HEAD validation passed; broken link, dirty working tree, sensitive .env filename, pending UNKNOWN operation and wrong remote rejected. All fixture-only; actual full repository checkout and Windows execution not tested. Direct sandbox git ls-remote failed DNS, GitHub connector used for publication. No real push attempted by helper, no local owner access. No cost incurred. 

Historical initial next step: clone, status/check and target inventory. Subsequently completed at the owner-reported scope; use [live state](../../CONTINUATION_STATE.json) for the current next action. M0 still active, M1 not authorised. 

## Owner checkout verification

Owner reported clean main at 915c287c355e70b04c77b54fe3125a34c6535185 and successful structural check of 59 tracked files, 488 links and 106 requirements on Windows/Python 3.12.3. See [target inventory receipt](../engineering/m0/M0_TARGET_INVENTORY_RECEIPT.md). At that earlier checkpoint sync/push remained untested; later sync evidence follows. Sync before further work after remote checkpoints.

Owner subsequently reported successful Windows helper sync to 9a4e1b229ff15921073fa8ad11e8a167ba1e9d37, 62 files, 508 links, 106 requirements and matching independently verified remote HEAD. [Receipt](../engineering/m0/M0_TARGET_INVENTORY_RECEIPT.md). P0.03 passed; actual local push remains untested, and new documentation checkpoints require normal sync before editing.

## Migration recovery for owner-local evidence

Before another sync or run, recover any existing receipt for a previously issued command; the last observed local HEAD may differ from live main. See [dated migration handoff](MIGRATION_HANDOFF_2026-11-28.md) and [live state](../../CONTINUATION_STATE.json). Do not infer the owner's local execution from GitHub publication. Use normal non-admin PowerShell, preserve local work and do not rerun a successful or unresolved probe. Last submitted sync evidence at this audit is 56b905fd5f9d5dc242265f2a484271f4cdfb62d4 (83 files, 589 links, 106 requirements), [P0-B metadata receipt](../engineering/m0/P0_B_PROVIDER_METADATA_RECEIPT.json). No local sync to a newer revision or local push is asserted.

Latest owner sync evidence supersedes the dated migration observation: 8980caed78158b04f8b192cb7722626402e7fd15, 88 tracked files, 628 internal links, 106 requirements, structural PASS. [Static archive receipt reconciliation](../engineering/m0/P0_B_ARCHIVE_INSPECTION_REPORT.md). No local push or subsequent sync asserted. Use normal PowerShell.
