"use strict";
const $=id=>document.getElementById(id);
const ids=["E01","E02","E03"];
let token=null,busy=false,current="checking";
const screenNames=new Map([["overview","Operations overview"],["directory","Operations directory"],["fleet","Fleet directory"],["customers","Customer directory"],["dispatch","Event ledger"],["recovery","Recovery & connectivity"]]);
const inventoryEnabled=document.body.dataset.inventoryEnabled==="true";
if(inventoryEnabled){
    screenNames.set("inventory","Inventory & custody");
    $("inventory").setAttribute("data-workspace-screen","");
    const link=document.createElement("a");link.href="#inventory";link.textContent="Inventory & custody";
    $("workspace-nav").insertBefore(link,$("workspace-nav").querySelector('a[href="#fleet"]'));
}
const screens=[...document.querySelectorAll("[data-workspace-screen]")];
const navLinks=[...$("workspace-nav").querySelectorAll("a")];
function renderScreen(focus=false){
    const requested=location.hash.slice(1);
    const authorised=current==="ready";
    const route=screenNames.has(requested)?requested:"overview";
    if((authorised&&requested!==route)||((current==="signin"||current==="forbidden")&&requested!=="overview"))
        history.replaceState(null,"", "#overview");
    screens.forEach(el=>{el.hidden=!authorised||el.id!==route;});
    navLinks.forEach(link=>{
        if(authorised&&link.getAttribute("href")==="#"+route)link.setAttribute("aria-current","page");
        else link.removeAttribute("aria-current");
    });
    $("screen-title").textContent=authorised?screenNames.get(route):"Operations workspace";
    if(focus&&authorised)$("screen-title").focus();
}
window.addEventListener("hashchange",()=>renderScreen(true));
document.querySelector(".skip").addEventListener("click",ev=>{ev.preventDefault();$("main").focus();});
let directoryData=null,fleetData=null,customerData=null;
let directoryOverviewState="Awaiting authorised data",fleetOverviewState="Awaiting authorised data";
function renderOverview(){
    const count=(rows,predicate)=>rows.filter(predicate).length;
    const activeSummary=rows=>rows.length?count(rows,x=>x.active)+" active · "+count(rows,x=>!x.active)+" inactive":"No records";
    $("overview-facilities").textContent=directoryData?directoryData.facilities.length:"—";
    $("overview-employees").textContent=directoryData?directoryData.employees.length:"—";
    $("overview-facility-detail").textContent=directoryData?activeSummary(directoryData.facilities):directoryOverviewState;
    $("overview-employee-detail").textContent=directoryData?activeSummary(directoryData.employees):directoryOverviewState;
    $("overview-vehicles").textContent=fleetData?fleetData.vehicles.length:"—";
    $("overview-category-detail").textContent=fleetData?(fleetData.vehicles.length?["Truck","Trailer","Commercial van"].map(k=>k+": "+count(fleetData.vehicles,v=>v.category===k)).join(" · "):"No records"):fleetOverviewState;
    $("overview-availability-detail").textContent=fleetData&&fleetData.vehicles.length?["Available","Unavailable","Maintenance","Inactive"].map(k=>k+": "+count(fleetData.vehicles,v=>v.availability===k)).join(" · "):"";
    $("overview-reference-status").textContent="Directory: "+(directoryData?"Authorised records":directoryOverviewState)+" · Fleet: "+(fleetData?"Authorised records":fleetOverviewState);
}
function clearFleet(message="Awaiting authorised fleet"){
    fleetData=null;$("vehicles").replaceChildren();$("fleet-filter").value="";
    $("fleet-filter").disabled=true;$("fleet-status").textContent=message;
    fleetOverviewState=message.startsWith("Loading")?"Loading":message.startsWith("Fleet unavailable")?"Unavailable":"Awaiting authorised data";renderOverview();
}
function filterFleet(){
    if(!fleetData)return;
    const query=$("fleet-filter").value.trim().toLowerCase();
    const rows=fleetData.vehicles.map(v=>[v.id,v.name,v.category,v.capability,v.payloadKg,v.active?"Active":"Inactive",v.availability])
        .filter(values=>values.some(v=>String(v).toLowerCase().includes(query)));
    directoryRows("vehicles",rows,7);$("fleet-status").textContent=rows.length+" vehicles (fictional)";
}
function renderFleet(data){
    if(data?.workspace!=="W1"||!Array.isArray(data.vehicles)||!data.vehicles.every(v=>
        ["id","name","category","capability","availability"].every(k=>typeof v?.[k]==="string"&&v[k].length>0)&&
        Number.isInteger(v.payloadKg)&&v.payloadKg>0&&typeof v.active==="boolean"&&
        ["Truck","Trailer","Commercial van"].includes(v.category)&&["Available","Unavailable","Maintenance","Inactive"].includes(v.availability)&&
        (v.active===(v.availability!=="Inactive"))))throw Error("Invalid fleet");
    fleetData=data;$("fleet-filter").disabled=false;filterFleet();renderOverview();
}
$("fleet-filter").addEventListener("input",filterFleet);
function clearCustomers(message="Awaiting authorised customers"){
    customerData=null;$("customer-rows").replaceChildren();$("customer-filter").value="";
    $("customer-filter").disabled=true;$("customer-status").textContent=message;
}
function filterCustomers(){
    if(!customerData)return;
    const query=$("customer-filter").value.trim().toLowerCase();
    const rows=customerData.customers.map(v=>[v.id,v.name,v.province,v.region,v.active?"Active":"Inactive"])
        .filter(values=>values.some(v=>String(v).toLowerCase().includes(query)));
    directoryRows("customer-rows",rows,5);$("customer-status").textContent=rows.length+" customers (fictional)";
}
function renderCustomers(data){
    if(data?.workspace!=="W1"||!Array.isArray(data.customers)||!data.customers.every(v=>
        ["id","name","province","region"].every(k=>typeof v?.[k]==="string"&&v[k].trim().length>0)&&typeof v.active==="boolean")||
        new Set(data.customers.map(v=>v.id)).size!==data.customers.length)throw Error("Invalid customers");
    customerData=data;$("customer-filter").disabled=false;filterCustomers();
}
$("customer-filter").addEventListener("input",filterCustomers);
function clearDirectory(message="Awaiting authorised directory"){
    directoryData=null;$("facilities").replaceChildren();$("employees").replaceChildren();
    $("directory-filter").value="";$("directory-filter").disabled=true;$("directory-status").textContent=message;
    directoryOverviewState=message.startsWith("Loading")?"Loading":message.startsWith("Directory unavailable")?"Unavailable":"Awaiting authorised data";renderOverview();
}
function directoryRows(id,rows,columns){
    const target=$(id);target.replaceChildren();
    for(const cells of rows){const tr=document.createElement("tr");for(const value of cells){const td=document.createElement("td");td.textContent=value;tr.append(td);}target.append(tr);}
    if(!rows.length){const tr=document.createElement("tr"),td=document.createElement("td");td.colSpan=columns;td.textContent="No matching records";tr.append(td);target.append(tr);}
}
function filterDirectory(){
    if(!directoryData)return;
    const query=$("directory-filter").value.trim().toLowerCase();
    const matches=values=>values.some(v=>String(v).toLowerCase().includes(query));
    const facilities=directoryData.facilities.map(f=>[f.id,f.name,f.province,f.region,[f.factory?"Factory":"",f.distributionCentre?"Distribution centre":""].filter(Boolean).join(" / "),f.active?"Active":"Inactive"]).filter(matches);
    const employees=directoryData.employees.map(e=>[e.id,e.name,e.role,e.active?"Active":"Inactive"]).filter(matches);
    directoryRows("facilities",facilities,6);directoryRows("employees",employees,4);
    $("directory-status").textContent=facilities.length+" facilities · "+employees.length+" employees (fictional)";
}
function renderDirectory(data){
    const stringFields=(obj,fields)=>fields.every(k=>typeof obj?.[k]==="string"&&obj[k].length>0);
    if(data?.workspace!=="W1"||!Array.isArray(data.facilities)||!Array.isArray(data.employees)||
        !data.facilities.every(f=>stringFields(f,["id","name","province","region"])&&typeof f.factory==="boolean"&&typeof f.distributionCentre==="boolean"&&typeof f.active==="boolean")||
        !data.employees.every(e=>stringFields(e,["id","name","role"])&&typeof e.active==="boolean"))throw Error("Invalid directory");
    directoryData=data;$("directory-filter").disabled=false;filterDirectory();renderOverview();
}
$("directory-filter").addEventListener("input",filterDirectory);
function connection(){$("connection").textContent=navigator.onLine?"Browser online · geography disabled":"Browser offline · local core only";}
window.addEventListener("online",connection);window.addEventListener("offline",connection);connection();
function status(message,tone="info"){$("status").textContent=message;$("status").dataset.tone=tone;}
function clearInventory(message="Awaiting authorised inventory"){
    if(!inventoryEnabled)return;
    for(const id of ["inventory-balances","inventory-locations","inventory-movements","transfer-lot","transfer-source","transfer-destination"])$(id).replaceChildren();
    for(const id of ["inventory-total","inventory-lots","inventory-active"])$(id).textContent="—";
    $("transfer-submit").dataset.allowed="false";$("transfer-submit").disabled=true;
    $("inventory-status").textContent=message;
}
function renderInventory(data){
    if(!data||!["locations","lots","balances","movements"].every(k=>Array.isArray(data[k])))throw Error("Invalid inventory");
    const lots=new Map(data.lots.map(l=>[l.id,l])),locations=new Map(data.locations.map(l=>[l.id,l]));
    const name=id=>locations.get(id)?.name??id;
    $("inventory-total").textContent=data.balances.reduce((sum,b)=>sum+b.cases,0);
    $("inventory-lots").textContent=data.lots.length;
    const active=data.locations.filter(l=>l.active);
    $("inventory-active").textContent=active.length;
    directoryRows("inventory-balances",data.balances.map(b=>{const l=lots.get(b.lot);return [b.lot,l.product,name(b.location),b.cases,l.gramsPerCase/1000,[l.lengthMm,l.widthMm,l.heightMm].join(" × ")];}),6);
    directoryRows("inventory-locations",data.locations.map(l=>[l.name,l.facility,l.active?"Active":"Inactive"]),3);
    directoryRows("inventory-movements",data.movements.map(m=>[m.sequence,m.lot,m.source?name(m.source):"Opening balance",name(m.destination),m.cases,new Date(m.recordedUtc).toLocaleString()]),6);
    function options(id,rows,label){const select=$(id);select.replaceChildren();for(const item of rows){const opt=document.createElement("option");opt.value=item.id;opt.textContent=label(item);select.append(opt);}}
    options("transfer-lot",data.lots,l=>l.id+" · "+l.product);
    options("transfer-source",active,l=>l.name);options("transfer-destination",active,l=>l.name);
    if(active.length>1)$("transfer-destination").selectedIndex=1;
    $("transfer-submit").dataset.allowed=String(active.length>1&&data.lots.length>0);
    $("inventory-status").textContent="Current authorised inventory · "+data.movements.length+" recorded movements";
}
async function loadInventory(){
    if(!inventoryEnabled)return;
    clearInventory("Loading inventory…");
    let response;
    try{response=await request("/api/inventory/W1");}catch{clearInventory("Inventory unavailable. Refresh to try again.");return;}
    if(denied(response))return;
    try{if(response.status!==200)throw Error("Unavailable");renderInventory(response.data);}
    catch{clearInventory("Inventory unavailable. Refresh to try again.");}
}
function clear(){
    clearDirectory();clearFleet();clearCustomers();clearInventory();
    for(const id of ["stock","cursor","tick",...ids.map(x=>"event-"+x)])$(id).textContent="—";
    $("state").textContent="No local state read yet";$("fixture-progress").value=0;$("fixture-progress-label").textContent="No authorised state";
    $("verified-at").textContent="Awaiting authorised state";
    document.querySelectorAll("#dispatch [data-id], [data-proof-id]").forEach(el=>{el.dataset.allowed="false";el.disabled=true;});
}
function mode(next){
    current=next;
    $("signin").hidden=next!=="signin";$("protected").hidden=next!=="ready";$("workspace-nav").hidden=next!=="ready";
    $("logout").hidden=next!=="ready"&&next!=="forbidden";$("unavailable").hidden=next!=="unavailable";$("forbidden").hidden=next!=="forbidden";
    $("access-state").textContent=({checking:"Checking session",signin:"Sign-in required",ready:"Authorised · W1",forbidden:"Permission denied",unavailable:"Service unavailable"})[next];
    if(next!=="ready"){token=null;clear();}
    renderScreen();
}
async function request(path,method="GET",body,csrf=true){
    const headers={};if(method==="POST"){headers["Content-Type"]="application/json";if(csrf&&token)headers["X-Lap-CSRF"]=token;}
    const res=await fetch(path,{method,credentials:"same-origin",cache:"no-store",headers,body:body===undefined?undefined:JSON.stringify(body),signal:AbortSignal.timeout(5000)});
    const data=res.headers.get("content-type")?.includes("application/json")?await res.json():null;
    return {status:res.status,data};
}
async function refreshToken(){const r=await request("/csrf");if(r.status!==200||typeof r.data?.token!=="string"||!r.data.token)throw Error("CSRF unavailable");token=r.data.token;}
function render(s){
    if(!s||!Number.isInteger(s.cursor)||s.cursor<0||s.cursor>3||!Number.isInteger(s.stock)||s.stock<0||!Number.isInteger(s.tick)||!Number.isInteger(s.ledger)||s.ledger!==s.cursor||s.audit!==s.cursor||s.receipts!==s.cursor||s.outbox!==s.cursor||typeof s.digest!=="string"||!/^[0-9a-f]{64}$/i.test(s.digest))throw Error("Invalid server state");
    $("stock").textContent=s.stock;$("cursor").textContent=s.cursor;$("tick").textContent=s.tick;
    $("fixture-progress").value=s.cursor;$("fixture-progress-label").textContent=s.cursor+" of 3";
    $("verified-at").textContent="Fresh authorised response";
    ids.forEach((id,i)=>{$("event-"+id).textContent=i<s.cursor?"Committed":i===s.cursor?"Next":"Pending";});
    document.querySelectorAll("#dispatch [data-id]").forEach(el=>{el.dataset.allowed=String(ids[s.cursor]===el.dataset.id);el.disabled=busy||el.dataset.allowed!=="true";});
    document.querySelectorAll("[data-proof-id]").forEach(el=>{el.dataset.allowed=String(s.cursor===2);el.disabled=busy||el.dataset.allowed!=="true";});
    $("state").textContent=JSON.stringify(s,null,2);mode("ready");
}
function denied(r){
    if(r.status===401){const hadSession=current==="ready"||current==="forbidden";mode("signin");status(hadSession?"Session ended. Sign in again.":"Sign in to access local operations.","warning");return true;}
    if(r.status===403){mode("forbidden");status("Workspace permission denied. No operational data displayed.","warning");return true;}
    return false;
}
async function show(message="Workspace state refreshed.",tone="success"){
    clearDirectory("Loading directory…");clearFleet("Loading fleet…");clearCustomers("Loading customers…");
    const r=await request("/api/state/W1");if(denied(r))return;
    if(r.status!==200){mode("unavailable");status("Workspace access unavailable: HTTP "+r.status,"error");return;}
    // The lists are independent reads; never retain stale data on either error.
    const [directoryResult,fleetResult,customerResult]=await Promise.allSettled([request("/api/directory/W1"),request("/api/fleet/W1"),request("/api/customers/W1")]);
    for(const result of [directoryResult,fleetResult,customerResult])if(result.status==="fulfilled"&&denied(result.value))return;
    if(directoryResult.status==="fulfilled"&&directoryResult.value.status===200)renderDirectory(directoryResult.value.data);
    else clearDirectory("Directory unavailable. Refresh to try again.");
    if(fleetResult.status==="fulfilled"&&fleetResult.value.status===200)renderFleet(fleetResult.value.data);
    else clearFleet("Fleet unavailable. Refresh to try again.");
    if(customerResult.status==="fulfilled"&&customerResult.value.status===200){
        try{renderCustomers(customerResult.value.data);}catch{clearCustomers("Customers unavailable. Refresh to try again.");}
    }else clearCustomers("Customers unavailable. Refresh to try again.");
    render(r.data);status(message,tone);
    await loadInventory();
}
function controls(){document.querySelectorAll("button").forEach(el=>{el.disabled=busy||el.dataset.allowed==="false";});$("user").disabled=busy;$("password").disabled=busy;}
async function action(fn){if(busy)return;busy=true;controls();try{await fn();}catch{mode("unavailable");status("Local request unavailable. Refresh to verify state; no automatic retry.","error");}finally{busy=false;controls();}}
$("login").addEventListener("submit",ev=>{ev.preventDefault();action(async()=>{try{await refreshToken();const r=await request("/login","POST",{user:$("user").value,password:$("password").value});if(r.status===204){await refreshToken();await show("Signed in to workspace W1.");}else if(r.status===401||r.status===403){mode("signin");status("Sign-in unsuccessful. Check credentials or try again after lockout.","warning");}else{mode("unavailable");status("Sign-in service unavailable: HTTP "+r.status,"error");}}finally{$("password").value="";}});});
$("logout").addEventListener("click",()=>action(async()=>{await refreshToken();const r=await request("/logout","POST",{});if(r.status===204||r.status===401){mode("signin");status("Signed out.");}else{mode("unavailable");status("Sign-out not confirmed. Check connection.","error");}}));
$("retry").addEventListener("click",()=>action(()=>show()));
$("check-access").addEventListener("click",()=>action(()=>show()));
$("read").addEventListener("click",()=>action(()=>show()));
$("directory-refresh").addEventListener("click",()=>action(async()=>{clearDirectory("Loading directory…");await show();}));
$("fleet-refresh").addEventListener("click",()=>action(async()=>{clearFleet("Loading fleet…");await show();}));
$("customer-refresh").addEventListener("click",()=>action(async()=>{clearCustomers("Loading customers…");await show();}));
$("denial").addEventListener("click",()=>action(async()=>{const r=await request("/api/state/W2");if(r.status===401){denied(r);return;}await show("Denied workspace response: HTTP "+r.status,r.status===403?"warning":"error");}));
$("no-csrf").addEventListener("click",()=>action(async()=>{const r=await request("/api/step/W1","POST",{eventId:"E01",quantity:3},false);if(r.status===401){denied(r);return;}await show("Missing CSRF response: HTTP "+r.status,r.status===403?"warning":"error");}));
document.querySelectorAll("[data-id]").forEach(el=>el.addEventListener("click",()=>action(async()=>{await refreshToken();const r=await request("/api/step/W1","POST",{eventId:el.dataset.id,quantity:Number(el.dataset.quantity)});if(denied(r))return;await show("Event response: HTTP "+r.status+" "+(r.data?.outcome||""),r.status===200?"success":r.status===409?"warning":"error");})));
document.querySelectorAll("[data-proof-id]").forEach(el=>el.addEventListener("click",()=>action(async()=>{if(el.dataset.allowed!=="true")return;await refreshToken();const r=await request("/api/step/W1","POST",{eventId:el.dataset.proofId,quantity:Number(el.dataset.proofQuantity)});if(denied(r))return;await show("Recovery probe: HTTP "+r.status+" "+(r.data?.outcome||""),r.status===200||r.status===409?"success":"error");})));
$("observe").addEventListener("click",()=>action(async()=>{await refreshToken();const r=await request("/api/observe","POST",{online:navigator.onLine});if(denied(r))return;await show("Browser observation response: HTTP "+r.status,r.status===204?"success":"error");}));
if(inventoryEnabled){
    $("inventory-refresh").addEventListener("click",()=>action(()=>loadInventory()));
    $("inventory-transfer").addEventListener("submit",ev=>{
        ev.preventDefault();
        const body={id:crypto.randomUUID(),lot:$("transfer-lot").value,source:$("transfer-source").value,destination:$("transfer-destination").value,cases:Number($("transfer-cases").value)};
        action(async()=>{
            await refreshToken();
            const response=await request("/api/inventory/W1/transfer","POST",body);
            if(denied(response))return;
            const messages={committed:"Transfer committed.",already_committed:"Transfer already committed.",insufficient_stock:"Insufficient stock at the selected source.",inactive_or_unknown_location:"Select two active custody locations.",invalid_transfer:"Enter a positive quantity and different source and destination.",unknown_lot:"Select a valid lot.",operation_conflict:"Transfer reference conflicts with an existing movement."};
            const result=messages[response.data?.outcome]??"Transfer could not be confirmed. Check movement history before retrying.";
            if(response.status===200)$("transfer-cases").value="";
            await loadInventory();
            if(current==="ready")status(result,response.status===200?"success":"warning");
        });
    });
}
action(()=>show());
