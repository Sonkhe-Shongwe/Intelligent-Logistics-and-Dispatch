// D252: structure-only offline audit; no network, persistence or routing authority.
export function auditGraph(raw,bounds){
  const require=(v,m)=>{if(!v)throw Error(m)};
  const bytes=s=>{let n=0;for(const c of s){const p=c.codePointAt(0);n+=p<128?1:p<2048?2:p<65536?3:4}return n};
  const obj=x=>x!==null&&typeof x==="object"&&!Array.isArray(x);
  const id=x=>Number.isSafeInteger(x)&&x>0;
  require(typeof raw==="string"&&raw.length<=8388608&&bytes(raw)<=8388608,"byte cap");
  require(Array.isArray(bounds)&&bounds.length===4&&bounds.every(Number.isFinite)&&bounds[0]>=-180&&bounds[2]<=180&&bounds[1]>=-90&&bounds[3]<=90&&bounds[0]<bounds[2]&&bounds[1]<bounds[3],"bounds");
  const data=JSON.parse(raw);
  require(obj(data)&&!Object.hasOwn(data,"remark")&&obj(data.osm3s)&&typeof data.osm3s.timestamp_osm_base==="string"&&/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$/.test(data.osm3s.timestamp_osm_base)&&Number.isFinite(Date.parse(data.osm3s.timestamp_osm_base)),"incomplete response or timestamp");
  require(Array.isArray(data.elements)&&data.elements.length>0&&data.elements.length<=50000,"element cap");
  const sets={node:new Map(),way:new Map(),relation:new Map()};
  const keys=new Map();let refs=0,roadWays=0,railWays=0,outsideNodes=0,boundaryWays=0,restrictionRelations=0,conditionalKeys=0;
  const inside=n=>n.lon>=bounds[0]&&n.lon<=bounds[2]&&n.lat>=bounds[1]&&n.lat<=bounds[3];
  for(const e of data.elements){
    require(obj(e)&&Object.hasOwn(sets,e.type)&&id(e.id)&&!sets[e.type].has(e.id),"invalid or duplicate element");
    require(!["user","uid","changeset"].some(k=>Object.hasOwn(e,k)),"unexpected contributor metadata");
    const tags=e.tags??{};
    require(obj(tags)&&Object.keys(tags).length<=512&&Object.entries(tags).every(([k,v])=>k.length<=256&&typeof v==="string"&&v.length<=8192),"tag shape");
    for(const k of Object.keys(tags)){if(/^(access|vehicle|motor_vehicle|motorcar|hgv|goods|oneway|maxheight|maxwidth|maxlength|maxweight|maxaxleload|maxaxles|hazmat|barrier|restriction|except|maxspeed|junction|bridge|tunnel|layer)(:|$)/.test(k)){keys.set(k,(keys.get(k)||0)+1);if(k.includes(":conditional"))conditionalKeys++;}}
    if(e.type==="node"){require(Number.isFinite(e.lat)&&Math.abs(e.lat)<=90&&Number.isFinite(e.lon)&&Math.abs(e.lon)<=180,"node coordinate");if(!inside(e))outsideNodes++}
    if(e.type==="way"){require(Array.isArray(e.nodes)&&e.nodes.length>=2&&e.nodes.length<=20000&&e.nodes.every(id),"way nodes");refs+=e.nodes.length;if(Object.hasOwn(tags,"highway"))roadWays++;if(Object.hasOwn(tags,"railway"))railWays++}
    if(e.type==="relation"){require(Array.isArray(e.members)&&e.members.length>0&&e.members.length<=20000&&e.members.every(m=>obj(m)&&Object.hasOwn(sets,m.type)&&id(m.ref)&&typeof m.role==="string"&&m.role.length<=256),"relation members");refs+=e.members.length;if(/^restriction(?::.*)?$/.test(tags.type??""))restrictionRelations++}
    require(refs<=250000,"reference cap");sets[e.type].set(e.id,e);
  }
  require(roadWays>0,"no road ways");
  for(const w of sets.way.values()){require(w.nodes.every(n=>sets.node.has(n)),"missing way node");if(w.nodes.some(n=>inside(sets.node.get(n)))&&w.nodes.some(n=>!inside(sets.node.get(n))))boundaryWays++}
  for(const r of sets.relation.values()){require(r.members.every(m=>sets[m.type].has(m.ref)),"missing relation member");}
  return {status:"STRUCTURE_ONLY",snapshot:data.osm3s.timestamp_osm_base,counts:{nodes:sets.node.size,ways:sets.way.size,relations:sets.relation.size,roadWays,railWays,restrictionRelations,refs,outsideNodes,boundaryWays,conditionalKeys},restrictionTagCounts:Object.fromEntries([...keys].sort(([a],[b])=>a.localeCompare(b))),graphCompleteness:"NOT_PROVEN",restrictionInterpretation:"NOT_RUN",boundaryAdequacy:"NOT_PROVEN",actualParity:"NOT_RUN"};
}
