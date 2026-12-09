// D259 isolated whole-tour catalogue/rank. No provider, operational allocator or schema.
using System.Security.Cryptography;
using System.Text;

internal sealed record RoadRankCandidate(string Id,RoadTourInput? Input);
internal sealed record RoadRankRow(string Id,string Disposition,RoadTourCost? Cost,string? TourDigest);
internal sealed record RoadRankResult(RoadRankRow[] Rows,RoadRankRow? Selected,bool Complete);

internal static class RoadCandidateRanking
{
    // Exact same context, objective and cost assumptions for every candidate.
    // Missing/unknown coverage holds the whole selection; rejected paths remain explicit.
    internal static RoadRankResult? Rank(RoadIntent context,string[] declared,RoadRankCandidate[] supplied,
        long now,long age,long service,int rate,int price)
    {
        if(context is null||context.Objective is not ("distance" or "duration")||declared is null||supplied is null||
           declared.Length>128||declared.Any(x=>string.IsNullOrEmpty(x)||x.Length>128)||
           declared.Distinct(StringComparer.Ordinal).Count()!=declared.Length||
           supplied.Any(x=>x is null||!declared.Contains(x.Id,StringComparer.Ordinal))||
           supplied.Select(x=>x.Id).Distinct(StringComparer.Ordinal).Count()!=supplied.Length)return null;
        var byId=supplied.ToDictionary(x=>x.Id,StringComparer.Ordinal);
        var rows=new List<RoadRankRow>();
        foreach(var id in declared){
            if(!byId.TryGetValue(id,out var c)||c.Input is null){rows.Add(new(id,"Unknown",null,null));continue;}
            var tour=RoadTourPreparation.Create(c.Input);
            var cost=tour?.Cost(context,now,age,service,rate,price);
            rows.Add(cost is null?new(id,"Rejected",null,null):new(id,"Accepted",cost,tour!.Fingerprint));
        }
        bool complete=rows.All(x=>x.Disposition!="Unknown");
        var accepted=rows.Where(x=>x.Cost is not null);
        var ranked=context.Objective=="distance"?
            accepted.OrderBy(x=>x.Cost!.Millimetres).ThenBy(x=>x.Cost!.DurationTenths):
            accepted.OrderBy(x=>x.Cost!.DurationTenths).ThenBy(x=>x.Cost!.Millimetres);
        return new(rows.ToArray(),complete?ranked.ThenBy(x=>x.Id,StringComparer.Ordinal).FirstOrDefault():null,complete);
    }
}

internal static partial class CiSynthetic
{
    sealed record RefEdge(string Id,char From,char To,long Mm,long Tenths,int Height,int Gross,int Axle,bool Hazmat);
    sealed record RefOpt(long Mm,long Tenths,string Path);
    sealed record RefCase(string Profile,string Stops,RefOpt? Distance,RefOpt? Duration);
    // Exact transcription of independently frozen V8 fixture, not values derived from managed solver.
    static readonly RefEdge[] referenceEdges=[
        new("AB",'A','B',1000000,400,4000,26000,9000,true),
        new("AX",'A','X',700000,100,4000,26000,9000,true),
        new("XB",'X','B',700000,100,4000,26000,9000,true),
        new("BA",'B','A',1300000,300,4000,26000,9000,true),
        new("AC",'A','C',2000000,200,4000,26000,9000,true),
        new("CA",'C','A',1900000,600,4000,26000,9000,true),
        new("BC",'B','C',900000,500,3500,14000,8000,false),
        new("CB",'C','B',1100000,100,3500,14000,8000,false),
        new("BX",'B','X',1000000,200,4000,26000,9000,true),
        new("XC",'X','C',800000,200,4000,26000,9000,true),
    ];
    static readonly RefCase[] referenceCases=[
        new("FIC-RIGID-16-V1","AB",new(1000000,400,"AB"),new(1400000,200,"AX,XB")),
        new("FIC-RIGID-16-V1","AC",new(1500000,300,"AX,XC"),new(2000000,200,"AC")),
        new("FIC-RIGID-16-V1","BA",new(1300000,300,"BA"),new(1300000,300,"BA")),
        new("FIC-RIGID-16-V1","BC",new(1800000,400,"BX,XC"),new(1800000,400,"BX,XC")),
        new("FIC-RIGID-16-V1","CA",new(1900000,600,"CA"),new(1900000,600,"CA")),
        new("FIC-RIGID-16-V1","CB",null,null),
        new("FIC-RIGID-16-V1","ABA",new(2700000,500,"AX,XB,BA"),new(2700000,500,"AX,XB,BA")),
        new("FIC-RIGID-16-V1","ACA",new(3400000,900,"AX,XC,CA"),new(3900000,800,"AC,CA")),
        new("FIC-RIGID-16-V1","ABCA",new(4700000,1400,"AB,BX,XC,CA"),new(4700000,1400,"AB,BX,XC,CA")),
        new("FIC-RIGID-16-V1","ACBA",null,null),
        new("FIC-RIGID-08-V1","AB",new(1000000,400,"AB"),new(1400000,200,"AX,XB")),
        new("FIC-RIGID-08-V1","AC",new(1500000,300,"AX,XC"),new(2000000,200,"AC")),
        new("FIC-RIGID-08-V1","BA",new(1300000,300,"BA"),new(1300000,300,"BA")),
        new("FIC-RIGID-08-V1","BC",new(900000,500,"BC"),new(1800000,400,"BX,XC")),
        new("FIC-RIGID-08-V1","CA",new(1900000,600,"CA"),new(1900000,600,"CA")),
        new("FIC-RIGID-08-V1","CB",new(1100000,100,"CB"),new(1100000,100,"CB")),
        new("FIC-RIGID-08-V1","ABA",new(2700000,500,"AX,XB,BA"),new(2700000,500,"AX,XB,BA")),
        new("FIC-RIGID-08-V1","ACA",new(3400000,900,"AX,XC,CA"),new(3900000,800,"AC,CA")),
        new("FIC-RIGID-08-V1","ABCA",new(3800000,1500,"AB,BC,CA"),new(4200000,1300,"AX,XB,BC,CA")),
        new("FIC-RIGID-08-V1","ACBA",new(3900000,700,"AX,XC,CB,BA"),new(4400000,600,"AC,CB,BA")),
    ];
    static void RoadReferenceRankingChecks()
    {
        var points=new Dictionary<char,DirectedPoint>{{'A',new(28,-26)},{'B',new(28.01,-26)},{'C',new(28,-26.01)},{'X',new(28.02,-26.02)}};
        static bool Control(char n)=>n is 'A' or 'B' or 'C';
        static string PathId(RefEdge[] p)=>string.Join(",",p.Select(e=>e.Id));
        static RefOpt Opt(RefEdge[] p)=>new(p.Sum(e=>e.Mm),p.Sum(e=>e.Tenths),PathId(p));
        static string Digest(string value)=>Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(value))).ToLowerInvariant();
        // Exhaustive simple-state enumeration. Positive costs make repeated identical
        // state unnecessary for either optimum; the independent oracle is label-correcting.
        RefEdge[][] Enumerate(RefCase c,RoadProfileSpec p)
        {
            var results=new List<RefEdge[]>();var path=new List<RefEdge>();
            var seen=new HashSet<(char,string,int)>{(c.Stops[0],"",1)};
            int visits=0;
            void Visit(char node,RefEdge? incoming,int next){
                Need(++visits<10000,"D259_REFERENCE_BUDGET");
                if(next==c.Stops.Length){results.Add(path.ToArray());return;}
                foreach(var e in referenceEdges){
                    if(e.From!=node||e.Height<p.HeightMm||e.Gross<p.GrossKg||e.Axle<p.MaxAxleKg)continue;
                    if(incoming is not null&&e.To==incoming.From&&!(incoming.Id=="AC"&&e.Id=="CA"))continue;
                    int n=next;
                    if(Control(e.To)){if(e.To!=c.Stops[next])continue;n++;}
                    var state=(e.To,e.Id,n);if(!seen.Add(state))continue;
                    path.Add(e);Visit(e.To,e,n);path.RemoveAt(path.Count-1);seen.Remove(state);
                }
            }
            Visit(c.Stops[0],null,1);return results.ToArray();
        }
        RoadTourInput Input(RoadIntent key,RefEdge[] path){
            var legs=new List<RoadLegInput>();var geometry=new List<DirectedPoint>{points[path[0].From]};
            var cumulative=new List<long>{0};long mm=0,t=0;
            foreach(var e in path){
                mm+=e.Mm;t+=e.Tenths;geometry.Add(points[e.To]);cumulative.Add(mm);
                if(Control(e.To)){
                    legs.Add(new(mm,t,geometry.ToArray(),cumulative.ToArray()));
                    geometry=new(){points[e.To]};cumulative=new(){0};mm=0;t=0;
                }
            }
            return new(key,Digest(key.Profile+":"+key.Graph+":"+key.Objective+":"+PathId(path)),1000,legs.ToArray(),"Synthetic reference only");
        }
        int checks=0,candidates=0,held=0,guardDifferences=0;
        foreach(var c in referenceCases){
            var p=RoadCatalogue.Profiles().Single(x=>x.Id==c.Profile);
            var paths=Enumerate(c,p);candidates+=paths.Length;
            var opts=paths.Select(Opt).ToArray();
            foreach(var objective in new[]{"distance","duration"}){
                var expected=objective=="distance"?c.Distance:c.Duration;
                var reference=(objective=="distance"?opts.OrderBy(x=>x.Mm).ThenBy(x=>x.Tenths):
                    opts.OrderBy(x=>x.Tenths).ThenBy(x=>x.Mm)).ThenBy(x=>x.Path,StringComparer.Ordinal).FirstOrDefault();
                Need(reference==expected,"D259_REFERENCE_OPTIMUM_"+c.Profile+"_"+c.Stops+"_"+objective);
                var key=new RoadIntent("REF-"+c.Stops,c.Profile,"D259-FROZEN-REF-1",objective,false,
                    c.Stops.Select(x=>x.ToString()).ToArray(),c.Stops.Select(x=>"REF-"+x).ToArray());
                var supplied=paths.Select(x=>new RoadRankCandidate(PathId(x),Input(key,x))).ToArray();
                var ids=supplied.Select(x=>x.Id).ToArray();
                var rank=RoadCandidateRanking.Rank(key,ids,supplied,2000,1000,190,30,2000);
                Need(rank is {Complete:true}&&rank.Rows.Length==paths.Length,"D259_REFERENCE_COVERAGE");
                foreach(var row in rank!.Rows){
                    var actual=opts.Single(x=>x.Path==row.Id);
                    if(row.Id=="AC,CA"){
                        Need(row.Disposition=="Rejected"&&row.Cost is null,"D259_REFERENCE_REVERSAL_HELD");
                        if(objective=="distance")held++;
                    }else{
                        var ml=(actual.Mm*30+50000)/100000;
                        Need(row.Disposition=="Accepted"&&row.Cost==new RoadTourCost(actual.Mm,actual.Tenths,
                            (actual.Tenths+190+599)/600,ml,(ml*2000+500)/1000)&&row.TourDigest is {Length:64},"D259_REFERENCE_COST");
                    }
                }
                // Reference permits a synthetic AC/CA reversal; the application has no turn admission.
                // Do not alter the frozen expectation or waive the existing geometry guard.
                var safe=expected;
                if(c.Stops=="ACA"&&objective=="duration"){safe=new(3400000,900,"AX,XC,CA");guardDifferences++;}
                Need(safe is null?rank.Selected is null:
                    rank.Selected is not null&&rank.Selected.Id==safe.Path&&rank.Selected.Cost!.Millimetres==safe.Mm&&
                    rank.Selected.Cost.DurationTenths==safe.Tenths,"D259_REFERENCE_GUARDED_RANK");
                if(supplied.Length>0){
                    var missing=RoadCandidateRanking.Rank(key,ids,supplied.Skip(1).ToArray(),2000,1000,190,30,2000);
                    Need(missing is {Complete:false,Selected:null}&&missing.Rows.Any(x=>x.Disposition=="Unknown"),"D259_REFERENCE_MISSING_HELD");
                    Need(RoadCandidateRanking.Rank(key,ids,supplied.Append(supplied[0]).ToArray(),2000,1000,190,30,2000) is null,"D259_REFERENCE_DUPLICATE");
                    var stale=RoadCandidateRanking.Rank(key,ids,supplied,2001,1000,190,30,2000);
                    Need(stale is {Complete:true,Selected:null}&&stale.Rows.All(x=>x.Disposition=="Rejected"),"D259_REFERENCE_STALE");
                    var wrong=RoadCandidateRanking.Rank(key with{Graph="OTHER"},ids,supplied,2000,1000,190,30,2000);
                    Need(wrong is {Complete:true,Selected:null}&&wrong.Rows.All(x=>x.Disposition=="Rejected"),"D259_REFERENCE_GRAPH");
                }
                checks++;
            }
        }
        Need(checks==40&&candidates==28&&held==2&&guardDifferences==2,"D259_REFERENCE_COUNTS");
        Console.WriteLine("D259_REFERENCE_RANK_PASS objectives=40 candidates=28 reversal_held=2 guard_differences=2 operational_admission=false");
    }
}
