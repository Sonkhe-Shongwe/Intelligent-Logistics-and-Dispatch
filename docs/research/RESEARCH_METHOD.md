# Research method and exit gates

For each authorised batch:
1. Identify scoped questions and dependencies, including owner-approved vs proposed requirements.
2. Seek primary sources first: official government and standards bodies, provider documentation, actual open-source repositories and licences, peer-reviewed research, and credible industry evidence. Use independent accounts for practical limitations; mark anecdotal evidence. Check current versions, dates and geography. Do not cite a page that was not inspected.
3. Compare alternatives against Lapioche's scale assumptions, user workflow, correctness, cost, maintainability, developer effort, hardware, deployment and privacy. Avoid false precision in scoring; declare weighting and uncertain inputs.
4. Challenge assumptions with counterexamples, negative paths, cost/quota and licence checks, SA coverage, correctness and failure analysis. Separate documentation claims from actual measured evidence.
5. Record conclusions, recommendations, open issues and decisions needed; identify dependencies, early risk proofs and measurable acceptance ideas. Clearly distinguish research, design, prototype, tested implementation and production acceptance.
6. Write one coherent report; update relevant source/risk/decision records by reference, live state and next action. Verify Git publication. Present the results for review.

## Report template

- Batch ID, date, scope and status
- Research questions and exclusions
- Current assumptions and owner decisions
- Evidence and source IDs (claim-level references)
- Alternatives and evaluation criteria
- Findings and Lapioche implications
- Risks, contradictions and limitations
- Recommendations (not approvals)
- Decision requests and measurable proof plan
- Exit review, unresolved dependencies and next action

A batch reaches REVIEW once its evidence package is verified in Git. CLOSED requires owner acceptance of the bounded package, not blanket approval of all proposed technical choices. A batch can be blocked with useful partial evidence. No speculative benchmarks, fake source citations or unsupported completion percentages.
