# Consolidated owner-local acceptance | P6 preparation

D240/D243 integrated walkthrough, not a passed receipt or release approval. Paused pending coherent R1–R3 delivery and hosted reconciliation. Resume only when [live state](../../CONTINUATION_STATE.json) directs. [Experience specification](../specification/MAP_FIRST_EXPERIENCE.md) governs the next rehearsal. Current hosted packaging verification is reconciled in [Integration CI20 PASS](INTEGRATION_CI_20_RESULT.json). Begin with the [handoff](P6_LOCAL_HANDOFF_AND_RELEASE_READINESS.md); complete A before any B or C transactions. Use the existing canonical checkout and private data; no reset, forced checkout, second workspace, UAC change, certificate installation, account creation or paid path. Record actual starting balances, counts and IDs; hosted fixtures are not the owner's current state. Do not share credentials, private paths or raw database/log content.

## A. Build and startup

- Stop the previous process normally (Ctrl+C); inspect and preserve all owner changes in GitHub Desktop; fetch and fast-forward main only if safe. Check latest live state and successful hosted result.
- Run Build.bat in the canonical checkout. Require BUILD SUCCEEDED and a new canonical publish executable. If it fails, retain candidate/archive and report the error; do not launch stale output or alter data. No new SDK or NuGet acquisition. Map staging is optional; note its result.
- Open the canonical RecoveryProof.exe via Explorer, or the command in [local workflow](LOCAL_DEVELOPMENT.md). Require READY and navigate to https://localhost:53130/ using ordinary browser and existing certificate/account. If certificate, permission or port check fails, record the HELD stage; no workaround or new trust change.
- Confirm genuine login opens the control tower, national map or explicit degraded view, five primary areas, reference counts and existing inventory/history; compare with previously committed facts, not hosted numbers. Close/reopen and confirm persistence and login. No password screenshots.

## B. Integrated workflow and evidence

Start with the control tower and map, then complete demand-to-dispatch-to-journey. Inspect supporting reference and stock data as context, not a sequence of unrelated administrative screens. The table is an evidence checklist, not mandatory navigation order.

| Check | Action and expected observation |
| --- | --- |
| Directory | Inspect employees, facilities, fleet, customers; full counts when authorised; role/category/status/model/portrait filters and reset; stable IDs and initials. Optional imagery not installed. |
| Custody | Select an existing active warehouse/lot; record baseline cases and reserved/free quantities. Execute a small authorised new transfer or receipt only if needed for the walkthrough; verify conservation/reconciliation and duplicate protection without replaying historical commands. |
| Planning | Choose an eligible existing reserved order with current shift/resource coverage. Inspect comparison, exact-pair estimate, unserved cases, demand gaps and fuel assumptions. Publish a new eligible plan only with explicit in-app confirmation; verify allocated stock and no overlap. If no eligible case, record unavailable and do not force. |
| Map (inspect first) | Confirm central map/default local renderer if available, compact KPI strip, location/journey selection, coordinate/schematic fallback, unknown positions and contextual detail. Optional user-initiated OpenFreeMap only within D241; record actual provider/degraded state. No routing requests, key or fabricated geometry. |
| Journey | Select the new or otherwise authorised active journey from central map or accessible list. Advance using shared foreground clock, inspect committed marker/selection, 1x/10x/60x timing as available, pause and resume. Record committed tick/distance and custody; never confuse simulated location with GPS. |
| Recovery | Use a new eligible simulation incident only if needed; record delay or breakdown, repair/rescreen and validated handover where eligible. Verify assignment, remaining cases, and closure or continued valid custody. Do not replay a prior operation. |
| BI | Filter by facility and lot, inspect order/journey/cost/recovery parity; export CSV to a private location. Confirm unknown cost stays unknown and estimates labelled. Only record a cost version if intentionally confirmed. |
| Offline | Pause simulation; leave local host running. Disconnect ordinary internet connection only via normal user action, not adapter/security manipulation. Refresh local core and note actual connectivity indicator/degraded map. Inspect committed facts, sign in/reopen if feasible, reconnect normally and refresh. Do not claim outage if not observed. |
| Backup | In Journey simulation select Create and verify backup and confirm the two private copies. Require verified isolated restoration, live database unchanged. Do not replace the live DB or disclose raw files. |
| Security | Sign out and verify protected screens/rows clear; sign in again. Verify read/refresh and denied state without attempting unauthorised real access. |

## C. Rehearsals and record

Run two coherent demonstration rehearsals only after the appropriate local functionality is verified: (1) order/optimisation/publication/accepted custody/BI, (2) journey incident/recovery/persistence/backup/degraded geography. Use existing authorised or newly selected demo transactions; no requirement to replay consumed writes. For each test record PASS / FAIL / NOT_RUN, source HEAD, observed state or values, exact safe error code, and limitations. Keep screenshots free of private credentials or sensitive paths; portfolio asset/rights and final release approval remain separate. An owner walkthrough is evidence, not automatic certification of all original requirements.

[Current scorecard](../PROJECT_STATUS_CURRENT.md) | [Phase workflow](../specification/PHASE_WORKFLOW.md) | [Local workflow](LOCAL_DEVELOPMENT.md)
