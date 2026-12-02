"""D-175 browser presentation and typed, bounded event diagnostics."""
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import joint_run as original

REASONS = frozenset(('BROWSER_VISIBILITY_LOST','BROWSER_PAGE_LEFT','BROWSER_MAP_ERROR','BROWSER_IDLE_TIMEOUT','BROWSER_EVENT_IO','BROWSER_STATE_IO','BROWSER_START_TIMEOUT','BROWSER_PARITY','BROWSER_WEBGL','BROWSER_SCRIPT_ERROR'))
STAGES = frozenset(('INITIALISING','WAIT_START','ACTION','WINDOW_END'))


def replace_once(s,old,new):
    if s.count(old)!=1:raise ValueError('BROWSER_SOURCE_ANCHOR')
    return s.replace(old,new,1)


def page():
    html=replace_once(original.HTML,'<p id="status">Preparing. Keep this ordinary browser tab visible.</p>','<p id="warning" style="font-weight:bold;color:#9b301d">Stay on this tab until the page says FINISHED. Do not switch windows or tabs.</p><p id="status" role="status">Preparing local benchmark...</p><progress id="progress" max="100" value="0"></progress> <span id="remaining"></span>')
    js=original.JS
    replacements=[
        ("let filter=false, selected=-1, failed=false;\ndocument.addEventListener('visibilitychange',()=>{if(document.visibilityState!=='visible')failed=true});",'''let filter=false, selected=-1, failed=false, complete=false;
let phase='INITIALISING', index=-1, gate=0;
const warning=document.getElementById('warning'), progress=document.getElementById('progress'), remaining=document.getElementById('remaining');
const reasons=new Set(['BROWSER_VISIBILITY_LOST','BROWSER_PAGE_LEFT','BROWSER_MAP_ERROR','BROWSER_IDLE_TIMEOUT','BROWSER_EVENT_IO','BROWSER_STATE_IO','BROWSER_START_TIMEOUT','BROWSER_PARITY','BROWSER_WEBGL','BROWSER_SCRIPT_ERROR']);
function fail(reason){
 if(failed||complete)return;
 failed=true;reason=reasons.has(reason)?reason:'BROWSER_SCRIPT_ERROR';
 warning.textContent='Benchmark stopped. You may return to PowerShell. Do not rerun.';
 status.textContent='HELD: '+reason+' (interaction '+(index+1)+')';remaining.textContent='';
 fetch('/event',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({kind:'held',reason,stage:phase,index}),keepalive:true}).catch(()=>{});
}
function visible(){if(failed)throw Error('BROWSER_SCRIPT_ERROR');if(document.visibilityState!=='visible'){fail('BROWSER_VISIBILITY_LOST');throw Error('BROWSER_VISIBILITY_LOST')}}
function countdown(){remaining.textContent='Minimum window remaining: '+Math.max(0,Math.ceil((gate+60000-Date.now())/1000))+' s';}
document.addEventListener('visibilitychange',()=>{if(document.visibilityState!=='visible')fail('BROWSER_VISIBILITY_LOST')});
window.addEventListener('pagehide',()=>fail('BROWSER_PAGE_LEFT'));'''),
        ("map.on('error',()=>{failed=true});","map.on('error',()=>fail('BROWSER_MAP_ERROR'));"),
        ("no(Error('idle'))","no(Error('BROWSER_IDLE_TIMEOUT'))"),
        ("async function event(data){const r=await fetch('/event',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});if(!r.ok)throw Error('event');}","async function event(data){visible();try{const r=await fetch('/event',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});if(!r.ok)throw Error();}catch{throw Error('BROWSER_EVENT_IO')}}"),
        ("map.once('load',async()=>{try{","map.once('load',async()=>{try{\n visible();"),
        (" await event({kind:'ready',webgl2,parity:parity()});\n let gate=0;\n for(let i=0;i<300;i++){gate=(await (await fetch('/state')).json()).start_ms;if(Number.isFinite(gate)&&gate>0)break;if(i===299)throw Error('start');await delay(250)}",''' if(!webgl2)throw Error('BROWSER_WEBGL');if(!parity())throw Error('BROWSER_PARITY');
 await event({kind:'ready',webgl2:true,parity:true});visible();phase='WAIT_START';status.textContent='Browser ready. Starting automatically; stay on this tab.';
 for(let i=0;i<300;i++){visible();try{const r=await fetch('/state');if(!r.ok)throw Error();gate=(await r.json()).start_ms}catch{throw Error('BROWSER_STATE_IO')}if(Number.isFinite(gate)&&gate>0)break;if(i===299)throw Error('BROWSER_START_TIMEOUT');await delay(250)}
 phase='ACTION';countdown();'''),
        ("  if(failed||document.visibilityState!=='visible')throw Error('visibility');\n  await delay(Math.max(0,start+i*550-performance.now()));", "  index=i;visible();\n  await delay(Math.max(0,start+i*550-performance.now()));visible();"),
        ("if(!parity())throw Error('parity');","if(!parity())throw Error('BROWSER_PARITY');visible();"),
        ("status.textContent=(i+1)+'/100';","visible();status.textContent='Running: '+(i+1)+'/100 interactions complete';progress.value=i+1;countdown();"),
        (" await delay(Math.max(0,gate+60000-Date.now()));if(failed||document.visibilityState!=='visible')throw Error('visibility');\n await event({kind:'done',parity:parity(),visible:true});status.textContent='Local workload complete. Keep this tab open until instructed.';\n}catch{failed=true;status.textContent='HELD: local benchmark failed';try{await event({kind:'held'})}catch{}}});",''' phase='WINDOW_END';status.textContent='100/100 interactions complete. Finishing the required monitoring window.';
 while(Date.now()<gate+60000){visible();countdown();await delay(Math.min(250,Math.max(0,gate+60000-Date.now())))}
 visible();if(!parity())throw Error('BROWSER_PARITY');
 await event({kind:'done',parity:true,visible:true});visible();complete=true;
 warning.textContent='FINISHED: browser workload complete. You may return to PowerShell now; leave this tab open until instructed to close it.';
 status.textContent='100/100 interactions complete. Overall acceptance is pending controller review.';remaining.textContent='Window complete';
}catch(e){fail(e?.message)}});''')]
    for old,new in replacements:js=replace_once(js,old,new)
    return html,js


def stage(root,asset_dir):
    host,solver=original.stage(root,asset_dir);html,js=page()
    (host/'wwwroot'/'index.html').write_text(html,encoding='utf-8')
    (host/'wwwroot'/'joint.mjs').write_text(js,encoding='utf-8')
    return host,solver


def number(v):return type(v) in (int,float) and math.isfinite(v) and 0<=v<=10**16


def valid(row,seq):
    if type(row) is not dict or set(row)!=set(('seq','unix_ms','data')) or type(row['seq']) is not int or row['seq']!=seq or type(row['unix_ms']) is not int or not number(row['unix_ms']):return False
    d=row['data']
    if type(d) is not dict:return False
    k=d.get('kind')
    index=lambda: type(d.get('index')) is int and 0<=d['index']<100
    if k=='ready':return set(d)=={'kind','webgl2','parity'} and all(type(d[x]) is bool for x in ('webgl2','parity'))
    if k=='begin':return set(d)=={'kind','index'} and index()
    if k=='end':return set(d)=={'kind','index','action','ms','started_ms','ended_ms'} and index() and d['action'] in ('list','filter') and all(number(d[x]) for x in ('ms','started_ms','ended_ms'))
    if k=='done':return set(d)=={'kind','parity','visible'} and all(type(d[x]) is bool for x in ('parity','visible'))
    if k=='held':return set(d)=={'kind','reason','stage','index'} and isinstance(d['reason'],str) and d['reason'] in REASONS and isinstance(d['stage'],str) and d['stage'] in STAGES and type(d['index']) is int and -1<=d['index']<100
    return False


def prefix(path):
    if not path.exists():return {'rows':[],'status':'MISSING'}
    with path.open('rb') as f:raw=f.read(131073)
    if len(raw)>131072:return {'rows':[],'status':'CAP'}
    lines=raw.split(b'\n');tail=lines.pop();rows=[]
    for line in lines:
        if not line.strip():continue
        try:
            row=json.loads(line)
            if len(rows)>=204 or not valid(row,len(rows)+1):raise ValueError()
        except (ValueError,TypeError,OverflowError):return {'rows':rows,'status':'SCHEMA'}
        rows.append(row)
    return {'rows':rows,'status':'PARTIAL' if tail else 'READ'}


def checked_events(path,complete=False):
    p=prefix(path)
    if p['status']=='CAP':raise ValueError('EVENT_CAP')
    if p['status']=='SCHEMA':raise ValueError('EVENT_SCHEMA')
    for r in p['rows']:
        if r['data']['kind']=='held':raise ValueError(r['data']['reason'])
    if complete and (p['status']!='READ' or len(p['rows'])!=202):raise ValueError('EVENT_INCOMPLETE')
    return p['rows']


class Regression(unittest.TestCase):
    def test_page(self):
        html,js=page();self.assertIn('Stay on this tab',html);self.assertIn('FINISHED: browser workload complete',js);self.assertIn('gate+60000',js);self.assertIn('i<100',js);self.assertIn('i*550',js);self.assertNotIn('https://',js);self.assertIn('keepalive:true',js)
    def test_original_gate(self):
        rows=original.Regression().fixture()
        self.assertTrue(all(valid(r,i) for i,r in enumerate(rows,1)))
        self.assertEqual(original.browser_evidence(rows,1000,61000)['feedback_p95_ms'],40)
    def test_held(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'events';rows=original.Regression().fixture()[:3];rows.append({'seq':4,'unix_ms':1500,'data':{'kind':'held','reason':'BROWSER_VISIBILITY_LOST','stage':'ACTION','index':1}});p.write_text(''.join(json.dumps(r)+'\n' for r in rows));self.assertEqual(prefix(p)['rows'],rows)
            with self.assertRaisesRegex(ValueError,'BROWSER_VISIBILITY_LOST'):checked_events(p)
    def test_private_fields(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'events';r=original.Regression().fixture()[0];p.write_text(json.dumps(r)+'\n'+json.dumps(dict(r,private='secret'))+'\n');self.assertEqual(prefix(p),{'rows':[r],'status':'SCHEMA'})
            with self.assertRaisesRegex(ValueError,'EVENT_SCHEMA'):checked_events(p)
    def test_partial(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'events';r=original.Regression().fixture()[0];p.write_text(json.dumps(r)+'\n{"partial":');self.assertEqual(prefix(p),{'rows':[r],'status':'PARTIAL'});self.assertEqual(checked_events(p),[r])
            with self.assertRaisesRegex(ValueError,'EVENT_INCOMPLETE'):checked_events(p,complete=True)
    def test_cap(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'events';p.write_bytes(b'x'*131073)
            with self.assertRaisesRegex(ValueError,'EVENT_CAP'):checked_events(p)
    def test_invalid_reason(self):
        self.assertFalse(valid({'seq':1,'unix_ms':1,'data':{'kind':'held','reason':'SECRET','stage':'ACTION','index':0}},1))
    def test_stage(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);host=root/'host';solver=root/'solver';(host/'wwwroot').mkdir(parents=True);solver.mkdir()
            with patch.object(original,'stage',return_value=(host,solver)) as old: self.assertEqual(stage(root,None),(host,solver));old.assert_called_once_with(root,None)
            h,j=page();self.assertEqual((host/'wwwroot'/'index.html').read_text(encoding='utf-8'),h);self.assertEqual((host/'wwwroot'/'joint.mjs').read_text(encoding='utf-8'),j)


if __name__=='__main__':unittest.main(verbosity=2)
