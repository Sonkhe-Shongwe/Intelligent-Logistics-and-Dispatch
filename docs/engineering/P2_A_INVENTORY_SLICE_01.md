# P2-A | Operational inventory and custody, slice 01

D238/D239. First functional expansion after the bounded P1 exit. Use one existing checkout, one app and existing SQLite database. No new packages or providers.

Three fictional products/lots have positive case weights and dimensions, with 260 opening cases at Atlas warehouse. Atlas loading bay is a second custody location at the active facility; Cedar depot remains inactive. The operational case ledger is separate from the original E01–E03 fixture, which is preserved. The additive schema is created and seeded once in a transaction. Balances derive from opening and signed movement entries. Transfers conserve the total, reject inactive/unknown locations and insufficient stock, and use one immediate SQLite transaction and a unique operation identifier. Existing W1 session and CSRF protections apply.

Source supports a bounded start toward FR-04-01, FR-04-02 and FR-04-04; not full original acceptance. Multi-facility operational expansion, stock receipts/adjustments, in-transit custody and delivery/return reconciliation remain future work; reservations belong to P2-C. No routing, real stock, or dispatch readiness claim. Historical synthetic routes do not activate this new module; the new UI is enabled in the ordinary portfolio host. New source not compiled or executed at publication.

## One functional walkthrough
After normal pull/build/launch in the canonical workspace, open Inventory & custody. Verify initial 260 cases and three lots, two active locations, inactive Cedar. Transfer 10 cases LOT-001 from Atlas warehouse to Atlas loading bay (110/10; 260 total); attempt 111 from warehouse and confirm rejection with no movement or balance change. Existing E01 should still be committed. If the new inventory is unavailable, report the visible error, do not reset the database. Reopen evidence for these movements can be collected at a subsequent normal restart.

[Requirements](../specification/REQUIREMENTS_TRACEABILITY.md) | [Phase pathway](../specification/PHASE_WORKFLOW.md)

## Owner-observed result | 6 December 2026

PASS at slice scope. Canonical restore/build 3.1s, publish 2.7s, existing database reopened and READY. Browser showed 260 cases, 3 lots, 2 active custody locations and 3 opening movements; Cedar inactive. LOT-001 transfer of 10 cases produced movement 4, warehouse 110, loading bay 10, and conserved total 260. Attempted 111-case transfer displayed insufficient-stock rejection; movement count remained 4. Final rejection screenshot did not separately show balance totals. No new credentials or raw screenshots committed. Exact local HEAD not independently observed; screenshots establish the implemented feature's operation. Historical E01 and new movement persistence after restart not independently observed in this walkthrough; check at next normal reopen. Full P2-A remains incomplete, with multi-facility and receipt/transit/return custody still to implement. No separate rebuild or test cycle for this record. R0 additional recorded expenditure.
