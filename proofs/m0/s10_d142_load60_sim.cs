// D-119 SOURCE PREPARATION ONLY. Disposable fictional SIM-T1-v1; not production.
using Microsoft.Data.Sqlite;
using System.Diagnostics;
using System.Globalization;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

internal static class SimulationProof
{
    const string NativeHash = "922ab7ff7e47ef2694ca5f62adbefcc44c637bf5d082488c286816ed5d06363f";
    const string NativeSource = "2026-10-16 14:45:20 555e07ef33f69a0957d24d8e555b702464a131d6f1607f4c3c1e4551e8e6ca76";
    const string Epoch = "SIM-T1-v1:W1:R1:1";
    const string Config = "SIM-T1-v1|engine-1|rule-1|matrix-synthetic-1|rng-none|2026-01-01T06:00:00Z";
    const int MaxPending = 64, MaxSameTick = 32;
    static string fixturePath = "", fixtureHash = "", nativeHash = "";
    static Fixture fixture = null!;
    static readonly List<object> results = new();
    static readonly List<object> pacing = new();
    sealed record Event(string Id,int Tick,int Phase,long Seq,string Workspace,string Run,int Schema,int Generation);
    sealed record Expected(string After,int A,int V1,int V2,int Accepted,int Hold,int Reserved,int Tank1,int Tank2,int Metres,int Fuel);
    sealed record FinalExpected(int Consumed,int AcceptedGroups,string Rejected,string Stale,int Outstanding,int V1Metres,int V2Metres,int TollCents,int FuelCents,int CombinedCents,string V1Position,string V2Position,string V3Position,bool V1Blocked,bool V1Held,bool V2Held,int Plan);
    sealed record Fixture(string Id,int Schema,string StartUtc,int Horizon,string Workspace,string Run,Event[] Events,string[] ExpectedOrder,Expected[] ExpectedSnapshots,FinalExpected Final,Dictionary<string,string> Cases);
    sealed record State(int Tick=0,int Phase=0,long LastSeq=0,long NextSeq=15,int SameTick=0,int A=100,int Reserved=0,int V1=0,int V2=0,int Accepted=0,int Hold=0,int Outstanding=0,int Tank1=10000,int Tank2=10000,int Metres1=0,int Metres2=0,int Toll=0,int Plan=0,int Gen=0,bool V1Blocked=false,bool V1Held=false,bool V2Held=false,bool TransferBooked=false,bool StalePlanRejected=false,string V1Position="A",string V2Position="X",string V3Position="B",string V1Leg="",string V2Leg="",bool Order=false);
    sealed record Receipt(string Id,string Hash,string Outcome);
    sealed record Fact(long Cursor,string Id,string Payload);
    sealed record Snapshot(string Config,string FixtureHash,string Epoch,State State,Event[] Pending,string[] Trace,Receipt[] Receipts,Fact[] Facts,string[] Ledger,string[] Outbox);
    sealed record Page(string Epoch,long Watermark,bool SnapshotRequired,Snapshot? Snapshot,Fact[] Facts);
    static void Require(bool yes,string message) { if(!yes) throw new InvalidOperationException(message); }
    static string Json<T>(T value) => JsonSerializer.Serialize(value);
    static T Read<T>(string value) => JsonSerializer.Deserialize<T>(value) ?? throw new InvalidOperationException("Invalid JSON");
    static string Hash(string v) => Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(v))).ToLowerInvariant();
    static string FileHash(string p) { using var fs=File.OpenRead(p); return Convert.ToHexString(SHA256.HashData(fs)).ToLowerInvariant(); }
    static SqliteCommand Cmd(SqliteConnection c,SqliteTransaction? t,string sql,params object[] args) {
        var x=c.CreateCommand();x.Transaction=t;x.CommandText=sql;x.CommandTimeout=5;
        for(int i=0;i<args.Length;i++) x.Parameters.AddWithValue("$p"+i,args[i]);return x;
    }
    static int Exec(SqliteConnection c,SqliteTransaction? t,string sql,params object[] args) { using var x=Cmd(c,t,sql,args);return x.ExecuteNonQuery(); }
    static string Scalar(SqliteConnection c,SqliteTransaction? t,string sql,params object[] args) { using var x=Cmd(c,t,sql,args);return Convert.ToString(x.ExecuteScalar(),CultureInfo.InvariantCulture)??""; }
    static long Number(SqliteConnection c,SqliteTransaction? t,string sql,params object[] args) => long.Parse(Scalar(c,t,sql,args),CultureInfo.InvariantCulture);
    static T[] Rows<T>(SqliteConnection c,SqliteTransaction? t,string sql,Func<SqliteDataReader,T> map,params object[] args) {
        using var x=Cmd(c,t,sql,args);using var r=x.ExecuteReader();var a=new List<T>();while(r.Read()){Require(a.Count<10000,"Proof row limit");a.Add(map(r));}return a.ToArray();
    }
    static SqliteConnection Open(string file,bool create=false) {
        var c=new SqliteConnection(new SqliteConnectionStringBuilder{DataSource=file,Mode=create?SqliteOpenMode.ReadWriteCreate:SqliteOpenMode.ReadWrite,Pooling=false,ForeignKeys=true,DefaultTimeout=5}.ToString());
        try {
            c.Open();Exec(c,null,"PRAGMA busy_timeout=5000");Exec(c,null,"PRAGMA synchronous=FULL");
            Require(Number(c,null,"PRAGMA foreign_keys")==1 && Number(c,null,"PRAGMA synchronous")==2,"Connection durability");
            Require(Scalar(c,null,"SELECT sqlite_version()")=="3.54.1" && Scalar(c,null,"SELECT sqlite_source_id()")==NativeSource,"Native identity");
            return c;
        } catch {c.Dispose();throw;}
    }
    static void Native() {
        Require(OperatingSystem.IsWindows()&&RuntimeInformation.ProcessArchitecture==Architecture.X64&&Environment.Version.ToString()=="10.0.15","Exact runtime");
        SQLitePCL.Batteries_V2.Init();
        using var c=Open(":memory:",true);using var proc=Process.GetCurrentProcess();
        var modules=proc.Modules.Cast<ProcessModule>().Where(m=>m.ModuleName.Equals("e_sqlite3.dll",StringComparison.OrdinalIgnoreCase)).ToArray();
        Require(modules.Length==1&&Path.GetFullPath(modules[0].FileName).Equals(Path.GetFullPath(Path.Combine(AppContext.BaseDirectory,"e_sqlite3.dll")),StringComparison.OrdinalIgnoreCase),"Native module location");
        nativeHash=FileHash(modules[0].FileName);Require(nativeHash==NativeHash,"Native binary hash");
    }
    static void Init(string file) {
        Require(!File.Exists(file),"Fresh store required");
        using var c=Open(file,true);Require(Scalar(c,null,"PRAGMA journal_mode=WAL").Equals("wal",StringComparison.OrdinalIgnoreCase),"WAL");
        using var t=c.BeginTransaction(deferred:false);
        Exec(c,t,@"CREATE TABLE meta(id INTEGER PRIMARY KEY CHECK(id=1),config TEXT NOT NULL,fixture TEXT NOT NULL,fence INTEGER NOT NULL);
CREATE TABLE state(id INTEGER PRIMARY KEY CHECK(id=1),payload TEXT NOT NULL);
CREATE TABLE pending(id TEXT PRIMARY KEY,seq INTEGER UNIQUE NOT NULL,tick INTEGER NOT NULL,phase INTEGER NOT NULL,payload TEXT NOT NULL);
CREATE TABLE trace(idx INTEGER PRIMARY KEY,id TEXT UNIQUE NOT NULL,outcome TEXT NOT NULL);
CREATE TABLE receipt(id TEXT PRIMARY KEY,hash TEXT NOT NULL,outcome TEXT NOT NULL);
CREATE TABLE fact(cursor INTEGER PRIMARY KEY,id TEXT UNIQUE NOT NULL REFERENCES receipt(id),payload TEXT NOT NULL);
CREATE TABLE ledger(id TEXT PRIMARY KEY,event TEXT NOT NULL REFERENCES receipt(id),kind TEXT NOT NULL,delta INTEGER NOT NULL);
CREATE TABLE outbox(id TEXT PRIMARY KEY REFERENCES fact(id),acked INTEGER NOT NULL CHECK(acked IN(0,1)));
CREATE TABLE inbox(id TEXT PRIMARY KEY REFERENCES outbox(id));
CREATE TABLE audit(seq INTEGER PRIMARY KEY,reason TEXT NOT NULL);
CREATE TABLE checkpoint(slot TEXT PRIMARY KEY,payload TEXT NOT NULL,hash TEXT NOT NULL);
CREATE TABLE latest(asset INTEGER PRIMARY KEY,tick INTEGER NOT NULL);");
        Exec(c,t,"INSERT INTO meta VALUES(1,$p0,$p1,0)",Config,fixtureHash);
        Exec(c,t,"INSERT INTO state VALUES(1,$p0)",Json(new State()));
        foreach(var e in fixture.Events.Where(x=>x.Id!="E15")) Insert(c,t,e);
        t.Commit();
    }
    static void Insert(SqliteConnection c,SqliteTransaction t,Event e) => Exec(c,t,"INSERT INTO pending VALUES($p0,$p1,$p2,$p3,$p4)",e.Id,e.Seq,e.Tick,e.Phase,Json(e));
    static State StateAt(SqliteConnection c,SqliteTransaction? t=null) => Read<State>(Scalar(c,t,"SELECT payload FROM state WHERE id=1"));
    static void Store(SqliteConnection c,SqliteTransaction t,State s) => Require(Exec(c,t,"UPDATE state SET payload=$p0 WHERE id=1",Json(s))==1,"State write");
    static long Fence(SqliteConnection c) {
        using var t=c.BeginTransaction(deferred:false);
        Require(Scalar(c,t,"SELECT config FROM meta WHERE id=1")==Config&&Scalar(c,t,"SELECT fixture FROM meta WHERE id=1")==fixtureHash,"Store version");
        Exec(c,t,"UPDATE meta SET fence=fence+1 WHERE id=1");long f=Number(c,t,"SELECT fence FROM meta");t.Commit();return f;
    }
    static void AssertFence(SqliteConnection c,SqliteTransaction t,long fence) => Require(Number(c,t,"SELECT fence FROM meta")==fence,"STALE_FENCE");
    static Event? Next(SqliteConnection c,SqliteTransaction? t=null) {
        var rows=Rows(c,t,"SELECT payload FROM pending ORDER BY tick,phase,seq LIMIT 65",r=>Read<Event>(r.GetString(0)));
        Require(rows.Length<=MaxPending,"Pending bound");
        var queue=new PriorityQueue<Event,(int,int,long)>();foreach(var e in rows)queue.Enqueue(e,(e.Tick,e.Phase,e.Seq));
        return queue.TryDequeue(out var item,out _)?item:null;
    }
    static bool ScheduleAllowed(State s,Event e) => e.Tick>=s.Tick&&(e.Tick>s.Tick||e.Phase>=s.Phase)&&e.Seq>=s.NextSeq&&e.Schema==1&&e.Workspace=="W1"&&e.Run=="R1";
    static bool AllocationAllowed(State s,int quantity,int capacity,bool blocked,bool exclusive) => quantity>0&&quantity<=capacity&&quantity<=s.A-s.Reserved&&!blocked&&exclusive;
    static bool TransferAllowed(State s) => s.TransferBooked&&s.V1Blocked&&s.V1==10&&s.V2==0&&s.V2Held&&s.V1Position=="X"&&s.V2Position=="X"&&s.V1<=12;
    static void Invariants(State s) {
        Require(s.A+s.V1+s.V2+s.Accepted+s.Hold==100,"Conservation");
        Require(new[]{s.A,s.Reserved,s.V1,s.V2,s.Accepted,s.Hold,s.Outstanding,s.Tank1,s.Tank2,s.Metres1,s.Metres2,s.Toll}.All(x=>x>=0)&&s.Reserved<=s.A&&s.V1<=12&&s.V2<=12&&s.Accepted<=10,"Bounds");
        Require(s.Outstanding==(s.Order?10-s.Accepted:0)&&s.Tank1==10000-s.Metres1/5&&s.Tank2==10000-s.Metres2/5,"Ledger bounds");
    }
    static void Audit(SqliteConnection c,SqliteTransaction t,string reason) => Exec(c,t,"INSERT INTO audit(reason) VALUES($p0)",reason);
    static void Ledger(SqliteConnection c,SqliteTransaction t,string e,string kind,int delta) { if(delta!=0)Exec(c,t,"INSERT INTO ledger VALUES($p0,$p1,$p2,$p3)",e+":"+kind,e,kind,delta); }
    static void Deltas(SqliteConnection c,SqliteTransaction t,string id,State a,State b) {
        Ledger(c,t,id,"A",b.A-a.A);Ledger(c,t,id,"V1",b.V1-a.V1);Ledger(c,t,id,"V2",b.V2-a.V2);Ledger(c,t,id,"ACCEPTED",b.Accepted-a.Accepted);Ledger(c,t,id,"HOLD",b.Hold-a.Hold);
        Ledger(c,t,id,"RESERVED",b.Reserved-a.Reserved);Ledger(c,t,id,"METRES1",b.Metres1-a.Metres1);Ledger(c,t,id,"METRES2",b.Metres2-a.Metres2);Ledger(c,t,id,"FUEL1",a.Tank1-b.Tank1);Ledger(c,t,id,"FUEL2",a.Tank2-b.Tank2);Ledger(c,t,id,"TOLL",b.Toll-a.Toll);
    }
    static string Step(SqliteConnection c,long fence,string crash="",bool cascadeProbe=false) {
        using var t=c.BeginTransaction(deferred:false);AssertFence(c,t,fence);
        var e=Next(c,t)??throw new InvalidOperationException("Empty queue");
        var a=StateAt(c,t);Require(e.Schema==1&&e.Workspace=="W1"&&e.Run=="R1"&&e.Tick>=a.Tick&&(e.Tick>a.Tick||e.Phase>=a.Phase),"Invalid schedule");
        int count=e.Tick==a.Tick?checked(a.SameTick+1):1;Require(count<=MaxSameTick,"CASCADE_HOLD");
        Require(Number(c,t,"SELECT count(*) FROM receipt WHERE id=$p0",e.Id)==0,"Consumed event pending");
        string outcome="ACCEPTED";State b=a with{Tick=e.Tick,Phase=e.Phase,LastSeq=e.Seq,SameTick=count};
        switch(e.Id) {
            case "E01": Require(!a.Order&&AllocationAllowed(a,10,12,a.V1Blocked,!a.V1Held),"Reserve");b=b with{Order=true,Outstanding=10,Reserved=10,Plan=1,Gen=1,V1Held=true};break;
            case "E02": Require(a.Reserved==10&&a.A>=10&&a.V1==0&&a.V1Held,"Load");b=b with{A=a.A-10,Reserved=0,V1=10};break;
            case "E03":
                Require(a.V1==10&&a.V1Held&&!a.V1Blocked&&a.Plan==1,"Departure");
                var arrival=fixture.Events.Single(x=>x.Id=="E15");Require(ScheduleAllowed(b,arrival),"Arrival scheduling");Insert(c,t,arrival);b=b with{V1Leg="A-C:gen1",NextSeq=16};break;
            case "E04": Require(a.V1Leg=="A-C:gen1"&&a.Metres1==0,"First movement interval");b=b with{Metres1=1200,Tank1=9760};break;
            case "E06": Require(a.V1Leg=="A-C:gen1"&&a.Metres1==1200&&a.V1==10,"Breakdown interval");b=b with{Metres1=3000,Tank1=9400,V1Blocked=true,Gen=2,V1Position="X",V1Leg=""};break;
            case "E05": Require(a.V1Blocked&&!AllocationAllowed(a,1,12,a.V1Blocked,!a.V1Held),"Safety ordering");outcome="REJECTED";Audit(c,t,"COMPETING_BLOCKED_RESOURCE");break;
            case "E07": Require(a.Plan==1&&a.Gen==2&&a.V1Blocked&&a.V1==10&&!a.V2Held&&a.V2Position=="X","Replacement validation");b=b with{Plan=2,V2Held=true,TransferBooked=true,StalePlanRejected=true};Audit(c,t,"STALE_P1_RESULT");break;
            case "E08":
                Require(TransferAllowed(a),"Transfer validation");
                if(crash=="before-transfer"){Store(c,t,b with{V1=0});Environment.Exit(71);}
                b=b with{V1=0,V2=10,TransferBooked=false};break;
            case "E09": Require(a.V2==10&&a.Plan==2&&a.V2Held&&!a.TransferBooked,"Departure after receipt");b=b with{V2Leg="X-C:gen2"};break;
            case "E10": Require(a.V2Leg=="X-C:gen2"&&a.Toll==0,"Toll occurrence");b=b with{Toll=500};break;
            case "E15": Require(e.Generation==1&&a.Gen==2&&a.V1Blocked&&a.V1Position=="X","Stale arrival");outcome="STALE";Audit(c,t,"STALE_GEN1_ARRIVAL");break;
            case "E11": Require(a.V2Leg=="X-C:gen2"&&a.Metres2==0&&a.V2==10,"Arrival");b=b with{Metres2=3000,Tank2=9400,V2Position="C",V2Leg=""};break;
            case "E12": Require(a.V2Position=="C"&&a.V2==10&&a.Outstanding==10,"Delivery receipt");b=b with{Accepted=8,Outstanding=2,V2=2};break;
            case "E13": Require(a.V2==2&&a.Accepted==8&&a.V2Held,"Return departure");b=b with{V2Leg="C-B:gen2"};break;
            case "E14": Require(a.V2Leg=="C-B:gen2"&&a.V2==2&&a.Metres2==3000,"Return receipt");b=b with{V2=0,Hold=2,V2Position="B",Metres2=5000,Tank2=9000,V2Held=false,V2Leg=""};break;
            default:
                Require(cascadeProbe&&e.Id.StartsWith("CASCADE-",StringComparison.Ordinal),"Unknown event");outcome="PROBE";break;
        }
        Invariants(b);
        Exec(c,t,"INSERT INTO receipt VALUES($p0,$p1,$p2)",e.Id,Hash(Json(e)),outcome);
        Exec(c,t,"INSERT INTO trace(id,outcome) VALUES($p0,$p1)",e.Id,outcome);
        if(outcome=="ACCEPTED"){
            long cursor=Number(c,t,"SELECT coalesce(max(cursor),0)+1 FROM fact");
            Exec(c,t,"INSERT INTO fact VALUES($p0,$p1,$p2)",cursor,e.Id,Json(b));
            Exec(c,t,"INSERT INTO outbox VALUES($p0,0)",e.Id);Deltas(c,t,e.Id,a,b);
        }
        Store(c,t,b);Require(Exec(c,t,"DELETE FROM pending WHERE id=$p0",e.Id)==1,"Consume schedule");
        t.Commit();
        if(crash=="after-transfer"&&e.Id=="E08")Environment.Exit(72);
        if(crash=="after-delivery"&&e.Id=="E12")Environment.Exit(73);
        return e.Id;
    }
    static Snapshot Capture(SqliteConnection c,SqliteTransaction? t=null) {
        var st=StateAt(c,t);Invariants(st);
        return new Snapshot(Config,fixtureHash,Epoch,st,
            Rows(c,t,"SELECT payload FROM pending ORDER BY tick,phase,seq",r=>Read<Event>(r.GetString(0))),
            Rows(c,t,"SELECT id FROM trace ORDER BY idx",r=>r.GetString(0)),
            Rows(c,t,"SELECT id,hash,outcome FROM receipt ORDER BY id",r=>new Receipt(r.GetString(0),r.GetString(1),r.GetString(2))),
            Rows(c,t,"SELECT cursor,id,payload FROM fact ORDER BY cursor",r=>new Fact(r.GetInt64(0),r.GetString(1),r.GetString(2))),
            Rows(c,t,"SELECT event||':'||kind||':'||delta FROM ledger ORDER BY id",r=>r.GetString(0)),
            Rows(c,t,"SELECT id FROM outbox ORDER BY id",r=>r.GetString(0)));
    }
    static string Digest(SqliteConnection c){using var t=c.BeginTransaction(deferred:true);var v=Hash(Json(Capture(c,t)));t.Commit();return v;}
    static string Checkpoint(SqliteConnection c,long fence,bool stageOnly=false) {
        using var t=c.BeginTransaction(deferred:false);AssertFence(c,t,fence);string payload=Json(Capture(c,t)),hash=Hash(payload);
        Exec(c,t,"INSERT OR REPLACE INTO checkpoint VALUES('staged',$p0,$p1)",payload,hash);
        if(!stageOnly){Exec(c,t,"INSERT OR REPLACE INTO checkpoint SELECT 'valid',payload,hash FROM checkpoint WHERE slot='staged'");Exec(c,t,"DELETE FROM checkpoint WHERE slot='staged'");}
        t.Commit();return hash;
    }
    static Snapshot ValidateManifest(string payload,string hash) {
        Require(Hash(payload)==hash,"RECOVERY_REQUIRED: checkpoint hash");var s=Read<Snapshot>(payload);
        Require(s.Config==Config&&s.FixtureHash==fixtureHash&&s.Epoch==Epoch&&s.Pending.Length<=MaxPending,"RECOVERY_REQUIRED: checkpoint version");
        Invariants(s.State);return s;
    }
    static string ReadCheckpoint(SqliteConnection c) {
        string p=Scalar(c,null,"SELECT payload FROM checkpoint WHERE slot='valid'"),h=Scalar(c,null,"SELECT hash FROM checkpoint WHERE slot='valid'");
        _=ValidateManifest(p,h);return h;
    }
    static long Restart(SqliteConnection c) {
        Require(Scalar(c,null,"PRAGMA integrity_check")=="ok"&&Rows(c,null,"PRAGMA foreign_key_check",r=>r.GetString(0)).Length==0,"Recovery integrity");
        Require(Scalar(c,null,"PRAGMA journal_mode")=="wal","WAL lost");
        if(Number(c,null,"SELECT count(*) FROM checkpoint WHERE slot='valid'")==1)_=ReadCheckpoint(c);
        _=Digest(c);return Fence(c); // DB is authoritative, do not replay checkpoint onto it.
    }
    static void Through(SqliteConnection c,long f,string id){for(int i=0;i<MaxPending;i++)if(Step(c,f)==id)return;throw new InvalidOperationException("Missing boundary");}
    static void Finish(SqliteConnection c,long f){for(int i=0;i<MaxPending&&Next(c)!=null;i++)Step(c,f);Require(Next(c)==null,"Pending at horizon");}
    static void ExpectSnapshot(SqliteConnection c,string after) {
        var e=fixture.ExpectedSnapshots.Single(x=>x.After==after);var s=StateAt(c);
        Require(s.A==e.A&&s.V1==e.V1&&s.V2==e.V2&&s.Accepted==e.Accepted&&s.Hold==e.Hold&&s.Reserved==e.Reserved&&s.Tank1==e.Tank1&&s.Tank2==e.Tank2&&s.Metres1+s.Metres2==e.Metres&&20000-s.Tank1-s.Tank2==e.Fuel,"Independent boundary oracle "+after);
    }
    static void ExpectFinal(SqliteConnection c) {
        var x=fixture.Final;var s=StateAt(c);var snap=Capture(c);ExpectSnapshot(c,"E14");
        Require(snap.Trace.SequenceEqual(fixture.ExpectedOrder)&&snap.Trace.Length==x.Consumed&&snap.Facts.Length==x.AcceptedGroups&&snap.Outbox.Length==x.AcceptedGroups&&snap.Pending.Length==0,"Trace/facts oracle");
        Require(snap.Receipts.Single(r=>r.Id==x.Rejected).Outcome=="REJECTED"&&snap.Receipts.Single(r=>r.Id==x.Stale).Outcome=="STALE","Rejected/stale");
        Require(s.Outstanding==x.Outstanding&&s.Metres1==x.V1Metres&&s.Metres2==x.V2Metres&&s.Toll==x.TollCents&&checked((20000-s.Tank1-s.Tank2)*2200/1000)==x.FuelCents&&x.FuelCents+s.Toll==x.CombinedCents,"Cost oracle");
        Require(s.V1Position==x.V1Position&&s.V2Position==x.V2Position&&s.V3Position==x.V3Position&&s.V1Blocked==x.V1Blocked&&s.V1Held==x.V1Held&&s.V2Held==x.V2Held&&s.Plan==x.Plan&&s.StalePlanRejected,"Resource oracle");
        foreach(var (kind,value) in new[]{("A",-10),("V1",0),("V2",0),("ACCEPTED",8),("HOLD",2),("RESERVED",0),("METRES1",3000),("METRES2",5000),("FUEL1",600),("FUEL2",1000),("TOLL",500)})
            Require(Number(c,null,"SELECT coalesce(sum(delta),0) FROM ledger WHERE kind=$p0",kind)==value,"Independent ledger "+kind);
    }
    static bool RejectAllocation(SqliteConnection c,long fence,int quantity,int capacity,bool blocked,bool exclusive,string reason) {
        using var t=c.BeginTransaction(deferred:false);AssertFence(c,t,fence);
        var st=StateAt(c,t);Require(!AllocationAllowed(st,quantity,capacity,blocked,exclusive),"Negative allocation unexpectedly valid");
        Audit(c,t,reason);t.Commit();return false; // no reservation/stock mutation
    }
    static string Replay(SqliteConnection c,Event e,string workspace,long fence) {
        Require(workspace=="W1"&&e.Workspace==workspace&&e.Run=="R1"&&e.Schema==1,"SCOPE");
        using var t=c.BeginTransaction(deferred:false);AssertFence(c,t,fence);
        string prior=Scalar(c,t,"SELECT hash FROM receipt WHERE id=$p0",e.Id);
        Require(prior.Length>0&&prior==Hash(Json(e)),"KEY_CONFLICT_OR_UNKNOWN");
        string outcome=Scalar(c,t,"SELECT outcome FROM receipt WHERE id=$p0",e.Id);t.Commit();return outcome;
    }
    static void ReceiveOutbox(SqliteConnection c,long fence,string id,bool stopAfterSend=false) {
        using(var t=c.BeginTransaction(deferred:false)){AssertFence(c,t,fence);Require(Number(c,t,"SELECT count(*) FROM outbox WHERE id=$p0",id)==1,"Unknown outbox");Exec(c,t,"INSERT OR IGNORE INTO inbox VALUES($p0)",id);t.Commit();}
        if(stopAfterSend)Environment.Exit(74); // in-process durable consumer stand-in; not real transport.
        using var ack=c.BeginTransaction(deferred:false);AssertFence(c,ack,fence);Exec(c,ack,"UPDATE outbox SET acked=1 WHERE id=$p0",id);ack.Commit();
    }
    static void Child(string file,long fence,string mode,int expected) {
        var exe=Environment.ProcessPath??throw new InvalidOperationException("Host path");
        Require(Path.GetFileName(exe).Equals("dotnet.exe",StringComparison.OrdinalIgnoreCase),"Exact dotnet child host");
        var info=new ProcessStartInfo(exe){UseShellExecute=false,CreateNoWindow=true};
        foreach(var x in new[]{Assembly.GetExecutingAssembly().Location,"--child",Path.GetFullPath(file),fixturePath,fence.ToString(CultureInfo.InvariantCulture),mode})info.ArgumentList.Add(x);
        info.Environment["LAP_P013_OWNED_CHILD"]="SIM-T1-v1";
        using var child=Process.Start(info)??throw new InvalidOperationException("Child start");
        if(!child.WaitForExit(15000)){child.Kill(entireProcessTree:true);Require(child.WaitForExit(5000),"Owned child stop");throw new InvalidOperationException("Owned child timeout");}
        Require(child.ExitCode==expected,"Unexpected child exit");
    }
    static void ChildEntry(string[] args) {
        Require(args.Length==5&&Environment.GetEnvironmentVariable("LAP_P013_OWNED_CHILD")=="SIM-T1-v1","Child gate");
        LoadFixture(args[2]);Native();using var c=Open(args[1]);long f=long.Parse(args[3],CultureInfo.InvariantCulture);
        switch(args[4]){
            case "before-transfer":case "after-transfer":case "after-delivery":Step(c,f,args[4]);break;
            case "after-send":ReceiveOutbox(c,f,"E12",true);break;
            case "staged":Checkpoint(c,f,true);Environment.Exit(75);break;
            case "restart-finish":f=Restart(c);Finish(c,f);ExpectFinal(c);return;
            default:throw new InvalidOperationException("Unknown child mode");
        }
        throw new InvalidOperationException("Fault injection did not terminate");
    }
    static void Rejected(Action action,string token) {try{action();}catch(InvalidOperationException e) when(e.Message.Contains(token,StringComparison.Ordinal)){return;}throw new InvalidOperationException("Expected rejection "+token);}
    static void Case(string id,string scope,Action action) {
        var w=Stopwatch.StartNew();try{action();results.Add(new{id,status="PASS_SLICE",scope,elapsed_ms=w.Elapsed.TotalMilliseconds});}
        catch(Exception e){results.Add(new{id,status="FAIL",scope,error_type=e.GetType().Name});throw;}
    }
    sealed class VirtualClock {
        public int Tick{get;private set;} public int Speed{get;private set;} public bool Paused{get;private set;}=true;
        public void Resume(int speed){Require(speed is 1 or 10 or 60,"Speed");Speed=speed;Paused=false;}
        public void Pause()=>Paused=true;
        public void Elapse(int wallSeconds){if(!Paused)Tick=checked(Tick+wallSeconds*Speed);}
        public void StepTo(int tick){Require(Paused&&tick>=Tick,"Step");Tick=tick;}
    }
    static Page CatchUp(SqliteConnection c,string principalWorkspace,string requestWorkspace,string epoch,long after,long floor=0) {
        Require(principalWorkspace=="W1"&&requestWorkspace==principalWorkspace,"SCOPE"); // test principal, not actual hub authentication
        using var t=c.BeginTransaction(deferred:true);long high=Number(c,t,"SELECT coalesce(max(cursor),0) FROM fact");
        bool reset=epoch!=Epoch||after<floor||after>high;var page=reset?new Page(Epoch,high,true,Capture(c,t),Array.Empty<Fact>()):
            new Page(Epoch,high,false,null,Rows(c,t,"SELECT cursor,id,payload FROM fact WHERE cursor>$p0 AND cursor<=$p1 ORDER BY cursor LIMIT 64",r=>new Fact(r.GetInt64(0),r.GetString(1),r.GetString(2)),after,high));
        t.Commit();return page;
    }
    static void LoadFixture(string path) {
        fixturePath=Path.GetFullPath(path);fixtureHash=FileHash(fixturePath);fixture=Read<Fixture>(File.ReadAllText(fixturePath));
        Require(fixture.Id=="SIM-T1-v1"&&fixture.Schema==1&&fixture.Horizon==1000&&fixture.Workspace=="W1"&&fixture.Run=="R1"&&fixture.StartUtc=="2026-01-01T06:00:00Z"&&fixture.Events.Length==15&&fixture.ExpectedOrder.Length==15&&fixture.Cases.Count==10,"Fixture identity");
        Require(fixture.Events.Select(e=>e.Id).Distinct().Count()==15&&fixture.Events.Select(e=>e.Seq).Distinct().Count()==15,"Fixture uniqueness");
    }
    static string Fresh(string root,string label){string p=Path.Combine(root,label+".db");Init(p);return p;}
    static void Pace(string root,int speed) {
        string file=Fresh(root,"pace"+speed);using var c=Open(file);long f=Fence(c);
        var timer=Stopwatch.StartNew();int samples=0;double worstLag=0,maxCommitMs=0;long walMax=0;int busy=0;
        for(int tick=0;tick<=60;tick+=5){
            double target=(double)tick/speed;int wait=(int)Math.Ceiling((target-timer.Elapsed.TotalSeconds)*1000);if(wait>0)Thread.Sleep(wait);
            worstLag=Math.Max(worstLag,timer.Elapsed.TotalSeconds-target);
            while(Next(c) is Event e&&e.Tick<=tick){var sw=Stopwatch.StartNew();Step(c,f);maxCommitMs=Math.Max(maxCommitMs,sw.Elapsed.TotalMilliseconds);}
            if(tick>0){
                try{using var t=c.BeginTransaction(deferred:false);AssertFence(c,t,f);
                    for(int asset=1;asset<=150;asset++)Exec(c,t,"INSERT INTO latest VALUES($p0,$p1) ON CONFLICT(asset) DO UPDATE SET tick=excluded.tick",asset,tick);
                    t.Commit();samples+=150;
                }catch(SqliteException e) when(e.SqliteErrorCode is 5 or 6){busy++;throw;}
            }
            walMax=Math.Max(walMax,File.Exists(file+"-wal")?new FileInfo(file+"-wal").Length:0);
        }
        Require(samples==1800&&Number(c,null,"SELECT count(*) FROM latest")==150&&Number(c,null,"SELECT count(*) FROM latest WHERE tick=60")==150&&Capture(c).Trace.SequenceEqual(new[]{"E01","E02","E03"}),"Pacing window completeness");
        var elapsed=timer.Elapsed.TotalSeconds;var cp=Rows(c,null,"PRAGMA wal_checkpoint(PASSIVE)",r=>new[]{r.GetInt32(0),r.GetInt32(1),r.GetInt32(2)});
        pacing.Add(new{speed,requested_samples_per_second=30*speed,actual_samples_per_second=samples/elapsed,virtual_seconds=60,wall_seconds=elapsed,actual_speed=60/elapsed,samples,latest=150,coalesced_intermediate=samples-150,worst_lag_seconds=worstLag,max_commit_ms=maxCommitMs,busy,wal_max_bytes=walMax,checkpoint=cp,scope="60-second diagnostic window; not sustained joint or UI acceptance"});
    }
    static void Suite(string root) {
        string reference="";string p=Fresh(root,"base");
        Case("S01","Frozen T1 order, manual boundaries, persisted 33rd same-tick hold and past guard",()=>{
            using var c=Open(p);long f=Fence(c);Through(c,f,"E06");ExpectSnapshot(c,"E06");Require(Next(c)?.Id=="E05","Safety before conflict");Checkpoint(c,f);
            Through(c,f,"E08");ExpectSnapshot(c,"E08");Require(Next(c)?.Id=="E09","Handover before depart");Checkpoint(c,f);
            Through(c,f,"E12");ExpectSnapshot(c,"E12");Finish(c,f);ExpectFinal(c);reference=Digest(c);
            var end=StateAt(c);Require(!ScheduleAllowed(end,new Event("PAST",0,20,16,"W1","R1",1,0)),"Past guard");
            string probe=Fresh(root,"cascade");using var pc=Open(probe);long pf=Fence(pc);
            using(var t=pc.BeginTransaction(deferred:false)){AssertFence(pc,t,pf);Exec(pc,t,"DELETE FROM pending");Store(pc,t,new State(NextSeq:34));
                for(int n=1;n<=33;n++)Insert(pc,t,new Event("CASCADE-"+n.ToString("D2",CultureInfo.InvariantCulture),0,20,n,"W1","R1",1,0));t.Commit();}
            for(int n=1;n<=32;n++)Require(Step(pc,pf,cascadeProbe:true)=="CASCADE-"+n.ToString("D2",CultureInfo.InvariantCulture),"Stable sequence");
            string held=Digest(pc);Rejected(()=>Step(pc,pf,cascadeProbe:true),"CASCADE_HOLD");
            Require(Next(pc)?.Id=="CASCADE-33"&&Digest(pc)==held&&Number(pc,null,"SELECT count(*) FROM fact")==0,"Persisted cascade hold");
            Rejected(()=>Step(pc,pf,cascadeProbe:true),"CASCADE_HOLD"); // same pending, no repeat mutation
        });
        Case("S02","Full T1 virtual-clock determinism; actual full 1x/10x/60x pace not executed in this slice",()=>{
            foreach(int speed in new[]{1,10,60,0}){string file=Fresh(root,"clock"+speed);using var c=Open(file);long f=Fence(c);var clock=new VirtualClock();
                clock.StepTo(0);Require(Step(c,f)=="E01","Step first");clock.Elapse(100);Require(clock.Tick==0&&StateAt(c).Tick==0,"Pause");
                if(speed==0)Finish(c,f);else{clock.Resume(speed);for(int n=0;clock.Tick<fixture.Horizon&&n<1001;n++){clock.Elapse(1);while(Next(c) is Event e&&e.Tick<=clock.Tick)Step(c,f);if(n==1){clock.Pause();int prior=clock.Tick;clock.Elapse(100);Require(clock.Tick==prior,"No catch-up");clock.Resume(speed);}}}
                ExpectFinal(c);Require(Digest(c)==reference,"Speed-independent digest");
            }
        });
        Case("S03","Actual child exit after debit before transfer commit",()=>{
            string file=Fresh(root,"before");long f;using(var c=Open(file)){f=Fence(c);Through(c,f,"E07");Checkpoint(c,f);}
            Child(file,f,"before-transfer",71);
            using var reopened=Open(file);f=Restart(reopened);Require(StateAt(reopened).V1==10&&StateAt(reopened).V2==0&&Next(reopened)?.Id=="E08","Rollback");Finish(reopened,f);ExpectFinal(reopened);Require(Digest(reopened)==reference,"Recovered digest");
        });
        Case("S04","Actual child exit after transfer commit",()=>{
            string file=Fresh(root,"after");long f;using(var c=Open(file)){f=Fence(c);Through(c,f,"E07");Checkpoint(c,f);}
            Child(file,f,"after-transfer",72);using var reopened=Open(file);f=Restart(reopened);ExpectSnapshot(reopened,"E08");Require(Next(reopened)?.Id=="E09","No replay");Finish(reopened,f);ExpectFinal(reopened);Require(Digest(reopened)==reference,"Recovered digest");
        });
        Case("S05","Actual child exit after delivery and after durable consumer stand-in send; no live transport",()=>{
            string file=Fresh(root,"delivery");long f;using(var c=Open(file)){f=Fence(c);Through(c,f,"E11");Checkpoint(c,f);}
            Child(file,f,"after-delivery",73);
            using(var c=Open(file)){f=Restart(c);ExpectSnapshot(c,"E12");Require(Replay(c,fixture.Events.Single(e=>e.Id=="E12"),"W1",f)=="ACCEPTED","Receipt replay");Require(Replay(c,fixture.Events.Single(e=>e.Id=="E10"),"W1",f)=="ACCEPTED","Toll replay");}
            Child(file,f,"after-send",74);using var reopened=Open(file);f=Restart(reopened);
            Require(Number(reopened,null,"SELECT count(*) FROM inbox WHERE id='E12'")==1&&Number(reopened,null,"SELECT acked FROM outbox WHERE id='E12'")==0,"Send gap");
            ReceiveOutbox(reopened,f,"E12");Require(Number(reopened,null,"SELECT count(*) FROM inbox WHERE id='E12'")==1&&Number(reopened,null,"SELECT acked FROM outbox WHERE id='E12'")==1,"Redelivery dedup");
            Finish(reopened,f);ExpectFinal(reopened);Require(Digest(reopened)==reference,"Recovered digest");
        });
        Case("S06","Stale fence, scoped idempotency and invalid allocation transactions in disposable DB",()=>{
            string file=Fresh(root,"negative");using var c=Open(file);long old=Fence(c);Through(c,old,"E06");long f=Fence(c);string before=Digest(c);
            Rejected(()=>Step(c,old),"STALE_FENCE");
            var e=fixture.Events.Single(x=>x.Id=="E01");Rejected(()=>Replay(c,e with{Tick=1},"W1",f),"KEY_CONFLICT");Rejected(()=>Replay(c,e,"W2",f),"SCOPE");Rejected(()=>Replay(c,e with{Schema=2},"W1",f),"SCOPE");
            Require(!RejectAllocation(c,f,13,12,false,true,"OVER_CAPACITY")&&!RejectAllocation(c,f,100,120,false,true,"INSUFFICIENT_STOCK")&&!RejectAllocation(c,f,1,12,true,true,"BLOCKED")&&!RejectAllocation(c,f,1,12,false,false,"RESOURCE_CONFLICT"),"Allocation rejection");
            Require(Number(c,null,"SELECT count(*) FROM audit WHERE reason IN('OVER_CAPACITY','INSUFFICIENT_STOCK','BLOCKED','RESOURCE_CONFLICT')")==4,"Negative audit");
            Require(Digest(c)==before,"Rejected commands changed canonical state");Finish(c,f);ExpectFinal(c);Require(Digest(c)==reference,"Negative digest");
        });
        Case("S07","Actual child exit after staged checkpoint; corrupt/version manifest rejection",()=>{
            string file=Fresh(root,"checkpoint");long f;string valid;
            using(var c=Open(file)){f=Fence(c);Through(c,f,"E06");valid=Checkpoint(c,f);Through(c,f,"E08");}
            Child(file,f,"staged",75);using var reopened=Open(file);f=Restart(reopened);
            Require(ReadCheckpoint(reopened)==valid&&Number(reopened,null,"SELECT count(*) FROM checkpoint WHERE slot='staged'")==1&&Next(reopened)?.Id=="E09","Prior valid retained");
            string payload=Scalar(reopened,null,"SELECT payload FROM checkpoint WHERE slot='valid'");Rejected(()=>ValidateManifest(payload+"x",valid),"RECOVERY_REQUIRED");
            string wrong=Json(Read<Snapshot>(payload) with{Config="wrong-version"});Rejected(()=>ValidateManifest(wrong,Hash(wrong)),"RECOVERY_REQUIRED");
            // Corrupt only independent disposable backup copies, never the authoritative base.
            foreach(var kind in new[]{"hash","version"}) {
                string bad=Path.Combine(root,"bad-"+kind+".db");using(var target=Open(bad,true)){Scalar(target,null,"PRAGMA journal_mode=WAL");reopened.BackupDatabase(target);}
                using var bc=Open(bad);long priorFence=Number(bc,null,"SELECT fence FROM meta");string priorDigest=Digest(bc);
                if(kind=="hash")Exec(bc,null,"UPDATE checkpoint SET hash='bad' WHERE slot='valid'");
                else Exec(bc,null,"UPDATE checkpoint SET payload=$p0,hash=$p1 WHERE slot='valid'",wrong,Hash(wrong));
                Rejected(()=>Restart(bc),"RECOVERY_REQUIRED");Require(Number(bc,null,"SELECT fence FROM meta")==priorFence&&Digest(bc)==priorDigest,"Corruption changed authoritative state");
            }
            Require(ReadCheckpoint(reopened)==valid,"Original manifest changed");Finish(reopened,f);ExpectFinal(reopened);Require(Digest(reopened)==reference,"Checkpoint digest");
        });
        Case("S08","SQLite backup and isolated restored child-process continuation",()=>{
            string file=Fresh(root,"backup-source"),backup=Path.Combine(root,"snapshot.db"),restored=Path.Combine(root,"restored.db"),before;
            using(var c=Open(file)){long f=Fence(c);Through(c,f,"E08");Checkpoint(c,f);before=Digest(c);
                using var target=Open(backup,true);Require(Scalar(target,null,"PRAGMA journal_mode=WAL").Equals("wal",StringComparison.OrdinalIgnoreCase),"Backup target WAL");c.BackupDatabase(target);}
            string backupHash=FileHash(backup);File.Copy(backup,restored,false);
            using(var c=Open(restored)){Require(Digest(c)==before&&Next(c)?.Id=="E09","Restore boundary");}
            Child(restored,0,"restart-finish",0);using var done=Open(restored);ExpectFinal(done);Require(Digest(done)==reference&&FileHash(backup)==backupHash,"Restore digest or backup changed");
        });
        Case("S09-PROTOCOL","Cursor snapshot/delta/duplicate/expiry/scope diagnostic only; S09 real transport held",()=>{
            string file=Fresh(root,"cursor");using var c=Open(file);long f=Fence(c);Through(c,f,"E11");long k=Number(c,null,"SELECT max(cursor) FROM fact");Through(c,f,"E13");
            Page page=CatchUp(c,"W1","W1",Epoch,k);Require(!page.SnapshotRequired&&page.Facts.Select(x=>x.Id).SequenceEqual(new[]{"E12","E13"}),"Catch-up gap");
            var seen=new HashSet<string>();int applied=0;foreach(var fact in page.Facts.Concat(page.Facts))if(seen.Add(fact.Id))applied++;Require(applied==2,"Duplicate projection");
            Require(CatchUp(c,"W1","W1",Epoch,k,k+1).SnapshotRequired&&CatchUp(c,"W1","W1","old",k).SnapshotRequired,"Resync");Rejected(()=>CatchUp(c,"W2","W1",Epoch,k),"SCOPE");
            Finish(c,f);ExpectFinal(c);Require(Digest(c)==reference,"Read-only stream");
        });
        results.Add(new{id="S09",status="HELD_NOT_RUN",scope="Exact SignalR client, authenticated real reconnect and snapshot/live race closure not authorised"});
        Case("S10-DIAGNOSTIC","Actual 60-virtual-second 150-asset pacing window with durable E01-E03; not sustained G17-04 or UI proof",()=>{foreach(int speed in new[]{1,10,60})Pace(root,speed);});
        results.Add(new{id="S10",status="HELD_NOT_RUN",scope="Representative sustained load, UI responsiveness and retention unresolved"});
        results.Add(new{id="S02-FULL",status="HELD_NOT_RUN",scope="Full real-time T1 modes exceed proposed narrow job budget"});
    }

    // D-138: reuse the exact frozen SIM-T1 durable tape. Transport never mutates business state.
    static string transportFile="";
    static long transportFence;
    public const string TransportEpoch=Epoch;
    public static void TransportSetup(string root,string fixture) {
        LoadFixture(fixture);Native();transportFile=Fresh(root,"transport");
        using var c=Open(transportFile);transportFence=Fence(c);Through(c,transportFence,"E11");
    }
    public static void TransportThrough(string id) {
        using var c=Open(transportFile);Through(c,transportFence,id);
    }
    public static string TransportPage(long after,long floor=0,string epoch=Epoch) {
        using var c=Open(transportFile);return Json(CatchUp(c,"W1","W1",epoch,after,floor));
    }
    public static (long Count,string Digest) TransportBaseline(string root) {
        string p=Fresh(root,"transport-independent-baseline");
        using var c=Open(p);long f=Fence(c);Finish(c,f);ExpectFinal(c);
        return (Number(c,null,"SELECT count(*) FROM fact"),Digest(c));
    }
    public static (long Count,string Digest) TransportFinal() {
        using var c=Open(transportFile);ExpectFinal(c);
        return (Number(c,null,"SELECT count(*) FROM fact"),Digest(c));
    }
    static void WaitUntil(Stopwatch clock,double target) {
        while(clock.Elapsed.TotalSeconds<target) {
            double left=target-clock.Elapsed.TotalSeconds;
            Thread.Sleep(Math.Max(1,Math.Min(250,(int)Math.Ceiling(left*1000))));
        }
    }
    static double P95(List<double> values) {
        Require(values.Count>0,"No measurements");var sorted=values.OrderBy(x=>x).ToArray();
        return sorted[(int)Math.Ceiling(sorted.Length*.95)-1];
    }
    const int LoadAssets=150,RecentBatches=12;
    const string LoadEpoch="SIM-LOAD-v1:W1:R1:1";
    sealed record LoadAsset(int Asset,int Seq,int Tick,int X,int Y);
    sealed record LoadFact(int Cursor,int Tick,int Delta,int A,int B);
    sealed record LoadSnapshot(string Epoch,int Seq,int Tick,int Cursor,int A,int B,LoadAsset[] Latest,LoadAsset[] Recent,LoadFact[] Facts,int[] Outbox);
    static void InitLoad(string file) {
        Require(!File.Exists(file),"Fresh load DB");using var c=Open(file,true);Require(Scalar(c,null,"PRAGMA journal_mode=WAL")=="wal","Load WAL");
        using var t=c.BeginTransaction(deferred:false);
        Exec(c,t,@"CREATE TABLE load_meta(id INTEGER PRIMARY KEY CHECK(id=1),epoch TEXT NOT NULL,seq INTEGER NOT NULL,tick INTEGER NOT NULL,cursor INTEGER NOT NULL,a INTEGER NOT NULL CHECK(a>=0),b INTEGER NOT NULL CHECK(b>=0),CHECK(a+b=100));
CREATE TABLE asset_ids(id INTEGER PRIMARY KEY CHECK(id BETWEEN 1 AND 150));
CREATE TABLE latest(asset INTEGER PRIMARY KEY REFERENCES asset_ids(id),seq INTEGER NOT NULL,tick INTEGER NOT NULL,x INTEGER NOT NULL,y INTEGER NOT NULL);
CREATE TABLE recent(asset INTEGER NOT NULL REFERENCES asset_ids(id),slot INTEGER NOT NULL CHECK(slot BETWEEN 0 AND 11),seq INTEGER NOT NULL,tick INTEGER NOT NULL,x INTEGER NOT NULL,y INTEGER NOT NULL,PRIMARY KEY(asset,slot));
CREATE TABLE load_fact(cursor INTEGER PRIMARY KEY,tick INTEGER UNIQUE NOT NULL,delta INTEGER NOT NULL,a INTEGER NOT NULL,b INTEGER NOT NULL,CHECK(a+b=100));
CREATE TABLE load_outbox(cursor INTEGER PRIMARY KEY REFERENCES load_fact(cursor));
INSERT INTO load_meta VALUES(1,'SIM-LOAD-v1:W1:R1:1',0,0,0,100,0);
WITH RECURSIVE ids(i) AS(SELECT 1 UNION ALL SELECT i+1 FROM ids WHERE i<150) INSERT INTO asset_ids SELECT i FROM ids;");
        t.Commit();
    }
    static void LoadBatch(SqliteConnection c,int seq,List<double>? telemetry,List<double>? business) {
        int tick=checked(seq*5);var sw=Stopwatch.StartNew();
        using(var t=c.BeginTransaction(deferred:false)){
            Require(Number(c,t,"SELECT seq FROM load_meta")==seq-1,"Missing/duplicate observation batch");
            Exec(c,t,@"INSERT INTO latest SELECT id,$p0,$p1,(id*37+$p1*3)%100000,(id*71+$p1*7)%100000 FROM asset_ids WHERE true
ON CONFLICT(asset) DO UPDATE SET seq=excluded.seq,tick=excluded.tick,x=excluded.x,y=excluded.y",seq,tick);
            Exec(c,t,@"INSERT INTO recent SELECT id,$p0%12,$p0,$p1,(id*37+$p1*3)%100000,(id*71+$p1*7)%100000 FROM asset_ids WHERE true
ON CONFLICT(asset,slot) DO UPDATE SET seq=excluded.seq,tick=excluded.tick,x=excluded.x,y=excluded.y",seq,tick);
            Require(Exec(c,t,"UPDATE load_meta SET seq=$p0,tick=$p1 WHERE id=1",seq,tick)==1,"Load clock");t.Commit();
        }
        telemetry?.Add(sw.Elapsed.TotalMilliseconds);
        if(seq%6!=0)return;
        sw.Restart();using(var t=c.BeginTransaction(deferred:false)){
            int cursor=seq/6;int delta=cursor%2==1?-1:1;
            Require(Number(c,t,"SELECT cursor FROM load_meta")==cursor-1,"Business cursor");
            Require(Exec(c,t,"UPDATE load_meta SET cursor=$p0,a=a+$p1,b=b-$p1 WHERE id=1",cursor,delta)==1,"Stock transfer");
            Exec(c,t,"INSERT INTO load_fact SELECT cursor,tick,$p0,a,b FROM load_meta",delta);
            Exec(c,t,"INSERT INTO load_outbox VALUES($p0)",cursor);t.Commit();
        }
        business?.Add(sw.Elapsed.TotalMilliseconds);
    }
    static LoadAsset AssetRow(SqliteDataReader r)=>new(r.GetInt32(0),r.GetInt32(1),r.GetInt32(2),r.GetInt32(3),r.GetInt32(4));
    static LoadSnapshot LoadCapture(SqliteConnection c) {
        using var t=c.BeginTransaction(deferred:true);
        var meta=Rows(c,t,"SELECT epoch,seq,tick,cursor,a,b FROM load_meta",r=>new{epoch=r.GetString(0),seq=r.GetInt32(1),tick=r.GetInt32(2),cursor=r.GetInt32(3),a=r.GetInt32(4),b=r.GetInt32(5)}).Single();
        var snap=new LoadSnapshot(meta.epoch,meta.seq,meta.tick,meta.cursor,meta.a,meta.b,
            Rows(c,t,"SELECT asset,seq,tick,x,y FROM latest ORDER BY asset",AssetRow),
            Rows(c,t,"SELECT asset,seq,tick,x,y FROM recent ORDER BY asset,seq",AssetRow),
            Rows(c,t,"SELECT cursor,tick,delta,a,b FROM load_fact ORDER BY cursor",r=>new LoadFact(r.GetInt32(0),r.GetInt32(1),r.GetInt32(2),r.GetInt32(3),r.GetInt32(4))),
            Rows(c,t,"SELECT cursor FROM load_outbox ORDER BY cursor",r=>r.GetInt32(0)));
        t.Commit();return snap;
    }
    static void LoadOracle(LoadSnapshot s,int seq) {
        int cursor=seq/6;Require(s.Epoch==LoadEpoch&&s.Seq==seq&&s.Tick==seq*5&&s.Cursor==cursor&&s.A==100-cursor%2&&s.B==cursor%2,"Load stock/cursor oracle");
        Require(s.Latest.Length==LoadAssets&&s.Recent.Length==LoadAssets*Math.Min(seq,RecentBatches)&&s.Facts.Length==cursor&&s.Outbox.Length==cursor,"Load count oracle");
        for(int i=0;i<LoadAssets;i++) {
            int asset=i+1;var row=s.Latest[i];
            Require(row==new LoadAsset(asset,seq,seq*5,(asset*37+seq*15)%100000,(asset*71+seq*35)%100000),"Latest position oracle");
            int retained=Math.Min(seq,RecentBatches);
            for(int k=0;k<retained;k++){
                int n=seq-retained+1+k;
                Require(s.Recent[i*retained+k]==new LoadAsset(asset,n,n*5,(asset*37+n*15)%100000,(asset*71+n*35)%100000),"Retention oracle");
            }
        }
        for(int n=1;n<=cursor;n++)Require(s.Facts[n-1]==new LoadFact(n,n*30,n%2==1?-1:1,100-n%2,n%2)&&s.Outbox[n-1]==n,"Lossless facts/ledger/outbox oracle");
    }
    static void LoadIntegrity(SqliteConnection c) {
        Require(Scalar(c,null,"PRAGMA integrity_check")=="ok"&&Rows(c,null,"PRAGMA foreign_key_check",r=>r.GetString(0)).Length==0&&Scalar(c,null,"PRAGMA journal_mode")=="wal","Load restore integrity");
    }

    // D-142 pilot: same SIM-LOAD-v1 schema, writes and independent oracle.
    // Short pilot durations are not sustained acceptance. No virtual-clock shortcut.
    public const string JointEpoch=LoadEpoch;
    static string jointRoot="",jointFile="",t1File="",jointBackup="",jointRestored="",jointBackupHash="";static int jointFinalSeq=0;
    static Task<object>? jointTask;
    static readonly object NoticeLock=new();
    static readonly Queue<int> Notices=new(64);
    static int noticeOverflow=0,noticeCount=0,publishedSeq=0,coalesced=0;
    static long t1Fence;
    static int t1Steps=0;
    static bool t1Reopened=false;
    static double actualSpeed=0,maxLag=0;static int maxBacklog=0;
    public static void JointInit(string root,string source) {
        LoadFixture(source);Native();jointRoot=root;jointFile=Path.Combine(root,"joint.db");InitLoad(jointFile);
        t1File=Fresh(root,"t1-joint");using var t=Open(t1File);t1Fence=Fence(t);
    }
    public static void JointStart() {
        lock(NoticeLock){Require(jointTask==null,"Start once");jointTask=Task.Run(()=>JointRun(60,300,1800));}
    }
    public static bool JointStarted=>jointTask!=null;
    public static bool JointFinished=>jointTask?.IsCompletedSuccessfully==true;
    public static bool JointFailed=>jointTask?.IsFaulted==true;
    public static string JointSnapshot(bool drain=false) {
        using var c=Open(jointFile);using var t=c.BeginTransaction(deferred:true);
        var m=Rows(c,t,"SELECT epoch,seq,tick,cursor,a,b FROM load_meta",r=>new{Epoch=r.GetString(0),Seq=r.GetInt32(1),Tick=r.GetInt32(2),Cursor=r.GetInt32(3),A=r.GetInt32(4),B=r.GetInt32(5)}).Single();
        var assets=Rows(c,t,"SELECT asset,seq,tick,x,y FROM latest ORDER BY asset",AssetRow);t.Commit();
        int notices,overflow,coalescedCount;
        lock(NoticeLock) {
            notices=Notices.Count;overflow=noticeOverflow;
            if(drain&&m.Seq>publishedSeq){
                coalesced+=Math.Max(0,m.Seq-publishedSeq-1)*LoadAssets;publishedSeq=m.Seq;
                while(Notices.Count>0&&Notices.Peek()<=m.Cursor)Notices.Dequeue();
            }
            coalescedCount=coalesced;
        }
        return Json(new{m.Epoch,m.Seq,m.Tick,m.Cursor,m.A,m.B,Latest=assets,Notices=notices,Overflow=overflow,Coalesced=coalescedCount,ActualSpeed=actualSpeed,LagMs=maxLag*1000,Backlog=maxBacklog,Started=JointStarted,Complete=JointFinished,Failed=JointFailed});
    }
    public static string JointFacts(int after,int through) {
        Require(after>=0&&through>=after&&through-after<=5000,"Fact range");
        using var c=Open(jointFile);using var t=c.BeginTransaction(deferred:true);
        Require(through<=Number(c,t,"SELECT cursor FROM load_meta"),"Watermark not durable");
        var facts=Rows(c,t,"SELECT cursor,tick,delta,a,b FROM load_fact WHERE cursor>$p0 AND cursor<=$p1 ORDER BY cursor LIMIT 64",r=>new LoadFact(r.GetInt32(0),r.GetInt32(1),r.GetInt32(2),r.GetInt32(3),r.GetInt32(4)),after,through);
        t.Commit();return Json(facts);
    }
    public static string JointT1Step() {
        // Explicit single-step correctness lane, separate store and timing from telemetry.
        using var c=Open(t1File);var next=Next(c);Require(next!=null,"T1 finished");
        string id=Step(c,t1Fence);t1Steps++;
        if(id=="E06")t1Reopened=true; // connection is disposed; next step reopens same committed store.
        return Json(new{Id=id,Steps=t1Steps,Next=Next(c)?.Id,Tick=StateAt(c).Tick,Digest=Digest(c)});
    }
    public static string JointT1State() {
        using var c=Open(t1File);return Json(new{Steps=t1Steps,Next=Next(c)?.Id,Tick=StateAt(c).Tick,Digest=Digest(c)});
    }
    public static object JointT1Verify() {
        using var c=Open(t1File);ExpectFinal(c);var actual=Digest(c);
        var baseline=TransportBaseline(jointRoot);
        Require(t1Steps==15&&t1Reopened&&actual==baseline.Digest&&baseline.Count==13,"T1 independent oracle");
        return new{steps=t1Steps,reopened_after_breakdown=t1Reopened,digest=actual,independent_digest=baseline.Digest,facts=baseline.Count};
    }
    public static async Task<object> JointResult() {
        Require(jointTask!=null,"No workload");return await jointTask!;
    }
    static object JointRun(int speed,int warmWall,int measureWall) {
        Require(speed==60&&warmWall==300&&measureWall==1800,"Sustained 60x literal envelope");
        int warm=warmWall*speed/5,measure=measureWall*speed/5,total=warm+measure;
        var tele=new List<double>(measure);var business=new List<double>(measure/6+1);var reads=new List<double>(100);
        using var c=Open(jointFile);using var stop=new CancellationTokenSource();
        var reader=Task.Run(()=>{
            using var read=Open(jointFile);
            while(!stop.IsCancellationRequested){
                var timer=Stopwatch.StartNew();using(var t=read.BeginTransaction(deferred:true)){
                    long seq=Number(read,t,"SELECT seq FROM load_meta"),cursor=Number(read,t,"SELECT cursor FROM load_meta");
                    long count=Number(read,t,"SELECT count(*) FROM latest");
                    Require((seq==0&&count==0)||(seq>0&&count==LoadAssets),"Concurrent snapshot count");
                    Require(cursor<=seq/6&&cursor>=Math.Max(0,seq/6-1),"Concurrent cursor");
                    t.Commit();
                }
                reads.Add(timer.Elapsed.TotalMilliseconds);Require(reads.Count<=2400,"Read sample cap");
                if(stop.Token.WaitHandle.WaitOne(1000))break;
            }
        });
        var clock=Stopwatch.StartNew();double warmAt=0,measuredAt=0,maxBatchMs=0;long walMax=0,checkpointBusy=0;
        var checkpoints=new List<int[]>();
        try{
            for(int n=1;n<=total;n++){
                double target=n<=warm?(double)n*5/speed:warmAt+(double)(n-warm)*5/speed;
                WaitUntil(clock,target);double lag=Math.Max(0,clock.Elapsed.TotalSeconds-target);
                int backlog=Math.Max(0,(int)Math.Floor(lag*speed/5));Require(lag<=10&&backlog<=120,"Joint backlog hold");
                var timer=Stopwatch.StartNew();LoadBatch(c,n,n>warm?tele:null,n>warm?business:null);
                lock(NoticeLock){
                    if(n%6==0){noticeCount++;if(Notices.Count<64)Notices.Enqueue(n/6);else noticeOverflow++;}
                    Require(Notices.Count<=64,"Notice bound");
                }
                if(n>warm){
                    maxLag=Math.Max(maxLag,lag);maxBacklog=Math.Max(maxBacklog,backlog);maxBatchMs=Math.Max(maxBatchMs,timer.Elapsed.TotalMilliseconds);
                    actualSpeed=(n-warm)*5/Math.Max(.001,clock.Elapsed.TotalSeconds-warmAt);
                }
                if(n==warm){WaitUntil(clock,warmWall);warmAt=clock.Elapsed.TotalSeconds;}
                if(n%(5*speed/5)==0){
                    walMax=Math.Max(walMax,File.Exists(jointFile+"-wal")?new FileInfo(jointFile+"-wal").Length:0);
                    var cp=Rows(c,null,"PRAGMA wal_checkpoint(PASSIVE)",r=>new[]{r.GetInt32(0),r.GetInt32(1),r.GetInt32(2)}).Single();
                    Require(checkpoints.Count<421,"Checkpoint sample cap");checkpoints.Add(cp);checkpointBusy+=cp[0];
                }
                if(reader.IsFaulted)reader.GetAwaiter().GetResult();
            }
            WaitUntil(clock,warmAt+measureWall);measuredAt=clock.Elapsed.TotalSeconds-warmAt;
        }finally{stop.Cancel();Require(reader.Wait(10000),"Reader shutdown deadline");}
        Require(warmAt>=warmWall&&measuredAt>=measureWall&&tele.Count==measure&&business.Count==measure/6&&reads.Count>0,"Minimum durations and sample counts");
        LoadIntegrity(c);var snap=LoadCapture(c);LoadOracle(snap,total);string digest=Hash(Json(snap));
        string backup=Path.Combine(jointRoot,"joint-backup.db"),restored=Path.Combine(jointRoot,"joint-restored.db");
        using(var target=Open(backup,true)){Require(Scalar(target,null,"PRAGMA journal_mode=WAL")=="wal","Backup WAL");c.BackupDatabase(target);}
        string backupHash=FileHash(backup);File.Copy(backup,restored,false);
        using var reopened=Open(restored);LoadIntegrity(reopened);var recovered=LoadCapture(reopened);LoadOracle(recovered,total);
        Require(Hash(Json(recovered))==digest,"Backup digest");
        jointBackup=backup;jointRestored=restored;jointBackupHash=backupHash;jointFinalSeq=total;
        using var proc=Process.GetCurrentProcess();
        return new{speed,warm_wall_seconds=warmAt,measured_wall_seconds=measuredAt,warm_batches=warm,measured_batches=measure,measured_samples=(long)measure*LoadAssets,requested_rate=30*speed,actual_rate=(long)measure*LoadAssets/measuredAt,actual_speed=measure*5/measuredAt,max_lag_ms=maxLag*1000,max_due_batches=maxBacklog,max_batch_ms=maxBatchMs,
        telemetry_p95_ms=P95(tele),business_p95_ms=P95(business),reader_p95_ms=P95(reads),reader_samples=reads.Count,business_groups=business.Count,wal_sampled_max_bytes=walMax,checkpoint_busy=checkpointBusy,checkpoint_samples=checkpoints,busy_locked_exceptions=0,retained_rows=snap.Recent.Length,latest_rows=snap.Latest.Length,lifetime_samples=(long)total*LoadAssets,expired_samples=(long)total*LoadAssets-snap.Recent.Length,cursor=snap.Cursor,seq=snap.Seq,stock_a=snap.A,stock_b=snap.B,digest,restored_digest=Hash(Json(recovered)),backup_sha256=backupHash,notice_count=noticeCount,server_notice_overflow=noticeOverflow,server_peak_working_set=proc.PeakWorkingSet64,server_private_bytes=proc.PrivateMemorySize64,server_cpu_ms=proc.TotalProcessorTime.TotalMilliseconds,scope="Sustained 60x integrated lane; independent review required"};
    }

    public static object JointContinuation(){
        // Called only after browser verified final measured state and publisher stopped.
        Require(JointFinished&&jointFinalSeq>0,"Continuation precondition");
        using var c=Open(jointFile);using var reopened=Open(jointRestored);
        var original=LoadCapture(c);var restored=LoadCapture(reopened);
        LoadOracle(original,jointFinalSeq);LoadOracle(restored,jointFinalSeq);
        Require(Hash(Json(original))==Hash(Json(restored)),"Pre-continuation equality");
        for(int n=jointFinalSeq+1;n<=jointFinalSeq+6;n++){LoadBatch(c,n,null,null);LoadBatch(reopened,n,null,null);}
        var a=LoadCapture(c);var b=LoadCapture(reopened);
        LoadOracle(a,jointFinalSeq+6);LoadOracle(b,jointFinalSeq+6);
        string d=Hash(Json(a));Require(d==Hash(Json(b))&&FileHash(jointBackup)==jointBackupHash,"Original/restored continuation and untouched backup");
        return new{original_digest=d,restored_digest=Hash(Json(b)),seq=a.Seq,cursor=a.Cursor,backup_sha256=jointBackupHash};
    }
    public static int HistoricalMainDisabled(string[] args) {
        var timer=Stopwatch.StartNew();string status="FAIL";string? error=null;
        try {
            if(args.Length>0&&args[0]=="--child"){ChildEntry(args);return 0;}
            Require(args.Length==2,"Arguments");
            Require(Environment.GetEnvironmentVariable("LAP_P013_RUNTIME")=="SEPARATELY_APPROVED_SLICE","Runtime activation required");
            string root=Path.GetFullPath(args[0]);Require(Directory.Exists(root)&&!Directory.EnumerateFileSystemEntries(root).Any(),"Fresh owned directory");
            LoadFixture(args[1]);Native();Suite(root);status="PARTIAL_REVIEW_REQUIRED";
        }catch(Exception ex){error=ex.GetType().Name;}
        using var proc=Process.GetCurrentProcess();Console.WriteLine(Json(new{status,error,fixture_sha256=fixtureHash,native_version=nativeHash==NativeHash?"3.54.1":"UNVERIFIED",loaded_native_sha256=nativeHash,framework=RuntimeInformation.FrameworkDescription,elapsed_ms=timer.Elapsed.TotalMilliseconds,peak_working_set_bytes=proc.PeakWorkingSet64,cases=results,pacing,scope="Disposable synthetic slice only; no full P0.13 or G17-04/08 acceptance"}));
        return status=="PARTIAL_REVIEW_REQUIRED"?0:1;
    }
}
