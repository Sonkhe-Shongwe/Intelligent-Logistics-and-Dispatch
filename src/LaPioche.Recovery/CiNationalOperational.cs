using Microsoft.Data.Sqlite;
using System.Security.Cryptography;
using System.Text.Json;

internal static partial class CiSynthetic
{
    // Only the existing hosted integration lane invokes this test against a copied synthetic fixture.
    static void NationalOperationalChecks(string scratch,string root,string fixturePath)
    {
        var bytes=File.ReadAllBytes(fixturePath);
        var fixture=JsonSerializer.Deserialize<Scenario>(bytes)??throw new InvalidOperationException("NATIONAL_FIXTURE");
        var hash=Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();
        var dir=Path.Combine(scratch,"national-operations");Directory.CreateDirectory(dir);
        var path=Path.Combine(dir,"operational.db");File.Copy(Path.Combine(root,"isolated-backup.db"),path);
        var connection=new SqliteConnectionStringBuilder{DataSource=path,Mode=SqliteOpenMode.ReadWrite,Pooling=false,ForeignKeys=true,DefaultTimeout=5}.ToString();
        var store=new RecoveryStore(connection,fixture,hash);
        store.Initialise(false);var historical=store.Snapshot();
        Need(store.ReadDirectory("W1").facilities.Length==2&&store.ReadFleet("W1").vehicles.Length==4,"N01_LEGACY_FIXTURE");
        void Init(RecoveryStore s){s.InitialiseInventory();s.InitialiseResources();s.InitialisePlanning();s.InitialiseShipments();s.InitialiseSimulation();s.InitialiseCosts();s.InitialiseNational();}
        Init(store);Init(store);
        var directory=store.ReadDirectory("W1");var geography=store.ReadGeography();
        Need(directory.facilities.Length==11&&directory.facilities.Where(f=>f.active).Select(f=>f.province).Distinct().Count()==9&&directory.employees.Length==22,"N01_DIRECTORY");
        Need(store.ReadFleet("W1").vehicles.Length==21&&store.ReadCustomers("W1").customers.Length==11&&store.ReadDirectory("W2").facilities.Length==1&&store.ReadFleet("W2").vehicles.Length==1&&store.ReadCustomers("W2").customers.Length==1&&geography.lanes.Length==20,"N01_ISOLATION");
        var planning=store.ReadPlanning();var bi=store.ReadAnalytics();
        Need(planning.orders.Length==16&&planning.shifts.Length==16&&bi.stock.Sum(x=>x.cases)==2660&&bi.orders.Sum(x=>x.requested)==360&&bi.orders.Sum(x=>x.reserved)==360&&store.Snapshot()==historical,"N01_MIGRATION_PARITY");
        Console.WriteLine("P5_NATIONAL_PASS N01_ADDITIVE_MIGRATION");
        var order=planning.orders.Single(o=>o.source=="NAT-LOC-001"&&o.lot=="LOT-001");
        var start=order.windowStart;var end=order.windowEnd;
        var request=new OptimiseRequest(start,end,32,2200,null,null);
        var preview=store.Optimise(request,false);
        Need(preview.status==200&&preview.result is not null,"N02_PREVIEW");
        var result=preview.result!;
        Need(result.baseline.servedCases+result.baseline.unservedCases==360&&result.optimised.servedCases+result.optimised.unservedCases==360&&result.optimised.servedCases==360&&!result.optimised.bounded&&store.ReadPlanning().plans.Length==0,"N02_DEMAND_PARITY");
        Console.WriteLine("P5_NATIONAL_PASS N02_NATIONAL_OPTIMISER_PREVIEW");
        var plan=Guid.NewGuid().ToString("D");var trip=result.optimised.trips.Single(t=>t.order==order.id);
        var publish=new PlanningAction("publish",plan,null,null,null,trip.cases,order.id,"NAT-TRK-001","NAT-DRV-001",null,trip.start,trip.end,trip.distanceKm,32,2200);
        Need(store.ChangePlanning(publish).status==200,"N03_PLAN");
        Need(store.Optimise(request with {fingerprint=result.fingerprint,strategy="optimised"},true).status==409,"N03_STALE_OPTIMISER");
        Console.WriteLine("P5_NATIONAL_PASS N03_PUBLICATION_AND_STALE_REJECTION");
        SimAction Event(string kind,int tick,int minutes=0,int cases=0,string? reason=null,string? replacement=null)=>new(Guid.NewGuid().ToString("D"),kind,plan,minutes,cases,tick,true,reason,replacement);
        void Commit(SimAction a)=>Need(store.ChangeSimulation(a,"national-ci").outcome=="committed","N04_"+a.kind);
        Commit(Event("start",0,cases:trip.cases));
        var step=Event("advance",0,minutes:10);Commit(step);
        Need(store.ChangeSimulation(step,"national-ci").outcome=="already_committed"&&store.ChangeSimulation(step with{minutes=11},"national-ci").status==409&&store.ReadSimulation().tick==10,"N04_REPLAY");
        Commit(Event("breakdown",10,reason:"Fictional inspection hold"));
        var moving=store.ReadSimulation().journeys.Single().telemetry!.movingMinutes;
        Commit(Event("advance",10,minutes:5));
        Need(store.ReadSimulation().journeys.Single().telemetry!.movingMinutes==moving,"N04_PAUSED_ACCRUAL");
        Need(store.ChangeSimulation(Event("handover",15,cases:trip.cases-1,reason:"Fictional transfer",replacement:"NAT-TRK-002"),"national-ci").status==409,"N04_CUSTODY_REJECT");
        Commit(Event("handover",15,cases:trip.cases,reason:"Fictional transfer",replacement:"NAT-TRK-002"));
        var assigned=store.ReadSimulation().journeys.Single();
        Need(assigned.assignmentVersion==2&&assigned.vehicle=="NAT-TRK-002"&&assigned.originalVehicle=="NAT-TRK-001","N04_ASSIGNMENT");
        Commit(Event("advance",15,minutes:1440));Commit(Event("deliver",1455,cases:trip.cases));Commit(Event("leave",1455));Commit(Event("advance",1455,minutes:1440));Commit(Event("close",2895));
        var journey=store.ReadSimulation().journeys.Single();
        Need(journey.stage=="Closed"&&journey.delivered==trip.cases&&journey.telemetry!.distanceMetres==trip.distanceKm*1000L,"N04_CLOSURE");
        Console.WriteLine("P5_NATIONAL_PASS N04_JOURNEY_RECOVERY_REPLAY");
        var cost=new CostInput(Guid.NewGuid().ToString("D"),plan,0,60,12000,5000,100,0,true);
        Need(store.RecordCostVersion(cost,"national-ci").status==200&&store.RecordCostVersion(cost,"national-ci").outcome=="already_committed"&&store.RecordCostVersion(cost with{id=Guid.NewGuid().ToString("D")},"national-ci").status==409,"N05_COST_VERSION");
        bi=store.ReadAnalytics();
        Need(bi.orders.Single(o=>o.id==order.id).delivered==trip.cases&&bi.stock.Sum(x=>x.cases)==2660&&bi.stock.Where(x=>x.custody=="Transit").Sum(x=>x.cases)==0&&bi.recovery.Single().minutes==5&&bi.costVersions.Single().modelledTotalCents==trip.fuelCostCents+12000+5000+trip.distanceKm*100L,"N05_ANALYTICS");
        var reopened=new RecoveryStore(connection,fixture,hash);reopened.Initialise(false);Init(reopened);
        var after=reopened.ReadAnalytics();
        Need(after.orders.SequenceEqual(bi.orders)&&after.trips.SequenceEqual(bi.trips)&&after.stock.SequenceEqual(bi.stock)&&after.costVersions.SequenceEqual(bi.costVersions)&&after.recovery.SequenceEqual(bi.recovery)&&reopened.Snapshot()==historical,"N05_REOPEN");
        Console.WriteLine("P5_NATIONAL_PASS N05_ANALYTICS_REOPEN");
        var backup=reopened.CreateOperationalBackup(connection,fixture,hash);
        Need(backup.status=="verified"&&backup.rows>0&&backup.tables>0,"N06_BACKUP");
        Console.WriteLine("P5_NATIONAL_PASS N06_ISOLATED_BACKUP");
        Console.WriteLine("P5_NATIONAL_TOTAL checks=6 physical=NOT_RUN browser=NOT_RUN");
    }
}
