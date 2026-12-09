# P6 | Consolidated local handoff and release readiness

**Historical handoff preparation, not an active command. D246 A1/A2 partial physical observations retained; remaining owner tests paused until end-stage. Preserve committed state.** The pre-D243 handoff remains in immutable [history](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/blob/ace25c2809c694a1da9897c6939cb93c06c7c296/docs/continuation/P6_LOCAL_HANDOFF_AND_RELEASE_READINESS.md). Follow live task only; no previous operation replay. [Experience specification](../specification/MAP_FIRST_EXPERIENCE.md) | [Live state](../../CONTINUATION_STATE.json).

7 December 2026. Hosted build/package/service evidence reconciled; local acceptance and final release not certified. D238/D239/D240/D241/D242, strict R0. The tested application subtree is 3297d5429ba78059ec302dcdf5f55ad8263a8da8, tested HEAD a7645fdfe8f1a499e80f4153bbb75bbc2ae4b363. The pre-refinement checkpoint changed documentation/state only. [Browser CI23](BROWSER_CI_23_RESULT.json) PASS; [Fast CI05](FAST_CI_05_RESULT.json) PASS five cases; [Integration CI20](INTEGRATION_CI_20_RESULT.json) PASS actual publish, 40 retained checks, 6 national, 7 HTTP, 6 closure, 12 scale and 4 process groups. No further CI solely to repeat those results.

## Preserved R4 evidence and future owner entry

Pre-polish hosted browser tested HEAD `ace25c2809c694a1da9897c6939cb93c06c7c296`, application subtree `20724fd93e3f6d928c960872049ad85944ceda02`: [CI27 PASS](BROWSER_CI_27_RESULT.json), including R3 and retained R1/R2; [CI24 PASS](BROWSER_CI_24_RESULT.json) and [CI26 PASS](BROWSER_CI_26_RESULT.json) consumed, [CI25 failure](BROWSER_CI_25_RESULT.json) retained. Relative to CI20 packaging-tested revision, application changes are web HTML/CSS/JS, map module and browser harness only; backend, build scripts and lock are unchanged. CI27 confirms pre-slice-33 compile/browser, not the owner publish or independent process proof for current source. [Owner observations](P6_R4_OWNER_OBSERVATIONS_2026-12-07.md) establish aggregate stock parity, local comparison, 16 published assignments, first departure and tick 15 with one positioned journey. Earlier renderer failed and recovered after refresh; latest local overlay had no online basemap. Owner rejected remaining visual/workflow complexity. [Slice 33](../engineering/P6_PRODUCT_EXPERIENCE_SLICE_33.md) is the first polish batch; Latest [CI28 bounded PASS](BROWSER_CI_28_RESULT.json) tested HEAD `7361fc5800b0b73b309209ac64f0d76ca490411f`, subtree `94b730f4b8b98e5dfa2e8214eb1857044dada2dc`; actual owner-local visual quality and renderer reliability remain unverified. Slices 34 and 35 implemented task-led dispatch/journey actions, resource inspection and outcome-led analytics. [CI29 failure](BROWSER_CI_29_RESULT.json) consumed and corrected; [CI30 bounded PASS](BROWSER_CI_30_RESULT.json) tested HEAD `fac09985f7103a567af550fbfa5a54dcb222bdf4`, application subtree `ed2f1e1fdcbd0a6d9aa2996cb09ac80478912c6e`. Both application syntax checks and 48 retained/grouped browser results plus three server oracles passed. No backend, schema or package change in the polish batch. No screenshots or actual owner-local rendering were obtained. That historical pause is superseded by the active consolidated entry below after CI37; no intermediate owner builds were requested during the final development batch. Reconcile actual private state and resume, never repeat consumed publication, start or tick advance.



1. Stop previous host normally (Ctrl+C). Inspect GitHub Desktop local modifications; preserve them. Fetch and pull main only if safe. Use existing canonical checkout, not a new folder.
2. Open ordinary PowerShell in that checkout. Run `.\Build.bat` and inspect output. Require explicit BUILD SUCCEEDED. If failed or held, stop; report safe error, do not launch stale output, reset database, modify execution policy/trust, or delete retained candidate.
3. Separately run `.\.runtime\development\publish\RecoveryProof.exe` or open that same file from Explorer. Require READY and open https://localhost:53130/. Use existing private credentials. Report safe stage if held; no fresh password requested if existing database opens.
4. First report build outcome, READY, login and actual read-only control tower, inventory and selected active journey state. Compare with preserved plan 0e15085c, NAT-TRK-006, tick 15, 20 dispatched/0 accepted/0 returned and last observed 15 queued departures. Review actual owner-device visual/provider state; share only minimal relevant screenshots if needed, without credentials, private paths or raw logs. Hosted CI37 already supplies ten actual synthetic images, so do not demand redundant screenshots of every surface. Read-only inspection first; review hierarchy, layout, context and actual degraded/provider state against the product quality specification. Do not replay the 16-plan publication, departure or tick-15 advance. Only after actual visual review, resume unconsumed work in the [integrated acceptance walkthrough](INTEGRATED_OWNER_ACCEPTANCE.md). Two coherent rehearsals and actual offline/reconnect/backup remain necessary.

## Selected dependency inventory (bounded, not final shipped BOM)

Reconciled all 13 exact pinned NuGet identities against the current lock; CI20 verified archive identity, locked restore, audit, reviewed imports and native hash. Licence declarations are from the existing [P0.17 bounded rights review](../engineering/m0/P0_17_G_CONSOLIDATED_ACCEPTANCE_2026-12-03.md), not new legal certification or actual distributed notice inventory. Direct/transitive is restore-graph role, not proof of shipped file presence.

| NuGet identity | Version | Lock role | Historical licence declaration |
| --- | --- | --- | --- |
| Microsoft.AspNetCore.Identity.EntityFrameworkCore | 10.0.15 | Direct | MIT |
| Microsoft.Data.Sqlite.Core | 10.0.15 | Transitive | MIT |
| Microsoft.EntityFrameworkCore | 10.0.15 | Direct | MIT |
| Microsoft.EntityFrameworkCore.Abstractions | 10.0.15 | Transitive | MIT |
| Microsoft.EntityFrameworkCore.Analyzers | 10.0.15 | Transitive | MIT |
| Microsoft.EntityFrameworkCore.Relational | 10.0.15 | Direct | MIT |
| Microsoft.EntityFrameworkCore.Sqlite.Core | 10.0.15 | Direct | MIT |
| Microsoft.Extensions.DependencyModel | 10.0.15 | Transitive | MIT |
| SQLite | 3.54.1 | Direct | Public-domain declaration |
| SQLitePCLRaw.bundle_e_sqlite3 | 3.0.5 | Direct | Apache-2.0 |
| SQLitePCLRaw.config.e_sqlite3 | 3.0.5 | Transitive | Apache-2.0 |
| SQLitePCLRaw.core | 3.0.5 | Transitive | Apache-2.0 |
| SQLitePCLRaw.provider.e_sqlite3 | 3.0.5 | Transitive | Apache-2.0 |

Framework-dependent win-x64: SDK 10.0.404 and installed .NET/ASP.NET Core 10.0.15 were verified in CI20, not reverified on owner machine. Standard Windows PowerShell used by the validator, Python for optional map staging; no added dependency or install. MapLibre 6.20.0 optional, pinned archive and five staged assets including LICENSE.txt, latest Browser CI28 scoped advisory check 27 identities. No new provider acquisition or live traffic in CI20. Exact shipped native SQLite and transitive licence/notice composition and current owner-local versions still require review. React/Vite, PostgreSQL, OR-Tools and HeiGIT are not current integrated runtime dependencies; historical candidate studies retained. See [map integration](../engineering/P3_MAPLIBRE_OPENFREEMAP_SLICE_12.md).

## Rights and release holds

| Item | Current boundary |
| --- | --- |
| Own source | D185 reserved rights, no root open-source grant; public repository viewing/forking rights and third-party obligations unaffected. No new distribution or licence authority. |
| Geography | D241 local renderer and optional user-initiated OpenFreeMap only, attribution and bounded relay; actual provider display pending, no live road routing adoption, no bulk harvesting. |
| Identity and images | D181/D242 143 optional planning slots; 55/80 portrait candidates, 6/16 named reusable model slots, zero approved images installed. No copied logos or real records. Prior samples remain under provenance/rights holds. Model names are illustrative, not physical configurations. |
| Actual visuals | Obtain only from the owner's successful local walkthrough with secrets/private paths excluded; no synthetic screenshot presented as actual application evidence. No new imagery acquisition authority. |
| Physical verification | Existing database migration/reopen, offline/reconnect, device workload, live basemap if available, safe backup and isolated restore pending. |
| Final readiness | All original 106 IDs/clauses retained; no automatic BASE/BOUNDED/DEFER change or claim of full production compliance. P6-A/B/C not accepted until evidence and explicit owner release decision. |

No additional expenditure recorded, no billing audit, deployment, publication or release certification. Current score remains in [scorecard](../PROJECT_STATUS_CURRENT.md); this guide owns the handoff, not an alternate progress ledger.

## Latest developer-side checkpoint

[CI36 terminal PASS](BROWSER_CI_36_RESULT.json) covers slices 47–49, nine actual synthetic captures reviewed; selected-location image unavailable due to relay allowlist omission. [Slice 50](../engineering/P6_PRODUCT_EXPERIENCE_SLICE_50.md) corrects that relay and map selection/outstanding review. [CI37 PASS](BROWSER_CI_37_RESULT.json) now consumes that verification and establishes all ten actual synthetic captures, including selected facility. Exact current application tree `88469d0a6d1bcd2c9e98a34504bf9ed7db47b994` is unchanged by this documentation-only checkpoint. Owner R4 entry is active, not passed. All earlier physical, private-state, rights and release holds remain.

## Current routing | 8 December 2026

[Owner observations](P6_R4_OWNER_OBSERVATIONS_2026-12-07.md) establish authenticated control tower, tick 15 and populated basemap; exact build/READY and private journey detail not established. Owner requests higher aesthetic/automation ambition and road paths. Further routine local testing paused; [blueprint](../specification/PINNACLE_PRODUCT_BLUEPRINT.md) and live state route discovery. Earlier active-entry wording is historical, no commands reactivated. All physical, rights and release obligations preserved.

## MX-07 current-source readiness preparation

[CI71](BROWSER_CI_71_RESULT.json) exact application subtree `316250768d82fd2274906f4f947aec1dc4d8e8fb` PASS at hosted browser scope, 64 focused checks, three server oracles and 21 captures; four revised actual analytics images reviewed. Earlier CI20 packaging validation covered five content files; current validator includes seven, with request/projection modules. Integration CI23 requested for actual current-source core publish and retained process/integration checks, not owner-local launch, optional live basemap or release. The [consolidated measurement and decision checklist](INTEGRATED_OWNER_ACCEPTANCE.md#mx-07-consolidated-measurement-and-decision-checklist) supplements A–C without reactivating historical operations. Follow live state for the single read-only entry after verification; preserve prior local changes/private state, do not replay consumed writes. Current rights inventory remains bounded, not final shipped notice/BOM review. All owner, actual zoom, physical, road admission and release gates held.

## Integration CI23 historical source result

[Integration CI23](INTEGRATION_CI_23_RESULT.json) PASS on application subtree `316250768d82fd2274906f4f947aec1dc4d8e8fb`, identical to CI71. Actual framework-dependent core publication, five core files, seven source-content byte comparisons, native hash, 13 locked packages, full retained integration and distinct-process recovery/isolated restoration. Hosted packaging verified; no owner build, physical verification or final shipped rights/notice signoff. The consolidated entry remains prepared rather than active. D246 subsequently approved temporary routing deferral, observed partial A1/A2, then paused remaining physical testing until end-stage. The [integrated checklist](INTEGRATED_OWNER_ACCEPTANCE.md#d246-follow-up--owner-testing-paused) and live state govern future entry. IC24 later verified the optimised core at its own revision; CI23 is historical. Preserve private data and reconcile actual observations before any new operation. No duplicate CI, no automatic release.


## Current exact-source packaging gate

[CI93](BROWSER_CI_93_RESULT.json) verifies the refined interface on application subtree `be5ae961f159122d7409785be301a1f8eed60046`. IC24 actual core publish and independent recovery are historical; IC25 retained independent recovery but no explicit publish marker. IC26 requests current locked publish and content/native parity plus full integration and independent recovery using the same existing lane; require explicit package markers. No distribution, owner build or handoff activation. Existing A1/A2 observations remain partial; physical/human/road/rights/release gates preserved.


## IC26 current core closure and actual candidate inventory audit

[IC26](INTEGRATION_CI_26_RESULT.json) first attempt PASS at exact 255e4a74725f8d1343c7fd04937aa2bfbc709932, same application subtree as CI93: explicit five core/seven content publish marker, locked 13 packages, native hash, retained integration including three dispatch oracles, four independent recovery groups, isolated restoration and cleanup. Current hosted core publish/recovery verified. No owner activation, release or new acceptance.

IC27 adds a read-only audit inside the existing disposable publish gate. Match RID-specific dependency metadata to pinned package identities, compare runtime/native/resource file bytes with the verified package cache, enumerate every candidate file against classified application/content/dependency files (including optional development symbols); hold collisions, reparse points, unknown files and unrecognised runtime mappings. Relay bounded file identities/hashes and exact package licence declaration metadata plus notice-like file counts. This is a core candidate inventory, not actual redistribution clearance, complete notice contents, optional MapLibre composition, framework installation SBOM or legal/security certification. No application source or dependency change. Script authored, PowerShell parser/runtime NOT_RUN; require actual IC27 evidence and diagnose mapping gaps rather than weakening the gate. No distribution, no new provider or additional expenditure.


## IC27 core composition and notice-evidence correction

[IC27](INTEGRATION_CI_27_RESULT.json) first-attempt PASS at b1cef2660566ea54c3fb34ec2658ad1e206022d6; exact 23 files: 11 runtime binaries from 11 packages, seven byte-matched application content files, four core application files and one development-symbol file. EF Analyzers and SQLitePCLRaw bundle contribute no runtime assets. All 13 pinned identities classified: eight MIT expressions, four Apache-2.0 expressions and SQLite 3.54.1 declares LICENSE.txt. Native SQLite hash matches historic P0.17-B. Full file manifest and declarations in receipt; no unknown candidate file, retained dispatch and recovery PASS. No acceptance change.

IC27's notice regex excluded hyphenated THIRD-PARTY-NOTICES.TXT, historically identified in DependencyModel 10.0.15 (78041 bytes, SHA256 6d15e10a101c6bfff2ab4429ed061bf76c456fc4b23ad6b03e0d0f8377148a21). Do not interpret zero counts as absence. Correct scan to inspect the already verified package archives directly, including separated third-party notice/licence names and exact declared licence file. Bounded relative paths, byte length and SHA256, extracted-cache parity when present; no copying/redistribution or notice-content claim. IC28 requests existing lane; no dependency or application change. Compare historical hash, retain any mismatch for review. Exact notice content/embedded composition, optional renderer and framework rights, physical/human evidence and separate release decision remain open. After this correction, consolidate material decision boundaries rather than repeat unchanged CI. R0, PowerShell runtime pending.


## IC28 notice-evidence closure

[IC28](INTEGRATION_CI_28_RESULT.json) first-attempt PASS on exact 1ea862b638fb3b9fa3846b4d40efd9b95b8371cb, same application subtree as CI93/IC26/27. Three archive entries matched extracted cache: Identity THIRD-PARTY-NOTICES.TXT 56748 bytes; DependencyModel THIRD-PARTY-NOTICES.TXT 78041 bytes and exact historical SHA256 6d15e10a101c6bfff2ab4429ed061bf76c456fc4b23ad6b03e0d0f8377148a21; SQLite LICENSE.txt 61 bytes. Full fingerprints in receipt. Retained 23-file classification, 13 pinned identities, dispatch and independent process recovery/cleanup PASS. Corrected filename diagnostic verified. Across IC27/28, 20 file hashes identical; RecoveryProof.dll, .exe and .pdb differ. Cause not established; no byte-reproducible build claim, no retained distribution artifact. Notice content/embedded composition, exact optional MapLibre and framework distribution obligations remain held. Bounded current core developer-side package verification complete; no new CI or acceptance. See consolidated end-stage decision boundary in INTEGRATED_OWNER_ACCEPTANCE.md. No owner activation or distribution permission.
