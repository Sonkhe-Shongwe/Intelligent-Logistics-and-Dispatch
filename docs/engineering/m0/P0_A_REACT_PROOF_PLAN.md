# P0.05 stage 2 | React / TypeScript integration proof proposal

28 November 2026. Stage 1 owner-local framework-only build passed at b7a3a7ba198e47fb904ef025421369b1477453f5. See [receipt](P0_A_NATIVE_WEB_STAGE1_RECEIPT.json). Do not rerun unchanged stage 1. P0.05 remains PARTIAL, 0/5, P0 20%, P0-A 80%. This is preparation, not approval or execution.

## Candidate dependency and acquisition scope

Use existing Node 24.22.0/npm 11.19.1 and .NET SDK 10.0.404 x64. Minimal react, react-dom, typescript, vite, @types/react, @types/react-dom; optional Vite React plugin only if justified, no router/UI library/other packages needed for this fixture. React DOM must match React. Vite official [guide](https://vite.dev/guide/) confirms Node minimum 20.19+/22.12+; actual engine ranges and package compatibility require exact metadata. [npm ci v11 docs](https://docs.npmjs.com/cli/v11/commands/npm-ci/) explain frozen lockfile and script controls; no package identity or security guarantee from documentation alone. Sources inspected 28 November 2026.

Read-only official public registry metadata review first: exact current compatible non-prerelease versions, licence, engine/peer requirements, tarball integrity, current advisories; no global install, no npx create/latest execution, no account/token, no credentials in output. Owner explicitly authorises bounded disposable npm dependency acquisition before resolving/installing package files. Freeze direct versions and generated lockfile; inspect registry hosts, integrity, transitives and install scripts; review audit results and rights before execution. npm ci --ignore-scripts as first attempt, no automatic lifecycle script enablement. If native bundler requires an install-time script or package fails, stop and review exact need; no broad override. Use isolated npm cache/config and temporary project, only official public registry; no paid service, no system installs or production changes. Actual versions/lockfile/advisories not yet retrieved or approved; no final library selection. Do not promise network isolation during acquisition.

## Proof sequence and acceptance

1. Confirm clean synced Git HEAD and exact reviewed proof source, capture versions and memory baseline. Generate a disposable minimal React/TS fixture with explicit relative /api/health request and accessible loading, success and error text. Pin SDK, isolate caches, explicitly suppress repeat development certificate creation with DOTNET_GENERATE_ASPNET_CERTIFICATE=false (actual effect to verify; existing certificate left alone).
2. Acquire reviewed dependencies in owned temporary folder, preserve lockfile and SHA256 (no credentials or private paths); typecheck with tsc --noEmit; Vite production build; verify generated index and hashed assets. No development server.
3. Place compiled assets into disposable ASP.NET Core wwwroot before clean framework-only publish. Launch published DLL on 127.0.0.1 dynamic port; verify HTTP 200 index and referenced JS/CSS with expected content types, exact JSON API and 404 for absent endpoint. Confirm browser actually renders React result from backend, not static text; use existing browser/manual evidence or reviewed automation separately authorised. Record browser version, console/network errors and scope. Verify no separate Node dev server, stop only owned process and clean owned temporary files; no graceful shutdown claim absent actual proof.
4. Record exact source SHA/lockfile, UTC run times, invocation and exit, per-case outcomes, raw/selected output and limitations, browser receipt and cleanup. Fail closed on missing required observations; preserve failures. No production code, real data, external identity, database, hosting or new phase. Stage 2 only after scoped acquisition and execution approval; award P0.05 once both stages meet criterion. Full G17-01 and P0.19 still separate.

## Next dependency

Owner approval for the bounded zero-cost temporary React/TypeScript/Vite proof acquisition and execution only, followed by pinned dependency review and exact proof script preparation. No install performed by assistant. 

## Owner authorisation and metadata access checkpoint

Owner explicitly authorised bounded zero-cost acquisition and P0.05 stage 2 proof, review/pin first; no global installation, production implementation or paid services. Prior authorisation dependency resolved. Sandbox registry DNS unavailable; exact package metadata not fully accessible via public web. See [dependency review and metadata handoff](P0_A_REACT_METADATA_REVIEW.md). Owner-local metadata-only probe is the next step; no install or package execution until reviewed exact versions/lockfile. Stage 1 not repeated.

## Metadata and pinned graph handoff

Corrected metadata probe 6/6 PASS; exact direct pins frozen for disposable fixture only. See [metadata receipt](P0_A_REACT_METADATA_SUCCESS_RECEIPT.json) and [review](P0_A_REACT_METADATA_REVIEW.md). Next resolve and audit the lockfile without installing or executing dependencies; inspect complete returned graph and exact bytes before package acquisition. Original authorisation remains sufficient, no new approval requested. Stage 2 remains unexecuted.

## Locked graph and build handoff

[Graph review](P0_A_REACT_LOCKFILE_REVIEW.md) completed for disposable local use only; exact [lockfile](../../../proofs/m0/react_fixture/package-lock.json) preserved. Owner runs [React web probe](../../../proofs/m0/react_web_probe.py) from synced clean checkout. Existing browser opens the local fixture; leave it open until the terminal returns, then close tab and supply JSON receipt/exit code. No repeat resolution, stage 1 or metadata. Probe prepared but not target-tested. P0.05 not yet passed.

## Stage 2 owner screenshot observations (partial receipt)

28 November 2026: owner supplied two screenshots of the integrated proof, PowerShell tail and browser fixture. Visible outer exit code 0, temporary_cleanup PASS, browser_observation status PASS, DOM text `React received backend data: ok / synthetic`, health status ok and fixture synthetic, empty captured errors array, visible true and styled true, UA reports Chrome/158.0.0.0 on Windows x64. Browser screenshot independently displays expected styled text at loopback. Memory before available 0.643 GiB / total 7.804 GiB; after 1.209 GiB / total 7.804 GiB; free disk snapshot 140.53 GiB. Finished UTC 2026-11-28T20:32:11.590596+00:00. Screenshots not published because they show personal browser context, local path and ephemeral nonce; only non-sensitive observations recorded. Terminal appears elevated; recommend normal PowerShell for later probes, no admin required. Prior script expects exit 0 only after all required steps and cleanup, but screenshot tail omits actual source hash, frozen inputs, individual build/installation/HTTP observations, overall JSON status and synced HEAD. Intended source revision 5ab54372b631ad532481550926fe2be84a86d4dc, not yet verified as executed. Evidence promising, P0.05 remains PARTIAL until complete existing receipt and executed revision reconciled. Do not rerun; retrieve already copied JSON or saved temporary receipt and, before further sync/edit, current local HEAD. Browser tab can be closed. No production or full performance/security claim. No score change.

## Final stage 2 acceptance

Complete owner JSON and local HEAD received; [stage 2 receipt](P0_A_REACT_WEB_RECEIPT.json) 19/19 PASS, outer exit 0, source/frozen hashes reconciled, 24 installed versions match frozen Windows graph. [P0-A acceptance report](P0_A_ACCEPTANCE_REPORT.md) records 5/5 and remaining limitations. Earlier pending statements above are historical. Do not rerun. P0.05 earns 5 points; P0 25%, P0-A 100%; owner package signoff separate.
