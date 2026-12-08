"use strict";
// Stateless workspace projections. Server snapshots enter explicitly; no DOM, transport, timer or material command ownership.
const workspaceProjections=(()=>{
function journeyProgress(j){
    let fraction,progress=null;
    if(j.telemetry&&Number.isInteger(j.telemetry.movingMinutes)&&j.legMinutes>0&&j.telemetry.movingMinutes>=0&&j.telemetry.movingMinutes<=2*j.legMinutes)progress=j.telemetry.movingMinutes/(2*j.legMinutes);
    if(j.stage==="At customer")fraction=1;
    else if(j.stage==="At depot"||j.stage==="Closed")fraction=0;
    else if(j.stage==="Outbound"&&progress!==null&&progress<=0.5)fraction=progress*2;
    else if(j.stage==="Returning"&&progress!==null&&progress>=0.5)fraction=2-2*progress;
    else return null;
    return {fraction,progress};
}

function multiLegPosition(j,resolve){
    const r=j.multiRoute;
    if(!r||r.stops?.length!==2||r.legs?.length!==3)return null;
    const ids=[r.facility,r.stops[0].customer,r.stops[1].customer,r.facility];
    if(r.stops.some((s,i)=>s.sequence!==i+1)||r.legs.some((l,i)=>l.from!==ids[i]||l.to!==ids[i+1]||!Number.isInteger(l.minutes)||l.minutes<=0))return null;
    const path=ids.map((id,i)=>resolve(i===0||i===3?"Facility":"Customer",id));
    if(path.some(p=>!p))return null;
    const total=r.legs.reduce((n,l)=>n+l.minutes,0),m=r.movingMinutes;
    if(!Number.isInteger(m)||m<0||m>total)return null;
    const leg=r.stage==="Outbound"&&r.currentStop===1?0:r.stage==="Between stops"&&r.currentStop===2?1:r.stage==="Returning"&&r.currentStop===2?2:r.stage==="At stop"&&[1,2].includes(r.currentStop)?r.currentStop-1:r.stage==="At depot"||r.stage==="Closed"?2:-1;
    if(leg<0)return null;
    const before=r.legs.slice(0,leg).reduce((n,l)=>n+l.minutes,0),duration=r.legs[leg].minutes;
    const fraction=(m-before)/duration;
    if(fraction<0||fraction>1||(["At stop","At depot","Closed"].includes(r.stage)&&fraction!==1))return null;
    const a=path[leg],b=path[leg+1];
    return {path,x:a[0]+(b[0]-a[0])*fraction,y:a[1]+(b[1]-a[1])*fraction,progress:m/total};
}

function journeyBoardRows(simulation){
    const multi=(simulation?.multiRoutes??[]).filter(r=>!["Published","Cancelled"].includes(r.stage)).map(r=>({
        ...r,plan:r.id,multiRoute:r,originFacility:r.facility,customer:r.stops.map(s=>s.customer).join(" → "),
        dispatched:r.stops.reduce((n,s)=>n+s.dispatched,0),delivered:r.stops.reduce((n,s)=>n+s.delivered,0),returned:r.stops.reduce((n,s)=>n+s.returned,0),
        telemetry:{movingMinutes:r.movingMinutes,distanceMetres:r.distanceMetres,fuelCostCents:r.accruedFuelCents}
    }));
    return [...simulation.journeys,...multi];
}

function journeyGeographicFeatures(simulation,geography,rows,selected){
    if(!simulation||!geography)return {points:[],lines:[]};
    const valid=n=>Number.isFinite(n?.longitude)&&Number.isFinite(n?.latitude)&&Math.abs(n.longitude)<=180&&Math.abs(n.latitude)<=90;
    const nodes=new Map(geography.nodes.filter(valid).map(n=>[n.kind+":"+n.id,n]));
    const points=[],lines=[];
    for(const j of rows){
        if(j.multiRoute){
            const p=multiLegPosition(j,(kind,id)=>{const n=nodes.get(kind+":"+id);return n?[n.longitude,n.latitude]:null;});
            if(!p)continue;
            const isSelected=j.plan===selected?.plan;
            points.push({type:"Feature",properties:{key:j.plan,kind:"Journey",selected:isSelected,paused:j.pausedTick!==null,vehicle:j.vehicle,assignment:j.assignmentVersion,tick:simulation.tick,movingMinutes:j.movingMinutes,lon:p.x,lat:p.y},geometry:{type:"Point",coordinates:[p.x,p.y]}});
            if(isSelected)lines.push({type:"Feature",properties:{},geometry:{type:"LineString",coordinates:p.path}});
            continue;
        }
        const a=nodes.get("Facility:"+j.originFacility),b=nodes.get("Customer:"+j.customer),p=journeyProgress(j);
        if(!a||!b||!p||a.province!==j.originProvince||b.province!==j.customerProvince)continue;
        const origin=[a.longitude,a.latitude],destination=[b.longitude,b.latitude],isSelected=j.plan===selected?.plan;
        const lon=origin[0]+(destination[0]-origin[0])*p.fraction,lat=origin[1]+(destination[1]-origin[1])*p.fraction;
        points.push({type:"Feature",properties:{key:j.plan,kind:"Journey",selected:isSelected,paused:j.pausedTick!==null,vehicle:j.vehicle,assignment:j.assignmentVersion,tick:simulation.tick,movingMinutes:j.telemetry?.movingMinutes??-1,lon,lat},geometry:{type:"Point",coordinates:[lon,lat]}});
        if(isSelected)lines.push({type:"Feature",properties:{},geometry:{type:"LineString",coordinates:[origin,destination]}});
    }
    return {points,lines};
}

function orderMatchesRecordScope(order,scope){
    if(scope==="outstanding"||scope==="overdue")return order.status!=="Cancelled"&&order.delivered<order.requested&&(scope!=="overdue"||order.due);
    return true;
}

function locationDemand(snapshot,node){
    if(!snapshot||!node||!["Facility","Customer"].includes(node.kind))return null;
    const key=node.kind==="Facility"?"facility":"customer";
    const orders=snapshot.orders.filter(o=>o[key]===node.id&&orderMatchesRecordScope(o,"outstanding"));
    return {open:orders.length,outstanding:orders.reduce((n,o)=>n+o.requested-o.delivered,0),overdue:orders.filter(o=>o.due).reduce((n,o)=>n+o.requested-o.delivered,0)};
}

function biJourneys(snapshot){
    return [...snapshot.trips.map(x=>({...x,journeyType:"Single-stop"})),...snapshot.multiRoutes.map(r=>{
        const departed=!["Published","Cancelled"].includes(r.stage);
        return {id:r.id,order:r.stops.map(s=>s.order).join(" / "),facility:r.facility,lot:r.lot,
            originalVehicle:r.originalVehicle??r.vehicle,effectiveVehicle:r.vehicle,status:r.stage,
            plannedKm:r.distanceKm,plannedFuelCents:r.fuelCostCents,delivered:r.stops.reduce((n,s)=>n+s.delivered,0),
            distanceMetres:departed?r.distanceMetres:null,fuelCents:departed?r.accruedFuelCents:null,
            fuelMl:null,closed:r.stage==="Closed",departed,journeyType:"Two-stop"};
    })];
}

// Exact-key read-only lot context. Facility scope applies to physical endpoints,
// not to technical anchor locations for pooled transit or customer custody.
function inventoryLotContext(inventory,planning,lot,facility){
    if(!inventory?.lots.some(x=>x.id===lot))return null;
    const locations=new Map(inventory.locations.map(x=>[x.id,x]));
    const site=id=>{const x=locations.get(id);return !!x&&!x.transit&&!x.delivered;};
    const match=id=>site(id)&&(!facility||locations.get(id).facilityId===facility);
    const balances=inventory.balances.filter(x=>x.lot===lot);
    const movements=inventory.movements.filter(x=>x.lot===lot);
    const consignments=inventory.consignments.filter(x=>x.lot===lot&&(!facility||match(x.source)||match(x.destination)));
    const orders=planning?.orders?.filter(x=>x.lot===lot&&match(x.source))??null;
    const sum=(rows,key)=>rows.reduce((n,x)=>n+x[key],0);
    const scopedBalances=balances.filter(x=>match(x.location));
    const siteCases=sum(scopedBalances,"cases"),reserved=sum(scopedBalances,"reserved");
    const transit=sum(balances.filter(x=>locations.get(x.location)?.transit),"cases");
    const delivered=sum(balances.filter(x=>locations.get(x.location)?.delivered),"cases");
    const total=sum(balances,"cases"),inbound=sum(movements.filter(x=>x.source==null),"cases");
    const orderReserved=orders===null?null:sum(orders,"reserved");
    const reservationParity=orders===null?null:[...new Set([...scopedBalances.map(x=>x.location),...orders.map(x=>x.source)])].every(id=>sum(scopedBalances.filter(x=>x.location===id),"reserved")===sum(orders.filter(x=>x.source===id),"reserved"));
    return {siteCases,reserved,transit,delivered,total,inbound,orderReserved,reservationParity,orders,consignments,
        movements:movements.filter(x=>!facility||match(x.source)||match(x.destination))};
}

// Comparable outcomes from one authorised analytics snapshot. No order/stop fan-out.
// Fuel comparison is a paired closed-journey estimate, not actual expense or savings.
function intelligenceOutcomes(snapshot,facility="",lot=""){
    const match=x=>(!facility||x.facility===facility)&&(!lot||x.lot===lot);
    const plans=biJourneys(snapshot).filter(x=>match(x)&&x.status!=="Cancelled");
    const closed=plans.filter(x=>x.closed);
    const paired=closed.filter(x=>[x.plannedFuelCents,x.fuelCents,x.distanceMetres].every(v=>Number.isFinite(v)&&v>=0));
    const sum=(rows,key)=>rows.reduce((n,x)=>n+x[key],0);
    const orders=snapshot.orders.filter(x=>match(x)&&x.status!=="Cancelled"),due=orders.filter(x=>x.due);
    const stock=snapshot.stock.filter(x=>(!lot||x.lot===lot)&&(!facility||x.facility===facility||x.custody!=="Site"));
    const site=stock.filter(x=>x.custody==="Site"),siteCases=sum(site,"cases"),reserved=sum(site,"reserved");
    const recovery=snapshot.recovery.filter(match),resolved=recovery.filter(x=>x.resolvedTick!==null),open=recovery.filter(x=>x.resolvedTick===null);
    return {fuel:{closed:closed.length,paired:paired.length,planned:paired.length?sum(paired,"plannedFuelCents"):null,accrued:paired.length?sum(paired,"fuelCents"):null,ids:paired.map(x=>x.id)},
        service:{requested:sum(orders,"requested"),accepted:sum(orders,"delivered"),due:due.length,full:due.filter(x=>x.delivered===x.requested).length},
        custody:{site:siteCases,reserved,unreserved:siteCases-reserved,transit:sum(stock.filter(x=>x.custody==="Transit"),"cases"),customer:sum(stock.filter(x=>x.custody==="Customer"),"cases")},
        recovery:{open:open.length,resolved:resolved.length,total:recovery.length}};
}
return Object.freeze({intelligenceOutcomes,inventoryLotContext,journeyProgress,multiLegPosition,journeyBoardRows,journeyGeographicFeatures,orderMatchesRecordScope,locationDemand,biJourneys});
})();
