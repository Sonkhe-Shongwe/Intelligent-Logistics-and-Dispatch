using Microsoft.Data.Sqlite;
using System.Diagnostics;
using System.Globalization;
using System.Security.Cryptography;
using System.Text.Json;

internal static partial class CiSynthetic
{
    static void NationalScaleChecks(string scratch,string root,string fixturePath)
    {
        var bytes=File.ReadAllBytes(fixturePath);
        var fixture=JsonSerializer.Deserialize<Scenario>(bytes)??throw new InvalidOperationException("SCALE_FIXTURE");
        var hash=Convert.ToHexString(SHA256.HashData(bytes)).ToLowerInvariant();
        var dir=Path.Combine(scratch,"national-scale");Directory.CreateDirectory(dir);
        var path=Path.Combine(dir,"operational.db");File.Copy(Path.Combine(root,"isolated-backup.db"),path);
        string Connection(string file)=>new SqliteConnectionStringBuilder{DataSource=file,Mode=SqliteOpenMode.ReadWrite,Pooling=false,ForeignKeys=true,DefaultTimeout=5}.ToString();
        var connection=Connection(path);var store=new RecoveryStore(connection,fixture,hash);
        void Init(RecoveryStore s){s.Initialise(false);s.InitialiseInventory();s.InitialiseResources();s.InitialisePlanning();s.InitialiseShipments();s.InitialiseSimulation();s.InitialiseCosts();s.InitialiseNational();s.InitialiseNationalScale();}
        Init(store);Init(store);
        Need(store.ReadDirectory("W1").employees.Length==450&&store.ReadFleet("W1").vehicles.Count(v=>v.category!="Trailer")==150&&store.ReadFleet("W1").vehicles.Count(v=>v.category=="Truck")==149&&store.ReadDirectory("W2").employees.Length==1&&store.ReadFleet("W2").vehicles.Length==1,"L01_REFERENCE_SCALE");
        var initial=store.ReadAnalytics();
        Need(initial.stock.Sum(x=>x.cases)==2660&&initial.orders.Length==16&&store.ReadPlanning().shifts.Length==146,"L01_SEED_PARITY");
        Console.WriteLine("P5_SCALE_PASS L01_150_POWERED_450_EMPLOYEES");
        string Id()=>Guid.NewGuid().ToString("D");
        const string actor="scale-ci";
        var seed=store.ReadPlanning().shifts.First(x=>x.driver=="SCL-EMP-001");
        var start=seed.start;var end=seed.end;
        var tripEnd=DateTimeOffset.Parse(start,CultureInfo.InvariantCulture).UtcDateTime.AddMinutes(160).ToString("yyyy-MM-dd'T'HH:mm:ss.fff'Z'",CultureInfo.InvariantCulture);
        var pairs=new List<(string order,string plan,string truck,string driver)>();
        for(int i=1;i<=100;i++){
            var n=i.ToString("D3",CultureInfo.InvariantCulture);var site=((i-1)%8+1).ToString("D3",CultureInfo.InvariantCulture);
            var order=Id();var plan=Id();var truck="SCL-TRK-"+n;var driver="SCL-EMP-"+n;
            var a=new PlanningAction("create_order",order,"NAT-CUS-"+site,"LOT-003","NAT-LOC-"+site,5,null,null,null,null,start,end,0,0,0);
            Need(store.ChangePlanning(a).status==200,"L02_CREATE_ORDER");
            pairs.Add((order,plan,truck,driver));
        }
        // National planning should now cover this feasible 116-order fixture, not exhaust
        // the search budget on unrelated depots. Both strategies retain finite work limits.
        var timer=Stopwatch.StartNew();
        var preview=store.Optimise(new(start,end,32,2200,null,null),false);
        var previewMs=timer.Elapsed.TotalMilliseconds;
        Need(preview.status==200&&preview.result is not null,"L02_PREVIEW");
        var result=preview.result!;
        foreach(var a in new[]{result.baseline,result.optimised}){
            Need(a.servedCases==860&&a.unservedCases==0&&!a.bounded&&a.trips.Length==116&&a.trips.Select(x=>x.order).Distinct().Count()==116,"L02_NATIONAL_DEMAND");
            Need(a.trips.All(x=>x.cases>0&&x.fuelCostCents==((long)x.distanceKm*32*10*2200+500)/1000),"L02_COST_ORACLE");
        }
        Need(store.Optimise(new(start,end,32,2200,null,null),false).result?.fingerprint==result.fingerprint,"L02_REPEAT_DETERMINISM");
        Need(store.ReadPlanning().plans.Length==0,"L02_PREVIEW_NO_WRITE");
        Console.WriteLine(FormattableString.Invariant($"P5_SCALE_METRIC preview_ms={previewMs:F2} baseline_trips={result.baseline.trips.Length} optimised_trips={result.optimised.trips.Length} demand=860"));
        Console.WriteLine("P5_SCALE_PASS L02_NATIONAL_OPTIMISER_COVERAGE");
        // Publish a real complete candidate in an isolated copy, retaining the original
        // manual 100-journey workload and its independent telemetry/custody oracle.
        var plannedPath=Path.Combine(dir,"optimised.db");
        using(var source=new SqliteConnection(connection))using(var dest=new SqliteConnection(new SqliteConnectionStringBuilder{DataSource=plannedPath,Pooling=false,ForeignKeys=true}.ToString())){
            source.Open();dest.Open();source.BackupDatabase(dest);
        }
        var planned=new RecoveryStore(Connection(plannedPath),fixture,hash);planned.Initialise(false);
        var publish=new OptimiseRequest(start,end,32,2200,result.fingerprint,"optimised");
        timer.Restart();
        Need(planned.Optimise(publish,true).status==200,"L06_NATIONAL_PUBLICATION");
        var published=planned.ReadPlanning().plans;
        Need(published.Length==116&&published.Sum(x=>x.cases)==860&&planned.Optimise(publish,true).status==409&&planned.ReadPlanning().plans.Length==116,"L06_ATOMIC_REPLAY");
        Console.WriteLine(FormattableString.Invariant($"P5_SCALE_METRIC national_plan_publish_ms={timer.Elapsed.TotalMilliseconds:F2} trips={published.Length}"));
        Console.WriteLine("P5_SCALE_PASS L06_NATIONAL_ATOMIC_PUBLICATION");
        // Isolated synthetic capacity stress: constrain every truck at the first
        // national depot to 120 kg. Do not mutate ordinary fixture or owner data.
        var splitPath=Path.Combine(dir,"split-capacity.db");
        using(var source=new SqliteConnection(connection))using(var dest=new SqliteConnection(new SqliteConnectionStringBuilder{DataSource=splitPath,Pooling=false,ForeignKeys=true}.ToString())){
            source.Open();dest.Open();source.BackupDatabase(dest);
        }
        // Verify the original clone before the temporary stress-only override.
        var splitStore=new RecoveryStore(Connection(splitPath),fixture,hash);splitStore.Initialise(false);
        int capacityRows;
        using(var db=new SqliteConnection(Connection(splitPath))){
            db.Open();using var cmd=db.CreateCommand();
            cmd.CommandText="UPDATE p_vehicle SET payload_kg=120 WHERE workspace='W1' AND id IN (SELECT id FROM p_ops_vehicle WHERE workspace='W1' AND facility='NAT-FAC-001') AND category='Truck' AND payload_kg=16000";
            capacityRows=cmd.ExecuteNonQuery();Need(capacityRows>2,"L08_CAPACITY_FIXTURE");
        }
        var splitOrder=splitStore.ReadPlanning().orders.Single(o=>o.source=="NAT-LOC-001"&&o.lot=="LOT-001");
        Need(splitOrder.cases==20,"L08_ORDER_FIXTURE");
        var splitReq=new OptimiseRequest(start,end,32,2200,null,null);
        var split=splitStore.Optimise(splitReq,false).result??throw new InvalidOperationException("L08_PREVIEW");
        Need(split.baseline.trips.Where(x=>x.order==splitOrder.id).Sum(x=>x.cases)==10&&split.baseline.unserved.Single(x=>x.order==splitOrder.id).cases==10,"L08_BASELINE_REMAINDER");
        var parts=split.optimised.trips.Where(x=>x.order==splitOrder.id).ToArray();
        Need(parts.Length==2&&parts.All(x=>x.cases==10)&&!split.optimised.unserved.Any(x=>x.order==splitOrder.id),"L08_SPLIT_LOAD");
        foreach(var alt in new[]{split.baseline,split.optimised}){
            Need(alt.servedCases+alt.unservedCases==860&&!alt.bounded,"L08_TOTAL_DEMAND");
            foreach(var order in splitStore.ReadPlanning().orders)
                Need(alt.trips.Where(x=>x.order==order.id).Sum(x=>x.cases)+alt.unserved.Where(x=>x.order==order.id).Sum(x=>x.cases)==order.cases-order.allocated,"L08_ORDER_CONSERVATION");
            foreach(var g in alt.trips.SelectMany(x=>new[]{(key:"V:"+x.vehicle,x.start,x.end),(key:"D:"+x.driver,x.start,x.end)}).GroupBy(x=>x.key)){
                var intervals=g.OrderBy(x=>x.start,StringComparer.Ordinal).ToArray();
                for(int i=1;i<intervals.Length;i++)Need(string.CompareOrdinal(intervals[i-1].end,intervals[i].start)<=0,"L08_NO_OVERLAP");
            }
        }
        Need(splitStore.Optimise(splitReq,false).result?.fingerprint==split.fingerprint&&splitStore.ReadPlanning().plans.Length==0,"L08_DETERMINISTIC_READ");
        var splitPublish=splitReq with{fingerprint=split.fingerprint,strategy="optimised"};
        Need(splitStore.Optimise(splitPublish,true).status==200,"L08_ATOMIC_PUBLICATION");
        var splitPlans=splitStore.ReadPlanning().plans;
        Need(splitPlans.Length==split.optimised.trips.Length&&splitPlans.Where(x=>x.order==splitOrder.id).Sum(x=>x.cases)==20&&splitStore.Optimise(splitPublish,true).status==409,"L08_PUBLISHED_REPLAY");
        Need(splitStore.ReadPlanning().orders.Single(x=>x.id==splitOrder.id).allocated==20&&splitStore.ReadAnalytics().stock.Sum(x=>x.cases)==2660,"L08_CUSTODY_UNCHANGED");
        // Restore the clone's immutable reference values and re-verify.
        using(var db=new SqliteConnection(Connection(splitPath))){
            db.Open();using var cmd=db.CreateCommand();
            cmd.CommandText="UPDATE p_vehicle SET payload_kg=16000 WHERE workspace='W1' AND id IN (SELECT id FROM p_ops_vehicle WHERE workspace='W1' AND facility='NAT-FAC-001') AND category='Truck' AND payload_kg=120";
            Need(cmd.ExecuteNonQuery()==capacityRows,"L08_CAPACITY_RESTORE");
        }
        splitStore.Initialise(false);
        Need(store.ReadFleet("W1").vehicles.All(v=>v.payloadKg!=120)&&store.ReadPlanning().plans.Length==0,"L08_ORIGINAL_UNCHANGED");
        Console.WriteLine(FormattableString.Invariant($"P5_SCALE_METRIC split_order_cases=20 baseline_cases=10 optimised_cases=20 split_trips={parts.Length} total_published={splitPlans.Length}"));
        Console.WriteLine("P5_SCALE_PASS L08_SPLIT_LOAD_OPTIMISATION");
        // A separate clone adds one compatible second destination; ordinary 116-order
        // workload and earlier split-load acceptance remain unchanged.
        var multiPath=Path.Combine(dir,"consolidation.db");
        using(var source=new SqliteConnection(connection))using(var dest=new SqliteConnection(new SqliteConnectionStringBuilder{DataSource=multiPath,Pooling=false,ForeignKeys=true}.ToString())){
            source.Open();dest.Open();source.BackupDatabase(dest);
        }
        var multi=new RecoveryStore(Connection(multiPath),fixture,hash);multi.Initialise(false);
        var localOrder=multi.ReadPlanning().orders.Single(o=>o.source=="NAT-LOC-001"&&o.lot=="LOT-001");
        var nextOrder=Id();
        Need(multi.ChangePlanning(new("create_order",nextOrder,"NAT-CUS-002","LOT-001","NAT-LOC-001",10,null,null,null,null,start,end,0,0,0)).status==200,"L09_SECOND_DESTINATION");
        var multiReq=new OptimiseRequest(start,end,32,2200,null,null);
        var comparison=multi.Optimise(multiReq,false).result??throw new InvalidOperationException("L09_PREVIEW");
        var offer=comparison.consolidation?.routes.SingleOrDefault(r=>r.stops[0].order==localOrder.id&&r.stops[1].order==nextOrder)??throw new InvalidOperationException("L09_TWO_STOP_OFFER");
        Need(offer.cases==30&&offer.stops.Length==2&&offer.legs.Length==3&&offer.distanceKm==310&&offer.separateKm==380&&offer.fuelCents==218240&&offer.separateFuelCents==267520,"L09_DISTANCE_COST_ORACLE");
        Need(multi.CheckConsolidation(multiReq,offer),"L09_VALID");
        Need(!multi.CheckConsolidation(multiReq,offer with{cases=31})&&!multi.CheckConsolidation(multiReq,offer with{distanceKm=309})&&!multi.CheckConsolidation(multiReq,offer with{vehicle="UNKNOWN"})&&!multi.CheckConsolidation(multiReq,offer with{stops=offer.stops.Reverse().ToArray()}),"L09_TAMPER_REJECT");
        var repeat=multi.Optimise(multiReq,false).result;
        Need(repeat?.fingerprint==comparison.fingerprint&&JsonSerializer.Serialize(repeat.consolidation)==JsonSerializer.Serialize(comparison.consolidation),"L09_DETERMINISM");
        Need(multi.Optimise(multiReq with{fingerprint=comparison.fingerprint,strategy="consolidated"},true).status==409&&multi.ReadPlanning().plans.Length==0&&multi.ReadAnalytics().stock.Sum(x=>x.cases)==2660,"L09_PREVIEW_ONLY");
        Console.WriteLine("P5_SCALE_METRIC consolidated_cases=30 separate_trips=2 consolidated_trips=1 separate_km=380 consolidated_km=310 separate_fuel_cents=267520 consolidated_fuel_cents=218240");
        Console.WriteLine("P5_SCALE_PASS L09_TWO_STOP_ADVISORY_VALIDATION");
        var routeId=Id();var publication=new MultiPublish(routeId,multiReq with{fingerprint=comparison.fingerprint},offer,true);
        Need(multi.PublishMultiStop(publication with{route=offer with{distanceKm=309}},actor).status==409,"L10_TAMPER_PUBLISH");
        Need(multi.PublishMultiStop(publication,actor).status==200&&multi.PublishMultiStop(publication,actor).outcome=="already_committed","L10_PUBLISH_REPLAY");
        var route=multi.ReadPlanning().multiRoutes!.Single();
        Need(route.stage=="Published"&&route.stops.Length==2&&route.stops.Sum(s=>s.cases)==30&&multi.ReadPlanning().orders.Single(o=>o.id==localOrder.id).allocated==20&&multi.ReadPlanning().orders.Single(o=>o.id==nextOrder).allocated==10,"L10_ATOMIC_ALLOCATION");
        Need(multi.ReadAnalytics().stock.Sum(x=>x.cases)==2660&&multi.ReadAnalytics().stock.Where(x=>x.custody=="Transit").Sum(x=>x.cases)==0,"L10_NO_DEPARTURE");
        Need(multi.PublishMultiStop(publication with{id=Id()},actor).status==409&&multi.ReadPlanning().multiRoutes!.Length==1,"L10_STALE");
        Need(multi.ChangePlanning(new("cancel_order",nextOrder,null,null,null,0,null,null,null,null,null,null,0,0,0)).status==409,"L10_ORDER_LOCK");
        Need(multi.ChangePlanning(new("publish",Id(),null,null,null,5,pairs[0].order,offer.vehicle,offer.driver,null,offer.start,offer.end,80,32,2200)).status==409,"L10_SHARED_BOOKING");
        MultiAction Action(string kind,int tick,int stop=0,int cases=0)=>new(Id(),routeId,kind,stop,cases,tick,true);
        void RouteAction(string kind,int tick,int stop=0,int cases=0)=>Need(multi.ChangeMultiStop(Action(kind,tick,stop,cases),actor).status==200,"L10_"+kind);
        void Advance(int from,int minutes)=>Need(multi.ChangeSimulation(new(Id(),"advance",null,minutes,0,from,true,null),actor).status==200,"L10_ADVANCE");
        RouteAction("start",0);
        var delayedPath=Path.Combine(dir,"multi-delay.db");
        using(var source=new SqliteConnection(Connection(multiPath)))using(var dest=new SqliteConnection(new SqliteConnectionStringBuilder{DataSource=delayedPath,Pooling=false,ForeignKeys=true}.ToString())){
            source.Open();dest.Open();source.BackupDatabase(dest);
        }
        Need(multi.ReadAnalytics().stock.Where(x=>x.custody=="Transit").Sum(x=>x.cases)==30&&multi.ChangeMultiStop(Action("deliver",0,1,1),actor).status==409,"L10_DEPARTURE_CUSTODY");
        Advance(0,80);
        route=multi.ReadSimulation().multiRoutes!.Single();
        Need(route.stage=="At stop"&&route.currentStop==1&&route.distanceMetres==40000&&route.stops.All(s=>s.delivered==0),"L10_ARRIVAL_NOT_DELIVERY");
        Need(multi.ChangeMultiStop(Action("deliver",80,2,1),actor).status==409,"L10_STOP_ORDER");
        var delivery=Action("deliver",80,1,16);
        Need(multi.ChangeMultiStop(delivery,actor).status==200&&multi.ChangeMultiStop(delivery,actor).outcome=="already_committed"&&multi.ChangeMultiStop(delivery with{cases=17},actor).status==409,"L10_DELIVERY_REPLAY");
        RouteAction("leave",80);Advance(80,140);
        Need(multi.ReadSimulation().multiRoutes!.Single().stage=="At stop"&&multi.ReadSimulation().multiRoutes!.Single().currentStop==2,"L10_SECOND_STOP");
        RouteAction("deliver",220,2,10);RouteAction("leave",220);Advance(220,180);
        Need(multi.ChangeMultiStop(Action("close",400),actor).status==409,"L10_CLOSE_CUSTODY_GUARD");
        RouteAction("return",400,1,4);RouteAction("close",400);
        route=multi.ReadSimulation().multiRoutes!.Single();
        var afterMulti=multi.ReadAnalytics();
        Need(route.stage=="Closed"&&route.distanceMetres==310000&&route.movingMinutes==400&&route.accruedFuelCents==218240&&route.stops.Sum(s=>s.delivered)==26&&route.stops.Sum(s=>s.returned)==4,"L10_FINAL_ROUTE");
        Need(afterMulti.stock.Sum(x=>x.cases)==2660&&afterMulti.stock.Where(x=>x.custody=="Transit").Sum(x=>x.cases)==0&&afterMulti.stock.Where(x=>x.custody=="Customer").Sum(x=>x.cases)==26&&afterMulti.orders.Single(o=>o.id==localOrder.id).reserved==4&&afterMulti.orders.Single(o=>o.id==localOrder.id).allocated==16,"L10_FINAL_CUSTODY");
        var multiReopen=new RecoveryStore(Connection(multiPath),fixture,hash);Init(multiReopen);
        Need(JsonSerializer.Serialize(multiReopen.ReadSimulation().multiRoutes)==JsonSerializer.Serialize(multi.ReadSimulation().multiRoutes)&&multiReopen.CreateOperationalBackup(Connection(multiPath),fixture,hash).status=="verified","L10_REOPEN_BACKUP");
        Console.WriteLine("P5_SCALE_METRIC multi_route_cases=30 delivered=26 returned=4 kilometres=310 fuel_cents=218240 virtual_minutes=400");
        Console.WriteLine("P5_SCALE_PASS L10_TWO_STOP_PUBLICATION_CUSTODY_EXECUTION");
        // A distinct isolated fixture preserves the original L10 oracle.
        var delayed=new RecoveryStore(Connection(delayedPath),fixture,hash);Init(delayed);
        Need(delayed.ChangeSimulation(new(Id(),"advance",null,40,0,0,true,null),actor).status==200,"L11_MOVE");
        var pause=Action("delay",40) with{reason="Fictional lane delay"};
        Need(delayed.ChangeMultiStop(pause,actor).status==200&&delayed.ChangeMultiStop(pause,actor).outcome=="already_committed"&&delayed.ChangeMultiStop(pause with{reason="Changed"},actor).status==409,"L11_DELAY_REPLAY");
        var held=delayed.ReadSimulation().multiRoutes!.Single();
        Need(held.pausedTick==40&&held.dueTick==80&&held.distanceMetres==20000&&held.movingMinutes==40,"L11_PAUSED");
        Need(delayed.ChangeSimulation(new(Id(),"advance",null,100,0,40,true,null),actor).status==200,"L11_ADVANCE_HELD");
        var resumedStore=new RecoveryStore(Connection(delayedPath),fixture,hash);Init(resumedStore);
        var still= resumedStore.ReadSimulation().multiRoutes!.Single();
        Need(still.pausedTick==40&&still.stage=="Outbound"&&still.distanceMetres==held.distanceMetres&&still.accruedFuelCents==held.accruedFuelCents&&still.stops.Sum(s=>s.dispatched)==30&&still.stops.All(s=>s.delivered==0),"L11_REOPEN_HELD");
        Need(resumedStore.ChangeMultiStop(Action("resume",40),actor).status==409,"L11_STALE_RESUME");
        var resume=Action("resume",140);
        Need(resumedStore.ChangeMultiStop(resume,actor).status==200&&resumedStore.ChangeMultiStop(resume,actor).outcome=="already_committed","L11_RESUME_REPLAY");
        Need(resumedStore.ReadSimulation().multiRoutes!.Single().dueTick==180,"L11_SHIFT_DUE");
        Need(resumedStore.ChangeSimulation(new(Id(),"advance",null,40,0,140,true,null),actor).status==200,"L11_ARRIVE");
        var arrived=resumedStore.ReadSimulation().multiRoutes!.Single();
        Need(arrived.stage=="At stop"&&arrived.currentStop==1&&arrived.pausedTick is null&&arrived.distanceMetres==40000&&arrived.movingMinutes==80&&arrived.stops.All(s=>s.delivered==0),"L11_ARRIVAL_PARITY");
        Console.WriteLine("P5_SCALE_PASS L11_TWO_STOP_DELAY_REOPEN_RESUME");
        // Isolated continuation after first arrival. Two incidents on one route, with
        // partial first-stop delivery before the replacement and no stock transfer on handover.
        var recoveryPath=Path.Combine(dir,"multi-recovery.db");
        using(var source=new SqliteConnection(Connection(delayedPath)))using(var dest=new SqliteConnection(new SqliteConnectionStringBuilder{DataSource=recoveryPath,Pooling=false,ForeignKeys=true}.ToString())){
            source.Open();dest.Open();source.BackupDatabase(dest);
        }
        var recovery=new RecoveryStore(Connection(recoveryPath),fixture,hash);Init(recovery);
        var original=arrived.vehicle;
        Need(recovery.ChangeMultiStop(Action("deliver",180,1,16),actor).status==200&&recovery.ChangeMultiStop(Action("leave",180),actor).status==200,"L12_FIRST_STOP");
        Need(recovery.ChangeSimulation(new(Id(),"advance",null,20,0,180,true,null),actor).status==200,"L12_MOVE");
        var breakdown=Action("breakdown",200) with{reason="Engine fault"};
        Need(recovery.ChangeMultiStop(breakdown,actor).status==200&&recovery.ChangeMultiStop(breakdown,actor).outcome=="already_committed","L12_BREAKDOWN_REPLAY");
        var broken=recovery.ReadSimulation().multiRoutes!.Single();
        Need(broken.breakdownState=="Repair required"&&broken.pausedTick==200&&recovery.ReadResources().vehicles.Single(v=>v.id==original).availability=="Maintenance"&&recovery.ReadAnalytics().openBreakdowns==1,"L12_BREAKDOWN");
        Need(recovery.ChangeResource(new("maintenance_complete",original,"Bypass",null)).status==409&&recovery.ChangeMultiStop(Action("resume",200),actor).status==409,"L12_GUARDS");
        Need(recovery.ChangeSimulation(new(Id(),"advance",null,30,0,200,true,null),actor).status==200,"L12_PAUSE");
        Need(recovery.ChangeMultiStop(Action("repair",230) with{reason="Inspection passed"},actor).status==200,"L12_REPAIR");
        Need(recovery.ReadSimulation().multiRoutes!.Single().breakdownState=="Cleared for rescreening"&&recovery.ReadResources().vehicles.Single(v=>v.id==original).availability=="Unavailable","L12_STILL_HELD");
        Need(recovery.ChangeMultiStop(Action("resume",230),actor).status==200,"L12_RESUME");
        Need(recovery.ReadSimulation().multiRoutes!.Single().dueTick==350&&recovery.ReadResources().vehicles.Single(v=>v.id==original).availability=="Available","L12_RESUME_DUE");
        Need(recovery.ChangeSimulation(new(Id(),"advance",null,10,0,230,true,null),actor).status==200,"L12_MOVE_AGAIN");
        Need(recovery.ChangeMultiStop(Action("breakdown",240) with{reason="Second fault"},actor).status==200,"L12_SECOND_BREAKDOWN");
        var beforeSwap=recovery.ReadSimulation().multiRoutes!.Single();
        var recoveryResources=recovery.ReadResources().vehicles;
        var originalResource=recoveryResources.Single(v=>v.id==original);
        Need(originalResource.facilityId==beforeSwap.facility&&originalResource.facility!=originalResource.facilityId,"L12_STABLE_FACILITY_ID");
        var replacementCandidates=recoveryResources.Where(v=>v.id!=original&&v.facilityId==beforeSwap.facility&&v.category=="Truck"&&v.eligible).ToArray();
        Need(replacementCandidates.Length>0&&replacementCandidates.All(v=>v.facility==originalResource.facility),"L12_REPLACEMENT_CANDIDATES");
        var replacement=replacementCandidates[0].id;
        var transfer=Action("handover",270) with{replacement=replacement,cases=14,reason="Cargo and inspection confirmed"};
        Need(recovery.ChangeSimulation(new(Id(),"advance",null,30,0,240,true,null),actor).status==200,"L12_SECOND_PAUSE");
        var reopenedRecovery=new RecoveryStore(Connection(recoveryPath),fixture,hash);Init(reopenedRecovery);
        Need(reopenedRecovery.ChangeMultiStop(transfer with{cases=13},actor).status==409&&reopenedRecovery.ChangeMultiStop(transfer with{replacement=original},actor).status==409,"L12_HANDOVER_GUARDS");
        Need(reopenedRecovery.ChangeMultiStop(transfer,actor).status==200&&reopenedRecovery.ChangeMultiStop(transfer,actor).outcome=="already_committed"&&reopenedRecovery.ChangeMultiStop(transfer with{reason="Changed"},actor).status==409,"L12_HANDOVER_REPLAY");
        var swapped=reopenedRecovery.ReadSimulation().multiRoutes!.Single();var swapBi=reopenedRecovery.ReadAnalytics();
        Need(swapped.vehicle==replacement&&swapped.originalVehicle==original&&swapped.assignmentVersion==2&&swapped.pausedTick is null&&swapped.breakdownState is null&&swapped.dueTick==380&&swapped.distanceMetres==beforeSwap.distanceMetres&&swapped.accruedFuelCents==beforeSwap.accruedFuelCents&&swapBi.stock.Where(x=>x.custody=="Transit").Sum(x=>x.cases)==14&&swapBi.openBreakdowns==0&&swapBi.fleet.Single(x=>x.id==replacement).booked&&!swapBi.fleet.Single(x=>x.id==original).booked&&reopenedRecovery.ReadResources().vehicles.Single(v=>v.id==original).availability=="Maintenance","L12_HANDOVER_PARITY");
        Need(reopenedRecovery.ChangeResource(new("unavailable",replacement,null,null)).status==409,"L12_REPLACEMENT_BOOKING");
        Need(reopenedRecovery.ChangeSimulation(new(Id(),"advance",null,110,0,270,true,null),actor).status==200&&reopenedRecovery.ReadSimulation().multiRoutes!.Single().stage=="At stop","L12_ARRIVAL");
        Need(reopenedRecovery.ChangeMultiStop(Action("deliver",380,2,10),actor).status==200&&reopenedRecovery.ChangeMultiStop(Action("leave",380),actor).status==200,"L12_SECOND_STOP");
        Need(reopenedRecovery.ChangeSimulation(new(Id(),"advance",null,180,0,380,true,null),actor).status==200&&reopenedRecovery.ChangeMultiStop(Action("return",560,1,4),actor).status==200&&reopenedRecovery.ChangeMultiStop(Action("close",560),actor).status==200,"L12_CLOSE");
        var recovered=reopenedRecovery.ReadSimulation().multiRoutes!.Single();var recoveredBi=reopenedRecovery.ReadAnalytics();
        Need(recovered.stage=="Closed"&&recovered.movingMinutes==400&&recovered.distanceMetres==310000&&recovered.accruedFuelCents==218240&&recovered.stops.Sum(s=>s.delivered)==26&&recovered.stops.Sum(s=>s.returned)==4&&recoveredBi.stock.Sum(s=>s.cases)==2660&&recoveredBi.stock.Where(s=>s.custody=="Transit").Sum(s=>s.cases)==0&&!recoveredBi.fleet.Single(x=>x.id==replacement).booked&&reopenedRecovery.CreateOperationalBackup(Connection(recoveryPath),fixture,hash).status=="verified","L12_CLOSE_PARITY");
        Console.WriteLine("P5_SCALE_PASS L12_TWO_STOP_BREAKDOWN_REPAIR_HANDOVER");

        // Exceed the 150-order cap and ensure every omitted case remains visible.
        var limitPath=Path.Combine(dir,"limited.db");
        using(var source=new SqliteConnection(connection))using(var dest=new SqliteConnection(new SqliteConnectionStringBuilder{DataSource=limitPath,Pooling=false,ForeignKeys=true}.ToString())){
            source.Open();dest.Open();source.BackupDatabase(dest);
        }
        var limitedStore=new RecoveryStore(Connection(limitPath),fixture,hash);limitedStore.Initialise(false);
        for(int i=0;i<35;i++){
            var site=(i%8+1).ToString("D3",CultureInfo.InvariantCulture);var order=Id();
            Need(limitedStore.ChangePlanning(new("create_order",order,"NAT-CUS-"+site,"LOT-003","NAT-LOC-"+site,1,null,null,null,null,start,end,0,0,0)).status==200,"L07_EXTRA_ORDER");
        }
        var limited=limitedStore.Optimise(new(start,end,32,2200,null,null),false);
        Need(limited.status==200&&limited.result is not null,"L07_PREVIEW");
        foreach(var a in new[]{limited.result!.baseline,limited.result!.optimised})
            Need(a.bounded&&a.trips.Length<=150&&a.servedCases+a.unservedCases==895&&a.unserved.Any(x=>x.reason.Contains("limit",StringComparison.OrdinalIgnoreCase)),"L07_EXPLICIT_LIMIT");
        Need(limitedStore.ReadPlanning().plans.Length==0,"L07_NO_WRITE");
        Console.WriteLine("P5_SCALE_PASS L07_EXPLICIT_SEARCH_LIMIT");
        timer.Restart();
        foreach(var x in pairs){
            var a=new PlanningAction("publish",x.plan,null,null,null,5,x.order,x.truck,x.driver,null,start,tripEnd,80,32,2200);
            Need(store.ChangePlanning(a).status==200,"L03_PUBLISH");
            Need(store.ChangeSimulation(new(Id(),"start",x.plan,0,5,0,true,null),actor).status==200,"L03_START");
        }
        var active=store.ReadSimulation();
        Need(active.journeys.Length==100&&active.journeys.All(x=>x.stage=="Outbound"&&x.dispatched==5)&&active.journeys.Select(x=>x.vehicle).Distinct().Count()==100&&active.journeys.Select(x=>x.driver).Distinct().Count()==100,"L03_ACTIVE_PARITY");
        Need(store.ReadAnalytics().stock.Where(x=>x.custody=="Transit").Sum(x=>x.cases)==500,"L03_CUSTODY");
        Console.WriteLine(FormattableString.Invariant($"P5_SCALE_METRIC publish_start_ms={timer.Elapsed.TotalMilliseconds:F2} active=100"));
        Console.WriteLine("P5_SCALE_PASS L03_100_CONCURRENT_JOURNEYS");
        // Snapshot at tick zero through SQLite online backup, not copying a live file.
        var alternate=Path.Combine(dir,"partition.db");
        using(var source=new SqliteConnection(connection))using(var dest=new SqliteConnection(new SqliteConnectionStringBuilder{DataSource=alternate,Pooling=false,ForeignKeys=true}.ToString())){
            source.Open();dest.Open();source.BackupDatabase(dest);
        }
        var clone=new RecoveryStore(Connection(alternate),fixture,hash);clone.Initialise(false);
        var samples=new List<double>();
        for(int tick=0;tick<60;tick++){
            timer.Restart();
            Need(store.ChangeSimulation(new(Id(),"advance",null,1,0,tick,true,null),actor).status==200,"L04_ADVANCE");
            samples.Add(timer.Elapsed.TotalMilliseconds);
        }
        Need(clone.ChangeSimulation(new(Id(),"advance",null,60,0,0,true,null),actor).status==200,"L04_BATCH_ADVANCE");
        var one=store.ReadSimulation();var sixty=clone.ReadSimulation();
        Need(one.tick==60&&sixty.tick==60&&one.journeys.SequenceEqual(sixty.journeys)&&one.journeys.All(x=>x.telemetry?.movingMinutes==60&&x.telemetry.distanceMetres==30000&&x.telemetry.fuelMillilitres==9600&&x.telemetry.fuelCostCents==21120),"L04_PARTITION_PARITY");
        samples.Sort();var p95=samples[(int)Math.Ceiling(samples.Count*.95)-1];
        Console.WriteLine(FormattableString.Invariant($"P5_SCALE_METRIC advance_samples=60 p95_service_ms={p95:F2} max_service_ms={samples[^1]:F2} total_service_ms={samples.Sum():F2}"));
        Console.WriteLine("P5_SCALE_PASS L04_100_JOURNEY_CLOCK_PARTITION_PARITY");
        // Complete actual custody and movement through normal service operations.
        void Commit(string kind,string? plan,int tick,int cases=0,int minutes=0)=>Need(store.ChangeSimulation(new(Id(),kind,plan,minutes,cases,tick,true,null),actor).status==200,"L05_"+kind);
        Commit("advance",null,60,minutes:20);
        Need(store.ReadSimulation().journeys.All(x=>x.stage=="At customer"&&x.delivered==0),"L05_ARRIVAL_NOT_DELIVERY");
        foreach(var x in pairs){Commit("deliver",x.plan,80,5);Commit("leave",x.plan,80);}
        Commit("advance",null,80,minutes:80);
        foreach(var x in pairs)Commit("close",x.plan,160);
        var bi=store.ReadAnalytics();
        Need(bi.orders.Sum(x=>x.requested)==860&&bi.orders.Sum(x=>x.delivered)==500&&bi.orders.Sum(x=>x.reserved)==360&&bi.stock.Sum(x=>x.cases)==2660&&bi.stock.Where(x=>x.custody=="Transit").Sum(x=>x.cases)==0&&bi.stock.Where(x=>x.custody=="Customer").Sum(x=>x.cases)==500,"L05_CUSTODY_RECONCILIATION");
        Need(bi.trips.Length==100&&bi.trips.All(x=>x.closed&&x.distanceMetres==80000&&x.fuelMl==25600&&x.fuelCents==56320),"L05_TELEMETRY_RECONCILIATION");
        var reopened=new RecoveryStore(connection,fixture,hash);Init(reopened);
        var after=reopened.ReadAnalytics();
        Need(after.orders.SequenceEqual(bi.orders)&&after.trips.SequenceEqual(bi.trips)&&after.stock.SequenceEqual(bi.stock)&&reopened.ReadSimulation().tick==160,"L05_REOPEN");
        var backup=reopened.CreateOperationalBackup(connection,fixture,hash);
        Need(backup.status=="verified"&&backup.rows>0,"L05_BACKUP");
        Console.WriteLine("P5_SCALE_PASS L05_CLOSURE_ANALYTICS_REOPEN_BACKUP");
        Console.WriteLine("P5_SCALE_TOTAL groups=12 physical=NOT_RUN browser_scale=NOT_RUN independent_process=NOT_RUN");
    }
}
