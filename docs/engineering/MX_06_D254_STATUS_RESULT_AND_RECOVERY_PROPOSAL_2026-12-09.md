# MX-06 | D254 status result and proposed count-first recovery

9 December 2026. [Prior diagnostic](MX_06_D254_TIMEOUT_DIAGNOSTIC_2026-12-09.md) recommended the status-only curl check. Owner PowerShell screenshot reports HTTP 200, DNS 0.024051s, TCP 0.294111s, TLS 0.839663s, TTFB 1.118491s, total 1.118605s. [Receipt](MX_06_D254_STATUS_RESULT.json). Cumulative timings; individual TCP after DNS 270.060ms, TLS after TCP 545.552ms, TTFB after TLS 278.828ms, remaining transfer 0.114ms. Successful current connection to status endpoint at reported scope, not proof of earlier network conditions, interpreter capacity, rate slots, query correctness or graph coverage. Body discarded, no slot information. No owner machine access or graph acquisition. D253 consumed and D254 terminal, second attempt retired.

## Recommended single new decision (PROPOSED, NOT AUTHORISED)

Avoid another blind graph request. If explicitly authorised, run one bounded interpreter count-only diagnostic for highway ways in the original inner rectangle, then only if valid positive count <= 50,000 and transport/response diagnostics pass, one revised full graph request, subject to documented fair-use delay and resource controls. The count is a cheap interpreter/road-selection probe, not a full closure count or proof of graph fit. The full graph can exceed the element, byte or reference limits even after a successful count. No automatic retries, alternate server, outer expansion, new routing traffic or native Valhalla. Stop on failure, malformed response, unknown outcome or excessive count. No second request if first fails. No additional status probes required. [Overpass count semantics](https://wiki.openstreetmap.org/wiki/Overpass_API/Overpass_QL) and [public policy](https://dev.overpass-api.de/overpass-doc/en/preface/commons.html).

Count candidate (no geometry or tags):

```text
[out:json][timeout:30][maxsize:33554432];way["highway"] (-34.11578,18.457,-34.09683,18.48119);out count;
```

Count server 30s/32MiB, response cap 16KiB, connect 15s, header inactivity 60s, body inactivity 15s, total 90s. Validate HTTP 200 JSON, no remark, one count pseudo-element, numeric nonnegative count and positive road-way total, no raw geometry. Full graph candidate (exact D252 selection and closure, only changed resource declaration):

```text
[out:json][timeout:90][maxsize:134217728];
way["highway"] (-34.11578,18.457,-34.09683,18.48119)->.roads;
node(w.roads)->.roadnodes;
rel(bw.roads)["type"~"^restriction(:.*)?$"]->.rw;
rel(bn.roadnodes)["type"~"^restriction(:.*)?$"]->.rn;
way["railway"] (-34.11578,18.457,-34.09683,18.48119)->.rails;
(.roads;.roadnodes;.rw;.rn;.rails;); >>; out body;
```

Full server 90s/128MiB, connect 15s, header inactivity 120s, body inactivity 30s, hard overall 180s, 8MiB decoded cap, <=50,000 elements, <=250,000 refs; same endpoint and [original extent](MX_06_D252_GRAPH_INPUT_PROPOSAL.json), attribution and private retention. These proposed resource/timing values are engineering choices, not measured requirements. Server admission may reject larger declared resources. Minimum delay 60s between requests, respect any valid longer Retry-After or stop if beyond bounded delay policy (120s maximum); no concurrency. Record stage, elapsed time, actual status and bounded diagnostics, preserve prior claims; no raw export. Count success does not certify completeness, access, axle semantics or parity. Implementation and synthetic verification still required before activation. No current request authority, no execution of either query, no new CI or application source changes. R0. If count fails or full graph fails, stop and assess separately scoped pre-generated/custom extract or independent application work rather than repeated owner handoffs. All criteria and manual pause retained.

**D255 disposition:** approved by owner, implemented and tested at synthetic/mocked scope. [Live recovery contract and evidence](MX_06_D255_COUNT_FIRST_RECOVERY_2026-12-09.md). Developer DNS held before HTTP; no new count or graph. D253/D254 remain terminal.


**Documentation maintenance, 9 December:** historical query examples above have display-only whitespace after tag selectors to avoid the link checker's false positives. Exact prior wording remains at [the pre-correction revision](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/blob/a7dd4caccc27048f0af6855cb28b812cedcbe737/docs/engineering/MX_06_D254_STATUS_RESULT_AND_RECOVERY_PROPOSAL_2026-12-09.md). This is not an executable request or renewed acquisition authority; D254 and D255 remain consumed, and no further Overpass requests are authorised.
