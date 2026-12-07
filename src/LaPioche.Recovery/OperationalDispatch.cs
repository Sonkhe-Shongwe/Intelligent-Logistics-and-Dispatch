using Microsoft.Data.Sqlite;
using System.Globalization;

internal sealed record OrderRow(string id,string customer,string lot,string source,int cases,string windowStart,string windowEnd,string status,int allocated,int delivered,int reserved);
internal sealed record PlanRow(string id,string order,int cases,string vehicle,string driver,string? trailer,string start,string end,int distanceKm,int litresPer100,int priceCents,string status,long fuelMillilitres,long fuelCostCents);
internal sealed record ShiftRow(string id,string driver,string start,string end);
internal sealed record PlanningData(OrderRow[] orders,PlanRow[] plans,ShiftRow[] shifts,ShipmentRow[] shipments,MultiRouteRow[]? multiRoutes=null);
internal sealed record PlanningAction(string? kind,string? id,string? customer,string? lot,string? source,int cases,string? order,string? vehicle,string? driver,string? trailer,string? start,string? end,int distanceKm,int litresPer100,int priceCents);

internal sealed partial class RecoveryStore
{
    internal void InitialisePlanning()
    {
        using var c=Open();using var t=c.BeginTransaction(deferred:false);
        if(Num(c,t,"SELECT count(*) FROM sqlite_master WHERE type='table' AND name='p_ops_plan_version'")==0){
            Exec(c,t,@"
CREATE TABLE p_ops_plan_version(version INTEGER PRIMARY KEY CHECK(version=1));
CREATE TABLE p_ops_order(
 id TEXT PRIMARY KEY,workspace TEXT NOT NULL CHECK(workspace='W1'),customer TEXT NOT NULL,
 lot TEXT NOT NULL REFERENCES p_inv_lot(id),source TEXT NOT NULL REFERENCES p_inv_location(id),
 cases INTEGER NOT NULL CHECK(cases BETWEEN 1 AND 1000000),window_start TEXT NOT NULL,window_end TEXT NOT NULL,
 status TEXT NOT NULL CHECK(status IN ('Reserved','Cancelled')),CHECK(window_start<window_end),
 FOREIGN KEY(workspace,customer) REFERENCES p_customer(workspace,id));
CREATE TABLE p_ops_shift(
 id TEXT PRIMARY KEY,workspace TEXT NOT NULL CHECK(workspace='W1'),driver TEXT NOT NULL,start_utc TEXT NOT NULL,end_utc TEXT NOT NULL,
 CHECK(start_utc<end_utc),FOREIGN KEY(workspace,driver) REFERENCES p_ops_driver(workspace,id));
CREATE TABLE p_ops_plan(
 id TEXT PRIMARY KEY,workspace TEXT NOT NULL CHECK(workspace='W1'),order_id TEXT NOT NULL REFERENCES p_ops_order(id),
 cases INTEGER NOT NULL CHECK(cases BETWEEN 1 AND 1000000),vehicle TEXT NOT NULL,driver TEXT NOT NULL,trailer TEXT,
 start_utc TEXT NOT NULL,end_utc TEXT NOT NULL,distance_km INTEGER NOT NULL CHECK(distance_km BETWEEN 1 AND 10000),
 litres_per_100 INTEGER NOT NULL CHECK(litres_per_100 BETWEEN 1 AND 200),price_cents INTEGER NOT NULL CHECK(price_cents BETWEEN 1 AND 100000),
 status TEXT NOT NULL CHECK(status IN ('Published','Cancelled')),CHECK(start_utc<end_utc),CHECK(trailer IS NULL OR trailer<>vehicle),
 FOREIGN KEY(workspace,vehicle) REFERENCES p_ops_vehicle(workspace,id),
 FOREIGN KEY(workspace,trailer) REFERENCES p_ops_vehicle(workspace,id),
 FOREIGN KEY(workspace,driver) REFERENCES p_ops_driver(workspace,id));
INSERT INTO p_ops_plan_version VALUES(1);");
        }
        t.Commit();
    }

    static string? Utc(string? value)
        =>DateTimeOffset.TryParseExact(value,"yyyy-MM-dd'T'HH:mm:ss.fff'Z'",CultureInfo.InvariantCulture,DateTimeStyles.AssumeUniversal,out var d)
          ?d.UtcDateTime.ToString("yyyy-MM-dd'T'HH:mm:ss.fff'Z'",CultureInfo.InvariantCulture):null;

    // Reservations do not move physical stock. All other outbound inventory operations respect them.
    static int ReservedCases(SqliteConnection c,SqliteTransaction t,string lot,string source)
        =>Num(c,t,"SELECT COALESCE(SUM(reserved),0) FROM p_ops_order_progress WHERE lot=$p0 AND source=$p1",lot,source);
    static int UnreservedCases(SqliteConnection c,SqliteTransaction t,string lot,string source)
        =>CasesAt(c,t,lot,source)-ReservedCases(c,t,lot,source);

    internal PlanningData ReadPlanning()
    {
        using var c=Open();using var t=c.BeginTransaction(deferred:true);
        var orders=new List<OrderRow>();var plans=new List<PlanRow>();var shifts=new List<ShiftRow>();
        using(var cmd=Command(c,t,@"SELECT id,customer,lot,source,cases,window_start,window_end,
CASE WHEN status='Cancelled' THEN status WHEN delivered=cases THEN 'Delivered' ELSE status END,allocated,delivered,reserved
FROM p_ops_order_progress ORDER BY id"))
        using(var row=cmd.ExecuteReader())while(row.Read())orders.Add(new(row.GetString(0),row.GetString(1),row.GetString(2),row.GetString(3),row.GetInt32(4),row.GetString(5),row.GetString(6),row.GetString(7),row.GetInt32(8),row.GetInt32(9),row.GetInt32(10)));
        using(var cmd=Command(c,t,@"SELECT id,order_id,cases,vehicle,driver,trailer,start_utc,end_utc,distance_km,litres_per_100,price_cents,execution_status FROM p_ops_plan_progress ORDER BY start_utc,id"))
        using(var row=cmd.ExecuteReader())while(row.Read()){
            var km=row.GetInt32(8);var rate=row.GetInt32(9);var price=row.GetInt32(10);
            var ml=(long)km*rate*10;var cents=(ml*price+500)/1000;
            plans.Add(new(row.GetString(0),row.GetString(1),row.GetInt32(2),row.GetString(3),row.GetString(4),row.IsDBNull(5)?null:row.GetString(5),row.GetString(6),row.GetString(7),km,rate,price,row.GetString(11),ml,cents));
        }
        using(var cmd=Command(c,t,"SELECT id,driver,start_utc,end_utc FROM p_ops_shift ORDER BY start_utc,id"))
        using(var row=cmd.ExecuteReader())while(row.Read())shifts.Add(new(row.GetString(0),row.GetString(1),row.GetString(2),row.GetString(3)));
        var shipments=ReadShipmentRows(c,t);var multi=ReadMultiRoutes(c,t);t.Commit();return new(orders.ToArray(),plans.ToArray(),shifts.ToArray(),shipments,multi);
    }

    static bool DriverAvailable(SqliteConnection c,SqliteTransaction t,string driver,string facility,string end)
        =>Num(c,t,@"SELECT count(*) FROM p_ops_driver d JOIN p_employee e ON e.workspace=d.workspace AND e.id=d.id
JOIN p_facility f ON f.workspace=d.workspace AND f.id=d.facility
WHERE d.id=$p0 AND d.facility=$p1 AND d.on_duty=1 AND e.active=1 AND f.active=1
AND d.credential='Fictional heavy vehicle' AND d.expiry>=substr($p2,1,10) AND d.expiry>=date('now')",driver,facility,end)==1;
    static bool VehicleAvailable(SqliteConnection c,SqliteTransaction t,string vehicle,string facility,string category)
        =>Num(c,t,@"SELECT count(*) FROM p_ops_vehicle o JOIN p_vehicle v ON v.workspace=o.workspace AND v.id=o.id
JOIN p_facility f ON f.workspace=o.workspace AND f.id=o.facility
WHERE o.id=$p0 AND o.facility=$p1 AND v.category=$p2 AND o.availability='Available' AND v.active=1 AND f.active=1",vehicle,facility,category)==1;
    static bool ResourceBooked(SqliteConnection c,SqliteTransaction t,string target)
        =>Num(c,t,@"SELECT count(*) FROM p_ops_effective_booking WHERE status='Published' AND closed_utc IS NULL AND (vehicle=$p0 OR trailer=$p0 OR driver=$p0)",target)>0;

    internal (string outcome,int status) ChangePlanning(PlanningAction a)
    {
        if(!Guid.TryParse(a.id,out var guid))return ("invalid_input",400);
        var id=guid.ToString("D");var start=Utc(a.start);var end=Utc(a.end);
        using var c=Open();using var t=c.BeginTransaction(deferred:false);
        if(a.kind=="create_order"){
            if(a.cases<1||a.cases>1000000||start is null||end is null||string.CompareOrdinal(start,end)>=0)return ("invalid_input",400);
            var lot=a.lot??"";var source=a.source??"";var customer=a.customer??"";
            if(Num(c,t,"SELECT count(*) FROM p_ops_order WHERE id=$p0",id)>0)return ("reference_exists",409);
            if(!ActiveCustody(c,t,source)||Num(c,t,"SELECT count(*) FROM p_customer WHERE workspace='W1' AND id=$p0 AND active=1",customer)!=1||
               Num(c,t,"SELECT count(*) FROM p_inv_lot WHERE id=$p0",lot)!=1)return ("invalid_reference",409);
            if(UnreservedCases(c,t,lot,source)<a.cases)return ("insufficient_stock",409);
            Exec(c,t,"INSERT INTO p_ops_order VALUES($p0,'W1',$p1,$p2,$p3,$p4,$p5,$p6,'Reserved')",id,customer,lot,source,a.cases,start,end);
        }else if(a.kind=="cancel_order"){
            if(MultiInstalled(c,t)&&Num(c,t,"SELECT count(*) FROM p_multi_stop s JOIN p_multi_route r ON r.id=s.route WHERE s.order_id=$p0 AND r.stage<>'Cancelled'",id)>0)return ("cancel_plans_first",409);
            if(Num(c,t,"SELECT count(*) FROM p_ops_shipment s JOIN p_ops_plan p ON p.id=s.plan WHERE p.order_id=$p0",id)>0)return ("departure_history",409);
            if(Num(c,t,"SELECT count(*) FROM p_ops_plan WHERE order_id=$p0 AND status='Published'",id)>0)return ("cancel_plans_first",409);
            if(Exec(c,t,"UPDATE p_ops_order SET status='Cancelled' WHERE id=$p0 AND status='Reserved'",id)!=1)return ("invalid_reference",409);
        }else if(a.kind=="add_shift"){
            var driver=a.driver??"";
            if(start is null||end is null||string.CompareOrdinal(start,end)>=0||
               Num(c,t,"SELECT count(*) FROM p_ops_driver WHERE workspace='W1' AND id=$p0",driver)!=1)return ("invalid_input",400);
            if(Num(c,t,"SELECT count(*) FROM p_ops_shift WHERE id=$p0 OR (driver=$p1 AND start_utc<$p3 AND end_utc>$p2)",id,driver,start,end)>0)return ("shift_overlap",409);
            Exec(c,t,"INSERT INTO p_ops_shift VALUES($p0,'W1',$p1,$p2,$p3)",id,driver,start,end);
        }else if(a.kind=="publish"){
            var result=ValidateAndInsertPlan(c,t,a,id,start,end);
            if(result.status!=200)return result;
        }else if(a.kind=="cancel_plan"){
            if(Num(c,t,"SELECT count(*) FROM p_ops_shipment WHERE plan=$p0",id)>0)return ("departure_history",409);
            if(Exec(c,t,"UPDATE p_ops_plan SET status='Cancelled' WHERE id=$p0 AND status='Published'",id)!=1)return ("invalid_reference",409);
        }else return ("invalid_input",400);
        t.Commit();return ("committed",200);
    }

    // The ordinary manual publication and optimiser both use this transaction-scoped validator.
    static (string outcome,int status) ValidateAndInsertPlan(SqliteConnection c,SqliteTransaction t,PlanningAction a,string id,string? start,string? end)
    {
            if(a.cases<1||a.cases>1000000||start is null||end is null||string.CompareOrdinal(start,end)>=0||
               a.distanceKm<1||a.distanceKm>10000||a.litresPer100<1||a.litresPer100>200||a.priceCents<1||a.priceCents>100000)return ("invalid_input",400);
            if(Num(c,t,"SELECT count(*) FROM p_ops_plan WHERE id=$p0",id)>0||(MultiInstalled(c,t)&&Num(c,t,"SELECT count(*) FROM p_multi_route WHERE id=$p0",id)>0))return ("reference_exists",409);
            var order=a.order??"";var vehicle=a.vehicle??"";var driver=a.driver??"";var trailer=string.IsNullOrEmpty(a.trailer)?null:a.trailer;
            if(Num(c,t,"SELECT count(*) FROM p_ops_order WHERE id=$p0 AND status='Reserved' AND window_start<=$p1 AND window_end>=$p2",order,start,end)!=1)return ("order_window",409);
            var source=Scalar(c,t,"SELECT source FROM p_ops_order WHERE id=$p0",order);
            var lot=Scalar(c,t,"SELECT lot FROM p_ops_order WHERE id=$p0",order);
            if(!ActiveCustody(c,t,source)||Num(c,t,@"SELECT count(*) FROM p_ops_order o JOIN p_customer c ON c.workspace=o.workspace AND c.id=o.customer WHERE o.id=$p0 AND c.active=1",order)!=1)return ("invalid_reference",409);
            if(CasesAt(c,t,lot,source)<ReservedCases(c,t,lot,source))return ("insufficient_stock",409);
            var outstanding=Num(c,t,@"SELECT cases-allocated FROM p_ops_order_progress WHERE id=$p0",order);
            if(a.cases>outstanding)return ("exceeds_order",409);
            var facility=FacilityOf(c,t,source);
            if(!VehicleAvailable(c,t,vehicle,facility,"Truck"))return ("vehicle_unavailable",409);
            if(!DriverAvailable(c,t,driver,facility,end))return ("driver_unavailable",409);
            if(Num(c,t,"SELECT count(*) FROM p_ops_shift WHERE driver=$p0 AND start_utc<=$p1 AND end_utc>=$p2",driver,start,end)!=1)return ("outside_shift",409);
            // Only this explicitly modelled fictional combination is admitted. No real-road claim.
            if(trailer is not null&&(vehicle!="VEH-01"||trailer!="VEH-02"||!VehicleAvailable(c,t,trailer,facility,"Trailer")))return ("incompatible_trailer",409);
            var limit=CargoLimit(c,t,vehicle,trailer,lot);
            if(a.cases>limit)return ("cargo_capacity_exceeded",409);
            if(Num(c,t,@"SELECT count(*) FROM p_ops_effective_booking WHERE status='Published' AND closed_utc IS NULL
AND ((start_utc<$p1 AND end_utc>$p0) OR departed_utc IS NOT NULL)
AND (vehicle=$p2 OR trailer=$p2 OR driver=$p3 OR ($p4 IS NOT NULL AND (vehicle=$p4 OR trailer=$p4)))",
                start,end,vehicle,driver,(object?)trailer??DBNull.Value)>0)return ("resource_overlap",409);
            Exec(c,t,@"INSERT INTO p_ops_plan VALUES($p0,'W1',$p1,$p2,$p3,$p4,$p5,$p6,$p7,$p8,$p9,$p10,'Published')",
                id,order,a.cases,vehicle,driver,(object?)trailer??DBNull.Value,start,end,a.distanceKm,a.litresPer100,a.priceCents);
        return ("committed",200);
    }

    static int CargoLimit(SqliteConnection c,SqliteTransaction t,string vehicle,string? trailer,string lot)
    {
        var payload=Num(c,t,"SELECT payload_kg FROM p_vehicle WHERE workspace='W1' AND id=$p0",vehicle);
        if(trailer is not null)payload=Math.Min(payload,Num(c,t,"SELECT payload_kg FROM p_vehicle WHERE workspace='W1' AND id=$p0",trailer));
        var box=((vehicle is "VEH-01" or "VEH-05")||NationalTruck(vehicle)||ScaleTruck(vehicle))?(L:6000,W:2400,H:2400):vehicle=="VEH-04"?(L:4200,W:2100,H:2100):(L:0,W:0,H:0);
        if(trailer is not null)box=(L:6000,W:2400,H:2400);
        var grams=Num(c,t,"SELECT p.grams FROM p_inv_lot l JOIN p_inv_product p ON p.sku=l.sku WHERE l.id=$p0",lot);
        var l=Num(c,t,"SELECT p.length_mm FROM p_inv_lot l JOIN p_inv_product p ON p.sku=l.sku WHERE l.id=$p0",lot);
        var w=Num(c,t,"SELECT p.width_mm FROM p_inv_lot l JOIN p_inv_product p ON p.sku=l.sku WHERE l.id=$p0",lot);
        var h=Num(c,t,"SELECT p.height_mm FROM p_inv_lot l JOIN p_inv_product p ON p.sku=l.sku WHERE l.id=$p0",lot);
        return (int)Math.Min((long)payload*1000/grams,(long)Math.Max((box.L/l)*(box.W/w),(box.L/w)*(box.W/l))*(box.H/h));
    }
}
