# P0-B | Database and Identity feasibility plan (proposed)

P0-A engineering acceptance 5/5; owner package review pending. P0-B remains 0/4 (0%), P0.06–09, M0.3–M0.4. This plan prepares the next bounded package, not authorisation for installation or execution. D-104 candidate ranking: local PostgreSQL/PostGIS first for comparison, patched SQLite alternative, one eventual engine preferred; neither selected. D-085 genuine simple local username/password login. [System design](../../specification/SYSTEM_DESIGN.md), [G17 catalogue](../../research/17_FEASIBILITY_PROOF_CATALOGUE.md), [G18-02 addendum](../../research/18_DELIVERY_COST_AND_SYNTHETIC_ASSET_ADDENDUM.md), [logical model](../../research/10_LOGICAL_DATA_MODEL.md) and [verification](../../specification/VERIFICATION_AND_SECURITY.md) govern proof.

| Step | Proposed work | Evidence / hold |
| --- | --- | --- |
| B1 | Read-only tool/service/version inventory (PostgreSQL, SQLite native/provider prerequisites) and review official compatible .NET 10 provider versions, patch status, licences, acquisition path and costs | No global install; PATH absence not proof of absence; explicit acquisition/setup authority if required |
| B2 | Freeze common synthetic fixture and negative/concurrent expectations, including scoped keys, non-negative stock ledger, half-open commitments, payload-hash idempotency, integer cents, UTC/virtual time, atomic rollback and isolated restore | Same data and acceptance for both candidates; review exact dependencies and fixture before execution |
| B3 | P0.06 actual PostgreSQL target proof via disposable database/provider, scoped constraints, simultaneous stock/overlap conflict, duplicate/conflicting command, rollback and isolated restore | Native engine/service changes or extension installation only after applicable explicit approval; no cloud or real data |
| B4 | P0.07 actual patched SQLite loaded native version through intended .NET provider; FK, migration/rollback, same race/interval/idempotency/restore fixture | Prior Python receipt is partial only; no WAL claim without patch and actual tests |
| B5 | P0.08 comparable measured target results: resource use, concurrency, restore, schema complexity, limits, local/remote portability and one-engine recommendation | Separate binding owner selection; no invented comparison or remote entitlement |
| B6 | P0.09 disposable ASP.NET Core Identity proof: seeded fictional credentials generated locally, valid/invalid login, role/workspace denial, direct API/CSRF, throttle, logout/expiry/session and applicable WS denial | No secret in repo or logs; no external login, production users or deployment |

Measure actual duration, available/peak memory where feasible, paging and disk; baseline minimum available RAM observed in P0-A 0.606 GiB warrants sequential tests and small fixtures. No Docker required by default. G17-09 full combined workload remains separate. Maintain R0 additional-cost constraint. Owner approval of bounded P0-B preparation does not approve provider selection or actual system installation, hosted database, production implementation, or M1. Stop for specific acquisition authority after review. Preserve failed outputs and pin receipts. No current test results claimed.

## Owner signoff and B1/B2 preparation

Owner accepts P0-A and approves bounded P0-B preparation on 28 November 2026. [Provider review](P0_B_PROVIDER_REVIEW.md) documents exact candidate metadata requests and acquisition holds. [Shared fixture](../../../proofs/m0/database_fixture.json) proposes common synthetic inputs and expected results, no product schema. [Read-only metadata probe](../../../proofs/m0/database_metadata_probe.py) prepared; actual local evidence pending. No database installed, started or contacted; no NuGet restore or package acquisition. P0-B 0/4. Specific acquisition approval remains required.

## Metadata reconciliation and next boundary

B1 owner inventory and seven exact NuGet metadata records passed. See [metadata receipt](P0_B_PROVIDER_METADATA_RECEIPT.json) and [acquisition scope](P0_B_ACQUISITION_SCOPE.md). B1 not yet closed: static package licences and transitive graph unresolved. B2 proposed common fixture unchanged; no runtime tests or engine installation authorised. Next owner approval for seven exact direct package archives, static inspection only.
