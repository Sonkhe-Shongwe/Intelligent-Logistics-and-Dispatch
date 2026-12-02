"""D-171 dormant physical joint proof source. Default CLI: offline tests only."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.request

import joint_components as components

HERE = Path(__file__).resolve().parent
ENABLED = False
HOST_PROJECT = '''<Project Sdk="Microsoft.NET.Sdk.Web"><PropertyGroup><TargetFramework>net10.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings><Nullable>enable</Nullable><RuntimeFrameworkVersion>10.0.15</RuntimeFrameworkVersion><RollForward>Disable</RollForward><NuGetAudit>false</NuGetAudit><UseSharedCompilation>false</UseSharedCompilation></PropertyGroup></Project>'''
HOST = '''var b = WebApplication.CreateBuilder(args);
b.WebHost.ConfigureKestrel(o => o.Limits.MaxRequestBodySize = 4096);
var app = b.Build();
var root = Directory.GetCurrentDirectory();
var gate = new object(); int seq = 0;
app.Use(async (c, next) => {
    if (c.Request.Host.Host != "127.0.0.1") { c.Response.StatusCode=403; return; }
    c.Response.Headers["Cache-Control"]="no-store";
    c.Response.Headers["Content-Security-Policy"]="default-src 'none'; script-src 'self'; worker-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self'; font-src 'self'; base-uri 'none'; frame-ancestors 'none'";
    await next();
});
var types = new Microsoft.AspNetCore.StaticFiles.FileExtensionContentTypeProvider();
types.Mappings[".mjs"]="text/javascript";
app.UseDefaultFiles(); app.UseStaticFiles(new StaticFileOptions { ContentTypeProvider=types });
app.MapGet("/state", () => {
    var file=Path.Combine(root,"start");
    return Results.Json(new { start_ms=File.Exists(file) ? long.Parse(File.ReadAllText(file), System.Globalization.CultureInfo.InvariantCulture) : 0L });
});
app.MapPost("/event", async Task<IResult> (HttpContext c) => {
    if (c.Request.Headers.Origin.ToString() != "http://"+c.Request.Host.Value) return Results.StatusCode(403);
    using var doc = await System.Text.Json.JsonDocument.ParseAsync(c.Request.Body);
    lock(gate) {
        if(seq>=204) return Results.StatusCode(409);
        var row = new { seq=++seq, unix_ms=DateTimeOffset.UtcNow.ToUnixTimeMilliseconds(), data=doc.RootElement };
        File.AppendAllText(Path.Combine(root,"events.jsonl"), System.Text.Json.JsonSerializer.Serialize(row)+"\\n");
    }
    return Results.Ok();
});
app.Run();'''
HTML = '''<!doctype html><html lang="en"><meta charset="utf-8"><title>LaPioché joint fictional workload</title><link rel="stylesheet" href="/maplibre-gl.css"><style>body{font:16px sans-serif}main{display:flex;height:85vh}#list{width:24%;overflow:auto}#map{flex:1}button{display:block;width:100%;padding:4px}button[aria-pressed=true]{background:#ffd080}</style><h2>Fictional local map, no provider geography</h2><p id="status">Preparing. Keep this ordinary browser tab visible.</p><main><div id="list"></div><div id="map"></div></main><script type="module" src="/joint.mjs"></script></html>'''
JS = '''import {Map,setWorkerUrl,setWorkerCount} from './maplibre-gl.mjs';
setWorkerUrl(location.origin+'/maplibre-gl-worker.mjs');setWorkerCount(1);
const A=Array.from({length:150},(_,i)=>({type:'Feature',id:i,properties:{id:i,active:i%2===0},geometry:{type:'Point',coordinates:[28+(i%15-7)*.025,-26+(Math.floor(i/15)-4.5)*.025]}}));
const T=Array.from({length:100},(_,i)=>({type:'Feature',id:i,properties:{id:i},geometry:{type:'LineString',coordinates:[A[i].geometry.coordinates,A[i+15].geometry.coordinates]}}));
const fc=features=>({type:'FeatureCollection',features});
const list=document.getElementById('list'), status=document.getElementById('status');
let filter=false, selected=-1, failed=false;
document.addEventListener('visibilitychange',()=>{if(document.visibilityState!=='visible')failed=true});
const map=new Map({container:'map',center:[28,-26],zoom:9,style:{version:8,sources:{},layers:[{id:'base',type:'background',paint:{'background-color':'#edf3f7'}}]},attributionControl:false,renderWorldCopies:false,interactive:false});
map.on('error',()=>{failed=true});
const ids=()=>A.filter(x=>!filter||x.properties.active).map(x=>x.id);
const render=l=>[...new Set(map.queryRenderedFeatures({layers:[l]}).map(x=>x.properties.id))].sort((a,b)=>a-b);
function update(){list.replaceChildren(...ids().map(i=>{const b=document.createElement('button');b.textContent='Fictional asset '+i;b.dataset.id=i;b.setAttribute('aria-pressed',String(i===selected));return b}));map.setFilter('assets',filter?['==',['get','active'],true]:null);map.setFilter('selected',['==',['get','id'],selected]);}
function parity(){return JSON.stringify(render('assets'))===JSON.stringify(ids())&&JSON.stringify([...list.children].map(x=>+x.dataset.id))===JSON.stringify(ids())&&render('routes').length===100&&JSON.stringify(render('selected'))===JSON.stringify(selected<0?[]:[selected])&&JSON.stringify([...list.querySelectorAll('[aria-pressed=true]')].map(x=>+x.dataset.id))===JSON.stringify(selected<0?[]:[selected]);}
const idle=()=>new Promise((ok,no)=>{const timer=setTimeout(()=>no(Error('idle')),3000);map.once('idle',()=>{clearTimeout(timer);ok()});map.triggerRepaint()});
const delay=ms=>new Promise(ok=>setTimeout(ok,ms));
async function event(data){const r=await fetch('/event',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});if(!r.ok)throw Error('event');}
map.once('load',async()=>{try{
 map.addSource('assets',{type:'geojson',data:fc(A)});map.addSource('routes',{type:'geojson',data:fc(T)});
 map.addLayer({id:'routes',type:'line',source:'routes',paint:{'line-color':'#385f89','line-width':2}});map.addLayer({id:'assets',type:'circle',source:'assets',paint:{'circle-radius':5,'circle-color':'#17508e'}});map.addLayer({id:'selected',type:'circle',source:'assets',filter:['==',['get','id'],-1],paint:{'circle-radius':9,'circle-color':'#e38b20'}});
 map.fitBounds([[27.72,-26.25],[28.32,-25.65]],{padding:35,duration:0});update();await idle();
 const gl=document.createElement('canvas').getContext('webgl2');const webgl2=!!gl;gl?.getExtension('WEBGL_lose_context')?.loseContext();
 await event({kind:'ready',webgl2,parity:parity()});
 let gate=0;
 for(let i=0;i<300;i++){gate=(await (await fetch('/state')).json()).start_ms;if(Number.isFinite(gate)&&gate>0)break;if(i===299)throw Error('start');await delay(250)}
 const start=performance.now();
 for(let i=0;i<100;i++){
  if(failed||document.visibilityState!=='visible')throw Error('visibility');
  await delay(Math.max(0,start+i*550-performance.now()));
  await event({kind:'begin',index:i});const t=performance.now();
  if(i%2===0){const choices=ids().filter(x=>x!==selected);selected=choices[i%choices.length]}else{filter=!filter;if(!ids().includes(selected))selected=-1}
  update();await idle();const end=performance.now(), ms=end-t;if(!parity())throw Error('parity');
  await event({kind:'end',index:i,action:i%2===0?'list':'filter',ms,started_ms:performance.timeOrigin+t,ended_ms:performance.timeOrigin+end});status.textContent=(i+1)+'/100';
 }
 await delay(Math.max(0,gate+60000-Date.now()));if(failed||document.visibilityState!=='visible')throw Error('visibility');
 await event({kind:'done',parity:parity(),visible:true});status.textContent='Local workload complete. Keep this tab open until instructed.';
}catch{failed=true;status.textContent='HELD: local benchmark failed';try{await event({kind:'held'})}catch{}}});
'''
NUGET = '<configuration><packageSources><clear /></packageSources><fallbackPackageFolders><clear /></fallbackPackageFolders><auditSources><clear /></auditSources></configuration>'


def stage(root, asset_dir, source=HERE):
    """Copy only reviewed inputs into a disposable directory; no acquisition."""
    host=root/'host'; solver=root/'solver'; host.mkdir(); solver.mkdir(); www=host/'wwwroot'; www.mkdir()
    pins=json.loads((source/'map-s2'/'pins.json').read_text(encoding='utf-8'))['archive']['assets']
    for name,size,digest in pins:
        p=asset_dir/Path(name).name
        if p.is_symlink() or not p.is_file() or p.stat().st_size!=size: raise ValueError('ASSET_MISSING')
        raw=p.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=digest: raise ValueError('ASSET_PIN')
        (www/p.name).write_bytes(raw)
    for name,raw in components.source_bytes(source/'managed-d145').items(): (solver/name).write_bytes(raw)
    for folder in (host,solver):
        (folder/'global.json').write_text('{"sdk":{"version":"10.0.404","rollForward":"disable","allowPrerelease":false}}',encoding='utf-8')
        (folder/'NuGet.Config').write_text(NUGET,encoding='utf-8')
    (host/'Joint.csproj').write_text(HOST_PROJECT,encoding='utf-8');(host/'Program.cs').write_text(HOST,encoding='utf-8')
    (www/'index.html').write_text(HTML,encoding='utf-8');(www/'joint.mjs').write_text(JS,encoding='utf-8')
    return host,solver


def build(folder,project,dotnet,env,execute=subprocess.run,report=lambda r:None):
    def cmd(args):
        p=execute([str(dotnet),*args],cwd=folder,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=90,check=False)
        report({'step':args[0],'exit':p.returncode,'output_bytes':len(p.stdout),'output_sha256':hashlib.sha256(p.stdout).hexdigest(),'diagnostic_codes':sorted({x.decode('ascii') for x in re.findall(rb'\b(?:CS|NU|NETSDK|MSB)\d{4}\b',p.stdout)})[:16]})
        if p.returncode: raise ValueError('RESTORE_HELD' if args[0]=='restore' else 'BUILD_HELD')
    props=['-p:ImportDirectoryBuildProps=false','-p:ImportDirectoryBuildTargets=false','-p:RestoreAdditionalProjectSources=','-p:RestoreFallbackFolders=','-p:NuGetAudit=false','-p:UseSharedCompilation=false']
    cmd(['restore',project,'--configfile','NuGet.Config','--no-http-cache','--disable-build-servers',*props])
    components.empty_restore(json.loads((folder/'obj'/'project.assets.json').read_text(encoding='utf-8-sig')))
    cmd(['build',project,'--no-restore','--disable-build-servers','-c','Release',*props])


def events(path):
    if not path.exists(): return []
    raw=path.read_bytes()
    if len(raw)>131072: raise ValueError('EVENT_CAP')
    return [json.loads(x) for x in raw.splitlines()[:-1] if x] if not raw.endswith(b'\n') else [json.loads(x) for x in raw.splitlines() if x]


def browser_evidence(rows,start_ms,end_ms):
    if len(rows)!=202 or [r['seq'] for r in rows]!=list(range(1,203)): raise ValueError('EVENT_COUNT')
    if rows[0]['data']!={'kind':'ready','webgl2':True,'parity':True} or rows[-1]['data']!={'kind':'done','parity':True,'visible':True}: raise ValueError('BROWSER_GATE')
    times=[]; intervals=[]; prior=start_ms
    for i in range(100):
        a,b=rows[1+2*i:3+2*i]; x,y=a['data'],b['data']; t,z=a['unix_ms'],b['unix_ms']
        if x!={'kind':'begin','index':i} or y.get('kind')!='end' or y.get('index')!=i or y.get('action')!=('list' if i%2==0 else 'filter'): raise ValueError('EVENT_ORDER')
        ms=y.get('ms');
        if type(ms) not in (int,float) or not 0<=ms<=3000 or not prior<=t<=z<=end_ms: raise ValueError('EVENT_TIME')
        begin,finish=y.get('started_ms'),y.get('ended_ms')
        if not all(type(v) in (int,float) for v in (begin,finish)) or not t-5<=begin<=finish<=z+5 or not start_ms<=begin<=finish<=end_ms or abs((finish-begin)-ms)>5: raise ValueError('ACTION_TIME')
        prior=z;times.append(ms);intervals.append((begin,finish))
    if not prior<=rows[-1]['unix_ms'] or not end_ms<=rows[-1]['unix_ms']<=end_ms+1750: raise ValueError('EVENT_TIME')
    p95=sorted(times)[94]
    if p95>500: raise ValueError('FEEDBACK')
    return {'feedback_p95_ms':p95,'intervals':intervals}


def concurrent(browser,worker_start,worker_end):
    return any(a<worker_end and worker_start<b for a,b in browser['intervals'])


def main():
    # Intentionally no owner execution or asset acquisition entry point yet.
    if len(sys.argv)!=1 or ENABLED: print('DISABLED');return 2
    unittest.main(verbosity=2)


class Regression(unittest.TestCase):
    def fixture(self):
        rows=[{'seq':1,'unix_ms':0,'data':{'kind':'ready','webgl2':True,'parity':True}}]
        for i in range(100):
            rows.append({'seq':len(rows)+1,'unix_ms':1000+i*550,'data':{'kind':'begin','index':i}})
            rows.append({'seq':len(rows)+1,'unix_ms':1040+i*550,'data':{'kind':'end','index':i,'action':'list' if i%2==0 else 'filter','ms':40,'started_ms':1000+i*550,'ended_ms':1040+i*550}})
        rows.append({'seq':202,'unix_ms':61000,'data':{'kind':'done','parity':True,'visible':True}});return rows
    def test_browser(self): self.assertEqual(browser_evidence(self.fixture(),1000,61000)['feedback_p95_ms'],40)
    def test_overlap(self):
        b=browser_evidence(self.fixture(),1000,61000);self.assertTrue(concurrent(b,1001,1020));self.assertFalse(concurrent(b,1200,1300))
    def test_order(self):
        r=self.fixture();r[2]['data']['index']=2
        with self.assertRaisesRegex(ValueError,'EVENT_ORDER'):browser_evidence(r,1000,61000)
    def test_late(self):
        with self.assertRaisesRegex(ValueError,'EVENT_TIME'):browser_evidence(self.fixture(),1000,10000)
    def test_latency(self):
        r=self.fixture()
        for i in range(6):
            row=r[2+i*2];row['unix_ms']+=461;row['data']['ms']=501;row['data']['ended_ms']+=461
        with self.assertRaisesRegex(ValueError,'FEEDBACK'):browser_evidence(r,1000,61000)
    def test_action_time(self):
        r=self.fixture();r[2]['data']['started_ms']=0
        with self.assertRaisesRegex(ValueError,'ACTION_TIME'):browser_evidence(r,1000,61000)
    def test_visibility_window(self):
        r=self.fixture();r[-1]['unix_ms']=60000
        with self.assertRaisesRegex(ValueError,'EVENT_TIME'):browser_evidence(r,1000,61000)
    def test_partial_event(self):
        with tempfile.TemporaryDirectory() as p:
            path=Path(p)/'events';path.write_bytes(b'{"a":1}\n{"a":');self.assertEqual(events(path),[{'a':1}])
    def test_no_provider(self):
        self.assertNotIn('/ofm/',JS);self.assertNotIn('/mode/',JS);self.assertNotIn('https://',JS)
    def test_disabled(self):self.assertFalse(ENABLED)


if __name__=='__main__':sys.exit(main())
