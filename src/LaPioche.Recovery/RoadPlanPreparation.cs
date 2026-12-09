// D259: adopted fictional catalogue; isolated preparation only. No live provider,
// application endpoint, database migration, persistence or road admission.
using System.Security.Cryptography;
using System.Text;

internal sealed record RoadProfileSpec(string Id,int PayloadKg,int TareKg,int GrossKg,int HeightMm,int WidthMm,int LengthMm,int AxleCount,int MaxAxleKg,int Axle1Kg,int Axle2Kg,int Axle3Kg,int BoxLengthMm,int BoxWidthMm,int BoxHeightMm);
internal sealed record RoadFleetMapping(string Workspace,string Id,string Category,int PayloadKg,string? Profile);
internal sealed record RoadServiceMapping(string Workspace,string Kind,string Id,string Province,string ServiceId,DirectedPoint? DisplayPoint);
internal static class RoadCatalogue
{
    static readonly RoadProfileSpec[] profiles=[
        new("FIC-RIGID-16-V1",16000,10000,26000,4000,2500,9000,3,9000,8000,9000,9000,6000,2400,2400),
        new("FIC-RIGID-08-V1",8000,6000,14000,3500,2300,6500,2,8000,6000,8000,0,4200,2100,2100),
        new("FIC-VAN-12-V1",1200,2300,3500,2600,2100,5500,2,2000,1500,2000,0,0,0,0),
    ];
    static readonly RoadFleetMapping[] fixedFleet=[
        new("W1","VEH-01","Truck",16000,"FIC-RIGID-16-V1"),
        new("W1","VEH-02","Trailer",28000,null),
        new("W1","VEH-03","Commercial van",1200,"FIC-VAN-12-V1"),
        new("W1","VEH-04","Truck",8000,"FIC-RIGID-08-V1"),
        new("W1","VEH-05","Truck",16000,"FIC-RIGID-16-V1"),
        new("W2","VEH-01","Truck",9000,null),
    ];
    static readonly RoadFleetMapping[] fleet=fixedFleet.Concat(Enumerable.Range(1,16).Select(i=>new RoadFleetMapping("W1",FormattableString.Invariant($"NAT-TRK-{i:D3}"),"Truck",16000,"FIC-RIGID-16-V1"))).Concat(Enumerable.Range(1,130).Select(i=>new RoadFleetMapping("W1",FormattableString.Invariant($"SCL-TRK-{i:D3}"),"Truck",16000,"FIC-RIGID-16-V1"))).ToArray();
    static readonly RoadServiceMapping[] sites=[
        new("W1","Facility","FAC-01","Gauteng","W1:Facility:FAC-01:SERVICE-01",new DirectedPoint(28d,-26.1d)),
        new("W1","Facility","FAC-02","Mpumalanga","W1:Facility:FAC-02:SERVICE-01",null),
        new("W1","Facility","FAC-03","KwaZulu-Natal","W1:Facility:FAC-03:SERVICE-01",new DirectedPoint(30.94d,-29.87d)),
        new("W1","Customer","CUS-01","Gauteng","W1:Customer:CUS-01:SERVICE-01",new DirectedPoint(28.12d,-25.78d)),
        new("W1","Customer","CUS-02","Mpumalanga","W1:Customer:CUS-02:SERVICE-01",new DirectedPoint(30.91d,-25.48d)),
        new("W1","Customer","CUS-03","KwaZulu-Natal","W1:Customer:CUS-03:SERVICE-01",null),
        new("W2","Facility","FAC-01","Limpopo","W2:Facility:FAC-01:SERVICE-01",null),
        new("W2","Customer","CUS-01","Limpopo","W2:Customer:CUS-01:SERVICE-01",null),
        new("W1","Facility","NAT-FAC-001","Eastern Cape","W1:Facility:NAT-FAC-001:SERVICE-01",new DirectedPoint(25.55d,-33.85d)),
        new("W1","Customer","NAT-CUS-001","Eastern Cape","W1:Customer:NAT-CUS-001:SERVICE-01",new DirectedPoint(25.66d,-33.93d)),
        new("W1","Facility","NAT-FAC-002","Free State","W1:Facility:NAT-FAC-002:SERVICE-01",new DirectedPoint(26.18d,-29.09d)),
        new("W1","Customer","NAT-CUS-002","Free State","W1:Customer:NAT-CUS-002:SERVICE-01",new DirectedPoint(26.27d,-29.2d)),
        new("W1","Facility","NAT-FAC-003","KwaZulu-Natal","W1:Facility:NAT-FAC-003:SERVICE-01",new DirectedPoint(30.34d,-29.58d)),
        new("W1","Customer","NAT-CUS-003","KwaZulu-Natal","W1:Customer:NAT-CUS-003:SERVICE-01",new DirectedPoint(30.51d,-29.72d)),
        new("W1","Facility","NAT-FAC-004","Limpopo","W1:Facility:NAT-FAC-004:SERVICE-01",new DirectedPoint(29.42d,-23.89d)),
        new("W1","Customer","NAT-CUS-004","Limpopo","W1:Customer:NAT-CUS-004:SERVICE-01",new DirectedPoint(29.52d,-24.01d)),
        new("W1","Facility","NAT-FAC-005","Mpumalanga","W1:Facility:NAT-FAC-005:SERVICE-01",new DirectedPoint(30.95d,-25.41d)),
        new("W1","Customer","NAT-CUS-005","Mpumalanga","W1:Customer:NAT-CUS-005:SERVICE-01",new DirectedPoint(31.05d,-25.53d)),
        new("W1","Facility","NAT-FAC-006","North West","W1:Facility:NAT-FAC-006:SERVICE-01",new DirectedPoint(27.18d,-25.66d)),
        new("W1","Customer","NAT-CUS-006","North West","W1:Customer:NAT-CUS-006:SERVICE-01",new DirectedPoint(27.32d,-25.79d)),
        new("W1","Facility","NAT-FAC-007","Northern Cape","W1:Facility:NAT-FAC-007:SERVICE-01",new DirectedPoint(24.7d,-28.69d)),
        new("W1","Customer","NAT-CUS-007","Northern Cape","W1:Customer:NAT-CUS-007:SERVICE-01",new DirectedPoint(24.83d,-28.83d)),
        new("W1","Facility","NAT-FAC-008","Western Cape","W1:Facility:NAT-FAC-008:SERVICE-01",new DirectedPoint(18.55d,-33.87d)),
        new("W1","Customer","NAT-CUS-008","Western Cape","W1:Customer:NAT-CUS-008:SERVICE-01",new DirectedPoint(18.69d,-33.99d)),
    ];
    internal static RoadFleetMapping[] Fleet()=>fleet.ToArray();
    internal static RoadServiceMapping[] Sites()=>sites.ToArray();
    internal static RoadProfileSpec[] Profiles()=>profiles.ToArray();
    // Actual runtime state must be supplied by the future authoritative adapter.
    // Seed availability and display coordinates are never admission evidence.
    internal static RoadProfileSpec? ResolveSolo(string workspace,string vehicle,string category,int payloadKg,bool active,string availability,string? trailer,bool? hazmat)
    {
        if(workspace!="W1"||category!="Truck"||!active||availability!="Available"||trailer is not null||hazmat is null)return null;
        var map=fleet.SingleOrDefault(x=>x.Workspace==workspace&&x.Id==vehicle);
        return map is not null&&map.Category==category&&map.PayloadKg==payloadKg?profiles.SingleOrDefault(x=>x.Id==map.Profile):null;
    }
    internal static RoadServiceMapping? FindService(string workspace,string kind,string id,string province,bool active)
        =>workspace=="W1"&&active?sites.SingleOrDefault(x=>x.Workspace==workspace&&x.Kind==kind&&x.Id==id&&x.Province==province):null;
}

internal sealed record RoadIntent(string Id,string Profile,string Graph,string Objective,bool Hazmat,string[] Stops,string[] Approaches);
internal sealed record RoadLegInput(long Millimetres,long DurationTenths,DirectedPoint[] Points,long[] CumulativeMm);
internal sealed record RoadTourInput(RoadIntent Intent,string RequestDigest,long CapturedMs,RoadLegInput[] Legs,string Provenance);
internal sealed record RoadTourCost(long Millimetres,long DurationTenths,long ScheduledMinutes,long FuelMl,long FuelCents);
internal sealed record RoadBooking(string Mode,string Vehicle,string Driver,string? Trailer,long StartMs,long EndMs,bool OpenShipment);
internal sealed record RoadPlanInput(string Id,long Revision,string? ParentDigest,string Vehicle,string Driver,long AssignmentVersion,long StartMs,long EndMs,string StockDigest,string CargoDigest,int LitresPer100,int PriceCents,long ServiceTenths);
internal sealed record RoadPlanPreview(string Fingerprint,string TourDigest,RoadTourCost Cost,string Status);

// Immutable exact-unit preparation for synthetic data ONLY. No caller flag can
// convert it into admitted provider evidence or a publishable operational plan.
internal sealed class RoadTourPreparation
{
    readonly RoadIntent intent; readonly RoadLegInput[] legs; readonly long captured;
    internal string Fingerprint {get;}
    static bool Token(string? x)=>DirectedRoutingPreparation.Token(x);
    static bool Digest(string? x)=>x is {Length:64}&&x.All(c=>c is >= '0' and <= '9' or >= 'a' and <= 'f');
    static string Hash(Action<BinaryWriter> write)
    {
        using var stream=new MemoryStream();using(var w=new BinaryWriter(stream,Encoding.UTF8,true))write(w);
        return Convert.ToHexString(SHA256.HashData(stream.ToArray())).ToLowerInvariant();
    }
    static void Put(BinaryWriter w,string s){var bytes=Encoding.UTF8.GetBytes(s);w.Write(bytes.Length);w.Write(bytes);}
    static void PutArray(BinaryWriter w,string[] a){w.Write(a.Length);foreach(var x in a)Put(w,x);}
    static bool SameIntent(RoadIntent a,RoadIntent b)=>a.Id==b.Id&&a.Profile==b.Profile&&a.Graph==b.Graph&&a.Objective==b.Objective&&a.Hazmat==b.Hazmat&&a.Stops.SequenceEqual(b.Stops,StringComparer.Ordinal)&&a.Approaches.SequenceEqual(b.Approaches,StringComparer.Ordinal);
    RoadTourPreparation(RoadIntent key,RoadLegInput[] data,long ms,string request)
    {
        intent=key;legs=data;captured=ms;
        Fingerprint=Hash(w=>{
            Put(w,"synthetic-road-tour-v1");Put(w,key.Id);Put(w,key.Profile);Put(w,key.Graph);Put(w,key.Objective);w.Write(key.Hazmat);PutArray(w,key.Stops);PutArray(w,key.Approaches);Put(w,request);w.Write(ms);w.Write(data.Length);
            foreach(var leg in data){
                w.Write(leg.Millimetres);w.Write(leg.DurationTenths);w.Write(leg.Points.Length);
                for(int i=0;i<leg.Points.Length;i++){w.Write(leg.Points[i].Longitude);w.Write(leg.Points[i].Latitude);w.Write(leg.CumulativeMm[i]);}
            }
        });
    }
    internal static RoadTourPreparation? Create(RoadTourInput input)
    {
        if(input is null||input.Intent is null||input.Provenance!="Synthetic reference only"||!Digest(input.RequestDigest)||input.CapturedMs<0)return null;
        var k=input.Intent;
        if(!Token(k.Id)||!RoadCatalogue.Profiles().Any(p=>p.Id==k.Profile)||!Token(k.Graph)||k.Objective is not ("distance" or "duration")||
            k.Stops is null||k.Approaches is null||k.Stops.Length is <2 or >27||k.Approaches.Length!=k.Stops.Length||
            k.Stops.Any(x=>!Token(x))||k.Approaches.Any(x=>!Token(x))||input.Legs is null||input.Legs.Length!=k.Stops.Length-1)return null;
        var points=new Dictionary<string,DirectedPoint>(StringComparer.Ordinal);
        var copy=new List<RoadLegInput>();
        for(int j=0;j<input.Legs.Length;j++){
            var l=input.Legs[j];
            if(l is null||l.Millimetres<=0||l.DurationTenths<=0||l.Points is null||l.CumulativeMm is null||l.Points.Length is <2 or >20000||
                l.Points.Length!=l.CumulativeMm.Length||l.CumulativeMm[0]!=0||l.CumulativeMm[^1]!=l.Millimetres)return null;
            for(int i=0;i<l.Points.Length;i++)if(!l.Points[i].Valid||(i>0&&(l.Points[i]==l.Points[i-1]||l.CumulativeMm[i]<=l.CumulativeMm[i-1])))return null;
            foreach(var (id,point) in new[]{(k.Stops[j],l.Points[0]),(k.Stops[j+1],l.Points[^1])}){
                if(points.TryGetValue(id,out var old)&&old!=point)return null;points[id]=point;
            }
            copy.Add(l with{Points=l.Points.ToArray(),CumulativeMm=l.CumulativeMm.ToArray()});
        }
        if(DirectedStopJoin.Status(copy.Select(l=>l.Points))!="GeometryOnly")return null;
        try{checked{_ = copy.Sum(l=>l.Millimetres);_ = copy.Sum(l=>l.DurationTenths);}}
        catch(OverflowException){return null;}
        return new(k with{Stops=k.Stops.ToArray(),Approaches=k.Approaches.ToArray()},copy.ToArray(),input.CapturedMs,input.RequestDigest);
    }
    internal RoadTourCost? Cost(RoadIntent expected,long nowMs,long maxAgeMs,long serviceTenths,int litresPer100,int priceCents)
    {
        if(expected is null||expected.Stops is null||expected.Approaches is null||!SameIntent(intent,expected)||nowMs<captured||maxAgeMs<=0||nowMs-captured>maxAgeMs||
            serviceTenths<0||litresPer100 is <1 or >200||priceCents is <1 or >100000)return null;
        try{checked{
            long mm=legs.Sum(l=>l.Millimetres),tenths=legs.Sum(l=>l.DurationTenths);
            long minutes=(tenths+serviceTenths+599)/600,ml=(mm*litresPer100+50000)/100000;
            return new(mm,tenths,minutes,ml,(ml*priceCents+500)/1000);
        }}catch(OverflowException){return null;}
    }
    // Both modes enter the same conflict predicate. No database access here;
    // an authoritative transaction must eventually supply ALL current bookings.
    internal static bool NoConflict(RoadBooking candidate,RoadBooking[] current)
    {
        if(candidate is null||current is null||!ValidBooking(candidate)||candidate.OpenShipment)return false;
        foreach(var b in current){
            if(b is null||!ValidBooking(b))return false;
            bool shared=candidate.Driver==b.Driver||candidate.Vehicle==b.Vehicle||candidate.Vehicle==b.Trailer||
                (candidate.Trailer is not null&&(candidate.Trailer==b.Vehicle||candidate.Trailer==b.Trailer));
            if(shared&&(b.OpenShipment||(candidate.StartMs<b.EndMs&&b.StartMs<candidate.EndMs)))return false;
        }
        return true;
    }
    static bool ValidBooking(RoadBooking b)=> (b.Mode is "Scenario" or "Road")&&Token(b.Vehicle)&&Token(b.Driver)&&
        (b.Trailer is null||(Token(b.Trailer)&&b.Trailer!=b.Vehicle))&&b.StartMs>=0&&b.EndMs>b.StartMs;
    internal RoadPlanPreview? Bind(RoadIntent expected,RoadPlanInput p,RoadProfileSpec profile,RoadBooking[] current,long nowMs,long maxAgeMs)
    {
        if(p is null||profile is null||!Token(p.Id)||p.Revision<1||(p.Revision==1?p.ParentDigest is not null:!Digest(p.ParentDigest))||
            !Token(p.Vehicle)||!Token(p.Driver)||p.AssignmentVersion<1||!Digest(p.StockDigest)||!Digest(p.CargoDigest)||
            profile.Id!=intent.Profile||!RoadCatalogue.Profiles().Contains(profile)||
            !RoadCatalogue.Fleet().Any(x=>x.Workspace=="W1"&&x.Id==p.Vehicle&&x.Category=="Truck"&&x.Profile==profile.Id)||
            !NoConflict(new("Road",p.Vehicle,p.Driver,null,p.StartMs,p.EndMs,false),current))return null;
        var cost=Cost(expected,nowMs,maxAgeMs,p.ServiceTenths,p.LitresPer100,p.PriceCents);if(cost is null)return null;
        try{if(checked(cost.ScheduledMinutes*60000)>p.EndMs-p.StartMs)return null;}catch(OverflowException){return null;}
        var hash=Hash(w=>{
            Put(w,"synthetic-road-plan-v1");Put(w,Fingerprint);Put(w,p.Id);w.Write(p.Revision);Put(w,p.ParentDigest??"");Put(w,p.Vehicle);Put(w,p.Driver);w.Write(p.AssignmentVersion);
            w.Write(p.StartMs);w.Write(p.EndMs);Put(w,p.StockDigest);Put(w,p.CargoDigest);w.Write(p.LitresPer100);w.Write(p.PriceCents);w.Write(p.ServiceTenths);
        });
        return new(hash,Fingerprint,cost,"Synthetic preview only; publication disabled");
    }
}

internal static partial class CiSynthetic
{
    static void RoadPlanPreparationChecks()
    {
        var fleet=RoadCatalogue.Fleet();var sites=RoadCatalogue.Sites();var profiles=RoadCatalogue.Profiles();
        Need(fleet.Length==152&&fleet.Select(x=>(x.Workspace,x.Id)).Distinct().Count()==152&&fleet.Count(x=>x.Workspace=="W1"&&x.Category!="Trailer")==150&&
            fleet.Count(x=>x.Profile=="FIC-RIGID-16-V1")==148&&profiles.All(x=>x.GrossKg==x.TareKg+x.PayloadKg&&x.GrossKg==x.Axle1Kg+x.Axle2Kg+x.Axle3Kg&&x.MaxAxleKg==Math.Max(x.Axle1Kg,Math.Max(x.Axle2Kg,x.Axle3Kg))),"D259_CATALOGUE");
        Need(sites.Length==24&&sites.Select(x=>x.ServiceId).Distinct().Count()==24&&sites.Count(x=>x.Workspace=="W1")==22&&
            RoadCatalogue.FindService("W2","Facility","FAC-01","Limpopo",true) is null&&RoadCatalogue.FindService("W1","Facility","FAC-02","Mpumalanga",false) is null,"D259_SITES");
        var profile=RoadCatalogue.ResolveSolo("W1","VEH-01","Truck",16000,true,"Available",null,false);
        Need(profile is {GrossKg:26000,AxleCount:3,MaxAxleKg:9000}&&RoadCatalogue.ResolveSolo("W2","VEH-01","Truck",9000,true,"Available",null,false) is null&&
            RoadCatalogue.ResolveSolo("W1","VEH-01","Truck",16000,true,"Available","VEH-02",false) is null&&
            RoadCatalogue.ResolveSolo("W1","VEH-01","Truck",16000,true,"Available",null,null) is null&&
            RoadCatalogue.ResolveSolo("W1","VEH-04","Truck",8000,true,"Maintenance",null,false) is null,"D259_RESOURCE_SCREEN");
        var key=new RoadIntent("T-1","FIC-RIGID-16-V1","GRAPH-1","duration",false,["A","B","A"],["OUT","THROUGH","RETURN"]);
        var a=new DirectedPoint(28,-26);var b=new DirectedPoint(28.01,-26);var c=new DirectedPoint(28.01,-26.01);
        var first=new RoadLegInput(1000500,605,[a,b],[0,1000500]);
        var last=new RoadLegInput(1500500,805,[b,c,a],[0,500500,1500500]);
        var hash=new string('a',64);var input=new RoadTourInput(key,hash,1000,[first,last],"Synthetic reference only");
        var tour=RoadTourPreparation.Create(input)??throw new InvalidOperationException("D259_TOUR");
        var cost=tour.Cost(key,2000,1000,190,30,2000);
        Need(cost is {Millimetres:2501000,DurationTenths:1410,ScheduledMinutes:3,FuelMl:750,FuelCents:1500},"D259_EXACT_METRICS");
        Need(tour.Cost(key with{Graph="OTHER"},2000,1000,190,30,2000) is null&&tour.Cost(key with{Hazmat=true},2000,1000,190,30,2000) is null&&tour.Cost(key with{Approaches=["OUT","RESET","RETURN"]},2000,1000,190,30,2000) is null&&
            tour.Cost(key,2001,1000,190,30,2000) is null&&tour.Cost(key,999,1000,190,30,2000) is null,"D259_CONTEXT_FRESHNESS");
        Need(RoadTourPreparation.Create(input with{Provenance="Provider"}) is null&&RoadTourPreparation.Create(input with{Legs=[first,last with{Points=[b,a],CumulativeMm=[0,1500500]}]}) is null&&
            RoadTourPreparation.Create(input with{Legs=[first,last with{CumulativeMm=[0,500500,1500501]}]}) is null,"D259_REJECT");
        var other=new RoadBooking("Scenario","VEH-01","D-2",null,0,60000,false);
        var candidate=new RoadBooking("Road","VEH-01","D-1",null,60000,240000,false);
        Need(RoadTourPreparation.NoConflict(candidate,[other])&&!RoadTourPreparation.NoConflict(candidate,[other with{EndMs=60001}])&&
            !RoadTourPreparation.NoConflict(candidate,[other with{OpenShipment=true}])&&!RoadTourPreparation.NoConflict(candidate,[other with{Mode="Road",Vehicle="V-2",Driver="D-1",EndMs=60001}]),"D259_CROSS_MODE_CONFLICT");
        var plan=new RoadPlanInput("P-1",1,null,"VEH-01","D-1",1,60000,240000,hash,hash,30,2000,190);
        var preview=tour.Bind(key,plan,profile!,[other],2000,1000);
        Need(preview is not null&&preview.Status.Contains("publication disabled")&&tour.Bind(key,plan with{EndMs=239999},profile!,[other],2000,1000) is null&&
            tour.Bind(key,plan with{Vehicle="VEH-04"},profile!,[other],2000,1000) is null,"D259_BINDING");
        var updated=tour.Bind(key,plan with{CargoDigest=new string('b',64)},profile!,[other],2000,1000);
        Need(updated is not null&&preview!.Fingerprint!=updated.Fingerprint&&tour.Bind(key,plan with{Revision=2},profile!,[other],2000,1000) is null,"D259_VERSION_FINGERPRINT");
        var original=tour.Fingerprint;first.Points[0]=c;first.CumulativeMm[1]=1;
        Need(tour.Fingerprint==original&&tour.Cost(key,2000,1000,190,30,2000)==cost,"D259_IMMUTABLE");
        Console.WriteLine("D259_ROAD_PLAN_PREPARATION_PASS groups=11 operational_admission=false");
    }
}
