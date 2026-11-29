# Hardware-aware feasibility research | M0 supplementary review

29 November 2026. Owner asked to investigate memory pressure, technology choices and resource optimisation before further routing dependency work. This is supplementary read-only D-110 preparation, not a reopened master research batch, approved architecture change, acceptance check or new execution authority. P0.10 remains NOT_RUN, build readiness held. Existing original proof order and conditional D-109 database direction retained. [Live state](../../../CONTINUATION_STATE.json) owns the next task; [scorecard](../../PROJECT_STATUS_CURRENT.md) owns engineering acceptance. 

## Observed baseline and research implications

[Owner Windows/WSL inventory](M0_TARGET_INVENTORY_RECEIPT.md): 7.8 GiB usable RAM, i5-1135G7 4 cores/8 logical processors, Iris Xe, previous 141.26 GiB free disk; recent available RAM 0.69–0.89 GiB. Owner reports 2 GiB idle threshold not practical, also encountered in PilotODIN. WSL2 Resolute successfully started for lightweight diagnostic with guest 3.7 GiB total, 3.1 GiB available; not extra host RAM. No heavy local build or physical joint-load result. Prior G17-09 target retained until reviewed, not silently waived. 

Candidate architecture in [system design](../../specification/SYSTEM_DESIGN.md) already specifies one C#/.NET 10 modular monolith, precompiled React/TypeScript/Vite frontend, Node build-time only, SignalR, conditional PostgreSQL 18 with patched SQLite fallback, Valhalla candidate, native OR-Tools candidate, MapLibre and discrete-event scheduler. Existing research recommends no microservices, duplicate UI runtime, mandatory Docker or separate Python backend. Optimise system architecture and data/algorithm allocation before language rewrites. Proposed: bounded graph tile caches, disk-backed inputs, one initial worker, on-demand solver/routing with bounded concurrency, one reusable map, visible tile rendering and virtualised tables, bounded snapshots/events, dense numeric matrices without unnecessary full geometry, measured memory/paging/latency. These are hypotheses, not verified budgets. Cloud heavy compilation/graph preparation subject to specific R0 authority; lightweight owner-local checks meaningful; normal runtime should not require development toolchain. No new build or proof approved.

## Supplementary research agenda

| Topic | Disposition |
| --- | --- |
| 1. Lightweight routing engines | Reviewed at source level; [Itinero 1/2 and Valhalla comparison](P0_C_ROUTING_CONTROLLED_SOURCE_BUILD_DESIGN.md#11-hardware-aware-routing-alternatives-29-november-2026). Valhalla conditional preferred, cache tuning proposed, not executable clearance or measured advantage. Itinero 1 limited truck constraints; Itinero 2 alpha and direct weights matrix not implemented. |
| 2. SQLite vs tuned PostgreSQL | Next read-only topic. Start with [actual P0.08 receipt comparison](P0_B_PROVIDER_COMPARISON.md), not a rerun; compare memory/transaction/concurrency/spatial/hosting trade-offs against hardware and D-109. No engine switch inferred. |
| 3. Native vs virtualised execution | Pending; use actual WSL inventory and distinguish build-time vs runtime. |
| 4. MapLibre vs lighter mapping alternatives | Pending; retain regional offline, 150 assets/100 routes and actual rendering gates. |
| 5. C# runtime/deployment optimisation | Pending; workstation/server GC, heap limits vs native allocations, profiling, published runtime compatibility. |
| 6. Memory-efficient algorithms/data structures | Pending; matrix dimensions, cache version/eviction, solver memory/concurrency and geometry lifecycle. |
| 7. Discrete-event simulation | Pending; bounded event state, durable checkpoint and correctness. |
| 8. React vs lighter frontend alternatives | Pending; actual map/browser and rendering workload matters more than framework marketing. |
| 9. Joint resource budgets/benchmark design | Pending; physical Windows private/working set, commit, paging, CPU/GPU, disk and responsiveness, matched workloads, separate peaks vs concurrent system measures. |

One of nine supplementary topics reviewed; this is research routing, not engineering acceptance or an addition to original 19/19 research closure. No binding sequence change. Do not repeat P0.08 or exact inspector suite unless changed evidence justifies it. B1 remains held on exact advisory/rights/signed inputs and R0 resource/retention. If new evidence justifies a practical bounded route, present specific owner decision; no acquisition, installation, build, CI, graph, PBF, production, M1 or paid action under this review. 
