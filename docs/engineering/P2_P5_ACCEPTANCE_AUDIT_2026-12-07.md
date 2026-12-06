# P2–P5 | Evidence-led macro acceptance audit, 7 December 2026

Basis: D238–D240 [phase workflow](../specification/PHASE_WORKFLOW.md), [original requirements](../specification/REQUIREMENTS_TRACEABILITY.md), [Integration CI05](../continuation/INTEGRATION_CI_05_RESULT.json), [Integration CI06](../continuation/INTEGRATION_CI_06_RESULT.json) and exact N/H assertions. CI06 clean compile, 40 retained checks, six national store groups and seven operational HTTPS groups passed; no browser, independent process or physical proof. A macro pass is bounded to its demonstrated functional exit, not a blanket AT pass or deletion of an outstanding original requirement.

| Macro | Disposition | Evidence and remaining gate |
| --- | --- | --- |
| P2-A | Existing PASS | Owner inventory/custody evidence preserved. |
| P2-B | PARTIAL | N01/N04 reference/resource/maintenance integration; direct invalid maintenance, incompatible trailer, credential, duty, overnight and overlap cases pending targeted B01. Preserve FR-06/07/08/12 and role scope gaps. |
| P2-C | PARTIAL | N01/H04/H05 stock and one-order journey; targeted C01/C02 contention, cancellation, split, partial return and receipt replay pending. |
| P2-D | PARTIAL | N03/H03 valid manual plan and stale preview rejection; D01 capacity, conflicting booking and independent fuel oracle pending. Site window, road and broader fuel obligations preserved. |
| P3-A | PARTIAL | N01 national facilities, schematic only, real attributable map and map/list interaction not demonstrated. |
| P3-B | PARTIAL | Artificial scenario lanes, no admitted real routing adapter; degraded map/provider and road suitability remain. |
| P3-C | PARTIAL | N02/H03 same horizon preview; C01 deterministic fingerprint, explicit unserved and cost parity pending. Larger benchmark remains. |
| P3-D | PARTIAL | H03 rejects stale; D01 positive atomic optimiser batch and stale replay pending; broader independent hard-rule, routing and concurrent publication evidence remains. |
| P4-A | PARTIAL | N04/H04 persistent manual steps; actual foreground 1x/10x/60x and scheduler/reconnect evidence pending. |
| P4-B | PASS at bounded macro | N04/H04 demonstrate simulated departure, arrival, accepted delivery, return-to-depot and closure, cumulative trip distance, replay conflict and custody. Vehicle assignment is preserved/versioned. Original FR-10 inspection, route version/position, partial/POD and telemetry obligations remain individually open; no real GPS or real trip claim. |
| P4-C | PASS at bounded macro | N04 actual breakdown, paused telemetry, invalid custody transfer denial, eligible same-depot replacement version, resumed movement and closed delivery. Broader repair/resume, trailer/driver, evidence/reopen and exception lifecycle AT clauses remain open. |
| P4-D | PARTIAL | N05/N06/H05/H07 reopen and isolated restore, H04 replay, H06 revocation; transferred actual offline core and independent-process evidence still pending. |
| P5-A | PARTIAL | N05/H05 persisted order/custody totals; split grain C02 pending, UI filtered denominator and no-data evidence, aligned timestamps/utilisation gaps remain. |
| P5-B | PARTIAL | N05/H05 cost arithmetic, exact retry/stale version; comparative publication/exports and missing/zero denominator evidence pending. |
| P5-C | PARTIAL | Source-only design, contrast samples, no actual browser keyboard/reflow/rendering evidence. |
| P5-D | PARTIAL | CI06 hosted integration passed, larger workload and actual pacing/browser remain. |

Earned change P4 0/4 to 2/4 (50%); P2 remains 1/4, P3/P5 remain 0/4. Original 106 AT clauses, allocations, rights and acceptance gates unchanged; physical owner test consolidated rather than demanded per slice.

Focused successor test source in CiAcceptanceGates.cs covers B01, C01, D01, C02, P3-C01 and P3-D01 on a disposable copy of the existing integration scratch fixture. Six groups pending actual execution. Race checks use independent service connections, not owner DB. No new dependencies, runner or paid service. Next reconcile results and award only supported bounded macro passes; then actual browser, scheduler and larger load evidence, followed by P6. R0.
