// D221 bounded fictional read-only operations directory. No production adoption.
using Microsoft.Data.Sqlite;

internal sealed record FacilityRef(string id,string name,string province,string region,bool factory,bool distributionCentre,bool active,double? latitude,double? longitude);
internal sealed record EmployeeRef(string id,string name,string role,bool active);
internal sealed record DirectoryData(string workspace,FacilityRef[] facilities,EmployeeRef[] employees);

internal sealed partial class RecoveryStore
{
    // Independent additive schema version; never silently migrate an existing database.
    static readonly DirectoryData[] DirectorySeed=[
        new("W1",[
            new("FAC-01","Fictional Atlas Works","Gauteng","Central",true,true,true,-26.1,28.0),
            new("FAC-02","Fictional Cedar Depot","Mpumalanga","East",false,true,false,null,null)
        ],[
            new("EMP-01","Fictional Employee 01","Operations",true),
            new("EMP-02","Fictional Employee 02","Dispatch",true),
            new("EMP-03","Fictional Employee 03","Warehouse",false)
        ]),
        new("W2",[new("FAC-01","Fictional Restricted Depot","Limpopo","North",false,true,true,null,null)],
            [new("EMP-01","Fictional Restricted Employee","Operations",true)])
    ];
    static void CreateDirectory(SqliteConnection c,SqliteTransaction t)
    {
        Exec(c,t,@"CREATE TABLE p_directory_schema_history(version INTEGER PRIMARY KEY,migration TEXT NOT NULL);
CREATE TABLE p_directory_workspace(id TEXT PRIMARY KEY NOT NULL CHECK(id IN ('W1','W2')));
CREATE TABLE p_facility(workspace TEXT NOT NULL REFERENCES p_directory_workspace(id),id TEXT NOT NULL,name TEXT NOT NULL,
province TEXT NOT NULL,region TEXT NOT NULL,factory INTEGER NOT NULL CHECK(factory IN (0,1)),
distribution_centre INTEGER NOT NULL CHECK(distribution_centre IN (0,1)),active INTEGER NOT NULL CHECK(active IN (0,1)),
latitude REAL,longitude REAL,PRIMARY KEY(workspace,id),CHECK(factory=1 OR distribution_centre=1),
CHECK((latitude IS NULL AND longitude IS NULL) OR (latitude IS NOT NULL AND longitude IS NOT NULL AND latitude BETWEEN -90 AND 90 AND longitude BETWEEN -180 AND 180)));
CREATE TABLE p_employee(workspace TEXT NOT NULL REFERENCES p_directory_workspace(id),id TEXT NOT NULL,name TEXT NOT NULL,
role TEXT NOT NULL,active INTEGER NOT NULL CHECK(active IN (0,1)),PRIMARY KEY(workspace,id));
INSERT INTO p_directory_schema_history VALUES(1,'directory-v1');");
        foreach(var scope in DirectorySeed){
            Exec(c,t,"INSERT INTO p_directory_workspace VALUES($p0)",scope.workspace);
            foreach(var f in scope.facilities)
                Exec(c,t,"INSERT INTO p_facility VALUES($p0,$p1,$p2,$p3,$p4,$p5,$p6,$p7,$p8,$p9)",
                     scope.workspace,f.id,f.name,f.province,f.region,f.factory?1:0,f.distributionCentre?1:0,f.active?1:0,
                     (object?)f.latitude??DBNull.Value,(object?)f.longitude??DBNull.Value);
            foreach(var e in scope.employees)
                Exec(c,t,"INSERT INTO p_employee VALUES($p0,$p1,$p2,$p3,$p4)",scope.workspace,e.id,e.name,e.role,e.active?1:0);
        }
        VerifyDirectory(c,t);
    }
    static DirectoryData ReadDirectoryRows(SqliteConnection c,SqliteTransaction t,string workspace)
    {
        var facilities=new List<FacilityRef>();var employees=new List<EmployeeRef>();
        using(var cmd=Command(c,t,"SELECT id,name,province,region,factory,distribution_centre,active,latitude,longitude FROM p_facility WHERE workspace=$p0 ORDER BY id",workspace))
        using(var r=cmd.ExecuteReader())while(r.Read())facilities.Add(new(r.GetString(0),r.GetString(1),r.GetString(2),r.GetString(3),
            r.GetInt64(4)==1,r.GetInt64(5)==1,r.GetInt64(6)==1,r.IsDBNull(7)?null:r.GetDouble(7),r.IsDBNull(8)?null:r.GetDouble(8)));
        using(var cmd=Command(c,t,"SELECT id,name,role,active FROM p_employee WHERE workspace=$p0 ORDER BY id",workspace))
        using(var r=cmd.ExecuteReader())while(r.Read())employees.Add(new(r.GetString(0),r.GetString(1),r.GetString(2),r.GetInt64(3)==1));
        return new(workspace,facilities.ToArray(),employees.ToArray());
    }
    static void VerifyDirectory(SqliteConnection c,SqliteTransaction t)
    {
        // The ordinary operational host adds a versioned facility; old proof fixtures stay exact.
        var expanded=Num(c,t,"SELECT count(*) FROM sqlite_master WHERE type='table' AND name='p_inv_network_version'")==1;
        if(expanded)Need(Num(c,t,"SELECT count(*) FROM p_inv_network_version WHERE version=1")==1,"NETWORK_VERSION");
        var resources=Num(c,t,"SELECT count(*) FROM sqlite_master WHERE type='table' AND name='p_ops_resource_version'")==1;
        var national=NationalInstalled(c,t);var scale=NationalScaleInstalled(c,t);
        Need(Num(c,t,"SELECT count(*) FROM sqlite_master WHERE type='table' AND name='p_directory_schema_history'")==1,"DIRECTORY_SCHEMA_MISSING");
        Need(Num(c,t,"SELECT count(*) FROM p_directory_schema_history")==1&&
             Num(c,t,"SELECT count(*) FROM p_directory_schema_history WHERE version=1 AND migration='directory-v1'")==1,"DIRECTORY_SCHEMA_VERSION");
        Need(Num(c,t,"SELECT count(*) FROM p_directory_workspace")==2&&
             Num(c,t,"SELECT count(*) FROM p_facility")== (expanded?4:3)+(national?NationalSites.Length:0)&&Num(c,t,"SELECT count(*) FROM p_employee")== (resources?7:4)+(national?NationalSites.Length*2:0)+(scale?ScaleEmployeeCount:0),"DIRECTORY_COUNTS");
        foreach(var expected in DirectorySeed){
            Need(Num(c,t,"SELECT count(*) FROM p_directory_workspace WHERE id=$p0",expected.workspace)==1,"DIRECTORY_SCOPE");
            var actual=ReadDirectoryRows(c,t,expected.workspace);
            var expectedFacilities=expanded&&expected.workspace=="W1"?expected.facilities.Append(NetworkFacility):expected.facilities.AsEnumerable();
            var expectedEmployees=resources&&expected.workspace=="W1"?expected.employees.Concat(OperationalDrivers):expected.employees.AsEnumerable();
            if(national&&expected.workspace=="W1"){expectedFacilities=expectedFacilities.Concat(NationalFacilities());expectedEmployees=expectedEmployees.Concat(NationalDrivers());}
            if(scale&&expected.workspace=="W1")expectedEmployees=expectedEmployees.Concat(ScaleEmployees());
            Need(actual.facilities.SequenceEqual(expectedFacilities.OrderBy(x=>x.id,StringComparer.Ordinal))&&actual.employees.SequenceEqual(expectedEmployees.OrderBy(x=>x.id,StringComparer.Ordinal)),"DIRECTORY_FIXTURE");
        }
    }
    internal DirectoryData ReadDirectory(string workspace)
    {
        Need(workspace is "W1" or "W2","DIRECTORY_SCOPE");
        using var c=Open();using var t=c.BeginTransaction(deferred:true);
        VerifyDirectory(c,t);var data=ReadDirectoryRows(c,t,workspace);t.Commit();return data;
    }
}
