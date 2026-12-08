"use strict";
// Request transport owns access generation and response freshness, not workspace data.
// A stale write response is UNKNOWN, never proof of rollback or permission to retry.
function createWorkspaceRequests({readToken,send=(...args)=>fetch(...args),timeout=()=>AbortSignal.timeout(5000)}){
    let generation=0;
    const capture=()=>generation,isCurrent=owner=>owner===generation;
    const stale=()=>({status:0,data:null,stale:true});
    async function request(owner,path,method="GET",body,csrf=true){
        if(!isCurrent(owner))return stale();
        const headers={};
        if(method==="POST"){
            headers["Content-Type"]="application/json";
            const token=readToken();
            if(csrf&&token)headers["X-Lap-CSRF"]=token;
        }
        try{
            const res=await send(path,{method,credentials:"same-origin",cache:"no-store",headers,body:body===undefined?undefined:JSON.stringify(body),signal:timeout()});
            if(!isCurrent(owner))return stale();
            const data=res.headers.get("content-type")?.includes("application/json")?await res.json():null;
            return isCurrent(owner)?{status:res.status,data}:stale();
        }catch(error){
            if(!isCurrent(owner))return stale();
            throw error;
        }
    }
    return Object.freeze({capture,isCurrent,invalidate:()=>{generation++;},request});
}
