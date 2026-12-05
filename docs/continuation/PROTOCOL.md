# Continuation | Recovery and ownership contract

D-155 [geospatial and no-billing directive](../specification/GEOSPATIAL_AND_R0_DIRECTIVE.md) supersedes offline-only delivery assumptions, not recovery/authority controls. Do not reactivate consumed D-146–154 or offline preparation automatically; no billing path or new provider execution inferred.

Adapted from PilotODIN continuation v2, not a copy of its product-specific policies. Reference: [PilotODIN AGENTS](https://github.com/Sonkhe-Shongwe/PilotODIN/blob/7489365b3f6488792c09989eec04c9fcd8f42c14/AGENTS.md) and [v2 protocol](https://github.com/Sonkhe-Shongwe/PilotODIN/blob/7489365b3f6488792c09989eec04c9fcd8f42c14/docs/continuation/PROTOCOL.md), inspected 28 November 2026.

## Ownership and precedence

- Owner's explicit instructions and approved decisions are normative. Later explicit decisions supersede earlier ones with traceability.
- AGENTS.md owns standing workflow rules; START_HERE.md is the human entry point.
- CONTINUATION_STATE.json is the sole live operational state, including task, batch projection, pending operation and authority boundary. It is not a source of approval or proof of acceptance.
- docs/DECISIONS.md owns decision status and rationale. [Current specification](../specification/README.md) owns consolidated candidate design and requirements interpretation subject to approved decisions. Research reports own historical evidence and recommendations. Source and risk registers are indexes, not duplicate reports.
- [Current scorecard](../PROJECT_STATUS_CURRENT.md) owns earned acceptance; [phase workflow](../specification/PHASE_WORKFLOW.md) owns sequencing. Do not maintain a competing handoff or acceptance ledger.
- Git history preserves old checkpoints. Record one material receipt in the relevant report or decision, not several competing handoff files. The index is for discovery only.

## Startup and progressive disclosure

Resolve actual branch HEAD before reading live state. Verify state schema, referenced paths, scope, batch totals, operation status and any pending authority. Resolve task references at that commit. If a reference includes a blob SHA and line range, use the range only when the blob matches; otherwise locate its heading again. Do not install tooling or run CI merely to resume a chat. Connector-only verification is acceptable for documentation when actual Git state is inspected. A state parent SHA identifies the checkpoint's parent, not its own future SHA. Never infer local cleanliness from GitHub.

If GitHub is unavailable, the state is malformed, an operation is unresolved or authority conflicts, stop consequential work and report the blocker. Read last known good history only to reconcile; no guessed advancement. For unknown publication outcomes, inspect the live ref and diff before retry. Preserve unrelated concurrent changes.

## Work and checkpoint lifecycle

Task status: READY, IN_PROGRESS, REVIEW, BLOCKED, CLOSED. Operation state: NONE, PREPARED, ISSUED, UNKNOWN, RECONCILED. Research batch status: NOT_STARTED, IN_PROGRESS, REVIEW, CLOSED, BLOCKED. CLOSED means the bounded evidence package is reviewed and accepted, not that every research question has a definitive answer.

Before a consequential operation, publish a write-ahead record with stable ID, expected parent/HEAD, explicit authority, scope, target paths/actions, evidence expected, and recovery instruction. Preparation is not execution authority. For unknown or potentially consumed approval, reconcile before retry; do not repeat execution to learn whether it happened. Routine research reads and ordinary documentation checkpoints do not require a separate write-ahead commit.

For each coherent checkpoint, inspect current HEAD and relevant workflow triggers (if present); preserve unrelated changes; publish non-force with expected HEAD where supported. Update live state in place, append evidence only when material, update decisions only on actual decisions, and update progress only on qualifying evidence. Verify actual commit, file contents and references after publication. If verification fails, record uncertainty and reconcile, never claim success. No state change means no commit.

Research closure: report must include questions, findings, source evidence, alternatives, trade-offs, risks, recommendation, gaps, decisions required and next dependency; verify source links and claim coverage. Review against the method and owner instructions. Implementation gates will be defined later, not inferred from research closure.

## Recovery cases

| Situation | Required response |
| --- | --- |
| Missing or stale state | Reconcile with last good Git snapshot, actual history and decisions |
| Concurrent owner change | Inspect diff, preserve work, rebase/replan without force |
| Unknown write outcome | Check ref and content before retry |
| Unavailable source or contradictory evidence | Mark limitation; do not fabricate |
| Unapproved architecture or next batch | Present decision, await authority |
| Failed experiment or test | Retain failure and exact scope; do not relabel pass |
| Simulated results | Clearly label; never claim physical fleet or production evidence |
| No repository access | Disclose and stop repository changes |

## Handoff output

Report scope, actual Git commit/link, evidence checked, progress delta, decisions/proposals, blockers and next action. Keep the live task short and dependency ordered. Historical documents are not active instructions.

## P-style reporting

Follow [current scorecard](../PROJECT_STATUS_CURRENT.md) and [phase workflow](../specification/PHASE_WORKFLOW.md). Live state retains stable task/milestone identifiers and next action. Any percentage must have explicit denominator and evidence scope; acceptance is not source completion. Preserve prior scores/receipts in Git; no estimated arbitrary percentage or inflated progress from repeated tests. Update score only on qualifying evidence and verify exact file/commit. Owner phase signoff separate, no automatic advance even at 100%.

## Master continuation checks

Use the portable prompt in [START_HERE.md](../../START_HERE.md). Resume autonomously within applicable authority, not merely by restating a handoff. Before any substantive action:

- Resolve repository and branch to live HEAD; inspect actual parent and commit history. The checkpoint parent must be an ancestor of the verified state-writing commit (normally its direct parent). If HEAD moved after the state-writing commit, inspect intervening changes and reconcile rather than assuming the state parent must equal HEAD's immediate parent. Verify repository identity and schema version. Never infer a local clone's state from a remote commit.
- Validate task status, unique task references, research ID uniqueness and closed count, all referenced paths at the pinned revision, operation state and authority. A path reference is pinned by the containing Git revision; a separate blob field is optional, not necessary to reconstruct the content. Resolve current task first, use specification/index for additional context. If scope or authority conflicts, stop the affected operation and resolve it.
- Recompute the active scorecard from individual evidenced rows, verify each earned check has the correct scope and source/receipt, and reconcile phase/package totals. Do not grant points for preparation, duplicate tests, tool discovery outside the stated check or a source-only pass presented as runtime acceptance.
- For owner-local handoffs distinguish PREPARED (script exists), REQUESTED (command given to owner), and RECEIVED (actual output obtained); these are descriptive receipt states, not new global operation-state values. A normal owner-executed disposable proof is not an assistant-issued consequential operation. If the command is already requested and result unknown, ask whether it ran and request the receipt before proposing a repeat. If owner confirms not run, present the same reviewed command after checking its revision. If failure, preserve output and repair only within authority. No fabricated local access or completion.
- For consequential operations use the existing write-ahead lifecycle. Record operation ID, allowed action, expected HEAD, approved inputs, exact evidence/recovery path and result state. If execution/publication outcome is UNKNOWN, inspect actual remote/ref, artifacts and owner receipts; never infer failure or retry blindly. Stop if unresolved.
- Owner-local proof handoff includes intended commit, exact script identity (Git blob and/or SHA256), command and environment, explicit expected outputs, exit code and failure handling, privacy-safe receipt destination. Ask for missing fields when material; an owner-pasted result is labelled owner-reported. Check exact executed revision/bytes against Git before accepting; if line-ending conversion affects raw SHA256, use the tracked blob and explain difference, do not silently rewrite receipt. Never store secrets, real personal records or machine-specific private paths.
- If blocked solely by owner action, leave a precise task and dependency; no redundant commits or repeated full research. A new chat or model can reconstruct everything from Git plus any owner-local evidence not yet submitted. No promise of asynchronous work.

## Publication exit checks

For ordinary documentation/checkpoints: validate intended changed paths and internal file references; verify state schema, score arithmetic, preserved authority and pending operations; inspect workflow triggers; non-force publish with expected HEAD; independently re-resolve live ref, parent, diff, relevant content and task references. If an external/local run is not actually observed, explicitly label NOT_RUN or unknown. For source changes, record exact build/test scope and do not substitute documentation validation for tests. Local helper [repo_flow.py](../../scripts/repo_flow.py) provides structural checks; it does not validate scorecard semantics, prove runtime behaviour or establish authority. A separate semantic review is required before reporting progress.

## Cloud-first execution addendum (D-106/107/108)

Follow [cloud-first engineering and R0 execution](CLOUD_ENGINEERING_WORKFLOW.md). Verify actual R0 eligibility (public standard runner/logs-only or a separately verified non-chargeable entitlement) before activation; preserve PilotODIN-style exact source/activation binding, unique marker, matching-trigger review, first-attempt and consumed-operation reconciliation; preserve explicit scope and write-ahead record for consequential CI operations. Inspect workflow triggers before publication, and reconcile exact run ID/attempt, head SHA, job status, logs and receipts before accepting or repeating. Prefer automation within authority; request owner-local proof only when device-specific or necessary. No unattended background work, cloud substitution for explicitly physical checks, or duplicate credit. Existing local protocol remains applicable when used.

## Progressive disclosure and D-161 verification

Keep live task read references scoped and recent after entries concise. Before compacting, preserve the complete prior state at an exact immutable Git commit and link it in the audit/handoff. Never remove live authority, unresolved operations or receipt identities. Read older evidence when relevant, not by default. Automate repetitive local-only engineering wherever authorised; keep personal consent and meaningful manual live verification, original caps and evidence distinctions. Follow [D-161](WORKSPACE_V21_S2_AUTOMATION_REFINEMENT.md) and live state; never replay historical commands.

## D-193 delivery-focused execution

Apply [delivery policy](DELIVERY_EXECUTION_POLICY.md) at each task boundary. Material checkpoint and write-ahead requirements remain; avoid cosmetic repeated hold commits. Use one coherent bounded package where possible, with existing authority and exact stop/evidence rules. Prefer standard tools and reviewed source reuse. After two consecutive failures for the same objective, review root cause and simpler alternative before further material corrections; never replay consumed or unknown work. Compact live references and after entries only with exact immutable history, preserve all pending operation/receipt/authority fields and test any later schema migration. No D-193 expansion of execution scope or phase authority.

## D-197 stable-toolchain addendum

Follow [D-197 in the delivery policy](DELIVERY_EXECUTION_POLICY.md#d-197--stable-toolchain-and-delivery-first-engineering-approved-5-december-2026). Keep exact existing version pins unless justified by material risk or requirement. Assess actual exposure and simpler permitted alternatives; do not replace tools automatically, invent assurance gates or defer binding gates. Historical operation instructions remain recoverable but are not active. Preserve exact prior state at [pre-D-197 revision](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/blob/aa80639d744e3ea44442eab6f68c824c18598aa2/CONTINUATION_STATE.json); task read/after summaries may be compacted without changing schema or pending/consumed operation, receipt, authority or workspace structures. No new execution or phase authority.

## D-215 | Historical reference compaction

After terminal reconciliation, keep the active or latest terminal operation identity, disposition, evidence reference and scope in live state. Resolve archived full records at the exact commit/path and JSON pointer, including prior commands and recursively embedded predecessors; never treat them as current execution instructions. Preserve schema version 1, research and phase structures, exact authority text and Workspace fields used by existing readers until a tested further migration. [Document health V3](DOCUMENT_HEALTH_V3.md) records the migration, checks and remaining limitations. D214 retired unexecuted; no replay or implicit new authority.

## Document-health V3 | Terminal state archive references

The full authority and Workspace records at [first remediation revision](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/blob/03c6496666b084dd077d345cf0ce882611aeb8e3/CONTINUATION_STATE.json) remain immutable. Live authority.approved is a routing summary, not approval; resolve authority.history and the decision register before consequential execution. A terminal Workspace may retain only current binding, direct reader dependencies and unresolved safety evidence; resolve workspace.history for all other fields. Do not compact READY/ISSUED/UNKNOWN data. Any successor needing archived fields must explicitly rehydrate exact values at the pinned commit and validate applicable authority; archived commands are not executable. Existing schema 1 and operation status semantics unchanged. No CI, runtime or phase authority granted.

## D-216 | Standing documentation CI exception

Routine deliberate documentation validation under the exact approved D216 mandate uses a permanent workflow and request marker, not a separate one-use activation/disarm. Verify live visibility/R0, exact source and workflow, one active job, first attempt, terminal outcome and no artifacts before another request. No general source-test or phase authority. Existing operation and archive controls remain; pending operation is a validation hold.

## D217 | Standing Fast CI

Apply exact [D217 mandate](../DECISIONS.md#d-217--standing-fast-ci-compile-only-lane-approved): deliberate main marker, exact reviewed source subtree/event HEAD, fixed build inputs, public standard Windows, read-only logs-only, one job/15 minutes/first attempt, fresh audit and locked graph. No per-run disarm for this lane. No runtime or phase authority. Reconcile before another request.

## D218 | Standing Integration CI

Follow exact [D218 mandate](../DECISIONS.md#d-218--standing-non-browser-synthetic-integration-ci-approved). Existing non-browser suite only; deliberate reviewed marker, exact source/attempt, locked graph/full fresh audit, bounded synthetic localhost, no artifacts or per-run disarm. Reconcile before next request. No phase or physical credit.

## D219 | Standing Browser CI

Follow exact [D219 mandate](../DECISIONS.md#d-219--standing-synthetic-browser-ci-approved). Existing browser suite only, deliberate reviewed marker, exact source/attempt, audited graph, existing runner browser and Node, scoped synthetic localhost trust and owned cleanup. No artifacts or per-run disarm. Reconcile before next request; no phase or physical credit.

## D220 | Standing Milestone CI

Follow exact [D220 mandate](../DECISIONS.md#d-220--standing-consolidated-synthetic-milestone-ci-approved). One deliberate reviewed main marker and one standard public Windows job, existing documentation validator and one build followed by 25+11+6 synthetic cases. Exact workflow guards, no artifacts, first attempt, no replay. Reconcile before next request; physical and formal acceptance unchanged.
