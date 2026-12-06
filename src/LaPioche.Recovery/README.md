# LaPioché local application foundation

D238 macro-first P1 development. Existing ASP.NET Core host, SQLite, framework Identity, six-screen preview and historical proof routes retained. Normal no-argument RecoveryProof.exe startup is distinct from special proof/CI routes. Ordinary startup source now uses the current framework identity and rejects administrator role rather than native token inspection; private local data, existing certificate checks and loopback HTTPS retained.

## Routine development

Use the existing working repository, safe fast-forward only after preserving local changes, and the installed SDK/locked package versions. Standard restore and publish with reviewed package sources and audit, then ordinary Windows Explorer launch of the published RecoveryProof.exe. Owner command-line terminals remain Administrator for compilation only. No descriptor, launch expiry or special approval for routine builds. Do not run old one-use D237 script again. Do not start runtime from elevated terminal. No new trust change.

The existing D237 successful publish (previous source) is at `%LOCALAPPDATA%\LaPioche_D237_LocalCompile_01\publish\RecoveryProof.exe`; may be used for immediate ordinary preview observation without rebuilding. The new D238 source requires a subsequent standard build. Keep the console open; save fictional password privately on first start, then manually open https://localhost:53130/ after READY. Username fictional-writer; never send password or commit local data. Ctrl+C for graceful shutdown. Actual local startup and login not yet verified.

For the next ordinary build use conventional Git and dotnet with existing reviewed retained packages (D237 stage contains a retained feed, package cache and NuGet.Config; confirm availability, use locked restore and normal audit). No per-file retrieval or manual hash receipts; do not overwrite historical publish. Detailed concrete local build handoff belongs to P1-A if needed after actual launch observation.

[Historical foundation evidence](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/blob/6c582cccf13504d64a7e0c6bd738f3c76b0e4a78/src/LaPioche.Recovery/README.md) | [D237 compile receipt](../../docs/engineering/D237_LOCAL_COMPILE_01_RESULT.json) | [Current phase workflow](../../docs/specification/PHASE_WORKFLOW.md).
