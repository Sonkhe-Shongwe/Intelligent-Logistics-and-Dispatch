// Dependency-free projection contract; no DOM, network, or server state.
import {readFile} from "node:fs/promises";
import assert from "node:assert/strict";
const p=new Function(await readFile(new URL("./web/workspace-projections.js",import.meta.url),"utf8")+"\nreturn workspaceProjections;")();
const route={id:"R",facility:"F",lot:"L",stage:"Between stops",currentStop:2,stops:[{sequence:1,customer:"C1",order:"O1",dispatched:4,delivered:4,returned:0},{sequence:2,customer:"C2",order:"O2",dispatched:6,delivered:0,returned:0}],legs:[{from:"F",to:"C1",minutes:10},{from:"C1",to:"C2",minutes:20},{from:"C2",to:"F",minutes:30}],movingMinutes:20,distanceMetres:5000,accruedFuelCents:1000,distanceKm:25,fuelCostCents:5000,vehicle:"V",assignmentVersion:1,pausedTick:null};
const single={plan:"S",stage:"Outbound",legMinutes:20,telemetry:{movingMinutes:10},originFacility:"F",customer:"C1",originProvince:"A",customerProvince:"B",vehicle:"V",assignmentVersion:1,pausedTick:null};
const simulation={tick:20,journeys:[single],multiRoutes:[route]};
const geography={nodes:[{kind:"Facility",id:"F",longitude:20,latitude:-30,province:"A"},{kind:"Customer",id:"C1",longitude:22,latitude:-28,province:"B"},{kind:"Customer",id:"C2",longitude:24,latitude:-26,province:"C"}]};
const snapshot={orders:[{facility:"F",customer:"C1",status:"Open",requested:10,delivered:4,due:true},{facility:"F",customer:"C2",status:"Cancelled",requested:9,delivered:0,due:true}],trips:[{id:"S"}],multiRoutes:[route]};
const before=JSON.stringify([simulation,geography,snapshot]);
assert.deepEqual(p.journeyProgress(single),{fraction:.5,progress:.25});
assert.equal(p.journeyProgress({...single,telemetry:{movingMinutes:21}}),null);
const board=p.journeyBoardRows(simulation);assert.equal(board.length,2);assert.equal(board[1].dispatched,10);assert.equal(board[1].delivered,4);
const map=p.journeyGeographicFeatures(simulation,geography,board,board[1]);assert.deepEqual(map.points.map(f=>f.geometry.coordinates),[[21,-29],[23,-27]]);assert.equal(map.lines.length,1);
assert.deepEqual(p.locationDemand(snapshot,geography.nodes[0]),{open:1,outstanding:6,overdue:6});
const journeys=p.biJourneys(snapshot);assert.equal(journeys.length,2);assert.equal(journeys[1].journeyType,"Two-stop");assert.equal(journeys[1].delivered,4);
assert.equal(JSON.stringify([simulation,geography,snapshot]),before);
console.log("MX02_PROJECTION_CONTRACT_PASS cases=7");
const inventory={lots:[{id:"L"},{id:"L2"}],locations:[{id:"A",facilityId:"F"},{id:"B",facilityId:"G"},{id:"T",facilityId:"F",transit:true},{id:"D",facilityId:"F",delivered:true}],balances:[{lot:"L",location:"A",cases:4,reserved:2},{lot:"L",location:"B",cases:1,reserved:1},{lot:"L",location:"T",cases:3,reserved:0},{lot:"L",location:"D",cases:2,reserved:0},{lot:"L2",location:"A",cases:99,reserved:0}],movements:[{lot:"L",source:null,destination:"A",cases:10},{lot:"L",source:"A",destination:"T",cases:6},{lot:"L",source:"T",destination:"D",cases:2},{lot:"L",source:"T",destination:"B",cases:1}],consignments:[{id:"C",lot:"L",source:"A",destination:"B"}]};
const planning={orders:[{id:"O",lot:"L",source:"A",reserved:2},{id:"O2",lot:"L",source:"B",reserved:1},{id:"O3",lot:"L2",source:"A",reserved:7}]};
const originalInventory=JSON.stringify([inventory,planning]);
const all=p.inventoryLotContext(inventory,planning,"L","");
assert.equal(all.total,10);assert.equal(all.inbound,10);assert.equal(all.siteCases,5);assert.equal(all.reserved,3);assert.equal(all.reservationParity,true);
const scoped=p.inventoryLotContext(inventory,planning,"L","F");
assert.deepEqual([scoped.siteCases,scoped.reserved,scoped.transit,scoped.delivered,scoped.orderReserved],[4,2,3,2,2]);assert.deepEqual(scoped.orders.map(x=>x.id),["O"]);assert.equal(scoped.movements.length,2);assert.equal(scoped.consignments.length,1);
assert.equal(p.inventoryLotContext(inventory,null,"L","F").reservationParity,null);
assert.equal(p.inventoryLotContext(inventory,{orders:[{lot:"L",source:"A",reserved:1},{lot:"L",source:"B",reserved:2}]},"L","").reservationParity,false);
assert.equal(p.inventoryLotContext(inventory,planning,"L-partial",""),null);assert.equal(JSON.stringify([inventory,planning]),originalInventory);
console.log("MX04_INVENTORY_CONTEXT_CONTRACT_PASS cases=5");

const intelligence={orders:[{facility:"F",lot:"L",status:"Open",requested:12,delivered:4,due:true},{facility:"F",lot:"L",status:"Cancelled",requested:100,delivered:0,due:true}],trips:[{id:"S",facility:"F",lot:"L",status:"Closed",closed:true,plannedFuelCents:100,fuelCents:120,distanceMetres:1000},{id:"U",facility:"F",lot:"L",status:"Closed",closed:true,plannedFuelCents:50,fuelCents:null,distanceMetres:null},{id:"P",facility:"F",lot:"L",status:"Published",closed:false,plannedFuelCents:500,fuelCents:null}],multiRoutes:[{...route,stage:"Closed"}],stock:[{facility:"F",lot:"L",custody:"Site",cases:10,reserved:3},{facility:"G",lot:"L",custody:"Site",cases:20,reserved:4},{facility:"",lot:"L",custody:"Transit",cases:2,reserved:0}],recovery:[{facility:"F",lot:"L",resolvedTick:null},{facility:"F",lot:"L",resolvedTick:10}]};
const intelligenceBefore=JSON.stringify(intelligence);
const o=p.intelligenceOutcomes(intelligence,"F","L");
assert.deepEqual(o.fuel,{closed:3,paired:2,planned:5100,accrued:1120,ids:["S","R"]});
assert.deepEqual(o.service,{requested:12,accepted:4,due:1,full:0});
assert.deepEqual(o.custody,{site:10,reserved:3,unreserved:7,transit:2,customer:0});
assert.deepEqual(o.recovery,{open:1,resolved:1,total:2});
assert.deepEqual(p.intelligenceOutcomes(intelligence,"G","L").fuel,{closed:0,paired:0,planned:null,accrued:null,ids:[]});
assert.equal(JSON.stringify(intelligence),intelligenceBefore);
console.log("MX05_OUTCOME_CONTRACT_PASS cases=6");

// Deliberately invented bent geometry in South African coordinate bounds, NOT
// surveyed road geometry. Direction and effective profile are part of the key.
const directed={from:"F-A",to:"C-B",profileKey:"fixture-truck-1",snapshotKey:"fixture-sa-v1",version:"1",status:"Available",restrictions:"Fixture compatible",provenance:"Synthetic fixture",metres:1000,seconds:120,points:[[28,-26],[28,-25.99],[28.02,-25.99]],cumulativeMetres:[0,200,1000]};
const matrix={from:directed.from,to:directed.to,profileKey:directed.profileKey,snapshotKey:directed.snapshotKey,version:directed.version,status:directed.status,restrictions:directed.restrictions,provenance:directed.provenance,metres:1000,seconds:120,origin:[28,-26],destination:[28.02,-25.99]};
const directedBefore=JSON.stringify([directed,matrix]);
assert.equal(p.fixtureDirectedPath(directed,matrix).metres,1000);
assert.equal(p.fixtureDirectedPath(directed,{...matrix,from:"C-B",to:"F-A"}),null);
for(const key of ["profileKey","snapshotKey","version"])assert.equal(p.fixtureDirectedPath(directed,{...matrix,[key]:"other"}),null);
for(const key of ["metres","seconds"])assert.equal(p.fixtureDirectedPath(directed,{...matrix,[key]:0}),null);
for(const restrictions of ["Unknown","Incompatible"])assert.equal(p.fixtureDirectedPath({...directed,restrictions},{...matrix,restrictions}),null);
assert.equal(p.fixtureDirectedPath({...directed,provenance:"Provider"},{...matrix,provenance:"Provider"}),null);
assert.equal(p.fixtureDirectedPath(directed,{...matrix,destination:[28,-26]}),null);
assert.equal(p.fixtureDirectedPath({...directed,cumulativeMetres:[0,0,1000]},matrix),null);
assert.equal(p.fixtureDirectedPath({...directed,points:[[28,-26],[181,-26],[28.02,-25.99]]},matrix),null);
assert.deepEqual(p.fixturePathProgress(directed,matrix,0).position,[28,-26]);
const atBend=p.fixturePathProgress(directed,matrix,200);assert.deepEqual(atBend.position,[28,-25.99]);assert.equal(atBend.completed.length,2);assert.equal(atBend.remaining.length,2);
const inside=p.fixturePathProgress(directed,matrix,600);assert.equal(Math.abs(inside.position[0]-28.01)<1e-10&&inside.position[1]===-25.99,true);assert.deepEqual(inside.completed.at(-1),inside.remaining[0]);
assert.deepEqual(p.fixturePathProgress(directed,matrix,1000).position,[28.02,-25.99]);
for(const n of [-1,1001,NaN,0.5])assert.equal(p.fixturePathProgress(directed,matrix,n),null);
assert.equal(JSON.stringify([directed,matrix]),directedBefore);
console.log("MX06_FIXTURE_PATH_CONTRACT_PASS cases=15");

const second={...directed,from:"C-B",to:"C-C",metres:700,seconds:90,points:[[28.02,-25.99],[28.03,-25.99],[28.03,-26.01]],cumulativeMetres:[0,300,700]};
const third={...directed,from:"C-C",to:"F-A",metres:1300,seconds:180,points:[[28.03,-26.01],[28,-26.01],[28,-26]],cumulativeMetres:[0,1000,1300]};
const pair=x=>({path:x,cell:{...matrix,from:x.from,to:x.to,metres:x.metres,seconds:x.seconds,origin:x.points[0],destination:x.points.at(-1)}});
const itinerary={id:"I",version:"1",profileKey:directed.profileKey,snapshotKey:directed.snapshotKey,provenance:"Synthetic fixture",stops:["F-A","C-B","C-C","F-A"],legs:[pair(directed),pair(second),pair(third)]};
const committed={id:"I",version:"1",vehicle:"V1",assignmentVersion:1,tick:15,stage:"Paused",leg:1,legMetres:300,totalMetres:1300,cargo:[{order:"O1",lot:"L",dispatched:4,delivered:4,returned:0,onboard:0},{order:"O2",lot:"L",dispatched:6,delivered:0,returned:0,onboard:6}]};
const itineraryBefore=JSON.stringify([itinerary,committed]);
const pos=p.fixtureItineraryProgress(itinerary,committed);
assert.deepEqual(pos.position,[28.03,-25.99]);assert.equal(pos.metres,1300);assert.equal(pos.totalMetres,3000);assert.deepEqual(pos.completed.at(-1),pos.remaining[0]);
assert.deepEqual(pos.completed,[[28,-26],[28,-25.99],[28.02,-25.99],[28.03,-25.99]]);
assert.deepEqual(pos.remaining,[[28.03,-25.99],[28.03,-26.01],[28,-26.01],[28,-26]]);
assert.equal(p.fixtureItineraryProgress(itinerary,{...committed,version:"2"}),null);
assert.equal(p.fixtureItineraryProgress({...itinerary,stops:["F-A","C-C","C-B","F-A"]},committed),null);
assert.equal(p.fixtureItineraryProgress(itinerary,{...committed,totalMetres:1299}),null);
assert.equal(p.fixtureItineraryProgress(itinerary,{...committed,stage:"At stop"}),null);
assert.equal(p.fixtureItineraryProgress(itinerary,{...committed,stage:"Closed",legMetres:700,totalMetres:1700}),null);
assert.deepEqual(p.fixtureItineraryProgress(itinerary,{...committed,stage:"Closed",leg:2,legMetres:1300,totalMetres:3000}).position,[28,-26]);
assert.deepEqual(p.fixtureItineraryProgress(itinerary,{...committed,stage:"At stop",leg:0,legMetres:1000,totalMetres:1000}).position,[28.02,-25.99]);
const replacement={...committed,vehicle:"V2",assignmentVersion:2,tick:20,stage:"Moving"};
assert.equal(p.fixtureRecoveryContinuity(itinerary,committed,replacement),true);
assert.equal(p.fixtureRecoveryContinuity(itinerary,committed,{...committed,tick:20,stage:"Moving"}),true);
assert.equal(p.fixtureRecoveryContinuity(itinerary,committed,{...replacement,assignmentVersion:1}),false);
assert.equal(p.fixtureRecoveryContinuity(itinerary,committed,{...replacement,tick:14}),false);
assert.equal(p.fixtureRecoveryContinuity(itinerary,committed,{...replacement,legMetres:301,totalMetres:1301}),false);
assert.equal(p.fixtureRecoveryContinuity(itinerary,committed,{...replacement,cargo:[{...committed.cargo[0]},{...committed.cargo[1],onboard:5,delivered:1}]}),false);
assert.equal(p.fixtureRecoveryContinuity(itinerary,committed,{...replacement,cargo:[committed.cargo[0],{...committed.cargo[1],onboard:5}]}),false);
assert.equal(JSON.stringify([itinerary,committed]),itineraryBefore);
console.log("MX06_ITINERARY_CONTRACT_PASS cases=16");

// D248: invented geometry only; no provider, persistence or publication.
const profile={profile:"hgv",heightMm:2200,widthMm:2000,lengthMm:6000,weightKg:3500,axleKg:2000,hazmat:false};
const context={mode:"Synthetic preparation",profile,snapshotKey:"S1",version:"1",graph:"G1",evaluatedMs:2000,maxAgeMs:1000};
const arc=(from,to,origin,destination)=>({from,to,origin,destination,profile});
const ab=arc("A","B",[28,-26],[28.02,-25.99]),ba=arc("B","A",ab.destination,ab.origin);
const response=(a,metres,seconds,points,cumulativeMetres)=>({...a,metres,seconds,points,cumulativeMetres,snapMetres:[0,0],snapshotKey:"S1",version:"1",graph:"G1",capturedMs:1500,provenance:"Synthetic fixture",status:"Available",restrictions:"Fixture compatible"});
const resultAB=response(ab,1200,120,[ab.origin,[28,-25.99],ab.destination],[0,300,1200]);
const resultBA=response(ba,1500,180,[ba.origin,[28.02,-26],ba.destination],[0,700,1500]);
const req=[ab,ba],res=[resultAB,resultBA],stops=["A","B","A"];
const preview=()=>p.routingPlanPreview(context,req,res,stops,"R1",200,2200);
const d248Before=JSON.stringify([context,req,res,stops]);
assert.equal(p.routingProfileKey({...profile,hazmat:null}),null);
assert.equal(p.routingProfileKey({...profile,axleKg:4000}),null);
assert.equal(p.routingProfileKey({...profile,heightMm:2200.5}),null);
const budget=p.routingCandidateBudget([ab,ab,ba],10,3,2);
assert.equal(budget.required,2);assert.equal(budget.withinBudget,true);
assert.equal(p.routingCandidateBudget([ab,ba],2,1,2).withinBudget,false);
assert.equal(p.routingCandidateBudget([ab,{...ab,profile:{...profile,heightMm:3500}}],10,3,2).required,2);
assert.equal(p.routingCandidateBudget([ab],1,2,1),null);
assert.equal(p.routingCandidateBudget([ab],10000,0,2001),null);
const planned=preview();
assert.deepEqual([planned.metres,planned.seconds,planned.fuelMl,planned.fuelCostCents],[2700,300,540,1188]);
assert.equal(planned.itinerary.legs[1].path.metres,1500);
assert.equal(p.routingPlanPreview(context,[ab],[resultAB],stops,"R1",200,2200),null);
assert.equal(p.routingSnapshot(context,req,[resultAB]),null);
assert.equal(p.routingSnapshot(context,req,[resultAB,resultAB]),null);
assert.equal(p.routingSnapshot(context,[ab,ab],[resultAB,resultAB]),null);
for(const change of [{graph:"G2"},{version:"2"},{capturedMs:999},{capturedMs:2001},{snapMetres:[0,1]},{provenance:"Provider"},{restrictions:"Unknown"},{status:"Unavailable"},{metres:0},{cumulativeMetres:[0,0,1200]},{profile:{...profile,heightMm:3500}}]){
    assert.equal(p.routingSnapshot(context,req,[{...resultAB,...change},resultBA]),null);
}
assert.equal(p.routingSnapshot({...context,mode:"Live"},req,res),null);
assert.equal(p.routingSnapshot(context,[ab,{...ba,origin:[29,-26]}],res),null);
assert.equal(p.routingPlanPreview(context,req,res,stops,"R1",Number.MAX_SAFE_INTEGER,2200),null);
const commit={id:"R1",version:"1",snapshotKey:"S1",graph:"G1",profileKey:p.routingProfileKey(profile),vehicle:"V1",assignmentVersion:1,tick:10,stage:"Paused",leg:1,legMetres:700,totalMetres:1900};
const progress=p.routingPreviewProgress(context,req,res,stops,"R1",200,2200,commit);
assert.deepEqual(progress.position,[28.02,-26]);assert.equal(progress.metres,1900);assert.deepEqual(progress.completed.at(-1),progress.remaining[0]);
for(const change of [{graph:"G2"},{snapshotKey:"S2"},{profileKey:"bad"},{totalMetres:1901},{legMetres:1501}]){
    assert.equal(p.routingPreviewProgress(context,req,res,stops,"R1",200,2200,{...commit,...change}),null);
}
planned.itinerary.legs[0].path.points[0][0]=0;
assert.equal(preview().itinerary.legs[0].path.points[0][0],28);
assert.equal(JSON.stringify([context,req,res,stops]),d248Before);
assert.equal(p.routingCandidateBudget(Array(1),10,3,2),null);
assert.equal(p.routingPlanPreview(context,req,res,stops,"R1",200,2201).fuelCostCents,1189);
console.log("MX06_DIRECTIONS_PREPARATION_PASS assertions=41");

