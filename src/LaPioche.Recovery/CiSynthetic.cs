// D-203: disposable synthetic CI lane only; never physical acceptance.
using System.Net;
using System.Net.Http.Json;
using System.Net.Security;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text.Json;
using Microsoft.Data.Sqlite;

internal static partial class CiSynthetic
{
    const int Port=55019;
    const string Origin="https://localhost:55019";
    const string Branch="refs/heads/qa/d205-p1-integration-01";
    static void Need(bool ok,string code){if(!ok)throw new InvalidOperationException(code);}
    static void Pass(string code)=>Console.WriteLine("D203_SYNTHETIC_PASS "+code);
    static string? Env(string key)=>Environment.GetEnvironmentVariable(key);
    static void Scope(bool shell)
    {
        Need(Env("GITHUB_ACTIONS")=="true"&&Env("RUNNER_ENVIRONMENT")=="github-hosted"&&
             Env("RUNNER_OS")=="Windows"&&Env("RUNNER_ARCH")=="X64"&&Env("GITHUB_RUN_ATTEMPT")=="1"&&
             Env("GITHUB_REPOSITORY")=="Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch"&&((Env("GITHUB_REF")==Branch&&Env("LAP_D203_SYNTHETIC")=="LAP-D205-P1-INTEGRATION-01")||
             (!shell&&Env("GITHUB_REF")=="refs/heads/main"&&Env("GITHUB_WORKFLOW_REF")=="Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/.github/workflows/integration-ci.yml@refs/heads/main"&&Env("LAP_D203_SYNTHETIC")=="LAP-D218-INTEGRATION")||
             (shell&&Env("GITHUB_REF")=="refs/heads/main"&&Env("GITHUB_WORKFLOW_REF")=="Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/.github/workflows/browser-ci.yml@refs/heads/main"&&Env("LAP_D203_SYNTHETIC")=="LAP-D219-BROWSER")||
             (Env("GITHUB_REF")=="refs/heads/main"&&Env("GITHUB_WORKFLOW_REF")=="Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/.github/workflows/milestone-ci.yml@refs/heads/main"&&Env("LAP_D203_SYNTHETIC")=="LAP-D220-MILESTONE"))&&OperatingSystem.IsWindows()&&Environment.Is64BitProcess&&
             System.Runtime.InteropServices.RuntimeInformation.FrameworkDescription==".NET 10.0.15","CI_SCOPE");
    }
    static HttpClient Client(X509Certificate2 cert,CookieContainer? cookies=null)
    {
        var fingerprint=cert.GetCertHash(HashAlgorithmName.SHA256);
        var handler=new HttpClientHandler{AllowAutoRedirect=false,UseProxy=false,CookieContainer=cookies??new CookieContainer()};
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
    sealed class CiClock:TimeProvider
    {
        long offset;
        public override DateTimeOffset GetUtcNow()=>DateTimeOffset.UtcNow.AddTicks(Interlocked.Read(ref offset));
        internal void Advance(TimeSpan delta)=>Interlocked.Add(ref offset,delta.Ticks);
    }
    static void LifecyclePass(string code)=>Console.WriteLine("D205_LIFECYCLE_PASS "+code);
    static void AuthPass(string code)=>Console.WriteLine("D205_AUTH_PASS "+code);
    static void WriterGrant(string root,bool grant)
    {
        var connection=new SqliteConnectionStringBuilder{DataSource=Path.Combine(root,"proof.db"),Mode=SqliteOpenMode.ReadWrite,Pooling=false,ForeignKeys=true,DefaultTimeout=5}.ToString();
        using var db=new SqliteConnection(connection);db.Open();
        using var cmd=db.CreateCommand();
        cmd.CommandText=grant?
            "INSERT INTO AspNetUserRoles(UserId,RoleId) SELECT u.Id,r.Id FROM AspNetUsers u CROSS JOIN AspNetRoles r WHERE u.UserName='fictional-writer' AND r.Name='writer'":
            "DELETE FROM AspNetUserRoles WHERE UserId=(SELECT Id FROM AspNetUsers WHERE UserName='fictional-writer') AND RoleId=(SELECT Id FROM AspNetRoles WHERE Name='writer')";
        Need(cmd.ExecuteNonQuery()==1,"FIXTURE_GRANT");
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
        // D221: verify separate directory version, immutable seed and relational guards on isolated clones.
        var dir=Clone("directory-constraints");var ds=Store(dir);
        ds.Initialise(false);ds.Initialise(false);
        var w1=ds.ReadDirectory("W1");var w2=ds.ReadDirectory("W2");
        Need(w1.facilities.Length==2&&w1.employees.Length==3&&w2.facilities.Length==1&&w2.employees.Length==1&&
             w1.facilities[0].id==w2.facilities[0].id&&w1.facilities[0].name!=w2.facilities[0].name&&ds.Snapshot()==saved,"DIRECTORY_SEED");
        Console.WriteLine("D221_DIRECTORY_PASS D01_SEED_SCOPE_REOPEN");
        void RejectDirectorySql(string sql){
            try{Sql(dir,sql);throw new InvalidOperationException("DIRECTORY_CONSTRAINT_ACCEPTED");}
            catch(SqliteException ex) when(ex.SqliteErrorCode==19){}
        }
        RejectDirectorySql("UPDATE p_facility SET latitude=91,longitude=0 WHERE workspace='W1' AND id='FAC-01'");
        RejectDirectorySql("UPDATE p_facility SET latitude=NULL,longitude=0 WHERE workspace='W1' AND id='FAC-01'");
        RejectDirectorySql("UPDATE p_facility SET factory=0,distribution_centre=0 WHERE workspace='W1' AND id='FAC-01'");
        RejectDirectorySql("INSERT INTO p_employee VALUES('W1','EMP-01','Duplicate','Operations',1)");
        RejectDirectorySql("INSERT INTO p_employee VALUES('W3','EMP-01','Unknown','Operations',1)");
        Need(ds.Snapshot()==saved,"DIRECTORY_CONSTRAINT_MUTATED");
        Sql(dir,"UPDATE p_directory_schema_history SET version=99");
        try{ds.Initialise(false);throw new InvalidOperationException("DIRECTORY_FUTURE_ADMITTED");}
        catch(InvalidOperationException ex) when(ex.Message=="DIRECTORY_SCHEMA_VERSION"){}
        Need(Scalar(dir,"SELECT version FROM p_directory_schema_history")=="99","DIRECTORY_VERSION_MUTATED");
        var missingDir=Clone("directory-missing");Sql(missingDir,"DROP TABLE p_directory_schema_history");
        try{Store(missingDir).Initialise(false);throw new InvalidOperationException("DIRECTORY_MISSING_ADMITTED");}
        catch(InvalidOperationException ex) when(ex.Message=="DIRECTORY_SCHEMA_MISSING"){}
        Console.WriteLine("D221_DIRECTORY_PASS D02_CONSTRAINTS_VERSION_DENIAL");
        // D222: isolated clone negatives, deterministic reopen and unchanged previous directory.
        var fleetPath=Clone("fleet-constraints");var fs=Store(fleetPath);
        fs.Initialise(false);fs.Initialise(false);
        var fv1=fs.ReadFleet("W1");var fv2=fs.ReadFleet("W2");
        Need(fv1.vehicles.Length==4&&fv2.vehicles.Length==1&&fv1.vehicles[0].id==fv2.vehicles[0].id&&
             fv1.vehicles[0].name!=fv2.vehicles[0].name&&fs.Snapshot()==saved&&
             fs.ReadDirectory("W1").facilities.SequenceEqual(Store(source).ReadDirectory("W1").facilities)&&
             fs.ReadDirectory("W1").employees.SequenceEqual(Store(source).ReadDirectory("W1").employees),"FLEET_SEED");
        Console.WriteLine("D222_FLEET_PASS V01_SEED_SCOPE_REOPEN");
        void RejectFleetSql(string sql){
            try{Sql(fleetPath,sql);throw new InvalidOperationException("FLEET_CONSTRAINT_ACCEPTED");}
            catch(SqliteException ex) when(ex.SqliteErrorCode==19){}
        }
        RejectFleetSql("UPDATE p_vehicle SET payload_kg=-1 WHERE workspace='W1' AND id='VEH-01'");
        RejectFleetSql("UPDATE p_vehicle SET payload_kg=1.5 WHERE workspace='W1' AND id='VEH-01'");
        RejectFleetSql("UPDATE p_vehicle SET category='Unknown' WHERE workspace='W1' AND id='VEH-01'");
        RejectFleetSql("UPDATE p_vehicle SET active=0 WHERE workspace='W1' AND id='VEH-01'");
        RejectFleetSql("UPDATE p_vehicle SET availability='Inactive' WHERE workspace='W1' AND id='VEH-01'");
        RejectFleetSql("INSERT INTO p_vehicle VALUES('W1','VEH-01','Duplicate','Truck','Freight',1000,1,'Available')");
        RejectFleetSql("INSERT INTO p_vehicle VALUES('W3','VEH-01','Unknown','Truck','Freight',1000,1,'Available')");
        Need(fs.Snapshot()==saved&&fs.ReadFleet("W1").vehicles.SequenceEqual(fv1.vehicles),"FLEET_CONSTRAINT_MUTATED");
        Sql(fleetPath,"UPDATE p_fleet_schema_history SET version=99");
        try{fs.Initialise(false);throw new InvalidOperationException("FLEET_FUTURE_ADMITTED");}
        catch(InvalidOperationException ex) when(ex.Message=="FLEET_SCHEMA_VERSION"){}
        Need(Scalar(fleetPath,"SELECT version FROM p_fleet_schema_history")=="99","FLEET_VERSION_MUTATED");
        var missingFleet=Clone("fleet-missing");Sql(missingFleet,"DROP TABLE p_fleet_schema_history; DROP TABLE p_vehicle;");
        try{Store(missingFleet).Initialise(false);throw new InvalidOperationException("FLEET_MISSING_ADMITTED");}
        catch(InvalidOperationException ex) when(ex.Message=="FLEET_SCHEMA_MISSING"){}
        Need(Scalar(missingFleet,"SELECT count(*) FROM sqlite_master WHERE name IN ('p_vehicle','p_fleet_schema_history')")=="0","FLEET_SILENT_MIGRATION");
        Console.WriteLine("D222_FLEET_PASS V02_CONSTRAINTS_VERSION_DENIAL");
        // D225: separate customer seed, constraints and fail-closed version admission.
        var customerPath=Clone("customer-constraints");var customerStore=Store(customerPath);
        customerStore.Initialise(false);customerStore.Initialise(false);
        var cw1=customerStore.ReadCustomers("W1");var cw2=customerStore.ReadCustomers("W2");
        Need(cw1.customers.Length==3&&cw2.customers.Length==1&&cw1.customers[0].id==cw2.customers[0].id&&
             cw1.customers[0].name!=cw2.customers[0].name&&cw1.customers.Count(x=>x.active)==2&&
             customerStore.Snapshot()==saved&&customerStore.ReadFleet("W1").vehicles.SequenceEqual(Store(source).ReadFleet("W1").vehicles)&&
             customerStore.ReadDirectory("W1").employees.SequenceEqual(Store(source).ReadDirectory("W1").employees),"CUSTOMER_SEED");
        Console.WriteLine("D225_CUSTOMER_PASS C01_SEED_SCOPE_REOPEN");
        void RejectCustomerSql(string sql){
            try{Sql(customerPath,sql);throw new InvalidOperationException("CUSTOMER_CONSTRAINT_ACCEPTED");}
            catch(SqliteException ex) when(ex.SqliteErrorCode==19){}
        }
        RejectCustomerSql("UPDATE p_customer SET name=' ' WHERE workspace='W1' AND id='CUS-01'");
        RejectCustomerSql("UPDATE p_customer SET province='' WHERE workspace='W1' AND id='CUS-01'");
        RejectCustomerSql("UPDATE p_customer SET region='' WHERE workspace='W1' AND id='CUS-01'");
        RejectCustomerSql("UPDATE p_customer SET active=2 WHERE workspace='W1' AND id='CUS-01'");
        RejectCustomerSql("INSERT INTO p_customer VALUES('W1','CUS-01','Duplicate','Gauteng','Central',1)");
        RejectCustomerSql("INSERT INTO p_customer VALUES('W3','CUS-01','Unknown','Gauteng','Central',1)");
        Need(customerStore.Snapshot()==saved&&customerStore.ReadCustomers("W1").customers.SequenceEqual(cw1.customers),"CUSTOMER_CONSTRAINT_MUTATED");
        Sql(customerPath,"UPDATE p_customer_schema_history SET version=99");
        try{customerStore.Initialise(false);throw new InvalidOperationException("CUSTOMER_FUTURE_ADMITTED");}
        catch(InvalidOperationException ex) when(ex.Message=="CUSTOMER_SCHEMA_VERSION"){}
        Need(Scalar(customerPath,"SELECT version FROM p_customer_schema_history")=="99","CUSTOMER_VERSION_MUTATED");
        var missingCustomer=Clone("customer-missing");Sql(missingCustomer,"DROP TABLE p_customer_schema_history; DROP TABLE p_customer;");
        try{Store(missingCustomer).Initialise(false);throw new InvalidOperationException("CUSTOMER_MISSING_ADMITTED");}
        catch(InvalidOperationException ex) when(ex.Message=="CUSTOMER_SCHEMA_MISSING"){}
        Need(Scalar(missingCustomer,"SELECT count(*) FROM sqlite_master WHERE name IN ('p_customer','p_customer_schema_history')")=="0","CUSTOMER_SILENT_MIGRATION");
        Console.WriteLine("D225_CUSTOMER_PASS C02_CONSTRAINTS_VERSION_DENIAL");
        Console.WriteLine("D205_SCHEMA_PASS_TOTAL checks=6");
        IdentitySchema.Admit(Connection(source),false);LifecyclePass("L01_IDENTITY_VERSION_ADMITTED");
        var oldIdentity=Clone("identity-legacy");Sql(oldIdentity,"DROP TABLE p_identity_schema_history");
        try{IdentitySchema.Admit(Connection(oldIdentity),false);throw new Exception("IDENTITY_LEGACY_ADMITTED");}
        catch(InvalidOperationException e) when(e.Message=="IDENTITY_SCHEMA_MISSING"){}
        LifecyclePass("L02_UNVERSIONED_DENIED");
        var identityBackup=Path.Combine(scratch,"identity-pre-migration.db");
        IdentitySchema.AdoptLegacy(Connection(oldIdentity),identityBackup);
        IdentitySchema.Admit(Connection(oldIdentity),false);
        Need(Store(oldIdentity).Snapshot()==saved&&Store(identityBackup).Snapshot()==saved&&
            Scalar(identityBackup,"SELECT count(*) FROM sqlite_master WHERE name='p_identity_schema_history'")=="0"&&
            Scalar(oldIdentity,"SELECT SecurityStamp FROM AspNetUsers")==Scalar(identityBackup,"SELECT SecurityStamp FROM AspNetUsers")&&
            Scalar(oldIdentity,"SELECT PasswordHash FROM AspNetUsers")==Scalar(identityBackup,"SELECT PasswordHash FROM AspNetUsers"),"IDENTITY_MIGRATION_PARITY");
        LifecyclePass("L03_LEGACY_BACKUP_AND_ADOPTION");
        var unknownIdentity=Clone("identity-future");Sql(unknownIdentity,"UPDATE p_identity_schema_history SET version=99");
        try{IdentitySchema.Admit(Connection(unknownIdentity),false);throw new Exception("IDENTITY_FUTURE_ADMITTED");}
        catch(InvalidOperationException e) when(e.Message=="IDENTITY_SCHEMA_VERSION"){}
        Need(Scalar(unknownIdentity,"SELECT version FROM p_identity_schema_history")=="99","IDENTITY_FUTURE_MUTATED");
        var drift=Clone("identity-drift");Sql(drift,"DROP INDEX UserNameIndex");
        try{IdentitySchema.Admit(Connection(drift),false);throw new Exception("IDENTITY_DRIFT_ADMITTED");}
        catch(InvalidOperationException e) when(e.Message=="IDENTITY_CATALOGUE"){}
        Need(Store(source).Snapshot()==saved&&sourceHash==Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(source))),"IDENTITY_SOURCE_BACKUP_MUTATED");
        LifecyclePass("L04_UNKNOWN_VERSION_AND_DRIFT_DENIED");
    }
    internal static async Task<int> Run(bool shell=false)
    {
        Scope(shell);
        DirectedPreparationChecks();
        RoadPlanPreparationChecks();
        RoadReferenceRankingChecks();
        PrivateRoutingPreview.Checks(Need);
        Console.WriteLine("MX06_PRIVATE_PREVIEW_PASS groups=11");
        if(Env("LAP_D236_TOKEN_QUERY")=="INTEGRATION-CI-04"){
            Need(!shell&&Env("GITHUB_REF")=="refs/heads/main"&&Env("GITHUB_WORKFLOW_REF")=="Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/.github/workflows/integration-ci.yml@refs/heads/main"&&Env("LAP_D203_SYNTHETIC")=="LAP-D218-INTEGRATION","D236_CI_SCOPE");
            LocalRecoveryProcess.VerifyTokenQueries();
        }
        var temp=Env("RUNNER_TEMP")??throw new InvalidOperationException("RUNNER_TEMP");
        var scratch=Path.Combine(temp,shell?"lap-d205-p1-integration-01-browser":"lap-d205-p1-integration-01");
        Need(!Directory.Exists(scratch)&&!File.Exists(scratch),"SCRATCH_EXISTS");
        Directory.CreateDirectory(scratch);
        var root=Path.Combine(scratch,"original");Directory.CreateDirectory(root);
        var restored=Path.Combine(scratch,"restored");Directory.CreateDirectory(restored);
        try {
            RoadPlanDisposableTransactionChecks(scratch);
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
                if(Env("LAP_D203_SYNTHETIC")=="LAP-D219-BROWSER"){
                    var operationalRoot=Path.Combine(scratch,"operational-browser");Directory.CreateDirectory(operationalRoot);
                    Environment.SetEnvironmentVariable("LAP_P019_EPHEMERAL_PASSWORD",password);
                    Need(await Program.RunHost(operationalRoot,fixture,web,Port,cert,async(store,keys)=>{
                        var spki=Convert.ToBase64String(SHA256.HashData(rsa.ExportSubjectPublicKeyInfo()));
                        using(var previewClient=Client(cert)){
                            var requestBody=new PrivateRouteRequest(true,0,0);
                            await Status(previewClient,HttpMethod.Post,"/api/routing-preview/W1",401,requestBody);
                            var previewToken=await Login(previewClient,password);
                            await Status(previewClient,HttpMethod.Post,"/api/routing-preview/W1",403,requestBody);
                            await Status(previewClient,HttpMethod.Post,"/api/routing-preview/W1",403,requestBody,previewToken,false);
                            using var unavailable=await Send(previewClient,HttpMethod.Post,"/api/routing-preview/W1",409,requestBody,previewToken);
                            Need(unavailable.Headers.CacheControl?.NoStore==true&&(await unavailable.Content.ReadAsStringAsync()).Contains("Unavailable or expired"),"PILOT_PREVIEW_HTTP_NO_STORE");
                            await Status(previewClient,HttpMethod.Post,"/api/routing-preview/W2",404,requestBody,previewToken);
                            Need(store.ReadPlanning().plans.Length==0&&store.ReadSimulation().tick==0,"PILOT_PREVIEW_HTTP_NO_MUTATION");
                            Console.WriteLine("MX06_PRIVATE_PREVIEW_HTTP_PASS groups=6");
                        }
                        await CiShellBrowser.Run(source,scratch,password,spki,true);
                        var finalClock=store.ReadSimulation();
                        Need(keys()&&finalClock.tick>=3&&finalClock.journeys.Length==1&&finalClock.journeys[0].telemetry?.movingMinutes==finalClock.tick&&finalClock.journeys[0].telemetry?.distanceMetres>0&&store.ReadPlanning().plans.Length==16&&store.ReadAnalytics().costVersions.Length==1,"OPERATIONAL_BROWSER_SERVER_ORACLE");
                        Console.WriteLine("P5_BROWSER_SERVER_ORACLE verified");
                    },operationalSynthetic:true)==0,"OPERATIONAL_SHELL_HOST_EXIT");
                    // The operational lane publishes every reserved order. The keyboard-only
                    // preview tour needs an independent, untouched synthetic demand fixture.
                    var zoomRoot=Path.Combine(scratch,"zoom-browser");Directory.CreateDirectory(zoomRoot);
                    Environment.SetEnvironmentVariable("LAP_P019_EPHEMERAL_PASSWORD",password);
                    Need(await Program.RunHost(zoomRoot,fixture,web,Port,cert,async(store,keys)=>{
                        var spki=Convert.ToBase64String(SHA256.HashData(rsa.ExportSubjectPublicKeyInfo()));
                        Need(store.ReadPlanning().plans.Length==0&&store.ReadPlanning().orders.Length==16,"ZOOM_ISOLATED_FIXTURE");
                        await CiShellBrowser.Run(source,scratch,password,spki,operational:true,nativePageZoom:true);
                        Need(keys()&&store.ReadPlanning().plans.Length==0&&store.ReadPlanning().orders.Length==16,"ZOOM_ISOLATED_SERVER_ORACLE");
                    },operationalSynthetic:true)==0,"ZOOM_SHELL_HOST_EXIT");
                    var scaleRoot=Path.Combine(scratch,"scale-browser");Directory.CreateDirectory(scaleRoot);
                    Environment.SetEnvironmentVariable("LAP_P019_EPHEMERAL_PASSWORD",password);
                    Need(await Program.RunHost(scaleRoot,fixture,web,Port,cert,async(store,keys)=>{
                        store.InitialiseNationalScale();
                        var seed=store.ReadPlanning().shifts.First(x=>x.driver=="SCL-EMP-001");
                        var start=seed.start;var end=seed.end;
                        var tripEnd=DateTimeOffset.Parse(start,System.Globalization.CultureInfo.InvariantCulture).UtcDateTime.AddMinutes(160).ToString("yyyy-MM-dd'T'HH:mm:ss.fff'Z'",System.Globalization.CultureInfo.InvariantCulture);
                        for(int i=1;i<=100;i++){
                            var n=i.ToString("D3",System.Globalization.CultureInfo.InvariantCulture);
                            var site=((i-1)%8+1).ToString("D3",System.Globalization.CultureInfo.InvariantCulture);
                            var order=Guid.NewGuid().ToString("D");var plan=Guid.NewGuid().ToString("D");
                            Need(store.ChangePlanning(new("create_order",order,"NAT-CUS-"+site,"LOT-003","NAT-LOC-"+site,5,null,null,null,null,start,end,0,0,0)).status==200,"BROWSER_SCALE_ORDER");
                            Need(store.ChangePlanning(new("publish",plan,null,null,null,5,order,"SCL-TRK-"+n,"SCL-EMP-"+n,null,start,tripEnd,80,32,2200)).status==200,"BROWSER_SCALE_PUBLISH");
                            Need(store.ChangeSimulation(new(Guid.NewGuid().ToString("D"),"start",plan,0,5,0,true,null),"browser-scale-ci").status==200,"BROWSER_SCALE_START");
                        }
                        Need(store.ReadDirectory("W1").employees.Length==450&&store.ReadFleet("W1").vehicles.Count(v=>v.category!="Trailer")==150,"BROWSER_SCALE_RESOURCE_COUNT");
                        var spki=Convert.ToBase64String(SHA256.HashData(rsa.ExportSubjectPublicKeyInfo()));
                        await CiShellBrowser.Run(source,scratch,password,spki,true,true);
                        var scaled=store.ReadSimulation();
                        Need(keys()&&scaled.tick>=8&&scaled.tick<80&&scaled.journeys.Length==100&&scaled.journeys.All(j=>j.stage=="Outbound"&&j.dispatched==5&&j.delivered==0&&j.telemetry is { } m&&m.movingMinutes==scaled.tick&&m.distanceMetres==scaled.tick*500L&&m.fuelMillilitres==scaled.tick*160L)&&store.ReadAnalytics().stock.Where(x=>x.custody=="Transit").Sum(x=>x.cases)==500,"BROWSER_SCALE_SERVER_ORACLE");
                        Console.WriteLine("P5_BROWSER_SCALE_SERVER_ORACLE verified");
                    },operationalSynthetic:true)==0,"SCALE_SHELL_HOST_EXIT");
                    var multiRoot=Path.Combine(scratch,"multi-browser");Directory.CreateDirectory(multiRoot);
                    Environment.SetEnvironmentVariable("LAP_P019_EPHEMERAL_PASSWORD",password);
                    Need(await Program.RunHost(multiRoot,fixture,web,Port,cert,async(store,keys)=>{
                        store.InitialiseNationalScale();
                        var seed=store.ReadPlanning().shifts.First(x=>x.driver=="SCL-EMP-001");
                        var local=store.ReadPlanning().orders.Single(o=>o.source=="NAT-LOC-001"&&o.lot=="LOT-001");
                        var next=Guid.NewGuid().ToString("D");
                        Need(store.ChangePlanning(new("create_order",next,"NAT-CUS-002","LOT-001","NAT-LOC-001",10,null,null,null,null,seed.start,seed.end,0,0,0)).status==200,"MULTI_BROWSER_ORDER");
                        var preview=store.Optimise(new(seed.start,seed.end,32,2200,null,null),false).result;
                        Need(preview?.consolidation?.routes.Any(x=>x.stops[0].order==local.id&&x.stops[1].order==next&&x.cases==30&&x.distanceKm==310)==true,"MULTI_BROWSER_FIXTURE");
                        var spki=Convert.ToBase64String(SHA256.HashData(rsa.ExportSubjectPublicKeyInfo()));
                        await CiShellBrowser.Run(source,scratch,password,spki,multi:true);
                        var final=store.ReadSimulation();var route=final.multiRoutes!.Single();var analytics=store.ReadAnalytics();
                        Need(keys()&&final.journeys.Length==0&&route.stage=="Closed"&&route.pausedTick is null&&route.movingMinutes==400&&route.distanceMetres==310000&&route.accruedFuelCents==218240&&route.stops.Sum(x=>x.delivered)==26&&route.stops.Sum(x=>x.returned)==4&&analytics.stock.Sum(x=>x.cases)==2660&&analytics.stock.Where(x=>x.custody=="Transit").Sum(x=>x.cases)==0&&analytics.stock.Where(x=>x.custody=="Customer").Sum(x=>x.cases)==26&&analytics.openIncidents==0&&analytics.openBreakdowns==0&&analytics.trips.Length==0&&route.assignmentVersion==2&&route.originalVehicle!=route.vehicle&&!analytics.fleet.Single(v=>v.id==route.vehicle).booked&&!analytics.fleet.Single(v=>v.id==route.originalVehicle).booked,"MULTI_BROWSER_SERVER_ORACLE");
                        Need(analytics.recovery.Length==2&&analytics.recovery.All(x=>x.plan==route.id&&x.minutes==60)&&analytics.recovery.Any(x=>x.status=="Resumed")&&analytics.recovery.Any(x=>x.status=="Replaced"),"MULTI_BROWSER_BI_RECOVERY_ORACLE");
                        Need(analytics.costVersions.Length==2&&analytics.costVersions.All(x=>x.plan==route.id&&x.journeyType=="Two-stop"&&x.plannedFuelCents==218240)&&analytics.costVersions[0].version==1&&analytics.costVersions[0].modelledTotalCents is null&&analytics.costVersions[1].version==2&&analytics.costVersions[1].recoveryCents==0&&analytics.costVersions[1].modelledTotalCents==266240,"MULTI_BROWSER_COST_HISTORY_ORACLE");
                        var recoveryResources=store.ReadResources();
                        Need(recoveryResources.vehicles.Single(v=>v.id==route.originalVehicle).availability=="Maintenance"&&recoveryResources.maintenance.Count(m=>m.vehicle==route.originalVehicle&&m.closedUtc is null)==1&&recoveryResources.maintenance.Count(m=>m.vehicle==route.originalVehicle&&m.closedUtc is not null)==1,"MULTI_BROWSER_MAINTENANCE_ORACLE");
                        Console.WriteLine("P5_BROWSER_MULTI_SERVER_ORACLE verified");
                    },operationalSynthetic:true)==0,"MULTI_SHELL_HOST_EXIT");
                }
                return 0;
            }
            State? checkpoint=null,final=null;
            string? oldTicket=null;
            var clock=new CiClock();
            Need(await Program.RunHost(root,fixture,web,Port,cert,async(store,keys)=>{
                var cookies=new CookieContainer();
                using var client=Client(cert,cookies);
                await Status(client,HttpMethod.Get,"/health",200);
                using(var shell=await Send(client,HttpMethod.Get,"/",200)){
                    var html=await shell.Content.ReadAsStringAsync();
                    Need(html.Contains("Fictional recovery fixture")&&html.Contains("Basemap: unavailable")&&html.Contains("Routing: unavailable"),"SHELL_LABEL");
                    Need(shell.Headers.TryGetValues("Content-Security-Policy",out var csp)&&csp.Single().Contains("connect-src 'self'"),"CSP");
                }
                await Status(client,HttpMethod.Get,"/api/state/W1",401);Pass("S01_HEALTH_SHELL_ANONYMOUS_DENIAL");
                var token=await Login(client,password,true);Pass("S02_REAL_IDENTITY_LOGIN_COOKIE");
                var initial=await Snapshot(client);Check(initial,0,10,0);
                using(var anonymous=Client(cert))await Status(anonymous,HttpMethod.Get,"/api/directory/W1",401);
                using(var response=await Send(client,HttpMethod.Get,"/api/directory/W1",200)){
                    var data=await response.Content.ReadFromJsonAsync<DirectoryData>()??throw new InvalidOperationException("DIRECTORY_JSON");
                    Need(data.workspace=="W1"&&data.facilities.Length==2&&data.employees.Length==3&&
                         data.facilities[0].factory&&data.facilities[0].distributionCentre&&data.facilities[0].province!=data.facilities[0].region&&
                         !data.facilities[1].active&&!data.employees[2].active&&
                         data.facilities.SequenceEqual(store.ReadDirectory("W1").facilities)&&data.employees.SequenceEqual(store.ReadDirectory("W1").employees),"DIRECTORY_API");
                }
                using(var denied=await Send(client,HttpMethod.Get,"/api/directory/W2",403))
                    Need(!(await denied.Content.ReadAsStringAsync()).Contains("Fictional Restricted"),"DIRECTORY_LEAK");
                Need(await Snapshot(client)==initial,"DIRECTORY_READ_MUTATED");
                Console.WriteLine("D221_DIRECTORY_PASS D03_AUTHORISED_API_ISOLATION");
                using(var anonymousFleet=Client(cert))await Status(anonymousFleet,HttpMethod.Get,"/api/fleet/W1",401);
                using(var response=await Send(client,HttpMethod.Get,"/api/fleet/W1",200)){
                    var data=await response.Content.ReadFromJsonAsync<FleetData>()??throw new InvalidOperationException("FLEET_JSON");
                    Need(data.workspace=="W1"&&data.vehicles.Length==4&&data.vehicles[0].payloadKg==16000&&
                         data.vehicles[1].category=="Trailer"&&!data.vehicles[2].active&&data.vehicles[3].availability=="Maintenance"&&
                         data.vehicles.SequenceEqual(store.ReadFleet("W1").vehicles),"FLEET_API");
                }
                using(var deniedFleet=await Send(client,HttpMethod.Get,"/api/fleet/W2",403))
                    Need(!(await deniedFleet.Content.ReadAsStringAsync()).Contains("Fictional Restricted"),"FLEET_LEAK");
                await Status(client,HttpMethod.Post,"/api/fleet/W1",405,new {id="VEH-01"});
                Need(await Snapshot(client)==initial,"FLEET_READ_MUTATED");
                Console.WriteLine("D222_FLEET_PASS V03_AUTHORISED_READ_ONLY_API");
                using(var anonymousCustomer=Client(cert))await Status(anonymousCustomer,HttpMethod.Get,"/api/customers/W1",401);
                using(var response=await Send(client,HttpMethod.Get,"/api/customers/W1",200)){
                    var data=await response.Content.ReadFromJsonAsync<CustomerData>()??throw new InvalidOperationException("CUSTOMER_JSON");
                    Need(data.workspace=="W1"&&data.customers.Length==3&&data.customers[0].province=="Gauteng"&&
                         data.customers[1].region=="East"&&!data.customers[2].active&&
                         data.customers.SequenceEqual(store.ReadCustomers("W1").customers),"CUSTOMER_API");
                }
                using(var deniedCustomer=await Send(client,HttpMethod.Get,"/api/customers/W2",403))
                    Need(!(await deniedCustomer.Content.ReadAsStringAsync()).Contains("Fictional Restricted"),"CUSTOMER_LEAK");
                await Status(client,HttpMethod.Post,"/api/customers/W1",405,new {id="CUS-01"});
                Need(await Snapshot(client)==initial,"CUSTOMER_READ_MUTATED");
                Console.WriteLine("D225_CUSTOMER_PASS C03_AUTHORISED_READ_ONLY_API");
                await Status(client,HttpMethod.Get,"/api/state/W2",403);
                await Status(client,HttpMethod.Post,"/api/step/W2",403,new {eventId="E01",quantity=3},token);
                await Status(client,HttpMethod.Post,"/api/step/W1",403,new {eventId="E01",quantity=3});
                await Status(client,HttpMethod.Post,"/api/step/W1",403,new {eventId="E01",quantity=3},token,false);
                Need(await Snapshot(client)==initial,"DENIAL_MUTATED");Pass("S03_SCOPE_CSRF_NO_MUTATION");
                await Status(client,HttpMethod.Post,"/login",401,new {user="",password},token);
                await Status(client,HttpMethod.Post,"/login",401,new {user="fictional-writer",password=new string('x',257)},token);
                Need(await Snapshot(client)==initial,"INVALID_LOGIN_MUTATED");AuthPass("A01_BOUNDED_CREDENTIALS");
                WriterGrant(root,false);
                try{
                    await Status(client,HttpMethod.Get,"/api/state/W1",403);
                    await Status(client,HttpMethod.Get,"/api/directory/W1",403);
                    await Status(client,HttpMethod.Get,"/api/fleet/W1",403);
                    await Status(client,HttpMethod.Get,"/api/customers/W1",403);
                    await Status(client,HttpMethod.Post,"/api/step/W1",403,new {eventId="E01",quantity=3},token);
                    await Status(client,HttpMethod.Post,"/api/observe",403,new {online=true},token);
                }finally{WriterGrant(root,true);}
                token=await Login(client,password);
                Need(await Snapshot(client)==initial,"ROLE_DENIAL_MUTATED");AuthPass("A02_CURRENT_ROLE_DENIAL");
                var one=await Step(client,token,"E01",3,200,"committed");Check(one,1,7,10);
                Need(await Step(client,token,"E01",3,200,"duplicate")==one,"DUPLICATE_MUTATED");
                Need(await Step(client,token,"E02",9,409,"conflict")==one,"CONFLICT_MUTATED");
                Need(await Step(client,token,"E03",1,409,"conflict")==one,"ORDER_MUTATED");
                checkpoint=await Step(client,token,"E02",2,200,"committed");Check(checkpoint,2,5,20);
                Need(await Snapshot(client)==checkpoint&&store.Snapshot()==checkpoint,"COMMIT_PARITY");Pass("S04_COMMIT_DUPLICATE_CONFLICT_ORDER");
                Need(keys(),"DPAPI_KEYS");
                Need(store.BackupTo(Path.Combine(root,"isolated-backup.db"))==checkpoint,"BACKUP_PARITY");Pass("S05_BACKUP_INTEGRITY_DIGEST");
                var cookie=cookies.GetCookies(new Uri(Origin))["__Host-LapP019"]??throw new InvalidOperationException("SESSION_COOKIE");
                oldTicket=cookie.Value;
                var replayCookies=new CookieContainer();
                replayCookies.Add(new Uri(Origin),new Cookie(cookie.Name,cookie.Value,"/"){Secure=true,HttpOnly=true});
                using var copied=Client(cert,replayCookies);
                Need(await Snapshot(copied)==checkpoint,"COPY_BEFORE_LOGOUT");
                await Status(client,HttpMethod.Post,"/logout",204,null,token);
                await Status(client,HttpMethod.Get,"/api/state/W1",401);Pass("S06_LOGOUT");
                await Status(copied,HttpMethod.Get,"/api/state/W1",401);
                await Status(copied,HttpMethod.Post,"/api/step/W1",401,new {eventId="E03",quantity=1},token);
                await Status(client,HttpMethod.Get,"/api/directory/W1",401);
                await Status(copied,HttpMethod.Get,"/api/directory/W1",401);
                Need(store.Snapshot()==checkpoint,"REVOKED_MUTATED");AuthPass("A03_COPIED_TICKET_REVOKED");
                Console.WriteLine("D221_DIRECTORY_PASS D04_ROLE_AND_SESSION_REVOCATION");
                await Status(client,HttpMethod.Get,"/api/fleet/W1",401);
                await Status(copied,HttpMethod.Get,"/api/fleet/W1",401);
                Need(store.Snapshot()==checkpoint,"FLEET_REVOKED_MUTATED");
                Console.WriteLine("D222_FLEET_PASS V04_ROLE_SESSION_REVOCATION");
                await Status(client,HttpMethod.Get,"/api/customers/W1",401);
                await Status(copied,HttpMethod.Get,"/api/customers/W1",401);
                Need(store.Snapshot()==checkpoint,"CUSTOMER_REVOKED_MUTATED");
                Console.WriteLine("D225_CUSTOMER_PASS C04_ROLE_SESSION_REVOCATION");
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
                var staleJar=new CookieContainer();
                staleJar.Add(new Uri(Origin),new Cookie("__Host-LapP019",oldTicket??throw new InvalidOperationException("OLD_TICKET"),"/"){Secure=true,HttpOnly=true});
                using var stale=Client(cert,staleJar);
                await Status(stale,HttpMethod.Get,"/api/state/W1",401);
                await Status(stale,HttpMethod.Post,"/api/step/W1",401,new {eventId="E03",quantity=1});
                Need(store.Snapshot()==saved,"RESTORE_DENIAL_MUTATED");
                using var client=Client(cert);
                var token=await Login(client,password);
                Need(keys()&&await Snapshot(client)==saved&&store.Snapshot()==saved,"RESTORED_PARITY");
                using(var response=await Send(client,HttpMethod.Get,"/api/directory/W1",200)){
                    var data=await response.Content.ReadFromJsonAsync<DirectoryData>()??throw new InvalidOperationException("DIRECTORY_RESTORE_JSON");
                    Need(data.facilities.SequenceEqual(store.ReadDirectory("W1").facilities)&&data.employees.SequenceEqual(store.ReadDirectory("W1").employees)&&
                         data.facilities.Length==2&&data.employees.Length==3&&store.ReadDirectory("W2").employees.Length==1,"DIRECTORY_RESTORE_PARITY");
                }
                await Status(stale,HttpMethod.Get,"/api/directory/W1",401);
                await Status(client,HttpMethod.Get,"/api/directory/W2",403);
                Console.WriteLine("D221_DIRECTORY_PASS D05_RESTORE_PARITY");
                using(var response=await Send(client,HttpMethod.Get,"/api/fleet/W1",200)){
                    var data=await response.Content.ReadFromJsonAsync<FleetData>()??throw new InvalidOperationException("FLEET_RESTORE_JSON");
                    Need(data.vehicles.SequenceEqual(store.ReadFleet("W1").vehicles)&&data.vehicles.Length==4&&store.ReadFleet("W2").vehicles.Length==1,"FLEET_RESTORE_PARITY");
                }
                await Status(stale,HttpMethod.Get,"/api/fleet/W1",401);
                await Status(client,HttpMethod.Get,"/api/fleet/W2",403);
                Console.WriteLine("D222_FLEET_PASS V05_RESTORE_PARITY");
                using(var response=await Send(client,HttpMethod.Get,"/api/customers/W1",200)){
                    var data=await response.Content.ReadFromJsonAsync<CustomerData>()??throw new InvalidOperationException("CUSTOMER_RESTORE_JSON");
                    Need(data.workspace=="W1"&&data.customers.SequenceEqual(store.ReadCustomers("W1").customers)&&
                         data.customers.Length==3&&store.ReadCustomers("W2").customers.Length==1,"CUSTOMER_RESTORE_PARITY");
                }
                await Status(stale,HttpMethod.Get,"/api/customers/W1",401);
                await Status(client,HttpMethod.Get,"/api/customers/W2",403);
                Console.WriteLine("D225_CUSTOMER_PASS C05_RESTORE_PARITY");
                LifecyclePass("L05_RESTORED_OLD_TICKET_DENIED_NEW_LOGIN");
                var replay=await Step(client,token,"E03",1,200,"committed");
                Check(replay,3,4,30);Need(replay==final,"RESTORED_FINAL_DIGEST");
                Pass("S08_RESTORED_BACKUP_RESUME");
                clock.Advance(TimeSpan.FromMinutes(29));
                Need(await Snapshot(client)==replay,"PRE_EXPIRY");
                clock.Advance(TimeSpan.FromMinutes(2));
                await Status(client,HttpMethod.Get,"/api/state/W1",401);
                await Status(client,HttpMethod.Post,"/api/step/W1",401,new {eventId="E03",quantity=1},token);
                Need(store.Snapshot()==replay,"EXPIRY_MUTATED");
                using(var freshClient=Client(cert)){await Login(freshClient,password);Need(await Snapshot(freshClient)==replay,"EXPIRY_RELOGIN");}
                LifecyclePass("L06_CONTROLLED_CLOCK_EXPIRY");
                using var locked=Client(cert);
                var lockedToken=await Token(locked);
                for(int i=0;i<3;i++)await Status(locked,HttpMethod.Post,"/login",401,new {user="fictional-writer",password="wrong-synthetic-password"},lockedToken);
                await Status(locked,HttpMethod.Post,"/login",401,new {user="fictional-writer",password},lockedToken);
                await Status(locked,HttpMethod.Get,"/api/state/W1",401);
                Need(store.Snapshot()==replay,"LOCKOUT_MUTATED");AuthPass("A04_REAL_LOCKOUT");
            },clock)==0,"RESTORED_HOST_EXIT");
            if(Env("LAP_D203_SYNTHETIC")=="LAP-D218-INTEGRATION"&&Env("LAP_D236_TOKEN_QUERY") is null){
                NationalOperationalChecks(scratch,root,fixture);
                await OperationalHttpChecks(scratch,fixture,web,cert,password);
                AcceptanceGateChecks(scratch,root,fixture);
                AuditDispatchChecks(scratch,root,fixture);
                NationalScaleChecks(scratch,root,fixture);
                await OperationalProcessChecks(scratch,generated,password);
            }
        }finally {
            Environment.SetEnvironmentVariable("LAP_P019_EPHEMERAL_PASSWORD",null);
            Directory.Delete(scratch,true);
            Need(!Directory.Exists(scratch),"CLEANUP");
            if(shell)Console.WriteLine("D203_SHELL_CLEANUP verified");
        }
        Pass("S09_CLEANUP");
        Console.WriteLine("D205_AUTH_PASS_TOTAL checks=4");
        Console.WriteLine("D205_LIFECYCLE_PASS_TOTAL checks=6");
        Console.WriteLine("D203_FUNCTIONAL_PASS checks=9 physical_acceptance=NOT_RUN process_restart=NOT_RUN");
        return 0;
    }
}
