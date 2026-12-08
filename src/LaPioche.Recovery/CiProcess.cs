// D208: isolated hosted process proof only; no owner-local launcher authority.
using System.Diagnostics;
using System.Net;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text;
using System.Text.Json;
using Microsoft.Data.Sqlite;

internal static partial class CiSynthetic
{
    const string ProcessBranch="refs/heads/qa/d208-p1-process-01";
    const string ProcessOperation="LAP-D208-P1-PROCESS-01";
    static void ProcessScope()
    {
        Need(Env("GITHUB_ACTIONS")=="true"&&Env("RUNNER_ENVIRONMENT")=="github-hosted"&&
            Env("RUNNER_OS")=="Windows"&&Env("RUNNER_ARCH")=="X64"&&Env("GITHUB_RUN_ATTEMPT")=="1"&&
            Env("GITHUB_REPOSITORY")=="Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch"&&((Env("GITHUB_REF")==ProcessBranch&&Env("LAP_D208_PROCESS")==ProcessOperation)||
            (Env("GITHUB_REF")=="refs/heads/main"&&Env("GITHUB_WORKFLOW_REF")=="Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch/.github/workflows/milestone-ci.yml@refs/heads/main"&&Env("LAP_D208_PROCESS")=="LAP-D220-MILESTONE-PROCESS"))&&OperatingSystem.IsWindows()&&Environment.Is64BitProcess&&
            System.Runtime.InteropServices.RuntimeInformation.FrameworkDescription==".NET 10.0.15","PROCESS_SCOPE");
    }
    static string ProcessRoot()=>Path.Combine(Env("RUNNER_TEMP")??throw new InvalidOperationException("RUNNER_TEMP"),"lap-d208-p1-process-01");
    static string Lane(string name)
    {
        Need(name is "original" or "restored" or "invalid","PROCESS_LANE");
        var root=ProcessRoot();var path=Path.Combine(root,name);
        Need(Directory.Exists(root)&&Directory.Exists(path),"PROCESS_ROOT");
        foreach(var p in new[]{root,path})Need((File.GetAttributes(p)&FileAttributes.ReparsePoint)==0,"PROCESS_REPARSE");
        return path;
    }
    static string Digest(string value)=>Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(value))).ToLowerInvariant();
    static string FileDigest(string path){using var f=File.OpenRead(path);return Convert.ToHexString(SHA256.HashData(f)).ToLowerInvariant();}
    static void ProcessPass(string name)=>Console.WriteLine("D208_PROCESS_PASS "+name);
    static void Reject(string code)=>Console.WriteLine(JsonSerializer.Serialize(new{stage="REJECT",code}));
    internal static async Task<int> ProcessChild(string[] args)
    {
        try {
            Need(args.Length==2,"PROCESS_ARGUMENTS");
            var operational=args[1] is "ops-original" or "ops-restored" or "ops-assisted";
            if(operational)OperationalProcessScope();else ProcessScope();
            var root=operational?OperationalProcessLane(args[1]):Lane(args[1]);
            // Fixed anonymous inherited pipe; no certificate/password on argv, disk or logs.
            using var timeout=new CancellationTokenSource(TimeSpan.FromSeconds(10));
            var secret=await Console.In.ReadLineAsync(timeout.Token);
            Need(secret is not null&&secret.Length<=65536,"PROCESS_PIPE");
            using var packet=JsonDocument.Parse(secret!);
            var pfx=Convert.FromBase64String(packet.RootElement.GetProperty("pfx").GetString()!);
            var pfxPassword=packet.RootElement.GetProperty("pfxPassword").GetString()!;
            var password=packet.RootElement.GetProperty("password").GetString()!;
            X509Certificate2 Import(){
                try{return X509CertificateLoader.LoadPkcs12(pfx,pfxPassword,X509KeyStorageFlags.UserKeySet);}
                finally{CryptographicOperations.ZeroMemory(pfx);}
            }
            using var cert=Import();
            Need(cert.HasPrivateKey&&password.Length>=24,"PROCESS_CERT");
            Environment.SetEnvironmentVariable("LAP_P019_EPHEMERAL_PASSWORD",password);
            try {
                return await Program.RunHost(root,Path.Combine(Directory.GetCurrentDirectory(),"fixture.json"),
                    Path.Combine(Directory.GetCurrentDirectory(),"web"),Port,cert,null,operationalProcess:operational);
            }finally{Environment.SetEnvironmentVariable("LAP_P019_EPHEMERAL_PASSWORD",null);}
        }catch(InvalidOperationException e) when(e.Message is "PROCESS_SCOPE" or "PROCESS_ARGUMENTS" or "PROCESS_LANE" or "IDENTITY_SCHEMA_VERSION"){
            Reject(e.Message);return 2;
        }catch{Reject("PROCESS_CHILD_FAILURE");return 2;}
    }
    sealed class OwnedChild: IAsyncDisposable
    {
        internal readonly Process Child;
        readonly Task<string> errors;
        internal OwnedChild(string lane,string packet)
        {
            var exe=Environment.ProcessPath??throw new InvalidOperationException("DOTNET_PATH");
            Need(Path.GetFileName(exe).Equals("dotnet.exe",StringComparison.OrdinalIgnoreCase),"DOTNET_PATH");
            var info=new ProcessStartInfo(exe){UseShellExecute=false,RedirectStandardInput=true,RedirectStandardOutput=true,RedirectStandardError=true,
                CreateNoWindow=true,WorkingDirectory=Directory.GetCurrentDirectory()};
            info.ArgumentList.Add(Path.Combine(AppContext.BaseDirectory,"RecoveryProof.dll"));
            info.ArgumentList.Add("--ci-process-child");info.ArgumentList.Add(lane);
            Child=Process.Start(info)??throw new InvalidOperationException("CHILD_START");
            errors=Child.StandardError.ReadToEndAsync();
            try {if(lane!="not-a-lane"){Child.StandardInput.WriteLine(packet);Child.StandardInput.Flush();}}
            catch{if(!Child.HasExited){Child.Kill(true);Child.WaitForExit(10000);}Child.Dispose();throw;}
        }
        internal async Task<JsonElement> Read(string stage)
        {
            using var timeout=new CancellationTokenSource(TimeSpan.FromSeconds(30));
            var line=await Child.StandardOutput.ReadLineAsync(timeout.Token);
            Need(line is not null&&line.Length<=65536,"CHILD_OUTPUT");
            using var json=JsonDocument.Parse(line!);
            var e=json.RootElement.Clone();
            Need(e.GetProperty("stage").GetString()==stage,"CHILD_STAGE_"+stage);
            return e;
        }
        internal async Task<JsonElement> Command(string command,string stage)
        {
            await Child.StandardInput.WriteLineAsync(command);await Child.StandardInput.FlushAsync();return await Read(stage);
        }
        internal async Task Exit(int code)
        {
            using var timeout=new CancellationTokenSource(TimeSpan.FromSeconds(15));
            await Child.WaitForExitAsync(timeout.Token);
            Need(Child.HasExited&&Child.ExitCode==code,"CHILD_EXIT");
            Need(string.IsNullOrWhiteSpace(await errors),"CHILD_STDERR");
        }
        internal async Task<State> Stop()
        {
            var s=ReadState(await Command("STOP","STOPPING"));
            var done=await Read("STOPPED");
            Need(done.GetProperty("pid").GetInt32()==Child.Id,"STOP_PID");
            await Exit(0);
            Console.WriteLine("D208_OWNED_EXIT pid="+Child.Id+" exit=0");
            return s;
        }
        public async ValueTask DisposeAsync()
        {
            try{
                if(!Child.HasExited){Child.Kill(true);using var timeout=new CancellationTokenSource(TimeSpan.FromSeconds(10));await Child.WaitForExitAsync(timeout.Token);}
                Need(Child.HasExited,"CHILD_CLEANUP");
            }finally{Child.Dispose();}
        }
    }
    static State ReadState(JsonElement e)=>e.GetProperty("state").Deserialize<State>()??throw new InvalidOperationException("PROCESS_STATE");
    static async Task<State> PipeState(OwnedChild p)
    {
        var e=await p.Command("SNAPSHOT","SNAPSHOT");
        Need(e.GetProperty("keys_protected").GetBoolean(),"PROCESS_DPAPI");return ReadState(e);
    }
    static SqliteConnection ProcessDb(string path,bool write=false)
    {
        var db=new SqliteConnection(new SqliteConnectionStringBuilder{DataSource=path,Mode=write?SqliteOpenMode.ReadWrite:SqliteOpenMode.ReadOnly,Pooling=false,ForeignKeys=true,DefaultTimeout=5}.ToString());
        db.Open();return db;
    }
    static string Actor(string root)
    {
        using var db=ProcessDb(Path.Combine(root,"proof.db"));using var q=db.CreateCommand();
        q.CommandText="SELECT Id FROM AspNetUsers WHERE UserName='fictional-writer'";
        return (string?)q.ExecuteScalar()??throw new InvalidOperationException("ACTOR");
    }
    // Independent fixture oracle: construct canonical ordered facts from fixed
    // event sequence and the generated account identity, not stored digest.
    static State Expected(string fixtureHash,string actor,int cursor)
    {
        var ids=new[]{"E01","E02","E03"};var quantities=new[]{3,2,1};var tick=cursor*10;
        var stock=10-quantities.Take(cursor).Sum();var receipts=cursor;var ledger=cursor;var outbox=cursor;var audit=cursor;
        var ordered=new List<string>();
        for(int i=0;i<cursor;i++)ordered.Add((i+1)+"|"+ids[i]+"|"+Digest("W1|"+ids[i]+"|"+((i+1)*10)+"|"+quantities[i]));
        ordered.Add("#");
        for(int i=0;i<cursor;i++)ordered.Add((i+1)+"|"+ids[i]+"|"+(-quantities[i])+"|"+actor);
        ordered.Add("#");
        for(int i=0;i<cursor;i++)ordered.Add((i+1)+"|"+ids[i]);
        ordered.Add("#");
        for(int i=0;i<cursor;i++)ordered.Add((i+1)+"|"+ids[i]+"|"+actor+"|dispatch");
        ordered.Add("#");
        for(int i=cursor;i<3;i++)ordered.Add((i+1)+"|"+ids[i]+"|"+((i+1)*10)+"|"+quantities[i]);
        ordered.Add("#");
        return new State(cursor,stock,receipts,ledger,outbox,audit,tick,Digest(JsonSerializer.Serialize(new{fixtureHash,cursor,stock,tick,receipts,ledger,outbox,audit,ordered})));
    }
    static void CloneBackup(string original,string target)
    {
        File.Copy(Path.Combine(original,"isolated-backup.db"),Path.Combine(target,"proof.db"));
        File.Copy(Path.Combine(original,"initialised"),Path.Combine(target,"initialised"));
        Directory.CreateDirectory(Path.Combine(target,"keys"));
        foreach(var key in Directory.EnumerateFiles(Path.Combine(original,"keys"),"*.xml"))File.Copy(key,Path.Combine(target,"keys",Path.GetFileName(key)));
    }
    static async Task<int> Ready(OwnedChild p,bool fresh,State expected)
    {
        var r=await p.Read("READY");int pid=r.GetProperty("pid").GetInt32();
        Need(pid==p.Child.Id&&pid!=Environment.ProcessId&&r.GetProperty("fresh").GetBoolean()==fresh&&ReadState(r)==expected,"PROCESS_READY");
        Console.WriteLine("D208_READY pid="+pid+" fresh="+fresh);
        return pid;
    }
    internal static async Task<int> RunProcess(string[] args)
    {
        ProcessScope();Need(args.Length==1,"PROCESS_PARENT_ARGUMENTS");
        var scratch=ProcessRoot();Need(!Directory.Exists(scratch)&&!File.Exists(scratch),"PROCESS_SCRATCH_EXISTS");
        Directory.CreateDirectory(scratch);
        try {
            foreach(var lane in new[]{"original","restored","invalid"})Directory.CreateDirectory(Path.Combine(scratch,lane));
            var original=Lane("original");var restored=Lane("restored");var invalid=Lane("invalid");
            var fixtureHash=FileDigest(Path.Combine(Directory.GetCurrentDirectory(),"fixture.json"));
            using var rsa=RSA.Create(2048);
            var request=new CertificateRequest("CN=localhost",rsa,HashAlgorithmName.SHA256,RSASignaturePadding.Pkcs1);
            var san=new SubjectAlternativeNameBuilder();san.AddDnsName("localhost");request.CertificateExtensions.Add(san.Build());
            request.CertificateExtensions.Add(new X509BasicConstraintsExtension(false,false,0,true));
            request.CertificateExtensions.Add(new X509KeyUsageExtension(X509KeyUsageFlags.DigitalSignature|X509KeyUsageFlags.KeyEncipherment,true));
            request.CertificateExtensions.Add(new X509EnhancedKeyUsageExtension(new OidCollection{new Oid("1.3.6.1.5.5.7.3.1")},true));
            using var cert=request.CreateSelfSigned(DateTimeOffset.UtcNow.AddMinutes(-5),DateTimeOffset.UtcNow.AddHours(1));
            var pfxPassword=Convert.ToHexString(RandomNumberGenerator.GetBytes(32));
            var password="Aa1!"+Convert.ToHexString(RandomNumberGenerator.GetBytes(24));
            var bytes=cert.Export(X509ContentType.Pkcs12,pfxPassword);
            string packet;try{packet=JsonSerializer.Serialize(new{pfx=Convert.ToBase64String(bytes),pfxPassword,password});}finally{CryptographicOperations.ZeroMemory(bytes);}
            int first;string actor;string ticket;State saved,final;
            await using(var p=new OwnedChild("original",packet)){
                first=await Ready(p,true,Expected(fixtureHash,"",0));
                using var jarClient=Client(cert,new CookieContainer());
                await Status(jarClient,HttpMethod.Get,"/health",200);
                await Status(jarClient,HttpMethod.Get,"/api/state/W1",401);
                // The cookie jar is kept separately so the still-valid ticket can be replayed after restart.
                var jar=new CookieContainer();using var client=Client(cert,jar);
                var token=await Login(client,password,true);
                Need(await Snapshot(client)==Expected(fixtureHash,"",0),"INITIAL_ORACLE");
                await Status(client,HttpMethod.Get,"/api/state/W2",403);
                await Status(client,HttpMethod.Post,"/api/step/W1",403,new{eventId="E01",quantity=3});
                ProcessPass("PE01_FRESH_PROCESS_IDENTITY");
                SQLitePCL.Batteries_V2.Init();
                using(var db=ProcessDb(Path.Combine(original,"proof.db"))){
                    using var proc=Process.GetCurrentProcess();
                    var mods=proc.Modules.Cast<ProcessModule>().Where(m=>m.ModuleName.Equals("e_sqlite3.dll",StringComparison.OrdinalIgnoreCase)).ToArray();
                    Need(mods.Length==1&&Path.GetFullPath(mods[0].FileName).Equals(Path.Combine(AppContext.BaseDirectory,"e_sqlite3.dll"),StringComparison.OrdinalIgnoreCase)&&FileDigest(mods[0].FileName)=="922ab7ff7e47ef2694ca5f62adbefcc44c637bf5d082488c286816ed5d06363f","PARENT_NATIVE");
                }
                actor=Actor(original);
                Need(await Step(client,token,"E01",3,200,"committed")==Expected(fixtureHash,actor,1),"E01_ORACLE");
                saved=Expected(fixtureHash,actor,2);
                Need(await Step(client,token,"E02",2,200,"committed")==saved&&await PipeState(p)==saved,"E02_ORACLE");
                var backup=await p.Command("BACKUP","BACKUP");
                Need(ReadState(backup)==saved&&backup.GetProperty("integrity").GetBoolean()&&backup.GetProperty("foreign_keys").GetBoolean()&&backup.GetProperty("bytes").GetInt64()>0,"BACKUP_ORACLE");
                ticket=(jar.GetCookies(new Uri(Origin))["__Host-LapP019"]??throw new InvalidOperationException("TICKET")).Value;
                ProcessPass("PE02_DURABLE_INDEPENDENT_ORACLE");
                Need(await p.Stop()==saved,"FIRST_STOP_STATE");
            }
            CloneBackup(original,restored);CloneBackup(original,invalid);
            var backupHash=FileDigest(Path.Combine(original,"isolated-backup.db"));
            var clock=Stopwatch.StartNew();
            await using(var p=new OwnedChild("original",packet)){
                var next=await Ready(p,false,saved);clock.Stop();
                Need(next!=first&&clock.Elapsed<TimeSpan.FromSeconds(30),"NEW_PID_OR_START_TIME");
                Console.WriteLine("D208_RESTART old_pid="+first+" new_pid="+next+" elapsed_ms="+clock.ElapsedMilliseconds);
                ProcessPass("PE03_CONFIRMED_EXIT_NEW_PID");
                var staleJar=new CookieContainer();staleJar.Add(new Uri(Origin),new Cookie("__Host-LapP019",ticket,"/"){Secure=true,HttpOnly=true});
                using var stale=Client(cert,staleJar);await Status(stale,HttpMethod.Get,"/api/state/W1",401);
                using var client=Client(cert);var token=await Login(client,password);
                Need(await Snapshot(client)==saved&&await PipeState(p)==saved,"RESTART_PARITY");
                Need(await Step(client,token,"E02",2,200,"duplicate")==saved&&await Step(client,token,"E03",9,409,"conflict")==saved,"REPLAY_CONFLICT");
                final=Expected(fixtureHash,actor,3);
                Need(await Step(client,token,"E03",1,200,"committed")==final&&await PipeState(p)==final,"RESUME_ORACLE");
                Need(await p.Stop()==final,"SECOND_STOP_STATE");
                ProcessPass("PE04_REAUTH_REPLAY_RESUME");
            }
            var invalidDb=Path.Combine(invalid,"proof.db");
            using(var db=ProcessDb(invalidDb,true)){using var q=db.CreateCommand();q.CommandText="UPDATE p_identity_schema_history SET version=99";Need(q.ExecuteNonQuery()==1,"INVALID_FIXTURE");}
            var invalidHash=FileDigest(invalidDb);
            await using(var p=new OwnedChild("not-a-lane",packet)){
                Need((await p.Read("REJECT")).GetProperty("code").GetString()=="PROCESS_LANE","BAD_LANE");await p.Exit(2);
            }
            await using(var p=new OwnedChild("invalid",packet)){
                Need((await p.Read("REJECT")).GetProperty("code").GetString()=="IDENTITY_SCHEMA_VERSION","BAD_SCHEMA");await p.Exit(2);
            }
            Need(FileDigest(invalidDb)==invalidHash&&FileDigest(Path.Combine(original,"isolated-backup.db"))==backupHash,"NEGATIVE_MUTATION");
            ProcessPass("PE05_UNSAFE_LANE_SCHEMA_REJECT");
            var originalHash=FileDigest(Path.Combine(original,"proof.db"));
            await using(var p=new OwnedChild("restored",packet)){
                await Ready(p,false,saved);
                using var client=Client(cert);var token=await Login(client,password);
                Need(await Snapshot(client)==saved&&await Step(client,token,"E03",1,200,"committed")==final&&await PipeState(p)==final,"RESTORE_ORACLE");
                Need(await p.Stop()==final,"RESTORE_STOP");
            }
            Need(FileDigest(Path.Combine(original,"proof.db"))==originalHash&&FileDigest(Path.Combine(original,"isolated-backup.db"))==backupHash,"ORIGINAL_MUTATED");
        }finally{
            Directory.Delete(scratch,true);Need(!Directory.Exists(scratch),"PROCESS_SCRATCH_CLEANUP");
            Console.WriteLine("D208_PROCESS_CLEANUP verified");
        }
        ProcessPass("PE06_ISOLATED_RESTORE_OWNED_CLEANUP");
        Console.WriteLine("D208_PROCESS_TOTAL checks=6 physical_acceptance=NOT_RUN");
        return 0;
    }
}
