# P2-B | Fleet and workforce availability, slice 01

D238/D239. Existing inventory database preserved. The additive operational resource tables extend historical vehicle references without changing their proof fixture values; ordinary fleet reads project current availability. Three fictional driver records extend W1 only; historic proof directories retain exact original counts without the operational schema.

Operational availability, depot, unknown mileage, current maintenance and maintenance history, driver duty and fictional credential expiry screening are supported. Starting maintenance blocks availability; completing it leaves the vehicle unavailable until explicitly released. Inactive vehicle/facility rejected. Driver expiry and duty evaluated independently. UTC date used for fictional credential screening; not legal compliance, real driving licence verification, full load compatibility or final dispatch readiness. No new dependency or paid service.

One walkthrough: open Fleet & workforce after normal build. Start maintenance on VEH-01 (description Fictional service), confirm two open jobs and no eligible powered vehicle. Complete maintenance, mark VEH-01 available, verify retained history. Put EMP-06 on duty, confirm two eligible drivers and expired EMP-05 blocked. Initial VEH-04 open maintenance retained. Current 280 inventory cases and eight movements should persist. Further shift/assignment, capacity/compatibility and credential rules remain. New source uncompiled at publication; no P2-B full macro acceptance.

[Requirements](../specification/REQUIREMENTS_TRACEABILITY.md) | [Phase pathway](../specification/PHASE_WORKFLOW.md)
