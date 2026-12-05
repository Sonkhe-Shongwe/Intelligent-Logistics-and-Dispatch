"use strict";
const $=id=>document.getElementById(id);
const ids=["E01","E02","E03"];
let token=null,busy=false;
function connection(){$("connection").textContent=navigator.onLine?"Browser online · geography disabled":"Browser offline · local core only";}
window.addEventListener("online",connection);window.addEventListener("offline",connection);connection();
function status(message){$("status").textContent=message;}
function clear(){for(const id of ["stock","cursor","tick",...ids.map(x=>"event-"+x)])$(id).textContent="—";$("state").textContent="No local state read yet";}
function mode(next){$("signin").hidden=next!=="signin";$("protected").hidden=next!=="ready";$("logout").hidden=next!=="ready";$("unavailable").hidden=next!=="unavailable";if(next!=="ready"){token=null;clear();}}
async function request(path,method="GET",body,csrf=true){
    const headers={};if(method==="POST"){headers["Content-Type"]="application/json";if(csrf&&token)headers["X-Lap-CSRF"]=token;}
    const res=await fetch(path,{method,credentials:"same-origin",cache:"no-store",headers,body:body===undefined?undefined:JSON.stringify(body),signal:AbortSignal.timeout(5000)});
    const data=res.headers.get("content-type")?.includes("application/json")?await res.json():null;
    return {status:res.status,data};
}
async function refreshToken(){const r=await request("/csrf");if(r.status!==200||typeof r.data?.token!=="string"||!r.data.token)throw Error("CSRF unavailable");token=r.data.token;}
function render(s){
    if(!s||!Number.isInteger(s.cursor)||s.cursor<0||s.cursor>3||!Number.isInteger(s.stock)||s.stock<0||!Number.isInteger(s.tick)||!Number.isInteger(s.ledger)||s.ledger!==s.cursor)throw Error("Invalid server state");
    $("stock").textContent=s.stock;$("cursor").textContent=s.cursor;$("tick").textContent=s.tick;
    ids.forEach((id,i)=>{$("event-"+id).textContent=i<s.cursor?"Committed":i===s.cursor?"Next":"Pending";});
    document.querySelectorAll("#dispatch [data-id]").forEach(el=>{el.dataset.allowed=String(ids[s.cursor]===el.dataset.id);el.disabled=busy||el.dataset.allowed!=="true";});
    $("state").textContent=JSON.stringify(s,null,2);mode("ready");
}
async function show(message="Workspace state refreshed."){
    const r=await request("/api/state/W1");
    if(r.status===401){mode("signin");status("Sign in to access local operations.");return;}
    if(r.status!==200){mode("unavailable");status("Workspace access unavailable: HTTP "+r.status);return;}
    render(r.data);status(message);
}
function controls(){document.querySelectorAll("button").forEach(el=>{el.disabled=busy||el.dataset.allowed==="false";});$("user").disabled=busy;$("password").disabled=busy;}
async function action(fn){if(busy)return;busy=true;controls();try{await fn();}catch{mode("unavailable");status("Local request unavailable. Refresh to verify state; no automatic retry.");}finally{busy=false;controls();}}
$("login").addEventListener("submit",ev=>{ev.preventDefault();action(async()=>{try{await refreshToken();const r=await request("/login","POST",{user:$("user").value,password:$("password").value});if(r.status===204){await refreshToken();await show("Signed in to workspace W1.");}else{mode("signin");status("Sign-in unsuccessful (HTTP "+r.status+").");}}finally{$("password").value="";}});});
$("logout").addEventListener("click",()=>action(async()=>{await refreshToken();const r=await request("/logout","POST",{});if(r.status===204||r.status===401){mode("signin");status("Signed out.");}else{mode("unavailable");status("Sign-out not confirmed. Check connection.");}}));
$("retry").addEventListener("click",()=>action(()=>show()));
$("read").addEventListener("click",()=>action(()=>show()));
$("denial").addEventListener("click",()=>action(async()=>{const r=await request("/api/state/W2");if(r.status===401){mode("signin");status("Session expired.");}else await show("Denied workspace response: HTTP "+r.status);}));
$("no-csrf").addEventListener("click",()=>action(async()=>{const r=await request("/api/step/W1","POST",{eventId:"E01",quantity:3},false);await show("Missing CSRF response: HTTP "+r.status);}));
document.querySelectorAll("[data-id]").forEach(el=>el.addEventListener("click",()=>action(async()=>{await refreshToken();const r=await request("/api/step/W1","POST",{eventId:el.dataset.id,quantity:Number(el.dataset.quantity)});await show("Event response: HTTP "+r.status+" "+(r.data?.outcome||""));})));
$("observe").addEventListener("click",()=>action(async()=>{await refreshToken();const r=await request("/api/observe","POST",{online:navigator.onLine});await show("Browser observation response: HTTP "+r.status);}));
action(()=>show());
