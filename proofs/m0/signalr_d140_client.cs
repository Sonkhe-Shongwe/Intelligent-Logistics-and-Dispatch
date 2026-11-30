using System.Net;
using System.Net.Http.Json;
using System.Collections.Concurrent;
using System.Security.Cryptography;
using System.Text.Json;
using System.Runtime.InteropServices;
using Microsoft.AspNetCore.SignalR;
using Microsoft.AspNetCore.SignalR.Client;
using Microsoft.AspNetCore.Http.Connections;
sealed record LoginBody(string Username,string Password);
sealed class Browser:IDisposable {
    public readonly CookieContainer Cookies=new();
    public readonly HttpClient Http;
    public readonly Uri Base;
    public Browser(Uri url,string thumb,bool useCookies=true) {
        Base=url;
        var h=new HttpClientHandler { AllowAutoRedirect=false, UseProxy=false, UseCookies=useCookies, CookieContainer=Cookies };
        h.ServerCertificateCustomValidationCallback=(req,cert,_,_)=>req.RequestUri?.Host=="127.0.0.1" && cert?.GetCertHashString(HashAlgorithmName.SHA256)==thumb;
        Http=new HttpClient(h){BaseAddress=url,Timeout=TimeSpan.FromSeconds(10)};
    }
    public async Task<string> Token() {
        using var r=await Http.GetAsync("/csrf"); Proof.Check((int)r.StatusCode==200,"Token endpoint");
        using var j=JsonDocument.Parse(await r.Content.ReadAsStringAsync());
        return j.RootElement.GetProperty("token").GetString()??throw new InvalidOperationException("No token");
    }
    public async Task<HttpResponseMessage> Post(string path,object body,string? token,string? origin=null) {
        using var req=new HttpRequestMessage(HttpMethod.Post,path){Content=JsonContent.Create(body)};
        if(token!=null)req.Headers.TryAddWithoutValidation("X-Lap-CSRF",token);
        if(origin!=null)req.Headers.TryAddWithoutValidation("Origin",origin);
        return await Http.SendAsync(req);
    }
    public async Task<int> Get(string path) { using var r=await Http.GetAsync(path);return (int)r.StatusCode; }
    public string Session()=>Cookies.GetCookies(Base)["__Host-LapProof"]?.Value??throw new InvalidOperationException("Missing session cookie");
    public void Dispose()=>Http.Dispose();
}
sealed class ProofFailure(string message):Exception(message) { }
static class Proof {
    const string Cookie="__Host-LapProof";
    static Uri url=null!; static string thumb="",epoch="";
    static bool cookieFlags=false;
    static readonly List<object> Cases=new();
    public static void Check(bool b,string m){if(!b)throw new ProofFailure(m);}
    static object SafeException(Exception e){
        var chain=new List<object>();
        for(Exception? p=e;p!=null&&chain.Count<6;p=p.InnerException)chain.Add(new{type=p.GetType().Name,hresult=p.HResult,http_request_error=p is HttpRequestException he?he.HttpRequestError.ToString():null});
        return chain;
    }
    static async Task<int> Login(Browser c,string name,string password,bool flags=false) {
        using var r=await c.Post("/login",new LoginBody(name,password),await c.Token());
        if(flags && (int)r.StatusCode==204){
            var raw=r.Headers.TryGetValues("Set-Cookie",out var headers)?headers.SingleOrDefault(s=>s.StartsWith(Cookie+"=",StringComparison.Ordinal)):null;
            cookieFlags=raw!=null&&raw.Contains("; secure",StringComparison.OrdinalIgnoreCase)&&raw.Contains("; httponly",StringComparison.OrdinalIgnoreCase)&&raw.Contains("samesite=strict",StringComparison.OrdinalIgnoreCase)&&raw.Contains("path=/",StringComparison.OrdinalIgnoreCase)&&!raw.Contains("domain=",StringComparison.OrdinalIgnoreCase);
        }
        return (int)r.StatusCode;
    }
    static async Task Case(string id,Func<Task> test) {
        var sw=System.Diagnostics.Stopwatch.StartNew();
        try{await test();Cases.Add(new{id,status="PASS",elapsed_ms=sw.Elapsed.TotalMilliseconds});}
        catch(Exception e){Cases.Add(new{id,status="FAIL",elapsed_ms=sw.Elapsed.TotalMilliseconds,error_type=e.GetType().Name,assertion=e is ProofFailure?e.Message:null,exception_chain=SafeException(e)});throw;}
    }
    static HubConnection Connect(Browser browser) {
        return new HubConnectionBuilder().WithUrl(new Uri(url,"/transport"),o=>{
            o.Transports=HttpTransportType.WebSockets;
            o.Cookies=browser.Cookies;
            o.HttpMessageHandlerFactory=handler=>{
                if(handler is not HttpClientHandler h)throw new ProofFailure("Unexpected HTTP handler");
                h.UseProxy=false;h.AllowAutoRedirect=false;
                h.ServerCertificateCustomValidationCallback=(req,c,_,_)=>req.RequestUri?.Host=="127.0.0.1"&&c?.GetCertHashString(HashAlgorithmName.SHA256)==thumb;
                return h;
            };
            o.WebSocketConfiguration=ws=>{ws.Proxy=null;ws.RemoteCertificateValidationCallback=(_,c,_,_)=>c?.GetCertHashString(HashAlgorithmName.SHA256)==thumb;};
        }).Build();
    }

    public static async Task<int> Main(string[] args){
        string digest="";long finalCount=0;bool raceVerified=false;
        try {
            Check(Environment.GetEnvironmentVariable("LAP_D140_RUNTIME")=="APPROVED"&&args.Length==1&&OperatingSystem.IsWindows()&&RuntimeInformation.ProcessArchitecture==Architecture.X64&&Environment.Version.ToString()=="10.0.15","Exact runtime");
            using var ready=JsonDocument.Parse(File.ReadAllText(args[0]));
            url=new Uri(ready.RootElement.GetProperty("url").GetString()!);thumb=ready.RootElement.GetProperty("thumb").GetString()!;epoch=ready.RootElement.GetProperty("epoch").GetString()!;
            Check(url.Scheme=="https"&&url.Host=="127.0.0.1"&&url.Port>0&&url.AbsolutePath=="/"&&url.UserInfo==""&&url.Query==""&&url.Fragment==""&&thumb.Length==64&&epoch=="SIM-T1-v1:W1:R1:1","Loopback binding");
            using var manager=new Browser(url,thumb);using var dispatcher=new Browser(url,thumb);using var anonymous=new Browser(url,thumb);
            Check(await Login(manager,"manager-proof",Environment.GetEnvironmentVariable("LAP_D140_MANAGER")??"",true)==204&&cookieFlags,"Authenticated secure cookie");
            Check(await Login(dispatcher,"dispatcher-proof",Environment.GetEnvironmentVariable("LAP_D140_DISPATCHER")??"")==204,"Other workspace authenticated");
            await using var connection=Connect(manager);await using var other=Connect(dispatcher);await using var unauth=Connect(anonymous);
            using var limit=new CancellationTokenSource(TimeSpan.FromSeconds(100));var ct=limit.Token;
            var live=new ConcurrentQueue<string>();using var sub=connection.On<string>("FactPage",p=>live.Enqueue(p));
            long cursor=0;var projected=new SortedDictionary<long,(string Id,string Payload)>();
            void Apply(JsonElement facts){foreach(var f in facts.EnumerateArray()){
                long n=f.GetProperty("Cursor").GetInt64();string id=f.GetProperty("Id").GetString()!,payload=f.GetProperty("Payload").GetString()!;
                if(projected.TryGetValue(n,out var prior)){Check(prior==(id,payload),"Duplicate mismatch");continue;}
                Check(n==cursor+1,"Projection gap");projected.Add(n,(id,payload));cursor=n;
            }}
            async Task<string> Subscribe(HubConnection c,string workspace,long after,string e,bool race=false,bool expire=false)=>await c.InvokeAsync<string>("Subscribe",workspace,after,e,race,expire,ct);
            await Case("S09-01-authenticated-snapshot",async()=>{
                await connection.StartAsync(ct);Check(connection.State==HubConnectionState.Connected,"WebSocket connection");
                using var p=JsonDocument.Parse(await Subscribe(connection,"W1",0,"old"));var j=p.RootElement;
                Check(j.GetProperty("SnapshotRequired").GetBoolean(),"Initial snapshot");
                Apply(j.GetProperty("Snapshot").GetProperty("Facts"));Check(cursor==j.GetProperty("Watermark").GetInt64()&&cursor==10,"Initial watermark");
            });
            long before=cursor;
            await Case("S09-02-disconnect-and-gap",async()=>{
                await connection.StopAsync(ct);Check(connection.State==HubConnectionState.Disconnected,"Actual disconnect");
                using var r=await manager.Post("/proof/advance",new{},await manager.Token());Check((int)r.StatusCode==204,"Advance while disconnected");
                await connection.StartAsync(ct);
                using var p=JsonDocument.Parse(await Subscribe(connection,"W1",before,epoch));var j=p.RootElement;
                Check(!j.GetProperty("SnapshotRequired").GetBoolean(),"Expected delta");var facts=j.GetProperty("Facts");
                Check(facts.EnumerateArray().Select(x=>x.GetProperty("Id").GetString()).SequenceEqual(new[]{"E12","E13"}),"Exact missed facts");
                Apply(facts);Apply(facts);Check(cursor==before+2,"Catch-up and duplicate");
            });
            await Case("S09-03-live-and-duplicate",async()=>{
                var prior=projected.ToArray();long last=cursor;
                using var p=JsonDocument.Parse(await Subscribe(connection,"W1",0,"old",true));var j=p.RootElement;
                Check(j.GetProperty("SnapshotRequired").GetBoolean()&&j.GetProperty("Watermark").GetInt64()==last,"Snapshot captured before live publish");
                for(int i=0;i<100&&live.Count<2;i++)await Task.Delay(50,ct);
                Check(live.Count==2,"Two actual buffered live messages before applying snapshot");
                projected.Clear();cursor=0;Apply(j.GetProperty("Snapshot").GetProperty("Facts"));
                Check(prior.SequenceEqual(projected)&&cursor==last,"Snapshot exact at watermark");
                while(live.TryDequeue(out var msg)){using var q=JsonDocument.Parse(msg);var facts=q.RootElement.GetProperty("Facts");
                    Check(facts.GetArrayLength()==1&&facts[0].GetProperty("Id").GetString()=="E14","Live E14");Apply(facts);}
                Check(cursor==last+1,"Race buffered duplicate applied once");raceVerified=true;
            });
            await Case("S09-04-expired-cursor-resync",async()=>{
                var prior=projected.ToArray();using var p=JsonDocument.Parse(await Subscribe(connection,"W1",0,epoch,false,true));var j=p.RootElement;
                Check(j.GetProperty("SnapshotRequired").GetBoolean(),"Expired cursor full resync");projected.Clear();cursor=0;
                Apply(j.GetProperty("Snapshot").GetProperty("Facts"));Check(prior.SequenceEqual(projected)&&cursor==13,"Full projection");
            });
            await Case("S09-05-workspace-denial",async()=>{
                await other.StartAsync(ct);bool denied=false;try{await Subscribe(other,"W1",0,epoch);}catch(HubException){denied=true;}Check(denied,"Other workspace denied");
                denied=false;try{await Subscribe(connection,"W2",0,epoch);}catch(HubException){denied=true;}Check(denied,"Forged workspace denied");
            });
            await Case("S09-06-anonymous-denial",async()=>{
                bool denied=false;try{await unauth.StartAsync(ct);}catch(HttpRequestException e) when(e.StatusCode==HttpStatusCode.Unauthorized){denied=true;}Check(denied&&unauth.State==HubConnectionState.Disconnected,"Anonymous denied");
            });
            await Case("S09-07-durable-read-only",async()=>{
                using var r=await manager.Http.GetAsync("/proof/final",ct);Check(r.StatusCode==HttpStatusCode.OK,"Final independent store read");
                using var j=JsonDocument.Parse(await r.Content.ReadAsStringAsync(ct));var x=j.RootElement;
                finalCount=x.GetProperty("count").GetInt64();digest=x.GetProperty("digest").GetString()!;
                Check(finalCount==13&&cursor==13&&projected.Count==13&&x.GetProperty("identity_facts").GetInt64()==0&&digest.Length==64,"Durable count");
                using var p=JsonDocument.Parse(x.GetProperty("page").GetString()!);
                Check(p.RootElement.GetProperty("Facts").EnumerateArray().All(f=>projected[f.GetProperty("Cursor").GetInt64()]==(f.GetProperty("Id").GetString()!,f.GetProperty("Payload").GetString()!)),"Exact ordered projection");
                await connection.StopAsync(ct);await other.StopAsync(ct);
            });
        }catch(Exception e){if(Cases.Count==0||Cases.All(x=>(string?)x.GetType().GetProperty("status")?.GetValue(x)=="PASS"))Cases.Add(new{id="PRECONDITION",status="FAIL",error_type=e.GetType().Name,assertion=e is ProofFailure?e.Message:null,exception_chain=SafeException(e)});}
        bool ok=Cases.Count==7&&Cases.All(x=>(string?)x.GetType().GetProperty("status")?.GetValue(x)=="PASS")&&raceVerified;
        Console.WriteLine(JsonSerializer.Serialize(new{status=ok?"PASS":"FAIL",cases=Cases,transport_digest=digest,transport_facts=finalCount,cookie_flags=cookieFlags,race_verified=raceVerified,framework=RuntimeInformation.FrameworkDescription}));
        return ok?0:1;
    }
}
