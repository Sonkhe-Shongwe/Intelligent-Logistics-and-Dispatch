import {Map,setWorkerUrl,setWorkerCount} from './maplibre-gl.mjs';
setWorkerUrl(location.origin+'/maplibre-gl-worker.mjs');setWorkerCount(1);
const $=id=>document.getElementById(id);
const A=Array.from({length:150},(_,i)=>({type:'Feature',id:i,properties:{id:i,active:i%2===0},geometry:{type:'Point',coordinates:[28+(i%15-7)*.025,-26+(Math.floor(i/15)-4.5)*.025]}}));
const T=Array.from({length:100},(_,i)=>({type:'Feature',id:i,properties:{id:i},geometry:{type:'LineString',coordinates:[A[i].geometry.coordinates,A[i+15].geometry.coordinates]}}));
const fc=features=>({type:'FeatureCollection',features});
let online=false,ready=false,filter=false,selected=null,blocked=false,reconnected=false,view='gauteng',pending=false,finished=false,errors=[],times=[],visits=[],actions=[],lastOnline=null,keyboard=false,pointer=false,blockedParity=false,reconnectParity=false,blockedInteraction=false,staleShown=false,loadingStart=0;
const localStyle=()=>({version:8,sources:{},layers:[{id:'base',type:'background',paint:{'background-color':'#edf3f7'}}]});
const gl=document.createElement('canvas').getContext('webgl2');const ext=gl?.getExtension('WEBGL_debug_renderer_info');const cap={webgl2:!!gl,renderer:ext?String(gl.getParameter(ext.UNMASKED_RENDERER_WEBGL)).slice(0,180):'unavailable'};gl?.getExtension('WEBGL_lose_context')?.loseContext();
const map=new Map({container:'map',center:[28,-26],zoom:9,style:localStyle(),attributionControl:false,prefetchZoomDelta:0,renderWorldCopies:false,minZoom:3,maxZoom:12});
map.scrollZoom.disable();map.dragPan.disable();map.dragRotate.disable();map.doubleClickZoom.disable();map.touchZoomRotate.disable();map.keyboard.disable();map.boxZoom.disable();
const ids=()=>A.filter(x=>!filter||x.properties.active).map(x=>x.id);
const list=()=>[...$('list').children].map(x=>+x.dataset.id);
const rendered=l=>map.getLayer(l)?[...new Set(map.queryRenderedFeatures({layers:[l]}).map(x=>x.properties.id))].sort((a,b)=>a-b):[];
function state(){return {view,online,blocked,ready,selected,filter,listed:list(),expected:ids(),rendered:rendered('proof-assets'),routes:rendered('proof-routes'),selection:rendered('proof-selected'),pressed:[...$('list').querySelectorAll('[aria-pressed=true]')].map(x=>+x.dataset.id)}}
function parity(){const s=state(),sel=selected===null?[]:[selected];return s.listed.join()===s.expected.join()&&s.rendered.join()===s.expected.join()&&s.routes.join()===Array.from({length:100},(_,i)=>i).join()&&s.selection.join()===sel.join()&&s.pressed.join()===sel.join()}
function listUpdate(){const old=$('list');old.replaceChildren(...ids().map(i=>{const b=document.createElement('button');b.dataset.id=i;b.textContent='Fictional asset '+i;b.setAttribute('aria-pressed',String(selected===i));b.onclick=e=>select(i,e.detail===0?'keyboard':'list');return b}));$('selected').textContent=selected===null?'None selected':'Selected asset '+selected}
function overlay(){map.addSource('proof-assets',{type:'geojson',data:fc(A)});map.addSource('proof-routes',{type:'geojson',data:fc(T)});map.addLayer({id:'proof-routes',type:'line',source:'proof-routes',paint:{'line-color':'#385f89','line-width':2}});map.addLayer({id:'proof-assets',type:'circle',source:'proof-assets',...(filter?{filter:['==',['get','active'],true]}:{}),paint:{'circle-radius':5,'circle-color':'#17508e','circle-stroke-width':1,'circle-stroke-color':'#fff'}});map.addLayer({id:'proof-selected',type:'circle',source:'proof-assets',filter:['==',['get','id'],selected??-1],paint:{'circle-radius':9,'circle-color':'#e38b20','circle-stroke-width':2,'circle-stroke-color':'#fff'}})}
function setView(v){view=v;const bounds={gauteng:[[27.72,-26.25],[28.32,-25.65]],national:[[16.4,-34.9],[33.1,-22.1]],cape:[[18.32,-34.06],[18.68,-33.79]],durban:[[30.88,-30.03],[31.13,-29.72]]};map.fitBounds(bounds[v],{padding:35,duration:0});}
// BEGIN PURE GUIDE
function guideStep(s){
  if(s.finished)return ['saved','Evidence submission','Close only this proof tab after the receipt result.'];
  if(s.errors.length)return ['held','Evidence held','Use Stop and save evidence. Do not retry this session.'];
  if(s.pending||!s.ready)return ['wait','Map updating','Wait for the map to settle. Stop and save remains available.'];
  if(!s.online&&!s.blocked&&!s.visits.length)return ['start','1 / 6 | Start online','Click Start online.'];
  const last=s.visits.at(-1);
  if(s.online&&last&&!last.ownerConfirmed)return ['confirm','Confirm geography','Check the visible '+s.view+' geography and attribution, then click Confirm visible geography.'];
  if(s.blocked){
    if(!s.blockedParity||!s.staleShown)return ['held','Local recovery held','Use Stop and save evidence if the local facts or stale state are incorrect.'];
    return s.blockedInteraction?['restore','5 / 6 | Reconnect','Click Reconnect once.']:['blocked-action','5 / 6 | Local recovery','Verify stale status and retained local facts. Select one asset or toggle the filter.'];
  }
  if(s.reconnected){
    return s.reconnectParity?['finish','6 / 6 | Save evidence','All guided steps are recorded. Click Finish and save evidence. Engineering review is still required.']:['held','Reconnect held','Use Stop and save evidence.'];
  }
  if(s.times.length<100||!s.keyboard||!s.pointer)return ['interact','2 / 6 | Local interactions','In Gauteng, select assets or toggle Filter active. Wait for each update. Use Tab to focus an asset and Enter to select it; also click a blue asset marker on the map. Reach 100/100 with both methods recorded.'];
  for(const v of ['national','cape','durban']){
    if(!s.visits.some(x=>x.view===v&&x.ownerConfirmed))return [v,'3 / 6 | Regional views','Click '+({national:'South Africa',cape:'Cape Town',durban:'Durban'}[v])+' and confirm visible geography before continuing.'];
  }
  if(!s.visits.some(x=>x.view==='gauteng'&&x.tag==='view'&&x.ownerConfirmed))return ['gauteng','4 / 6 | Return to Gauteng','Click Gauteng and confirm visible geography.'];
  return ['outage','5 / 6 | Test degraded mode','Click Block provider.'];
}
// END PURE GUIDE
function guide(){return guideStep({finished,errors,pending,ready,online,blocked,visits,view,times,keyboard,pointer,blockedParity,staleShown,blockedInteraction,reconnected,reconnectParity})}
function guideUpdate(){const [step,title,instruction]=guide();$('guide-title').textContent=title;$('guide-instruction').textContent=instruction;$('guide-checks').textContent='Keyboard: '+(keyboard?'recorded':'pending')+' | Map marker: '+(pointer?'recorded':'pending')+' | Views confirmed: '+new Set(visits.filter(v=>v.ownerConfirmed).map(v=>v.view)).size+'/4';return step}
function report(message){$('status').textContent=message;$('progress').textContent=times.length+'/100 local interactions';$('summary').textContent='Local '+A.length+' assets / '+T.length+' routes | '+view+' | '+(online?'online':blocked?'unavailable; last online geography stale (not displayed), local facts retained':'local');}
function controls(){const step=guideUpdate();for(const id of ['start','national','cape','durban','gauteng','outage','restore','finish'])$(id).disabled=step!==id;confirm.disabled=step!=='confirm';const local=step==='interact'||step==='blocked-action';$('filter').disabled=!local;$('stop').disabled=finished;for(const b of $('list').children)b.disabled=!local}
function attribution(){const c=$('credit'),r=c.getBoundingClientRect(),s=getComputedStyle(c);return s.display!=='none'&&s.visibility==='visible'&&r.width>0&&r.height>0&&r.left>=0&&r.top>=0&&r.right<=innerWidth&&r.bottom<=innerHeight&&c.textContent.includes('OpenStreetMap')&&c.textContent.includes('OpenMapTiles')&&c.textContent.includes('OpenFreeMap')}
function idle(fn){map.once('idle',()=>{pending=false;ready=true;try{fn()}catch(e){errors.push('idle_assertion');report('Hold: idle assertion failed')}controls()});map.triggerRepaint()}
function changeStyle(useOnline,tag){pending=true;ready=false;controls();loadingStart=performance.now();online=useOnline;map.once('style.load',()=>{try{overlay();setView('gauteng');idle(()=>{const ok=parity();if(useOnline){visits.push({view:'gauteng',tag,ms:performance.now()-loadingStart,parity:ok,ownerConfirmed:false,attributionVisible:attribution()});lastOnline=state();if(tag==='reconnect')reconnectParity=ok}else if(blocked){blockedParity=ok;staleShown=true};report(useOnline?'Online map ready. Confirm visible geography.':blocked?'Provider blocked; local facts retained.':'Local ready')})}catch(e){errors.push('style_overlay');pending=false;controls()}});map.setStyle(useOnline?location.origin+'/ofm/styles/liberty':localStyle(),{diff:false});}
function navigate(v){if(!online||pending)return;pending=true;controls();const t=performance.now();setView(v);idle(()=>{visits.push({view:v,tag:'view',ms:performance.now()-t,parity:v==='gauteng'?parity():null,ownerConfirmed:false,attributionVisible:attribution()});report('Confirm visible geography for '+v)})}
const confirm=document.createElement('button');confirm.textContent='Confirm visible geography';confirm.onclick=()=>{const last=visits.at(-1);if(guide()[0]==='confirm'&&last&&last.view===view&&attribution()){last.ownerConfirmed=true;last.attributionVisible=true;report('Visible geography confirmed: '+view);controls()}else{report('Geography confirmation requires visible map attribution.');controls()}};document.querySelector('.controls').insertBefore(confirm,$('finish'));
function measure(kind,t){pending=true;controls();idle(()=>{const ok=view==='gauteng'?parity():null;if(online&&view==='gauteng'&&ok&&times.length<100)times.push(performance.now()-t);if(online&&view==='gauteng'&&ok&&kind==='keyboard')keyboard=true;if(online&&view==='gauteng'&&ok&&kind==='pointer')pointer=true;if(blocked&&ok)blockedInteraction=true;if(ok===false)errors.push('parity');actions.push({kind,view,online,parity:ok});report('Selection/filter updated')})}
function select(i,kind){if(!['interact','blocked-action'].includes(guide()[0])||!ids().includes(i))return;const t=performance.now();selected=i;for(const b of $('list').children)b.setAttribute('aria-pressed',String(+b.dataset.id===i));$('selected').textContent='Selected asset '+i;map.setFilter('proof-selected',['==',['get','id'],i]);measure(kind,t)}
$('filter').onclick=()=>{if(!['interact','blocked-action'].includes(guide()[0]))return;const t=performance.now();filter=!filter;if(selected!==null&&!ids().includes(selected))selected=null;listUpdate();map.setFilter('proof-assets',filter?['==',['get','active'],true]:null);map.setFilter('proof-selected',['==',['get','id'],selected??-1]);measure('filter',t)};
map.on('click','proof-assets',e=>{if(e.features?.length)select(e.features[0].properties.id,'pointer')});
for(const v of ['national','cape','durban','gauteng'])$(v).onclick=()=>{if(guide()[0]===v)navigate(v)};
$('start').onclick=()=>{if(guide()[0]==='start')changeStyle(true,'initial')};
async function mode(v){const r=await fetch('/mode/'+v,{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});if(!r.ok)throw Error('mode_hold')}
$('outage').onclick=async()=>{if(guide()[0]!=='outage')return;pending=true;controls();try{await mode('blocked');blocked=true;changeStyle(false,'blocked')}catch{errors.push('block');pending=false;controls()}};
$('restore').onclick=async()=>{if(guide()[0]!=='restore')return;pending=true;controls();try{await mode('reconnect');reconnected=true;blocked=false;changeStyle(true,'reconnect')}catch{errors.push('reconnect');pending=false;controls()}};
map.on('error',()=>{errors.push('map_error');report('Map/resource error: finish and preserve hold');pending=false;ready=false;controls()});
window.addEventListener('error',()=>{errors.push('page_error');controls()});window.addEventListener('unhandledrejection',()=>{errors.push('promise_error');controls()});
map.once('load',()=>{overlay();setView('gauteng');idle(()=>report('Local ready. Click Start online.'))});
listUpdate();controls();
async function saveEvidence(){if(finished)return;finished=true;controls();const sorted=times.slice().sort((a,b)=>a-b);const evidence={cap,browser:navigator.userAgent.slice(0,250),viewport:{width:innerWidth,height:innerHeight,pixelRatio:devicePixelRatio},visits,actions:actions.slice(0,500),times,measured:times.length,p95_ms:times.length===100?sorted[94]:null,keyboard,pointer,blockedParity,reconnectParity,blockedInteraction,staleShown,attributionVisible:attribution(),reconnected,errors,final:state(),visible:document.visibilityState,focused:document.hasFocus(),credit:$('credit').textContent};try{const res=await fetch('/finish',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(evidence)});report(res.ok?'Receipt saved. Close this proof window.':'Receipt held. Close proof window.')}catch{report('Receipt transfer failed. Close proof window.')}}
$('finish').onclick=()=>{if(guide()[0]==='finish')saveEvidence()};
$('stop').onclick=()=>{if(!finished&&window.confirm('Stop this session and save the evidence collected so far? Incomplete evidence will be held.'))saveEvidence()};
