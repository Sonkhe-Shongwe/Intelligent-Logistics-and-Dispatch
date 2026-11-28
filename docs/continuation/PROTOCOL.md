# Continuation | Recovery and ownership contract

Adapted from PilotODIN continuation v2, not a copy of its product-specific policies. Reference: [PilotODIN AGENTS](https://github.com/Sonkhe-Shongwe/PilotODIN/blob/7489365b3f6488792c09989eec04c9fcd8f42c14/AGENTS.md) and [v2 protocol](https://github.com/Sonkhe-Shongwe/PilotODIN/blob/7489365b3f6488792c09989eec04c9fcd8f42c14/docs/continuation/PROTOCOL.md), inspected 28 November 2026.

## Ownership and precedence

- Owner's explicit instructions and approved decisions are normative. Later explicit decisions supersede earlier ones with traceability.
- AGENTS.md owns standing workflow rules; START_HERE.md is the human entry point.
- CONTINUATION_STATE.json is the sole live operational state, including task, batch projection, pending operation and authority boundary. It is not a source of approval or proof of acceptance.
- docs/DECISIONS.md owns decision status and rationale. Product vision and future specifications own detailed requirements. Research reports own evidence and recommendations. Source and risk registers are indexes, not duplicate reports.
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
