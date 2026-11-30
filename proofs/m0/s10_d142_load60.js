"use strict";
const $=id=>document.getElementById(id), EPOCH="SIM-LOAD-v1:W1:R1:1";
let conn=null,auth=false,slow=false,connecting=false,pumping=false,queued=null,buffer=[],cursor=0,seq=0,epoch="",assets=[],even=false,selected=0;
let received=0,applied=0,duplicates=0,coalesced=0,resyncs=0,overflow=0,races=0,errors=[],denials=0,anonymous=0,csrfDenied=0,pauseVerified=0,t1steps=0,complete=false;
const actions=[],updates=[],frames=[],visibility=[],longTasks=[],measuredActions=[],measuredUpdates=[],MAX=400000;
let staleCursor=null,staleEpoch=null,expiredVerified=0,bufferResyncs=0,needsResync=false,lastAppliedAt=null;
const updateCorrelations=new Map();
setInterval(()=>{$("freshness").textContent=lastAppliedAt===null?"No update":"Applied "+Math.round(performance.now()-lastAppliedAt)+" ms ago";},500);
const longTaskSupported=typeof PerformanceObserver!=="undefined"&&PerformanceObserver.supportedEntryTypes.includes("longtask");
if(longTaskSupported){const observer=new PerformanceObserver(list=>{for(const e of list.getEntries())add(longTasks,e.duration);});observer.observe({entryTypes:["longtask"]});}
const measured=()=>seq>3600&&seq<25200;
const rows=[],dots=[];
function assert(ok,code){if(!ok)throw new Error(code);}
function add(a,n){assert(a.length<MAX,"METRIC_CAP");a.push(n);}
function issue(e){const m=String(e?.message||e);errors.push(/^[A-Z0-9_]{1,80}$/.test(m)?m:"BROWSER_OPERATION_ERROR");$("error").textContent=errors[errors.length-1];}
function frame(){return new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));}
let frameDropped=0,lastFrame=performance.now();function sampleFrame(t){if(frames.length<MAX)add(frames,t-lastFrame);else frameDropped++;lastFrame=t;requestAnimationFrame(sampleFrame);}requestAnimationFrame(sampleFrame);
document.addEventListener("visibilitychange",()=>visibility.push(document.visibilityState));
for(let i=1;i<=150;i++){let r=document.createElement("button");r.id="asset-"+i;r.className="asset";r.textContent="Asset "+i;r.addEventListener("click",()=>act("select",()=>{selected=i;render();}));$("list").appendChild(r);rows.push(r);let d=document.createElement("div");d.className="dot";d.textContent=i;$("grid").appendChild(d);dots.push(d);}
function render(){
 $("cursor").textContent="Cursor "+cursor;$("selection").textContent=selected?"Selected asset "+selected:"No asset selected";
 for(let i=0;i<150;i++){let a=assets[i];rows[i].hidden=even&&(i+1)%2!==0;rows[i].classList.toggle("selected",selected===i+1);dots[i].classList.toggle("selected",selected===i+1);rows[i].textContent=a?"A"+a.Asset+" · "+a.X+","+a.Y:"Asset "+(i+1);dots[i].title=a?String(a.X)+","+String(a.Y):"Pending";}
}
async function act(name,fn){const begin=performance.now(),startSeq=seq,wasMeasured=measured();try{assert(document.visibilityState==="visible"&&document.hasFocus(),"FOREGROUND");await fn();await frame();const row={name,ms:performance.now()-begin,id:actions.length+1,seq:startSeq,endSeq:seq,cursor,selected_asset:selected,even_filter:even};add(actions,row);if(wasMeasured&&measured()&&(name==="filter"||name==="select"))add(measuredActions,row);}catch(e){issue(e);}}
async function post(path,body={}){const token=await(await fetch("/csrf",{cache:"no-store"})).json();return fetch(path,{method:"POST",headers:{"Content-Type":"application/json","X-Lap-CSRF":token.token},body:JSON.stringify(body),cache:"no-store"});}
async function login(){
 let r=await post("/login",{Username:$("user").value,Password:$("password").value});$("password").value="";
 assert(r.status===204,"LOGIN");auth=true;$("auth").textContent="SIGNED IN";
}
async function pull(through){
 assert(Number.isInteger(through)&&through>=cursor&&through<=4200,"FACT_WATERMARK");let pages=0;
 while(cursor<through){
  assert(++pages<=66,"FACT_PAGE_CAP");
  const page=JSON.parse(await conn.invoke("Facts","W1",cursor,through));assert(page.length>0&&page.length<=64&&page.length<=through-cursor,"FACT_PAGE");
  for(const f of page){const n=cursor+1;assert(f.Cursor===n&&f.Tick===n*30&&f.Delta===(n%2?-1:1)&&f.A===100-n%2&&f.B===n%2,"FACT_ORACLE");cursor=n;}
 }
}
function verifyAssets(p){assert(Number.isInteger(p.Seq)&&p.Seq>=0&&Number.isInteger(p.Cursor)&&p.Cursor>=Math.max(0,Math.floor(p.Seq/6)-(p.Seq%6===0?1:0))&&p.Cursor<=Math.floor(p.Seq/6)&&p.A===100-p.Cursor%2&&p.B===p.Cursor%2,"SNAPSHOT_CURSOR_ORACLE");assert(p.Seq===0?p.Latest.length===0:p.Latest.length===150,"ASSET_COUNT");for(let i=0;i<p.Latest.length;i++){const x=p.Latest[i],a=i+1;assert(x.Asset===a&&x.Seq===p.Seq&&x.Tick===p.Seq*5&&x.X===(a*37+p.Seq*15)%100000&&x.Y===(a*71+p.Seq*35)%100000,"ASSET_ORACLE");}}
async function project(p,at){
 if(p.Seq<seq||p.Cursor<cursor){duplicates++;return;}
 assert(p.Epoch===EPOCH&&!p.Failed,"SCOPE_OR_LOAD");verifyAssets(p);
 if(p.Cursor-cursor>64){overflow++;await subscribe("old");return;}
 await pull(p.Cursor);assets=p.Latest;seq=p.Seq;epoch=p.Epoch;complete=p.Complete;
 $("stock").textContent="Stock "+p.A+" / "+p.B;$("rate").textContent=Number(p.ActualSpeed).toFixed(1)+"x";$("queue").textContent="Backlog "+p.Backlog;render();applied++;
 await frame();lastAppliedAt=performance.now();const ms=lastAppliedAt-at;add(updates,ms);if(measured()){add(measuredUpdates,ms);let entry=updateCorrelations.get(p.Seq);if(!entry){assert(updateCorrelations.size<4200,"CORRELATION_CAP");entry={seq:p.Seq,min_cursor:p.Cursor,max_cursor:p.Cursor,count:0,max_ms:0};updateCorrelations.set(p.Seq,entry);}assert(p.Cursor>=entry.max_cursor,"CORRELATION_CURSOR_REGRESSION");entry.max_cursor=p.Cursor;entry.count++;entry.max_ms=Math.max(entry.max_ms,ms);}
}
function onPulse(raw){
 try{
  const p=JSON.parse(raw);received++;if(connecting)races++;
  if(queued)coalesced++;
  queued={p,at:performance.now()};
  if(buffer.length<64)buffer.push(p.Cursor);else{overflow++;needsResync=true;}
  if(!connecting&&!slow)void pump();
 }catch(e){issue(e);}
}
async function subscribe(requestEpoch,requestedCursor=cursor,requireFull=false){
 connecting=true;
 try{
 const r=JSON.parse(await conn.invoke("Subscribe","W1",requestEpoch,requestedCursor)),p=JSON.parse(r.Page);
 verifyAssets(p);if(requireFull)assert(r.Full&&p.Cursor-requestedCursor>64&&requestEpoch===p.Epoch,"EXPIRED_CURSOR_ORACLE");if(r.Full){cursor=0;resyncs++;}await pull(p.Cursor);if(requireFull)expiredVerified++;assets=p.Latest;seq=p.Seq;epoch=p.Epoch;complete=p.Complete;
 $("stock").textContent="Stock "+p.A+" / "+p.B;render();lastAppliedAt=performance.now();
 }finally{connecting=false;}
}
async function pump(){
 if(pumping||connecting||slow||!conn||conn.state!=="Connected")return;
 pumping=true;
 try{while(queued&&!slow&&!connecting&&conn.state==="Connected"){const x=queued;queued=null;buffer=[];await project(x.p,x.at);}}
 catch(e){issue(e);}finally{pumping=false;}
}
async function connect(requestEpoch=epoch){
 if(!conn){conn=new signalR.HubConnectionBuilder().withUrl("/joint",{transport:signalR.HttpTransportType.WebSockets}).configureLogging(signalR.LogLevel.None).build();conn.on("Pulse",onPulse);conn.onclose(()=>$("connection").textContent="OFFLINE");}
 assert(auth,"AUTH");if(conn.state!=="Connected")await conn.start();
 $("connection").textContent="LIVE";await subscribe(requestEpoch);await pump();
}
async function disconnect(){if(conn)await conn.stop();$("connection").textContent="OFFLINE";queued=null;buffer=[];}
async function anonymousTest(){const r=await fetch("/joint/negotiate?negotiateVersion=1",{method:"POST",cache:"no-store"});assert(r.status===401,"ANONYMOUS_HTTP");let c=new signalR.HubConnectionBuilder().withUrl("/joint",{transport:signalR.HttpTransportType.WebSockets}).configureLogging(signalR.LogLevel.None).build();let denied=false;try{await c.start();}catch(_){denied=true;}finally{await c.stop();}assert(denied,"ANONYMOUS");anonymous++;}
async function csrfTest(){let r=await fetch("/proof/start",{method:"POST",headers:{"Content-Type":"application/json"},body:"{}"});assert(r.status===400,"CSRF_DENIAL");csrfDenied++;}
async function pause(){const a=await(await fetch("/proof/t1",{cache:"no-store"})).json();await new Promise(r=>setTimeout(r,1000));const b=await(await fetch("/proof/t1",{cache:"no-store"})).json();assert(a.Digest===b.Digest&&a.Steps===b.Steps,"T1_PAUSE");pauseVerified++;}
async function wrong(){let denied=false;try{await conn.invoke("Subscribe","W2",epoch,cursor);}catch(e){denied=String(e.message||e).includes("SCOPE");}assert(denied&&conn.state==="Connected","WRONG_SCOPE");denials++;}
async function step(){const r=await post("/proof/step");assert(r.ok,"T1_STEP");const p=await r.json();assert(p.Steps===t1steps+1,"T1_ORDER");t1steps=p.Steps;$("t1").textContent="T1 "+t1steps+"/15 "+p.Id;}
$("login").onclick=()=>act("login",login);
$("anonymous").onclick=()=>act("anonymous",anonymousTest);
$("connect").onclick=()=>act("connect",()=>connect());
$("csrf-deny").onclick=()=>act("csrf-denial",csrfTest);
$("pause").onclick=()=>act("pause",pause);
$("start").onclick=()=>act("start",async()=>{assert(cursor===0&&epoch===EPOCH,"INITIAL_CURSOR");staleCursor=cursor;staleEpoch=epoch;assert((await post("/proof/start")).status===204,"START");});
$("disconnect").onclick=()=>act("disconnect",disconnect);
$("reconnect").onclick=()=>act("reconnect",()=>connect());
$("slow").onclick=()=>act("slow",()=>{slow=true;$("connection").textContent="HELD";});
$("resume").onclick=()=>act("resume",async()=>{slow=false;$("connection").textContent="LIVE";if(needsResync){needsResync=false;await subscribe("old");bufferResyncs++;}await pump();});
$("resync").onclick=()=>act("resync",async()=>{await subscribe("old");await pump();});
$("expired").onclick=()=>act("expired",async()=>{assert(staleCursor===0&&staleEpoch===EPOCH&&cursor>64,"EXPIRED_CURSOR_PRECONDITION");await subscribe(staleEpoch,staleCursor,true);await pump();});
$("deny").onclick=()=>act("denial",wrong);
$("step").onclick=()=>act("step",step);
$("filter").onclick=()=>act("filter",()=>{even=!even;render();});
function stats(a,full){if(!a.length||!full)return{count:a.length};let s=[...a].sort((a,b)=>a-b);return{count:s.length,p50:s[Math.ceil(.5*s.length)-1],p95:s[Math.ceil(.95*s.length)-1],max:s[s.length-1]};}
window.proofState=(full=true)=>({auth,selected_asset:selected,even_filter:even,connection:conn?.state||"Disconnected",cursor,seq,assets:assets.length,received,applied,duplicates,coalesced,resyncs,overflow,races,buffer:buffer.length,queued_cursor:queued?.p.Cursor??cursor,slow,connecting,pumping,errors:[...errors],denials,anonymous,csrf_denied:csrfDenied,pause_verified:pauseVerified,t1steps,complete,visible:document.visibilityState,focused:document.hasFocus(),visibility:[...visibility],actions:stats(actions.map(x=>x.ms),full),interaction:stats(actions.filter(x=>x.name==="filter"||x.name==="select").map(x=>x.ms),full),measured_interaction:stats(measuredActions.map(x=>x.ms),full),measured_updates:stats(measuredUpdates,full),measured_action_trace:full?measuredActions:[],measured_update_correlations:{distinct_sequences:updateCorrelations.size,rows:full?[...updateCorrelations.values()]:[]},expired_verified:expiredVerified,buffer_resyncs:bufferResyncs,long_task_supported:longTaskSupported,long_tasks:stats(longTasks,full),action_names:actions.map(x=>x.name),updates:stats(updates,full),frames:stats(frames,full),frame_dropped:frameDropped,version:signalR.VERSION});
window.addEventListener("unhandledrejection",e=>issue(e.reason));render();
