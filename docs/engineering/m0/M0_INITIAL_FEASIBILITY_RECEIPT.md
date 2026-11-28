# M0 | Initial feasibility receipt and design exploration

28 November 2026. Owner explicitly: "Begin M0 technical feasibility and design exploration at zero additional cost." Bounded M0 authorised: read-only environment inventory, disposable zero-cost local/sandbox technical checks, design exploration and evidence publication. No M1 production implementation, external provider/account provisioning, paid consumption, deployment, installing on owner machine, mass generation or real data. No new commitments. R0 additional charges incurred by these checks. Scope interpreted conservatively; owner device access unavailable. Baseline 00bb5508318adb871d1037abf4099a38eb61bf2a; research 19/19 closed.

## Initial inventory (actual available sandbox, not owner's Windows machine)

Linux 6.18.57 x86_64 glibc 2.41; Python 3.13.5 and SQLite 3.46.1; Node 22.16.0/npm 10.9.2; Git and Chromium executable present; cgroup memory limit 4 GiB, CPU quota 4 cores (5 visible), /tmp 29.82 GiB free. dotnet, psql, postgres, pg_ctl, initdb, Docker, SQLite CLI and OR-Tools Python package not found in checked environment. No packages installed. Windows hardware/installed SDK, storage and existing project checkout unknown. Cannot infer owner device specs or actual C#/EF/provider behaviour. [Read-only Windows inventory script](../../../proofs/m0/Inspect-LaPioche.ps1) prepared, not executed on Windows. Collect only OS/build, processor, RAM, GPU, local disk capacity and tool availability, no serials/credentials or network calls; owner runs locally and shares result. Never disable execution policy system-wide.

## Disposable SQLite proof

Command: python3 sqlite_probe.py; standard library only, temp directory automatically removed, no source clone or existing DB touched. [Exact probe source](../../../proofs/m0/sqlite_probe.py) Git blob 38d50c73a1ec2d2de4dfe6bf6b6b7f6f61ce0f7a, SHA256 4921465fd992809c2eaf41f727fb3a7273bc4f2a59a14a4731a9c2bf8d2cecc0. [Run receipt](sqlite_probe_receipt.json). Six assertions PASS in limited harness; output captured during this turn; pipeline tee used, exit status of Python not independently captured, result assertions all PASS. Times one sample, not benchmarks. Old native SQLite version 3.46.1 not validated against B17 WAL fix, intentionally used DELETE journal, no WAL concurrency experiment. No EF Core, .NET, PostgreSQL or production app.

| Case | Observed | Trace |
| --- | --- | --- |
| Stock race | Two threads reserve 70 against 100, one committed and one shortage, 30 remains | Q15-05 partial |
| Duplicate command | Same key/payload no additional deduction, changed quantity conflict | Q15-09 partial |
| Rollback | Quantity remains 30 after rolled back change | Q15-07 partial |
| Scope FK | Cross-workspace allocation rejected | G17-03 partial |
| Interval | Sequential overlapping interval rejected, touching boundary accepted | Q15-06 partial; concurrent interval test NOT_RUN |
| Backup | Isolated backup integrity/FK checks, 30 stock and 2 commitments | Q15-24 partial; full restore/recovery NOT_RUN |

Proof only demonstrates selected SQL behaviours in Python harness. Reserve helper uses fixture-positive quantities, not production validation, no authentication, full receipt hash, multi-entity allocation, load, crash recovery, EF migration or resource race. No G17/G18 gate marked PASS. Compare actual patched SQLite and PostgreSQL on target with same fixtures before selection, test concurrency intervals, migration failure, restore/restart and sustained throughput. PostgreSQL remains renewed leading candidate for one engine local/remote, not approved. No benchmark claims.

## Design exploration

Two static directions on identical illustrative live-map workspace: A warm editorial (canvas #f3f0e9, paper #fffdf7, ink #202b28, accent #215b4b, restrained serif heading); B cool precision (#edf1f5, #fff, #182b40, #1859a8, sans heading). Both use compact navigation, operational metric strip, schematic map with selected route, inspector and journey queue. Same fictional data and no claim of real geometry. Self-contained HTML theme toggle prepared in chat artifact, SHA256 2882b4bbe9dc93998baf340dd74d0b39c9488689c79296abe8c771b5513cbc13; not committed in this checkpoint. Chromium headless screenshot attempt timed out, no screenshot or rendered/accessibility proof. Owner can open local preview; exact design/brand not approved. No generated portraits/livery yet; after visual direction review, bounded 12 portraits/four classes sample subject to rights/allowance and owner scope. Full representative login/dispatch/roster concepts and actual frontend tests remain open. No UI libraries installed.

## M0 work package ledger (live task owns status)

| Package | Status | Next evidence |
| --- | --- | --- |
| M0.1 Target inventory | BLOCKED | Owner Windows read-only result; sandbox inventory recorded |
| M0.2 Toolchain | PARTIAL | Target versions, free approved installs only if needed |
| M0.3 Database | PARTIAL | Six sandbox assertions, compare actual engines and providers |
| M0.4 Authentication | NOT_RUN | .NET/Identity actual local login, logout, CSRF and denial |
| M0.5 Routing/solver | NOT_RUN | Native OR-Tools, licensed assets and actual routing fixture |
| M0.6 Design | PARTIAL | Two static directions; browser render timeout and owner review |
| M0.7 Synthetic sample | NOT_RUN | Review brand and rights/allowance, controlled sample |
| M0.8 Free hosting | NOT_RUN | No provisioning; verify exact quotas and bounded profile before separately authorised hosted test |
| M0.9 Stack decision | NOT_RUN | Actual M0 evidence and owner approval before M1 |

Next action: acquire owner Windows inventory and visual preference; continue zero-cost bounded proofs once environment verified. No deployment or cloud DB activation. No production implementation authorisation. No research batch reopened. [Blueprint](../../research/18_MASTER_RECONSTRUCTION_BLUEPRINT.md), [addendum](../../research/18_DELIVERY_COST_AND_SYNTHETIC_ASSET_ADDENDUM.md), [G17](../../research/17_FEASIBILITY_PROOF_CATALOGUE.md).
## Documentation remediation note

Original M0 evidence above remains historical, including screenshot timeout and incomplete run metadata. Exact original [design exploration](design_exploration.html) recovered and preserved; Git blob 18f8f0b44f18842368be840ad38653354010ed29 matches original local bytes and recorded SHA256. Static illustrative data, no successful render or functional proof. [Windows inventory script](../../../proofs/m0/Inspect-LaPioche.ps1) extended to report tool version tokens and explicit missing/error states; not executed on owner Windows. [Current evidence contract](../../specification/VERIFICATION_AND_SECURITY.md) governs future runs; do not backfill unknown metadata. Existing SQLite receipt unchanged.
