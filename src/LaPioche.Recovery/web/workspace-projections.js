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

// Geometry-only stop join diagnostic, never road-turn permission.
function routeJoinStatus(paths){
    const point=p=>Array.isArray(p)&&p.length===2&&p.every(Number.isFinite)&&Math.abs(p[0])<=180&&Math.abs(p[1])<=90;
    const same=(a,b)=>a[0]===b[0]&&a[1]===b[1];
    if(!Array.isArray(paths)||!paths.length||paths.some(p=>!Array.isArray(p)||p.length<2||!p.every(point)||p.some((q,i)=>i>0&&same(q,p[i-1]))))return "Invalid";
    let reversal=false;
    for(let i=1;i<paths.length;i++){
        const a=paths[i-1].at(-2),b=paths[i-1].at(-1),c=paths[i][0],d=paths[i][1];
        if(!same(b,c))return "Gap";
        const x=a[0]-b[0],y=a[1]-b[1],u=d[0]-c[0],v=d[1]-c[1];
        const l=Math.hypot(x,y),m=Math.hypot(u,v);
        if(!(l>0&&m>0))return "Invalid";
        const dot=(x/l)*(u/m)+(y/l)*(v/m),cross=(x/l)*(v/m)-(y/l)*(u/m);
        if(dot>0&&Math.abs(cross)<=1e-12)reversal=true;
    }
    return reversal?"Reversal":"GeometryOnly";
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
    if(routeJoinStatus(legs.map(x=>x.points))!=="GeometryOnly")return null;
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

// Read-only synthetic reroute at an interior or committed next-leg start. Old committed
// progress is immutable; the new version starts at zero local metres. No writes.
function fixtureRerouteContinuity(previous,before,next,after){
    const a=fixtureItineraryProgress(previous,before),b=fixtureItineraryProgress(next,after);
    if(!a||!b||before.stage!=="Paused"||after.stage!=="Paused"||
        (before.legMetres===0&&before.leg===0)||before.legMetres>=previous.legs[before.leg].path.metres||
        next.id!==previous.id||next.version===previous.version||next.previousVersion!==previous.version||
        next.profileKey!==previous.profileKey||b.leg!==0||b.metres!==0||
        b.tick<=a.tick||b.vehicle!==a.vehicle||b.assignmentVersion!==a.assignmentVersion)return null;
    const anchor=next.stops[0];
    if((before.legMetres===0?anchor!==previous.stops[before.leg]:previous.stops.includes(anchor))||
        JSON.stringify(next.stops.slice(1))!==JSON.stringify(previous.stops.slice(before.leg+1)))return null;
    // Require exact location and a non-retracing geometric join with executed path.
    if(routeJoinStatus([a.completed,b.remaining])!=="GeometryOnly")return null;
    const oldCargo=fixtureCargoFacts(before.cargo),newCargo=fixtureCargoFacts(after.cargo);
    if(!oldCargo||!newCargo||JSON.stringify(oldCargo)!==JSON.stringify(newCargo)||
        !Number.isSafeInteger(a.metres+b.totalMetres))return null;
    return {id:a.id,previousVersion:a.version,version:b.version,tick:b.tick,
        position:[...a.position],completed:a.completed,remaining:b.remaining,
        committedMetres:a.metres,remainingMetres:b.totalMetres,totalMetres:a.metres+b.totalMetres,
        outstandingStops:next.stops.slice(1),provenance:"Synthetic fixture"};
}

const fixtureCargoFacts=x=>{
        if(!Array.isArray(x)||Array.from(x).some(c=>!c||typeof c.order!=="string"||!c.order.trim()||
            typeof c.lot!=="string"||!c.lot.trim()||![c.dispatched,c.delivered,c.returned,c.onboard].every(n=>Number.isSafeInteger(n)&&n>=0)||
            c.dispatched!==c.delivered+c.returned+c.onboard))return null;
        const keys=x.map(c=>JSON.stringify([c.order,c.lot]));
        if(new Set(keys).size!==keys.length)return null;
        return x.map(c=>JSON.stringify([c.order,c.lot,c.dispatched,c.delivered,c.returned,c.onboard])).sort();
    };

// Reconstruct a bounded revision history from validated transitions, never from
// caller-supplied accumulated metres. Between revisions only first-leg progress
// without custody/assignment changes is covered; stop service is not inferred.
function fixtureRerouteHistory(initial,steps){
    if(!initial||!Array.isArray(steps)||steps.length<1||steps.length>8)return null;
    const versions=new Set([initial.version]),history=[],completed=[];
    let current=initial,prior=null,committedMetres=0,last=null;
    for(const step of steps){
        if(!step||!step.next||!step.before||!step.after||versions.has(step.next.version))return null;
        if(prior){
            const a=fixtureCargoFacts(prior.cargo),b=fixtureCargoFacts(step.before.cargo);
            if(!a||!b||JSON.stringify(a)!==JSON.stringify(b)||step.before.tick<=prior.tick||
                step.before.vehicle!==prior.vehicle||step.before.assignmentVersion!==prior.assignmentVersion||
                step.before.leg!==0)return null;
        }
        const revision=fixtureRerouteContinuity(current,step.before,step.next,step.after);
        if(!revision||!Number.isSafeInteger(committedMetres+revision.committedMetres))return null;
        if(completed.length&&routeJoinStatus([completed,revision.completed])!=="GeometryOnly")return null;
        completed.push(...revision.completed.slice(completed.length?1:0));
        committedMetres+=revision.committedMetres;
        if(!Number.isSafeInteger(committedMetres+revision.remainingMetres))return null;
        history.push({previousVersion:revision.previousVersion,version:revision.version,tick:revision.tick,
            committedMetres,position:[...revision.position]});
        versions.add(revision.version);current=step.next;prior=step.after;last=revision;
    }
    return {...last,completed,history,committedMetres,totalMetres:committedMetres+last.remainingMetres};
}

// D248: provider-independent, synthetic-only integration preparation.
// No network, cache, database, publication or road-mode UI.
const routingToken=x=>typeof x==="string"&&/^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$/.test(x);
const routingInt=x=>Number.isSafeInteger(x)&&x>=0;
const routingPoint=p=>Array.isArray(p)&&p.length===2&&p.every(Number.isFinite)&&Math.abs(p[0])<=180&&Math.abs(p[1])<=90;
const routingSame=(a,b)=>routingPoint(a)&&routingPoint(b)&&a[0]===b[0]&&a[1]===b[1];
function routingProfileKey(p){
    if(!p||p.profile!=="hgv"||typeof p.hazmat!=="boolean")return null;
    const values=[p.heightMm,p.widthMm,p.lengthMm,p.weightKg,p.axleKg];
    if(values.some(x=>!routingInt(x)||x===0)||p.axleKg>p.weightKg)return null;
    return JSON.stringify([p.profile,...values,p.hazmat]);
}
function routingArcKey(a){
    const profileKey=routingProfileKey(a?.profile);
    if(!profileKey||!routingToken(a.from)||!routingToken(a.to)||a.from===a.to||!routingPoint(a.origin)||!routingPoint(a.destination)||routingSame(a.origin,a.destination))return null;
    return JSON.stringify([a.from,a.to,a.origin,a.destination,profileKey]);
}
// Supplied allowance is a calculation input, not provider entitlement evidence.
function routingCandidateBudget(arcs,allowance,reserve,sessionCap){
    if(!Array.isArray(arcs)||arcs.length>3000||![allowance,reserve,sessionCap].every(routingInt)||reserve>allowance||sessionCap>2000)return null;
    const keys=Array.from(arcs,routingArcKey);
    if(keys.includes(null))return null;
    const unique=[...new Set(keys)].sort(),budget=Math.min(allowance-reserve,sessionCap);
    return {required:unique.length,budget,withinBudget:unique.length<=budget,keys:unique};
}
function routingSnapshot(context,required,results){
    const profileKey=routingProfileKey(context?.profile);
    if(!profileKey||context.mode!=="Synthetic preparation"||![context.snapshotKey,context.version,context.graph].every(routingToken)||
        !routingInt(context.evaluatedMs)||!routingInt(context.maxAgeMs)||context.maxAgeMs===0||
        !Array.isArray(required)||required.length===0||required.length>650||
        !Array.isArray(results)||results.length!==required.length)return null;
    const expected=new Map(),nodes=new Map();
    for(const a of required){
        const key=routingArcKey(a);
        if(!key||routingProfileKey(a.profile)!==profileKey||expected.has(key))return null;
        for(const [id,point] of [[a.from,a.origin],[a.to,a.destination]]){
            if(nodes.has(id)&&!routingSame(nodes.get(id),point))return null;
            nodes.set(id,point);
        }
        expected.set(key,a);
    }
    const legs=new Map();
    for(const r of results){
        const key=routingArcKey(r),a=expected.get(key);
        if(!a||legs.has(key)||r.provenance!=="Synthetic fixture"||r.status!=="Available"||r.restrictions!=="Fixture compatible"||
            r.snapshotKey!==context.snapshotKey||r.version!==context.version||r.graph!==context.graph||
            !routingInt(r.capturedMs)||r.capturedMs>context.evaluatedMs||context.evaluatedMs-r.capturedMs>context.maxAgeMs||
            !Array.isArray(r.snapMetres)||r.snapMetres.length!==2||r.snapMetres.some(x=>x!==0))return null;
        // One response owns both metrics and geometry; not independent matrix parity.
        const cell={from:a.from,to:a.to,origin:a.origin,destination:a.destination,profileKey,snapshotKey:r.snapshotKey,version:r.version,
            status:r.status,restrictions:r.restrictions,provenance:r.provenance,metres:r.metres,seconds:r.seconds};
        if(!Array.isArray(r.points)||r.points.length>20000)return null;
        const validated=fixtureDirectedPath({...r,profileKey},cell);
        if(!validated)return null;
        // Preserve eligibility for subsequent validation by the existing itinerary projection.
        legs.set(key,{path:{...validated,status:cell.status,restrictions:cell.restrictions},
            cell:{...cell,origin:[...a.origin],destination:[...a.destination]},graph:r.graph,capturedMs:r.capturedMs});
    }
    return {mode:context.mode,profileKey,snapshotKey:context.snapshotKey,version:context.version,graph:context.graph,
        legs:[...legs.entries()].sort((a,b)=>a[0]<b[0]?-1:a[0]>b[0]?1:0).map(([key,leg])=>({key,...leg})),
        declaredArcCount:expected.size,coverage:"Declared synthetic arcs only"};
}
function routingPlanPreview(context,required,results,stops,id,fuelMlPerKm,priceCentsPerLitre){
    const snapshot=routingSnapshot(context,required,results);
    if(!snapshot||!routingToken(id)||!Array.isArray(stops)||stops.length<2||stops.length>27||!stops.every(routingToken)||
        !routingInt(fuelMlPerKm)||fuelMlPerKm===0||!routingInt(priceCentsPerLitre)||priceCentsPerLitre===0)return null;
    const legs=[];
    for(let i=1;i<stops.length;i++){
        const leg=snapshot.legs.find(x=>x.path.from===stops[i-1]&&x.path.to===stops[i]);
        if(!leg)return null;
        legs.push({path:leg.path,cell:leg.cell});
    }
    const metres=legs.reduce((n,l)=>n+l.path.metres,0),seconds=legs.reduce((n,l)=>n+l.path.seconds,0);
    const fuelProduct=metres*fuelMlPerKm;
    if(!routingInt(metres)||!routingInt(seconds)||!routingInt(fuelProduct))return null;
    const fuelMl=Math.floor(fuelProduct/1000),costProduct=fuelMl*priceCentsPerLitre;
    if(!routingInt(costProduct)||!routingInt(costProduct+500))return null;
    // Exact canonical content binding for the synthetic preview. This is not a cryptographic signature.
    const planBinding=JSON.stringify(["directed-plan-v1",id,snapshot.profileKey,snapshot.snapshotKey,snapshot.version,snapshot.graph,
        snapshot.legs.map(x=>[x.key,x.capturedMs,x.path.metres,x.path.seconds,x.path.points,x.path.cumulativeMetres]),
        stops,fuelMlPerKm,priceCentsPerLitre,metres,seconds,fuelMl]);
    return {planBinding,joinStatus:routeJoinStatus(legs.map(x=>x.path.points)),mode:snapshot.mode,graph:snapshot.graph,coverage:snapshot.coverage,metres,seconds,fuelMl,fuelCostCents:Math.floor((costProduct+500)/1000),
        itinerary:{id,version:snapshot.version,profileKey:snapshot.profileKey,snapshotKey:snapshot.snapshotKey,
            provenance:"Synthetic fixture",stops:[...stops],legs}};
}
function routingPreviewProgress(context,required,results,stops,id,fuelMlPerKm,priceCentsPerLitre,commit){
    const p=routingPlanPreview(context,required,results,stops,id,fuelMlPerKm,priceCentsPerLitre);
    if(!p||commit?.planBinding!==p.planBinding||commit?.snapshotKey!==p.itinerary.snapshotKey||commit?.profileKey!==p.itinerary.profileKey||commit?.graph!==p.graph)return null;
    const progress=fixtureItineraryProgress(p.itinerary,commit);
    return progress?{...progress,mode:p.mode,graph:p.graph,coverage:p.coverage}:null;
}

return Object.freeze({routeJoinStatus,fixtureRerouteContinuity,fixtureRerouteHistory,routingProfileKey,routingCandidateBudget,routingSnapshot,routingPlanPreview,routingPreviewProgress,fixtureItineraryProgress,fixtureRecoveryContinuity,fixtureDirectedPath,fixturePathProgress,intelligenceOutcomes,inventoryLotContext,journeyProgress,multiLegPosition,journeyBoardRows,journeyGeographicFeatures,orderMatchesRecordScope,locationDemand,biJourneys});
})();
