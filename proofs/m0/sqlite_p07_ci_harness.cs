// Disposable P0.07 feasibility harness only. Not production schema or app.
using System.Diagnostics;
using System.Globalization;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Microsoft.Data.Sqlite;
using Microsoft.EntityFrameworkCore;
using Microsoft.EntityFrameworkCore.Infrastructure;
using Microsoft.EntityFrameworkCore.Migrations;

public sealed class ProofContext(string path) : DbContext
{
    protected override void OnConfiguring(DbContextOptionsBuilder b) =>
        b.UseSqlite(Proof.ConnectionString(path), o => o.CommandTimeout(5));
}

[DbContext(typeof(ProofContext))]
[Migration("20261129000000_Initial")]
public sealed class Initial : Migration
{
    protected override void Up(MigrationBuilder b) => b.Sql(Proof.Schema);
    protected override void Down(MigrationBuilder b) => throw new NotSupportedException("Disposable proof only");
}
[DbContext(typeof(ProofContext))]
[Migration("20261129000001_IntentionalFailure")]
public sealed class IntentionalFailure : Migration
{
    protected override void Up(MigrationBuilder b)
    {
        b.Sql("CREATE TABLE migration_probe(id INTEGER PRIMARY KEY)");
        b.Sql("UPDATE stock SET units=0 WHERE workspace='W-A'");
        b.Sql("INSERT INTO ledger(workspace,sku,delta) VALUES('W-A','MISSING',-1)");
    }
    protected override void Down(MigrationBuilder b) => throw new NotSupportedException("Never applied");
}

public static class Proof
{
    public const string Schema = """
CREATE TABLE workspace(id TEXT PRIMARY KEY NOT NULL);
CREATE TABLE stock(workspace TEXT NOT NULL REFERENCES workspace(id),sku TEXT NOT NULL,units INTEGER NOT NULL CHECK(units>=0),PRIMARY KEY(workspace,sku));
CREATE TABLE resource(workspace TEXT NOT NULL REFERENCES workspace(id),id TEXT NOT NULL,PRIMARY KEY(workspace,id));
CREATE TABLE receipt(workspace TEXT NOT NULL REFERENCES workspace(id),command_id TEXT NOT NULL,payload TEXT NOT NULL,response TEXT NOT NULL,PRIMARY KEY(workspace,command_id));
CREATE TABLE ledger(id INTEGER PRIMARY KEY,workspace TEXT NOT NULL,sku TEXT NOT NULL,delta INTEGER NOT NULL,FOREIGN KEY(workspace,sku) REFERENCES stock(workspace,sku));
CREATE TABLE commitment(id INTEGER PRIMARY KEY,workspace TEXT NOT NULL,resource_id TEXT NOT NULL,start_tick INTEGER NOT NULL,end_tick INTEGER NOT NULL CHECK(end_tick>start_tick),FOREIGN KEY(workspace,resource_id) REFERENCES resource(workspace,id));
CREATE TRIGGER commitment_no_overlap BEFORE INSERT ON commitment
WHEN EXISTS(SELECT 1 FROM commitment WHERE workspace=NEW.workspace AND resource_id=NEW.resource_id AND start_tick<NEW.end_tick AND end_tick>NEW.start_tick)
BEGIN SELECT RAISE(ABORT,'overlap'); END;
CREATE TABLE outbox(id INTEGER PRIMARY KEY,workspace TEXT NOT NULL,command_id TEXT NOT NULL,FOREIGN KEY(workspace,command_id) REFERENCES receipt(workspace,command_id),UNIQUE(workspace,command_id));
CREATE TABLE money(unit_cents INTEGER NOT NULL,quantity INTEGER NOT NULL,total_cents INTEGER NOT NULL,utc TEXT NOT NULL,virtual_tick INTEGER NOT NULL);
""";
    static string root = "";
    static readonly List<object> cases = [];
    static string native = "";
    static string nativeSource = "";
    static string loadedNativeHash = "";
    const int Timeout = 5;
    public static string ConnectionString(string p) => new SqliteConnectionStringBuilder {
        DataSource=p, Mode=SqliteOpenMode.ReadWriteCreate, Pooling=false, ForeignKeys=true,
        DefaultTimeout=Timeout
    }.ToString();
    static void Check(bool condition,string message)
    {
        if(!condition) throw new InvalidOperationException(message);
    }
    static SqliteCommand Command(SqliteConnection c,SqliteTransaction? t,string sql,params object[] values)
    {
        var cmd=c.CreateCommand(); cmd.Transaction=t; cmd.CommandText=sql; cmd.CommandTimeout=Timeout;
        for(int i=0;i<values.Length;i++) cmd.Parameters.AddWithValue("$p"+i,values[i]);
        return cmd;
    }
    static int Exec(SqliteConnection c,SqliteTransaction? t,string sql,params object[] v)
    { using var cmd=Command(c,t,sql,v); return cmd.ExecuteNonQuery(); }
    static object Scalar(SqliteConnection c,string sql)
    { using var cmd=Command(c,null,sql); return cmd.ExecuteScalar() ?? throw new InvalidOperationException("Missing scalar"); }
    static long Number(SqliteConnection c,string sql) => Convert.ToInt64(Scalar(c,sql),CultureInfo.InvariantCulture);
    static string Text(SqliteConnection c,string sql) => Convert.ToString(Scalar(c,sql),CultureInfo.InvariantCulture)!;
    static SqliteConnection Open(string p)
    {
        var c=new SqliteConnection(ConnectionString(p));
        try {
            c.Open();
            Check(Number(c,"PRAGMA foreign_keys")==1,"Foreign keys not enabled");
            Exec(c,null,"PRAGMA busy_timeout=5000");
            Check(Text(c,"SELECT sqlite_version()")=="3.54.1","Unexpected native SQLite version");
            return c;
        } catch { c.Dispose(); throw; }
    }
    static string Fresh(string name)
    {
        string p=Path.Combine(root,name+".db");
        Check(!File.Exists(p),"Fixture already exists");
        using(var c=Open(p)){
            Check(Text(c,"PRAGMA journal_mode=WAL").Equals("wal",StringComparison.OrdinalIgnoreCase),"WAL unavailable");
        }
        using(var ctx=new ProofContext(p)){
            Check(ctx.Database.ProviderName=="Microsoft.EntityFrameworkCore.Sqlite","Wrong EF provider");
            ctx.Database.Migrate("20261129000000_Initial");
        }
        using(var c=Open(p)){
            Check(Text(c,"PRAGMA journal_mode")=="wal","WAL not retained");
            using var t=c.BeginTransaction(deferred:false);
            Exec(c,t,"INSERT INTO workspace VALUES('W-A'),('W-B')");
            Exec(c,t,"INSERT INTO stock VALUES('W-A','SKU-01',100),('W-B','SKU-01',100)");
            Exec(c,t,"INSERT INTO resource VALUES('W-A','VEH-01'),('W-B','VEH-01'),('W-B','B-ONLY')");
            t.Commit();
        }
        return p;
    }
    static string Hash(string v) => Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(v)));
    static string Deduct(SqliteConnection c,string id,int qty,bool inject=false)
    {
        using var t=c.BeginTransaction(deferred:false);
        string payload=Hash(JsonSerializer.Serialize(new{workspace="W-A",sku="SKU-01",quantity=qty}));
        using(var cmd=Command(c,t,"SELECT payload,response FROM receipt WHERE workspace='W-A' AND command_id=$p0",id))
        using(var reader=cmd.ExecuteReader()){
            if(reader.Read()){
                string outcome=reader.GetString(0)==payload ? reader.GetString(1) : "PAYLOAD_CONFLICT";
                return outcome;
            }
        }
        Check(qty>0,"Invalid test quantity");
        if(Exec(c,t,"UPDATE stock SET units=units-$p0 WHERE workspace='W-A' AND sku='SKU-01' AND units >= $p0",qty)!=1)
            return "SHORTAGE";
        Exec(c,t,"INSERT INTO ledger(workspace,sku,delta) VALUES('W-A','SKU-01',$p0)",-qty);
        if(inject) throw new InvalidOperationException("INJECTED_ROLLBACK");
        string response="COMMITTED:"+id;
        Exec(c,t,"INSERT INTO receipt VALUES('W-A',$p0,$p1,$p2)",id,payload,response);
        Exec(c,t,"INSERT INTO outbox(workspace,command_id) VALUES('W-A',$p0)",id);
        t.Commit(); return response;
    }
    static string Reserve(SqliteConnection c,int start,int end)
    {
        if(end<=start) return "INVALID";
        using var t=c.BeginTransaction(deferred:false);
        using(var cmd=Command(c,t,"SELECT COUNT(*) FROM commitment WHERE workspace='W-A' AND resource_id='VEH-01' AND start_tick<$p1 AND end_tick>$p0",start,end))
            if(Convert.ToInt64(cmd.ExecuteScalar())!=0) return "CONFLICT";
        Exec(c,t,"INSERT INTO commitment(workspace,resource_id,start_tick,end_tick) VALUES('W-A','VEH-01',$p0,$p1)",start,end);
        t.Commit(); return "COMMITTED";
    }
    public sealed record Worker(string Outcome,double ElapsedMs);
    static Worker[] Race(string p,Func<SqliteConnection,string> a,Func<SqliteConnection,string> b)
    {
        using var barrier=new Barrier(2);
        Task<Worker> WorkerTask(Func<SqliteConnection,string> f)=>Task.Run(()=>{
            var sw=Stopwatch.StartNew();
            using var c=Open(p);
            Check(barrier.SignalAndWait(TimeSpan.FromSeconds(10)),"Worker barrier timeout");
            return new Worker(f(c),sw.Elapsed.TotalMilliseconds);
        });
        var tasks=new[]{WorkerTask(a),WorkerTask(b)};
        Check(Task.WaitAll(tasks,TimeSpan.FromSeconds(25)),"Race timeout");
        return tasks.Select(x=>x.Result).ToArray();
    }
    static void ExpectConstraint(Action action,int extended)
    {
        try{action();}catch(SqliteException e) when(e.SqliteErrorCode==19 && e.SqliteExtendedErrorCode==extended){return;}
        throw new InvalidOperationException("Expected SQLite constraint "+extended);
    }
    static void VerifyStock(SqliteConnection c,long units,long delta,long count)
    {
        Check(Number(c,"SELECT units FROM stock WHERE workspace='W-A'")==units,"W-A stock");
        Check(Number(c,"SELECT units FROM stock WHERE workspace='W-B'")==100,"W-B stock");
        Check(Number(c,"SELECT COALESCE(SUM(delta),0) FROM ledger")==delta,"Ledger delta");
        foreach(string table in new[]{"ledger","receipt","outbox"})
            Check(Number(c,"SELECT COUNT(*) FROM "+table)==count,table+" count");
    }
    static void Integrity(SqliteConnection c)
    {
        Check(Text(c,"PRAGMA integrity_check")=="ok","Integrity check failed");
        using var cmd=Command(c,null,"PRAGMA foreign_key_check");
        using var r=cmd.ExecuteReader(); Check(!r.Read(),"Foreign key check failed");
    }
    static string StateDigest(SqliteConnection c)
    {
        var result=new SortedDictionary<string,List<object?[]>>(StringComparer.Ordinal);
        var tables=new[]{"workspace","stock","resource","ledger","commitment","receipt","outbox","money","__EFMigrationsHistory"};
        foreach(string table in tables){
            using var cmd=Command(c,null,"SELECT * FROM "+table);
            using var r=cmd.ExecuteReader(); var rows=new List<object?[]>();
            while(r.Read()){
                var row=new object[r.FieldCount]; r.GetValues(row); rows.Add(row);
            }
            result[table]=rows.OrderBy(x=>JsonSerializer.Serialize(x),StringComparer.Ordinal).ToList();
        }
        return Hash(JsonSerializer.Serialize(result));
    }
    static string SchemaDigest(SqliteConnection c)
    {
        using var cmd=Command(c,null,"SELECT type,name,sql FROM sqlite_schema ORDER BY type,name");
        using var r=cmd.ExecuteReader(); var rows=new List<string>();
        while(r.Read()) rows.Add(JsonSerializer.Serialize(new[]{r.GetString(0),r.GetString(1),r.IsDBNull(2)?"":r.GetString(2)}));
        return Hash(JsonSerializer.Serialize(rows));
    }
    static object StockRace(string name)
    {
        var p=Fresh(name); var results=Race(p,conn=>Deduct(conn,"a",70),conn=>Deduct(conn,"b",70));
        Check(results.Count(x=>x.Outcome.StartsWith("COMMITTED:",StringComparison.Ordinal))==1 &&
            results.Count(x=>x.Outcome=="SHORTAGE")==1,"Stock race outcome");
        using var c=Open(p); VerifyStock(c,30,-70,1); Integrity(c);
        return new{workers=results,units=30,ledger=-70,digest=StateDigest(c)};
    }
    static object ReserveRace(string name)
    {
        var p=Fresh(name); var results=Race(p,conn=>Reserve(conn,8,14),conn=>Reserve(conn,13,15));
        Check(results.Count(x=>x.Outcome=="COMMITTED")==1 && results.Count(x=>x.Outcome=="CONFLICT")==1,"Interval race outcome");
        using var c=Open(p);
        Check(Number(c,"SELECT COUNT(*) FROM commitment WHERE workspace='W-A'")==1 &&
              Number(c,"SELECT COUNT(*) FROM commitment WHERE workspace='W-B'")==0,"Reservation scope");
        Integrity(c);return new{workers=results,digest=StateDigest(c)};
    }
    static object IdRace(string name)
    {
        var p=Fresh(name);var results=Race(p,conn=>Deduct(conn,"same",10),conn=>Deduct(conn,"same",10));
        Check(results.All(x=>x.Outcome=="COMMITTED:same"),"Replay receipt mismatch");
        using var c=Open(p); VerifyStock(c,90,-10,1); Integrity(c);
        return new{workers=results,digest=StateDigest(c)};
    }
    static void Case(string id,Func<object> action)
    {
        var sw=Stopwatch.StartNew();
        try { var detail=action(); cases.Add(new{id,status="PASS",elapsed_ms=sw.Elapsed.TotalMilliseconds,detail}); }
        catch(Exception e){
            cases.Add(new{id,status="FAIL",elapsed_ms=sw.Elapsed.TotalMilliseconds,error_type=e.GetType().Name,
                error=e is SqliteException se ? "SQLite "+se.SqliteErrorCode+"/"+se.SqliteExtendedErrorCode : e is InvalidOperationException ? e.Message : "Unexpected exception"});
        }
    }
    static void CheckFixture(string path)
    {
        using var d=JsonDocument.Parse(File.ReadAllBytes(path)); var j=d.RootElement;
        Check(j.GetProperty("schema_version").GetInt32()==1,"Fixture version");
        Check(j.GetProperty("workspaces").EnumerateArray().Select(x=>x.GetString()).SequenceEqual(new[]{"W-A","W-B"}),"Fixture workspace");
        Check(j.GetProperty("stock").EnumerateArray().All(x=>x.GetProperty("sku").GetString()=="SKU-01"&&x.GetProperty("initial_units").GetInt32()==100),"Fixture stock");
        Check(j.GetProperty("money").GetProperty("expected_total_cents").GetInt32()==37035 &&
            j.GetProperty("money").GetProperty("unit_cents").GetInt32()==12345 &&
            j.GetProperty("money").GetProperty("quantity").GetInt32()==3,"Fixture money");
        Check(j.GetProperty("audit_time_utc").GetString()=="2026-01-01T00:00:00Z" && j.GetProperty("virtual_tick").GetInt32()==3600,"Fixture time");
        Check(j.GetProperty("scenarios").EnumerateArray().Select(x=>x.GetProperty("id").GetString()).SequenceEqual(Enumerable.Range(1,9).Select(i=>$"DB{i:00}")),"Fixture cases");
    }
    public static int Main(string[] args)
    {
        var sw=Stopwatch.StartNew();
        try {
            Check(args.Length==2,"Expected owned data directory and frozen fixture");
            root=Path.GetFullPath(args[0]); Check(Directory.Exists(root)&&!Directory.EnumerateFileSystemEntries(root).Any(),"Data directory not empty");
            Check(RuntimeInformation.ProcessArchitecture==Architecture.X64,"Target x64 required");
            CheckFixture(args[1]); SQLitePCL.Batteries_V2.Init();
            using(var c=Open(Path.Combine(root,"version.db"))){native=Text(c,"SELECT sqlite_version()");nativeSource=Text(c,"SELECT sqlite_source_id()");}
            using(var proc=Process.GetCurrentProcess()){
                var modules=proc.Modules.Cast<ProcessModule>().Where(m=>string.Equals(m.ModuleName,"e_sqlite3.dll",StringComparison.OrdinalIgnoreCase)).ToArray();
                Check(modules.Length==1,"Expected one loaded e_sqlite3.dll");
                loadedNativeHash=Convert.ToHexString(SHA256.HashData(File.ReadAllBytes(modules[0].FileName))).ToLowerInvariant();
            }
            Case("DB01",()=>{
                var p=Fresh("db01"); using var c=Open(p);
                Check(Number(c,"SELECT COUNT(*) FROM resource WHERE id='VEH-01'")==2,"Shared local IDs");
                var before=StateDigest(c);
                ExpectConstraint(()=>Exec(c,null,"INSERT INTO commitment(workspace,resource_id,start_tick,end_tick) VALUES('W-A','B-ONLY',8,14)"),787);
                ExpectConstraint(()=>Exec(c,null,"UPDATE stock SET units=-1 WHERE workspace='W-A'"),275);
                Check(StateDigest(c)==before,"Rejected write changed state");Integrity(c);return new{digest=before};
            });
            Case("DB02",()=>StockRace("db02"));
            Case("DB03",()=>ReserveRace("db03"));
            Case("DB04",()=>{
                var p=Fresh("db04");using var c=Open(p);
                Check(Reserve(c,8,14)=="COMMITTED"&&Reserve(c,14,16)=="COMMITTED"&&Reserve(c,13,15)=="CONFLICT","Boundary conflict");
                Check(Reserve(c,16,16)=="INVALID"&&Reserve(c,18,16)=="INVALID","Invalid duration");
                ExpectConstraint(()=>Exec(c,null,"INSERT INTO commitment(workspace,resource_id,start_tick,end_tick) VALUES('W-A','VEH-01',13,15)"),1811);
                foreach(var end in new[]{16,15}) ExpectConstraint(()=>Exec(c,null,"INSERT INTO commitment(workspace,resource_id,start_tick,end_tick) VALUES('W-A','VEH-01',16,$p0)",end),275);
                Check(Number(c,"SELECT COUNT(*) FROM commitment")==2,"Boundary count");Integrity(c);return new{digest=StateDigest(c)};
            });
            Case("DB05",()=>{
                var p=Fresh("db05");using var c=Open(p);
                var first=Deduct(c,"repeat",10); var second=Deduct(c,"repeat",10);
                Check(first=="COMMITTED:repeat"&&first==second&&Deduct(c,"repeat",11)=="PAYLOAD_CONFLICT","Idempotency");
                VerifyStock(c,90,-10,1);Integrity(c);return new{digest=StateDigest(c),race=IdRace("db05-race")};
            });
            Case("DB06",()=>{
                var p=Fresh("db06");string state,schema;
                using(var c=Open(p)){
                    state=StateDigest(c);schema=SchemaDigest(c);
                    try{Deduct(c,"failure",10,true);throw new Exception("Missing injected failure");}
                    catch(InvalidOperationException e) when(e.Message=="INJECTED_ROLLBACK"){}
                    Check(StateDigest(c)==state,"Atomic rollback failed");
                }
                using(var ctx=new ProofContext(p)) ExpectConstraint(()=>ctx.Database.Migrate("20261129000001_IntentionalFailure"),787);
                using(var c=Open(p)){
                    Check(StateDigest(c)==state&&SchemaDigest(c)==schema,"Migration rollback changed schema/state/history");
                    Integrity(c);
                }
                return new{state_digest=state,schema_digest=schema};
            });
            Case("DB07",()=>{
                var p=Fresh("db07");using var c=Open(p);
                long total=checked(12345L*3); var instant=DateTimeOffset.Parse("2026-01-01T00:00:00Z",CultureInfo.InvariantCulture);
                Exec(c,null,"INSERT INTO money VALUES($p0,$p1,$p2,$p3,$p4)",12345L,3L,total,instant.ToString("O",CultureInfo.InvariantCulture),3600L);
                Check(Number(c,"SELECT total_cents FROM money")==37035&&Text(c,"SELECT typeof(total_cents) FROM money")=="integer","Money type/value");
                Check(DateTimeOffset.Parse(Text(c,"SELECT utc FROM money"),CultureInfo.InvariantCulture)==instant&&Number(c,"SELECT virtual_tick FROM money")==3600,"Time roundtrip");
                return new{cents=total,utc=instant.ToUniversalTime(),virtual_tick=3600,digest=StateDigest(c)};
            });
            Case("DB08",()=>{
                var p=Fresh("db08");var q=Path.Combine(root,"db08-copy.db");using var src=Open(p);
                Check(Deduct(src,"backup",10)=="COMMITTED:backup"&&Reserve(src,8,14)=="COMMITTED","Backup seed");
                var expected=StateDigest(src); Check(!File.Exists(q),"Backup destination already exists");
                var timer=Stopwatch.StartNew();using(var dst=Open(q))src.BackupDatabase(dst);
                double backup=timer.Elapsed.TotalMilliseconds;timer.Restart();
                using(var dst=Open(q)){
                    Integrity(dst);Check(StateDigest(dst)==expected,"Backup state mismatch");
                    Check(Deduct(dst,"copy-only",1)=="COMMITTED:copy-only","Independent copy mutation");
                    Check(StateDigest(dst)!=expected&&StateDigest(src)==expected,"Copy isolation");
                }
                Integrity(src);return new{digest=expected,backup_ms=backup,reopen_verify_ms=timer.Elapsed.TotalMilliseconds,independent=true};
            });
            Case("DB09",()=>{
                var p=Fresh("db09-restart");string before;using(var c=Open(p)){Deduct(c,"restart",10);before=StateDigest(c);}
                using(var c=Open(p)){Check(StateDigest(c)==before,"Restart state mismatch");Integrity(c);}
                var repetitions=new List<object>();for(int i=0;i<5;i++)repetitions.Add(new{iteration=i+1,
                    stock=StockRace($"db09-stock-{i}"),reservation=ReserveRace($"db09-reserve-{i}"),idempotency=IdRace($"db09-id-{i}")});
                return new{repetitions,restart_digest=before,worker_count=2,busy_timeout_ms=5000};
            });
        }catch(Exception e){cases.Add(new{id="PRECONDITION",status="FAIL",error_type=e.GetType().Name,error=e is InvalidOperationException?e.Message:"Startup failure"});}
        bool pass=cases.Count==9&&cases.All(x=>x.GetType().GetProperty("status")?.GetValue(x)?.ToString()=="PASS");
        long disk=Directory.Exists(root)?Directory.EnumerateFiles(root).Sum(x=>new FileInfo(x).Length):0;
        using var process=Process.GetCurrentProcess();
        Console.WriteLine(JsonSerializer.Serialize(new{status=pass?"PASS":"FAIL",native_version=native,native_source_id=nativeSource,loaded_native_sha256=loadedNativeHash,
            provider_assembly=typeof(SqliteConnection).Assembly.GetName().Version?.ToString(),
            ef_assembly=typeof(DbContext).Assembly.GetName().Version?.ToString(),architecture=RuntimeInformation.ProcessArchitecture.ToString(),
            framework=RuntimeInformation.FrameworkDescription,elapsed_ms=sw.Elapsed.TotalMilliseconds,peak_working_set_bytes=process.PeakWorkingSet64,
            gc_available_memory_bytes=GC.GetGCMemoryInfo().TotalAvailableMemoryBytes,disk_bytes=disk,cases}));
        return pass?0:1;
    }
}
