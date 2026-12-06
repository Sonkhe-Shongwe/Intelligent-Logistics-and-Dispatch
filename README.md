# LaPioché Logistique | Intelligent Logistics and Dispatch

A fictional nationwide South African logistics platform, built as a graduate software engineering and analytics portfolio project. One local-first application, strict R0, no real operational or personal data.

[Start here](START_HERE.md) | [Current progress](docs/PROJECT_STATUS_CURRENT.md) | [Documentation index](docs/INDEX.md) | [Product pathway](docs/specification/PHASE_WORKFLOW.md)

## What exists

Local authenticated application and inventory/custody workflows have been demonstrated on owner Windows. Fleet/workforce, order reservations, shipment execution, manual planning, comparative C# optimisation and stepped journey simulation have since been integrated in source; their consolidated build and functional walkthrough remain pending. The map is a province schematic and the route estimates are fictional, not verified roads. No release is certified.

## How to run

Use the existing checkout, [Build.bat](Build.bat), and the fixed published executable at `.runtime/development/publish/RecoveryProof.exe`. After READY, open https://localhost:53130/. Preserve the existing local database and private credentials. Follow the [canonical local workflow](docs/continuation/LOCAL_DEVELOPMENT.md). D240 defers owner testing until the integrated handoff; do not rebuild simply to read documentation.

## Architecture and scope

ASP.NET Core/.NET 10, SQLite, framework Identity, local HTML/CSS/JavaScript, and managed C# planning. The target retains national geography, larger fictional fleet/workforce, recovery and business intelligence. React/TypeScript/Vite, SignalR and reviewed mapping/routing candidates are progressive design directions, not claims of current integration. Optional hosting and public distribution require separate approval.

[Requirements](docs/specification/SOFTWARE_REQUIREMENTS.md) | [Design](docs/specification/SYSTEM_DESIGN.md) | [Traceability](docs/specification/REQUIREMENTS_TRACEABILITY.md) | [Source guide](src/LaPioche.Recovery/README.md).
