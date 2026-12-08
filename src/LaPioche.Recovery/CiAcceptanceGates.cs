using Microsoft.Data.Sqlite;
using System.Globalization;
using System.Security.Cryptography;
using System.Text.Json;

internal static partial class CiSynthetic
{
    // Focused bounded macro acceptance checks on an independent synthetic copy.
    // No owner data, external services, changed reference facts or runtime privileges.
    static void AcceptanceGateChecks(string scratch,string root,string fixturePath)
    {
        var bytes=File.ReadAllBytes(fixturePath);
        var fixture=JsonSerializer.Deserialize<Scenario>(bytes)??throw new InvalidOperationException("GATE_FIXTURE");
        var hash=Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();
        var dir=Path.Combine(scratch,"acceptance-gates");Directory.CreateDirectory(dir);
        var path=Path.Combine(dir,"operational.db");File.Copy(Path.Combine(root,"isolated-backup.db"),path);
        var connection=new SqliteConnectionStringBuilder{DataSource=path,Mode=SqliteOpenMode.ReadWrite,Pooling=false,ForeignKeys=true,DefaultTimeout=5}.ToString();
        var store=new RecoveryStore(connection,fixture,hash);
        store.Initialise(false);
        store.InitialiseInventory();store.InitialiseResources();store.InitialisePlanning();store.InitialiseShipments();store.InitialiseSimulation();store.InitialiseCosts();store.InitialiseNational();
        const string actor="acceptance-ci";
        string Id()=>Guid.NewGuid().ToString("D");
        var seed=store.ReadPlanning().orders.Single(x=>x.source=="NAT-LOC-001"&&x.lot=="LOT-001");
        var start=seed.windowStart;var end=seed.windowEnd;
        string At(string date,int minutes)=>DateTimeOffset.Parse(date,CultureInfo.InvariantCulture).UtcDateTime.AddMinutes(minutes).ToString("yyyy-MM-dd'T'HH:mm:ss.fff'Z'",CultureInfo.InvariantCulture);
        PlanningAction Order(string id,int cases,string lot="LOT-001",string source="NAT-LOC-001",string customer="NAT-CUS-001")
            =>new("create_order",id,customer,lot,source,cases,null,null,null,null,start,end,0,0,0);
        PlanningAction Plan(string id,string order,int cases,string truck="NAT-TRK-001",string driver="NAT-DRV-001",string? trailer=null,string? from=null,string? to=null)
            =>new("publish",id,null,null,null,cases,order,truck,driver,trailer,from??start,to??At(start,160),80,32,2200);
        void P(PlanningAction a,int status,string? outcome=null){
            var r=store.ChangePlanning(a);Need(r.status==status&&(outcome is null||r.outcome==outcome),"GATE_PLAN "+a.kind+" expected="+(outcome??status.ToString(CultureInfo.InvariantCulture))+" observed="+r.outcome);
        }
        void R(ResourceAction a,int status,string? outcome=null){
            var r=store.ChangeResource(a);Need(r.status==status&&(outcome is null||r.outcome==outcome),"GATE_RESOURCE "+a.kind+" "+r.outcome);
        }
        void S(ShipmentAction a,int status,string? outcome=null){
            var r=store.ChangeShipment(a,actor);Need(r.status==status&&(outcome is null||r.outcome==outcome),"GATE_SHIPMENT "+a.kind+" "+r.outcome);
        }
        void Receipt(string lot,string location,int cases)=>Need(store.OperateInventory(new(Id(),"receipt",lot,null,location,null,cases),actor).status==200,"GATE_RECEIPT");
        // P2-B: reject maintenance, unavailable driver, incompatible trailer, overlapping and out-of-shift assignments.
        R(new("maintenance_start","NAT-TRK-001","Fictional inspection",null),200);
        P(Plan(Id(),seed.id,5),409,"vehicle_unavailable");
        R(new("available","NAT-TRK-001",null,null),409,"maintenance_open");
        R(new("maintenance_complete","NAT-TRK-001",null,null),200);
        P(Plan(Id(),seed.id,5),409,"vehicle_unavailable");
        R(new("available","NAT-TRK-001",null,null),200);
        R(new("duty","NAT-DRV-001",null,false),200);
        P(Plan(Id(),seed.id,5),409,"driver_unavailable");
        R(new("duty","NAT-DRV-001",null,true),200);
        P(Plan(Id(),seed.id,5,trailer:"VEH-02"),409,"incompatible_trailer");
        P(new("add_shift",Id(),null,null,null,0,null,null,"NAT-DRV-001",null,start,end,0,0,0),409,"shift_overlap");
        var overnightStart=At(start,16*60);var overnightEnd=At(overnightStart,8*60);
        P(new("add_shift",Id(),null,null,null,0,null,null,"NAT-DRV-001",null,overnightStart,overnightEnd,0,0,0),200);
        Need(store.ReadPlanning().shifts.Any(x=>x.driver=="NAT-DRV-001"&&x.start==overnightStart&&x.end==overnightEnd&&x.start[..10]!=x.end[..10]),"B01_OVERNIGHT");
        var blockedOrder=Id();Receipt("LOT-001","LOC-04",10);
        P(Order(blockedOrder,10,source:"LOC-04",customer:"CUS-01"),200);
        R(new("maintenance_complete","VEH-04",null,null),200);
        R(new("available","VEH-04",null,null),200);
        P(Plan(Id(),blockedOrder,5,"VEH-04","EMP-05"),409,"driver_unavailable");
        P(Plan(Id(),blockedOrder,5,"VEH-04","EMP-06"),409,"driver_unavailable");
        P(Order(Id(),1,source:"LOC-03",customer:"CUS-01"),409,"invalid_reference");
        P(Order(blockedOrder,0) with{kind="cancel_order"},200);
        R(new("unavailable","VEH-04",null,null),200);
        Need(store.ReadResources().maintenance.Any(x=>x.vehicle=="NAT-TRK-001"&&x.closedUtc is not null)&&store.ReadResources().vehicles.Single(x=>x.id=="NAT-TRK-001").eligible,"B01_HISTORY");
        Console.WriteLine("P2_GATE_PASS B01_RESOURCE_SCREENING_HISTORY");
        // P2-C: two separate SQLite transactions compete for the same 100-case stock pool.
        P(Order(Id(),0),400,"invalid_input");P(Order(Id(),1) with{end=start},400,"invalid_input");
        P(Order(Id(),81),409,"insufficient_stock");
        var raceA=Order(Id(),60,"LOT-003");var raceB=Order(Id(),60,"LOT-003");
        var a=Task.Run(()=>store.ChangePlanning(raceA));var b=Task.Run(()=>store.ChangePlanning(raceB));
        Task.WaitAll(a,b);
        Need(new[]{a.Result.status,b.Result.status}.OrderBy(x=>x).SequenceEqual(new[]{200,409}),"C01_CONCURRENT_RESERVATION");
        var winner=a.Result.status==200?raceA:raceB;
        Need((a.Result.status==409?a.Result.outcome:b.Result.outcome)=="insufficient_stock","C01_CONFLICT_REASON");
        P(winner with{kind="cancel_order"},200);
        var balance=store.ReadInventory().balances.Single(x=>x.location=="NAT-LOC-001"&&x.lot=="LOT-003");
        Need(balance.cases==100&&balance.reserved==0,"C01_RELEASE");
        Console.WriteLine("P2_GATE_PASS C01_RESERVATION_CONFLICT_RELEASE");
        // P2-D: reject cargo overload, resource overlap and quantities above order remainder.
        Receipt("LOT-001","NAT-LOC-001",1500);
        var heavy=Id();P(Order(heavy,1500),200);
        P(Plan(Id(),heavy,1500),409,"cargo_capacity_exceeded");
        P(Order(heavy,0) with{kind="cancel_order"},200);
        var order=Id();P(Order(order,10),200);
        var first=Id();var second=Id();P(Plan(first,order,6),200);
        P(Plan(Id(),order,5),409,"exceeds_order");
        P(Plan(Id(),order,4),409,"resource_overlap");
        R(new("maintenance_start","NAT-TRK-001","Booked truck",null),409,"resource_booked");
        R(new("duty","NAT-DRV-001",null,false),409,"resource_booked");
        P(Order(order,0) with{kind="cancel_order"},409,"cancel_plans_first");
        P(Plan(second,order,4,"NAT-TRK-002","NAT-DRV-002"),200);
        var fuel=store.ReadPlanning().plans.Single(x=>x.id==first);
        Need(fuel.fuelMillilitres==25600&&fuel.fuelCostCents==56320,"D01_FUEL_ORACLE");
        Console.WriteLine("P2_GATE_PASS D01_MANUAL_VALIDATION_FUEL");
        // Split shipment: 6 dispatched, 4 accepted, 2 returned; second 4 accepted.
        ShipmentAction Shipment(string plan,string kind,int cases)=>new(Id(),plan,kind,cases,true);
        S(Shipment(first,"depart",5),409,"quantity_mismatch");
        S(Shipment(first,"depart",6),200);
        P(Order(order,0) with{kind="cancel_order"},409,"departure_history");
        P(Plan(first,order,6) with{kind="cancel_plan"},409,"departure_history");
        var delivery=Shipment(first,"deliver",4);S(delivery,200);S(delivery,200,"already_committed");S(delivery with{cases=5},409,"operation_conflict");
        S(Shipment(first,"close",0),409,"unresolved_custody");
        S(Shipment(first,"return",3),409,"exceeds_transit");
        S(Shipment(first,"return",2),200);S(Shipment(first,"close",0),200);
        S(Shipment(second,"depart",4),200);S(Shipment(second,"deliver",4),200);S(Shipment(second,"close",0),200);
        var actual=store.ReadPlanning().orders.Single(x=>x.id==order);
        var bi=store.ReadAnalytics();var row=bi.orders.Single(x=>x.id==order);
        Need(actual.cases==10&&actual.delivered==8&&actual.allocated==8&&actual.reserved==2&&row.requested==10&&row.delivered==8&&row.reserved==2&&bi.trips.Where(x=>x.order==order).Sum(x=>x.delivered)==8,"C02_SPLIT_GRAIN");
        Need(bi.stock.Sum(x=>x.cases)==4170&&bi.stock.Where(x=>x.custody=="Transit").Sum(x=>x.cases)==0&&bi.stock.Where(x=>x.custody=="Customer").Sum(x=>x.cases)==8,"C02_CUSTODY");
        Need(bi.trips.Where(x=>x.order==order).All(x=>x.distanceMetres is null&&x.fuelCents is null),"C02_UNKNOWN_ACTUAL");
        Console.WriteLine("P2_GATE_PASS C02_SPLIT_DELIVERY_REPLAY_RETURN");
        // P3-C/D: deterministic same-input comparison, explicit unserved, successful atomic publication and replay rejection.
        var noLane=Id();P(Order(noLane,5,source:"LOC-01",customer:"NAT-CUS-001"),200);
        var request=new OptimiseRequest(start,end,32,2200,null,null);
        var left=store.Optimise(request,false);var right=store.Optimise(request,false);
        Need(left.status==200&&right.status==200&&left.result is not null&&right.result is not null,"P3_PREVIEW");
        var candidate=left.result!;Need(candidate.fingerprint==right.result!.fingerprint,"P3_DETERMINISM");
        foreach(var alt in new[]{candidate.baseline,candidate.optimised}){
            Need(alt.servedCases+alt.unservedCases==367&&alt.unserved.Any(x=>x.order==noLane&&x.cases==5&&x.reason=="No fictional lane estimate")&&!alt.bounded,"P3_EXPLICIT_UNSERVED");
            Need(alt.trips.All(x=>x.cases>0&&x.fuelCostCents==((long)x.distanceKm*32*10*2200+500)/1000),"P3_COST");
        }
        Console.WriteLine("P3_GATE_PASS C01_DETERMINISTIC_COMPARABLE_UNSERVED");
        var before=store.ReadPlanning().plans.Length;
        var publish=request with{fingerprint=candidate.fingerprint,strategy="optimised"};
        Need(store.Optimise(publish,true).status==200,"P3_PUBLISH");
        var plans=store.ReadPlanning().plans;var appended=plans.Where(p=>p.id!=first&&p.id!=second).ToArray();
        Need(plans.Length==before+candidate.optimised.trips.Length&&appended.Sum(x=>x.cases)==candidate.optimised.servedCases,"P3_BATCH_PARITY");
        Need(store.Optimise(publish,true).status==409&&store.ReadPlanning().plans.Length==plans.Length,"P3_STALE_REPLAY");
        Console.WriteLine("P3_GATE_PASS D01_ATOMIC_BATCH_PUBLICATION");
        Console.WriteLine("P5_GATE_TOTAL groups=6 physical=NOT_RUN browser=NOT_RUN");
    }

    // Separate fixture copy: these checks cannot change the original gate's expected totals.
    static void AuditDispatchChecks(string scratch,string root,string fixturePath)
    {
        var bytes=File.ReadAllBytes(fixturePath);
        var fixture=JsonSerializer.Deserialize<Scenario>(bytes)??throw new InvalidOperationException("AUDIT_FIXTURE");
        var hash=Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();
        var dir=Path.Combine(scratch,"audit-dispatch");Directory.CreateDirectory(dir);
        var path=Path.Combine(dir,"operational.db");File.Copy(Path.Combine(root,"isolated-backup.db"),path);
        var connection=new SqliteConnectionStringBuilder{DataSource=path,Mode=SqliteOpenMode.ReadWrite,Pooling=false,ForeignKeys=true,DefaultTimeout=5}.ToString();
        var store=new RecoveryStore(connection,fixture,hash);
        store.Initialise(false);
        store.InitialiseInventory();store.InitialiseResources();store.InitialisePlanning();store.InitialiseShipments();store.InitialiseSimulation();store.InitialiseCosts();store.InitialiseNational();
        string Id()=>Guid.NewGuid().ToString("D");
        var seed=store.ReadPlanning().orders.Single(x=>x.source=="NAT-LOC-001"&&x.lot=="LOT-001");
        var start=seed.windowStart;
        var end=DateTimeOffset.Parse(start,CultureInfo.InvariantCulture).UtcDateTime.AddMinutes(160).ToString("yyyy-MM-dd'T'HH:mm:ss.fff'Z'",CultureInfo.InvariantCulture);
        PlanningAction Order(string id)=>new("create_order",id,seed.customer,seed.lot,seed.source,10,null,null,null,null,seed.windowStart,seed.windowEnd,0,0,0);
        PlanningAction Plan(string id,string order,int cases,string truck="NAT-TRK-001",string driver="NAT-DRV-001",int price=2200)
            =>new("publish",id,null,null,null,cases,order,truck,driver,null,start,end,560,32,price);
        void P(PlanningAction a,int status,string outcome)
        {
            var r=store.ChangePlanning(a);Need(r.status==status&&r.outcome==outcome,"AUDIT_DISPATCH "+a.kind+" "+r.outcome);
        }
        InventoryBalance Balance()=>store.ReadInventory().balances.Single(x=>x.location==seed.source&&x.lot==seed.lot);
        var orderA=Id();var orderB=Id();
        P(Order(orderA),200,"committed");P(Order(orderB),200,"committed");
        var reserved=Balance();
        var first=Plan(Id(),orderA,5);var rival=Plan(Id(),orderB,5);
        // Two independent connections contend for one truck/driver over the same interval.
        var a=Task.Run(()=>store.ChangePlanning(first));var b=Task.Run(()=>store.ChangePlanning(rival));Task.WaitAll(a,b);
        Need(new[]{a.Result.status,b.Result.status}.OrderBy(x=>x).SequenceEqual(new[]{200,409}),"AUDIT_RESOURCE_RACE");
        Need((a.Result.status==409?a.Result.outcome:b.Result.outcome)=="resource_overlap","AUDIT_RESOURCE_CONFLICT_REASON");
        var winner=a.Result.status==200?first:rival;var loser=a.Result.status==200?rival:first;
        var snapshot=store.ReadPlanning();
        Need(snapshot.plans.Count(x=>x.id==winner.id)==1&&snapshot.plans.All(x=>x.id!=loser.id),"AUDIT_RESOURCE_RACE_ATOMIC");
        Need(snapshot.orders.Single(x=>x.id==winner.order).allocated==5&&snapshot.orders.Single(x=>x.id==loser.order).allocated==0&&Balance()==reserved,"AUDIT_RESOURCE_RACE_CUSTODY");
        Console.WriteLine("PACKAGE02_DISPATCH_PASS RESOURCE_PUBLICATION_RACE");
        // Original FR-11-02 numeric oracle, and a different later price on the other eligible assignment.
        var original=snapshot.plans.Single(x=>x.id==winner.id);
        Need(original.distanceKm==560&&original.litresPer100==32&&original.priceCents==2200&&original.fuelMillilitres==179200&&original.fuelCostCents==394240,"AUDIT_FUEL_560_ORACLE");
        var later=Plan(Id(),loser.order!,5,"NAT-TRK-002","NAT-DRV-002",2300);
        P(later,200,"committed");
        snapshot=store.ReadPlanning();
        var laterRow=snapshot.plans.Single(x=>x.id==later.id);
        Need(snapshot.plans.Single(x=>x.id==winner.id)==original&&laterRow.fuelMillilitres==179200&&laterRow.fuelCostCents==412160,"AUDIT_PRICE_HISTORY");
        var bi=store.ReadAnalytics();
        Need(bi.trips.Single(x=>x.id==winner.id).plannedFuelCents==394240&&bi.trips.Single(x=>x.id==later.id).plannedFuelCents==412160&&bi.trips.Where(x=>x.id==winner.id||x.id==later.id).All(x=>x.fuelCents is null),"AUDIT_FUEL_BI_UNKNOWN_ACTUAL");
        var beforeInvalid=store.ReadPlanning().plans.Length;
        P(Plan(Id(),loser.order!,1,price:0),400,"invalid_input");
        Need(store.ReadPlanning().plans.Length==beforeInvalid&&Balance()==reserved,"AUDIT_MISSING_PRICE_REJECT");
        Console.WriteLine("PACKAGE02_DISPATCH_PASS EXACT_FUEL_AND_PRICE_HISTORY");
        // Release only the two unstarted bookings; preserve their history and all order reservations.
        P(winner with{kind="cancel_plan"},200,"committed");P(later with{kind="cancel_plan"},200,"committed");
        snapshot=store.ReadPlanning();
        Need(snapshot.plans.Single(x=>x.id==winner.id).status=="Cancelled"&&snapshot.plans.Single(x=>x.id==later.id).status=="Cancelled"&&snapshot.orders.Where(x=>x.id==orderA||x.id==orderB).All(x=>x.allocated==0&&x.reserved==10)&&Balance()==reserved,"AUDIT_CANCELLATION_HISTORY");
        var x1=Plan(Id(),orderA,6);var x2=Plan(Id(),orderA,6,"NAT-TRK-002","NAT-DRV-002");
        var c=Task.Run(()=>store.ChangePlanning(x1));var d=Task.Run(()=>store.ChangePlanning(x2));Task.WaitAll(c,d);
        Need(new[]{c.Result.status,d.Result.status}.OrderBy(x=>x).SequenceEqual(new[]{200,409}),"AUDIT_ORDER_RACE");
        Need((c.Result.status==409?c.Result.outcome:d.Result.outcome)=="exceeds_order","AUDIT_ORDER_CONFLICT_REASON");
        snapshot=store.ReadPlanning();
        Need(snapshot.plans.Count(x=>x.id==x1.id||x.id==x2.id)==1&&snapshot.orders.Single(x=>x.id==orderA).allocated==6&&snapshot.orders.Single(x=>x.id==orderB).allocated==0&&Balance()==reserved,"AUDIT_ORDER_RACE_ATOMIC");
        Console.WriteLine("PACKAGE02_DISPATCH_PASS ORDER_PUBLICATION_RACE");
        Console.WriteLine("PACKAGE02_DISPATCH_TOTAL groups=3 physical=NOT_RUN browser=NOT_RUN");
    }
}
