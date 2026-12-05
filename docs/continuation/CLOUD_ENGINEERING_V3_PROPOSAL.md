# Cloud Engineering V3 | Documentation CI approved; later lanes proposed

5 December 2026. D-215 documentation preparation only. Existing [cloud workflow](CLOUD_ENGINEERING_WORKFLOW.md), D-203/D-205/D-208 exact approvals, R0 and one-use operation rules remain normative until a specific owner amendment. No .github/workflows file or CI activation is introduced here. P0.19 deferred, P0.20 open, P1 bounded engineering overlap complete, no formal phase advancement.

## Recommended first implementation

One reusable documentation validation lane before broader build/test automation. Reuse existing [repo_flow.py](../../scripts/repo_flow.py) rather than duplicate its structural checks. Invoke its read-only validate(index=False) function on an exact detached Git checkout using existing Python standard library and Git, not sync/push actions. Verify pinned checkout action full SHA and standard Ubuntu image entitlement before approval; no extra packages, credentials, persistent caches or artifacts. The existing validator expects terminal operation state; report a pending operation as a hold, not a reason to change state. Add only missing semantic checks: P0 row arithmetic, unique task references, immutable archive pointer resolution and non-replay disposition. Treat semantic correctness, security and external link verification as separate reviews. Keep run logs bounded and sanitised.

## Staged operating model

| Lane | Trigger after approval | Scope |
| --- | --- | --- |
| Documentation | Meaningful authorised documentation-only change or deliberate dispatch | Existing structural validation plus narrow state/score checks |
| Fast build | Authorised source change | Locked compile and focused unit checks |
| Integration | Authorised affected component change | Relevant auth/database/API and recovery regression |
| Browser | Authorised coherent vertical slice | Existing reviewed synthetic end-to-end checks |
| Milestone | Explicit acceptance boundary | Applicable consolidated regression, not physical proof |

Start with the documentation lane only. Later lanes require their own exact scope and acceptance review; no new P2 development. Use reviewed existing toolchain and packages, no routine upgrades. Separate documentation triggers from code triggers; avoid redundant runs, use one active job, 10-minute documentation timeout and no automatic retry. Read-only contents permission, checkout credentials not persisted, no external services, no untrusted fork/PR code, no artifact/cache storage, no paid runner, no deploy. No automatic merge or automatic phase acceptance. Record exact source revision, workflow revision, run/attempt and exit, with review of failures before corrective work. No blind replay.

## Authority decision requested

Proposed narrowly scoped amendment: permit preparing and publishing one permanent reusable documentation workflow using standard free public GitHub-hosted runner, exact reviewed pinned action/tool inputs, read-only token, logs-only evidence, one active run at a time, no automatic retry and bounded timeout; permit routine documentation validation within that mandate without individual one-use write-ahead/disarm, provided actual public visibility and strict R0 eligibility are verified before activation and no private data or source deployment is involved. Select exact initial trigger and pin in the implementation review; until approved, no activation. If repository becomes private or free eligibility cannot be verified, stop affected hosted execution. Existing restricted operations and physical acceptance retain their separate gates. No blanket build/test authority inferred from documentation approval.

Success criteria: actual successful bounded run on verified revision, a known-negative fixture rejected without modifying canonical state, no unexpected triggers or stored artifacts, evidence review and no acceptance-score movement. Runtime lanes remain future decisions. No timing or speedup claim until measured.

## D-216 approval and implementation

Owner approved the first documentation-only mandate on 5 December 2026. [Documentation workflow](../../.github/workflows/document-health.yml); [validator](../../scripts/document_health_ci.py); [first request](DOCUMENT_HEALTH_CI_REQUEST.json). Exact deliberate main marker path selected instead of broad docs globs, avoiding redundant receipt commits; manual dispatch available on main. Pinned official Checkout v5 commit fbc6f3992d24b796d5a048ff273f7fcc4a7b6c09; standard ubuntu-24.04; full history for archive resolution; no persisted credentials. No application build lane. Official [billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions) and [standard runner reference](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) rechecked; live public metadata confirmed. First run subsequently reconciled below. No acceptance movement.

[CI01 terminal failure](DOCUMENT_HEALTH_CI_01_RESULT.json) proved workflow execution and negative checks, exposing three pre-existing broken links. Three exact corrections and fresh request CI02; no scope expansion or automatic retry.

## Verified first lane

[CI02 successful receipt](DOCUMENT_HEALTH_CI_02_RESULT.json), exact tested HEAD fa2483f03446b15408704514d3fd84f89eede2f4, run 47555547773, job 145784837719, attempt 1: both negative fixtures and structural/semantic checks PASS; 655 tracked files, 2433 internal links, 106 requirements; no artifacts. [CI01 failure](DOCUMENT_HEALTH_CI_01_RESULT.json) retained; all three link defects corrected. Documentation-only D216 mandate remains active. Further application build/integration/browser/milestone lanes remain PROPOSED, not authorised. Evidence-only checkpoint does not trigger validation.

## D217 | Fast CI implementation

[Workflow](../../.github/workflows/fast-ci.yml), [compile-only script](../../scripts/fast-ci.ps1), [first request](FAST_CI_REQUEST.json). Deliberate reviewed source requests only, same pinned dependency graph and existing D208 restore/compile method; no new dependencies or application launch. No standalone unit-test project, so tests NOT_RUN. Other lanes proposed; first actual outcome pending.

## D217 verified Fast CI

[Fast CI01 receipt](FAST_CI_01_RESULT.json): exact updated source compiled on Windows in 40 seconds, 13 packages, full audit, zero warnings/errors, cleanup, zero artifacts; no unit tests/runtime.

## D218 | Integration CI

[Workflow](../../.github/workflows/integration-ci.yml), [script](../../scripts/integration-ci.ps1), [request](INTEGRATION_CI_REQUEST.json). Reuse compile-only script with parameter limited to two known workflows/markers; existing synthetic suite gains narrowly scoped main entry for non-browser only. 25 expected distinct case markers, cleanup and zero artifacts; actual result pending. Historical guarded routes unchanged. Browser and milestone remain proposed.

## D218 verified Integration CI

[Integration CI01 receipt](INTEGRATION_CI_01_RESULT.json): all 25 distinct cases passed, 53 seconds, clean build/full audit/zero artifacts; no browser or independent process.

## D219 | Browser CI

[Workflow](../../.github/workflows/browser-ci.yml), [script](../../scripts/browser-ci.ps1), [request](BROWSER_CI_REQUEST.json). Shared compile script limited to known workflow/marker pairs, existing synthetic browser path authorised only in exact main workflow; 11 distinct case markers, browser cleanup and zero artifacts expected. Actual result pending. Milestone lane remains proposed.

## D219 verified Browser CI

[Browser CI01 receipt](BROWSER_CI_01_RESULT.json): 11/11 actual cases, 51 seconds, clean build/audit, zero artifacts and cleanup. No independent process or physical proof.

## D220 | Milestone CI

[Workflow](../../.github/workflows/milestone-ci.yml), [shared controller](../../scripts/browser-ci.ps1), [request](MILESTONE_CI_REQUEST.json). One Windows job runs the existing documentation validator before one audited compile, then 25 integration, 11 browser and six independent process checks sequentially. Existing guards retained, exact milestone-specific guards added; no runtime in compile helper. No new packages or production activation. Actual outcome pending. No formal acceptance movement.
