# Batch 14 | Screen and interaction catalogue

**Current interpretation notice (D-155, 1 December 2026):** Historical research preserved. Actual online basemap, unavailable/stale and accessible linked list; all screen criteria retained. See [current directive](../specification/GEOSPATIAL_AND_R0_DIRECTIVE.md), [verification](../specification/VERIFICATION_AND_SECURITY.md) and [phase workflow](../specification/PHASE_WORKFLOW.md).

> Historical research and candidate evidence. D-085 supersedes D-053/D-079 no-login assumptions; genuine seeded local authentication, server-side scoped permissions and no anonymous public writes now govern. D-104 renews PostgreSQL/SQLite comparison without selecting an engine. For current engineering interpretation and gate variants, read [specification v1.2](../specification/README.md) and [verification](../specification/VERIFICATION_AND_SECURITY.md). Original historical evidence and IDs retained; live state governs progress.

Date: 2026-11-28. PROPOSED. This is a UX design inventory, not an implementation or a promise of 19 separate pages. All 16 functional modules mapped to reusable page templates, tabs/drawers where appropriate. C/A/P are research tier candidates; Batch 17 determines viable first slice. D-069 removes mandatory dark theme; D-053 removes mandatory authentication. D-054 brand direction applies. No Figma file, rendered mock-up, application, or user test claimed.

| Screen ID | Screen / workspace | Module | Tier | Main content and action | Future acceptance |
| --- | --- | --- | --- | --- | --- |
| UX14-01 | Overview / Command Centre | M01,M14 | C | Operational summary, exceptions, period and workspace; drill into underlying records | Freshness and KPI basis visible; no fabricated activity; matching drill-down |
| UX14-02 | Live Map | M02 | C | National map, linked asset list, selected route/vehicle drawer, filters and legend | Map/list count match, overlap chooser, keyboard alternative, stale and tile fallback |
| UX14-03 | Company network | M03 | C | Facilities, regions, customer sites and local place search | Map/list selection, reviewed coordinates, facility/customer distinction |
| UX14-04 | Inventory and lots | M04 | C | Stock balances, available/reserved/quarantine, lot history and expiry | Quantity reconciliation, hold reasons, no edit of immutable movement |
| UX14-05 | Orders and shipments | M05 | C | Order queue, detail, allocation and accepted/remaining quantities | Original promise and cancellations visible; split shipment and outstanding demand |
| UX14-06 | Fleet register | M06 | C | Vehicle and trailer lists, availability, specification, current assignment | Independent resource identity, eligibility reason and current route link |
| UX14-07 | Employees | M07 | C | Synthetic directory, qualifications, home depot, assignment and availability | Expired/missing credential explicit; no real personal data or login |
| UX14-08 | Roster | M08 | C | Week timeline with shifts, duty, breaks, absence; linked list/edit form | Keyboard equivalent to drag, conflict explanation, planned vs actual separate |
| UX14-09 | Dispatch workbench | M09 | C | Demand pool, resources, candidate jobs, route preview, independent validation, publish | Unserved reasons, comparison scope, current versions, no invalid publish |
| UX14-10 | Journeys | M10 | C | Trip manifest, ordered stops, planned/actual/revised legs, delivery outcome and custody | Partial/rejected/short distinction, immutable history, no GPS-only completion |
| UX14-11 | Fuel and costs | M11 | C | Journey cost components, consumption and tank, source versions, variance and reconciliation | Basis and units explicit, unknown totals incomplete, no purchase double count |
| UX14-12 | Maintenance | M12 | C | Due inspections, defects, work orders, clearance and asset history | Blocking status and reasons, repair not clearance |
| UX14-13 | Exceptions | M13 | C | Prioritised incidents, affected records, acknowledgement, recovery proposal | Impact and age, no unsafe override, preserve prior plan |
| UX14-14 | Analytics | M14 | C | KPI overview, trend and drill-down, source coverage, strategy comparison | Original due cohort and denominator, N/A if undefined, export provenance |
| UX14-15 | Simulation Centre | M15 | C | Scenario, virtual time, pause/step/speed, injections, checkpoints, compare runs | Actual vs requested speed, scope confirmation, reset safe, replay read-only |
| UX14-16 | Settings and system health | M16 | C | Local preferences, rules, diagnostics, audit, backup/restore and data imports | No authentication setup; source rights and status, no public write, reset scope |
| UX14-17 | Historical journey replay | M02,M10,M15 | A | Timeline scrubber, completed route and historical events | Replay labelled and read-only; live mode remains separate |
| UX14-18 | Scenario comparison | M09,M14,M15 | A | Paired benchmark, common demand/constraints, evidence and differences | No comparison of incomparable service/cost basis; export fixture versions |
| UX14-19 | Advanced network overlays | M02,M03 | P | Optional traffic, weather and toll layers, freshness legend | Unavailable overlay does not disable map; rights/coverage explicit |

## Information architecture

Proposed sidebar groups: Operations (Overview, Live Map, Dispatch, Journeys, Exceptions); Resources (Fleet, Maintenance, Workforce with roster and employee tabs); Distribution (Orders, Inventory, Network); Intelligence (Fuel & Costs, Analytics); System (Simulation, Settings & Health). Group headers may collapse, text labels remain visible with keyboard access; no 16-item flat top bar. Search entity IDs, titles and fictional locations; no arbitrary external geocoding. Breadcrumbs only inside deep detail. A single persistent top bar shows workspace, synthetic mode, virtual clock, run state, connection and global search; no profile/avatar/login. Mobile/small window uses compact nav drawer, map and list tabs, full-width detail. Default startup Live Map or Overview pending usability proof; recommendation Live Map as main workspace, overview reachable one click.

## Task flow contracts

UXF14-01 Locate vehicle: choose workspace -> filter by depot/status -> select matching ID from list or map -> inspect route version, cargo, fuel and driver -> open trip; preserve filter and viewport on return; no map pan on unrelated telemetry.
UXF14-02 Publish dispatch: select orders -> check inventory and resources -> request durable job -> show queued/running and cancellation -> compare feasible candidates and unserved reasons -> inspect validation -> preview resource/stock changes and confirm -> committed receipt or explicit conflict; if stale refresh and revalidate; never bypass hard failure.
UXF14-03 Recover breakdown: incident queue -> impacted trip/vehicle/cargo and duty -> recovery job -> compare revised remaining legs and handover -> validate -> confirm -> show new version and retain prior history. No destructive reset or fabricated ETA.
UXF14-04 Roster: choose depot/week -> search employee -> compare planned and actual duty -> edit using accessible form -> show interval, rest and credential conflicts -> save valid changes; drag is optional shortcut, not sole action.
UXF14-05 Deliver partial: open trip stop -> enter accepted/rejected/short quantities -> preview custody/disposition and remaining order -> commit command -> show evidence; error retains form, retry uses same receipt.
UXF14-06 Reference import: select local approved source file -> staged diff and source/basis/date/units -> reject ambiguous rows -> explicit confirm -> immutable activated version; no external account prerequisite.
UXF14-07 Scenario control: choose scenario/workspace -> inspect state -> start/pause/step/speed -> observe clock and connection independently -> inject controlled event -> inspect audit -> checkpoint or create branch; destructive reset confirms affected workspace and count, no blanket deletion.
UXF14-08 KPI drill: select period and cohort -> inspect numerator/denominator, source and missing data -> underlying records -> export with same scope/version/as-of; not average regional ratios.

## Reusable UI contract

AppShell, PageHeader, WorkspaceSelector, SimulationClock, StatusLabel, FreshnessIndicator, ScopeFilterBar, EntityTable, MapPanel, RouteLegend, SelectionDrawer, KPIValue, ChartWithTable, EmptyState, ErrorState, LoadingSkeleton, JobStatus, ValidationSummary, ConfirmAction, FormField, AuditTimeline and SourceVersionPanel candidates. Components consume typed state and commands, not domain reimplementation. Standard list toolbar search/filter/sort/clear, explicit result count and selected count, stable row IDs, pagination or measured virtualisation, clear current scope. Read-only tables native semantic table, interactive grid only if keyboard contract and tests justify. Bulk actions preview exact scope; filtered selection across pages explicit. No icon-only critical actions, no hover-only information, no decorative duplicate cards. Modals for consequential focused confirmation only, not all edits. Restore focus and preserve form after failure. All live states independent from domain states; actual value/unknown/loading/empty/error/stale/paused/replay/disabled distinct; no fake skeleton that persists after errors. Confirmation specifies affected resources, quantities, workspace and version; no vague yes/no. No need to copy prior report's mockups.

See [design research](14_UI_UX_AND_DESIGN_SYSTEM.md), [requirements](03_FUNCTIONAL_REQUIREMENTS_CATALOGUE.md) and [business rules](13_OPERATIONAL_BUSINESS_RULES.md).

## Owner direction amendment D-085/D-096 (2026-11-28)
Historical no-login wording superseded by D-085. Add candidate UX14-20 branded local sign-in, username/password, invalid/locked/loading state, logout and accessible form; seeded fictional accounts, no registration or external provider. Exact role-based navigation and permission matrix pending. D-096 mandates distinctive professional workflow-specific design and permits appropriate libraries; the proposed library composition, signature layouts, visual directions and rendered review gates are in [B14 amendment](14_UI_UX_AND_DESIGN_SYSTEM.md#11-owner-design-direction-amendment-d-096-2026-11-28). Existing 19 views remain candidates; UX14-20 is a proposed additional view, not a new binding feature count. No actual mock-up or implementation.
