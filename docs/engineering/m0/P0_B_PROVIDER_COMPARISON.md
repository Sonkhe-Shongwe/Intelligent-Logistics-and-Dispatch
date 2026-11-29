# P0-B | P0.08 decision-ready provider comparison

29 November 2026. Bounded M0 comparative evidence under D-106/107/108, not a production stack decision. No rerun, new native installation, acquisition, host provisioning or Identity execution. Both actual provider proofs use the same pinned synthetic fixture SHA256 e6e6bd867d5cfe745aabd9da5c7c5c7061fadc233cad91d4f1e28823edddcb12, standard public hosted Windows x64 image 20261123.321.1, SDK 10.0.404, .NET 10.0.15, EF Core 10.0.15 and two-worker races. Separate disposable jobs, not paired timing trials on one physical computer. No owner-laptop performance claim.

| Measure | PostgreSQL | SQLite |
| --- | --- | --- |
| Exact run / job / attempt | 46216078499 / 141200406450 / 1 | 46197840903 / 141143007067 / 1 |
| Engine / managed provider | PostgreSQL 18.7 / Npgsql 10.0.4.0 | SQLite 3.54.1 / EF Core SQLite 10.0.15.0 |
| Shared DB01–09 | 9/9 PASS | 9/9 PASS |
| Additional repeated race pairs | 15/15 PASS | 15/15 PASS |
| Managed harness elapsed | 9702.7907 ms | 1560.5967 ms |
| DB02 stock race case | 236.25 ms | 65.7497 ms |
| DB03 reservation case | 720.7441 ms (includes direct trigger race) | 109.173 ms |
| DB05 idempotency case | 385.4267 ms | 32.2818 ms |
| DB08 backup | 232.738 ms | 3.8427 ms |
| DB08 restore/reopen and verification | 209.3982 ms | 3.2618 ms |
| DB09 repeated cases | 4643.3541 ms | 352.9458 ms |
| Managed process peak working set | 111603712 bytes | 77750272 bytes |
| Separate server working set (single snapshot) | 17735680 bytes | Not applicable |
| GC reported available memory | 17174360064 bytes | 17174360064 bytes |
| Disk observations, different boundaries | 409978649 cluster bytes; 897182846 native total disk bytes; 14314 backup bytes | 1810432 final database file bytes |
| End-to-end proof | 92.593 s | 28.999 s |
| Owned cleanup | verified | verified |

Sources: [PostgreSQL exact receipt](P0_B_POSTGRESQL_RUNTIME_HANDLES_RECEIPT.json), [stage records](P0_B_POSTGRESQL_RUNTIME_HANDLES_STAGES.json), [SQLite exact receipt](P0_B_SQLITE_RUNTIME_CI_RECEIPT.json), [SQLite proof review](P0_B_SQLITE_RUNTIME_PROOF.md), [common fixture](../../../proofs/m0/database_fixture.json). [PostgreSQL run](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/actions/runs/46216078499); [SQLite run](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/actions/runs/46197840903).

## Correctness and trade-offs

Both independently enforce scoped foreign keys and nonnegative stock; two stock writers allocate 70 units from 100 with one commit/one shortage, final 30 and ledger -70; overlapping commitments produce one commit/one conflict; same-payload commands return the same receipt with one effect and conflicting payloads fail; injected mutation and migration failures roll back; exact integer cents/time/virtual tick roundtrip. DB08 canonical digest FBF07E9D875CA23E9B0B81FDA543AAA338E976905062C5EECCF1645DB639525E matches across both, and independent restored state is verified. DB09 uses five repeats each of stock, reservation and idempotency races; connection reopen is not full application or service recovery. PostgreSQL additionally verifies database-owned direct overlap trigger race, server identity, loopback, SCRAM and durability. SQLite requires short serialised writes and appropriate per-connection foreign keys, patched native WAL and backup controls; PostgreSQL supports concurrent transactions and scoped row/resource locking with additional operational responsibilities.

SQLite is measurably lighter and quicker for this small fixture in this runner lane; the durations are single observed case/harness times, not a benchmark distribution or throughput measurement. PostgreSQL requires separate engine/process, bootstrap, authenticated lifecycle and native distribution; SQLite is embedded and simpler to launch, persist and recover locally. The PostgreSQL disk boundaries include cluster/native distribution while SQLite final files are not equivalent; do not compare them as a precise ratio. Separate server snapshot and managed peak cannot be summed as a simultaneous system peak. Whole-proof time includes different input and setup work. No 30/300/1800 rate, paging, sustained throughput, UI responsiveness, physical 8 GB joint load, PostGIS, full app recovery or remote parity proof. Full G17/G18 gates remain unearned. PostgreSQL compact build log contains NU1605 token despite successful build and locked restore; underlying full warning text is not independently available. Retain for further dependency review; no production security/redistribution clearance. Node 20 checkout-action deprecation warning likewise does not invalidate this completed run but needs review before new activations.

## Recommendation for owner decision

Recommend PostgreSQL 18 as the conditional single-engine direction if local plus potential hosted operation remains a priority (D-104); it satisfies the bounded correctness cases and supports one engine across local and potential compatible hosted PostgreSQL. No PostGIS or host approved; actual remote compatibility, quota and R0 entitlement remain open. The choice is conditional on physical joint-load/resource proof, safe owner-local installation/lifecycle and release rights. If local setup/physical headroom fails or optional hosting is deferred and simpler local operation is prioritised, choose patched SQLite 3.54.1 as the evidenced fallback. SQLite is not a weaker correctness result for this fixture. Do not implement both engines, provision hosting or silently change scope. Owner must explicitly select the candidate and separately authorise bounded P0.09 Identity acquisition/execution on that engine; preparation authority is not execution authority. Production implementation and M1 remain unauthorised.

P0.08 comparison completed at declared hosted-equivalent provider/RID scope per cloud workflow and phase workflow; it is a decision-ready recommendation, not provider selection or physical-machine certification. Award one five-point check, not repeated credit for provider tests. P0.14 and P0.19 remain separate; all full G17/G18 acceptance remains open. R0 additional expenditure expected for the already completed standard public runner logs-only runs, not account billing audit.
