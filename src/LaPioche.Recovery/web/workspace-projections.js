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
    const movements=(inventory.movements??[]).filter(x=>x.lot===lot);
    const consignments=inventory.consignments.filter(x=>x.lot===lot&&(!facility||match(x.source)||match(x.destination)));
    const orders=planning?.orders?.filter(x=>x.lot===lot&&match(x.source))??null;
    const sum=(rows,key)=>rows.reduce((n,x)=>n+x[key],0);
    const scopedBalances=balances.filter(x=>match(x.location));
    const siteCases=sum(scopedBalances,"cases"),reserved=sum(scopedBalances,"reserved");
    const transit=sum(balances.filter(x=>locations.get(x.location)?.transit),"cases");
    const delivered=sum(balances.filter(x=>locations.get(x.location)?.delivered),"cases");
    const total=sum(balances,"cases"),inbound=Array.isArray(inventory.inbound)?inventory.inbound.find(x=>x.lot===lot)?.cases??null:sum(movements.filter(x=>x.source==null),"cases");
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

// MX06 preparation ONLY. Synthetic fixture geometry is not a road route or an
// admitted provider result. No application screen, booking or transport consumes it.
// Geometry uses explicit cumulative metres from the same directed leg, never
// geographic distance inferred from its coordinates.
function fixtureDirectedPath(path,cell){
    const token=x=>typeof x==="string"&&x.trim().length>0;
    const integer=x=>Number.isSafeInteger(x)&&x>=0;
    const point=p=>Array.isArray(p)&&p.length===2&&p.every(Number.isFinite)&&Math.abs(p[0])<=180&&Math.abs(p[1])<=90;
    const same=(a,b)=>point(a)&&point(b)&&a[0]===b[0]&&a[1]===b[1];
    if(!path||!cell||path.provenance!=="Synthetic fixture"||cell.provenance!=="Synthetic fixture")return null;
    if(path.status!=="Available"||cell.status!=="Available"||path.restrictions!=="Fixture compatible"||cell.restrictions!=="Fixture compatible")return null;
    for(const key of ["from","to","profileKey","snapshotKey","version"]){
        if(!token(path[key])||path[key]!==cell[key])return null;
    }
    if(path.from===path.to||!integer(path.metres)||path.metres===0||!integer(path.seconds)||path.seconds===0||path.metres!==cell.metres||path.seconds!==cell.seconds)return null;
    if(!Array.isArray(path.points)||!Array.isArray(path.cumulativeMetres)||path.points.length<2||path.points.length!==path.cumulativeMetres.length||!path.points.every(point))return null;
    if(!same(path.points[0],cell.origin)||!same(path.points.at(-1),cell.destination)||path.cumulativeMetres[0]!==0||path.cumulativeMetres.at(-1)!==path.metres)return null;
    if(path.cumulativeMetres.some((n,i)=>!integer(n)||(i>0&&(n<=path.cumulativeMetres[i-1]||same(path.points[i],path.points[i-1])))))return null;
    return {from:path.from,to:path.to,profileKey:path.profileKey,snapshotKey:path.snapshotKey,version:path.version,metres:path.metres,seconds:path.seconds,points:path.points.map(p=>[...p]),cumulativeMetres:[...path.cumulativeMetres],provenance:"Synthetic fixture"};
}
function fixturePathProgress(path,cell,committedMetres){
    const route=fixtureDirectedPath(path,cell);
    if(!route||!Number.isSafeInteger(committedMetres)||committedMetres<0||committedMetres>route.metres)return null;
    const {points,cumulativeMetres:m}=route;
    if(committedMetres===0)return {position:points[0],completed:[points[0]],remaining:points,metres:0,totalMetres:route.metres};
    if(committedMetres===route.metres)return {position:points.at(-1),completed:points,remaining:[points.at(-1)],metres:committedMetres,totalMetres:route.metres};
    const end=m.findIndex(n=>n>=committedMetres);
    const exact=m[end]===committedMetres;
    const f=(committedMetres-m[end-1])/(m[end]-m[end-1]);
    const a=points[end-1],b=points[end],position=exact?b:[a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f];
    return {position,completed:[...points.slice(0,end),position],remaining:[position,...points.slice(exact?end+1:end)],metres:committedMetres,totalMetres:route.metres};
}

// Synthetic immutable itinerary projection. Distance is committed per leg;
// no time extrapolation, symmetry assumption or material simulation update.
function fixtureItineraryProgress(itinerary,commit){
    const integer=n=>Number.isSafeInteger(n)&&n>=0;
    const token=s=>typeof s==="string"&&s.trim().length>0;
    const same=(a,b)=>a[0]===b[0]&&a[1]===b[1];
    if(!itinerary||!commit||itinerary.provenance!=="Synthetic fixture"||
        !["Moving","Paused","At stop","Closed"].includes(commit.stage)||
        !token(itinerary.id)||!token(itinerary.version)||commit.id!==itinerary.id||commit.version!==itinerary.version||
        !token(commit.vehicle)||!integer(commit.assignmentVersion)||!integer(commit.tick)||
        !Array.isArray(itinerary.stops)||!Array.isArray(itinerary.legs)||itinerary.stops.length<2||
        itinerary.legs.length!==itinerary.stops.length-1||!itinerary.stops.every(token))return null;
    const legs=itinerary.legs.map(x=>fixtureDirectedPath(x?.path,x?.cell));
    if(legs.some((x,i)=>!x||x.from!==itinerary.stops[i]||x.to!==itinerary.stops[i+1]||
        x.profileKey!==itinerary.profileKey||x.snapshotKey!==itinerary.snapshotKey||x.version!==itinerary.version||
        (i>0&&!same(legs[i-1].points.at(-1),x.points[0]))))return null;
    if(!integer(commit.leg)||commit.leg>=legs.length||!integer(commit.legMetres)||commit.legMetres>legs[commit.leg].metres)return null;
    if((commit.stage==="At stop"||commit.stage==="Closed")&&commit.legMetres!==legs[commit.leg].metres)return null;
    if(commit.stage==="Closed"&&commit.leg!==legs.length-1)return null;
    const prior=legs.slice(0,commit.leg).reduce((n,x)=>n+x.metres,0),total=legs.reduce((n,x)=>n+x.metres,0);
    if(!integer(total)||!integer(commit.totalMetres)||commit.totalMetres!==prior+commit.legMetres)return null;
    const split=fixturePathProgress(itinerary.legs[commit.leg].path,itinerary.legs[commit.leg].cell,commit.legMetres);
    const completed=legs.slice(0,commit.leg).flatMap((x,i)=>i?x.points.slice(1):x.points);
    const remaining=legs.slice(commit.leg+1).flatMap(x=>x.points.slice(1));
    return {id:commit.id,version:commit.version,vehicle:commit.vehicle,assignmentVersion:commit.assignmentVersion,tick:commit.tick,stage:commit.stage,leg:commit.leg,
        position:split.position,completed:[...completed,...split.completed.slice(completed.length?1:0)],remaining:[...split.remaining,...remaining],
        metres:commit.totalMetres,totalMetres:total,provenance:"Synthetic fixture"};
}
// A handover preserves the committed route, location and cargo. This is a
// read-only evidence predicate, not authority to replace a vehicle or reroute.
function fixtureRecoveryContinuity(itinerary,before,after){
    const a=fixtureItineraryProgress(itinerary,before),b=fixtureItineraryProgress(itinerary,after);
    if(!a||!b||before.stage!=="Paused"||!["Paused","Moving"].includes(after.stage)||
        a.leg!==b.leg||a.metres!==b.metres||b.tick<a.tick)return false;
    const cargo=x=>Array.isArray(x.cargo)&&x.cargo.every(c=>typeof c.order==="string"&&c.order.length>0&&typeof c.lot==="string"&&c.lot.length>0&&
        [c.dispatched,c.delivered,c.returned,c.onboard].every(n=>Number.isSafeInteger(n)&&n>=0)&&c.dispatched===c.delivered+c.returned+c.onboard)&&
        new Set(x.cargo.map(c=>JSON.stringify([c.order,c.lot]))).size===x.cargo.length;
    const facts=x=>x.cargo.map(c=>JSON.stringify([c.order,c.lot,c.dispatched,c.delivered,c.returned,c.onboard])).sort();
    if(!cargo(before)||!cargo(after)||JSON.stringify(facts(before))!==JSON.stringify(facts(after)))return false;
    return b.assignmentVersion===a.assignmentVersion+(b.vehicle===a.vehicle?0:1);
}
return Object.freeze({fixtureItineraryProgress,fixtureRecoveryContinuity,fixtureDirectedPath,fixturePathProgress,intelligenceOutcomes,inventoryLotContext,journeyProgress,multiLegPosition,journeyBoardRows,journeyGeographicFeatures,orderMatchesRecordScope,locationDemand,biJourneys});
})();
