// P0.09 disposable feasibility only; fictional accounts, actual Identity and SQLite.
using System.Net;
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
    static readonly string managerPassword=Password(),dispatcherPassword=Password(),adminPassword=Password(),lockedPassword=Password();
    static string managerId="";
    static bool cookieFlags=false;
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
        foreach(var spec in new[]{("manager-proof",managerPassword,"manager","W-A"),("dispatcher-proof",dispatcherPassword,"dispatcher","W-B"),("admin-proof",adminPassword,"administrator","W-A"),("lockout-proof",lockedPassword,"dispatcher","W-B")}){
            var u=new IdentityUser{UserName=spec.Item1};
            Check((await users.CreateAsync(u,spec.Item2)).Succeeded,"User seed");
            Check((await users.AddToRoleAsync(u,spec.Item3)).Succeeded,"Role grant seed");
            db.Grants.Add(new ScopeGrant{UserId=u.Id,Workspace=spec.Item4});
            if(spec.Item1=="manager-proof")managerId=u.Id;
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
            Check(args.Length==2,"Arguments");root=Path.GetFullPath(args[0]);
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
            app=await Host();await Seed();
            using var manager=Client();using var dispatcher=Client();using var admin=Client();using var anonymous=Client();
            await Case("I01",async()=>{
                Check(await Login(anonymous,"unknown-proof",Password())==401,"Unknown login");
                Check(await Login(anonymous,"manager-proof",Password())==401,"Invalid login");
                Check(await Login(manager,"manager-proof",managerPassword,true)==204,"Valid login");
                Check(await manager.Get("/api/read/W-A")==200,"Authenticated read");
                Check(await Login(dispatcher,"dispatcher-proof",dispatcherPassword)==204&&await Login(admin,"admin-proof",adminPassword)==204,"Scoped accounts");
                Check(cookieFlags,"Cookie flags");
            });
            await Case("I02",async()=>{
                int before=await Count();
                Check(await anonymous.Get("/api/read/W-A")==401&&await Post(anonymous,"/api/write/W-A",await anonymous.Token())==401,"Anonymous denial");
                Check(await dispatcher.Get("/api/read/W-B")==200&&await Post(dispatcher,"/api/write/W-B",await dispatcher.Token())==403,"Wrong role");
                Check(await Post(admin,"/api/write/W-A",await admin.Token())==403,"Admin not automatic writer");
                Check(await Count()==before,"Denied write changed state");
                Check(await Post(manager,"/api/write/W-A",await manager.Token())==204&&await Count()==before+1,"Valid scoped mutation");
                await using var s=app!.Services.CreateAsyncScope();var db=s.ServiceProvider.GetRequiredService<ProofDb>();
                Check(await db.Facts.AnyAsync(f=>f.Workspace=="W-A"&&f.Actor==managerId&&f.Kind=="write"),"Server actor provenance");
            });
            await Case("I03",async()=>{
                int before=await Count();
                foreach(var kind in new[]{"read","job","export"})Check(await manager.Get("/api/"+kind+"/W-B")==403,"Cross-scope read");
                Check(await Post(manager,"/api/write/W-B",await manager.Token())==403&&await Post(manager,"/api/reset/W-B",await manager.Token())==403,"Cross-scope write");
                Check(await Post(manager,"/api/write/W-A",await manager.Token(),"forged-proof-actor")==403,"Forged actor");
                Check(await Count()==before,"Cross-scope state mutation");
            });
            await Case("I04",async()=>{
                int before=await Count();
                Check(await Post(manager,"/api/write/W-A",null)==400,"Missing CSRF");
                Check(await Post(manager,"/api/write/W-A","invalid-token")==400,"Invalid CSRF");
                Check(await Post(manager,"/api/write/W-A",await manager.Token(),origin:"https://invalid.example")==400,"Origin denial");
                using var req=new HttpRequestMessage(HttpMethod.Get,"/api/read/W-A");req.Headers.Host="invalid.example";
                using var response=await manager.Http.SendAsync(req);Check((int)response.StatusCode==400,"Host denial");
                Check(await Count()==before,"CSRF state mutation");
            });
            await Case("I06",async()=>{
                string saved=manager.Session();
                Check(await Replay(saved,"/api/read/W-A")==200,"Replay baseline");
                Check(await Post(manager,"/logout",await manager.Token())==204,"Logout");
                Check(await manager.Get("/api/read/W-A")==401&&await Replay(saved,"/api/read/W-A")==401,"Logout copied-cookie rejection");
            });
            await Case("I07",async()=>{
                Check(await Login(manager,"manager-proof",managerPassword)==204,"Login for expiry");
                string saved=manager.Session();
                Check(await Replay(saved,"/api/read/W-A")==200,"Unexpired ticket");
                Clock.Advance(TimeSpan.FromMinutes(31));
                Check(await Replay(saved,"/api/read/W-A")==401,"Server expiry");
            });
            await Case("I08",async()=>{
                Check(await Login(manager,"manager-proof",managerPassword)==204,"Login before restart");
                string saved=manager.Session();int before=await Count();
                await Stop();VerifyStore(false);app=await Host();
                Check(await Replay(saved,"/api/read/W-A")==200&&await Count()==before,"Protected key and database persistence on new host instance");
            });
            await Case("I09",async()=>{
                Check(cookieFlags,"Secure cookie attributes");
                var keys=Directory.GetFiles(Path.Combine(root,"keys"),"key-*.xml");
                Check(keys.Length>0&&keys.All(k=>XDocument.Load(k).Descendants().Any(e=>e.Name.LocalName=="encryptedSecret")),"DPAPI protected key files");
                await using var s=app!.Services.CreateAsyncScope();
                var db=s.ServiceProvider.GetRequiredService<ProofDb>();
                Check(await db.Users.CountAsync()==4&&await db.Roles.CountAsync()==3&&await db.Grants.CountAsync()==4,"Persisted fictional accounts");
                Check(await db.Users.AllAsync(u=>u.PasswordHash!=null),"Password hash persistence");
                Check(url.Scheme=="https"&&url.Host=="127.0.0.1","Private HTTPS listener");
                VerifyStore(false);
            });
            await Case("I05",async()=>{
                using var c=Client();
                for(int i=0;i<3;i++)Check(await Login(c,"lockout-proof",Password())==401,"Failed login");
                Check(await Login(c,"lockout-proof",lockedPassword)==401,"Locked valid credentials");
                await using(var s=app!.Services.CreateAsyncScope()){
                    var users=s.ServiceProvider.GetRequiredService<UserManager<IdentityUser>>();
                    var locked=await users.FindByNameAsync("lockout-proof");
                    Check(locked!=null&&await users.IsLockedOutAsync(locked),"Persisted Identity lockout");
                }
                bool limited=false;
                for(int i=0;i<21;i++){
                    int code=await Login(c,"unknown-proof",Password());
                    if(code==429){limited=true;break;}Check(code==401,"Unexpected throttle response");
                }
                Check(limited,"Actual request throttle");
            });
        } catch(Exception e) {
            if(Cases.Count==0||Cases.All(x=>(string?)x.GetType().GetProperty("status")?.GetValue(x)=="PASS"))Cases.Add(new{id="PRECONDITION",status="FAIL",error_type=e.GetType().Name,assertion=e is ProofFailure?e.Message:null,exception_chain=SafeException(e)});
        } finally {
            try{await Stop();}catch(Exception e){Cases.Add(new{id="HOST_CLEANUP",status="FAIL",error_type=e.GetType().Name});}
            cert?.Dispose();
        }
        bool ok=Cases.Count==9&&Cases.All(x=>(string?)x.GetType().GetProperty("status")?.GetValue(x)=="PASS");
        Console.WriteLine(JsonSerializer.Serialize(new{status=ok?"PASS":"FAIL",cases=Cases,elapsed_ms=sw.Elapsed.TotalMilliseconds,framework=System.Runtime.InteropServices.RuntimeInformation.FrameworkDescription,identity_assembly=typeof(UserManager<IdentityUser>).Assembly.GetName().Version?.ToString(),provider_assembly=typeof(SqliteConnection).Assembly.GetName().Version?.ToString(),native_version=nativeVersion,native_source_id=nativeSource,loaded_native_sha256=nativeHash,cookie_flags=cookieFlags,temporary_user_key_import=temporaryUserKeyImport,scope="synthetic HTTPS Kestrel and actual SQLite Identity store, no product/hub/hosting certification"}));
        return ok?0:1;
    }
}
