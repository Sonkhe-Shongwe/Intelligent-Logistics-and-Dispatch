# P3/P4 | Preserve active journey geography on refresh, slice 22

## Diagnosis

Browser CI15 failed at M02 / MULTI_GEO_TICK_15 after M01 and the initial tick-zero geographic assertion. The actual job log has no rendered-state payload; source tracing identifies a concrete lifecycle defect. Both manual clock advance (submitSim) and multi-stop actions call show(), which calls loadGeography(). Its unconditional clearGeography() invokes closeJourneyGeography(), destroys the MapLibre instance, hides the panel and removes rendered data before loadSimulation() receives committed facts. The foreground pacing path uses loadSimulation directly, which explains why prior scale pacing did not exercise this refresh defect.

## Functional correction

Preserve the open journey renderer and last committed overlay during an authorised network refresh, explicitly label the overlay as refreshing, invalidate the optimiser preview as before, and update the existing renderer with the next committed simulation snapshot. Network read errors still use clearGeography; permission denial/logout, navigation away, offline handling, and explicit close retain their existing teardown paths. No automatic provider activation, business-rule, data, custody, coordinate, map renderer or dependency changes.

Strengthen M06's existing geographic oracle with open-panel/canvas checks, separate moving/paused failure codes and bounded synthetic diagnostics (expected tick/leg/position and actual renderer revision, point count and selected marker). All prior movement, assignment, filter, custody and independent server assertions retained. No assertion tolerance relaxed.

Verification: source-path diagnosis only at this checkpoint; hosted Browser CI16 required. Physical offline, live basemap and full routing remain unverified. No macro acceptance change. R0, existing lane only.
