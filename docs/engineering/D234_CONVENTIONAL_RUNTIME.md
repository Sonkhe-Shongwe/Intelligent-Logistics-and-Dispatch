# D234 | Conventional local application preview

6 December 2026. Basis 76f660aaeb6825799f4d75e08a7310ad49599271. Owner approval in [D234](../DECISIONS.md). D233 retired with historical pre-reservation outcome unknown; [disposition](D233_PHYSICAL_01_DISPOSITION.json). Original P0.19 contract unchanged.

## Implementation

- Existing RecoveryProof executable now accepts no arguments for a conventional preview; special historical CI/proof routes and SourceOnly guard for arbitrary arguments retained. No parent/child controller, descriptor, proof freshness receipt or test deadline on preview route.
- Same Kestrel HTTPS, Identity, SQLite, six-screen fictional host and API. Existing exact trusted localhost certificate validated without modification, port 53130 distinct from historical proof. Manually open ordinary browser after READY; no elevated/browser automation. Standard WaitForShutdownAsync, Ctrl+C graceful stop. No offline provider requests.
- Separate user-owned protected LocalAppData LaPioche_LocalPreview_D234, data and logs. File lock excludes simultaneous previews, no writes to D233/old proof. Startup verifies same-session non-elevated medium token, pinned runtime, private path, data, certificate and port. Persistent sanitised per-start stage log after private directory admission, visible error/Enter hold even if early logging unavailable. First launch generates fictional password privately on console, owner retains it; no password logged or published; later launch reopens existing database, never reseeds. Isolated cookie names and Data Protection app name, DPAPI protection unchanged.
- Existing compile project and package lock unchanged. This is a preview, not the complete logistics product or distribution build. Existing fixture has stock 10 initially, E01->7, E02->5, E03->4. No new backup HTTP endpoint, restore UI, or revised outage oracle in this package. Those are separate bounded test/functional gaps; do not claim R01–R09 from preview alone.

## Validation and next exit

Source review only at initial checkpoint; no native compiler, runtime, normal browser, restart or actual outage evidence yet. Choose existing Integration CI (locked build + 25 retained synthetic cases) if eligible; it does not exercise new Windows no-argument path. Then review local compile-only and ordinary launch delivery, preserve D228/D232 evidence and old files. Actual local startup/login/reopen, no duplicate/loss, standard backup/isolated restore and manual outage/reconnect remain required. No award of P0.19, P0.20 or formal P1; R0.
