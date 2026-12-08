# Pinnacle | Custody reconciliation slice 55

8 December 2026. D243 existing-shell refinement. [CI44 receipt](../continuation/BROWSER_CI_44_RESULT.json) | [E1 definition](../specification/PINNACLE_E1_DEFINITION.md).

Single and two-stop journey desks derive outstanding custody from committed dispatched minus accepted minus returned cases, per selected stop for multi-stop quantities. Explicit Use outstanding action fills only the quantity field, clears confirmation, and never submits. Partial service remains possible; quantities remain operator decisions. Review shows projected total outstanding after a valid proposed quantity, warns about unreconciled closure, and explains that leaving retains custody. Single-stop quantity limits reflect committed outstanding; existing multi-stop limits, handover semantics, permissions, expected tick, transaction validation and closure controls remain. No invented delivery or automatic mutation. Added multi-stop assertions for exact outstanding fill, approval clearing, unchanged snapshot, closure warning and zero-custody review; retain all prior tests and seven E1 segment definitions. Source-only until hosted runtime verification. No new dependencies, provider, owner-local build, expenditure or acceptance credit.

## CI45 verification

[CI45 receipt](../continuation/BROWSER_CI_45_RESULT.json): all 48 checks, seven E1 records, three server oracles, custody fill/no mutation/confirmation/closure assertions passed. Existing map viewport retained. Two analytics captures inspected for next package; custody-specific view not independently captured. Original acceptance unchanged.
