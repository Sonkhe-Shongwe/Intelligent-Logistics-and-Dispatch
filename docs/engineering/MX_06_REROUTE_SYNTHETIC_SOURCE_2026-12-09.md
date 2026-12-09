# MX-06 | Synthetic reroute continuity source

9 December 2026. Parent [document audit closure](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/commit/daa6632808851fd6c5eadef6ce2f4d5cb00e082a). Existing D238/D248 source authority, D256 acquisition consumed, D246 manual pause. No actual road admission.

Added a read-only projection of a distinct route revision from a paused interior point. The prior committed location and distance, completed shape, vehicle and assignment, non-regressing history (strictly later tick), outstanding stop order and exact order/lot cargo facts are preserved. New route starts at zero local metres, with a distinct anchor identifier, explicit predecessor version and same profile. Reject gaps, immediate geometric reversals, incorrect predecessor, wrong stop sequence, changed custody, stale tick and incompatible stage. The revised total adds already committed metres to new remaining metres, not the abandoned old remaining route. Geometry-only heuristic is not legal road-turn evidence. No material command, persistence, repeated reroute history, stop-boundary or combined handover/reroute support claimed; no data/schema/UI/provider/dependency change.

Direct CI99 private preview reversal marker now requires exactly one fixed matching line and relays it through existing C# controller. No unchanged run replay.

Developer V8 executed exact projection source with adapted test imports and equality adapter, 161 assertions including 19 new reroute cases; all passed. Native Node, C# compilation, full browser and HTTP regression pending on exact changed revision. E4-03/04 potential +2.88 overall pp; earned zero. Actual road admission, external parity/duration, device/provider and release held. Strict R0.

Next: use existing eligible browser CI once for exact changed source; reconcile terminal evidence. No owner build or acquisition.

**CI100 reconciliation:** [terminal PASS](../continuation/BROWSER_CI_100_RESULT.json), native JS 19, direct reversal marker and retained regression observed. Consumed. [Managed counterpart](MX_06_MANAGED_REROUTE_2026-12-09.md) follows; no actual road admission or credit.
