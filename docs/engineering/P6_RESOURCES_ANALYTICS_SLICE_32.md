# P6 refinement | Slice 32 resources, custody and analytics

R3 source adds read-only resource search, home-facility and screening filters, maintenance history linked to visible vehicles, and custody balance filters by product lot, facility and custody type. Workspace totals and existing command selectors remain independent of list filters. Pooled transit and customer custody are never attributed to a selected facility. Stock movements and versioned cost assumptions use progressive disclosure. Existing forms, permissions, stable IDs, data and server validation remain unchanged.

Analytics display resolves existing facility, customer, product lot and vehicle names with stable IDs; fall back to original keys if reference facts are unavailable. CSV rows, KPI calculations, snapshot grain, cost and telemetry assumptions remain unchanged. No material fleet, role, product or data-model changes. No assets, new dependencies, providers or external costs.

Browser assertions cover resource search/reset, stock filter scope, identity/key parity in analytics and logout clearing; retained regression and server oracles remain. Source inspection only for R3, hosted run pending. R2 CI26 bounded PASS consumed. R0; no macro credit. Next R3 browser verification and R4 consolidated owner acceptance.
