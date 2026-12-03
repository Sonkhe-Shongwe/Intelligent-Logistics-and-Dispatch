# P0.19 | D-143 bounded VERIFY-02 corrective source review

3 December 2026. Basis e3e713139a3a307de20c25d0e6a12c4f165da9c2; [VERIFY-01 actual hold](P0_19_D191_VERIFY_01_RECONCILIATION_2026-12-03.md) consumed. D-143 standing corrective authority applies to D-191/D-192 exact existing scope, not a new verification objective. D-193 root-cause review: exact source guard line 427 rejected actual CoreCLR version, call line 666 (prior review described 665). No acquisition, install, restore, build, CI, package code, provider/host activation, security or policy changes; all D-192 observed caps and limits retained.

Microsoft [.NET 10.0.15 release notes, 10 November 2026](https://github.com/dotnet/core/blob/main/release-notes/10.0/10.0.15/10.0.15.md), [release metadata](https://github.com/dotnet/core/blob/main/release-notes/10.0/10.0.15/release.json) and [release index](https://github.com/dotnet/core/blob/main/release-notes/releases-index.json) confirm SDK 10.0.404 includes runtime 10.0.15. [Microsoft Windows file version guidance](https://learn.microsoft.com/en-us/dotnet/standard/library-guidance/versioning) distinguishes Windows file version from release version metadata; [NuGet runtime pack listing](https://www.nuget.org/packages/Microsoft.NETCore.App.Runtime.win-x64/10.0.15) identifies Microsoft-owned x64 pack. Related [Microsoft 10.0.15 package](https://www.nuget.org/packages/Microsoft.AspNetCore.Components.Web/10.0.15) references commit 8e0f8ed2312954727f8919d7d1c2f78b483b4ee7. Public sources read 3 December; direct runtime pack and source-tree opens unavailable, runtime pack search snapshot available. No independent official individual CoreCLR hash or exact comma-form metadata established; no archive acquisition. Related package source is corroboration, not proof of installed bytes.

Prior owner-reported CoreCLR `10,0,1526,53008 @Commit: 8e0f8ed2312954727f8919d7d1c2f78b483b4ee7`, SHA256 `a6988fc77326c245873986446de4f15218df929664750d333cb2d42486c071da`, AMD64 and Valid signature; signer check not reached. Fresh correction requires exact observed version AND SHA256 for CoreCLR only, expected release 10.0.15 and requireSigned true; exactly one independently checked dotnet_host, hostfxr and hostpolicy row each with exact `10.0.15 @Commit: 8e0f8ed2312954727f8919d7d1c2f78b483b4ee7`, Valid signature, signer fingerprint and AMD64. Existing CoreCLR Microsoft company, Authenticode Valid, Microsoft signer organisation, protected installation/path/ACL, architecture and other tool checks remain mandatory. No general comma-version normalization, broad allowlist or bypass. Other tool and SDK guards unchanged including actual dotnet --version after trust. Exact observed binary identity is a repeatability pin, not an official digest or signature substitute. If evidence differs, hold.

Fresh one-use ID LAP-P019-VERIFY-02, new private sibling scratch LaPioche_P019_Review_D191_02, same read-only D-190 quarantine, all exact 13 raw/signed-content pins, reviewed build documents, native hash, advisory/normal trust scope and existing observed 1440s work/1500s total and 480MiB work/512MiB final scratch with reserve. Previous verification ended and receipt saved; no concurrent execution or replay. Prior inputs/source/receipt preserved. D-192 limits are observed, not OS isolation.

20/20 independent decision-model fixtures passed; not PowerShell runtime execution. Original wrapper/body Git hashes recomputed with independently implemented SHA1 (abc fixture), new body and complete script Git hashes independently recomputed; inputs and script Git blobs matched. Exact substitutions: operation/basis/manifest, embedded inputs, CoreCLR guard, new scratch/reservation/wrapper ID and body identity. Trust block byte-identical; package pins, limits, native/quarantine unchanged. Actual corrected Windows parser and runtime NOT_RUN; wrapper performs actual identity and parse check before entry. V04–V06 remain unobserved. No private logs/credentials published.

Inputs: [VERIFY-02 inputs](../../../proofs/m0/p019-verification/D191_VERIFY_02_INPUTS.json), blob 05eb726cf9e4147136758298b3b13803bdeb4bab. Source: [VERIFY-02 command](../../../proofs/m0/p019-verification/D191_VERIFY_02_SUPERVISED_INTERACTIVE.txt), blob a3748687786c6e9c7b8530f058b91b19b08e21e1, 67064 ASCII bytes; body 6e275666485919bde5dfc83bfa479d0557d1089c, 64712 ASCII bytes. No command issued in this source preparation checkpoint. Exact write-ahead must precede handoff. P0 18/20=90%, P0-E 2/4=50%, zero credit, R0.

| Model fixture | Expected | Actual |
| --- | --- | --- |
| exact identity | allow | allow |
| different hash | hold | hold |
| dotted alternate | hold | hold |
| changed source revision | hold | hold |
| wrong expected release | hold | hold |
| unsigned | hold | hold |
| invalid signature | hold | hold |
| wrong signer | hold | hold |
| wrong company | hold | hold |
| missing host | hold | hold |
| duplicate host | hold | hold |
| changed host version | hold | hold |
| invalid host signature | hold | hold |
| missing host signer | hold | hold |
| wrong host architecture | hold | hold |
| requireSigned false | hold | hold |
| original host guard | allow | allow |
| host cannot use exception | hold | hold |
| SDK guard unchanged | allow | allow |
| SDK mismatch | hold | hold |
