// Deterministic draft queue tests: no browser, network, clock or material writes.
import {readFile} from "node:fs/promises";
import assert from "node:assert/strict";
const source=await readFile(new URL("./web/ui.js",import.meta.url),"utf8");
// Git checkout may use LF or CRLF. Match complete marker lines and fail explicitly.
function extractQueue(text){
    const lines=text.split(/\r?\n/);
    const begins=lines.map((line,i)=>line==="// MX03_DRAFT_QUEUE_BEGIN"?i:-1).filter(i=>i>=0);
    const ends=lines.map((line,i)=>line==="// MX03_DRAFT_QUEUE_END"?i:-1).filter(i=>i>=0);
    assert.equal(begins.length,1,"MX03_QUEUE_BEGIN_MARKER_COUNT");
    assert.equal(ends.length,1,"MX03_QUEUE_END_MARKER_COUNT");
    assert.ok(ends[0]>begins[0]+1,"MX03_QUEUE_MARKER_ORDER");
    return lines.slice(begins[0]+1,ends[0]).join("\n");
}
const queueSource=extractQueue(source);
const lf=source.replace(/\r\n/g,"\n");
assert.equal(extractQueue(lf),queueSource);
assert.equal(extractQueue(lf.replace(/\n/g,"\r\n")),queueSource);
assert.throws(()=>extractQueue("missing markers"),/MX03_QUEUE_BEGIN_MARKER_COUNT/);
assert.throws(()=>extractQueue("// MX03_DRAFT_QUEUE_END\n// MX03_DRAFT_QUEUE_BEGIN"),/MX03_QUEUE_MARKER_ORDER/);
assert.throws(()=>extractQueue("// MX03_DRAFT_QUEUE_BEGIN\n// MX03_DRAFT_QUEUE_BEGIN\n// MX03_DRAFT_QUEUE_END"),/MX03_QUEUE_BEGIN_MARKER_COUNT/);
console.log("MX03_QUEUE_EXTRACTION_PASS variants=2 invalid=3");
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
