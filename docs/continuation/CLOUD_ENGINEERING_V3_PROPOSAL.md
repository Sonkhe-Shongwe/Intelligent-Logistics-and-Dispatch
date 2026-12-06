# Cloud Engineering V3 | Current operating guide

**D240:** developer-side checks may continue during sequential source delivery; owner tests are consolidated. The lane table is evidence at earlier exact revisions, not coverage of the new operational modules. D221–D225 narrative below records dated scope extensions, not pending requests.

**D238 current operating interpretation:** existing five lanes remain available as routine macro-package verification, no repeated owner approval for each compatible request or focused regression within the approved risk envelope. Keep marker transport/actual terminal reconciliation until a useful simplification is reviewed; verify public/free runner eligibility, one relevant run at a time, no new paid service or runner. Older scope/approval and P0 holds below superseded for D238 routine development; historical receipts retained. [Delivery policy](DELIVERY_EXECUTION_POLICY.md).

5 December 2026. All five permanent lanes approved and actually verified under D216–D220. This guide is a routing summary, not new authority. Exact [decisions](../DECISIONS.md) and [cloud R0 policy](CLOUD_ENGINEERING_WORKFLOW.md) govern; [live state](../../CONTINUATION_STATE.json) owns pending work. [Original proposal and incremental implementation history](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/blob/8a0824b0576a5a45bcb976ba261c7a29ad89b5c3/docs/continuation/CLOUD_ENGINEERING_V3_PROPOSAL.md) preserved at the exact revision.

## Lane selection

| Lane and exact decision | Scope | Workflow | Latest reconciled evidence at audit |
| --- | --- | --- | --- |
| [D216](../DECISIONS.md#d-216--standing-reusable-documentation-ci-approved) Documentation | Links, JSON, original requirements and narrow state/score checks; no product runtime | [Workflow](../../.github/workflows/document-health.yml) | [CI04 PASS](DOCUMENT_HEALTH_CI_04_RESULT.json), 739 files / 2346 links / 106 requirements |
| [D217](../DECISIONS.md#d-217--standing-fast-ci-compile-only-lane-approved) Fast | Locked audited compile; unit tests NOT_RUN | [Workflow](../../.github/workflows/fast-ci.yml) | [CI01 PASS](FAST_CI_01_RESULT.json), 40s |
| [D218](../DECISIONS.md#d-218--standing-non-browser-synthetic-integration-ci-approved) Integration | 25 existing non-browser synthetic cases | [Workflow](../../.github/workflows/integration-ci.yml) | [CI04 PASS](INTEGRATION_CI_04_RESULT.json), 43 cases |
| [D219](../DECISIONS.md#d-219--standing-synthetic-browser-ci-approved) Browser | 11 existing Chromium shell cases | [Workflow](../../.github/workflows/browser-ci.yml) | [CI03 PASS](BROWSER_CI_03_RESULT.json) |
| [D220](../DECISIONS.md#d-220--standing-consolidated-synthetic-milestone-ci-approved) Milestone | Documentation, one audited compile, 25+11+6 existing synthetic cases | [Workflow](../../.github/workflows/milestone-ci.yml) | [CI04 PASS](MILESTONE_CI_04_RESULT.json), 74 cases |

Select Documentation for document-only changes, Fast for compilation-only changes, Integration for backend regression, Browser for frontend regression, Milestone for coherent full regression or relevant shared changes. Do not run every lane on each change; Milestone covers their present verification scope once. It is not release or formal phase acceptance. No dedicated unit-test project exists. Scope expansion requires applicable approval, not merely changing a marker.

## Request and reconcile

1. Resolve live main, read state, exact decision and affected files. Confirm public repository and current free standard hosted entitlement. [Official billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions). Stop if private/uncertain. No paid runner, package identity changes, deployment, distribution or real data.
2. Inspect queued/in-progress runs across all workflows, pending operation and Workspace state. Select one lane. Separate concurrency groups are per-lane; cross-lane single-request discipline is procedural, not globally enforced. Do not dispatch multiple lanes or combine marker changes. Documentation also supports explicit main manual dispatch under D216; prefer reviewed request marker for reconstructable evidence.
3. Use a fresh distinct request ID and exact reviewed source basis/tree (product lanes), update only the selected marker and live request routing, publish non-force with expected HEAD. [Documentation marker](DOCUMENT_HEALTH_CI_REQUEST.json), [Fast](FAST_CI_REQUEST.json), [Integration](INTEGRATION_CI_REQUEST.json), [Browser](BROWSER_CI_REQUEST.json), [Milestone](MILESTONE_CI_REQUEST.json). Never rerun consumed/unknown attempts. Evidence-only commits do not change markers.
4. Verify exact run/head/attempt/job, logs and expected individual case identities, cleanup and zero artifacts; preserve failure evidence, correct only within scope, then use a fresh reviewed request if necessary. Two consecutive failures on same objective require root-cause review before further execution. Terminal receipt contains source/tool identities and limitations. No automatic credit or merge. No background promises.

## Fixed implementation

D216 standard ubuntu-24.04, 10 minutes; product lanes standard windows-2025 x64, 15 minutes; one job, first attempt only, main/public guards, contents:read, pinned checkout fbc6f3992d24b796d5a048ff273f7fcc4a7b6c09, exact HEAD, no persisted credentials, cache, uploaded artifacts or secrets. Existing [documentation validator](../../scripts/document_health_ci.py) wraps [repo_flow.py](../../scripts/repo_flow.py); [shared compile](../../scripts/fast-ci.ps1), [integration](../../scripts/integration-ci.ps1), [browser/milestone controller](../../scripts/browser-ci.ps1). Existing SDK 10.0.404, runtime 10.0.15, 13 pinned NuGet archives, full fresh audit and locked restoration, reviewed build inputs; runner-provided Python/Chrome/Node only. Synthetic localhost identity/fixtures and owned cleanup remain bounded by exact approvals. Runner image or tool drift fails closed where pinned; no automatic upgrades. No physical proof, owner-local runtime or new production provider scope inferred.

## Observed evidence and residual risks

[Milestone CI01](MILESTONE_CI_01_RESULT.json) verified 42 unique case markers, 670 files, 2490 links, 106 requirements, two negative fixtures, 13 packages, zero compiler warnings/errors, 1291ms independent hosted process restart and zero artifacts at the exact tested revision. 84s elapsed, not an estimate of future runs. One build replaces repeated builds by construction; not a controlled speed benchmark. [CI01 documentation failure](DOCUMENT_HEALTH_CI_01_RESULT.json) retained (three corrected relative links). Structural checks exclude external URLs, anchors, exhaustive security/privacy and semantic correctness. Historical approvals/receipts and state retained; no new acceptance points. P0.19 deferred, P0.20 open; formal P1 not baselined. Further CI infrastructure work only for material defects or new authorised delivery needs.

Consolidated guidance validated by [Documentation CI03](DOCUMENT_HEALTH_CI_03_RESULT.json), exact tested revision 9903e259a83e43c27cb466cb1fd63a3c66460d9f, 671 files/2480 links/106 requirements, both negative fixtures passed, zero artifacts. Previous lane receipts remain preserved. No new technical authority; select the smallest adequate existing lane for future authorised work.

D221 narrowly extends the Integration, Browser and Milestone lanes for the authorised read-only directory slice: five backend and three browser cases, 50 total for the complete Milestone suite at the new source. See exact [D221 decision](../DECISIONS.md#d-221--bounded-p1-operations-directory-overlap-approved), [delivery draft](../engineering/P0_MACRO_BATCH_III_DELIVERY_AND_DECISION_DRAFT.md) and [Milestone CI02 request](MILESTONE_CI_REQUEST.json). No broader lane scope, new dependency or formal acceptance authority. Previous 42-case evidence retained; [Milestone CI02 verified](MILESTONE_CI_02_RESULT.json) all 50 distinct cases at exact D221 source, 118 seconds. D221 complete; further scope requires applicable approval.

D222 narrowly extends Integration, Browser and Milestone for the approved read-only fleet reference slice; 50 retained cases plus eight fleet cases, 58 expected in the complete regression. [Exact decision](../DECISIONS.md#d-222--bounded-p1-fleet-reference-data-overlap-approved) and [Milestone CI03 request](MILESTONE_CI_REQUEST.json) govern. No new dependency, production or formal acceptance authority; outcome pending.

[Milestone CI03 verified](MILESTONE_CI_03_RESULT.json) all 58 distinct synthetic cases at exact D222 revision, 119s, one audited build and zero artifacts. D222 consumed; no further request or expanded authority inferred.

D223 extends Browser (and applicable future Milestone browser cases) only for the approved frontend overview: 17 retained browser checks + O01–04 = 21. Browser CI02 is the smallest adequate lane; backend/process evidence remains historical at D222. [D223](../DECISIONS.md#d-223--bounded-p1-workspace-operations-overview-approved). No new dependency or formal acceptance authority.

[Browser CI02 verified](BROWSER_CI_02_RESULT.json) 21/21 browser cases, 57s, one locked audited build, zero artifacts. D223 complete. Full applicable Milestone scope would now contain 62 cases; it has not been run at this revision. No redundant run or expanded authority inferred.

D224 extends Browser and applicable future Milestone browser regression by N01–04 only (21 retained + 4 = 25 browser checks). Browser CI03 is smallest adequate lane for frontend-only screen separation. [D224 authority](../DECISIONS.md#d-224--bounded-p1-workspace-navigation-and-screen-separation-approved). No backend or formal acceptance authority.

[Browser CI03 verified](BROWSER_CI_03_RESULT.json) 25/25 browser cases, 62s, one locked audited build, zero artifacts. D224 complete. Applicable full Milestone scope now comprises 66 cases, not run at this revision. No redundant run or further authority inferred.

D225 extends D218/D219/D220 solely for approved customer reference C01–08 (5 backend, 3 browser). Applicable 66 retained cases plus 8 = 74 in single Milestone CI04; one audited build and existing protected inputs. [D225](../DECISIONS.md#d-225--bounded-p1-customer-reference-directory-approved). No broader scope or formal acceptance authority. Result pending.

[Milestone CI04 verified](MILESTONE_CI_04_RESULT.json) all 74 distinct synthetic cases, 119s, one audited clean build, 1392ms hosted independent restart, zero artifacts. D225 complete; no further execution or scope authority inferred. Previous receipts remain immutable.
