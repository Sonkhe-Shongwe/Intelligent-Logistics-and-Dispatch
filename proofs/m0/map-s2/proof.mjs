import {Map,setWorkerUrl,setWorkerCount} from './maplibre-gl.mjs';
setWorkerUrl(location.origin+'/maplibre-gl-worker.mjs');setWorkerCount(1);
const $=id=>document.getElementById(id);
const A=Array.from({length:150},(_,i)=>({type:'Feature',id:i,properties:{id:i,active:i%2===0},geometry:{type:'Point',coordinates:[28+(i%15-7)*.025,-26+(Math.floor(i/15)-4.5)*.025]}}));
const T=Array.from({length:100},(_,i)=>({type:'Feature',id:i,properties:{id:i},geometry:{type:'LineString',coordinates:[A[i].geometry.coordinates,A[i+15].geometry.coordinates]}}));
const fc=features=>({type:'FeatureCollection',features});
let saveReserve=false,clockDeadline=null,clockReady=false,clockPromise=null,blockedFacts=null;
const recoveryOnly=true;
let localSamples=[],liveSamples=[],localComplete=false,localInitialParity=false,autoRunning=false,autoResolve=null,filterSeen=false,snapshotSequence=0,snapshotChain=Promise.resolve(),snapshotFailed=false;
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
function listUpdate(){const old=$('list');old.replaceChildren(...ids().map(i=>{const b=document.createElement('button');b.dataset.id=i;b.textContent='Fictional asset '+i;b.setAttribute('aria-pressed',String(selected===i));b.onclick=e=>{if((online||blocked)&&!e.isTrusted)return;if(!online&&!blocked&&(!autoRunning||e.isTrusted))return;select(i,e.isTrusted&&e.detail===0?'keyboard':'list')};return b}));$('selected').textContent=selected===null?'None selected':'Selected asset '+selected}
function overlay(){map.addSource('proof-assets',{type:'geojson',data:fc(A)});map.addSource('proof-routes',{type:'geojson',data:fc(T)});map.addLayer({id:'proof-routes',type:'line',source:'proof-routes',paint:{'line-color':'#385f89','line-width':2}});map.addLayer({id:'proof-assets',type:'circle',source:'proof-assets',...(filter?{filter:['==',['get','active'],true]}:{}),paint:{'circle-radius':5,'circle-color':'#17508e','circle-stroke-width':1,'circle-stroke-color':'#fff'}});map.addLayer({id:'proof-selected',type:'circle',source:'proof-assets',filter:['==',['get','id'],selected??-1],paint:{'circle-radius':9,'circle-color':'#e38b20','circle-stroke-width':2,'circle-stroke-color':'#fff'}})}
function setView(v){view=v;const bounds={gauteng:[[27.72,-26.25],[28.32,-25.65]],national:[[16.4,-34.9],[33.1,-22.1]],cape:[[18.32,-34.06],[18.68,-33.79]],durban:[[30.88,-30.03],[31.13,-29.72]]};map.fitBounds(bounds[v],{padding:35,duration:0});}
// BEGIN PURE GUIDE
function guideStep(s){
  if(s.finished)return ['saved','Evidence submission','Close only this proof tab after the receipt result.'];
  if(s.errors.length)return ['held','Evidence held','Use Stop and save evidence. Do not retry this session.'];
  if(s.saveReserve&&!(s.reconnected&&s.reconnectParity&&s.online&&!s.pending&&s.ready&&s.visits.at(-1)?.ownerConfirmed))return ['held','Save evidence now','The remaining time is reserved for saving. Use Stop and save evidence.'];
  if(s.recoveryOnly&&!s.clockReady)return ['wait','Session clock','Preparing session clock.'];
  if(s.pending||!s.ready)return ['wait','Map updating','Wait for the map to settle. Stop and save remains available.'];
  if(!s.online&&!s.blocked&&!s.visits.length)return s.localComplete?['start',s.recoveryOnly?'2 / 4 | Start online':'2 / 6 | Start online','Local benchmark complete. Click Start online.']:['local','1 / 6 | Automated local benchmark','The test measures 100 actual local selection/filter updates. Keep this tab visible. No provider traffic.'];
  const last=s.visits.at(-1);
  if(s.online&&last&&!last.ownerConfirmed)return ['confirm','Confirm geography','Check the visible '+s.view+' geography and attribution, then click Confirm visible geography.'];
  if(s.blocked){
    if(!s.blockedParity||!s.staleShown)return ['held','Local recovery held','Use Stop and save evidence if the local facts or stale state are incorrect.'];
    return s.blockedInteraction?['restore',s.recoveryOnly?'3 / 4 | Reconnect':'5 / 6 | Reconnect','Click Reconnect once.']:['blocked-action',s.recoveryOnly?'3 / 4 | Local recovery':'5 / 6 | Local recovery','Verify stale status and retained local facts. Select one asset or toggle the filter.'];
  }
  if(s.reconnected){
    return s.reconnectParity?['finish',s.recoveryOnly?'4 / 4 | Save evidence':'6 / 6 | Save evidence','All guided steps are recorded. Click Finish and save evidence. Engineering review is still required.']:['held','Reconnect held','Use Stop and save evidence.'];
  }
  if(s.recoveryOnly)return ['outage','3 / 4 | Recovery check','Click Block provider. Then select one local asset or toggle the filter.'];
  if(!s.keyboard||!s.pointer||!s.filterSeen)return ['interact','2 / 6 | Live spot checks','Toggle Filter active once, use Tab and Enter on one asset, and click one blue map marker. The 100 repeated measurements are already automated.'];
  for(const v of ['national','cape','durban']){
    if(!s.visits.some(x=>x.view===v&&x.ownerConfirmed))return [v,'3 / 6 | Regional views','Click '+({national:'South Africa',cape:'Cape Town',durban:'Durban'}[v])+' and confirm visible geography before continuing.'];
  }
  if(!s.visits.some(x=>x.view==='gauteng'&&x.tag==='view'&&x.ownerConfirmed))return ['gauteng','4 / 6 | Return to Gauteng','Click Gauteng and confirm visible geography.'];
  return ['outage','5 / 6 | Test degraded mode','Click Block provider.'];
}
// END PURE GUIDE
function guide(){return guideStep({recoveryOnly,saveReserve,clockReady,localComplete,filterSeen,finished,errors,pending,ready,online,blocked,visits,view,times,keyboard,pointer,blockedParity,staleShown,blockedInteraction,reconnected,reconnectParity})}
function guideUpdate(){const [step,title,instruction]=guide();$('guide-title').textContent=title;$('guide-instruction').textContent=instruction;$('guide-checks').textContent=recoveryOnly?'Recovery only | Baseline: '+(visits.some(v=>v.tag==='initial'&&v.ownerConfirmed)?'confirmed':'pending')+' | Blocked action: '+(blockedInteraction?'recorded':'pending')+' | Reconnected: '+(visits.some(v=>v.tag==='reconnect'&&v.ownerConfirmed)?'confirmed':'pending'):'Keyboard: '+(keyboard?'recorded':'pending')+' | Map marker: '+(pointer?'recorded':'pending')+' | Filter: '+(filterSeen?'recorded':'pending')+' | Views confirmed: '+new Set(visits.filter(v=>v.ownerConfirmed).map(v=>v.view)).size+'/4';return step}
function report(message){$('status').textContent=message;$('progress').textContent=localSamples.length+'/100 automated local interactions | '+liveSamples.length+' live spot checks';$('summary').textContent='Local '+A.length+' assets / '+T.length+' routes | '+view+' | '+(online?'online':blocked?'unavailable; last online geography stale (not displayed), local facts retained':'local');}
function controls(){const step=guideUpdate();for(const id of ['start','national','cape','durban','gauteng','outage','restore','finish'])$(id).disabled=step!==id;confirm.disabled=step!=='confirm';const local=step==='interact'||step==='blocked-action'||(step==='local'&&autoRunning);$('filter').disabled=!local;$('stop').disabled=finished;for(const b of $('list').children)b.disabled=!local}
function attribution(){const c=$('credit'),r=c.getBoundingClientRect(),s=getComputedStyle(c);return s.display!=='none'&&s.visibility==='visible'&&r.width>0&&r.height>0&&r.left>=0&&r.top>=0&&r.right<=innerWidth&&r.bottom<=innerHeight&&c.textContent.includes('OpenStreetMap')&&c.textContent.includes('OpenMapTiles')&&c.textContent.includes('OpenFreeMap')}
function idle(fn){map.once('idle',()=>{if(finished)return;pending=false;ready=true;try{fn()}catch(e){errors.push('idle_assertion');report('Hold: idle assertion failed')}controls()});map.triggerRepaint()}
function changeStyle(useOnline,tag){pending=true;ready=false;controls();loadingStart=performance.now();online=useOnline;map.once('style.load',()=>{if(finished)return;try{overlay();setView('gauteng');idle(()=>{const ok=parity();if(useOnline){visits.push({view:'gauteng',tag,ms:performance.now()-loadingStart,parity:ok,ownerConfirmed:false,attributionVisible:attribution()});lastOnline=state();if(tag==='reconnect')reconnectParity=ok&&(!recoveryOnly||(blockedFacts!==null&&selected===blockedFacts.selected&&filter===blockedFacts.filter))}else if(blocked){blockedParity=ok;staleShown=true};report(useOnline?'Online map ready. Confirm visible geography.':blocked?'Provider blocked; local facts retained.':'Local ready');checkpoint()})}catch(e){errors.push('style_overlay');pending=false;controls()}});map.setStyle(useOnline?location.origin+'/ofm/styles/liberty':localStyle(),{diff:false});}
function navigate(v){if(!online||pending)return;pending=true;controls();const t=performance.now();setView(v);idle(()=>{visits.push({view:v,tag:'view',ms:performance.now()-t,parity:v==='gauteng'?parity():null,ownerConfirmed:false,attributionVisible:attribution()});report('Confirm visible geography for '+v);checkpoint()})}
const confirm=document.createElement('button');confirm.textContent='Confirm visible geography';confirm.onclick=e=>{const last=visits.at(-1);if(e.isTrusted&&guide()[0]==='confirm'&&last&&last.view===view&&attribution()){last.ownerConfirmed=true;last.attributionVisible=true;report('Visible geography confirmed: '+view);controls();checkpoint()}else{report('Geography confirmation requires visible map attribution.');controls()}};document.querySelector('.controls').insertBefore(confirm,$('finish'));
function measure(kind,t){pending=true;controls();idle(()=>{
  if(finished){const done=autoResolve;autoResolve=null;if(done)done(false);return}
  const ok=view==='gauteng'?parity():null,ms=performance.now()-t;
  if(autoRunning&&!online&&!blocked&&ok&&localSamples.length<100)localSamples.push({kind,ms});
  if(online&&view==='gauteng'&&ok&&times.length<100){times.push(ms);liveSamples.push({kind,ms})}
  if(online&&view==='gauteng'&&ok&&kind==='keyboard')keyboard=true;
  if(online&&view==='gauteng'&&ok&&kind==='pointer')pointer=true;
  if(online&&view==='gauteng'&&ok&&kind==='filter')filterSeen=true;
  if(blocked&&ok){blockedInteraction=true;blockedFacts={selected,filter}}
  if(ok===false)errors.push('parity');
  if(!autoRunning)actions.push({kind,view,online,parity:ok});
  report('Selection/filter updated');
  if(autoRunning){const done=autoResolve;autoResolve=null;if(done)done(ok===true)}
  else checkpoint();
})}
function select(i,kind){if(!(['interact','blocked-action'].includes(guide()[0])||(guide()[0]==='local'&&autoRunning))||!ids().includes(i))return;const t=performance.now();selected=i;for(const b of $('list').children)b.setAttribute('aria-pressed',String(+b.dataset.id===i));$('selected').textContent='Selected asset '+i;map.setFilter('proof-selected',['==',['get','id'],i]);measure(kind,t)}
$('filter').onclick=e=>{if((online||blocked)&&!e.isTrusted||!online&&!blocked&&(!autoRunning||e.isTrusted))return;if(!(['interact','blocked-action'].includes(guide()[0])||(guide()[0]==='local'&&autoRunning)))return;const t=performance.now();filter=!filter;if(selected!==null&&!ids().includes(selected))selected=null;listUpdate();map.setFilter('proof-assets',filter?['==',['get','active'],true]:null);map.setFilter('proof-selected',['==',['get','id'],selected??-1]);measure('filter',t)};
map.on('click','proof-assets',e=>{if(e.originalEvent?.isTrusted&&e.features?.length&&(online||blocked))select(e.features[0].properties.id,'pointer')});
for(const v of ['national','cape','durban','gauteng'])$(v).onclick=e=>{if(e.isTrusted&&guide()[0]===v)navigate(v)};
$('start').onclick=async e=>{if(!e.isTrusted||guide()[0]!=='start')return;pending=true;controls();try{await snapshotChain;if(snapshotFailed||finished)throw Error('snapshot');await mode('online');changeStyle(true,'initial')}catch{errors.push('snapshot_failed');pending=false;controls()}};
async function mode(v){const r=await fetch('/mode/'+v,{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});if(!r.ok)throw Error('mode_hold')}
$('outage').onclick=async e=>{if(!e.isTrusted||guide()[0]!=='outage')return;pending=true;controls();try{await snapshotChain;if(snapshotFailed||finished)throw Error('snapshot');await mode('blocked');blocked=true;changeStyle(false,'blocked')}catch{errors.push('block');pending=false;controls()}};
$('restore').onclick=async e=>{if(!e.isTrusted||guide()[0]!=='restore')return;pending=true;controls();try{await snapshotChain;if(snapshotFailed||finished)throw Error('snapshot');await mode('reconnect');reconnected=true;blocked=false;changeStyle(true,'reconnect')}catch{errors.push('reconnect');pending=false;controls()}};
map.on('error',()=>{errors.push('map_error');report('Map/resource error: finish and preserve hold');pending=false;ready=false;controls()});
window.addEventListener('error',()=>{errors.push('page_error');controls()});window.addEventListener('unhandledrejection',()=>{errors.push('promise_error');controls()});
function checkpoint(){
  if(snapshotFailed)return snapshotChain;
  const d={sequence:++snapshotSequence,phase:online?'online':blocked?'blocked':'local',local:{initialParity:localInitialParity,webgl2:cap.webgl2,complete:localComplete,samples:localSamples.map(x=>({...x}))},live:{samples:liveSamples.map(x=>({...x})),visits:visits.map(x=>({...x})),keyboard,pointer,filterSeen,blockedParity,blockedInteraction,staleShown,reconnectParity,reconnected}};
  snapshotChain=snapshotChain.then(async()=>{if(snapshotFailed)return;const r=await fetch('/snapshot',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)});if(!r.ok){const code=(await r.text()).trim();throw Error(/^[A-Z_]{1,64}$/.test(code)?code:'POST_REJECTED')}}).catch(e=>{snapshotFailed=true;errors.push('snapshot_failed');report('Evidence snapshot held: '+(/^[A-Z_]{1,64}$/.test(e.message)?e.message:'POST_REJECTED')+'. Stop and save.');controls()});
  return snapshotChain;
}
async function runLocal(){
  await clockPromise;
  if(!clockReady)return;
  if(online||blocked||finished||autoRunning||visits.length)return;
  autoRunning=true;localInitialParity=parity();controls();
  try{
    if(!localInitialParity||!cap.webgl2)throw Error('local_gate');
    await checkpoint();
    for(let i=0;i<100;i++){
      if(finished||saveReserve||errors.length||online||blocked||document.visibilityState!=='visible')throw Error('local_action');
      const ok=await new Promise(resolve=>{
        let timer=setTimeout(()=>{autoResolve=null;resolve(false)},5000);
        autoResolve=v=>{clearTimeout(timer);resolve(v)};
        if(i%2===0){const candidates=[...$('list').children].filter(b=>+b.dataset.id!==selected);candidates[i%candidates.length].click()}
        else $('filter').click();
      });
      if(finished)return;
      if(!ok||localSamples.length!==i+1)throw Error('local_action');
      if((i+1)%10===0)await checkpoint();
    }
    if(finished)return;
    localComplete=localSamples.length===100&&sortedLocalP95()<=500&&parity()&&!errors.length;
    if(!localComplete)throw Error('local_gate');
    await checkpoint();
    report('Automated local benchmark complete. Start online when ready.');
  }catch(e){if(!finished){errors.push(e.message==='local_gate'?'local_gate':'local_action');report('Local benchmark held. Stop and save evidence.');await checkpoint()}}
  finally{autoRunning=false;controls()}
}
function sortedLocalP95(){return localSamples.map(x=>x.ms).sort((a,b)=>a-b)[94]}
map.once('load',()=>{overlay();setView('gauteng');idle(()=>{report('Preparing automated local benchmark.');queueMicrotask(runLocal)})});
listUpdate();controls();
async function startClock(){
  const started=performance.now();
  try{
    const r=await fetch('/session-clock',{cache:'no-store'});
    if(!r.ok)throw Error('clock');
    const c=await r.json();
    if(!Number.isInteger(c.remaining_ms)||c.remaining_ms<0||c.remaining_ms>600000)throw Error('clock');
    clockDeadline=started+c.remaining_ms;clockReady=true;controls();
    const update=()=>{
      if(finished){clearInterval(timer);return}
      const seconds=Math.max(0,Math.floor((clockDeadline-performance.now())/1000));
      $('clock').textContent=' | Remaining '+Math.floor(seconds/60)+':'+String(seconds%60).padStart(2,'0');
      if(seconds<=45&&!saveReserve){saveReserve=true;controls()}
      if(seconds<=30&&!finished){errors.push('SESSION_SAVE_RESERVE');saveEvidence()}
    };
    const timer=setInterval(update,250);update();
  }catch{errors.push('CLOCK_UNAVAILABLE');report('Session clock unavailable. Stop and save.');controls()}
}
clockPromise=startClock();
async function saveEvidence(){if(finished)return;finished=true;controls();await checkpoint();const sorted=times.slice().sort((a,b)=>a-b);const evidence={cap,browser:navigator.userAgent.slice(0,250),viewport:{width:innerWidth,height:innerHeight,pixelRatio:devicePixelRatio},visits,actions:actions.slice(0,500),times,measured:times.length,p95_ms:times.length===100?sorted[94]:null,keyboard,pointer,blockedParity,reconnectParity,blockedInteraction,staleShown,attributionVisible:attribution(),reconnected,errors,final:state(),visible:document.visibilityState,focused:document.hasFocus(),credit:$('credit').textContent};try{const res=await fetch('/finish',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(evidence)});report(res.ok?'Receipt saved. Close this proof tab.':'Receipt held: '+(await res.text()).slice(0,64)+'. Close proof tab.')}catch{report('Receipt transfer failed. Close proof window.')}}
$('finish').onclick=e=>{if(e.isTrusted&&guide()[0]==='finish')saveEvidence()};
$('stop').onclick=e=>{if(e.isTrusted&&!finished&&window.confirm('Stop this session and save the evidence collected so far? Incomplete evidence will be held.'))saveEvidence()};
