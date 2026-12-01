# Workspace V2.1 | Stage 1 candidate

1 December 2026. Owner agreed to the proposed incremental V2.1 foundation. [Research proposal](WORKSPACE_V3_RESEARCH_PROPOSAL.md). This is source preparation, not physical pilot or activation of an S2 session. S2 task04 remains consumed, RECONCILED and suspended. P0 55%, R0.

The schema-2 adapter registry starts with one fixed benign diagnostic (diagnostic-v2), with the legacy schema-1 diagnostic and fixed S2 adapter retained. The new diagnostic uses unique canonical consecutive IDs, exact derived receipt destinations, GitHub-only scope, no manual input, no provider traffic, foreground only, UTC validity window at most seven days, exact immutable source/tree/runner identity and exact predecessor ID/receipt commitment. It validates the predecessor's historical manifest, source/tree, canonical receipt and actual remote ref, and checks current state reconciliation and binding. Expiry bypass applies only to historical predecessor review, never live execution. No dynamic commands, downloaded launcher execution, automatic merge, privilege changes, new credentials or background agent. S2 remains fixed and is not migrated in this stage.

New local Git fixtures test two successive data-only diagnostic tasks using the same source/runner with the owner checkout unchanged, strict scope, expiry and receipt identity, predecessor/source/dirty holds, interrupted journal and lost publication response. Existing schema-1 tests and S2 offline checks remain required. Recovery from a recorded receipt without a publication lock can publish the same evidence, and an already published receipt is read back; a remaining lock with no verified remote receipt stays held for reconciliation, not automatic deletion or replay. No new real local task or provider calls. Physical one-command proof and S2 adapter migration are subsequent gates. Offline result verified below.

Source preparation changes only workspace controller, new offline test file and continuity documentation. Existing active manifest, S2 proof and acceptance remain unchanged. No production authority.

## Stage 1 offline verification

[Receipt](WORKSPACE_V21_STAGE1_OFFLINE_RECEIPT.json), [GitHub Actions run](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/actions/runs/46679191784), job 142755480240 attempt 1 SUCCESS. Exact source e5759a3473735891bb10255055fb8eb34b281726, tree 6aade49a1f263691016caa85f15bc138d836e44f; 274 pins. Seven legacy workspace, eight S2 adapter and seven V2.1 unittest groups passed, as did 43 S2 proof cases. V2.1 tests exercised same-source consecutive manifest-only identities, expiry and invalid manifest holds, previous receipt identity, preservation of the unchanged owner fixture checkout, interrupted journal, and lost push response recovered by remote readback without re-execution. No actual owner-device or provider execution. One-use CI disarmed at 27fded84b48427d86e4cfecc0f8df255ce2b6b56, exact source tree restored.

Stage 1 is OFFLINE_VERIFIED, not physical certification. The new reusable adapter currently covers the diagnostic only; S2 remains unchanged, consumed and suspended. The next gate is a separately requested benign physical pilot using a reviewed launcher sync, followed by a manifest-only task with the same launcher and no extra sync. No automatic unknown-outcome replay, no unattended agent, no additional service cost, no P0 acceptance credit.

## Physical pilot leg 1: diagnostic02 READY

Owner requested continuation. Exact verified stage1 source e5759a3473735891bb10255055fb8eb34b281726, tree 6aade49a1f263691016caa85f15bc138d836e44f, launcher 5ce9caf4b33e6e82e9a65860670885d92bfb0f99; [prior physical diagnostic01 receipt](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/commit/987e994578bfac396588738aa281552d171c4ce2) reverified at exact remote ref, historical manifest ancestor and one added receipt path. New [active manifest](../../workspace/ACTIVE_TASK.json) uses diagnostic-v2, no provider traffic, expiry 2026-12-03T15:31:41Z; diagnostic02 ref absent at preparation. S2 remains suspended and task04 consumed.

Run from existing repository in Administrator PowerShell, separately:

```powershell
py -3 scripts/repo_flow.py sync
```

After successful return to prompt:

```powershell
py -3 -B scripts/workspace.py run
```

Expected WORKSPACE_RECEIPT_PUBLISHED (or verified WORKSPACE_ALREADY_PUBLISHED); then tell ChatGPT next. No START, browser or manual Git push. On WORKSPACE_STOP preserve journal and report short code; no replay. Independently verify receipt identity/source/parent/content and record leg1 before issuing diagnostic03 with identical source/launcher and no sync. Physical leg2 pending. P0 55%, R0.

## Physical pilot leg 1 PASS and leg 2 READY

[Actual diagnostic02 receipt](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/commit/49fe6149621a0e82ce37ecaa2bfe5cc0b4f9c096) independently retrieved and reviewed: exact parent e5759a3473735891bb10255055fb8eb34b281726, sole added receipt path, manifest HEAD 081845308b3cd17459c78280a928c95f15845ae2, exact runner 5ce9caf4b33e6e82e9a65860670885d92bfb0f99. Physical Windows x64 Python 3.12.3, Git 2.55.0, clean main, no S2 or private data per receipt. Automatic publication PASS, task02 consumed.

Diagnostic03 now uses the same source/tree/runner, new ID and derived receipt destination, predecessor02 exactly verified, expiry 2026-12-03T15:38:55Z. No executable changes or new CI. In the existing repository in Administrator PowerShell, **do not sync**, run only:

```powershell
py -3 -B scripts/workspace.py run
```

Expected WORKSPACE_RECEIPT_PUBLISHED. Reply next; no screenshot required for receipt retrieval. The actual receipt does not include local HEAD, so the no-sync claim requires owner confirmation or separate bounded evidence; do not claim independently measured checkout identity from clean-main alone. If held, preserve journal; no retry. S2 suspended, no provider traffic, P0 55%, R0.

## Physical pilot leg 2 PASS

[Actual diagnostic03 receipt](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/commit/c8563abf6e3d50236210c4910d16eac46074a24f) verified at exact remote ref, parent e5759a3473735891bb10255055fb8eb34b281726, one added receipt path, manifest c824d632e638398a7462213762717d694d25c449, runner 5ce9caf4b33e6e82e9a65860670885d92bfb0f99; same immutable source/tree/runner as diagnostic02. Windows x64 Python 3.12.3, Git 2.55.0, clean main, no S2/private data per receipt. Owner replied next under the explicit no-sync condition; no manual sync is owner-confirmed, not independently measured local HEAD. No source changes or CI between legs. Both benign diagnostic legs PASS, task03 consumed. S2 adapter migration and actual S2 execution remain separate. No new acceptance, P0 55%, R0.

## Stage 2 reusable S2 identity candidate

Physical diagnostic pilot PASS. Source-only candidate: add schema2 fixed S2 adapter s2-existing-browser-v3, canonical consecutive IDs from 05, exact derived branch/path, original fixed typed limits, expiry, exact historical predecessor receipt and reconciled HELD disposition, explicit reviewed retry bound to new task ID. Task04 legacy receipt remains reviewable; live legacy S2 rejected. Original historical 01/02/03 checks retained. Verify all proof/adapter bytes against reviewed local checkout, immutable source and live main before executing; only manifest changes may avoid sync. Raw proof operation ID bound to explicit validated task ID, fixed receipt basename within unique journal; legacy historical projection remains supported. Offline children use DEVNULL, actual interactive child inherits input and retains manual START. No auto-click or live provider testing. Existing proof's map/provider/acceptance rules unchanged. New offline manifest, prior hold, raw identity, child/input and parser tests prepared, not executed yet. S2 task04 consumed, active diagnostic03 reconciled, no new READY task. Guided browser acceptance is a separate subsequent change. P0 55%, R0.

## Stage 2 offline verified

[Receipt](WORKSPACE_V21_S2_IDENTITY_OFFLINE_RECEIPT.json), [run](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/actions/runs/46683688737), job142771683304 attempt1 SUCCESS. 276 exact source pins; 7 legacy workspace, 8 legacy S2, 7 V2.1 diagnostic and 5 reusable S2 groups, 43 proof cases PASS. Disarmed dad9692e2bb6aab2951384e225612db28b9ee237, original source tree restored. Tests include manifest scope and expiry, negative predecessor-state checks, raw identity, fixed child command and offline input isolation. Positive full historical predecessor roundtrip and physical S2 execution not yet demonstrated. Next guided proof interface and offline integration, keeping actual live acceptance separate. S2 task04 consumed, no new READY task. P0 55%, R0.

## Stage 3 guided acceptance candidate

Task04 stopped with incomplete evidence despite successful rendering. The S2 proof now proposes a deterministic guide: start, confirm initial Gauteng, 100 actual local interactions including keyboard and marker, confirm each regional view, return and confirm Gauteng, block and exercise one local interaction, reconnect and confirm, then normal Finish. Controls are enabled only for the current required step; errors direct the owner to a distinct Stop and save evidence control that remains available and requires confirmation. The guide does not issue automated interactions or provider requests, modify consent, change provider resource caps or change the Python acceptance gate. A pure JavaScript state-sequence regression is added; physical rendering and browser accessibility still require actual evidence. No READY task; S2 suspended. P0 55%, R0.

Added a disposable local Git predecessor fixture for a future schema-2 S2 identity: expired historical manifest, exact source and proof pins, held receipt on isolated ref, positive verification and wrong-ref/disposition holds. No actual provider or device execution. This tests a subsequent reusable predecessor, not the exact historical task04 transition on the physical laptop.

## Stage 3 offline verified

[Receipt](WORKSPACE_V21_GUIDED_S2_OFFLINE_RECEIPT.json), [run](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/actions/runs/46685446945), job142778041303 attempt1 SUCCESS. Exact 278 pins, 28 unittest groups, positive historical schema2 predecessor fixture, pure guided state sequence, 43 S2 proof cases PASS. Disarmed 49531fabda58a9e78c817f179a361e8fda5eb565, exact source tree restored. Not a physical browser test or legacy task04 actual transition test. No live task; P0 55%, R0. Next inactive reusable CI preparation and integrated verification.

## Stage 4 fixed offline CI renderer candidate

An inactive template at `qa/workspace/templates/workspace-offline-v1.yml.txt` and pure stdlib `scripts/workspace_ci.py` replace repeated hand-authored substitutions for the fixed workspace regression suite. Inputs are strictly typed slug, immutable source/tree and exact source pin inventory; all branch/path, authority, mode, caps, commands and permissions are derived or fixed. No arbitrary shell strings, network calls, Git writes, workflow activation or implicit authorisation. The rendered workflow requires public standard hosted Windows x64, one push from exact source, attempt 1, marker blob/diff verification, read-only token, exact tree and complete pin inventory, and bounded fixed test steps. Test the renderer by deterministic local fixture, negative inputs and byte-for-byte comparison with actual activation on hosted CI. The main branch remains workflow-free; explicit reviewed activation and terminal reconciliation/disarm still use the existing connector. No physical device or S2 execution. Source only, offline gate pending; P0 55%, R0.

## Stage 4 offline verified

[Receipt](WORKSPACE_V21_CI_RENDERER_OFFLINE_RECEIPT.json), [run](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/actions/runs/46686854192), job142783077583 attempt1 SUCCESS. Exact 282 pins, 32 unittest groups, guide sequence, actual activation byte-for-byte renderer match, 43 S2 proof cases PASS. Disarmed 3009ab700613660063e311510c90417d3a80255e, exact source tree restored. Fixed suite generation verified; engineering activation/reconciliation remain controlled. Integrated offline suite and earlier physical diagnostic pilot pass. Physical guided S2 and actual legacy task04 transition remain outstanding. No live task; P0 55%, R0.

## Stage 5 integrated physical task05 READY

Owner explicitly authorises one fresh bounded S2 physical session under D-158/D-159 with existing manual START consent, original acceptance, all safeguards and R0. Exact offline-verified source 948dba916a08ede68cb79ee3674609bd2aa7bdc6, tree 167d4ff45bad8d980a1aca28b79d2e1ce91be361, runner 0b4022a76f086366d668f2283514f49666d08586, seven proof/adapter pins bound by new schema2 manifest. Prior [task04 receipt](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/commit/340b2074cdeb49965869e2d0e7d328f260d18b92) independently verified as consumed HELD; task05 receipt ref absent at preparation. No executable changes or new CI needed. Expires 2026-12-03T16:14:21Z.

Run in existing repository in Administrator PowerShell, separate commands:

```powershell
py -3 scripts/repo_flow.py sync
```

After successful prompt return:

```powershell
py -3 -B scripts/workspace.py run
```

Owner personally reads current [terms](https://openfreemap.org/tos/) and [privacy](https://openfreemap.org/privacy/), manually types START only if agreeing. Existing ordinary browser, actual printed localhost URL. Follow guided controls: Start online; confirm initial Gauteng; complete 100 manual local interactions including Tab/Enter on asset and map marker click; confirm national, Cape Town, Durban individually; return and confirm Gauteng; block provider, verify stale local facts and exercise local selection/filter; reconnect once and confirm; Finish and save evidence. Stop and save remains available for incomplete/error evidence; close only the proof tab after save. One session max 10min,128 requests,32MiB aggregate,4MiB each,20s per request; fresh advisory and exact package still checked at actual execution. No automated interactions, provider consent assumption, retries, installation, or billing. Automatic receipt publication is not acceptance. Review original P0.11 gate independently; P0 55% until earned. Physical integration and actual legacy task04 transition pending. R0 additional service cost.

## Stage 5 actual task05 HELD

[Actual receipt](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/commit/9fab6c7b87aebb69c83f91c8826be0bdf20afd1c). Task05 exact source parent, one added receipt path, manifest binding and remote ref verified. 43 offline checks, explicit START, fresh empty advisory response for 27 identities, exact archive/five hashes, 29 HTTP200 provider responses (2868859 bytes), TileJSON attribution verified, cleanup true. Actual screenshot shows Gauteng rendering and guided UI, counter100/100, pointer recorded, keyboard pending at capture; owner later says Enter works and clicked done. Session ended at 600.11s with SESSION_DEADLINE, PROVIDER_UNAVAILABLE, SESSION_TIMEOUT and browser:null; no saved interaction samples, view confirmations, keyboard or recovery evidence. Do not infer final completion or independent provider outage from deadline error. Physical integrated controller/receipt transport and guided rendering observed, full S2 acceptance HELD, task consumed. Owner reports manual test taxing and requests automation. Do not request another 100 manual interactions or replay consumed task.

[Proposed lower-burden verification design](WORKSPACE_V21_S2_AUTOMATION_REFINEMENT.md). No new executable changes or approval to alter the acceptance gate; no new task.

## Split refinement offline verified

[D-161 split method](WORKSPACE_V21_S2_AUTOMATION_REFINEMENT.md), [offline receipt](WORKSPACE_V21_SPLIT_OFFLINE_RECEIPT.json): 284 pins, 33 groups, 55 checks, guide and renderer byte match PASS. Task05 timeout reconciled, S2 suspended; physical split integration pending. Historical 100-manual-interaction method superseded; do not replay.

## Task06 physical split READY

Owner explicitly authorises one bounded R0 physical split-verification session under D-158/159/160/161, with all existing limits, consent, security and acceptance requirements preserved. Source `325ee15b4bb278bb4c2fc3833b39af48d76bfd88`, tree `ede4a59163d0189fd844e3d28023d1a7cd26dd7f`, runner `4fa5ab7d00bc39f0e009f1d226d15ba54817b56e`; seven proof/adapter pins in [manifest](../../workspace/ACTIVE_TASK.json). Actual offline run 46693573835/job142807294733 success and disarm to exact source tree confirmed; prior task05 held receipt consumed and independently checked, task06 receipt ref absent before activation. Main/source have no workflow paths; no new CI or executable changes. Expires 2026-12-03T17:22:25Z.

In the existing repository in Administrator PowerShell, run separately:

```powershell
py -3 scripts/repo_flow.py sync
```

After successful return:

```powershell
py -3 -B scripts/workspace.py run
```

Review [provider terms](https://openfreemap.org/tos/) and [privacy](https://openfreemap.org/privacy/) personally; type START only if consenting. Open the actual printed localhost URL in an existing ordinary browser (never elevated); keep tab visible while local 100-action benchmark runs. After local gate passes, manually Start online; follow guide for initial Gauteng confirmation, actual live keyboard, pointer, filter, national/Cape Town/Durban and return Gauteng geography/attribution, blocked local interaction and single reconnect. Finish only when guide allows; on error Stop and save evidence, preserve journal, no retry. Original 600s/128 requests/32MiB aggregate/4MiB each/20s each; zero automated provider traffic, no installs or billing. Expected WORKSPACE_RECEIPT_PUBLISHED or verified WORKSPACE_ALREADY_PUBLISHED; report next or short WORKSPACE_STOP code. Review actual isolated receipt independently before awarding points. No physical execution or P0 credit yet; P0 55%.

## Task06 actual HELD before browser

[Actual receipt](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/commit/e3377218a4698c10ac4e2104da48e306af72bf36). Task06 actual owner-local receipt verified: exact source parent, sole receipt path, manifest binding, remote ref and screenshot raw SHA256 match. Sync structural PASS (287 files/1592 links/106 requirements, owner screenshot). 55 offline checks PASS, manual START recorded, advisory POST HTTP200 empty, MapLibre 6.20.0 archive GET HTTP200 only 4063187 of expected 6560075 bytes recorded, no final SHA256/ms, no asset hashes, no local server/browser or live provider requests; child exit1, cleanup true. Public projection UNRECOGNISED_ERROR masks raw exception; exact cause unproven. Task consumed HELD; preserve local raw receipt and retrieve only errors field with SHA check, no repeat or new live session. P0 55%.

## Task06 TLS correction source prepared

Owner screenshot of read-only raw errors field shows SSLWantReadError, immediate acquisition exception (owner-reported, raw file not independently rehashed in this turn; prior terminal digest matches published receipt). Underlying network/timeout cause not established. D-143 bounded correction prepared: fixed-length archive body only, wait on same TLS socket for read/write readiness under original monotonic deadline; no second HTTP request, no provider read retry, no chunked/unknown-length continuation, no verification or cap relaxation. Record elapsed on failed reads and allowlist safe exception class names, keep unknown/private content masked. Eight targeted mocked cases passed in assistant Linux sandbox using isolated transcribed correction functions; no full committed-source test, actual Windows TLS, or CI run. Source changes include integrated 8 proof cases and one adapter projection group; expected full suite 63 proof cases and 34 unittest groups, not yet executed. Fresh session separate approval, task06 remains consumed and suspended. P0 55%.

Python 3.12 [TLS non-blocking socket documentation](https://docs.python.org/3.12/library/ssl.html#notes-on-non-blocking-sockets) explains WANT_READ/WANT_WRITE and readiness waiting. The original package hashes, advisory checks, TLS certificate verification, 20-second request bound, byte caps, manual consent and provider forwarding policy remain unchanged. No network replay or task activation. The exact complete GitHub source could not be fetched directly into the assistant sandbox (DNS unavailable); isolated test functions were transcribed and executed there, not the full source checkout. Run full exact offline suite before issuing any new physical task.

## Task06 TLS correction offline verified

[Receipt](WORKSPACE_V21_TLS_CORRECTION_OFFLINE_RECEIPT.json), [run](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/actions/runs/46708957020), job142862819564 attempt1 SUCCESS. 287 source pins, 34 unittest groups, 63 proof cases (8 TLS mock cases), guide and actual renderer match. Disarmed c293c1d7b43947ff4b9cabfcc8997312bed4ec00, exact source tree restored. No actual physical acquisition, map browser or P0 acceptance. Task06 consumed/suspended. Fresh bounded task07 requires explicit session authority before READY; no current owner command. P0 55%, R0.

## Task07 TLS corrected physical split READY

Owner explicitly authorises one bounded R0 physical split-verification session under D-158 through D-161. Exact corrected source `caf551c1aefcae8c24766b1900d3dcf246c4a2be`, tree `cf9ed99a804a57c49d84107ed7a9f918b6b490bd`, runner `4fa5ab7d00bc39f0e009f1d226d15ba54817b56e`; seven proof/adapter pins in [manifest](../../workspace/ACTIVE_TASK.json). Offline run46708957020/job142862819564 terminal PASS (287 pins, 34 groups, 63 proof checks), disarm verified. Prior task06 consumed HELD, new receipt ref absent at preparation. No executable changes or new CI. Expires 2026-12-03T18:03:13Z.

Use existing clean repository in Administrator PowerShell, separately:

```powershell
py -3 scripts/repo_flow.py sync
```

After successful prompt return:

```powershell
py -3 -B scripts/workspace.py run
```

Review [terms](https://openfreemap.org/tos/) and [privacy](https://openfreemap.org/privacy/) personally; manually type START only if consenting. Open the actual printed localhost address in existing ordinary browser. Keep tab visible during automated local 100-action benchmark; after it passes click Start online, confirm initial Gauteng, toggle Filter active once, Tab/Enter on an asset and click blue marker. Follow national/Cape/Durban and return Gauteng confirmations, blocked local interaction, reconnect and Finish and save. On error Stop and save, preserve journal, no rerun. Original 600s/128 requests/32MiB aggregate/4MiB resource/20s request limits unchanged, no new installation or billing, no automated provider traffic. TLS correction only handles safe fixed-length archive continuation within original deadline; actual download and physical acceptance remain unverified. Report next on WORKSPACE_RECEIPT_PUBLISHED or short WORKSPACE_STOP code. No new acceptance, P0 55%, R0.

## Task07 actual acquisition timeout and proposed amendment

[Actual receipt](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/commit/ed4e4040689719ddcad4803be4a822e9024ee120). Task07 actual owner-local HELD receipt independently verified: exact source parent, sole receipt path, live ref, manifest/source binding and screenshot raw SHA256 match. Owner sync structural PASS (288 files/1595 links/106 requirements); 63 offline checks PASS; START recorded; fresh advisory POST HTTP200 empty in 984ms; exact MapLibre archive GET HTTP200, 3489783 of 6560075 bytes at 20000ms, TimeoutError, no final hash or asset verification; no local server/browser, no map provider calls; cleanup true, child exit1. Corrected diagnostic projection preserved exact timeout; physical TLS readiness continuation itself not evidenced. Compared to task06, repeated partial acquisitions establish deadline exhaustion in task07, not underlying network cause. Task07 consumed and suspended, no replay. P0 55%.

Proposed (not approved): distinguish one exact pinned dependency archive acquisition from ordinary map provider requests. Task07 average wire throughput ~174489 bytes/s implies ~37.6s for the full archive at constant rate, not a guarantee. Set 120s monotonic total deadline for the single exact MapLibre 6.20.0 archive GET only, keeping the 20s fresh advisory and every provider request bound, 16MiB compressed/64MiB expanded/5000 entries, pinned length/SHA256/SHA512/inventory/assets, TLS verification, no redirects, no retries, no cache or new dependencies. Keep original 600s browser session and 900s child ceiling, verify time budget and deadline with new offline tests; no new traffic until separately authorised physical task. This alters the existing acquisition limit and requires explicit owner amendment, not an implicit D-143 scope expansion. No new task08 activation, executable change, CI or P0 credit at reconciliation.

## D-162 archive-only deadline source amendment

Owner replied 'okay lets continue' following the explicit 120s archive-only proposal and discussion of download speed/cache. Interpreted narrowly as assent to prepare this amendment and bounded offline regression only; no cache implementation, new physical session or live provider authority inferred. D-162 changes only exact pinned MapLibre 6.20.0 archive GET deadline 20s -> 120s. Guard denies extended timeout for non-archive URL, POST, different cap or >120s. Advisory and provider 20s, 600s browser, 900s child timeout, all byte/hash/rights/security gates and no retries unchanged. Nominal 20+120+600=740s leaves 160s within existing child ceiling for consent/preflight/overheads; cooperative HTTP deadline and outer subprocess ceiling retained, not a guarantee of completion. Archive-only receipt elapsed telemetry cap now 900000ms to preserve failure evidence, not authority to run longer. Eleven new offline proof cases and one projection group prepared; expected 74 proof checks and 35 unittest groups, not executed. Task07 consumed/suspended, no cache, acquisition, device execution or new P0 acceptance.

Source-only preparation; no test execution claimed at publication. [D-162](../DECISIONS.md#d-162--archive-only-deadline-amendment-approved-for-source-and-offline-verification) governs this change. Offline CI remains fixed, no actual acquisition. Historical task07 receipt and original pins retained.

## D-162 archive-only deadline offline verified

[Receipt](WORKSPACE_V21_ARCHIVE_DEADLINE_OFFLINE_RECEIPT.json), [run](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/actions/runs/46713830224), job142880329152 attempt1 SUCCESS. 288 source pins, 35 unittest groups, 74 proof checks (11 new deadline cases), archive failure telemetry, guide and actual renderer match. Disarmed 7d5e1901864f6595bb2cbd055af51d31e7f63902, exact source tree restored. No physical acquisition, map browser or P0 acceptance. Task07 consumed/suspended. Fresh bounded task08 requires explicit session authority before READY. D-162 archive 120s only, advisory/provider 20s, browser 600s and child 900s retained. No cache or current owner command. P0 55%, R0.

## Task08 D162 physical split READY

Owner explicitly authorises one bounded R0 physical split-verification session using verified D-162 archive deadline correction. Exact source `dd4ce99115c10677e209d0c581ad3eae7718b884`, tree `00e77d26a375a2717d6f65506379f5acb9300af0`, runner `4fa5ab7d00bc39f0e009f1d226d15ba54817b56e`; seven proof/adapter pins in [manifest](../../workspace/ACTIVE_TASK.json). Offline run46713830224/job142880329152 terminal PASS (288 pins, 35 groups, 74 proof checks), disarm verified. Prior task07 consumed HELD, new receipt ref absent at preparation. No executable changes or new CI. Expires 2026-12-03T18:37:41Z.

Use existing clean repository in Administrator PowerShell, separately:

```powershell
py -3 scripts/repo_flow.py sync
```

After successful prompt return:

```powershell
py -3 -B scripts/workspace.py run
```

Review [terms](https://openfreemap.org/tos/) and [privacy](https://openfreemap.org/privacy/) personally; manually type START only if consenting. Allow the single exact archive download up to 120s; open the actual printed localhost address in existing ordinary browser. Keep tab visible during automated local 100-action benchmark; after it passes click Start online, confirm initial Gauteng, toggle Filter active once, Tab/Enter on an asset and click blue marker. Follow national/Cape/Durban and return Gauteng confirmations, blocked local interaction, reconnect and Finish and save. On error Stop and save, preserve journal, no rerun. D-162 archive-only 120s exception; advisory/provider 20s, 600s browser/128 requests/32MiB aggregate/4MiB resource, 900s child ceiling unchanged. No cache, installation, billing or automated provider traffic. Actual download and physical acceptance remain unverified. Report next on WORKSPACE_RECEIPT_PUBLISHED or short WORKSPACE_STOP code. No new acceptance, P0 55%, R0.

## Task08 physical partial success and terminal timeout

[Actual receipt](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/commit/e4358602a4708f620565696cb34c32925b2ac79b). Task08 actual owner-local HELD independently verified: exact source parent, sole receipt path, live receipt ref, manifest/source/runner binding and screenshot raw SHA256 match. Owner structural sync PASS 289 files/1601 links/106 requirements; 74 offline checks PASS, START, fresh advisory empty 27 identities, exact MapLibre 6560075 bytes and pinned SHA256 in 2750ms, five asset hashes, fixture CSP, target WebGL2. Zero provider requests in local phase; 100 local samples 50 list/50 filter, exact initial parity and local complete, p95 34.8ms <=500ms. 33 provider HTTP200/3069066 charged bytes; TileJSON attribution verified; 3 live samples filter/keyboard/pointer, five confirmed visits initial Gauteng/national/Cape/Durban/return Gauteng with attribution and Gauteng parity. Sequence26 accepted in blocked phase, blockedParity/staleShown true, blockedInteraction false, reconnectParity/reconnected false; screenshots show selection change asset2 and snapshot hold but no accepted subsequent snapshot. Session 600.01s, SESSION_TIMEOUT, browser null, session_held false, cleanup true, child exit1. Source gates all POST including snapshot/finish on <600s; POST exception path returns 400 without reason. Deadline expiry is confirmed terminal failure and plausible snapshot rejection cause, exact rejected POST reason not retained; screenshots alone not proof of full recovery or final acceptance. Task08 consumed/suspended, no replay. P0 55%.

Next in-scope review: authoritative browser time display and bounded save-before-deadline reserve within existing 600s, strict safe POST rejection diagnostics and offline full sequence/timeout regression. The user took intermediate screenshots and sought guidance during the timed session; these exchanges can consume the time window. Provide a complete concise guided sequence before the next physical session and request only terminal evidence. Do not attribute exact snapshot rejection to time alone: no rejection reason recorded. Do not extend live limits or relax acceptance; no automatic provider traffic, no new physical authority, no executable changes or CI at this reconciliation.

## D-163 targeted recovery source preparation

Owner 'okay next' after recommendation for targeted recovery and explicit evidence-combination policy change; interpreted narrowly as assent to D-163 source preparation and fixed offline regression for two-session review, not a new physical/provider execution. Preserve Task08 immutable HELD receipt e4358602a4708f620565696cb34c32925b2ac79b and qualifying measured/visible evidence only. Task09 distinct targeted-gauteng-recovery-v1 protocol, exact ID, fresh advisory/archive, automated 100 local list/filter baseline and zero local provider calls retained, manual initial Gauteng confirmation, block, one trusted local operation, single reconnect and confirmed restored Gauteng, final exact parity and complete recovery receipt. No regional tour or duplicate live input spot checks. Do not transplant past samples, visits or flags into new receipt. Combined P0.11 review only if both independently verified receipts bind exact source and reviewed compatible unchanged fixture/data/overlay/provider policy/dependency pins, actual target environment and qualifying evidence, and new recovery gate completes within limits. No automatic acceptance. Countdown from loopback server, conservative client time, no new activity in last 45s, automatic local-only HELD save at 30s if still incomplete, no extension beyond 600s; safe POST rejection codes and existing atomic snapshots. Actual timer/GUI/Windows IO remains unverified. No new traffic, cache, retry, installation, paid use or M1. Task08 stays consumed, no task09 activation or P0 points.

[Task08 receipt](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/commit/e4358602a4708f620565696cb34c32925b2ac79b). Current source preparation has not been executed. Add real loopback recovery and strict projection negatives before bounded offline activation.

## D-163 recovery regression prepared

New actual loopback synthetic transition/receipt fixtures exercise local clock, foreign origin denial, baseline, block, blocked action, early reconnect denial, phase/sequence checks, atomic write failure and private-data-free diagnostic, reconnect and final evidence, reserve and provider denial. Recovery projection requires exact two confirmed Gauteng visits and one blocked operation, fresh local benchmark, no transplanted spot checks, strict parity and no errors; package/advisory identity and completion metadata required. Browser captures blocked selected/filter state and checks it after reconnect. Original full-session validation retained for historical receipts. No new physical execution. Expected 101 proof cases and 36 unittest groups; not executed.

## D-163 targeted recovery offline verified

[Receipt](WORKSPACE_V21_TARGETED_RECOVERY_OFFLINE_RECEIPT.json), [run](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/actions/runs/46722385288), job142911010465 attempt1 SUCCESS. 289 source pins, 36 unittest groups, 101 proof checks (27 recovery loopback cases), recovery projection, guide and actual renderer match. Disarmed b9a26de16fd0d91c2b8da0cb5051190c17ebaaf9, exact source tree restored. Synthetic/offline only; actual timer, physical download, blocked/reconnect and final receipt remain unverified. Task08 consumed/suspended. Fresh bounded task09 requires explicit authority before READY. Preserve D-162 and D-163 limits, no cache or new provider traffic. Combined acceptance requires independent review of both receipts and source compatibility. P0 55%, R0.

## Task09 D163 targeted recovery READY

Owner explicitly authorises one bounded R0 targeted physical recovery session using verified D-163 source. Exact source `a9a9bcaf13bb84dae1be92df91ecb51c29b86acd`, tree `766b8d5b922cfed8fa10fd1e519814cc14e65007`, runner `4fa5ab7d00bc39f0e009f1d226d15ba54817b56e`; seven proof/adapter pins in [manifest](../../workspace/ACTIVE_TASK.json). Offline run46722385288/job142911010465 terminal PASS (289 pins, 36 groups, 101 proof checks), disarm verified. Prior task08 consumed HELD, qualifying evidence preserved; new receipt ref absent at preparation. No executable changes or new CI. Expires 2026-12-03T19:09:46Z.

Use existing clean repository in Administrator PowerShell, separately:

```powershell
py -3 scripts/repo_flow.py sync
```

After successful prompt return:

```powershell
py -3 -B scripts/workspace.py run
```

Expect S2_OFFLINE_PASS 101. Review [terms](https://openfreemap.org/tos/) and [privacy](https://openfreemap.org/privacy/) personally; manually type START only if consenting. Open printed localhost in existing ordinary browser. Keep tab visible for automated 100 local actions, then click Start online, Confirm visible geography for initial Gauteng, Block provider, select one different local asset or toggle filter, Reconnect once, Confirm visible geography for restored Gauteng, Finish and save evidence. Follow guide without intermediate screenshots/chat or regional tour. On hold Stop and save, no replay. Original 600s/128 requests/32MiB aggregate/4MiB resource/20s provider limits and D-162 archive 120s, child ceiling 900s unchanged. Last 45s reserved for save; incomplete auto-save at 30s is local-only. No cache, installation, billing or automated provider traffic. Physical recovery and final receipt unverified; combined evidence/source compatibility review required. Report terminal WORKSPACE_RECEIPT_PUBLISHED or short WORKSPACE_STOP code. P0 55%, R0.

## D-163 combined physical acceptance

D-163 combined physical review PASS at bounded P0.11 scope. Task08 immutable HELD receipt e4358602a4708f620565696cb34c32925b2ac79b provides qualifying 100 real local samples p95 34.8ms, 50/50 list/filter, WebGL2, 3 genuine live spot checks, five confirmed visits including return Gauteng, blocked stale state; terminal timeout and incomplete recovery retained. Task09 actual receipt 5865ce3b2cfff134bee586eebd63cb20d9553545 independently retrieved, exact source parent/sole receipt path/ref/manifest binding, exit0, REVIEW_REQUIRED, 101 offline checks, zero errors, 76.94s, 100 local samples p95 39.5ms, 22 HTTP200/1426692 charged bytes, two confirmed Gauteng visits, block/stale/local action/reconnect and complete final evidence, exact 150/100 IDs and selected asset0 parity, cleanup true. Both exact archive/advisory, identical five asset hashes, unchanged fixture and core overlay/parity functions, pinned style, tile version 20261122_124456_pt, same provider allowlist and resource bounds; D-163 changes guide/clock/snapshot diagnostics and recovery gate, not core fixture. Owner-local raw hash from published adapter, not independently read from machine. No single-session complete P0.11 claim; no real provider SLA, production load, road routing, OS-wide traffic/privilege attestation, redistribution clearance or M1. No replay or new CI. P0.11 5 points, P0 12/20=60%, P0-C2/5=40%, R0.

[Full review](../engineering/m0/P0_11_COMBINED_PHYSICAL_ACCEPTANCE_REVIEW.md). No new owner command or physical task.
