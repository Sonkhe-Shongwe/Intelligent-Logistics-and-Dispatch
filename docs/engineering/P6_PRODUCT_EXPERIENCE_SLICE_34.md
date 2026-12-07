# P6 | Slice 34 task-oriented dispatch and journey actions

D243 product polish continues from slice 33 and consumed CI28. Owner R4 remains paused at the last observed committed tick 15; no owner database access or replay.

- Dispatch now shows demand, review and approval stages, with side-by-side strategy summaries derived from the actual preview, service/unserved totals and estimated fuel/distance. Empty comparison content is withheld until a preview exists. Detailed comparison, allocations, unserved causes, independent consolidation and CSV remain available; approval remains explicit and the server revalidates publication.
- Single- and two-stop event desks now sit before the journey board and history. The selected assignment exposes committed stage and custody, and only action-relevant inputs are displayed. Existing selection, confirmation, expected tick and server validation remain authoritative. No new event or write path.
- Responsive layout, existing stable element IDs, same application, no dependency/provider/schema changes or costs.

Verification: connector-side source checks confirm unique DOM IDs, all previous IDs retained, new literal JS element references present. No actual runtime, hosted test or visual render was executed for this slice. CI28 is previous-source evidence only. Continue resources and analytics, then consolidated browser/render review before owner acceptance. No new earned P-series points; R0 additional expenditure.

Subsequent evidence: [CI30 bounded PASS](../continuation/BROWSER_CI_30_RESULT.json) verifies the combined slice 34/35 focused and retained browser assertions. Actual owner-local visuals and acceptance remain pending.
