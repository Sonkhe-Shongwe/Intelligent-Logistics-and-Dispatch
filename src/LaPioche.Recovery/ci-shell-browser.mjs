// Existing runner Chrome and Node only. No npm, driver acquisition or global trust changes.
import {spawn,execFileSync} from "node:child_process";
import {readFile,stat,mkdir,writeFile} from "node:fs/promises";
import {join} from "node:path";
const [chrome,profile,mode]=process.argv.slice(2);
const origin="https://localhost:55019";
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const need=(v,code)=>{if(!v)throw Error(code)};
let stage="INPUT",child,ws,seq=0,closed=false,external=0,exceptions=0,loads=0;
const pending=new Map();
function pass(code){console.log("D203_SHELL_PASS "+code)}
// E1: bounded synthetic path metrics, not human task time or physical interaction counts.
// Only fixed scenario labels and counts are emitted; no identifiers, form values or credentials.
function e1Metric(task,segment,start,controls,fields){
    const elapsedMs=Math.round(performance.now()-start);
    need(Number.isFinite(elapsedMs)&&elapsedMs>=0,"E1_METRIC_CLOCK");
    console.log("E1_BASELINE "+JSON.stringify({task,segment,elapsedMs,scriptedControls:controls,scriptedFields:fields,method:"existing_dom_test_path",scope:"synthetic_segment_including_assertions"}));
}
// Full current-variant scripted task observations. Never interpret as human timing.
function fullTask(id){return {id,started:performance.now(),actions:0,fields:0,assignments:0,tabs:0,focusSetup:0,approvals:0,ended:null}}
function taskEnd(t){need(t.ended===null,"FULL_TASK_END");t.ended=performance.now()}
function taskReceipt(t){
    need(t.ended!==null,"FULL_TASK_UNFINISHED");
    const nums=[t.actions,t.fields,t.assignments,t.tabs,t.focusSetup,t.approvals,Math.round(t.ended-t.started),Math.round(performance.now()-t.ended)];
    need(nums.every(n=>Number.isInteger(n)&&n>=0&&n<=180000),"FULL_TASK_NUMERIC");
    console.log("E1_FULL_TASK "+t.id+" "+nums.join(" ")+" PASS");
}
async function until(fn,code,ms=12000){const stop=Date.now()+ms;while(Date.now()<stop){if(await fn())return;await sleep(100)}throw Error(code)}
function command(method,params={}){
    return new Promise((resolve,reject)=>{
        const id=++seq;
        const timer=setTimeout(()=>{pending.delete(id);reject(Error("CDP_TIMEOUT"))},10000);
        pending.set(id,{resolve:v=>{clearTimeout(timer);resolve(v)},reject:()=>{clearTimeout(timer);reject(Error("CDP_ERROR"))}});
        ws.send(JSON.stringify({id,method,params}));
    });
}
async function evaluate(expression,code="PAGE_EVALUATION"){
    const r=await command("Runtime.evaluate",{expression,returnByValue:true,awaitPromise:true});
    // No raw expression or exception text: may contain private inputs. Use caller-owned fixed codes.
    need(!r.exceptionDetails,code);return r.result.value;
}

// Bounded JPEG evidence from the existing isolated synthetic Chrome session only.
// No credentials, owner database, provider traffic, new artifact action or external service.
async function visualEvidence(tag){
    try{
        need(await evaluate('!document.getElementById("protected").hidden && document.getElementById("signin").hidden && !document.getElementById("password").value'),"VISUAL_AUTH_SCOPE");
        const shot=await command("Page.captureScreenshot",{format:"jpeg",quality:65,fromSurface:true,captureBeyondViewport:false});
        const data=shot.data;
        if(typeof data!=="string"||! /^[A-Za-z0-9+/=]+$/.test(data)||data.length>192000){console.log("D243_VISUAL_HELD "+tag+" SIZE_OR_FORMAT");return;}
        const size=6000,total=Math.ceil(data.length/size);
        for(let i=0;i<total;i++)console.log("D243_VISUAL_CHUNK "+tag+" "+(i+1)+"/"+total+" "+data.slice(i*size,(i+1)*size));
        console.log("D243_VISUAL_CAPTURE "+tag+" jpeg_base64_chars="+data.length+" chunks="+total);
    }catch{console.log("D243_VISUAL_HELD "+tag+" CAPTURE_UNAVAILABLE");}
}


async function checkIntelligenceOracle(tag,minimumTrips=0){
    const result=await evaluate(`(async()=>{
        const d=await fetch("/api/analytics/W1",{cache:"no-store"}).then(r=>r.json());
        const el=id=>document.getElementById(id),f=el("bi-facility").value,l=el("bi-lot").value;
        const match=x=>(!f||x.facility===f)&&(!l||x.lot===l);
        const orders=d.orders.filter(match),active=orders.filter(x=>x.status!=="Cancelled");
        const singles=d.trips.filter(match),multis=(d.multiRoutes||[]).filter(match);
        const journeys=[...singles.map(x=>({id:x.id,closed:x.closed,planned:x.plannedFuelCents,accrued:x.fuelCents,metres:x.distanceMetres,status:x.status})),...multis.map(x=>({id:x.id,closed:x.stage==="Closed",planned:x.fuelCostCents,accrued:["Published","Cancelled"].includes(x.stage)?null:x.accruedFuelCents,metres:["Published","Cancelled"].includes(x.stage)?null:x.distanceMetres,status:x.stage}))];
        const closed=journeys.filter(x=>x.closed&&x.status!=="Cancelled"),paired=closed.filter(x=>[x.planned,x.accrued,x.metres].every(n=>typeof n==="number"&&Number.isFinite(n)&&n>=0));
        const sum=(rows,key)=>rows.reduce((n,x)=>n+x[key],0);
        const counts=active.reduce((a,x)=>[a[0]+x.requested,a[1]+x.delivered], [0,0]);
        const stock=d.stock.filter(x=>(!l||x.lot===l)&&(!f||x.facility===f||x.custody!=="Site"));
        const site=stock.filter(x=>x.custody==="Site"),reserved=sum(site,"reserved"),custody=[sum(site,"cases")-reserved,reserved,sum(stock.filter(x=>x.custody==="Transit"),"cases"),sum(stock.filter(x=>x.custody==="Customer"),"cases")];
        const recovery=d.recovery.filter(match),resolved=recovery.filter(x=>x.resolvedTick!==null).length;
        const progress=id=>[...el(id).querySelectorAll("progress")].map(p=>p.value),rows=id=>[...el(id).rows].filter(r=>r.cells.length>1).map(r=>r.cells[0].textContent);
        const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b),sorted=a=>[...a].sort(),fmt=n=>Number(n).toLocaleString("en-ZA");
        const expectedFuel=paired.length?[sum(paired,"planned"),sum(paired,"accrued")]:[];
        const expectedCustody=custody.reduce((a,b)=>a+b,0)?custody:[];
        const expectedRecovery=recovery.length?[resolved,recovery.length-resolved]:[];
        const expectedIds=paired.map(x=>x.id);
        const labels=[...document.querySelectorAll("#bi-paired-fuel progress,#bi-custody-outcome progress,#bi-recovery-outcome progress")].every(p=>!!p.getAttribute("aria-label")&&p.max>0);
        const demand=el("bi-demand").textContent===fmt(counts[0])&&el("bi-delivered").textContent===fmt(counts[1])&&el("bi-outstanding").textContent===fmt(counts[0]-counts[1]);
        const scope=el("bi-scope-count").textContent===orders.length+" order records · "+journeys.length+" trip records";
        const pairs=same(sorted(rows("bi-paired-rows")),sorted(expectedIds))&&same(progress("bi-paired-fuel"),expectedFuel)&&el("bi-paired-basis").textContent.startsWith(paired.length+" / "+closed.length+" closed journeys");
        const conserved=same(progress("bi-custody-outcome"),expectedCustody)&&same(progress("bi-recovery-outcome"),expectedRecovery);
        return {ok:demand&&scope&&pairs&&conserved&&labels,trips:journeys.length,paired:paired.length,orders:orders.length,tick:d.tick};
    })()`);
    need(result.ok&&result.trips>=minimumTrips,tag);
    return result;
}

const visible=id=>'!document.getElementById('+JSON.stringify(id)+').hidden';
const text=(id,value)=>'document.getElementById('+JSON.stringify(id)+').textContent==='+JSON.stringify(value);
const overviewReady=text("overview-facilities","2")+" && "+text("overview-facility-detail","1 active · 1 inactive")+" && "+text("overview-employees","3")+" && "+text("overview-employee-detail","2 active · 1 inactive")+" && "+text("overview-vehicles","4")+" && "+text("overview-category-detail","Truck: 2 · Trailer: 1 · Commercial van: 1")+" && "+text("overview-availability-detail","Available: 1 · Unavailable: 1 · Maintenance: 1 · Inactive: 1");
const overviewCleared=text("overview-facilities","—")+" && "+text("overview-employees","—")+" && "+text("overview-vehicles","—")+" && "+text("overview-availability-detail","");
const click=id=>evaluate('document.getElementById('+JSON.stringify(id)+').click()');
async function waitExpr(expr,code){await until(async()=>Boolean(await evaluate(expr)),code)}
const routeNames=["overview","directory","fleet","customers","dispatch","recovery"];
const screenIs=id=>'location.hash==='+JSON.stringify("#"+id)+' && !document.getElementById("protected").hidden && [...document.querySelectorAll("[data-workspace-screen]")].filter(x=>!x.hidden).map(x=>x.id).join(",")==='+JSON.stringify(id)+' && [...document.querySelectorAll("#workspace-nav a[aria-current=page]")].map(x=>x.getAttribute("href")).join(",")==='+JSON.stringify("#"+id);
const screenReset='location.hash==="#overview" && document.getElementById("protected").hidden && document.getElementById("workspace-nav").hidden && [...document.querySelectorAll("[data-workspace-screen]")].every(x=>x.hidden) && !document.querySelector("#workspace-nav [aria-current]")';
async function screen(id){await evaluate('document.querySelector('+JSON.stringify('#workspace-nav a[href="#'+id+'"]')+').click()');await waitExpr(screenIs(id),"SCREEN_"+id.toUpperCase());}
async function navigate(){const before=loads;const r=await command("Page.navigate",{url:origin+"/"});need(!r.errorText,"NAVIGATE");await until(()=>loads>before,"PAGE_LOAD");await waitExpr('location.origin==='+JSON.stringify(origin)+' && !!document.getElementById("signin")',"PAGE_READY")}
try {
    let input="";for await(const chunk of process.stdin)input+=chunk;
    const {password,spki}=JSON.parse(input);need(typeof password==="string"&&password.length>=24&&/^[A-Za-z0-9+/]{43}=$/.test(spki),"INPUT");
    stage="CHROME_START";
    try{await stat(profile);throw Error("PROFILE_EXISTS")}catch(e){if(e.code!=="ENOENT")throw e}
    // Browser-native default page zoom in a fresh, test-only profile. No extension, CSS zoom or pinch emulation.
    if(mode==="zoom"){
        await mkdir(join(profile,"Default"),{recursive:true});
        await writeFile(join(profile,"Default","Preferences"),JSON.stringify({partition:{default_zoom_level:{x:Math.log(2)/Math.log(1.2)}}}),{flag:"wx"});
    }
    child=spawn(chrome,["--headless","--remote-debugging-port=0","--remote-debugging-address=127.0.0.1","--user-data-dir="+profile,"--ignore-certificate-errors-spki-list="+spki,"--no-first-run","--no-default-browser-check","--disable-background-networking","--disable-component-update","--disable-sync","--disable-default-apps","--disable-extensions","--proxy-server=http://127.0.0.1:1",...(mode==="zoom"?["--window-size=1366,768","--force-device-scale-factor=1"]:[]),"about:blank"],{stdio:"ignore",windowsHide:true});
    const startup=Date.now();let spawnFailed=false,exitCode=null,portFile="pending";
    child.on("error",()=>{spawnFailed=true});child.on("exit",code=>{closed=true;exitCode=code});
    let port;
    try{
        await until(async()=>{
            if(spawnFailed)throw Error("CHROME_SPAWN");
            if(closed)throw Error("CHROME_EXIT");
            try{port=Number((await readFile(join(profile,"DevToolsActivePort"),"utf8")).split(/\r?\n/)[0]);portFile="read";return Number.isInteger(port)&&port>0&&port<65536}
            catch(e){portFile=e.code==="ENOENT"?"missing":"unreadable";return false}
        },"DEVTOOLS_READY",40000);
    }catch(e){console.log("D203_CHROME_START_DIAGNOSTIC "+JSON.stringify({elapsedMs:Date.now()-startup,spawnFailed,closed,exitCode,portFile}));throw e}
    console.log("D203_CHROME_START_DIAGNOSTIC "+JSON.stringify({elapsedMs:Date.now()-startup,spawnFailed,closed,exitCode,portFile}));
    stage="CHROME_TARGET_READY";
    // DevToolsActivePort alone does not prove the HTTP target list is ready.
    // Bounded polling of the same owned loopback process, never relaunch.
    let endpoint=null,targetState="pending",targetAttempts=0;
    try{
        await until(async()=>{
            if(closed)throw Error("CHROME_EXIT");
            targetAttempts++;
            let list;
            try{
                const response=await fetch("http://127.0.0.1:"+port+"/json/list",{signal:AbortSignal.timeout(1500),redirect:"error"});
                if(!response.ok){targetState="http";return false;}
                list=await response.json();
            }catch{targetState="transport_or_json";return false;}
            if(!Array.isArray(list)){targetState="shape";return false;}
            const target=list.find(x=>x&&x.type==="page");
            if(!target){targetState="no_page";return false;}
            try{endpoint=new URL(target.webSocketDebuggerUrl);}catch{throw Error("DEBUG_ENDPOINT");}
            need(endpoint.protocol==="ws:"&&["127.0.0.1","localhost"].includes(endpoint.hostname)&&Number(endpoint.port)===port&&!endpoint.username&&!endpoint.password,"DEBUG_ENDPOINT");
            targetState="ready";return true;
        },"DEVTOOLS_TARGET_READY",12000);
    }finally{console.log("D203_CHROME_TARGET_DIAGNOSTIC "+JSON.stringify({state:targetState,attempts:targetAttempts,closed}));}
    stage="CHROME_WEBSOCKET";
    ws=new WebSocket(endpoint);
    await new Promise((r,j)=>{const timer=setTimeout(()=>j(Error("WS_TIMEOUT")),8000);ws.onopen=()=>{clearTimeout(timer);r()};ws.onerror=()=>{clearTimeout(timer);j(Error("WS_ERROR"))};ws.onclose=()=>{clearTimeout(timer);j(Error("WS_CLOSED"))}});
    stage="CHROME_CDP_SETUP";
    ws.onmessage=event=>{const m=JSON.parse(event.data);if(m.id&&pending.has(m.id)){const p=pending.get(m.id);pending.delete(m.id);m.error?p.reject():p.resolve(m.result)}else if(m.method==="Network.requestWillBeSent"){const u=m.params.request.url;if(!u.startsWith(origin+"/")&&!u.startsWith("data:")&&u!=="about:blank"&&!((mode==="operational"||mode==="multi"||mode==="zoom")&&u.startsWith("blob:"+origin+"/")))external++}else if(m.method==="Runtime.exceptionThrown")exceptions++;else if(m.method==="Page.loadEventFired")loads++};
    await command("Page.enable");await command("Runtime.enable");await command("Network.enable");
    if(mode!=="zoom")await command("Emulation.setDeviceMetricsOverride",{width:1366,height:768,deviceScaleFactor:1,mobile:false});
    if(mode==="zoom"){
        stage="MX_PAGE_ZOOM";
        await navigate();await waitExpr(visible("signin"),"ZOOM_SIGNIN");
        const metrics=await evaluate('(()=>({ratio:devicePixelRatio,width:innerWidth,outer:outerWidth,scale:visualViewport.scale,css:getComputedStyle(document.documentElement).zoom,body:getComputedStyle(document.body).zoom}))()');
        const nativeZoom=m=>Math.abs(m.ratio-2)<.02&&m.width>=600&&m.width<=750&&m.outer>=1300&&m.outer<=1400&&Math.abs(m.scale-1)<.01&&m.css==="1"&&m.body==="1";
        // Establish actual browser zoom, not only a CSS viewport of 683 px.
        console.log("MX_PAGE_ZOOM_GEOMETRY "+JSON.stringify({ratio:metrics.ratio,width:metrics.width,outer:metrics.outer,scale:metrics.scale}));
        need(nativeZoom(metrics),"ZOOM_NATIVE_GEOMETRY");
        await evaluate('document.getElementById("password").value='+JSON.stringify(password)+';document.getElementById("login").requestSubmit()');
        const idle='document.getElementById("protected").getAttribute("aria-busy")==="false"';
        await waitExpr(screenIs("intelligence")+' && '+idle+' && document.getElementById("ops-orders").textContent!=="—"',"ZOOM_LOGIN");
        const facts=()=>evaluate('Promise.all(["/api/planning/W1","/api/simulation/W1","/api/inventory/W1"].map(async p=>{const r=await fetch(p,{cache:"no-store"});if(!r.ok)throw Error("fact");return r.json()})).then(d=>JSON.stringify(d))');
        const before=await facts();
        async function key(key,reverse=false){
            const vk=key==="Tab"?9:key==="Escape"?27:13,e={key,code:key,windowsVirtualKeyCode:vk,nativeVirtualKeyCode:vk,modifiers:reverse?8:0};
            await command("Input.dispatchKeyEvent",key==="Enter"?{...e,type:"keyDown",text:"\r",unmodifiedText:"\r"}:{...e,type:"rawKeyDown"});
            await command("Input.dispatchKeyEvent",{...e,type:"keyUp"});
        }
        // Computed contrast census; do not export labels, input values or record identities.
        // Complex paint/native widgets remain explicit unresolved samples, never silent passes.
        const auditStages=[];
        async function visualAudit(tag,focusRequired=false){
            const counts=await evaluate("("+function(){
                const color=v=>{const m=v.match(/^rgba?\(([^)]+)\)$/);if(!m)return null;const a=m[1].split(",").map(Number);return a.length===3?[...a,1]:a.length===4?a:null};
                const lum=v=>v.slice(0,3).map(x=>x/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4).reduce((n,x,i)=>n+x*[.2126,.7152,.0722][i],0);
                const ratio=(a,b)=>a&&b&&a[3]===1&&b[3]===1?(Math.max(lum(a),lum(b))+.05)/(Math.min(lum(a),lum(b))+.05):null;
                function paint(e){
                    const layers=[];
                    for(let p=e;p;p=p.parentElement){
                        const s=getComputedStyle(p),a=color(s.backgroundColor);
                        if(s.backgroundImage!=="none"||Number(s.opacity)!==1||!a)return null;
                        layers.push(a);if(a[3]===1)break;
                    }
                    let bg=[255,255,255,1];
                    for(const a of layers.reverse())bg=[...a.slice(0,3).map((v,i)=>v*a[3]+bg[i]*(1-a[3])),1];
                    return bg;
                }
                function shown(e){
                    const r=e.getBoundingClientRect(),s=getComputedStyle(e);
                    return r.width>0&&r.height>0&&r.right>0&&r.left<innerWidth&&s.visibility==="visible"&&!e.closest("[hidden],[inert]")&&e.checkVisibility({opacityProperty:true,visibilityProperty:true});
                }
                const groups=Object.fromEntries(["text","field","selected","focus"].map(k=>[k,{n:0,low:0,unknown:0,min:2100}]));
                const add=(key,v,target)=>{const g=groups[key];if(v===null||!Number.isFinite(v)){g.unknown++;return}g.n++;if(v<target)g.low++;g.min=Math.min(g.min,Math.floor(v*100))};
                let disabled=0,native=0,unlabelled=0;
                for(const e of document.querySelectorAll("button,a[href],summary,input:not([type=hidden]),select,textarea")){
                    if(!shown(e))continue;
                    if(e.matches(":disabled")||e.closest('[aria-disabled="true"]')){disabled++;continue}
                    const s=getComputedStyle(e),bg=paint(e),outside=paint(e.parentElement);
                    if(e.matches('input[type=checkbox],input[type=radio],input[type=range],input[type=color],input[type=file]')){native++;continue}
                    if(e.matches("input,select,textarea")){
                        add("text",ratio(color(s.color),bg),4.5);
                        const border=s.borderTopStyle!=="none"&&parseFloat(s.borderTopWidth)>0?ratio(color(s.borderTopColor),outside):null;
                        const fill=ratio(bg,outside);
                        add("field",border===null?fill:fill===null?border:Math.max(border,fill),3);
                    }else{
                        const walker=document.createTreeWalker(e,NodeFilter.SHOW_TEXT);let node,found=false;
                        while((node=walker.nextNode())){
                            if(!node.textContent.trim()||!shown(node.parentElement))continue;
                            found=true;const t=node.parentElement,ts=getComputedStyle(t);
                            add("text",ratio(color(ts.color),paint(t)),4.5);
                        }
                        if(!found)unlabelled++;
                    }
                    if(e.matches('[aria-current="page"],[aria-pressed="true"]')){
                        const side=e.matches('[aria-current="page"]')?"Left":"Top";
                        const v=s["border"+side+"Style"]!=="none"&&parseFloat(s["border"+side+"Width"])>0?ratio(color(s["border"+side+"Color"]),bg):null;
                        add("selected",v,3);
                    }
                }
                const f=document.activeElement;
                if(f&&shown(f)&&f.matches(":focus-visible")){
                    const fs=getComputedStyle(f),outer=paint(f.parentElement);
                    add("focus",fs.outlineStyle!=="none"&&parseFloat(fs.outlineWidth)>0?ratio(color(fs.outlineColor),outer):null,3);
                }
                const result=[];
                for(const k of ["text","field","selected","focus"]){const g=groups[k];result.push(g.n,g.low,g.unknown,g.n?g.min:0)}
                return [...result,disabled,native,unlabelled];
            }.toString()+")()");
            need(Array.isArray(counts)&&counts.length===19&&counts.every(n=>Number.isInteger(n)&&n>=0&&n<=10000),"VISUAL_AUDIT_SCHEMA");
            console.log("MX_VISUAL_AUDIT "+tag+" "+counts.join(" "));
            need(counts[0]>0&&(!focusRequired||counts[12]+counts[14]===1),"VISUAL_AUDIT_COVERAGE_"+tag.toUpperCase());
            auditStages.push(tag);
        }
        const checks=[["intelligence",["geo-node","tower-plan"]],["planning",["planning-refresh","opt-prepare"]],["resources",["resource-refresh","resource-filter"]],["analytics",["bi-refresh","bi-reset"]],["recovery",["observe"]]];
        await screen("recovery");
        let reflow=0,keyboard=0,controls=0,minText=21;
        for(const [route,ids] of checks){
            await screen(route);
            await evaluate('window.scrollTo(0,0)');
            need(await evaluate('(()=>{const h=document.getElementById("screen-title").getBoundingClientRect(),m=document.getElementById("workspace-menu"),n=document.getElementById("workspace-menu-content"),s=document.getElementById("access-state");return h.top>=0&&h.bottom<=innerHeight&&m.getAttribute("aria-expanded")==="false"&&m.getClientRects().length===1&&n.getClientRects().length===0&&s.getClientRects().length===1})()'),"ZOOM_FIRST_VIEW_"+route.toUpperCase());
            if(route==="intelligence"||route==="analytics")await visualEvidence("zoom200-"+route+"-1366");
            const sample=await evaluate(`(()=>{
                const rgb=v=>{const m=v.match(/^rgba?\\(([^)]+)\\)$/);return m?m[1].split(",").map(Number):null};
                const lum=v=>v.slice(0,3).map(x=>x/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4).reduce((s,x,i)=>s+x*[.2126,.7152,.0722][i],0);
                const contrast=(a,b)=>(Math.max(lum(a),lum(b))+.05)/(Math.min(lum(a),lum(b))+.05);
                function bg(e){for(let p=e;p;p=p.parentElement){const c=rgb(getComputedStyle(p).backgroundColor);if(c&&(c.length===3||c[3]===1))return c;if(c&&c[3]!==0)return null;}return [255,255,255]}
                const out=[];
                for(const id of ${JSON.stringify(ids)}){const e=document.getElementById(id);if(!e||!e.getClientRects().length||e.disabled)continue;const s=getComputedStyle(e),a=rgb(s.color),b=bg(e);if(a&&b&&(a.length===3||a[3]===1))out.push(contrast(a,b));}
                return {reflow:document.documentElement.scrollWidth<=innerWidth+2,zoom:devicePixelRatio,focus:document.activeElement.id==="screen-title",ratios:out};
            })()`);
            need(Math.abs(sample.zoom-2)<.02&&sample.focus,"ZOOM_ROUTE_STATE_"+route.toUpperCase());
            need(sample.reflow,"ZOOM_REFLOW_"+route.toUpperCase());reflow++;
            need(sample.ratios.length>=1&&sample.ratios.every(n=>Number.isFinite(n)&&n>=4.5&&n<=21),"ZOOM_CONTROL_TEXT_"+route.toUpperCase());
            controls+=sample.ratios.length;minText=Math.min(minText,...sample.ratios);
            await visualAudit(route);
            await key("Tab");
            need(await evaluate('document.activeElement.id==="workspace-nav-return"&&document.activeElement.getBoundingClientRect().width>0&&getComputedStyle(document.activeElement).outlineStyle==="solid"'),"ZOOM_VISIBLE_RETURN_"+route.toUpperCase());
            await key("Enter");
            need(await evaluate('document.activeElement===document.querySelector("#workspace-nav a[aria-current=page]")&&document.getElementById("workspace-menu").getAttribute("aria-expanded")==="true"'),"ZOOM_KEYBOARD_RETURN_"+route.toUpperCase());keyboard++;
            await visualAudit("nav-"+route,true);
            // Observe the actual trusted link activation after the delegated handler.
            await evaluate('(()=>{window.__zoomActivation={trusted:false,prevented:false};document.addEventListener("click",e=>{window.__zoomActivation={trusted:e.isTrusted,prevented:e.defaultPrevented}},{once:true});})()');
            await key("Enter");
            const closed=await evaluate(`new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>{const e=window.__zoomActivation;delete window.__zoomActivation;resolve({heading:document.activeElement.id==="screen-title",collapsed:document.getElementById("workspace-menu").getAttribute("aria-expanded")==="false",hidden:document.getElementById("workspace-menu-content").getClientRects().length===0,route:location.hash===${JSON.stringify("#"+route)},trusted:e?.trusted===true,prevented:e?.prevented===true})})))`);
            // Fixed route enum and six booleans only; no user identifiers or page text.
            console.log("MX_ZOOM_ROUTE_CLOSE "+route+" "+["heading","collapsed","hidden","route","trusted","prevented"].map(k=>closed[k]?1:0).join(" "));
            need(Object.values(closed).every(x=>x===true),"ZOOM_CURRENT_ROUTE_CLOSE_"+route.toUpperCase());
        }
        await evaluate('document.getElementById("workspace-menu").focus()');await key("Enter");
        need(await evaluate('document.getElementById("workspace-menu").getAttribute("aria-expanded")==="true"&&document.querySelectorAll("#workspace-nav a").length===12'),"ZOOM_MENU_OPEN");
        await key("Enter");need(await evaluate('document.getElementById("workspace-menu").getAttribute("aria-expanded")==="false"&&document.getElementById("workspace-menu-content").getClientRects().length===0'),"ZOOM_MENU_CLOSE");
        console.log("MX_ZOOM_COMPACT_NAV_PASS");
        // One continuous read-only operator tour. Only the initial route is set up
        // programmatically. All subsequent focus changes and activations use trusted keys.
        const tourBefore=await facts();
        need(await evaluate('Promise.all(["/api/planning/W1","/api/geography/W1"].map(async p=>{const r=await fetch(p,{cache:"no-store"});if(!r.ok)throw Error("fixture");return r.json()})).then(([p,g])=>p.plans.length===0&&p.orders.length===16&&g.demand.length===16&&g.demand.reduce((n,o)=>n+o.cases,0)===360)'),"ZOOM_TOUR_FRESH_DEMAND");
        await screen("intelligence");
        const activeIs=selector=>evaluate('document.activeElement.matches('+JSON.stringify(selector)+')');
        async function walk(selector,label,reverse=false){
            for(let i=0;i<=160;i++){
                if(await activeIs(selector))return i;
                if(i<160)await key("Tab",reverse);
            }
            throw Error("ZOOM_TOUR_TAB_"+label);
        }
        async function activate(selector,label){
            need(await activeIs(selector),"ZOOM_TOUR_FOCUS_"+label);
            await evaluate('(()=>{window.__tourTrusted=false;document.activeElement.addEventListener("click",e=>{window.__tourTrusted=e.isTrusted},{once:true})})()');
            await key("Enter");
            need(await evaluate('window.__tourTrusted===true'),"ZOOM_TOUR_TRUST_"+label);
            await evaluate('delete window.__tourTrusted');
        }
        async function returnNav(label){
            await walk("#workspace-nav-return",label,true);
            await activate("#workspace-nav-return",label);
            need(await activeIs('#workspace-nav a[aria-current="page"]'),"ZOOM_TOUR_RETURN_"+label);
        }
        async function nextArea(route,label){
            await returnNav(label);
            const selector='#workspace-nav a[href="#'+route+'"]';
            if(route==="recovery"){
                const settings="#workspace-nav .nav-group:last-child summary";
                await walk(settings,"SETTINGS_MENU");
                await activate(settings,"SETTINGS_MENU");
            }
            await walk(selector,label);
            await activate(selector,label);
            await waitExpr(screenIs(route)+' && '+idle,"ZOOM_TOUR_ROUTE_"+label);
            need(await activeIs("#screen-title"),"ZOOM_TOUR_HEADING_"+label);
        }
        // Dismiss the open menu from inside it, then reopen by keyboard.
        await key("Tab");await activate("#workspace-nav-return","ESCAPE_SETUP");
        await key("Escape");
        need(await evaluate('document.activeElement.id==="workspace-menu"&&document.getElementById("workspace-menu").getAttribute("aria-expanded")==="false"'),"ZOOM_TOUR_ESCAPE");
        await activate("#workspace-menu","MENU_REOPEN");
        await walk('#workspace-nav a[href="#intelligence"]',"TOWER_LINK");
        await activate('#workspace-nav a[href="#intelligence"]',"TOWER_LINK");
        need(await activeIs("#screen-title"),"ZOOM_TOUR_TOWER_HEADING");
        await walk("#tower-plan","TOWER_PLAN");
        await activate("#tower-plan","TOWER_PLAN");
        await waitExpr(screenIs("planning")+' && '+idle,"ZOOM_TOUR_PLANNING");
        need(await evaluate('(()=>{const e=document.getElementById("opt-prepare");return e.dataset.allowed==="true"&&!e.disabled&&document.getElementById("tower-planning").open&&document.getElementById("opt-config").open&&e.getClientRects().length>0})()'),"ZOOM_TOUR_PREVIEW_READINESS");
        await walk("#opt-prepare","PREVIEW");
        await activate("#opt-prepare","PREVIEW");
        await waitExpr(idle+' && !document.getElementById("opt-results").hidden && document.getElementById("opt-strategy-cards").children.length>0',"ZOOM_TOUR_PREVIEW");
        need(await evaluate('!document.getElementById("opt-confirm").checked&&document.getElementById("opt-publish").disabled'),"ZOOM_TOUR_NO_APPROVAL");
        await visualAudit("preview");
        console.log("MX_ZOOM_TOUR_PASS TOWER_PLANNING_PREVIEW");
        await nextArea("resources","RESOURCES");
        await walk("#resource-mode-driver","DRIVERS");
        await activate("#resource-mode-driver","DRIVERS");
        need(await evaluate('document.getElementById("resource-mode-driver").getAttribute("aria-pressed")==="true"&&!document.getElementById("resource-pane-driver").hidden&&document.querySelectorAll("#resource-drivers tr .resource-row-link").length>0'),"ZOOM_TOUR_DRIVER_RECORDS");
        const driverLink="#resource-drivers tr:first-child .resource-row-link";
        await walk(driverLink,"DRIVER_INSPECT");
        await activate(driverLink,"DRIVER_INSPECT");
        need(await evaluate('document.activeElement.id==="resource-inspect"&&document.getElementById("resource-inspect").value==="driver:"+document.querySelector("#resource-drivers tr:first-child td").textContent'),"ZOOM_TOUR_EXACT_DRIVER");
        await visualAudit("drivers");
        console.log("MX_ZOOM_TOUR_PASS RESOURCE_INSPECTION");
        await nextArea("analytics","ANALYTICS");
        await walk("#bi-service-review","SERVICE_REVIEW");
        await activate("#bi-service-review","SERVICE_REVIEW");
        need(await evaluate('document.activeElement.id==="bi-order-scope"&&document.getElementById("bi-order-detail").open&&["outstanding","overdue"].includes(document.getElementById("bi-order-scope").value)'),"ZOOM_TOUR_SERVICE_SCOPE");
        await checkIntelligenceOracle("ZOOM_TOUR_ANALYTICS_ORACLE");
        await visualAudit("demand");
        console.log("MX_ZOOM_TOUR_PASS ANALYTICS_DEMAND");
        await nextArea("recovery","SETTINGS");
        await walk("#recovery details > summary","DIAGNOSTICS");
        await activate("#recovery details > summary","DIAGNOSTICS");
        need(await evaluate('document.querySelector("#recovery details").open&&document.getElementById("denial").getClientRects().length>0'),"ZOOM_TOUR_DIAGNOSTICS_OPEN");
        await activate("#recovery details > summary","DIAGNOSTICS_CLOSE");
        need(await evaluate('!document.querySelector("#recovery details").open'),"ZOOM_TOUR_DIAGNOSTICS_CLOSE");
        need(await facts()===tourBefore,"ZOOM_TOUR_SERVER_PARITY");
        await visualAudit("diagnostics");
        console.log("MX_ZOOM_TOUR_PASS SETTINGS_READ_ONLY");
        need(auditStages.length===14,"VISUAL_AUDIT_STAGE_COUNT");
        await command("Emulation.setEmulatedMedia",{features:[{name:"prefers-reduced-motion",value:"reduce"}]});
        need(await evaluate('(()=>{const s=getComputedStyle(document.getElementById("screen-title"));return matchMedia("(prefers-reduced-motion: reduce)").matches&&s.animationName==="none"&&s.transitionProperty==="none"&&s.scrollBehavior==="auto"})()'),"ZOOM_REDUCED_MOTION");
        await command("Emulation.setEmulatedMedia",{features:[]});
        need(await facts()===before,"ZOOM_READ_ONLY");
        await click("logout");await waitExpr(visible("signin")+' && document.getElementById("protected").hidden',"ZOOM_LOGOUT");
        need(await evaluate('fetch("/api/planning/W1",{cache:"no-store"}).then(r=>r.status)')===401,"ZOOM_LOGOUT_DENIAL");
        need(external===0&&exceptions===0,"ZOOM_NETWORK_OR_JS_EXCEPTION");
        console.log("MX_PAGE_ZOOM_RESULT "+JSON.stringify({reflow,keyboard,controls,minText:Math.floor(minText*100)/100,reducedMotion:true,readOnly:true}));
        console.log("MX_PAGE_ZOOM_PASS");
    }else if(mode==="multi"){
        stage="M01_PUBLICATION";
        await navigate();await waitExpr(visible("signin"),"MULTI_ANONYMOUS");
        await evaluate('document.getElementById("password").value='+JSON.stringify(password)+';document.getElementById("login").requestSubmit()');
        const idle='document.getElementById("protected").getAttribute("aria-busy")==="false"';
        const choose=async(id,value)=>evaluate('(()=>{const e=document.getElementById('+JSON.stringify(id)+');e.value='+JSON.stringify(value)+';e.dispatchEvent(new Event("change"));return e.value})()');
        const getRoute=()=>evaluate('fetch("/api/simulation/W1").then(r=>r.json()).then(d=>d.multiRoutes[0])');
        await waitExpr(screenIs("intelligence")+' && '+idle,"MULTI_LOGIN");
        await screen("intelligence");
        need(await evaluate('(async()=>{const d=await fetch("/api/planning/W1").then(r=>r.json()),s=d.shifts.find(x=>x.driver==="SCL-EMP-001");const local=v=>{const x=new Date(v);return new Date(x.getTime()-x.getTimezoneOffset()*60000).toISOString().slice(0,16)};document.getElementById("opt-start").value=local(s.start);document.getElementById("opt-end").value=local(s.end);return true})()'),"MULTI_HORIZON");
        await click("opt-preview");
        await waitExpr(idle+' && !document.getElementById("multi-publish").disabled && !document.getElementById("opt-consolidation-panel").hidden',"MULTI_PREVIEW");
        const offer=await evaluate('[...document.getElementById("multi-offer").options].find(o=>o.textContent.includes("NAT-FAC-001")&&o.textContent.includes("NAT-CUS-001 → NAT-CUS-002"))?.value');
        need(typeof offer==="string","MULTI_OFFER");
        await choose("multi-offer",offer);
        await evaluate('document.getElementById("multi-publish-confirm").checked=true');await click("multi-publish");
        await waitExpr(idle+' && document.getElementById("opt-feedback").textContent.includes("published")',"MULTI_PUBLISH");
        need(await evaluate('fetch("/api/planning/W1").then(r=>r.json()).then(d=>d.plans.length===0&&d.multiRoutes.length===1&&d.multiRoutes[0].stage==="Published"&&d.multiRoutes[0].stops.reduce((n,s)=>n+s.cases,0)===30)'),"MULTI_PUBLISH_PARITY");
        console.log("P5_BROWSER_MULTI_PASS M01_PUBLICATION");
        stage="M02_DELAY_RELOAD_RESUME";
        await screen("simulation");
        const act=async(kind,stop=0,cases=0,reason="",replacement="")=>{
            need(await choose("multi-kind",kind)===kind,"MULTI_ACTION_AVAILABLE");
            if(stop)need(await choose("multi-stop",String(stop))===String(stop),"MULTI_STOP_AVAILABLE");
            if(replacement)need(await choose("multi-replacement",replacement)===replacement,"MULTI_REPLACEMENT_AVAILABLE");
            await evaluate('document.getElementById("multi-cases").value='+JSON.stringify(String(cases))+';document.getElementById("multi-reason").value='+JSON.stringify(reason)+';document.getElementById("multi-confirm").checked=true');
            await click("multi-act");
            await waitExpr(idle+' && '+text("multi-feedback","Multi-stop action committed."),"MULTI_ACTION_"+kind.toUpperCase());
        };
        const advance=async(minutes,target)=>{
            need(await choose("sim-minutes",String(minutes))===String(minutes),"MULTI_CLOCK_OPTION");
            await click("sim-advance");await waitExpr(idle+' && '+text("sim-tick",String(target)),"MULTI_CLOCK_ADVANCE");
        };
        await click("journey-mode-multi");need(await evaluate('!document.getElementById("journey-pane-multi").hidden && document.getElementById("journey-pane-single").hidden'),"MULTI_FOCUSED_DESK");
        need(await evaluate('document.getElementById("multi-action-context").textContent.includes("Published") && document.getElementById("multi-cases").disabled'),"MULTI_PUBLISHED_CONTEXT");
        need(await evaluate('document.getElementById("multi-action-context").textContent.includes("Awaiting confirmed departure") && document.getElementById("multi-action-review").textContent.includes(document.getElementById("multi-route").value.slice(0,8))'),"MULTI_DEPARTURE_REVIEW");
        await act("start");
        await waitExpr(text("sim-open","1"),"MULTI_OPEN_COUNT");
        const geoNodes=(await evaluate('fetch("/api/geography/W1").then(r=>r.json())')).nodes;
        const initialRoute=await getRoute();
        const coords=[["Facility",initialRoute.facility],["Customer",initialRoute.stops[0].customer],["Customer",initialRoute.stops[1].customer],["Facility",initialRoute.facility]].map(([kind,id])=>{const n=geoNodes.find(x=>x.kind===kind&&x.id===id);need(n&&Number.isFinite(n.longitude)&&Number.isFinite(n.latitude),"MULTI_GEO_ENDPOINT");return [n.longitude,n.latitude]});
        async function geoAt(tick,leg,fraction,paused){
            const r=await getRoute(),lon=coords[leg][0]+(coords[leg+1][0]-coords[leg][0])*fraction,lat=coords[leg][1]+(coords[leg+1][1]-coords[leg][1])*fraction;
            try{await waitExpr('(()=>{const d=document.getElementById("sim-geo-map").dataset;try{const p=JSON.parse(d.renderedJourney);return !document.getElementById("sim-geo-panel").hidden&&!!document.querySelector("#sim-geo-map canvas")&&d.renderedRevision===d.requestedRevision&&d.points==="1"&&p.key==='+JSON.stringify(r.id)+'&&p.tick==='+tick+'&&p.movingMinutes==='+r.movingMinutes+'&&p.vehicle==='+JSON.stringify(r.vehicle)+'&&p.assignment==='+r.assignmentVersion+'&&p.paused==='+paused+'&&Math.abs(p.lon-('+lon+'))<1e-8&&Math.abs(p.lat-('+lat+'))<1e-8&&Math.abs(p.geometry[0]-('+lon+'))<0.03&&Math.abs(p.geometry[1]-('+lat+'))<0.03}catch{return false}})()',"MULTI_GEO_TICK_"+tick+(paused?"_PAUSED":"_MOVING"));}catch(error){
                const actual=await evaluate('(()=>{const d=document.getElementById("sim-geo-map").dataset;return {hidden:document.getElementById("sim-geo-panel").hidden,canvas:!!document.querySelector("#sim-geo-map canvas"),requested:d.requestedRevision,submitted:d.submittedRevision,rendered:d.renderedRevision,points:d.points,journey:d.renderedJourney}})()');
                console.log("MULTI_GEO_DIAGNOSTIC "+JSON.stringify({expected:{tick,leg,fraction,paused,movingMinutes:r.movingMinutes,lon,lat},actual}));throw error;
            }
        }
        async function openGeo(){await click("sim-geo-open");}
        await openGeo();await geoAt(0,0,0,false);
        await click("sim-map-inspect");
        need(await evaluate('document.activeElement.id==="multi-route"&&document.getElementById("multi-route").value===document.getElementById("sim-map-select").value'),"MULTI_GEO_INSPECT");
        await advance(15,15);await geoAt(15,0,15/80,false);await act("delay",0,0,"Traffic delay");await geoAt(15,0,15/80,true);
        const held=await getRoute();
        need(held.pausedTick===15&&held.distanceMetres===7500&&held.movingMinutes===15,"MULTI_PAUSE_ORACLE");
        await waitExpr(text("sim-paused","1"),"MULTI_PAUSE_COUNT");
        await advance(60,75);await geoAt(75,0,15/80,true);
        const beforeReload=loads;await command("Page.reload",{ignoreCache:true});await until(()=>loads>beforeReload,"MULTI_RELOAD");
        await waitExpr(screenIs("simulation")+' && '+idle+' && '+text("sim-tick","75")+' && '+text("sim-paused","1"),"MULTI_RELOAD_PARITY");
        const reopened=await getRoute();
        need(reopened.distanceMetres===held.distanceMetres&&reopened.accruedFuelCents===held.accruedFuelCents&&reopened.stops.every(s=>s.delivered===0)&&reopened.pausedTick===15,"MULTI_FREEZE");
        // Review the exact paused assignment from the tower, before opening the journey map.
        await screen("intelligence");await waitExpr(idle,"PINNACLE_INCIDENT_TOWER_IDLE");
        need(await evaluate('document.querySelectorAll("#tower-exceptions-list [data-incident-plan]").length===1&&document.querySelector("#tower-exceptions-list [data-incident-plan]").dataset.incidentPlan==='+JSON.stringify(reopened.id)),"PINNACLE_INCIDENT_EXACT_LINK");
        const incidentBefore=JSON.stringify(await getRoute());
        await evaluate('document.querySelector("#tower-exceptions-list [data-incident-plan]").click()');
        await waitExpr(screenIs("simulation")+' && '+idle,"PINNACLE_INCIDENT_REVIEW");
        need(await evaluate('document.getElementById("multi-route").value==='+JSON.stringify(reopened.id)+'&&!document.getElementById("multi-confirm").checked&&document.getElementById("multi-action-review").textContent.includes("Delay remains active")'),"PINNACLE_INCIDENT_REVIEW_CONTEXT");
        need(JSON.stringify(await getRoute())===incidentBefore,"PINNACLE_INCIDENT_REVIEW_NO_MUTATION");
        await openGeo();await geoAt(75,0,15/80,true);
        await act("resume");need((await getRoute()).dueTick===140,"MULTI_RESUME_DUE");await geoAt(75,0,15/80,false);
        await advance(240,315);let route=await getRoute();
        need(route.stage==="At stop"&&route.currentStop===1&&route.distanceMetres===40000&&route.stops.every(s=>s.delivered===0),"MULTI_FIRST_ARRIVAL");
        await geoAt(315,0,1,false);
        console.log("P5_BROWSER_MULTI_PASS M02_DELAY_RELOAD_RESUME");
        stage="M04_BREAKDOWN_REPAIR_RESUME";
        const resources=()=>evaluate('fetch("/api/resources/W1").then(r=>r.json())');
        const analytics=()=>evaluate('fetch("/api/analytics/W1").then(r=>r.json())');
        const original=route.vehicle;
        await act("deliver",1,16);await act("leave");await advance(15,330);
        await geoAt(330,1,15/140,false);
        const beforeBreak=await getRoute();
        await act("breakdown",0,0,"Engine inspection required");
        let broken=await getRoute();let fleet=await resources();
        need(broken.pausedTick===330&&broken.breakdownState==="Repair required"&&broken.distanceMetres===beforeBreak.distanceMetres&&fleet.vehicles.find(v=>v.id===original).availability==="Maintenance"&&fleet.maintenance.filter(m=>m.vehicle===original&&!m.closedUtc).length===1,"MULTI_BREAKDOWN_PARITY");
        need(await evaluate('[...document.getElementById("multi-kind").options].map(o=>o.value).sort().join(",")==="handover,repair"'),"MULTI_BREAKDOWN_GUARD");
        need(await evaluate('document.getElementById("multi-action-review").textContent.includes("Repair evidence or a screened replacement")&&!document.getElementById("multi-confirm").checked'),"PINNACLE_RECOVERY_GUIDANCE");
        await advance(60,390);await geoAt(390,1,15/140,true);broken=await getRoute();
        need(broken.distanceMetres===beforeBreak.distanceMetres&&broken.accruedFuelCents===beforeBreak.accruedFuelCents&&broken.movingMinutes===beforeBreak.movingMinutes&&broken.stops[0].delivered===16,"MULTI_BREAKDOWN_FREEZE");
        const incidentCustody=JSON.stringify(broken.stops.map(s=>[s.order,s.dispatched,s.delivered,s.returned]));
        const incidentTask=fullTask("T3_INCIDENT");
        const e1IncidentStart=performance.now();
        await act("repair",0,0,"Inspection passed");
        incidentTask.actions+=3;incidentTask.fields++;incidentTask.assignments+=2;incidentTask.approvals++;
        fleet=await resources();let repaired=await getRoute();
        need(repaired.breakdownState==="Cleared for rescreening"&&repaired.pausedTick===330&&fleet.vehicles.find(v=>v.id===original).availability==="Unavailable"&&fleet.maintenance.filter(m=>m.vehicle===original&&m.closedUtc).length===1,"MULTI_REPAIR_PARITY");
        await act("resume");incidentTask.actions+=3;incidentTask.assignments+=2;incidentTask.approvals++;
        taskEnd(incidentTask);
        route=await getRoute();await geoAt(390,1,15/140,false);
        need(route.vehicle===original&&route.assignmentVersion===1&&route.pausedTick===null&&route.breakdownState===null&&route.dueTick===515&&(await resources()).vehicles.find(v=>v.id===original).availability==="Available","MULTI_REPAIR_RESUME");
        e1Metric("resolve_incident","repair_rescreen_resume",e1IncidentStart,6,1);
        need(JSON.stringify(route.stops.map(s=>[s.order,s.dispatched,s.delivered,s.returned]))===incidentCustody&&route.distanceMetres===broken.distanceMetres&&route.accruedFuelCents===broken.accruedFuelCents,"FULL_TASK_INCIDENT_CUSTODY");
        taskReceipt(incidentTask);
        console.log("P5_BROWSER_MULTI_PASS M04_BREAKDOWN_REPAIR_RESUME");
        stage="M05_REPLACEMENT_RELOAD_CUSTODY";
        await advance(15,405);await act("breakdown",0,0,"Recurring engine fault");
        const beforeSwap=await getRoute();
        await advance(60,465);
        const swapReload=loads;await command("Page.reload",{ignoreCache:true});await until(()=>loads>swapReload,"MULTI_SWAP_RELOAD");
        await waitExpr(screenIs("simulation")+' && '+idle+' && '+text("sim-tick","465")+' && '+text("sim-paused","1"),"MULTI_SWAP_REOPEN");
        await openGeo();await geoAt(465,1,30/140,true);
        const reopenedSwap=await getRoute();
        need(reopenedSwap.breakdownState==="Repair required"&&reopenedSwap.pausedTick===405&&reopenedSwap.distanceMetres===beforeSwap.distanceMetres&&reopenedSwap.accruedFuelCents===beforeSwap.accruedFuelCents,"MULTI_SWAP_FREEZE");
        need(await choose("multi-kind","handover")==="handover","MULTI_HANDOVER_ACTION");
        const choices=await evaluate('[...document.getElementById("multi-replacement").options].map(o=>o.value).filter(Boolean)');
        fleet=await resources();
        need(Array.isArray(choices)&&choices.length>0&&choices.every(id=>fleet.vehicles.some(v=>v.id===id&&v.id!==original&&v.facilityId===beforeSwap.facility&&v.category==="Truck"&&v.eligible)),"MULTI_REPLACEMENT_DEPOT_MATCH");
        need(await evaluate('document.getElementById("multi-cases").value==="14"&&document.getElementById("multi-cases").min==="14"&&document.getElementById("multi-cases").max==="14"'),"MULTI_HANDOVER_CARGO_CONTROL");
        const replacement=choices[0];
        await act("handover",0,14,"Cargo and inspection confirmed",replacement);
        route=await getRoute();await geoAt(465,1,30/140,false);const swapBi=await analytics();
        need(route.vehicle===replacement&&route.originalVehicle===original&&route.assignmentVersion===2&&route.pausedTick===null&&route.breakdownState===null&&route.dueTick===575&&route.distanceMetres===beforeSwap.distanceMetres&&route.accruedFuelCents===beforeSwap.accruedFuelCents&&route.stops[0].delivered===16&&swapBi.stock.filter(s=>s.custody==="Transit").reduce((n,s)=>n+s.cases,0)===14&&swapBi.openBreakdowns===0&&swapBi.fleet.find(v=>v.id===replacement).booked&&!swapBi.fleet.find(v=>v.id===original).booked,"MULTI_HANDOVER_ORACLE");
        need((await resources()).vehicles.find(v=>v.id===original).availability==="Maintenance","MULTI_OLD_TRUCK_HELD");
        await waitExpr(text("sim-paused","0")+' && document.getElementById("multi-journeys").textContent.includes('+JSON.stringify(replacement+" (v2)")+')',"MULTI_ASSIGNMENT_RENDER");
        console.log("P5_BROWSER_MULTI_PASS M05_REPLACEMENT_RELOAD_CUSTODY");
        stage="M03_CUSTODY_CLOSURE_LOGOUT";
        await advance(240,705);route=await getRoute();
        need(route.stage==="At stop"&&route.currentStop===2&&route.stops[0].delivered===16&&route.stops[1].delivered===0,"MULTI_SECOND_ARRIVAL");
        await geoAt(705,1,1,false);
        need(await choose("multi-kind","deliver")==="deliver","PINNACLE_CUSTODY_DELIVER_ACTION");
        need(await choose("multi-stop","2")==="2","PINNACLE_CUSTODY_DELIVER_STOP");
        const beforeFill=JSON.stringify(await getRoute());
        await evaluate('document.getElementById("multi-confirm").checked=true');
        await click("multi-use-outstanding");
        need(await evaluate('document.getElementById("multi-cases").value==="10"&&!document.getElementById("multi-confirm").checked&&document.getElementById("multi-action-review").textContent.includes("Projected remaining custody: 4 cases")'),"PINNACLE_CUSTODY_FILL_PREVIEW");
        need(JSON.stringify(await getRoute())===beforeFill,"PINNACLE_CUSTODY_FILL_NO_MUTATION");
        await act("deliver",2,10);await act("leave");await advance(60,765);await geoAt(765,2,60/180,false);await advance(240,1005);await geoAt(1005,2,1,false);
        need(await choose("multi-kind","close")==="close","PINNACLE_CUSTODY_CLOSE_ACTION");
        need(await evaluate('document.getElementById("multi-action-review").textContent.includes("4 outstanding cases must be reconciled")&&document.getElementById("multi-use-outstanding").hidden'),"PINNACLE_CUSTODY_CLOSE_WARNING");
        await act("return",1,4);
        need(await choose("multi-kind","close")==="close","PINNACLE_CUSTODY_RECONCILED_ACTION");
        need(await evaluate('document.getElementById("multi-action-review").textContent.includes("No outstanding custody")&&!document.getElementById("multi-confirm").checked'),"PINNACLE_CUSTODY_RECONCILED");
        await act("close");
        route=await getRoute();
        need(route.stage==="Closed"&&route.distanceMetres===310000&&route.movingMinutes===400&&route.accruedFuelCents===218240&&route.stops[0].returned===4&&route.stops.reduce((n,s)=>n+s.delivered,0)===26,"MULTI_FINAL_ORACLE");
        await geoAt(1005,2,1,false);
        await evaluate('document.getElementById("sim-filter").value="no-matching-route";document.getElementById("sim-filter").dispatchEvent(new Event("input"))');
        await waitExpr('(()=>{const d=document.getElementById("sim-geo-map").dataset;return d.renderedRevision===d.requestedRevision&&d.points==="0"&&document.getElementById("sim-map-select").disabled})()',"MULTI_GEO_FILTER_EMPTY");
        await evaluate('document.getElementById("sim-filter").value="";document.getElementById("sim-filter").dispatchEvent(new Event("input"))');await geoAt(1005,2,1,false);
        console.log("P5_BROWSER_MULTI_PASS M06_GEOGRAPHIC_MOVEMENT");
        await waitExpr(text("sim-open","0")+' && document.getElementById("multi-act").disabled',"MULTI_CLOSED_CONTROLS");
        await screen("analytics");await waitExpr(text("bi-delivered","26")+' && document.getElementById("bi-multi-summary").textContent.includes("26 accepted cases")',"MULTI_BI_PARITY");
        const orderCount=await evaluate('fetch("/api/analytics/W1").then(r=>r.json()).then(d=>d.orders.length)');
        need(await evaluate(text("bi-scope-count",orderCount+" order records · 1 trip records")+' && '+text("bi-closed","1 / 1")+' && '+text("bi-cost-km","R 7.04")+' && '+text("bi-cost-case","R 83.94")+' && '+text("bi-efficiency","N/A")+' && '+text("bi-volume-coverage","0 / 1 closed cost-tracked journeys have recorded fuel volume.")+' && document.getElementById("bi-cost-plan").options.length===1'),"MULTI_BI_JOURNEY_GRAIN");
        need(await evaluate('(()=>{const rows=[...document.querySelectorAll("#bi-trips tr")];return rows.length===1&&rows[0].cells.length===13&&rows[0].cells[0].textContent==='+JSON.stringify(route.id)+'&&rows[0].cells[8].textContent==="2182.40"&&rows[0].cells[9].textContent==="310.000"&&rows[0].cells[10].textContent==="2182.40"&&rows[0].cells[11].textContent==="26"&&rows[0].cells[12].textContent==="Two-stop"})()'),"MULTI_BI_TRIP_ROW");
        need(await evaluate('fetch("/api/analytics/W1").then(r=>r.json()).then(d=>d.recovery.length===2&&d.recovery.every(x=>x.minutes===60&&x.plan==='+JSON.stringify(route.id)+')&&d.recovery.some(x=>x.status==="Resumed")&&d.recovery.some(x=>x.status==="Replaced"))'),"MULTI_BI_RECOVERY_ORACLE");
        need(await evaluate('document.getElementById("bi-recovery-summary").textContent.includes("2 resolved · 0 open · p50 60 min · p95 60 min")'),"MULTI_BI_RECOVERY_RENDER");
        need(await evaluate('document.getElementById("bi-paired-basis").textContent.includes("1 / 1 closed journeys")&&[...document.querySelectorAll("#bi-paired-fuel progress")].every(p=>p.value===218240&&p.max===218240)&&document.querySelectorAll("#bi-paired-fuel progress").length===2'),"MX05_MULTI_PAIRED_GRAIN");
        need(await evaluate('document.getElementById("bi-recovery-basis").textContent.includes("2 breakdown records")&&JSON.stringify([...document.querySelectorAll("#bi-recovery-outcome progress")].map(p=>p.value))==="[2,0]"'),"MX05_MULTI_RECOVERY_GRAIN");
        const tripCsv=await evaluate('(async()=>{const original=URL.createObjectURL;let blob;URL.createObjectURL=b=>{blob=b;return original.call(URL,b)};try{document.getElementById("bi-export-trips").click();return blob?await blob.text():null}finally{URL.createObjectURL=original}})()');
        need(typeof tripCsv==="string"&&tripCsv.trim().split(/\r?\n/).length===2&&tripCsv.includes('"Two-stop"')&&tripCsv.includes('"2182.40"'),"MULTI_BI_TRIP_CSV");
        await choose("bi-facility",route.facility);
        await waitExpr(text("bi-closed","1 / 1"),"MULTI_BI_ORIGIN_FILTER");
        // Review actions are read-only; exercise both enabled paths on the existing closed journey fixture.
        const reviewSnapshot=()=>evaluate('fetch("/api/analytics/W1",{cache:"no-store"}).then(r=>r.json()).then(d=>JSON.stringify({tick:d.tick,orders:d.orders,trips:d.trips,multiRoutes:d.multiRoutes,recovery:d.recovery,costVersions:d.costVersions,stock:d.stock}))');
        const reviewBefore=await reviewSnapshot();
        const reviewCohort=await evaluate('JSON.stringify(["bi-facility","bi-lot","bi-scope-count","bi-demand","bi-delivered","bi-closed","bi-cost-km"].map(id=>{const e=document.getElementById(id);return e.tagName==="SELECT"?e.value:e.textContent}))');
        need(await evaluate('!document.getElementById("bi-cost-review").disabled&&!document.getElementById("bi-recovery-review").disabled'),"PINNACLE_POSITIVE_REVIEW_READY");
        await evaluate('document.getElementById("bi-cost-confirm").checked=true');
        await click("bi-cost-review");
        need(await evaluate('!document.getElementById("bi-pane-cost").hidden&&document.getElementById("bi-pane-service").hidden&&document.getElementById("bi-pane-recovery").hidden&&document.getElementById("bi-view-cost").getAttribute("aria-pressed")==="true"&&document.getElementById("bi-trip-detail").open&&document.activeElement===document.querySelector("#bi-trip-detail summary")&&!document.getElementById("bi-cost-confirm").checked&&document.querySelectorAll("#bi-trips tr").length===1&&document.querySelector("#bi-trips tr").cells[0].textContent==='+JSON.stringify(route.id)),"PINNACLE_COST_REVIEW_EXACT");
        await evaluate('document.getElementById("bi-cost-confirm").checked=true');
        await click("bi-paired-review");
        need(await evaluate('document.getElementById("bi-paired-detail").open&&document.activeElement===document.querySelector("#bi-paired-detail summary")&&!document.getElementById("bi-cost-confirm").checked&&document.querySelectorAll("#bi-paired-rows tr").length===1&&document.querySelector("#bi-paired-rows tr").cells[0].textContent==='+JSON.stringify(route.id)),"MX05_PAIRED_EXACT_DRILL");
        const pairCsv=await evaluate('(async()=>{const original=URL.createObjectURL;let blob;URL.createObjectURL=b=>{blob=b;return original.call(URL,b)};try{document.getElementById("bi-paired-export").click();return blob?await blob.text():null}finally{URL.createObjectURL=original}})()');
        need(typeof pairCsv==="string"&&pairCsv.trim().split(/\r?\n/).length===2&&pairCsv.includes('"'+route.id+'","Two-stop","'+route.facility+'","'+route.lot+'","2182.40","2182.40","310.000"')&&pairCsv.includes('"Scenario fuel estimates; not actual expense"'),"MX05_PAIRED_EXPORT");
        await evaluate('document.getElementById("bi-paired-detail").open=false;document.getElementById("bi-paired-fuel").parentElement.scrollIntoView({block:"start"})');
        await command("Emulation.setDeviceMetricsOverride",{width:1366,height:768,deviceScaleFactor:1,mobile:false});await visualEvidence("mx05-cost-1366x768");
        await command("Emulation.setDeviceMetricsOverride",{width:760,height:768,deviceScaleFactor:1,mobile:false});await evaluate('document.getElementById("bi-paired-fuel").parentElement.scrollIntoView({block:"start"})');await visualEvidence("mx05-cost-760x768");
        await command("Emulation.setDeviceMetricsOverride",{width:1366,height:768,deviceScaleFactor:1,mobile:false});
        await click("bi-recovery-review");
        need(await evaluate('!document.getElementById("bi-pane-recovery").hidden&&document.getElementById("bi-pane-cost").hidden&&document.getElementById("bi-pane-service").hidden&&document.getElementById("bi-view-recovery").getAttribute("aria-pressed")==="true"&&document.getElementById("bi-recovery-detail").open&&document.activeElement===document.querySelector("#bi-recovery-detail summary")&&[...document.querySelectorAll("#bi-recovery-rows tr")].length===2&&[...document.querySelectorAll("#bi-recovery-rows tr")].every(r=>r.cells[0].textContent==='+JSON.stringify(route.id)+')'),"PINNACLE_RECOVERY_REVIEW_EXACT");
        need(await evaluate('JSON.stringify(["bi-facility","bi-lot","bi-scope-count","bi-demand","bi-delivered","bi-closed","bi-cost-km"].map(id=>{const e=document.getElementById(id);return e.tagName==="SELECT"?e.value:e.textContent}))')===reviewCohort,"PINNACLE_REVIEW_COHORT_UNCHANGED");
        need(await reviewSnapshot()===reviewBefore,"PINNACLE_REVIEW_NO_MUTATION");
        await evaluate('document.getElementById("bi-recovery-detail").open=false;document.getElementById("bi-recovery-outcome").parentElement.scrollIntoView({block:"start"})');await visualEvidence("mx05-recovery-1366x768");
        await evaluate('document.getElementById("bi-custody-outcome").parentElement.scrollIntoView({block:"start"})');await visualEvidence("mx05-custody-1366x768");
        await checkIntelligenceOracle("MX05_MULTI_ORACLE",1);
        console.log("MX05_PAIRED_WORKFLOW_PASS");
        await click("bi-view-service");
        console.log("P5_BROWSER_MULTI_PASS M07_UNIFIED_JOURNEY_BI");
        stage="M08_UNIFIED_COST_HISTORY";
        await choose("bi-cost-plan",route.id);
        await click("bi-view-cost");await evaluate('document.getElementById("bi-cost-details").open=true');
        await waitExpr(idle+' && !document.getElementById("bi-cost-save").disabled',"MULTI_COST_READY");
        await evaluate('document.getElementById("bi-duty").value="60";document.getElementById("bi-hourly").value="120";document.getElementById("bi-toll").value="50";document.getElementById("bi-reserve").value="1";document.getElementById("bi-recovery-cost").value="";document.getElementById("bi-cost-confirm").checked=true');
        await click("bi-cost-save");
        await waitExpr(idle+' && document.getElementById("bi-cost-status").textContent.includes("recorded") && document.querySelector("#bi-cost-versions tr").cells[10].textContent==="Unknown"',"MULTI_COST_UNKNOWN");
        const second={id:await evaluate("crypto.randomUUID()"),plan:route.id,expectedVersion:1,dutyMinutes:60,hourlyCents:12000,tollCents:5000,reserveCentsPerKm:100,recoveryCents:0,confirmed:true};
        const postCost=body=>evaluate('(async()=>{const t=await fetch("/csrf",{cache:"no-store"}).then(r=>r.json());const r=await fetch("/api/analytics/W1/cost",{method:"POST",headers:{"Content-Type":"application/json","X-Lap-CSRF":t.token},body:'+JSON.stringify(JSON.stringify(body))+'});return {status:r.status,outcome:(await r.json()).outcome}})()');
        let result=await postCost(second);need(result.status===200&&result.outcome==="committed","MULTI_COST_VERSION2");
        result=await postCost(second);need(result.status===200&&result.outcome==="already_committed","MULTI_COST_REPLAY");
        result=await postCost({...second,recoveryCents:1});need(result.status===409&&result.outcome==="operation_conflict","MULTI_COST_CONFLICT");
        result=await postCost({...second,id:await evaluate("crypto.randomUUID()")});need(result.status===409&&result.outcome==="cost_version_changed","MULTI_COST_STALE");
        await click("bi-refresh");
        await waitExpr(idle+' && document.querySelectorAll("#bi-cost-versions tr").length===2 && document.querySelectorAll("#bi-cost-versions tr")[1].cells[10].textContent==="2662.40"',"MULTI_COST_TOTAL");
        need(await evaluate('(()=>{const rows=[...document.querySelectorAll("#bi-cost-versions tr")];return rows[0].cells[10].textContent==="Unknown"&&rows[1].cells[9].textContent==="0.00"&&rows[1].cells[11].textContent==="Two-stop"&&rows[1].cells[12].textContent==="2182.40"&&document.getElementById("bi-model-summary").textContent.startsWith("1 / 1")})()'),"MULTI_COST_HISTORY");
        const costCsv=await evaluate('(async()=>{const original=URL.createObjectURL;let blob;URL.createObjectURL=b=>{blob=b;return original.call(URL,b)};try{document.getElementById("bi-export-costs").click();return blob?await blob.text():null}finally{URL.createObjectURL=original}})()');
        need(typeof costCsv==="string"&&costCsv.trim().split(/\r?\n/).length===3&&costCsv.includes('"2662.40"')&&costCsv.includes('"Unknown"')&&costCsv.includes('"Two-stop"'),"MULTI_COST_CSV");
        console.log("P5_BROWSER_MULTI_PASS M08_UNIFIED_COST_HISTORY");
        await click("logout");await waitExpr(visible("signin")+' && document.getElementById("multi-journeys").children.length===0 && document.getElementById("multi-route").options.length===0 && document.getElementById("multi-replacement").options.length===0 && document.getElementById("multi-act").disabled',"MULTI_LOGOUT_CLEAR");
        need(await evaluate('fetch("/api/simulation/W1").then(r=>r.status)')===401,"MULTI_LOGOUT_DENIED");
        need(external===0&&exceptions===0,"MULTI_NETWORK_OR_JS_EXCEPTION");
        console.log("P5_BROWSER_MULTI_PASS M03_CUSTODY_CLOSURE_LOGOUT");
    }else if(mode==="scale"){
        // Matched CI fixture only: sampled renderer JS heap and DOM, not Chrome process RAM.
        async function memoryProbe(label){
            const h=await command("Runtime.getHeapUsage"),d=await command("Memory.getDOMCounters");
            const values=[h.usedSize,h.totalSize,d.documents,d.nodes,d.jsEventListeners].map(Math.round);
            need(values.every(x=>Number.isSafeInteger(x)&&x>=0)&&values[0]<=values[1],"SCALE_MEMORY_COUNTERS");
            console.log("MX_MEMORY_RENDERER "+label+" "+values.join(" "));
        }
        stage="S01_BOARD_FILTER_PAGE";
        await navigate();await waitExpr(visible("signin"),"SCALE_ANONYMOUS");
        await memoryProbe("anonymous");
        await evaluate('document.getElementById("password").value='+JSON.stringify(password)+';document.getElementById("login").requestSubmit()');
        const idle='document.getElementById("protected").getAttribute("aria-busy")==="false"';
        await waitExpr(screenIs("intelligence")+' && '+idle,"SCALE_LOGIN");
        await memoryProbe("authenticated");
        const referenceEmpty=ids=>ids.every(id=>document.getElementById(id).children.length===0);
        const hiddenReference=ids=>evaluate("("+referenceEmpty.toString()+")("+JSON.stringify(ids)+")");
        const directoryTables=["facilities","employees","visual-portrait-rows"],fleetTables=["vehicles","visual-model-rows"],customerTables=["customer-rows"];
        const detailTables={"planning":["planning-orders","planning-shifts","planning-plans","planning-multi","planning-shipments"],"inventory":["inventory-balances","inventory-locations","inventory-consignments","inventory-movements","stock-context-orders","stock-context-consignments","stock-context-movements"],"analytics":["bi-orders","bi-trips","bi-stock","bi-fleet","bi-cost-versions","bi-recovery-rows","bi-paired-rows"]};
        const detailIds=Object.values(detailTables).flat();
        need(await hiddenReference([...directoryTables,...fleetTables,...customerTables]),"MX_MEMORY_LAZY_LOGIN");
        need(await hiddenReference(detailIds),"MX_MEMORY_DETAIL_LOGIN");
        await screen("directory");
        need(await evaluate('(()=>{const rows=[...document.querySelectorAll("#employees tr")];return rows.length===450&&new Set(rows.map(r=>r.cells[1].textContent)).size===450&&rows.every(r=>!r.cells[1].textContent.includes("Fictional"))})()'),"SCALE_IDENTITY_EMPLOYEES");
        await memoryProbe("directory");
        await screen("fleet");
        need(await evaluate('(()=>{const rows=[...document.querySelectorAll("#vehicles tr")];return rows.length===151&&new Set(rows.map(r=>r.cells[1].textContent)).size===151&&rows.every(r=>!r.cells[1].textContent.includes("Fictional"))})()'),"SCALE_IDENTITY_FLEET");
        await memoryProbe("fleet");
        need(await hiddenReference([...directoryTables,...customerTables]),"MX_MEMORY_LAZY_DIRECTORY_EXIT");
        await evaluate('document.getElementById("fleet-category").value="Trailer";document.getElementById("fleet-category").dispatchEvent(new Event("change"))');
        need(await evaluate('document.querySelectorAll("#vehicles tr").length===1&&document.querySelector("#vehicles tr").cells[2].textContent==="Trailer"&&document.querySelector("#vehicles tr").cells[6].querySelector(".record-status").textContent==="Unavailable"'),"SCALE_FLEET_FACET");
        await click("fleet-reset-filters");
        need(await evaluate('document.querySelectorAll("#vehicles tr").length===151&&document.activeElement.id==="fleet-filter"&&getComputedStyle(document.querySelector("#vehicles").closest("table").querySelector("th")).position==="sticky"'),"SCALE_FLEET_RESET_STICKY");
        need(await evaluate('document.getElementById("visual-model-summary").textContent.startsWith("150 / 151 records linked to 6 reusable model labels")&&document.querySelectorAll("#visual-model-rows tr").length===16&&[...document.querySelectorAll("#visual-model-rows tr")].reduce((n,r)=>n+Number(r.cells[3].textContent),0)===150'),"SCALE_D181_MODEL_CATALOGUE");
        await evaluate('document.getElementById("fleet-model").value="VAN-01";document.getElementById("fleet-model").dispatchEvent(new Event("change"))');
        need(await evaluate('document.querySelectorAll("#vehicles tr").length===1&&document.querySelector("#vehicles tr").cells[0].textContent==="VEH-03"'),"SCALE_D181_MODEL_FILTER");
        await click("fleet-reset-filters");
        await screen("directory");
        await evaluate('document.getElementById("directory-role").value="Driver";document.getElementById("directory-role").dispatchEvent(new Event("change"))');
        need(await evaluate('document.querySelectorAll("#employees tr").length===149&&[...document.querySelectorAll("#employees tr")].every(r=>r.cells[2].textContent==="Driver"&&r.cells[1].dataset.initials.length===2)&&document.querySelectorAll("#facilities tr").length===11'),"SCALE_ROSTER_ROLE");
        await click("directory-reset-filters");
        need(await evaluate('document.querySelectorAll("#employees tr").length===450&&document.activeElement.id==="directory-filter"'),"SCALE_ROSTER_RESET");
        need(await evaluate('document.getElementById("visual-portrait-summary").textContent.startsWith("55 / 80 portrait slots have matching staff candidates; 25 unassigned")&&[...document.querySelectorAll("#visual-portrait-rows tr")].reduce((n,r)=>n+Number(r.cells[1].textContent),0)===80'),"SCALE_D181_PORTRAIT_CATALOGUE");
        await evaluate('document.getElementById("directory-portrait").value="true";document.getElementById("directory-portrait").dispatchEvent(new Event("change"))');
        need(await evaluate('document.querySelectorAll("#employees tr").length===55&&document.querySelectorAll("#facilities tr").length===11'),"SCALE_D181_PORTRAIT_FILTER");
        await screen("fleet");
        need(await hiddenReference([...directoryTables,...customerTables]),"MX_MEMORY_LAZY_FILTER_EXIT");
        await screen("directory");
        need(await evaluate('document.getElementById("directory-portrait").value==="true"&&document.querySelectorAll("#employees tr").length===55'),"MX_MEMORY_LAZY_FILTER_RESTORE");
        await click("directory-reset-filters");
        await screen("simulation");
        need(await hiddenReference([...directoryTables,...fleetTables,...customerTables]),"MX_MEMORY_LAZY_SIMULATION");
        need(await hiddenReference(detailIds),"MX_MEMORY_DETAIL_SIMULATION");
        const rows='document.querySelectorAll("#sim-journeys tr").length===25 && document.querySelectorAll("#sim-telemetry tr").length===25';
        await waitExpr(text("sim-open","100")+' && '+text("sim-board-status","1-25 of 100 matching journeys · 100 total")+' && '+rows,"SCALE_INITIAL_BOARD");
        const mapCount=n=>'[...document.querySelectorAll("#sim-map [data-member-count]")].reduce((s,e)=>s+Number(e.dataset.memberCount),0)==='+n;
        need(await evaluate(mapCount(25)+' && document.getElementById("sim-map-select").options.length===25 && document.getElementById("sim-map").dataset.virtualTick==="0"'),"SCALE_MAP_INITIAL");
        await click("sim-geo-open");
        const journeyKeys=async()=>await evaluate('[...document.getElementById("sim-map-select").options].map(o=>o.value).sort()');
        const geoMatches=keys=>'document.getElementById("sim-geo-map").dataset.renderedRevision===document.getElementById("sim-geo-map").dataset.requestedRevision && document.getElementById("sim-geo-map").dataset.renderedKeys==='+JSON.stringify(JSON.stringify(keys));
        await waitExpr(geoMatches(await journeyKeys())+' && document.getElementById("sim-geo-map").dataset.points==="25" && document.getElementById("sim-geo-online").disabled',"SCALE_GEO_INITIAL");
        await click("sim-next-page");await waitExpr(text("sim-board-status","26-50 of 100 matching journeys · 100 total")+' && '+rows,"SCALE_SECOND_PAGE");
        await waitExpr(geoMatches(await journeyKeys()),"SCALE_GEO_PAGE");
        const change=async(id,value,event="change")=>evaluate('(()=>{const e=document.getElementById('+JSON.stringify(id)+');e.value='+JSON.stringify(value)+';e.dispatchEvent(new Event('+JSON.stringify(event)+'));return e.value})()');
        await change("sim-filter","SCL-TRK-099","input");
        await waitExpr(text("sim-board-status","1-1 of 1 matching journeys · 100 total")+' && document.querySelectorAll("#sim-journeys tr").length===1 && document.getElementById("sim-journeys").textContent.includes("SCL-TRK-099") && document.querySelectorAll("#sim-telemetry tr").length===1',"SCALE_FILTER");
        need(await evaluate(mapCount(1)+' && document.getElementById("sim-map-detail").textContent.includes("SCL-TRK-099")'),"SCALE_MAP_FILTER");
        await waitExpr(geoMatches(await journeyKeys())+' && document.getElementById("sim-geo-map").dataset.points==="1"',"SCALE_GEO_FILTER");
        await change("sim-stage","Closed");
        await waitExpr(text("sim-board-status","0 of 0 matching journeys · 100 total")+' && document.querySelector("#sim-journeys td").colSpan===11 && document.querySelector("#sim-telemetry td").colSpan===6',"SCALE_EMPTY");
        need(await evaluate(mapCount(0)+' && document.getElementById("sim-map-select").disabled'),"SCALE_MAP_EMPTY");
        await waitExpr(geoMatches([])+' && document.getElementById("sim-geo-map").dataset.points==="0"',"SCALE_GEO_EMPTY");
        await change("sim-stage","");await change("sim-filter","","input");await click("sim-next-page");
        const mapPlan=await evaluate('document.getElementById("sim-map-select").options[24].value');
        await change("sim-map-select",mapPlan);await click("sim-map-inspect");
        need(await evaluate('document.getElementById("sim-journey").value==='+JSON.stringify(mapPlan)+' && document.activeElement.id==="sim-journey"'),"SCALE_MAP_INSPECT");
        await command("Emulation.setDeviceMetricsOverride",{width:760,height:768,deviceScaleFactor:1,mobile:false});
        need(await evaluate('document.documentElement.scrollWidth<=innerWidth+2'),"SCALE_REFLOW");
        await command("Emulation.setDeviceMetricsOverride",{width:1366,height:768,deviceScaleFactor:1,mobile:false});
        await click("sim-geo-reset");
        const selectedGeoKeys=await journeyKeys();
        await waitExpr(geoMatches(selectedGeoKeys),"SCALE_GEO_REFLOW_RESTORE");
        console.log("P5_BROWSER_SCALE_PASS S01_BOARD_FILTER_PAGE");
        await memoryProbe("map");
        stage="S02_PACING_SELECTION_PARITY";
        const plan=await evaluate('document.getElementById("sim-journey").options[99].value');
        await change("sim-journey",plan);await change("sim-kind","breakdown");
        await evaluate('document.getElementById("sim-reason").value="Fictional draft only";document.getElementById("sim-confirm").checked=true');
        const page=text("sim-board-status","26-50 of 100 matching journeys · 100 total");
        async function checkGeo(tick){
            const expected=await evaluate('(async()=>{const s=await fetch("/api/simulation/W1").then(r=>r.json()),g=await fetch("/api/geography/W1").then(r=>r.json()),j=s.journeys.find(j=>j.plan==='+JSON.stringify(mapPlan)+'),a=g.nodes.find(n=>n.kind==="Facility"&&n.id===j.originFacility),b=g.nodes.find(n=>n.kind==="Customer"&&n.id===j.customer),f=j.telemetry.movingMinutes/j.legMinutes;return {key:j.plan,tick:s.tick,movingMinutes:j.telemetry.movingMinutes,vehicle:j.vehicle,assignment:j.assignmentVersion,paused:false,lon:a.longitude+(b.longitude-a.longitude)*f,lat:a.latitude+(b.latitude-a.latitude)*f}})()');
            need(expected.tick===tick,"SCALE_GEO_ORACLE_TICK");
            await waitExpr(geoMatches(selectedGeoKeys)+' && (()=>{const r=JSON.parse(document.getElementById("sim-geo-map").dataset.renderedJourney||"null"),e='+JSON.stringify(expected)+';return !!r && ["key","tick","movingMinutes","vehicle","assignment","paused"].every(k=>r[k]===e[k]) && Math.abs(r.lon-e.lon)<1e-9 && Math.abs(r.lat-e.lat)<1e-9 && Math.abs(r.geometry[0]-e.lon)<0.03 && Math.abs(r.geometry[1]-e.lat)<0.03})()',"SCALE_GEO_COMMITTED_POSITION");
        }
        await checkGeo(0);
        await evaluate('window.__stableJourneyOptions=["sim-journey","sim-map-select","sim-kind"].map(id=>[id,...document.getElementById(id).options])');
        need(await evaluate('!document.getElementById("journey-history-details").open'),"MX_MEMORY_REPLAY_CLOSED");
        await evaluate('window.__replayFetch=window.fetch;window.__replayOmitted=0;window.fetch=(path,options)=>{if(path==="/api/simulation/W1?includeReplay=false")window.__replayOmitted++;return window.__replayFetch(path,options)}');
        const mapWrites=()=>evaluate('(()=>{const d=document.getElementById("sim-geo-map").dataset;return {points:Number(d.pointWrites),lines:Number(d.lineWrites)}})()');
        let priorMapWrites=await mapWrites();
        need(Number.isSafeInteger(priorMapWrites.points)&&priorMapWrites.points>0&&Number.isSafeInteger(priorMapWrites.lines)&&priorMapWrites.lines>0,"MX_MEMORY_MAP_WRITE_COUNTERS");
        for(const [speed,steps,timeout] of [[1,1,76000],[10,2,19000],[60,5,13000]]){
            const initial=Number(await evaluate('document.getElementById("sim-tick").textContent'));
            await change("sim-speed",String(speed));await click("sim-run");const started=Date.now();
            await until(async()=>Number(await evaluate('document.getElementById("sim-tick").textContent'))>=initial+steps&&await evaluate(idle),"SCALE_PACE_"+speed,timeout);
            await click("sim-pause");const elapsed=Date.now()-started;
            need(elapsed>=Math.floor(60000*steps/speed)-1500,"SCALE_PACE_EARLY");
            const tick=Number(await evaluate('document.getElementById("sim-tick").textContent'));
            await sleep(1200);need(await evaluate(text("sim-tick",String(tick))),"SCALE_PAUSE");
            need(await evaluate(page+' && '+rows+' && document.getElementById("sim-journey").value==='+JSON.stringify(plan)+' && document.getElementById("sim-kind").value==="breakdown" && document.getElementById("sim-reason").value==="Fictional draft only" && document.getElementById("sim-confirm").checked'),"SCALE_SELECTION");
            need(await evaluate('fetch("/api/simulation/W1",{cache:"no-store"}).then(r=>r.json()).then(d=>d.tick==='+tick+' && d.journeys.length===100 && d.journeys.every(j=>j.stage==="Outbound" && j.telemetry.movingMinutes===d.tick && j.telemetry.distanceMetres===d.tick*500 && j.telemetry.fuelMillilitres===d.tick*160))'),"SCALE_MOVEMENT");
            need(await evaluate(mapCount(25)+' && document.getElementById("sim-map-select").value==='+JSON.stringify(mapPlan)+' && document.getElementById("sim-map").dataset.virtualTick==='+JSON.stringify(String(tick))+' && document.querySelector("#sim-map [data-plan]").dataset.plan==='+JSON.stringify(mapPlan)+' && Math.abs(Number(document.querySelector("#sim-map [data-progress]").dataset.progress)-'+(tick/160)+')<1e-9'),"SCALE_MAP_PROGRESS");
            await checkGeo(tick);
            need(await evaluate('window.__stableJourneyOptions.every(([id,...prior])=>{const current=[...document.getElementById(id).options];return prior.length>0&&current.length===prior.length&&current.every((o,i)=>o===prior[i])})'),"MX_MEMORY_STABLE_JOURNEY_OPTIONS");
            need(await evaluate('document.getElementById("sim-events").children.length===0&&document.getElementById("sim-replay-status").textContent.includes("deferred")&&document.getElementById("sim-older").disabled'),"MX_MEMORY_REPLAY_DEFERRED");
            const writes=await mapWrites();
            need(writes.points>priorMapWrites.points&&writes.lines===priorMapWrites.lines,"MX_MEMORY_MAP_STABLE_LINE");
            priorMapWrites=writes;
        await memoryProbe(`pace-${speed}`);
            console.log("P5_BROWSER_SCALE_METRIC speed="+speed+" requested_steps="+steps+" committed_delta="+(tick-initial)+" observed_elapsed_ms="+elapsed);
        }
        need(await evaluate("window.__replayOmitted>=3"),"MX_MEMORY_REPLAY_OMITTED_REQUESTS");
        await evaluate("window.fetch=window.__replayFetch;delete window.__replayFetch;delete window.__replayOmitted");
        await evaluate("delete window.__stableJourneyOptions");
        console.log("MX_MEMORY_STABLE_JOURNEY_OPTIONS_PASS");
        console.log("MX_MEMORY_MAP_STABLE_LINE_PASS");
        console.log("P5_BROWSER_SCALE_PASS S02_PACING_SELECTION_PARITY");
        console.log("P5_BROWSER_SCALE_PASS S04_LINKED_SIMULATION_SCHEMATIC");
        console.log("P5_BROWSER_SCALE_PASS S05_GEOGRAPHIC_JOURNEY_OVERLAY");
        stage="S03_DRAFT_AND_LOGOUT_CLEAR";
        const another=await evaluate('document.getElementById("sim-journey").options[0].value');
        await change("sim-journey",another);
        need(await evaluate('!document.getElementById("sim-confirm").checked && document.getElementById("sim-reason").value==="" && document.getElementById("sim-cases").value==="0"'),"SCALE_DRAFT_CLEAR");
        await change("sim-filter","SCL-TRK","input");
        await screen("analytics");await click("bi-refresh");await waitExpr(idle+' && document.getElementById("bi-demand").textContent!=="—"',"MX05_SCALE_READY");
        const scaleAll=await checkIntelligenceOracle("MX05_SCALE_ALL",100);
        need(scaleAll.paired===0,"MX05_SCALE_INCOMPLETE_JOURNEYS");
        const scaleFacility=await evaluate('fetch("/api/analytics/W1").then(r=>r.json()).then(d=>d.trips[0].facility)');
        await change("bi-facility",scaleFacility);await checkIntelligenceOracle("MX05_SCALE_FACILITY",1);
        await click("bi-reset");await checkIntelligenceOracle("MX05_SCALE_RESET",100);
        await memoryProbe("analytics");
        need(await hiddenReference([...detailTables.planning,...detailTables.inventory]),"MX_MEMORY_DETAIL_ANALYTICS_SCOPE");
        const detailFacts=()=>evaluate('Promise.all(["/api/planning/W1","/api/inventory/W1","/api/analytics/W1"].map(p=>fetch(p,{cache:"no-store"}).then(r=>r.json()))).then(([p,i,a])=>JSON.stringify({p:p.orders.map(x=>x.id),plans:p.plans.map(x=>x.id),movements:i.movements.map(x=>x.sequence),orders:a.orders.map(x=>x.id),trips:a.trips.map(x=>x.id),tick:a.tick}))');
        const beforeDetails=await detailFacts();
        await screen("planning");
        need(await hiddenReference([...detailTables.analytics,...detailTables.inventory]),"MX_MEMORY_DETAIL_PLANNING_SCOPE");
        need(await evaluate('fetch("/api/planning/W1").then(r=>r.json()).then(d=>{const count=(id,n)=>document.getElementById(id).rows.length===Math.max(1,n);return count("planning-orders",d.orders.length)&&count("planning-plans",d.plans.length)&&count("planning-shifts",d.shifts.length)&&count("planning-shipments",d.shipments.length)&&count("planning-multi",(d.multiRoutes||[]).length)})'),"MX_MEMORY_DETAIL_PLANNING_PARITY");
        await screen("inventory");
        need(await hiddenReference([...detailTables.analytics,...detailTables.planning]),"MX_MEMORY_DETAIL_INVENTORY_SCOPE");
        await waitExpr(idle+' && document.getElementById("inventory-history-status").textContent.includes("records · sequences")',"MX_MEMORY_LEDGER_UI_READY");
        const expectedLedger=await evaluate('fetch("/api/inventory/W1").then(r=>r.json()).then(d=>d.movements.map(x=>String(x.sequence)))');
        const shownLedger=()=>evaluate('[...document.getElementById("inventory-movements").rows].filter(r=>r.cells.length===8).map(r=>r.cells[0].textContent)');
        need(JSON.stringify(await shownLedger())===JSON.stringify(expectedLedger.slice(0,100)),"MX_MEMORY_DETAIL_HISTORY_PARITY");
        let restoredLedger=await shownLedger();
        while(await evaluate('!document.getElementById("inventory-history-older").disabled')){
            await click("inventory-history-older");await waitExpr(idle,"MX_MEMORY_LEDGER_UI_OLDER");
            const rows=await shownLedger();need(rows.length>0&&rows.length<=100,"MX_MEMORY_LEDGER_UI_PAGE");
            restoredLedger.push(...rows);need(restoredLedger.length<=expectedLedger.length,"MX_MEMORY_LEDGER_UI_BOUND");
        }
        need(JSON.stringify(restoredLedger)===JSON.stringify(expectedLedger),"MX_MEMORY_LEDGER_UI_ALL");
        await click("inventory-history-latest");await waitExpr(idle,"MX_MEMORY_LEDGER_UI_LATEST");
        need(JSON.stringify(await shownLedger())===JSON.stringify(expectedLedger.slice(0,100)),"MX_MEMORY_LEDGER_UI_RESET");
        console.log("MX_MEMORY_BOUNDED_LEDGER_UI_PASS");
        const boundedLedger=await evaluate('(async()=>{const get=async path=>{const r=await fetch(path,{cache:"no-store"});if(!r.ok)throw Error("ledger "+r.status);return r.json()};const [full,s]=await Promise.all([get("/api/inventory/W1"),get("/api/inventory/W1/summary")]);const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);const base="/api/inventory/W1/movements?watermark="+s.watermark;const read=async suffix=>{let result=[],before=null,pages=0;do{const p=await get(base+suffix+(before===null?"":"&before="+before));if(p.watermark!==s.watermark||p.movements.length>100||p.nextBefore!==null&&p.nextBefore!==p.movements.at(-1)?.sequence||before!==null&&p.movements.some(m=>m.sequence>=before)||++pages>100)throw Error("ledger cursor");result.push(...p.movements);before=p.nextBefore}while(before!==null);return {result,pages}};const all=await read("");const lot=full.lots[0].id,facility=full.locations.find(x=>!x.transit&&!x.delivered).facilityId;const match=id=>full.locations.some(l=>l.id===id&&!l.transit&&!l.delivered&&l.facilityId===facility);const scoped=await read("&lot="+encodeURIComponent(lot)+"&facility="+encodeURIComponent(facility));const inbound=full.lots.map(l=>({lot:l.id,cases:full.movements.filter(m=>m.lot===l.id&&m.source===null).reduce((n,m)=>n+m.cases,0)}));return {core:["locations","lots","balances","consignments"].every(k=>eq(full[k],s[k])),aggregate:s.movementCount===full.movements.length&&s.watermark===(full.movements[0]?.sequence??0)&&eq(s.inbound,inbound)&&!("movements" in s),all: eq(all.result,full.movements),pages:all.pages,scoped:eq(scoped.result,full.movements.filter(m=>m.lot===lot&&(match(m.source)||match(m.destination)))),stale:(await fetch("/api/inventory/W1/movements?watermark="+(s.watermark+1))).status,invalid:(await fetch(base+"&before=0")).status}})()');
        need(boundedLedger.core&&boundedLedger.aggregate&&boundedLedger.all&&boundedLedger.pages>=2&&boundedLedger.scoped&&boundedLedger.stale===409&&boundedLedger.invalid===400,"MX_MEMORY_BOUNDED_LEDGER_PARITY");
        console.log("MX_MEMORY_BOUNDED_LEDGER_API_PASS");
        // Fault injection in isolated browser only; no operational writes or provider traffic.
        await evaluate('window.__ledgerFetch=window.fetch;window.__ledgerFault=503;window.fetch=(path,options)=>String(path).startsWith("/api/inventory/W1/movements?")&&window.__ledgerFault?Promise.resolve(new Response(JSON.stringify({outcome:"synthetic_fault"}),{status:window.__ledgerFault,headers:{"content-type":"application/json"}})):window.__ledgerFetch(path,options)');
        try{
            await click("inventory-history-latest");await waitExpr(idle,"MX_LEDGER_TRANSIENT_IDLE");
            need(await evaluate('document.getElementById("inventory-history-status").textContent.includes("History unavailable")&&document.getElementById("inventory-movements").rows.length===0&&document.getElementById("inventory-history-older").disabled&&!document.getElementById("inventory-history-latest").disabled&&document.getElementById("inventory-total").textContent!=="—"'),"MX_LEDGER_TRANSIENT_FAIL_CLOSED");
            await evaluate("window.__ledgerFault=0");
            await click("inventory-history-latest");await waitExpr(idle,"MX_LEDGER_TRANSIENT_RETRY");
            need(JSON.stringify(await shownLedger())===JSON.stringify(expectedLedger.slice(0,100)),"MX_LEDGER_TRANSIENT_RECOVERY");
            await evaluate("window.__ledgerFault=409");
            await click("inventory-history-latest");await waitExpr(idle,"MX_LEDGER_STALE_IDLE");
            need(await evaluate('document.getElementById("inventory-status").textContent.includes("Inventory ledger changed")&&["inventory-total","inventory-lots","inventory-active","inventory-transit","inventory-delivered"].every(id=>document.getElementById(id).textContent==="—")&&["inventory-balances","inventory-movements","inventory-consignments","stock-context-movements"].every(id=>document.getElementById(id).rows.length===0)&&["transfer-submit","receipt-submit","dispatch-submit","settle-submit","inventory-history-older","inventory-history-latest"].every(id=>document.getElementById(id).disabled)&&!document.getElementById("inventory-refresh").disabled'),"MX_LEDGER_STALE_CLEAR");
            await evaluate("window.__ledgerFault=0");
            await click("inventory-refresh");await waitExpr(idle+' && document.getElementById("inventory-history-status").textContent.includes("records · sequences")',"MX_LEDGER_STALE_REFRESH");
            need(JSON.stringify(await shownLedger())===JSON.stringify(expectedLedger.slice(0,100)),"MX_LEDGER_STALE_RECOVERY");
        }finally{await evaluate("window.fetch=window.__ledgerFetch;delete window.__ledgerFetch;delete window.__ledgerFault");}
        need(await detailFacts()===beforeDetails,"MX_LEDGER_FAULT_NO_MUTATION");
        console.log("MX_LEDGER_FAULT_RECOVERY_PASS");
        await screen("analytics");await checkIntelligenceOracle("MX_MEMORY_DETAIL_RETURN",100);
        need(await detailFacts()===beforeDetails,"MX_MEMORY_DETAIL_NO_MUTATION");
        await screen("simulation");
        need(await hiddenReference(detailIds),"MX_MEMORY_DETAIL_RELEASE");
        const replayFacts=await evaluate('Promise.all(["/api/simulation/W1","/api/simulation/W1?includeReplay=false","/api/simulation/W1/replay"].map(p=>fetch(p,{cache:"no-store"}).then(r=>r.json()))).then(([full,light,page])=>{const {events,nextBefore,...live}=full,{events:empty,nextBefore:cursor,...lightLive}=light;return {same:JSON.stringify(live)===JSON.stringify(lightLive),omitted:empty.length===0&&cursor===null,parity:JSON.stringify(events)===JSON.stringify(page.events)&&nextBefore===page.nextBefore,ids:events.map(e=>String(e.sequence)),cursor:nextBefore,tick:full.tick}})');
        need(replayFacts.same&&replayFacts.omitted&&replayFacts.parity&&replayFacts.ids.length>0&&replayFacts.ids.length<=200,"MX_MEMORY_REPLAY_API_PARITY");
        await evaluate('document.getElementById("journey-history-details").open=true');
        await waitExpr(idle+' && document.getElementById("sim-replay-status").textContent.includes("read-only")',"MX_MEMORY_REPLAY_AUTO_LOAD");
        const replayIds=()=>evaluate('[...document.getElementById("sim-events").rows].filter(r=>r.cells.length===5).map(r=>r.cells[0].textContent)');
        need(JSON.stringify(await replayIds())===JSON.stringify(replayFacts.ids),"MX_MEMORY_REPLAY_RENDER_PARITY");
        if(replayFacts.cursor!==null){
            const older=await evaluate('fetch("/api/simulation/W1/replay?before='+replayFacts.cursor+'").then(r=>r.json()).then(d=>d.events.map(e=>String(e.sequence)))');
            await click("sim-older");await waitExpr(idle,"MX_MEMORY_REPLAY_OLDER_IDLE");
            need(JSON.stringify(await replayIds())===JSON.stringify(older)&&older.every(x=>Number(x)<replayFacts.cursor),"MX_MEMORY_REPLAY_OLDER_PARITY");
            await click("sim-latest");await waitExpr(idle,"MX_MEMORY_REPLAY_LATEST_IDLE");
            need(JSON.stringify(await replayIds())===JSON.stringify(replayFacts.ids),"MX_MEMORY_REPLAY_LATEST_PARITY");
        }
        need(await evaluate('fetch("/api/simulation/W1?includeReplay=false").then(r=>r.json()).then(d=>d.tick)')===replayFacts.tick,"MX_MEMORY_REPLAY_NO_MUTATION");
        console.log("MX_MEMORY_LAZY_REPLAY_PASS");
        console.log("MX_MEMORY_LAZY_DETAIL_PASS");
        console.log("MX05_SCALE_ORACLE_PASS");
        await click("logout");
        await waitExpr(visible("signin")+' && document.getElementById("sim-journeys").children.length===0 && document.getElementById("sim-telemetry").children.length===0 && document.getElementById("sim-journey").options.length===0 && document.getElementById("sim-filter").value==="" && document.getElementById("sim-filter").disabled && !document.getElementById("sim-confirm").checked',"SCALE_LOGOUT");
        need(await evaluate('document.getElementById("sim-map").children.length===0 && document.getElementById("sim-map-select").options.length===0 && document.getElementById("sim-map-inspect").disabled'),"SCALE_MAP_LOGOUT");
        need(await evaluate('document.getElementById("sim-geo-panel").hidden && !document.querySelector("#sim-geo-map canvas") && !document.getElementById("sim-geo-map").dataset.renderedJourney && !document.getElementById("sim-geo-map").dataset.renderedKeys'),"SCALE_GEO_LOGOUT");
        await memoryProbe("logout");
        need(await hiddenReference([...directoryTables,...fleetTables,...customerTables]),"MX_MEMORY_LAZY_LOGOUT");
        need(await hiddenReference(detailIds),"MX_MEMORY_DETAIL_LOGOUT");
        console.log("MX_MEMORY_LAZY_REFERENCE_PASS");
        need(await evaluate('fetch("/api/simulation/W1",{cache:"no-store"}).then(r=>r.status)')===401,"SCALE_DENIED");
        need(await evaluate('Promise.all(["/api/inventory/W1/summary","/api/inventory/W1/movements?watermark=0"].map(p=>fetch(p).then(r=>r.status))).then(a=>a.every(x=>x===401))'),"MX_MEMORY_BOUNDED_LEDGER_DENIED");
        need(await evaluate('Promise.all(["/api/simulation/W1?includeReplay=false","/api/simulation/W1/replay"].map(p=>fetch(p).then(r=>r.status))).then(a=>a.every(x=>x===401))'),"MX_MEMORY_REPLAY_DENIED");
        need(await evaluate('document.getElementById("sim-events").children.length===0&&document.getElementById("sim-latest").disabled&&document.getElementById("sim-older").disabled'),"MX_MEMORY_REPLAY_LOGOUT");
        need(external===0&&exceptions===0,"SCALE_NETWORK_OR_JS_EXCEPTION");
        console.log("P5_BROWSER_SCALE_PASS S03_DRAFT_AND_LOGOUT_CLEAR");
    }else if(mode==="operational"){
        stage="O01_NAVIGATION_REFLOW";
        await navigate();await waitExpr(visible("signin")+' && document.getElementById("protected").hidden',"OP_ANONYMOUS");
        await evaluate('document.getElementById("password").value='+JSON.stringify(password)+';document.getElementById("login").requestSubmit()');
        const idle='document.getElementById("protected").getAttribute("aria-busy")==="false"';
        await waitExpr(screenIs("intelligence")+' && '+text("ops-orders","16")+' && '+text("ops-cases","360")+' && '+idle,"OP_OVERVIEW");
        await waitExpr('document.querySelector("#geo-basemap canvas") && document.getElementById("geo-basemap").dataset.points==="20" && !document.getElementById("tower-planning").open && !document.getElementById("tower-network-details").open',"OP_TOWER_DEFAULT_MAP");
        need(await evaluate('document.getElementById("sim-pace-status").textContent.includes("committed tick") && !document.getElementById("sim-pace-status").textContent.includes("no authorised simulation")'),"OP_AUTHORISED_CLOCK_STATUS");
        need(await evaluate('fetch("/api/analytics/W1").then(r=>r.json()).then(d=>{const expected=[["paused",d.openIncidents],["overdue",d.orders.filter(x=>x.status!=="Cancelled"&&x.due&&x.delivered<x.requested).length],["fleet",d.fleet.filter(x=>x.active&&x.status!=="Available").length]].filter(x=>x[1]>0);const rows=[...document.querySelectorAll("#tower-exceptions-list .tower-exception-row")];return rows.length===expected.length&&expected.every(([key,n],i)=>rows[i].dataset.exception===key&&Number(rows[i].dataset.count)===n)})'),"OP_TOWER_EXCEPTION_PARITY");
        need(await evaluate('document.getElementById("sim-clock-tick").textContent===document.getElementById("sim-tick").textContent && document.getElementById("sim-clock-mode").textContent==="Paused" && document.querySelectorAll("#clock-controls").length===1'),"PINNACLE_CLOCK_PARITY");
        const towerLayouts=[];
        for(const width of [1366,1024]){
            await command("Emulation.setDeviceMetricsOverride",{width,height:600,deviceScaleFactor:1,mobile:false});
            await evaluate('window.scrollTo(0,0)');
            const layout=await evaluate('(()=>{const b=document.getElementById("geo-basemap").getBoundingClientRect();return {width:innerWidth,height:innerHeight,mapTop:Math.round(b.top),mapHeight:Math.round(b.height),visibleMap:Math.round(Math.max(0,Math.min(b.bottom,innerHeight)-Math.max(b.top,0))),overflow:document.documentElement.scrollWidth>innerWidth+2}})()');
            need(await evaluate('(()=>{const s=document.getElementById("geo-node").getBoundingClientRect();return s.top>=0&&s.bottom<=innerHeight&&document.getElementById("tower-journey").hidden})()'),"OP_LOCATION_SELECTOR_FIRST_VIEW_"+width);
            need(await evaluate('(()=>{const p=document.getElementById("tower-plan"),b=p.getBoundingClientRect(),e=document.getElementById("tower-exceptions").getBoundingClientRect();return p.classList.contains("primary")&&!p.disabled&&b.width>0&&b.top>=0&&b.bottom<=innerHeight&&b.bottom<=e.top})()'),"MX_DEMO_PLAN_FIRST_VIEW_"+width);
            console.log("D243_VISUAL_LAYOUT "+JSON.stringify(layout));
            need(await evaluate('(()=>{const c=document.getElementById("clock-controls").getBoundingClientRect(),m=document.getElementById("geo-basemap").getBoundingClientRect(),s=document.getElementById("tower-metrics").getBoundingClientRect();return c.top>=0&&c.bottom<=m.top&&c.bottom<=innerHeight&&s.top>=m.bottom})()'),"PINNACLE_MAP_CLOCK_HIERARCHY_"+width);
            towerLayouts.push(layout);
            await visualEvidence("tower-"+width+"x600");
        }
        for(const layout of towerLayouts)need(!layout.overflow&&layout.mapTop<=(layout.width===1366?271:286)&&layout.visibleMap>=(layout.width===1366?329:314),"OP_MAP_FIRST_VIEWPORT_"+layout.width);
        await command("Emulation.setDeviceMetricsOverride",{width:1366,height:768,deviceScaleFactor:1,mobile:false});
        const towerPlanFacts=()=>evaluate('Promise.all(["/api/planning/W1","/api/simulation/W1"].map(p=>fetch(p,{cache:"no-store"}).then(r=>r.json()))).then(d=>JSON.stringify(d))');
        const towerPlanBefore=await towerPlanFacts();
        await click("tower-plan");await waitExpr(screenIs("planning"),"MX_DEMO_PLAN_NAVIGATION");
        need(await evaluate('document.getElementById("tower-planning").parentElement.id==="planning-intelligence-slot"&&document.getElementById("tower-planning").open&&!document.getElementById("opt-confirm").checked'),"MX_DEMO_PLAN_NO_IMPLICIT_APPROVAL");
        need(await towerPlanFacts()===towerPlanBefore,"MX_DEMO_PLAN_READ_ONLY");
        await screen("intelligence");await evaluate('document.getElementById("tower-planning").open=false;window.scrollTo(0,0)');
        console.log("MX_DEMO_PLAN_FIRST_VIEW_PASS");
        const routes=["overview","simulation","inventory","planning","intelligence","directory","fleet","resources","customers","analytics","dispatch","recovery"];
        need(await evaluate('document.querySelectorAll("#workspace-nav a").length===12 && document.querySelectorAll("#workspace-nav .nav-group").length===5'),"OP_NAV_GROUPS");
        // Verify decorative icons never replace the semantic link text or add focus stops.
        need(await evaluate('(()=>{const links=[...document.querySelectorAll("#workspace-nav a")],summary=[...document.querySelectorAll("#workspace-nav summary")].find(e=>e.textContent.trim()==="Settings"),valid=e=>{const icons=e.querySelectorAll(":scope > svg.workspace-icon");return e.textContent.trim().length>0&&icons.length===1&&icons[0].getAttribute("aria-hidden")==="true"&&icons[0].getAttribute("focusable")==="false"&&!icons[0].hasAttribute("tabindex")&&icons[0].querySelector("path")?.getAttribute("d")?.length>0};return links.length===12&&links.every(valid)&&!!summary&&valid(summary)&&document.querySelectorAll("#workspace-nav .workspace-icon").length===13})()'),"MX_DEMO_NAV_ICON_CONTRACT");
        console.log("MX_DEMO_NAV_ICON_PASS");
        // Trusted pointer input through the existing CDP connection, not a human usability result.
        const startedResource=performance.now();
        const point=await evaluate('(()=>{const a=document.querySelector(\'#workspace-nav a[href="#resources"]\'),r=a.getBoundingClientRect(),x=r.left+r.width/2,y=r.top+r.height/2;return r.width>0&&r.height>0&&a.contains(document.elementFromPoint(x,y))?{x,y}:null})()');
        need(point!==null,"PINNACLE_RESOURCE_VISIBLE_TARGET");
        await command("Input.dispatchMouseEvent",{type:"mousePressed",...point,button:"left",clickCount:1});
        await command("Input.dispatchMouseEvent",{type:"mouseReleased",...point,button:"left",clickCount:1});
        await waitExpr(screenIs("resources"),"PINNACLE_TRUSTED_RESOURCE_ENTRY");
        console.log("E1_TRUSTED_INPUT "+JSON.stringify({task:"open_resources",variant:"slice_59",deliberatePointerActions:1,manualFields:0,elapsedMs:Math.round(performance.now()-startedResource),scope:"automated_current_variant_only"}));
        await evaluate('document.querySelector(\'#workspace-nav a[href="#analytics"]\').focus()');
        await command("Input.dispatchKeyEvent",{type:"rawKeyDown",key:"Enter",code:"Enter",windowsVirtualKeyCode:13,nativeVirtualKeyCode:13});
        await command("Input.dispatchKeyEvent",{type:"keyUp",key:"Enter",code:"Enter",windowsVirtualKeyCode:13,nativeVirtualKeyCode:13});
        await waitExpr(screenIs("analytics")+' && document.activeElement.id==="screen-title"',"OP_KEYBOARD");
        // Separate shell identity and contrast checks, using synthetic browser only.
        const mxShellIds=["workspace-nav","workspace-toolbar","clock-controls","tower-planning","committed-departure-queue"];
        const mxShell='(()=>{const ids='+JSON.stringify(mxShellIds)+';return Array.isArray(window.__mxShell)&&window.__mxShell.length===ids.length&&ids.every((id,i)=>document.querySelectorAll("#"+id).length===1&&document.getElementById(id)===window.__mxShell[i])&&document.getElementById("sim-clock-tick").textContent===document.getElementById("sim-tick").textContent})()';
        async function captureMxShell(){
            need(await evaluate('typeof window.__mxShell==="undefined"'),"MX01_SHELL_BASELINE_ALREADY_EXISTS");
            need(await evaluate('(()=>{const ids='+JSON.stringify(mxShellIds)+';if(!ids.every(id=>document.querySelectorAll("#"+id).length===1))return false;window.__mxShell=ids.map(id=>document.getElementById(id));return true})()',"MX01_SHELL_CAPTURE_EVALUATION"),"MX01_SHELL_CAPTURE_UNIQUE");
            need(await evaluate(mxShell,"MX01_SHELL_CAPTURE_PARITY_EVALUATION"),"MX01_SHELL_CAPTURE_PARITY");
        }
        await captureMxShell();
        const mxContrast=await evaluate('(()=>{const rgb=v=>v.match(/\\d+/g).slice(0,3).map(Number),lum=v=>rgb(v).map(x=>x/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4).reduce((s,x,i)=>s+x*[.2126,.7152,.0722][i],0),ratio=(a,b)=>(Math.max(lum(a),lum(b))+.05)/(Math.min(lum(a),lum(b))+.05),nav=document.querySelector(".sidebar"),active=document.querySelector("#workspace-nav a[aria-current=page]"),title=document.getElementById("screen-title"),body=getComputedStyle(document.body),pairs=[[getComputedStyle(nav).color,getComputedStyle(nav).backgroundColor],[getComputedStyle(active).color,getComputedStyle(active).backgroundColor],[getComputedStyle(title).color,body.backgroundColor],["rgb(255,255,255)", "rgb(17,102,92)"]];return Math.floor(Math.min(...pairs.map(([a,b])=>ratio(a,b)))*100)/100})()');
        need(Number.isFinite(mxContrast)&&mxContrast>=4.5,"MX01_CORE_CONTRAST");
        await command("Emulation.setEmulatedMedia",{features:[{name:"prefers-reduced-motion",value:"reduce"}]});
        need(await evaluate('(()=>{const e=document.getElementById("screen-title"),s=getComputedStyle(e);return matchMedia("(prefers-reduced-motion: reduce)").matches&&s.animationName==="none"&&s.transitionProperty==="none"&&s.scrollBehavior==="auto"})()'),"MX01_REDUCED_MOTION");
        await command("Emulation.setEmulatedMedia",{features:[]});
        need(await evaluate('(()=>{const e=document.getElementById("screen-title"),s=getComputedStyle(e);return document.activeElement===e&&s.outlineStyle==="solid"&&parseFloat(s.outlineWidth)>=2})()'),"MX01_KEYBOARD_FOCUS");

        for(const width of [1366,760]){
            await command("Emulation.setDeviceMetricsOverride",{width,height:768,deviceScaleFactor:1,mobile:false});
            for(const route of routes){
                await screen(route);
                need(await evaluate('document.documentElement.scrollWidth<=innerWidth+2 && document.querySelectorAll("#workspace-nav a[aria-current=page]").length===1'),"OP_REFLOW_"+route.toUpperCase());
                need(await evaluate('(()=>{const b=getComputedStyle(document.body),nav=getComputedStyle(document.querySelector(".sidebar")),active=getComputedStyle(document.querySelector("#workspace-nav a[aria-current=page]"));return b.getPropertyValue("--accent").trim()==="#11665c"&&nav.backgroundColor==="rgb(16, 31, 50)"&&active.backgroundColor==="rgb(37, 71, 98)"&&active.borderLeftColor==="rgb(100, 197, 189)"})()'),"PINNACLE_SHARED_DESIGN_"+route.toUpperCase());
                if(["recovery","dispatch"].includes(route))need(await evaluate('(()=>{const a=document.getElementById("workspace-toolbar"),b=document.getElementById("screen-title"),c=document.querySelector("#"+location.hash.slice(1)+" .section-head");return a.parentElement.id===location.hash.slice(1)+"-toolbar-slot"&&document.body.classList.contains("workbench-active")&&b.getBoundingClientRect().top>=0&&c.getBoundingClientRect().top<innerHeight-100})()'),"PINNACLE_SETTINGS_COMPACT_"+route.toUpperCase());
                need(await evaluate(mxShell),"MX01_SHARED_SHELL_"+route.toUpperCase());
                if(width===1366&&route==="recovery")await visualEvidence("settings-1366x768");
                if(width===760&&route==="recovery"){await evaluate('document.getElementById("screen-title").scrollIntoView({block:"start"})');await visualEvidence("settings-760x768");}
            }
        }
        // Audit equivalent reflow viewports separately from a real user-agent zoom test.
        // Log exact counts, not a blanket accessibility pass; narrower failures leave E2-04 open.
        const mxAudit={reflow320:0,zoomEquivalent683:0,checked:5};
        for(const [width,key] of [[320,"reflow320"],[683,"zoomEquivalent683"]]){
            await command("Emulation.setDeviceMetricsOverride",{width,height:768,deviceScaleFactor:1,mobile:false});
            for(const route of ["intelligence","planning","resources","analytics","recovery"]){
                await screen(route);
                if(await evaluate('document.documentElement.scrollWidth<=innerWidth+2'))mxAudit[key]++;
            }
        }
        console.log("MX01_ACCESSIBILITY "+JSON.stringify({coreContrast:mxContrast,keyboard:true,reducedMotion:true,...mxAudit}));
        console.log("MX01_SHARED_SHELL_PASS");
        await command("Emulation.setDeviceMetricsOverride",{width:1366,height:768,deviceScaleFactor:1,mobile:false});
        stage="MX07_KEYBOARD_WORKFLOW";
        // Scripted setup chooses each starting workspace; all measured actions
        // after heading focus are trusted CDP keyboard operations.
        async function keyPress(key){
            const vk=key==="Tab"?9:13;
            const event={key,code:key,windowsVirtualKeyCode:vk,nativeVirtualKeyCode:vk};
            // Native buttons activate on the Enter character event in Chromium.
            // rawKeyDown alone can activate links but omit the button click.
            await command("Input.dispatchKeyEvent",key==="Enter"?{...event,type:"keyDown",text:"\r",unmodifiedText:"\r"}:{...event,type:"rawKeyDown"});
            await command("Input.dispatchKeyEvent",{...event,type:"keyUp"});
        }
        const keyboardStart=performance.now();
        for(const route of ["intelligence","planning","resources","analytics","recovery"]){
            await screen(route);
            need(await evaluate('document.activeElement.id==="screen-title"'),"MX07_START_HEADING");
            await keyPress("Tab");
            need(await evaluate('document.activeElement.id==="workspace-nav-return"&&document.activeElement.getBoundingClientRect().left>=0'),"MX07_RETURN_VISIBLE_FOCUS");
            await keyPress("Enter");
            need(await evaluate('document.activeElement===document.querySelector("#workspace-nav a[aria-current=page]")&&location.hash==='+JSON.stringify("#"+route)),"MX07_RETURN_EXACT_NAV");
        }
        // Real sequential Tab traversal to two representative read-only actions.
        async function tabTo(id,max=80){
            for(let i=0;i<max;i++){if(await evaluate('document.activeElement.id==='+JSON.stringify(id)))return i;await keyPress("Tab");}
            need(false,"MX07_TAB_TARGET_"+id.toUpperCase());
        }
        await screen("resources");
        const resourceTabs=await tabTo("resource-export");
        need(await evaluate('!document.activeElement.disabled'),"MX07_RESOURCE_EXPORT_KEYBOARD");
        await screen("analytics");
        // Fixture setup only: prove that a genuine nonempty scope is cleared.
        need(await evaluate('(()=>{for(const id of ["bi-facility","bi-lot"]){const e=document.getElementById(id),option=[...e.options].find(o=>o.value!=="");if(!option)return false;e.value=option.value;e.dispatchEvent(new Event("change"));}return ["bi-facility","bi-lot"].every(id=>document.getElementById(id).value!=="")})()'),"MX07_ANALYTICS_RESET_FIXTURE");
        const analyticsTabs=await tabTo("bi-reset");
        need(await evaluate('document.activeElement.id==="bi-reset"&&!document.activeElement.disabled'),"MX07_ANALYTICS_RESET_TARGET");
        await evaluate('(()=>{window.__mx07ResetTrusted=false;document.getElementById("bi-reset").addEventListener("click",e=>{window.__mx07ResetTrusted=e.isTrusted},{once:true});})()');
        await keyPress("Enter");
        need(await evaluate('window.__mx07ResetTrusted===true'),"MX07_ANALYTICS_RESET_TRUSTED_CLICK");
        need(await evaluate('document.getElementById("bi-facility").value===""&&document.getElementById("bi-lot").value===""&&document.getElementById("bi-order-scope").value===""&&document.getElementById("bi-order-customer").value===""'),"MX07_ANALYTICS_RESET_SCOPE");
        need(await evaluate('document.activeElement.id==="bi-facility"'),"MX07_ANALYTICS_RESET_FOCUS");
        await checkIntelligenceOracle("MX07_ANALYTICS_RESET_ORACLE");
        await evaluate('delete window.__mx07ResetTrusted');
        const elapsed=Math.round(performance.now()-keyboardStart);
        need(Number.isFinite(elapsed)&&elapsed>=0,"MX07_KEYBOARD_TIME");
        const controlContrast=await evaluate('(()=>{const rgb=v=>v.match(/\\d+(?:\\.\\d+)?/g).slice(0,3).map(Number),lum=v=>rgb(v).map(x=>x/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4).reduce((s,x,i)=>s+x*[.2126,.7152,.0722][i],0),ratio=(a,b)=>(Math.max(lum(a),lum(b))+.05)/(Math.min(lum(a),lum(b))+.05);const ids=["bi-reset","bi-facility","bi-lot","bi-view-service"];return Math.min(...ids.map(id=>{const e=document.getElementById(id),s=getComputedStyle(e);return ratio(s.borderTopColor,"rgb(255,255,255)") }));})()');
        need(Number.isFinite(controlContrast)&&controlContrast>=3,"MX07_CONTROL_BORDER_CONTRAST");
        console.log("MX07_KEYBOARD_WORKFLOW_PASS");
        stage="O01_OPERATIONAL_NAVIGATION_REFLOW";
        await screen("directory");
        need(await evaluate('new Set([...document.querySelectorAll("#employees tr .identity-name")].slice(0,6).map(x=>x.textContent.trim().split(" ").at(-1))).size>=5'),"OP_DIVERSE_NAMES");
        need(await evaluate('document.getElementById("facilities").textContent.includes("Bayview Distribution Centre, Gqeberha")&&document.getElementById("employees").textContent.includes("Ayanda Mokoena")&&document.getElementById("employees").textContent.includes("EMP-01")&&!document.getElementById("employees").textContent.includes("Fictional National Driver")'),"OP_IDENTITY_DIRECTORY");
        await screen("fleet");
        need(await evaluate('document.getElementById("vehicles").textContent.includes("Mercedes-Benz Actros · LP-T001")&&document.getElementById("vehicles").textContent.includes("VEH-01")'),"OP_IDENTITY_FLEET");
        // One direct resource entry; reference records keep their original routes and keys.
        need(await evaluate('(()=>{const a=document.querySelector(\'#workspace-nav a[href="#resources"]\');return a.parentElement.classList.contains("nav-group")&&a.textContent==="Resources"&&a.parentElement.querySelector("summary").textContent==="Reference & custody"})()'),"PINNACLE_RESOURCE_PRIMARY_ENTRY");
        const referenceFacts=()=>evaluate('Promise.all(["/api/resources/W1","/api/inventory/W1","/api/fleet/W1","/api/directory/W1"].map(p=>fetch(p,{cache:"no-store"}).then(r=>r.json()))).then(d=>JSON.stringify(d))');
        const beforeReference=await referenceFacts();
        await evaluate('document.querySelector(\'#vehicles [data-reference-resource="vehicle:VEH-01"]\').click()');
        await waitExpr(screenIs("resources")+' && document.getElementById("resource-inspect").value==="vehicle:VEH-01" && document.activeElement.id==="resource-inspect"',"PINNACLE_REFERENCE_VEHICLE_EXACT");
        need(await evaluate('!document.getElementById("resource-pane-vehicle").hidden&&!document.getElementById("resource-vehicle-admin").open&&document.getElementById("resource-filter").value==="VEH-01"'),"PINNACLE_REFERENCE_READ_ONLY");
        stage="MX04_CONNECTED_PROFILES";
        need(await evaluate('!document.getElementById("resource-reference").hidden&&!document.getElementById("resource-reference").disabled'),"MX04_VEHICLE_REFERENCE_AVAILABLE");
        await click("resource-reference");
        await waitExpr(screenIs("fleet")+' && document.getElementById("fleet-filter").value==="VEH-01" && document.activeElement.dataset.referenceResource==="vehicle:VEH-01"',"MX04_VEHICLE_REFERENCE_RETURN");
        await evaluate('document.activeElement.click()');
        await waitExpr(screenIs("resources")+' && document.getElementById("resource-inspect").value==="vehicle:VEH-01" && !document.getElementById("resource-vehicle-admin").open',"MX04_VEHICLE_ROUND_TRIP");
        await screen("fleet");await click("fleet-reset-filters");

        await screen("directory");
        const driverRef=await evaluate('document.querySelector("#employees [data-reference-resource]")?.dataset.referenceResource??null');
        need(typeof driverRef==="string"&&driverRef.startsWith("driver:"),"PINNACLE_REFERENCE_DRIVER_EXISTS");
        await evaluate('document.querySelector("#employees [data-reference-resource]").click()');
        await waitExpr(screenIs("resources")+' && document.getElementById("resource-inspect").value==='+JSON.stringify(driverRef)+' && document.activeElement.id==="resource-inspect"',"PINNACLE_REFERENCE_DRIVER_EXACT");
        need(await evaluate('!document.getElementById("resource-pane-driver").hidden&&!document.getElementById("resource-driver-admin").open'),"PINNACLE_REFERENCE_DRIVER_READ_ONLY");
        need(await evaluate('!document.getElementById("resource-reference").hidden&&!document.getElementById("resource-reference").disabled'),"MX04_DRIVER_REFERENCE_AVAILABLE");
        await click("resource-reference");
        await waitExpr(screenIs("directory")+' && document.getElementById("directory-filter").value==='+JSON.stringify(driverRef.slice(7))+' && document.activeElement.dataset.referenceResource==='+JSON.stringify(driverRef),"MX04_DRIVER_REFERENCE_RETURN");
        await evaluate('document.activeElement.click()');
        await waitExpr(screenIs("resources")+' && document.getElementById("resource-inspect").value==='+JSON.stringify(driverRef)+' && !document.getElementById("resource-driver-admin").open',"MX04_DRIVER_ROUND_TRIP");
        await screen("directory");await click("directory-reset-filters");await screen("resources");
        need(await referenceFacts()===beforeReference,"MX04_PROFILE_NO_MUTATION");
        console.log("MX04_CONNECTED_PROFILES_PASS");
        stage="O01_OPERATIONAL_NAVIGATION_REFLOW";
        need(await referenceFacts()===beforeReference,"PINNACLE_REFERENCE_SERVER_PARITY");
        await click("resource-reset");await click("resource-mode-vehicle");
        await screen("customers");
        need(await evaluate('document.getElementById("customer-rows").textContent.includes("Aloe Ridge Markets")&&document.getElementById("customer-rows").textContent.includes("NAT-CUS-001")'),"OP_IDENTITY_CUSTOMERS");
        await screen("inventory");
        need(await evaluate('document.getElementById("inventory-balances").textContent.includes("LaPioché Pure Spring Water")&&document.getElementById("inventory-balances").textContent.includes("LOT-001")&&document.getElementById("transfer-lot").options[0].value==="LOT-001"'),"OP_IDENTITY_PRODUCT");
        const stockTotal=await evaluate('document.getElementById("inventory-total").textContent');
        await evaluate('(()=>{const e=document.getElementById("stock-filter-lot");e.value="LOT-001";e.dispatchEvent(new Event("change"));})()');
        need(await evaluate('[...document.querySelectorAll("#inventory-balances tr")].every(r=>r.cells[0].textContent==="LOT-001") && document.getElementById("stock-filter-status").textContent.includes("pooled transit") && document.getElementById("inventory-total").textContent==='+JSON.stringify(stockTotal)),"OP_STOCK_FILTER_SCOPE");
        stage="MX04_INVENTORY_CONTEXT";
        need(await evaluate('!document.getElementById("stock-context").hidden'),"MX04_LOT_CONTEXT_VISIBLE");
        await evaluate('document.getElementById("stock-context").open=true');
        const custodyFacts=()=>evaluate('Promise.all(["/api/inventory/W1","/api/planning/W1"].map(p=>fetch(p,{cache:"no-store"}).then(r=>r.json()))).then(d=>JSON.stringify(d))');
        await waitExpr(idle+' && document.getElementById("stock-history-status").textContent.includes("records · sequences")',"MX04_LOT_HISTORY_READY");
        const custodyBefore=await custodyFacts();
        need(await evaluate('(()=>{const [i,p]='+custodyBefore+';const lot="LOT-001",rows=i.balances.filter(x=>x.lot===lot),total=rows.reduce((n,x)=>n+x.cases,0),inbound=i.movements.filter(x=>x.lot===lot&&x.source==null).reduce((n,x)=>n+x.cases,0),orders=p.orders.filter(x=>x.lot===lot).map(x=>x.id),rendered=[...document.querySelectorAll("#stock-context-orders tr")].filter(r=>r.cells.length===5).map(r=>r.cells[0].textContent),movements=i.movements.filter(x=>x.lot===lot).slice(0,100).map(x=>String(x.sequence)),shown=[...document.querySelectorAll("#stock-context-movements tr")].filter(r=>r.cells.length===6).map(r=>r.cells[0].textContent);return total===inbound&&document.getElementById("stock-context-summary").textContent.includes(total+" cases held or delivered")&&JSON.stringify(orders)===JSON.stringify(rendered)&&JSON.stringify(movements)===JSON.stringify(shown)})()'),"MX04_LOT_ORACLE");
        need(await custodyFacts()===custodyBefore,"MX04_CUSTODY_NO_MUTATION");
        console.log("MX04_INVENTORY_CONTEXT_PASS");
        stage="O01_OPERATIONAL_NAVIGATION_REFLOW";
        await click("stock-filter-reset");
        await screen("resources");
        const resourceChoices=await evaluate('document.getElementById("resource-vehicle").options.length');
        await evaluate('(()=>{const e=document.getElementById("resource-filter");e.value="VEH-01";e.dispatchEvent(new Event("input"));})()');
        need(await evaluate('document.querySelectorAll("#resource-vehicles tr").length===1 && document.querySelector("#resource-vehicles tr").cells[0].textContent==="VEH-01" && document.getElementById("resource-vehicle").options.length==='+resourceChoices),"OP_RESOURCE_FILTER_SCOPE");
        need(await evaluate('document.getElementById("resource-inspect").options.length===2 && document.getElementById("resource-focus-summary").textContent.includes("1 matching vehicles")'),"OP_RESOURCE_INSPECTION_SCOPE");
        await evaluate('(()=>{const e=document.getElementById("resource-inspect");e.value="vehicle:VEH-01";e.dispatchEvent(new Event("change"));})()');
        need(await evaluate('document.getElementById("resource-inspect-title").textContent.includes("VEH-01") && !document.getElementById("resource-manage").disabled'),"OP_RESOURCE_INSPECTION_CONTEXT");
        await evaluate('document.querySelector("#resource-vehicles .resource-row-link").click()');
        need(await evaluate('document.getElementById("resource-inspect").value==="vehicle:VEH-01" && document.activeElement.id==="resource-inspect"'),"OP_RESOURCE_ROW_EXACT_INSPECTION");
        await click("resource-manage");need(await evaluate('document.getElementById("resource-vehicle-admin").open && document.getElementById("resource-vehicle").value==="VEH-01" && document.activeElement.id==="resource-vehicle"'),"OP_RESOURCE_EXACT_ADMIN_TARGET");
        stage="MX04_ADMIN_CONTEXT";
        const adminBefore=await referenceFacts();
        await evaluate('document.getElementById("resource-description").value="Unsubmitted test draft"');
        await click("resource-mode-driver");need(await evaluate('!document.getElementById("resource-pane-driver").hidden && document.getElementById("resource-pane-vehicle").hidden && document.getElementById("resource-mode-driver-count").textContent==="0"'),"OP_RESOURCE_DRIVER_FOCUS");
        need(await evaluate('!document.getElementById("resource-vehicle-admin").open && !document.getElementById("resource-driver-admin").open && document.getElementById("resource-description").value===""'),"MX04_ADMIN_DRAFT_CLEARED");
        await evaluate('document.getElementById("resource-vehicle-form").dispatchEvent(new Event("submit",{cancelable:true,bubbles:true}))');
        need(await referenceFacts()===adminBefore,"MX04_CLOSED_ADMIN_NO_MUTATION");
        console.log("MX04_ADMIN_CONTEXT_PASS");
        stage="O01_OPERATIONAL_NAVIGATION_REFLOW";
        await click("resource-mode-vehicle");await click("resource-reset");
        await evaluate('window.scrollTo(0,0)');await visualEvidence("resources-1366x768");await command("Emulation.setDeviceMetricsOverride",{width:760,height:768,deviceScaleFactor:1,mobile:false});await evaluate('document.getElementById("screen-title").scrollIntoView({block:"start"})');await visualEvidence("resources-760x768");await command("Emulation.setDeviceMetricsOverride",{width:1366,height:768,deviceScaleFactor:1,mobile:false});await evaluate('window.scrollTo(0,0)');need(await evaluate('document.getElementById("resource-mode-vehicle").getBoundingClientRect().top<innerHeight-60 && document.getElementById("workspace-toolbar").parentElement.id==="resources-toolbar-slot"'),"OP_RESOURCE_FIRST_VIEW");
        need(await evaluate('(()=>{const row=document.querySelector("#resource-vehicles tr"),inspector=document.querySelector(".resource-inspection");return !!row&&row.getBoundingClientRect().bottom<innerHeight-55&&inspector.getBoundingClientRect().top<innerHeight-100&&inspector.getBoundingClientRect().left>row.getBoundingClientRect().left;})()'),"OP_RESOURCE_RECORDS_FIRST_VIEW");
        need(await evaluate('document.getElementById("resource-filter").value==="" && document.querySelectorAll("#resource-vehicles tr").length>1'),"OP_RESOURCE_FILTER_RESET");
        need(await evaluate('!document.getElementById("demo-disclosure").hidden&&document.getElementById("demo-disclosure").textContent.includes("Telemetry is simulated")'),"OP_IDENTITY_DISCLOSURE");
        stage="MX04_IDENTITY_PARITY";
        const identityBefore=await referenceFacts();
        const identityRows=async(id)=>evaluate('[...document.querySelectorAll("#'+id+' tr")].filter(r=>r.cells.length>1).map(r=>[r.cells[0].textContent,r.cells[1].textContent])');
        const vehicleLabels=await identityRows("resource-vehicles"),driverLabels=await identityRows("resource-drivers");
        await screen("fleet");const fleetLabels=await identityRows("vehicles");
        await screen("directory");const employeeLabels=await identityRows("employees");
        const [rawResources,,rawFleet,rawDirectory]=JSON.parse(identityBefore);
        const exact=(rows,raw)=>rows.length===raw.length&&new Set(rows.map(x=>x[0])).size===rows.length&&rows.every(x=>raw.some(y=>y.id===x[0]));
        need(exact(vehicleLabels,rawResources.vehicles)&&exact(driverLabels,rawResources.drivers)&&exact(fleetLabels,rawFleet.vehicles)&&exact(employeeLabels,rawDirectory.employees),"MX04_IDENTITY_KEY_PARITY");
        const agrees=(a,b)=>a.every(([id,label])=>!b.some(x=>x[0]===id)||b.some(x=>x[0]===id&&x[1]===label));
        need(agrees(vehicleLabels,fleetLabels)&&agrees(driverLabels,employeeLabels),"MX04_IDENTITY_LABEL_PARITY");
        need(await referenceFacts()===identityBefore,"MX04_IDENTITY_NO_MUTATION");
        console.log("MX04_IDENTITY_PARITY_PASS");
        stage="MX04_RESOURCE_SCOPE_EXPORT";
        const facilityLabels=await identityRows("facilities");
        await screen("resources");
        const facilityRows=async id=>evaluate('[...document.querySelectorAll("#'+id+' tr")].filter(r=>r.cells.length>1).map(r=>[r.cells[0].textContent,r.cells[2].textContent])');
        const facilityParity=(rows,raw)=>rows.every(([id,label])=>{const item=raw.find(x=>x.id===id);return !!item&&facilityLabels.some(([key,name])=>key===item.facilityId&&name===label)});
        need(facilityParity(await facilityRows("resource-vehicles"),rawResources.vehicles)&&facilityParity(await facilityRows("resource-drivers"),rawResources.drivers),"MX04_FACILITY_LABEL_PARITY");
        const chooseResource=async(id,value)=>evaluate('(()=>{const e=document.getElementById('+JSON.stringify(id)+');e.value='+JSON.stringify(value)+';e.dispatchEvent(new Event("change"));return e.value})()');
        const resourceCsv=async()=>evaluate('(async()=>{const original=URL.createObjectURL;let blob;URL.createObjectURL=b=>{blob=b;return original.call(URL,b)};try{document.getElementById("resource-export").click();return blob?await blob.text():null}finally{URL.createObjectURL=original}})()');
        const csvIds=value=>typeof value==="string"?value.trim().split(/\r?\n/).slice(1).map(l=>l.split(",")[0]):[];
        const quotedIds=rows=>rows.map(x=>'"'+x.id+'"');
        const sameIds=(rows,raw)=>JSON.stringify(rows.map(x=>x[0]))===JSON.stringify(raw.map(x=>x.id));
        const globalCounts=await evaluate('["resource-vehicles-count","resource-drivers-count","resource-maintenance-count"].map(id=>document.getElementById(id).textContent).join("|")');
        const facility="FAC-01",vScope=rawResources.vehicles.filter(x=>x.facilityId===facility),dScope=rawResources.drivers.filter(x=>x.facilityId===facility),mScope=rawResources.maintenance.filter(x=>vScope.some(v=>v.id===x.vehicle));
        need(vScope.length>0&&dScope.length>0,"MX04_FIXTURE_MIXED_FACILITY");
        need(await chooseResource("resource-facility",facility)===facility,"MX04_FACILITY_CHOICE");
        need(sameIds(await facilityRows("resource-vehicles"),vScope)&&sameIds(await facilityRows("resource-drivers"),dScope),"MX04_FACILITY_COHORT");
        need(await evaluate('["vehicle","driver","maintenance"].map(k=>Number(document.getElementById("resource-mode-"+k+"-count").textContent))').then(x=>JSON.stringify(x)===JSON.stringify([vScope.length,dScope.length,mScope.length])),"MX04_FILTER_COUNTS");
        await click("resource-mode-vehicle");
        need(JSON.stringify(csvIds(await resourceCsv()))===JSON.stringify(quotedIds(vScope)),"MX04_VEHICLE_EXPORT_PARITY");
        await click("resource-mode-maintenance");
        need(JSON.stringify(csvIds(await resourceCsv()))===JSON.stringify(quotedIds(mScope)),"MX04_MAINTENANCE_EXPORT_PARITY");
        await click("resource-mode-driver");
        const driverExport=await resourceCsv();
        need(JSON.stringify(csvIds(driverExport))===JSON.stringify(quotedIds(dScope))&&driverExport.includes('"FAC-01"')&&driverExport.includes('"Highveld Manufacturing Hub"'),"MX04_DRIVER_EXPORT_PARITY");
        await chooseResource("resource-inspect","driver:EMP-04");
        need(await evaluate('document.getElementById("resource-inspect-title").textContent.includes("EMP-04")&&document.getElementById("resource-inspect-detail").textContent.includes("Highveld Manufacturing Hub")'),"MX04_DRIVER_INSPECTOR");
        await click("resource-refresh");await waitExpr(idle+' && document.getElementById("resource-facility").value==="FAC-01" && document.getElementById("resource-inspect").value==="driver:EMP-04" && !document.getElementById("resource-pane-driver").hidden',"MX04_RESOURCE_REFRESH_SELECTION");
        need(await evaluate('["resource-vehicles-count","resource-drivers-count","resource-maintenance-count"].map(id=>document.getElementById(id).textContent).join("|")')===globalCounts,"MX04_WORKSPACE_TOTALS_UNCHANGED");
        await evaluate('document.getElementById("screen-title").scrollIntoView({block:"start"})');await visualEvidence("resources-drivers-1366x768");
        await evaluate('(()=>{const e=document.getElementById("resource-filter");e.value="NO-RESOURCE-MATCH-XYZ";e.dispatchEvent(new Event("input"));})()');
        const emptyResourceCsv=await resourceCsv();
        need(typeof emptyResourceCsv==="string"&&emptyResourceCsv.trim().split(/\r?\n/).length===1&&await evaluate('document.getElementById("resource-inspect").disabled&&document.getElementById("resource-manage").disabled'),"MX04_EMPTY_EXPORT_SELECTION");
        need(await referenceFacts()===identityBefore,"MX04_RESOURCE_SCOPE_NO_MUTATION");
        await click("resource-reset");await click("resource-mode-vehicle");
        console.log("MX04_RESOURCE_SCOPE_EXPORT_PASS");
        stage="O01_OPERATIONAL_NAVIGATION_REFLOW";
        await screen("customers");
        await evaluate('document.getElementById("customer-active").value="false";document.getElementById("customer-active").dispatchEvent(new Event("change"))');
        need(await evaluate('document.querySelectorAll("#customer-rows tr").length===1&&document.querySelector("#customer-rows .record-status").textContent==="Inactive"'),"OP_CUSTOMER_STATUS_FACET");
        await click("customer-reset-filters");
        need(await evaluate('document.querySelectorAll("#customer-rows tr").length===11&&document.activeElement.id==="customer-filter"'),"OP_CUSTOMER_RESET");
        console.log("P5_BROWSER_PASS O01_OPERATIONAL_NAVIGATION_REFLOW");
        stage="O02_FILTERED_KPI_EXPORT";
        await screen("analytics");
        const choose=async(id,value)=>evaluate('(()=>{const e=document.getElementById('+JSON.stringify(id)+');e.value='+JSON.stringify(value)+';e.dispatchEvent(new Event("change"));return e.value})()');
        need(await evaluate(text("bi-demand","360")+' && '+text("bi-delivered","0")+' && '+text("bi-infull","N/A")+' && '+text("bi-cost-km","N/A")),"OP_INITIAL_KPI");
        need(await evaluate('!document.getElementById("bi-pane-service").hidden && document.getElementById("bi-pane-cost").hidden && document.getElementById("bi-pane-recovery").hidden'),"OP_BI_SERVICE_FOCUS");
        await evaluate('window.scrollTo(0,0)');await visualEvidence("analytics-1366x768");await command("Emulation.setDeviceMetricsOverride",{width:760,height:768,deviceScaleFactor:1,mobile:false});await evaluate('document.getElementById("screen-title").scrollIntoView({block:"start"})');await visualEvidence("analytics-760x768");await command("Emulation.setDeviceMetricsOverride",{width:1366,height:768,deviceScaleFactor:1,mobile:false});await evaluate('window.scrollTo(0,0)');need(await evaluate('document.getElementById("bi-view-service").getBoundingClientRect().top<innerHeight-60 && document.getElementById("workspace-toolbar").parentElement.id==="analytics-toolbar-slot"'),"OP_BI_FIRST_VIEW");
        need(await evaluate('(()=>{const row=document.querySelector("#bi-facility-bars .bi-demand-row"),bar=row?.querySelector(".bi-demand-outstanding");return !!row&&!!bar&&row.getBoundingClientRect().bottom<innerHeight-10&&bar.getBoundingClientRect().width>0;})()'),"OP_BI_CHART_FIRST_VIEW");
        need(await evaluate('(()=>{const host=document.querySelector(".bi-service-grid>.bi-columns"),card=host.firstElementChild;return card.getBoundingClientRect().width>=host.getBoundingClientRect().width-2})()'),"OP_BI_FULFILMENT_WIDTH");
        need(await evaluate('document.querySelectorAll("#bi-facility-bars .bi-demand-row").length>1 && document.querySelectorAll("#bi-facility-bars .bi-drill").length===document.querySelectorAll("#bi-facility-bars .bi-demand-row").length'),"OP_BI_RANKED_DEMAND");
        const drillFacility=await evaluate('document.querySelector("#bi-facility-bars .bi-demand-row").dataset.facility');
        await evaluate('document.querySelector("#bi-facility-bars .bi-drill").click()');
        need(await evaluate('document.getElementById("bi-facility").value==='+JSON.stringify(drillFacility)+' && document.querySelectorAll("#bi-facility-bars .bi-demand-row").length===1 && document.activeElement.id==="bi-facility"'),"OP_BI_EXACT_DRILL");
        await click("bi-reset");
        await evaluate('document.getElementById("bi-facility-bars").scrollIntoView({block:"start"})');await visualEvidence("analytics-demand-1366x768");
        await click("bi-view-recovery");need(await evaluate('!document.getElementById("bi-pane-recovery").hidden && document.getElementById("bi-pane-service").hidden && document.getElementById("bi-demand").textContent==="360"'),"OP_BI_RECOVERY_SCOPE");await click("bi-view-service");
        need(await evaluate('document.getElementById("bi-service-brief").textContent.includes("360 outstanding") && !document.getElementById("bi-order-detail").open && !document.getElementById("bi-export-orders").disabled'),"OP_BI_DECISION_BRIEF");
        await choose("bi-facility","NAT-FAC-001");await choose("bi-lot","LOT-001");
        need(await evaluate('!document.getElementById("bi-service-review").disabled && document.getElementById("bi-cost-review").disabled && document.getElementById("bi-recovery-review").disabled'),"PINNACLE_ANALYTICS_READINESS");
        await click("bi-service-review");
        need(await evaluate('document.getElementById("bi-facility").value==="NAT-FAC-001"&&document.getElementById("bi-lot").value==="LOT-001"&&document.getElementById("bi-demand").textContent==="20"&&document.getElementById("bi-order-scope").value==="outstanding"&&document.getElementById("bi-order-detail").open&&document.activeElement.id==="bi-order-scope"'),"PINNACLE_ANALYTICS_EXACT_REVIEW");
        await choose("bi-order-scope","");await evaluate('document.getElementById("bi-order-detail").open=false');
        await waitExpr(text("bi-demand","20")+' && document.querySelectorAll("#bi-orders tr").length===1',"OP_FILTER");
        need(await evaluate('document.getElementById("bi-orders").textContent.includes("Bayview Distribution Centre") && document.getElementById("bi-orders").textContent.includes("NAT-FAC-001") && document.getElementById("bi-lot").selectedOptions[0].textContent.includes("LaPioché Pure Spring Water")'),"OP_BI_IDENTITY_KEYS");
        // Inspect the exact Blob generated by the real download handler without retaining a file.
        const csv=async id=>evaluate('(async()=>{const original=URL.createObjectURL;let blob;URL.createObjectURL=b=>{blob=b;return original.call(URL,b)};try{document.getElementById('+JSON.stringify(id)+').click();return blob?await blob.text():null}finally{URL.createObjectURL=original}})()');
        const exportTask=fullTask("T5_EXPORT");
        const e1ExportStart=performance.now();
        const orders=await csv("bi-export-orders");
        exportTask.actions++;taskEnd(exportTask);
        need(typeof orders==="string"&&orders.trim().split(/\r?\n/).length===2&&orders.includes('"NAT-FAC-001"')&&orders.includes('"20"')&&!orders.includes('"NAT-FAC-002"'),"E1_EXPORT_SCOPE");
        e1Metric("export","scoped_order_csv",e1ExportStart,1,0);
        const exportOracle=await evaluate('fetch("/api/analytics/W1",{cache:"no-store"}).then(r=>r.json()).then(d=>{const rows=d.orders.filter(x=>x.facility==="NAT-FAC-001"&&x.lot==="LOT-001").map(x=>[x.id,x.facility,x.customer,x.lot,x.requested,x.delivered,x.allocated,x.reserved,x.due?"Yes":"No",x.status]);return {rows,display:[...document.querySelectorAll("#bi-orders tr")].filter(r=>r.cells.length===10).map(r=>r.cells[0].textContent),scope:document.getElementById("bi-order-scope").value,customer:document.getElementById("bi-order-customer").value}})');
        const exportCell=v=>'"'+String(v??"").replaceAll('"','""')+'"';
        const expectedCsv=[["Order","Facility","Customer","Lot","Requested","Accepted","Allocated","Reserved","Due by cutoff","Status"],...exportOracle.rows].map(row=>row.map(exportCell).join(",")).join("\r\n")+"\r\n";
        need(exportOracle.scope===""&&exportOracle.customer===""&&JSON.stringify(exportOracle.display)===JSON.stringify(exportOracle.rows.map(r=>r[0]))&&orders===expectedCsv,"FULL_TASK_EXPORT_ORACLE");
        taskReceipt(exportTask);
        await evaluate('document.getElementById("bi-order-detail").open=true');await choose("bi-order-scope","overdue");
        need(await evaluate('fetch("/api/analytics/W1").then(r=>r.json()).then(d=>{const a=d.orders.filter(x=>x.facility==="NAT-FAC-001"&&x.lot==="LOT-001"&&x.status!=="Cancelled"&&x.due&&x.delivered<x.requested);const ids=[...document.querySelectorAll("#bi-orders tr")].filter(r=>r.cells.length===10).map(r=>r.cells[0].textContent);return ids.length===a.length&&a.every(x=>ids.includes(x.id))&&document.getElementById("bi-demand").textContent==="20"&&document.getElementById("bi-order-scope-status").textContent.includes("KPI cohort unchanged")})'),"OP_OVERDUE_RECORD_SCOPE");
        const overdueCsv=await csv("bi-export-orders");need(typeof overdueCsv==="string"&&overdueCsv.trim().split(/\r?\n/).length===1&&overdueCsv.trim()===orders.trim().split(/\r?\n/)[0],"OP_OVERDUE_EMPTY_CSV");
        await choose("bi-order-scope","");await evaluate('document.getElementById("bi-order-detail").open=false');
        need(typeof orders==="string"&&orders.trim().split(/\r?\n/).length===2&&orders.includes('"NAT-FAC-001"')&&orders.includes('"20"')&&!orders.includes('"NAT-FAC-002"'),"OP_ORDER_CSV");
        await choose("bi-lot","LOT-003");
        await waitExpr(text("bi-demand","0")+' && '+text("bi-infull","N/A")+' && '+text("bi-scope-count","0 order records · 0 trip records")+' && document.querySelectorAll("#bi-orders tr").length===1 && document.querySelector("#bi-orders tr").cells.length===1 && document.querySelector("#bi-orders td").colSpan===10 && document.querySelector("#bi-orders td").textContent==="No matching records"',"OP_EMPTY");
        need(await evaluate('document.getElementById("bi-facility-bars").textContent==="No matching demand" && document.querySelectorAll("#bi-facility-bars .bi-drill").length===0'),"OP_BI_DRILL_EMPTY");
        need(await evaluate('document.getElementById("bi-service-brief").textContent.includes("No non-cancelled orders") && document.getElementById("bi-cost-brief").textContent.includes("No non-cancelled trips")'),"OP_BI_EMPTY_BRIEF");
        need(await evaluate('document.getElementById("bi-paired-fuel").textContent.includes("No comparable records")&&document.getElementById("bi-recovery-outcome").textContent.includes("No comparable records")&&document.querySelectorAll("#bi-paired-fuel progress").length===0'),"MX05_EMPTY_OUTCOMES");
        need(await evaluate('["service","cost","recovery"].every(k=>document.getElementById("bi-"+k+"-review").disabled)'),"PINNACLE_ANALYTICS_EMPTY_REVIEW");
        need(await evaluate('document.getElementById("bi-paired-review").disabled&&!document.getElementById("bi-paired-export").disabled&&!document.getElementById("bi-paired-detail").open'),"MX05_EMPTY_COMPARISON_CONTROLS");
        const emptyPair=await csv("bi-paired-export");need(typeof emptyPair==="string"&&emptyPair.trim().split(/\r?\n/).length===1,"MX05_EMPTY_COMPARISON_CSV");
        await checkIntelligenceOracle("MX05_EMPTY_ORACLE");
        const emptyOrders=await csv("bi-export-orders");
        need(typeof emptyOrders==="string"&&emptyOrders.trim()===orders.trim().split(/\r?\n/)[0],"OP_EMPTY_CSV_HEADER_ONLY");
        await click("bi-reset");await waitExpr(text("bi-demand","360"),"OP_FILTER_RESET");
        await choose("bi-facility","NAT-FAC-001");
        await click("bi-refresh");await waitExpr(idle+' && '+text("bi-demand","45")+' && document.getElementById("bi-facility").value==="NAT-FAC-001"',"OP_REFRESH_SCOPE");
        await click("bi-reset");await waitExpr(text("bi-demand","360"),"OP_FILTER_RESET_AFTER_REFRESH");
        await command("Network.setBlockedURLs",{urls:[origin+"/api/analytics/W1"]});
        await click("bi-refresh");
        await waitExpr(idle+' && '+text("bi-demand","—")+' && document.getElementById("bi-status").textContent.includes("unavailable") && document.getElementById("bi-orders").children.length===0 && document.getElementById("bi-export-orders").disabled',"OP_UNAVAILABLE_CLEAR");
        need(await evaluate('["bi-facility-bars","bi-fuel-evidence","bi-custody-visual","bi-fleet-visual","bi-paired-fuel","bi-recovery-outcome","bi-custody-outcome","bi-paired-rows"].every(id=>document.getElementById(id).children.length===0)&&document.getElementById("bi-paired-export").disabled&&document.getElementById("bi-paired-review").disabled'),"OP_BI_EVIDENCE_CLEAR");
        need(await evaluate('document.getElementById("tower-exceptions-list").children.length===0 && document.getElementById("tower-exceptions-summary").textContent==="Exceptions unavailable"'),"OP_TOWER_EXCEPTION_CLEAR");
        need(await evaluate('document.getElementById("bi-order-scope").disabled && document.getElementById("bi-order-scope").value==="" && !document.getElementById("bi-order-detail").open'),"OP_ORDER_SCOPE_CLEAR");
        need(await evaluate('document.getElementById("bi-order-customer").disabled&&document.getElementById("bi-order-customer").options.length===0&&document.getElementById("tower-location-review").disabled'),"OP_CUSTOMER_SCOPE_CLEAR");
        need(await evaluate('document.getElementById("bi-service-brief").textContent.startsWith("Unavailable") && document.getElementById("bi-recovery-brief").textContent.startsWith("Unavailable")'),"OP_BI_BRIEF_CLEAR");
        need(await evaluate('["service","cost","recovery"].every(k=>document.getElementById("bi-"+k+"-review").disabled)'),"PINNACLE_ANALYTICS_UNAVAILABLE_REVIEW");
        await command("Network.setBlockedURLs",{urls:[]});
        await click("bi-refresh");await waitExpr(idle+' && '+text("bi-demand","360")+' && !document.getElementById("bi-export-orders").disabled',"OP_ANALYTICS_RECOVERY");
        await checkIntelligenceOracle("MX05_NORMAL_ORACLE");
        console.log("P5_BROWSER_PASS O02_FILTERED_KPI_EXPORT");
        stage="O06_COORDINATE_NETWORK";
        await screen("intelligence");
        need(await evaluate('fetch("/api/geography/W1").then(r=>r.json()).then(d=>d.nodes.length===22 && d.nodes.filter(n=>Number.isFinite(n.latitude)&&Number.isFinite(n.longitude)).length===20 && new Set(d.nodes.filter(n=>Number.isFinite(n.latitude)).map(n=>n.province)).size===9 && d.nodes.find(n=>n.id==="FAC-01").latitude===-26.1 && d.nodes.find(n=>n.id==="FAC-02").latitude===null && d.nodes.find(n=>n.id==="CUS-03").longitude===null && d.roadState.includes("unavailable"))'),"OP_GEO_API");
        need(await evaluate('document.querySelectorAll("#geo-map [data-location]").length===20 && document.querySelectorAll("#geo-nodes tr").length===22 && document.getElementById("geo-coordinate-status").textContent.startsWith("20 of 22")'),"OP_GEO_RENDER");
        await choose("geo-node","Facility:FAC-01");
        need(await evaluate('document.getElementById("tower-context-title").textContent==="Highveld Manufacturing Hub"'),"OP_TOWER_CONTEXT");
        need(await evaluate('document.getElementById("geo-selection").textContent.includes("-26.1000, 28.0000") && document.querySelector("#geo-map [data-location=\\\'Facility:FAC-01\\\']").classList.contains("selected")'),"OP_GEO_SELECTION");
        need(await evaluate('fetch("/api/analytics/W1").then(r=>r.json()).then(d=>{const a=d.orders.filter(x=>x.facility==="FAC-01"&&x.status!=="Cancelled"&&x.delivered<x.requested);return !document.getElementById("tower-location-demand").hidden&&document.getElementById("tower-location-open").textContent===String(a.length)&&document.getElementById("tower-location-outstanding").textContent===String(a.reduce((n,o)=>n+o.requested-o.delivered,0))})'),"OP_TOWER_LOCATION_ZERO_PARITY");
        await choose("geo-node","Facility:NAT-FAC-001");
        need(await evaluate('!document.getElementById("tower-location-review").disabled && document.getElementById("tower-location-outstanding").textContent==="45"'),"OP_TOWER_FACILITY_DEMAND");
        need(await evaluate('(()=>{const c=document.getElementById("tower-focus-card"),e=document.getElementById("tower-exceptions");return c.dataset.selection==="location"&&c.getBoundingClientRect().top<e.getBoundingClientRect().top&&!document.getElementById("tower-location-demand").hidden})()'),"OP_TOWER_LOCATION_PRIORITY");
        const locationTick=await evaluate('document.getElementById("sim-tick").textContent');await click("tower-clear-selection");need(await evaluate('document.getElementById("geo-node").value===""&&document.getElementById("tower-journey").value===""&&document.getElementById("tower-location-demand").hidden&&document.getElementById("tower-clear-selection").hidden&&document.activeElement.id==="geo-node"&&document.getElementById("sim-tick").textContent==='+JSON.stringify(locationTick)),"OP_LOCATION_CLEAR_NO_MUTATION");await choose("geo-node","Facility:NAT-FAC-001");
        await evaluate('window.scrollTo(0,0)');await visualEvidence("tower-location-1366x768");
        await click("geo-refresh");await waitExpr(idle+' && document.getElementById("geo-node").value==="Facility:NAT-FAC-001" && document.getElementById("tower-location-outstanding").textContent==="45" && !document.getElementById("tower-location-review").disabled',"OP_TOWER_LOCATION_REFRESH");
        need(await evaluate('document.getElementById("tower-location-review").classList.contains("primary")&&!document.getElementById("tower-plan").classList.contains("primary")'),"MX_DEMO_LOCATION_PRIMARY");
        const locationFactsBefore=await towerPlanFacts();
        await evaluate('document.getElementById("geo-node").focus()');
        const locationTabs=await tabTo("tower-location-review",4);
        need(locationTabs>0&&locationTabs<=4,"MX_DEMO_LOCATION_TAB_BUDGET");
        await evaluate('window.__demoLocationTrusted=false;document.getElementById("tower-location-review").addEventListener("click",e=>{window.__demoLocationTrusted=e.isTrusted},{once:true})');
        await keyPress("Enter");await waitExpr(screenIs("analytics"),"OP_TOWER_FACILITY_DRILL");
        need(await evaluate('window.__demoLocationTrusted===true&&document.activeElement.id==="bi-facility"'),"MX_DEMO_LOCATION_TRUSTED_FOCUS");
        await evaluate('delete window.__demoLocationTrusted');
        need(await towerPlanFacts()===locationFactsBefore,"MX_DEMO_LOCATION_READ_ONLY");
        console.log("MX_DEMO_LOCATION_KEYBOARD_PASS");
        await evaluate('history.back()');await waitExpr(screenIs("intelligence")+' && document.getElementById("geo-node").value==="Facility:NAT-FAC-001"',"MX01_LOCATION_BACK");
        await evaluate('history.forward()');await waitExpr(screenIs("analytics")+' && document.getElementById("bi-facility").value==="NAT-FAC-001" && document.getElementById("bi-order-scope").value==="outstanding"',"MX01_SCOPE_FORWARD");
        need(await evaluate('document.getElementById("bi-facility").value==="NAT-FAC-001"&&document.getElementById("bi-order-scope").value==="outstanding"&&document.getElementById("bi-order-detail").open&&document.getElementById("bi-demand").textContent==="45"'),"OP_TOWER_FACILITY_EXACT_SCOPE");
        const e1DemandStart=performance.now();
        await screen("intelligence");
        const demandTaskBefore=await towerPlanFacts();
        const demandTask=fullTask("T4_DEMAND");
        await choose("geo-node","Customer:NAT-CUS-001");demandTask.actions++;
        need(await evaluate('!document.getElementById("tower-location-review").disabled&&document.getElementById("tower-location-demand-title").textContent==="Destination demand"'),"OP_TOWER_CUSTOMER_DEMAND");
        await click("tower-location-review");await waitExpr(screenIs("analytics"),"OP_TOWER_CUSTOMER_DRILL");
        demandTask.actions++;taskEnd(demandTask);
        need(await evaluate('fetch("/api/analytics/W1").then(r=>r.json()).then(d=>{const rows=[...document.querySelectorAll("#bi-orders tr")].filter(r=>r.cells.length===10);const expected=d.orders.filter(x=>x.customer==="NAT-CUS-001"&&x.status!=="Cancelled"&&x.delivered<x.requested);return document.getElementById("bi-order-customer").value==="NAT-CUS-001"&&document.getElementById("bi-order-scope").value==="outstanding"&&document.getElementById("bi-facility").value===""&&document.getElementById("bi-demand").textContent==="360"&&rows.length===expected.length&&expected.every(o=>rows.some(r=>r.cells[0].textContent===o.id))})'),"OP_TOWER_CUSTOMER_RECORD_SCOPE");
        e1Metric("inspect_demand","navigate_select_drill",e1DemandStart,3,0);
        need(await towerPlanFacts()===demandTaskBefore,"FULL_TASK_DEMAND_READ_ONLY");taskReceipt(demandTask);
        const customerCsv=await csv("bi-export-orders");need(typeof customerCsv==="string"&&customerCsv.trim().split(/\r?\n/).slice(1).every(l=>l.split(",")[2]==='"NAT-CUS-001"')&&customerCsv.trim().split(/\r?\n/).length===1+Number(await evaluate('document.querySelectorAll("#bi-orders tr").length')),"OP_CUSTOMER_CSV_PARITY");
        await click("bi-refresh");await waitExpr(idle+' && document.getElementById("bi-order-customer").value==="NAT-CUS-001" && document.getElementById("bi-order-detail").open && document.getElementById("bi-demand").textContent==="360"',"OP_CUSTOMER_REFRESH");
        await click("bi-reset");await evaluate('document.getElementById("bi-order-detail").open=false');await screen("intelligence");
        await choose("geo-node","Facility:FAC-02");
        need(await evaluate('document.getElementById("geo-selection").textContent.includes("Coordinates unknown") && !document.querySelector("#geo-map [data-location=\\\'Facility:FAC-02\\\']")'),"OP_GEO_UNKNOWN");
        await choose("geo-view","schematic");
        need(await evaluate('document.querySelectorAll("#geo-map [data-location]").length===22 && document.getElementById("geo-node").value==="Facility:FAC-02"'),"OP_GEO_FALLBACK");
        await choose("geo-view","coordinates");await choose("geo-active","true");
        need(await evaluate('document.querySelectorAll("#geo-map [data-location]").length===20 && document.querySelectorAll("#geo-nodes tr").length===20 && document.getElementById("geo-node").value===""'),"OP_GEO_FILTER");
        await choose("geo-active","");await choose("geo-node","");
        need(await evaluate('fetch("/api/geography/W1").then(r=>r.json()).then(d=>d.demand.length===16&&d.demand.reduce((s,x)=>s+x.cases,0)===360&&d.demand.every(x=>x.state==="Scenario estimate available"&&x.roundTripKm>0&&x.minutes>0&&d.lanes.some(l=>l.facility===x.facility&&l.customer===x.customer&&l.roundTripKm===x.roundTripKm&&l.minutes===x.minutes)))'),"OP_ROUTE_COVERAGE_API");
        need(await evaluate('document.getElementById("geo-demand-summary").textContent.startsWith("16 / 16 unallocated reserved orders have scenario estimates · 360 / 360 cases covered")&&document.querySelectorAll("#geo-demand-rows tr").length===16'),"OP_ROUTE_COVERAGE_RENDER");
        await choose("geo-origin","NAT-FAC-001");await choose("geo-destination","NAT-CUS-001");
        need(await evaluate('document.getElementById("geo-estimate-result").textContent.startsWith("80 km round trip · 160 min")'),"OP_ROUTE_KNOWN_PAIR");
        await choose("geo-destination","NAT-CUS-004");
        need(await evaluate('document.getElementById("geo-estimate-result").textContent.startsWith("Estimate unavailable")'),"OP_ROUTE_UNKNOWN_PAIR");
        await click("geo-demand-gap");
        need(await evaluate('document.querySelector("#geo-demand-rows td").colSpan===9&&document.querySelector("#geo-demand-rows td").textContent==="No matching records"'),"OP_ROUTE_GAP_EMPTY");
        await click("geo-demand-gap");
        console.log("P5_BROWSER_PASS O06_COORDINATE_NETWORK");
        stage="O07_MAP_RENDERER";
        need(await evaluate('fetch("/api/map/status").then(r=>r.json()).then(d=>d.renderer===true&&d.provider===false)'),"MAP_STATUS");
        need(await evaluate('fetch("/map-provider/planet").then(r=>r.status)')===503,"MAP_PROVIDER_CI_DISABLED");
        if(await evaluate('document.getElementById("geo-online-panel").hidden'))await click("geo-open-map");
        await waitExpr('document.getElementById("geo-basemap").dataset.points==="20" && document.querySelector("#geo-basemap canvas") && document.getElementById("geo-online").disabled',"MAP_LOCAL_RENDER");
        need(await evaluate('document.getElementById("geo-basemap").dataset.coordinateGrid==="true" && document.getElementById("tower-map-mode").textContent.includes("Local coordinate overlay")'),"MAP_LOCAL_GRID_PROVENANCE");
        // First filter immediately after source installation, including the busy worker window.
        const renderedKeys=keys=>'document.getElementById("geo-basemap").dataset.renderedRevision===document.getElementById("geo-basemap").dataset.requestedRevision && document.getElementById("geo-basemap").dataset.renderedKeys==='+JSON.stringify(JSON.stringify(keys.sort()));
        async function mapCheck(expr,code){
            try{await waitExpr(expr,code);}
            catch(e){
                // Only bounded synthetic IDs, counts and viewport; no arbitrary console output.
                const d=await evaluate('(()=>{const m=document.getElementById("geo-basemap").dataset;return {province:document.getElementById("geo-province").value,selected:document.getElementById("geo-node").value,points:m.points,requested:m.requestedRevision,submitted:m.submittedRevision,rendered:m.renderedRevision,keys:m.renderedKeys,selection:m.renderedSelected,viewport:m.viewport,list:[...document.querySelectorAll("#geo-map [data-location]")].map(x=>x.dataset.location).sort()}})()');
                const line=JSON.stringify(d);
                if(line.length<=2500&&[...line].every(c=>c.charCodeAt(0)>=32&&c.charCodeAt(0)<=126))console.log("P5_BROWSER_MAP_DIAGNOSTIC "+line);
                throw e;
            }
        }
        const renderedSelected=keys=>'document.getElementById("geo-basemap").dataset.renderedSelected==='+JSON.stringify(JSON.stringify(keys.sort()));
        const gauteng=["Facility:FAC-01","Customer:CUS-01"];
        await choose("geo-province","Gauteng");
        await mapCheck('document.getElementById("geo-basemap").dataset.points==="2" && '+renderedKeys(gauteng)+' && document.querySelectorAll("#geo-nodes tr").length===2',"MAP_FILTER_RENDERED_IDS");
        await choose("geo-node","Facility:FAC-01");
        await mapCheck(renderedSelected(["Facility:FAC-01"])+' && '+renderedKeys(gauteng),"MAP_SELECTED_RENDERED_ID");
        // Rapid updates must converge on the latest filter, never an earlier worker snapshot.
        await evaluate('(()=>{const e=document.getElementById("geo-province");for(const v of ["Western Cape","Gauteng","Eastern Cape"]){e.value=v;e.dispatchEvent(new Event("change"));}return e.value})()');
        await mapCheck(renderedKeys(["Facility:NAT-FAC-001","Customer:NAT-CUS-001"])+' && '+renderedSelected([])+' && document.getElementById("geo-node").value==="" && document.querySelectorAll("#geo-nodes tr").length===2',"MAP_RAPID_FILTER_LATEST");
        await choose("geo-province","");
        const expectedKeys=await evaluate('fetch("/api/geography/W1").then(r=>r.json()).then(d=>d.nodes.filter(n=>Number.isFinite(n.latitude)&&Number.isFinite(n.longitude)).map(n=>n.kind+":"+n.id).sort())');
        need(expectedKeys.length===20,"MAP_EXPECTED_IDS");
        await mapCheck(renderedKeys(expectedKeys)+' && document.getElementById("geo-basemap").dataset.points==="20"',"MAP_RESTORE_ALL_IDS");
        const mapRevisionWrites=()=>evaluate('(()=>{const d=document.getElementById("geo-basemap").dataset;return [d.requestedRevision,d.submittedRevision,d.renderedRevision,d.pointWrites,d.lineWrites]})()');
        const beforeNoop=await mapRevisionWrites();
        need(beforeNoop.every(x=>typeof x==="string"&&/^\d+$/.test(x)),"MX_MEMORY_MAP_NOOP_COUNTERS");
        await evaluate('document.getElementById("geo-province").dispatchEvent(new Event("change"))');
        await mapCheck(renderedKeys(expectedKeys),"MX_MEMORY_MAP_NOOP_PARITY");
        need(JSON.stringify(await mapRevisionWrites())===JSON.stringify(beforeNoop),"MX_MEMORY_MAP_NOOP_WRITES");
        console.log("MX_MEMORY_MAP_NOOP_PASS");
        await evaluate('window.__retainedTowerCanvas=document.querySelector("#geo-basemap canvas")');
        await click("geo-refresh");await waitExpr(idle+' && document.querySelector("#geo-basemap canvas")===window.__retainedTowerCanvas',"MAP_REFRESH_RETAINS_RENDERER");
        await mapCheck(renderedKeys(expectedKeys),"MAP_REFRESH_RETAINS_FACTS");
        await evaluate('delete window.__retainedTowerCanvas');
        await click("geo-close-map");
        need(await evaluate('document.getElementById("geo-online-panel").hidden && !document.querySelector("#geo-basemap canvas") && !document.getElementById("geo-basemap").dataset.renderedKeys && document.querySelectorAll("#geo-map [data-location]").length===20'),"MAP_FALLBACK");
        console.log("P5_BROWSER_PASS O07_MAP_RENDERER");
        stage="MX06_PRIVATE_PREVIEW_BROWSER";
        // Test-only response substitution in disposable authenticated Chrome.
        // Real synthetic server returns 409; no private file or production bypass.
        const pilotBefore=await evaluate('fetch("/api/planning/W1").then(r=>r.json()).then(d=>JSON.stringify({plans:d.plans,orders:d.orders}))');
        await evaluate('document.getElementById("private-road-preview").open=true');
        await evaluate("(()=>{\n    window.__pilotFetch=window.fetch;window.__pilotMode=\"ok\";window.__pilotCalls=0;window.__pilotRelease=null;\n    window.fetch=(path,options)=>{\n        if(path!==\"/api/routing-preview/W1\")return window.__pilotFetch(path,options);\n        const q=JSON.parse(options.body);window.__pilotCalls++;\n        if(window.__pilotMode===\"unavailable\")return Promise.resolve(new Response(null,{status:409}));\n        const second=window.__pilotMode===\"gap\"?[28.0101,-26]:[28.01,-26];\n        const data={profile:q.profile,choice:q.choice,planBinding:\"a\".repeat(64),expiresUtc:new Date(Date.now()+(window.__pilotMode===\"expiry\"?4000:60000)).toISOString(),continuous:window.__pilotMode!==\"gap\",\n            comparisons:[{label:\"A → B → A\",metres:2700,seconds:300},{label:\"A → C → A\",metres:4500,seconds:450},{label:\"A → B → C → A\",metres:3900,seconds:390},{label:\"A → C → B → A\",metres:4700,seconds:500},{label:\"Separate returns (combined)\",metres:7200,seconds:750}],\n            legs:[{geometry:[[28,-26],[28.01,-26]],cumulativeMm:[0,1200000]},{geometry:[second,window.__pilotMode===\"reversal\"?[28.005,-26]:[28.01,-26.01],[28,-26]],cumulativeMm:[0,500000,1500000]}]};\n        if(window.__pilotMode===\"mismatch\")data.profile=1-q.profile;\n        const response=new Response(JSON.stringify(data),{status:200,headers:{\"content-type\":\"application/json\",\"cache-control\":\"no-store\"}});\n        return window.__pilotMode===\"hold\"?new Promise(resolve=>{window.__pilotRelease=()=>resolve(response)}):Promise.resolve(response);\n    };\n})()");
        const pilotEmpty='document.getElementById("pilot-result").hidden&&document.getElementById("pilot-comparisons").children.length===0&&document.getElementById("pilot-geometry").children.length===0&&document.getElementById("pilot-position").disabled';
        const pilotVisible='!document.getElementById("pilot-result").hidden&&document.querySelectorAll("#pilot-comparisons tr").length===5&&document.querySelectorAll("#pilot-geometry polyline").length===2';
        const pilotRights=()=>evaluate('(()=>{const e=document.getElementById("pilot-rights");e.checked=true;e.dispatchEvent(new Event("change"))})()');
        try{
            await click("pilot-load");await waitExpr(idle+" && "+pilotEmpty,"PILOT_RIGHTS_EMPTY");
            need(await evaluate('window.__pilotCalls===0&&document.getElementById("pilot-status").textContent.includes("Confirm")'),"PILOT_RIGHTS_NO_REQUEST");
            await pilotRights();await click("pilot-load");await waitExpr(idle+" && "+pilotVisible,"PILOT_RENDER");
            need(await evaluate('document.querySelector("#pilot-comparisons tr td:nth-child(2)").textContent==="2.700"&&document.querySelector("#pilot-comparisons tr:last-child td:nth-child(3)").textContent==="12.50"&&document.querySelector("#pilot-geometry [data-pilot-marker]")&&document.getElementById("pilot-result").textContent.includes("CC BY-SA 4.0")'),"PILOT_RENDER_FACTS");
            await evaluate('(()=>{const e=document.getElementById("pilot-position");e.value="500";e.dispatchEvent(new Event("input"))})()');
            need(await evaluate('document.getElementById("pilot-movement").textContent.includes("1.350 / 2.700 km")&&document.querySelectorAll("#pilot-geometry [data-pilot-marker]").length===1'),"PILOT_MOVEMENT");
            await evaluate('window.__pilotMode="gap"');await click("pilot-load");await waitExpr(idle+" && "+pilotVisible,"PILOT_GAP_RENDER");
            need(await evaluate('document.getElementById("pilot-position").disabled&&!document.querySelector("#pilot-geometry [data-pilot-marker]")&&document.getElementById("pilot-movement").textContent.includes("no connector invented")'),"PILOT_GAP_HOLD");
            await evaluate('window.__pilotMode="reversal"');await click("pilot-load");await waitExpr(idle+" && "+pilotVisible,"PILOT_REVERSAL_RENDER");
            need(await evaluate('document.getElementById("pilot-position").disabled&&!document.querySelector("#pilot-geometry [data-pilot-marker]")&&document.getElementById("pilot-movement").textContent.includes("Immediate retrace")'),"PILOT_REVERSAL_HOLD");
            console.log("MX06_PRIVATE_PREVIEW_STOP_JOIN_PASS cases=1 response=synthetic");
            await evaluate('window.__pilotMode="mismatch"');await click("pilot-load");await waitExpr(idle+" && "+pilotEmpty,"PILOT_MISMATCH_CLEAR");
            await evaluate('window.__pilotMode="unavailable"');await click("pilot-load");await waitExpr(idle+" && "+pilotEmpty,"PILOT_UNAVAILABLE_CLEAR");
            await evaluate('window.__pilotMode="hold"');await click("pilot-load");await waitExpr('typeof window.__pilotRelease==="function"',"PILOT_DELAYED_REQUEST");
            await evaluate('document.getElementById("private-road-preview").open=false');await waitExpr(pilotEmpty,"PILOT_DISCLOSURE_CLEAR");
            await evaluate('window.__pilotRelease()');await waitExpr(idle+" && "+pilotEmpty,"PILOT_DELAYED_NO_REPOPULATION");
            await evaluate('document.getElementById("private-road-preview").open=true;window.__pilotMode="expiry"');await pilotRights();await click("pilot-load");
            await waitExpr(idle+" && "+pilotVisible,"PILOT_EXPIRY_RENDER");await waitExpr(pilotEmpty+' && document.getElementById("pilot-status").textContent.includes("expired")',"PILOT_EXPIRY_CLEAR");
            await evaluate('window.__pilotMode="ok"');await click("pilot-load");await waitExpr(idle+" && "+pilotVisible,"PILOT_NAV_RENDER");
            await screen("overview");await waitExpr(pilotEmpty+' && !document.getElementById("pilot-rights").checked',"PILOT_NAV_CLEAR");await screen("intelligence");
            need(await evaluate('fetch("/api/planning/W1").then(r=>r.json()).then(d=>JSON.stringify({plans:d.plans,orders:d.orders}))')===pilotBefore,"PILOT_NO_OPERATIONAL_MUTATION");
            console.log("MX06_PRIVATE_PREVIEW_BROWSER_PASS groups=9 response=synthetic");
        }finally{
            await evaluate('(()=>{window.fetch=window.__pilotFetch;delete window.__pilotFetch;delete window.__pilotMode;delete window.__pilotCalls;delete window.__pilotRelease;document.getElementById("private-road-preview").open=false;const e=document.getElementById("pilot-rights");e.checked=false;e.dispatchEvent(new Event("change"))})()');
        }

        stage="O03_OPTIMISATION_COMPARISON_EXPORT";
        // Assisted path is an additional read-only check; keep the original E1 segment unchanged.
        need(await evaluate('!document.getElementById("opt-prepare").disabled && document.getElementById("opt-results").hidden'),"PINNACLE_PREPARE_READY");
        const draftBefore=await evaluate('fetch("/api/planning/W1").then(r=>r.json()).then(d=>JSON.stringify({plans:d.plans,orders:d.orders}))');
        // New automation contract: use real read-only responses except explicit failure injection.
        stage="MX03_ASSISTED_PREPARATION";
        const originalRate=await evaluate('document.getElementById("opt-rate").value');
        need(await evaluate('!document.getElementById("opt-assisted").checked'),"MX03_DEFAULT_MANUAL");
        await evaluate('(()=>{window.__draftFetch=window.fetch;window.__draftCalls=[];window.__draftMode="hold";window.__draftRelease=null;window.__draftHiddenAtSecond=false;window.fetch=(path,options)=>{if(path!=="/api/optimise/W1/preview")return window.__draftFetch(path,options);window.__draftCalls.push(JSON.parse(options.body));if(window.__draftCalls.length===2)window.__draftHiddenAtSecond=document.getElementById("opt-results").hidden;if(window.__draftMode==="fail")return Promise.resolve(new Response(null,{status:503}));if(window.__draftMode==="deny")return Promise.resolve(new Response(null,{status:403}));const hold=window.__draftMode==="hold";return window.__draftFetch(path,options).then(r=>hold?new Promise(resolve=>{window.__draftRelease=()=>resolve(r)}):r)}})()');
        try{
            await evaluate('(()=>{const e=document.getElementById("opt-assisted"),rate=document.getElementById("opt-rate");e.checked=true;e.dispatchEvent(new Event("change"));for(const v of ["33","34","35"]){rate.value=v;rate.dispatchEvent(new Event("input"));}})()');
            await waitExpr('window.__draftCalls.length===1 && typeof window.__draftRelease==="function"',"MX03_COALESCED");
            need(await evaluate('window.__draftCalls[0].litresPer100===35 && document.getElementById("opt-results").hidden'),"MX03_LATEST_INPUT");
            await evaluate('(()=>{window.__draftMode="normal";const rate=document.getElementById("opt-rate");rate.value="36";rate.dispatchEvent(new Event("input"));window.__draftRelease()})()');
            await waitExpr(idle+' && window.__draftCalls.length===2 && !document.getElementById("opt-results").hidden',"MX03_REPLACED_STALE");
            need(await evaluate('window.__draftHiddenAtSecond && window.__draftCalls[1].litresPer100===36 && !document.getElementById("opt-confirm").checked && document.getElementById("opt-publish").disabled'),"MX03_STALE_NOT_RENDERED");
            await click("read");
            await waitExpr(idle+' && window.__draftCalls.length===3 && !document.getElementById("opt-results").hidden',"MX03_REFRESH_PREPARED");
            await evaluate('(()=>{window.__draftMode="hold";window.__draftRelease=null;const rate=document.getElementById("opt-rate");rate.value="37";rate.dispatchEvent(new Event("input"))})()');
            await waitExpr('window.__draftCalls.length===4 && typeof window.__draftRelease==="function"',"MX03_VIEW_PENDING");
            await screen("analytics");await evaluate('window.__draftMode="normal";window.__draftRelease()');
            await waitExpr(idle+' && document.getElementById("opt-results").hidden',"MX03_VIEW_DISCARDED");
            need(await evaluate('window.__draftCalls.length===4 && document.getElementById("opt-publish").disabled'),"MX03_VIEW_NO_REPLAY");
            await evaluate('window.__draftMode="fail"');await screen("intelligence");
            await waitExpr(idle+' && window.__draftCalls.length===5 && !document.getElementById("opt-assisted").checked && document.getElementById("opt-feedback").textContent.includes("Assisted preparation paused")',"MX03_UNKNOWN_STOPS");
            await sleep(350);need(await evaluate('window.__draftCalls.length===5 && document.getElementById("opt-results").hidden'),"MX03_UNKNOWN_NO_RETRY");
            await evaluate('(()=>{window.__draftMode="deny";const e=document.getElementById("opt-assisted");e.checked=true;e.dispatchEvent(new Event("change"))})()');
            await waitExpr(idle+' && window.__draftCalls.length===6 && '+visible("forbidden")+' && !document.getElementById("opt-assisted").checked && document.getElementById("opt-results").hidden',"MX03_ACCESS_LOSS");
            await click("check-access");await waitExpr(idle+' && '+screenIs("intelligence"),"MX03_ACCESS_RECOVERED");
            need(await evaluate('window.__draftCalls.length===6 && !document.getElementById("opt-assisted").checked && document.getElementById("opt-publish").disabled'),"MX03_ACCESS_NO_REPLAY");
        }finally{
            await evaluate('(()=>{window.fetch=window.__draftFetch;delete window.__draftFetch;delete window.__draftCalls;delete window.__draftMode;delete window.__draftRelease;delete window.__draftHiddenAtSecond;const e=document.getElementById("opt-assisted");e.checked=false;e.dispatchEvent(new Event("change"));const rate=document.getElementById("opt-rate");rate.value='+JSON.stringify(originalRate)+';rate.dispatchEvent(new Event("input"))})()');
        }
        need(await evaluate('fetch("/api/planning/W1").then(r=>r.json()).then(d=>JSON.stringify({plans:d.plans,orders:d.orders}))')===draftBefore,"MX03_NO_MATERIAL_WRITE");
        console.log("MX03_ASSISTED_PREPARATION_PASS");
        stage="O03_OPTIMISATION_COMPARISON_EXPORT";
        const directBefore=await evaluate('Promise.all(["/api/planning/W1","/api/simulation/W1"].map(p=>fetch(p,{cache:"no-store"}).then(r=>r.json()))).then(d=>JSON.stringify(d))');
        const directExpected=await evaluate('fetch("/api/planning/W1",{cache:"no-store"}).then(r=>r.json()).then(d=>{const o=d.orders.filter(x=>x.status==="Reserved"&&x.cases>x.allocated&&Number.isFinite(Date.parse(x.windowStart))&&Number.isFinite(Date.parse(x.windowEnd))&&Date.parse(x.windowEnd)>Date.parse(x.windowStart));return {start:new Date(Math.min(...o.map(x=>Date.parse(x.windowStart)))).toISOString(),end:new Date(Math.max(...o.map(x=>Date.parse(x.windowEnd)))).toISOString(),litresPer100:Number(document.getElementById("opt-rate").value),priceCents:Math.round(Number(document.getElementById("opt-price").value)*100)}})');
        await evaluate('window.__directFetch=window.fetch;window.__directRequests=[];window.fetch=(path,options)=>{if(path==="/api/optimise/W1/preview")window.__directRequests.push(JSON.parse(options.body));return window.__directFetch(path,options)}');
        const directTask=fullTask("T2_DIRECT_PREVIEW");
        let directRequests;
        try{
            await click("opt-prepare");directTask.actions++;
            await waitExpr(idle+' && !document.getElementById("opt-results").hidden && !document.getElementById("opt-export").disabled',"PINNACLE_PREPARE_READ_ONLY");
            taskEnd(directTask);
            directRequests=await evaluate('window.__directRequests');
        }finally{await evaluate('window.fetch=window.__directFetch;delete window.__directFetch;delete window.__directRequests')}
        need(Array.isArray(directRequests)&&directRequests.length===1&&Object.keys(directExpected).every(k=>directRequests[0][k]===directExpected[k]),"DIRECT_PREVIEW_INPUT_ORACLE");
        const stamp=v=>v.slice(0,16).replace("T"," ");
        const basis="Basis: "+stamp(directExpected.start)+" to "+stamp(directExpected.end)+" UTC · "+directExpected.litresPer100+" L/100 km · R"+(directExpected.priceCents/100).toFixed(2)+"/L (scenario).";
        need(await evaluate('!document.getElementById("opt-config").open&&document.getElementById("opt-decision-detail").textContent.includes('+JSON.stringify(basis)+')&&document.getElementById("opt-decision-detail").getClientRects().length>0'),"DIRECT_PREVIEW_VISIBLE_BASIS");
        need(await evaluate('!document.getElementById("opt-confirm").checked && document.getElementById("opt-publish").disabled'),"PINNACLE_PREPARE_EXPLICIT_APPROVAL");
        need(await evaluate('fetch("/api/planning/W1").then(r=>r.json()).then(d=>JSON.stringify({plans:d.plans,orders:d.orders}))')===draftBefore,"PINNACLE_PREPARE_NO_MUTATION");
        need(await evaluate('Promise.all(["/api/planning/W1","/api/simulation/W1"].map(p=>fetch(p,{cache:"no-store"}).then(r=>r.json()))).then(d=>JSON.stringify(d))')===directBefore,"DIRECT_PREVIEW_READ_ONLY");
        taskReceipt(directTask);
        need(await evaluate('(()=>{const e=document.getElementById("opt-start");e.dispatchEvent(new Event("input"));return document.getElementById("opt-results").hidden&&document.getElementById("opt-publish").disabled&&!document.getElementById("opt-confirm").checked})()'),"PINNACLE_PREPARE_INPUT_INVALIDATION");
        need(await evaluate('document.getElementById("opt-decision-detail").textContent===""'),"DIRECT_PREVIEW_BASIS_CLEARED");
        const e1PreviewStart=performance.now();
        need(await evaluate('document.getElementById("opt-results").hidden && document.getElementById("opt-step-demand").getAttribute("aria-current")==="step"'),"OP_OPT_INITIAL_STEP");
        need(await evaluate('(async()=>{const d=await fetch("/api/planning/W1").then(r=>r.json());const o=d.orders[0];const local=s=>{const x=new Date(s);return new Date(x.getTime()-x.getTimezoneOffset()*60000).toISOString().slice(0,16)};document.getElementById("opt-start").value=local(o.windowStart);document.getElementById("opt-end").value=local(o.windowEnd);return true})()'),"OP_HORIZON");
        await click("opt-preview");await waitExpr(idle+' && !document.getElementById("opt-export").disabled && !document.getElementById("opt-visual").hidden',"OP_OPT_PREVIEW");
        e1Metric("prepare_publish","horizon_and_preview",e1PreviewStart,1,2);
        await screen("planning");await evaluate('window.scrollTo(0,0)');
        const comparisonLayout=await evaluate('(()=>{const cards=document.getElementById("opt-strategy-cards"),settings=document.getElementById("opt-config"),assisted=document.getElementById("opt-assisted");return {configClosed:!settings.open,toolbarCorrect:document.getElementById("workspace-toolbar").parentElement.id==="planning-toolbar-slot",cardsTop:cards.getBoundingClientRect().top,viewportHeight:innerHeight,assistedVisible:assisted.checkVisibility(),resultsVisible:!document.getElementById("opt-results").hidden}})()');
        console.log("MX03_COMPARISON_LAYOUT "+JSON.stringify(comparisonLayout));
        // Capture even when the existing first-view assertion fails; never relax its threshold.
        await visualEvidence("planning-comparison-1366x768");
        need(comparisonLayout.configClosed&&comparisonLayout.toolbarCorrect&&comparisonLayout.cardsTop<comparisonLayout.viewportHeight-100,"OP_COMPARISON_FIRST_VIEW");
        need(comparisonLayout.cardsTop<=640,"OP_COMPARISON_DECISION_HEADROOM");
        need(await evaluate('(()=>{const status=document.getElementById("opt-feedback"),basis=document.getElementById("opt-decision-detail"),cards=document.getElementById("opt-strategy-cards");return status.textContent.startsWith("Preview only.")&&status.textContent.includes("not a road route")&&basis.textContent.includes(" UTC · ")&&basis.textContent.includes("not actual savings")&&status.getBoundingClientRect().height>0&&basis.getBoundingClientRect().bottom<=cards.getBoundingClientRect().top&&document.documentElement.scrollWidth<=innerWidth+2})()'),"OP_COMPARISON_DISCLOSURES_RETAINED");
        need(!comparisonLayout.assistedVisible&&comparisonLayout.resultsVisible,"MX03_SETTINGS_PROGRESSIVE_DISCLOSURE");await command("Emulation.setDeviceMetricsOverride",{width:760,height:768,deviceScaleFactor:1,mobile:false});await evaluate('document.getElementById("screen-title").scrollIntoView({block:"start"})');await visualEvidence("planning-comparison-760x768");await command("Emulation.setDeviceMetricsOverride",{width:1366,height:768,deviceScaleFactor:1,mobile:false});await evaluate('window.scrollTo(0,0)');
        need(await evaluate('document.getElementById("opt-decision-title").textContent==="Comparable fuel estimates are equal" && document.getElementById("opt-decision-detail").textContent.includes("not actual savings")'),"OP_COMPARABLE_DECISION");
        need(await evaluate('(()=>{const d=document.getElementById("opt-decision-title"),c=document.getElementById("opt-strategy-cards"),rows=[...document.querySelectorAll("#opt-trips tr[data-order]")];return d.getBoundingClientRect().top<c.getBoundingClientRect().top&&rows.length>0&&rows.every(r=>r.cells[0].title===r.dataset.order&&r.cells[0].textContent.includes(r.dataset.order.slice(0,8))&&r.cells[1].textContent.includes(r.dataset.vehicle)&&r.cells[2].textContent.includes(r.dataset.driver))})()'),"OP_DECISION_AND_ALLOCATION_KEYS");
        need(await evaluate('!document.getElementById("opt-evidence").open && !document.getElementById("opt-open-allocation").disabled && !document.getElementById("opt-confirm").checked'),"OP_COMPARISON_PROGRESSIVE_EVIDENCE");
        await click("opt-open-allocation");need(await evaluate('document.activeElement.id==="opt-allocation-title" && !document.getElementById("opt-confirm").checked && document.getElementById("opt-publish").disabled'),"OP_ALLOCATION_REVIEW_FOCUS");
        await evaluate('document.getElementById("opt-evidence").open=true');need(await evaluate('document.getElementById("opt-comparison").getBoundingClientRect().height>0 && document.getElementById("opt-visual").getBoundingClientRect().height>0'),"OP_COMPARISON_EVIDENCE_RETAINED");await evaluate('document.getElementById("opt-evidence").open=false');
        await evaluate('document.getElementById("opt-decision-title").scrollIntoView({block:"start"})');need(await evaluate('(()=>{const n=document.getElementById("workspace-nav").getBoundingClientRect();return n.top>=0&&n.top<innerHeight&&getComputedStyle(document.querySelector(".sidebar")).position==="sticky"})()'),"OP_PERSISTENT_NAVIGATION");await visualEvidence("planning-decision-1366x768");await screen("intelligence");
        need(await evaluate('!document.getElementById("opt-results").hidden && document.querySelectorAll("#opt-strategy-cards article").length===2 && document.getElementById("opt-step-review").getAttribute("aria-current")==="step"'),"OP_OPT_REVIEW_STEP");
        const comparison=await csv("opt-export");
        need(typeof comparison==="string"&&comparison.includes('"baseline"')&&comparison.includes('"optimised"')&&comparison.trim().split(/\r?\n/).length===35,"OP_OPT_CSV");
        need(await evaluate('document.getElementById("opt-publish").disabled && !document.getElementById("opt-confirm").checked'),"OP_EXPLICIT_APPROVAL");
        await choose("opt-strategy","baseline");await evaluate('(()=>{const e=document.getElementById("opt-confirm");e.checked=true;e.dispatchEvent(new Event("change"));})()');await choose("opt-strategy","optimised");
        need(await evaluate('document.getElementById("opt-publish").disabled && !document.getElementById("opt-confirm").checked'),"OP_STRATEGY_RECONFIRM");
        await evaluate('(()=>{const e=document.getElementById("opt-confirm");e.checked=true;e.dispatchEvent(new Event("change"));})()');
        // E5-05: exercise an actual assisted draft including unserved demand, reload and approval loss.
        stage="MX03_INTEGRATED_ASSISTED";
        const integratedInputs=await evaluate('["opt-start","opt-end","opt-rate","opt-price"].map(id=>document.getElementById(id).value)');
        const facts=async()=>evaluate('Promise.all(["/api/planning/W1","/api/simulation/W1","/api/analytics/W1"].map(p=>fetch(p,{cache:"no-store"}).then(r=>r.json()))).then(([p,s,a])=>JSON.stringify([p.orders,p.plans,s.tick,s.ready,s.journeys,s.multiRoutes,a.stock,a.costVersions]))');
        const beforeApproval=await facts();
        const setAssistedInputs=async values=>evaluate('(()=>{const values='+JSON.stringify(values)+';["opt-start","opt-end","opt-rate","opt-price"].forEach((id,i)=>{const e=document.getElementById(id);e.value=values[i];e.dispatchEvent(new Event("input"))});const toggle=document.getElementById("opt-assisted");toggle.checked=true;toggle.dispatchEvent(new Event("change"))})()');
        // A one-minute horizon before reserved windows must leave demand unserved.
        const outside=await evaluate('(()=>{const start=new Date(document.getElementById("opt-start").value);start.setMinutes(start.getMinutes()-60);const end=new Date(start.getTime()+60000);const local=x=>new Date(x.getTime()-x.getTimezoneOffset()*60000).toISOString().slice(0,16);return [local(start),local(end),document.getElementById("opt-rate").value,document.getElementById("opt-price").value]})()');
        await setAssistedInputs(outside);
        await waitExpr(idle+' && !document.getElementById("opt-results").hidden && document.getElementById("opt-feedback").textContent.startsWith("Preview only.")',"MX03_UNSERVED_PREVIEW");
        need(await evaluate('fetch("/api/geography/W1").then(r=>r.json()).then(d=>{const total=d.demand.reduce((n,o)=>n+o.cases,0);return total===360&&[...document.querySelectorAll("#opt-strategy-cards article strong")].every(e=>e.textContent==="0 / "+total+" cases served")&&document.querySelectorAll("#opt-unserved tr").length===d.demand.length&&document.getElementById("opt-publish").disabled&&!document.getElementById("opt-confirm").checked})'),"MX03_UNSERVED_ORACLE");
        need(await facts()===beforeApproval,"MX03_UNSERVED_NO_MUTATION");
        await setAssistedInputs(integratedInputs);
        await waitExpr(idle+' && !document.getElementById("opt-results").hidden && !document.getElementById("opt-confirm").disabled',"MX03_FEASIBLE_ASSISTED");
        await evaluate('(()=>{const e=document.getElementById("opt-confirm");e.checked=true;e.dispatchEvent(new Event("change"))})()');
        need(await facts()===beforeApproval,"MX03_APPROVAL_NO_MUTATION");
        need(await evaluate(mxShell,"MX03_DRAFT_PRE_RELOAD_EVALUATION"),"MX03_DRAFT_PRE_RELOAD_SHELL");
        const draftReload=loads;await command("Page.reload",{ignoreCache:true});await until(()=>loads>draftReload,"MX03_DRAFT_RELOAD");
        await waitExpr(screenIs("intelligence")+' && '+idle+' && !document.getElementById("opt-prepare").disabled',"MX03_DRAFT_RELOAD_READY");
        await captureMxShell();
        need(await evaluate('!document.getElementById("opt-assisted").checked && !document.getElementById("opt-confirm").checked && document.getElementById("opt-results").hidden && document.getElementById("opt-publish").disabled'),"MX03_RESTART_DISCARDS_APPROVAL");
        need(await facts()===beforeApproval,"MX03_RESTART_NO_MUTATION");
        await evaluate('document.getElementById("tower-planning").open=true');
        const publishTask=fullTask("T2_PREPARE_PUBLISH");
        await setAssistedInputs(integratedInputs);
        await waitExpr(idle+' && !document.getElementById("opt-results").hidden && !document.getElementById("opt-confirm").disabled',"MX03_RESTART_NEW_DRAFT");
        publishTask.actions++;publishTask.fields+=4;publishTask.assignments+=4;
        need(await evaluate('!document.getElementById("opt-confirm").checked && document.getElementById("opt-publish").disabled'),"MX03_RESTART_EXPLICIT_REAPPROVAL");
        await evaluate('(()=>{const e=document.getElementById("opt-confirm");e.checked=true;e.dispatchEvent(new Event("change"))})()');
        publishTask.actions++;publishTask.approvals++;
        await evaluate('window.__mxPublishFetch=window.fetch;window.__mxPublishBody=null;window.__mxPublishCount=0;window.fetch=(path,options)=>{if(path==="/api/optimise/W1/publish"){window.__mxPublishBody=options.body;window.__mxPublishCount++;}return window.__mxPublishFetch(path,options)}');
        stage="O03_OPTIMISATION_COMPARISON_EXPORT";
        const e1PublishStart=performance.now();
        need(await evaluate('document.getElementById("opt-step-publish").getAttribute("aria-current")==="step" && !document.getElementById("opt-publish").disabled'),"OP_OPT_APPROVAL_STEP");
        await click("opt-publish");await waitExpr(idle+' && '+text("opt-feedback","Selected plans published."),"OP_PUBLISHED");
        publishTask.actions++;taskEnd(publishTask);
        need(await evaluate('fetch("/api/planning/W1").then(r=>r.json()).then(d=>d.plans.length===16&&d.plans.reduce((n,p)=>n+p.cases,0)===360)'),"OP_PUBLICATION_PARITY");
        e1Metric("prepare_publish","approved_publish_to_oracle",e1PublishStart,1,0);
        stage="MX03_INTEGRATED_PUBLICATION";
        const committedBody=await evaluate('window.__mxPublishBody');
        need(typeof committedBody==="string"&&await evaluate('window.__mxPublishCount===1'),"MX03_SINGLE_EXPLICIT_PUBLICATION");
        need(await evaluate('Promise.all(["/api/planning/W1","/api/simulation/W1"].map(p=>fetch(p,{cache:"no-store"}).then(r=>r.json()))).then(([p,s])=>p.orders.length===16&&p.plans.length===16&&p.plans.reduce((n,x)=>n+x.cases,0)===360&&p.orders.every(o=>p.plans.filter(x=>x.order===o.id).reduce((n,x)=>n+x.cases,0)===o.allocated&&o.allocated===o.cases)&&s.journeys.length===0&&s.multiRoutes.length===0)'),"FULL_TASK_PUBLICATION_ORACLE");
        taskReceipt(publishTask);
        await evaluate('window.fetch=window.__mxPublishFetch;delete window.__mxPublishFetch;delete window.__mxPublishBody;delete window.__mxPublishCount');
        const committedFacts=await facts();
        need(await evaluate(mxShell,"MX03_COMMITTED_PRE_RELOAD_EVALUATION"),"MX03_COMMITTED_PRE_RELOAD_SHELL");
        const committedReload=loads;await command("Page.reload",{ignoreCache:true});await until(()=>loads>committedReload,"MX03_COMMITTED_RELOAD");
        await waitExpr(screenIs("intelligence")+' && '+idle+' && document.getElementById("planning-published").textContent==="16"',"MX03_COMMITTED_RELOAD_READY");
        await captureMxShell();
        need(await facts()===committedFacts,"MX03_COMMITTED_RESTART_PARITY");
        const repeat=await evaluate('(async()=>{const t=await fetch("/csrf",{cache:"no-store"}).then(r=>r.json());const r=await fetch("/api/optimise/W1/publish",{method:"POST",headers:{"Content-Type":"application/json","X-Lap-CSRF":t.token},body:'+JSON.stringify(committedBody)+'});return {status:r.status,outcome:(await r.json()).outcome}})()');
        need(repeat.status===409&&repeat.outcome==="candidate_changed","MX03_DUPLICATE_PUBLICATION_REJECTED");
        need(await facts()===committedFacts,"MX03_DUPLICATE_NO_MUTATION");
        console.log("MX03_INTEGRATED_ASSISTED_PASS");
        stage="O03_OPTIMISATION_COMPARISON_EXPORT";
        console.log("P5_BROWSER_PASS O03_OPTIMISATION_COMPARISON_EXPORT");
        stage="O04_PACING";
        need(await evaluate('document.getElementById("committed-departure-queue").parentElement.id==="tower-departure-slot"'),"OP_TOWER_DEPARTURE_QUEUE");
        await screen("planning");
        need(await evaluate('document.getElementById("committed-departure-queue").parentElement.id==="planning-departure-slot"'),"OP_PLANNING_DEPARTURE_QUEUE");
        need(await evaluate('document.getElementById("tower-planning").parentElement.id==="planning-intelligence-slot" && document.getElementById("tower-planning").open'),"OP_PLANNING_INTEGRATED");
        need(await evaluate('!document.getElementById("planning-records").open && !document.getElementById("planning-execution-details").open'),"OP_PLANNING_SECONDARY_CLOSED");
        await evaluate('document.getElementById("planning-records").open=true');
        await evaluate('(()=>{const e=document.getElementById("planning-order-search");e.value="no-matching-order-xyz";e.dispatchEvent(new Event("input"));})()');
        need(await evaluate('document.getElementById("planning-order-scope-status").textContent.startsWith("0 of 16") && document.querySelector("#planning-orders td").textContent==="No matching records" && document.getElementById("planning-published").textContent==="16"'),"OP_ORDER_FILTER_INDEPENDENCE");
        await evaluate('(()=>{const e=document.getElementById("planning-order-search");e.value="";e.dispatchEvent(new Event("input"));document.getElementById("planning-records").open=false;})()');
        const readyAssignment=await evaluate('document.getElementById("opt-ready").options[1]?.value');need(typeof readyAssignment==="string"&&readyAssignment.startsWith("single:"),"OP_COMMITTED_QUEUE");
        const departureBefore=await evaluate('fetch("/api/simulation/W1").then(r=>r.json()).then(d=>JSON.stringify({tick:d.tick,ready:d.ready,journeys:d.journeys,multiRoutes:d.multiRoutes}))');
        await choose("opt-ready",readyAssignment);
        need(await evaluate('fetch("/api/simulation/W1").then(r=>r.json()).then(d=>{const p=d.ready.find(x=>x.plan===document.getElementById("opt-ready").value.slice(7)),t=document.getElementById("opt-ready-context").textContent;return !!p&&t.includes(p.vehicle)&&t.includes(p.driver)&&t.includes(p.customer)&&t.includes(p.cases+" planned cases")})'),"PINNACLE_DEPARTURE_QUEUE_FACTS");
        await click("opt-open-ready");await waitExpr(screenIs("simulation")+' && '+idle+' && !document.getElementById("sim-start").disabled',"OP_JOURNEY_READY");
        need(await evaluate('document.getElementById("sim-ready").value==='+JSON.stringify(readyAssignment.slice(7))+' && !document.getElementById("sim-inspection").checked'),"OP_EXACT_DEPARTURE_CONTEXT");
        need(await evaluate('document.getElementById("sim-depart-context").textContent.includes(document.getElementById("sim-ready").value.slice(0,8)) && document.getElementById("sim-depart-context").textContent.includes("planned cases")'),"OP_DEPARTURE_REVIEW");
        need(await evaluate('fetch("/api/simulation/W1").then(r=>r.json()).then(d=>JSON.stringify({tick:d.tick,ready:d.ready,journeys:d.journeys,multiRoutes:d.multiRoutes}))')===departureBefore,"PINNACLE_DEPARTURE_REVIEW_NO_MUTATION");
        need(await evaluate('fetch("/api/simulation/W1").then(r=>r.json()).then(d=>{const p=d.ready.find(x=>x.plan===document.getElementById("sim-ready").value),t=document.getElementById("sim-depart-basis").textContent;return !!p&&t.includes(p.vehicle)&&t.includes(p.driver)&&t.includes(p.customer)&&!document.getElementById("sim-inspection").checked})'),"PINNACLE_DEPARTURE_EXACT_FACTS");
        const pacedPlan=await evaluate('document.getElementById("sim-ready").value');
        need(typeof pacedPlan==="string"&&pacedPlan.length===36,"OP_JOURNEY_ID");
        need(await evaluate('!document.getElementById("journey-pane-depart").hidden && document.getElementById("journey-pane-single").hidden && document.getElementById("journey-pane-multi").hidden'),"OP_DEPARTURE_FOCUSED");
        await evaluate('document.getElementById("sim-inspection").checked=true');await click("sim-start");
        await waitExpr(idle+' && '+text("sim-open","1")+' && document.querySelector("#sim-journeys").textContent.includes("Outbound")',"OP_JOURNEY_STARTED");
        need(await evaluate('!document.getElementById("journey-pane-single").hidden && document.getElementById("journey-pane-depart").hidden && document.getElementById("sim-journey").value==='+JSON.stringify(pacedPlan)), "OP_START_EXACT_FOCUSED");
        await evaluate('window.scrollTo(0,0)');need(await evaluate('document.getElementById("journey-pane-single").getBoundingClientRect().top<innerHeight-100 && document.getElementById("workspace-toolbar").parentElement.id==="simulation-toolbar-slot"'),"OP_JOURNEY_FIRST_VIEW");await visualEvidence("journey-single-1366x768");await command("Emulation.setDeviceMetricsOverride",{width:760,height:768,deviceScaleFactor:1,mobile:false});await evaluate('document.getElementById("screen-title").scrollIntoView({block:"start"})');await visualEvidence("journey-single-760x768");await command("Emulation.setDeviceMetricsOverride",{width:1366,height:768,deviceScaleFactor:1,mobile:false});await evaluate('window.scrollTo(0,0)');
        need(await evaluate('document.getElementById("sim-action-context").textContent.includes("Outbound") && document.getElementById("sim-reason").disabled===false && document.getElementById("sim-cases").disabled && document.getElementById("sim-replacement").disabled'),"OP_JOURNEY_CONTEXT_FIELDS");
        need(await evaluate('document.getElementById("sim-action-context").textContent.includes("Next scheduled milestone") && document.getElementById("sim-action-review").textContent.includes(document.getElementById("sim-journey").value.slice(0,8)) && document.getElementById("sim-action-review").textContent.includes("not committed")'),"OP_JOURNEY_MILESTONE_REVIEW");
        need(await evaluate('(()=>{const b=document.getElementById("sim-submit").getBoundingClientRect(),c=document.getElementById("sim-confirm").getBoundingClientRect();return b.bottom<=innerHeight&&c.top>=0&&c.bottom<=innerHeight})()'),"OP_JOURNEY_CONFIRMATION_FIRST_VIEW");
        need(await evaluate('(()=>{const r=document.getElementById("sim-reason"),c=document.getElementById("sim-confirm");c.checked=true;r.value="Draft review only";r.dispatchEvent(new Event("input"));const ok=!c.checked&&document.getElementById("sim-action-review").textContent.includes("Evidence entered");r.value="";r.dispatchEvent(new Event("input"));return ok})()'),"OP_JOURNEY_EDIT_RECONFIRM");
        for(const [speed,timeout] of [[1,76000],[10,14000],[60,7000]]){
            stage="O04_PACING_"+speed+"X";
            const before=Number(await evaluate('document.getElementById("sim-tick").textContent'));
            await choose("sim-speed",String(speed));await click("sim-run");
            const started=Date.now();
            await until(async()=>Number(await evaluate('document.getElementById("sim-tick").textContent'))>before&&await evaluate(idle),"OP_PACE_"+speed,timeout);
            await click("sim-pause");
            const elapsed=Date.now()-started;
            need(elapsed>=Math.floor(60000/speed)-1500,"OP_PACE_EARLY");
            const stopped=await evaluate('document.getElementById("sim-tick").textContent');
            await sleep(1200);need(await evaluate(text("sim-tick",stopped)),"OP_PAUSE_STABLE");
            const movement=await evaluate('fetch("/api/simulation/W1").then(r=>r.json()).then(d=>{const j=d.journeys.find(j=>j.plan==='+JSON.stringify(pacedPlan)+');return {tick:d.tick,moving:j?.telemetry?.movingMinutes,distance:j?.telemetry?.distanceMetres}})');
            need(movement.tick===Number(stopped)&&movement.moving===movement.tick&&movement.distance>0,"OP_PACING_MOVEMENT_PARITY");
        }
        stage="O04_TOWER_MOVEMENT";
        // Same committed journey and the same clock controls on the primary map.
        await screen("intelligence");
        await waitExpr('document.getElementById("clock-controls").parentElement.id==="tower-clock-slot" && document.getElementById("geo-basemap").dataset.points==="21"',"OP_TOWER_JOURNEY_OVERLAY");
        const e1JourneyStart=performance.now();
        await choose("tower-journey",pacedPlan);
        const towerJourney='(()=>{const x=JSON.parse(document.getElementById("geo-basemap").dataset.renderedJourney||"null");return x&&x.key==='+JSON.stringify(pacedPlan)+'&&x.tick===Number(document.getElementById("sim-tick").textContent)})()';
        await waitExpr(towerJourney,"OP_TOWER_JOURNEY_SELECTED");
        e1Metric("inspect_journey","select_to_rendered_position",e1JourneyStart,1,0);
        const towerBefore=Number(await evaluate('document.getElementById("sim-tick").textContent'));
        await choose("sim-speed","60");await click("sim-run");
        await until(async()=>Number(await evaluate('document.getElementById("sim-tick").textContent'))>towerBefore&&await evaluate(idle),"OP_TOWER_PACE",7000);
        await click("sim-pause");await waitExpr(towerJourney,"OP_TOWER_COMMITTED_MOVEMENT");
        need(await evaluate('document.getElementById("sim-clock-tick").textContent===document.getElementById("sim-tick").textContent&&document.getElementById("sim-clock-mode").textContent==="Paused" && document.querySelectorAll("#clock-controls").length===1'),"PINNACLE_COMMITTED_CLOCK_PARITY");
        need(await evaluate('document.getElementById("tower-context-detail").textContent.includes("Driver:") && document.getElementById("tower-context-detail").textContent.includes("Destination:")'),"OP_TOWER_JOURNEY_CONTEXT");
        need(await evaluate('fetch("/api/simulation/W1").then(r=>r.json()).then(d=>{const j=d.journeys.find(x=>x.plan===document.getElementById("tower-journey").value);return j&&!document.getElementById("tower-custody").hidden&&document.getElementById("tower-custody-remaining").textContent===String(j.dispatched-j.delivered-j.returned)&&document.getElementById("tower-custody-accepted").textContent===String(j.delivered)&&document.getElementById("tower-custody-returned").textContent===String(j.returned)})'),"OP_TOWER_CUSTODY_PARITY");
        need(await evaluate('!document.getElementById("tower-movement").hidden && !document.getElementById("tower-movement-progress").hidden && document.getElementById("tower-movement-progress").value>0 && document.getElementById("tower-movement-detail").textContent.includes("committed tick")'),"OP_TOWER_MOVEMENT_EVIDENCE");
        need(await evaluate('document.getElementById("tower-location-demand").hidden'),"OP_TOWER_LOCATION_HIDDEN_FOR_JOURNEY");
        need(await evaluate('document.getElementById("tower-focus-card").dataset.selection==="journey" && !document.getElementById("tower-journey-action").hidden && document.getElementById("tower-focus-card").getBoundingClientRect().top<document.getElementById("tower-exceptions").getBoundingClientRect().top&&!document.getElementById("tower-plan").classList.contains("primary")'),"OP_TOWER_JOURNEY_PRIORITY");
        await evaluate('window.scrollTo(0,0)');await visualEvidence("tower-active-1366x768");
        await click("tower-clear-selection");
        need(await evaluate('document.getElementById("tower-journey").value===""&&!document.getElementById("tower-context-detail").textContent.includes("Next scheduled milestone")'),"FULL_TASK_JOURNEY_START");
        const inspectionBefore=await evaluate('fetch("/api/simulation/W1",{cache:"no-store"}).then(r=>r.json()).then(d=>JSON.stringify(d))');
        const inspectTask=fullTask("T1_JOURNEY");
        const towerTask=fullTask("T1_TOWER");
        await choose("tower-journey",pacedPlan);inspectTask.actions++;towerTask.actions++;
        await waitExpr(towerJourney+' && document.getElementById("tower-context-detail").textContent.includes("Next scheduled milestone")',"FULL_TASK_JOURNEY_POSITION");
        taskEnd(towerTask);
        need(await evaluate('fetch("/api/simulation/W1",{cache:"no-store"}).then(r=>r.json()).then(d=>{const j=d.journeys.find(x=>x.plan==='+JSON.stringify(pacedPlan)+');const el=document.getElementById("tower-context-detail");return !!j&&document.getElementById("tower-journey").value===j.plan&&el.textContent.includes("Next scheduled milestone: virtual tick "+j.dueTick+" · "+Math.max(0,j.dueTick-d.tick)+" virtual min remaining")&&el.getClientRects().length>0&&!document.getElementById("tower-journey-action").disabled})'),"TOWER_MILESTONE_ORACLE");
        need(await evaluate('fetch("/api/simulation/W1",{cache:"no-store"}).then(r=>r.json()).then(d=>JSON.stringify(d))')===inspectionBefore,"TOWER_MILESTONE_READ_ONLY");
        taskReceipt(towerTask);
        const e1JourneyDeskStart=performance.now();
        // Setup focuses the already selected native control. All onward navigation
        // uses trusted Tab/Enter, with no committed command or confirmation.
        const journeyFactsBefore=await evaluate('fetch("/api/simulation/W1",{cache:"no-store"}).then(r=>r.json()).then(d=>JSON.stringify(d))');
        await evaluate('document.getElementById("tower-journey").focus()');
        need(await evaluate('document.activeElement.id==="tower-journey" && !!(document.getElementById("tower-journey").compareDocumentPosition(document.getElementById("tower-journey-action"))&Node.DOCUMENT_POSITION_FOLLOWING)'),"MX_DEMO_CONTEXT_DOM_ORDER");
        const contextTabs=await tabTo("tower-journey-action",4);
        inspectTask.focusSetup++;inspectTask.tabs=contextTabs;
        need(contextTabs>0&&contextTabs<=4,"MX_DEMO_CONTEXT_TAB_BUDGET");
        await evaluate('window.__demoTrusted=false;document.getElementById("tower-journey-action").addEventListener("click",e=>{window.__demoTrusted=e.isTrusted},{once:true})');
        await keyPress("Enter");await waitExpr(screenIs("simulation"),"OP_TOWER_CONTEXT_NAV");
        inspectTask.actions++;
        await waitExpr('document.getElementById("sim-action-context").textContent.includes("Next scheduled milestone")',"FULL_TASK_JOURNEY_MILESTONE");
        taskEnd(inspectTask);
        need(await evaluate('window.__demoTrusted===true'),"MX_DEMO_CONTEXT_TRUSTED_ACTIVATION");
        await evaluate('delete window.__demoTrusted');
        need(await evaluate('fetch("/api/simulation/W1",{cache:"no-store"}).then(r=>r.json()).then(d=>JSON.stringify(d))')===journeyFactsBefore,"MX_DEMO_CONTEXT_READ_ONLY");
        console.log("MX_DEMO_CONTEXT_KEYBOARD_PASS");
        need(await evaluate('document.getElementById("sim-journey").value==='+JSON.stringify(pacedPlan)+' && !document.getElementById("sim-confirm").checked'),"OP_TOWER_EXACT_JOURNEY");
        need(await evaluate('document.getElementById("board-moving").textContent==="1" && document.getElementById("board-paused").textContent==="0"'),"OP_BOARD_COMMITTED_COUNTS");
        e1Metric("inspect_journey","context_to_exact_journey_desk",e1JourneyDeskStart,1,0);
        need(await evaluate('fetch("/api/simulation/W1",{cache:"no-store"}).then(r=>r.json()).then(d=>{const j=d.journeys.find(x=>x.plan==='+JSON.stringify(pacedPlan)+');return !!j&&document.getElementById("sim-action-context").textContent.includes("virtual tick "+j.dueTick)})'),"FULL_TASK_JOURNEY_EXACT_MILESTONE");
        need(await evaluate('fetch("/api/simulation/W1",{cache:"no-store"}).then(r=>r.json()).then(d=>JSON.stringify(d))')===inspectionBefore,"FULL_TASK_JOURNEY_READ_ONLY");
        taskReceipt(inspectTask);
        stage="O04_HISTORY_REFRESH_PARITY";
        const mxFacts=()=>evaluate('fetch("/api/simulation/W1",{cache:"no-store"}).then(r=>r.json()).then(d=>JSON.stringify(d))',"MX01_SERVER_FACTS_EVALUATION");
        const mxBefore=await mxFacts();
        await evaluate('history.back()');await waitExpr(screenIs("intelligence")+' && document.getElementById("tower-journey").value==='+JSON.stringify(pacedPlan),"MX01_JOURNEY_BACK");
        await evaluate('history.forward()');await waitExpr(screenIs("simulation")+' && document.getElementById("sim-journey").value==='+JSON.stringify(pacedPlan),"MX01_JOURNEY_FORWARD");
        await click("sim-refresh");await waitExpr(idle+' && document.getElementById("sim-journey").value==='+JSON.stringify(pacedPlan)+' && document.getElementById("tower-journey").value==='+JSON.stringify(pacedPlan),"MX01_JOURNEY_REFRESH");
        need(await mxFacts()===mxBefore,"MX01_SERVER_READ_ONLY_PARITY");
        need(await evaluate(mxShell,"MX01_SHELL_READ_ONLY_EVALUATION"),"MX01_SHELL_READ_ONLY_PARITY");
        console.log("MX01_CONTEXT_CONTINUITY_PASS");
        stage="O04_REVERSE_SELECTION";
        // Clear the map's prior selection before explicit reverse-direction inspection.
        await screen("intelligence");await click("tower-clear-selection");
        need(await evaluate('document.getElementById("tower-journey").value===""'),"MX01_REVERSE_PRECONDITION");
        await screen("simulation");
        await evaluate('document.querySelector("#sim-journeys .journey-row-link").click()');
        need(await evaluate('document.getElementById("sim-journey").value==='+JSON.stringify(pacedPlan)+' && document.activeElement.id==="sim-journey" && !document.getElementById("sim-confirm").checked'),"OP_BOARD_EXACT_INSPECT");
        await screen("intelligence");await waitExpr(towerJourney,"MX01_BOARD_TO_TOWER_EXACT");
        need(await mxFacts()===mxBefore,"MX01_REVERSE_READ_ONLY");
        await screen("intelligence");await choose("sim-speed","60");await click("sim-run");await screen("analytics");
        need(await evaluate('document.getElementById("sim-pace-status").textContent.includes("left simulation view")'),"OP_NAV_STOP");
        console.log("P5_BROWSER_PASS O04_PACING_1X_10X_60X");
        stage="O05_COST_LOGOUT";
        await click("bi-view-cost");await evaluate('document.getElementById("bi-cost-details").open=true');
        await waitExpr(idle+' && !document.getElementById("bi-cost-save").disabled',"OP_COST_READY");
        await evaluate('document.getElementById("bi-duty").value="60";document.getElementById("bi-hourly").value="120";document.getElementById("bi-toll").value="50";document.getElementById("bi-reserve").value="1";document.getElementById("bi-recovery-cost").value="0";document.getElementById("bi-cost-confirm").checked=true');
        await click("bi-cost-save");await waitExpr(idle+' && document.getElementById("bi-cost-status").textContent.includes("recorded") && document.querySelectorAll("#bi-cost-versions tr").length===1',"OP_COST_SAVED");
        const costs=await csv("bi-export-costs");need(typeof costs==="string"&&costs.trim().split(/\r?\n/).length===2&&costs.includes('"120.00"')&&costs.includes('"0.00"'),"OP_COST_CSV");
        // Full reload retains the authorised route, never an uncommitted confirmation.
        const mxReload=loads;await command("Page.reload",{ignoreCache:true});await until(()=>loads>mxReload,"MX01_DEEP_LINK_RELOAD");
        await waitExpr(screenIs("analytics")+' && '+idle+' && !document.getElementById("bi-cost-confirm").checked && document.getElementById("bi-demand").textContent!=="—"',"MX01_DEEP_LINK_AUTHORISED");
        console.log("MX01_DEEP_LINK_PASS");
        // Delayed real snapshot + synthetic map denial while action is in flight.
        // No material command, no provider traffic; reauthorise and compare server facts.
        stage="MX02_REQUEST_ISOLATION";
        const requestFacts=await evaluate('fetch("/api/analytics/W1",{cache:"no-store"}).then(r=>r.json()).then(d=>JSON.stringify([d.tick,d.orders,d.trips,d.stock,d.costVersions]))');
        await evaluate('window.__mxOriginalFetch=window.fetch;window.__mxRelease=null;window.fetch=(path,options)=>path==="/api/analytics/W1"?window.__mxOriginalFetch(path,options).then(r=>new Promise(resolve=>{window.__mxRelease=()=>resolve(r)})):path==="/api/map/status"?Promise.resolve(new Response(null,{status:403})):window.__mxOriginalFetch(path,options)');
        try{
            await click("bi-refresh");await waitExpr('typeof window.__mxRelease==="function" && !('+idle+')',"MX02_DELAYED_SNAPSHOT");
            await evaluate('location.hash="#intelligence"');
            await waitExpr(visible("forbidden")+' && document.getElementById("protected").hidden',"MX02_MAP_DENIAL");
            await evaluate('window.__mxRelease()');
            await waitExpr(idle+' && '+visible("forbidden")+' && document.getElementById("bi-orders").children.length===0 && document.getElementById("bi-facility").options.length===0 && document.getElementById("status").textContent.includes("permission denied")',"MX02_STALE_SNAPSHOT_DISCARDED");
            need(await evaluate('["bi-paired-fuel","bi-recovery-outcome","bi-custody-outcome","bi-paired-rows"].every(id=>document.getElementById(id).children.length===0)&&document.getElementById("bi-paired-export").disabled&&document.getElementById("bi-paired-review").disabled'),"MX05_STALE_OUTCOMES_CLEARED");
        }finally{await evaluate('window.fetch=window.__mxOriginalFetch;delete window.__mxOriginalFetch;delete window.__mxRelease')}
        await click("check-access");
        await waitExpr(visible("protected")+' && '+idle,"MX02_REAUTHORISE");
        need(await evaluate('fetch("/api/analytics/W1",{cache:"no-store"}).then(r=>r.json()).then(d=>JSON.stringify([d.tick,d.orders,d.trips,d.stock,d.costVersions]))')===requestFacts,"MX02_SERVER_FACTS_UNCHANGED");
        await screen("analytics");await waitExpr(idle+' && document.getElementById("bi-demand").textContent!=="—"',"MX05_REAUTH_READY");
        await checkIntelligenceOracle("MX05_REAUTH_ORACLE",1);
        console.log("MX05_NORMAL_STALE_ORACLE_PASS");
        console.log("MX02_REQUEST_ISOLATION_PASS");
        // Non-destructive UI-only rollback rehearsal on the existing disposable server.
        // The older proven script is read from the immutable CI54 Git object, not a remote download.
        stage="MX02_UI_ROLLBACK";
        const rollbackRef="81eeea8d97ea4f40d6923f49fcc61a7ae44468eb:src/LaPioche.Recovery/web/ui.js";
        need(execFileSync("git",["rev-parse",rollbackRef],{encoding:"utf8"}).trim()==="c15182291f0b433ef4ed4377ebe77203662b0217","MX02_ROLLBACK_PIN");
        const oldUi=execFileSync("git",["show",rollbackRef],{encoding:"utf8",maxBuffer:1024*1024});
        await screen("analytics");
        const rollbackFacts=await evaluate('fetch("/api/analytics/W1",{cache:"no-store"}).then(r=>r.json()).then(d=>JSON.stringify([d.tick,d.orders,d.trips,d.stock,d.costVersions]))');
        await command("Network.setBlockedURLs",{urls:[origin+"/ui.js"]});
        try{
            const before=loads;await command("Page.reload",{ignoreCache:true});await until(()=>loads>before,"MX02_ROLLBACK_RELOAD");
            need(await evaluate('typeof createWorkspaceRequests==="function" && typeof workspaceProjections==="object" && typeof show==="undefined"'),"MX02_ROLLBACK_OLD_SCRIPT_ONLY");
            await evaluate(oldUi);
            await waitExpr(screenIs("analytics")+' && '+idle+' && document.getElementById("bi-demand").textContent!=="—"',"MX02_ROLLBACK_OLD_UI_READY");
            await screen("resources");await screen("analytics");
            need(await evaluate('fetch("/api/analytics/W1",{cache:"no-store"}).then(r=>r.json()).then(d=>JSON.stringify([d.tick,d.orders,d.trips,d.stock,d.costVersions]))')===rollbackFacts,"MX02_ROLLBACK_OLD_FACTS");
        }finally{await command("Network.setBlockedURLs",{urls:[]});}
        const restored=loads;await command("Page.reload",{ignoreCache:true});await until(()=>loads>restored,"MX02_ROLLBACK_RESTORE");
        await waitExpr(screenIs("analytics")+' && '+idle+' && document.getElementById("bi-demand").textContent!=="—"',"MX02_ROLLBACK_NEW_UI_READY");
        need(await evaluate('fetch("/api/analytics/W1",{cache:"no-store"}).then(r=>r.json()).then(d=>JSON.stringify([d.tick,d.orders,d.trips,d.stock,d.costVersions]))')===rollbackFacts,"MX02_ROLLBACK_NEW_FACTS");
        console.log("MX02_UI_ROLLBACK_PASS");
        await click("logout");await waitExpr(visible("signin")+' && document.getElementById("protected").hidden && document.getElementById("bi-orders").children.length===0 && document.getElementById("bi-facility").options.length===0 && document.getElementById("bi-lot").options.length===0 && document.getElementById("bi-export-orders").disabled && document.getElementById("geo-origin").options.length===0 && document.getElementById("geo-demand-rows").children.length===0 && document.getElementById("tower-journey").options.length===0 && document.getElementById("resource-facility").options.length===0 && document.getElementById("resource-export").disabled && document.getElementById("stock-filter-lot").options.length===0 && document.getElementById("geo-online-panel").hidden && !document.querySelector("#geo-basemap canvas")',"OP_LOGOUT_CLEAR");
        need(await evaluate('fetch("/api/analytics/W1",{cache:"no-store"}).then(r=>r.status)')===401,"OP_LOGOUT_DENIED");
        need(external===0&&exceptions===0,"OP_NETWORK_OR_JS_EXCEPTION");
        console.log("P5_BROWSER_PASS O05_COST_VERSION_AND_LOGOUT_CLEAR");
    }else{
    stage="B01_ANONYMOUS";
    await navigate();await waitExpr(visible("signin")+' && document.getElementById("protected").hidden',"ANONYMOUS");
    need(await evaluate('document.getElementById("state").textContent==="No local state read yet"'),"ANONYMOUS_DATA");pass("B01_ANONYMOUS_SHELL");
    stage="B02_LOGIN";
    await evaluate('document.getElementById("password").value="wrong-synthetic-password";document.getElementById("login").requestSubmit()');
    await waitExpr('document.getElementById("status").textContent.includes("Sign-in unsuccessful") && !document.getElementById("signin").hidden',"WRONG_PASSWORD");
    await evaluate('document.getElementById("password").value='+JSON.stringify(password)+';document.getElementById("login").requestSubmit()');
    await waitExpr(visible("protected")+' && '+text("stock","10")+' && '+text("cursor","0"),"LOGIN_STATE");pass("B02_REAL_LOGIN");
    stage="N01_NAVIGATION";
    await waitExpr(screenIs("overview"),"DEFAULT_OVERVIEW");
    await evaluate('document.querySelector(\'#workspace-nav a[href="#directory"]\').focus()');
    await command("Input.dispatchKeyEvent",{type:"rawKeyDown",key:"Enter",code:"Enter",windowsVirtualKeyCode:13,nativeVirtualKeyCode:13});
    await command("Input.dispatchKeyEvent",{type:"keyUp",key:"Enter",code:"Enter",windowsVirtualKeyCode:13,nativeVirtualKeyCode:13});
    await waitExpr(screenIs("directory")+' && document.activeElement.id==="screen-title"',"KEYBOARD_ROUTE");
    for(const id of ["fleet","customers","dispatch","recovery","overview"])await screen(id);
    await evaluate('document.querySelector(".skip").click()');
    need(await evaluate(screenIs("overview")+' && document.activeElement.id==="main"'),"SKIP_ROUTE");
    console.log("D224_NAVIGATION_PASS N01_SCREEN_KEYBOARD_NAVIGATION");
    stage="N02_HISTORY";
    await screen("directory");await screen("fleet");
    await evaluate('history.back()');await waitExpr(screenIs("directory"),"HISTORY_BACK");
    await evaluate('history.forward()');await waitExpr(screenIs("fleet"),"HISTORY_FORWARD");
    await evaluate('location.hash="#unknown-route"');await waitExpr(screenIs("overview"),"UNKNOWN_FALLBACK");
    stage="O01_OVERVIEW";
    await waitExpr(overviewReady,"OVERVIEW_SEED_PARITY");
    await screen("directory");
    await evaluate('document.getElementById("directory-filter").value="no-match-223";document.getElementById("directory-filter").dispatchEvent(new Event("input"))');
    await screen("fleet");
    await evaluate('document.getElementById("fleet-filter").value="no-match-223";document.getElementById("fleet-filter").dispatchEvent(new Event("input"))');
    await screen("overview");
    await waitExpr(overviewReady+' && '+text("facilities","No matching records")+' && '+text("vehicles","No matching records"),"OVERVIEW_FILTER_INDEPENDENCE");
    await evaluate('for(const id of ["directory-filter","fleet-filter"]){const e=document.getElementById(id);e.value="";e.dispatchEvent(new Event("input"));}');
    console.log("D223_OVERVIEW_PASS O01_COUNT_PARITY_FILTER_INDEPENDENCE");
    stage="D06_DIRECTORY_RENDER_FILTER";
    await screen("directory");
    await waitExpr(text("directory-status","2 facilities · 3 employees (fictional)"),"DIRECTORY_RENDER");
    need(await evaluate('document.querySelectorAll("#facilities tr").length===2 && document.querySelectorAll("#employees tr").length===3 && document.getElementById("facilities").textContent.includes("Factory / Distribution centre") && document.getElementById("employees").textContent.includes("Inactive") && !document.getElementById("directory").textContent.includes("Fictional Restricted")'),"DIRECTORY_ROWS");
    await evaluate('document.getElementById("directory-filter").value="no-match-221";document.getElementById("directory-filter").dispatchEvent(new Event("input"))');
    await waitExpr(text("directory-status","0 facilities · 0 employees (fictional)")+' && '+text("facilities","No matching records")+' && '+text("employees","No matching records"),"DIRECTORY_EMPTY");
    await evaluate('document.getElementById("directory-filter").value="";document.getElementById("directory-filter").dispatchEvent(new Event("input"))');
    console.log("D221_DIRECTORY_PASS D06_BROWSER_RENDER_FILTER");
    stage="D07_DIRECTORY_ERROR";
    await command("Network.setBlockedURLs",{urls:[origin+"/api/directory/W1"]});
    need(await evaluate('document.getElementById("directory-refresh").click();document.getElementById("directory-status").textContent==="Loading directory…"' ),"DIRECTORY_LOADING");
    await waitExpr(text("directory-status","Directory unavailable. Refresh to try again.")+' && !document.getElementById("facilities").textContent && !document.getElementById("employees").textContent',"DIRECTORY_ERROR_CLEAR");
    await command("Network.setBlockedURLs",{urls:[]});
    await click("directory-refresh");await waitExpr(text("directory-status","2 facilities · 3 employees (fictional)")+' && !document.getElementById("directory-refresh").disabled',"DIRECTORY_RECOVERY");
    console.log("D221_DIRECTORY_PASS D07_BROWSER_LOADING_ERROR_RECOVERY");
    stage="V06_FLEET_RENDER_FILTER";
    await screen("fleet");
    await waitExpr(text("fleet-status","4 vehicles (fictional)")+' && !document.getElementById("fleet-refresh").disabled',"FLEET_RENDER");
    need(await evaluate('document.querySelectorAll("#vehicles tr").length===4 && document.getElementById("vehicles").textContent.includes("16000") && document.getElementById("vehicles").textContent.includes("Maintenance") && document.getElementById("vehicles").textContent.includes("Commercial van") && !document.getElementById("fleet").textContent.includes("Fictional Restricted")'),"FLEET_ROWS");
    await evaluate('document.getElementById("fleet-filter").value="Trailer";document.getElementById("fleet-filter").dispatchEvent(new Event("input"))');
    await waitExpr(text("fleet-status","1 vehicles (fictional)")+' && document.querySelectorAll("#vehicles tr").length===1',"FLEET_CATEGORY_FILTER");
    await evaluate('document.getElementById("fleet-filter").value="no-match-222";document.getElementById("fleet-filter").dispatchEvent(new Event("input"))');
    await waitExpr(text("fleet-status","0 vehicles (fictional)")+' && '+text("vehicles","No matching records"),"FLEET_EMPTY");
    await evaluate('document.getElementById("fleet-filter").value="";document.getElementById("fleet-filter").dispatchEvent(new Event("input"))');
    console.log("D222_FLEET_PASS V06_BROWSER_RENDER_FILTER");
    stage="V07_FLEET_ERROR";
    await command("Network.setBlockedURLs",{urls:[origin+"/api/fleet/W1"]});
    need(await evaluate('document.getElementById("fleet-refresh").click();document.getElementById("fleet-status").textContent==="Loading fleet…"'),"FLEET_LOADING");
    await waitExpr(text("fleet-status","Fleet unavailable. Refresh to try again.")+' && !document.getElementById("vehicles").textContent && '+text("directory-status","2 facilities · 3 employees (fictional)"),"FLEET_ERROR_CLEAR");
    await command("Network.setBlockedURLs",{urls:[]});
    await click("fleet-refresh");await waitExpr(text("fleet-status","4 vehicles (fictional)")+' && !document.getElementById("fleet-refresh").disabled',"FLEET_RECOVERY");
    console.log("D222_FLEET_PASS V07_BROWSER_LOADING_ERROR_RECOVERY");
    stage="C06_CUSTOMER_RENDER";
    await screen("customers");
    await waitExpr(text("customer-status","3 customers (fictional)")+' && !document.getElementById("customer-refresh").disabled',"CUSTOMER_RENDER");
    need(await evaluate('document.querySelectorAll("#customer-rows tr").length===3 && document.getElementById("customer-rows").textContent.includes("Gauteng") && document.getElementById("customer-rows").textContent.includes("Inactive") && !document.getElementById("customer-rows").textContent.includes("Fictional Restricted")'),"CUSTOMER_ROWS");
    await evaluate('document.getElementById("customer-filter").value="Mpumalanga";document.getElementById("customer-filter").dispatchEvent(new Event("input"))');
    await waitExpr(text("customer-status","1 customers (fictional)")+' && document.getElementById("customer-rows").textContent.includes("Cedar")',"CUSTOMER_FILTER");
    await evaluate('document.getElementById("customer-filter").value="no-match-225";document.getElementById("customer-filter").dispatchEvent(new Event("input"))');
    await waitExpr(text("customer-status","0 customers (fictional)")+' && '+text("customer-rows","No matching records"),"CUSTOMER_EMPTY");
    await evaluate('document.getElementById("customer-filter").value="";document.getElementById("customer-filter").dispatchEvent(new Event("input"))');
    console.log("D225_CUSTOMER_PASS C06_BROWSER_RENDER_FILTER");
    stage="C07_CUSTOMER_ERROR";
    await command("Network.setBlockedURLs",{urls:[origin+"/api/customers/W1"]});
    need(await evaluate('document.getElementById("customer-refresh").click();document.getElementById("customer-status").textContent==="Loading customers…" && !document.getElementById("customer-rows").textContent'),"CUSTOMER_LOADING");
    await waitExpr(text("customer-status","Customers unavailable. Refresh to try again.")+' && !document.getElementById("customer-rows").textContent && document.getElementById("customer-filter").disabled && '+text("fleet-status","4 vehicles (fictional)")+' && !document.getElementById("customer-refresh").disabled',"CUSTOMER_ERROR_CLEAR");
    await command("Network.setBlockedURLs",{urls:[]});await click("customer-refresh");
    await waitExpr(text("customer-status","3 customers (fictional)")+' && !document.getElementById("customer-refresh").disabled',"CUSTOMER_RECOVERY");
    console.log("D225_CUSTOMER_PASS C07_BROWSER_LOADING_ERROR_RECOVERY");
    stage="O02_OVERVIEW_LOADING_ERROR";
    await screen("overview");
    await command("Network.setBlockedURLs",{urls:[origin+"/api/directory/W1"]});
    need(await evaluate('document.getElementById("read").click();document.getElementById("overview-facilities").textContent==="—" && document.getElementById("overview-vehicles").textContent==="—" && document.getElementById("overview-facility-detail").textContent==="Loading"'),"OVERVIEW_LOADING");
    await waitExpr(text("overview-facilities","—")+' && '+text("overview-employees","—")+' && '+text("overview-facility-detail","Unavailable")+' && '+text("overview-vehicles","4")+' && !document.getElementById("read").disabled',"OVERVIEW_DIRECTORY_ERROR");
    await command("Network.setBlockedURLs",{urls:[origin+"/api/fleet/W1"]});
    await click("read");
    await waitExpr(text("overview-facilities","2")+' && '+text("overview-vehicles","—")+' && '+text("overview-category-detail","Unavailable")+' && '+text("overview-availability-detail","")+' && !document.getElementById("read").disabled',"OVERVIEW_FLEET_ERROR");
    await command("Network.setBlockedURLs",{urls:[]});await click("read");
    await waitExpr(overviewReady+' && !document.getElementById("read").disabled',"OVERVIEW_RECOVERY");
    console.log("D223_OVERVIEW_PASS O02_LOADING_ERROR_RECOVERY");
    stage="O03_OVERVIEW_EMPTY_DENIED";
    // Browser-only response substitution for otherwise unreachable valid empty and W1 403 states; backend unchanged.
    await evaluate('window.__overviewFetch=window.fetch;window.fetch=(path,options)=>path==="/api/directory/W1"?Promise.resolve(new Response(JSON.stringify({workspace:"W1",facilities:[],employees:[]}),{headers:{"content-type":"application/json"}})):path==="/api/fleet/W1"?Promise.resolve(new Response(JSON.stringify({workspace:"W1",vehicles:[]}),{headers:{"content-type":"application/json"}})):window.__overviewFetch(path,options);');
    try{
        await click("read");await waitExpr(text("overview-facilities","0")+' && '+text("overview-employees","0")+' && '+text("overview-vehicles","0")+' && '+text("overview-facility-detail","No records")+' && '+text("overview-category-detail","No records")+' && !document.getElementById("read").disabled',"OVERVIEW_EMPTY");
        await screen("fleet");
        await evaluate('window.fetch=(path,options)=>path==="/api/fleet/W1"?Promise.resolve(new Response(null,{status:403})):window.__overviewFetch(path,options);');
        await click("read");await waitExpr(visible("forbidden")+' && document.getElementById("protected").hidden && '+overviewCleared+' && !document.getElementById("check-access").disabled',"OVERVIEW_DENIED_CLEAR");
        need(await evaluate(screenReset),"DENIED_ROUTE_RESET");
    }finally{await evaluate('window.fetch=window.__overviewFetch;delete window.__overviewFetch;')}
    await click("check-access");await waitExpr(visible("protected")+' && '+overviewReady+' && !document.getElementById("read").disabled',"OVERVIEW_DENIED_RECOVERY");
    console.log("D223_OVERVIEW_PASS O03_EMPTY_AND_DENIED_RESPONSE");
    stage="B03_TRANSACTION";
    await screen("dispatch");
    need(await evaluate('!document.querySelector("#dispatch [data-id=E01]").disabled && document.querySelector("#dispatch [data-id=E02]").disabled'),"ORDER_CONTROLS");
    await evaluate('document.querySelector("#dispatch [data-id=E01]").click()');
    await waitExpr(text("stock","7")+' && '+text("cursor","1")+' && '+text("event-E01","Committed")+' && '+text("event-E02","Next"),"COMMIT");
    pass("B03_TRANSACTION_RENDER");
    stage="B04_RELOAD";
    const beforeReload=loads;await command("Page.reload",{ignoreCache:true});await until(()=>loads>beforeReload,"RELOAD_EVENT");
    await waitExpr(visible("protected")+' && '+text("stock","7")+' && '+text("cursor","1"),"SESSION_RELOAD");pass("B04_SESSION_RELOAD");
    await waitExpr(screenIs("dispatch"),"DEEP_LINK_RELOAD");console.log("D224_NAVIGATION_PASS N02_HISTORY_DEEP_LINK_FALLBACK");
    stage="B05_REFLOW";
    for(const width of [1366,514]){
        await command("Emulation.setDeviceMetricsOverride",{width,height:768,deviceScaleFactor:1,mobile:false});
        for(const id of routeNames){
            await screen(id);
            await waitExpr('innerWidth==='+width+' && document.documentElement.scrollWidth<=innerWidth+2',"REFLOW");
            need(await evaluate(screenIs(id)+' && getComputedStyle(document.getElementById('+JSON.stringify(id)+')).display!=="none"'),"LAYOUT");
        }
        await screen("dispatch");
        need(await evaluate('!!document.querySelector("#dispatch table") && getComputedStyle(document.getElementById("protected")).display!=="none"'),"LAYOUT");
    }
    pass("B05_VIEWPORT_REFLOW");console.log("D224_NAVIGATION_PASS N03_ALL_SCREEN_REFLOW");
    await screen("overview");
    stage="B06_UNAVAILABLE";
    await command("Network.setBlockedURLs",{urls:[origin+"/api/state/W1"]});
    await click("read");await waitExpr(visible("unavailable")+' && document.getElementById("protected").hidden && '+text("stock","—"),"STALE_CLEAR");
    await command("Network.setBlockedURLs",{urls:[]});
    await click("retry");await waitExpr(visible("protected")+' && '+text("stock","7"),"RECOVERY");pass("B06_UNAVAILABLE_RECOVERY");
    stage="B09_DENIAL_DIAGNOSTICS";
    await screen("recovery");
    await evaluate('document.querySelector("#recovery details").open=true');
    await click("denial");await waitExpr('document.getElementById("status").textContent.includes("Denied workspace response: HTTP 403") && '+text("stock","7"),"SCOPE_DENIAL");
    await click("no-csrf");await waitExpr('document.getElementById("status").textContent.includes("Missing CSRF response: HTTP 403") && '+text("stock","7"),"CSRF_DENIAL");
    await evaluate('document.querySelector("#recovery [data-id=E02]").click()');
    await waitExpr('document.getElementById("status").textContent.includes("409 conflict") && '+text("cursor","1")+' && '+text("stock","7"),"CONFLICT_DENIAL");
    pass("B09_SCOPE_CSRF_CONFLICT_FEEDBACK");
    stage="B10_UNCERTAIN_WRITE";
    await screen("dispatch");
    await command("Network.setBlockedURLs",{urls:[origin+"/api/step/W1"]});
    await evaluate('document.querySelector("#dispatch [data-id=E02]").click()');
    await waitExpr(visible("unavailable")+' && document.getElementById("protected").hidden && document.getElementById("workspace-nav").hidden && '+text("stock","—"),"UNCERTAIN_WRITE_CLEAR");
    await command("Network.setBlockedURLs",{urls:[]});await click("retry");
    await waitExpr(visible("protected")+' && '+text("stock","7")+' && '+text("cursor","1"),"UNCERTAIN_WRITE_REFRESH");
    pass("B10_UNCERTAIN_WRITE_NO_REPLAY");
    stage="B11_SESSION_LOST";
    await screen("fleet");
    need(await evaluate('(async()=>{const t=await fetch("/csrf",{cache:"no-store"}).then(r=>r.json());return (await fetch("/logout",{method:"POST",headers:{"Content-Type":"application/json","X-Lap-CSRF":t.token},body:"{}"})).status})()')===204,"EXTERNAL_SESSION_LOGOUT");
    await click("read");await waitExpr(visible("signin")+' && document.getElementById("protected").hidden && document.getElementById("workspace-nav").hidden && '+text("stock","—")+' && document.getElementById("status").textContent.includes("Session ended")',"SESSION_CLEAR");
    need(await evaluate(overviewCleared+" && "+screenReset),"OVERVIEW_SESSION_CLEAR");
    await evaluate('document.getElementById("password").value='+JSON.stringify(password)+';document.getElementById("login").requestSubmit()');
    await waitExpr(visible("protected")+' && '+text("stock","7")+' && '+text("fixture-progress-label","1 of 3"),"SESSION_REAUTH");
    await waitExpr(overviewReady+" && "+screenIs("overview"),"OVERVIEW_REAUTH");
    pass("B11_SESSION_ENDED_REAUTH");
    stage="B07_LOGOUT";
    await screen("directory");
    await click("logout");await waitExpr(visible("signin")+' && document.getElementById("protected").hidden && '+text("stock","—"),"LOGOUT");
    need(await evaluate('fetch("/api/state/W1",{credentials:"same-origin",cache:"no-store"}).then(r=>r.status)')===401,"LOGOUT_DENIAL");
    need(await evaluate('!document.getElementById("facilities").textContent && !document.getElementById("employees").textContent && document.getElementById("directory-filter").disabled && document.getElementById("protected").hidden'),"DIRECTORY_LOGOUT_CLEAR");
    need(await evaluate('fetch("/api/directory/W1",{credentials:"same-origin",cache:"no-store"}).then(r=>r.status)')===401,"DIRECTORY_LOGOUT_DENIED");
    console.log("D221_DIRECTORY_PASS D08_BROWSER_LOGOUT_CLEAR");
    need(await evaluate('!document.getElementById("vehicles").textContent && document.getElementById("fleet-filter").disabled && document.getElementById("protected").hidden'),"FLEET_LOGOUT_CLEAR");
    need(await evaluate('fetch("/api/fleet/W1",{credentials:"same-origin",cache:"no-store"}).then(r=>r.status)')===401,"FLEET_LOGOUT_DENIED");
    console.log("D222_FLEET_PASS V08_BROWSER_LOGOUT_CLEAR");
    need(await evaluate(overviewCleared),"OVERVIEW_LOGOUT_CLEAR");
    console.log("D223_OVERVIEW_PASS O04_SESSION_LOGOUT_CLEAR");
    need(await evaluate(screenReset),"LOGOUT_ROUTE_RESET");
    await evaluate('location.hash="#fleet"');await waitExpr(screenReset+" && "+overviewCleared,"ANONYMOUS_DEEP_LINK");
    console.log("D224_NAVIGATION_PASS N04_ACCESS_RESET_CLEAR");
    need(await evaluate('!document.getElementById("customer-rows").textContent && document.getElementById("customer-filter").disabled && document.getElementById("protected").hidden'),"CUSTOMER_LOGOUT_CLEAR");
    need(await evaluate('fetch("/api/customers/W1",{credentials:"same-origin",cache:"no-store"}).then(r=>r.status)')===401,"CUSTOMER_LOGOUT_DENIED");
    await evaluate('location.hash="#customers"');await waitExpr(screenReset,"CUSTOMER_ANONYMOUS_DEEP_LINK");
    console.log("D225_CUSTOMER_PASS C08_BROWSER_LOGOUT_CLEAR");
    need(external===0&&exceptions===0,"NETWORK_OR_JS_EXCEPTION");pass("B07_LOGOUT_DENIAL");
    }
    stage="CLOSE";
    // Browser.close may disconnect before its response; actual owned process exit is required.
    ws.send(JSON.stringify({id:++seq,method:"Browser.close"}));
    await until(()=>closed,"CHROME_CLOSE",10000);
} catch(e){const code=/^[A-Z][A-Z0-9_]{1,63}$/.test(e?.message??"")?e.message:"UNCLASSIFIED";console.log("D203_SHELL_HELD "+stage+" "+code);process.exitCode=1}
finally {
    if(ws)ws.close();
    for(const p of pending.values())p.reject();pending.clear();
    if(child&&!closed&&child.pid){try{execFileSync("taskkill.exe",["/PID",String(child.pid),"/T","/F"],{stdio:"ignore",timeout:5000})}catch{}}
}
