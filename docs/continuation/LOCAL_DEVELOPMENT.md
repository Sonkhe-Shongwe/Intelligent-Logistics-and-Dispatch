# Local development | canonical workspace

Use the existing owner-selected GitHub Desktop checkout. The local machine path remains owner-local. No second checkout, relocation, reset, clean, forced push or decision-specific routine build directory. Preserve owner modifications and existing local records.

## Consolidated owner workflow (D240)

Historical R1–R3 and CI37 owner-entry evidence retained. D246 A1/A2 partial physical observations are preserved in the integrated handoff; remaining owner tests are paused until end-stage under the D246 follow-up. Use build instructions only when live state routes local execution. Follow [live state](../../CONTINUATION_STATE.json) and [experience specification](../specification/MAP_FIRST_EXPERIENCE.md); use the single integrated handoff:

1. Stop the running application normally (Ctrl+C in the console). Inspect GitHub Desktop local changes; preserve them and fetch/fast-forward main only if safe.
2. In PowerShell in the existing checkout, run:

```powershell
.\Build.bat
# Launch separately only after the console explicitly reports BUILD SUCCEEDED.
# Do not rely on the batch exit code alone.
# .\.runtime\development\publish\RecoveryProof.exe
```

3. Only launch following successful publish. Alternatively open that same executable directly from Explorer. After READY, open https://localhost:53130/ and sign in with existing private credentials. Stop via Ctrl+C. If build fails, do not launch stale output; report the actual error without resetting the database.
4. Reconcile the previously observed plan and committed tick 15, then collect actual read-only renders for visual review before resuming the [integrated owner acceptance walkthrough](INTEGRATED_OWNER_ACCEPTANCE.md) at unconsumed work. Do not replay publication, departure or prior clock advance. Record actual results, not assumed passes.

## Boundaries

- Build.bat uses the installed SDK, locked NuGet restore and reviewed retained archives; copies missing reviewed archives from the existing historical D237 feed if present. No legacy script replay or new .NET package acquisition. D241 adds optional reviewed MapLibre staging through Python and the fixed public npm archive/advisory endpoints; on failure the core build remains usable without the renderer. No provider traffic until explicit interactive map load.
- Generated feed, package cache and publish output remain in ignored .runtime/development. Build.bat publishes into publish-next, uses the native PowerShell validator (no batch validator or file-comparison subprocess) to check required executable/native/runtime files and byte parity of the fixture and core web assets, then stages the optional reviewed map renderer. Only then does it promote the candidate to publish, retaining any previous generated build in a publish-retained-* folder. If interrupted, stop and inspect or move the generated candidate before rebuilding; never reset private data. An unsuccessful build must not be launched. Private database/logs remain in existing LocalAppData LaPioche_LocalPreview_D234. Preserve them across upgrades; no reset.
- D239 permits inherited ordinary Windows session privileges, including an already elevated session; prefer least privilege where available. No mandatory elevation, UAC/trust/ACL changes or bespoke launch attestation. Historical proof routes unchanged.
- Local launch, reopen and inventory/custody walkthrough already demonstrated. Subsequent hosted integration/browser results are recorded in the [scorecard](../PROJECT_STATUS_CURRENT.md); they do not establish owner-local execution. Later owner screenshots show authenticated national overview, directory, fleet catalogue, custody and planning parity at bounded read-only scope; exact local SHA and new build console not supplied. See [walkthrough observations](P6_OWNER_WALKTHROUGH_OBSERVATIONS.md). No rebuild solely for docs or historical checks.

[Live state](../../CONTINUATION_STATE.json) | [Delivery policy](DELIVERY_EXECUTION_POLICY.md) | [Previous workflow](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/blob/815f0a1814f21656a62f085c2ac11ed8f8a1f200/docs/continuation/LOCAL_DEVELOPMENT.md)


D246 authorised the [existing-core physical entry A1](INTEGRATED_OWNER_ACCEPTANCE.md#d246-active-existing-core-physical-entry); its partial observations are retained. The subsequent [owner pause](INTEGRATED_OWNER_ACCEPTANCE.md#d246-follow-up--owner-testing-paused) controls. Use the canonical build/measurement sequence only when the live task explicitly routes end-stage or a genuine owner-only boundary. No routing admission or historical operation replay.
