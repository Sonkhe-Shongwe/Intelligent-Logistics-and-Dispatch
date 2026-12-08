using Microsoft.Data.Sqlite;

internal sealed record InventoryLocation(string id,string name,string facility,bool active,string facilityId,bool transit,bool delivered);
internal sealed record InventoryLot(string id,string sku,string product,int gramsPerCase,int lengthMm,int widthMm,int heightMm);
internal sealed record InventoryBalance(string lot,string location,int cases,int reserved);
internal sealed record InventoryMovement(long sequence,string id,string lot,string? source,string destination,int cases,string recordedUtc,string kind,string? consignment);
internal sealed record InventoryData(InventoryLocation[] locations,InventoryLot[] lots,InventoryBalance[] balances,InventoryMovement[] movements,InventoryConsignment[] consignments);
internal sealed record InventoryInbound(string lot,long cases);
internal sealed record InventoryLedgerSummary(InventoryLocation[] locations,InventoryLot[] lots,InventoryBalance[] balances,InventoryConsignment[] consignments,long movementCount,long watermark,InventoryInbound[] inbound);
internal sealed record InventoryMovementPage(long watermark,InventoryMovement[] movements,long? nextBefore);
internal sealed record InventoryTransfer(string? id,string? lot,string? source,string? destination,int cases);

internal sealed partial class RecoveryStore
{
    // Additive operational schema, separate from the historical E01-E03 fixture.
    // Existing database and committed fixture transactions are not reset.
    internal void InitialiseInventory()
    {
        using var c=Open();
        using var t=c.BeginTransaction(deferred:false);
        if(Num(c,t,"SELECT count(*) FROM sqlite_master WHERE type='table' AND name='p_inv_version'")==0){
            Exec(c,t,@"
CREATE TABLE p_inv_version(version INTEGER PRIMARY KEY CHECK(version=1));
CREATE TABLE p_inv_product(
 sku TEXT PRIMARY KEY NOT NULL,name TEXT NOT NULL,grams INTEGER NOT NULL CHECK(grams>0),
 length_mm INTEGER NOT NULL CHECK(length_mm>0),width_mm INTEGER NOT NULL CHECK(width_mm>0),
 height_mm INTEGER NOT NULL CHECK(height_mm>0));
CREATE TABLE p_inv_lot(id TEXT PRIMARY KEY NOT NULL,sku TEXT NOT NULL REFERENCES p_inv_product(sku));
CREATE TABLE p_inv_location(
 id TEXT PRIMARY KEY NOT NULL,name TEXT NOT NULL,workspace TEXT NOT NULL CHECK(workspace='W1'),
 facility TEXT NOT NULL,FOREIGN KEY(workspace,facility) REFERENCES p_facility(workspace,id));
CREATE TABLE p_inv_movement(
 seq INTEGER PRIMARY KEY AUTOINCREMENT,id TEXT UNIQUE NOT NULL,
 lot TEXT NOT NULL REFERENCES p_inv_lot(id),source TEXT REFERENCES p_inv_location(id),
 destination TEXT NOT NULL REFERENCES p_inv_location(id),cases INTEGER NOT NULL CHECK(cases>0 AND cases<=1000000),
 actor TEXT NOT NULL,recorded_utc TEXT NOT NULL,CHECK(source IS NULL OR source<>destination));
CREATE VIEW p_inv_balance AS
 SELECT lot,location,SUM(delta) AS cases FROM (
 SELECT lot,destination AS location,cases AS delta FROM p_inv_movement
 UNION ALL SELECT lot,source AS location,-cases AS delta FROM p_inv_movement WHERE source IS NOT NULL
 ) GROUP BY lot,location;
INSERT INTO p_inv_product VALUES
 ('SKU-001','Fictional bottled water',12000,400,300,250),
 ('SKU-002','Fictional canned food',9600,400,300,180),
 ('SKU-003','Fictional paper supplies',5000,450,350,300);
INSERT INTO p_inv_lot VALUES ('LOT-001','SKU-001'),('LOT-002','SKU-002'),('LOT-003','SKU-003');
INSERT INTO p_inv_location VALUES
 ('LOC-01','Atlas warehouse','W1','FAC-01'),
 ('LOC-02','Atlas loading bay','W1','FAC-01'),
 ('LOC-03','Cedar depot','W1','FAC-02');
INSERT INTO p_inv_version VALUES(1);");
            var utc=DateTimeOffset.UtcNow.ToString("o");
            foreach(var seed in new[]{(id:"OPEN-001",lot:"LOT-001",cases:120),(id:"OPEN-002",lot:"LOT-002",cases:80),(id:"OPEN-003",lot:"LOT-003",cases:60)})
                Exec(c,t,"INSERT INTO p_inv_movement(id,lot,source,destination,cases,actor,recorded_utc) VALUES($p0,$p1,NULL,'LOC-01',$p2,'opening',$p3)",seed.id,seed.lot,seed.cases,utc);
        }
        Need(Num(c,t,"SELECT count(*) FROM p_inv_version WHERE version=1")==1,"INVENTORY_VERSION");
        InitialiseNetwork(c,t);
        t.Commit();
    }

    internal InventoryData ReadInventory()
    {
        using var c=Open();using var t=c.BeginTransaction(deferred:true);
        var result=ReadInventorySnapshot(c,t,true);t.Commit();return result;
    }

    static InventoryMovement ReadMovement(SqliteDataReader reader)=>new(reader.GetInt64(0),reader.GetString(1),reader.GetString(2),reader.IsDBNull(3)?null:reader.GetString(3),reader.GetString(4),reader.GetInt32(5),reader.GetString(6),reader.GetString(7),reader.IsDBNull(8)?null:reader.GetString(8));

    const string MovementSelect=@"SELECT m.seq,m.id,m.lot,m.source,m.destination,m.cases,m.recorded_utc,
COALESCE('shipment_'||s.kind,a.kind,CASE WHEN m.source IS NULL THEN 'opening' ELSE 'transfer' END),COALESCE(s.plan,a.consignment)
FROM p_inv_movement m LEFT JOIN p_inv_action a ON a.id=m.id LEFT JOIN p_ops_shipment_event s ON s.movement=m.id";

    InventoryData ReadInventorySnapshot(SqliteConnection c,SqliteTransaction t,bool includeMovements)
    {
        var locations=new List<InventoryLocation>();
        var lots=new List<InventoryLot>();
        var balances=new List<InventoryBalance>();
        var movements=new List<InventoryMovement>();
        using(var cmd=Command(c,t,@"SELECT l.id,l.name,f.name,f.active,l.facility FROM p_inv_location l
JOIN p_facility f ON f.workspace=l.workspace AND f.id=l.facility ORDER BY l.id"))
        using(var reader=cmd.ExecuteReader())while(reader.Read()){
            var id=reader.GetString(0);var transit=id==TransitLocation;var delivered=id==DeliveredLocation;
            locations.Add(new(id,reader.GetString(1),transit?"In-transit custody":delivered?"Customer custody":reader.GetString(2),!transit&&!delivered&&reader.GetInt64(3)==1,reader.GetString(4),transit,delivered));
        }
        using(var cmd=Command(c,t,@"SELECT l.id,p.sku,p.name,p.grams,p.length_mm,p.width_mm,p.height_mm FROM p_inv_lot l
JOIN p_inv_product p ON p.sku=l.sku ORDER BY l.id"))
        using(var reader=cmd.ExecuteReader())while(reader.Read())lots.Add(new(reader.GetString(0),reader.GetString(1),reader.GetString(2),reader.GetInt32(3),reader.GetInt32(4),reader.GetInt32(5),reader.GetInt32(6)));
        using(var cmd=Command(c,t,"SELECT b.lot,b.location,b.cases,COALESCE((SELECT SUM(o.reserved) FROM p_ops_order_progress o WHERE o.lot=b.lot AND o.source=b.location),0) FROM p_inv_balance b WHERE b.cases<>0 ORDER BY b.lot,b.location"))
        using(var reader=cmd.ExecuteReader())while(reader.Read())balances.Add(new(reader.GetString(0),reader.GetString(1),reader.GetInt32(2),reader.GetInt32(3)));
        if(includeMovements){
            using var cmd=Command(c,t,MovementSelect+" ORDER BY m.seq DESC");
            using var reader=cmd.ExecuteReader();
            while(reader.Read())movements.Add(ReadMovement(reader));
        }
        var consignments=ReadConsignments(c,t);
        return new(locations.ToArray(),lots.ToArray(),balances.ToArray(),movements.ToArray(),consignments);
    }

    internal InventoryLedgerSummary ReadInventoryLedgerSummary()
    {
        using var c=Open();using var t=c.BeginTransaction(deferred:true);
        var snapshot=ReadInventorySnapshot(c,t,false);
        long count,watermark;
        using(var cmd=Command(c,t,"SELECT count(*),COALESCE(max(seq),0) FROM p_inv_movement"))
        using(var row=cmd.ExecuteReader()){
            if(!row.Read())throw new InvalidOperationException("Inventory ledger aggregate unavailable");
            count=row.GetInt64(0);watermark=row.GetInt64(1);
        }
        var inbound=new List<InventoryInbound>();
        using(var cmd=Command(c,t,@"SELECT l.id,COALESCE(SUM(m.cases),0) FROM p_inv_lot l
LEFT JOIN p_inv_movement m ON m.lot=l.id AND m.source IS NULL GROUP BY l.id ORDER BY l.id"))
        using(var row=cmd.ExecuteReader())while(row.Read())inbound.Add(new(row.GetString(0),row.GetInt64(1)));
        t.Commit();
        return new(snapshot.locations,snapshot.lots,snapshot.balances,snapshot.consignments,count,watermark,inbound.ToArray());
    }

    // Every page must belong to the exact movement watermark of the summary.
    // Fail closed on an intervening append; never silently combine ledger versions.
    internal InventoryMovementPage? ReadInventoryMovementPage(long watermark,long? before,string? lot,string? facility)
    {
        using var c=Open();using var t=c.BeginTransaction(deferred:true);
        using(var cmd=Command(c,t,"SELECT COALESCE(max(seq),0) FROM p_inv_movement"))
            if(Convert.ToInt64(cmd.ExecuteScalar())!=watermark)return null;
        const int pageSize=100;
        var upper=before.HasValue?Math.Min(watermark,before.Value-1):watermark;
        var rows=new List<InventoryMovement>(pageSize+1);
        using(var cmd=Command(c,t,MovementSelect+@" WHERE m.seq<=$p0
AND ($p1 IS NULL OR m.lot=$p1)
AND ($p2 IS NULL OR m.source IN (SELECT id FROM p_inv_location WHERE facility=$p2 AND id NOT IN ($p3,$p4))
OR m.destination IN (SELECT id FROM p_inv_location WHERE facility=$p2 AND id NOT IN ($p3,$p4)))
ORDER BY m.seq DESC LIMIT 101",upper,(object?)lot??DBNull.Value,(object?)facility??DBNull.Value,TransitLocation,DeliveredLocation))
        using(var row=cmd.ExecuteReader())while(row.Read())rows.Add(ReadMovement(row));
        var page=rows.Take(pageSize).ToArray();
        t.Commit();
        return new(watermark,page,rows.Count>pageSize?page[^1].sequence:null);
    }

    internal (string outcome,int status) TransferInventory(InventoryTransfer request,string actor)
    {
        if(!Guid.TryParse(request.id,out var operation)||string.IsNullOrWhiteSpace(request.lot)||
           string.IsNullOrWhiteSpace(request.source)||string.IsNullOrWhiteSpace(request.destination)||
           request.source==request.destination||request.cases<=0||request.cases>1000000)
            return ("invalid_transfer",400);
        var id=operation.ToString("D");
        var lot=request.lot!;var source=request.source!;var destination=request.destination!;
        using var c=Open();using var t=c.BeginTransaction(deferred:false);
        if(Num(c,t,"SELECT count(*) FROM p_inv_movement WHERE id=$p0",id)!=0){
            var same=Num(c,t,@"SELECT count(*) FROM p_inv_movement WHERE id=$p0 AND lot=$p1 AND source=$p2
AND destination=$p3 AND cases=$p4 AND actor=$p5",id,lot,source,destination,request.cases,actor)==1;
            return same?("already_committed",200):("operation_conflict",409);
        }
        if(Num(c,t,"SELECT count(*) FROM p_inv_lot WHERE id=$p0",lot)!=1)return ("unknown_lot",400);
        if(!ActiveCustody(c,t,source)||!ActiveCustody(c,t,destination))return ("inactive_or_unknown_location",409);
        if(FacilityOf(c,t,source)!=FacilityOf(c,t,destination))return ("use_consignment",409);
        if(UnreservedCases(c,t,lot,source)<request.cases)
            return ("insufficient_stock",409);
        Exec(c,t,@"INSERT INTO p_inv_movement(id,lot,source,destination,cases,actor,recorded_utc)
VALUES($p0,$p1,$p2,$p3,$p4,$p5,$p6)",id,lot,source,destination,request.cases,actor,DateTimeOffset.UtcNow.ToString("o"));
        t.Commit();
        return ("committed",200);
    }
}
