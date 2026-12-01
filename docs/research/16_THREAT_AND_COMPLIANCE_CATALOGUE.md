# Batch 16 | Threat and compliance catalogue

**Current interpretation notice (D-155, 1 December 2026):** Historical research preserved. Original threat IDs retained; online provider privacy, key leakage, quotas and malicious style inputs additionally reviewed. See [current directive](../specification/GEOSPATIAL_AND_R0_DIRECTIVE.md), [verification](../specification/VERIFICATION_AND_SECURITY.md) and [phase workflow](../specification/PHASE_WORKFLOW.md).

> Historical research and candidate evidence. D-085 supersedes D-053/D-079 no-login assumptions; genuine seeded local authentication, server-side scoped permissions and no anonymous public writes now govern. D-104 renews PostgreSQL/SQLite comparison without selecting an engine. For current engineering interpretation and gate variants, read [specification v1.2](../specification/README.md) and [verification](../specification/VERIFICATION_AND_SECURITY.md). Original historical evidence and IDs retained; live state governs progress.

Date: 2026-11-28. PROPOSED. All threats open and untested. Initial profile single trusted local operator, synthetic data only, no mandatory authentication (D-053). Severity is qualitative impact, not measured probability or residual risk. Legal rows are applicability questions and engineering implications, not legal advice or compliance certification.

## Threat model

Assets: operational facts, scenario isolation, route and cost provenance, source code, dependency and map assets, secrets, backups, computational availability. Actors: local operator, malicious website, untrusted file/provider, compromised dependency, other local process, accidental operator/developer. Trust boundaries: browser to loopback host; host to private database/worker/router; local import and export; external optional providers; CI and backup storage. STRIDE-inspired categories used as review prompts, not a formal certification.

| ID | Category | Threat | Severity | Proposed controls |
| --- | --- | --- | --- | --- |
| TH16-01 | Spoofing / exposure | LAN or tunnel reaches unauthenticated host API | Critical | Bind explicit loopback IPv4/IPv6, private services, firewall and actual second-host test; reject public mode |
| TH16-02 | Tampering | Untrusted webpage causes local state-changing request or WS subscription | Critical | Exact Host/Origin allowlist, same-origin, non-simple command header and JSON, no GET mutation, WS origin validation; fail closed |
| TH16-03 | Tampering / disclosure | SQL injection, XSS, unsafe markup from imported fields | High | Typed validation, parameterised queries, escaped text, CSP where compatible, safe rendering and negative tests |
| TH16-04 | Tampering / disclosure | Cross-workspace ID or parent mismatch, stale response, reset wrong scope | Critical | Composite scoped keys, server checks, epoch/version, explicit reset preview and transactional isolation |
| TH16-05 | Tampering | Duplicate command or stale worker publishes twice | Critical | Idempotent receipt, transaction, lease/fence, independent validator and version check |
| TH16-06 | Disclosure / elevation | App DB service has superuser or migration privileges | High | Separate service/migration/backup roles, least privilege, private DB port, protected local secrets |
| TH16-07 | Tampering / DoS | Malformed CSV, path traversal, archive bomb or untrusted restore | Critical | Approved local CSV only initially, bounds/schema/units/hash, stage outside web root, reject archives and unknown backup origin |
| TH16-08 | Disclosure / elevation | Provider URL or redirects access local services or secrets | High | Fixed allowlisted HTTPS endpoints, egress restrictions, no arbitrary proxy/URL, validate redirects/DNS and timeouts |
| TH16-09 | DoS | Accelerated simulation or huge request exhausts CPU/RAM/disk | High | Bound queue, concurrency, input/geometry/time limits, backpressure and graceful pause, disk watermark |
| TH16-10 | Repudiation / tampering | History changed or simulated operator claimed as real identity | High | Append-only app audit and compensation, scoped IDs, timestamps, explicit synthetic actor; no tamper-proof/nonrepudiation claim |
| TH16-11 | Disclosure | Secrets or real personal data in Git, export, logs or telemetry | Critical | Synthetic data only, no ID/health/biometrics, secret exclusions/scans, redacted diagnostics and export review |
| TH16-12 | Supply chain | Compromised dependency/action or unreviewed native image | Critical | Pinned lockfiles/digests, advisory review, SBOM/notice inventory, trusted sources and reproducible build |
| TH16-13 | Availability / tampering | Crash, disk loss, corrupt backup or wrong restore target | Critical | Atomic commit, checkpoint plus off-device verified backup, checksums, restore to separate target and reconcile |
| TH16-14 | Integrity / legal | Unverified truck, labour or hygiene rule treated as law | Critical | Versioned synthetic policy, source and effective date, applicability OPEN; no real dispatch or compliance claim |
| TH16-15 | Licence / provenance | Map/database/provider rights or third-party notices omitted | High | Separate data/code/assets, exact-version licence and terms manifest, attribution, redistribution review |
| TH16-16 | Trust boundary | Malicious local process, OS admin or shared computer accesses application | High | Explicit accepted trusted-machine assumption only for synthetic demo; no real data; public/shared deployment blocked pending separate review |

## Legal and rights applicability matrix

| ID | Area | Evidence | Initial implication | Open before real/redistributed use |
| --- | --- | --- | --- | --- |
| L16-01 | POPIA general scope and minimality | S-276 ss1,4,9–14 | Synthetic-only fixtures; real identifiable natural/juristic data not approved | Future lawful basis, notices, retention and subject rights review |
| L16-02 | Security safeguards and compromise | S-276 ss19–22; S-277 | Prevent leaks; incident runbook and no actual reports for simulated events | Real breach determination, responsible party/operator and reporting workflow |
| L16-03 | Health/special personal information | S-276 ss26–32; S-278 | No diagnosis, medical certificate images or biometrics; synthetic availability only | 2026 regulation commencement and applicability check before real HR |
| L16-04 | Automated decisions / cross-border | S-276 ss71–72 | Human plan approval, no real worker profiling or transfer | Assess substantial-effect profiling and lawful transfer if real use proposed |
| L16-05 | Licence and PrDP | S-238/239; S-279/280 | Synthetic credential type, validity and compatibility guard | Current consolidated regulations, exemptions and class matrix |
| L16-06 | Roadworthiness, operator and mass | S-240/243; S-279/280 | Versioned specs, defect hold, evidence and route restrictions | Vehicle-specific legal mass/axle/GCM, operator card, load declaration, commencement |
| L16-07 | Driving time / employment | S-232–237; S-279 | Fictional duty/rest policy; own-account scope not established | Current BCEA, bargaining jurisdiction, driving time regulation commencement, threshold and agreements |
| L16-08 | Occupational safety | S-281/282 | Synthetic inspection, training eligibility, load and incident rules | Current OHSA/regulations and actual physical safety procedures |
| L16-09 | Food transport | S-241/242 | Cleanliness, contamination prevention, lot hold and recall, shelf-stable scope | Current R638, certificate/exception and product-specific rules |
| L16-10 | Tolls/fuel | S-211–217,230 | Versioned imported/reference vs fictional price, unresolved tariff conflict blocked | Authoritative Gazette, exact toll classification and fuel zones |
| L16-11 | Code/dependency rights | S-291/292/294/295; prior S-043/090/174/252 | Candidate inventory only, no licence selected for own code | Exact release, native/transitive and image licences, notices/source obligations |
| L16-12 | Maps/data/assets/service terms | S-288–290; S-221/226/227 | Separate source manifest and visible attribution; optional external service | Derivative/collective classification, graph/tile distribution, font/style/data rights and provider terms |

## Incident and recovery receipt

Incident ID, affected workspace and version, detection time, observed evidence, containment, affected data/source basis, scope and uncertainty, actual actions, restore point/hash, independent integrity checks, residual risk and next decision. Simulated incident cannot trigger real notification. Actual suspected personal data compromise: stop affected processing and assess promptly with responsible party; no automatic external submission. Preserve relevant evidence safely, avoid exporting secrets or personal data. No irreversible cleanup before scope and authority.

See [research](16_SECURITY_PRIVACY_LEGAL_AND_LICENSING.md), [business rules](13_OPERATIONAL_BUSINESS_RULES.md), [quality catalogue](15_VERIFICATION_AND_EVIDENCE_CATALOGUE.md).
