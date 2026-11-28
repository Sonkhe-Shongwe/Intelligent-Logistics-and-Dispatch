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
