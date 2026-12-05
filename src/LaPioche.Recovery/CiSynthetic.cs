// D-203: disposable synthetic CI lane only; never physical acceptance.
using System.Net;
using System.Net.Http.Json;
using System.Net.Security;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text.Json;
using Microsoft.Data.Sqlite;

internal static class CiSynthetic
{
    const int Port=55019;
    const string Origin="https://localhost:55019";
    const string Branch="refs/heads/qa/d205-p1-persistence-01";
    static void Need(bool ok,string code){if(!ok)throw new InvalidOperationException(code);}
    static void Pass(string code)=>Console.WriteLine("D203_SYNTHETIC_PASS "+code);
    static string? Env(string key)=>Environment.GetEnvironmentVariable(key);
    static void Scope(bool shell)
    {
        Need(Env("GITHUB_ACTIONS")=="true"&&Env("RUNNER_ENVIRONMENT")=="github-hosted"&&
             Env("RUNNER_OS")=="Windows"&&Env("RUNNER_ARCH")=="X64"&&Env("GITHUB_RUN_ATTEMPT")=="1"&&
             Env("GITHUB_REPOSITORY")=="Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch"&&Env("GITHUB_REF")== (shell?"refs/heads/qa/d203-shell-03":Branch)&&
             Env("LAP_D203_SYNTHETIC")== (shell?"LAP-D203-CI-SHELL-03":"LAP-D205-P1-PERSISTENCE-01")&&OperatingSystem.IsWindows()&&Environment.Is64BitProcess&&
             System.Runtime.InteropServices.RuntimeInformation.FrameworkDescription==".NET 10.0.15","CI_SCOPE");
    }
    static HttpClient Client(X509Certificate2 cert)
    {
        var fingerprint=cert.GetCertHash(HashAlgorithmName.SHA256);
        var handler=new HttpClientHandler{AllowAutoRedirect=false,UseProxy=false,CookieContainer=new CookieContainer()};
        handler.ServerCertificateCustomValidationCallback=(req,remote,_,errors)=>{
            if(req.RequestUri?.Host!="localhost"||req.RequestUri.Port!=Port||remote is null||!CryptographicOperations.FixedTimeEquals(remote.GetCertHash(HashAlgorithmName.SHA256),fingerprint)||
                (errors&~SslPolicyErrors.RemoteCertificateChainErrors)!=SslPolicyErrors.None){Console.WriteLine("D203_TLS_CLIENT_IDENTITY_REJECT "+errors);return false;}
            using var chain=new X509Chain();
            chain.ChainPolicy.TrustMode=X509ChainTrustMode.CustomRootTrust;
            chain.ChainPolicy.CustomTrustStore.Add(cert);
            // This one in-memory, self-issued synthetic certificate has no revocation endpoint.
            // No system trust changes; dependency TLS/revocation and physical TLS remain unchanged.
            chain.ChainPolicy.RevocationMode=X509RevocationMode.NoCheck;
            chain.ChainPolicy.DisableCertificateDownloads=true;
            chain.ChainPolicy.ApplicationPolicy.Add(new Oid("1.3.6.1.5.5.7.3.1"));
            var valid=chain.Build(remote);
            if(!valid)Console.WriteLine("D203_TLS_CLIENT_CHAIN_REJECT "+string.Join(",",chain.ChainStatus.Select(x=>x.Status)));
            return valid;
        };
        return new HttpClient(handler){BaseAddress=new Uri(Origin),Timeout=TimeSpan.FromSeconds(15)};
    }
    static async Task<HttpResponseMessage> Send(HttpClient client,HttpMethod method,string path,int status,object? body=null,string? csrf=null,bool origin=true)
    {
        Need(path.StartsWith('/')&&!path.StartsWith("//"),"PATH");
        using var req=new HttpRequestMessage(method,path);
        if(body is not null)req.Content=JsonContent.Create(body);
        if(method==HttpMethod.Post&&origin)req.Headers.Add("Origin",Origin);
        if(csrf is not null)req.Headers.Add("X-Lap-CSRF",csrf);
        var response=await client.SendAsync(req);
        if((int)response.StatusCode!=status){var observed=(int)response.StatusCode;response.Dispose();throw new InvalidOperationException($"HTTP {path} expected={status} actual={observed}");}
        return response;
    }
    static async Task Status(HttpClient client,HttpMethod method,string path,int status,object? body=null,string? csrf=null,bool origin=true)
    {using var response=await Send(client,method,path,status,body,csrf,origin);}
    static async Task<string> Token(HttpClient client)
    {
        using var response=await Send(client,HttpMethod.Get,"/csrf",200);
        using var json=JsonDocument.Parse(await response.Content.ReadAsStringAsync());
        return json.RootElement.GetProperty("token").GetString()??throw new InvalidOperationException("CSRF_TOKEN");
    }
    static async Task<string> Login(HttpClient client,string password,bool negatives=false)
    {
        var token=await Token(client);
        if(negatives){
            await Status(client,HttpMethod.Post,"/login",403,new {user="fictional-writer",password});
            await Status(client,HttpMethod.Post,"/login",401,new {user="fictional-writer",password="wrong-synthetic-password"},token);
        }
        using var response=await Send(client,HttpMethod.Post,"/login",204,new {user="fictional-writer",password},token);
        Need(response.Headers.TryGetValues("Set-Cookie",out var values)&&values.Any(x=>x.StartsWith("__Host-LapP019=")&&x.Contains("; secure",StringComparison.OrdinalIgnoreCase)&&x.Contains("; httponly",StringComparison.OrdinalIgnoreCase)&&x.Contains("samesite=strict",StringComparison.OrdinalIgnoreCase)),"COOKIE_FLAGS");
        return await Token(client);
    }
    static async Task<State> Snapshot(HttpClient client)
    {
        using var response=await Send(client,HttpMethod.Get,"/api/state/W1",200);
        return await response.Content.ReadFromJsonAsync<State>()??throw new InvalidOperationException("STATE_JSON");
    }
    static void Check(State s,int cursor,int stock,int tick)
    {
        Need(s.cursor==cursor&&s.stock==stock&&s.tick==tick&&s.receipts==cursor&&s.ledger==cursor&&
            s.audit==cursor&&s.outbox==cursor&&s.digest.Length==64&&s.digest.All(Uri.IsHexDigit),"STATE_ORACLE");
    }
    static async Task<State> Step(HttpClient client,string token,string id,int quantity,int status,string outcome)
    {
        using var response=await Send(client,HttpMethod.Post,"/api/step/W1",status,new {eventId=id,quantity},token);
        using var json=JsonDocument.Parse(await response.Content.ReadAsStringAsync());
        Need(json.RootElement.GetProperty("outcome").GetString()==outcome,"STEP_OUTCOME");
        return json.RootElement.GetProperty("state").Deserialize<State>()??throw new InvalidOperationException("STEP_STATE");
    }
    // The migration cases use only copies of the verified disposable backup.
    static void SchemaChecks(string scratch,string root,string fixturePath,State saved)
    {
        var bytes=File.ReadAllBytes(fixturePath);
        var fixture=JsonSerializer.Deserialize<Scenario>(bytes)??throw new InvalidOperationException("FIXTURE");
        var hash=Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();
        var source=Path.Combine(root,"isolated-backup.db");
        var sourceHash=Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(source)));
        string Connection(string p)=>new SqliteConnectionStringBuilder{DataSource=p,Mode=SqliteOpenMode.ReadWrite,Pooling=false,ForeignKeys=true,DefaultTimeout=5}.ToString();
        RecoveryStore Store(string p)=>new(Connection(p),fixture,hash);
        void Sql(string p,string sql){
            using var c=new SqliteConnection(Connection(p));c.Open();
            using var cmd=c.CreateCommand();cmd.CommandText=sql;cmd.ExecuteNonQuery();
        }
        string Scalar(string p,string sql){
            using var c=new SqliteConnection(Connection(p));c.Open();
            using var cmd=c.CreateCommand();cmd.CommandText=sql;
            return Convert.ToString(cmd.ExecuteScalar(),System.Globalization.CultureInfo.InvariantCulture)??"";
        }
        string Clone(string name){
            var p=Path.Combine(scratch,name+".db");File.Copy(source,p);return p;
        }
        void Legacy(string p)=>Sql(p,"DROP TABLE p_schema_history; DROP INDEX p_audit_actor_seq; PRAGMA user_version=0;");
        void Mark(string id)=>Console.WriteLine("D205_SCHEMA_PASS "+id);
        Need(Scalar(source,"PRAGMA user_version")=="1"&&Store(source).Snapshot()==saved,"FRESH_V1");Mark("M01_FRESH_VERSION_AND_BACKUP");
        var legacy=Clone("legacy");Legacy(legacy);
        var store=Store(legacy);
        Need(store.LegacySnapshot()==saved,"LEGACY_BASELINE");
        try{store.Initialise(false);throw new Exception("LEGACY_STARTED");}
        catch(InvalidOperationException e) when(e.Message=="SCHEMA_VERSION"){}
        Mark("M02_LEGACY_STARTUP_DENIED");
        var backup=Path.Combine(scratch,"pre-migration.db");
        Need(store.MigrateLegacyToV1(backup)==saved&&Store(backup).LegacySnapshot()==saved&&Scalar(legacy,"PRAGMA user_version")=="1","MIGRATION_PARITY");
        store.Initialise(false);
        Need(store.Snapshot()==saved,"MIGRATION_REOPEN");Mark("M03_MIGRATION_BACKUP_REOPEN");
        var future=Clone("future");Sql(future,"PRAGMA user_version=99");
        try{Store(future).Initialise(false);throw new Exception("FUTURE_STARTED");}
        catch(InvalidOperationException e) when(e.Message=="SCHEMA_VERSION"){}
        Need(Scalar(future,"PRAGMA user_version")=="99","FUTURE_MUTATED");Mark("M04_UNKNOWN_VERSION_DENIED");
        var broken=Clone("broken");Legacy(broken);Sql(broken,"CREATE TABLE p_schema_history(unexpected INTEGER)");
        var rollback=Path.Combine(scratch,"rollback-backup.db");
        try{Store(broken).MigrateLegacyToV1(rollback);throw new Exception("CONFLICT_MIGRATED");}
        catch(SqliteException e) when(e.SqliteErrorCode==1){}
        Need(Scalar(broken,"PRAGMA user_version")=="0"&&
             Scalar(broken,"SELECT count(*) FROM sqlite_master WHERE type='index' AND name='p_audit_actor_seq'")=="0"&&
             Store(broken).LegacySnapshot()==saved&&Store(rollback).LegacySnapshot()==saved,"ROLLBACK_PARITY");
        Mark("M05_TRANSACTION_ROLLBACK");
        // Opened source copy may have SQLite header housekeeping; the original live DB is
        // checked again by S07. Require the original backup's logical state and version.
        Need(Store(source).Snapshot()==saved&&Scalar(source,"PRAGMA user_version")=="1","SOURCE_BACKUP_MUTATED");
        var finalHash=Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(source)));
        Need(sourceHash==finalHash,"SOURCE_BACKUP_BYTES");Mark("M06_ORIGINAL_BACKUP_PRESERVED");
        Console.WriteLine("D205_SCHEMA_PASS_TOTAL checks=6");
    }
    internal static async Task<int> Run(bool shell=false)
    {
        Need(!shell,"RETIRED_SHELL_LANE");
        Scope(shell);
        var temp=Env("RUNNER_TEMP")??throw new InvalidOperationException("RUNNER_TEMP");
        var scratch=Path.Combine(temp,shell?"lap-d203-shell-03":"lap-d205-p1-persistence-01");
        Need(!Directory.Exists(scratch)&&!File.Exists(scratch),"SCRATCH_EXISTS");
        Directory.CreateDirectory(scratch);
        var root=Path.Combine(scratch,"original");Directory.CreateDirectory(root);
        var restored=Path.Combine(scratch,"restored");Directory.CreateDirectory(restored);
        try {
            var source=Directory.GetCurrentDirectory();
            var fixture=Path.Combine(source,"fixture.json");
            var web=Path.Combine(source,"web");
            using var rsa=RSA.Create(2048);
            var request=new CertificateRequest("CN=localhost",rsa,HashAlgorithmName.SHA256,RSASignaturePadding.Pkcs1);
            var san=new SubjectAlternativeNameBuilder();san.AddDnsName("localhost");request.CertificateExtensions.Add(san.Build());
            request.CertificateExtensions.Add(new X509BasicConstraintsExtension(false,false,0,true));
            request.CertificateExtensions.Add(new X509KeyUsageExtension(X509KeyUsageFlags.DigitalSignature|X509KeyUsageFlags.KeyEncipherment,true));
            request.CertificateExtensions.Add(new X509EnhancedKeyUsageExtension(new OidCollection{new Oid("1.3.6.1.5.5.7.3.1")},true));
            using var generated=request.CreateSelfSigned(DateTimeOffset.UtcNow.AddMinutes(-5),DateTimeOffset.UtcNow.AddHours(1));
            // Reuse the proven D-118 temporary Windows native user-key import.
            // No trust-store change, PersistKeySet, machine key or on-disk PFX.
            var pfxPassword=Convert.ToHexString(RandomNumberGenerator.GetBytes(32));
            var pfx=generated.Export(X509ContentType.Pkcs12,pfxPassword);
            X509Certificate2 ImportTemporary(){
                try{return X509CertificateLoader.LoadPkcs12(pfx,pfxPassword,X509KeyStorageFlags.UserKeySet);}
                finally{CryptographicOperations.ZeroMemory(pfx);}
            }
            using var cert=ImportTemporary();
            Need(cert.HasPrivateKey&&CryptographicOperations.FixedTimeEquals(cert.GetCertHash(HashAlgorithmName.SHA256),generated.GetCertHash(HashAlgorithmName.SHA256)),"TEMP_CERT_IMPORT");
            Console.WriteLine("D203_TLS_TEMP_USER_KEY_IMPORT verified");
            var password="Aa1!"+Convert.ToHexString(RandomNumberGenerator.GetBytes(24));
            Environment.SetEnvironmentVariable("LAP_P019_EPHEMERAL_PASSWORD",password);
            if(shell){
                Need(await Program.RunHost(root,fixture,web,Port,cert,async(store,keys)=>{
                    var spki=Convert.ToBase64String(SHA256.HashData(rsa.ExportSubjectPublicKeyInfo()));
                    await CiShellBrowser.Run(source,scratch,password,spki);
                    Check(store.Snapshot(),1,7,10);
                    Need(keys(),"DPAPI_KEYS");
                    Console.WriteLine("D203_SHELL_PASS B08_PERSISTED_SERVER_ORACLE");
                })==0,"SHELL_HOST_EXIT");
                return 0;
            }
            State? checkpoint=null,final=null;
            Need(await Program.RunHost(root,fixture,web,Port,cert,async(store,keys)=>{
                using var client=Client(cert);
                await Status(client,HttpMethod.Get,"/health",200);
                using(var shell=await Send(client,HttpMethod.Get,"/",200)){
                    var html=await shell.Content.ReadAsStringAsync();
                    Need(html.Contains("Fictional recovery fixture")&&html.Contains("Basemap: unavailable")&&html.Contains("Routing: unavailable"),"SHELL_LABEL");
                    Need(shell.Headers.TryGetValues("Content-Security-Policy",out var csp)&&csp.Single().Contains("connect-src 'self'"),"CSP");
                }
                await Status(client,HttpMethod.Get,"/api/state/W1",401);Pass("S01_HEALTH_SHELL_ANONYMOUS_DENIAL");
                var token=await Login(client,password,true);Pass("S02_REAL_IDENTITY_LOGIN_COOKIE");
                var initial=await Snapshot(client);Check(initial,0,10,0);
                await Status(client,HttpMethod.Get,"/api/state/W2",403);
                await Status(client,HttpMethod.Post,"/api/step/W2",403,new {eventId="E01",quantity=3},token);
                await Status(client,HttpMethod.Post,"/api/step/W1",403,new {eventId="E01",quantity=3});
                await Status(client,HttpMethod.Post,"/api/step/W1",403,new {eventId="E01",quantity=3},token,false);
                Need(await Snapshot(client)==initial,"DENIAL_MUTATED");Pass("S03_SCOPE_CSRF_NO_MUTATION");
                var one=await Step(client,token,"E01",3,200,"committed");Check(one,1,7,10);
                Need(await Step(client,token,"E01",3,200,"duplicate")==one,"DUPLICATE_MUTATED");
                Need(await Step(client,token,"E02",9,409,"conflict")==one,"CONFLICT_MUTATED");
                Need(await Step(client,token,"E03",1,409,"conflict")==one,"ORDER_MUTATED");
                checkpoint=await Step(client,token,"E02",2,200,"committed");Check(checkpoint,2,5,20);
                Need(await Snapshot(client)==checkpoint&&store.Snapshot()==checkpoint,"COMMIT_PARITY");Pass("S04_COMMIT_DUPLICATE_CONFLICT_ORDER");
                Need(keys(),"DPAPI_KEYS");
                Need(store.BackupTo(Path.Combine(root,"isolated-backup.db"))==checkpoint,"BACKUP_PARITY");Pass("S05_BACKUP_INTEGRITY_DIGEST");
                await Status(client,HttpMethod.Post,"/logout",204,null,token);
                await Status(client,HttpMethod.Get,"/api/state/W1",401);Pass("S06_LOGOUT");
            })==0,"FIRST_HOST_EXIT");
            var saved=checkpoint??throw new InvalidOperationException("CHECKPOINT_MISSING");
            SchemaChecks(scratch,root,fixture,saved);
            File.Copy(Path.Combine(root,"isolated-backup.db"),Path.Combine(restored,"proof.db"));
            File.Copy(Path.Combine(root,"initialised"),Path.Combine(restored,"initialised"));
            Directory.CreateDirectory(Path.Combine(restored,"keys"));
            foreach(var key in Directory.EnumerateFiles(Path.Combine(root,"keys"),"*.xml"))
                File.Copy(key,Path.Combine(restored,"keys",Path.GetFileName(key)));
            Need(await Program.RunHost(root,fixture,web,Port,cert,async(store,keys)=>{
                using var client=Client(cert);
                var token=await Login(client,password);
                Need(keys()&&await Snapshot(client)==saved&&store.Snapshot()==saved,"REOPEN_PARITY");
                final=await Step(client,token,"E03",1,200,"committed");Check(final,3,4,30);
                Pass("S07_HOST_REOPEN_RESUME");
            })==0,"SECOND_HOST_EXIT");
            Need(await Program.RunHost(restored,fixture,web,Port,cert,async(store,keys)=>{
                using var client=Client(cert);
                var token=await Login(client,password);
                Need(keys()&&await Snapshot(client)==saved&&store.Snapshot()==saved,"RESTORED_PARITY");
                var replay=await Step(client,token,"E03",1,200,"committed");
                Check(replay,3,4,30);Need(replay==final,"RESTORED_FINAL_DIGEST");
                Pass("S08_RESTORED_BACKUP_RESUME");
            })==0,"RESTORED_HOST_EXIT");
        }finally {
            Environment.SetEnvironmentVariable("LAP_P019_EPHEMERAL_PASSWORD",null);
            Directory.Delete(scratch,true);
            Need(!Directory.Exists(scratch),"CLEANUP");
            if(shell)Console.WriteLine("D203_SHELL_CLEANUP verified");
        }
        Pass("S09_CLEANUP");
        Console.WriteLine("D203_FUNCTIONAL_PASS checks=9 physical_acceptance=NOT_RUN process_restart=NOT_RUN");
        return 0;
    }
}
