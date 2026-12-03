"use strict";
const $=id=>document.getElementById(id);
let token=null,busy=false;
const conn=()=>{$("connection").textContent=navigator.onLine?"Browser reports online; provider requests disabled.":"Browser reports offline; local core remains available if host ready.";};
window.addEventListener("online",conn);window.addEventListener("offline",conn);conn();
async function request(path,method="GET",body,csrf=true){
    const headers={};
    if(method==="POST"){headers["Content-Type"]="application/json";if(csrf&&token)headers["X-Lap-CSRF"]=token;}
    const res=await fetch(path,{method,credentials:"same-origin",cache:"no-store",headers,body:body===undefined?undefined:JSON.stringify(body),signal:AbortSignal.timeout(5000)});
    const data=res.headers.get("content-type")?.includes("application/json")?await res.json():null;
    return {status:res.status,data};
}
async function refreshToken(){const r=await request("/csrf");if(r.status!==200||!r.data?.token)throw Error("CSRF unavailable");token=r.data.token;}
async function show(){
    const r=await request("/api/state/W1");$("state").textContent=r.status===200?JSON.stringify(r.data,null,2):"Local state unavailable: HTTP "+r.status;
    $("status").textContent="Local state HTTP "+r.status;
}
async function action(fn){if(busy)return;busy=true;try{await fn();}catch{$("status").textContent="Local request unavailable; no automatic retry.";}finally{busy=false;}}
$("login").addEventListener("submit",ev=>{ev.preventDefault();action(async()=>{try{await refreshToken();const r=await request("/login","POST",{user:$("user").value,password:$("password").value});$("status").textContent="Login HTTP "+r.status;if(r.status===204){await refreshToken();await show();}}finally{$("password").value="";}});});
$("logout").addEventListener("click",()=>action(async()=>{await refreshToken();const r=await request("/logout","POST",{});token=null;$("state").textContent="Signed-out state";$("status").textContent="Logout HTTP "+r.status;}));
$("read").addEventListener("click",()=>action(show));
$("denial").addEventListener("click",()=>action(async()=>{$("status").textContent="Denied workspace HTTP "+(await request("/api/state/W2")).status;}));
$("no-csrf").addEventListener("click",()=>action(async()=>{$("status").textContent="Missing CSRF HTTP "+(await request("/api/step/W1","POST",{eventId:"E01",quantity:3},false)).status;}));
document.querySelectorAll("[data-id]").forEach(el=>el.addEventListener("click",()=>action(async()=>{await refreshToken();const r=await request("/api/step/W1","POST",{eventId:el.dataset.id,quantity:Number(el.dataset.quantity)});$("status").textContent="Step HTTP "+r.status+" "+(r.data?.outcome||"");$("state").textContent=JSON.stringify(r.data?.state??null,null,2);})));

$("observe").addEventListener("click",()=>action(async()=>{await refreshToken();const r=await request("/api/observe","POST",{online:navigator.onLine});$("status").textContent="Browser observation HTTP "+r.status;await show();}));
