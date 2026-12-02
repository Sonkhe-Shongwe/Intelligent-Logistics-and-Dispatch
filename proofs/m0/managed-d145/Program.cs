using System.Diagnostics;
using System.Security.Cryptography;
using System.Text.Json;

record Evidence(bool Active,bool Credential,bool Inspection,bool Load,bool Fuel);
record Job(int Node,string Id,int Cases,int MassPerCase,int VolumePerCase,int PalletsPerCase,string Tier,int[] Eligible,int Earliest,int Latest,int Service);
record Vehicle(string Id,int Profile,int CaseCap,int MassCap,int VolumeCap,int PalletCap,string Driver,string Trailer,int ShiftEnd,Evidence Evidence);
record Cell(string Status,int? Metres,int? Seconds);
record Fixture(string Schema,bool Synthetic,string Id,string MatrixRevision,string Snapshot,string Rules,string Cost,int Stock,string Lot,int Nodes,int Profiles,Job[] Jobs,Vehicle[] Vehicles,Cell[] Matrix);
record Route(int[] Nodes,int Mask,int Metres,int End,int Cases,int High,int Normal);
static class Program {
 static void Need(bool ok,string code){if(!ok)throw new InvalidOperationException(code);}
 static Fixture Read(string name,string hash,int bytes){
  var data=File.ReadAllBytes(name);
  Need(data.Length==bytes && Convert.ToHexString(SHA256.HashData(data)).ToLowerInvariant()==hash,"FIXTURE_HASH");
  return JsonSerializer.Deserialize<Fixture>(data)??throw new InvalidOperationException("FIXTURE_PARSE");
 }
 static Cell At(Fixture f,int p,int i,int j)=>f.Matrix[(p-1)*f.Nodes*f.Nodes+i*f.Nodes+j];
 static bool Qualified(Vehicle v)=>v.Evidence.Active&&v.Evidence.Credential&&v.Evidence.Inspection&&v.Evidence.Load&&v.Evidence.Fuel;
 static void Shape(Fixture f,bool tiny){
  int n=tiny?6:26,profiles=tiny?1:3;
  Need(f.Schema=="LAP-D145-fixture-v1"&&f.Synthetic&&f.Id==(tiny?"LAP-T1-v1":"LAP-S25-v1")&&f.MatrixRevision==(tiny?"MATRIX-T1-v1":"MATRIX-S25-v1")&&f.Snapshot==(tiny?"T1-v1":"S25-v1")&&f.Rules==(tiny?"RULE-T1-v1":"RULE-S25-v1")&&f.Cost=="DISTANCE-M-v1"&&f.Lot=="SYNTHETIC-LOT-01"&&f.Stock==(tiny?11:62)&&f.Nodes==n&&f.Profiles==profiles&&f.Jobs.Length==n-1&&f.Vehicles.Length==(tiny?2:12)&&f.Matrix.Length==profiles*n*n,"FIXTURE_SHAPE");
  Need(f.Jobs.Sum(j=>j.Cases)==f.Stock && f.Vehicles.Select(v=>v.Id).Distinct().Count()==f.Vehicles.Length&&f.Vehicles.Select(v=>v.Driver).Distinct().Count()==f.Vehicles.Length&&f.Vehicles.Select(v=>v.Trailer).Distinct().Count()==f.Vehicles.Length,"RESOURCES");
  for(int v=0;v<f.Vehicles.Length;v++){
   var x=f.Vehicles[v];int cap=tiny?(v==0?7:3):8+4*(v/4);
   Need(Qualified(x)&&x.Profile==(tiny?1:1+v/4)&&x.CaseCap==cap&&x.MassCap==100*cap&&x.VolumeCap==200*cap&&x.PalletCap==cap&&x.ShiftEnd==(tiny?7200:36000),"VEHICLE_SHAPE");
  }
  for(int i=1;i<n;i++){
   var j=f.Jobs[i-1];int preferred=1+(i-1)/8;
   int[] expected=tiny?(i<=2?new[]{0}:i<=4?new[]{1}:new[]{0,1}):Enumerable.Range(0,12).Where(v=>i==25||1+v/4==preferred||(i%2==1&&1+v/4==preferred%3+1)).ToArray();
   Need(j.Node==i&&j.Id==(tiny?((char)('A'+i-1)).ToString():$"J{i:00}")&&j.Cases==(tiny?new[]{3,4,2,1,1}[i-1]:1+i%4)&&j.MassPerCase==100&&j.VolumePerCase==200&&j.PalletsPerCase==1&&j.Earliest==0&&j.Latest==(tiny||i%2==1?3600:18000)&&j.Service==(tiny?60:120)&&j.Tier==(tiny?(i<=4?"mandatory":"normal"):(i<=5?"mandatory":i<=10?"high":"normal"))&&j.Eligible.SequenceEqual(expected),"JOB_SHAPE");
  }
  int[,] km={{0,4,6,3,5,-1},{4,0,2,8,8,-1},{5,7,0,8,8,-1},{3,8,8,0,2,-1},{4,8,8,5,0,-1},{-1,-1,-1,-1,-1,0}};
  for(int p=1;p<=profiles;p++)for(int i=0;i<n;i++)for(int j=0;j<n;j++){
   var c=At(f,p,i,j); string status;int? metres=null,seconds=null;
   if(i==j){status="VALID";metres=seconds=0;}
   else if(tiny){int k=km[i,j];status=k<0?"UNKNOWN":"VALID";if(k>=0){metres=1000*k;seconds=60*k;}}
   else if(i==25||j==25)status="UNKNOWN";
   else if(p==1&&i==1&&j==3)status="UNREACHABLE";
   else if(p==3&&i==14&&j==12)status="UNSUPPORTED";
   else {status="VALID";metres=1000+100*((17*i+11*j+7*p)%80);seconds=60+(metres+9)/10;}
   Need(c.Status==status&&c.Metres==metres&&c.Seconds==seconds,"DIRECTED_CELL");
  }
 }
 static Route? Evaluate(Fixture f,int v,int[] sequence){
  var x=f.Vehicles[v];if(!Qualified(x))return null;
  int cases=0,kg=0,litres=0,pallets=0,metres=0,end=0,previous=0,mask=0,high=0,normal=0;
  foreach(int node in sequence){
   if(node<=0||node>=f.Nodes||(mask&(1<<(node-1)))!=0)return null;
   Job j=f.Jobs[node-1];if(!j.Eligible.Contains(v))return null;
   Cell c=At(f,x.Profile,previous,node);if(c.Status!="VALID"||c.Metres is null||c.Seconds is null)return null;
   cases+=j.Cases;kg+=j.Cases*j.MassPerCase;litres+=j.Cases*j.VolumePerCase;pallets+=j.Cases*j.PalletsPerCase;
   if(cases>x.CaseCap||kg>x.MassCap||litres>x.VolumeCap||pallets>x.PalletCap)return null;
   metres+=c.Metres.Value;end=Math.Max(end+c.Seconds.Value,j.Earliest);
   if(end>j.Latest)return null;
   end+=j.Service;previous=node;mask|=1<<(node-1);
   high+=j.Tier=="high"?1:0;normal+=j.Tier=="normal"?1:0;
  }
  if(previous!=0){var c=At(f,x.Profile,previous,0);if(c.Status!="VALID"||c.Metres is null||c.Seconds is null)return null;metres+=c.Metres.Value;end+=c.Seconds.Value;}
  return end<=x.ShiftEnd?new Route(sequence,mask,metres,end,cases,high,normal):null;
 }
 static IEnumerable<int[]> OrderedSubsets(int n){
  var path=new List<int>();
  IEnumerable<int[]> Visit(int mask){
   yield return path.ToArray();
   for(int i=1;i<=n;i++)if((mask&(1<<(i-1)))==0){path.Add(i);foreach(var a in Visit(mask|(1<<(i-1))))yield return a;path.RemoveAt(path.Count-1);}
  }
  return Visit(0);
 }
 static object Oracle(Fixture f,string id,int? expected){
  var sw=Stopwatch.StartNew();var seq=OrderedSubsets(f.Jobs.Length).ToArray();Need(seq.Length==326,"ORACLE_ENUMERATION");
  var a=seq.Select(s=>Evaluate(f,0,s)).OfType<Route>().ToArray();
  var b=seq.Select(s=>Evaluate(f,1,s)).OfType<Route>().ToArray();
  int mandatory=f.Jobs.Where(j=>j.Tier=="mandatory").Aggregate(0,(m,j)=>m|(1<<(j.Node-1)));
  int tested=0,feasible=0;Route? bestA=null,bestB=null;
  (int,int,int) best=(int.MaxValue,int.MaxValue,int.MaxValue);
  foreach(var ra in a)foreach(var rb in b){
   tested++;if((ra.Mask&rb.Mask)!=0||((ra.Mask|rb.Mask)&mandatory)!=mandatory||ra.Cases+rb.Cases>f.Stock)continue;
   feasible++;var value=(-ra.High-rb.High,-ra.Normal-rb.Normal,ra.Metres+rb.Metres);
   if(value.CompareTo(best)<0){best=value;bestA=ra;bestB=rb;}
  }
  sw.Stop();Need(sw.Elapsed.TotalSeconds<=5,"ORACLE_SEARCH_BOUND");
  Need(expected.HasValue?bestA!=null&&bestB!=null&&best.Item3==expected.Value:bestA==null,"ORACLE_EXPECTATION_"+id);
  if(id=="base")Need(bestA!.Nodes.SequenceEqual(new[]{1,2})&&bestB!.Nodes.SequenceEqual(new[]{3,4})&&bestA.Cases+bestB.Cases==10&&bestA.End==780&&bestB.End==660&&feasible==4,"BASE_ORACLE");
  return new {id,ordered_subsets_per_vehicle=seq.Length,evaluated_routes=2*seq.Length,eligible_route_counts=new[]{a.Length,b.Length},paired_feasible_route_checks=tested,full_mandatory_feasible_pairs=feasible,status=bestA==null?"INFEASIBLE_FINITE_FIXTURE":"OPTIMAL_EXHAUSTIVE",metres=bestA==null?(int?)null:best.Item3,routes=bestA==null?null:new[]{bestA,bestB},unserved=bestA==null?null:f.Jobs.Where(j=>((bestA.Mask|bestB!.Mask)&(1<<(j.Node-1)))==0).Select(j=>j.Id).ToArray(),search_ms=sw.Elapsed.TotalMilliseconds};
 }
 static Fixture Block(Fixture f,params (int i,int j)[] arcs){var cells=(Cell[])f.Matrix.Clone();foreach(var (i,j) in arcs)cells[i*f.Nodes+j]=new Cell("UNREACHABLE",null,null);return f with{Matrix=cells};}
 static int Main(){
  var sw=Stopwatch.StartNew();long allocations=GC.GetTotalAllocatedBytes(true);
  try{
   var t=Read("T1.json","9ac88d2992c6d5fb9693355574db17bd253214fa1f73b4b05bfb00ee3ebf4919",3173);
   var s=Read("S25.json","a5398b975afd259cb0886f4394d670c517c5c34346eba16e9e478ae7011f5e57",102623);
   Shape(t,true);Shape(s,false);double prep=sw.Elapsed.TotalMilliseconds;
   var cap=(Vehicle[])t.Vehicles.Clone();cap[0]=cap[0] with{CaseCap=6};
   var cases=new[]{Oracle(t,"base",20000),Oracle(Block(t,(1,2)),"blocked_AB",26000),Oracle(t with{Vehicles=cap},"truck_capacity_six",null),Oracle(Block(t,(1,2),(2,1)),"blocked_both_orders",null)};
   var witness=Enumerable.Range(0,12).Select(v=>Evaluate(s,v,new[]{2*v+1,2*v+2})).ToArray();
   Need(witness.All(r=>r!=null)&&witness.Sum(r=>r!.Cases)==60&&witness.SelectMany(r=>r!.Nodes).Order().SequenceEqual(Enumerable.Range(1,24)),"S25_WITNESS");
   using var process=Process.GetCurrentProcess();sw.Stop();Need(sw.Elapsed.TotalSeconds<=10,"WORKER_TARGET");
   Console.WriteLine("LAP_D145_M01_M02_WORKER "+JsonSerializer.Serialize(new{status="M01_M02_REVIEW_REQUIRED",runtime=Environment.Version.ToString(),fixture_hashes_verified=true,tiny_cells=t.Matrix.Length,small_cells=s.Matrix.Length,prep_ms=prep,oracle=cases,witness=new{served=24,cases=60,unserved=new[]{"J25"},metres=witness.Sum(r=>r!.Metres),routes=witness},elapsed_ms=sw.Elapsed.TotalMilliseconds,allocated_bytes=GC.GetTotalAllocatedBytes(true)-allocations,peak_working_set_bytes=process.PeakWorkingSet64,cpu_ms=process.TotalProcessorTime.TotalMilliseconds}));
   return 0;
  }catch(Exception e){Console.WriteLine("LAP_D145_M01_M02_WORKER "+JsonSerializer.Serialize(new{status="HELD",error=e.GetType().Name,message=e.Message}));return 1;}
 }
}
