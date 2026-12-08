# M0 | Target Windows inventory and local checkout receipt

28 November 2026. Evidence: owner supplied PowerShell screenshot of local Git status, HEAD, Python version and successful structural validator output, then pasted JSON output from the read-only inventory script. This is owner-reported observed output, not direct assistant access to the computer. No private account name, personal local path, serial or credentials retained. Baseline GitHub main 915c287c355e70b04c77b54fe3125a34c6535185 independently resolved through connector; local screenshot HEAD equals that SHA. No actual local push or fetch test yet.

## Local repository

- Clean main tracking origin/main according to git status --short --branch screenshot; exact local HEAD 915c287c355e70b04c77b54fe3125a34c6535185.
- Python 3.12.3; helper check printed PASS, 59 tracked files, 488 internal file links and 106 requirements. Index snapshot structural checks only, not runtime/security/external URLs or fragments.
- Successful check also implies helper origin URL guard passed. Remote freshness at screenshot is inferred from independently confirmed GitHub SHA, not an actual helper sync execution. Next sync required after this checkpoint.

## Target hardware and tools

| Item | Owner-reported inventory |
| --- | --- |
| OS | Windows 11 Pro 64-bit, build 26300 |
| CPU | Intel Core i5-1135G7, 4 cores / 8 logical processors |
| Usable RAM | 7.8 GiB; available 1.07 GiB at one observation |
| Graphics | Intel Iris Xe integrated graphics, 1920x1080 |
| Storage | 141.26 GiB free on system drive |
| Git | 2.55.0 |
| Python | 3.12.3 (separate screenshot) |
| Node | 24.22.0 |
| npm | 11.19.1 |
| dotnet | executable available, list-SDK command exit 0 but no version tokens |
| psql, docker, Code | not found by inventory executable lookup; not proof of absence from entire machine |

InventoryIssues empty. Target inventory collected, not hardware performance gate G17-09 PASS. Current available RAM is close to proposed 1 GiB workload headroom even before app/router/database tests; no sustained measurement. Free disk permits initial regional experiments, national graph size/build footprint still unproven. Recommend native Windows first; avoid Docker and unnecessary service processes, one heavy job at a time, use small fixtures and measure actual memory/latency before increasing workload. PostgreSQL renewed candidate retained, compare against patched SQLite; no final engine selection, purchase or upgrade recommendation. Intel integrated graphics suitability for MapLibre is provisional, actual rendering required.

## Next toolchain diagnostic

Use existing Git/Python/Node/npm. Read-only dotnet --list-sdks and --list-runtimes, suppress paths from shared output; check winget availability without installing. Empty SDK list suggests no SDK visible to current dotnet host, runtime alone insufficient for compiling ASP.NET Core. Confirm actual .NET SDK/architecture, existing PostgreSQL install/service if any, owner editor preference. No installation executed or authorised implicitly. Proposed native .NET 10 SDK and local PostgreSQL proof setup only after specific zero-cost setup approval. No Docker, VS Code or additional IDE mandatory. G17-01/02/03/05/06/07/09 and G18 gates remain open. No M1 authority.

M0.1 target inventory received; M0.2 toolchain verification now active. Existing M0 sandbox receipts preserved. Local owner machine remains under owner control; no automatic pushes, remote provisioning or additional spending.

## P0-A synchronisation and SDK diagnostic receipt

28 November 2026, owner-pasted actual Windows command output (not direct machine access). `py -3 scripts/repo_flow.py sync` reported PASS: 62 tracked files, 508 internal file links, 106 requirements; synchronized HEAD and separately printed git HEAD both 9a4e1b229ff15921073fa8ad11e8a167ba1e9d37. GitHub main independently matched that revision before this new checkpoint. Helper fast-forward/clean guard and structural validation passed at that scope. P0.03 earns 5 points; no push, product/security test or remote freshness after this commit implied.

`dotnet --list-sdks` returned an empty list. `dotnet --list-runtimes` returned Microsoft.NETCore.App and Microsoft.WindowsDesktop.App each at 8.0.19, 9.0.7, 10.0.6; no Microsoft.AspNetCore.App runtime shown. Windows Package Manager v1.30.310. No SDK visible to the current host, not proof of absence on all paths. Runtime architecture and actual native compilation remain unverified. P0.04 PARTIAL, zero points. Existing Git/Python/Node/npm retained. Recommended next bounded owner-controlled acquisition: .NET 10 SDK via `winget install --id Microsoft.DotNet.SDK.10 --exact --source winget`; no auto-accept flags, review publisher/agreements and stop on unexpected prompts. Microsoft official [Windows installation guidance](https://learn.microsoft.com/en-us/dotnet/core/install/windows), inspected 28 November 2026, confirms package ID and SDK includes corresponding runtime. No exact resolved package version or installation outcome yet; confirm actual SDK and architecture using `dotnet --info`, `dotnet --list-sdks`, `dotnet --list-runtimes` and Node/npm. User chooses whether to run installation; no assistant installation, no other package, no purchase, no cloud provision. P0.05 build/startup remains NOT_RUN. R0 additional expenditure reported. Do not rerun unchanged sync for extra acceptance credit.

## P0.04 installed toolchain receipt

28 November 2026. Owner-pasted post-installation diagnostic: .NET SDK 10.0.404 (commit 2ab2854867), MSBuild 18.9.15+2ab285486, RID win-x64, host 10.0.15 x64 (commit 8e0f8ed231), Microsoft.AspNetCore.App 10.0.15 and Microsoft.NETCore.App 10.0.15 available alongside older runtimes. Node 24.22.0/npm 11.19.1 confirmed. No global.json and no extra workloads; neither needed for this initial web proof. Earlier missing SDK diagnostic preserved. Installation method/exit log not supplied, actual version evidence is sufficient for P0.04 (tool discovery only). No further installation needed for framework-only proof; actual React dependency and native build not verified. Owner supplied result, no assistant device access. R0 additional spend reported. P0.04 +5; P0 acceptance 15% -> 20%, P0-A 60% -> 80%. See [next proof plan](P0_A_NATIVE_BUILD_PROOF_PLAN.md).

## Owner-local WSL diagnostic (29 November 2026)

Owner screenshots: Windows PowerShell found wsl.exe and winget.exe, not docker or valhalla_service on PATH; registered Ubuntu WSL2 initially stopped. Windows free physical memory readings 0.85, 0.89 and 0.69 GiB. Initial proposed 2 GiB threshold prevented startup; owner reports this is normal hardware baseline and earlier PilotODIN attempts to reach threshold failed. Subsequent lightweight WSL diagnostic completed successfully: UBUNTU_CODENAME=resolute (Ubuntu 26.04 LTS per official release announcement), guest 3.7 GiB total, 603 MiB used, 3.1 GiB available, 1 GiB swap unused. Guest memory is not additional host physical memory. Python3 and git found; gcc/g++/cmake/valhalla_service not found on PATH. apt-cache policy cannot locate valhalla. libsqlite3-0 installed 3.46.1-9ubuntu0.3, cached candidate 3.46.1-9ubuntu0.4 (phased 60%, resolute-updates); libssl3t64 installed/candidate 3.5.5-1ubuntu3.7. Cached metadata only, not verified fresh signed dependency closure. No installation, upgrade, build, package download, graph or route. Owner-controlled read-only diagnostic, no direct device access; private paths omitted. Proposed next read-only cached apt simulation for minimal CLI build dependencies, no sudo or refresh. WSL is a potential local metadata/diagnostic lane, not proven build or runtime fit; avoid heavy local compilation. No acceptance or authority changes.

## Owner memory observation | 8 December 2026

Owner reports: "if all aps are closed i can get 1.5gb". Approximately 1.5 GB available RAM is an optimised owner-reported starting condition, not directly measured or sustained. Earlier 0.69–0.89 GiB observations retained as ordinary-session evidence; units differ as reported. Do not treat 1.5 GB as a router-only allocation: Windows, local backend, browser and routing share memory. Consider one-worker regional graph creation with app/browser closed, then separately measure combined workload and 64/128/256 MiB cache configurations after distribution clearance. Cache capacity is not process RSS. Preserve stop-on-memory-pressure and no heavy local build/national graph assumption. No new runtime, approval, spending or acceptance.
