# LaPioché Logistique | Intelligent Logistics and Dispatch

A map-first intelligent logistics control tower for an invented nationwide South African own-product distribution business. A graduate software engineering and analytics portfolio project, one local-first application under strict R0.

[Start here](START_HERE.md) | [Product vision](docs/company/PRODUCT_VISION.md) | [Map-first experience](docs/specification/MAP_FIRST_EXPERIENCE.md) | [Current progress](docs/PROJECT_STATUS_CURRENT.md) | [Documentation index](docs/INDEX.md)

## Product experience

The national map is the principal workspace: inspect operations and exceptions, compare dispatch strategies, explicitly approve valid allocations, monitor simulated movement, recover disruptions and reconcile stock/cost/service outcomes. Planning, Resources, Analytics and Settings support the map. D243 authorises full experience refinement; source and demonstrated acceptance remain distinct.

## Engineering foundation and evidence

One ASP.NET Core/.NET 10 host, SQLite operational SQL and framework Identity/EF Core, HTML/CSS/JavaScript, managed C# optimiser, reviewed local MapLibre and optional user-initiated OpenFreeMap. Hosted tests demonstrated national 450 staff/150 powered assets, 100 active journeys, reservations, manual/optimised dispatch, single/two-stop custody, recovery and analytics at bounded scope. Browser CI23, Fast CI05 and Integration CI20 are consumed pre-refinement evidence. Slices 30–32 integrate map-first landing, intelligent dispatch, contextual journey actions, resource/custody filters and named analytics; [Browser CI27](docs/continuation/BROWSER_CI_27_RESULT.json) passed their bounded regression. Owner-local publication, departure and committed tick 15 were observed, but usability remains unsatisfactory. [Slice 33](docs/engineering/P6_PRODUCT_EXPERIENCE_SLICE_33.md) begins product polish; [CI28 bounded PASS](docs/continuation/BROWSER_CI_28_RESULT.json) is the latest consumed regression; actual visual acceptance remains pending. Current verification belongs to [live state](CONTINUATION_STATE.json).

No real GPS, measured road routes or actual fuel expenditure. Latest-source owner acceptance, live basemap, road suitability, physical recovery, final rights and release remain pending. React/TypeScript/Vite, SignalR, actual road routing and hosting are not integrated runtimes.

## Local development

Existing checkout, [Build.bat](Build.bat), require BUILD SUCCEEDED then separately launch `.runtime/development/publish/RecoveryProof.exe`. After READY open https://localhost:53130/. Preserve private database and credentials. [Canonical workflow](docs/continuation/LOCAL_DEVELOPMENT.md). **D243 R4 walkthrough paused for further product polish.** Preserve the committed local state. Follow live task and [acceptance walkthrough](docs/continuation/INTEGRATED_OWNER_ACCEPTANCE.md) only at the renewed integrated handoff.

[Requirements](docs/specification/SOFTWARE_REQUIREMENTS.md) | [Design](docs/specification/SYSTEM_DESIGN.md) | [Traceability](docs/specification/REQUIREMENTS_TRACEABILITY.md) | [Pre-refinement source guide](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/blob/ada72a31a291347fddef1936c736ce07c859ffd4/src/LaPioche.Recovery/README.md).

No deployment, release or new asset/provider authority. Original requirements, records and evidence retained.
