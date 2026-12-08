# Package 02 | Technical audit entry and evidence boundary

8 December 2026. Exact basis d8ce81a3f0afa2845f81b7ace3372c2c3b7ed97c, application subtree dbfc0141547c97c733fef78246fa1aec7009c8e8. Package 01 D4 closed at bounded scope. This is the first read-only technical audit checkpoint, not a completed application audit, acceptance decision or new architecture authority.

## 1. Actual source and architecture

Complete untruncated Git tree: src/ has 58 tracked files and 1,105,721 bytes, including 36 C# files; all are under LaPioche.Recovery. Five existing workflow files and 39 scripts. No separate tests/ tree; test fixtures, C# CI drivers, browser harness and JavaScript unit-like checks live beside application source and in scripts. These are physical repository counts, not effort or coverage metrics.

- RecoveryProof.csproj pins .NET 10, win-x64, framework-dependent publishing, locked restore, warnings as errors and NuGet audit; framework Identity/EF Core and SQLite references are retained. Program.cs (551 lines) configures Identity and local HTTP routes; protected operations use authorization, material routes take antiforgery parameters. Static inspection does not prove every route's permission, CSRF or transaction guard.
- Domain-specific source files separate dispatch, inventory, shipments, multi-stop execution, simulation, costs, analytics, resources, backup and local recovery. Preserve that modular monolith; no evidence justifies a second frontend, microservice, database or native solver.
- Web shell consists of index.html (78,265 bytes), ui.css (69,955), ui.js (208,843; 2,069 lines, 166 top-level function declarations matched), map module and isolated request/projection helpers. The core UI remains a large integration point; target coherent journey/context and command boundaries, not an arbitrary file-size split or framework rewrite. The 28-line request helper protects generation freshness and treats stale write results as unknown; the 206-line projections helper separates snapshot-derived values from DOM/transport. Reuse both and preserve exact contracts.
- Geometry in the inspected projections uses linear interpolation between resolved scenario endpoints. It is not road routing. D245 admission HOLD and D246 temporary sequencing deferral remain; no road or GPS claims.
- Latest icon delta creates original SVG paths with aria-hidden=true and focusable=false beside existing labels. No new asset or dependency. Source intent is reasonable; runtime focus, wrapping, actual render and retained routes are unverified at this revision.

## 2. Evidence reconciliation

| Earlier exact test | Actual current non-document delta | Interpretation |
| --- | --- | --- |
| [CI80](../continuation/BROWSER_CI_80_RESULT.json) ce8302db71aa4ab2385780cc80f5a5bf25bc3bc0 | ui.css +6 lines; ui.js +24 lines | Browser compile and 64 contract cases / 48 groups passed at earlier revision, including 503/409 ledger fault recovery; 21 generated captures not newly reviewed. Current icons need verification. |
| [IC24](../continuation/INTEGRATION_CI_24_RESULT.json) 4db08df7285db6f541c457ad5495aab4cab04285 | Same UI delta, plus CiShellBrowser.cs +2 and ci-shell-browser.mjs +17 for ledger tests | Core publish/native parity and independent process recovery verified at earlier revision. No current-source full physical or release proof. |

No application source changed during Package 01 or this audit entry. The current browser harness has 1,399 lines; the C# wrapper has 282. Existing browser probes explicitly distinguish 320/683 CSS-pixel reflow from actual user-agent zoom; sampled core contrast, focus, reduced motion and bounded keyboard probes already exist. The wrapper requires the ledger, keyboard, contrast and scale markers. Do not relabel emulated widths as browser zoom or scripted time as human performance.

## 3. Acceptance and priority boundaries

Original 16/23 (69.5652%), Pinnacle 26/40 weighted 63.20%, combined 67.019130435%, historical P0 18/20. Current P3 2/4; E1/E2 3/5 each; E4/E8 0/5. No score movement. All 106 requirement IDs and 40 activity rows retained; this entry does not audit every clause's implementation.

- Developer-verifiable work: E2-04 (+0.96 overall pp potential) actual zoom/control contrast and accessible state coverage; E8-02 (+0.80) representative integrated keyboard workflow; E1-04/E8-01 (+0.80 each) matched scripted task counts, errors and entries as useful partial evidence only. Combine with actual icon render, retained routes, context continuity and end-to-end tower/dispatch/journey/analytics workflow. Evidence must match each criterion, including human evidence where required.
- Material routing hold: E4-01 through E4-05 (+7.20) and P3 A/B (+5.217391) remain held or open. Synthetic route fixtures are not an admitted engine, directed SA geometry or device proof. No new acquisition or traffic.
- Human and physical boundaries: E2-05, E8-03 through E8-05, P4 D, P5 D, P6 A/B/C; retain partial A1/A2 evidence, no routine owner testing before end-stage. E1-05 unresolved material decisions remain; no unapproved scope change or release.

## 4. Next audit work and verification

Continue read-only requirement-to-source and test mapping for the 106 original IDs and remaining Pinnacle activities, including transaction/permission/custody and error paths; sample domain modules and independent test oracles rather than infer implementation from filenames. Then prepare one coherent demonstration-first verification/improvement package (map context, primary task, table drill-down, accessibility) using existing source and approved R0 browser lane. Inspect actual captures. No redundant run solely for a minor icon change if it can be grouped into meaningful tests. Do not award credit until exact acceptance evidence exists. Preserve history, owner data, route keys and material boundaries. No new CI or owner action in this initial audit checkpoint. R0 additional expenditure; no billing ledger inspected.

[Scorecard](../PROJECT_STATUS_CURRENT.md) owns acceptance; [live state](../../CONTINUATION_STATE.json) owns task; [consolidation closure](../continuation/DOCUMENT_CONSOLIDATION_PLAN.md) owns Package 01 result.

## 5. Bounded clause mapping and first correction

[106-ID source/oracle index](PACKAGE_02_REQUIREMENT_SOURCE_INDEX_2026-12-08.md) now maps every original row with unchanged scope and explicit evidence limits. Reviewed actual B01/C01/C02/D01/P3 C01/D01 assertions, transaction and domain guards, scope/CSRF routes, recovery and directory constraints; other related oracle markers indexed at narrower inspection scope. Findings include missing full Finance field-level role proof, exact physical dimensions/conversion and fuel reference fixture assertions, complete incident lifecycle, general scoped reset, broader provenance and rights evidence. These are audit gaps, not automatically defects or new scope. Actual road restrictions/admission held.

The tower selection controls were physically after the contextual action in DOM order, creating backward keyboard traversal after selection. Move the existing controls before the focus card without changing IDs, values, handlers, confirmation, API or permissions. Bind Settings icon during creation by semantic group rather than positional summary index; make decoration idempotent. Add exact 12-link/one-settings-icon contract and trusted Tab/Enter from selected journey to exact journey desk, with before/after server snapshot parity and no confirmation. Existing retained browser suite and captures remain required. Adapted JS parse PASS (not exact Node/C# runtime). No dependency or material command. Next CI81, actual render review; real browser zoom/full keyboard journey and human evidence still held. No score movement.

## 6. CI81 evidence and next correction

[CI81](../continuation/BROWSER_CI_81_RESULT.json) first-attempt PASS on exact 86c210392403b803dffe8e91644c92af29c31fad; both new demo markers, retained 64 contracts/48 browser groups and 21 captures. Reviewed four actual JPEG renders (default/active/location tower and planning comparison). Decorative icons and selection-before-context appear as intended. Default 1366x600 planning action falls below first viewport after exception inbox. Move the retained action before inbox, visually demote it during location/journey selection, emphasise available location review. Retain all stable IDs, routes and existing read-only navigation. Add first-view checks at 1366/1024x600, no implicit approval or planning/simulation mutation, trusted Tab/Enter location drill and exact analytics focus. Existing journey parity and all previous tests retained. Adapted JavaScript parse PASS; exact runtime pending CI82. No acceptance award, actual user-agent zoom/full keyboard/human/physical/rights/routing gates held.

## 7. Independent dispatch oracle preparation during CI82

CI82 remains isolated at its requested earlier HEAD. Prepare a separate synthetic fixture copy in existing integration suite: simultaneous competing publication on same truck/driver across two orders must commit exactly one and preserve both reservations and physical custody; same order across two trucks must reject over-allocation. Assert original 560 km / 32 L per 100 km / R22 per litre yields 179200 ml and 394240 cents; later R23 assignment yields 412160 cents without changing original price or BI planned estimate; measured actual remains unknown. Zero price fails input validation without creating a plan. Cancellation preserves historic rows and releases only plan allocation. Three new markers, original six gate groups untouched. No actual road or missing-price estimate behaviour claimed, no production source/schema or acceptance change. C# runtime NOT_RUN; next eligible integration or milestone lane only after terminal reconciliation of CI82.

## 8. CI82 consumed and independent lane routing

[CI82](../continuation/BROWSER_CI_82_RESULT.json) first-attempt PASS, exact earlier application tree, 64 contracts/48 browser groups and 21 captures. Four actual tower images inspected: 1366x600 and 1024x600 planning action visible above inbox, selected-location action green with neutral planning action, active journey action visible. Both new demo markers PASS with retained server-state and no implicit approval checks. Current application difference consists only of independent integration test additions described in section 7. Route IC25 for three dispatch markers and existing integration/process checks; no duplicate browser run. No new score or owner action. Actual zoom, full representative keyboard, human/physical and routing gates remain.
