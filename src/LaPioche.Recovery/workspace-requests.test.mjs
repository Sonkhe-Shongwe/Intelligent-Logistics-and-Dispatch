// Dependency-free focused contract checks; no live requests, credentials or server mutations.
import {readFile} from "node:fs/promises";
import assert from "node:assert/strict";
const factory=new Function(await readFile(new URL("./web/workspace-requests.js",import.meta.url),"utf8")+"\nreturn createWorkspaceRequests;")();
const response=(status,data)=>({status,headers:{get:()=>"application/json"},json:async()=>data});
let resolve,reject,calls=0,options;
const b=factory({readToken:()=>"synthetic",send:(_path,o)=>{calls++;options=o;return new Promise((a,z)=>{resolve=a;reject=z})},timeout:()=>undefined});
let owner=b.capture(),pending=b.request(owner,"/api/test");
b.invalidate();resolve(response(200,{old:true}));assert.equal((await pending).stale,true);
assert.equal((await b.request(owner,"/api/test","POST",{})).stale,true);assert.equal(calls,1);
owner=b.capture();pending=b.request(owner,"/api/test");b.invalidate();reject(Error("late"));assert.equal((await pending).stale,true);
owner=b.capture();pending=b.request(owner,"/api/test");let release;
resolve({status:200,headers:{get:()=>"application/json"},json:()=>new Promise(a=>release=a)});
await Promise.resolve();b.invalidate();release({old:true});assert.equal((await pending).stale,true);
owner=b.capture();pending=b.request(owner,"/api/test");resolve(response(403,{}));assert.equal((await pending).status,403);
owner=b.capture();pending=b.request(owner,"/api/test");reject(Error("current"));await assert.rejects(pending,/current/);
owner=b.capture();pending=b.request(owner,"/api/test","POST",{confirmed:true});assert.equal(options.headers["X-Lap-CSRF"],"synthetic");assert.equal(options.body,'{"confirmed":true}');resolve(response(200,{outcome:"committed"}));assert.equal((await pending).data.outcome,"committed");
owner=b.capture();pending=b.request(owner,"/api/test","POST",{});const sent=calls;b.invalidate();resolve(response(200,{outcome:"committed"}));assert.equal((await pending).stale,true);assert.equal(calls,sent);
console.log("MX02_TRANSPORT_CONTRACT_PASS cases=8");
