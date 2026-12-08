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
| [IntelligentDispatch.cs](IntelligentDispatch.cs), [ConsolidationPreview.cs](ConsolidationPreview.cs) | Directed scenario estimates, depot-scoped split-load planning, two-stop alternatives and validated publication |
| [JourneySimulation.cs](JourneySimulation.cs), [JourneyHandover.cs](JourneyHandover.cs), [MultiStopExecution.cs](MultiStopExecution.cs) | Committed clock/telemetry, persistent single- and two-stop custody, delay, repair and replacement, shared effective bookings |
| [NationalFixture.cs](NationalFixture.cs), [NationalScale.cs](NationalScale.cs) | Additive nine-province and scale scenario, stable resource keys |
| [FictionalGeography.cs](FictionalGeography.cs), [OperationalBasemap.cs](OperationalBasemap.cs), [operational-map.mjs](web/operational-map.mjs) | Authenticated coordinate data, bounded reviewed map relay and local renderer |
| [OperationalAnalytics.cs](OperationalAnalytics.cs), [OperationalCosts.cs](OperationalCosts.cs), [OperationalBackup.cs](OperationalBackup.cs) | Consistent BI snapshot, cost versions, recovery metrics, verified isolated backup/restore |
| [index.html](web/index.html), [ui.js](web/ui.js), [ui.css](web/ui.css) | Current local browser application, no React runtime claimed |

Ordinary operational API groups use W1: /api/inventory, /api/resources, /api/planning, /api/shipments, /api/geography, /api/optimise, /api/simulation, /api/multi-stop and /api/analytics; bounded map status/relay separate. Existing identity, directory/fleet/customer/state and historic event routes remain. See Program.cs for actual routes and DTOs. Operational schema initialisation order: inventory/network, resources, planning, shipments, simulation (including multi-stop), costs, national fixture, national scale for ordinary conventional runtime. Hosted additive migration/restart/restore tests pass; latest owner database upgrade/restart remains outstanding.

## Build and evidence

Use the [canonical local workflow](../../docs/continuation/LOCAL_DEVELOPMENT.md) and root [Build.bat](../../Build.bat). Keep the same ignored publish path and private credentials. Local launch and P2-A inventory/custody were demonstrated. Subsequent hosted Integration CI17 and Browser CI14 passed national scale, multi-stop custody/recovery, maintenance and backup/process regressions at bounded scope. Browser CI15 compiled, but its new multi-stop geographic assertion failed. [Scorecard](../../docs/PROJECT_STATUS_CURRENT.md) owns current results. No real GPS, road routing, latest-source physical execution, live-provider display or release claim. D242 preserves IDs independent of realistic names.

[Historical source guide](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/blob/815f0a1814f21656a62f085c2ac11ed8f8a1f200/src/LaPioche.Recovery/README.md) | [Architecture](../../docs/specification/SYSTEM_DESIGN.md).

## Current context | 8 December 2026

Original module guide above is dated. Current source through slice 50 verified by [CI37](../../docs/continuation/BROWSER_CI_37_RESULT.json). [Blueprint](../../docs/specification/PINNACLE_PRODUCT_BLUEPRINT.md) proposes frontend/automation and road geometry evolution; no runtime change in this audit. Root live state owns next task.
