# P0.15 A2 | C3 root-cause review and discriminating next action

30 November 2026. User requested diagnosis, not another activation. Verified C3 run [46491187450](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/actions/runs/46491187450), job 142103904129, first attempt, terminal failure; exact source df21234e802291fd3b36dd944b8d8c18d56e0c48, activation d3097228f1f2475a891a0e5b3b7e56580ae167d1, all 195 source pins passed. [Actual controller receipt](P0_D143_A2_ZOOM_C3_RECEIPT.json).

## Failure progression

| Attempt | Actual evidence | Disposition |
| --- | --- | --- |
| A2 initial | Missing import-time manifest; no browser startup | Corrected by exact two inert metadata files |
| C2 | Import closure, Chrome/driver, initial eight owned processes passed; image identity Win32 5 at blank observation | C3 bounded inventory recheck |
| C3 | One Win32 5 followed by independent PID disappearance; complete fresh inventory subsequently succeeded; exact local design loaded, two consecutive owned foreground/focus samples | Earlier failure mechanism evidenced as transient in this run; no live inaccessible identity waived |
| C3 remaining | Requested 1366x768 content viewport; actual 1028x637, outer1044x788, DPR1; width deviation338px exceeds24px gate | REQUESTED_DESKTOP_WIDTH_UNAVAILABLE; no zoom action/case performed |

## Confirmed versus unconfirmed

The precise failure is the controller's first width gate after requesting WebDriver window rect. It computed outer size from prior outer-minus-inner dimensions, requested a resize, waited 0.3s, clicked the warm theme, measured the actual content width and stopped. This is not a prototype overflow, keyboard zoom, CSS or application defect. Both themes and four screens previously rendered at exact 1366x768 and 1920x1080, with 16 half-width reflow checks, keyboard/focus, reduced motion and selected contrast >=5.86:1; those are not actual browser zoom. The 32-case cross-product of zoom and desktop width is the authored C-series proof design and is retained for now, not a newly invented scorecard row.

A hosted screen/work-area limit or Chrome/WebDriver window constraint is plausible, not established: no native display/work-area metrics, requested outer rectangle, WebDriver returned rectangle, baseline geometry or resize stabilisation samples were recorded in C3. The actual screen resolution cannot be inferred reliably from the outer window size. 1920 was not attempted. No conclusion that this hosted runner cannot support either requested width; no evidence yet that native Ctrl+keypad plus changes real page zoom in this proof.

## Corrective plan under D-143

1. Retain the exact prototype, C3 native ownership/cleanup checks and all original layout/zoom gates. Capture actual native screen/work-area and browser geometry before resize, requested and returned window rect, bounded post-resize stabilisation, DPR and display capability/available modes. Check for browser/desktop constraint before asserting a cause.
2. If an ordinary supported temporary display mode on the disposable hosted session can accommodate the requested content size plus browser chrome, review the official Windows display API and use only a documented supported nonpersistent change within existing runner scope, with restoration and verification in cleanup. Never modify registry/policy, escalate privileges, bypass restrictions, acquire display tools or alter owner device. If no supported mode or operation denied, hold the exact-size lane. No unsupported resolution or fake viewport claim.
3. Verify real native Ctrl+zoom/reset and DPR/viewport geometry on actual foreground browser. If exact widths achievable, retain 32 cases at original sizes. If not, distinguish actual zoom at available size from previous exact viewport/reflow evidence. Consider a separately reviewed combined-evidence disposition at original P0.15 scope; do not silently award the 32-case gate or change acceptance. Owner-local evidence is a fallback if necessary.
4. Keep one standard public Windows job at a time, <=10min, no new acquisition/build/cache/artifact; exact source, unique marker, bounded diagnostics, receipt and disarm. No repeat of unchanged C3 or unmeasured width assumptions.

C3 owned browser/driver cleanup verified, independent inventories [0,0], no explicit external requests, no build/cache/artifact, controller 8.288056s. Disarmed b22d81a98f9873bd327d2994047384ca6faa8fb5, sole false guard and exactly one matching run verified. P0.15 remains PARTIAL, P0 10/20 (50%), P0.13 PASS unchanged. D-143 standing corrective authority remains valid. No new CI activation in this diagnosis checkpoint.
