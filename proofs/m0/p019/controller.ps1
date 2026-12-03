# D-187 source-only orchestration boundary. No commands issued.
# Deliberately contains no process launch, network change, restore or cleanup.
param()
$ErrorActionPreference='Stop'
throw 'SOURCE_ONLY: controller activation, privilege/TLS/cache and build admission not prepared'
# Future reviewed controller must bind exact immutable source/fixture and output
# hashes, verify D-160 fixed medium-integrity same-user/session child before resume,
# reserve a fresh private owned directory and persistent journal before START,
# confirm ordinary owner browser and exact admitted HTTPS certificate, then start
# the fixed executable only. Observe physical connectivity without public probes.
# Stop gracefully through reviewed local controller IPC, never arbitrary PID kill.
# R05 new PID; R07 call provider-consistent backup via reviewed controller IPC.
# Retain proof state/receipt on any uncertain outcome, no retries or automatic
# cleanup; only after receipt review use exact owned-directory cleanup authority.
