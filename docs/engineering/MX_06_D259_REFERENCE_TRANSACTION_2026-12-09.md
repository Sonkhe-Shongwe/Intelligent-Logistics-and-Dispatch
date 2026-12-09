# D259 | Independent frozen reference and disposable transaction seam

9 December 2026. Isolated development under adopted E4-02 v1.0. No change to authority, criteria or weight.

## Reference model

[Independent oracle](../../proofs/m0/d259_frozen_road_reference.mjs) contains a separately authored finite directed graph, literal expected paths/costs, two fictional gross/height/maximum-axle profiles, explicit controlled service occurrences and one allowed synthetic reversal. Its label-correcting state search retains incoming edge and next ordered occurrence; separate path replay checks each feasible outcome. Positive integer mm/tenths costs, deterministic tie order primary objective, other objective, then ordinal edge-ID sequence. No production solver, network, private records or actual geography. Executed in isolated V8: 20/20 dispositions, 40/40 objective/path comparisons, 18 finite and 2 scoped infeasible outcomes, 12/12 mutations. The graph and literal expectations were authored before execution in the same source operation, not tuned against actual provider outputs. This is synthetic reference evidence, not independently sourced actual road/time evidence, not proof of full provider/profile access or nationwide coverage. Only the listed fictional height/gross/max-axle/hazmat constraints are modeled, not a full legal axle/group/load model.

## Disposable shared transaction seam

[Managed source](../../src/LaPioche.Recovery/RoadPlanDisposableTransaction.cs) and the existing synthetic runner exercise one SQLite immediate transaction with a shared booking and stock ledger for both modes; exact request replay/conflict, cross-mode overlap, stale revision, insufficient stock, profile/intent/cargo binding, exact stored mm/tenths, rollback and reopen. Only a fresh scratch file created by the synthetic runner, no production schema or service changes. Existing OperationalDispatch.ValidateAndInsertPlan and MultiStopExecution remain unchanged: real permissions, shifts, custody, assignment and idempotency integration must still be preserved and verified before any operational migration. This seam is a candidate proof, not a parallel operational allocator. [CI104 native PASS](../continuation/BROWSER_CI_104_RESULT.json): all eight isolated transaction groups and retained regression. No production allocator integration.

CI104 observed D259_DISPOSABLE_TRANSACTION_PASS groups=8 operational_admission=false, consumed once. Independently compare managed catalogue/rank against all frozen reference results before integrated parity claims. Actual comparable path timing, rights, site/profile admission, scale and physical gates remain OPEN. No provider traffic, CI103 replay, owner build or operational migration. R0 additional expenditure.


[Managed ranking follow-up](MX_06_D259_REFERENCE_RANK_2026-12-09.md): independent exhaustive enumeration passed; managed source prepared while CI104 was pending. CI104 now consumed; ranking native verification remains separate.

[CI105](../continuation/BROWSER_CI_105_RESULT.json) native rank and retained disposable transaction PASS consumed. [Material closure review](MX_06_D259_POST_CI105_CLOSURE_2026-12-09.md) governs next decision.
