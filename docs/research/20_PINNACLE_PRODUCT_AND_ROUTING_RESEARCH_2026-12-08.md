# Pinnacle product and road geometry research | 8 December 2026

Documentary follow-up, not adoption or release clearance. [Blueprint](../specification/PINNACLE_PRODUCT_BLUEPRINT.md) | [Sources](../SOURCE_REGISTER.md) S-600–615 | [Original routing research](05_ROUTING_ENGINES_AND_ROAD_NETWORKS.md). Existing 19/19 discovery batches unchanged.

## Transferable product patterns
- [Linear design reset](https://linear.app/now/a-design-reset) (S-600): Foundational design-system redesign rather than decorating legacy components.
- [Linear design refresh](https://linear.app/now/behind-the-latest-design-refresh) (S-601): Consistent action placement and visual hierarchy.
- [Onfleet auto-assignment](https://support.onfleet.com/hc/en-us/articles/360023669852-Auto-Assignment) (S-602): Automatic matching of tasks to drivers.
- [Onfleet route optimisation](https://support.onfleet.com/hc/en-us/articles/360023910371-Route-Optimization-Setup) (S-603): Time windows, schedules, capacity and service constraints.
- [Samsara fleet tracking](https://www.samsara.com/products/telematics/gps-fleet-tracking) (S-604): Unified map/fleet context; real GPS is out of scope.
- [project44 exception management](https://support.project44.com/hc/en-us/articles/4879124179997-Proactive-Exception-Management-With-Shipment-Rules) (S-605): Rule-driven exception workflows.
- [Microsoft HAX](https://www.microsoft.com/en-us/haxtoolkit/ai-guidelines/) (S-606): Explain, correct and recover automated decisions.
- [WCAG 2.2](https://www.w3.org/TR/WCAG22/) (S-607): AA target, not conformance claim.
Apply original design and deterministic local workflow logic; no copying, external AI, GPS or commercial equivalence claims. Owner's dark TransferFleet reference shows highlighted road-following paths and waypoints; no claim about its underlying implementation or permission to publish the supplied screenshot.

## Road geometry
MapLibre renders supplied geometry; OpenFreeMap supplies basemap; routing engine calculates directed road paths; managed C# optimiser allocates resources; simulation scheduler commits time/custody. [MapLibre animation](https://maplibre.org/maplibre-gl-js/docs/examples/animate-a-point-along-a-route/) does not create road routes. Never relabel current straight scenario links as roads.

| Candidate | Rationale | Hold |
| --- | --- | --- |
| [Valhalla](https://valhalla.github.io/valhalla/api/route/api-reference/) | Leading local evaluation candidate, truck costing and configurable restrictions; MIT upstream | Exact release, dependencies, Windows runtime, graph build, licence, performance and data coverage unverified |
| [GraphHopper](https://docs.graphhopper.com/guides/custom-model) | Profile customisation alternative | Edition, truck rules, local workload and licence review |
| OSRM | Historical fast engine comparator in B05 | Truck suitability not established |
| HeiGIT/openrouteservice | Existing D169 bounded default-profile evidence | Current entitlement, custom restrictions, retention and product integration held |

[Geofabrik SA](https://download.geofabrik.de/africa/south-africa/index.html) reported ~406 MB rolling PBF at access, not downloaded. Graph size, build RAM and physical device headroom unmeasured. [Geofabrik data terms](https://www.geofabrik.de/en/data/download.html) and [OSM licence](https://www.openstreetmap.org/copyright) require separate ODbL, attribution and derivative/redistribution review. MIT engine does not grant data rights.

## Admission plan
Inspect D155/D169/D241 holds and actual device resource headroom; choose one candidate after static provenance, licence, no-billing and ordinary Windows compatibility review. No Docker/WSL/trust/privilege change inferred. Obtain scoped acquisition authority before minimal regional test data/runtime; measure graph build peak RAM/disk, cold/warm route and matrix p95, direction parity, snapping, disconnected paths, known restrictions and unknown handling. Extend to national workload only after representative feasibility. No public routing endpoint, paid fallback, tile scraping or invented geometry. Preserve committed legacy route/distance/cost versions. No download, installation or live provider calls made.
