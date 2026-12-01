# P0.11 S2 | D-158 owner-local interactive proof

**RETIRED DIRECT HANDOFF. Owner confirmed not executed. Do not run the historical command below. Use the new [workspace adapter](../../continuation/WORKSPACE_S2_ADAPTER.md) after its offline gate passes. D-158 provider/consent limits remain binding; D-161 replaces the old manual interaction method. See [approved split method](../../continuation/WORKSPACE_V21_S2_AUTOMATION_REFINEMENT.md).**

Historical D-158 handoff: D-158: Owner explicitly approves P0.11 S2 bounded ordinary interactive OpenFreeMap execution on physical Windows laptop within documented section 3 limits, D-156 proportionate licensing, existing security safeguards and strict R0; autonomous preparation and local execution instructions. S1 C4 reconciled. One ordinary owner-operated Liberty display session, exact source and local preflight, max 10min/128 provider requests/32MiB aggregate/4MiB each/20s each, no automatic retries or bulk collection, no paid/account/billing, no other provider, no real data. Existing approved MapLibre 6.20.0 exact archive and fresh advisory for 27 identities required before local execution; only disposable local fixture, no new installation, no CDN scripts or third-party redistribution. User personally reviews current provider terms/privacy; no assistant acceptance on owner's behalf. No CI/automated provider traffic, routing, M1, production or deployment.

## Source identity and safety

Verified QA branch `qa/p0-11-s2-d158-20261201`, source `3de9e2468e03e76fad0c554653744b9be8286432`, tree `96b36ad65533cfd9161304636a6ae153eb839005`. Seven exact proof blobs (below); no workflows in source tree or main. New source prepared and reviewed by inspection; independent transfer of raw source to the assistant's test container failed, so Python/JavaScript syntax and offline selftests must pass on owner device before execution. Do not claim runtime clearance until actual receipt reviewed. Previously observed target Python 3.12.3, Node 24.22.0, Git, Windows; existing Chrome required, no install if missing. No need to modify existing working copy or close unrelated Chrome sessions. Dedicated temporary proof clone and fresh browser profile; browser must be closed by owner. No OS firewall or packet capture claim; deny-only local proxy, restrictive resolver, CSP and loopback relay. If the proof window remains open or temp cleanup fails, result held; never terminate unrelated browser processes. Preserve original receipt and proof folder, no repeat before reconciliation.

Read [OpenFreeMap terms](https://openfreemap.org/tos/) and [privacy](https://openfreemap.org/privacy/) personally before use. Available official text reviewed 1 December 2026 (terms/privacy last updated 26 February 2025; web copies crawled previously, not live service probe). [Home](https://openfreemap.org/) describes free public instance, no registration/key, no request charge and attribution; [quick start](https://openfreemap.org/quick_start/) documents ordinary interactive Liberty display. No SLA, possible service changes and Cloudflare processing, possible temporary IP logs. Existing internet data/electricity not asserted free. Do not accept terms on owner's behalf. [Exact style licence](https://github.com/hyperknot/openfreemap-styles/blob/006ea5796803ba2df4330888836cb0a8f17473b4/LICENSE.md) retains MIT/BSD-3/CC BY 4.0, Noto OFL, Maki CC0, Natural Earth public domain and [OSM attribution/ODbL](https://www.openstreetmap.org/copyright). Owner ordinary display only; no bulk scraping, persistent offline tile cache or redistribution. Required attribution visible; do not click external links in proof window.

Exact [Liberty style source](https://github.com/hyperknot/openfreemap-styles/blob/006ea5796803ba2df4330888836cb0a8f17473b4/styles/liberty/style.json) blob ca0730f12f398e1a743ddfbbde7336659112e939, 111 layers. Source is not bundled: exact canonical SHA256 93916cbfd913bac9416c9785a670b36a32fabbfcc58805916c47956eba48ad8b after hostname substitution and canonical decimal number tagging. Canonical hash independently generated in JavaScript with standard abc SHA256 self-test, actual live style must match, else HOLD. Publisher [version generator](https://github.com/hyperknot/openfreemap/blob/c093144b4ee4fd741f469811b93f4eb227465665/shared_lib/utils/get_version.py), [TileJSON](https://github.com/hyperknot/openfreemap/blob/c093144b4ee4fd741f469811b93f4eb227465665/linux_host/linux_host_lib/metadata_to_tilejson.py), [nginx](https://github.com/hyperknot/openfreemap/blob/c093144b4ee4fd741f469811b93f4eb227465665/linux_host/linux_host_lib/nginx_config_gen.py) establish version pattern YYYYMMDD_HHMMSS_pt, /planet/{version}/{z}/{x}/{y}.pbf; server can fallback on missing versions, no immutable geography guarantee. Permit only primary planet endpoint, exact reviewed sprite/glyph/raster paths, bounded coordinates, exact HTTPS host, no query/redirect/backup alias. Live unknown paths, style difference, MIME, size or security errors hold. Wire/decoded cap and request time checks, no forwarding proxy or automatic navigation. Provider requests only from owner-initiated ordinary map rendering; no prefetched zoom level, no automated map interactions. Cooperative deadline and local proxy controls are not OS-level traffic proof. Browser event confirmation is owner observed, not independent visual capture. Browser startup acquisition one fresh advisory POST plus one conditional exact MapLibre archive, no npm/build. Package inventory exact 787 entries and five hashes. Provider response bytes retained only transiently in memory, profile cleaned after close. Browser evidence includes actual WebGL2 renderer/viewport, local 150/100 ID parity, 100 interactions p95, keyboard/pointer, per-view owner confirmation and timing, one deliberately blocked local-provider mode and controlled reconnect. This does not establish real provider outage SLA or road routing. 128-request cap may stop session before all views; report hold without widening. Offline syntax/selftests unexecuted here; first local preflight is mandatory.

## Exact PowerShell command (once only)

Open a fresh PowerShell window and paste the whole block. It clones into TEMP without touching the existing repository, verifies exact commit and every proof blob, checks Node syntax and offline Python regression tests. Only after local preflight passes and you personally type START does the launcher acquire the reviewed package and open the proof browser. If any guard fails, stop and share output; do not rerun or substitute another source. No npm install, no paid or new account.

```powershell
$ErrorActionPreference = 'Stop'
$proof = Join-Path $env:TEMP 'LaPioche-S2-D158'
if (Test-Path $proof) { throw 'Existing proof folder: preserve it and report its state; do not repeat.' }
git -c core.autocrlf=false clone --depth 1 --single-branch --branch qa/p0-11-s2-d158-20261201 https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch.git $proof
if ($LASTEXITCODE -ne 0) { throw 'Clone failed' }
Set-Location $proof
if ((git rev-parse HEAD) -ne '3de9e2468e03e76fad0c554653744b9be8286432') { throw 'Unexpected proof revision' }
$pins = @{
    'proofs/m0/map-s2/index.html' = 'a9444468eed821b5dfb1dd6d0a553625d6405f5c'
    'proofs/m0/map-s2/network_guard.py' = 'c9e093fc565a7bce6d08949fa3a29328309da7f3'
    'proofs/m0/map-s2/pins.json' = '25309ba14fd4330aabe29e4d73979dcc3d31048f'
    'proofs/m0/map-s2/proof.css' = '501a209a54028e8406f9c81bbc74f35ef9a90ac8'
    'proofs/m0/map-s2/proof.mjs' = '9fc90353f4d7f7cc3892dc76608281822d0af273'
    'proofs/m0/map-s2/run_s2.py' = 'db79a41e3c5c7c63117d7de508f2050578f06307'
    'proofs/m0/map-s2/tar_guard.py' = 'b7b71e3c3cf45bb1fe357009e73e455bbed97841'
}
foreach ($p in $pins.GetEnumerator()) { if ((git hash-object --no-filters -- $p.Key) -ne $p.Value) { throw 'Proof source integrity failed' } }
if (git status --porcelain) { throw 'Unexpected checkout changes' }
node --check proofs/m0/map-s2/proof.mjs
if ($LASTEXITCODE -ne 0) { throw 'JavaScript syntax check failed' }
py -3 -B proofs/m0/map-s2/run_s2.py --selftest
if ($LASTEXITCODE -ne 0) { throw 'Offline preflight failed; do not proceed' }
py -3 -B proofs/m0/map-s2/run_s2.py
Write-Host ('S2 exit code: ' + $LASTEXITCODE)
Write-Host ('Receipt: ' + (Join-Path $proof 'S2_D158_RECEIPT.json'))
```

## Ordinary interactive session (maximum 10 minutes)

1. On local ready, click **Start online**. Wait for online ready. Confirm visible Gauteng map and attribution using **Confirm visible geography**. If blank/error/hold, use Finish and close the proof window; do not retry.
2. In Gauteng while online, make 100 actual interactions using Filter active and fictional asset list clicks. Include keyboard Tab/Enter selection and one visible asset pointer click on the map. Wait for each control to re-enable and the progress counter to increase. No macros, script or automated clicks.
3. Click **South Africa**, then **Cape Town**, then **Durban** once each. Wait for each map to settle, visually inspect and confirm each using Confirm visible geography. Return to **Gauteng**, wait, confirm. Do not pan/zoom repeatedly or navigate external links. If the cap or unknown path holds, finish and close.
4. Click **Block provider**, confirm local data remains available, then **Reconnect once**. Wait for visible geography, confirm reconnect. Click **Finish and save evidence**, close only the proof window. At timeout/early close, preserve held result; no repeat.
5. Upload `S2_D158_RECEIPT.json` from the temporary proof folder to the chat (and optional screenshot of the map with attribution, no private content). The terminal prints status and receipt SHA256; paste these plus errors if file absent. Do not commit device output yourself. Review status is not acceptance. If preflight fails before receipt, paste the terminal output. Owner-local observed evidence must be reviewed independently before P0.11 credit.

## Status

No local command executed by assistant, no OpenFreeMap style/tile requests, no new CI, no product source/production implementation, no P0.11 points. P0 11/20 (55%), P0.11 PARTIAL. S1 C4 consumed and disarmed; no replay. Native OR-Tools and HeiGIT holds unchanged. R0 no chargeable service. The only next action is owner-local execution or reconciliation of existing result.
