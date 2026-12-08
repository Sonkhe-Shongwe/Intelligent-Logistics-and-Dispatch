# LaPioché Logistique | Master continuation

Repository: `Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch`, branch `main`.

1. Resolve live HEAD; read [AGENTS](AGENTS.md), [live state](CONTINUATION_STATE.json) and [protocol](docs/continuation/PROTOCOL.md).
2. Reconcile authority, pending operations and evidence. Follow the live task's references and retrieve further context only as needed.
3. Execute the highest-value authorised integrated package in the [macro execution plan](docs/continuation/MACRO_EXECUTION_V2.md); use the scorecard's individual acceptance criteria, not a percentage quota.
4. Verify and publish a meaningful non-force checkpoint against expected HEAD; synchronise affected authoritative documents and report earned acceptance, implementation, limitations, R0 and next action.

[Document index](docs/INDEX.md) | [Product vision](docs/company/PRODUCT_VISION.md) | [Specifications](docs/specification/README.md) | [Decisions](docs/DECISIONS.md) | [Scorecard](docs/PROJECT_STATUS_CURRENT.md).

This is a permanent context router, not a task or milestone ledger. An external continuation prompt only needs to identify the repository/branch and invoke this entry point. Changes in product direction belong in the repository, not an ever-growing prompt. No historical instruction becomes live solely because it is retrieved.

[Previous entry point](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/blob/a8bc62afc9dbd21fd61188a311c1d498c817664a/START_HERE.md).
