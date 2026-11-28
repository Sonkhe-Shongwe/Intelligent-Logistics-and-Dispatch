# P0-B B1 | Static archive receipt reconciliation

28 November 2026. Owner uploaded the original JSON receipt and supplied terminal screenshots. Original receipt: 122788 bytes, SHA256 `5290c1c8020dc91d07d56429e83d1a4a58fe6122c2e50b9c7085894a0bfd6bc1`. Original file retained by owner and in conversation; this report preserves material evidence, not original raw JSON or complete verbose certificate traces. No screenshots/private paths published.

## Provenance and recovery

- Before run: no matching temporary receipt found, clean main at 56b905fd5f9d5dc242265f2a484271f4cdfb62d4; five displayed reflog entries fast-forward only. Remote comparison showed three commits ahead, including newly added probe/pins. No evidence of a prior execution through this checkout. Owner then synced to 8980caed78158b04f8b192cb7722626402e7fd15, structural PASS (88 tracked files, 628 links, 106 requirements). Actual local push remains untested.
- Command: `py -3 proofs/m0/database_archive_probe.py` with stdout saved to temporary JSON, outer exit 0. Elevated PowerShell observed, contrary to recommended normal terminal; no admin action requested by script. No direct assistant machine access.
- Source blob 4b2b8caffe3f5d2ac6c06f5d18dde007e3800c2c; LF SHA256 c51a3e1202bdc52ed17718ebc3c676e2b2d3dd8595917b4d94c3b9774ff757d8; CRLF SHA256 83bc49a286286029951f9e98e843ded3cbe818f70cd2f524c9c49f2ab8072dda matches receipt.
- Pins blob 28ce057057845257e3c6a8ee2114ab1786e3c0b5; LF SHA256 7efde95d1537cf52e2c8d8527bbb9aad49515b4d946ea0fe7db9b7c6ece62512; CRLF SHA256 e782281b5d17555775c7144cb191e193dcadff93c48b6a5eb5db3841a623cc2e matches receipt. Both computed from pinned GitHub content, SHA256 implementation checked against known abc vector.
- SDK 10.0.404; 2026-11-28T21:24:49.155597+00:00 to 2026-11-28T21:25:24.022407+00:00 as recorded (34.866810 s; timestamps not independently clock-verified). 30,707,468 bytes total (sum independently reconciled), below 104,857,600-byte limit; cleanup true. Overall REVIEW_REQUIRED; seven INSPECTED_REVIEW_REQUIRED. No rerun.

## Direct archive evidence

All seven exact IDs, versions and raw SHA512 values match [frozen catalog pins](../../../proofs/m0/database_candidate_pins.json); nuspec identities match. Each verifier exit 0, success message and signature entry present. Four Microsoft author signatures and NuGet repository countersignatures; other three repository primary signatures. No warning/error found in retained output (probe bounds output to final 16000 characters). All seven NuGet-reported content hashes differ from raw/catalog hashes; both recorded separately, raw matches satisfy the approved probe rule. No independent re-download or certificate-chain revalidation.

| Package | Version | Bytes | Declared licence | Acceptance flag | Verifier content SHA512 |
| --- | --- | ---: | --- | --- | --- |
| Microsoft.EntityFrameworkCore | 10.0.15 | 1428052 | MIT | true | cp0ocqFrk6SXPy5xAI4gf2RlTk7jO4LcybDGWKp5F5zjPKyn2fEulElXIrCWreQFe8/4u01xoVhscrabhOOnhw== |
| Microsoft.EntityFrameworkCore.Relational | 10.0.15 | 1043731 | MIT | true | 8rEj7IN4+cW1fXkENqCsHeqDrty3izIvWIw6YlXA3sYLPpie1S1MMAWrF3/QjPSI9AWL3sXT6tQqBeNeX6QWEw== |
| Npgsql.EntityFrameworkCore.PostgreSQL | 10.0.4 | 355053 | PostgreSQL | absent | KRFbmHOn260bgSSQTKZsKtvEFW1k1AaZUtb/IPmW31M47qMkzAOglP7FHQgMeqpZeMJ2rjRwczfEUP5lyWUAdA== |
| Microsoft.EntityFrameworkCore.Sqlite.Core | 10.0.15 | 185880 | MIT | true | +StxCQ7r+6JOt37kltnnJo07Ik7KZEPYCNRWgOM0x2Cy4fKYaE8kB3YOwJF//4uIXZdkzvNgtE+6V6HsLZcQMQ== |
| SQLitePCLRaw.bundle_e_sqlite3 | 3.0.5 | 16152 | Apache-2.0 | false | SW8iASIyWMrLzqabUHYQRvALhvD4ylSBsj4PgEVGwc36kQjc9xT5kSV/XQ9rU7nIpBWD+LPyX3Hlw5FzyUzGeQ== |
| SQLite | 3.54.1 | 27581786 | file LICENSE.txt | absent | PVpXeQFwnsQ1vXFEiZR3JYYdzmsPLtxObig62uHVfeVOVX8hAemTpr3bRC1n+eVvrohV2BQ/fuQpXaj59uVnHw== |
| Microsoft.AspNetCore.Identity.EntityFrameworkCore | 10.0.15 | 96814 | MIT | true | vazYMsviWu/+efWfWiD95ZHZZ/SUf10MAfWeJ8ADK8oa5SjLO41NE7ii0eVQhHqWBBXh4s0zMQor2F8J25Oh5g== |

## Licence/native review and residual holds

SQLite signed nuspec points to LICENSE.txt (61 bytes; SHA256 99464c3a88df7b708ce59e462cdcb85f72dfc9b1335b4fcc68be56131b634b95, independently matches supplied text). Exact text with leading/trailing whitespace: SQLite is Public Domain, followed by https://sqlite.org/copyright.html. Resolves missing direct licence identification; no blanket redistribution clearance. Identity THIRD-PARTY-NOTICES.TXT (56748 bytes; SHA256 307d014f65d8482314f1400ddeae7a0cbabb96c2207bcc77f6233cc10588e5d9) also independently matches supplied text. Includes MIT, BSD-style and Apache notices; retain exact original notice when applicable to distribution and review actual graph. Other five packages have SPDX expressions and no matching notice file detected by probe; absence is not clearance. Four Microsoft flags require licence acceptance; owner disposition still needed. Terms links from observed nuspec: https://licenses.nuget.org/MIT, https://licenses.nuget.org/PostgreSQL, https://licenses.nuget.org/Apache-2.0. These are permissive candidates subject to actual terms, copyright/notice retention, Apache conditions and applicable rights review, not automatic acceptance. No paid licence indicated by this direct evidence.

SQLite has 29 native entries. Windows x64 e_sqlite3.dll 2009088 bytes, PE 0x8664; x86 1566208 bytes PE 0x14c; arm64 1832448 bytes PE 0xaa64. Presence/architecture only, not actual load or patched version runtime proof. EF Core buildTransitive/net10.0/Microsoft.EntityFrameworkCore.props and SQLite six build/buildTransitive props/targets (net471, net8.0, net9.0) inventoried; contents not inspected or executed. No package code/restore/database execution reported. No full transitive graph, audit, restore, native runtime, PostgreSQL archive/checksum or deployment clearance. R0 additional expenditure reported; network bytes are not a billing audit.

## Next proposed authority boundary (not approved)

Request explicit owner approval to prepare and run isolated temporary per-provider NuGet restore-only graph resolution/audit using existing .NET SDK, official NuGet.org, exact direct closed versions and separate fresh projects/caches/config; sequential, no paid service or global installation. Approve review of direct MIT terms for the four acceptance-flagged packages (no automatic acceptance by assistant). Require owner review/acceptance of newly discovered licence terms before subsequent use. First prepare reviewed restore-only script with bounded duration/disk/download policy, isolated SDK/project configuration and no inherited repository MSBuild customisation, capture full lockfile/graph, content hashes, advisories, signature/source and licence/notice inventory, preserve failures, stop before build/test/runtime. Restore itself invokes SDK/MSBuild tooling; do not claim no tooling execution. Inspect imported build assets before later build; no unreviewed package targets deliberately invoked. Do not relax audit/source restrictions. No PostgreSQL engine acquisition/installation, database connections, production implementation, hosting or M1. If approval granted, publish exact prepared command and review scope before owner run. No repeat of static proof or metadata. B1 graph review remains open, P0-B 0/4, P0 5/20, no acceptance/source/authority delta.

## Subsequent owner decision

Owner explicitly approved bounded R0 isolated restore-only dependency resolution and auditing for both profiles and accepted reviewed MIT terms for the four direct Microsoft packages on 28 November 2026. [Current restore-only handoff](P0_B_RESTORE_ONLY_PLAN.md) supersedes the above pending authority; no build, engine acquisition or runtime authority. Do not repeat static inspection.
