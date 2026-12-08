// Operational process recovery within the existing isolated Integration CI lane.
using System.Net;
using System.Net.Http.Json;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text.Json;

internal static partial class CiSynthetic
{
    internal static void OperationalProcessScope()
    {
        Scope(false);
        Need(Env("LAP_D203_SYNTHETIC")=="LAP-D218-INTEGRATION"&&Env("LAP_D236_TOKEN_QUERY") is null,"OPERATIONAL_PROCESS_SCOPE");
    }
    static string OperationalProcessLane(string name)
    {
        Need(name is "ops-original" or "ops-restored" or "ops-assisted","OPERATIONAL_PROCESS_LANE");
        var root=Path.Combine(Env("RUNNER_TEMP")??throw new InvalidOperationException("RUNNER_TEMP"),"lap-d205-p1-integration-01");
        var path=Path.Combine(root,"operational-process",name);
        foreach(var dir in new[]{root,Path.Combine(root,"operational-process"),path})
            Need(Directory.Exists(dir)&&(File.GetAttributes(dir)&FileAttributes.ReparsePoint)==0,"OPERATIONAL_PROCESS_ROOT");
        return path;
    }
    static async Task OperationalProcessChecks(string scratch,X509Certificate2 generated,string password)
    {
        OperationalProcessScope();
        var folder=Path.Combine(scratch,"operational-process");
        Need(!Directory.Exists(folder)&&!File.Exists(folder),"OPERATIONAL_PROCESS_EXISTS");
        Directory.CreateDirectory(Path.Combine(folder,"ops-original"));
        Directory.CreateDirectory(Path.Combine(folder,"ops-restored"));
        var original=OperationalProcessLane("ops-original");var restored=OperationalProcessLane("ops-restored");
        var pfxPassword=Convert.ToHexString(RandomNumberGenerator.GetBytes(32));
        var pfx=generated.Export(X509ContentType.Pkcs12,pfxPassword);
        string packet;try{packet=JsonSerializer.Serialize(new{pfx=Convert.ToBase64String(pfx),pfxPassword,password});}
        finally{CryptographicOperations.ZeroMemory(pfx);}
        async Task<T> Read<T>(HttpClient client,string path) where T:class
        {
            using var r=await Send(client,HttpMethod.Get,path,200);
            return await r.Content.ReadFromJsonAsync<T>()??throw new InvalidOperationException("OP_PROCESS_JSON");
        }
        async Task Event(HttpClient client,string token,SimAction a,int status=200,string outcome="committed")
        {
            using var r=await Send(client,HttpMethod.Post,"/api/simulation/W1",status,a,token);
            using var json=JsonDocument.Parse(await r.Content.ReadAsStringAsync());
            Need(json.RootElement.GetProperty("outcome").GetString()==outcome,"OP_PROCESS_EVENT_"+a.kind);
        }
        async Task<int> Start(OwnedChild child,bool fresh)
        {
            var e=await child.Read("READY");
            var pid=e.GetProperty("pid").GetInt32();
            Need(pid==child.Child.Id&&pid!=Environment.ProcessId&&e.GetProperty("fresh").GetBoolean()==fresh,"OP_PROCESS_READY");
            using var client=Client(generated);
            using var health=await Send(client,HttpMethod.Get,"/health",200);
            using var json=JsonDocument.Parse(await health.Content.ReadAsStringAsync());
            Need(json.RootElement.GetProperty("pid").GetInt32()==pid,"OP_PROCESS_HTTP_PID");
            await Status(client,HttpMethod.Get,"/api/simulation/W1",401);
            return pid;
        }
        var plan=Guid.NewGuid().ToString("D");
        SimAction Action(string kind,int tick,int minutes=0,int cases=0,string? reason=null,string? replacement=null)=>
            new(Guid.NewGuid().ToString("D"),kind,plan,minutes,cases,tick,true,reason,replacement);
        var step=Action("advance",0,10);
        var pausedStep=Action("advance",10,5);
        var afterBackup=Action("advance",15,5);
        string orderId,backupId,ticket;int cases,distance,first;
        SimulationData saved,crashState;
        await using(var child=new OwnedChild("ops-original",packet))
        {
            first=await Start(child,true);
            var jar=new CookieContainer();using var client=Client(generated,jar);
            var token=await Login(client,password);
            var planning=await Read<PlanningData>(client,"/api/planning/W1");
            var order=planning.orders.Single(o=>o.source=="NAT-LOC-001"&&o.lot=="LOT-001");orderId=order.id;
            var request=new OptimiseRequest(order.windowStart,order.windowEnd,32,2200,null,null);
            using var response=await Send(client,HttpMethod.Post,"/api/optimise/W1/preview",200,request,token);
            using var parsed=JsonDocument.Parse(await response.Content.ReadAsStringAsync());
            var result=parsed.RootElement.GetProperty("result").Deserialize<OptimiseResult>()??throw new InvalidOperationException("OP_PROCESS_PREVIEW");
            var trip=result.optimised.trips.Single(t=>t.order==orderId);cases=trip.cases;distance=trip.distanceKm;
            await Status(client,HttpMethod.Post,"/api/planning/W1",200,new PlanningAction("publish",plan,null,null,null,cases,orderId,"NAT-TRK-001","NAT-DRV-001",null,trip.start,trip.end,distance,32,2200),token);
            await Event(client,token,Action("start",0,cases:cases));
            await Event(client,token,step);
            await Event(client,token,Action("breakdown",10,reason:"Fictional process recovery hold"));
            await Event(client,token,pausedStep);
            saved=await Read<SimulationData>(client,"/api/simulation/W1");
            var j=saved.journeys.Single();
            Need(saved.tick==15&&j.pausedTick==10&&j.telemetry?.movingMinutes==10&&j.dispatched==cases&&j.delivered==0,"OP_PROCESS_PAUSED");
            var bi=await Read<BiData>(client,"/api/analytics/W1");
            Need(bi.openBreakdowns==1&&bi.stock.Sum(x=>x.cases)==2660&&bi.stock.Where(x=>x.custody=="Transit").Sum(x=>x.cases)==cases,"OP_PROCESS_CUSTODY");
            using var backup=await Send(client,HttpMethod.Post,"/api/simulation/W1/backup",200,new OperationalBackupRequest(true),token);
            var receipt=await backup.Content.ReadFromJsonAsync<OperationalBackupResult>()??throw new InvalidOperationException("OP_PROCESS_BACKUP");
            Need(receipt.status=="verified"&&Guid.TryParseExact(receipt.id,"N",out _),"OP_PROCESS_BACKUP_ID");
            backupId=receipt.id;
            // Commit one more change AFTER the backup, then terminate only our owned child.
            await Event(client,token,afterBackup);
            crashState=await Read<SimulationData>(client,"/api/simulation/W1");
            Need(crashState.tick==20&&crashState.journeys.Single().telemetry?.movingMinutes==10,"OP_PROCESS_AFTER_BACKUP");
            ticket=(jar.GetCookies(new Uri(Origin))["__Host-LapP019"]??throw new InvalidOperationException("OP_PROCESS_TICKET")).Value;
            child.Child.Kill(entireProcessTree:true);
            using var deadline=new CancellationTokenSource(TimeSpan.FromSeconds(15));
            await child.Child.WaitForExitAsync(deadline.Token);
            Need(child.Child.HasExited&&child.Child.ExitCode!=0,"OP_PROCESS_CRASH_EXIT");
        }
        Console.WriteLine("P4_PROCESS_PASS R01_ACTIVE_BREAKDOWN_COMMIT_AND_FORCED_EXIT");
        var backupRoot=Path.Combine(original,"backup-verified-"+backupId);
        var savedDb=Path.Combine(backupRoot,"restored.db");
        var backupHash=FileDigest(savedDb);
        File.Copy(savedDb,Path.Combine(restored,"proof.db"));
        File.Copy(Path.Combine(original,"initialised"),Path.Combine(restored,"initialised"));
        Directory.CreateDirectory(Path.Combine(restored,"keys"));
        foreach(var key in Directory.EnumerateFiles(Path.Combine(original,"keys"),"*.xml"))File.Copy(key,Path.Combine(restored,"keys",Path.GetFileName(key)));
        void Same(SimulationData a,SimulationData b)=>
            Need(a.tick==b.tick&&a.journeys.SequenceEqual(b.journeys)&&a.ready.SequenceEqual(b.ready)&&a.events.SequenceEqual(b.events)&&a.nextBefore==b.nextBefore,"OP_PROCESS_SNAPSHOT_PARITY");
        async Task Complete(HttpClient client,string token,int tick)
        {
            await Event(client,token,Action("handover",tick,cases:cases-1,reason:"Fictional transfer",replacement:"NAT-TRK-002"),409,"handover_custody_mismatch");
            await Event(client,token,Action("handover",tick,cases:cases,reason:"Fictional transfer",replacement:"NAT-TRK-002"));
            var assigned=(await Read<SimulationData>(client,"/api/simulation/W1")).journeys.Single();
            Need(assigned.assignmentVersion==2&&assigned.vehicle=="NAT-TRK-002"&&assigned.originalVehicle=="NAT-TRK-001","OP_PROCESS_HANDOVER");
            await Event(client,token,Action("advance",tick,1440));tick+=1440;
            await Event(client,token,Action("deliver",tick,cases:cases));
            await Event(client,token,Action("leave",tick));
            await Event(client,token,Action("advance",tick,1440));tick+=1440;
            await Event(client,token,Action("close",tick));
            var s=await Read<SimulationData>(client,"/api/simulation/W1");var j=s.journeys.Single();
            var bi=await Read<BiData>(client,"/api/analytics/W1");
            Need(s.tick==tick&&j.stage=="Closed"&&j.delivered==cases&&j.telemetry?.distanceMetres==distance*1000L&&bi.orders.Single(x=>x.id==orderId).delivered==cases&&bi.stock.Sum(x=>x.cases)==2660&&bi.stock.Where(x=>x.custody=="Transit").Sum(x=>x.cases)==0&&bi.openBreakdowns==0,"OP_PROCESS_CLOSURE");
        }
        await using(var child=new OwnedChild("ops-original",packet))
        {
            var pid=await Start(child,false);Need(pid!=first,"OP_PROCESS_NEW_PID");
            var staleJar=new CookieContainer();staleJar.Add(new Uri(Origin),new Cookie("__Host-LapP019",ticket,"/"){Secure=true,HttpOnly=true});
            using(var stale=Client(generated,staleJar))await Status(stale,HttpMethod.Get,"/api/simulation/W1",401);
            using var client=Client(generated);var token=await Login(client,password);
            Same(crashState,await Read<SimulationData>(client,"/api/simulation/W1"));
            await Event(client,token,afterBackup,200,"already_committed");
            await Event(client,token,afterBackup with{minutes=4},409,"operation_conflict");
            await Event(client,token,Action("advance",15,1),409,"clock_changed");
            Same(crashState,await Read<SimulationData>(client,"/api/simulation/W1"));
            Console.WriteLine("P4_PROCESS_PASS R02_NEW_PROCESS_REAUTH_EXACT_REPLAY");
            await Complete(client,token,20);
            await child.Stop();
            Console.WriteLine("P4_PROCESS_PASS R03_RESTART_HANDOVER_CUSTODY_CLOSURE");
        }
        var originalHash=FileDigest(Path.Combine(original,"proof.db"));
        await using(var child=new OwnedChild("ops-restored",packet))
        {
            await Start(child,false);
            using var client=Client(generated);var token=await Login(client,password);
            Same(saved,await Read<SimulationData>(client,"/api/simulation/W1"));
            // The restored snapshot predates the final committed step.
            await Event(client,token,pausedStep,200,"already_committed");
            Same(saved,await Read<SimulationData>(client,"/api/simulation/W1"));
            await Complete(client,token,15);
            await child.Stop();
        }
        Need(FileDigest(Path.Combine(original,"proof.db"))==originalHash&&FileDigest(savedDb)==backupHash,"OP_PROCESS_ISOLATED_ORIGINAL_UNCHANGED");
        Console.WriteLine("P4_PROCESS_PASS R04_ISOLATED_RESTORE_REAUTH_CLOSURE");
        Console.WriteLine("P4_PROCESS_TOTAL groups=4 physical=NOT_RUN offline=NOT_RUN");

        // MX03: isolated optimiser publication through a genuine host restart.
        // Retain all four existing P4 process groups; never reuse their stores.
        Directory.CreateDirectory(Path.Combine(folder,"ops-assisted"));
        string AssistedFacts(PlanningData p,SimulationData s,BiData b)=>JsonSerializer.Serialize(new {
            p.orders,p.plans,p.shifts,p.shipments,p.multiRoutes,s.tick,s.ready,s.journeys,simulationMultiRoutes=s.multiRoutes,b.stock
        });
        async Task<string> ReadAssistedFacts(HttpClient client)=>AssistedFacts(
            await Read<PlanningData>(client,"/api/planning/W1"),
            await Read<SimulationData>(client,"/api/simulation/W1"),
            await Read<BiData>(client,"/api/analytics/W1"));
        async Task<OptimiseResult> Preview(HttpClient client,string token,OptimiseRequest request){
            using var response=await Send(client,HttpMethod.Post,"/api/optimise/W1/preview",200,request,token);
            using var json=JsonDocument.Parse(await response.Content.ReadAsStringAsync());
            Need(json.RootElement.GetProperty("outcome").GetString()=="preview","MX03_PROCESS_PREVIEW_OUTCOME");
            return json.RootElement.GetProperty("result").Deserialize<OptimiseResult>()??throw new InvalidOperationException("MX03_PROCESS_PREVIEW_JSON");
        }
        OptimiseRequest approved;
        string committedFacts,assistedTicket;
        int assistedPid;
        await using(var child=new OwnedChild("ops-assisted",packet)){
            assistedPid=await Start(child,true);
            var jar=new CookieContainer();using var client=Client(generated,jar);
            var token=await Login(client,password);
            var before=await Read<PlanningData>(client,"/api/planning/W1");
            Need(before.plans.Length==0,"MX03_PROCESS_FRESH_PLANS");
            var basis=before.orders.Single(x=>x.source=="NAT-LOC-001"&&x.lot=="LOT-001");
            var input=new OptimiseRequest(basis.windowStart,basis.windowEnd,32,2200,null,null);
            var initialFacts=await ReadAssistedFacts(client);
            var result=await Preview(client,token,input);
            Need(result.optimised.trips.Length>0&&result.optimised.trips.Any(x=>x.order==basis.id),"MX03_PROCESS_FEASIBLE");
            var demand=before.orders.Where(x=>x.status=="Reserved"&&x.cases>x.allocated).ToArray();
            Need(result.optimised.servedCases+result.optimised.unservedCases==demand.Sum(x=>x.cases-x.allocated),"MX03_PROCESS_DEMAND_TOTAL");
            foreach(var order in demand)
                Need(result.optimised.trips.Where(x=>x.order==order.id).Sum(x=>x.cases)+result.optimised.unserved.Where(x=>x.order==order.id).Sum(x=>x.cases)==order.cases-order.allocated,"MX03_PROCESS_DEMAND_BY_ORDER");
            Need(await ReadAssistedFacts(client)==initialFacts,"MX03_PROCESS_PREVIEW_NO_MUTATION");
            approved=input with{fingerprint=result.fingerprint,strategy="optimised"};
            using(var response=await Send(client,HttpMethod.Post,"/api/optimise/W1/publish",200,approved,token)){
                using var json=JsonDocument.Parse(await response.Content.ReadAsStringAsync());
                Need(json.RootElement.GetProperty("outcome").GetString()=="committed","MX03_PROCESS_PUBLISH_OUTCOME");
            }
            var after=await Read<PlanningData>(client,"/api/planning/W1");
            string TripKey(OptimisedTrip t)=>JsonSerializer.Serialize(new{t.order,t.vehicle,t.driver,t.cases,t.start,t.end,t.distanceKm,t.fuelMillilitres,t.fuelCostCents});
            string PlanKey(PlanRow t)=>JsonSerializer.Serialize(new{t.order,t.vehicle,t.driver,t.cases,t.start,t.end,t.distanceKm,t.fuelMillilitres,t.fuelCostCents});
            Need(after.plans.Length==result.optimised.trips.Length&&after.plans.All(x=>x.status=="Published")&&
                 after.plans.Select(PlanKey).OrderBy(x=>x,StringComparer.Ordinal).SequenceEqual(result.optimised.trips.Select(TripKey).OrderBy(x=>x,StringComparer.Ordinal)),"MX03_PROCESS_PUBLISHED_PLAN_PARITY");
            foreach(var order in before.orders){
                var actual=after.orders.Single(x=>x.id==order.id);
                Need(actual.cases==order.cases&&actual.delivered==order.delivered&&actual.allocated==order.allocated+result.optimised.trips.Where(x=>x.order==order.id).Sum(x=>x.cases),"MX03_PROCESS_ALLOCATION_PARITY");
            }
            var sim=await Read<SimulationData>(client,"/api/simulation/W1");
            var bi=await Read<BiData>(client,"/api/analytics/W1");
            Need(sim.tick==0&&sim.journeys.Length==0&&sim.ready.Length==after.plans.Length&&bi.stock.Sum(x=>x.cases)==2660&&bi.stock.Where(x=>x.custody=="Transit").Sum(x=>x.cases)==0,"MX03_PROCESS_NO_AUTO_DEPARTURE");
            committedFacts=await ReadAssistedFacts(client);
            assistedTicket=(jar.GetCookies(new Uri(Origin))["__Host-LapP019"]??throw new InvalidOperationException("MX03_PROCESS_TICKET")).Value;
            await child.Stop();
        }
        Console.WriteLine("MX03_PROCESS_PASS A01_PREVIEW_PUBLICATION_ORACLE");
        await using(var child=new OwnedChild("ops-assisted",packet)){
            var pid=await Start(child,false);Need(pid!=assistedPid,"MX03_PROCESS_NEW_PID");
            var staleJar=new CookieContainer();staleJar.Add(new Uri(Origin),new Cookie("__Host-LapP019",assistedTicket,"/"){Secure=true,HttpOnly=true});
            using(var stale=Client(generated,staleJar))await Status(stale,HttpMethod.Get,"/api/planning/W1",401);
            using var client=Client(generated);var token=await Login(client,password);
            Need(await ReadAssistedFacts(client)==committedFacts,"MX03_PROCESS_RESTART_PARITY");
            using(var response=await Send(client,HttpMethod.Post,"/api/optimise/W1/publish",409,approved,token)){
                using var json=JsonDocument.Parse(await response.Content.ReadAsStringAsync());
                Need(json.RootElement.GetProperty("outcome").GetString()=="candidate_changed","MX03_PROCESS_STALE_PUBLICATION");
            }
            Need(await ReadAssistedFacts(client)==committedFacts,"MX03_PROCESS_DUPLICATE_NO_MUTATION");
            await child.Stop();
        }
        Console.WriteLine("MX03_PROCESS_PASS A02_NEW_PID_REAUTH_DUPLICATE_REJECTION");
        Console.WriteLine("MX03_PROCESS_TOTAL groups=2 physical=NOT_RUN");
        // MX04: after the retained assisted proof, use its isolated store for a distinct resource restart.
        // No new child lane or product transaction changes; all evidence is synthetic.
        string resourceCommitted,legacyCommitted;int resourcePid;
        async Task<string> ResourceFacts(HttpClient client)=>JsonSerializer.Serialize(await Read<ResourceData>(client,"/api/resources/W1"));
        async Task<string> LegacyFacts(HttpClient client)=>JsonSerializer.Serialize(new {
            directory=await Read<DirectoryData>(client,"/api/directory/W1"),
            fleet=await Read<FleetData>(client,"/api/fleet/W1"),
            inventory=await Read<InventoryData>(client,"/api/inventory/W1"),
            planning=await Read<PlanningData>(client,"/api/planning/W1")
        });
        await using(var child=new OwnedChild("ops-assisted",packet)){
            resourcePid=await Start(child,false);
            using var client=Client(generated);var token=await Login(client,password);
            var before=await Read<ResourceData>(client,"/api/resources/W1");
            legacyCommitted=await LegacyFacts(client);
            var driver=before.drivers.Single(x=>x.id=="EMP-06");
            Need(!driver.onDuty&&driver.facilityId=="FAC-03","MX04_PROCESS_DRIVER_BASELINE");
            await Status(client,HttpMethod.Post,"/api/resources/W1",200,new ResourceAction("duty",driver.id,null,true),token);
            var after=await Read<ResourceData>(client,"/api/resources/W1");
            Need(after.drivers.Single(x=>x.id==driver.id).onDuty&&after.drivers.Select(x=>x.id).SequenceEqual(before.drivers.Select(x=>x.id))&&after.vehicles.SequenceEqual(before.vehicles)&&after.maintenance.SequenceEqual(before.maintenance),"MX04_PROCESS_EXACT_RESOURCE_CHANGE");
            Need(after.drivers.Where(x=>x.id!=driver.id).SequenceEqual(before.drivers.Where(x=>x.id!=driver.id))&&await LegacyFacts(client)==legacyCommitted,"MX04_PROCESS_LEGACY_PARITY");
            resourceCommitted=await ResourceFacts(client);
            await child.Stop();
        }
        await using(var child=new OwnedChild("ops-assisted",packet)){
            var pid=await Start(child,false);Need(pid!=resourcePid,"MX04_PROCESS_NEW_PID");
            using var client=Client(generated);await Login(client,password);
            Need(await ResourceFacts(client)==resourceCommitted&&await LegacyFacts(client)==legacyCommitted,"MX04_PROCESS_RESTART_PARITY");
            await child.Stop();
        }
        Console.WriteLine("MX04_PROCESS_PASS R02_RESOURCE_RESTART_LEGACY_PARITY");

    }
}
