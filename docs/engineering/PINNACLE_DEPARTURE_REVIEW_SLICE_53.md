# Pinnacle | Contextual departure review slice 53

8 December 2026. D243 existing-shell refinement. [CI42 receipt](../continuation/BROWSER_CI_42_RESULT.json) | [E1 definition](../specification/PINNACLE_E1_DEFINITION.md).

One existing committed assignment queue now previews exact vehicle, driver, destination(s), planned cases and scenario duration where available. Uses the current authorised simulation snapshot and existing directory labels with stable keys. Selecting and opening review is not departure. Single-stop desk repeats exact committed facts; inspection remains explicitly unchecked on entry. Published multi-stop review selects the existing start action, not confirmation or publication. Selected active journey link describes paused/service/closure context without inventing an action or changing server permissions. No auto-prioritisation, scheduler, dispatch mutation or new endpoints; missing snapshot clears review facts. Source-only until CI.

Added browser assertions for selected queue facts, exact destination/driver/vehicle parity and unchanged simulation snapshot through review. Existing explicit departure check and full suite retained. No new dependencies, provider use, owner-local build or acceptance credit.

## CI43 verification

[CI43 receipt](../continuation/BROWSER_CI_43_RESULT.json): all 48 checks, three oracles, seven E1 segments, exact departure facts, no-mutation review and explicit inspection passed; prior viewport thresholds retained. Two complete actual captures inspected. Departure-specific presentation verified by assertions, not standalone visual capture. No human, physical or live-provider acceptance.
