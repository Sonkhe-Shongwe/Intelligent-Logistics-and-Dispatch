using Microsoft.Data.Sqlite;
using System.Globalization;
using System.Text.Json;

internal sealed record SimAction(string? id,string? kind,string? plan,int minutes,int cases,int expectedTick,bool confirmed,string? reason,string? replacement=null);
internal sealed record SimJourney(string plan,string vehicle,string driver,string customer,string stage,int legMinutes,int? dueTick,int? pausedTick,string? incident,int dispatched,int delivered,int returned,string? breakdownState,SimTelemetry? telemetry,string originalVehicle,int assignmentVersion,string? originFacility,string? originProvince,string? customerProvince);
internal sealed record SimTelemetry(int movingMinutes,long distanceMetres,long fuelMillilitres,long fuelCostCents,int lastTick);
internal sealed record SimReady(string plan,string vehicle,string driver,string customer,int cases,int minutes);
internal sealed record SimEvent(long sequence,int tick,string? plan,string kind,string detail);
internal sealed record SimulationData(int tick,SimJourney[] journeys,SimReady[] ready,SimEvent[] events,long? nextBefore,MultiRouteRow[]? multiRoutes=null);
internal sealed record SimReplay(SimEvent[] events,long? nextBefore);

internal sealed partial class RecoveryStore
{
    internal void InitialiseSimulation()
    {
        using var c=Open();using var t=c.BeginTransaction(deferred:false);
        Exec(c,t,@"
CREATE TABLE IF NOT EXISTS p_sim_clock(singleton INTEGER PRIMARY KEY CHECK(singleton=1),tick INTEGER NOT NULL CHECK(tick>=0));
INSERT OR IGNORE INTO p_sim_clock VALUES(1,0);
CREATE TABLE IF NOT EXISTS p_sim_journey(
 plan TEXT PRIMARY KEY REFERENCES p_ops_shipment(plan),
 stage TEXT NOT NULL CHECK(stage IN ('Outbound','At customer','Returning','At depot','Closed')),
 leg_minutes INTEGER NOT NULL CHECK(leg_minutes>0),
 due_tick INTEGER,paused_tick INTEGER,incident TEXT,
 CHECK((stage IN ('Outbound','Returning') AND due_tick IS NOT NULL) OR (stage NOT IN ('Outbound','Returning') AND due_tick IS NULL)),
 CHECK((paused_tick IS NULL AND incident IS NULL) OR (paused_tick IS NOT NULL AND incident IS NOT NULL AND due_tick IS NOT NULL)));
CREATE TABLE IF NOT EXISTS p_sim_event(
 seq INTEGER PRIMARY KEY AUTOINCREMENT,tick INTEGER NOT NULL,plan TEXT REFERENCES p_sim_journey(plan),
 kind TEXT NOT NULL,detail TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS p_sim_request(id TEXT PRIMARY KEY,fingerprint TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS p_sim_breakdown(
 id TEXT PRIMARY KEY,plan TEXT NOT NULL REFERENCES p_sim_journey(plan),
 maintenance TEXT NOT NULL UNIQUE REFERENCES p_ops_maintenance(id),opened_tick INTEGER NOT NULL,
 repaired_tick INTEGER,resumed_tick INTEGER,
 CHECK(repaired_tick IS NULL OR repaired_tick>=opened_tick),
 CHECK(resumed_tick IS NULL OR (repaired_tick IS NOT NULL AND resumed_tick>=repaired_tick)));
CREATE TABLE IF NOT EXISTS p_sim_telemetry(
 plan TEXT PRIMARY KEY REFERENCES p_sim_journey(plan),
 moving_minutes INTEGER NOT NULL CHECK(moving_minutes>=0),
 distance_metres INTEGER NOT NULL CHECK(distance_metres>=0),
 fuel_ml INTEGER NOT NULL CHECK(fuel_ml>=0),
 fuel_cost_cents INTEGER NOT NULL CHECK(fuel_cost_cents>=0),
 last_tick INTEGER NOT NULL CHECK(last_tick>=0));
");
        if(Num(c,t,"SELECT count(*) FROM pragma_table_info('p_sim_breakdown') WHERE name='handover_tick'")==0){
            Exec(c,t,"ALTER TABLE p_sim_breakdown ADD COLUMN handover_tick INTEGER CHECK(handover_tick IS NULL OR (handover_tick>=opened_tick AND resumed_tick IS NULL))");
            Exec(c,t,"DROP INDEX IF EXISTS p_sim_one_breakdown");
        }
        Exec(c,t,@"
CREATE UNIQUE INDEX IF NOT EXISTS p_sim_one_breakdown ON p_sim_breakdown(plan) WHERE resumed_tick IS NULL AND handover_tick IS NULL;
CREATE TABLE IF NOT EXISTS p_sim_handover(
 id TEXT PRIMARY KEY,plan TEXT NOT NULL REFERENCES p_sim_journey(plan),
 breakdown TEXT NOT NULL UNIQUE REFERENCES p_sim_breakdown(id),
 version INTEGER NOT NULL CHECK(version>=2),workspace TEXT NOT NULL CHECK(workspace='W1'),
 previous_vehicle TEXT NOT NULL,replacement_vehicle TEXT NOT NULL,
 tick INTEGER NOT NULL CHECK(tick>=0),cases INTEGER NOT NULL CHECK(cases>=0),
 actor TEXT NOT NULL,evidence TEXT NOT NULL CHECK(length(trim(evidence))>0),
 UNIQUE(plan,version),CHECK(previous_vehicle<>replacement_vehicle),
 FOREIGN KEY(workspace,previous_vehicle) REFERENCES p_ops_vehicle(workspace,id),
 FOREIGN KEY(workspace,replacement_vehicle) REFERENCES p_ops_vehicle(workspace,id));
CREATE VIEW IF NOT EXISTS p_ops_effective_booking AS
 SELECT p.id,p.driver,p.trailer,p.start_utc,p.end_utc,p.status,p.departed_utc,p.closed_utc,
 COALESCE((SELECT h.replacement_vehicle FROM p_sim_handover h WHERE h.plan=p.id ORDER BY h.version DESC LIMIT 1),p.vehicle) AS vehicle
 FROM p_ops_plan_progress p;
");
        InitialiseMultiStop(c,t);
        t.Commit();
    }

    static int SimTick(SqliteConnection c,SqliteTransaction t)=>Num(c,t,"SELECT tick FROM p_sim_clock WHERE singleton=1");
    static void SimLog(SqliteConnection c,SqliteTransaction t,int tick,string? plan,string kind,string detail)
        =>Exec(c,t,"INSERT INTO p_sim_event(tick,plan,kind,detail) VALUES($p0,$p1,$p2,$p3)",tick,(object?)plan??DBNull.Value,kind,detail);
    static int LegMinutes(string start,string end)
    {
        var total=(DateTimeOffset.Parse(end,CultureInfo.InvariantCulture)-DateTimeOffset.Parse(start,CultureInfo.InvariantCulture)).TotalMinutes;
        return Math.Max(1,(int)Math.Min(10080,Math.Ceiling(total/2)));
    }
    static SimJourney[] SimJourneys(SqliteConnection c,SqliteTransaction t)
    {
        var list=new List<SimJourney>();
        using var cmd=Command(c,t,@"SELECT j.plan,e.vehicle,p.driver,o.customer,j.stage,j.leg_minutes,j.due_tick,j.paused_tick,j.incident,s.dispatched,s.delivered,s.returned,
(SELECT CASE WHEN b.repaired_tick IS NULL THEN 'Repair required' ELSE 'Cleared for rescreening' END FROM p_sim_breakdown b WHERE b.plan=j.plan AND b.resumed_tick IS NULL AND b.handover_tick IS NULL),
m.moving_minutes,m.distance_metres,m.fuel_ml,m.fuel_cost_cents,m.last_tick,p.vehicle,
COALESCE((SELECT max(h.version) FROM p_sim_handover h WHERE h.plan=j.plan),1),f.id,f.province,k.province
FROM p_sim_journey j JOIN p_ops_plan p ON p.id=j.plan JOIN p_ops_effective_booking e ON e.id=j.plan JOIN p_ops_order o ON o.id=p.order_id JOIN p_ops_shipment s ON s.plan=j.plan
LEFT JOIN p_inv_location l ON l.id=o.source LEFT JOIN p_facility f ON f.workspace=o.workspace AND f.id=l.facility
LEFT JOIN p_customer k ON k.workspace=o.workspace AND k.id=o.customer
LEFT JOIN p_sim_telemetry m ON m.plan=j.plan ORDER BY j.plan");
        using var row=cmd.ExecuteReader();
        while(row.Read())list.Add(new(row.GetString(0),row.GetString(1),row.GetString(2),row.GetString(3),row.GetString(4),row.GetInt32(5),row.IsDBNull(6)?null:row.GetInt32(6),row.IsDBNull(7)?null:row.GetInt32(7),row.IsDBNull(8)?null:row.GetString(8),row.GetInt32(9),row.GetInt32(10),row.GetInt32(11),row.IsDBNull(12)?null:row.GetString(12),row.IsDBNull(13)?null:new SimTelemetry(row.GetInt32(13),row.GetInt64(14),row.GetInt64(15),row.GetInt64(16),row.GetInt32(17)),row.GetString(18),row.GetInt32(19),row.IsDBNull(20)?null:row.GetString(20),row.IsDBNull(21)?null:row.GetString(21),row.IsDBNull(22)?null:row.GetString(22)));
        return list.ToArray();
    }
    internal SimulationData ReadSimulation(bool includeReplay=true)
    {
        using var c=Open();using var t=c.BeginTransaction(deferred:true);
        var tick=SimTick(c,t);var journeys=SimJourneys(c,t);var ready=new List<SimReady>();
        using(var cmd=Command(c,t,@"SELECT p.id,p.vehicle,p.driver,o.customer,p.cases,p.start_utc,p.end_utc FROM p_ops_plan_progress p
JOIN p_ops_order o ON o.id=p.order_id WHERE p.execution_status='Published' ORDER BY p.start_utc,p.id"))
        using(var row=cmd.ExecuteReader())while(row.Read())ready.Add(new(row.GetString(0),row.GetString(1),row.GetString(2),row.GetString(3),row.GetInt32(4),LegMinutes(row.GetString(5),row.GetString(6))));
        var replay=includeReplay?ReadReplay(c,t,null):new SimReplay(Array.Empty<SimEvent>(),null);
        var multi=ReadMultiRoutes(c,t);t.Commit();return new(tick,journeys,ready.ToArray(),replay.events,replay.nextBefore,multi);
    }

    static SimReplay ReadReplay(SqliteConnection c,SqliteTransaction t,long? before)
    {
        var events=new List<SimEvent>();
        using(var cmd=before.HasValue
            ?Command(c,t,"SELECT seq,tick,plan,kind,detail FROM p_sim_event WHERE seq<$p0 ORDER BY seq DESC LIMIT 201",before.Value)
            :Command(c,t,"SELECT seq,tick,plan,kind,detail FROM p_sim_event ORDER BY seq DESC LIMIT 201"))
        using(var row=cmd.ExecuteReader())while(row.Read())events.Add(new(row.GetInt64(0),row.GetInt32(1),row.IsDBNull(2)?null:row.GetString(2),row.GetString(3),row.GetString(4)));
        var page=events.Take(200).ToArray();
        return new(page,events.Count>200?page[^1].sequence:null);
    }
    internal SimReplay ReadSimulationReplay(long? before)
    {
        using var c=Open();using var t=c.BeginTransaction(deferred:true);
        var result=ReadReplay(c,t,before);t.Commit();return result;
    }

    internal (string outcome,int status) ChangeSimulation(SimAction a,string actor)
    {
        if(!Guid.TryParse(a.id,out var operation)||a.kind is not ("advance" or "start" or "deliver" or "leave" or "return" or "close" or "delay" or "breakdown" or "repair" or "resume" or "handover"))
            return ("invalid_input",400);
        var id=operation.ToString("D");
        // Preserve exact pre-handover request fingerprints when the optional field is absent.
        var fingerprint=a.replacement is null
            ?Hash(JsonSerializer.Serialize(new{action=new{a.id,a.kind,a.plan,a.minutes,a.cases,a.expectedTick,a.confirmed,a.reason},actor}))
            :Hash(JsonSerializer.Serialize(new{action=a,actor}));
        using var c=Open();using var t=c.BeginTransaction(deferred:false);
        if(Num(c,t,"SELECT count(*) FROM p_sim_request WHERE id=$p0",id)>0)
            return Scalar(c,t,"SELECT fingerprint FROM p_sim_request WHERE id=$p0",id)==fingerprint?("already_committed",200):("operation_conflict",409);
        var tick=SimTick(c,t);
        if(a.expectedTick!=tick)return ("clock_changed",409);
        if(a.kind=="advance"){
            if(a.minutes<1||a.minutes>1440||tick>1000000000-a.minutes)return ("invalid_input",400);
            var target=tick+a.minutes;
            // Accrue only moving virtual minutes; paused and stationary journeys never consume modelled distance.
            var journeys=SimJourneys(c,t);
            foreach(var j in journeys.Where(j=>j.telemetry is not null&&j.pausedTick is null&&j.dueTick.HasValue))
            {
                var until=Math.Min(target,j.dueTick!.Value);
                var elapsed=Math.Max(0,until-tick);
                if(elapsed==0)continue;
                var m=j.telemetry!;
                var moving=checked(m.movingMinutes+elapsed);
                if(moving>2*j.legMinutes||m.lastTick>tick)return ("telemetry_conflict",409);
                var km=Num(c,t,"SELECT distance_km FROM p_ops_plan WHERE id=$p0",j.plan);
                var rate=Num(c,t,"SELECT litres_per_100 FROM p_ops_plan WHERE id=$p0",j.plan);
                var price=Num(c,t,"SELECT price_cents FROM p_ops_plan WHERE id=$p0",j.plan);
                // Cumulative integer arithmetic is independent of step partitioning. No per-step rounding drift.
                var metres=(long)km*1000*moving/(2*j.legMinutes);
                var ml=metres*rate/100;
                var cents=(ml*price+500)/1000;
                Exec(c,t,"UPDATE p_sim_telemetry SET moving_minutes=$p0,distance_metres=$p1,fuel_ml=$p2,fuel_cost_cents=$p3,last_tick=$p4 WHERE plan=$p5",
                    moving,metres,ml,cents,until,j.plan);
            }
            // Deterministic scheduler: emit due milestones in virtual-time order, then commit clock.
            foreach(var j in journeys.Where(j=>j.pausedTick is null&&j.dueTick.HasValue&&j.dueTick.Value<=target)
                    .OrderBy(j=>j.dueTick).ThenBy(j=>j.plan,StringComparer.Ordinal)){
                var next=j.stage=="Outbound"?"At customer":"At depot";
                Exec(c,t,"UPDATE p_sim_journey SET stage=$p0,due_tick=NULL WHERE plan=$p1",next,j.plan);
                SimLog(c,t,j.dueTick!.Value,j.plan,"arrival",next+"; custody unchanged");
            }
            AdvanceMultiStop(c,t,tick,target);
            Exec(c,t,"UPDATE p_sim_clock SET tick=$p0 WHERE singleton=1",target);
            SimLog(c,t,target,null,"advance",$"Advanced {a.minutes} virtual minutes");
        }else{
            if(!Guid.TryParse(a.plan,out var planId))return ("invalid_input",400);
            var plan=planId.ToString("D");
            if(a.kind=="start"){
                if(!a.confirmed||Num(c,t,"SELECT count(*) FROM p_ops_plan_progress WHERE id=$p0 AND execution_status='Published'",plan)!=1)
                    return ("invalid_reference",409);
                var quantity=Num(c,t,"SELECT cases FROM p_ops_plan WHERE id=$p0",plan);
                if(a.cases!=quantity)return ("quantity_mismatch",409);
                var leg=LegMinutes(Scalar(c,t,"SELECT start_utc FROM p_ops_plan WHERE id=$p0",plan),Scalar(c,t,"SELECT end_utc FROM p_ops_plan WHERE id=$p0",plan));
                var result=ApplyShipment(c,t,new(id,plan,"depart",quantity,true),actor);
                if(result.status!=200)return result;
                if(result.outcome!="committed")return ("operation_conflict",409);
                Exec(c,t,"INSERT INTO p_sim_journey(plan,stage,leg_minutes,due_tick) VALUES($p0,'Outbound',$p1,$p2)",plan,leg,tick+leg);
                Exec(c,t,"INSERT INTO p_sim_telemetry VALUES($p0,0,0,0,0,$p1)",plan,tick);
                SimLog(c,t,tick,plan,"departure",$"{quantity} cases loaded; synthetic inspection confirmed");
            }else{
                var j=SimJourneys(c,t).SingleOrDefault(x=>x.plan==plan);
                if(j is null||j.stage=="Closed")return ("invalid_reference",409);
                if(a.kind=="breakdown"){
                    var reason=a.reason?.Trim()??"";
                    if(!a.confirmed||j.pausedTick is not null||j.dueTick is null||reason.Length<1||reason.Length>200)return ("invalid_incident",409);
                    if(Scalar(c,t,"SELECT availability FROM p_ops_vehicle WHERE workspace='W1' AND id=$p0",j.vehicle)!="Available"||
                       Num(c,t,"SELECT count(*) FROM p_ops_maintenance WHERE workspace='W1' AND vehicle=$p0 AND closed_utc IS NULL",j.vehicle)!=0)
                        return ("resource_unavailable",409);
                    Exec(c,t,"INSERT INTO p_ops_maintenance VALUES($p0,'W1',$p1,$p2,$p3,NULL)",id,j.vehicle,"Simulated breakdown: "+reason,DateTimeOffset.UtcNow.ToString("o"));
                    Exec(c,t,"UPDATE p_ops_vehicle SET availability='Maintenance' WHERE workspace='W1' AND id=$p0",j.vehicle);
                    Exec(c,t,"INSERT INTO p_sim_breakdown(id,plan,maintenance,opened_tick) VALUES($p0,$p1,$p0,$p2)",id,plan,tick);
                    Exec(c,t,"UPDATE p_sim_journey SET paused_tick=$p0,incident=$p1 WHERE plan=$p2",tick,"Breakdown: "+reason,plan);
                    SimLog(c,t,tick,plan,"breakdown",j.vehicle+"; "+reason+"; custody unchanged");
                }else if(a.kind=="handover"){
                    var result=ApplyHandover(c,t,a,actor,id,j,tick);
                    if(result.status!=200)return result;
                }else if(a.kind=="repair"){
                    var evidence=a.reason?.Trim()??"";
                    if(!a.confirmed||j.breakdownState!="Repair required"||j.pausedTick is null||evidence.Length<1||evidence.Length>200)
                        return ("invalid_incident",409);
                    var maintenance=Scalar(c,t,"SELECT maintenance FROM p_sim_breakdown WHERE plan=$p0 AND resumed_tick IS NULL AND handover_tick IS NULL AND repaired_tick IS NULL",plan);
                    if(Scalar(c,t,"SELECT availability FROM p_ops_vehicle WHERE workspace='W1' AND id=$p0",j.vehicle)!="Maintenance"||
                       Exec(c,t,"UPDATE p_ops_maintenance SET closed_utc=$p0 WHERE id=$p1 AND vehicle=$p2 AND closed_utc IS NULL",DateTimeOffset.UtcNow.ToString("o"),maintenance,j.vehicle)!=1)
                        return ("resource_unavailable",409);
                    Exec(c,t,"UPDATE p_ops_vehicle SET availability='Unavailable' WHERE workspace='W1' AND id=$p0",j.vehicle);
                    Exec(c,t,"UPDATE p_sim_breakdown SET repaired_tick=$p0 WHERE plan=$p1 AND resumed_tick IS NULL AND handover_tick IS NULL",tick,plan);
                    SimLog(c,t,tick,plan,"repair_clearance","Fictional inspection: "+evidence+"; still paused; no resource reassignment");
                }else if(a.kind=="delay"){
                    var reason=a.reason?.Trim()??"";
                    if(j.pausedTick is not null||j.dueTick is null||reason.Length<1||reason.Length>200)return ("invalid_incident",409);
                    Exec(c,t,"UPDATE p_sim_journey SET paused_tick=$p0,incident=$p1 WHERE plan=$p2",tick,reason,plan);
                    SimLog(c,t,tick,plan,"delay",reason);
                }else if(a.kind=="resume"){
                    if(j.pausedTick is null||!a.confirmed)return ("invalid_incident",409);
                    if(j.breakdownState=="Repair required")return ("repair_required",409);
                    if(j.breakdownState=="Cleared for rescreening"){
                        if(Num(c,t,"SELECT count(*) FROM p_ops_maintenance WHERE workspace='W1' AND vehicle=$p0 AND closed_utc IS NULL",j.vehicle)!=0||
                           Exec(c,t,"UPDATE p_ops_vehicle SET availability='Available' WHERE workspace='W1' AND id=$p0 AND availability='Unavailable'",j.vehicle)!=1)
                            return ("resource_unavailable",409);
                    }
                    var source=Scalar(c,t,"SELECT o.source FROM p_ops_plan p JOIN p_ops_order o ON o.id=p.order_id WHERE p.id=$p0",plan);
                    var facility=FacilityOf(c,t,source);
                    var end=Scalar(c,t,"SELECT end_utc FROM p_ops_plan WHERE id=$p0",plan);
                    var start=Scalar(c,t,"SELECT start_utc FROM p_ops_plan WHERE id=$p0",plan);
                    var trailer=Scalar(c,t,"SELECT COALESCE(trailer,'') FROM p_ops_plan WHERE id=$p0",plan);
                    if(!ActiveCustody(c,t,source)||!VehicleAvailable(c,t,j.vehicle,facility,"Truck")||!DriverAvailable(c,t,j.driver,facility,end)
                       ||Num(c,t,"SELECT count(*) FROM p_ops_shift WHERE driver=$p0 AND start_utc<=$p1 AND end_utc>=$p2",j.driver,start,end)!=1
                       ||(trailer.Length>0&&(j.vehicle!="VEH-01"||trailer!="VEH-02"||!VehicleAvailable(c,t,trailer,facility,"Trailer"))))return ("resource_unavailable",409);
                    Exec(c,t,"UPDATE p_sim_journey SET due_tick=due_tick+$p0,paused_tick=NULL,incident=NULL WHERE plan=$p1",tick-j.pausedTick.Value,plan);
                    if(j.breakdownState is not null)
                        Exec(c,t,"UPDATE p_sim_breakdown SET resumed_tick=$p0 WHERE plan=$p1 AND resumed_tick IS NULL AND handover_tick IS NULL AND repaired_tick IS NOT NULL",tick,plan);
                    SimLog(c,t,tick,plan,"resume",j.breakdownState is null?"Delay cleared; same resources re-screened; original plan retained":"Repair cleared; same resources re-screened; original plan and custody retained");
                }else{
                    if(j.pausedTick is not null)return ("incident_open",409);
                    if(!a.confirmed)return ("invalid_input",400);
                    if(a.kind=="leave"){
                        if(j.stage!="At customer")return ("wrong_stage",409);
                        Exec(c,t,"UPDATE p_sim_journey SET stage='Returning',due_tick=$p0 WHERE plan=$p1",tick+j.legMinutes,plan);
                        SimLog(c,t,tick,plan,"return_leg","Leaving customer; outstanding cases remain in transit");
                    }else{
                        if((a.kind=="deliver"&&j.stage!="At customer")||((a.kind=="return"||a.kind=="close")&&j.stage!="At depot"))return ("wrong_stage",409);
                        var result=ApplyShipment(c,t,new(id,plan,a.kind,a.cases,true),actor);
                        if(result.status!=200)return result;
                        if(result.outcome!="committed")return ("operation_conflict",409);
                        if(a.kind=="close")Exec(c,t,"UPDATE p_sim_journey SET stage='Closed' WHERE plan=$p0",plan);
                        SimLog(c,t,tick,plan,a.kind,a.kind=="close"?"Custody reconciled; resources released":$"{a.cases} cases confirmed");
                    }
                }
            }
        }
        Exec(c,t,"INSERT INTO p_sim_request VALUES($p0,$p1)",id,fingerprint);
        t.Commit();return ("committed",200);
    }
}
