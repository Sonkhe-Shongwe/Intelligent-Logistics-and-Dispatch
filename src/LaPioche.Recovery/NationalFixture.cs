using Microsoft.Data.Sqlite;
using System.Globalization;

internal sealed partial class RecoveryStore
{
    // Reserved NAT-* namespace, additive, one-time ordinary fictional host migration.
    static readonly (string province,string region,string name)[] NationalSites=[
        ("Eastern Cape","Coastal","Aloe"),("Free State","Central","Acacia"),
        ("KwaZulu-Natal","Coastal","Coral"),("Limpopo","North","Marula"),
        ("Mpumalanga","East","Fern"),("North West","West","Kudu"),
        ("Northern Cape","West","Quartz"),("Western Cape","Coastal","Protea")];
    static string NationalId(string type,int n)=>"NAT-"+type+"-"+n.ToString("D3",CultureInfo.InvariantCulture);
    static FacilityRef[] NationalFacilities()=>NationalSites.Select((s,i)=>new FacilityRef(NationalId("FAC",i+1),"Fictional "+s.name+" Depot",s.province,s.region,false,true,true,null,null)).ToArray();
    static CustomerRef[] NationalCustomers()=>NationalSites.Select((s,i)=>new CustomerRef(NationalId("CUS",i+1),"Fictional "+s.name+" Retail",s.province,s.region,true)).ToArray();
    static EmployeeRef[] NationalDrivers()=>Enumerable.Range(1,NationalSites.Length*2).Select(i=>new EmployeeRef(NationalId("DRV",i),"Fictional National Driver "+i.ToString("D3",CultureInfo.InvariantCulture),"Driver",true)).ToArray();
    static VehicleRef[] NationalTrucks()=>Enumerable.Range(1,NationalSites.Length*2).Select(i=>new VehicleRef(NationalId("TRK",i),"Fictional National Truck "+i.ToString("D3",CultureInfo.InvariantCulture),"Truck","General freight",16000,true,"Available")).ToArray();
    static bool NationalInstalled(SqliteConnection c,SqliteTransaction t)
    {
        if(Num(c,t,"SELECT count(*) FROM sqlite_master WHERE type='table' AND name='p_nat_version'")==0)return false;
        Need(Num(c,t,"SELECT count(*) FROM p_nat_version WHERE version=1")==1,"NATIONAL_VERSION");
        return true;
    }
    static bool NationalTruck(string id)=>NationalTrucks().Any(v=>v.id==id);
    const string NationalLaneSource="Fictional national scenario matrix v1; artificial round-trip distance and duration; not a road route";
    static FictionalLane[] NationalLanes()=>NationalSites.SelectMany((s,i)=>new[]{
        new FictionalLane(NationalId("FAC",i+1),NationalId("CUS",i+1),80+10*i,160+10*i,NationalLaneSource),
        new FictionalLane(NationalId("FAC",i+1),NationalId("CUS",(i+1)%NationalSites.Length+1),300+30*i,360+20*i,NationalLaneSource)
    }).ToArray();
    static FictionalLane[] ActiveLanes(SqliteConnection c,SqliteTransaction t)=>NationalInstalled(c,t)?ScenarioLanes.Concat(NationalLanes()).ToArray():ScenarioLanes;
    static string FixtureGuid(int group,int index)=>new Guid(group*1000+index,0,0,0,0,0,0,0,0,(byte)(index>>8),(byte)index).ToString("D");
    internal void InitialiseNational()
    {
        using var c=Open();using var t=c.BeginTransaction(deferred:false);
        if(NationalInstalled(c,t)){t.Commit();return;}
        Exec(c,t,"CREATE TABLE p_nat_version(version INTEGER PRIMARY KEY CHECK(version=1),seed_utc TEXT NOT NULL)");
        var day=DateTime.UtcNow.Date.AddDays(1);
        string At(int hours)=>day.AddHours(hours).ToString("yyyy-MM-dd'T'HH:mm:ss.fff'Z'",CultureInfo.InvariantCulture);
        var facilities=NationalFacilities();var customers=NationalCustomers();var drivers=NationalDrivers();var trucks=NationalTrucks();
        for(int i=0;i<facilities.Length;i++){
            var fac=facilities[i];var cust=customers[i];var loc=NationalId("LOC",i+1);
            Exec(c,t,"INSERT INTO p_facility VALUES('W1',$p0,$p1,$p2,$p3,0,1,1,NULL,NULL)",fac.id,fac.name,fac.province,fac.region);
            Exec(c,t,"INSERT INTO p_customer VALUES('W1',$p0,$p1,$p2,$p3,1)",cust.id,cust.name,cust.province,cust.region);
            Exec(c,t,"INSERT INTO p_inv_location VALUES($p0,$p1,'W1',$p2)",loc,fac.name+" warehouse",fac.id);
            foreach(var lot in new[]{"LOT-001","LOT-002","LOT-003"})
                Exec(c,t,"INSERT INTO p_inv_movement(id,lot,source,destination,cases,actor,recorded_utc) VALUES($p0,$p1,NULL,$p2,100,'national-fixture-v1',$p3)","NAT-OPEN-"+loc+"-"+lot,lot,loc,DateTimeOffset.UtcNow.ToString("o"));
            for(int j=0;j<2;j++){
                int n=2*i+j;var driver=drivers[n];var truck=trucks[n];
                Exec(c,t,"INSERT INTO p_employee VALUES('W1',$p0,$p1,'Driver',1)",driver.id,driver.name);
                Exec(c,t,"INSERT INTO p_vehicle VALUES('W1',$p0,$p1,'Truck','General freight',16000,1,'Available')",truck.id,truck.name);
                Exec(c,t,"INSERT INTO p_ops_vehicle VALUES('W1',$p0,$p1,'Available',NULL)",truck.id,fac.id);
                Exec(c,t,"INSERT INTO p_ops_driver VALUES('W1',$p0,$p1,'Fictional heavy vehicle','2035-12-31',1)",driver.id,fac.id);
                Exec(c,t,"INSERT INTO p_ops_shift VALUES($p0,'W1',$p1,$p2,$p3)",FixtureGuid(19001,n+1),driver.id,At(6),At(14));
                // New stock only; no existing depot reservations or owner-entered records touched.
                Exec(c,t,"INSERT INTO p_ops_order VALUES($p0,'W1',$p1,$p2,$p3,$p4,$p5,$p6,'Reserved')",FixtureGuid(19002,n+1),cust.id,j==0?"LOT-001":"LOT-002",loc,20+5*j,At(6),At(14));
            }
        }
        Exec(c,t,"INSERT INTO p_nat_version VALUES(1,$p0)",At(0));
        VerifyDirectory(c,t);VerifyFleet(c,t);VerifyCustomers(c,t);
        Need(Num(c,t,"SELECT count(*) FROM pragma_foreign_key_check")==0,"NATIONAL_FOREIGN_KEYS");
        t.Commit();
    }
}
