# Master research programme

Proposed sequence as of 28 November 2026. Owner requested comprehensive research in batches; exact sequence and individual technical decisions are not yet approved. See [live state](../../CONTINUATION_STATE.json) for actual research progress; this plan does not own batch status.

| Batch | Topic | Main deliverable |
| --- | --- | --- |
| 01 | Logistics domain, South African beverage distribution, order-to-delivery, TMS/FMS, operating challenges | Business operating model and domain reference |
| 02 | Commercial and open-source comparisons, similar projects, workflow and licensing | Competitor matrix and feature-gap analysis |
| 03 | Functional discovery, roles, end-to-end workflows, scope vs ERP/WMS | Functional requirements catalogue |
| 04 | Map rendering, layers, routes, filters, animation, clustering, tiles, attribution, licences | Map architecture comparison |
| 05 | Road routing, truck constraints, distances, tolls, map matching, South African data coverage | Routing feasibility and decision matrix |
| 06 | Dispatch optimisation, graph algorithms, VRP, constraints, baseline and benchmarks | Algorithm specification and benchmark plan |
| 07 | Digital twin/simulation, clock, telemetry, events, reproducibility, replay | Simulation and event specification |
| 08 | Architecture, modular monolith vs services, boundaries, deployment form, domain-driven design | Architecture comparison and diagrams |
| 09 | Technology stack, engineering career value, maturity, costs, compatibility and hardware | Weighted stack decision matrix |
| 10 | Database/domain models, spatial storage, concurrency, transactions, migrations | Data architecture and integrity rules |
| 11 | APIs, real-time communication, async jobs, ordering, retries, idempotency | Interface and communication contracts |
| 12 | South African external data: fuel, tolls, traffic, weather, road network, geocoding, GPS | Provider feasibility and data register |
| 13 | Operational rules: roster, driver qualifications, cargo, stock, fuel, maintenance, finance | Invariants and state machines |
| 14 | UX, map-first navigation, professional whitespace-oriented visual exploration (D-069), accessible interface, states | Experience architecture and design system |
| 15 | Engineering best practices, testing, CI/CD, code review, dependencies, observability | Engineering standards and QA framework |
| 16 | Security, POPIA, relevant transport/employment rules, privacy, recovery, licences | Threat model and compliance/reliability plan |
| 16A | Graduate portfolio scope consolidation, actors, use cases, simple local authentication and controllable/cloud-ready architecture | Scope and decision reconciliation |
| 17 | Technical, financial and delivery feasibility for graduate demo, hardware, SQLite vs PostgreSQL, local startup, optional hosting, benchmark proof plan | Feasibility report and measured proof plan |
| 18 | Consolidation, approved requirements, decisions, roadmap, acceptance criteria | Master reconstruction blueprint and implementation roadmap |

Phases: I 01-03; II 04-07; III 08-11; IV 12-14; V 15-16, 16A, 17; VI 18. Investigate high-risk dependencies early across batches where necessary; do not defer a known feasibility blocker until 17. Any prototype or external acquisition requires separate scope and approval. No architecture is locked by the order of research.

Candidate starting points only: commercial fleet tools Samsara, Geotab, Onfleet, Cartrack; open source Traccar; maps MapLibre/Mapbox/Google Maps/Leaflet/deck.gl; OSM/Geofabrik; Valhalla/OSRM/GraphHopper; OR-Tools/VROOM/Timefold; PostgreSQL/PostGIS; South African DMPR and SANRAL. Verify current documentation and suitability when researching each batch. These names are not recommendations or verified integration choices.

Use [research method](RESEARCH_METHOD.md). Each report should be created under docs/research/ with a stable numbered filename. Maintain evidence, risks and decisions centrally by reference. The live state owns progress.
