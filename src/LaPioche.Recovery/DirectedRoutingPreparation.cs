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
internal sealed record DirectedCargo(string Order,string Lot,long Dispatched,long Delivered,long Returned,long Onboard);
internal sealed record DirectedPause(string Fingerprint,string Vehicle,long AssignmentVersion,long Tick,string Stage,int Leg,long LegMetres,long Metres,DirectedCargo[] Cargo);
internal sealed record DirectedRevision(string PreviousVersion,string Version,DirectedPoint Position,DirectedPoint[] Completed,DirectedPoint[] Remaining,long CommittedMetres,long RemainingMetres,long TotalMetres,string[] OutstandingStops);
internal sealed record DirectedRevisionEvent(string PreviousVersion,string Version,long Tick,long CommittedMetres,DirectedPoint Position);
internal sealed record DirectedRevisionHistory(DirectedRevision Current,DirectedRevisionEvent[] Transitions);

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
        return new BoundPlan(this,id,copy,estimate.Value,fingerprint);
    }
    internal sealed class BoundPlan
    {
        readonly DirectedRoutingPreparation snapshot;
        readonly string[] stops;
        readonly string id;
        internal DirectedEstimate Estimate {get;}
        internal string Fingerprint {get;}
        internal BoundPlan(DirectedRoutingPreparation snapshot,string id,string[] stops,DirectedEstimate estimate,string fingerprint)
        {
            this.snapshot=snapshot;this.id=id;this.stops=(string[])stops.Clone();Estimate=estimate;Fingerprint=fingerprint;
        }
        // Read-only synthetic contract. No command, durable history or actual road admission.
        internal DirectedRevision? Reroute(DirectedPause before,BoundPlan next,string previousVersion,DirectedPause after)
        {
            if(before is null||after is null||next is null||before.Stage!="Paused"||after.Stage!="Paused"||
                before.Fingerprint!=Fingerprint||after.Fingerprint!=next.Fingerprint||id!=next.id||
                !Token(before.Vehicle)||before.Vehicle!=after.Vehicle||before.AssignmentVersion<0||
                before.AssignmentVersion!=after.AssignmentVersion||before.Tick<0||after.Tick<=before.Tick||
                after.Leg!=0||after.LegMetres!=0||after.Metres!=0)return null;
            var oldLegs=snapshot.Select(stops);var newLegs=next.snapshot.Select(next.stops);
            if(oldLegs is null||newLegs is null||before.Leg<0||before.Leg>=oldLegs.Length||
                (before.LegMetres==0&&before.Leg==0)||before.LegMetres>=oldLegs[before.Leg].Metres||
                previousVersion!=oldLegs[0].Version||newLegs[0].Version==previousVersion||
                newLegs[0].Arc.Profile!=oldLegs[0].Arc.Profile||
                (before.LegMetres==0?next.stops[0]!=stops[before.Leg]:stops.Contains(next.stops[0],StringComparer.Ordinal))||
                !next.stops.Skip(1).SequenceEqual(stops.Skip(before.Leg+1),StringComparer.Ordinal)||
                !SameCargo(before.Cargo,after.Cargo))return null;
            var a=Position(before.Fingerprint,before.Leg,before.LegMetres,before.Metres);
            var b=next.Position(after.Fingerprint,after.Leg,after.LegMetres,after.Metres);
            if(a is null||b is null||a.Position!=b.Position)return null;
            var completed=new List<DirectedPoint>();
            void Append(IEnumerable<DirectedPoint> points)
            {
                foreach(var point in points)if(completed.Count==0||completed[^1]!=point)completed.Add(point);
            }
            for(int i=0;i<before.Leg;i++)Append(oldLegs[i].Points);
            var current=oldLegs[before.Leg];
            Append(current.Points.TakeWhile((_,i)=>current.CumulativeMetres[i]<before.LegMetres));
            Append(new[]{a.Position});
            var remaining=newLegs.SelectMany((r,i)=>i==0?r.Points:r.Points.Skip(1)).ToArray();
            if(DirectedStopJoin.Status(new[]{completed.ToArray(),remaining})!="GeometryOnly")return null;
            try{
                return new(previousVersion,newLegs[0].Version,a.Position,completed.ToArray(),remaining,a.Metres,b.TotalMetres,
                    checked(a.Metres+b.TotalMetres),next.stops.Skip(1).ToArray());
            }catch(OverflowException){return null;}
        }
        // Bounded reconstruction; no trust in caller-provided accumulated distance.
        internal DirectedRevisionHistory? RerouteHistory((DirectedPause Before,BoundPlan Next,string PreviousVersion,DirectedPause After)[] steps)
        {
            if(steps is null||steps.Length is <1 or >8)return null;
            var initial=snapshot.Select(stops);
            if(initial is null)return null;
            var versions=new HashSet<string>(StringComparer.Ordinal){initial[0].Version};
            var transitions=new List<DirectedRevisionEvent>();var completed=new List<DirectedPoint>();
            DirectedRevision? last=null;
            BoundPlan current=this;DirectedPause? prior=null;long committed=0;
            foreach(var step in steps){
                if(step.Next is null||step.Before is null||step.After is null)return null;
                if(prior is not null&&(step.Before.Tick<=prior.Tick||step.Before.Vehicle!=prior.Vehicle||
                    step.Before.AssignmentVersion!=prior.AssignmentVersion||step.Before.Leg!=0||
                    !SameCargo(prior.Cargo,step.Before.Cargo)))return null;
                var revision=current.Reroute(step.Before,step.Next,step.PreviousVersion,step.After);
                if(revision is null||!versions.Add(revision.Version))return null;
                if(completed.Count>0&&DirectedStopJoin.Status(new[]{completed.ToArray(),revision.Completed})!="GeometryOnly")return null;
                completed.AddRange(revision.Completed.Skip(completed.Count>0?1:0));
                try{
                    committed=checked(committed+revision.CommittedMetres);
                    last=revision with{CommittedMetres=committed,TotalMetres=checked(committed+revision.RemainingMetres)};
                    transitions.Add(new(revision.PreviousVersion,revision.Version,step.After.Tick,committed,revision.Position));
                }catch(OverflowException){return null;}
                current=step.Next;prior=step.After;
            }
            return last is null?null:new(last with{Completed=completed.ToArray()},transitions.ToArray());
        }
        static bool SameCargo(DirectedCargo[]? a,DirectedCargo[]? b)
        {
            if(a is null||b is null||a.Length!=b.Length)return false;
            static Dictionary<(string,string),DirectedCargo>? Facts(DirectedCargo[] rows)
            {
                var result=new Dictionary<(string,string),DirectedCargo>();
                foreach(var row in rows){
                    if(row is null||!Token(row.Order)||!Token(row.Lot)||row.Dispatched<0||row.Delivered<0||row.Returned<0||row.Onboard<0)return null;
                    try{if(row.Dispatched!=checked(row.Delivered+row.Returned+row.Onboard))return null;}catch(OverflowException){return null;}
                    if(!result.TryAdd((row.Order,row.Lot),row))return null;
                }
                return result;
            }
            var x=Facts(a);var y=Facts(b);
            return x is not null&&y is not null&&x.All(kv=>y.TryGetValue(kv.Key,out var value)&&value==kv.Value);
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
        // Independent managed fixture mirrors the native JS 1300 + 1800 = 3100 oracle.
        var start=new DirectedPoint(28,-26);var corner=new DirectedPoint(28,-25.99);
        var stopB=new DirectedPoint(28.02,-25.99);var anchor=new DirectedPoint(28.03,-25.99);
        var stopC=new DirectedPoint(28.03,-26.01);var lower=new DirectedPoint(28,-26.01);
        DirectedFixture Leg(DirectedContext c,string from,string to,long metres,long seconds,DirectedPoint[] points,long[] distances)
            =>new(new(from,to,points[0],points[^1],profile),c.Snapshot,c.Version,c.Graph,1500,"Synthetic fixture","Available","Fixture compatible",metres,seconds,points,distances);
        DirectedRoutingPreparation.BoundPlan Make(DirectedContext c,string[] stops,params DirectedFixture[] records)
            =>DirectedRoutingPreparation.Create(c,records.Select(r=>r.Arc).ToArray(),records)?.Bind("I",stops,20,2201)??throw new InvalidOperationException("DIRECTED_REROUTE_FIXTURE");
        var first=Leg(ctx,"F-A","C-B",1000,120,[start,corner,stopB],[0,200,1000]);
        var second=Leg(ctx,"C-B","C-C",700,90,[stopB,anchor,stopC],[0,300,700]);
        var third=Leg(ctx,"C-C","F-A",1300,180,[stopC,lower,start],[0,1000,1300]);
        var oldPlan=Make(ctx,["F-A","C-B","C-C","F-A"],first,second,third);
        var ctx2=ctx with{Snapshot="S2",Version="2"};
        var detour=Leg(ctx2,"ANCHOR","C-C",500,60,[anchor,new(28.04,-25.99),stopC],[0,100,500]);
        var last=third with{Snapshot="S2",Version="2"};
        var nextPlan=Make(ctx2,["ANCHOR","C-C","F-A"],detour,last);
        var cargo=new DirectedCargo[]{new("O1","L",4,4,0,0),new("O2","L",6,0,0,6)};
        var pause=new DirectedPause(oldPlan.Fingerprint,"V1",1,15,"Paused",1,300,1300,cargo);
        var nextPause=new DirectedPause(nextPlan.Fingerprint,"V1",1,16,"Paused",0,0,0,cargo.Reverse().ToArray());
        var revision=oldPlan.Reroute(pause,nextPlan,"1",nextPause);
        Need(revision is not null&&revision.Position==anchor&&revision.CommittedMetres==1300&&revision.RemainingMetres==1800&&revision.TotalMetres==3100,"DIRECTED_REROUTE_DISTANCE");
        Need(revision is not null&&revision.Completed.SequenceEqual(new[]{start,corner,stopB,anchor})&&revision.Remaining.SequenceEqual(new[]{anchor,new DirectedPoint(28.04,-25.99),stopC,lower,start})&&revision.OutstandingStops.SequenceEqual(new[]{"C-C","F-A"}),"DIRECTED_REROUTE_SHAPE");
        Need(oldPlan.Reroute(pause,nextPlan,"0",nextPause) is null&&oldPlan.Reroute(pause,nextPlan,"1",nextPause with{Fingerprint="wrong"}) is null&&oldPlan.Reroute(pause with{Metres=1299},nextPlan,"1",nextPause) is null,"DIRECTED_REROUTE_BINDING");
        Need(oldPlan.Reroute(pause,nextPlan,"1",nextPause with{Tick=15}) is null&&oldPlan.Reroute(pause,nextPlan,"1",nextPause with{Vehicle="V2",AssignmentVersion=2}) is null&&oldPlan.Reroute(pause,nextPlan,"1",nextPause with{Stage="Moving"}) is null,"DIRECTED_REROUTE_STATE");
        Need(oldPlan.Reroute(pause,nextPlan,"1",nextPause with{Cargo=[]}) is null&&oldPlan.Reroute(pause,nextPlan,"1",nextPause with{Cargo=[cargo[0],cargo[1] with{Delivered=1,Onboard=5}]}) is null&&oldPlan.Reroute(pause,nextPlan,"1",nextPause with{Cargo=[cargo[0],cargo[0]]}) is null,"DIRECTED_REROUTE_CARGO");
        var reversePlan=Make(ctx2,["ANCHOR","C-C","F-A"],detour with{Points=[anchor,stopB,stopC]},last);
        var gapPoint=new DirectedPoint(28.031,-25.99);
        var gapPlan=Make(ctx2,["ANCHOR","C-C","F-A"],detour with{Arc=detour.Arc with{Origin=gapPoint},Points=[gapPoint,new(28.04,-25.99),stopC]},last);
        Need(oldPlan.Reroute(pause,reversePlan,"1",nextPause with{Fingerprint=reversePlan.Fingerprint}) is null&&oldPlan.Reroute(pause,gapPlan,"1",nextPause with{Fingerprint=gapPlan.Fingerprint}) is null,"DIRECTED_REROUTE_JOIN");
        Need(oldPlan.Reroute(pause,nextPlan,"1",nextPause with{Metres=1,LegMetres=1}) is null&&oldPlan.Reroute(pause with{LegMetres=700,Metres=1700},nextPlan,"1",nextPause) is null,"DIRECTED_REROUTE_BOUNDARY");
        Need(oldPlan.Position(pause.Fingerprint,1,300,1300)?.Position==anchor&&nextPlan.Position(nextPause.Fingerprint,0,0,0)?.Position==anchor&&revision is {PreviousVersion:"1",Version:"2"},"DIRECTED_REROUTE_HISTORY");
        Console.WriteLine("MX06_MANAGED_REROUTE_PASS groups=8");
        // Committed next-leg start retains stop identity; arrival alone is held.
        var boundaryPlan=Make(ctx2,["C-B","C-C","F-A"],second with{Snapshot="S2",Version="2"},last);
        var boundaryPause=pause with{LegMetres=0,Metres=1000};
        var boundaryAfter=nextPause with{Fingerprint=boundaryPlan.Fingerprint};
        var boundary=oldPlan.Reroute(boundaryPause,boundaryPlan,"1",boundaryAfter);
        Need(boundary is {CommittedMetres:1000,RemainingMetres:2000,TotalMetres:3000}&&boundary.Position==stopB,"DIRECTED_HISTORY_BOUNDARY");
        Need(oldPlan.Reroute(boundaryPause,nextPlan,"1",nextPause) is null&&oldPlan.Reroute(boundaryPause with{Stage="At stop",Leg=0,LegMetres=1000},boundaryPlan,"1",boundaryAfter) is null,"DIRECTED_HISTORY_STOP_ID");
        var ctx3=ctx with{Snapshot="S3",Version="3"};
        var anchor2=new DirectedPoint(28.04,-25.99);
        var detour2=Leg(ctx3,"ANCHOR2","C-C",450,60,[anchor2,new(28.05,-25.99),stopC],[0,100,450]);
        var plan3=Make(ctx3,["ANCHOR2","C-C","F-A"],detour2,third with{Snapshot="S3",Version="3"});
        var before3=nextPause with{Tick=20,LegMetres=100,Metres=100};
        var after3=nextPause with{Tick=21,Fingerprint=plan3.Fingerprint};
        var step1=(pause,nextPlan,"1",nextPause);var step2=(before3,plan3,"2",after3);
        var history=oldPlan.RerouteHistory([step1,step2]);
        Need(history is not null&&history.Current is {CommittedMetres:1400,RemainingMetres:1750,TotalMetres:3150}&&history.Current.Position==anchor2,"DIRECTED_HISTORY_DISTANCE");
        Need(history is not null&&history.Transitions.Select(x=>x.CommittedMetres).SequenceEqual(new long[]{1300,1400})&&history.Current.Completed.SequenceEqual(new[]{start,corner,stopB,anchor,anchor2}),"DIRECTED_HISTORY_SHAPE");
        Need(oldPlan.RerouteHistory([step1,(before3 with{Tick=16},plan3,"2",after3)]) is null&&oldPlan.RerouteHistory([step1,(before3 with{Leg=1},plan3,"2",after3)]) is null,"DIRECTED_HISTORY_TICK");
        Need(oldPlan.RerouteHistory([step1,(before3 with{Cargo=[]},plan3,"2",after3 with{Cargo=[]})]) is null&&oldPlan.RerouteHistory([step1,(before3 with{Vehicle="V2"},plan3,"2",after3 with{Vehicle="V2"})]) is null,"DIRECTED_HISTORY_CUSTODY");
        var cycle=Make(ctx,["ANCHOR2","C-C","F-A"],detour2 with{Snapshot="S1",Version="1"},third);
        Need(oldPlan.RerouteHistory([step1,(before3,cycle,"2",after3 with{Fingerprint=cycle.Fingerprint})]) is null&&oldPlan.RerouteHistory([]) is null&&oldPlan.RerouteHistory(Enumerable.Repeat(step1,9).ToArray()) is null,"DIRECTED_HISTORY_BOUNDS");
        Console.WriteLine("MX06_MANAGED_REROUTE_HISTORY_PASS groups=7");
    }
}
