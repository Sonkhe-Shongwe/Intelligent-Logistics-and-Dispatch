# System design | current v1.2 draft

Candidate architecture, not selected stack. D-104 renews PostgreSQL/PostGIS first for proof, with patched SQLite as simplicity alternative; D-091/099 reflect prior SQLite-first comparative research and remain proposals, not binding. One DB engine preferred for local and remote if proven. D-085 supersedes D-053/D-079 no-login. D-101/102 govern desktop-first web/PWA and R0 target. [Detailed research blueprint](../research/18_MASTER_RECONSTRUCTION_BLUEPRINT.md), [B18 addendum](../research/18_DELIVERY_COST_AND_SYNTHETIC_ASSET_ADDENDUM.md).

## Architecture and delivery

React/TypeScript/Vite compiled assets served same origin by candidate ASP.NET Core .NET 10 modular monolith; domain and use-case ownership independent of infrastructure/UI, EF Core storage, REST DTOs, SignalR projections, OR-Tools native .NET candidate, MapLibre + licensed tiles, private Valhalla adapter, durable custom event scheduler. Node build-time only; native Windows published local runtime and launcher first, Docker conditional. One codebase, separate local and hosted config/secrets/DB/keys/seed, no silent sync. Hosted optional bounded Render Free + Neon Free candidate, Supabase comparator; no guaranteed free capacity or mandatory remote database. No cloud login provider required. PWA manifest/standalone support, public versioned static assets only; no private cache or offline write queue. Installed remote PWA does not start local backend. Use explicit offline local launcher and prepared licensed assets. No microservices or duplicate frontend.

```mermaid
flowchart TD
 UI[React web / optional installed PWA] --> API[Same-origin authenticated API and SignalR]
 API --> APP[Application commands and queries]
 APP --> DOMAIN[Domain rules and validation]
 APP --> DB[(Selected local or remote DB)]
 APP --> JOB[Durable jobs and simulation]
 JOB --> SOLVER[Optimisation adapter]
 JOB --> ROUTE[Private routing adapter or labelled fixture]
 UI --> MAP[Licensed map assets]
```

## Data contract

[80 logical relations and ERDs](../research/10_LOGICAL_DATA_MODEL.md) and [42 rules / 18 KPIs](../research/13_OPERATIONAL_BUSINESS_RULES.md) remain source model, not final DDL. Scope all operational rows and foreign references by workspace; global identity accounts and explicit scoped grants; immutable plan/config/source versions; stock/custody ledger with balanced movements and explicit source/sink; order requested minus cancellations and acceptance; resource interval [start,end) plus actual duty and eligibility; idempotent receipt scoped by command and canonical payload hash; atomic publication with current versions, holds/commitments/audit/outbox; lease/fence, event cursor and checkpoint. Money integer cents with explicit higher-precision rates and rounding; UTC audit and distinct virtual tick; geo lon/lat and versioned geometry. Actual provider migrations and indexes after M0. PostgreSQL: verify extension/constraint support, scoped composite keys, row lock or serializable conflict/retry, exclusion or equivalent transactional interval guard; no assumption RLS substitutes for application permissions. SQLite: verify native patch, FK each connection, short BEGIN IMMEDIATE/equivalent guard, app version counters, rollback/WAL safe backup and contention; do not emulate unsupported spatial features as equivalent. Compare identical Q15 fixtures, negative and concurrent cases, restart, recovery and resource usage. No provider selected. Backup via provider-consistent method, restore isolated and validate ledger, FK, cursor, keys and asset versions.

## API and event contract

Candidate same-origin POST /api/v1/auth/login, POST /api/v1/auth/logout, GET /api/v1/auth/session; no registration. Auth cookie, CSRF token on mutations, failed-login throttle, server scope and permissions on all API/job/export/hub operations. Exact DTO schema to lock during authorised M1. B11 [API catalogue](../research/11_APIS_BACKGROUND_OPERATIONS_AND_REALTIME_COMMUNICATION.md) paths retained except obsolete no-auth assumption. Scoped /api/v1/workspaces/{workspaceId}: snapshot, vehicles, orders, trips/{id}/route, roster, inventory, costs, planning-jobs, jobs/{id}, cancellation, plans/{id}/versions/{rev}, publish, trips/{id}/depart, trips/{id}/stops/{stopId}/outcomes, incidents/{id}/recovery-jobs, simulation/commands/injections/checkpoints/branches, events?after=cursor. GET no mutation; explicit versions, command ID + payload hash, same idempotent receipt on retry, 202 queued vs 200/201 committed; 400 malformed, 401 missing identity, 403 denied or scoped 404, 409 conflict, 412 precondition, 422 semantic invalid, 429 limit, 503 unavailable. No stack trace, credentials or secrets. Bounded pagination, typed units/time/source, bigint cursors as strings. Jobs compute outside transaction, lease/fence, stale outputs rejected.

SignalR /hubs/operations authorized subscriptions, snapshot watermark plus bounded buffered/catch-up events, stream/epoch/cursor, event ID, entity/version, virtual and real timestamps, provenance. Reject late workspace response, dedup, resync on gap/expiry; no loss claim without test. Durable facts separate from coalesced latest positions. Stable scheduler (virtual due tick, priority, sequence), RNG/input versions/checkpoints, monotonic wall time; no skipped business facts. Baseline and solver compare same demand/constraints/versions, independent validator; no unsafe route or straight-line fallback. Full contract B04–07/B11/B13. 

## Decision dependencies

M0 compare local PostgreSQL and patched SQLite; exact versions/rights and actual target Windows, native SDK/solver/graph, UI rendering and offline startup. Optional hosted constraints: Render ephemeral storage and limited free compute, remote DB quota, key persistence, TLS/CSRF, visitor isolation/read-only, no public admin, no upgrade. G17/G18 remain unexecuted; see [verification](VERIFICATION_AND_SECURITY.md). Current free quota/account details and own-code/data licences unresolved. No new code, account, deployment or spending approved. 
