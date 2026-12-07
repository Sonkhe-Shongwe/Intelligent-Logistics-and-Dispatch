using Microsoft.Data.Sqlite;
using System.Globalization;
using System.Text.Json;

internal sealed record GeoNode(string id,string name,string kind,string province,bool active,double? latitude,double? longitude,string coordinateSource);
internal sealed record FictionalLane(string facility,string customer,int roundTripKm,int minutes,string provenance);
internal sealed record RouteDemand(string order,string facility,string customer,string lot,int cases,int? roundTripKm,int? minutes,string state,string provenance);
internal sealed record GeographyData(GeoNode[] nodes,FictionalLane[] lanes,string providerState,string roadState,RouteDemand[] demand);
internal sealed record OptimiseRequest(string? start,string? end,int litresPer100,int priceCents,string? fingerprint,string? strategy);
internal sealed record OptimisedTrip(string order,string vehicle,string driver,int cases,string start,string end,int distanceKm,long fuelMillilitres,long fuelCostCents);
internal sealed record UnservedOrder(string order,int cases,string reason);
internal sealed record PlanAlternative(string strategy,OptimisedTrip[] trips,UnservedOrder[] unserved,int servedCases,int unservedCases,int kilometres,long fuelCostCents,bool bounded);
internal sealed record OptimiseResult(string fingerprint,PlanAlternative baseline,PlanAlternative optimised,string provenance,double baselineMilliseconds,double optimisedMilliseconds,ConsolidationData? consolidation=null);
internal sealed record OptimiseOrder(string id,string customer,string lot,string source,string start,string end,int cases);
internal sealed record OptimiseShift(string driver,string facility,string start,string end,string expiry);
internal sealed record BusyInterval(string vehicle,string driver,string? trailer,string start,string end,bool openShipment);

internal sealed partial class RecoveryStore
{
    // Explicit work limits, applied independently to each strategy.
    const int OptimiseOrderLimit=150,OptimiseProbeLimit=100000,OptimiseTripLimit=300;
    const string LaneSource="Fictional lane matrix v1; round-trip scenario distance; not a road route";
    // Explicit invented scenario assumptions, not geographical measurements.
    static readonly FictionalLane[] ScenarioLanes=[
        new("FAC-01","CUS-01",80,140,LaneSource),
        new("FAC-01","CUS-02",560,620,LaneSource),
        new("FAC-03","CUS-01",1200,1260,LaneSource),
        new("FAC-03","CUS-02",1000,1060,LaneSource)
    ];

    internal GeographyData ReadGeography()
    {
        using var c=Open();using var t=c.BeginTransaction(deferred:true);
        var nodes=new List<GeoNode>();
        foreach(var (sql,kind) in new[]{("SELECT id,name,province,active,latitude,longitude FROM p_facility WHERE workspace='W1' ORDER BY id","Facility"),("SELECT id,name,province,active,NULL,NULL FROM p_customer WHERE workspace='W1' ORDER BY id","Customer")}){
            using var cmd=Command(c,t,sql);using var row=cmd.ExecuteReader();
            while(row.Read()){
                var id=row.GetString(0);var province=row.GetString(2);var active=row.GetInt64(3)==1;
                double? lat=row.IsDBNull(4)?null:row.GetDouble(4),lon=row.IsDBNull(5)?null:row.GetDouble(5);
                var source="Unknown";
                if(lat.HasValue&&lon.HasValue&&double.IsFinite(lat.Value)&&double.IsFinite(lon.Value)&&lat.Value is >= -90 and <= 90&&lon.Value is >= -180 and <= 180)source="Fictional directory coordinate";
                else{
                    lat=null;lon=null;
                    if(FictionalCoordinates.TryGetValue((kind,id,province),out var point)){
                        lat=point.lat;lon=point.lon;source="Authored fictional scenario coordinate v1";
                    }
                }
                nodes.Add(new(id,row.GetString(1),kind,province,active,lat,lon,source));
            }
        }
        var lanes=ActiveLanes(c,t);
        // Same reserved, unallocated order grain and lane catalogue as the optimiser.
        // Presence of a scenario estimate is not resource, window or road feasibility.
        var demand=new List<RouteDemand>();
        foreach(var o in OptimiseOrders(c,t)){
            var facility=FacilityOf(c,t,o.source);
            var activeSource=ActiveCustody(c,t,o.source);
            var activeCustomer=nodes.Any(n=>n.kind=="Customer"&&n.id==o.customer&&n.active);
            var lane=lanes.SingleOrDefault(l=>l.facility==facility&&l.customer==o.customer);
            var state=!activeSource?"Inactive source":!activeCustomer?"Inactive customer":lane is null?"Estimate unavailable":"Scenario estimate available";
            var usable=activeSource&&activeCustomer&&lane is not null;
            demand.Add(new(o.id,facility,o.customer,o.lot,o.cases,usable?lane!.roundTripKm:null,usable?lane!.minutes:null,state,usable?lane!.provenance:"No eligible scenario estimate"));
        }
        t.Commit();
        return new(nodes.ToArray(),lanes,"Local coordinate view; external basemap not enabled","Road routing unavailable; scenario estimates only. No verified road geometry or truck suitability.",demand.ToArray());
    }

    static string Later(string a,string b)=>string.CompareOrdinal(a,b)>=0?a:b;
    static string Earlier(string a,string b)=>string.CompareOrdinal(a,b)<=0?a:b;
    static string PlusMinutes(string value,int minutes)=>DateTimeOffset.Parse(value,CultureInfo.InvariantCulture).UtcDateTime.AddMinutes(minutes).ToString("yyyy-MM-dd'T'HH:mm:ss.fff'Z'",CultureInfo.InvariantCulture);

    static List<OptimiseOrder> OptimiseOrders(SqliteConnection c,SqliteTransaction t)
    {
        var orders=new List<OptimiseOrder>();
        using var cmd=Command(c,t,@"SELECT id,customer,lot,source,window_start,window_end,cases-allocated
FROM p_ops_order_progress WHERE status='Reserved' AND cases>allocated ORDER BY id");
        using var row=cmd.ExecuteReader();
        while(row.Read())orders.Add(new(row.GetString(0),row.GetString(1),row.GetString(2),row.GetString(3),row.GetString(4),row.GetString(5),row.GetInt32(6)));
        return orders;
    }

    static PlanAlternative BuildAlternative(SqliteConnection c,SqliteTransaction t,OptimiseRequest a,string horizonStart,string horizonEnd,bool greedy)
    {
        var orders=OptimiseOrders(c,t);var lanes=ActiveLanes(c,t);
        var shifts=new List<OptimiseShift>();var busy=new List<BusyInterval>();var trucks=new List<(string id,string facility)>();
        // Screen the static eligibility predicates once within the same planning snapshot.
        // The candidate's end-date credential and booking checks still apply below.
        using(var cmd=Command(c,t,@"SELECT s.driver,d.facility,s.start_utc,s.end_utc,d.expiry
FROM p_ops_shift s JOIN p_ops_driver d ON d.workspace=s.workspace AND d.id=s.driver
JOIN p_employee e ON e.workspace=d.workspace AND e.id=d.id
JOIN p_facility f ON f.workspace=d.workspace AND f.id=d.facility
WHERE s.workspace='W1' AND s.start_utc<$p1 AND s.end_utc>$p0
AND d.on_duty=1 AND e.active=1 AND f.active=1
AND d.credential='Fictional heavy vehicle' AND d.expiry>=date('now')
ORDER BY s.driver,s.start_utc",horizonStart,horizonEnd))
        using(var row=cmd.ExecuteReader())while(row.Read())shifts.Add(new(row.GetString(0),row.GetString(1),row.GetString(2),row.GetString(3),row.GetString(4)));
        using(var cmd=Command(c,t,@"SELECT vehicle,driver,trailer,start_utc,end_utc,CASE WHEN departed_utc IS NOT NULL AND closed_utc IS NULL THEN 1 ELSE 0 END
FROM p_ops_effective_booking WHERE status='Published' AND closed_utc IS NULL ORDER BY start_utc,id"))
        using(var row=cmd.ExecuteReader())while(row.Read())busy.Add(new(row.GetString(0),row.GetString(1),row.IsDBNull(2)?null:row.GetString(2),row.GetString(3),row.GetString(4),row.GetInt64(5)==1));
        using(var cmd=Command(c,t,@"SELECT v.id,o.facility FROM p_ops_vehicle o
JOIN p_vehicle v ON v.workspace=o.workspace AND v.id=o.id
JOIN p_facility f ON f.workspace=o.workspace AND f.id=o.facility
WHERE o.workspace='W1' AND v.category='Truck' AND o.availability='Available' AND v.active=1 AND f.active=1 ORDER BY v.id"))
        using(var row=cmd.ExecuteReader())while(row.Read())trucks.Add((row.GetString(0),row.GetString(1)));
        var depotTrucks=trucks.ToLookup(x=>x.facility,x=>x.id,StringComparer.Ordinal);
        var depotShifts=shifts.ToLookup(x=>x.facility,StringComparer.Ordinal);
        var cargoLimits=new Dictionary<(string vehicle,string lot),int>();
        var ordered=greedy?orders.OrderBy(o=>o.end,StringComparer.Ordinal).ThenByDescending(o=>o.cases).ThenBy(o=>o.id,StringComparer.Ordinal):orders.OrderBy(o=>o.id,StringComparer.Ordinal);
        var trips=new List<OptimisedTrip>();var unserved=new List<UnservedOrder>();
        int checks=0,seen=0;bool bounded=false;
        foreach(var o in ordered){
            if(++seen>OptimiseOrderLimit||checks>=OptimiseProbeLimit||trips.Count>=OptimiseTripLimit){bounded=true;unserved.Add(new(o.id,o.cases,"Scenario search limit reached"));continue;}
            var earliest=Later(horizonStart,o.start);var latest=Earlier(horizonEnd,o.end);
            if(string.CompareOrdinal(earliest,latest)>=0){unserved.Add(new(o.id,o.cases,"Outside selected planning horizon"));continue;}
            if(!ActiveCustody(c,t,o.source)){unserved.Add(new(o.id,o.cases,"Inactive source"));continue;}
            if(Num(c,t,"SELECT count(*) FROM p_customer WHERE workspace='W1' AND id=$p0 AND active=1",o.customer)!=1){unserved.Add(new(o.id,o.cases,"Inactive customer"));continue;}
            var facility=FacilityOf(c,t,o.source);
            var lane=lanes.SingleOrDefault(l=>l.facility==facility&&l.customer==o.customer);
            if(lane is null){unserved.Add(new(o.id,o.cases,"No fictional lane estimate"));continue;}
            if(CasesAt(c,t,o.lot,o.source)<ReservedCases(c,t,o.lot,o.source)){unserved.Add(new(o.id,o.cases,"Reserved stock unavailable"));continue;}
            var remaining=o.cases;
            while(remaining>0){
            if(checks>=OptimiseProbeLimit||trips.Count>=OptimiseTripLimit){bounded=true;unserved.Add(new(o.id,remaining,"Scenario search limit reached"));break;}
            var candidates=new List<OptimisedTrip>();
            bool stopSearch=false;
            foreach(var vehicle in depotTrucks[facility]){
                if(checks>=OptimiseProbeLimit||stopSearch)break;
                var key=(vehicle,o.lot);
                if(!cargoLimits.TryGetValue(key,out var limit)){
                    limit=CargoLimit(c,t,vehicle,null,o.lot);cargoLimits.Add(key,limit);
                }
                var quantity=Math.Min(remaining,limit);
                if(quantity<1)continue;
                foreach(var shift in depotShifts[facility]){
                    if(checks>=OptimiseProbeLimit||stopSearch)break;
                    var first=Later(earliest,shift.start);var last=Earlier(latest,shift.end);
                    if(string.CompareOrdinal(first,last)>=0||string.CompareOrdinal(PlusMinutes(first,lane.minutes),last)>0)continue;
                    var overlaps=busy.Where(b=>b.vehicle==vehicle||b.trailer==vehicle||b.driver==shift.driver).ToArray();
                    if(overlaps.Any(b=>b.openShipment))continue;
                    // Earliest feasible time occurs at the interval start or an existing booking's end.
                    var starts=overlaps.Select(b=>Later(first,b.end)).Append(first).Distinct().OrderBy(x=>x,StringComparer.Ordinal);
                    foreach(var candidateStart in starts){
                        if(checks>=OptimiseProbeLimit)break;
                        checks++;
                        if(string.CompareOrdinal(candidateStart,last)>=0)continue;
                        var candidateEnd=PlusMinutes(candidateStart,lane.minutes);
                        if(string.CompareOrdinal(candidateEnd,last)>0||string.CompareOrdinal(shift.expiry,candidateEnd[..10])<0)continue;
                        if(overlaps.Any(b=>string.CompareOrdinal(b.start,candidateEnd)<0&&string.CompareOrdinal(b.end,candidateStart)>0))continue;
                        var ml=(long)lane.roundTripKm*a.litresPer100*10;
                        candidates.Add(new(o.id,vehicle,shift.driver,quantity,candidateStart,candidateEnd,lane.roundTripKm,ml,(ml*a.priceCents+500)/1000));
                        // Sorted vehicle/driver/shift traversal preserves baseline tie-breaks.
                        // Full cargo at the earliest possible time cannot be outranked by later candidates.
                        stopSearch=!greedy||(quantity==remaining&&candidateStart==earliest);
                        break;
                    }
                }
            }
            if(checks>=OptimiseProbeLimit)bounded=true;
            var ranked=greedy?candidates.OrderByDescending(x=>x.cases).ThenBy(x=>x.end,StringComparer.Ordinal).ThenBy(x=>x.vehicle,StringComparer.Ordinal).ThenBy(x=>x.driver,StringComparer.Ordinal):candidates.OrderBy(x=>x.vehicle,StringComparer.Ordinal).ThenBy(x=>x.driver,StringComparer.Ordinal).ThenBy(x=>x.start,StringComparer.Ordinal);
            var best=ranked.FirstOrDefault();
            if(best is null){unserved.Add(new(o.id,remaining,bounded?"Search limit reached":"No eligible truck, driver and shift combination for remaining scenario load"));break;}
            trips.Add(best);busy.Add(new(best.vehicle,best.driver,null,best.start,best.end,false));
            remaining-=best.cases;
            // Baseline remains one trip per order; the improved strategy may allocate
            // multiple independently feasible depot-return trips, never a multi-stop route.
            if(!greedy&&remaining>0){unserved.Add(new(o.id,remaining,"Baseline one-trip-per-order remainder"));break;}
            }
        }
        return new(greedy?"Earliest deadline / feasible split loads":"Reference-order first feasible",
            trips.ToArray(),unserved.ToArray(),trips.Sum(x=>x.cases),unserved.Sum(x=>x.cases),trips.Sum(x=>x.distanceKm),trips.Sum(x=>x.fuelCostCents),bounded);
    }

    static string OptimiseFingerprint(string start,string end,OptimiseRequest a,PlanAlternative baseline,PlanAlternative optimised,string provenance)
        =>Hash(JsonSerializer.Serialize(new{start,end,a.litresPer100,a.priceCents,baseline,optimised,LaneSource,provenance}));

    internal (OptimiseResult? result,string outcome,int status) Optimise(OptimiseRequest a,bool publish)
    {
        var start=Utc(a.start);var end=Utc(a.end);
        if(start is null||end is null||string.CompareOrdinal(start,end)>=0||a.litresPer100<1||a.litresPer100>200||a.priceCents<1||a.priceCents>100000)
            return (null,"invalid_input",400);
        if((DateTimeOffset.Parse(end,CultureInfo.InvariantCulture)-DateTimeOffset.Parse(start,CultureInfo.InvariantCulture)).TotalDays>31)
            return (null,"horizon_too_long",400);
        using var c=Open();using var t=c.BeginTransaction(deferred:!publish);
        var timer=System.Diagnostics.Stopwatch.StartNew();
        var baseline=BuildAlternative(c,t,a,start,end,false);
        var baselineMs=timer.Elapsed.TotalMilliseconds;timer.Restart();
        var optimised=BuildAlternative(c,t,a,start,end,true);
        var optimisedMs=timer.Elapsed.TotalMilliseconds;
        var provenance=NationalInstalled(c,t)?LaneSource+"; "+NationalLaneSource:LaneSource;
        var fingerprint=OptimiseFingerprint(start,end,a,baseline,optimised,provenance);
        // Advisory alternatives do not change the authorised single-trip publication fingerprint.
        var consolidation=publish?null:BuildConsolidation(c,t,a,start,end,optimised);
        var result=new OptimiseResult(fingerprint,baseline,optimised,provenance,baselineMs,optimisedMs,consolidation);
        if(publish){
            if(a.fingerprint!=fingerprint)return (result,"candidate_changed",409);
            var chosen=a.strategy=="baseline"?baseline:a.strategy=="optimised"?optimised:null;
            if(chosen is null||chosen.trips.Length==0)return (result,"no_candidate",409);
            // Independent validation against current state; whole batch rolls back on any failure.
            foreach(var trip in chosen.trips){
                var id=Guid.NewGuid().ToString("D");
                var action=new PlanningAction("publish",id,null,null,null,trip.cases,trip.order,trip.vehicle,trip.driver,null,trip.start,trip.end,trip.distanceKm,a.litresPer100,a.priceCents);
                var verified=ValidateAndInsertPlan(c,t,action,id,trip.start,trip.end);
                if(verified.status!=200)return (result,verified.outcome,verified.status);
            }
        }
        t.Commit();return (result,publish?"committed":"preview",200);
    }
}
