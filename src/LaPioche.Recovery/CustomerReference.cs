// D225 bounded fictional read-only customer reference directory; no production adoption.
using Microsoft.Data.Sqlite;

internal sealed record CustomerRef(string id,string name,string province,string region,bool active);
internal sealed record CustomerData(string workspace,CustomerRef[] customers);

internal sealed partial class RecoveryStore
{
    static readonly CustomerData[] CustomerSeed=[
        new("W1",[
            new("CUS-01","Fictional Atlas Retail","Gauteng","Central",true),
            new("CUS-02","Fictional Cedar Stores","Mpumalanga","East",true),
            new("CUS-03","Fictional Birch Wholesale","KwaZulu-Natal","Coastal",false)
        ]),
        new("W2",[new("CUS-01","Fictional Restricted Customer","Limpopo","North",true)])
    ];
    // Fresh creation only. Existing databases without customer-v1 remain held.
    static void CreateCustomers(SqliteConnection c,SqliteTransaction t)
    {
        Exec(c,t,@"CREATE TABLE p_customer_schema_history(version INTEGER PRIMARY KEY,migration TEXT NOT NULL);
CREATE TABLE p_customer(workspace TEXT NOT NULL REFERENCES p_directory_workspace(id),id TEXT NOT NULL,name TEXT NOT NULL,
province TEXT NOT NULL,region TEXT NOT NULL,active INTEGER NOT NULL CHECK(active IN (0,1)),
PRIMARY KEY(workspace,id),CHECK(length(trim(id))>0 AND length(trim(name))>0 AND length(trim(province))>0 AND length(trim(region))>0));
INSERT INTO p_customer_schema_history VALUES(1,'customer-v1');");
        foreach(var scope in CustomerSeed)
            foreach(var v in scope.customers)
                Exec(c,t,"INSERT INTO p_customer VALUES($p0,$p1,$p2,$p3,$p4,$p5)",
                    scope.workspace,v.id,v.name,v.province,v.region,v.active?1:0);
        VerifyCustomers(c,t);
    }
    static CustomerData ReadCustomerRows(SqliteConnection c,SqliteTransaction t,string workspace)
    {
        var customers=new List<CustomerRef>();
        using(var cmd=Command(c,t,"SELECT id,name,province,region,active FROM p_customer WHERE workspace=$p0 ORDER BY id",workspace))
        using(var r=cmd.ExecuteReader())while(r.Read())customers.Add(new(r.GetString(0),r.GetString(1),r.GetString(2),r.GetString(3),r.GetInt64(4)==1));
        return new(workspace,customers.ToArray());
    }
    static void VerifyCustomers(SqliteConnection c,SqliteTransaction t)
    {
        Need(Num(c,t,"SELECT count(*) FROM sqlite_master WHERE type='table' AND name='p_customer_schema_history'")==1,"CUSTOMER_SCHEMA_MISSING");
        Need(Num(c,t,"SELECT count(*) FROM p_customer_schema_history")==1&&
             Num(c,t,"SELECT count(*) FROM p_customer_schema_history WHERE version=1 AND migration='customer-v1'")==1,"CUSTOMER_SCHEMA_VERSION");
        var national=NationalInstalled(c,t);
        Need(Num(c,t,"SELECT count(*) FROM p_customer")==4+(national?NationalSites.Length:0),"CUSTOMER_COUNTS");
        foreach(var expected in CustomerSeed){
            var customers=national&&expected.workspace=="W1"?expected.customers.Concat(NationalCustomers()):expected.customers.AsEnumerable();
            Need(ReadCustomerRows(c,t,expected.workspace).customers.SequenceEqual(customers.OrderBy(x=>x.id,StringComparer.Ordinal)),"CUSTOMER_FIXTURE");
        }
    }
    internal CustomerData ReadCustomers(string workspace)
    {
        Need(workspace is "W1" or "W2","CUSTOMER_SCOPE");
        using var c=Open();using var t=c.BeginTransaction(deferred:true);
        VerifyCustomers(c,t);var data=ReadCustomerRows(c,t,workspace);t.Commit();return data;
    }
}
