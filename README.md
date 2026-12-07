# LaPioché Logistique | Intelligent Logistics and Dispatch

A fictional nationwide South African logistics platform, built as a graduate software engineering and analytics portfolio project. One local-first application, strict R0, no real operational or personal data.

[Start here](START_HERE.md) | [Current progress](docs/PROJECT_STATUS_CURRENT.md) | [Documentation index](docs/INDEX.md) | [Product pathway](docs/specification/PHASE_WORKFLOW.md)

## What exists

Owner Windows demonstrated local authentication and inventory/custody. Subsequent hosted Windows integration and Chromium tests verified fleet/workforce, reservations, manual dispatch, comparative C# optimisation, national scale (450 staff, 150 powered assets, 100 concurrent journeys), simulated movement, breakdown/repair/replacement, consolidated two-stop deliveries and operational analytics. MapLibre local overlay and optional reviewed OpenFreeMap integration are implemented; the multi-stop geographic position correction passed CI16 and later retained checks, with Browser CI23 passing the identity and reduced visual catalogue. Fast CI05 and Integration CI20 verified the simplified packaging validator, real Windows publish and integrated recovery regression. Distances and movement are scenario estimates, not road routing or GPS. Current-source owner walkthrough, actual provider display, road suitability, integrated physical recovery and release remain outstanding. See the [scorecard](docs/PROJECT_STATUS_CURRENT.md) for exact evidence.

## How to run

Use the existing checkout, [Build.bat](Build.bat), and the fixed published executable at `.runtime/development/publish/RecoveryProof.exe`. After READY, open https://localhost:53130/. Preserve the existing local database and private credentials. Follow the [canonical local workflow](docs/continuation/LOCAL_DEVELOPMENT.md). The consolidated owner-local handoff is now ready; follow [the handoff and release readiness guide](docs/continuation/P6_LOCAL_HANDOFF_AND_RELEASE_READINESS.md). Require BUILD SUCCEEDED before launching separately; do not rebuild simply to read documentation.

## Architecture and scope

ASP.NET Core/.NET 10, SQLite, framework Identity, local HTML/CSS/JavaScript, and managed C# planning. The current application includes national scenario records, recovery, analytics and a reviewed MapLibre/OpenFreeMap adapter under D241. React/TypeScript/Vite and SignalR are candidate design directions, not integrated runtimes. D242 establishes professional company identity and operator language; exact roster, product branding and fleet imagery remain reviewable. Optional hosting and public distribution require separate approval.

[Requirements](docs/specification/SOFTWARE_REQUIREMENTS.md) | [Design](docs/specification/SYSTEM_DESIGN.md) | [Traceability](docs/specification/REQUIREMENTS_TRACEABILITY.md) | [Source guide](src/LaPioche.Recovery/README.md).
