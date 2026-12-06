using Microsoft.Data.Sqlite;

internal sealed record InventoryConsignment(string id,string lot,string source,string destination,int dispatched,int received,int returned,string createdUtc);
internal sealed record InventoryOperation(string? id,string? kind,string? lot,string? source,string? destination,string? consignment,int cases);

internal sealed partial class RecoveryStore
{
    internal const string TransitLocation="LOC-TRANSIT";
    static readonly FacilityRef NetworkFacility=new("FAC-03","Fictional Harbour Distribution Centre","KwaZulu-Natal","East",false,true,true,null,null);

    // Additive schema: v1 inventory, all prior movements and historical reference rows remain.
    static void InitialiseNetwork(SqliteConnection c,SqliteTransaction t)
    {
        if(Num(c,t,"SELECT count(*) FROM sqlite_master WHERE type='table' AND name='p_inv_network_version'")==0){
            Exec(c,t,@"
CREATE TABLE p_inv_network_version(version INTEGER PRIMARY KEY CHECK(version=1));
CREATE TABLE p_inv_consignment(
 id TEXT PRIMARY KEY NOT NULL,lot TEXT NOT NULL REFERENCES p_inv_lot(id),
 source TEXT NOT NULL REFERENCES p_inv_location(id),destination TEXT NOT NULL REFERENCES p_inv_location(id),
 dispatched INTEGER NOT NULL CHECK(dispatched BETWEEN 1 AND 1000000),
 received INTEGER NOT NULL DEFAULT 0 CHECK(received>=0),returned INTEGER NOT NULL DEFAULT 0 CHECK(returned>=0),
 created_utc TEXT NOT NULL,CHECK(source<>destination),CHECK(received+returned<=dispatched));
CREATE TABLE p_inv_action(
 id TEXT PRIMARY KEY NOT NULL REFERENCES p_inv_movement(id),
 kind TEXT NOT NULL CHECK(kind IN ('receipt','dispatch','receive','return')),
 consignment TEXT REFERENCES p_inv_consignment(id),
 CHECK((kind='receipt' AND consignment IS NULL) OR (kind<>'receipt' AND consignment IS NOT NULL)));
INSERT INTO p_facility(workspace,id,name,province,region,factory,distribution_centre,active,latitude,longitude)
 VALUES('W1','FAC-03','Fictional Harbour Distribution Centre','KwaZulu-Natal','East',0,1,1,NULL,NULL);
INSERT INTO p_inv_location VALUES('LOC-04','Harbour receiving warehouse','W1','FAC-03');
-- Technical anchor for the pooled transit ledger, never a selectable facility location.
INSERT INTO p_inv_location VALUES('LOC-TRANSIT','In transit','W1','FAC-01');
INSERT INTO p_inv_network_version VALUES(1);");
        }
        Need(Num(c,t,"SELECT count(*) FROM p_inv_network_version WHERE version=1")==1,"NETWORK_VERSION");
    }

    static bool ActiveCustody(SqliteConnection c,SqliteTransaction t,string id)
        =>id!=TransitLocation&&id!=DeliveredLocation&&Num(c,t,@"SELECT count(*) FROM p_inv_location l JOIN p_facility f
ON f.workspace=l.workspace AND f.id=l.facility WHERE l.id=$p0 AND f.active=1",id)==1;
    static string FacilityOf(SqliteConnection c,SqliteTransaction t,string id)
        =>Scalar(c,t,"SELECT facility FROM p_inv_location WHERE id=$p0",id);
    static int CasesAt(SqliteConnection c,SqliteTransaction t,string lot,string location)
        =>Num(c,t,"SELECT COALESCE(SUM(cases),0) FROM p_inv_balance WHERE lot=$p0 AND location=$p1",lot,location);

    static InventoryConsignment[] ReadConsignments(SqliteConnection c,SqliteTransaction t)
    {
        var rows=new List<InventoryConsignment>();
        using var cmd=Command(c,t,"SELECT id,lot,source,destination,dispatched,received,returned,created_utc FROM p_inv_consignment ORDER BY created_utc DESC,id");
        using var reader=cmd.ExecuteReader();
        while(reader.Read())rows.Add(new(reader.GetString(0),reader.GetString(1),reader.GetString(2),reader.GetString(3),reader.GetInt32(4),reader.GetInt32(5),reader.GetInt32(6),reader.GetString(7)));
        return rows.ToArray();
    }

    internal (string outcome,int status) OperateInventory(InventoryOperation request,string actor)
    {
        if(!Guid.TryParse(request.id,out var operation)||request.cases<1||request.cases>1000000||
           request.kind is not ("receipt" or "dispatch" or "receive" or "return"))
            return ("invalid_operation",400);
        var id=operation.ToString("D");var kind=request.kind!;
        var lot=request.lot??"";var source=request.source??"";var destination=request.destination??"";
        string? consignment=null;
        using var c=Open();using var t=c.BeginTransaction(deferred:false);
        if(kind=="receipt"){
            if(source.Length!=0||!string.IsNullOrEmpty(request.consignment)||destination.Length==0||lot.Length==0)return ("invalid_operation",400);
        }else if(kind=="dispatch"){
            if(!string.IsNullOrEmpty(request.consignment)||source.Length==0||destination.Length==0||lot.Length==0||source==destination)return ("invalid_operation",400);
            consignment=id;
        }else{
            if(!Guid.TryParse(request.consignment,out var shipment)||lot.Length!=0||source.Length!=0||destination.Length!=0)return ("invalid_operation",400);
            consignment=shipment.ToString("D");
            var rows=ReadConsignments(c,t);
            var record=rows.SingleOrDefault(x=>x.id==consignment);
            if(record is null)return ("unknown_consignment",404);
            lot=record.lot;source=TransitLocation;destination=kind=="receive"?record.destination:record.source;
        }

        var ledgerSource=kind=="receipt"?null:source;
        var ledgerDestination=kind=="dispatch"?TransitLocation:destination;
        // Replays compare the original semantic operation before stock/state validation.
        if(Num(c,t,"SELECT count(*) FROM p_inv_movement WHERE id=$p0",id)!=0){
            var same=Num(c,t,@"SELECT count(*) FROM p_inv_movement m JOIN p_inv_action a ON a.id=m.id
WHERE m.id=$p0 AND a.kind=$p1 AND m.lot=$p2 AND m.source IS $p3 AND m.destination=$p4
AND m.cases=$p5 AND m.actor=$p6 AND a.consignment IS $p7
AND ($p1<>'dispatch' OR EXISTS(SELECT 1 FROM p_inv_consignment s WHERE s.id=a.consignment AND s.destination=$p8))",
                id,kind,lot,(object?)ledgerSource??DBNull.Value,ledgerDestination,request.cases,actor,(object?)consignment??DBNull.Value,destination)==1;
            return same?("already_committed",200):("operation_conflict",409);
        }

        if(Num(c,t,"SELECT count(*) FROM p_inv_lot WHERE id=$p0",lot)!=1)return ("unknown_lot",400);
        if(!ActiveCustody(c,t,destination))return ("inactive_or_unknown_location",409);
        if(kind=="receipt"){
            // Keep existing integer balance contract within range.
            var total=long.Parse(Scalar(c,t,"SELECT COALESCE(SUM(cases),0) FROM p_inv_balance WHERE lot=$p0",lot),System.Globalization.CultureInfo.InvariantCulture);
            if(total+request.cases>int.MaxValue)return ("stock_limit",409);
        }else if(kind=="dispatch"){
            if(!ActiveCustody(c,t,source))return ("inactive_or_unknown_location",409);
            if(FacilityOf(c,t,source)==FacilityOf(c,t,destination))return ("use_local_transfer",409);
            if(UnreservedCases(c,t,lot,source)<request.cases)return ("insufficient_stock",409);
            Exec(c,t,@"INSERT INTO p_inv_consignment(id,lot,source,destination,dispatched,created_utc)
VALUES($p0,$p1,$p2,$p3,$p4,$p5)",id,lot,source,destination,request.cases,DateTimeOffset.UtcNow.ToString("o"));
        }else{
            var remaining=Num(c,t,"SELECT dispatched-received-returned FROM p_inv_consignment WHERE id=$p0",consignment!);
            if(request.cases>remaining)return ("exceeds_transit",409);
            if(CasesAt(c,t,lot,TransitLocation)<request.cases)return ("insufficient_stock",409);
            var sql=kind=="receive"
                ?"UPDATE p_inv_consignment SET received=received+$p0 WHERE id=$p1 AND dispatched-received-returned >= $p0"
                :"UPDATE p_inv_consignment SET returned=returned+$p0 WHERE id=$p1 AND dispatched-received-returned >= $p0";
            if(Exec(c,t,sql,request.cases,consignment!)!=1)return ("exceeds_transit",409);
        }
        Exec(c,t,@"INSERT INTO p_inv_movement(id,lot,source,destination,cases,actor,recorded_utc)
VALUES($p0,$p1,$p2,$p3,$p4,$p5,$p6)",id,lot,(object?)ledgerSource??DBNull.Value,ledgerDestination,request.cases,actor,DateTimeOffset.UtcNow.ToString("o"));
        Exec(c,t,"INSERT INTO p_inv_action(id,kind,consignment) VALUES($p0,$p1,$p2)",id,kind,(object?)consignment??DBNull.Value);
        t.Commit();
        return ("committed",200);
    }
}
