using Microsoft.Data.Sqlite;

internal sealed record OperationalVehicle(string id,string name,string category,int payloadKg,string facility,string availability,int? odometerKm,bool eligible,string reason,string facilityId);
internal sealed record OperationalDriver(string id,string name,string facility,string credential,string expiry,bool onDuty,bool eligible,string reason,string facilityId);
internal sealed record MaintenanceEntry(string id,string vehicle,string description,string openedUtc,string? closedUtc);
internal sealed record ResourceData(OperationalVehicle[] vehicles,OperationalDriver[] drivers,MaintenanceEntry[] maintenance);
internal sealed record ResourceAction(string? kind,string? target,string? description,bool? onDuty);

internal sealed partial class RecoveryStore
{
    static readonly EmployeeRef[] OperationalDrivers=[
        new("EMP-04","Fictional Driver 04","Driver",true),
        new("EMP-05","Fictional Driver 05","Driver",true),
        new("EMP-06","Fictional Driver 06","Driver",true)
    ];

    internal void InitialiseResources()
    {
        using var c=Open();using var t=c.BeginTransaction(deferred:false);
        if(Num(c,t,"SELECT count(*) FROM sqlite_master WHERE type='table' AND name='p_ops_resource_version'")==0){
            Exec(c,t,@"
CREATE TABLE p_ops_resource_version(version INTEGER PRIMARY KEY CHECK(version=1));
CREATE TABLE p_ops_vehicle(
 workspace TEXT NOT NULL CHECK(workspace='W1'),id TEXT NOT NULL,facility TEXT NOT NULL,
 availability TEXT NOT NULL CHECK(availability IN ('Available','Unavailable','Maintenance','Inactive')),
 odometer_km INTEGER CHECK(odometer_km>=0),PRIMARY KEY(workspace,id),
 FOREIGN KEY(workspace,id) REFERENCES p_vehicle(workspace,id),
 FOREIGN KEY(workspace,facility) REFERENCES p_facility(workspace,id));
CREATE TABLE p_ops_driver(
 workspace TEXT NOT NULL CHECK(workspace='W1'),id TEXT NOT NULL,facility TEXT NOT NULL,
 credential TEXT NOT NULL,expiry TEXT NOT NULL,on_duty INTEGER NOT NULL CHECK(on_duty IN(0,1)),
 PRIMARY KEY(workspace,id),FOREIGN KEY(workspace,id) REFERENCES p_employee(workspace,id),
 FOREIGN KEY(workspace,facility) REFERENCES p_facility(workspace,id));
CREATE TABLE p_ops_maintenance(
 id TEXT PRIMARY KEY NOT NULL,workspace TEXT NOT NULL CHECK(workspace='W1'),vehicle TEXT NOT NULL,
 description TEXT NOT NULL,opened_utc TEXT NOT NULL,closed_utc TEXT,
 FOREIGN KEY(workspace,vehicle) REFERENCES p_ops_vehicle(workspace,id));
CREATE UNIQUE INDEX p_ops_one_open_maintenance ON p_ops_maintenance(workspace,vehicle) WHERE closed_utc IS NULL;
INSERT INTO p_ops_vehicle VALUES
 ('W1','VEH-01','FAC-01','Available',NULL),
 ('W1','VEH-02','FAC-01','Unavailable',NULL),
 ('W1','VEH-03','FAC-02','Inactive',NULL),
 ('W1','VEH-04','FAC-03','Maintenance',NULL);
INSERT INTO p_employee VALUES
 ('W1','EMP-04','Fictional Driver 04','Driver',1),
 ('W1','EMP-05','Fictional Driver 05','Driver',1),
 ('W1','EMP-06','Fictional Driver 06','Driver',1);
INSERT INTO p_ops_driver VALUES
 ('W1','EMP-04','FAC-01','Fictional heavy vehicle','2035-12-31',1),
 ('W1','EMP-05','FAC-03','Fictional heavy vehicle','2025-12-31',1),
 ('W1','EMP-06','FAC-03','Fictional heavy vehicle','2035-12-31',0);
INSERT INTO p_ops_resource_version VALUES(1);");
            Exec(c,t,@"INSERT INTO p_ops_maintenance VALUES('MAINT-OPEN-001','W1','VEH-04','Initial fictional maintenance inspection',$p0,NULL)",DateTimeOffset.UtcNow.ToString("o"));
        }
        Need(Num(c,t,"SELECT count(*) FROM p_ops_resource_version WHERE version=1")==1,"RESOURCE_VERSION");
        if(Num(c,t,"SELECT count(*) FROM sqlite_master WHERE type='table' AND name='p_ops_recovery_fleet_version'")==0){
            Exec(c,t,"CREATE TABLE p_ops_recovery_fleet_version(version INTEGER PRIMARY KEY CHECK(version=1))");
            var v=RecoverySpare;
            Exec(c,t,"INSERT INTO p_vehicle VALUES('W1',$p0,$p1,$p2,$p3,$p4,1,'Available')",v.id,v.name,v.category,v.capability,v.payloadKg);
            Exec(c,t,"INSERT INTO p_ops_vehicle VALUES('W1',$p0,'FAC-01','Available',NULL)",v.id);
            Exec(c,t,"INSERT INTO p_ops_recovery_fleet_version VALUES(1)");
        }
        t.Commit();
    }

    internal ResourceData ReadResources()
    {
        using var c=Open();using var t=c.BeginTransaction(deferred:true);
        var vehicles=new List<OperationalVehicle>();var drivers=new List<OperationalDriver>();var maintenance=new List<MaintenanceEntry>();
        using(var cmd=Command(c,t,@"SELECT v.id,v.name,v.category,v.payload_kg,f.name,o.availability,o.odometer_km,v.active,f.active,o.facility
FROM p_ops_vehicle o JOIN p_vehicle v ON v.workspace=o.workspace AND v.id=o.id
JOIN p_facility f ON f.workspace=o.workspace AND f.id=o.facility ORDER BY v.id"))
        using(var row=cmd.ExecuteReader())while(row.Read()){
            var category=row.GetString(2);var availability=row.GetString(5);
            var reason=row.GetInt64(7)==0?"Inactive vehicle":row.GetInt64(8)==0?"Inactive facility":
                availability!="Available"?availability:category=="Trailer"?"Requires compatible powered vehicle":"Available for resource screening";
            vehicles.Add(new(row.GetString(0),row.GetString(1),category,row.GetInt32(3),row.GetString(4),availability,
                row.IsDBNull(6)?null:row.GetInt32(6),row.GetInt64(7)==1&&row.GetInt64(8)==1&&availability=="Available"&&category!="Trailer",reason,row.GetString(9)));
        }
        using(var cmd=Command(c,t,@"SELECT e.id,e.name,f.name,d.credential,d.expiry,d.on_duty,e.active,f.active,d.facility
FROM p_ops_driver d JOIN p_employee e ON e.workspace=d.workspace AND e.id=d.id
JOIN p_facility f ON f.workspace=d.workspace AND f.id=d.facility ORDER BY e.id"))
        using(var row=cmd.ExecuteReader())while(row.Read()){
            var expiry=row.GetString(4);var onDuty=row.GetInt64(5)==1;
            var valid=DateOnly.TryParseExact(expiry,"yyyy-MM-dd",System.Globalization.CultureInfo.InvariantCulture,System.Globalization.DateTimeStyles.None,out var date)
                &&date>=DateOnly.FromDateTime(DateTime.UtcNow);
            var reason=row.GetInt64(6)==0?"Inactive employee":row.GetInt64(7)==0?"Inactive facility":!valid?"Credential expired or unknown":!onDuty?"Off duty":"Available for resource screening";
            drivers.Add(new(row.GetString(0),row.GetString(1),row.GetString(2),row.GetString(3),expiry,onDuty,
                row.GetInt64(6)==1&&row.GetInt64(7)==1&&valid&&onDuty,reason,row.GetString(8)));
        }
        using(var cmd=Command(c,t,"SELECT id,vehicle,description,opened_utc,closed_utc FROM p_ops_maintenance ORDER BY opened_utc DESC,id"))
        using(var row=cmd.ExecuteReader())while(row.Read())maintenance.Add(new(row.GetString(0),row.GetString(1),row.GetString(2),row.GetString(3),row.IsDBNull(4)?null:row.GetString(4)));
        t.Commit();return new(vehicles.ToArray(),drivers.ToArray(),maintenance.ToArray());
    }

    internal (string outcome,int status) ChangeResource(ResourceAction request)
    {
        var target=request.target??"";
        using var c=Open();using var t=c.BeginTransaction(deferred:false);
        if(Num(c,t,@"SELECT count(*) FROM p_sim_breakdown b JOIN p_ops_maintenance m ON m.id=b.maintenance WHERE b.resumed_tick IS NULL AND b.handover_tick IS NULL AND m.vehicle=$p0",target)>0||
           (MultiInstalled(c,t)&&Num(c,t,@"SELECT count(*) FROM p_multi_breakdown b JOIN p_ops_maintenance m ON m.id=b.maintenance WHERE b.resumed_tick IS NULL AND b.handover_tick IS NULL AND m.vehicle=$p0",target)>0))
            return ("simulation_recovery_required",409);
        if(ResourceBooked(c,t,target)&&(request.kind=="maintenance_start"||request.kind=="unavailable"||(request.kind=="duty"&&request.onDuty==false)))return ("resource_booked",409);
        if(request.kind=="duty"){
            if(request.onDuty is null)return ("invalid_input",400);
            if(Num(c,t,@"SELECT count(*) FROM p_ops_driver d JOIN p_employee e ON e.workspace=d.workspace AND e.id=d.id
JOIN p_facility f ON f.workspace=d.workspace AND f.id=d.facility WHERE d.id=$p0 AND e.active=1 AND f.active=1",target)!=1)return ("inactive_or_unknown",409);
            Exec(c,t,"UPDATE p_ops_driver SET on_duty=$p0 WHERE workspace='W1' AND id=$p1",request.onDuty.Value?1:0,target);
        }else if(request.kind is "maintenance_start" or "maintenance_complete" or "available" or "unavailable"){
            if(Num(c,t,@"SELECT count(*) FROM p_ops_vehicle o JOIN p_vehicle v ON v.workspace=o.workspace AND v.id=o.id
JOIN p_facility f ON f.workspace=o.workspace AND f.id=o.facility WHERE o.id=$p0 AND v.active=1 AND f.active=1",target)!=1)return ("inactive_or_unknown",409);
            var state=Scalar(c,t,"SELECT availability FROM p_ops_vehicle WHERE workspace='W1' AND id=$p0",target);
            if(request.kind=="maintenance_start"){
                var description=request.description?.Trim()??"";
                if(description.Length<1||description.Length>200)return ("invalid_input",400);
                if(state=="Maintenance")return ("maintenance_open",409);
                Exec(c,t,"INSERT INTO p_ops_maintenance VALUES($p0,'W1',$p1,$p2,$p3,NULL)",Guid.NewGuid().ToString("D"),target,description,DateTimeOffset.UtcNow.ToString("o"));
                Exec(c,t,"UPDATE p_ops_vehicle SET availability='Maintenance' WHERE workspace='W1' AND id=$p0",target);
            }else if(request.kind=="maintenance_complete"){
                if(state!="Maintenance")return ("no_maintenance",409);
                if(Exec(c,t,"UPDATE p_ops_maintenance SET closed_utc=$p0 WHERE workspace='W1' AND vehicle=$p1 AND closed_utc IS NULL",DateTimeOffset.UtcNow.ToString("o"),target)!=1)return ("no_maintenance",409);
                // Completing inspection does not automatically release the vehicle.
                Exec(c,t,"UPDATE p_ops_vehicle SET availability='Unavailable' WHERE workspace='W1' AND id=$p0",target);
            }else{
                if(state=="Maintenance")return ("maintenance_open",409);
                Exec(c,t,"UPDATE p_ops_vehicle SET availability=$p0 WHERE workspace='W1' AND id=$p1",request.kind=="available"?"Available":"Unavailable",target);
            }
        }else return ("invalid_input",400);
        t.Commit();return ("committed",200);
    }
}
