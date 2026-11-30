// D-138 A1: actual authenticated HTTPS SignalR transport over unchanged SIM-T1 durable tape.
using System.Net;
using Microsoft.AspNetCore.SignalR;
using System.Net.Http.Json;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text.Json;
using System.Threading.RateLimiting;
using System.Xml.Linq;
using Microsoft.AspNetCore.Antiforgery;
using Microsoft.AspNetCore.Authentication.Cookies;
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.DataProtection;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Hosting.Server;
using Microsoft.AspNetCore.Hosting.Server.Features;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Identity;
using Microsoft.AspNetCore.Identity.EntityFrameworkCore;
using Microsoft.AspNetCore.RateLimiting;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Logging;
using Microsoft.Data.Sqlite;
using System.Diagnostics;
using System.Runtime.InteropServices;

sealed class ScopeGrant { public string UserId {get;set;} = ""; public string Workspace {get;set;} = ""; }
sealed class Fact { public int Id {get;set;} public string Workspace {get;set;} = ""; public string Actor {get;set;} = ""; public string Kind {get;set;} = ""; }
sealed class ProofDb(DbContextOptions<ProofDb> options):IdentityDbContext<IdentityUser>(options) {
    public DbSet<ScopeGrant> Grants => Set<ScopeGrant>();
    public DbSet<Fact> Facts => Set<Fact>();
    protected override void OnModelCreating(ModelBuilder m) { base.OnModelCreating(m); m.Entity<ScopeGrant>().HasKey(x=>new{x.UserId,x.Workspace}); }
}
sealed record LoginBody(string Username,string Password);
sealed record WriteBody(string? Actor);
sealed class ProofClock:TimeProvider {
    TimeSpan offset=TimeSpan.Zero;
    public override DateTimeOffset GetUtcNow()=>DateTimeOffset.UtcNow+offset;
    public void Advance(TimeSpan delta)=>offset+=delta;
}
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
    public static void Check(bool b,string message){if(!b)throw new ProofFailure(message);}
    static readonly ProofClock Clock=new();
    static readonly List<object> Cases=new();
    static string conn="",root="",thumb="",nativeVersion="",nativeSource="",nativeHash="";
    const string ExpectedNativeHash="922ab7ff7e47ef2694ca5f62adbefcc44c637bf5d082488c286816ed5d06363f";
    const string ExpectedNativeSource="2026-10-16 14:45:20 555e07ef33f69a0957d24d8e555b702464a131d6f1607f4c3c1e4551e8e6ca76";
    static X509Certificate2 cert=null!;
    static WebApplication? app;
    static Uri url=null!;
    static string Password()=> "Aa9!"+Convert.ToHexString(RandomNumberGenerator.GetBytes(24));
    static readonly string managerPassword=Environment.GetEnvironmentVariable("LAP_D140_MANAGER")??throw new InvalidOperationException("Missing synthetic credential"),dispatcherPassword=Environment.GetEnvironmentVariable("LAP_D140_DISPATCHER")??throw new InvalidOperationException("Missing synthetic credential"),adminPassword=Password(),lockedPassword=Password();
    static bool cookieFlags=false;
    static string webRoot=""; static object? jointResult,t1Result,continuationResult; static int pulseCount=0; static long pulseBytes=0;
    static bool temporaryUserKeyImport=false;
    static object SafeException(Exception e){
        var chain=new List<object>();
        for(Exception? p=e;p!=null&&chain.Count<6;p=p.InnerException)chain.Add(new{type=p.GetType().Name,hresult=p.HResult,http_request_error=p is HttpRequestException he?he.HttpRequestError.ToString():null});
        return chain;
    }
    static Browser Client(bool cookies=true)=>new(url,thumb,cookies);
    static async Task<bool> Csrf(HttpContext ctx,IAntiforgery anti) {
        try { await anti.ValidateRequestAsync(ctx); return true; }
        catch(AntiforgeryValidationException) { return false; }
    }
    static async Task<bool> Granted(HttpContext ctx,ProofDb db,UserManager<IdentityUser> users,string workspace) {
        string? id=users.GetUserId(ctx.User);
        return id!=null && await db.Grants.AnyAsync(g=>g.UserId==id && g.Workspace==workspace);
    }
    static async Task<WebApplication> Host() {
        var b=WebApplication.CreateBuilder(new WebApplicationOptions{Args=Array.Empty<string>(),EnvironmentName="Production",ContentRootPath=root});
        b.Logging.ClearProviders();
        b.WebHost.UseKestrel(o=>o.Listen(IPAddress.Loopback,0,l=>l.UseHttps(cert)));
        b.Services.AddDbContext<ProofDb>(o=>o.UseSqlite(conn));
        b.Services.AddIdentity<IdentityUser,IdentityRole>(o=>{
            o.User.RequireUniqueEmail=false;
            o.SignIn.RequireConfirmedAccount=false;
            o.Lockout.AllowedForNewUsers=true;
            o.Lockout.MaxFailedAccessAttempts=3;
            o.Lockout.DefaultLockoutTimeSpan=TimeSpan.FromMinutes(5);
        }).AddEntityFrameworkStores<ProofDb>();
        b.Services.AddDataProtection().SetApplicationName("LaPioche.P0.09.FictionalProof")
            .PersistKeysToFileSystem(new DirectoryInfo(Path.Combine(root,"keys"))).ProtectKeysWithDpapi();
        b.Services.ConfigureApplicationCookie(o=>{
            o.Cookie.Name=Cookie;o.Cookie.Path="/";o.Cookie.HttpOnly=true;
            o.Cookie.SameSite=SameSiteMode.Strict;o.Cookie.SecurePolicy=CookieSecurePolicy.Always;
            o.ExpireTimeSpan=TimeSpan.FromMinutes(30);o.SlidingExpiration=false;o.TimeProvider=Clock;
            o.Events.OnRedirectToLogin=c=>{c.Response.StatusCode=401;return Task.CompletedTask;};
            o.Events.OnRedirectToAccessDenied=c=>{c.Response.StatusCode=403;return Task.CompletedTask;};
        });
        b.Services.Configure<SecurityStampValidatorOptions>(o=>{o.ValidationInterval=TimeSpan.Zero;o.TimeProvider=Clock;});
        b.Services.AddAntiforgery(o=>{
            o.HeaderName="X-Lap-CSRF";o.Cookie.Name="__Host-LapCsrf";o.Cookie.Path="/";
            o.Cookie.HttpOnly=true;o.Cookie.SecurePolicy=CookieSecurePolicy.Always;o.Cookie.SameSite=SameSiteMode.Strict;
        });
        b.Services.AddAuthorization();
        b.Services.AddSignalR();
        b.Services.AddRateLimiter(o=>{
            o.RejectionStatusCode=429;
            o.AddFixedWindowLimiter("login",l=>{l.PermitLimit=20;l.Window=TimeSpan.FromMinutes(5);l.QueueLimit=0;l.AutoReplenishment=true;});
        });
        var a=b.Build();
        a.Use(async (ctx,next)=>{
            if(!ctx.Request.IsHttps || ctx.Request.Host.Host!="127.0.0.1" ||
               (ctx.Request.Headers.TryGetValue("Origin",out var origin) && origin.ToString()!="https://"+ctx.Request.Host.Value)){
                ctx.Response.StatusCode=400;return;
            }
            ctx.Response.Headers.CacheControl="no-store";
            ctx.Response.Headers["Content-Security-Policy"]="default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self' wss://"+ctx.Request.Host.Value+"; base-uri 'none'; form-action 'self'; frame-ancestors 'none'";
            ctx.Response.Headers["X-Content-Type-Options"]="nosniff";
            await next();
        });
        a.UseRouting();a.UseAuthentication();a.UseAuthorization();a.UseRateLimiter();
        a.MapGet("/csrf",(HttpContext c,IAntiforgery anti)=>Results.Json(new{token=anti.GetAndStoreTokens(c).RequestToken})).AllowAnonymous();
        a.MapPost("/login",async (HttpContext c,LoginBody body,SignInManager<IdentityUser> sign,IAntiforgery anti)=>{
            if(!await Csrf(c,anti))return Results.StatusCode(400);
            var result=await sign.PasswordSignInAsync(body.Username,body.Password,false,true);
            return Results.StatusCode(result.Succeeded?204:401);
        }).AllowAnonymous().RequireRateLimiting("login");
        a.MapPost("/logout",async (HttpContext c,UserManager<IdentityUser> users,SignInManager<IdentityUser> sign,IAntiforgery anti)=>{
            if(!await Csrf(c,anti))return Results.StatusCode(400);
            var u=await users.GetUserAsync(c.User);
            if(u==null || !(await users.UpdateSecurityStampAsync(u)).Succeeded)return Results.StatusCode(500);
            await sign.SignOutAsync();return Results.NoContent();
        }).RequireAuthorization();
        a.MapGet("/api/{kind}/{workspace}",async (HttpContext c,ProofDb db,UserManager<IdentityUser> users,string kind,string workspace)=>{
            if(kind!="read"&&kind!="job"&&kind!="export")return Results.NotFound();
            if(!await Granted(c,db,users,workspace))return Results.StatusCode(403);
            return Results.Json(new{count=await db.Facts.CountAsync(x=>x.Workspace==workspace)});
        }).RequireAuthorization();
        a.MapPost("/api/{kind}/{workspace}",async (HttpContext c,ProofDb db,UserManager<IdentityUser> users,IAntiforgery anti,string kind,string workspace,WriteBody body)=>{
            if(kind!="write"&&kind!="reset")return Results.NotFound();
            if(!c.User.IsInRole("manager")||!await Granted(c,db,users,workspace))return Results.StatusCode(403);
            if(!await Csrf(c,anti))return Results.StatusCode(400);
            var actor=users.GetUserId(c.User);
            if(actor==null || (body.Actor!=null&&body.Actor!=actor))return Results.StatusCode(403);
            db.Facts.Add(new Fact{Workspace=workspace,Actor=actor,Kind=kind});await db.SaveChangesAsync();
            return Results.NoContent();
        }).RequireAuthorization();
        a.MapGet("/",()=>Results.File(Path.Combine(webRoot,"index.html"),"text/html")).AllowAnonymous();
        a.MapGet("/ui.js",()=>Results.File(Path.Combine(webRoot,"ui.js"),"application/javascript")).AllowAnonymous();
        a.MapGet("/ui.css",()=>Results.File(Path.Combine(webRoot,"ui.css"),"text/css")).AllowAnonymous();
        a.MapGet("/signalr.js",()=>Results.File(Path.Combine(webRoot,"signalr.js"),"application/javascript")).AllowAnonymous();
        a.MapPost("/proof/start",async (HttpContext c,ProofDb db,UserManager<IdentityUser> users,IAntiforgery anti)=>{
            if(!c.User.IsInRole("manager")||!await Granted(c,db,users,"W1"))return Results.StatusCode(403);
            if(!await Csrf(c,anti))return Results.StatusCode(400);
            SimulationProof.JointStart();return Results.NoContent();
        }).RequireAuthorization();
        a.MapPost("/proof/step",async (HttpContext c,ProofDb db,UserManager<IdentityUser> users,IAntiforgery anti)=>{
            if(!c.User.IsInRole("manager")||!await Granted(c,db,users,"W1"))return Results.StatusCode(403);
            if(!await Csrf(c,anti))return Results.StatusCode(400);
            await JointHub.StepGate.WaitAsync();try{return Results.Text(SimulationProof.JointT1Step(),"application/json");}finally{JointHub.StepGate.Release();}
        }).RequireAuthorization();
        a.MapGet("/proof/t1",async (HttpContext c,ProofDb db,UserManager<IdentityUser> users)=>{
            if(!c.User.IsInRole("manager")||!await Granted(c,db,users,"W1"))return Results.StatusCode(403);
            await JointHub.StepGate.WaitAsync();try{return Results.Text(SimulationProof.JointT1State(),"application/json");}finally{JointHub.StepGate.Release();}
        }).RequireAuthorization();
        a.MapHub<JointHub>("/joint",o=>o.CloseOnAuthenticationExpiration=true).RequireAuthorization();
        await a.StartAsync();
        var addresses=a.Services.GetRequiredService<IServer>().Features.Get<IServerAddressesFeature>()?.Addresses;
        url=new Uri(addresses?.Single()??throw new InvalidOperationException("Listener missing"));
        Check(url.Scheme=="https"&&url.Host=="127.0.0.1"&&url.Port>0,"Unexpected listener");
        return a;
    }
    static async Task Seed() {
        await using var scope=app!.Services.CreateAsyncScope();
        var db=scope.ServiceProvider.GetRequiredService<ProofDb>();
        Check(db.Database.ProviderName=="Microsoft.EntityFrameworkCore.Sqlite","Unexpected EF provider");
        Check(await db.Database.EnsureCreatedAsync(),"Unexpected existing schema");
        var roles=scope.ServiceProvider.GetRequiredService<RoleManager<IdentityRole>>();
        var users=scope.ServiceProvider.GetRequiredService<UserManager<IdentityUser>>();
        foreach(var r in new[]{"manager","dispatcher","administrator"})Check((await roles.CreateAsync(new IdentityRole(r))).Succeeded,"Role seed");
        foreach(var spec in new[]{("manager-proof",managerPassword,"manager","W1"),("dispatcher-proof",dispatcherPassword,"dispatcher","W2"),("admin-proof",adminPassword,"administrator","W1"),("lockout-proof",lockedPassword,"dispatcher","W2")}){
            var u=new IdentityUser{UserName=spec.Item1};
            Check((await users.CreateAsync(u,spec.Item2)).Succeeded,"User seed");
            Check((await users.AddToRoleAsync(u,spec.Item3)).Succeeded,"Role grant seed");
            db.Grants.Add(new ScopeGrant{UserId=u.Id,Workspace=spec.Item4});
            Check(!string.IsNullOrWhiteSpace(u.PasswordHash)&&u.PasswordHash!=spec.Item2&&users.PasswordHasher.VerifyHashedPassword(u,u.PasswordHash,spec.Item2)!=PasswordVerificationResult.Failed,"Framework password hash");
        }
        await db.SaveChangesAsync();
    }
    static async Task<int> Login(Browser c,string name,string password,bool flags=false) {
        using var r=await c.Post("/login",new LoginBody(name,password),await c.Token());
        if(flags && (int)r.StatusCode==204){
            var raw=r.Headers.TryGetValues("Set-Cookie",out var headers)?headers.SingleOrDefault(s=>s.StartsWith(Cookie+"=",StringComparison.Ordinal)):null;
            cookieFlags=raw!=null&&raw.Contains("; secure",StringComparison.OrdinalIgnoreCase)&&raw.Contains("; httponly",StringComparison.OrdinalIgnoreCase)&&raw.Contains("samesite=strict",StringComparison.OrdinalIgnoreCase)&&raw.Contains("path=/",StringComparison.OrdinalIgnoreCase)&&!raw.Contains("domain=",StringComparison.OrdinalIgnoreCase);
        }
        return (int)r.StatusCode;
    }
    static async Task<int> Post(Browser c,string path,string? token,string? actor=null,string? origin=null) {
        using var r=await c.Post(path,new WriteBody(actor),token,origin);return (int)r.StatusCode;
    }
    static async Task<int> Replay(string cookie,string path) {
        using var c=Client(false);using var req=new HttpRequestMessage(HttpMethod.Get,path);
        req.Headers.TryAddWithoutValidation("Cookie",Cookie+"="+cookie);
        using var r=await c.Http.SendAsync(req);return (int)r.StatusCode;
    }
    static async Task<int> Count() {
        await using var s=app!.Services.CreateAsyncScope();
        return await s.ServiceProvider.GetRequiredService<ProofDb>().Facts.CountAsync();
    }
    static async Task Case(string id,Func<Task> test) {
        var sw=System.Diagnostics.Stopwatch.StartNew();
        try{await test();Cases.Add(new{id,status="PASS",elapsed_ms=sw.Elapsed.TotalMilliseconds});}
        catch(Exception e){Cases.Add(new{id,status="FAIL",elapsed_ms=sw.Elapsed.TotalMilliseconds,error_type=e.GetType().Name,assertion=e is ProofFailure?e.Message:null,exception_chain=SafeException(e)});throw;}
    }
    static async Task Stop(){if(app!=null){await app.StopAsync();await app.DisposeAsync();app=null;}}
    static string Scalar(SqliteConnection c,string sql) {
        using var cmd=c.CreateCommand();cmd.CommandText=sql;
        return Convert.ToString(cmd.ExecuteScalar(),System.Globalization.CultureInfo.InvariantCulture)??"";
    }
    static void VerifyStore(bool initialise) {
        using var c=new SqliteConnection(conn);c.Open();
        nativeVersion=Scalar(c,"SELECT sqlite_version()");
        nativeSource=Scalar(c,"SELECT sqlite_source_id()");
        using var proc=Process.GetCurrentProcess();
        var modules=proc.Modules.Cast<ProcessModule>().Where(m=>string.Equals(m.ModuleName,"e_sqlite3.dll",StringComparison.OrdinalIgnoreCase)).ToArray();
        Check(modules.Length==1,"Expected one loaded SQLite module");
        Check(string.Equals(Path.GetFullPath(modules[0].FileName),Path.GetFullPath(Path.Combine(AppContext.BaseDirectory,"e_sqlite3.dll")),StringComparison.OrdinalIgnoreCase),"Unexpected native module path");
        nativeHash=Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(modules[0].FileName))).ToLowerInvariant();
        Check(nativeVersion=="3.54.1"&&nativeSource==ExpectedNativeSource&&nativeHash==ExpectedNativeHash,"Exact patched SQLite identity");
        Check(Scalar(c,"PRAGMA foreign_keys")=="1","Foreign key enforcement");
        if(initialise)Check(Scalar(c,"PRAGMA journal_mode=WAL").Equals("wal",StringComparison.OrdinalIgnoreCase),"WAL unavailable");
        Check(Scalar(c,"PRAGMA journal_mode")=="wal","WAL not retained");
        Check(Scalar(c,"PRAGMA integrity_check")=="ok","SQLite integrity");
        using var fk=c.CreateCommand();fk.CommandText="PRAGMA foreign_key_check";
        using var rows=fk.ExecuteReader();Check(!rows.Read(),"SQLite foreign key violation");
    }
    public static async Task<int> Main(string[] args) {
        var sw=System.Diagnostics.Stopwatch.StartNew();
        try {
            Check(Environment.GetEnvironmentVariable("LAP_D140_RUNTIME")=="APPROVED"&&args.Length==5,"Arguments/activation");root=Path.GetFullPath(args[0]);
            Check(OperatingSystem.IsWindows()&&RuntimeInformation.ProcessArchitecture==Architecture.X64&&Environment.Version.ToString()=="10.0.15","Exact Windows x64 runtime");
            Check(Directory.Exists(root)&&!Directory.EnumerateFileSystemEntries(root).Any(),"Expected fresh owned data directory");
            using var fixture=JsonDocument.Parse(File.ReadAllText(args[1]));
            Check(fixture.RootElement.GetProperty("fixture_id").GetString()=="LAP-P0-09-SQLITE-IDENTITY-SYNTHETIC-1"&&fixture.RootElement.GetProperty("cases").EnumerateObject().Count()==9,"Fixture identity");
            SQLitePCL.Batteries_V2.Init();
            string database=Path.Combine(root,"identity-proof.db");
            conn=new SqliteConnectionStringBuilder{DataSource=database,Mode=SqliteOpenMode.ReadWriteCreate,Pooling=false,ForeignKeys=true,DefaultTimeout=5}.ToString();
            VerifyStore(true);
            Directory.CreateDirectory(Path.Combine(root,"keys"));
            using var rsa=RSA.Create(2048);var request=new CertificateRequest("CN=LaPioche disposable proof",rsa,HashAlgorithmName.SHA256,RSASignaturePadding.Pkcs1);
            var san=new SubjectAlternativeNameBuilder();san.AddIpAddress(IPAddress.Loopback);request.CertificateExtensions.Add(san.Build());
            request.CertificateExtensions.Add(new X509BasicConstraintsExtension(false,false,0,true));
            request.CertificateExtensions.Add(new X509KeyUsageExtension(X509KeyUsageFlags.DigitalSignature|X509KeyUsageFlags.KeyEncipherment,true));
            var eku=new OidCollection();eku.Add(new Oid("1.3.6.1.5.5.7.3.1"));
            request.CertificateExtensions.Add(new X509EnhancedKeyUsageExtension(eku,false));
            using(var generated=request.CreateSelfSigned(DateTimeOffset.UtcNow.AddMinutes(-5),DateTimeOffset.UtcNow.AddHours(2))){
                string pfxPassword=Password();
                byte[] pfx=generated.Export(X509ContentType.Pkcs12,pfxPassword);
                try{
                    // Schannel requires a native key container. UserKeySet only is temporary;
                    // no PersistKeySet, machine key, trust-store addition or on-disk PFX.
                    cert=X509CertificateLoader.LoadPkcs12(pfx,pfxPassword,X509KeyStorageFlags.UserKeySet);
                    Check(cert.HasPrivateKey&&cert.GetCertHashString(HashAlgorithmName.SHA256)==generated.GetCertHashString(HashAlgorithmName.SHA256),"Temporary certificate import");
                    temporaryUserKeyImport=true;
                }finally{CryptographicOperations.ZeroMemory(pfx);}
            }
            thumb=cert.GetCertHashString(HashAlgorithmName.SHA256);
            webRoot=Path.GetFullPath(args[4]);Check(Directory.Exists(webRoot),"Web root");
            app=await Host();await Seed();
            SimulationProof.JointInit(root,args[2]);
            Check(Path.GetFileName(Path.GetDirectoryName(typeof(Hub).Assembly.Location))=="10.0.15","Exact ASP.NET runtime");
            string ready=Path.GetFullPath(args[3]);Check(!File.Exists(ready),"Ready file exists");
            using var publicKey=cert.GetRSAPublicKey()!;
            string spki=Convert.ToBase64String(SHA256.HashData(publicKey.ExportSubjectPublicKeyInfo()));
            File.WriteAllText(ready+".tmp",JsonSerializer.Serialize(new{url=url.AbsoluteUri,thumb,spki,epoch=SimulationProof.JointEpoch}));
            File.Move(ready+".tmp",ready);
            using var timeout=new CancellationTokenSource(TimeSpan.FromSeconds(2370));
            using var publisherStop=new CancellationTokenSource();
            var publisher=Task.Run(async()=>{
                using var timer=new PeriodicTimer(TimeSpan.FromMilliseconds(500));
                while(await timer.WaitForNextTickAsync(publisherStop.Token)){
                    if(!SimulationProof.JointStarted)continue;
                    string page=SimulationProof.JointSnapshot(true);
                    using var sendLimit=CancellationTokenSource.CreateLinkedTokenSource(publisherStop.Token);sendLimit.CancelAfter(TimeSpan.FromSeconds(2));
                    await app!.Services.GetRequiredService<IHubContext<JointHub>>().Clients.Group("W1").SendAsync("Pulse",page,sendLimit.Token);
                    pulseCount++;pulseBytes+=System.Text.Encoding.UTF8.GetByteCount(page);
                }
            });
            try{
                Check(await Console.In.ReadLineAsync(timeout.Token)=="STOP","Expected stop");
                Check(SimulationProof.JointFinished&&!SimulationProof.JointFailed,"Joint workload finished");
                jointResult=await SimulationProof.JointResult();t1Result=SimulationProof.JointT1Verify();
                VerifyStore(false);Check(await Count()==0,"No identity business mutation");
                Check(pulseCount>0,"Actual publish");
            }finally{
                publisherStop.Cancel();
                try{await publisher;}catch(OperationCanceledException) when(publisherStop.IsCancellationRequested){}
            }
            continuationResult=SimulationProof.JointContinuation();
            Cases.Add(new{id="SUSTAINED_DURABLE_ORACLES",status="PASS"});
        } catch(Exception e) {
            if(Cases.Count==0||Cases.All(x=>(string?)x.GetType().GetProperty("status")?.GetValue(x)=="PASS"))Cases.Add(new{id="PRECONDITION",status="FAIL",error_type=e.GetType().Name,assertion=e is ProofFailure?e.Message:null,exception_chain=SafeException(e)});
        } finally {
            try{await Stop();}catch(Exception e){Cases.Add(new{id="HOST_CLEANUP",status="FAIL",error_type=e.GetType().Name});}
            cert?.Dispose();
        }
        bool ok=Cases.Count==1&&Cases.All(x=>(string?)x.GetType().GetProperty("status")?.GetValue(x)=="PASS");
        Console.WriteLine(JsonSerializer.Serialize(new{status=ok?"PASS":"FAIL",cases=Cases,elapsed_ms=sw.Elapsed.TotalMilliseconds,framework=System.Runtime.InteropServices.RuntimeInformation.FrameworkDescription,identity_assembly=typeof(UserManager<IdentityUser>).Assembly.GetName().Version?.ToString(),provider_assembly=typeof(SqliteConnection).Assembly.GetName().Version?.ToString(),native_version=nativeVersion,native_source_id=nativeSource,loaded_native_sha256=nativeHash,cookie_flags=cookieFlags,temporary_user_key_import=temporaryUserKeyImport,joint=jointResult,t1=t1Result,continuation=continuationResult,pulse_count=pulseCount,pulse_bytes=pulseBytes,scope="D-142 sustained 10x integrated feasibility lane; independent review required"}));
        return ok?0:1;
    }
}


[Microsoft.AspNetCore.Authorization.Authorize]
sealed class JointHub(ProofDb db,UserManager<IdentityUser> users):Hub {
    public static readonly SemaphoreSlim StepGate=new(1,1);
    async Task Scope(string workspace){
        var p=Context.User;
        if(p is null||p.Identity?.IsAuthenticated!=true||workspace!="W1")throw new HubException("SCOPE");
        var u=await users.GetUserAsync(p);
        if(u==null||await users.GetSecurityStampAsync(u)!=p.FindFirst("AspNet.Identity.SecurityStamp")?.Value||
          !await db.Grants.AnyAsync(g=>g.UserId==u.Id&&g.Workspace==workspace))throw new HubException("SCOPE");
    }
    public async Task<string> Subscribe(string workspace,string epoch,int after){
        await Scope(workspace);if(after<0||epoch==null||epoch.Length>128)throw new HubException("CURSOR");
        await Groups.AddToGroupAsync(Context.ConnectionId,"W1",Context.ConnectionAborted);
        string page=SimulationProof.JointSnapshot();
        // Snapshot captured before completion; live pulses can arrive during barrier.
        await Task.Delay(650,Context.ConnectionAborted);
        using var parsed=JsonDocument.Parse(page);int high=parsed.RootElement.GetProperty("Cursor").GetInt32();
        return JsonSerializer.Serialize(new{Page=page,Full=epoch!=SimulationProof.JointEpoch||after>high||high-after>64});
    }
    public async Task<string> Facts(string workspace,int after,int through){
        await Scope(workspace);return SimulationProof.JointFacts(after,through);
    }
}
