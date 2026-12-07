// D222 bounded fictional read-only fleet reference data. No production adoption.
using Microsoft.Data.Sqlite;

internal sealed record VehicleRef(string id,string name,string category,string capability,int payloadKg,bool active,string availability);
internal sealed record FleetData(string workspace,VehicleRef[] vehicles);

internal sealed partial class RecoveryStore
{
    static readonly FleetData[] FleetSeed=[
        new("W1",[
            new("VEH-01","Fictional Atlas Truck","Truck","General freight",16000,true,"Available"),
            new("VEH-02","Fictional Cedar Trailer","Trailer","Dry freight",28000,true,"Unavailable"),
            new("VEH-03","Fictional Birch Van","Commercial van","Small deliveries",1200,false,"Inactive"),
            new("VEH-04","Fictional Maple Truck","Truck","General freight",8000,true,"Maintenance")
        ]),
        new("W2",[new("VEH-01","Fictional Restricted Truck","Truck","General freight",9000,true,"Available")])
    ];
    static readonly VehicleRef RecoverySpare=new("VEH-05","Fictional Atlas Spare","Truck","General freight",16000,true,"Available");
    // A separate additive schema version leaves the recovery and directory versions intact.
    // No automatic migration or creation against any existing database.
    static void CreateFleet(SqliteConnection c,SqliteTransaction t)
    {
        Exec(c,t,@"CREATE TABLE p_fleet_schema_history(version INTEGER PRIMARY KEY,migration TEXT NOT NULL);
CREATE TABLE p_vehicle(workspace TEXT NOT NULL REFERENCES p_directory_workspace(id),id TEXT NOT NULL,name TEXT NOT NULL,
category TEXT NOT NULL CHECK(category IN ('Truck','Trailer','Commercial van')),capability TEXT NOT NULL CHECK(length(trim(capability))>0),
payload_kg INTEGER NOT NULL CHECK(typeof(payload_kg)='integer' AND payload_kg>0),
active INTEGER NOT NULL CHECK(active IN (0,1)),
availability TEXT NOT NULL CHECK(availability IN ('Available','Unavailable','Maintenance','Inactive')),
PRIMARY KEY(workspace,id),CHECK(length(trim(id))>0 AND length(trim(name))>0),
CHECK((active=0 AND availability='Inactive') OR (active=1 AND availability<>'Inactive')));
INSERT INTO p_fleet_schema_history VALUES(1,'fleet-v1');");
        foreach(var scope in FleetSeed)
            foreach(var v in scope.vehicles)
                Exec(c,t,"INSERT INTO p_vehicle VALUES($p0,$p1,$p2,$p3,$p4,$p5,$p6,$p7)",
                    scope.workspace,v.id,v.name,v.category,v.capability,v.payloadKg,v.active?1:0,v.availability);
        VerifyFleet(c,t);
    }
    static FleetData ReadFleetRows(SqliteConnection c,SqliteTransaction t,string workspace)
    {
        var vehicles=new List<VehicleRef>();
        using(var cmd=Command(c,t,"SELECT id,name,category,capability,payload_kg,active,availability FROM p_vehicle WHERE workspace=$p0 ORDER BY id",workspace))
        using(var r=cmd.ExecuteReader())while(r.Read())vehicles.Add(new(r.GetString(0),r.GetString(1),r.GetString(2),r.GetString(3),r.GetInt32(4),r.GetInt64(5)==1,r.GetString(6)));
        return new(workspace,vehicles.ToArray());
    }
    static void VerifyFleet(SqliteConnection c,SqliteTransaction t)
    {
        Need(Num(c,t,"SELECT count(*) FROM sqlite_master WHERE type='table' AND name='p_fleet_schema_history'")==1,"FLEET_SCHEMA_MISSING");
        Need(Num(c,t,"SELECT count(*) FROM p_fleet_schema_history")==1&&
             Num(c,t,"SELECT count(*) FROM p_fleet_schema_history WHERE version=1 AND migration='fleet-v1'")==1,"FLEET_SCHEMA_VERSION");
        var expanded=Num(c,t,"SELECT count(*) FROM sqlite_master WHERE type='table' AND name='p_ops_recovery_fleet_version'")==1;
        if(expanded)Need(Num(c,t,"SELECT count(*) FROM p_ops_recovery_fleet_version WHERE version=1")==1,"RECOVERY_FLEET_VERSION");
        var national=NationalInstalled(c,t);var scale=NationalScaleInstalled(c,t);
        Need(Num(c,t,"SELECT count(*) FROM p_vehicle")== (expanded?6:5)+(national?NationalSites.Length*2:0)+(scale?ScaleTruckCount:0),"FLEET_COUNTS");
        foreach(var expected in FleetSeed){
            var vehicles=expanded&&expected.workspace=="W1"?expected.vehicles.Append(RecoverySpare):expected.vehicles.AsEnumerable();
            if(national&&expected.workspace=="W1")vehicles=vehicles.Concat(NationalTrucks());
            if(scale&&expected.workspace=="W1")vehicles=vehicles.Concat(ScaleTrucks());
            Need(ReadFleetRows(c,t,expected.workspace).vehicles.SequenceEqual(vehicles.OrderBy(x=>x.id,StringComparer.Ordinal)),"FLEET_FIXTURE");
        }
    }
    internal FleetData ReadFleet(string workspace)
    {
        Need(workspace is "W1" or "W2","FLEET_SCOPE");
        using var c=Open();using var t=c.BeginTransaction(deferred:true);
        VerifyFleet(c,t);var data=ReadFleetRows(c,t,workspace);
        if(workspace=="W1"&&Num(c,t,"SELECT count(*) FROM sqlite_master WHERE type='table' AND name='p_ops_resource_version'")==1)
            data=new(workspace,data.vehicles.Select(v=>v with {availability=Scalar(c,t,"SELECT availability FROM p_ops_vehicle WHERE workspace='W1' AND id=$p0",v.id)}).ToArray());
        t.Commit();return data;
    }
}
