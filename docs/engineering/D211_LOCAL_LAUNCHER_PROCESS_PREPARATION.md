# D211 | Direct apphost process/controller preparation

Basis bca76abba3de850ec5bd8c7feea5ca60d4011698; D213 compile receipt reconciled and consumed. Source-only authority D211. No new build, launch, certificate, trust or physical activation. P0 18/20, R0.

## Delivered source component

[LocalRecoveryProcess.cs](../../src/LaPioche.Recovery/LocalRecoveryProcess.cs) prepares the direct apphost owned-process controller. It uses the existing Windows access-token query APIs (D194 historical integrity interval 0x2000 to below 0x3000), direct RecoveryProof.exe, fixed original/restored lane names, redirected stdin/stdout, child waits for a fixed START word, independent parent token observation before admission, same admitted user/session, non-elevation, exact apphost hash, fixed snapshot/backup/stop commands and actual child PID/exit. The D208 independent oracle and state decoder are reused via a partial-class adapter, without modifying CiProcess.cs, running hosted flags or copying its temporary certificate handling. Emergency cleanup only kills the owned child and is explicitly not graceful acceptance. No new dependency, scheduled task, token borrowing, background service, browser launch or permanent device change.

The component is deliberately not wired into Program.Main. Program.SourceOnly remains true, original Program/CiProcess/project/lock unchanged; no new reachable entry, no physical acceptance. Source review only; Windows C# compilation, interop and runtime untested. The actual admitted SID/session, complete output inventory and exact certificate/private-lane selection are required before a future caller may use these primitives; do not infer admission from apphost manifest or historical success. No executable or owner command issued.

## Next material source work

Prepare the minimal owner-facing foreground controller and fixed child dispatcher design behind the existing SourceOnly guard: existing ordinary GUI entry (no non-admin terminal), private new session/receipt roots, current process safety review with D202 unknown preserved, exact current-user trusted localhost certificate/key and normal browser evidence, fresh synthetic credential generated locally (no real credentials or publication), manual R01–09 disconnect/reconnect checkpoints, independent state oracle, backup/isolated restore and bounded cleanup. Reuse the existing RunHost and RecoveryStore rather than a new runtime. Review complete source and combined compile/activation plan; any new build, runtime activation or trust change requires exact separate authority. No repeated D213 compile.

Source review at preparation: 9 static literal/scope assertions, no parser/compiler or local execution. Limitations: the GUI, activation binding, full private root/output admission, certificate admission and physical orchestration are not implemented in this component; it is not a complete launcher or release.
