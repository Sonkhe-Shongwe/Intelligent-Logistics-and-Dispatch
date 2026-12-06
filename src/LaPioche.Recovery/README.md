# LaPioché local application | source guide

One ASP.NET Core/.NET 10 host with SQLite and framework Identity. Ordinary no-argument RecoveryProof.exe startup enables operational modules; historic proof/CI mode remains distinct. Local HTTPS and CSRF retained, private database outside Git. D239 accepts inherited Windows privileges; D240 consolidates owner tests.

## Code map

| Source | Responsibility |
| --- | --- |
| [Program.cs](Program.cs), [RecoveryStore.cs](RecoveryStore.cs) | Startup, authentication, API, SQLite helpers and legacy event fixture |
| [OperationsDirectory.cs](OperationsDirectory.cs), [FleetReference.cs](FleetReference.cs), [CustomerReference.cs](CustomerReference.cs) | Scoped reference records |
| [Inventory.cs](Inventory.cs), [InventoryNetwork.cs](InventoryNetwork.cs) | Stock ledger, lots, locations, receipts and consignments |
| [OperationalResources.cs](OperationalResources.cs) | Driver/vehicle availability and maintenance |
| [OperationalDispatch.cs](OperationalDispatch.cs) | Orders, shifts, reservations, manual plan validation and fuel estimates |
| [ShipmentExecution.cs](ShipmentExecution.cs) | Shipment departure, accepted delivery, return and closure |
| [IntelligentDispatch.cs](IntelligentDispatch.cs) | Fictional lane matrix, comparable bounded heuristics, validated publication |
| [JourneySimulation.cs](JourneySimulation.cs) | Persisted explicit virtual clock, journey milestones, delay/resume, event replay guard |
| [index.html](web/index.html), [ui.js](web/ui.js), [ui.css](web/ui.css) | Current local browser application, no React runtime claimed |

Ordinary operational API groups use W1: /api/inventory, /api/resources, /api/planning, /api/shipments, /api/geography, /api/optimise and /api/simulation. Existing identity, directory/fleet/customer/state and historic event routes remain. See Program.cs for actual routes and DTOs. Operational schema initialisation order: inventory/network, resources, planning, shipments, simulation. Migrations preserve existing data by design; integrated upgrade/restart verification is outstanding.

## Build and evidence

Use the [canonical local workflow](../../docs/continuation/LOCAL_DEVELOPMENT.md) and root [Build.bat](../../Build.bat). Keep the same ignored publish path and private credentials. Local launch and P2-A inventory/custody were demonstrated. Later integrated source not yet compiled or runtime-tested; [scorecard](../../docs/PROJECT_STATUS_CURRENT.md) is authoritative. Map schematic and scenario distances are not verified roads. No real GPS, external provider activation, full-scale fixture, backup/restore or release claim.

[Historical source guide](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/blob/815f0a1814f21656a62f085c2ac11ed8f8a1f200/src/LaPioche.Recovery/README.md) | [Architecture](../../docs/specification/SYSTEM_DESIGN.md).
