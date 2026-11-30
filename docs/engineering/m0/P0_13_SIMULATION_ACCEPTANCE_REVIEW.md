# P0.13 | Bounded disposable simulation acceptance review

30 November 2026. Combined evidence reviewed against the original [S01–10 contract](P0_C_SIMULATION_RECOVERY_PREPARATION.md), [scorecard](../../PROJECT_STATUS_CURRENT.md) and [D-142 scope](P0_ENGINEERING_EFFICIENCY_REVIEW.md#17-d-142-conditional-s10-integrated-simulationbrowser-proof-proposed-not-yet-approved). Earned P0.13 PASS at disposable synthetic feasibility scope only; 5 points once. P0 10/20 (50%), P0-C 1/5; owner package/phase signoff remains separate. No M1, production provider selection, release, physical or local-offline approval.

| Original case | Combined evidence | Disposition |
| --- | --- | --- |
| S01 | D-122 persisted same-tick order, past/cascade guard and manual boundaries | PASS at bounded fixture scope |
| S02 | D-122 virtual clock + D-124 actual 1000s at all three speeds, 15 consumed, 13 accepted, explicit pause/step, identical digest | PASS |
| S03 | D-122 actual child exit after debit before commit and rollback/one transfer | PASS |
| S04 | D-122 actual child exit after transfer commit, no repeat | PASS |
| S05 | D-122 actual child exit after delivery and after durable consumer stand-in send; D-141 real authenticated duplicate/catchup and durable no mutation | PASS at combined bounded scope, not real process-crash-plus-live-transport in one test |
| S06 | D-122 stale fence, scoped idempotency and invalid allocation; D-124 frozen T1 stale plan and stock/resource oracle | PASS |
| S07 | D-122 actual staged-checkpoint interruption, corrupt/version manifest rejection | PASS |
| S08 | D-122 isolated backup restored child restart; D-142 actual load backup and continued equality | PASS |
| S09 | D-141 7/7 real authenticated transport cases, 13 facts/digest, snapshot/live race; D-142 actual browser reconnect, overflow/expiry/epoch recovery and renewal | PASS |
| S10 | D-142 three actual full sustained foreground integrated lanes, durable facts, explicit retention, read/write/WAL metrics and restore | PASS |

[D-122 receipt](P0_C_SIMULATION_D122_PARTIAL_RECEIPT.json) internally asserts child exits and canonical checks; raw per-fault digest/exit fields were not emitted, so do not claim independent raw-ledger enumeration or power-loss proof. [D-124 receipt](P0_C_SIMULATION_D124_FULL_PACE_RECEIPT.json) records full trace, canonical state and ledger across modes. [D-141 receipt](P0_D141_SPLIT_TRANSPORT_RECEIPT.json) records 7/7 cases and transport digest; all three D-142 T1 digests match the D-124 and D-141 digest 93b0858f19d0382972011789e84e3c15dacb34da4886df0fdb8f85d75a23ea24. D-127 DB-only 60x duration 1799.9955714s qualification retained; superseded for integrated sustained scope by actual 1800.0062458s, not retroactively upgraded.

| Speed | Warm seconds | Measured seconds | Observations measured | Measured groups | UI actions p95 ms (100 each) | Visible update p95 ms | Max due batches |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1x | 300.0023761 | 1800.0036517 | 54000 | 60 | 30.4 | 29 | 0 |
| 10x | 300.0017433 | 1800.0033244 | 540000 | 600 | 29.1 | 35 | 0 |
| 60x | 300.0026822 | 1800.0062458 | 3240000 | 3600 | 29 | 25.2 | 0 |

[1x](P0_D142_S10_LOAD1_RECEIPT.json), [10x](P0_D142_S10_LOAD10_RECEIPT.json), [60x](P0_D142_S10_LOAD60_RECEIPT.json). Total 3834000 measured observations, 4260000 including warm-up, 4260 measured durable groups, 300 actual measured filter/select actions. All lanes 150 latest/1800 retained rows, zero surfaced busy/locked exceptions and due-batch backlog, independent final/restore/continuation equality; no lost committed facts in fixture. UI timing is receive-to-next-frame local proxy and actual action feedback, not cross-clock or map/network end-to-end latency. Deliberate recovery/resync and expected latest-state coalescing are distinct from lost durable events. G17-04/08 applicable disposable feasibility slices evidenced; full production G17/G18 gate count stays zero. No actual routing/map/solver, physical joint load, full business production workload, power-loss or statistical repeatability proven. Standard public runner R0 eligibility, no billing audit. Do not rerun sustained lanes absent a material regression or new authorised milestone. Preserve all historic failures, qualifications and disarms.

Next: prepare bounded P0.15 actual browser zoom closure using existing reviewed tooling under D-138 A2 scope if permitted and feasible; no new acquisition. P0.10–12, P0.14/19 and P0-E remain separately held or open. No execution issued at this acceptance checkpoint.
