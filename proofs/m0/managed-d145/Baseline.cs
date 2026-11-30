using System.Diagnostics;
using System.Security.Cryptography;
using System.Text.Json;

// M03 source-only candidate; frozen synthetic base fixture, no witness input.
record BaselineRoute(int Vehicle,int Profile,int Start,int Return,int[] Nodes,int Metres,int End,int Cases,int Mass,int Volume,int Pallets);
record BaselinePlan(string Method,string Fixture,string MatrixRevision,string Snapshot,string Rules,string Cost,string Lot,string Lock,
    string Status,BaselineRoute[] Routes,string[] Unserved,int Mandatory,int High,int Normal,int Cases,int Metres,
    long Evaluations,double FirstFeasibleMs,double SearchMs);
static class Baseline {
 const long MaxEvaluations=100000;
 static void Need(bool b,string c){if(!b)throw new InvalidOperationException(c);}
 static Fixture Read(string file,string hash){
  byte[] bytes=File.ReadAllBytes(file);
  Need(Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant()==hash,"BASELINE_FIXTURE_HASH");
  return JsonSerializer.Deserialize<Fixture>(bytes)??throw new InvalidOperationException("BASELINE_FIXTURE");
 }
 static Cell Arc(Fixture f,int p,int a,int b)=>f.Matrix[(p-1)*f.Nodes*f.Nodes+a*f.Nodes+b];
 static BaselineRoute? RouteFor(Fixture f,int v,int[] nodes){
  var vehicle=f.Vehicles[v];
  if(!vehicle.Evidence.Active||!vehicle.Evidence.Credential||!vehicle.Evidence.Inspection||!vehicle.Evidence.Load||!vehicle.Evidence.Fuel)return null;
  int prev=0,t=0,m=0,q=0,kg=0,l=0,pal=0;var visited=new HashSet<int>();
  foreach(int n in nodes){
   if(n<1||n>=f.Nodes||!visited.Add(n))return null;
   var j=f.Jobs[n-1];if(j.Node!=n||!j.Eligible.Contains(v))return null;
   var a=Arc(f,vehicle.Profile,prev,n);
   if(a.Status!="VALID"||a.Metres is not int dm||a.Seconds is not int dt||dm<0||dt<0)return null;
   checked{m+=dm;t=Math.Max(t+dt,j.Earliest);q+=j.Cases;kg+=j.Cases*j.MassPerCase;l+=j.Cases*j.VolumePerCase;pal+=j.Cases*j.PalletsPerCase;}
   if(t>j.Latest||q>vehicle.CaseCap||kg>vehicle.MassCap||l>vehicle.VolumeCap||pal>vehicle.PalletCap)return null;
   t=checked(t+j.Service);prev=n;
  }
  if(prev!=0){var a=Arc(f,vehicle.Profile,prev,0);if(a.Status!="VALID"||a.Metres is not int dm||a.Seconds is not int dt||dm<0||dt<0)return null;checked{m+=dm;t+=dt;}}
  return t<=vehicle.ShiftEnd?new(v,vehicle.Profile,0,0,nodes,m,t,q,kg,l,pal):null;
 }
 static int[] Insert(int[] route,int index,int node)=>route.Take(index).Append(node).Concat(route.Skip(index)).ToArray();
 static int Tier(Job j)=>j.Tier switch{"mandatory"=>0,"high"=>1,"normal"=>2,_=>throw new InvalidOperationException("BASELINE_TIER")};
 static BaselinePlan Solve(Fixture f,string method){
  Need(method=="FIFO"||method=="CHEAPEST","BASELINE_METHOD");
  Need(f.Synthetic&&f.Nodes==f.Jobs.Length+1&&f.Vehicles.Select(v=>v.Id).Distinct().Count()==f.Vehicles.Length&&f.Vehicles.Select(v=>v.Driver).Distinct().Count()==f.Vehicles.Length&&f.Vehicles.Select(v=>v.Trailer).Distinct().Count()==f.Vehicles.Length,"BASELINE_BASE_RESOURCES");
  var watch=Stopwatch.StartNew();long eval=0;var routes=Enumerable.Range(0,f.Vehicles.Length).Select(v=>RouteFor(f,v,Array.Empty<int>())??throw new InvalidOperationException("BASELINE_EMPTY")).ToArray();
  int stock=0;var remaining=f.Jobs.OrderBy(Tier).ThenBy(j=>j.Id,StringComparer.Ordinal).ToList();var skipped=new List<Job>();
  double first=-1;int mandatoryTotal=f.Jobs.Count(j=>Tier(j)==0);
  foreach(int tier in new[]{0,1,2}){
   while(remaining.Any(j=>Tier(j)==tier)){
    var group=remaining.Where(j=>Tier(j)==tier).ToArray();
    (int delta,int vehicle,int pos,string id) best=(int.MaxValue,int.MaxValue,int.MaxValue,""); Job? chosen=null;BaselineRoute? candidate=null;
    foreach(var j in (method=="FIFO"?group.Take(1):group)){
     if(stock+j.Cases>f.Stock)continue;
     for(int v=0;v<routes.Length;v++){
      if(!j.Eligible.Contains(v))continue;
      for(int pos=0;pos<=routes[v].Nodes.Length;pos++){
       Need(++eval<=MaxEvaluations&&watch.Elapsed.TotalSeconds<=5,"BASELINE_SEARCH_BOUND");
       var proposed=RouteFor(f,v,Insert(routes[v].Nodes,pos,j.Node));if(proposed is null)continue;
       var key=(proposed.Metres-routes[v].Metres,v,pos,j.Id);
       bool better=chosen is null||key.Item1<best.delta;
       if(!better&&key.Item1==best.delta){
        if(v<best.vehicle)better=true;
        else if(v==best.vehicle){
         if(pos<best.pos)better=true;
         else if(pos==best.pos&&StringComparer.Ordinal.Compare(j.Id,best.id)<0)better=true;
        }
       }
       if(better){best=key;chosen=j;candidate=proposed;}
       if(method=="FIFO"&&chosen is not null)break;
      }
      if(method=="FIFO"&&chosen is not null)break;
     }
    }
    if(chosen is null){if(method=="FIFO"){skipped.Add(group[0]);remaining.Remove(group[0]);}else{skipped.AddRange(group);foreach(var j in group)remaining.Remove(j);}continue;}
    routes[candidate!.Vehicle]=candidate;stock+=chosen.Cases;remaining.Remove(chosen);
    if(first<0&&routes.SelectMany(r=>r.Nodes).Count(n=>Tier(f.Jobs[n-1])==0)==mandatoryTotal)first=watch.Elapsed.TotalMilliseconds;
   }
   if(tier==0&&skipped.Any(j=>Tier(j)==0)){skipped.AddRange(remaining);remaining.Clear();break;}
  }
  var served=routes.SelectMany(r=>r.Nodes).Select(n=>f.Jobs[n-1]).ToArray();
  int mandatory=served.Count(j=>Tier(j)==0),high=served.Count(j=>Tier(j)==1),normal=served.Count(j=>Tier(j)==2);
  watch.Stop();Need(watch.Elapsed.TotalSeconds<=5,"BASELINE_SEARCH_BOUND");
  return new(method,f.Id,f.MatrixRevision,f.Snapshot,f.Rules,f.Cost,f.Lot,"LOCK-S25-v1",mandatory==mandatoryTotal?"CANDIDATE_REVIEW_REQUIRED":"NO_USABLE_INCUMBENT",routes,skipped.Select(j=>j.Id).OrderBy(x=>x,StringComparer.Ordinal).ToArray(),mandatory,high,normal,stock,routes.Sum(r=>r.Metres),eval,first,watch.Elapsed.TotalMilliseconds);
 }
 public static int Main(string[] args){
  try{
   if(args.Length==1&&args[0]=="termination-probe"){Console.WriteLine("OWNED_WORKER_READY");Console.Out.Flush();Thread.Sleep(15000);return 9;}
   var clock=Stopwatch.StartNew();long alloc=GC.GetTotalAllocatedBytes(true);
   var f=Read("S25.json","a5398b975afd259cb0886f4394d670c517c5c34346eba16e9e478ae7011f5e57");
   Need(f.Id=="LAP-S25-v1"&&f.Schema=="LAP-D145-fixture-v1"&&f.Nodes==26&&f.Profiles==3&&f.Jobs.Length==25&&f.Vehicles.Length==12&&f.Matrix.Length==2028,"BASELINE_SCOPE");
   double prep=clock.Elapsed.TotalMilliseconds;var pairs=new List<BaselinePlan[]>();
   for(int i=0;i<3;i++){var first=Solve(f,i==1?"CHEAPEST":"FIFO");var second=Solve(f,i==1?"FIFO":"CHEAPEST");pairs.Add(new[]{first,second});}
   var jobs=(Job[])f.Jobs.Clone();jobs[2]=jobs[2] with{Eligible=Array.Empty<int>()};
   var mass=(Job[])f.Jobs.Clone();mass[1]=mass[1] with{MassPerCase=1000};
   var negatives=new[]{Solve(f with{Jobs=jobs},"CHEAPEST"),Solve(f with{Stock=10},"CHEAPEST"),Solve(f with{Jobs=mass},"CHEAPEST")};
   Need(negatives.All(x=>x.Status=="NO_USABLE_INCUMBENT"),"MANDATORY_NEGATIVE");
   using var process=Process.GetCurrentProcess();clock.Stop();Need(clock.Elapsed.TotalSeconds<=10,"BASELINE_WORKER_TARGET");
   Console.WriteLine("LAP_D145_M03_WORKER "+JsonSerializer.Serialize(new{status="M03_REVIEW_REQUIRED",runtime=Environment.Version.ToString(),fixture_sha256="a5398b975afd259cb0886f4394d670c517c5c34346eba16e9e478ae7011f5e57",prep_ms=prep,pairs,negatives,elapsed_ms=clock.Elapsed.TotalMilliseconds,allocated_bytes=GC.GetTotalAllocatedBytes(true)-alloc,peak_working_set_bytes=process.PeakWorkingSet64,cpu_ms=process.TotalProcessorTime.TotalMilliseconds}));
   return 0;
  }catch(Exception e){Console.WriteLine("LAP_D145_M03_WORKER "+JsonSerializer.Serialize(new{status="HELD",error=e.GetType().Name,message=e.Message}));return 1;}
 }
}
