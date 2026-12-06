# P2-A | Network, receipts and inter-facility custody

D238/D239; extension of [slice 01](P2_A_INVENTORY_SLICE_01.md). One canonical checkout and existing SQLite database. Additive network schema and one additional fictional active distribution centre in KwaZulu-Natal; Cedar remains inactive. Existing historical reference records and inventory movements are not reset. Historical proof fixtures without the operational version retain their original expected records. The operational facility has no asserted geographic coordinates; real routing and full national scale remain P3/later work.

- External receipt adds cases to an active location for an existing fictional lot.
- Local transfer stays inside a facility. Inter-facility dispatch removes source cases to a pooled transit ledger, with an individual consignment tracking its outstanding cases.
- Receiving and confirmed returns move only outstanding consignment cases to destination or origin respectively. A ten-case consignment can reconcile six received plus four returned; stock is conserved. Return means actual confirmed fictional receipt at origin, not merely an intention to return.
- All writes use immediate SQLite transactions and unique operation IDs. Existing W1 authentication/CSRF retained. Transit is never selectable for direct stock transfer. Existing movement IDs and opening balance are preserved. No route, vehicle or order reservation is claimed by this workflow.

## One normal build and walkthrough

Expected starting total 260, LOT-001 warehouse 110/loading bay 10 and four movements from slice 01. Record 20 LOT-002 cases received into Atlas warehouse (total 280). Dispatch 10 LOT-001 from Atlas warehouse to Harbour receiving warehouse (source 100, transit 10, total 280). Confirm receipt 6 and return 4 for that consignment (Harbour 6, Atlas warehouse 104, loading bay 10, transit 0; 10=6+4, total 280). Expect four additional movement rows, total 8. Check prior E01 on the normal reopen if convenient.

Source supports bounded FR-03-01 and FR-04-01/02/04 workflow development, not full original requirement acceptance. Operating windows, address detail, orders/reservations, trip/resource validation, national expansion, comprehensive regression and physical delivery simulation remain subsequent work. No new dependency, provider or paid service. New source not compiled or run at publication.

[Requirements](../specification/REQUIREMENTS_TRACEABILITY.md) | [Phase pathway](../specification/PHASE_WORKFLOW.md)

## Owner-observed result | 6 December 2026

PASS at bounded P2-A macro scope. Existing 260 cases and prior LOT-001 warehouse 110/loading bay 10 and four movements retained after rebuild/reopen. Actual external receipt 20 LOT-001, not planned LOT-002. Consignment bf5ef3fa dispatched 10, received 6 at Harbour, returned 4 to Atlas. Final total 280, transit 0, eight movements; LOT-001 warehouse 124, loading bay 10, Harbour 6. No reset or discrepancy. Exact local HEAD, E01 persistence and post-consignment restart not independently observed. Original requirements remain, with broader geography, operating windows, reservations, resource and trip validation and simulation integrated later. No new costs.
