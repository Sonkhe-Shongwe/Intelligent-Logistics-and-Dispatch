using Microsoft.Data.Sqlite;

internal sealed record ShipmentRow(string plan,string order,string customer,string lot,string source,int dispatched,int delivered,int returned,string departedUtc,string? closedUtc);
internal sealed record ShipmentAction(string? id,string? plan,string? kind,int cases,bool confirmed);

internal sealed partial class RecoveryStore
{
    internal const string DeliveredLocation="LOC-DELIVERED";
    internal void InitialiseShipments()
    {
        using var c=Open();using var t=c.BeginTransaction(deferred:false);
        if(Num(c,t,"SELECT count(*) FROM sqlite_master WHERE type='table' AND name='p_ops_shipment'")==0){
            Exec(c,t,@"
CREATE TABLE p_ops_shipment(
 plan TEXT PRIMARY KEY REFERENCES p_ops_plan(id),
 dispatched INTEGER NOT NULL CHECK(dispatched>0),
 delivered INTEGER NOT NULL DEFAULT 0 CHECK(delivered>=0),
 returned INTEGER NOT NULL DEFAULT 0 CHECK(returned>=0),
 departed_utc TEXT NOT NULL,closed_utc TEXT,
 CHECK(delivered+returned<=dispatched),
 CHECK(closed_utc IS NULL OR delivered+returned=dispatched));
CREATE TABLE p_ops_shipment_event(
 id TEXT PRIMARY KEY,plan TEXT NOT NULL REFERENCES p_ops_shipment(plan),
 kind TEXT NOT NULL CHECK(kind IN ('depart','deliver','return','close')),
 cases INTEGER NOT NULL CHECK(cases>=0),
 actor TEXT NOT NULL,recorded_utc TEXT NOT NULL,
 movement TEXT UNIQUE REFERENCES p_inv_movement(id),
 CHECK((kind='close' AND cases=0 AND movement IS NULL) OR (kind<>'close' AND cases>0 AND movement IS NOT NULL)));
INSERT INTO p_inv_location VALUES('LOC-DELIVERED','Delivered to customers','W1','FAC-01');
CREATE VIEW p_ops_plan_progress AS
 SELECT p.*,s.dispatched,s.delivered,s.returned,s.departed_utc,s.closed_utc,
 CASE WHEN p.status='Cancelled' THEN 0 WHEN s.plan IS NULL THEN p.cases ELSE p.cases-s.returned END AS allocated_cases,
 CASE WHEN p.status='Cancelled' THEN 'Cancelled' WHEN s.plan IS NULL THEN 'Published'
 WHEN s.closed_utc IS NOT NULL THEN 'Closed' WHEN s.delivered+s.returned=s.dispatched THEN 'Awaiting depot return'
 ELSE 'In transit' END AS execution_status
 FROM p_ops_plan p LEFT JOIN p_ops_shipment s ON s.plan=p.id;
CREATE VIEW p_ops_order_progress AS
 SELECT o.*,
 COALESCE(SUM(p.allocated_cases),0) AS allocated,
 COALESCE(SUM(COALESCE(p.delivered,0)),0) AS delivered,
 CASE WHEN o.status='Cancelled' THEN 0 ELSE o.cases-COALESCE(SUM(COALESCE(p.dispatched-p.returned,0)),0) END AS reserved
 FROM p_ops_order o LEFT JOIN p_ops_plan_progress p ON p.order_id=o.id GROUP BY o.id;");
        }
        t.Commit();
    }

    static ShipmentRow[] ReadShipmentRows(SqliteConnection c,SqliteTransaction t)
    {
        var rows=new List<ShipmentRow>();
        using var cmd=Command(c,t,@"SELECT s.plan,p.order_id,o.customer,o.lot,o.source,s.dispatched,s.delivered,s.returned,s.departed_utc,s.closed_utc
FROM p_ops_shipment s JOIN p_ops_plan p ON p.id=s.plan JOIN p_ops_order o ON o.id=p.order_id ORDER BY s.departed_utc DESC,s.plan");
        using var row=cmd.ExecuteReader();
        while(row.Read())rows.Add(new(row.GetString(0),row.GetString(1),row.GetString(2),row.GetString(3),row.GetString(4),row.GetInt32(5),row.GetInt32(6),row.GetInt32(7),row.GetString(8),row.IsDBNull(9)?null:row.GetString(9)));
        return rows.ToArray();
    }

    internal (string outcome,int status) ChangeShipment(ShipmentAction a,string actor)
    {
        using var c=Open();using var t=c.BeginTransaction(deferred:false);
        if(Guid.TryParse(a.plan,out var plan)&&Num(c,t,"SELECT count(*) FROM p_sim_journey WHERE plan=$p0",plan.ToString("D"))>0)
            return ("simulation_managed",409);
        var result=ApplyShipment(c,t,a,actor);
        if(result.status==200)t.Commit();
        return result;
    }

    static (string outcome,int status) ApplyShipment(SqliteConnection c,SqliteTransaction t,ShipmentAction a,string actor)
    {
        if(!Guid.TryParse(a.id,out var operation)||!Guid.TryParse(a.plan,out var planId)||!a.confirmed||
           a.kind is not ("depart" or "deliver" or "return" or "close"))return ("invalid_input",400);
        var id=operation.ToString("D");var plan=planId.ToString("D");var kind=a.kind!;
        if(kind=="close"?a.cases!=0:a.cases<1||a.cases>1000000)return ("invalid_input",400);
        if(Num(c,t,"SELECT count(*) FROM p_ops_shipment_event WHERE id=$p0",id)>0){
            var same=Num(c,t,@"SELECT count(*) FROM p_ops_shipment_event WHERE id=$p0 AND plan=$p1 AND kind=$p2 AND cases=$p3 AND actor=$p4",id,plan,kind,a.cases,actor)==1;
            return same?("already_committed",200):("operation_conflict",409);
        }
        if(Num(c,t,"SELECT count(*) FROM p_ops_plan WHERE id=$p0 AND status='Published'",plan)!=1)return ("invalid_reference",409);
        var order=Scalar(c,t,"SELECT order_id FROM p_ops_plan WHERE id=$p0",plan);
        var lot=Scalar(c,t,"SELECT lot FROM p_ops_order WHERE id=$p0",order);
        var source=Scalar(c,t,"SELECT source FROM p_ops_order WHERE id=$p0",order);
        var quantity=Num(c,t,"SELECT cases FROM p_ops_plan WHERE id=$p0",plan);
        var now=DateTimeOffset.UtcNow.ToString("o");
        string? from=null,to=null;
        if(kind=="depart"){
            if(Num(c,t,"SELECT count(*) FROM p_ops_shipment WHERE plan=$p0",plan)>0)return ("already_departed",409);
            if(a.cases!=quantity)return ("quantity_mismatch",409);
            if(!ActiveCustody(c,t,source)||Num(c,t,"SELECT count(*) FROM p_ops_order WHERE id=$p0 AND status='Reserved'",order)!=1)return ("invalid_reference",409);
            var facility=FacilityOf(c,t,source);
            var vehicle=Scalar(c,t,"SELECT vehicle FROM p_ops_plan WHERE id=$p0",plan);
            var driver=Scalar(c,t,"SELECT driver FROM p_ops_plan WHERE id=$p0",plan);
            var trailer=Scalar(c,t,"SELECT COALESCE(trailer,'') FROM p_ops_plan WHERE id=$p0",plan);
            var start=Scalar(c,t,"SELECT start_utc FROM p_ops_plan WHERE id=$p0",plan);
            var end=Scalar(c,t,"SELECT end_utc FROM p_ops_plan WHERE id=$p0",plan);
            if(!VehicleAvailable(c,t,vehicle,facility,"Truck"))return ("vehicle_unavailable",409);
            if(!DriverAvailable(c,t,driver,facility,end))return ("driver_unavailable",409);
            if(Num(c,t,"SELECT count(*) FROM p_ops_shift WHERE driver=$p0 AND start_utc<=$p1 AND end_utc>=$p2",driver,start,end)!=1)return ("outside_shift",409);
            if(trailer.Length>0&&(vehicle!="VEH-01"||trailer!="VEH-02"||!VehicleAvailable(c,t,trailer,facility,"Trailer")))return ("incompatible_trailer",409);
            if(Num(c,t,@"SELECT count(*) FROM p_ops_effective_booking WHERE departed_utc IS NOT NULL AND closed_utc IS NULL
AND (vehicle=$p0 OR driver=$p1 OR ($p2<>'' AND trailer=$p2))",vehicle,driver,trailer)>0)return ("resource_overlap",409);
            if(CasesAt(c,t,lot,source)<ReservedCases(c,t,lot,source)||Num(c,t,"SELECT reserved FROM p_ops_order_progress WHERE id=$p0",order)<quantity)return ("insufficient_stock",409);
            Exec(c,t,"INSERT INTO p_ops_shipment(plan,dispatched,departed_utc) VALUES($p0,$p1,$p2)",plan,quantity,now);
            from=source;to=TransitLocation;
        }else{
            var row=ReadShipmentRows(c,t).SingleOrDefault(s=>s.plan==plan);
            if(row is null||row.closedUtc is not null)return ("shipment_not_open",409);
            var remaining=row.dispatched-row.delivered-row.returned;
            if(kind=="close"){
                if(remaining!=0)return ("unresolved_custody",409);
                Exec(c,t,"UPDATE p_ops_shipment SET closed_utc=$p0 WHERE plan=$p1",now,plan);
            }else{
                if(a.cases>remaining||CasesAt(c,t,lot,TransitLocation)<a.cases)return ("exceeds_transit",409);
                if(kind=="return"&&!ActiveCustody(c,t,source))return ("invalid_reference",409);
                Exec(c,t,kind=="deliver"?"UPDATE p_ops_shipment SET delivered=delivered+$p0 WHERE plan=$p1":"UPDATE p_ops_shipment SET returned=returned+$p0 WHERE plan=$p1",a.cases,plan);
                from=TransitLocation;to=kind=="deliver"?DeliveredLocation:source;
            }
        }
        if(to is not null){
            if(Num(c,t,"SELECT count(*) FROM p_inv_movement WHERE id=$p0",id)>0)return ("operation_conflict",409);
            Exec(c,t,@"INSERT INTO p_inv_movement(id,lot,source,destination,cases,actor,recorded_utc)
VALUES($p0,$p1,$p2,$p3,$p4,$p5,$p6)",id,lot,from!,to,a.cases,actor,now);
        }
        Exec(c,t,"INSERT INTO p_ops_shipment_event VALUES($p0,$p1,$p2,$p3,$p4,$p5,$p6)",id,plan,kind,a.cases,actor,now,to is null?DBNull.Value:(object)id);
        return ("committed",200);
    }
}
