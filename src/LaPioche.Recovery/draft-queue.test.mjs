// Deterministic draft queue tests: no browser, network, clock or material writes.
import {readFile} from "node:fs/promises";
import assert from "node:assert/strict";
const source=await readFile(new URL("./web/ui.js",import.meta.url),"utf8");
const queueSource=source.split("// MX03_DRAFT_QUEUE_BEGIN\n")[1].split("// MX03_DRAFT_QUEUE_END")[0];
const create=new Function(queueSource+"\nreturn createDraftQueue;")();
let serial=0,busy=false,allowed=true,results=[],timers=new Map();
const q=create({eligible:()=>allowed,isBusy:()=>busy,run:k=>results.push(k),schedule:fn=>{const id=++serial;timers.set(id,fn);return id},unschedule:id=>timers.delete(id)});
const tick=()=>{const batch=[...timers.values()];timers.clear();for(const fn of batch)fn();};
q.offer("a");q.offer("a");assert.equal(timers.size,1);tick();assert.deepEqual(results,["a"]);
q.offer("b");q.offer("c");tick();assert.deepEqual(results,["a","c"]);
busy=true;q.offer("d");assert.equal(timers.size,0);busy=false;q.wake();tick();assert.equal(results.at(-1),"d");
q.offer("e");busy=true;tick();assert.equal(results.at(-1),"d");busy=false;q.wake();tick();assert.equal(results.at(-1),"e");
q.offer("f");q.cancel();tick();assert.equal(results.at(-1),"e");
q.offer("g");allowed=false;tick();assert.equal(results.at(-1),"e");
allowed=true;q.offer("h");tick();q.wake();tick();assert.deepEqual(results,["a","c","d","e","h"]);
console.log("MX03_DRAFT_QUEUE_CONTRACT_PASS cases=7");
