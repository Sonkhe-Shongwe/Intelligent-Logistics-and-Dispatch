# D-173 | Scoped curl admission and integrated recovery source

2 December 2026. [Preparation](P0_14_D173_ACQUISITION_PREPARATION_2026-12-02.md), [D-172 original hold](P0_14_D172_OWNER_RESULT_2026-12-02.md). Base 152cdbdc61beb69236d4edff76e0bfb0ede7f5ab. Owner diagnostic screenshot transcribed: system curl 8.22.0/libcurl 8.22.0, Schannel, zlib 1.3.2, WinIDN WinLDAP, release date reported 2026-09-03, file version 8.22.0; SHA256 a6092ef37a7f41cc7cf1a8ff1192aa294e82c73fda0fd2143d813c46b81e55a2; Windows 26H2 build 26300.9974; previous .runtime/joint-assets absent. No direct access to binary or device. [Microsoft KB5132061](https://support.microsoft.com/en-us/servicing/os/windows-11/2026/11/kb5132061-windows-11-24h2-25h2-26h2-security-update) matches build, but does not establish a curl backport. Do not claim patched binary.

## Proportionate assurance under D-156

[Upstream vulnerability table](https://curl.se/docs/vulnerabilities.html) reports 21 advisories for upstream 8.22.0; [full table](https://curl.se/docs/security.html) reviewed. Published 8.23.0 contains upstream corrections, but installation/replacement not authorised. Admission is restricted to two separately launched, credential-free, direct HTTPS HTTP/1.1 requests to fixed npm URLs, not general security clearance for curl 8.22.0. Version/backend/hash/build must match at runtime; system path and exact working-tree pins, disabled curlrc/proxy/netrc/client cert auto-selection, no redirects, no alternate protocol, no cookie/HSTS files, no multipart forms, no connection reuse across operations, explicit output filename, bounded response/time and TLS verification (including normal OS certificate validation) retained. No raw server headers/credential logs.

| Upstream CVE (2026) | Restricted exposure |
| --- | --- |
| 92392 (high) | HTTP/2 upload excluded by HTTP/1.1; vendor [recommends avoiding HTTP/2](https://curl.se/docs/CVE-2026-92392.html) |
| 86415 | [Schannel client-certificate connection reuse](https://curl.se/docs/CVE-2026-86415.html): automatic client cert disabled, no redirect or connection reuse |
| 86414 | [Proxy credential leak](https://curl.se/docs/CVE-2026-86414.html): no proxy or credentials |
| 94266 | No netrc or effective-URL logging |
| 94265, 86413, 87861 | No Negotiate/authentication or redirects |
| 107929 | No local interface override or connection reuse |
| 107928 | No WebSockets, Schannel not GnuTLS |
| 92391 | No MIME/multipart form tree |
| 92390 | Fixed output, no remote-header filename option |
| 92389, 92388, 92387 | No TFTP, FTP, IMAP, POP3 or SMTP |
| 92386, 86412 | No cookie jar |
| 87866 | Schannel not wolfSSL; TLS verification retained |
| 87865, 86410 | No SSH/SFTP/SCP or redirect |
| 87863, 87862 | No HSTS persistence or HTTP downgrade, HTTPS only |

All 21 entries mapped by affected feature; residual risk is that vendor build provenance/backports and unobserved runtime features cannot be independently verified; no blanket assertion of vulnerability absence. Under D-156, credible system path, recorded identity, exact feature exclusions and no credentials permit the narrow proof subject to local gates. [curl manual](https://curl.se/docs/manpage.html) confirms max-filesize streaming support since 8.4.0. No new npm requests or actual curl execution in assistant sandbox. No OS certificate validation bypass. On changed build/hash/version, HOLD.

## Exact offline source evidence

- [joint_acquire.py](../../../proofs/m0/joint_acquire.py) blob cee0c5833e4623403e9bad103d21e20216ed1f65 SHA256 e4cc80a7ad956e365bfb68a396fa374e43b2f20735512d92bca155c2d34c4b72; 10/10 Python 3.13.5 Linux tests, 0.023s, exit 0. Existing fault cases re-run after explicit no-client-cert/no-netrc/no-location flags, connection close and minimal environment.
- [joint_d173.py](../../../proofs/m0/joint_d173.py) blob 26d4f335be8a4eb6c546bd780bc0017d31153ef9 SHA256 69ae673179005fe7a94f20569f44bde7411267260f8d76d70ec511e8af95962b; 11/11 tests, 0.021s, exit 0. Synthetic manifest/source/previous receipt/journal gates, wrong executable rejected before launch, actual tiny-file cache hit/miss/corrupt/failed-advisory/failed-inventory cases with mocked transfer and archive extraction callback. No network, actual Windows curl process, real archive or physical run in these tests. Existing D-172 physical controller and pinned full archive validation reused without source changes. Eight-module offline gate required on owner before consent. Windows-specific hardlink/cache behaviour, actual archive and workload remain unverified; do not claim physical acceptance.

Cache private Git-ignored dedicated directory, one exact SHA256-named archive 6560075 bytes; no unexpected contents, reparse or hardlink alias accepted. Full pinned archive SHA256/SHA512/shape/inventory/native/asset and notice validation through unchanged D-172 function, current empty advisory gate; cache hit avoids GET, miss one exact GET; no partial promotion. Previously observed successful archive and applicable notices retained in historical evidence; no redistribution. Actual storage and licence inventory final signoff remains outstanding. Old journal and manifest consumed; no retry. New operation not issued in this source checkpoint.

P0 14/20 70%; P0-C 4/5 80%; P0.14 NOT_RUN; R0. No CI, installation, live geography, native OR-Tools, production or M1.

## Activation handoff

Exact source commit b7141ba44bbb08d01a9e63732dc4027fe462bb98, tree 0e5b23d052247b1604cd3d89f67f34ec4a74de4b. Separate [D-173 manifest](../../../proofs/m0/joint_activation_d173.json) pins 23 exact files, including unchanged consumed D-172 manifest and all 20 original source blobs. No workflows at source tree. Owner sync in repository root with `py -3 scripts/repo_flow.py sync`; after successful sync, `py -3 -I -B proofs/m0/joint_d173.py --run <full introducing activation commit SHA>` (exact SHA supplied in handoff; not moving HEAD). Preflight checks exact curl build/hash/version and previous journal, then eight-module offline gate before START. Use ordinary non-elevated existing browser manually; no installation, new provider geography, retry, CI or M1. Archive retained only after exact full validation; if subsequent workload holds, cache remains. Exit 0 means REVIEW_REQUIRED, exit 2 HELD; neither automatically grants acceptance. Preserve .runtime/joint/D173-P014-JOINT-02/receipt.json and .runtime/dependencies/maplibre-6.20.0/6e38bea528895e64b5c9fd14971233bb863566a627b97073c0e18c567c277451.tgz if present; submit sanitised receipt and exit code. Never replay or delete a journal. No actual Windows test, curl transfer, archive validation or physical acceptance observed at activation publication.
