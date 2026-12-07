using Microsoft.Data.Sqlite;

internal sealed record BiOrder(string id,string facility,string customer,string lot,int requested,int delivered,int allocated,int reserved,string windowEnd,bool due,string status);
internal sealed record BiTrip(string id,string order,string facility,string lot,string originalVehicle,string effectiveVehicle,string status,int plannedKm,long plannedFuelMl,long plannedFuelCents,int delivered,long? distanceMetres,long? fuelMl,long? fuelCents,bool closed,bool departed);
internal sealed record BiStock(string facility,string location,string lot,long cases,long reserved,string custody);
internal sealed record BiFleet(string id,string facility,string status,bool active,bool booked);
internal sealed record BiData(string cutoff,int tick,BiOrder[] orders,BiTrip[] trips,BiStock[] stock,BiFleet[] fleet,int openBreakdowns,int openIncidents,CostVersion[] costVersions,BiRecovery[] recovery,MultiRouteRow[]? multiRoutes=null);

internal sealed partial class RecoveryStore
{
    // A single consistent read; no join fan-out across shipments, orders or inventory movements.
    internal BiData ReadAnalytics()
    {
        using var c=Open();using var t=c.BeginTransaction(deferred:true);
        var cutoff=DateTimeOffset.UtcNow.ToString("yyyy-MM-dd'T'HH:mm:ss.fff'Z'",System.Globalization.CultureInfo.InvariantCulture);
        var orders=new List<BiOrder>();var trips=new List<BiTrip>();var stock=new List<BiStock>();var fleet=new List<BiFleet>();
        using(var cmd=Command(c,t,@"SELECT o.id,l.facility,o.customer,o.lot,o.cases,o.delivered,o.allocated,o.reserved,o.window_end,
CASE WHEN o.status='Cancelled' THEN 'Cancelled' WHEN o.delivered=o.cases THEN 'Delivered' ELSE 'Open' END
FROM p_ops_order_progress o JOIN p_inv_location l ON l.id=o.source WHERE o.workspace='W1' ORDER BY o.id"))
        using(var r=cmd.ExecuteReader())while(r.Read())orders.Add(new(r.GetString(0),r.GetString(1),r.GetString(2),r.GetString(3),r.GetInt32(4),r.GetInt32(5),r.GetInt32(6),r.GetInt32(7),r.GetString(8),string.CompareOrdinal(r.GetString(8),cutoff)<=0,r.GetString(9)));
        using(var cmd=Command(c,t,@"SELECT p.id,p.order_id,l.facility,o.lot,p.vehicle,e.vehicle,p.execution_status,p.distance_km,p.litres_per_100,p.price_cents,
COALESCE(p.delivered,0),m.distance_metres,m.fuel_ml,m.fuel_cost_cents,p.closed_utc,p.departed_utc
FROM p_ops_plan_progress p JOIN p_ops_order o ON o.id=p.order_id JOIN p_inv_location l ON l.id=o.source
JOIN p_ops_effective_booking e ON e.id=p.id LEFT JOIN p_sim_telemetry m ON m.plan=p.id WHERE p.workspace='W1' ORDER BY p.id"))
        using(var r=cmd.ExecuteReader())while(r.Read()){
            var ml=(long)r.GetInt32(7)*r.GetInt32(8)*10;
            trips.Add(new(r.GetString(0),r.GetString(1),r.GetString(2),r.GetString(3),r.GetString(4),r.GetString(5),r.GetString(6),r.GetInt32(7),ml,(ml*r.GetInt32(9)+500)/1000,r.GetInt32(10),r.IsDBNull(11)?null:r.GetInt64(11),r.IsDBNull(12)?null:r.GetInt64(12),r.IsDBNull(13)?null:r.GetInt64(13),!r.IsDBNull(14),!r.IsDBNull(15)));
        }
        using(var cmd=Command(c,t,@"SELECT l.facility,l.id,b.lot,b.cases,COALESCE((SELECT SUM(o.reserved) FROM p_ops_order_progress o WHERE o.lot=b.lot AND o.source=b.location),0)
FROM p_inv_balance b JOIN p_inv_location l ON l.id=b.location WHERE l.workspace='W1' AND b.cases<>0 ORDER BY l.id,b.lot"))
        using(var r=cmd.ExecuteReader())while(r.Read()){
            var id=r.GetString(1);
            var custody=id==TransitLocation?"Transit":id==DeliveredLocation?"Customer":"Site";
            stock.Add(new(custody=="Site"?r.GetString(0):"",id,r.GetString(2),r.GetInt64(3),r.GetInt64(4),custody));
        }
        using(var cmd=Command(c,t,@"SELECT o.id,o.facility,o.availability,v.active,
EXISTS(SELECT 1 FROM p_ops_effective_booking e WHERE e.status='Published' AND e.closed_utc IS NULL AND (e.vehicle=o.id OR e.trailer=o.id))
FROM p_ops_vehicle o JOIN p_vehicle v ON v.workspace=o.workspace AND v.id=o.id WHERE o.workspace='W1' AND v.category='Truck' ORDER BY o.id"))
        using(var r=cmd.ExecuteReader())while(r.Read())fleet.Add(new(r.GetString(0),r.GetString(1),r.GetString(2),r.GetInt64(3)==1,r.GetInt64(4)==1));
        var tick=SimTick(c,t);
        var result=new BiData(cutoff,tick,orders.ToArray(),trips.ToArray(),stock.ToArray(),fleet.ToArray(),
            Num(c,t,"SELECT count(*) FROM p_sim_breakdown WHERE resumed_tick IS NULL AND handover_tick IS NULL")+(MultiInstalled(c,t)?Num(c,t,"SELECT count(*) FROM p_multi_breakdown WHERE resumed_tick IS NULL AND handover_tick IS NULL"):0),
            Num(c,t,"SELECT count(*) FROM p_sim_journey WHERE paused_tick IS NOT NULL")+(MultiInstalled(c,t)?Num(c,t,"SELECT count(*) FROM p_multi_delay"):0),ReadCostVersions(c,t),ReadRecoveryMetrics(c,t,tick),ReadMultiRoutes(c,t));
        t.Commit();return result;
    }
}
