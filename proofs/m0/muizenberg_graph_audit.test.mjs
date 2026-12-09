import {auditGraph} from './muizenberg_graph_audit.mjs';
function runAuditTests(audit){
 const b=[0,0,1,1];const mk=()=>({osm3s:{timestamp_osm_base:"2026-12-09T00:00:00Z"},elements:[{type:"node",id:1,lat:.1,lon:.1},{type:"node",id:2,lat:.2,lon:.2,tags:{barrier:"gate"}},{type:"node",id:3,lat:.3,lon:1.2},{type:"way",id:10,nodes:[1,2],tags:{highway:"residential",maxheight:"2.5"}},{type:"way",id:11,nodes:[2,3],tags:{highway:"residential","hgv:conditional":"no @ (Mo-Fr)"}},{type:"relation",id:20,tags:{type:"restriction",restriction:"no_right_turn"},members:[{type:"way",ref:10,role:"from"},{type:"node",ref:2,role:"via"},{type:"way",ref:11,role:"to"}]}]});
 let count=0;const ok=(v,m)=>{if(!v)throw Error(m);count++};const run=d=>audit(JSON.stringify(d),b);
 const good=run(mk());ok(good.status==="STRUCTURE_ONLY"&&good.counts.nodes===3&&good.counts.roadWays===2&&good.counts.restrictionRelations===1,"valid structure");
 ok(good.counts.outsideNodes===1&&good.counts.boundaryWays===1&&good.counts.conditionalKeys===1,"boundary and conditional counts");
 ok(good.restrictionTagCounts.barrier===1&&good.restrictionTagCounts.maxheight===1&&good.actualParity==="NOT_RUN","preserve restriction signals");
 const reject=(edit,msg)=>{let d=mk();edit(d);let err="";try{run(d)}catch(e){err=e.message}ok(err===msg,"expected "+msg+" got "+err)};
 reject(d=>d.remark="runtime error","incomplete response or timestamp");
 reject(d=>d.osm3s.timestamp_osm_base="unknown","incomplete response or timestamp");
 reject(d=>d.elements.push({...d.elements[0]}),"invalid or duplicate element");
 reject(d=>d.elements[0].uid=1,"unexpected contributor metadata");
 reject(d=>d.elements[0].lat=999,"node coordinate");
 reject(d=>d.elements[3].nodes=[1,999],"missing way node");
 reject(d=>d.elements[5].members[2].ref=999,"missing relation member");
 reject(d=>d.elements[3].tags.maxheight=2.5,"tag shape");
 reject(d=>{delete d.elements[3].tags.highway;delete d.elements[4].tags.highway},"no road ways");
 reject(d=>d.elements[5].members[0].role=2,"relation members");
 reject(d=>d.elements[3].nodes=[1],"way nodes");
 reject(d=>d.elements=[],"element cap");
 let err="";try{audit("x".repeat(8388609),b)}catch(e){err=e.message}ok(err==="byte cap","byte cap rejection");
 err="";try{audit(JSON.stringify(mk()),[1,0,0,1])}catch(e){err=e.message}ok(err==="bounds","bounds rejection");
 return count;
}
console.log('PASS synthetic graph audit assertions='+runAuditTests(auditGraph));
