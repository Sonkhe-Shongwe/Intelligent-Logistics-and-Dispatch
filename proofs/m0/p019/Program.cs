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

sealed class ProofDb(DbContextOptions<ProofDb> options):IdentityDbContext<IdentityUser>(options) { }
sealed record LoginBody(string user,string password);
sealed record StepBody(string eventId,int quantity);
static class Program
{
    static bool SourceOnly()=>true; // A separately authorised activation must replace the guard.
    static void Need(bool ok,string code){if(!ok)throw new InvalidOperationException(code);}
    static string HashFile(string p){using var f=File.OpenRead(p);return Convert.ToHexString(SHA256.HashData(f)).ToLowerInvariant();}
    static async Task<int> Main(string[] args)
    {
        if(SourceOnly()){Console.WriteLine("SOURCE_ONLY");return 2;}
        // Controller must independently verify same-user/session medium token before resume.
        using var identity=WindowsIdentity.GetCurrent();
        Need(OperatingSystem.IsWindows()&&Environment.Is64BitProcess&&!new WindowsPrincipal(identity).IsInRole(WindowsBuiltInRole.Administrator),"PRIVILEGE");
        Need(args.Length==5,"ARGUMENTS");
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
        var fbytes=File.ReadAllBytes(fixturePath);
        var fixture=JsonSerializer.Deserialize<Scenario>(fbytes)??throw new InvalidOperationException("FIXTURE");
        Need(fixture.fixture_id=="LAP-P019-RECOVERY-1"&&fixture.fictional&&fixture.workspace=="W1"&&fixture.denied_workspace=="W2"&&fixture.initial_stock==10&&fixture.initial_cursor==0&&fixture.events.SequenceEqual(new[]{new EventSpec("E01",10,3,7),new EventSpec("E02",20,2,5),new EventSpec("E03",30,1,4)}),"FIXTURE_IDENTITY");
        var hash=Convert.ToHexString(SHA256.HashData(fbytes)).ToLowerInvariant();
        // Root, web and key paths must have been validated private, non-reparse,
        // separate from source/static roots by reviewed controller.
        Need(Directory.Exists(root)&&Directory.Exists(webRoot),"ROOT");
        var dbPath=Path.Combine(root,"proof.db");var keys=Path.Combine(root,"keys");
        var marker=Path.Combine(root,"initialised");
        var fresh=!File.Exists(dbPath);
        Need(fresh?!File.Exists(marker):File.Exists(marker)&&File.ReadAllText(marker)==hash,"INITIALISATION_HELD");
        if(!fresh)Need(Directory.Exists(keys)&&Directory.EnumerateFiles(keys,"*.xml").Any(),"KEYS_MISSING");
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
        b.WebHost.UseKestrel(k=>k.Listen(IPAddress.Loopback,port,l=>l.UseHttps(cert)));
        b.Services.AddDbContext<ProofDb>(o=>o.UseSqlite(connection));
        b.Services.AddIdentity<IdentityUser,IdentityRole>(o=>{
            o.Lockout.MaxFailedAccessAttempts=3;o.Lockout.DefaultLockoutTimeSpan=TimeSpan.FromMinutes(5);
            o.Password.RequiredLength=16;
        }).AddEntityFrameworkStores<ProofDb>();
        b.Services.AddDataProtection().SetApplicationName("LAP-P019-RECOVERY-1").PersistKeysToFileSystem(new DirectoryInfo(keys)).ProtectKeysWithDpapi();
        b.Services.ConfigureApplicationCookie(o=>{
            o.Cookie.Name="__Host-LapP019";o.Cookie.Path="/";o.Cookie.HttpOnly=true;o.Cookie.SameSite=SameSiteMode.Strict;o.Cookie.SecurePolicy=CookieSecurePolicy.Always;
            o.Events.OnRedirectToLogin=c=>{c.Response.StatusCode=401;return Task.CompletedTask;};
            o.Events.OnRedirectToAccessDenied=c=>{c.Response.StatusCode=403;return Task.CompletedTask;};
        });
        b.Services.AddAntiforgery(o=>{o.HeaderName="X-Lap-CSRF";o.Cookie.Name="__Host-LapP019Csrf";o.Cookie.Path="/";o.Cookie.HttpOnly=true;o.Cookie.SameSite=SameSiteMode.Strict;o.Cookie.SecurePolicy=CookieSecurePolicy.Always;});
        var app=b.Build();
        var store=new RecoveryStore(connection,fixture,hash);
        using(var scope=app.Services.CreateScope()){
            var db=scope.ServiceProvider.GetRequiredService<ProofDb>();
            var users=scope.ServiceProvider.GetRequiredService<UserManager<IdentityUser>>();
            var roles=scope.ServiceProvider.GetRequiredService<RoleManager<IdentityRole>>();
            if(fresh){
                Need(await db.Database.EnsureCreatedAsync(),"SEED_SCHEMA");
                var pw=Environment.GetEnvironmentVariable("LAP_P019_EPHEMERAL_PASSWORD");
                Environment.SetEnvironmentVariable("LAP_P019_EPHEMERAL_PASSWORD",null);
                Need(pw is not null&&pw.Length>=24,"EPHEMERAL_SEED");
                Need((await roles.CreateAsync(new IdentityRole("writer"))).Succeeded,"ROLE_SEED");
                var u=new IdentityUser{UserName="fictional-writer"};
                Need((await users.CreateAsync(u,pw!)).Succeeded&& (await users.AddToRoleAsync(u,"writer")).Succeeded,"USER_SEED");
                store.Initialise(true);
                File.WriteAllText(marker,hash);
            } else {
                Need(await users.FindByNameAsync("fictional-writer") is not null,"USER_MISSING");
                store.Initialise(false);
            }
        }
        app.Use(async (ctx,next)=>{
            if(!ctx.Request.IsHttps||ctx.Request.Host.Host!="localhost"||ctx.Request.Host.Port!=port){ctx.Response.StatusCode=400;return;}
            ctx.Response.Headers["Cache-Control"]="no-store";
            ctx.Response.Headers["Content-Security-Policy"]="default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'";
            ctx.Response.Headers["Referrer-Policy"]="no-referrer";ctx.Response.Headers["X-Content-Type-Options"]="nosniff";
            await next();
        });
        app.UseAuthentication();app.UseAuthorization();
        async Task<bool> Csrf(HttpContext ctx,IAntiforgery anti){
            if(ctx.Request.Headers.Origin.ToString()!="https://localhost:"+port)return false;
            try{await anti.ValidateRequestAsync(ctx);return true;}catch(AntiforgeryValidationException){return false;}
        }
        app.MapGet("/health",()=>Results.Json(new{ready=true,pid=Environment.ProcessId,fictional=true}));
        app.MapGet("/",()=>Results.File(Path.Combine(webRoot,"index.html"),"text/html"));
        app.MapGet("/ui.js",()=>Results.File(Path.Combine(webRoot,"ui.js"),"application/javascript"));
        app.MapGet("/ui.css",()=>Results.File(Path.Combine(webRoot,"ui.css"),"text/css"));
        app.MapGet("/csrf",(HttpContext ctx,IAntiforgery anti)=>Results.Json(new{token=anti.GetAndStoreTokens(ctx).RequestToken}));
        app.MapPost("/login",async (HttpContext ctx,IAntiforgery anti,SignInManager<IdentityUser> sign,LoginBody body)=>{
            if(!await Csrf(ctx,anti))return Results.StatusCode(403);
            var result=await sign.PasswordSignInAsync(body.user,body.password,false,true);
            return result.Succeeded?Results.NoContent():Results.StatusCode(401);
        });
        app.MapPost("/logout",async (HttpContext ctx,IAntiforgery anti,SignInManager<IdentityUser> sign)=>{
            if(!await Csrf(ctx,anti))return Results.StatusCode(403);
            await sign.SignOutAsync();return Results.NoContent();
        }).RequireAuthorization();
        app.MapGet("/api/state/{workspace}",(string workspace,HttpContext ctx)=>
            workspace=="W1"&&ctx.User.IsInRole("writer")?Results.Json(store.Snapshot()):Results.StatusCode(403)).RequireAuthorization();
        app.MapPost("/api/step/{workspace}",async (string workspace,HttpContext ctx,IAntiforgery anti,StepBody body)=>{
            if(workspace!="W1"||!ctx.User.IsInRole("writer")||!await Csrf(ctx,anti))return Results.StatusCode(403);
            var actor=ctx.User.FindFirstValue(ClaimTypes.NameIdentifier);
            if(string.IsNullOrWhiteSpace(actor))return Results.StatusCode(403);
            var result=store.Step(body.eventId,body.quantity,actor);
            return Results.Json(new{result.outcome,result.state},statusCode:result.outcome=="conflict"?409:200);
        }).RequireAuthorization();
        // Shutdown/backup are controller-owned operations in the next reviewed
        // source revision, not unauthenticated web routes. No external networking.
        await app.StartAsync();
        Console.WriteLine(JsonSerializer.Serialize(new{stage="READY_REVIEW_REQUIRED",pid=Environment.ProcessId,fixture_hash=hash,port}));
        await app.WaitForShutdownAsync();await app.DisposeAsync();
        return 0;
    }
}
