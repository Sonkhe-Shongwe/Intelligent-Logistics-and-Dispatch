// D248: in-memory synthetic routing preparation. No provider, storage or publication.
using System.Security.Cryptography;
using System.Text.Json;

internal readonly record struct DirectedPoint(double Longitude,double Latitude)
{
    internal bool Valid=>double.IsFinite(Longitude)&&double.IsFinite(Latitude)&&Longitude is >= -180 and <= 180&&Latitude is >= -90 and <= 90;
}
// Conservative same-ray retrace detection, not road-turn permission.
internal static class DirectedStopJoin
{
    internal static string Status(IEnumerable<DirectedPoint[]> paths)
    {
        var legs=paths.ToArray();
        if(legs.Length==0||legs.Any(p=>p is null||p.Length<2||p.Any(q=>!q.Valid)||p.Zip(p.Skip(1),(a,b)=>a==b).Any(x=>x)))return "Invalid";
        bool reversal=false;
        for(int i=1;i<legs.Length;i++){
            var a=legs[i-1][^2];var b=legs[i-1][^1];var c=legs[i][0];var d=legs[i][1];
            if(b!=c)return "Gap";
            var x=a.Longitude-b.Longitude;var y=a.Latitude-b.Latitude;
            var u=d.Longitude-c.Longitude;var v=d.Latitude-c.Latitude;
            var l=Math.Sqrt(x*x+y*y);var m=Math.Sqrt(u*u+v*v);
            if(!(l>0&&m>0))return "Invalid";
            var dot=(x/l)*(u/m)+(y/l)*(v/m);var cross=(x/l)*(v/m)-(y/l)*(u/m);
            if(dot>0&&Math.Abs(cross)<=1e-12)reversal=true;
        }
        return reversal?"Reversal":"GeometryOnly";
    }
}

internal readonly record struct DirectedProfile(int HeightMm,int WidthMm,int LengthMm,int WeightKg,int AxleKg,bool Hazmat)
{
    internal bool Valid=>HeightMm>0&&WidthMm>0&&LengthMm>0&&WeightKg>0&&AxleKg>0&&AxleKg<=WeightKg;
}
internal readonly record struct DirectedArc(string From,string To,DirectedPoint Origin,DirectedPoint Destination,DirectedProfile Profile)
{
    internal bool Valid=>DirectedRoutingPreparation.Token(From)&&DirectedRoutingPreparation.Token(To)&&From!=To&&Origin.Valid&&Destination.Valid&&Origin!=Destination&&Profile.Valid;
}
internal sealed record DirectedFixture(DirectedArc Arc,string Snapshot,string Version,string Graph,long CapturedMs,
    string Provenance,string Status,string Restrictions,long Metres,long Seconds,DirectedPoint[] Points,long[] CumulativeMetres);
internal sealed record DirectedContext(string Snapshot,string Version,string Graph,DirectedProfile Profile,long EvaluatedMs,long MaxAgeMs);
internal readonly record struct DirectedEstimate(long Metres,long Seconds,long FuelMl,long FuelCostCents);
internal sealed record DirectedMovement(DirectedPoint Position,long Metres,long TotalMetres,string Fingerprint);

// No API or persistence path accepts this class. It cannot admit actual provider data.
// A snapshot owns copied fixture arrays; callers never receive references to those arrays.
internal sealed class DirectedRoutingPreparation
{
    readonly DirectedFixture[] legs;
    internal string Fingerprint {get;}
    DirectedRoutingPreparation(DirectedFixture[] legs)
    {
        this.legs=legs;
        Fingerprint=Convert.ToHexString(SHA256.HashData(JsonSerializer.SerializeToUtf8Bytes(legs))).ToLowerInvariant();
    }
    internal static bool Token(string? s)=>s is {Length:>0 and <=128}&&s.All(c=>char.IsAsciiLetterOrDigit(c)||c is '.' or '_' or ':' or '-');
    internal static DirectedRoutingPreparation? Create(DirectedContext context,DirectedArc[] required,DirectedFixture[] results)
    {
        if(!Token(context.Snapshot)||!Token(context.Version)||!Token(context.Graph)||!context.Profile.Valid||
            context.EvaluatedMs<0||context.MaxAgeMs<=0||required.Length is <1 or >650||results.Length!=required.Length)return null;
        var expected=new HashSet<DirectedArc>();var nodes=new Dictionary<string,DirectedPoint>(StringComparer.Ordinal);
        foreach(var a in required){
            if(!a.Valid||a.Profile!=context.Profile||!expected.Add(a))return null;
            foreach(var (id,point) in new[]{(a.From,a.Origin),(a.To,a.Destination)}){
                if(nodes.TryGetValue(id,out var existing)&&existing!=point)return null;
                nodes[id]=point;
            }
        }
        var accepted=new Dictionary<DirectedArc,DirectedFixture>();
        foreach(var r in results){
            if(r is null||!expected.Contains(r.Arc)||accepted.ContainsKey(r.Arc)||r.Provenance!="Synthetic fixture"||
                r.Status!="Available"||r.Restrictions!="Fixture compatible"||r.Snapshot!=context.Snapshot||r.Version!=context.Version||r.Graph!=context.Graph||
                r.CapturedMs<0||r.CapturedMs>context.EvaluatedMs||context.EvaluatedMs-r.CapturedMs>context.MaxAgeMs||
                r.Metres<=0||r.Seconds<=0||r.Points is null||r.CumulativeMetres is null||
                r.Points.Length is <2 or >20000||r.Points.Length!=r.CumulativeMetres.Length||
                r.Points[0]!=r.Arc.Origin||r.Points[^1]!=r.Arc.Destination||r.CumulativeMetres[0]!=0||r.CumulativeMetres[^1]!=r.Metres)return null;
            for(var i=0;i<r.Points.Length;i++)
                if(!r.Points[i].Valid||(i>0&&(r.Points[i]==r.Points[i-1]||r.CumulativeMetres[i]<=r.CumulativeMetres[i-1])))return null;
            accepted.Add(r.Arc,r with{Points=(DirectedPoint[])r.Points.Clone(),CumulativeMetres=(long[])r.CumulativeMetres.Clone()});
        }
        if(accepted.Count!=expected.Count)return null;
        return new(accepted.Values.OrderBy(x=>x.Arc.From,StringComparer.Ordinal).ThenBy(x=>x.Arc.To,StringComparer.Ordinal).ToArray());
    }
    DirectedFixture[]? Select(string[] stops)
    {
        if(stops.Length is <2 or >27||stops.Any(s=>!Token(s)))return null;
        var selected=new List<DirectedFixture>();
        for(int i=1;i<stops.Length;i++){
            var leg=legs.SingleOrDefault(x=>x.Arc.From==stops[i-1]&&x.Arc.To==stops[i]);
            if(leg is null)return null;
            selected.Add(leg);
        }
        return selected.ToArray();
    }
    internal DirectedEstimate? Estimate(string[] stops,int litresPer100,int priceCents)
    {
        if(litresPer100 is <1 or >200||priceCents is <1 or >100000)return null;
        var selected=Select(stops);if(selected is null)return null;
        try{
            checked{
                var metres=selected.Sum(x=>x.Metres);var seconds=selected.Sum(x=>x.Seconds);
                var ml=metres*litresPer100/100;
                return new(metres,seconds,ml,(ml*priceCents+500)/1000);
            }
        }catch(OverflowException){return null;}
    }
    // Immutable ordered preview binding. The original synthetic snapshot cannot
    // authorise movement on another itinerary, even at the same committed distance.
    internal BoundPlan? Bind(string id,string[] stops,int litresPer100,int priceCents)
    {
        if(!Token(id)||stops is null)return null;
        var copy=(string[])stops.Clone();
        var selected=Select(copy);
        if(selected is null||DirectedStopJoin.Status(selected.Select(x=>x.Points))!="GeometryOnly")return null;
        var estimate=Estimate(copy,litresPer100,priceCents);
        if(estimate is null)return null;
        var fingerprint=Convert.ToHexString(SHA256.HashData(JsonSerializer.SerializeToUtf8Bytes(
            new {contract="directed-plan-v1",id,snapshot=Fingerprint,stops=copy,litresPer100,priceCents,estimate=estimate.Value}))).ToLowerInvariant();
        return new BoundPlan(this,copy,estimate.Value,fingerprint);
    }
    internal sealed class BoundPlan
    {
        readonly DirectedRoutingPreparation snapshot;
        readonly string[] stops;
        internal DirectedEstimate Estimate {get;}
        internal string Fingerprint {get;}
        internal BoundPlan(DirectedRoutingPreparation snapshot,string[] stops,DirectedEstimate estimate,string fingerprint)
        {
            this.snapshot=snapshot;this.stops=(string[])stops.Clone();Estimate=estimate;Fingerprint=fingerprint;
        }
        internal DirectedMovement? Position(string fingerprint,int leg,long legMetres,long committedMetres)
        {
            if(fingerprint!=Fingerprint)return null;
            var movement=snapshot.Position(stops,snapshot.Fingerprint,leg,legMetres,committedMetres);
            return movement is null?null:movement with{Fingerprint=Fingerprint};
        }
    }
    internal DirectedMovement? Position(string[] stops,string fingerprint,int leg,long legMetres,long committedMetres)
    {
        if(fingerprint!=Fingerprint)return null;
        var selected=Select(stops);if(selected is null||DirectedStopJoin.Status(selected.Select(x=>x.Points))!="GeometryOnly"||leg<0||leg>=selected.Length||legMetres<0||legMetres>selected[leg].Metres)return null;
        try{
            var total=selected.Sum(x=>x.Metres);
            if(checked(selected.Take(leg).Sum(x=>x.Metres)+legMetres)!=committedMetres)return null;
            var r=selected[leg];var i=Array.BinarySearch(r.CumulativeMetres,legMetres);
            if(i>=0)return new(r.Points[i],committedMetres,total,Fingerprint);
            i=~i;var fraction=(double)(legMetres-r.CumulativeMetres[i-1])/(r.CumulativeMetres[i]-r.CumulativeMetres[i-1]);
            var a=r.Points[i-1];var b=r.Points[i];
            return new(new(a.Longitude+(b.Longitude-a.Longitude)*fraction,a.Latitude+(b.Latitude-a.Latitude)*fraction),committedMetres,total,Fingerprint);
        }catch(OverflowException){return null;}
    }
}

internal static partial class CiSynthetic
{
    // Invoked only inside the existing scoped disposable synthetic CI entry.
    static void DirectedPreparationChecks()
    {
        var profile=new DirectedProfile(2200,2000,6000,3500,2000,false);
        var ctx=new DirectedContext("S1","1","G1",profile,2000,1000);
        var a=new DirectedPoint(28,-26);var b=new DirectedPoint(28.02,-25.99);
        var bendA=new DirectedPoint(28,-25.99);var bendB=new DirectedPoint(28.02,-26);
        var ab=new DirectedArc("A","B",a,b,profile);var ba=new DirectedArc("B","A",b,a,profile);
        var f=new DirectedFixture(ab,"S1","1","G1",1500,"Synthetic fixture","Available","Fixture compatible",1200,120,[a,bendA,b],[0,300,1200]);
        var g=f with{Arc=ba,Metres=1500,Seconds=180,Points=[b,bendB,a],CumulativeMetres=[0,700,1500]};
        var snapshot=DirectedRoutingPreparation.Create(ctx,[ab,ba],[f,g])??throw new InvalidOperationException("DIRECTED_FIXTURE");
        var estimate=snapshot.Estimate(["A","B","A"],20,2201);
        Need(estimate==new DirectedEstimate(2700,300,540,1189),"DIRECTED_COST_PARITY");
        Need(snapshot.Estimate(["A","B"],20,2201)?.Metres==1200&&snapshot.Estimate(["B","A"],20,2201)?.Metres==1500,"DIRECTED_ASYMMETRY");
        Need(DirectedRoutingPreparation.Create(ctx,[ab,ba],[f]) is null&&DirectedRoutingPreparation.Create(ctx,[ab,ba],[f,f]) is null,"DIRECTED_COVERAGE");
        Need(DirectedRoutingPreparation.Create(ctx,[ab,ba],[f,g with{Graph="G2"}]) is null&&
            DirectedRoutingPreparation.Create(ctx,[ab,ba],[f,g with{CapturedMs=999}]) is null&&
            DirectedRoutingPreparation.Create(ctx,[ab,ba],[f,g with{Restrictions="Unknown"}]) is null&&
            DirectedRoutingPreparation.Create(ctx,[ab,ba],[f,g with{Provenance="Provider"}]) is null,"DIRECTED_ADMISSION");
        Need(DirectedRoutingPreparation.Create(ctx,[ab,ba],[f,g with{CumulativeMetres=[0,0,1500]}]) is null,"DIRECTED_GEOMETRY");
        var movement=snapshot.Position(["A","B","A"],snapshot.Fingerprint,1,700,1900);
        Need(movement?.Position==bendB&&movement?.TotalMetres==2700,"DIRECTED_POSITION");
        Need(snapshot.Position(["A","B","A"],"wrong",1,700,1900) is null&&snapshot.Position(["A","B","A"],snapshot.Fingerprint,1,700,1901) is null,"DIRECTED_COMMITTED_BINDING");
        var reordered=DirectedRoutingPreparation.Create(ctx,[ba,ab],[g,f]);
        Need(reordered?.Fingerprint==snapshot.Fingerprint,"DIRECTED_STABLE_FINGERPRINT");
        var replacement=DirectedRoutingPreparation.Create(ctx,[ab,ba],[f,g with{Metres=1600,CumulativeMetres=[0,700,1600]}]);
        Need(replacement is not null&&replacement.Fingerprint!=snapshot.Fingerprint,"DIRECTED_CHANGED_FINGERPRINT");
        f.Points[1]=a;
        Need(snapshot.Position(["A","B"],snapshot.Fingerprint,0,300,300)?.Position==bendA,"DIRECTED_COPY_ISOLATION");
        Console.WriteLine("MX06_MANAGED_DIRECTED_PREPARATION_PASS groups=10");
        var planStops=new[]{"A","B","A"};
        var plan=snapshot.Bind("P",planStops,20,2201)??throw new InvalidOperationException("DIRECTED_PLAN");
        var other=snapshot.Bind("P",["B","A","B"],20,2201)??throw new InvalidOperationException("DIRECTED_OTHER_PLAN");
        Need(plan.Fingerprint!=other.Fingerprint&&plan.Fingerprint!=snapshot.Fingerprint,"DIRECTED_PLAN_ORDER");
        Need(plan.Position(other.Fingerprint,0,100,100) is null&&other.Position(plan.Fingerprint,0,100,100) is null,"DIRECTED_WRONG_PLAN");
        Need(plan.Position(plan.Fingerprint,1,700,1900)?.Position==bendB,"DIRECTED_BOUND_PROGRESS");
        Need(snapshot.Bind("Q",planStops,20,2201)?.Fingerprint!=plan.Fingerprint&&snapshot.Bind("P",planStops,21,2201)?.Fingerprint!=plan.Fingerprint&&snapshot.Bind("P",planStops,20,2202)?.Fingerprint!=plan.Fingerprint,"DIRECTED_PLAN_INPUT");
        Need(reordered?.Bind("P",planStops,20,2201)?.Fingerprint==plan.Fingerprint&&replacement?.Bind("P",planStops,20,2201)?.Fingerprint!=plan.Fingerprint,"DIRECTED_PLAN_SNAPSHOT");
        planStops[0]="B";
        Need(plan.Position(plan.Fingerprint,0,300,300)?.Position==bendA,"DIRECTED_PLAN_COPY");
        Console.WriteLine("MX06_MANAGED_ORDERED_PLAN_BINDING_PASS groups=6");
        var reverse=g with{Points=[b,bendA,a]};
        var blocked=DirectedRoutingPreparation.Create(ctx,[ab,ba],[f with{Points=[a,bendA,b]},reverse])??throw new InvalidOperationException("DIRECTED_REVERSE_FIXTURE");
        Need(blocked.Estimate(["A","B","A"],20,2201)?.Metres==2700&&blocked.Bind("P",["A","B","A"],20,2201) is null,"DIRECTED_REVERSE_BIND_HOLD");
        Need(blocked.Position(["A","B","A"],blocked.Fingerprint,0,100,100) is null,"DIRECTED_REVERSE_MOVEMENT_HOLD");
        Need(DirectedStopJoin.Status(new DirectedPoint[][]{[a,b],[b,a]})=="Reversal"&&DirectedStopJoin.Status(new DirectedPoint[][]{[a,b],[b,bendB]})=="GeometryOnly","DIRECTED_JOIN_CLASSIFICATION");
        Need(DirectedStopJoin.Status(new DirectedPoint[][]{[a,b],[bendA,a]})=="Gap"&&DirectedStopJoin.Status(new DirectedPoint[][]{[a,a]})=="Invalid","DIRECTED_JOIN_GAP_INVALID");
        Console.WriteLine("MX06_MANAGED_STOP_JOIN_PASS groups=4");
    }
}
