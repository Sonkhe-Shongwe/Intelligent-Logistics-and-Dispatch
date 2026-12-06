# Local development | canonical workspace

D238 implementation convention, 6 December 2026. The owner identified the existing GitHub Desktop checkout as the single local development workspace. Keep it in place. No clone, move, reset, clean, force push, new worktree or decision-specific build directories for routine work. Preserve existing local modifications and historical evidence.

## One routine
1. Close the running application gracefully with Ctrl+C if active. In GitHub Desktop select main, inspect local changes and preserve them; fetch and fast-forward only when safe. Do not discard changes.
2. From Administrator PowerShell in this checkout, run `.\Build.bat`. The script compiles only. It uses the pinned SDK/lockfile, reviewed retained package archives and existing NuGet signature/audit configuration. Missing archives are copied into the ignored local feed from the historical D237 stage when available; no legacy script is executed. The feed, package cache and publish output remain at fixed locations inside .runtime/development. No new package acquisition or installation. Existing NuGet audit source is retained.
3. Only after BUILD SUCCEEDED, open `.runtime/development/publish/RecoveryProof.exe` directly from ordinary, non-elevated Explorer. Do not run from Administrator terminal. Open https://localhost:53130/ in an ordinary browser after READY; first-start generated password stays private. Stop with Ctrl+C. Reuse this executable path for all routine builds.
4. Report actual build/startup result and the feature tested. On a build failure do not launch stale or partially published output. No extra CI for this local handoff.

## Local boundaries
- Source: existing GitHub Desktop checkout. Generated files: existing ignored .runtime/development, plus standard ignored bin/obj. Private application database/logs remain in existing LocalAppData LaPioche_LocalPreview_D234; no data relocation or reset.
- Historical D237 publish and all previous workspaces are retained as evidence, not active development locations.
- Owner screenshot showed D237 HELD stage=ADMISSION code=ADMIN_TOKEN. Actual elevation versus historical token-check defect is not established. D238 framework check still rejects administrators. If it returns the same code, establish the actual process context before changing source; no UAC/trust/ACL modification or elevated app/browser.
- Build.bat is the permanent build entry point; launch/stop use the standard executable/console rather than a batch wrapper that might inherit elevation. Separate test entry point will be added when meaningful application tests need it. This source-level workflow has not yet been executed on owner Windows.

[Current state](../../CONTINUATION_STATE.json) | [D238 policy](DELIVERY_EXECUTION_POLICY.md)
