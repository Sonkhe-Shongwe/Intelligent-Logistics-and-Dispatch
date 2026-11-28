# Batch 10 | Proposed logical data model and entity catalogue

> Historical research and candidate evidence. D-085 supersedes D-053/D-079 no-login assumptions; genuine seeded local authentication, server-side scoped permissions and no anonymous public writes now govern. D-104 renews PostgreSQL/SQLite comparison without selecting an engine. For current engineering interpretation and gate variants, read [specification v1.2](../specification/README.md) and [verification](../specification/VERIFICATION_AND_SECURITY.md). Original historical evidence and IDs retained; live state governs progress.

Date: 2026-11-28. DESIGN ONLY. 80 candidate relations across 10 ownership groups; not a final executable schema, not all first-slice requirements. Candidate attributes are minimum illustrative, not complete DDL. All operational IDs are UUID candidates; every scoped table has workspace_id FK workspace, and normally PK (workspace_id,id), even when not repeated in diagram. FK between scoped rows includes workspace_id. Association tables use explicit composite keys (all participating IDs and workspace); special keys described below. Global user_account and immutable scenario_template have global IDs; global access is still authorised. resource subtype IDs share resource ID and workspace. No real records. Cross-module references are logical, not permission for arbitrary writes. All versions, nullability, delete policy, exact SQL types and legal rules refined before implementation. See [research report](10_DATABASE_ENGINEERING_AND_DOMAIN_MODELLING.md).

## 1. Conceptual relationship model

```mermaid
erDiagram
  COMPANY ||--o{ REGION : contains
  REGION ||--o{ FACILITY : operates
  LOCATION ||--o{ FACILITY : locates
  CUSTOMER ||--o{ CUSTOMER_SITE : has
  LOCATION ||--o{ CUSTOMER_SITE : locates
  PRODUCT ||--o{ LOT : identifies
  DISTRIBUTION_ORDER ||--|{ ORDER_LINE : contains
  PRODUCT ||--o{ ORDER_LINE : requested
  ORDER_LINE ||--o{ SHIPMENT_LINE : allocated
  SHIPMENT ||--|{ SHIPMENT_LINE : contains
  LOT ||--o{ SHIPMENT_LINE : supplies
  DISPATCH_PLAN ||--|{ PLAN_VERSION : versions
  PLAN_VERSION ||--o{ PLANNED_JOURNEY : proposes
  PLANNED_JOURNEY ||--o{ PLANNED_LOAD : allocates
  SHIPMENT_LINE ||--o{ PLANNED_LOAD : planned
  TRIP ||--|{ TRIP_PLAN_LINK : follows
  PLANNED_JOURNEY ||--o{ TRIP_PLAN_LINK : references
  TRIP ||--o{ MANIFEST_LINE : carries
  MANIFEST_LINE ||--o{ DELIVERY_OUTCOME : records
```

Cardinality is lifecycle-aware: draft order/shipment may temporarily have zero lines within creation transaction; published objects require nonempty where applicable. Plan versions may have zero journeys if all demand unserved. Diagrams omit workspace and some optional links for readability.

## 2. Logical ERDs (selected critical keys)

```mermaid
erDiagram
  ORDER_LINE {
    uuid workspace_id PK,FK
    uuid id PK
    uuid order_id FK
    uuid product_id FK
    bigint requested_qty
    bigint accepted_qty
    bigint version
  }
  SHIPMENT_LINE {
    uuid workspace_id PK,FK
    uuid id PK
    uuid order_line_id FK
    uuid lot_id FK
    bigint allocated_qty
  }
  STOCK_RESERVATION {
    uuid workspace_id PK,FK
    uuid id PK
    uuid shipment_line_id FK
    uuid account_id FK
    uuid lot_id FK
    bigint qty
    bigint consumed_qty
    bigint released_qty
  }
  STOCK_BALANCE {
    uuid workspace_id PK,FK
    uuid account_id PK,FK
    uuid lot_id PK,FK
    bigint on_hand_qty
    bigint reserved_qty
    bigint version
  }
  STOCK_MOVEMENT {
    uuid workspace_id PK,FK
    uuid id PK
    uuid lot_id FK
    uuid from_account_id FK
    uuid to_account_id FK
    bigint qty
    uuid command_id FK
  }
  CUSTODY_ACCOUNT ||--o{ STOCK_BALANCE : owns
  LOT ||--o{ STOCK_BALANCE : balances
  ORDER_LINE ||--o{ SHIPMENT_LINE : allocated
  SHIPMENT_LINE ||--o{ STOCK_RESERVATION : holds
  CUSTODY_ACCOUNT ||--o{ STOCK_RESERVATION : reserves
  LOT ||--o{ STOCK_RESERVATION : identifies
  CUSTODY_ACCOUNT ||--o{ STOCK_MOVEMENT : sends
  CUSTODY_ACCOUNT ||--o{ STOCK_MOVEMENT : receives
  LOT ||--o{ STOCK_MOVEMENT : moves
```

```mermaid
erDiagram
  RESOURCE {
    uuid workspace_id PK,FK
    uuid id PK
    string kind
    bigint version
  }
  RESOURCE_COMMITMENT {
    uuid workspace_id PK,FK
    uuid id PK
    uuid resource_id FK
    uuid plan_version_id FK
    uuid trip_id FK
    string reserved_range
    string state
  }
  PLAN_VERSION {
    uuid workspace_id PK,FK
    uuid id PK
    uuid plan_id FK
    int revision
    string state
  }
  TRIP {
    uuid workspace_id PK,FK
    uuid id PK
    uuid current_planned_journey_id FK
    string state
    bigint version
  }
  RESOURCE ||--o| VEHICLE : subtype
  RESOURCE ||--o| TRAILER : subtype
  RESOURCE ||--o| EMPLOYEE : subtype
  EMPLOYEE ||--o{ CREDENTIAL : holds
  EMPLOYEE ||--o{ SHIFT : works
  EMPLOYEE ||--o{ ABSENCE : unavailable
  RESOURCE ||--o{ RESOURCE_COMMITMENT : reserved
  PLAN_VERSION o|--o{ RESOURCE_COMMITMENT : authorises
  TRIP o|--o{ RESOURCE_COMMITMENT : uses
  PLAN_VERSION ||--o{ PLANNED_JOURNEY : contains
  PLANNED_JOURNEY ||--o{ PLANNED_STOP : sequences
  PLANNED_JOURNEY ||--o{ PLANNED_LEG : connects
  ROUTE_RESULT ||--o{ PLANNED_LEG : geometry
  TRIP ||--o{ TRIP_STOP : executes
  TRIP ||--o{ TRIP_LEG : travels
```

```mermaid
erDiagram
  WORKSPACE ||--o| SIMULATION_RUN : isolates
  SCENARIO_TEMPLATE ||--o{ SIMULATION_RUN : instantiates
  SIMULATION_RUN ||--o{ SCHEDULED_EVENT : queues
  WORKSPACE ||--o{ DOMAIN_EVENT : records
  DOMAIN_EVENT ||--o{ OUTBOX_MESSAGE : publishes
  DOMAIN_EVENT ||--o{ CONSUMER_RECEIPT : deduplicates
  WORKSPACE ||--o{ JOB : schedules
  SIMULATION_RUN ||--o{ RUNTIME_CHECKPOINT : recovers
  WORKSPACE ||--o{ PROJECTION_CURSOR : tracks
  VEHICLE ||--o{ TELEMETRY_OBSERVATION : observes
  VEHICLE ||--o| LATEST_VEHICLE_POSITION : projects
  TRIP ||--o{ COST_ENTRY : incurs
  VEHICLE ||--o{ FUEL_MOVEMENT : consumes
  FUEL_PRICE_VERSION o|--o{ FUEL_MOVEMENT : prices
  TOLL_TARIFF_VERSION o|--o{ COST_ENTRY : prices
```

## 3. Candidate relation dictionary

### platform | Identity, security and configuration

| Relation | Key attributes and foreign references | Integrity/ownership note |
| --- | --- | --- |
| workspace | id; kind; name; created_at; status | kind SYNTHETIC initially; workspace is mandatory scope for each operational row; one simulation run per workspace; no real environment provisioned. |
| user_account | id; identity_subject; status | Global identity metadata only; no plaintext credentials; synthetic roles and principals. |
| scope_grant | workspace_id; id; user_id FK user_account; role_code; facility_id nullable FK facility; validity | Explicit workspace-wide vs facility grant; null facility is deliberate authorised scope, not implicit global access. |
| config_version | workspace_id; id; category; revision; effective_at; payload; hash | Immutable typed/versioned rules and model settings; validated JSONB only for extensible configuration. |
| command_receipt | workspace_id; command_id; actor_id; request_hash; outcome; result_ref; committed_at | Unique workspace/command; conflicting payload rejected; same authorised request returns existing receipt. |
| audit_record | workspace_id; id; actor_id; action; entity_type; entity_id; reason; occurred_at; correlation_id | Append-only business audit, restricted writes; polymorphic reference for audit only, not authoritative FK. |
| source_version | workspace_id; id; source_kind; provider; version; effective_at; retrieved_at; licence_ref; content_hash | Provenance source version, not proof of real accuracy; no credentials. |

### network | Geographic network

| Relation | Key attributes and foreign references | Integrity/ownership note |
| --- | --- | --- |
| company | workspace_id; id; name; time_zone | One fictional company per initial workspace; IANA timezone retained. |
| region | workspace_id; id; company_id FK company; code; province_code; boundary | Operational region distinct from province; code unique per workspace. |
| location | workspace_id; id; label; point; source_version_id FK source_version; precision | Canonical Point 4326; reviewed coordinates and explicit provenance. |
| facility | workspace_id; id; company_id FK company; region_id FK region; location_id FK location; code; status | One location may host multiple functions; do not encode exclusive factory/DC type. |
| facility_role | workspace_id; facility_id FK facility; role_code | Composite key; many roles per facility. |
| operating_window | workspace_id; id; facility_id FK facility; local_weekday; local_start; local_end; effective_range; capacity | Recurring local calendar plus explicit date exceptions later; overnight handling. |
| customer | workspace_id; id; code; fictional_name; status | Synthetic customer only. |
| customer_site | workspace_id; id; customer_id FK customer; location_id FK location; handling_profile; status | Delivery receiving location distinct from billing/customer identity. |
| receiving_window | workspace_id; id; customer_site_id FK customer_site; local_weekday; local_start; local_end; effective_range | Promised order window remains separate historical commitment. |

### distribution | Products, demand and physical custody

| Relation | Key attributes and foreign references | Integrity/ownership note |
| --- | --- | --- |
| product | workspace_id; id; sku; name; base_unit; status | Unique SKU; base unit integer for initial packaged goods. |
| product_spec_version | workspace_id; id; product_id FK product; revision; unit_mass_g; unit_volume_cm3; pallet_conversion; effective_range | Immutable version; conversion and packaging constraints; no floating rounding upward for available stock. |
| lot | workspace_id; id; product_id FK product; batch_code; produced_at; expires_at; status | Unique product/batch; lot product and spec consistency checked. |
| distribution_order | workspace_id; id; order_number; origin_facility_id FK facility; destination_facility_id nullable FK facility; customer_site_id nullable FK customer_site; priority; promised_window; state; version | Exactly one destination type; internal transfer vs customer order; stable order ID. |
| order_line | workspace_id; id; order_id FK distribution_order; product_id FK product; spec_version_id FK product_spec_version; requested_qty; cancelled_qty; accepted_qty; version | Positive request; cancelled+accepted <= requested; accepted projection maintained transactionally from outcomes. |
| shipment | workspace_id; id; origin_facility_id FK facility; state; version | Consolidated shipment may contain multiple orders, trip linkage via load assignment. |
| shipment_line | workspace_id; id; shipment_id FK shipment; order_line_id FK order_line; lot_id FK lot; allocated_qty; version | Each allocation belongs to one order line and lot; splits across shipments allowed; product consistency and outstanding allocation enforced. |
| custody_account | workspace_id; id; account_type; facility_id nullable FK facility; trip_id nullable FK trip; customer_site_id nullable FK customer_site; state | Exclusive typed owner for physical custody, plus explicit external-source and write-off sink accounts; no ambiguous polymorphic operational FK. |
| stock_balance | workspace_id; account_id FK custody_account; lot_id FK lot; on_hand_qty; reserved_qty; version | Composite PK; controlled internal physical account balance; on_hand >= reserved >=0; external source/sink accounting treatment separate. |
| stock_reservation | workspace_id; id; shipment_line_id FK shipment_line; account_id FK custody_account; lot_id FK lot; qty; consumed_qty; released_qty; state; version | Active remainder = qty-consumed-released; reservation is commitment, not physical stock movement; eligible facility account only. |
| stock_movement | workspace_id; id; lot_id FK lot; from_account_id FK custody_account; to_account_id FK custody_account; qty; shipment_line_id nullable FK shipment_line; outcome_id nullable FK delivery_outcome; command_id FK command_receipt; occurred_at; reason | Immutable positive transfer, different accounts; command receipt and movements in same transaction; movement identity unique, source/sink rules explicit. |

### fleet | Fleet and maintenance

| Relation | Key attributes and foreign references | Integrity/ownership note |
| --- | --- | --- |
| resource | workspace_id; id; kind; status; version | Typed shared reservation identity for powered vehicle, trailer or employee; exactly one matching subtype enforced by creation command and tested constraints. |
| vehicle | workspace_id; id FK resource; asset_code; home_facility_id FK facility; vehicle_type; status | Independent powered asset; status does not duplicate reservation authority. |
| vehicle_spec_version | workspace_id; id; vehicle_id FK vehicle; revision; fuel_kind; tank_ml; mass_g; rated_mass_g; height_mm; width_mm; length_mm; capacity_g; volume_cm3; pallet_capacity; axle_profile; efficiency_version | Immutable actual dimensions/rated specs; loaded combination mass computed per leg; valid numeric bounds. |
| trailer | workspace_id; id FK resource; asset_code; home_facility_id FK facility; status | Independent unpowered asset. |
| trailer_spec_version | workspace_id; id; trailer_id FK trailer; revision; tare_g; rated_mass_g; dimensions_mm; capacity_g; volume_cm3; pallet_capacity; axle_profile | Versioned compatibility inputs; actual legal limits deferred. |
| inspection | workspace_id; id; resource_id FK resource; inspector_id FK employee; inspected_at; outcome; evidence_ref | Only applicable asset resource kinds; signed evidence references synthetic initially. |
| defect | workspace_id; id; inspection_id FK inspection; severity; blocking; state; resolved_at | Clearance is explicit authorised event. |
| work_order | workspace_id; id; resource_id FK resource; state; due_at; due_odometer_m; completed_at; clearance_ref | Maintenance eligibility derived from open blocking defects and policy, not UI status alone. |

### workforce | Employees, qualifications and rosters

| Relation | Key attributes and foreign references | Integrity/ownership note |
| --- | --- | --- |
| employee | workspace_id; id FK resource; employee_code; home_facility_id FK facility; department; role; status | Separate synthetic employee from platform user; optional identity association later. |
| credential | workspace_id; id; employee_id FK employee; credential_type; class_code; valid_range; status; evidence_ref | Licence/PrDP and permitted categories modelled; statutory rules pending. |
| shift | workspace_id; id; employee_id FK employee; duty_range; state; version | Finite nonempty half-open timestamp range; planned and actual duty distinguished. |
| absence | workspace_id; id; employee_id FK employee; unavailable_range; reason_code; state | Leave/availability exceptions; check against active commitments and escalate. |
| shift_break | workspace_id; id; shift_id FK shift; break_range; kind | Contained in shift interval, legal rules 13/16. |

### planning | Candidate and committed resource allocation

| Relation | Key attributes and foreign references | Integrity/ownership note |
| --- | --- | --- |
| planning_snapshot | workspace_id; id; input_hash; input_payload; graph_version; policy_version_id FK config_version; created_at | Immutable frozen solver inputs/version stamps; size and rights bounded. |
| dispatch_plan | workspace_id; id; plan_code; current_published_version_id nullable FK plan_version; version | Stable plan identity; pointer must reference own plan; old versions retained. |
| plan_version | workspace_id; id; plan_id FK dispatch_plan; revision; snapshot_id FK planning_snapshot; state; objective_payload; validation_ref; approved_by nullable FK user_account; published_at | Unique plan/revision; immutable published plan content; lifecycle transition audited. |
| planned_journey | workspace_id; id; plan_version_id FK plan_version; vehicle_spec_id FK vehicle_spec_version; trailer_spec_id nullable FK trailer_spec_version; driver_id FK employee; origin_facility_id FK facility; planned_range | Proposed combination only; candidates do not reserve resources. |
| planned_stop | workspace_id; id; planned_journey_id FK planned_journey; sequence_no; location_id FK location; planned_window; service_seconds | Unique journey/sequence; return and handover explicit stops. |
| planned_leg | workspace_id; id; planned_journey_id FK planned_journey; from_stop_id FK planned_stop; to_stop_id FK planned_stop; route_result_id FK route_result; planned_departure; planned_arrival | Consecutive stops within same journey; route inputs match profile and departure. |
| route_result | workspace_id; id; source_version_id FK source_version; request_hash; profile_hash; distance_m; duration_s; geometry; status; warnings; calculated_at | Immutable provider response/normalised geometry; unknown distance null, not zero; licence-limited payload. |
| planned_load | workspace_id; id; planned_journey_id FK planned_journey; shipment_line_id FK shipment_line; load_stop_id FK planned_stop; unload_stop_id FK planned_stop; qty | Explicit allocation and pickup/delivery stop association; no double allocation. |
| resource_commitment | workspace_id; id; resource_id FK resource; plan_version_id nullable FK plan_version; trip_id nullable FK trip; work_order_id nullable FK work_order; reserved_range; state; version | Single authoritative committed interval across trip/maintenance/repositioning; exclusive reason/target rules; exclusion for HELD/ACTIVE; holds expire explicitly. |
| unserved_demand | workspace_id; id; plan_version_id FK plan_version; order_line_id FK order_line; qty; reason_code; evidence_ref | All unsatisfied demand visible; reason may be unknown, not fabricated. |

### execution | Physical execution and observations

| Relation | Key attributes and foreign references | Integrity/ownership note |
| --- | --- | --- |
| trip | workspace_id; id; trip_code; current_planned_journey_id FK planned_journey; state; departed_at; closed_at; version | Stable physical journey across replan versions; completed history immutable. |
| trip_plan_link | workspace_id; trip_id FK trip; planned_journey_id FK planned_journey; effective_from; effective_to | Immutable plan revision relationship; current pointer validated; no overlapping effective intervals. |
| trip_stop | workspace_id; id; trip_id FK trip; planned_stop_id FK planned_stop; state; arrival_at; service_at; outcome_at; version | Stable execution stop, original plan link retained; revised future stops versioned. |
| trip_leg | workspace_id; id; trip_id FK trip; planned_leg_id FK planned_leg; started_at; ended_at; actual_distance_m; state | Historical executed segment; no overwrite after reroute; actual source explicit. |
| manifest_line | workspace_id; id; trip_id FK trip; shipment_line_id FK shipment_line; loaded_qty; loaded_at; loading_movement_id FK stock_movement | Physical loaded quantity linked to custody transfer; immutable manifest and corrections. |
| delivery_outcome | workspace_id; id; trip_stop_id FK trip_stop; manifest_line_id FK manifest_line; accepted_qty; rejected_qty; short_qty; recorded_at; evidence_ref; command_id FK command_receipt | Partial outcomes; rejected stays in custody until disposition; short discrepancy not automatic write-off; scope and remaining qty checks. |
| handover | workspace_id; id; from_trip_id FK trip; to_trip_id FK trip; location_id FK location; occurred_at; evidence_ref; command_id FK command_receipt | Explicit physical handover; linked stock movements and manifest changes; no teleportation. |
| telemetry_observation | workspace_id; id; vehicle_id FK vehicle; source_version_id FK source_version; source_event_id; observed_at; received_at; virtual_tick nullable; point; speed; heading; accuracy; quality | Append-only bounded raw observation; idempotency separate from partition if required; out-of-order cannot regress projection. |
| latest_vehicle_position | workspace_id; vehicle_id FK vehicle; observation_id; observed_at; point; freshness; version | Derived projection, observation reference retention-aware; no physical cargo/fuel updates from display. |

### cost | Fuel and cost intelligence

| Relation | Key attributes and foreign references | Integrity/ownership note |
| --- | --- | --- |
| fuel_price_version | workspace_id; id; source_version_id FK source_version; grade; region_code; price_basis; effective_range; currency; price_per_litre | Versioned prices and effective period; distinguish retail/reference/synthetic; selected version immutable. |
| toll_plaza | workspace_id; id; location_id FK location; operator; road_code; crossing_key | Plaza proximity not charge evidence. |
| toll_tariff_version | workspace_id; id; plaza_id FK toll_plaza; vehicle_class; direction; effective_range; currency; amount; source_version_id FK source_version | Effective version per tariff identity; no overlapping active periods for same basis. |
| fuel_movement | workspace_id; id; vehicle_id FK vehicle; trip_id nullable FK trip; kind; quantity_ml; price_version_id nullable FK fuel_price_version; source_version_id FK source_version; command_id FK command_receipt; occurred_at | Opening/refuel/consumption/adjustment; measured vs modelled distinct; tank ledger bound. |
| tank_balance | workspace_id; vehicle_id FK vehicle; quantity_ml; version | Transactional current synthetic balance; not inferred from unverified GPS. |
| cost_entry | workspace_id; id; trip_id FK trip; category; basis; amount; currency; source_version_id FK source_version; fuel_movement_id nullable FK fuel_movement; tariff_id nullable FK toll_tariff_version; crossing_occurrence_id nullable; model_version_id nullable FK config_version; correction_of_id nullable FK cost_entry; command_id FK command_receipt; incurred_at | Immutable planned/accrued/purchased/reconciled basis, separate aggregates; no double count across bases; correction references original. |
| cost_reconciliation | workspace_id; id; trip_id FK trip; revision; state; reviewed_by FK user_account; reconciled_at; evidence_ref | Explicit review of component basis, missing values and variance; no full accounting system. |

### exceptions | Incidents and recovery

| Relation | Key attributes and foreign references | Integrity/ownership note |
| --- | --- | --- |
| incident | workspace_id; id; kind; severity; state; opened_at; source_version_id FK source_version; dedup_key; assigned_user_id nullable FK user_account; version | Open dedup key scoped to active incident; evidence and lifecycle. |
| incident_trip | workspace_id; incident_id FK incident; trip_id FK trip | Many-to-many impact. |
| incident_resource | workspace_id; incident_id FK incident; resource_id FK resource | Many-to-many resource impact. |
| incident_order | workspace_id; incident_id FK incident; order_id FK distribution_order | Many-to-many demand impact. |
| incident_action | workspace_id; id; incident_id FK incident; actor_id FK user_account; action; plan_version_id nullable FK plan_version; evidence_ref; occurred_at | Append-only response history, recovery proposal distinct from approval. |

### simulation | Durable scheduling, events and projections

| Relation | Key attributes and foreign references | Integrity/ownership note |
| --- | --- | --- |
| scenario_template | id; revision; configuration; seed_scheme; input_hash; asset_manifest | Immutable reusable synthetic template; global read access constrained; no live operational records. |
| simulation_run | workspace_id PK/FK workspace; template_id FK scenario_template; state; virtual_tick; start_at; next_sequence; fence; clock_version; rng_state | One run per workspace; run identity = workspace ID, no separate inconsistent run ID. |
| scheduled_event | workspace_id; id; due_tick; priority; sequence; kind; schema_version; payload; generation; state | Unique run/sequence; durable queue and cancellation generation; ordered tie-break. |
| domain_event | workspace_id; id; run_sequence; entity_type; entity_id; entity_version; type; schema_version; payload; virtual_tick nullable; recorded_at; correlation_id; causation_id | Immutable committed fact; unique workspace/run_sequence; authoritative current state not blindly replayed. |
| outbox_message | workspace_id; id; event_id FK domain_event; destination; state; attempts; next_attempt_at; lease_until; fence | Committed with fact; unique event/destination; at-least-once delivery. |
| job | workspace_id; id; snapshot_id nullable FK planning_snapshot; kind; input_hash; state; deadline; attempt; lease_until; fence; result_ref; native_status | Durable planning/other work; stale lease results rejected. |
| consumer_receipt | workspace_id; consumer_code; event_id FK domain_event; payload_hash; processed_at | Composite deduplication key, same transaction as consumer effect. |
| runtime_checkpoint | workspace_id; id; sequence_watermark; virtual_tick; snapshot_ref; snapshot_hash; schema_version; manifest; committed_at | Consistent verified boundary; queue/RNG/cursors and graph/config versions referenced. |
| projection_cursor | workspace_id; projection_code; last_sequence; updated_at | Read-model position; gap/resync logic, not authority. |

## 4. Cross-cutting key and constraint decisions

- Global IDs are not sufficient workspace isolation: scoped composite FK and unique business codes per workspace. All association table keys include workspace. The identity grant facility reference must belong to its workspace. Enforce resource subtype discriminator and exactly one matching subtype on creation and no orphan resource; candidate deferred constraint trigger or controlled transactional aggregate, independently tested. Optional reference only where lifecycle genuinely permits it; use restrictive deletion for operational history, explicit status retirement and lawful retention purge. No cascading deletion of historical deliveries, costs or plans.
- Cyclic lifecycle references (plan current pointer, custody account trip, stock movement outcome/command) need deliberate insert order: create draft/receipt within transaction, then dependents, then complete pointer/receipt; deferrable FK only when necessary. A pending command receipt is never separately committed as a successful outcome. Use unique operation identity per movement/line/kind or explicit stable event ID, not command_id alone (one command may create multiple movements).
- Ensure same-parent relationships via composite unique keys/FKs or transactionally checked ownership: order line product matches spec and lot; plan pointer belongs to same plan; stop and leg belong to same journey; manifest/outcome stop belongs to same physical trip; handover uses distinct trips; stock reservation and shipment allocation agree lot and quantity. Plain independent FKs alone do not guarantee these.
- Normalised reference data and immutable versioned facts; derived balances/accepted quantities/latest positions and KPI views intentionally redundant, with explicit reconciliation and source of truth. JSONB only for variable versioned inputs/event payload/provenance, no core quantity/relationship hiding. Avoid generic EAV/polymorphic authoritative references; audit entity reference may be polymorphic with retained identity.
- Time: timestamptz UTC instants plus IANA timezone for recurring local calendar; half-open [start,end) intervals; virtual_tick bigint elapsed from immutable scenario origin; real recorded time separate. Finite nonempty bounds for commitments. Price effective periods and credential validity not inferred from created_at.
- Numeric policy candidate: base packages integer bigint; mass grams, volume cubic centimetres, length mm, distance metres, fuel ml, time seconds/ms with explicit fields and overflow limits. Prices numeric(18,6), monetary ledger numeric(18,2) ZAR and explicit currency; preserve intermediate precision and round once under approved rule. No money float, no unknown=0. Domain finite/positive validation and database NOT NULL/CHECK where required; nullable unknown only with explicit status/provenance. Geometry Point/LineString/MultiPolygon 4326 as applicable; geography metre queries separately indexed.
- Core proof subset first: workspace, location/facility, product/spec/lot, order/line, shipment/line, custody/balance/reservation/movement, resource/subtypes/specs/credentials/shift, plan version/stop/leg/commitment, trip/manifest/outcome, route result, fuel/cost, job/event/queue/checkpoint and scoped identity; exact slice approved later. Catalogue count is design size, not migration target or implementation claim.
- Advanced gaps not finalised: dock bookings, packaging returns, notifications, import receipts, detailed multi-driver and cross-depot workflows, user saved views, real integration credentials, document storage and full legal retention. Add only after scope review. No schema execution or ERD rendering validation performed.

## D-053 scope amendment (2026-11-28)

Owner explicitly rejects authentication/login setup for Lapioche initial release, citing House Price Intelligence setup friction. D-053 approves no mandatory login/authentication feature for initial local portfolio release. Local-only loopback, synthetic default operator, optional simulated departmental role selection (not access control), no public writable unauthenticated deployment are proposed safeguards. Keep workspace isolation, operational audit, data integrity, secrets protection and safe reset. Real multi-user authentication/authorisation deferred until separately authorised. Historical research remains evidence, not binding scope. The 80-relation catalogue remains historical candidate design; user_account and scope_grant are deferred for initial scope, not required migrations. Actor references in plan approvals, audit, incidents and reconciliation should instead use an explicit synthetic operator/actor identity scoped to the workspace (design to refine before DDL). No password or identity provider tables. No assertion that optional role selection enforces security. Reconcile exact keys and first-slice relation count at master specification; existing candidate count is not a release table count.
