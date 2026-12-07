using Microsoft.Data.Sqlite;

internal sealed record CostInput(string? id,string? plan,int expectedVersion,int? dutyMinutes,int? hourlyCents,int? tollCents,int? reserveCentsPerKm,int? recoveryCents,bool confirmed);
internal sealed record CostVersion(string plan,int version,string recordedUtc,int? dutyMinutes,int? hourlyCents,int? tollCents,int? reserveCentsPerKm,int? recoveryCents,long? labourCents,long? maintenanceCents,long? modelledTotalCents,string journeyType,long plannedFuelCents);
internal sealed record BiRecovery(string plan,string facility,string lot,int openedTick,int? resolvedTick,string status,int minutes);

internal sealed partial class RecoveryStore
{
    internal void InitialiseCosts()
    {
        using var c=Open();using var t=c.BeginTransaction(deferred:false);
        Exec(c,t,@"CREATE TABLE IF NOT EXISTS p_bi_cost_version(
 id TEXT PRIMARY KEY,plan TEXT NOT NULL REFERENCES p_ops_plan(id),version INTEGER NOT NULL CHECK(version>=1),
 recorded_utc TEXT NOT NULL,actor TEXT NOT NULL,
 duty_minutes INTEGER CHECK(duty_minutes BETWEEN 0 AND 44640),
 hourly_cents INTEGER CHECK(hourly_cents BETWEEN 0 AND 10000000),
 toll_cents INTEGER CHECK(toll_cents BETWEEN 0 AND 100000000),
 reserve_cents_per_km INTEGER CHECK(reserve_cents_per_km BETWEEN 0 AND 1000000),
 recovery_cents INTEGER CHECK(recovery_cents BETWEEN 0 AND 100000000),
 fingerprint TEXT NOT NULL,UNIQUE(plan,version));");
        // Additive history preserves the existing single-stop foreign key and every existing version.
        Exec(c,t,@"CREATE TABLE IF NOT EXISTS p_bi_multi_cost_version(
 id TEXT PRIMARY KEY,plan TEXT NOT NULL REFERENCES p_multi_route(id),version INTEGER NOT NULL CHECK(version>=1),
 recorded_utc TEXT NOT NULL,actor TEXT NOT NULL,
 duty_minutes INTEGER CHECK(duty_minutes BETWEEN 0 AND 44640),
 hourly_cents INTEGER CHECK(hourly_cents BETWEEN 0 AND 10000000),
 toll_cents INTEGER CHECK(toll_cents BETWEEN 0 AND 100000000),
 reserve_cents_per_km INTEGER CHECK(reserve_cents_per_km BETWEEN 0 AND 1000000),
 recovery_cents INTEGER CHECK(recovery_cents BETWEEN 0 AND 100000000),
 fingerprint TEXT NOT NULL,UNIQUE(plan,version));");
        t.Commit();
    }

    internal (string outcome,int status) RecordCostVersion(CostInput a,string actor)
    {
        if(!a.confirmed||!Guid.TryParse(a.id,out var operation)||!Guid.TryParse(a.plan,out var planId)||a.expectedVersion<0||
           a.dutyMinutes is <0 or >44640||a.hourlyCents is <0 or >10000000||a.tollCents is <0 or >100000000||
           a.reserveCentsPerKm is <0 or >1000000||a.recoveryCents is <0 or >100000000)
            return ("invalid_input",400);
        var id=operation.ToString("D");var plan=planId.ToString("D");
        var fingerprint=Hash(System.Text.Json.JsonSerializer.Serialize(new{a,actor}));
        using var c=Open();using var t=c.BeginTransaction(deferred:false);
        // Check operation identity across both histories before resolving the journey.
        foreach(var tableName in new[]{"p_bi_cost_version","p_bi_multi_cost_version"}){
            if(Num(c,t,$"SELECT count(*) FROM {tableName} WHERE id=$p0",id)>0)
                return Scalar(c,t,$"SELECT fingerprint FROM {tableName} WHERE id=$p0",id)==fingerprint?("already_committed",200):("operation_conflict",409);
        }
        var single=Num(c,t,"SELECT count(*) FROM p_ops_plan WHERE id=$p0 AND workspace='W1' AND status='Published'",plan)==1;
        var multi=MultiInstalled(c,t)&&Num(c,t,"SELECT count(*) FROM p_multi_route WHERE id=$p0 AND workspace='W1' AND stage<>'Cancelled'",plan)==1;
        if(single==multi)return ("invalid_reference",409);
        // Table identifiers are internal constants, never request data.
        var table=single?"p_bi_cost_version":"p_bi_multi_cost_version";
        var version=Num(c,t,$"SELECT COALESCE(max(version),0) FROM {table} WHERE plan=$p0",plan);
        if(version!=a.expectedVersion)return ("cost_version_changed",409);
        Exec(c,t,$"INSERT INTO {table} VALUES($p0,$p1,$p2,$p3,$p4,$p5,$p6,$p7,$p8,$p9,$p10)",
            id,plan,checked(version+1),DateTimeOffset.UtcNow.ToString("o"),actor,
            (object?)a.dutyMinutes??DBNull.Value,(object?)a.hourlyCents??DBNull.Value,(object?)a.tollCents??DBNull.Value,
            (object?)a.reserveCentsPerKm??DBNull.Value,(object?)a.recoveryCents??DBNull.Value,fingerprint);
        t.Commit();return ("committed",200);
    }

    static CostVersion[] ReadCostVersions(SqliteConnection c,SqliteTransaction t)
    {
        var rows=new List<CostVersion>();
        var sql=@"SELECT v.plan,v.version,v.recorded_utc,v.duty_minutes,v.hourly_cents,v.toll_cents,v.reserve_cents_per_km,v.recovery_cents,
 p.distance_km,p.litres_per_100,p.price_cents,'Single-stop'
 FROM p_bi_cost_version v JOIN p_ops_plan p ON p.id=v.plan WHERE p.workspace='W1'";
        if(MultiInstalled(c,t))sql+=@" UNION ALL SELECT v.plan,v.version,v.recorded_utc,v.duty_minutes,v.hourly_cents,v.toll_cents,v.reserve_cents_per_km,v.recovery_cents,
 p.distance_km,p.litres_per_100,p.price_cents,'Two-stop'
 FROM p_bi_multi_cost_version v JOIN p_multi_route p ON p.id=v.plan WHERE p.workspace='W1'";
        using var cmd=Command(c,t,sql+" ORDER BY 1,2");
        using var r=cmd.ExecuteReader();
        while(r.Read()){
            int? N(int i)=>r.IsDBNull(i)?null:r.GetInt32(i);
            var duty=N(3);var hourly=N(4);var toll=N(5);var reserve=N(6);var recovery=N(7);
            long? labour=duty.HasValue&&hourly.HasValue?((long)duty.Value*hourly.Value+30)/60:null;
            long? maintenance=reserve.HasValue?(long)reserve.Value*r.GetInt32(8):null;
            var fuel=((long)r.GetInt32(8)*r.GetInt32(9)*10*r.GetInt32(10)+500)/1000;
            long? total=labour.HasValue&&maintenance.HasValue&&toll.HasValue&&recovery.HasValue
                ?fuel+labour.Value+maintenance.Value+toll.Value+recovery.Value:null;
            rows.Add(new(r.GetString(0),r.GetInt32(1),r.GetString(2),duty,hourly,toll,reserve,recovery,labour,maintenance,total,r.GetString(11),fuel));
        }
        return rows.ToArray();
    }

    static BiRecovery[] ReadRecoveryMetrics(SqliteConnection c,SqliteTransaction t,int tick)
    {
        var rows=new List<BiRecovery>();
        using var cmd=Command(c,t,@"SELECT b.plan,l.facility,o.lot,b.opened_tick,b.resumed_tick,b.handover_tick
 FROM p_sim_breakdown b JOIN p_ops_plan p ON p.id=b.plan JOIN p_ops_order o ON o.id=p.order_id
 JOIN p_inv_location l ON l.id=o.source WHERE p.workspace='W1' ORDER BY b.opened_tick,b.id");
        using var r=cmd.ExecuteReader();
        while(r.Read()){
            var opened=r.GetInt32(3);
            int? resumed=r.IsDBNull(4)?null:r.GetInt32(4);int? handover=r.IsDBNull(5)?null:r.GetInt32(5);
            var end=handover??resumed;
            rows.Add(new(r.GetString(0),r.GetString(1),r.GetString(2),opened,end,handover.HasValue?"Replaced":resumed.HasValue?"Resumed":"Open",(end??tick)-opened));
        }
        r.Close();
        if(MultiInstalled(c,t)){
            using var multi=Command(c,t,@"SELECT b.route,r.facility,r.lot,b.opened_tick,b.resumed_tick,b.handover_tick
 FROM p_multi_breakdown b JOIN p_multi_route r ON r.id=b.route WHERE r.workspace='W1' ORDER BY b.opened_tick,b.id");
            using var m=multi.ExecuteReader();
            while(m.Read()){
                var opened=m.GetInt32(3);
                int? resumed=m.IsDBNull(4)?null:m.GetInt32(4);int? handover=m.IsDBNull(5)?null:m.GetInt32(5);
                var end=handover??resumed;
                rows.Add(new(m.GetString(0),m.GetString(1),m.GetString(2),opened,end,handover.HasValue?"Replaced":resumed.HasValue?"Resumed":"Open",(end??tick)-opened));
            }
        }
        return rows.OrderBy(x=>x.openedTick).ThenBy(x=>x.plan,StringComparer.Ordinal).ToArray();
    }
}
