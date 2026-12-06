using Microsoft.Data.Sqlite;

internal sealed partial class RecoveryStore
{
    // Bounded fictional handover: same depot, same driver, no trailer; no real roadside rescue claim.
    static (string outcome,int status) ApplyHandover(SqliteConnection c,SqliteTransaction t,SimAction a,string actor,string id,SimJourney j,int tick)
    {
        var evidence=a.reason?.Trim()??"";
        var replacement=a.replacement??"";
        if(!a.confirmed||j.breakdownState is null||j.pausedTick is null||j.dueTick is null||
           evidence.Length<1||evidence.Length>200||replacement==j.vehicle)return ("invalid_handover",409);
        var remaining=j.dispatched-j.delivered-j.returned;
        if(a.cases!=remaining)return ("handover_custody_mismatch",409);
        var plan=j.plan;
        var source=Scalar(c,t,"SELECT o.source FROM p_ops_plan p JOIN p_ops_order o ON o.id=p.order_id WHERE p.id=$p0",plan);
        var lot=Scalar(c,t,"SELECT o.lot FROM p_ops_plan p JOIN p_ops_order o ON o.id=p.order_id WHERE p.id=$p0",plan);
        var facility=FacilityOf(c,t,source);
        var start=Scalar(c,t,"SELECT start_utc FROM p_ops_plan WHERE id=$p0",plan);
        var end=Scalar(c,t,"SELECT end_utc FROM p_ops_plan WHERE id=$p0",plan);
        var trailer=Scalar(c,t,"SELECT COALESCE(trailer,'') FROM p_ops_plan WHERE id=$p0",plan);
        if(trailer.Length>0)return ("handover_trailer_unsupported",409);
        if(!ActiveCustody(c,t,source)||!VehicleAvailable(c,t,replacement,facility,"Truck")||
           !DriverAvailable(c,t,j.driver,facility,end)||
           Num(c,t,"SELECT count(*) FROM p_ops_shift WHERE driver=$p0 AND start_utc<=$p1 AND end_utc>=$p2",j.driver,start,end)!=1)
            return ("resource_unavailable",409);
        if(CargoLimit(c,t,replacement,null,lot)<remaining||CasesAt(c,t,lot,TransitLocation)<remaining)
            return ("handover_custody_mismatch",409);
        // No competing published booking (even future) for the rescue truck until this journey closes.
        if(ResourceBooked(c,t,replacement))return ("resource_overlap",409);
        var breakdown=Scalar(c,t,"SELECT id FROM p_sim_breakdown WHERE plan=$p0 AND resumed_tick IS NULL AND handover_tick IS NULL",plan);
        if(breakdown.Length==0)return ("invalid_handover",409);
        Exec(c,t,@"INSERT INTO p_sim_handover VALUES($p0,$p1,$p2,$p3,'W1',$p4,$p5,$p6,$p7,$p8,$p9)",
            id,plan,breakdown,j.assignmentVersion+1,j.vehicle,replacement,tick,remaining,actor,evidence);
        Exec(c,t,"UPDATE p_sim_breakdown SET handover_tick=$p0 WHERE id=$p1",tick,breakdown);
        Exec(c,t,"UPDATE p_sim_journey SET due_tick=due_tick+$p0,paused_tick=NULL,incident=NULL WHERE plan=$p1",tick-j.pausedTick.Value,plan);
        // Old vehicle remains in maintenance (or unavailable after repair). No stock ledger movement:
        // the same shipment retains in-transit custody and the versioned handover records its carrier.
        SimLog(c,t,tick,plan,"handover",$"Assignment v{j.assignmentVersion+1}: {j.vehicle} to {replacement}; {remaining} cases confirmed; {evidence}");
        return ("committed",200);
    }
}
