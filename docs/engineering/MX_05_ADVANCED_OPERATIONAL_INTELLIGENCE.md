# MX-05 | Advanced operational intelligence

8 December 2026. D238/D242/D243/D244 standing authority, R0. MX-04 complete; E7-01/E7-02 retained. E7-03/E7-04/E7-05 remain unaccepted.

## Outcome projection source

Audit: existing analytics read is one consistent server snapshot, with order, journey, stock and breakdown grains separated. Existing planned fuel totals include non-cancelled plans whereas accrued fuel totals include tracked journeys; those unlike cohorts are not directly comparable. Existing custody tiles show reserved as a subset; recovery summary includes event counts and percentiles. Preserve original metrics and controls.

Added a pure `intelligenceOutcomes` projection to the existing frontend module. Fuel comparison uses only the same closed journey IDs with finite nonnegative planned/accrued cents and recorded metres; one consolidated route counts once, no stop fan-out. Display paired coverage over closed journeys; no actual expense or savings claim. Recovery bars count resolved/open breakdown records, not unique vehicles or journeys, with virtual-time provenance. Custody composition separates reserved and unreserved site stock from lot-filtered workspace transit/customer pools; denominator is displayed package quantity, explicitly not a depot total. Unknown/empty states are not rendered as measured zero fuel; access loss clears outcomes and basis text. Existing KPIs, scope, raw exports and transaction routes unchanged.

Six new and twelve retained persisted projection assertions passed in adapted JS harness. UI and import-adapted browser controller syntax passed. CI65 adds multi-stop paired fuel and breakdown event-grain browser assertions and empty/unavailable clearing. Existing 17 allowlisted captures retained; new cost/recovery chart actual captures not yet requested/reviewed. E7-03 visual review, E7-04 explicit paired cohort drill/export and E7-05 broader normal/stale/scale independent reconciliation still held. No production API/schema/dependency or expenditure change.

## CI65 disposition and paired workflow

[CI65](../continuation/BROWSER_CI_65_RESULT.json) exact source PASS, 33 focused checks including six outcome cases, 48 retained browser groups, three server oracles, positive multi-stop paired fuel and recovery event grain, empty/unavailable state assertions, 17 retained captures. Actual new chart renders not yet reviewed. No acceptance movement.

Added one contextual paired review disclosure and comparison CSV action within existing cost panel. The same projection IDs determine rows and export; export includes journey type, origin/lot IDs, paired estimates in R, simulated km, snapshot UTC, virtual tick, facility/lot filter and estimate provenance. Existing general trip table and export remain unchanged. Review is read-only, exact focus and confirmation reset; empty comparison disables review and permits header-only CSV; unavailable/access loss clears rows and disables controls. No new data or write. UI and import-adapted browser syntax parsed. CI66 asserts positive multi-stop exact route and amounts, focus/confirmation reset, unchanged facts and empty/unavailable state. Four bounded allowlisted synthetic multi-lane images added: positive cost desktop/narrow, recovery/custody desktop. No actual render or C# compile yet. Remaining E7-05 scale/stale independent reconciliation held.
