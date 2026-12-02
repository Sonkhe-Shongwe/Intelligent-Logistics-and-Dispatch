# P0.14 | Acquisition reliability research | 2 December 2026

Owner asked to research the actual problem and an efficient solution. Research-only, no D-173 authority inferred. Exact baseline 60c6efb125b9ed53e66056e21b71ff99c46e4a54; [D-172 result](P0_14_D172_OWNER_RESULT_2026-12-02.md). No npm requests, provider calls, installation, CI, owner execution, cache creation or activation. R0.

## Evidence and limits

Selected historical attempts from live state and exact receipts:
- S2 Task06: 4,063,187/6,560,075 bytes, SSLWantReadError (owner screenshot field), held.
- S2 Task07: 3,489,783 bytes, TimeoutError at 20,000 ms, held.
- S2 Task08: complete 6,560,075 bytes in 2,750 ms; later browser session held, not archive failure.
- S2 Task09: [receipt at exact commit](https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/blob/5865ce3b2cfff134bee586eebd63cb20d9553545/workspace/receipts/D158-S2-WORKSPACE-09.json), complete exact archive SHA256 6e38bea528895e64b5c9fd14971233bb863566a627b97073c0e18c567c277451 in 2,172 ms, five asset hashes verified.
- D-172: 6,537,153 bytes (22,922 missing), 47,734 ms, no digest; exact exception unknown. Below 120s cap, so deadline breach not established. Both reservations consumed, duplicate correctly refused. Not a representative failure rate; no demonstrated laptop workload failure, registry-wide fault, ISP fault or Python defect.

[Transport](../../../proofs/m0/map-s2/run_s2.py) uses urllib/HTTPResponse.read1 and private nested socket attributes, conditional same-response select wait, deadline checks, Content-Length verification; final archive gates reject incomplete data. D-172 [launcher](../../../proofs/m0/joint_launch.py) retains only uppercase ValueError strings, collapses RuntimeError and transport exceptions to generic HELD; does not retain declared Content-Length. S2 explicitly deletes disposable assets in finally. D-172 checks existing five asset pins but acquisition remains disposable. Repeated downloads are an avoidable architectural dependency; existing legitimate asset availability unknown.

Actual local in-memory experiment, Python 3.13.5 (no socket/network): HTTPResponse over fake file-like socket, response HTTP200 Content-Length10, body 7 bytes. read1(4) loop closed after 7 bytes with response.length=3 and no exception; unbounded read() instead raised IncompleteRead, partial7, expected_remaining3. This confirms need for explicit byte accounting, not evidence of the real Windows failure or a reason to switch to unbounded reads.

## External research

- [RFC 9112 HTTP/1.1](https://www.rfc-editor.org/rfc/rfc9112.html) incomplete framing, early EOF and content-length requirements.
- [Python 3.12 SSL docs](https://docs.python.org/3.12/library/ssl.html) SSLWantRead/Write versus EOF and TLS error semantics.
- [Microsoft curl on Windows](https://learn.microsoft.com/en-us/windows/curl/) built-in curl.exe and PowerShell 5.1 alias distinction.
- [curl command manual](https://curl.se/docs/manpage.html) size/time/config/protocol controls; max-filesize streaming enforcement caveat before 8.4.0.
- [libcurl error codes](https://curl.se/libcurl/c/libcurl-errors.html) distinguish partial transfer (18), timeout (28), TLS connection (35), receive (56) and certificate error (60).
- [npm cache docs](https://docs.npmjs.com/cli/commands/npm-cache/) content-addressed integrity verification; inspiration, not proposal to run npm or alter its cache.

## Recommended distinct recovery proposal (not approved)

1. Separate dependency readiness from physical run. First inspect exact known local paths only, no broad disk search; do not reuse partial files or assume historical successful archive still exists. Existing exact five-asset path may be used only with rights and freshness checks.
2. If acquisition required, prefer existing supported, security-reviewed Windows curl.exe (verify local version/TLS backend, fixed system path and trust; no installation). Keep Python orchestration, exact official URL, direct verified TLS, no redirects/retries, disabled default config and proxy use, fixed explicit request, bounded response size and 120s cap; verify version supports streaming cap or independent hard cap. No silent fallback or extra request. Record HTTP status, declared/actual byte lengths, elapsed times, allowlisted failure category and exit code without raw sensitive logs. Preserve existing advisory policy. If curl cannot meet gates, HOLD or separately review Python alternative. No guarantee curl resolves underlying network fault.
3. Proposed private immutable content-addressed dependency cache under ignored .runtime, bounded to the one exact archive (~6.56 MB), stage separately, exact length/SHA256/SHA512/full inventory and five assets incl licence, existing expansion and native-payload guards; promote atomically only after successful validation; rehash and re-inspect before use, current advisory gate remains separate. No partial promotion, symlink/reparse, unreviewed execution, provider payloads, credentials, GitHub upload or redistribution. Explicit new retention authority/rights review needed. Disposable execution copies retained as before. Fail closed on invalid cache.
4. Offline fault fixtures before issuance: short body, reset, timeout, TLS/cert errors, incorrect length/hash, response cap, redirect, corrupt cache, journal replay, atomic promotion and no archive call on verified hit. Current single-use approvals, original physical acceptance and no new provider geography unchanged. Separate explicit approval for any new advisory or GET and fresh physical operation; D-172 consumed, no replay. Prefer acquisition receipt then physical work with verified assets; if successful physical run can be same bounded fresh operation without extra owner command, retain stage checkpoint. No cache installation or automatic retry.

P0 14/20=70%, P0-C4/5=80%, P0.14 NOT_RUN; no new acceptance. Source changes not made. Research batch ledger unchanged.
