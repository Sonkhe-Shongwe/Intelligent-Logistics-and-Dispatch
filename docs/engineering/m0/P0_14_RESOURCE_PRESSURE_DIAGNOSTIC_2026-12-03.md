# P0.14 | Read-only resource pressure diagnostic

3 December 2026. Parent 3af32f9989f36fdac90f201e84e0ab2b68434aaa. [D-176 physical result](P0_14_D176_OWNER_RESULT_2026-12-03.md) remains consumed HEADROOM_HELD; no change to its acceptance. Owner-provided process snapshot: 7991 MiB usable physical RAM, WMI free1436MiB, Available MBytes1377, committed14846181376 bytes, commit limit27706843136 bytes, page reads5.972/s and output0/s. Summed working-set context: ordinary Chrome1846MiB, Spotify720MiB, Steam helper115MiB, Copilot84MiB; these may include shared pages and do not quantify recoverable physical memory or causal attribution. No unrelated process termination, system setting change or machine tuning was performed by assistant. Owner has not yet confirmed which applications were closed or whether the later environment is representative.

## Sustained read-only sample

Owner-pasted JSON attachment, 50591 bytes, SHA256 8b79e22a9c37fc4ee9d1059187f86ad02497d71d95ab0bc73db804be5850e9a0. Parsed actual file in Python: 300 records across60 unique timestamps, 60 readings per each of five counters, elapsed59528ms, cadence1000–1030ms. Device name omitted. This was a Get-Counter diagnostic, not the D-176 PDH joint sampler or physical proof.

| Counter | Minimum | Mean | Median | Maximum |
| --- | ---: | ---: | ---: | ---: |
| Available MiB | 1776 | 1862.867 | 1865 | 1977 |
| Committed bytes | 12868304896 | 12947997559.467 | 12919836672 | 13096828928 |
| Page reads/s | 0 | 165.639 | 0.99957 | 4778.762 |
| Pages output/s | 0 | 36.556 | 0 | 914.604 |
| Average disk read seconds | 0 | 0.0003123972 | 0.0002028311 | 0.0038790392 |

60/60 available readings above1024MiB; minimum margin752MiB. 55/60 pages-output readings zero; 20/60 page-read readings zero. Short page-read bursts include three successive readings at ~420,2405,4779/s; disk average read latency remained low during those readings. This does not establish absence of application stalls under joint workload. No claim that a specific app caused the earlier headroom hold; no exact attribution or guaranteed joint minimum extrapolated from baseline. Diagnostic supports consideration of another unchanged physical test if the owner confirms realistic environment and separately authorises it. Preserve ordinary browser and security/system services; do not manufacture fit or impose new admission threshold.

P0 14/20=70%, P0-C4/5=80%, P0.14 HELD. No new physical proof, advisory query, archive GET, cache mutation, install, CI, live geography, M1 or additional expenditure authorised or performed. Original 1GiB joint threshold and paging review unchanged. D-176 and preceding attempts remain consumed. Next: document actual normal application conditions, then seek distinct exact cache-only proof authority; retain same working benchmark and avoid unnecessary algorithm changes. Actual workload and independent paging/provider-scope review still required.
