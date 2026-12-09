// D259 isolated transaction proof. No RecoveryStore schema, live data, endpoint or publication path.
using Microsoft.Data.Sqlite;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

internal static partial class CiSynthetic
{
    static void RoadPlanDisposableTransactionChecks(string scratch)
    {
        var file=Path.Combine(scratch,"d259-isolated-bookings.db");
        Need(!File.Exists(file),"D259_DISPOSABLE_EXISTS");
        var connection=new SqliteConnectionStringBuilder{DataSource=file,Mode=SqliteOpenMode.ReadWriteCreate,Pooling=false,ForeignKeys=true}.ToString();
        static string Hash(string x)=>Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(x))).ToLowerInvariant();
        static string Stock(long remaining,long revision)=>Hash(FormattableString.Invariant($"FIC-STOCK:{remaining}:{revision}"));
        static string Cargo(int cases)=>Hash(FormattableString.Invariant($"FIC-ORDER:{cases}"));
        static SqliteCommand Cmd(SqliteConnection c,SqliteTransaction? t,string sql,params object?[] args)
        {
            var cmd=c.CreateCommand();cmd.Transaction=t;cmd.CommandText=sql;
            for(var i=0;i<args.Length;i++)cmd.Parameters.AddWithValue("$p"+i,args[i]??DBNull.Value);
            return cmd;
        }
        static long Num(SqliteConnection c,SqliteTransaction? t,string sql,params object?[] args)
        {using var cmd=Cmd(c,t,sql,args);return Convert.ToInt64(cmd.ExecuteScalar());}
        static void Exec(SqliteConnection c,SqliteTransaction? t,string sql,params object?[] args)
        {using var cmd=Cmd(c,t,sql,args);cmd.ExecuteNonQuery();}
        var key=new RoadIntent("REF-T","FIC-RIGID-16-V1","GRAPH-1","duration",false,["A","B","A"],["OUT","THROUGH","RETURN"]);
        var a=new DirectedPoint(28,-26);var b=new DirectedPoint(28.01,-26);var corner=new DirectedPoint(28.01,-26.01);
        var tour=RoadTourPreparation.Create(new(key,new string('a',64),1000,
            [new(1000500,605,[a,b],[0,1000500]),new(1500500,805,[b,corner,a],[0,500500,1500500])],"Synthetic reference only"))
            ??throw new InvalidOperationException("D259_DISPOSABLE_TOUR");
        RoadPlanInput Plan(string id,long start,long end,long remaining,long revision,int cases)
            =>new(id,1,null,"VEH-01","D-1",1,start,end,Stock(remaining,revision),Cargo(cases),30,2000,190);
        // One transaction and resource/stock ledger for BOTH synthetic modes. The
        // production allocator is unchanged; this is a candidate seam, not a second operational allocator.
        string Submit(SqliteConnection c,string id,RoadBooking booking,int cases,long revision,RoadPlanInput? road=null,
            RoadIntent? intent=null,bool abort=false)
        {
            if(cases<=0||booking.Mode is not ("Road" or "Scenario")||booking.OpenShipment||
                (booking.Mode=="Road")!=(road is not null&&intent is not null)||
                (booking.Mode=="Scenario"&&(road is not null||intent is not null)))return "invalid";
            var fingerprint=Hash(JsonSerializer.Serialize(new{id,booking,cases,revision,road,intent,tour=road is null?null:tour.Fingerprint}));
            using var t=c.BeginTransaction(deferred:false);
            using(var cmd=Cmd(c,t,"SELECT fingerprint FROM booking WHERE id=$p0",id)){
                if(cmd.ExecuteScalar() is string prior)return prior==fingerprint?"replay":"conflict";
            }
            var currentRevision=Num(c,t,"SELECT revision FROM stock WHERE id=1");
            var remaining=Num(c,t,"SELECT remaining FROM stock WHERE id=1");
            if(currentRevision!=revision||remaining<cases)return "stock";
            var bookings=new List<RoadBooking>();
            using(var cmd=Cmd(c,t,"SELECT mode,vehicle,driver,trailer,start_ms,end_ms,open_shipment FROM booking"))
            using(var reader=cmd.ExecuteReader()){
                while(reader.Read())bookings.Add(new(reader.GetString(0),reader.GetString(1),reader.GetString(2),reader.IsDBNull(3)?null:reader.GetString(3),reader.GetInt64(4),reader.GetInt64(5),reader.GetInt64(6)!=0));
            }
            if(!RoadTourPreparation.NoConflict(booking,bookings.ToArray()))return "resource";
            RoadPlanPreview? preview=null;
            if(road is not null){
                // Fictional fixture authoritative configuration, not production fleet/permission evidence.
                var profile=RoadCatalogue.ResolveSolo("W1",booking.Vehicle,"Truck",16000,true,"Available",booking.Trailer,intent!.Hazmat);
                if(profile is null||road.Id!=id||road.Vehicle!=booking.Vehicle||road.Driver!=booking.Driver||
                   road.StartMs!=booking.StartMs||road.EndMs!=booking.EndMs||road.AssignmentVersion!=1||
                   road.StockDigest!=Stock(remaining,currentRevision)||road.CargoDigest!=Cargo(cases))return "binding";
                preview=tour.Bind(intent!,road,profile,bookings.ToArray(),2000,1000);
                if(preview is null)return "binding";
            }
            Exec(c,t,"INSERT INTO booking VALUES($p0,$p1,$p2,$p3,$p4,$p5,$p6,0,$p7,$p8,$p9,$p10,$p11)",
                id,booking.Mode,booking.Vehicle,booking.Driver,booking.Trailer,booking.StartMs,booking.EndMs,cases,fingerprint,
                preview?.Fingerprint,preview?.Cost.Millimetres,preview?.Cost.DurationTenths);
            if(abort)return "aborted"; // disposal rolls back before any commit
            Exec(c,t,"UPDATE stock SET remaining=remaining-$p0,revision=revision+1 WHERE id=1",cases);
            t.Commit();return "committed";
        }
        using(var c=new SqliteConnection(connection)){
            c.Open();
            Exec(c,null,@"CREATE TABLE stock(id INTEGER PRIMARY KEY CHECK(id=1),remaining INTEGER NOT NULL CHECK(remaining>=0),revision INTEGER NOT NULL CHECK(revision>=1));
INSERT INTO stock VALUES(1,20,1);
CREATE TABLE booking(id TEXT PRIMARY KEY,mode TEXT NOT NULL CHECK(mode IN ('Scenario','Road')),vehicle TEXT NOT NULL,driver TEXT NOT NULL,trailer TEXT,
 start_ms INTEGER NOT NULL,end_ms INTEGER NOT NULL CHECK(end_ms>start_ms),open_shipment INTEGER NOT NULL CHECK(open_shipment IN (0,1)),
 cases INTEGER NOT NULL CHECK(cases>0),fingerprint TEXT NOT NULL,plan_digest TEXT,mm INTEGER,tenths INTEGER,
 CHECK((mode='Road' AND plan_digest IS NOT NULL AND mm>0 AND tenths>0) OR (mode='Scenario' AND plan_digest IS NULL AND mm IS NULL AND tenths IS NULL)));");
            var scenario=new RoadBooking("Scenario","VEH-01","D-1",null,0,60000,false);
            Need(Submit(c,"S-1",scenario,2,1)=="committed"&&Submit(c,"S-1",scenario,2,1)=="replay"&&Submit(c,"S-1",scenario,3,1)=="conflict","D259_TX_REPLAY");
            var overlap=new RoadBooking("Road","VEH-01","D-1",null,59000,239000,false);
            Need(Submit(c,"P-0",overlap,3,2,Plan("P-0",59000,239000,18,2,3),key)=="resource","D259_TX_ROAD_AFTER_SCENARIO");
            var booking=new RoadBooking("Road","VEH-01","D-1",null,60000,240000,false);
            var plan=Plan("P-1",60000,240000,18,2,3);
            Need(Submit(c,"P-1",booking,3,2,plan with{CargoDigest=new string('b',64)},key)=="binding"&&
                Submit(c,"P-1",booking,3,2,plan,key with{Graph="WRONG"})=="binding"&&
                Submit(c,"P-1",booking,3,2,plan,key with{Hazmat=true})=="binding","D259_TX_BINDING");
            Need(Submit(c,"P-1",booking,3,2,plan,key)=="committed"&&Submit(c,"P-1",booking,3,2,plan,key)=="replay"&&
                Num(c,null,"SELECT mm FROM booking WHERE id='P-1'")==2501000&&Num(c,null,"SELECT tenths FROM booking WHERE id='P-1'")==1410,"D259_TX_EXACT");
            var next=scenario with{StartMs=239999,EndMs=300000};
            Need(Submit(c,"S-2",next,1,3)=="resource"&&Submit(c,"S-2",next with{Vehicle="VEH-04"},1,3)=="resource","D259_TX_SCENARIO_AFTER_ROAD");
            var free=next with{Vehicle="VEH-04",Driver="D-2"};
            Need(Submit(c,"S-2",free,1,2)=="stock"&&Submit(c,"S-2",free,16,3)=="stock"&&
                Submit(c,"S-2",free,1,3,abort:true)=="aborted"&&Num(c,null,"SELECT count(*) FROM booking")==2&&
                Num(c,null,"SELECT remaining FROM stock")==15&&Num(c,null,"SELECT revision FROM stock")==3,"D259_TX_ROLLBACK");
            Need(Submit(c,"S-2",free,1,3)=="committed","D259_TX_RETRY_AFTER_ROLLBACK");
        }
        using(var c=new SqliteConnection(connection)){
            c.Open();
            Need(Num(c,null,"SELECT count(*) FROM booking")==3&&Num(c,null,"SELECT sum(cases) FROM booking")==6&&
                Num(c,null,"SELECT remaining FROM stock")==14&&Num(c,null,"SELECT revision FROM stock")==4,"D259_TX_REOPEN");
        }
        Console.WriteLine("D259_DISPOSABLE_TRANSACTION_PASS groups=8 operational_admission=false");
    }
}
