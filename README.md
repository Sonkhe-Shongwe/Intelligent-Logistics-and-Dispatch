# LaPioché Logistique | Intelligent Logistics and Dispatch

A planned internal logistics and distribution platform for a fictional South African company, developed as a flagship graduate software engineering portfolio project for 2027 applications and 2028 intakes.

**Start here:** [START_HERE.md](START_HERE.md) | [Current engineering status](docs/PROJECT_STATUS_CURRENT.md) | [3 December audit handoff](docs/continuation/MIGRATION_HANDOFF_2026-12-03.md). M0 feasibility/design only; no production application, live fleet, deployment or M1 authority. The [live state](CONTINUATION_STATE.json) controls the next authorised task.

## Product direction

Nationwide fictional distribution: orders, fleet and workforce, roster and inventory, dispatch and validated optimisation, labelled telemetry simulation, operational recovery and analytics. One desktop-first full-stack web application, genuine simple local username/password for fictional accounts, scoped permissions, controlled local data, optional installable PWA. No mandatory external identity, real customer/employee data or anonymous public writes. Distinctive professional workflow-specific design, no mandatory dark theme; D-139 Precision visual preference; P0.16 bounded sample accepted (16 assets, 32 variants), reviewed binary publication pending; final production design remains subject to approval. See [product vision](docs/company/PRODUCT_VISION.md), [current specification](docs/specification/README.md) and [requirements traceability](docs/specification/REQUIREMENTS_TRACEABILITY.md).

## Technical direction and evidence

[D-155](docs/specification/GEOSPATIAL_AND_R0_DIRECTIVE.md): internet-enabled geography where useful, local core where practical, strict R0/no billing, optional hosted demonstration only after separate review. Complete offline maps and routing deferred; local launcher, authenticated core recovery and explicit stale/unavailable states remain mandatory. PWA alone does not start backend. Candidate stack: ASP.NET Core/.NET 10 modular monolith, precompiled React/TypeScript/Vite, EF Core and SignalR; patched SQLite conditional local-first candidate, PostgreSQL historical comparator; MapLibre/OpenFreeMap; HeiGIT default-profile estimates and separately labelled fictional restriction-aware scenarios; managed C# solver candidate, native OR-Tools deferred on security hold. No final production stack selection.

Actual bounded evidence includes [native web](docs/engineering/m0/P0_A_ACCEPTANCE_REPORT.md), [database comparison](docs/engineering/m0/P0_B_PROVIDER_COMPARISON.md), [SQLite Identity](docs/engineering/m0/P0_B_SQLITE_IDENTITY_D118_RECEIPT.json), [online map](docs/engineering/m0/P0_11_COMBINED_PHYSICAL_ACCEPTANCE_REVIEW.md), [routing D-169](docs/engineering/m0/P0_10_D169_ACCEPTANCE_AND_P0_12_DISPOSITION_2026-12-02.md), [managed solver D-170](docs/engineering/m0/P0_12_D170_ACCEPTANCE_AND_P0_14_JOINT_PROPOSAL_2026-12-02.md), [simulation](docs/engineering/m0/P0_13_SIMULATION_ACCEPTANCE_REVIEW.md), [D-178 bounded physical feasibility](docs/engineering/m0/P0_14_D178_ACCEPTANCE_AND_P0_16_PREPARATION_2026-12-03.md) and [visual direction](docs/engineering/m0/P0_15_VISUAL_ACCEPTANCE_REVIEW.md). These are feasibility proofs, not production certification, actual custom truck routing, full national coverage, full integrated physical workload or rights clearance. The [scorecard](docs/PROJECT_STATUS_CURRENT.md) alone owns earned acceptance.

## Development and continuation

[D-193 delivery policy](docs/continuation/DELIVERY_EXECUTION_POLICY.md) | [Documentation index](docs/INDEX.md) | [Decision register](docs/DECISIONS.md) | [Risk register](docs/RISK_REGISTER.md) | [Phase workflow](docs/specification/PHASE_WORKFLOW.md) | [Research programme](docs/research/MASTER_RESEARCH_PLAN.md). Original research and 106 requirements retained; use current approved interpretations, not superseded proposals.

[Cloud-first engineering](docs/continuation/CLOUD_ENGINEERING_WORKFLOW.md) and [local fallback](docs/continuation/LOCAL_WORKFLOW.md) retain strict R0, exact bounded approvals, actual evidence and no automatic push. [Workspace V2.1](docs/continuation/WORKSPACE_V21_IMPLEMENTATION.md) is reconciled; historical S2, routing and joint activations consumed, no replay. For owner-local commands use Administrator PowerShell and an existing ordinary browser when required. [Latest audit](docs/engineering/m0/DOCUMENTATION_AUDIT_2026-12-03.md) records preservation and current documentation checks.


## Project rights

Under [D-185](docs/DECISIONS.md#d-185--own-code-reserved-rights-posture-approved), the owner retains reserved rights in owner-controlled original material to the extent legally protectable. No general open-source licence is granted. Public repository visibility and GitHub's applicable viewing/forking rights are unchanged. Third-party code, data, notices, assets and existing permissions remain governed by their own applicable terms. This is not a claim of ownership of third-party material, nor release or redistribution clearance.
