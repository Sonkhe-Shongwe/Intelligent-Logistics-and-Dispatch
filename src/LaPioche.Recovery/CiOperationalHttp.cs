using System.Net;
using System.Net.Http.Json;
using System.Security.Cryptography.X509Certificates;
using System.Text.Json;

internal static partial class CiSynthetic
{
    static async Task OperationalHttpChecks(string scratch,string fixture,string web,X509Certificate2 cert,string password)
    {
        Scope(false);
        Need(Env("LAP_D203_SYNTHETIC")=="LAP-D218-INTEGRATION","HTTP_SCOPE");
        var root=Path.Combine(scratch,"operational-http");Directory.CreateDirectory(root);
        var paths=new[]{"inventory","resources","planning","geography","simulation","analytics"};
        string? plan=null;string? orderId=null;string? oldTicket=null;
        int delivered=0;
        Environment.SetEnvironmentVariable("LAP_P019_EPHEMERAL_PASSWORD",password);
        Need(await Program.RunHost(root,fixture,web,Port,cert,async(store,keys)=>{
            var jar=new CookieContainer();
            using var client=Client(cert,jar);
            async Task<T> Read<T>(string path) where T:class{
                using var response=await Send(client,HttpMethod.Get,path,200);
                return await response.Content.ReadFromJsonAsync<T>()??throw new InvalidOperationException("HTTP_JSON "+path);
            }
            async Task Post(string path,object body,int expected,string? token,bool origin=true){
                await Status(client,HttpMethod.Post,path,expected,body,token,origin);
            }
            using(var shell=await Send(client,HttpMethod.Get,"/",200)){
                var html=await shell.Content.ReadAsStringAsync();
                Need(html.Contains("data-inventory-enabled=\"true\""),"H01_SHELL");
                Need(html.Contains("Basemap: unavailable")&&!html.Contains("Basemap: on demand")&&html.Contains("Routing: unavailable"),"H01_MAP_DISABLED_LABEL");
                Need(shell.Headers.TryGetValues("Content-Security-Policy",out var csp)&&csp.Single().Contains("connect-src 'self'"),"H01_CSP");
            }
            foreach(var route in paths)await Status(client,HttpMethod.Get,"/api/"+route+"/W1",401);
            await Status(client,HttpMethod.Get,"/api/map/status",401);
            await Status(client,HttpMethod.Get,"/map-provider/planet",401);
            await Post("/api/simulation/W1",new {kind="advance"},401,null);
            var token=await Login(client,password,true);
            Need(keys(),"H01_KEYS");
            using(var map=await Send(client,HttpMethod.Get,"/api/map/status",200)){
                using var data=JsonDocument.Parse(await map.Content.ReadAsStringAsync());
                Need(!data.RootElement.GetProperty("provider").GetBoolean(),"H01_MAP_PROVIDER_DISABLED");
            }
            await Status(client,HttpMethod.Get,"/map-provider/planet",503);
            foreach(var route in paths)await Status(client,HttpMethod.Get,"/api/"+route+"/W2",404);
            await Status(client,HttpMethod.Get,"/api/directory/W2",403);
            var before=await Read<BiData>("/api/analytics/W1");
            Need(before.orders.Length==16&&before.stock.Sum(x=>x.cases)==2660,"H01_DATA");
            Console.WriteLine("P5_HTTP_PASS H01_AUTH_SCOPE_SHELL");
            var initial=await Read<PlanningData>("/api/planning/W1");
            var order=initial.orders.Single(x=>x.source=="NAT-LOC-001"&&x.lot=="LOT-001");orderId=order.id;
            var request=new OptimiseRequest(order.windowStart,order.windowEnd,32,2200,null,null);
            await Post("/api/optimise/W1/preview",request,403,null);
            await Post("/api/optimise/W1/preview",request,403,token,false);
            await Post("/api/simulation/W1",new SimAction(Guid.NewGuid().ToString("D"),"advance",null,10,0,0,true,null),403,null);
            Need((await Read<SimulationData>("/api/simulation/W1")).tick==0&&(await Read<PlanningData>("/api/planning/W1")).plans.Length==0,"H02_NO_MUTATION");
            Console.WriteLine("P5_HTTP_PASS H02_CSRF_AND_ORIGIN_DENIAL");
            // MX04: real role revocation and resource-specific denial/validation, no synthetic UI response.
            var resourceBefore=await Read<ResourceData>("/api/resources/W1");
            var directoryBefore=await Read<DirectoryData>("/api/directory/W1");
            Need(resourceBefore.drivers.All(x=>directoryBefore.facilities.Any(f=>f.id==x.facilityId&&f.name==x.facility))&&
                 resourceBefore.drivers.Single(x=>x.id=="EMP-04").facilityId=="FAC-01","MX04_DRIVER_FACILITY_KEYS");
            var resourceFacts=JsonSerializer.Serialize(resourceBefore);
            var edit=new ResourceAction("maintenance_start","VEH-01","Synthetic inspection",null);
            await Post("/api/resources/W1",edit,403,null);
            await Post("/api/resources/W1",edit,403,token,false);
            WriterGrant(root,false);
            try{
                await Status(client,HttpMethod.Get,"/api/resources/W1",403);
                await Post("/api/resources/W1",edit,403,token);
            }finally{WriterGrant(root,true);}
            token=await Login(client,password);
            Need(JsonSerializer.Serialize(await Read<ResourceData>("/api/resources/W1"))==resourceFacts,"MX04_ROLE_DENIAL_NO_MUTATION");
            async Task ResourceEvent(ResourceAction body,int status,string outcome){
                using var response=await Send(client,HttpMethod.Post,"/api/resources/W1",status,body,token);
                using var json=JsonDocument.Parse(await response.Content.ReadAsStringAsync());
                Need(json.RootElement.GetProperty("outcome").GetString()==outcome,"MX04_RESOURCE_VALIDATION");
            }
            await ResourceEvent(edit with{description=""},400,"invalid_input");
            await ResourceEvent(edit with{target="VEH-03"},409,"inactive_or_unknown");
            await ResourceEvent(new ResourceAction("duty","EMP-04",null,null),400,"invalid_input");
            await ResourceEvent(new ResourceAction("available","VEH-04",null,null),409,"maintenance_open");
            Need(JsonSerializer.Serialize(await Read<ResourceData>("/api/resources/W1"))==resourceFacts,"MX04_INVALID_RESOURCE_NO_MUTATION");
            await ResourceEvent(edit,200,"committed");
            var inMaintenance=await Read<ResourceData>("/api/resources/W1");
            Need(inMaintenance.vehicles.Single(x=>x.id=="VEH-01").availability=="Maintenance"&&inMaintenance.maintenance.Count(x=>x.vehicle=="VEH-01"&&x.closedUtc is null)==1,"MX04_MAINTENANCE_OPEN");
            await ResourceEvent(edit,409,"maintenance_open");
            await ResourceEvent(new ResourceAction("maintenance_complete","VEH-01",null,null),200,"committed");
            var completed=await Read<ResourceData>("/api/resources/W1");
            Need(completed.vehicles.Single(x=>x.id=="VEH-01").availability=="Unavailable"&&completed.maintenance.Single(x=>x.vehicle=="VEH-01").closedUtc is not null,"MX04_EXPLICIT_RELEASE_REQUIRED");
            await ResourceEvent(new ResourceAction("available","VEH-01",null,null),200,"committed");
            Need((await Read<ResourceData>("/api/resources/W1")).vehicles.Single(x=>x.id=="VEH-01").availability=="Available","MX04_EXPLICIT_RELEASE");
            Console.WriteLine("MX04_HTTP_PASS R01_ROLE_VALIDATION_AND_MAINTENANCE");

            using var preview=await Send(client,HttpMethod.Post,"/api/optimise/W1/preview",200,request,token);
            using var parsed=JsonDocument.Parse(await preview.Content.ReadAsStringAsync());
            var alternative=parsed.RootElement.GetProperty("result").Deserialize<OptimiseResult>()??throw new InvalidOperationException("H03_PREVIEW_JSON");
            Need(alternative.optimised.servedCases==360&&!alternative.optimised.bounded,"H03_PREVIEW");
            var trip=alternative.optimised.trips.Single(x=>x.order==order.id);
            plan=Guid.NewGuid().ToString("D");delivered=trip.cases;
            var publish=new PlanningAction("publish",plan,null,null,null,trip.cases,order.id,"NAT-TRK-001","NAT-DRV-001",null,trip.start,trip.end,trip.distanceKm,32,2200);
            await Post("/api/planning/W1",publish,200,token);
            await Post("/api/optimise/W1/publish",request with{fingerprint=alternative.fingerprint,strategy="optimised"},409,token);
            Need((await Read<PlanningData>("/api/planning/W1")).plans.Length==1,"H03_PLAN");
            Console.WriteLine("P5_HTTP_PASS H03_PUBLICATION_STALE_PREVIEW");
            SimAction Event(string kind,int tick,int minutes=0,int cases=0)=>new(Guid.NewGuid().ToString("D"),kind,plan,minutes,cases,tick,true,null);
            await Post("/api/simulation/W1",Event("start",0,cases:trip.cases),200,token);
            var advance=Event("advance",0,1440);
            await Post("/api/simulation/W1",advance,200,token);
            await Post("/api/simulation/W1",advance,200,token);
            await Post("/api/simulation/W1",advance with{minutes=1439},409,token);
            var snapshot=await Read<SimulationData>("/api/simulation/W1");
            Need(snapshot.tick==1440&&snapshot.journeys.Single().stage=="At customer","H04_REPLAY");
            await Post("/api/simulation/W1",Event("deliver",1440,cases:trip.cases),200,token);
            await Post("/api/simulation/W1",Event("leave",1440),200,token);
            await Post("/api/simulation/W1",Event("advance",1440,1440),200,token);
            await Post("/api/simulation/W1",Event("close",2880),200,token);
            Need((await Read<SimulationData>("/api/simulation/W1")).journeys.Single().stage=="Closed","H04_CLOSED");
            await Status(client,HttpMethod.Get,"/api/simulation/W1/replay?before=0",400);
            Need((await Read<SimReplay>("/api/simulation/W1/replay")).events.Length>0,"H04_REPLAY_READ");
            Console.WriteLine("P5_HTTP_PASS H04_JOURNEY_REPLAY_CUSTODY");
            var cost=new CostInput(Guid.NewGuid().ToString("D"),plan,0,60,12000,5000,100,0,true);
            await Post("/api/analytics/W1/cost",cost,200,token);
            await Post("/api/analytics/W1/cost",cost,200,token);
            await Post("/api/analytics/W1/cost",cost with{id=Guid.NewGuid().ToString("D")},409,token);
            var bi=await Read<BiData>("/api/analytics/W1");
            Need(bi.orders.Single(x=>x.id==order.id).delivered==trip.cases&&bi.costVersions.Length==1&&bi.stock.Sum(x=>x.cases)==2660&&bi.stock.Where(x=>x.custody=="Transit").Sum(x=>x.cases)==0,"H05_ANALYTICS");
            await Post("/api/simulation/W1/backup",new OperationalBackupRequest(false),400,token);
            using(var backup=await Send(client,HttpMethod.Post,"/api/simulation/W1/backup",200,new OperationalBackupRequest(true),token)){
                var receipt=await backup.Content.ReadFromJsonAsync<OperationalBackupResult>();
                Need(receipt?.status=="verified","H05_BACKUP");
            }
            Console.WriteLine("P5_HTTP_PASS H05_ANALYTICS_COST_BACKUP");
            oldTicket=jar.GetCookies(new Uri(Origin))["__Host-LapP019"]?.Value;
            Need(oldTicket is not null,"H06_TICKET");
            await Status(client,HttpMethod.Post,"/logout",204,null,token);
            foreach(var route in paths)await Status(client,HttpMethod.Get,"/api/"+route+"/W1",401);
            using var stale=Client(cert,new CookieContainer());
            // Old cookie retained in memory only, never logged.
            var staleJar=new CookieContainer();staleJar.Add(new Uri(Origin),new Cookie("__Host-LapP019",oldTicket!,"/"){Secure=true,HttpOnly=true});
            using var copied=Client(cert,staleJar);
            await Status(copied,HttpMethod.Get,"/api/analytics/W1",401);
            Console.WriteLine("P5_HTTP_PASS H06_LOGOUT_REVOCATION");
        },operationalSynthetic:true)==0,"HTTP_HOST_EXIT");
        Need(await Program.RunHost(root,fixture,web,Port,cert,async(store,keys)=>{
            using var client=Client(cert);
            await Login(client,password);
            using var response=await Send(client,HttpMethod.Get,"/api/analytics/W1",200);
            var bi=await response.Content.ReadFromJsonAsync<BiData>()??throw new InvalidOperationException("H07_JSON");
            Need(keys()&&bi.orders.Single(x=>x.id==orderId).delivered==delivered&&bi.trips.Single(x=>x.id==plan).closed&&bi.costVersions.Single().plan==plan&&bi.stock.Sum(x=>x.cases)==2660,"H07_PERSISTENCE");
            Console.WriteLine("P5_HTTP_PASS H07_HOST_REOPEN");
        },operationalSynthetic:true)==0,"HTTP_REOPEN_EXIT");
        Console.WriteLine("P5_HTTP_TOTAL checks=7 physical=NOT_RUN browser=NOT_RUN independent_process=NOT_RUN");
    }
}
