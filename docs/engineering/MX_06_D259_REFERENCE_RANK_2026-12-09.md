# D259 | Frozen reference to managed catalogue ranking

9 December 2026. Isolated source under D259; no operational admission, migration, provider traffic or new dependency. [Frozen oracle](../../proofs/m0/d259_frozen_road_reference.mjs) remains unchanged.

Independent V8 exhaustive simple-state enumeration compared all 40 literal objective results, finding 28 candidate paths over 20 profile/intent cells. It agrees with the original label-correcting reference, including two infeasible cells. Two candidate paths (AC/CA, one per profile) permit reversal in the frozen model only. The unchanged application same-ray guard must reject these; for duration-minimising ACA both profiles the permissible alternative is AX/XC/CA, 3,400,000 mm, 900 tenths, versus frozen unrestricted 3,900,000 mm, 800 tenths. Two objective differences are expected and explicitly reported; not globally equal optimum on identical constraints. No waiver of actual turn admission.

[Managed isolated ranking](../../src/LaPioche.Recovery/RoadCandidateRanking.cs) takes a declared candidate universe and exact intent, applies existing immutable tour validation and cost calculation, reports missing/unknown and rejected entries individually, holds selection if coverage is incomplete, rejects duplicate/unexpected keys, ranks accepted candidates deterministically by objective then secondary metric then ordinal ID. No application endpoint or operational optimiser changes. Test transcription of the fixed graph and literal outcomes uses exhaustive simple-state enumeration; it checks all candidate exact costs, both reference and guarded rankings, stale/context/duplicate/missing controls. Synthetic coordinates are intentionally schematic; no real route geometry or full legal load model. Empty universe in this proof derives from exhaustive finite reference enumeration only; production unknown coverage cannot infer infeasibility.

Adapted V8 enumeration: 40/40 reference checks, 28 paths, 2 held reversal candidates, 2 expected guarded objective differences. [CI105](../continuation/BROWSER_CI_105_RESULT.json) exact native PASS consumed, including literal objective comparison, 28 paths and the guarded differences. No operational parity. No acceptance movement. R0.


[CI104 terminal receipt](../continuation/BROWSER_CI_104_RESULT.json) consumed: previous disposable transaction source PASS, no rank verification. Native rank now verified in CI105; do not replay CI104 or CI105.

[Post-CI105 closure decision](MX_06_D259_POST_CI105_CLOSURE_2026-12-09.md) prepared; material boundaries remain.
