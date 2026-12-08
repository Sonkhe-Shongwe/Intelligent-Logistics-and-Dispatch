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
