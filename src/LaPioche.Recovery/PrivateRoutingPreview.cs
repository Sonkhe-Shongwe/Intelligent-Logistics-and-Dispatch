// D250: owner-local read-only pilot preview. No network or operational store.
using System.Globalization;
using System.Security.Cryptography;
using System.Text.Json;
using System.Text.RegularExpressions;

internal sealed record PrivateRouteRequest(bool RightsConfirmed,int Profile,int Choice);
internal static class PrivateRoutingPreview
{
    const string TaskId="HEIGIT-PILOT-01", Source="3cd72141b07e8bb4de096d70a45fe943f6d72617";
    internal const string Attribution="© openrouteservice by HeiGIT | Data from OpenStreetMap";
    internal const string Licence="https://creativecommons.org/licenses/by-sa/4.0/";
    const string Underlying="https://www.openstreetmap.org/copyright";
    const string Modification="Selected fields; derived cumulative millimetre index and snap distances; no raw payload";
    const string Disclaimer="Fictional development only; not road legality or navigation advice";
    const int Cap=2097152;
    static readonly string[] Hashes=["fced6adf5c2ec07c900e52a42bb70afead25fdf7830bbf3eb82210485be2d9d1","26d3f35396f92d582fe864e20e6f3ab658c649c6cabb32ab061500797cbc900e","69f2b4e202f8cf5cdeb4bf44f76d8852c05d8db5f20371800fa8eea3b0048349","8e8c1a7cb3d33d69c5a313c662096e72e4e15efdaad132b21ba83022094a2fef","1caad0def79ad151d57e5af85abfcaadcb5abc4ad5b33e4008361cd451f3a3b0","02410709181ba23c0f468ba0015c4ceb823588e4da8676dc7f9da28a8f27d708","af57830f9108ab2b2bfc92ab1d8ac9d27bf12c0ca4835444c1fa03498ba13f2e","803ebfaaf2e7cd034b302a108aac19bc6b80129212649f2b7d65aa59c2a87f8c","c7d52767dd6caae15e78dd5d7ee83d398169a8b792042b73ccfa8306c6f3f63c","1dfae2d96267e9cf80fc34182c77103ef3fcade6901af41697c3d8b96969da86","3fdb77682e71d22473be42557be024b29f644a5d539d10de164bd22ac621d494","24982cd248ac9e740d7f064c32fba736dbdedae88dacd57ab5b62facc46a216c"];
    static readonly double[][] Nodes=[[18.467992,-34.1059306],[18.470195,-34.1066855],[18.4689818,-34.1061502]];
    static readonly int[][] Pairs=[[0,1],[1,0],[0,2],[2,0],[1,2],[2,1]];
    static readonly int[][] Choices=[[0,1],[2,3],[0,4,3],[2,5,1]];
    static readonly string[] Names=["A → B → A","A → C → A","A → B → C → A","A → C → B → A"];
    static readonly double[][][] Probes=[
        [[18.4688612,-34.1068167],[18.4690227,-34.1067989],[18.4690681,-34.1067939],[18.4692296,-34.1067761]],
        [[18.4692245,-34.1068249],[18.4690636,-34.1068456],[18.4690185,-34.1068519],[18.4688579,-34.1068745]]];
    internal sealed record Leg(int Index,decimal DistanceM,decimal DurationS,double[][] Geometry,long[] CumulativeMm,DateTimeOffset Captured,string Engine,string Graph,string Digest);
    internal sealed record Comparison(string Label,decimal Metres,decimal Seconds);
    internal sealed record Preview(string Status,string Attribution,string Licence,string Underlying,string Modification,string Disclaimer,
        DateTimeOffset ExpiresUtc,int Profile,int Choice,string PlanBinding,bool Continuous,Comparison[] Comparisons,Leg[] Legs);
    static void Need(bool value){if(!value)throw new InvalidDataException("PILOT_HOLD");}
    static void Plain(string path,bool directory)
    {
        var a=File.GetAttributes(path);
        Need((a&FileAttributes.ReparsePoint)==0&&((a&FileAttributes.Directory)!=0)==directory);
    }
    static void Fields(JsonElement e,params string[] expected)
    {
        Need(e.ValueKind==JsonValueKind.Object);
        var fields=e.EnumerateObject().Select(x=>x.Name).ToArray();
        Need(fields.Length==expected.Length&&fields.ToHashSet(StringComparer.Ordinal).SetEquals(expected));
    }
    static string S(JsonElement e,string key)=>e.GetProperty(key).GetString()??throw new InvalidDataException("PILOT_HOLD");
    static int I(JsonElement e,string key)=>e.GetProperty(key).GetInt32();
    static DateTimeOffset Stamp(string value)=>DateTimeOffset.ParseExact(value,"yyyy-MM-dd'T'HH:mm:ss'Z'",CultureInfo.InvariantCulture,DateTimeStyles.AssumeUniversal|DateTimeStyles.AdjustToUniversal);
    static (JsonElement Value,string Digest) Read(string root,string name)
    {
        var path=Path.Combine(root,name);Plain(path,false);
        using var stream=new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.Read);
        Need(stream.Length is >0 and <=Cap);
        var bytes=new byte[(int)stream.Length];stream.ReadExactly(bytes);Need(stream.ReadByte()==-1);Plain(path,false);
        using var doc=JsonDocument.Parse(bytes,new JsonDocumentOptions{MaxDepth=32});
        return (doc.RootElement.Clone(),Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant());
    }
    static double[] Point(JsonElement e)
    {
        Need(e.ValueKind==JsonValueKind.Array&&e.GetArrayLength()==2);
        var p=e.EnumerateArray().Select(x=>x.GetDouble()).ToArray();
        Need(p.All(double.IsFinite)&&Math.Abs(p[0])<=180&&Math.Abs(p[1])<=90);return p;
    }
    static (double X,double Y) XY(double[] p)=>((p[0]-18.469)*111195*Math.Cos(-34.1068*Math.PI/180),(p[1]+34.1068)*111195);
    static double Dist((double X,double Y) a,(double X,double Y) b)=>Math.Sqrt((a.X-b.X)*(a.X-b.X)+(a.Y-b.Y)*(a.Y-b.Y));
    static double Segment((double X,double Y) p,(double X,double Y) a,(double X,double Y) b)
    {
        var dx=b.X-a.X;var dy=b.Y-a.Y;var denom=dx*dx+dy*dy;
        var t=denom==0?0:Math.Clamp(((p.X-a.X)*dx+(p.Y-a.Y)*dy)/denom,0,1);
        return Dist(p,(a.X+t*dx,a.Y+t*dy));
    }
    static void Bridge(int i,(double X,double Y)[] path)
    {
        if(i%2==1){
            foreach(var rail in Probes.SelectMany(x=>x.Skip(1).Take(2)).Select(XY))
                for(int k=1;k<path.Length;k++)Need(Segment(rail,path[k-1],path[k])>25);
            return;
        }
        if(i>=4)return;
        var probes=Probes[i/2].Select(XY).ToArray();var sign=i==0?1:-1;
        var hits=new List<(double At,int Index,(double X,double Y) Point)>();
        for(int k=0;k<path.Length-1;k++){
            var u=path[k];var v=path[k+1];
            if((v.X-u.X)*sign<0){
                foreach(var p in probes.Skip(1).Take(2))
                    Need(!(Math.Min(u.X,v.X)<=p.X&&p.X<=Math.Max(u.X,v.X)&&Segment(p,u,v)<=8));
            }
            if((v.X-u.X)*sign<=0)continue;
            for(int j=0;j<4;j++){
                var p=probes[j];
                if((u.X-p.X)*sign<=0&&(v.X-p.X)*sign>0){
                    var t=(p.X-u.X)/(v.X-u.X);var q=(p.X,u.Y+t*(v.Y-u.Y));
                    if(Dist(p,q)<=8)hits.Add((k+t,j,q));
                }
            }
        }
        hits.Sort((a,b)=>a.At.CompareTo(b.At));
        Need(hits.Select(x=>x.Index).SequenceEqual(new[]{0,1,2,3}));
        var first=hits[0];var last=hits[^1];var middle=new List<(double X,double Y)>{first.Point};
        for(int k=(int)Math.Floor(first.At)+1;k<=(int)Math.Floor(last.At);k++)middle.Add(path[k]);
        middle.Add(last.Point);
        Need(middle.All(p=>Segment(p,probes[0],probes[^1])<=8));
        for(int k=1;k<middle.Count;k++)Need((middle[k].X-middle[k-1].X)*sign>=0);
    }
    internal static Leg Validate(int i,JsonElement e,string digest,DateTimeOffset now)
    {
        Fields(e,"schema","index","request_sha256","endpoints","profile","engine","graph","captured","distance_m","duration_s","geometry","cumulative_mm","snap_m","status","attribution","licence","underlying","modification","disclaimer");
        Need(I(e,"schema")==1&&I(e,"index")==i&&S(e,"request_sha256")==Hashes[i]&&S(e,"status")=="Validated bounded pilot only"&&S(e,"attribution")==Attribution&&S(e,"licence")==Licence&&S(e,"underlying")==Underlying&&S(e,"modification")==Modification&&S(e,"disclaimer")==Disclaimer);
        var p=e.GetProperty("profile");Fields(p,"height","width","length","weight","axleload","hazmat");
        Need(p.GetProperty("height").GetDouble()==(i%2==0?2.2:3.5)&&p.GetProperty("width").GetDouble()==2&&p.GetProperty("length").GetDouble()==6&&p.GetProperty("weight").GetDouble()==3.5&&p.GetProperty("axleload").GetDouble()==2&&p.GetProperty("hazmat").ValueKind==JsonValueKind.False);
        var endpoints=e.GetProperty("endpoints").EnumerateArray().Select(Point).ToArray();var pair=Pairs[i/2];
        Need(endpoints.Length==2&&endpoints[0].SequenceEqual(Nodes[pair[0]])&&endpoints[1].SequenceEqual(Nodes[pair[1]]));
        var captured=Stamp(S(e,"captured"));var graph=S(e,"graph");_ = Stamp(graph);var engine=S(e,"engine");
        Need(Regex.IsMatch(engine,@"\A[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\z")&&captured<=now&&now-captured<TimeSpan.FromHours(24));
        var distance=e.GetProperty("distance_m").GetDecimal();var duration=e.GetProperty("duration_s").GetDecimal();
        Need(distance is >0 and <=50000&&duration is >0 and <=86400);
        var g=e.GetProperty("geometry");Need(g.GetArrayLength() is >=2 and <=20000);
        var points=g.EnumerateArray().Select(Point).ToArray();var path=points.Select(XY).ToArray();
        var mm=e.GetProperty("cumulative_mm").EnumerateArray().Select(x=>x.GetInt64()).ToArray();
        Need(mm.Length==points.Length&&mm[0]==0&&mm[^1]==(long)Math.Floor((double)distance*1000+.5));
        var snaps=e.GetProperty("snap_m").EnumerateArray().Select(x=>x.GetDouble()).ToArray();
        Need(snaps.Length==2&&snaps.All(x=>double.IsFinite(x)&&x>=0&&x<=10));
        var s0=Dist(path[0],XY(endpoints[0]));var s1=Dist(path[^1],XY(endpoints[1]));
        Need(s0<=10&&s1<=10&&Math.Abs(snaps[0]-s0)<=.001&&Math.Abs(snaps[1]-s1)<=.001);
        var steps=path.Zip(path.Skip(1),Dist).ToArray();var length=steps.Sum();
        Need(steps.All(x=>x>0)&&length<=50000&&Math.Abs((double)distance-length)<=Math.Max(20,.15*length));
        double walked=0;
        for(int k=1;k<mm.Length;k++){
            walked+=steps[k-1];
            Need(mm[k]>mm[k-1]&&Math.Abs(mm[k]-Math.Floor(walked/length*mm[^1]+.5))<=1);
        }
        Bridge(i,path);return new(i,distance,duration,points,mm,captured,engine,graph,digest);
    }
    internal static Preview Compose(Leg[] all,int profile,int choice,DateTimeOffset now)
    {
        Need(profile is 0 or 1&&choice is >=0 and <4&&all.Length==12&&all.Select((r,i)=>r.Index==i).All(x=>x));
        Need(all.All(x=>x.Engine==all[0].Engine&&x.Graph==all[0].Graph&&x.Captured<=now&&now-x.Captured<TimeSpan.FromHours(24)));
        for(int i=1;i<all.Length;i++)Need(all[i].Captured>=all[i-1].Captured);
        Leg[] Select(int n)=>Choices[n].Select(x=>all[2*x+profile]).ToArray();
        Comparison Total(string label,Leg[] legs)=>new(label,legs.Sum(x=>x.DistanceM),legs.Sum(x=>x.DurationS));
        var comparisons=Enumerable.Range(0,4).Select(n=>Total(Names[n],Select(n))).ToList();
        comparisons.Add(Total("Separate returns (combined)",Select(0).Concat(Select(1)).ToArray()));
        var selected=Select(choice);bool continuous=true;
        for(int i=1;i<selected.Length;i++)continuous&=selected[i-1].Geometry[^1].SequenceEqual(selected[i].Geometry[0]);
        var binding=Convert.ToHexString(SHA256.HashData(JsonSerializer.SerializeToUtf8Bytes(new{contract="D250-preview-v1",profile,choice,order=Choices[choice],records=selected.Select(x=>x.Digest).ToArray()}))).ToLowerInvariant();
        return new("Private pilot estimate",Attribution,Licence,Underlying,Modification,Disclaimer,all.Min(x=>x.Captured).AddHours(24),profile,choice,binding,continuous,comparisons.ToArray(),selected);
    }
    static Preview ReadJournal(string root,int profile,int choice,DateTimeOffset now)
    {
        for(string? p=root;p is not null;p=Path.GetDirectoryName(p))Plain(p,true);
        var expected=new HashSet<string>(StringComparer.Ordinal){"started.json","receipt.json"};
        for(int i=0;i<12;i++)foreach(var prefix in new[]{"grant","claim","record"})expected.Add($"{prefix}-{i:00}.json");
        Need(expected.SetEquals(Directory.EnumerateFileSystemEntries(root).Select(x=>Path.GetFileName(x))));
        var started=Read(root,"started.json").Value;Fields(started,"task","head");Need(S(started,"task")==TaskId&&S(started,"head")==Source);
        var receipt=Read(root,"receipt.json").Value;Fields(receipt,"task","source_sha","code","disposition","attempts_reserved_upper_bound","validated_retained","attribution","licence");
        Need(S(receipt,"task")==TaskId&&S(receipt,"source_sha")==Source&&S(receipt,"code")=="OK"&&S(receipt,"disposition")=="REVIEW_REQUIRED"&&I(receipt,"attempts_reserved_upper_bound")==12&&I(receipt,"validated_retained")==12&&S(receipt,"attribution")==Attribution&&S(receipt,"licence")==Licence);
        var legs=new Leg[12];
        for(int i=0;i<12;i++){
            foreach(var prefix in new[]{"grant","claim"}){
                var e=Read(root,$"{prefix}-{i:00}.json").Value;Fields(e,"task","head","index");
                Need(S(e,"task")==TaskId&&S(e,"head")==Source&&I(e,"index")==i);
            }
            var r=Read(root,$"record-{i:00}.json");legs[i]=Validate(i,r.Value,r.Digest,now);
        }
        Need(expected.SetEquals(Directory.EnumerateFileSystemEntries(root).Select(x=>Path.GetFileName(x))));
        return Compose(legs,profile,choice,now);
    }
    internal static Preview? Load(string publish,PrivateRouteRequest input,DateTimeOffset now)
    {
        if(!input.RightsConfirmed||input.Profile is <0 or >1||input.Choice is <0 or >3)return null;
        try{
            var dir=new DirectoryInfo(Path.GetFullPath(publish));
            var development=dir.Parent;var runtime=development?.Parent;
            if(dir.Name!="publish"||development is null||development.Name!="development"||runtime is null||runtime.Name!=".runtime")return null;
            return ReadJournal(Path.Combine(runtime.FullName,"routing",TaskId),input.Profile,input.Choice,now);
        }catch(Exception e) when(e is IOException or InvalidDataException or UnauthorizedAccessException or JsonException or InvalidOperationException or ArgumentException or FormatException or OverflowException or KeyNotFoundException){return null;}
    }

    // Invented route shapes solely for managed validation tests; never returned
    // by the actual application and never represented as provider evidence.
    static JsonElement Fixture(int i,DateTimeOffset captured,double[][]? geometry=null)
    {
        var pair=Pairs[i/2];var origin=Nodes[pair[0]];var destination=Nodes[pair[1]];
        double[][] points=geometry??(i==0||i==2?[origin,..Probes[i/2],destination]:[origin,[18.4683,-34.1055],destination]);
        var path=points.Select(XY).ToArray();var steps=path.Zip(path.Skip(1),Dist).ToArray();
        var length=steps.Sum();var distance=(decimal)length;
        var total=(long)Math.Floor((double)distance*1000+.5);var mm=new long[points.Length];
        double walked=0;for(int k=1;k<mm.Length;k++){walked+=steps[k-1];mm[k]=(long)Math.Floor(walked/length*total+.5);}
        mm[^1]=total;
        return JsonSerializer.SerializeToElement(new{schema=1,index=i,request_sha256=Hashes[i],endpoints=new[]{origin,destination},
            profile=new{height=i%2==0?2.2:3.5,width=2,length=6,weight=3.5,axleload=2,hazmat=false},engine="10.1.2",graph="2026-12-01T00:00:00Z",
            captured=captured.ToString("yyyy-MM-dd'T'HH:mm:ss'Z'",CultureInfo.InvariantCulture),distance_m=distance,duration_s=distance/10,
            geometry=points,cumulative_mm=mm,snap_m=new[]{Dist(path[0],XY(origin)),Dist(path[^1],XY(destination))},status="Validated bounded pilot only",
            attribution=Attribution,licence=Licence,underlying=Underlying,modification=Modification,disclaimer=Disclaimer});
    }
    // Synthetic data only. Actual private records are never supplied to CI.

    internal static void Checks(Action<bool,string> need)
    {
        var now=Stamp("2026-12-09T07:00:00Z");
        var legs=Enumerable.Range(0,12).Select(i=>{
            var pair=Pairs[i/2];return new Leg(i,100+i,20+i,[Nodes[pair[0]],Nodes[pair[1]]],[0,100000+i],now.AddHours(-1),"1.0.0","G",Hashes[i]);
        }).ToArray();
        var p=Compose(legs,0,2,now);
        need(p.Continuous&&p.Comparisons[2].Metres==314&&p.Comparisons[4].Metres==412,"PILOT_PREVIEW_COST");
        need(p.PlanBinding!=Compose(legs,0,3,now).PlanBinding&&p.PlanBinding!=Compose(legs,1,2,now).PlanBinding,"PILOT_PREVIEW_BINDING");
        var changed=(Leg[])legs.Clone();changed[8]=changed[8] with{Geometry=[[18.4702,-34.10668],Nodes[2]],Digest="changed"};
        need(!Compose(changed,0,2,now).Continuous&&Compose(changed,0,2,now).PlanBinding!=p.PlanBinding,"PILOT_PREVIEW_SNAP_HOLD");
        bool expired=false;try{Compose(legs,0,2,now.AddHours(23));}catch(InvalidDataException){expired=true;}
        need(expired,"PILOT_PREVIEW_EXPIRY");
        need(Load("not-a-publish",new(false,0,0),now) is null&&Load("not-a-publish",new(true,0,0),now) is null,"PILOT_PREVIEW_SCOPE");
        var captured=now.AddHours(-1);
        var validated=Enumerable.Range(0,12).Select(i=>Validate(i,Fixture(i,captured),Hashes[i],now)).ToArray();
        need(Compose(validated,1,3,now).Continuous&&validated.Length==12,"PILOT_PREVIEW_RECORD_VALIDATION");
        bool rejected=false;try{Validate(1,Fixture(1,captured,[Nodes[0],..Probes[0],Nodes[1]]),Hashes[1],now);}catch(InvalidDataException){rejected=true;}
        need(rejected,"PILOT_PREVIEW_HEIGHT_HOLD");
        rejected=false;try{Validate(0,Fixture(0,captured,[Nodes[0],[18.4683,-34.1055],Nodes[1]]),Hashes[0],now);}catch(InvalidDataException){rejected=true;}
        need(rejected,"PILOT_PREVIEW_LOW_CONTROL_HOLD");
        var scratch=Directory.CreateTempSubdirectory("lap-d250-synthetic-");
        try{
            var publish=Path.Combine(scratch.FullName,".runtime","development","publish");Directory.CreateDirectory(publish);
            var root=Path.Combine(scratch.FullName,".runtime","routing",TaskId);Directory.CreateDirectory(root);
            void Put(string name,object data)=>File.WriteAllBytes(Path.Combine(root,name),JsonSerializer.SerializeToUtf8Bytes(data));
            Put("started.json",new{task=TaskId,head=Source});
            Put("receipt.json",new{task=TaskId,source_sha=Source,code="OK",disposition="REVIEW_REQUIRED",attempts_reserved_upper_bound=12,validated_retained=12,attribution=Attribution,licence=Licence});
            for(int i=0;i<12;i++){
                foreach(var prefix in new[]{"grant","claim"})Put($"{prefix}-{i:00}.json",new{task=TaskId,head=Source,index=i});
                Put($"record-{i:00}.json",Fixture(i,captured));
            }
            string[] Digests()=>Directory.GetFiles(root).OrderBy(x=>x,StringComparer.Ordinal).Select(x=>Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(x)))).ToArray();
            var before=Digests();var loaded=Load(publish,new(true,1,3),now);
            need(loaded is not null&&loaded.Continuous&&loaded.Comparisons.Length==5&&before.SequenceEqual(Digests()),"PILOT_PREVIEW_JOURNAL_READ_ONLY");
            need(Load(publish,new(false,1,3),now) is null&&Load(publish,new(true,1,3),now.AddHours(23)) is null,"PILOT_PREVIEW_RIGHTS_AND_AGE");
            Put("record-00.json",new{schema=1});
            need(Load(publish,new(true,1,3),now) is null,"PILOT_PREVIEW_BAD_RECORD");
        }finally{scratch.Delete(true);}
    }
}
