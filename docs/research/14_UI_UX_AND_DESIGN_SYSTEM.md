# Batch 14 | UI/UX, design system and visual identity

**Current interpretation notice (D-155, 1 December 2026):** Historical research preserved. Provider map/style rights and outage states; Precision preference and design/asset scope unchanged. See [current directive](../specification/GEOSPATIAL_AND_R0_DIRECTIVE.md), [verification](../specification/VERIFICATION_AND_SECURITY.md) and [phase workflow](../specification/PHASE_WORKFLOW.md).

> Historical research and candidate evidence. D-085 supersedes D-053/D-079 no-login assumptions; genuine seeded local authentication, server-side scoped permissions and no anonymous public writes now govern. D-104 renews PostgreSQL/SQLite comparison without selecting an engine. For current engineering interpretation and gate variants, read [specification v1.2](../specification/README.md) and [verification](../specification/VERIFICATION_AND_SECURITY.md). Original historical evidence and IDs retained; live state governs progress.

Date: 2026-11-28. Status: bounded package accepted for progression 2026-11-28 by owner 'next' after Batch 14 review and preview; live state governs status; no proposed design approved. Owner "UI UX does not have to be limited to dark theme ... a system that uses whitepaces but professional is good ... next" supersedes mandatory dark D-004 through D-069 and authorises Batch 14. Batch 13 bounded research accepted for progression only. Owner permits broader visual exploration; light-first, premium minimal brand treatment and exact tokens below are recommendations, not approved final artwork. Ace of Spades motif can remain as an optional restrained brand device, not a mandatory UI style. D-053 no login and D-054 LaPioché Logistique working display apply. No implementation, Figma production file, asset purchase, logo registration or UI library commitment.

## 1. Design questions and evidence

How to present national operational state without cognitive overload; how to support detailed transactional workflows and accessible map use; how to express brand without reducing readability; how to avoid a separate UI per theme. [Catalogue](03_FUNCTIONAL_REQUIREMENTS_CATALOGUE.md), [map research](04_MAP_TECHNOLOGIES_AND_GEOSPATIAL_ENGINEERING.md), [communication](11_APIS_BACKGROUND_OPERATIONS_AND_REALTIME_COMMUNICATION.md), [business rules](13_OPERATIONAL_BUSINESS_RULES.md), [vision](../company/PRODUCT_VISION.md). S-246–257 twelve new retrieved reference pages; S-037 WCAG, S-042 MapLibre API and S-166 MUI theming revisited. Prior B02 commercial research references remain inspiration only, not copied UI or claims of usability validation. Inter Google Fonts page returned no readable content; not a source for font licence. No live product trials, stakeholder interviews, image assets acquired or prototype tests.

## 2. Visual alternatives

| Direction | Strengths | Trade-offs and fit |
| --- | --- | --- |
| Light enterprise | High legibility on normal workstations, neutral data surfaces, clear visual grouping | Glare and low-contrast borders possible; leading candidate |
| Warm premium minimal | Ivory/white, ink and restrained brass give distinctive brand | Gold must not carry semantic status or low-contrast text; useful layer over enterprise |
| Dark control room | Useful optional lower-light environment, bright map routes | Can obscure dense data or overemphasise accents; not default requirement |
| Adaptive light/dark | Choice via common semantic tokens | Two schemes expand visual QA, chart/map asset tests; optional after light core |
| Dashboard-card mosaic | Fast overview and small summaries | Wastes area, weak for detailed work; use only for decision-driving summaries |
| Map-first split workspace | Direct geographic context and linked operational action | At small widths requires alternative layout; leading live map pattern |

S-246/248 spacing/layout establish meaningful grouping, S-247 data-table density guidance, S-249/257 progressive disclosure and usability heuristics. Whitespace is not unused space: separates hierarchy and action groups. Too much blank space in high-density dispatch/roster wastes operator visibility. Candidate use spacious shell and compact structured tables rather than giant cards, excessive glassmorphism, gold borders, gradients, shadows or all-black map. No measured claim light outperforms dark for all users. Identity and usability distinct. Brand wordmark LaPioché Logistique, simple original spade optional, not borrowed trademark/card artwork. No repeated logo on every card. Corporate livery/marketing artwork out of first app scope.

## 3. Candidate visual system

Semantic tokens (light default, dark optional), not raw colours per component. White/soft cool grey surfaces, deep ink and muted green action, brass accent limited to brand and selected decorative details. Status distinct from action and brand; never colour alone. Colour values proposals; font system-ui fallback or locally licensed sans (Inter candidate, licence not verified); display serif only optional wordmark not operational text. Tabular numerals for metrics/tables, readable 14px nominal body, 13–14px table, 12–13px secondary with contrast, 16px form inputs, 20–24px page title, 24–32px KPI values, rem-based scaling and browser zoom. Typography levels based on hierarchy not decoration. Avoid external font request mandatory; licence and local assets B16/17.

| Semantic token | Light | Optional dark |
| --- | --- | --- |
| Canvas | #F5F7F9 | #111827 |
| Surface | #FFFFFF | #192332 |
| Subtle surface | #EDF1F4 | #243142 |
| Text primary | #18232F | #F1F5F9 |
| Text secondary | #526273 | #B8C5D4 |
| Decorative border | #DCE3E9 | #344256 |
| Control boundary | #778899 | #8293A6 |
| Primary action | #174E45 | #79CDB7 |
| On primary | #FFFFFF | #102D27 |
| Brand accent text | #795918 | #E4C686 |
| Brand decorative | #C3A36A | #C3A36A |
| Info / planned | #255DAD | #92B9FF |
| Success | #16694C | #80D5AF |
| Warning | #8A5410 | #F3C477 |
| Critical | #B42335 | #FF9CA5 |
| Focus | #255DAD | #92B9FF |

Candidate 4px base spacing scale 4,8,12,16,20,24,32,40,48; page gutters 24–32 on wide screen, 16 at narrow; section 24–32, related controls 8–12, card padding 16–20; table row 44px comfortable, 36px compact with suitable hit areas and keyboard; 40–44px common interactive targets, no lower than applicable WCAG exceptions/requirements. 6–10px radius, restrained 1px separators and minimal shadows, avoid nested panels. Decorative border not a control outline; control boundary and focus tokens separately tested. No theme-specific layout duplication. Local settings persist mode/density only, no identity required. MUI S-166 supports colour schemes; use semantic CSS vars/theme adapter if selected; verify MUI X community vs Pro/Premium S-252 before grids/charts/scheduler features. Alternatives native semantic HTML + CSS/accessible primitives, Carbon/Fluent as design reference not multiple libraries, custom timeline where no suitable licensed component. No paid grid required, no final component library selected.

### Calculated candidate contrast check

WCAG relative luminance formula applied to opaque sRGB hex pairs in this research checkpoint (unrounded thresholds, rounded display). S-037 normal text 4.5:1, large text and applicable non-text 3:1; not full WCAG test. Candidate sample pairs only; actual font size/state, transparency, hover/disabled/focus, over-map lines, chart colours, forced colours and high contrast require rendered evaluation. Decorative brass and subtle borders not assumed text/control contrast.

| Foreground | Background | Target ratio | Light | Dark |
| --- | --- | --- | --- | --- |
| Text primary | Surface | 4.5:1 | 15.91:1 | 14.44:1 |
| Text secondary | Canvas | 4.5:1 | 5.83:1 | 10.12:1 |
| Brand accent text | Surface | 4.5:1 | 6.45:1 | 9.58:1 |
| On primary | Primary action | 4.5:1 | 9.49:1 | 7.87:1 |
| Info / planned | Surface | 4.5:1 | 6.47:1 | 7.99:1 |
| Success | Surface | 4.5:1 | 6.65:1 | 9.08:1 |
| Warning | Surface | 4.5:1 | 6.26:1 | 9.77:1 |
| Critical | Surface | 4.5:1 | 6.50:1 | 7.95:1 |
| Control boundary | Surface | 3:1 | 3.64:1 | 5.03:1 |
| Focus | Canvas | 3:1 | 6.02:1 | 8.96:1 |

10 pairs x two modes calculated and satisfy chosen thresholds. This is a design token arithmetic check, not implementation conformance or accessibility certification.

## 4. Experience architecture and screen inventory

[Companion screen catalogue](14_SCREEN_AND_INTERACTION_CATALOGUE.md) 19 candidate views, 16 module coverage and eight task flows; not separate services/pages or first-release commitment. Group navigation Operations, Resources, Distribution, Intelligence, System; direct startup no login. Persistent workspace scope, SIMULATED label, virtual clock and run status, connection status, entity search; default live map proposal, overview one click. Overview shows 3–5 key decision metrics and actionable exceptions, not 18 KPIs as giant cards. Main screens use reusable list/detail, workspace split or analytical template. Search/filter state shared through navigation where relevant, explicit reset and scoped counts. Settings no profile/password/avatar. Synthetic role switching optional view preference, never access control. No global role permissions assumption. Screen catalogue lists no login screen.

## 5. Map-first interaction design

FR-02-01–08: national map is primary decision canvas, not decorative thumbnail. Wide desktop (1440+ CSS px candidate) sidebar 208–232, toolbar 56–64, content split map flexible with 300–340 linked list and collapsible 320–360 inspector; do not show all fixed panels when little space, map must retain useful width. At 1280x720/1366x768 test collapsed nav and one active side panel; narrower tabs Map/List/Details, no required horizontal page scroll. At 320 CSS px/reflow use accessible list, details and controls; map itself may need two-dimensional interaction under applicable WCAG exception, not whole interface. Resizable/collapsible panel optional with keyboard alternative. Maintain focus, zoom, filters and selection when toggling theme/detail and when telemetry arrives; explicit "fit selected"/"fit filtered" not auto pan every update; return to previous bounds. Map/list scope same IDs; totals distinguish filtered and visible viewport counts. Filter search ID, province/operating region, depot, class, journey state, driver, exception, freshness and time. Common filters top strip, advanced drawer, applied tokens, Clear all, no hidden filters. Cluster count on zoom; show selected route with stronger line/halo, nonselected routes muted, avoid hundreds of high-saturation lines; separate route versions with legend. MapLibre S-042/250 supports feature state, filters, hit tests and zoom-dependent style, not proof of map performance. Style switching may require layer recreation and restoring IDs/feature state; test both. Use basemap neutral, road labels readable, no satellite dependency. Preserve OSM/source attribution and licensing, dark optional map style must be compatible with local assets. Geographic accuracy separate from visual design, no invented route distances.

Route encodings: planned blue solid, travelled muted teal solid with progress labels, remaining blue dashed or patterned where distinct, revised purple dash-dot and version label, selected route wider with contrasting casing, exception marker triangle and text, last-known marker hollow/dashed with age, unknown not plotted at arbitrary coordinate. Exact route colours tested against each basemap; not all token pairs above apply to map. At overlapping click, use stable entity IDs and chooser sorted by relevant visible features; accessible list selection same result; don't rely on hover. Detail panel displays ID, state, driver, combination, route version, cargo, destination, ETA freshness, distance, tank/estimated cost and incidents with units/provenance. View trip / inspect plan as explicit next step. Map animation cosmetic, reduced-motion support, pause visual movement independently of simulation and distinguish paused/stale. Never use marker movement as proof of current actual GPS. Tile outage -> labelled table/detail route unavailable, no empty false map; latest data source separate. No physical map prototype run.

## 6. Workflow UX and information density

Dispatch workspace demand pool with eligible quantities and unserved reasons; candidate job status/timeout; side-by-side comparable candidate metrics only if same service and basis; validator summary with actionable hard conflicts, no publish button enabled on invalid/stale. Preview inventory/vehicle/driver commitments and current version, confirm affected records; commit receipt only after server success. Keep draft on error. Fleet and inventory list/detail table first, quick search, sort, filters, fixed meaningful headers, consistent numeric alignment; no giant individual cards for 150 vehicles. Roster week timeline and list, day/week controls, duty vs break/leave/actual, conflict labels, keyboard edit form instead of drag-only. Maintenance and exceptions queues prioritise severity and impacted order/trip, not colour alone. Fuel/cost components separate estimate/purchase/reconciled, known subtotal and missing items; price effective dates. Analytics includes exact cohort, denominators, coverage, source and as-of, chart plus table; ECharts ARIA/decals S-251 candidate but manual text and keyboard alternative essential. Simulation dedicated control strip start/pause/step/speed and actual achieved speed, event feed throttled and labelled; checkpoint/branch/reset scope, no destructive global action. Source/health view stage imports, diff and confirm; external integration status optional, no account setup. Reusable components and 8 task flows in companion. Data table S-254 native semantics; grid S-256 only if actual interactive keyboard behaviour justified. No duplicated domain validation in UI. Backend remains authority.

## 7. Accessibility, responsiveness and states

WCAG 2.2 AA candidate NFR-07: normal text contrast >=4.5, large text >=3; essential component/graphical contrast >=3 where applicable; non-colour cues, keyboard all operations, visible focus not obscured by sticky panels, logical order and skip link, accessible names, minimum target size 24 CSS px or permitted exceptions, prefer 40–44, no drag-only controls, reflow and 200% zoom test, reduced motion and pause updates where applicable. Do not force auto-focus on telemetry. Use polite live region for meaningful grouped updates, no announce every position; urgent alerts sparingly. Dialog S-253 focus containment, labelled title, Escape where safe, initial focus sensible and restore to invoker; not modal for routine navigation. Forms identify fields and validation messages programmatically, summary linking to fields, retain values, clear error recovery. Test keyboard and screen reader (NVDA or available), contrast across actual states/maps, forced colours, zoom, reduced motion, desktop/small widths. Automated axe candidate useful but not proof. Native table with headers for read-only; virtualisation only measured, preserve accessible row counts/navigation and export. Charts include textual trend and accessible tabular data; no hover-only tooltip. Accessibility target not certification.

States matrix: loading (stable skeleton and text), empty scope (clear filters or create), unknown (explicit no data), offline/degraded (source and last update), stale (age + read-only or policy block), paused (virtual clock stopped but connection may be live), replay (historical, nonmutating), queued/running (job status not fake percentage), failed (reason and safe retry), invalid (specific hard constraints), conflict (refresh and revalidate), confirmed (committed receipt), disabled (reason). Never display unknown as zero or connection state as vehicle status. Workspace switch cancels requests/old subscriptions B11, preserve local preferences without leaking previous data. Do not use toast alone for consequential errors. No authentication screens or mandatory remote identity. Real personal data prohibited.

## 8. Validation plan

Design walkthrough tasks: find a vehicle under combined filters; inspect overlapping route via list; publish feasible dispatch and reject stale candidate; recover breakdown; schedule employee with conflict; record partial delivery; compare complete KPI and missing cost; pause/replay and reset correct scope. Proposed usability evidence: task completion without assistance, wrong actions, time, error recovery, observer notes; at least one independent reviewer if available, label solo heuristic review if not. No made-up user satisfaction or speed. Performance NFR-02/03 prior provisional targets (p95 filter feedback <=500ms, accepted update-to-visible <=2s under declared fixture) with cold/warm, narrow/large, 150 assets/100 routes, 1x and accelerated; separate first map load. Capture screenshots per state, accessibility manual report, actual target browser/GPU, no implementation proof yet.

| Gate | Future evidence |
| --- | --- |
| G14-01 | Owner review of visual direction, brand and token system; no mandatory dark |
| G14-02 | Direct startup no login and persistent workspace/clock/synthetic context |
| G14-03 | 16 modules navigable through coherent screen inventory and task flows |
| G14-04 | Map/list/filter/selection counts, route overlap chooser, stable viewport |
| G14-05 | Legible route states, attribution, source age, fallback and history/replay separation |
| G14-06 | Keyboard-equivalent map, roster, chart and table workflows |
| G14-07 | Actual text/control/graphical contrast, focus, colour-independent status and theme variants |
| G14-08 | Reflow, zoom, smaller viewport, touch targets and reduced motion |
| G14-09 | Job/candidate validation, invalid/stale publish rejected, confirmation and receipt |
| G14-10 | Partial delivery, stock and financial basis/unknown preserved in UI |
| G14-11 | Connection/paused/loading/empty/error/retry and scoped reset states |
| G14-12 | KPI drilldown, cohort, denominator, source and accessible export |
| G14-13 | Representative filter/live rendering performance, no memory leak, focus preserved |
| G14-14 | Component/asset licence, local-only setup and no paid grid or font dependency |
| G14-15 | Task-based usability review and evidence of correction; no false conformance |

No gate executed; colour-pair arithmetic only. Exact screens, theme count, design assets and component choices subject to later review/feasibility. No Figma, high-fidelity files, code or actual user tests created in this batch.

## 9. Decisions and risks

D-069 APPROVED owner withdraws dark-only requirement; explore broad professional whitespace-oriented UI. D-004 superseded only as mandatory theme, motif optional. D-070 PROPOSED light-first restrained premium brand and optional dark via tokens; D-071 PROPOSED map-first shell and 19-view screen inventory/8 flows, progressive disclosure and responsive data density; D-072 PROPOSED accessibility/state semantics, contrast tokens and common component contracts; D-073 PROPOSED 15 proof gates and feasibility-gated library/dark/replay/overlay scope. No implied owner approval of exact colour, font, default screen, icon, UI framework, logo or second theme.
R-104 excessive brand decoration/whitespace or density hides operational hierarchy; R-105 low contrast/map-only or drag-only interactions exclude users; R-106 map/list/viewport and workspace state divergence; R-107 live UI misrepresents stale/estimated/paused data; R-108 invalid or destructive commands through ambiguous UX; R-109 theme variants and screen scope or premium grid increase workload/cost; R-110 unlicensed fonts/styles/icons or basemap assets. All open; mitigation as gates, proposed UX/engineering/QA responsibilities. Twelve new opened references, three revisited. No usable Inter specimen text, no selected font asset. No legal trademark, actual map appearance, responsive UI, user testing or full WCAG proof. Next Batch 15 engineering quality and testing, CI/CD, dependency management, code review, test pyramid, observability, benchmark methodology and evidence. See [decisions](../DECISIONS.md), [risks](../RISK_REGISTER.md), [sources](../SOURCE_REGISTER.md), [live state](../../CONTINUATION_STATE.json).


## 10. Progression receipt

Owner 'next' authorises Batch 15 only and accepts bounded Batch 14 research for progression. D-070–073 remain PROPOSED. D-069 remains binding. See [Batch 15](15_ENGINEERING_BEST_PRACTICES_AND_QUALITY_ASSURANCE.md).

## 11. Owner design direction amendment (D-096, 2026-11-28)

Owner: "in terms of aethetics i need us to use the most optimum ways dont be affriad to use libraries and packages the app of front end must not look and feel clique". Interpret "clique" as clichéd/generic. APPROVED direction D-096: distinctive, polished, professional, workflow-specific frontend; deliberately use suitable mature libraries/packages rather than artificially constrain visual or interaction quality for infrastructure simplicity. D-069 remains binding; no palette, theme, brand artwork, package, cost or mock-up approved. Existing local-first, simple genuine login and one-deployable constraints D-084–086 remain. D-085 supersedes historical no-login references in this report. An npm dependency bundled into the frontend need not mean another online service; exact licence, dependencies, local asset rights, maintenance, security and browser performance remain proof gates. No actual installation, implementation or phase advancement authorised by this amendment.

### Proposed frontend composition (D-097)

| Responsibility | First candidates and rationale | Trade-off / proof |
| --- | --- | --- |
| Design system | Radix Primitives + selectively adapted shadcn/ui source, or deeply themed MUI comparator (S-319/320, S-166) | Headless/open component source permits own visual identity; shadcn defaults are not a design. Choose one primitive system, not overlapping frameworks; verify keyboard and component states. |
| Styling | Tailwind CSS theme variables plus semantic CSS tokens (S-324) | Custom typography, spacing, density and status vocabulary; avoid arbitrary per-page styling; CSS modules/native CSS viable alternative. |
| Data tables | TanStack Table (S-321), TanStack Virtual only when measured need (S-322) | Headless state/logic, custom branded markup; implement semantics, sorting/filtering and keyboard alternatives; avoid premature virtualisation. |
| Analytics | Apache ECharts (S-325), custom semantic chart theme and accompanying tables | Linked selections, comparison, consistent units; ARIA support is not complete accessibility. |
| Motion | CSS transitions first, Motion for React selectively for state/panel transitions (S-323) | Respect reduced motion, no decorative continuous animations; measure map/render performance. |
| Iconography | Lucide (S-326) plus original logistics-specific map symbols | Consistent stroke/size, meaningful labels; exact icon licences/attribution pending. |
| Roster and dispatch timeline | Purpose-built CSS grid/SVG timeline with accessible edit form; FullCalendar resource timeline comparator (S-327) | Premium resource features have licence-key requirements; do not assume free usage rights or purchase. |
| Geospatial | Existing MapLibre/PMTiles candidates; deck.gl only where justified by layer/animation benchmarks (B04) | Style and local glyph/sprite/asset rights, GPU, route selection and attribution. |

These are candidates, not approved packages or mandatory combined dependencies. Opened vendor documentation S-319–327 supports capabilities, not comparative runtime performance or confirmed exact-version licences. Lock versions, verify compatibility and rights, test bundle size/render costs and avoid duplicate styling, chart, table or animation frameworks. No CDN, commercial component account or paid package required by default. Prefer local bundled fonts/icons/assets after licence check.

### Signature experience and review gates

Proposed product-specific visual identity: editorial hierarchy, spacious shell with dense operational workspaces, distinctive map cartography and status grammar, one restrained accent and coherent typography/numeric alignment. Avoid generic dashboard mosaics, default library skins, oversized radii, ornamental gradients/glass and stock illustrations unless justified by the design. Design each workspace around real tasks: live map linked to vehicle/route list and inspector; dispatch demand pool, route comparison and validation; roster timeline; journey lifecycle; cost variance; exception queue and simulation controls. Login should be restrained branded entry with genuine local authentication and no external setup. Do not implement only a visually impressive overview and leave supporting screens generic.

Before visual implementation lock, propose two or three coherent visual directions using the same realistic synthetic content; compare against D-069/096, operational clarity, accessibility and feasibility. Owner reviews chosen visual language before detailed component design. Prepare high-fidelity representative desktop views (login, overview/live map, dispatch, roster, analytics, exception recovery) plus component states, compact layouts and keyboard paths. No images or mock-ups produced in this amendment. At implementation verify actual screenshots at 1366x768 and 1920x1080 plus reflow/zoom, consistent tokens and interaction states; check contrast, focus and reduced motion; use actual state and real workflow evidence, not staged static visual placeholders. Measure bundle size and map interaction against NFR-02/03 and G17-06/09, record device/browser and actual results; design review by owner and an independent reviewer if available, otherwise disclose solo review. Preserve B14 gates, all NOT_RUN. Aesthetics is a release acceptance concern, not end-of-project cosmetic polish. Exact design/stack selections remain proposed until approved. Batch 18 must incorporate this amendment and reconcile historical UX/login assumptions. No Batch 18 start implied.
