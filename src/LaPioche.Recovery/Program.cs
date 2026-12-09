// D-187 candidate; deliberately cannot run in this revision.
using Microsoft.AspNetCore.Builder;
using Microsoft.AspNetCore.Hosting;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Identity;
using Microsoft.AspNetCore.Identity.EntityFrameworkCore;
using Microsoft.AspNetCore.Antiforgery;
using Microsoft.AspNetCore.DataProtection;
using Microsoft.EntityFrameworkCore;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Microsoft.Data.Sqlite;
using System.Diagnostics;
using System.Net;
using System.Security.Claims;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Security.Principal;
using System.Text.Json;
using Microsoft.Extensions.Logging;
using System.Collections.Concurrent;
using System.Xml.Linq;

sealed class ProofDb(DbContextOptions<ProofDb> options):IdentityDbContext<IdentityUser>(options) { }
sealed record LoginBody(string user,string password);
sealed record StepBody(string eventId,int quantity);
sealed record Observation(bool online);
static class Program
{
    static bool SourceOnly()=>true; // A separately authorised activation must replace the guard.
    static void Need(bool ok,string code){if(!ok)throw new InvalidOperationException(code);}
    static string HashFile(string p){using var f=File.OpenRead(p);return Convert.ToHexString(SHA256.HashData(f)).ToLowerInvariant();}
    static async Task<int> Main(string[] args)
    {
        if(args.Length==1&&args[0]=="--ci-synthetic")return await CiSynthetic.Run();
        if(args.Length==1&&args[0]=="--ci-shell")return await CiSynthetic.Run(true);
        if(args.Length>0&&args[0]=="--ci-process-parent")return await CiSynthetic.RunProcess(args);
        if(args.Length>0&&args[0]=="--ci-process-child")return await CiSynthetic.ProcessChild(args);
        if(LocalRecoveryEntry.IsFixedRoute(args))return await LocalRecoveryEntry.Dispatch(args);
        if(args.Length==0)return await ConventionalRuntime.Run();
        if(SourceOnly()){Console.WriteLine("SOURCE_ONLY");return 2;}
        // Controller must independently verify same-user/session medium token before resume.
        using var identity=WindowsIdentity.GetCurrent();
        Need(OperatingSystem.IsWindows()&&Environment.Is64BitProcess&&!new WindowsPrincipal(identity).IsInRole(WindowsBuiltInRole.Administrator),"PRIVILEGE");
        Need(args.Length==5,"ARGUMENTS");
        Need(System.Runtime.InteropServices.RuntimeInformation.FrameworkDescription==".NET 10.0.15","RUNTIME_IDENTITY");
        var root=Path.GetFullPath(args[0]);var fixturePath=Path.GetFullPath(args[1]);var webRoot=Path.GetFullPath(args[2]);
        int port=int.Parse(args[3],System.Globalization.CultureInfo.InvariantCulture);
        Need(port>=49152&&port<=65535,"PORT");
        // This selected certificate must be separately admitted for localhost,
        // normal browser trust, validity, EKU, and key access. No certificate import.
        string certHash=args[4].ToLowerInvariant();
        Need(certHash.Length==64&&certHash.All(Uri.IsHexDigit),"CERT_HASH");
        using var certs=new X509Store(StoreName.My,StoreLocation.CurrentUser);
        certs.Open(OpenFlags.ReadOnly|OpenFlags.OpenExistingOnly);
        var now=DateTime.Now;
        var found=certs.Certificates.Cast<X509Certificate2>().Where(c=>c.GetCertHashString(HashAlgorithmName.SHA256).Equals(certHash,StringComparison.OrdinalIgnoreCase)&&c.HasPrivateKey&&c.NotBefore<=now&&c.NotAfter>now).ToArray();
        Need(found.Length==1,"CERT_NOT_ADMITTED");
        using var cert=found[0];
        return await RunHost(root,fixturePath,webRoot,port,cert,null);
    }
    internal static async Task<int> RunHost(string root,string fixturePath,string webRoot,int port,X509Certificate2 cert,Func<RecoveryStore,Func<bool>,Task>? synthetic,TimeProvider? syntheticClock=null,Action<string>? conventionalStage=null,string? initialPassword=null,bool operationalSynthetic=false,bool operationalProcess=false)
    {
        Need(syntheticClock is null||synthetic is not null,"CLOCK_SCOPE");
        Need(conventionalStage is null||synthetic is null,"RUNTIME_MODE");
        if(operationalSynthetic)Need(synthetic is not null&&conventionalStage is null&&Environment.GetEnvironmentVariable("GITHUB_ACTIONS")=="true"&&((Environment.GetEnvironmentVariable("LAP_D203_SYNTHETIC")=="LAP-D218-INTEGRATION"&&Environment.GetEnvironmentVariable("GITHUB_WORKFLOW_REF")=="Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/.github/workflows/integration-ci.yml@refs/heads/main")||(Environment.GetEnvironmentVariable("LAP_D203_SYNTHETIC")=="LAP-D219-BROWSER"&&Environment.GetEnvironmentVariable("GITHUB_WORKFLOW_REF")=="Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/.github/workflows/browser-ci.yml@refs/heads/main"))&&Environment.GetEnvironmentVariable("GITHUB_RUN_ATTEMPT")=="1","OPERATIONAL_CI_SCOPE");
        if(operationalProcess){Need(synthetic is null&&conventionalStage is null&&!operationalSynthetic,"PROCESS_RUNTIME_MODE");CiSynthetic.OperationalProcessScope();}
        var operational=conventionalStage is not null||operationalSynthetic||operationalProcess;
        conventionalStage?.Invoke("VALIDATING_FIXTURE");
        var fbytes=File.ReadAllBytes(fixturePath);
        var fixture=JsonSerializer.Deserialize<Scenario>(fbytes)??throw new InvalidOperationException("FIXTURE");
        Need(fixture.fixture_id=="LAP-P019-RECOVERY-1"&&fixture.fictional&&fixture.workspace=="W1"&&fixture.denied_workspace=="W2"&&fixture.initial_stock==10&&fixture.initial_cursor==0&&fixture.events.SequenceEqual(new[]{new EventSpec("E01",10,3,7),new EventSpec("E02",20,2,5),new EventSpec("E03",30,1,4)}),"FIXTURE_IDENTITY");
        var hash=Convert.ToHexString(SHA256.HashData(fbytes)).ToLowerInvariant();
        // Root, web and key paths must have been validated private, non-reparse,
        // separate from source/static roots by reviewed controller.
        Need(Directory.Exists(root)&&Directory.Exists(webRoot),"ROOT");
        Need(!Path.GetFullPath(root).StartsWith(Path.GetFullPath(webRoot)+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase),"PRIVATE_ROOT");
        foreach(var p in new[]{root,webRoot,fixturePath})Need((File.GetAttributes(p)&FileAttributes.ReparsePoint)==0,"REPARSE");
        var dbPath=Path.Combine(root,"proof.db");var keys=Path.Combine(root,"keys");
        var marker=Path.Combine(root,"initialised");
        var fresh=!File.Exists(dbPath);
        Need(fresh?!File.Exists(marker):File.Exists(marker)&&File.ReadAllText(marker)==hash,"INITIALISATION_HELD");
        if(!fresh)Need(Directory.Exists(keys)&&Directory.EnumerateFiles(keys,"*.xml").Any(),"KEYS_MISSING");
        conventionalStage?.Invoke("OPENING_DATABASE");
        SQLitePCL.Batteries_V2.Init();
        var connection=new SqliteConnectionStringBuilder{DataSource=dbPath,Mode=fresh?SqliteOpenMode.ReadWriteCreate:SqliteOpenMode.ReadWrite,Pooling=false,ForeignKeys=true,DefaultTimeout=5}.ToString();
        // Verify loaded native image before enabling WAL or seeding.
        using(var native=new SqliteConnection(connection)){
            native.Open();
            using var proc=Process.GetCurrentProcess();
            var modules=proc.Modules.Cast<ProcessModule>().Where(m=>string.Equals(m.ModuleName,"e_sqlite3.dll",StringComparison.OrdinalIgnoreCase)).ToArray();
            Need(modules.Length==1&&string.Equals(Path.GetFullPath(modules[0].FileName),Path.GetFullPath(Path.Combine(AppContext.BaseDirectory,"e_sqlite3.dll")),StringComparison.OrdinalIgnoreCase)&&HashFile(modules[0].FileName)=="922ab7ff7e47ef2694ca5f62adbefcc44c637bf5d082488c286816ed5d06363f","NATIVE_HASH");
        }
        Directory.CreateDirectory(keys);
        var b=WebApplication.CreateBuilder(new WebApplicationOptions{Args=Array.Empty<string>(),ContentRootPath=webRoot,EnvironmentName="Production"});
        b.Logging.ClearProviders();
        if(synthetic is not null){
            b.Logging.AddSimpleConsole(o=>{o.SingleLine=true;});
            b.Logging.AddFilter((category,level)=>category=="Microsoft.AspNetCore.Server.Kestrel.Https.Internal.HttpsConnectionMiddleware"&&level>=LogLevel.Debug);
        }
        if(conventionalStage is not null){
            b.Logging.AddSimpleConsole(o=>o.SingleLine=true);
            b.Logging.SetMinimumLevel(LogLevel.Warning);
        }
        b.WebHost.UseKestrel(k=>k.Listen(IPAddress.Loopback,port,l=>l.UseHttps(cert)));
        b.Services.AddDbContext<ProofDb>(o=>o.UseSqlite(connection));
        b.Services.AddIdentity<IdentityUser,IdentityRole>(o=>{
            o.Lockout.MaxFailedAccessAttempts=3;o.Lockout.DefaultLockoutTimeSpan=TimeSpan.FromMinutes(5);
            o.Password.RequiredLength=16;
        }).AddEntityFrameworkStores<ProofDb>();
        b.Services.AddDataProtection().SetApplicationName(conventionalStage is null?"LAP-P019-RECOVERY-1":"LAP-D234-LOCAL-PREVIEW").PersistKeysToFileSystem(new DirectoryInfo(keys)).ProtectKeysWithDpapi();
        b.Services.Configure<SecurityStampValidatorOptions>(o=>{o.ValidationInterval=TimeSpan.Zero;if(syntheticClock is not null)o.TimeProvider=syntheticClock;});
        b.Services.ConfigureApplicationCookie(o=>{
            o.ExpireTimeSpan=TimeSpan.FromMinutes(30);o.SlidingExpiration=false;
            if(syntheticClock is not null)o.TimeProvider=syntheticClock;
            // Keep framework validation and refreshed claims, but never renew the ticket.
            o.Events.OnValidatePrincipal=async ctx=>{await SecurityStampValidator.ValidatePrincipalAsync(ctx);ctx.ShouldRenew=false;};
            o.Cookie.Name=conventionalStage is null?"__Host-LapP019":"__Host-LapPreview";o.Cookie.Path="/";o.Cookie.HttpOnly=true;o.Cookie.SameSite=SameSiteMode.Strict;o.Cookie.SecurePolicy=CookieSecurePolicy.Always;
            o.Events.OnRedirectToLogin=c=>{c.Response.StatusCode=401;return Task.CompletedTask;};
            o.Events.OnRedirectToAccessDenied=c=>{c.Response.StatusCode=403;return Task.CompletedTask;};
        });
        b.Services.AddAntiforgery(o=>{o.HeaderName="X-Lap-CSRF";o.Cookie.Name=conventionalStage is null?"__Host-LapP019Csrf":"__Host-LapPreviewCsrf";o.Cookie.Path="/";o.Cookie.HttpOnly=true;o.Cookie.SameSite=SameSiteMode.Strict;o.Cookie.SecurePolicy=CookieSecurePolicy.Always;});
        b.Services.AddAuthorization();
        var app=b.Build();
        var store=new RecoveryStore(connection,fixture,hash);
        var gate=new SemaphoreSlim(1,1);
        var counts=new ConcurrentDictionary<string,int>();
        void Count(string name)=>counts.AddOrUpdate(name,1,(_,n)=>checked(n+1));
        bool stopping=false;
        using(var scope=app.Services.CreateScope()){
            var db=scope.ServiceProvider.GetRequiredService<ProofDb>();
            var users=scope.ServiceProvider.GetRequiredService<UserManager<IdentityUser>>();
            var roles=scope.ServiceProvider.GetRequiredService<RoleManager<IdentityRole>>();
            if(fresh){
                Need(await db.Database.EnsureCreatedAsync(),"SEED_SCHEMA");
                var pw=conventionalStage is null?Environment.GetEnvironmentVariable("LAP_P019_EPHEMERAL_PASSWORD"):initialPassword;
                if(conventionalStage is null)Environment.SetEnvironmentVariable("LAP_P019_EPHEMERAL_PASSWORD",null);
                Need(pw is not null&&pw.Length>=24,"EPHEMERAL_SEED");
                Need((await roles.CreateAsync(new IdentityRole("writer"))).Succeeded,"ROLE_SEED");
                var u=new IdentityUser{UserName="fictional-writer"};
                Need((await users.CreateAsync(u,pw!)).Succeeded&& (await users.AddToRoleAsync(u,"writer")).Succeeded,"USER_SEED");
                IdentitySchema.Admit(connection,true);
                store.Initialise(true);
                using(var m=new FileStream(marker,FileMode.CreateNew,FileAccess.Write,FileShare.None)){
                    var bytes=System.Text.Encoding.UTF8.GetBytes(hash);m.Write(bytes);m.Flush(true);
                }
            } else {
                IdentitySchema.Admit(connection,false);
                var existing=await users.FindByNameAsync("fictional-writer");
                Need(existing is not null&&await users.IsInRoleAsync(existing,"writer"),"USER_MISSING");
                Need(Directory.EnumerateFiles(keys,"*.xml").All(p=>XDocument.Load(p).Descendants().Any(e=>e.Name.LocalName=="encryptedSecret")),"KEYS_NOT_PROTECTED");
                store.Initialise(false);
                // A restored backup may contain old stamps and keys. Invalidate all
                // account tickets on every existing-database startup before listening.
                Need((await users.UpdateSecurityStampAsync(existing!)).Succeeded,"STARTUP_SESSION_REVOCATION");
            }
        }
        if(operational){store.InitialiseInventory();store.InitialiseResources();store.InitialisePlanning();store.InitialiseShipments();store.InitialiseSimulation();store.InitialiseCosts();store.InitialiseNational();if(conventionalStage is not null)store.InitialiseNationalScale();}
        var mapAssets=operational&&OperationalBasemap.Available(webRoot);
        using var basemap=new OperationalBasemap(mapAssets&&conventionalStage is not null);
        app.Use(async (ctx,next)=>{
            if(!ctx.Request.IsHttps||ctx.Request.Host.Host!="localhost"||ctx.Request.Host.Port!=port){ctx.Response.StatusCode=400;return;}
            ctx.Response.Headers["Cache-Control"]="no-store";
            ctx.Response.Headers["Content-Security-Policy"]=operational&&mapAssets?"default-src 'none'; script-src 'self'; worker-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data: blob:; base-uri 'none'; frame-ancestors 'none'; form-action 'self'":"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'";
            ctx.Response.Headers["Referrer-Policy"]="no-referrer";ctx.Response.Headers["X-Content-Type-Options"]="nosniff";
            await next();
        });
        app.UseAuthentication();app.UseAuthorization();
        async Task<bool> Csrf(HttpContext ctx,IAntiforgery anti){
            if(ctx.Request.Headers.Origin.ToString()!="https://localhost:"+port)return false;
            try{await anti.ValidateRequestAsync(ctx);return true;}catch(AntiforgeryValidationException){return false;}
        }
        // Independent scope inside the serial gate: do not rely on a principal or
        // tracked EF entity loaded before a concurrent logout or grant change.
        async Task<int> CurrentWriter(HttpContext ctx){
            using var scope=app.Services.CreateScope();
            var sign=scope.ServiceProvider.GetRequiredService<SignInManager<IdentityUser>>();
            var user=await sign.ValidateSecurityStampAsync(ctx.User);
            if(user is null)return 401;
            return await sign.UserManager.IsInRoleAsync(user,"writer")?200:403;
        }
        app.MapGet("/health",()=>Results.Json(new{ready=true,pid=Environment.ProcessId,fictional=true}));
        app.MapGet("/",()=>{
            if(!operational)return Results.File(Path.Combine(webRoot,"index.html"),"text/html");
            var html=File.ReadAllText(Path.Combine(webRoot,"index.html")).Replace("<body>","<body data-inventory-enabled=\"true\">");
            // Match the actual provider enable condition and preserve recovery mode.
            if(mapAssets&&conventionalStage is not null)
                html=html.Replace("<strong>Basemap: unavailable</strong><p>Online map display is not enabled in this runtime. Local views remain available where supported.</p>","<strong>Basemap: on demand</strong><p>Operational geography may load the approved online basemap when requested. Local coordinate view remains available.</p>");
            return Results.Content(html,"text/html; charset=utf-8");
        });
        app.MapGet("/workspace-requests.js",()=>Results.File(Path.Combine(webRoot,"workspace-requests.js"),"application/javascript"));
        app.MapGet("/workspace-projections.js",()=>Results.File(Path.Combine(webRoot,"workspace-projections.js"),"application/javascript"));
        app.MapGet("/ui.js",()=>Results.File(Path.Combine(webRoot,"ui.js"),"application/javascript"));
        app.MapGet("/ui.css",()=>Results.File(Path.Combine(webRoot,"ui.css"),"text/css"));
        if(operational){
            app.MapGet("/map-vendor/{name}",(string name)=>mapAssets&&OperationalBasemap.Assets.TryGetValue(name,out var asset)?Results.File(Path.Combine(webRoot,"map-vendor",name),asset.mime):Results.NotFound());
            app.MapGet("/operational-map.mjs",()=>Results.File(Path.Combine(webRoot,"operational-map.mjs"),"application/javascript"));
            app.MapPost("/api/routing-preview/W1",async (HttpContext ctx,IAntiforgery anti,PrivateRouteRequest body)=>{
                if(!await Csrf(ctx,anti))return Results.StatusCode(403);
                await gate.WaitAsync();try{
                    if(stopping)return Results.StatusCode(503);
                    var access=await CurrentWriter(ctx);
                    if(access!=200)return Results.StatusCode(access);
                    // Conventional owner-local runtime only. CI and other proof modes never read this dataset.
                    var preview=conventionalStage is null?null:PrivateRoutingPreview.Load(AppContext.BaseDirectory,body,DateTimeOffset.UtcNow);
                    return preview is null?Results.Json(new{status="Unavailable or expired"},statusCode:409):Results.Json(preview);
                }finally{gate.Release();}
            }).RequireAuthorization();
            app.MapGet("/api/map/status",async (HttpContext ctx)=>{
                var access=await CurrentWriter(ctx);return access==200?Results.Json(new{renderer=mapAssets,provider=mapAssets&&conventionalStage is not null}):Results.StatusCode(access);
            }).RequireAuthorization();
            app.MapGet("/map-provider/{**path}",async (string? path,HttpContext ctx)=>{
                var access=await CurrentWriter(ctx);
                return access==200?await basemap.Read(path,ctx):Results.StatusCode(access);
            }).RequireAuthorization();
        }
        app.MapGet("/csrf",(HttpContext ctx,IAntiforgery anti)=>Results.Json(new{token=anti.GetAndStoreTokens(ctx).RequestToken}));
        app.MapPost("/login",async (HttpContext ctx,IAntiforgery anti,SignInManager<IdentityUser> sign,LoginBody body)=>{
            if(!await Csrf(ctx,anti))return Results.StatusCode(403);
            await gate.WaitAsync();try{
                if(stopping)return Results.StatusCode(503);
                if(string.IsNullOrWhiteSpace(body.user)||body.user.Length>128||
                    string.IsNullOrEmpty(body.password)||body.password.Length>256){Count("login_denied");return Results.StatusCode(401);}
                var result=await sign.PasswordSignInAsync(body.user,body.password,false,true);
                Count(result.Succeeded?"login_ok":"login_denied");
                return result.Succeeded?Results.NoContent():Results.StatusCode(401);
            }finally{gate.Release();}
        });
        app.MapPost("/logout",async (HttpContext ctx,IAntiforgery anti,SignInManager<IdentityUser> sign)=>{
            if(!await Csrf(ctx,anti))return Results.StatusCode(403);
            await gate.WaitAsync();try{
                using var scope=app.Services.CreateScope();
                var current=scope.ServiceProvider.GetRequiredService<SignInManager<IdentityUser>>();
                var user=await current.ValidateSecurityStampAsync(ctx.User);
                if(user is null)return Results.StatusCode(401);
                // This bounded fictional single-account proof signs out all sessions
                // for this account, including copied tickets. No account admin route.
                if(!(await current.UserManager.UpdateSecurityStampAsync(user)).Succeeded)return Results.StatusCode(503);
                await sign.SignOutAsync();Count("logout");return Results.NoContent();
            }finally{gate.Release();}
        }).RequireAuthorization();
        app.MapGet("/api/state/{workspace}",async (string workspace,HttpContext ctx)=>{
            if(workspace!="W1"||!ctx.User.IsInRole("writer")){Count("scope_denied");return Results.StatusCode(403);}
            await gate.WaitAsync();try{
                if(stopping)return Results.StatusCode(503);
                var access=await CurrentWriter(ctx);
                if(access!=200){Count("scope_denied");return Results.StatusCode(access);}
                Count("read_ok");return Results.Json(store.Snapshot());
            }finally{gate.Release();}
        }).RequireAuthorization();
        app.MapGet("/api/directory/{workspace}",async (string workspace,HttpContext ctx)=>{
            if(workspace!="W1"||!ctx.User.IsInRole("writer")){Count("scope_denied");return Results.StatusCode(403);}
            await gate.WaitAsync();try{
                if(stopping)return Results.StatusCode(503);
                var access=await CurrentWriter(ctx);
                if(access!=200){Count("scope_denied");return Results.StatusCode(access);}
                return Results.Json(store.ReadDirectory(workspace));
            }finally{gate.Release();}
        }).RequireAuthorization();
        app.MapGet("/api/fleet/{workspace}",async (string workspace,HttpContext ctx)=>{
            if(workspace!="W1"||!ctx.User.IsInRole("writer")){Count("scope_denied");return Results.StatusCode(403);}
            await gate.WaitAsync();try{
                if(stopping)return Results.StatusCode(503);
                var access=await CurrentWriter(ctx);
                if(access!=200){Count("scope_denied");return Results.StatusCode(access);}
                return Results.Json(store.ReadFleet(workspace));
            }finally{gate.Release();}
        }).RequireAuthorization();
        app.MapGet("/api/customers/{workspace}",async (string workspace,HttpContext ctx)=>{
            if(workspace!="W1"||!ctx.User.IsInRole("writer")){Count("scope_denied");return Results.StatusCode(403);}
            await gate.WaitAsync();try{
                if(stopping)return Results.StatusCode(503);
                var access=await CurrentWriter(ctx);
                if(access!=200){Count("scope_denied");return Results.StatusCode(access);}
                return Results.Json(store.ReadCustomers(workspace));
            }finally{gate.Release();}
        }).RequireAuthorization();
        // Operational inventory is enabled in the ordinary portfolio application.
        // Historical synthetic proof lanes retain their previous feature scope.
        if(operational){
            app.MapGet("/api/inventory/W1",async (HttpContext ctx)=>{
                await gate.WaitAsync();try{
                    if(stopping)return Results.StatusCode(503);
                    var access=await CurrentWriter(ctx);
                    if(access!=200)return Results.StatusCode(access);
                    return Results.Json(store.ReadInventory());
                }finally{gate.Release();}
            }).RequireAuthorization();
            app.MapGet("/api/inventory/W1/summary",async (HttpContext ctx)=>{
                await gate.WaitAsync();try{
                    if(stopping)return Results.StatusCode(503);
                    var access=await CurrentWriter(ctx);
                    if(access!=200)return Results.StatusCode(access);
                    return Results.Json(store.ReadInventoryLedgerSummary());
                }finally{gate.Release();}
            }).RequireAuthorization();
            app.MapGet("/api/inventory/W1/movements",async (long watermark,long? before,string? lot,string? facility,HttpContext ctx)=>{
                await gate.WaitAsync();try{
                    if(stopping)return Results.StatusCode(503);
                    var access=await CurrentWriter(ctx);
                    if(access!=200)return Results.StatusCode(access);
                    if(watermark<0||before.HasValue&&(before.Value<=0||before.Value>watermark)||lot?.Length>128||facility?.Length>128)return Results.BadRequest();
                    var page=store.ReadInventoryMovementPage(watermark,before,string.IsNullOrEmpty(lot)?null:lot,string.IsNullOrEmpty(facility)?null:facility);
                    return page is null?Results.Json(new{outcome="ledger_changed"},statusCode:409):Results.Json(page);
                }finally{gate.Release();}
            }).RequireAuthorization();
            app.MapPost("/api/inventory/W1/transfer",async (HttpContext ctx,IAntiforgery anti,InventoryTransfer body)=>{
                if(!await Csrf(ctx,anti))return Results.StatusCode(403);
                var actor=ctx.User.FindFirstValue(ClaimTypes.NameIdentifier);
                if(string.IsNullOrWhiteSpace(actor))return Results.StatusCode(403);
                await gate.WaitAsync();try{
                    if(stopping)return Results.StatusCode(503);
                    var access=await CurrentWriter(ctx);
                    if(access!=200)return Results.StatusCode(access);
                    var result=store.TransferInventory(body,actor);
                    return Results.Json(new{result.outcome},statusCode:result.status);
                }finally{gate.Release();}
            }).RequireAuthorization();
            app.MapPost("/api/analytics/W1/cost",async (HttpContext ctx,IAntiforgery anti,CostInput body)=>{
                if(!await Csrf(ctx,anti))return Results.StatusCode(403);
                var actor=ctx.User.FindFirstValue(ClaimTypes.NameIdentifier);
                if(string.IsNullOrWhiteSpace(actor))return Results.StatusCode(403);
                await gate.WaitAsync();try{
                    if(stopping)return Results.StatusCode(503);
                    var access=await CurrentWriter(ctx);
                    if(access!=200)return Results.StatusCode(access);
                    var result=store.RecordCostVersion(body,actor);
                    return Results.Json(new{result.outcome},statusCode:result.status);
                }finally{gate.Release();}
            }).RequireAuthorization();
            app.MapGet("/api/analytics/W1",async (HttpContext ctx)=>{
                await gate.WaitAsync();try{
                    if(stopping)return Results.StatusCode(503);
                    var access=await CurrentWriter(ctx);
                    if(access!=200)return Results.StatusCode(access);
                    return Results.Json(store.ReadAnalytics());
                }finally{gate.Release();}
            }).RequireAuthorization();
            app.MapGet("/api/simulation/W1",async (bool? includeReplay,HttpContext ctx)=>{
                await gate.WaitAsync();try{
                    if(stopping)return Results.StatusCode(503);
                    var access=await CurrentWriter(ctx);
                    if(access!=200)return Results.StatusCode(access);
                    return Results.Json(store.ReadSimulation(includeReplay??true));
                }finally{gate.Release();}
            }).RequireAuthorization();
            app.MapGet("/api/simulation/W1/replay",async (long? before,HttpContext ctx)=>{
                await gate.WaitAsync();try{
                    if(stopping)return Results.StatusCode(503);
                    var access=await CurrentWriter(ctx);
                    if(access!=200)return Results.StatusCode(access);
                    if(before.HasValue&&before.Value<=0)return Results.BadRequest();
                    return Results.Json(store.ReadSimulationReplay(before));
                }finally{gate.Release();}
            }).RequireAuthorization();
            app.MapPost("/api/simulation/W1/backup",async (HttpContext ctx,IAntiforgery anti,OperationalBackupRequest body)=>{
                if(!await Csrf(ctx,anti))return Results.StatusCode(403);
                await gate.WaitAsync();try{
                    if(stopping)return Results.StatusCode(503);
                    var access=await CurrentWriter(ctx);
                    if(access!=200)return Results.StatusCode(access);
                    if(!body.confirmed)return Results.BadRequest();
                    try{return Results.Json(store.CreateOperationalBackup(connection,fixture,hash));}
                    catch(Exception ex) when(ex is IOException or UnauthorizedAccessException or SqliteException or InvalidOperationException){
                        return Results.Json(new{status="held",message="Backup or isolated restore could not be verified; live database was not replaced."},statusCode:409);
                    }
                }finally{gate.Release();}
            }).RequireAuthorization();
            app.MapPost("/api/simulation/W1",async (HttpContext ctx,IAntiforgery anti,SimAction body)=>{
                if(!await Csrf(ctx,anti))return Results.StatusCode(403);
                var actor=ctx.User.FindFirstValue(ClaimTypes.NameIdentifier);
                if(string.IsNullOrWhiteSpace(actor))return Results.StatusCode(403);
                await gate.WaitAsync();try{
                    if(stopping)return Results.StatusCode(503);
                    var access=await CurrentWriter(ctx);
                    if(access!=200)return Results.StatusCode(access);
                    var result=store.ChangeSimulation(body,actor);
                    return Results.Json(new{result.outcome},statusCode:result.status);
                }finally{gate.Release();}
            }).RequireAuthorization();
            app.MapGet("/api/geography/W1",async (HttpContext ctx)=>{
                await gate.WaitAsync();try{
                    if(stopping)return Results.StatusCode(503);
                    var access=await CurrentWriter(ctx);
                    if(access!=200)return Results.StatusCode(access);
                    return Results.Json(store.ReadGeography());
                }finally{gate.Release();}
            }).RequireAuthorization();
            app.MapPost("/api/optimise/W1/{operation}",async (HttpContext ctx,IAntiforgery anti,string operation,OptimiseRequest body)=>{
                if(operation!="preview"&&operation!="publish")return Results.NotFound();
                if(!await Csrf(ctx,anti))return Results.StatusCode(403);
                await gate.WaitAsync();try{
                    if(stopping)return Results.StatusCode(503);
                    var access=await CurrentWriter(ctx);
                    if(access!=200)return Results.StatusCode(access);
                    var result=store.Optimise(body,operation=="publish");
                    return Results.Json(new{result.result,result.outcome},statusCode:result.status);
                }finally{gate.Release();}
            }).RequireAuthorization();
            app.MapPost("/api/multi-stop/W1/publish",async (HttpContext ctx,IAntiforgery anti,MultiPublish body)=>{
                if(!await Csrf(ctx,anti))return Results.StatusCode(403);
                var actor=ctx.User.FindFirstValue(ClaimTypes.NameIdentifier);if(string.IsNullOrWhiteSpace(actor))return Results.StatusCode(403);
                await gate.WaitAsync();try{
                    if(stopping)return Results.StatusCode(503);
                    var access=await CurrentWriter(ctx);if(access!=200)return Results.StatusCode(access);
                    var result=store.PublishMultiStop(body,actor);return Results.Json(new{result.outcome},statusCode:result.status);
                }finally{gate.Release();}
            }).RequireAuthorization();
            app.MapPost("/api/multi-stop/W1/action",async (HttpContext ctx,IAntiforgery anti,MultiAction body)=>{
                if(!await Csrf(ctx,anti))return Results.StatusCode(403);
                var actor=ctx.User.FindFirstValue(ClaimTypes.NameIdentifier);if(string.IsNullOrWhiteSpace(actor))return Results.StatusCode(403);
                await gate.WaitAsync();try{
                    if(stopping)return Results.StatusCode(503);
                    var access=await CurrentWriter(ctx);if(access!=200)return Results.StatusCode(access);
                    var result=store.ChangeMultiStop(body,actor);return Results.Json(new{result.outcome},statusCode:result.status);
                }finally{gate.Release();}
            }).RequireAuthorization();
            app.MapPost("/api/shipments/W1",async (HttpContext ctx,IAntiforgery anti,ShipmentAction body)=>{
                if(!await Csrf(ctx,anti))return Results.StatusCode(403);
                var actor=ctx.User.FindFirstValue(ClaimTypes.NameIdentifier);
                if(string.IsNullOrWhiteSpace(actor))return Results.StatusCode(403);
                await gate.WaitAsync();try{
                    if(stopping)return Results.StatusCode(503);
                    var access=await CurrentWriter(ctx);
                    if(access!=200)return Results.StatusCode(access);
                    var result=store.ChangeShipment(body,actor);
                    return Results.Json(new{result.outcome},statusCode:result.status);
                }finally{gate.Release();}
            }).RequireAuthorization();
            app.MapGet("/api/planning/W1",async (HttpContext ctx)=>{
                await gate.WaitAsync();try{
                    if(stopping)return Results.StatusCode(503);
                    var access=await CurrentWriter(ctx);
                    if(access!=200)return Results.StatusCode(access);
                    return Results.Json(store.ReadPlanning());
                }finally{gate.Release();}
            }).RequireAuthorization();
            app.MapPost("/api/planning/W1",async (HttpContext ctx,IAntiforgery anti,PlanningAction body)=>{
                if(!await Csrf(ctx,anti))return Results.StatusCode(403);
                await gate.WaitAsync();try{
                    if(stopping)return Results.StatusCode(503);
                    var access=await CurrentWriter(ctx);
                    if(access!=200)return Results.StatusCode(access);
                    var result=store.ChangePlanning(body);
                    return Results.Json(new{result.outcome},statusCode:result.status);
                }finally{gate.Release();}
            }).RequireAuthorization();
            app.MapGet("/api/resources/W1",async (HttpContext ctx)=>{
                await gate.WaitAsync();try{
                    if(stopping)return Results.StatusCode(503);
                    var access=await CurrentWriter(ctx);
                    if(access!=200)return Results.StatusCode(access);
                    return Results.Json(store.ReadResources());
                }finally{gate.Release();}
            }).RequireAuthorization();
            app.MapPost("/api/resources/W1",async (HttpContext ctx,IAntiforgery anti,ResourceAction body)=>{
                if(!await Csrf(ctx,anti))return Results.StatusCode(403);
                await gate.WaitAsync();try{
                    if(stopping)return Results.StatusCode(503);
                    var access=await CurrentWriter(ctx);
                    if(access!=200)return Results.StatusCode(access);
                    var result=store.ChangeResource(body);
                    return Results.Json(new{result.outcome},statusCode:result.status);
                }finally{gate.Release();}
            }).RequireAuthorization();
            app.MapPost("/api/inventory/W1/operation",async (HttpContext ctx,IAntiforgery anti,InventoryOperation body)=>{
                if(!await Csrf(ctx,anti))return Results.StatusCode(403);
                var actor=ctx.User.FindFirstValue(ClaimTypes.NameIdentifier);
                if(string.IsNullOrWhiteSpace(actor))return Results.StatusCode(403);
                await gate.WaitAsync();try{
                    if(stopping)return Results.StatusCode(503);
                    var access=await CurrentWriter(ctx);
                    if(access!=200)return Results.StatusCode(access);
                    var result=store.OperateInventory(body,actor);
                    return Results.Json(new{result.outcome},statusCode:result.status);
                }finally{gate.Release();}
            }).RequireAuthorization();
        }
        app.MapPost("/api/step/{workspace}",async (string workspace,HttpContext ctx,IAntiforgery anti,StepBody body)=>{
            if(workspace!="W1"||!ctx.User.IsInRole("writer")){Count("scope_denied");return Results.StatusCode(403);}
            if(!await Csrf(ctx,anti)){Count("csrf_denied");return Results.StatusCode(403);}
            var actor=ctx.User.FindFirstValue(ClaimTypes.NameIdentifier);
            if(string.IsNullOrWhiteSpace(actor))return Results.StatusCode(403);
            await gate.WaitAsync();try{
                if(stopping)return Results.StatusCode(503);
                var access=await CurrentWriter(ctx);
                if(access!=200){Count("scope_denied");return Results.StatusCode(access);}
                var result=store.Step(body.eventId,body.quantity,actor);
                Count(result.outcome);return Results.Json(new{result.outcome,result.state},statusCode:result.outcome=="conflict"?409:200);
            }finally{gate.Release();}
        }).RequireAuthorization();
        // Control plane is the owned child's redirected stdin/stdout only.
        // It has no HTTP route, arbitrary filename or arbitrary command.
        app.MapPost("/api/observe",async (HttpContext ctx,IAntiforgery anti,Observation body)=>{
            if(!ctx.User.IsInRole("writer")||!await Csrf(ctx,anti))return Results.StatusCode(403);
            await gate.WaitAsync();try{
                if(stopping)return Results.StatusCode(503);
                var access=await CurrentWriter(ctx);
                if(access!=200){Count("scope_denied");return Results.StatusCode(access);}
                Count(body.online?"browser_online":"browser_offline");return Results.NoContent();
            }finally{gate.Release();}
        }).RequireAuthorization();
        void Emit(object value)=>Console.WriteLine(JsonSerializer.Serialize(value,new JsonSerializerOptions{PropertyNamingPolicy=JsonNamingPolicy.CamelCase}));
        bool KeysProtected()=>Directory.EnumerateFiles(keys,"*.xml").Any()&&Directory.EnumerateFiles(keys,"*.xml").All(p=>XDocument.Load(p).Descendants().Any(e=>e.Name.LocalName=="encryptedSecret"));
        if(synthetic is not null){
            try {
                await app.StartAsync();
                await synthetic(store,KeysProtected);
                using var timeout=new CancellationTokenSource(TimeSpan.FromSeconds(10));
                await app.StopAsync(timeout.Token);
                return 0;
            } finally {await app.DisposeAsync();gate.Dispose();}
        }
        if(conventionalStage is not null){
            try{
                // Create the protected key ring before advertising a usable first launch.
                _=app.Services.GetRequiredService<IDataProtectionProvider>().CreateProtector("preview-startup").Protect("ready");
                Need(KeysProtected(),"KEYS_NOT_PROTECTED");
                conventionalStage("STARTING_HTTPS");
                await app.StartAsync();
                conventionalStage("READY");
                await app.WaitForShutdownAsync();
                conventionalStage("STOPPED");
                return 0;
            }finally{await app.DisposeAsync();gate.Dispose();}
        }
        await app.StartAsync();
        Emit(new{stage="READY",pid=Environment.ProcessId,fixture_hash=hash,state=store.Snapshot(),keys_protected=KeysProtected(),fresh});
        using var deadline=new CancellationTokenSource(TimeSpan.FromSeconds(900));
        try {
            while(!deadline.IsCancellationRequested){
                var command=await Console.In.ReadLineAsync(deadline.Token);
                if(command is null)throw new InvalidOperationException("CONTROLLER_PIPE_CLOSED");
                await gate.WaitAsync(deadline.Token);
                try {
                    switch(command){
                        case "SNAPSHOT":
                            Emit(new{stage="SNAPSHOT",state=store.Snapshot(),counts=counts.ToDictionary(x=>x.Key,x=>x.Value),keys_protected=KeysProtected()});break;
                        case "BACKUP":
                            Need(!stopping,"STOPPING");
                            var dest=Path.Combine(root,"isolated-backup.db");
                            var sw=Stopwatch.StartNew();var restored=store.BackupTo(dest);
                            Emit(new{stage="BACKUP",state=restored,bytes=new FileInfo(dest).Length,elapsed_ms=sw.ElapsedMilliseconds,integrity=true,foreign_keys=true});break;
                        case "STOP":
                            stopping=true;
                            Emit(new{stage="STOPPING",state=store.Snapshot()});break;
                        default:throw new InvalidOperationException("UNKNOWN_CONTROL");
                    }
                }finally{gate.Release();}
                if(stopping)break;
            }
            Need(stopping,"SESSION_TIMEOUT");
            using var shutdown=new CancellationTokenSource(TimeSpan.FromSeconds(10));
            await app.StopAsync(shutdown.Token);
            Emit(new{stage="STOPPED",pid=Environment.ProcessId});
            return 0;
        }catch{Emit(new{stage="HELD",code="CONTROLLER_OR_RUNTIME_FAILURE"});return 2;}
        finally{await app.DisposeAsync();gate.Dispose();}

    }
}
