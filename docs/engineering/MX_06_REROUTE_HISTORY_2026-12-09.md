# MX-06 | Bounded synthetic reroute history and stop boundaries

9 December 2026. [CI101](../continuation/BROWSER_CI_101_RESULT.json) verified the prior pairwise contract. D238/D248 synthetic preparation only.

JS and managed contracts now permit a paused start of a later leg at its exact existing stop identifier; arrival at the end of the preceding leg remains held, because it does not prove stop service. The original interior anchor rule remains. A bounded reconstruction of one to eight revisions recomputes cumulative committed metres, joins completed segments, rejects reused version identifiers, stale ticks, changed cargo or vehicle/assignment and inter-revision service ambiguity (later revisions only after positive first-leg progress). The previous plan remains unchanged. Shared synthetic oracle: 1300 metres already committed, 100 more on revised route, 1750 remaining on third revision, 3150 total. Exact outstanding stops retained. No persistence, actual road legality, operational commands, handover combined with reroute or stop-service transitions claimed.

Developer V8 executed exact JS projection with adapted imports/assertions: 177 assertions, including 16 new boundary/history assertions, PASS. Seven managed grouped checks prepared; native compilation and browser/HTTP regression pending. No extra provider or dependency, no physical test. E4-03/04 potential 2.88 overall pp, earned zero. R0.

Next: exact changed-source existing R0 browser CI once; reconcile terminal evidence. Actual admission, duration/parity, physical and release remain held.

**CI102 reconciliation:** [terminal PASS](../continuation/BROWSER_CI_102_RESULT.json), native JS 16 and managed 7 history checks plus retained exact regressions. Bounded synthetic source package complete; no operational admission or acceptance. [Acceptance closure decision](MX_06_ACCEPTANCE_CLOSURE_DECISION_2026-12-09.md) governs proposed next direction subject to actual owner decision.
