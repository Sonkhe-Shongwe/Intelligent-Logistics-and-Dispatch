using Microsoft.Data.Sqlite;
using System.Text.Json;

internal sealed record MultiPublish(string? id,OptimiseRequest request,ConsolidatedRoute route,bool confirmed);
internal sealed record MultiAction(string? id,string? route,string? kind,int stop,int cases,int expectedTick,bool confirmed,string? reason=null,string? replacement=null);
internal sealed record MultiStopRow(int sequence,string order,string customer,int cases,string arrival,int dispatched,int delivered,int returned);
internal sealed record MultiRouteRow(string id,string facility,string source,string lot,string vehicle,string driver,string start,string end,int distanceKm,long fuelCostCents,string stage,int currentStop,int? dueTick,int movingMinutes,long distanceMetres,long accruedFuelCents,MultiStopRow[] stops,ConsolidationLeg[] legs,int? pausedTick=null,string? incident=null,string? originalVehicle=null,int assignmentVersion=1,string? breakdownState=null);

internal sealed partial class RecoveryStore
{
    static bool MultiInstalled(SqliteConnection c,SqliteTransaction t)=>Num(c,t,"SELECT count(*) FROM sqlite_master WHERE type='table' AND name='p_multi_version'")==1;
    static void InitialiseMultiStop(SqliteConnection c,SqliteTransaction t)
    {
        if(MultiInstalled(c,t)){Need(Num(c,t,"SELECT count(*) FROM p_multi_version WHERE version=1")==1,"MULTI_VERSION");InitialiseMultiDelay(c,t);InitialiseMultiRecovery(c,t);return;}
        Exec(c,t,@"
CREATE TABLE p_multi_version(version INTEGER PRIMARY KEY CHECK(version=1));
CREATE TABLE p_multi_route(
 id TEXT PRIMARY KEY,workspace TEXT NOT NULL CHECK(workspace='W1'),facility TEXT NOT NULL,source TEXT NOT NULL REFERENCES p_inv_location(id),lot TEXT NOT NULL REFERENCES p_inv_lot(id),
 vehicle TEXT NOT NULL,driver TEXT NOT NULL,start_utc TEXT NOT NULL,end_utc TEXT NOT NULL,distance_km INTEGER NOT NULL CHECK(distance_km BETWEEN 1 AND 10000),
 litres_per_100 INTEGER NOT NULL CHECK(litres_per_100 BETWEEN 1 AND 200),price_cents INTEGER NOT NULL CHECK(price_cents BETWEEN 1 AND 100000),
 stage TEXT NOT NULL CHECK(stage IN ('Published','Outbound','At stop','Between stops','Returning','At depot','Closed','Cancelled')),
 current_stop INTEGER NOT NULL CHECK(current_stop BETWEEN 1 AND 2),due_tick INTEGER,departed_utc TEXT,closed_utc TEXT,
 moving_minutes INTEGER NOT NULL DEFAULT 0 CHECK(moving_minutes>=0),distance_metres INTEGER NOT NULL DEFAULT 0 CHECK(distance_metres>=0),fuel_cents INTEGER NOT NULL DEFAULT 0 CHECK(fuel_cents>=0),
 CHECK(start_utc<end_utc),CHECK((stage IN ('Outbound','Between stops','Returning'))=(due_tick IS NOT NULL)),
 CHECK((stage IN ('Published','Cancelled'))=(departed_utc IS NULL)),CHECK((stage='Closed')=(closed_utc IS NOT NULL)),
 FOREIGN KEY(workspace,facility) REFERENCES p_facility(workspace,id),FOREIGN KEY(workspace,vehicle) REFERENCES p_ops_vehicle(workspace,id),FOREIGN KEY(workspace,driver) REFERENCES p_ops_driver(workspace,id));
CREATE TABLE p_multi_stop(
 route TEXT NOT NULL REFERENCES p_multi_route(id),sequence INTEGER NOT NULL CHECK(sequence BETWEEN 1 AND 2),order_id TEXT NOT NULL REFERENCES p_ops_order(id),customer TEXT NOT NULL,workspace TEXT NOT NULL CHECK(workspace='W1'),
 cases INTEGER NOT NULL CHECK(cases BETWEEN 1 AND 1000000),arrival_utc TEXT NOT NULL,dispatched INTEGER NOT NULL DEFAULT 0 CHECK(dispatched=0 OR dispatched=cases),delivered INTEGER NOT NULL DEFAULT 0 CHECK(delivered>=0),returned INTEGER NOT NULL DEFAULT 0 CHECK(returned>=0),
 PRIMARY KEY(route,sequence),UNIQUE(route,order_id),CHECK(delivered+returned<=dispatched),FOREIGN KEY(workspace,customer) REFERENCES p_customer(workspace,id));
CREATE TABLE p_multi_leg(route TEXT NOT NULL REFERENCES p_multi_route(id),sequence INTEGER NOT NULL CHECK(sequence BETWEEN 1 AND 3),origin TEXT NOT NULL,destination TEXT NOT NULL,km INTEGER NOT NULL CHECK(km>0),minutes INTEGER NOT NULL CHECK(minutes>0),PRIMARY KEY(route,sequence));
CREATE TABLE p_multi_request(id TEXT PRIMARY KEY,fingerprint TEXT NOT NULL,route TEXT NOT NULL REFERENCES p_multi_route(id));
CREATE TABLE p_multi_event(seq INTEGER PRIMARY KEY AUTOINCREMENT,route TEXT NOT NULL REFERENCES p_multi_route(id),tick INTEGER NOT NULL,kind TEXT NOT NULL,stop INTEGER,detail TEXT NOT NULL,actor TEXT NOT NULL);
CREATE TABLE p_multi_movement(id TEXT PRIMARY KEY REFERENCES p_inv_movement(id),route TEXT NOT NULL,stop INTEGER NOT NULL,kind TEXT NOT NULL CHECK(kind IN ('depart','deliver','return')),FOREIGN KEY(route,stop) REFERENCES p_multi_stop(route,sequence));
CREATE INDEX p_multi_stop_order ON p_multi_stop(order_id);
DROP VIEW p_ops_order_progress;
CREATE VIEW p_ops_order_progress AS
 SELECT o.*,
 COALESCE((SELECT SUM(p.allocated_cases) FROM p_ops_plan_progress p WHERE p.order_id=o.id),0)+COALESCE((SELECT SUM(s.cases-s.returned) FROM p_multi_stop s JOIN p_multi_route r ON r.id=s.route WHERE s.order_id=o.id AND r.stage<>'Cancelled'),0) AS allocated,
 COALESCE((SELECT SUM(COALESCE(p.delivered,0)) FROM p_ops_plan_progress p WHERE p.order_id=o.id),0)+COALESCE((SELECT SUM(s.delivered) FROM p_multi_stop s JOIN p_multi_route r ON r.id=s.route WHERE s.order_id=o.id AND r.stage<>'Cancelled'),0) AS delivered,
 CASE WHEN o.status='Cancelled' THEN 0 ELSE o.cases-COALESCE((SELECT SUM(COALESCE(p.dispatched-p.returned,0)) FROM p_ops_plan_progress p WHERE p.order_id=o.id),0)-COALESCE((SELECT SUM(s.dispatched-s.returned) FROM p_multi_stop s JOIN p_multi_route r ON r.id=s.route WHERE s.order_id=o.id AND r.stage<>'Cancelled'),0) END AS reserved
 FROM p_ops_order o;
DROP VIEW p_ops_effective_booking;
CREATE VIEW p_ops_effective_booking AS
 SELECT p.id,p.driver,p.trailer,p.start_utc,p.end_utc,p.status,p.departed_utc,p.closed_utc,
 COALESCE((SELECT h.replacement_vehicle FROM p_sim_handover h WHERE h.plan=p.id ORDER BY h.version DESC LIMIT 1),p.vehicle) AS vehicle FROM p_ops_plan_progress p
 UNION ALL SELECT id,driver,NULL,start_utc,end_utc,CASE WHEN stage='Cancelled' THEN 'Cancelled' ELSE 'Published' END,departed_utc,closed_utc,vehicle FROM p_multi_route;
INSERT INTO p_multi_version VALUES(1);");
        InitialiseMultiDelay(c,t);InitialiseMultiRecovery(c,t);
        Need(Num(c,t,"SELECT count(*) FROM pragma_foreign_key_check")==0,"MULTI_FOREIGN_KEYS");
    }

    static void InitialiseMultiDelay(SqliteConnection c,SqliteTransaction t)
        =>Exec(c,t,@"CREATE TABLE IF NOT EXISTS p_multi_delay(
 route TEXT PRIMARY KEY REFERENCES p_multi_route(id),paused_tick INTEGER NOT NULL CHECK(paused_tick>=0),
 reason TEXT NOT NULL CHECK(length(trim(reason)) BETWEEN 1 AND 200));");

    // Additive migration: retain the published original truck and all prior action fingerprints.
    static void InitialiseMultiRecovery(SqliteConnection c,SqliteTransaction t)
    {
        if(Num(c,t,"SELECT count(*) FROM sqlite_master WHERE type='table' AND name='p_multi_breakdown'")!=0)return;
        Exec(c,t,@"
CREATE TABLE p_multi_breakdown(
 id TEXT PRIMARY KEY,route TEXT NOT NULL REFERENCES p_multi_route(id),maintenance TEXT NOT NULL UNIQUE REFERENCES p_ops_maintenance(id),
 opened_tick INTEGER NOT NULL CHECK(opened_tick>=0),repaired_tick INTEGER,resumed_tick INTEGER,handover_tick INTEGER,
 CHECK(repaired_tick IS NULL OR repaired_tick>=opened_tick),
 CHECK(resumed_tick IS NULL OR (repaired_tick IS NOT NULL AND resumed_tick>=repaired_tick)),
 CHECK(handover_tick IS NULL OR (handover_tick>=opened_tick AND resumed_tick IS NULL)));
CREATE UNIQUE INDEX p_multi_one_breakdown ON p_multi_breakdown(route) WHERE resumed_tick IS NULL AND handover_tick IS NULL;
CREATE TABLE p_multi_handover(
 id TEXT PRIMARY KEY,route TEXT NOT NULL REFERENCES p_multi_route(id),breakdown TEXT NOT NULL UNIQUE REFERENCES p_multi_breakdown(id),
 version INTEGER NOT NULL CHECK(version>=2),workspace TEXT NOT NULL CHECK(workspace='W1'),old_vehicle TEXT NOT NULL,replacement_vehicle TEXT NOT NULL,
 tick INTEGER NOT NULL CHECK(tick>=0),cases INTEGER NOT NULL CHECK(cases>=0),actor TEXT NOT NULL,evidence TEXT NOT NULL,
 UNIQUE(route,version),CHECK(old_vehicle<>replacement_vehicle),
 FOREIGN KEY(workspace,old_vehicle) REFERENCES p_ops_vehicle(workspace,id),
 FOREIGN KEY(workspace,replacement_vehicle) REFERENCES p_ops_vehicle(workspace,id));
DROP VIEW p_ops_effective_booking;
CREATE VIEW p_ops_effective_booking AS
 SELECT p.id,p.driver,p.trailer,p.start_utc,p.end_utc,p.status,p.departed_utc,p.closed_utc,
 COALESCE((SELECT h.replacement_vehicle FROM p_sim_handover h WHERE h.plan=p.id ORDER BY h.version DESC LIMIT 1),p.vehicle) AS vehicle FROM p_ops_plan_progress p
 UNION ALL SELECT r.id,r.driver,NULL,r.start_utc,r.end_utc,CASE WHEN r.stage='Cancelled' THEN 'Cancelled' ELSE 'Published' END,r.departed_utc,r.closed_utc,
 COALESCE((SELECT h.replacement_vehicle FROM p_multi_handover h WHERE h.route=r.id ORDER BY h.version DESC LIMIT 1),r.vehicle) FROM p_multi_route r;");
        Need(Num(c,t,"SELECT count(*) FROM pragma_foreign_key_check")==0,"MULTI_RECOVERY_FOREIGN_KEYS");
    }

    static MultiRouteRow[] ReadMultiRoutes(SqliteConnection c,SqliteTransaction t)
    {
        if(!MultiInstalled(c,t))return [];
        var list=new List<MultiRouteRow>();
        var stops=new Dictionary<string,List<MultiStopRow>>(StringComparer.Ordinal);
        var legs=new Dictionary<string,List<ConsolidationLeg>>(StringComparer.Ordinal);
        using(var cmd=Command(c,t,"SELECT route,sequence,order_id,customer,cases,arrival_utc,dispatched,delivered,returned FROM p_multi_stop ORDER BY route,sequence"))
        using(var r=cmd.ExecuteReader())while(r.Read()){
            var id=r.GetString(0);if(!stops.TryGetValue(id,out var a))stops[id]=a=[];
            a.Add(new(r.GetInt32(1),r.GetString(2),r.GetString(3),r.GetInt32(4),r.GetString(5),r.GetInt32(6),r.GetInt32(7),r.GetInt32(8)));
        }
        using(var cmd=Command(c,t,"SELECT route,origin,destination,km,minutes FROM p_multi_leg ORDER BY route,sequence"))
        using(var r=cmd.ExecuteReader())while(r.Read()){
            var id=r.GetString(0);if(!legs.TryGetValue(id,out var a))legs[id]=a=[];
            a.Add(new(r.GetString(1),r.GetString(2),r.GetInt32(3),r.GetInt32(4)));
        }
        using(var cmd=Command(c,t,"SELECT r.id,r.facility,r.source,r.lot,e.vehicle,r.driver,r.start_utc,r.end_utc,r.distance_km,r.litres_per_100,r.price_cents,r.stage,r.current_stop,r.due_tick,r.moving_minutes,r.distance_metres,r.fuel_cents,d.paused_tick,d.reason,r.vehicle,COALESCE((SELECT MAX(h.version) FROM p_multi_handover h WHERE h.route=r.id),1),(SELECT CASE WHEN b.repaired_tick IS NULL THEN 'Repair required' ELSE 'Cleared for rescreening' END FROM p_multi_breakdown b WHERE b.route=r.id AND b.resumed_tick IS NULL AND b.handover_tick IS NULL) FROM p_multi_route r JOIN p_ops_effective_booking e ON e.id=r.id LEFT JOIN p_multi_delay d ON d.route=r.id ORDER BY r.start_utc,r.id"))
        using(var r=cmd.ExecuteReader())while(r.Read()){
            var id=r.GetString(0);var km=r.GetInt32(8);
            Need(stops.ContainsKey(id)&&stops[id].Count==2&&legs.ContainsKey(id)&&legs[id].Count==3,"MULTI_ROUTE_SHAPE");
            list.Add(new(id,r.GetString(1),r.GetString(2),r.GetString(3),r.GetString(4),r.GetString(5),r.GetString(6),r.GetString(7),km,((long)km*r.GetInt32(9)*10*r.GetInt32(10)+500)/1000,r.GetString(11),r.GetInt32(12),r.IsDBNull(13)?null:r.GetInt32(13),r.GetInt32(14),r.GetInt64(15),r.GetInt64(16),stops[id].ToArray(),legs[id].ToArray(),r.IsDBNull(17)?null:r.GetInt32(17),r.IsDBNull(18)?null:r.GetString(18),r.GetString(19),r.GetInt32(20),r.IsDBNull(21)?null:r.GetString(21)));
        }
        return list.ToArray();
    }
    static void MultiLog(SqliteConnection c,SqliteTransaction t,string route,int tick,string kind,int? stop,string detail,string actor)
        =>Exec(c,t,"INSERT INTO p_multi_event(route,tick,kind,stop,detail,actor) VALUES($p0,$p1,$p2,$p3,$p4,$p5)",route,tick,kind,(object?)stop??DBNull.Value,detail,actor);
    static (string outcome,int status)? MultiReplay(SqliteConnection c,SqliteTransaction t,string id,string fingerprint)
    {
        if(Num(c,t,"SELECT count(*) FROM p_multi_request WHERE id=$p0",id)>0)
            return Scalar(c,t,"SELECT fingerprint FROM p_multi_request WHERE id=$p0",id)==fingerprint?("already_committed",200):("operation_conflict",409);
        if(Num(c,t,"SELECT count(*) FROM p_sim_request WHERE id=$p0",id)>0||Num(c,t,"SELECT count(*) FROM p_ops_shipment_event WHERE id=$p0",id)>0||Num(c,t,"SELECT count(*) FROM p_inv_movement WHERE id=$p0",id)>0)return ("operation_conflict",409);
        return null;
    }
    internal (string outcome,int status) PublishMultiStop(MultiPublish a,string actor)
    {
        if(!Guid.TryParse(a.id,out var guid)||!a.confirmed||a.request is null||a.route is null)return ("invalid_input",400);
        var request=a.request;var start=Utc(request.start);var end=Utc(request.end);
        if(start is null||end is null||string.CompareOrdinal(start,end)>=0||request.litresPer100 is <1 or >200||request.priceCents is <1 or >100000||(DateTimeOffset.Parse(end,System.Globalization.CultureInfo.InvariantCulture)-DateTimeOffset.Parse(start,System.Globalization.CultureInfo.InvariantCulture)).TotalDays>31)return ("invalid_input",400);
        var id=guid.ToString("D");var fp=Hash(JsonSerializer.Serialize(new{action=a,actor}));
        using var c=Open();using var t=c.BeginTransaction(deferred:false);
        if(MultiReplay(c,t,id,fp) is { } replay)return replay;
        if(Num(c,t,"SELECT count(*) FROM p_ops_plan WHERE id=$p0",id)>0||Num(c,t,"SELECT count(*) FROM p_multi_route WHERE id=$p0",id)>0)return ("reference_exists",409);
        var baseline=BuildAlternative(c,t,request,start,end,false);var separate=BuildAlternative(c,t,request,start,end,true);
        var provenance=NationalInstalled(c,t)?LaneSource+"; "+NationalLaneSource:LaneSource;
        if(request.fingerprint!=OptimiseFingerprint(start,end,request,baseline,separate,provenance))return ("candidate_changed",409);
        var orders=OptimiseOrders(c,t).ToDictionary(o=>o.id,StringComparer.Ordinal);
        if(!ValidateConsolidatedRoute(c,t,request,start,end,separate,a.route,orders))return ("invalid_candidate",409);
        var route=a.route;var source=orders[route.stops[0].order].source;
        Exec(c,t,@"INSERT INTO p_multi_route(id,workspace,facility,source,lot,vehicle,driver,start_utc,end_utc,distance_km,litres_per_100,price_cents,stage,current_stop)
VALUES($p0,'W1',$p1,$p2,$p3,$p4,$p5,$p6,$p7,$p8,$p9,$p10,'Published',1)",id,route.facility,source,route.lot,route.vehicle,route.driver,route.start,route.end,route.distanceKm,request.litresPer100,request.priceCents);
        foreach(var stop in route.stops)Exec(c,t,"INSERT INTO p_multi_stop(route,sequence,order_id,customer,workspace,cases,arrival_utc) VALUES($p0,$p1,$p2,$p3,'W1',$p4,$p5)",id,stop.sequence,stop.order,stop.customer,stop.cases,stop.arrival);
        for(int i=0;i<route.legs.Length;i++){var leg=route.legs[i];Exec(c,t,"INSERT INTO p_multi_leg VALUES($p0,$p1,$p2,$p3,$p4,$p5)",id,i+1,leg.from,leg.to,leg.km,leg.minutes);}
        Exec(c,t,"INSERT INTO p_multi_request VALUES($p0,$p1,$p2)",id,fp,id);
        MultiLog(c,t,id,SimTick(c,t),"publish",null,"Route reserved; no departure or stock movement",actor);
        t.Commit();return ("committed",200);
    }
    static void MultiMovement(SqliteConnection c,SqliteTransaction t,MultiRouteRow route,int stop,string kind,int cases,string source,string destination,string actor,string now)
    {
        var id=Guid.NewGuid().ToString("D");
        Exec(c,t,"INSERT INTO p_inv_movement(id,lot,source,destination,cases,actor,recorded_utc) VALUES($p0,$p1,$p2,$p3,$p4,$p5,$p6)",id,route.lot,source,destination,cases,actor,now);
        Exec(c,t,"INSERT INTO p_multi_movement VALUES($p0,$p1,$p2,$p3)",id,route.id,stop,kind);
    }
    internal (string outcome,int status) ChangeMultiStop(MultiAction a,string actor)
    {
        if(!Guid.TryParse(a.id,out var op)||!Guid.TryParse(a.route,out var rid)||!a.confirmed||a.kind is not ("cancel" or "start" or "deliver" or "leave" or "return" or "close" or "delay" or "resume" or "breakdown" or "repair" or "handover"))return ("invalid_input",400);
        if(a.kind is "deliver" or "return"?a.cases<1||a.stop is <1 or >2:a.kind=="handover"?a.cases<0||a.stop!=0:a.cases!=0||a.stop!=0)return ("invalid_input",400);
        var reason=a.reason?.Trim()??"";
        if(a.kind is "delay" or "breakdown" or "repair" or "handover"?(reason.Length<1||reason.Length>200):a.reason is not null)return ("invalid_input",400);
        if(a.kind=="handover"?string.IsNullOrWhiteSpace(a.replacement)||a.replacement.Length>100:a.replacement is not null)return ("invalid_input",400);
        var id=op.ToString("D");var routeId=rid.ToString("D");
        // Preserve existing committed action fingerprints when the new optional field is absent.
        var fp=a.replacement is not null?Hash(JsonSerializer.Serialize(new{action=a,actor})):a.reason is null?Hash(JsonSerializer.Serialize(new{action=new{a.id,a.route,a.kind,a.stop,a.cases,a.expectedTick,a.confirmed},actor})):Hash(JsonSerializer.Serialize(new{action=new{a.id,a.route,a.kind,a.stop,a.cases,a.expectedTick,a.confirmed,a.reason},actor}));
        using var c=Open();using var t=c.BeginTransaction(deferred:false);
        if(MultiReplay(c,t,id,fp) is { } replay)return replay;
        var tick=SimTick(c,t);if(a.expectedTick!=tick)return ("clock_changed",409);
        var route=ReadMultiRoutes(c,t).SingleOrDefault(r=>r.id==routeId);
        if(route is null||route.stage is "Closed" or "Cancelled")return ("invalid_reference",409);
        var now=DateTimeOffset.UtcNow.ToString("o");
        if(a.kind=="breakdown"){
            if(route.dueTick is null||route.pausedTick is not null)return ("invalid_incident",409);
            if(!VehicleAvailable(c,t,route.vehicle,route.facility,"Truck")||Num(c,t,"SELECT count(*) FROM p_ops_maintenance WHERE workspace='W1' AND vehicle=$p0 AND closed_utc IS NULL",route.vehicle)!=0)return ("resource_unavailable",409);
            Exec(c,t,"INSERT INTO p_ops_maintenance VALUES($p0,'W1',$p1,$p2,$p3,NULL)",id,route.vehicle,"Simulated breakdown: "+reason,now);
            Exec(c,t,"UPDATE p_ops_vehicle SET availability='Maintenance' WHERE workspace='W1' AND id=$p0",route.vehicle);
            Exec(c,t,"INSERT INTO p_multi_breakdown(id,route,maintenance,opened_tick) VALUES($p0,$p1,$p0,$p2)",id,routeId,tick);
            Exec(c,t,"INSERT INTO p_multi_delay VALUES($p0,$p1,$p2)",routeId,tick,reason);
        }else if(a.kind=="repair"){
            if(route.breakdownState!="Repair required"||route.pausedTick is null)return ("invalid_incident",409);
            var maintenance=Scalar(c,t,"SELECT maintenance FROM p_multi_breakdown WHERE route=$p0 AND resumed_tick IS NULL AND handover_tick IS NULL AND repaired_tick IS NULL",routeId);
            if(Scalar(c,t,"SELECT availability FROM p_ops_vehicle WHERE workspace='W1' AND id=$p0",route.vehicle)!="Maintenance"||Exec(c,t,"UPDATE p_ops_maintenance SET closed_utc=$p0 WHERE id=$p1 AND vehicle=$p2 AND closed_utc IS NULL",now,maintenance,route.vehicle)!=1)return ("resource_unavailable",409);
            Exec(c,t,"UPDATE p_ops_vehicle SET availability='Unavailable' WHERE workspace='W1' AND id=$p0",route.vehicle);
            Exec(c,t,"UPDATE p_multi_breakdown SET repaired_tick=$p0 WHERE route=$p1 AND resumed_tick IS NULL AND handover_tick IS NULL",tick,routeId);
        }else if(a.kind=="handover"){
            if(route.breakdownState is null||route.pausedTick is null||route.dueTick is null||a.replacement==route.vehicle)return ("invalid_handover",409);
            var replacement=a.replacement!;
            var remaining=route.stops.Sum(s=>s.dispatched-s.delivered-s.returned);
            if(a.cases!=remaining||CasesAt(c,t,route.lot,TransitLocation)<remaining)return ("handover_custody_mismatch",409);
            if(!ActiveCustody(c,t,route.source)||!VehicleAvailable(c,t,replacement,route.facility,"Truck")||!DriverAvailable(c,t,route.driver,route.facility,route.end)||Num(c,t,"SELECT count(*) FROM p_ops_shift WHERE driver=$p0 AND start_utc<=$p1 AND end_utc>=$p2",route.driver,route.start,route.end)!=1||remaining>CargoLimit(c,t,replacement,null,route.lot))return ("resource_unavailable",409);
            if(ResourceBooked(c,t,replacement)||Num(c,t,@"SELECT count(*) FROM p_ops_effective_booking WHERE id<>$p0 AND status='Published' AND closed_utc IS NULL AND departed_utc IS NOT NULL AND driver=$p1",routeId,route.driver)>0)return ("resource_overlap",409);
            var breakdown=Scalar(c,t,"SELECT id FROM p_multi_breakdown WHERE route=$p0 AND resumed_tick IS NULL AND handover_tick IS NULL",routeId);
            if(breakdown.Length==0)return ("invalid_handover",409);
            Exec(c,t,"INSERT INTO p_multi_handover VALUES($p0,$p1,$p2,$p3,'W1',$p4,$p5,$p6,$p7,$p8,$p9)",id,routeId,breakdown,route.assignmentVersion+1,route.vehicle,replacement,tick,remaining,actor,reason);
            Exec(c,t,"UPDATE p_multi_breakdown SET handover_tick=$p0 WHERE id=$p1",tick,breakdown);
            Exec(c,t,"UPDATE p_multi_route SET due_tick=due_tick+$p0 WHERE id=$p1",tick-route.pausedTick.Value,routeId);
            Exec(c,t,"DELETE FROM p_multi_delay WHERE route=$p0",routeId);
        }else if(a.kind=="delay"){
            if(route.dueTick is null||route.pausedTick is not null)return ("invalid_incident",409);
            Exec(c,t,"INSERT INTO p_multi_delay VALUES($p0,$p1,$p2)",routeId,tick,reason);
        }else if(a.kind=="resume"){
            if(route.pausedTick is null||route.dueTick is null)return ("invalid_incident",409);
            if(route.breakdownState=="Repair required")return ("repair_required",409);
            if(route.breakdownState=="Cleared for rescreening"){
                if(Num(c,t,"SELECT count(*) FROM p_ops_maintenance WHERE workspace='W1' AND vehicle=$p0 AND closed_utc IS NULL",route.vehicle)!=0||Exec(c,t,"UPDATE p_ops_vehicle SET availability='Available' WHERE workspace='W1' AND id=$p0 AND availability='Unavailable'",route.vehicle)!=1)return ("resource_unavailable",409);
                Exec(c,t,"UPDATE p_multi_breakdown SET resumed_tick=$p0 WHERE route=$p1 AND resumed_tick IS NULL AND handover_tick IS NULL AND repaired_tick IS NOT NULL",tick,routeId);
            }
            if(!ActiveCustody(c,t,route.source)||!VehicleAvailable(c,t,route.vehicle,route.facility,"Truck")||!DriverAvailable(c,t,route.driver,route.facility,route.end)||Num(c,t,"SELECT count(*) FROM p_ops_shift WHERE driver=$p0 AND start_utc<=$p1 AND end_utc>=$p2",route.driver,route.start,route.end)!=1||route.stops.Sum(s=>s.dispatched-s.delivered-s.returned)>CargoLimit(c,t,route.vehicle,null,route.lot))return ("resource_unavailable",409);
            if(Num(c,t,@"SELECT count(*) FROM p_ops_effective_booking WHERE id<>$p0 AND status='Published' AND closed_utc IS NULL AND departed_utc IS NOT NULL AND (vehicle=$p1 OR trailer=$p1 OR driver=$p2)",routeId,route.vehicle,route.driver)>0)return ("resource_overlap",409);
            Exec(c,t,"UPDATE p_multi_route SET due_tick=due_tick+$p0 WHERE id=$p1",tick-route.pausedTick.Value,routeId);
            Exec(c,t,"DELETE FROM p_multi_delay WHERE route=$p0",routeId);
        }else if(route.pausedTick is not null)return ("incident_open",409);
        else if(a.kind=="cancel"){
            if(route.stage!="Published")return ("departure_history",409);
            Exec(c,t,"UPDATE p_multi_route SET stage='Cancelled' WHERE id=$p0",routeId);
        }else if(a.kind=="start"){
            if(route.stage!="Published")return ("wrong_stage",409);
            if(!ActiveCustody(c,t,route.source)||!VehicleAvailable(c,t,route.vehicle,route.facility,"Truck")||!DriverAvailable(c,t,route.driver,route.facility,route.end)||Num(c,t,"SELECT count(*) FROM p_ops_shift WHERE driver=$p0 AND start_utc<=$p1 AND end_utc>=$p2",route.driver,route.start,route.end)!=1||route.stops.Sum(s=>s.cases)>CargoLimit(c,t,route.vehicle,null,route.lot))return ("resource_unavailable",409);
            if(Num(c,t,@"SELECT count(*) FROM p_ops_effective_booking WHERE id<>$p0 AND status='Published' AND closed_utc IS NULL AND departed_utc IS NOT NULL AND (vehicle=$p1 OR trailer=$p1 OR driver=$p2)",routeId,route.vehicle,route.driver)>0)return ("resource_overlap",409);
            if(CasesAt(c,t,route.lot,route.source)<ReservedCases(c,t,route.lot,route.source))return ("insufficient_stock",409);
            foreach(var stop in route.stops)
                if(Num(c,t,@"SELECT count(*) FROM p_ops_order_progress WHERE id=$p0 AND status='Reserved' AND source=$p1 AND lot=$p2 AND customer=$p3 AND reserved>=$p4 AND allocated<=cases",stop.order,route.source,route.lot,stop.customer,stop.cases)!=1||Num(c,t,"SELECT count(*) FROM p_customer WHERE workspace='W1' AND id=$p0 AND active=1",stop.customer)!=1)return ("invalid_reference",409);
            foreach(var stop in route.stops){
                MultiMovement(c,t,route,stop.sequence,"depart",stop.cases,route.source,TransitLocation,actor,now);
                Exec(c,t,"UPDATE p_multi_stop SET dispatched=cases WHERE route=$p0 AND sequence=$p1",routeId,stop.sequence);
            }
            Exec(c,t,"UPDATE p_multi_route SET stage='Outbound',due_tick=$p0,departed_utc=$p1 WHERE id=$p2",tick+route.legs[0].minutes,now,routeId);
        }else if(a.kind=="leave"){
            if(route.stage!="At stop")return ("wrong_stage",409);
            Exec(c,t,"UPDATE p_multi_route SET stage=$p0,current_stop=2,due_tick=$p1 WHERE id=$p2",route.currentStop==1?"Between stops":"Returning",tick+route.legs[route.currentStop].minutes,routeId);
        }else if(a.kind=="close"){
            if(route.stage!="At depot")return ("wrong_stage",409);
            if(route.stops.Any(s=>s.dispatched!=s.delivered+s.returned))return ("unresolved_custody",409);
            Exec(c,t,"UPDATE p_multi_route SET stage='Closed',closed_utc=$p0 WHERE id=$p1",now,routeId);
        }else{
            if(a.kind=="deliver"?(route.stage!="At stop"||route.currentStop!=a.stop):route.stage!="At depot")return ("wrong_stage",409);
            var stop=route.stops[a.stop-1];
            if(a.cases>stop.dispatched-stop.delivered-stop.returned||CasesAt(c,t,route.lot,TransitLocation)<a.cases)return ("exceeds_transit",409);
            if(a.kind=="return"&&!ActiveCustody(c,t,route.source))return ("invalid_reference",409);
            MultiMovement(c,t,route,a.stop,a.kind,a.cases,TransitLocation,a.kind=="deliver"?DeliveredLocation:route.source,actor,now);
            Exec(c,t,a.kind=="deliver"?"UPDATE p_multi_stop SET delivered=delivered+$p0 WHERE route=$p1 AND sequence=$p2":"UPDATE p_multi_stop SET returned=returned+$p0 WHERE route=$p1 AND sequence=$p2",a.cases,routeId,a.stop);
        }
        Exec(c,t,"INSERT INTO p_multi_request VALUES($p0,$p1,$p2)",id,fp,routeId);
        MultiLog(c,t,routeId,tick,a.kind,a.stop==0?null:a.stop,a.kind=="breakdown"?"Breakdown: "+reason+"; maintenance opened; custody unchanged":a.kind=="repair"?"Inspection recorded: "+reason+"; still paused":a.kind=="handover"?$"Assignment v{route.assignmentVersion+1}: {route.vehicle} to {a.replacement}; {a.cases} cases confirmed; {reason}":a.kind=="delay"?"Delay: "+reason+"; custody unchanged":a.kind=="resume"?"Incident cleared; same resources re-screened; custody unchanged":a.cases==0?"Confirmed route action":a.cases+" cases confirmed",actor);
        t.Commit();return ("committed",200);
    }
    static void AdvanceMultiStop(SqliteConnection c,SqliteTransaction t,int tick,int target)
    {
        foreach(var r in ReadMultiRoutes(c,t).Where(r=>r.dueTick.HasValue&&r.pausedTick is null).OrderBy(r=>r.dueTick).ThenBy(r=>r.id,StringComparer.Ordinal)){
            var i=r.stage=="Outbound"?0:r.stage=="Between stops"?1:2;var leg=r.legs[i];
            var until=Math.Min(target,r.dueTick!.Value);var elapsed=Math.Max(0,until-tick);
            if(elapsed>0){
                var legElapsed=leg.minutes-(r.dueTick.Value-until);
                Need(legElapsed>=0&&legElapsed<=leg.minutes,"MULTI_CLOCK");
                var metres=r.legs.Take(i).Sum(l=>(long)l.km*1000)+(long)leg.km*1000*legElapsed/leg.minutes;
                var rate=Num(c,t,"SELECT litres_per_100 FROM p_multi_route WHERE id=$p0",r.id);var price=Num(c,t,"SELECT price_cents FROM p_multi_route WHERE id=$p0",r.id);
                var cents=(metres*rate/100*price+500)/1000;
                Exec(c,t,"UPDATE p_multi_route SET moving_minutes=moving_minutes+$p0,distance_metres=$p1,fuel_cents=$p2 WHERE id=$p3",elapsed,metres,cents,r.id);
            }
            if(r.dueTick.Value<=target){
                var stage=i==2?"At depot":"At stop";
                Exec(c,t,"UPDATE p_multi_route SET stage=$p0,due_tick=NULL WHERE id=$p1",stage,r.id);
                MultiLog(c,t,r.id,r.dueTick.Value,"arrival",i==2?null:i+1,stage+"; custody unchanged","simulation");
            }
        }
    }
}
