// D-187 isolated P0.19 candidate. No execution authority.
using Microsoft.Data.Sqlite;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

internal sealed record EventSpec(string id, int tick, int quantity, int stock_after);
internal sealed record Scenario(string fixture_id, bool fictional, string workspace, string denied_workspace, int initial_stock, int initial_cursor, EventSpec[] events);
internal sealed record State(int cursor,int stock,int receipts,int ledger,int outbox,int audit,int tick,string digest);
internal sealed partial class RecoveryStore(string connection, Scenario fixture, string fixtureHash)
{
    SqliteConnection Open()
    {
        var c=new SqliteConnection(connection); c.Open();
        try {
            using var check=c.CreateCommand();
            check.CommandText="PRAGMA foreign_keys=ON; PRAGMA synchronous=FULL; PRAGMA busy_timeout=5000;";
            check.ExecuteNonQuery();
            if(Scalar(c,null,"SELECT sqlite_version()")!="3.54.1" ||
               Scalar(c,null,"SELECT sqlite_source_id()")!="2026-10-16 14:45:20 555e07ef33f69a0957d24d8e555b702464a131d6f1607f4c3c1e4551e8e6ca76")
                throw new InvalidOperationException("NATIVE_IDENTITY");
            if(Scalar(c,null,"PRAGMA foreign_keys")!="1" || Scalar(c,null,"PRAGMA synchronous")!="2")
                throw new InvalidOperationException("DURABILITY");
            return c;
        } catch { c.Dispose(); throw; }
    }
    static SqliteCommand Command(SqliteConnection c,SqliteTransaction? t,string sql,params object[] values)
    {
        var cmd=c.CreateCommand();cmd.Transaction=t;cmd.CommandText=sql;
        for(int i=0;i<values.Length;i++)cmd.Parameters.AddWithValue("$p"+i,values[i]);
        return cmd;
    }
    static string Scalar(SqliteConnection c,SqliteTransaction? t,string sql,params object[] args)
    { using var cmd=Command(c,t,sql,args);return Convert.ToString(cmd.ExecuteScalar(),System.Globalization.CultureInfo.InvariantCulture)??""; }
    static int Num(SqliteConnection c,SqliteTransaction? t,string sql,params object[] args)
        => int.Parse(Scalar(c,t,sql,args),System.Globalization.CultureInfo.InvariantCulture);
    static int Exec(SqliteConnection c,SqliteTransaction? t,string sql,params object[] args)
    {using var cmd=Command(c,t,sql,args);return cmd.ExecuteNonQuery();}
    static string Hash(string s)=>Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(s))).ToLowerInvariant();
    static void Need(bool ok,string code){if(!ok)throw new InvalidOperationException(code);}
    public void Initialise(bool fresh)
    {
        using var c=Open();
        if(fresh) {
            Need(Scalar(c,null,"PRAGMA journal_mode=WAL").Equals("wal",StringComparison.OrdinalIgnoreCase),"WAL");
            using var t=c.BeginTransaction(deferred:false);
            Exec(c,t,@"CREATE TABLE p_meta(id INTEGER PRIMARY KEY CHECK(id=1),fixture TEXT NOT NULL,workspace TEXT NOT NULL,cursor INTEGER NOT NULL,tick INTEGER NOT NULL,stock INTEGER NOT NULL CHECK(stock>=0));
CREATE TABLE p_pending(seq INTEGER PRIMARY KEY,event_id TEXT UNIQUE NOT NULL,tick INTEGER NOT NULL,quantity INTEGER NOT NULL CHECK(quantity>0));
CREATE TABLE p_receipt(event_id TEXT PRIMARY KEY,payload_hash TEXT NOT NULL,seq INTEGER UNIQUE NOT NULL);
CREATE TABLE p_ledger(seq INTEGER PRIMARY KEY,event_id TEXT UNIQUE NOT NULL REFERENCES p_receipt(event_id),delta INTEGER NOT NULL,actor TEXT NOT NULL);
CREATE TABLE p_outbox(seq INTEGER PRIMARY KEY REFERENCES p_ledger(seq),event_id TEXT UNIQUE NOT NULL);
CREATE TABLE p_checkpoint(id INTEGER PRIMARY KEY CHECK(id=1),cursor INTEGER NOT NULL,digest TEXT NOT NULL);
CREATE TABLE p_audit(seq INTEGER PRIMARY KEY REFERENCES p_ledger(seq),event_id TEXT UNIQUE NOT NULL,actor TEXT NOT NULL,kind TEXT NOT NULL);");
            Exec(c,t,"INSERT INTO p_meta VALUES(1,$p0,$p1,0,0,$p2)",fixtureHash,fixture.workspace,fixture.initial_stock);
            for(int i=0;i<fixture.events.Length;i++) {
                var e=fixture.events[i];
                Exec(c,t,"INSERT INTO p_pending VALUES($p0,$p1,$p2,$p3)",i+1,e.id,e.tick,e.quantity);
            }
            var st=Read(c,t);Exec(c,t,"INSERT INTO p_checkpoint VALUES(1,$p0,$p1)",st.cursor,st.digest);
            ApplySchemaV1(c,t);CreateDirectory(c,t);CreateFleet(c,t);CreateCustomers(c,t);t.Commit();
        }
        Need(Scalar(c,null,"PRAGMA journal_mode").Equals("wal",StringComparison.OrdinalIgnoreCase),"WAL_RESUME");
        Verify(c);
    }
    // Application-owned schema version. Identity creation remains the reviewed EF baseline;
    // an Identity schema migration is a separate future change, not implied by this version.
    internal const int CurrentSchemaVersion=1;
    static void ApplySchemaV1(SqliteConnection c,SqliteTransaction t)
    {
        Need(Num(c,t,"PRAGMA user_version")==0,"SCHEMA_VERSION");
        Exec(c,t,"CREATE INDEX p_audit_actor_seq ON p_audit(actor,seq)");
        Exec(c,t,"CREATE TABLE p_schema_history(version INTEGER PRIMARY KEY CHECK(version=1), migration TEXT NOT NULL CHECK(migration='recovery-v1'))");
        Exec(c,t,"INSERT INTO p_schema_history VALUES(1,'recovery-v1')");
        Exec(c,t,"PRAGMA user_version=1");
        RequireSchemaV1(c,t);
    }
    static void RequireSchemaV1(SqliteConnection c,SqliteTransaction? t=null)
    {
        Need(Num(c,t,"PRAGMA user_version")==CurrentSchemaVersion,"SCHEMA_VERSION");
        Need(Num(c,t,"SELECT count(*) FROM p_schema_history WHERE version=1 AND migration='recovery-v1'")==1&&
             Num(c,t,"SELECT count(*) FROM p_schema_history")==1,"SCHEMA_HISTORY");
        Need(Scalar(c,t,"SELECT group_concat(name,',') FROM (SELECT name FROM pragma_index_info('p_audit_actor_seq') ORDER BY seqno)")=="actor,seq","SCHEMA_INDEX");
    }
    // Explicit offline migration for a known legacy fixture, never automatic on host startup.
    // Callers must own the stopped, isolated database and its fresh backup destination.
    internal State LegacySnapshot()
    {
        using var c=Open();
        Need(Num(c,null,"PRAGMA user_version")==0,"LEGACY_VERSION");
        Verify(c,false);
        using var t=c.BeginTransaction(deferred:true);
        var state=Read(c,t);t.Commit();return state;
    }
    internal State MigrateLegacyToV1(string backupDestination)
    {
        var before=LegacySnapshot();
        using var c=Open();
        var sourcePath=Path.GetFullPath(new SqliteConnectionStringBuilder(connection).DataSource);
        var backupPath=Path.GetFullPath(backupDestination);
        Need(!string.Equals(sourcePath,backupPath,StringComparison.OrdinalIgnoreCase),"BACKUP_SOURCE");
        using(var reservation=new FileStream(backupPath,FileMode.CreateNew,FileAccess.Write,FileShare.None)){}
        var copy=new SqliteConnectionStringBuilder(connection){DataSource=backupPath,Mode=SqliteOpenMode.ReadWrite}.ToString();
        using(var dst=new SqliteConnection(copy)){dst.Open();c.BackupDatabase(dst);}
        var legacyBackup=new RecoveryStore(copy,fixture,fixtureHash);
        Need(legacyBackup.LegacySnapshot()==before,"MIGRATION_BACKUP_PARITY");
        using(var t=c.BeginTransaction(deferred:false)){
            Need(Num(c,t,"PRAGMA user_version")==0&&Read(c,t)==before,"MIGRATION_SOURCE_CHANGED");
            ApplySchemaV1(c,t);
            Need(Read(c,t)==before,"MIGRATION_STATE_CHANGED");
            t.Commit();
        }
        var after=Snapshot();
        Need(after==before,"MIGRATION_PARITY");
        return after;
    }
    void Verify(SqliteConnection c,bool requireSchema=true) {
        if(requireSchema)RequireSchemaV1(c);
        Need(Scalar(c,null,"PRAGMA integrity_check")=="ok","INTEGRITY");
        using(var cmd=Command(c,null,"PRAGMA foreign_key_check"))
        using(var reader=cmd.ExecuteReader())Need(!reader.Read(),"FOREIGN_KEY");
        using var t=c.BeginTransaction(deferred:true);
        VerifyDirectory(c,t);
        VerifyFleet(c,t);
        VerifyCustomers(c,t);
        Need(Scalar(c,t,"SELECT fixture FROM p_meta WHERE id=1")==fixtureHash,"FIXTURE");
        Need(Scalar(c,t,"SELECT workspace FROM p_meta WHERE id=1")==fixture.workspace,"WORKSPACE");
        var st=Read(c,t);
        Need(st.cursor>=0&&st.cursor<=fixture.events.Length&&st.receipts==st.cursor&&st.ledger==st.cursor&&st.outbox==st.cursor,"COUNTS");
        Need(st.audit==st.cursor,"AUDIT_COUNT");
        Need(Num(c,t,"SELECT count(*) FROM AspNetUsers WHERE UserName='fictional-writer' AND PasswordHash IS NOT NULL")==1,"IDENTITY_USER");
        Need(Num(c,t,"SELECT count(*) FROM AspNetUserRoles ur JOIN AspNetUsers u ON ur.UserId=u.Id JOIN AspNetRoles r ON ur.RoleId=r.Id WHERE u.UserName='fictional-writer' AND r.Name='writer'")==1,"IDENTITY_ROLE");
        Need(Num(c,t,"SELECT count(*) FROM p_pending")==fixture.events.Length-st.cursor,"PENDING");
        Need(st.stock==(st.cursor==0?fixture.initial_stock:fixture.events[st.cursor-1].stock_after),"STOCK");
        Need(st.tick==(st.cursor==0?0:fixture.events[st.cursor-1].tick),"TICK");
        Need(Num(c,t,"SELECT cursor FROM p_checkpoint WHERE id=1")==st.cursor&&Scalar(c,t,"SELECT digest FROM p_checkpoint WHERE id=1")==st.digest,"CHECKPOINT");
        for(int i=0;i<fixture.events.Length;i++) {
            var e=fixture.events[i];int seq=i+1;
            if(seq<=st.cursor) {
                Need(Scalar(c,t,"SELECT event_id FROM p_receipt WHERE seq=$p0",seq)==e.id,"RECEIPT_ID");
                Need(Scalar(c,t,"SELECT payload_hash FROM p_receipt WHERE seq=$p0",seq)==PayloadHash(e),"RECEIPT_PAYLOAD");
                Need(Num(c,t,"SELECT delta FROM p_ledger WHERE seq=$p0",seq)==-e.quantity,"LEDGER");
                Need(Scalar(c,t,"SELECT event_id FROM p_outbox WHERE seq=$p0",seq)==e.id,"OUTBOX");
                Need(Scalar(c,t,"SELECT event_id FROM p_audit WHERE seq=$p0",seq)==e.id&&Scalar(c,t,"SELECT actor FROM p_audit WHERE seq=$p0",seq)==Scalar(c,t,"SELECT actor FROM p_ledger WHERE seq=$p0",seq)&&Scalar(c,t,"SELECT kind FROM p_audit WHERE seq=$p0",seq)=="dispatch","AUDIT");
            } else {
                Need(Scalar(c,t,"SELECT event_id FROM p_pending WHERE seq=$p0",seq)==e.id&&Num(c,t,"SELECT quantity FROM p_pending WHERE seq=$p0",seq)==e.quantity&&Num(c,t,"SELECT tick FROM p_pending WHERE seq=$p0",seq)==e.tick,"PENDING_EVENT");
            }
        }
        t.Commit();
    }
    string PayloadHash(EventSpec e)=>Hash(fixture.workspace+"|"+e.id+"|"+e.tick+"|"+e.quantity);
    State Read(SqliteConnection c,SqliteTransaction t)
    {
        var cursor=Num(c,t,"SELECT cursor FROM p_meta");
        var stock=Num(c,t,"SELECT stock FROM p_meta");
        var tick=Num(c,t,"SELECT tick FROM p_meta");
        var receipts=Num(c,t,"SELECT count(*) FROM p_receipt");
        var ledger=Num(c,t,"SELECT count(*) FROM p_ledger");
        var outbox=Num(c,t,"SELECT count(*) FROM p_outbox");
        var audit=Num(c,t,"SELECT count(*) FROM p_audit");
        var ordered=new List<string>();
        foreach(var sql in new[]{
            "SELECT seq||'|'||event_id||'|'||payload_hash FROM p_receipt ORDER BY seq",
            "SELECT seq||'|'||event_id||'|'||delta||'|'||actor FROM p_ledger ORDER BY seq",
            "SELECT seq||'|'||event_id FROM p_outbox ORDER BY seq",
            "SELECT seq||'|'||event_id||'|'||actor||'|'||kind FROM p_audit ORDER BY seq",
            "SELECT seq||'|'||event_id||'|'||tick||'|'||quantity FROM p_pending ORDER BY seq"})
        {
            using var cmd=Command(c,t,sql);using var r=cmd.ExecuteReader();while(r.Read())ordered.Add(r.GetString(0));
            ordered.Add("#");
        }
        var digest=Hash(JsonSerializer.Serialize(new {fixtureHash,cursor,stock,tick,receipts,ledger,outbox,audit,ordered}));
        return new State(cursor,stock,receipts,ledger,outbox,audit,tick,digest);
    }
    public State Snapshot(){using var c=Open();Verify(c);using var t=c.BeginTransaction(deferred:true);var st=Read(c,t);t.Commit();return st;}
    public (string outcome,State state) Step(string eventId,int quantity,string actor)
    {
        using var c=Open();using var t=c.BeginTransaction(deferred:false);
        RequireSchemaV1(c,t);
        var e=fixture.events.SingleOrDefault(x=>x.id==eventId);
        if(e is null||quantity!=e.quantity)return ("conflict",Read(c,t));
        var old=Scalar(c,t,"SELECT payload_hash FROM p_receipt WHERE event_id=$p0",eventId);
        if(old!="")return (old==PayloadHash(e)?"duplicate":"conflict",Read(c,t));
        var before=Read(c,t);int seq=before.cursor+1;
        if(seq>fixture.events.Length||fixture.events[seq-1].id!=e.id||before.stock<quantity||Num(c,t,"SELECT count(*) FROM p_pending WHERE seq=$p0 AND event_id=$p1",seq,e.id)!=1)
            return ("conflict",before);
        Exec(c,t,"INSERT INTO p_receipt VALUES($p0,$p1,$p2)",e.id,PayloadHash(e),seq);
        Exec(c,t,"INSERT INTO p_ledger VALUES($p0,$p1,$p2,$p3)",seq,e.id,-quantity,actor);
        Exec(c,t,"INSERT INTO p_outbox VALUES($p0,$p1)",seq,e.id);
        Exec(c,t,"INSERT INTO p_audit VALUES($p0,$p1,$p2,'dispatch')",seq,e.id,actor);
        Exec(c,t,"DELETE FROM p_pending WHERE seq=$p0",seq);
        Exec(c,t,"UPDATE p_meta SET cursor=$p0,tick=$p1,stock=stock-$p2 WHERE id=1",seq,e.tick,quantity);
        var after=Read(c,t);
        Need(after.stock==e.stock_after,"EXPECTED_STOCK");
        Exec(c,t,"UPDATE p_checkpoint SET cursor=$p0,digest=$p1 WHERE id=1",after.cursor,after.digest);
        t.Commit();return ("committed",after);
    }
    public State BackupTo(string destination)
    {
        Need(!File.Exists(destination),"BACKUP_EXISTS");
        using var src=Open();Verify(src);
        var copy=new SqliteConnectionStringBuilder(connection){DataSource=destination,Mode=SqliteOpenMode.ReadWriteCreate}.ToString();
        using(var dst=new SqliteConnection(copy)){dst.Open();src.BackupDatabase(dst);}
        var restored=new RecoveryStore(copy,fixture,fixtureHash);
        using(var dst=restored.Open())restored.Verify(dst);
        var a=Snapshot();var b=restored.Snapshot();Need(a==b,"BACKUP_DIGEST");return b;
    }
}
