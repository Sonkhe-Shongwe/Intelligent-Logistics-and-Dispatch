# MX-06 / MX-07 | Matched memory baseline

8 December 2026. Exact pre-instrumentation basis 9a5a3997e3e0c4e3fe738675de0b067f22b3f169; production app unchanged. CI09 structural PASS consumed in [receipt](../continuation/DOCUMENT_HEALTH_CI_09_RESULT.json). Strict R0, no new dependency, no changed acceptance criteria.

## Test-only baseline

Existing scale browser fixture: 450 staff, 151 fleet records, 100 active journeys, 25-row board, local geographic map, 1x/10x/60x committed pacing, analytics oracle and logout. Fixed renderer samples at anonymous, authenticated, directory, fleet, map, each pace, analytics and logout. Chrome CDP Runtime.getHeapUsage used/total JS heap bytes and Memory.getDOMCounters documents/nodes/listeners; no forced GC. The existing C# parent/host records private bytes, working set, approximate managed live bytes and cumulative managed allocation before/after the scale browser; allocation delta covers the whole test interval. Bounded numeric relay only; existing functional and visual checks retained. Compare same image, fixture, stage, viewport, runtime and browser version. No raw child output or user data. No production changes. Adapted JS syntax parsed; actual Node/Windows compilation and runtime NOT_RUN until CI72.

These are hosted comparative samples, not whole Chrome RAM, GPU, OS headroom, peak allocation traces or owner-machine evidence. Host counters include test harness activity; working set is not private bytes. No inference of physical memory fit. No new credit for instrumentation; combined 67.019130435%, original 16/23, Pinnacle 26/40 weighted 63.20%. Next: consume CI72, then optimize demonstrated eager read/render cost with matched parity and repeated samples. Physical E8-03/P5-D and D245 road admission remain held.
