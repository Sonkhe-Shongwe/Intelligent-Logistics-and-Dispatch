using Microsoft.Data.Sqlite;
using System.Globalization;

internal sealed partial class RecoveryStore
{
    // 20 existing powered assets (19 trucks and one inactive van), 22 employees.
    // Add 130 powered trucks and 428 fictional employees, preserving all earlier records.
    const int ScaleTruckCount=130,ScaleEmployeeCount=428;
    static string ScaleId(string type,int n)=>"SCL-"+type+"-"+n.ToString("D3",CultureInfo.InvariantCulture);
    static VehicleRef[] ScaleTrucks()=>Enumerable.Range(1,ScaleTruckCount).Select(i=>new VehicleRef(ScaleId("TRK",i),"Fictional Scale Truck "+i.ToString("D3",CultureInfo.InvariantCulture),"Truck","General freight",16000,true,"Available")).ToArray();
    static EmployeeRef[] ScaleEmployees()=>Enumerable.Range(1,ScaleEmployeeCount).Select(i=>new EmployeeRef(ScaleId("EMP",i),"Fictional Scale Employee "+i.ToString("D3",CultureInfo.InvariantCulture),i<=ScaleTruckCount?"Driver":(i%3==0?"Operations":i%3==1?"Dispatch":"Warehouse"),true)).ToArray();
    static bool ScaleTruck(string id)=>id.StartsWith("SCL-TRK-",StringComparison.Ordinal)&&id.Length==11&&int.TryParse(id.AsSpan(8),NumberStyles.None,CultureInfo.InvariantCulture,out var i)&&i>=1&&i<=ScaleTruckCount&&id==ScaleId("TRK",i);
    static bool NationalScaleInstalled(SqliteConnection c,SqliteTransaction t)
    {
        if(Num(c,t,"SELECT count(*) FROM sqlite_master WHERE type='table' AND name='p_nat_scale_version'")==0)return false;
        Need(Num(c,t,"SELECT count(*) FROM p_nat_scale_version WHERE version=1")==1&&NationalInstalled(c,t),"NATIONAL_SCALE_VERSION");
        return true;
    }
    internal void InitialiseNationalScale()
    {
        using var c=Open();using var t=c.BeginTransaction(deferred:false);
        if(NationalScaleInstalled(c,t)){t.Commit();return;}
        Need(NationalInstalled(c,t),"NATIONAL_SCALE_REQUIRES_BASE");
        Exec(c,t,"CREATE TABLE p_nat_scale_version(version INTEGER PRIMARY KEY CHECK(version=1),seed_utc TEXT NOT NULL)");
        var day=DateTime.UtcNow.Date.AddDays(1);
        string At(int h)=>day.AddHours(h).ToString("yyyy-MM-dd'T'HH:mm:ss.fff'Z'",CultureInfo.InvariantCulture);
        var trucks=ScaleTrucks();var employees=ScaleEmployees();
        for(int i=0;i<employees.Length;i++){
            var e=employees[i];
            Exec(c,t,"INSERT INTO p_employee VALUES('W1',$p0,$p1,$p2,1)",e.id,e.name,e.role);
            if(i>=trucks.Length)continue;
            var v=trucks[i];var facility=NationalId("FAC",i%NationalSites.Length+1);
            Exec(c,t,"INSERT INTO p_vehicle VALUES('W1',$p0,$p1,'Truck','General freight',16000,1,'Available')",v.id,v.name);
            Exec(c,t,"INSERT INTO p_ops_vehicle VALUES('W1',$p0,$p1,'Available',NULL)",v.id,facility);
            Exec(c,t,"INSERT INTO p_ops_driver VALUES('W1',$p0,$p1,'Fictional heavy vehicle','2035-12-31',1)",e.id,facility);
            Exec(c,t,"INSERT INTO p_ops_shift VALUES($p0,'W1',$p1,$p2,$p3)",FixtureGuid(19003,i+1),e.id,At(6),At(14));
        }
        Exec(c,t,"INSERT INTO p_nat_scale_version VALUES(1,$p0)",At(0));
        VerifyDirectory(c,t);VerifyFleet(c,t);VerifyCustomers(c,t);
        Need(Num(c,t,"SELECT count(*) FROM pragma_foreign_key_check")==0,"NATIONAL_SCALE_FOREIGN_KEYS");
        t.Commit();
    }
}
