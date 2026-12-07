using Microsoft.Data.Sqlite;

internal sealed record ConsolidationStop(int sequence,string order,string customer,int cases,string arrival);
internal sealed record ConsolidationLeg(string from,string to,int km,int minutes);
internal sealed record ConsolidatedRoute(int firstTrip,int secondTrip,string facility,string lot,string vehicle,string driver,string start,string end,ConsolidationStop[] stops,ConsolidationLeg[] legs,int cases,int distanceKm,long fuelCents,int separateKm,long separateFuelCents);
internal sealed record ConsolidationData(ConsolidatedRoute[] routes,bool bounded,string provenance,string publicationState);

internal sealed partial class RecoveryStore
{
    const string ConsolidationSource="Authored fictional directed leg matrix v1; not measured road geometry or truck suitability";
    // Each tuple is an explicitly authored depot -> local customer -> next customer -> depot
    // scenario. Each distance and duration is a separate fictional planning assumption.
    static readonly (int outKm,int outMinutes,int transferKm,int transferMinutes,int backKm,int backMinutes)[] ConsolidationLegs=[
        (40,80,120,140,150,180),(45,85,130,150,165,190),
        (50,90,140,160,180,200),(55,95,150,170,195,210),
        (60,100,160,180,210,220),(65,105,170,190,225,230),
        (70,110,180,200,240,240),(75,115,190,210,255,250)
    ];
    static ConsolidationLeg[]? ScenarioConsolidationLegs(string facility,string first,string second)
    {
        for(int i=0;i<ConsolidationLegs.Length;i++){
            if(facility!=NationalId("FAC",i+1)||first!=NationalId("CUS",i+1)||second!=NationalId("CUS",(i+1)%ConsolidationLegs.Length+1))continue;
            var a=ConsolidationLegs[i];
            return [new(facility,first,a.outKm,a.outMinutes),new(first,second,a.transferKm,a.transferMinutes),new(second,facility,a.backKm,a.backMinutes)];
        }
        return null;
    }
    // Independent read-side constraint validation. Candidates are not executable plans.
    // Check against the current authoritative DB and every retained single-trip booking.
    static bool ValidateConsolidatedRoute(SqliteConnection c,SqliteTransaction t,OptimiseRequest request,string horizonStart,string horizonEnd,PlanAlternative separate,ConsolidatedRoute route,Dictionary<string,OptimiseOrder> orders)
    {
        if(route.firstTrip<0||route.secondTrip<0||route.firstTrip>=separate.trips.Length||route.secondTrip>=separate.trips.Length||route.firstTrip==route.secondTrip)return false;
        var a=separate.trips[route.firstTrip];var b=separate.trips[route.secondTrip];
        if(a.order==b.order||!orders.TryGetValue(a.order,out var first)||!orders.TryGetValue(b.order,out var second))return false;
        if(first.source!=second.source||first.lot!=second.lot||first.customer==second.customer||route.lot!=first.lot||!ActiveCustody(c,t,first.source))return false;
        var facility=FacilityOf(c,t,first.source);
        if(route.facility!=facility||a.cases<=0||b.cases<=0||a.cases>first.cases||b.cases>second.cases||route.cases!=(long)a.cases+b.cases)return false;
        if(CasesAt(c,t,first.lot,first.source)<ReservedCases(c,t,first.lot,first.source))return false;
        foreach(var o in new[]{first,second})
            if(Num(c,t,"SELECT count(*) FROM p_customer WHERE workspace='W1' AND id=$p0 AND active=1",o.customer)!=1)return false;
        var legs=ScenarioConsolidationLegs(facility,first.customer,second.customer);
        if(legs is null||route.legs is null||!legs.SequenceEqual(route.legs)||route.stops is null||route.stops.Length!=2)return false;
        if(route.start!=a.start&&route.start!=b.start)return false;
        if(route.start!=Utc(route.start)||route.end!=Utc(route.end))return false;
        var arrival1=PlusMinutes(route.start,legs[0].minutes);var arrival2=PlusMinutes(arrival1,legs[1].minutes);var end=PlusMinutes(arrival2,legs[2].minutes);
        if(route.end!=end||!route.stops.SequenceEqual(new[]{new ConsolidationStop(1,a.order,first.customer,a.cases,arrival1),new ConsolidationStop(2,b.order,second.customer,b.cases,arrival2)}))return false;
        if(string.CompareOrdinal(route.start,horizonStart)<0||string.CompareOrdinal(end,horizonEnd)>0)return false;
        // Keep the existing conservative full-trip order-window rule for both loads.
        foreach(var o in new[]{first,second})
            if(string.CompareOrdinal(route.start,o.start)<0||string.CompareOrdinal(end,o.end)>0)return false;
        if(!((route.vehicle==a.vehicle&&route.driver==a.driver)||(route.vehicle==b.vehicle&&route.driver==b.driver)))return false;
        if(!VehicleAvailable(c,t,route.vehicle,facility,"Truck")||!DriverAvailable(c,t,route.driver,facility,end)||route.cases>CargoLimit(c,t,route.vehicle,null,first.lot))return false;
        if(Num(c,t,"SELECT count(*) FROM p_ops_shift WHERE driver=$p0 AND start_utc<=$p1 AND end_utc>=$p2",route.driver,route.start,end)!=1)return false;
        if(Num(c,t,@"SELECT count(*) FROM p_ops_effective_booking WHERE status='Published' AND closed_utc IS NULL
AND ((start_utc<$p1 AND end_utc>$p0) OR departed_utc IS NOT NULL)
AND (vehicle=$p2 OR trailer=$p2 OR driver=$p3)",route.start,end,route.vehicle,route.driver)>0)return false;
        for(int i=0;i<separate.trips.Length;i++){
            if(i==route.firstTrip||i==route.secondTrip)continue;
            var r=separate.trips[i];
            if((r.vehicle==route.vehicle||r.driver==route.driver)&&string.CompareOrdinal(r.start,end)<0&&string.CompareOrdinal(r.end,route.start)>0)return false;
        }
        var km=legs.Sum(l=>l.km);
        var cost=((long)km*request.litresPer100*10*request.priceCents+500)/1000;
        return route.distanceKm==km&&route.fuelCents==cost&&route.separateKm==a.distanceKm+b.distanceKm&&route.separateFuelCents==a.fuelCostCents+b.fuelCostCents&&km<route.separateKm&&cost<route.separateFuelCents;
    }

    static ConsolidationData BuildConsolidation(SqliteConnection c,SqliteTransaction t,OptimiseRequest request,string start,string end,PlanAlternative separate)
    {
        var result=new List<ConsolidatedRoute>();
        var orders=OptimiseOrders(c,t).ToDictionary(o=>o.id,StringComparer.Ordinal);
        int probes=0;bool bounded=false;
        // Each offer independently replaces exactly two trips of the same improved preview.
        // Offers are mutually exclusive alternatives, not a combined publishable schedule.
        for(int i=0;i<separate.trips.Length&&!bounded;i++){
            var a=separate.trips[i];var first=orders[a.order];
            var facility=FacilityOf(c,t,first.source);
            for(int j=0;j<separate.trips.Length;j++){
                if(++probes>90000||result.Count>=12){bounded=true;break;}
                var b=separate.trips[j];var second=orders[b.order];
                if(i==j||a.order==b.order||first.source!=second.source||first.lot!=second.lot||first.customer==second.customer)continue;
                var legs=ScenarioConsolidationLegs(facility,first.customer,second.customer);
                if(legs is null)continue;
                foreach(var seed in new[]{a,b}){
                    var firstArrival=PlusMinutes(seed.start,legs[0].minutes);
                    var secondArrival=PlusMinutes(firstArrival,legs[1].minutes);
                    var finish=PlusMinutes(secondArrival,legs[2].minutes);
                    var km=legs.Sum(l=>l.km);
                    var candidate=new ConsolidatedRoute(i,j,facility,first.lot,seed.vehicle,seed.driver,seed.start,finish,
                        [new(1,a.order,first.customer,a.cases,firstArrival),new(2,b.order,second.customer,b.cases,secondArrival)],legs,
                        a.cases+b.cases,km,((long)km*request.litresPer100*10*request.priceCents+500)/1000,a.distanceKm+b.distanceKm,a.fuelCostCents+b.fuelCostCents);
                    if(!ValidateConsolidatedRoute(c,t,request,start,end,separate,candidate,orders))continue;
                    result.Add(candidate);break;
                }
            }
        }
        return new(result.ToArray(),bounded||separate.bounded,ConsolidationSource,"Select one fictional alternative for independent publication; other preview trips remain unpublished");
    }

    // Internal regression entry point recomputes the current authoritative comparison.
    internal bool CheckConsolidation(OptimiseRequest request,ConsolidatedRoute route)
    {
        var start=Utc(request.start);var end=Utc(request.end);
        if(start is null||end is null||string.CompareOrdinal(start,end)>=0||request.litresPer100<1||request.litresPer100>200||request.priceCents<1||request.priceCents>100000)return false;
        using var c=Open();using var t=c.BeginTransaction(deferred:true);
        var separate=BuildAlternative(c,t,request,start,end,true);
        return ValidateConsolidatedRoute(c,t,request,start,end,separate,route,OptimiseOrders(c,t).ToDictionary(o=>o.id,StringComparer.Ordinal));
    }
}
