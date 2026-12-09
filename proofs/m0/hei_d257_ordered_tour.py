"""D257 ordered-tour proof. Default mode runs offline tests; live entry gated by manifest."""
import datetime as dt
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
TASK='HEIGIT-ORDERED-TOUR-01'
PINS={
    'hei_h02_offline.py':'7ccb22ced75e9283e0ba98ba828376b9d19d550971b90f195fc1611f86e3b254',
    'hei_stage_a_transport.py':'599cfaf471dc177bcd4f87c2af97d52731f98617a6f39b5fa7049ec8ad54caaf',
    'hei_d249_pilot_live.py':'da85d780d225532c50e8df2bf243c40fd80e9ae27a07f66901b50869c7de3900'}
CODES={'OK','PREFLIGHT','REPLAY','CANCELLED','KEY','WATCHDOG','DEADLINE','AUTH','QUOTA','FORBIDDEN',
       'HTTP_FAILURE','TRANSPORT','RESPONSE','QUERY','PROVENANCE','SNAP','METRIC','JOIN','BRIDGE','WARNING','GRAPH','RECORD','UNKNOWN','CHILD','NO_ROUTE'}
CAP=2097152

def need(ok,code='PREFLIGHT'):
    if not ok: raise ValueError(code)

def sha(raw): return hashlib.sha256(raw).hexdigest()
def pin(path): return sha(path.read_bytes().replace(b'\r\n',b'\n'))
def canonical(x): return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode('ascii')
def uniq(pairs):
    out={}
    for k,v in pairs:
        need(k not in out,'RESPONSE');out[k]=v
    return out

def parse(raw):
    return json.loads(raw.decode('utf-8'),object_pairs_hook=uniq,parse_constant=lambda _:need(False,'RESPONSE'))

def deps():
    for name,value in PINS.items(): need(pin(HERE/name)==value)
    import hei_h02_offline as h
    import hei_stage_a_transport as t
    import hei_d249_pilot_live as prior
    return h,t,prior

def manifest():
    return json.loads((HERE/'hei_d257_ordered_tour_contract.json').read_text(encoding='utf-8'))

def body(i,m=None):
    if m is None:m=manifest()
    need(type(i) is int and 0<=i<8)
    raw=m['cases'][i]['body_ascii'].encode('ascii')
    need(canonical(parse(raw))==raw)
    return raw

def exact(a,b):
    if isinstance(b,dict):return isinstance(a,dict) and set(a)==set(b) and all(exact(a[k],v) for k,v in b.items())
    if isinstance(b,list):return isinstance(a,list) and len(a)==len(b) and all(exact(x,y) for x,y in zip(a,b))
    if type(b) in (int,float):return type(a) in (int,float) and math.isfinite(a) and a==b
    return type(a) is type(b) and a==b

def tenths(x,limit):
    need(type(x) in (int,float) and math.isfinite(x) and 0<x<=limit,'METRIC')
    n=round(x*10);need(n>0 and abs(x*10-n)<=1e-6,'METRIC')
    return n

def stamp(x):
    need(type(x) is str and re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z',x) is not None,'PROVENANCE')
    return dt.datetime.strptime(x,'%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=dt.timezone.utc)

def now(): return dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')

def normalise(i,raw,captured,h,t,m=None):
    if m is None:m=manifest()
    expected=parse(body(i,m));case=m['cases'][i];stamp(captured)
    need(type(raw) is bytes and 0<len(raw)<=1048576,'RESPONSE')
    x=parse(raw);engine,graph=t.provenance(x,'driving-hgv','routing');q=x['metadata']['query']
    for k in ('coordinates','units','continue_straight'):
        need(exact(q.get(k),expected[k]),'QUERY')
    for k in ('preference','geometry','instructions','radiuses'):
        if k in q:need(exact(q[k],expected[k]),'QUERY')
    need(not q.get('bearings') and not q.get('skip_segments'),'QUERY')
    opts=q['options'];r=dict(opts['profile_params']['restrictions']);r.setdefault('hazmat',False)
    need(opts.get('vehicle_type')=='hgv' and exact(r,expected['options']['profile_params']['restrictions']),'QUERY')
    need(x['type']=='FeatureCollection' and type(x['features']) is list and len(x['features'])==1,'RESPONSE')
    f=x['features'][0];g=f['geometry'];properties=f['properties'];coords=g['coordinates']
    need(f['type']=='Feature' and g['type']=='LineString' and type(coords) is list and 2<=len(coords)<=20000,'RESPONSE')
    need(not properties.get('warnings') and not x.get('warnings'),'WARNING')
    path=list(map(h.xy,coords));indices=properties['way_points'];segments=properties['segments'];n=len(expected['coordinates'])
    need(type(indices) is list and len(indices)==n and all(type(v) is int for v in indices) and indices[0]==0 and indices[-1]==len(path)-1 and all(a<b for a,b in zip(indices,indices[1:])),'SNAP')
    snaps=[math.dist(path[j],h.xy(k)) for j,k in zip(indices,expected['coordinates'])]
    need(max(snaps)<=10 and type(segments) is list and len(segments)==n-1,'SNAP')
    rail=[h.xy(p) for direction in h.PROBES for p in direction[1:3]]
    if case['height']==3.5:
        need(all(h.point_segment(p,a,b)>25 for p in rail for a,b in zip(path,path[1:])),'BRIDGE')
    dist=[];duration=[];indices_mm=[];controls=[];offset=0
    for j,(start,end,segment) in enumerate(zip(indices,indices[1:],segments)):
        ps=path[start:end+1];lengths=[math.dist(a,b) for a,b in zip(ps,ps[1:])];length=math.fsum(lengths)
        dm=tenths(segment['distance'],50000);ds=tenths(segment['duration'],86400)
        need(min(lengths)>0 and 0<length<=50000 and abs(dm/10-length)<=max(20,.15*length),'METRIC')
        if j:
            a,b,c=path[start-1],path[start],path[start+1]
            u=(a[0]-b[0],a[1]-b[1]);v=(c[0]-b[0],c[1]-b[1]);lu=math.hypot(*u);lv=math.hypot(*v)
            need(lu>0 and lv>0,'JOIN')
            dot=(u[0]/lu)*(v[0]/lv)+(u[1]/lu)*(v[1]/lv);cross=(u[0]/lu)*(v[1]/lv)-(u[1]/lu)*(v[0]/lv)
            need(not (dot>0 and abs(cross)<=1e-12),'JOIN')
        pair=case['sequence'][j:j+2]
        if pair in ('AB','BA'):
            control=(0 if pair=='AB' else 2)+(case['height']==3.5)
            verdict=h.classify(coords[start:end+1],control)
            need(verdict in ('TRAVERSES','AVOIDS'),'BRIDGE')
            if case['height']==3.5:need(verdict=='AVOIDS','BRIDGE')
            elif case['sequence']=='ABA' or j==0:need(verdict=='TRAVERSES','BRIDGE')
            sign=1 if pair=='AB' else -1
            for probe in map(h.xy,h.PROBES[control//2][1:3]):
                need(not any((b[0]-a[0])*sign<0 and min(a[0],b[0])<=probe[0]<=max(a[0],b[0]) and h.point_segment(probe,a,b)<=8 for a,b in zip(ps,ps[1:])),'BRIDGE')
        else:verdict='NOT_CONTROL'
        controls.append(verdict);dist.append(dm);duration.append(ds)
        walked=0.;local=[offset]
        for delta in lengths:
            walked+=delta;local.append(offset+math.floor(walked/length*dm*100+.5))
        local[-1]=offset+dm*100
        need(all(a<b for a,b in zip(local,local[1:])),'METRIC')
        indices_mm.extend(local if j==0 else local[1:]);offset=local[-1]
    need(sum(dist)==tenths(properties['summary']['distance'],50000) and sum(duration)==tenths(properties['summary']['duration'],86400),'METRIC')
    return dict(schema=1,index=i,case_id=case['id'],request_sha256=sha(body(i,m)),profile=expected['options']['profile_params']['restrictions'],
                engine=engine,graph=graph,captured=captured,geometry=coords,way_points=indices,segment_distance_tenths=dist,
                segment_duration_tenths=duration,cumulative_mm=indices_mm,snap_m=snaps,bridge_controls=controls,
                status='Bounded feasibility only',attribution='© openrouteservice by HeiGIT | Data from OpenStreetMap',
                licence='https://creativecommons.org/licenses/by-sa/4.0/',underlying='https://www.openstreetmap.org/copyright',
                modification='Selected geometry/metrics; derived cumulative index and snap checks; no raw response',
                disclaimer='Fictional development only; not legal routing or navigation advice')

def preflight(head):
    h,t,p=deps();m=manifest()
    need(re.fullmatch('[0-9a-f]{40}',head) is not None)
    need(p.git('rev-parse','HEAD')==head and p.git('branch','--show-current')=='main' and p.git('rev-parse','refs/remotes/origin/main')==head and not p.git('status','--porcelain') and p.git('remote','get-url','origin') in p.ORIGINS)
    need(m['mode']=='OWNER_LOCAL_ONCE' and m['authority']=='D-257' and m['task']==TASK and m['max_attempts']==8 and m['launcher_sha256']==pin(Path(__file__)) and m['request_hashes']==[sha(body(i,m)) for i in range(8)])
    need(m['retention']==dict(max_records=8,preview_age_hours=24,private_only=True,raw_payload=False))
    s=json.loads((ROOT/'CONTINUATION_STATE.json').read_text(encoding='utf-8'));o=s['operation']
    need(o['id']==TASK and o['state']=='AUTHORISED_AWAITING_OWNER' and o['consumed'] is False)
    return h,t,p,m

def journal(p,create=False):
    path=ROOT/'.runtime'/'routing'/TASK;relative=path.relative_to(ROOT).as_posix()
    need(p.git('check-ignore','--',relative+'/receipt.json')!='' and not p.git('ls-files','--',relative))
    for x in (ROOT,ROOT/'.runtime',ROOT/'.runtime'/'routing'):
        if create and x!=ROOT:
            try:x.mkdir(mode=0o700)
            except FileExistsError:pass
        if x.exists() or x.is_symlink():p.plain_dir(x)
    if path.exists() or path.is_symlink():p.plain_dir(path)
    return path

def worker(head,i,key):
    h,t,p,m=preflight(head);root=journal(p);p.plain_dir(root)
    grant=dict(task=TASK,head=head,index=i)
    need(not (root/'receipt.json').exists() and json.loads((root/'started.json').read_text())==dict(task=TASK,head=head))
    need(json.loads((root/f'grant-{i:02}.json').read_text())==grant)
    p.write_once(root/f'claim-{i:02}.json',grant)
    # Reviewed existing transport stops on every non-200. Do not infer no-route
    # from a failed HTTP request; no retry or raw error payload retained.
    raw=t.exchange(h.PATH,body(i,m),key,time.monotonic()+20)
    return dict(code='OK',record=normalise(i,raw,now(),h,t,m))

def child(head,i,key,timeout):
    try:
        r=subprocess.run([sys.executable,'-E','-s','-B',str(Path(__file__)),'--child',head,str(i)],input=key.encode('ascii'),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout,check=False)
        if r.returncode or r.stderr or len(r.stdout)>CAP:return dict(code='CHILD')
        return parse(r.stdout)
    except subprocess.TimeoutExpired:return dict(code='WATCHDOG')
    except (OSError,ValueError):return dict(code='CHILD')

def receipt(head,code,count,retained):
    return dict(task=TASK,source_sha=head,code=code if code in CODES else 'UNKNOWN',
                disposition='REVIEW_REQUIRED' if code=='OK' else 'HELD',attempts_reserved_upper_bound=count,
                validated_retained=retained,attribution='© openrouteservice by HeiGIT | Data from OpenStreetMap',
                licence='https://creativecommons.org/licenses/by-sa/4.0/')

def sequence(root,head,key,p,m,execute=child,clock=time.monotonic,sleep=time.sleep,at=now):
    count=retained=0;start=clock();identity=None;code='UNKNOWN'
    try:
        p.plain_dir(root)
        for i in range(8):
            if i:sleep(3)
            timeout=min(20,240-(clock()-start))
            if timeout<=0:code='DEADLINE';break
            p.write_once(root/f'grant-{i:02}.json',dict(task=TASK,head=head,index=i));count+=1
            begin=clock();result=execute(head,i,key,timeout)
            if clock()-begin>timeout or clock()-start>240:code='DEADLINE';break
            code=result.get('code','CHILD')
            if type(code) is not str or code not in CODES:code='CHILD'
            if code!='OK':break
            r=result.get('record');expected=parse(body(i,m))
            fields={'schema','index','case_id','request_sha256','profile','engine','graph','captured','geometry','way_points','segment_distance_tenths','segment_duration_tenths','cumulative_mm','snap_m','bridge_controls','status','attribution','licence','underlying','modification','disclaimer'}
            if type(r) is not dict or set(r)!=fields or r['index']!=i or r['case_id']!=m['cases'][i]['id'] or r['request_sha256']!=sha(body(i,m)) or not exact(r['profile'],expected['options']['profile_params']['restrictions']) or r['status']!='Bounded feasibility only' or r['attribution']!='© openrouteservice by HeiGIT | Data from OpenStreetMap' or r['licence']!='https://creativecommons.org/licenses/by-sa/4.0/' or not dt.timedelta(0)<=stamp(at())-stamp(r['captured'])<=dt.timedelta(hours=24):code='RECORD';break
            current=(r['engine'],r['graph'])
            if identity is not None and current!=identity:code='GRAPH';break
            identity=current;target=root/f'record-{i:02}.json';digest=p.write_once(target,r)
            need(sha(target.read_bytes())==digest,'RECORD');retained+=1
        else:code='OK'
    except (Exception,KeyboardInterrupt):code='UNKNOWN';count=8
    return receipt(head,code,count,retained)

def owner(head):
    root=None
    try:
        _,t,p,m=preflight(head);root=journal(p,True)
        if root.exists() or root.is_symlink():return receipt(head,'REPLAY',8,0)
        print('Confirm existing free account, unchanged applicable terms, no billing/payment/trial/upgrade, at least 8 Directions remaining, no concurrent use. Private retention only.')
        if input('Type START only if all conditions hold: ')!='START':return receipt(head,'CANCELLED',0,0)
        root.mkdir(mode=0o700,exist_ok=False);p.plain_dir(root);p.write_once(root/'started.json',dict(task=TASK,head=head))
        try:key=t.key_input()
        except (Exception,KeyboardInterrupt):r=receipt(head,'KEY',0,0)
        else:
            try:r=sequence(root,head,key,p,m)
            finally:del key
        p.write_once(root/'receipt.json',r);return r
    except (Exception,KeyboardInterrupt):
        claimed=root is not None and (root.exists() or root.is_symlink())
        return receipt(head,'UNKNOWN' if claimed else 'PREFLIGHT',8 if claimed else 0,0)

class Tests(unittest.TestCase):
    def test_request_pairs(self):
        m=manifest();self.assertEqual(len({sha(body(i,m)) for i in range(8)}),8)
        for i in range(0,8,2):
            a,b=map(parse,(body(i,m),body(i+1,m)));a['options']['profile_params']['restrictions']['height']=3.5
            self.assertEqual(a,b);self.assertIs(a['continue_straight'],True)
    def test_tenths(self):
        self.assertEqual(tenths(37.7,100),377)
        for v in (True,0,-1,1.23,float('inf')):
            with self.assertRaises(ValueError):tenths(v,100)
    def test_exact(self):
        self.assertFalse(exact(True,1));self.assertTrue(exact(6.0,6));self.assertFalse(exact([1],[1,2]))
    def test_parse(self):
        with self.assertRaises(ValueError):parse(b'{"x":1,"x":2}')
    def test_watchdog(self):
        with patch('subprocess.run',side_effect=subprocess.TimeoutExpired('mock',20)):
            self.assertEqual(child('a'*40,0,'synthetic',20),dict(code='WATCHDOG'))
    def test_preflight_locked(self):
        h,t,p=deps();m=manifest()
        with patch(__name__+'.manifest',return_value={**m,'mode':'APPROVED_PREPARATION_NOT_ACTIVATED'}):
            values={'rev-parse HEAD':'a'*40,'branch --show-current':'main','rev-parse refs/remotes/origin/main':'a'*40,'status --porcelain':'','remote get-url origin':p.ORIGINS[0]}
            with patch.object(p,'git',side_effect=lambda *a:values[' '.join(a)]):
                with self.assertRaises(ValueError):preflight('a'*40)
    def test_transport_non200(self):
        from unittest.mock import Mock
        h,t,p=deps();response=Mock(status=404);connection=Mock();connection.getresponse.return_value=response
        with patch('http.client.HTTPSConnection',return_value=connection):
            with self.assertRaisesRegex(t.Held,'HTTP_FAILURE'):t.exchange(h.PATH,body(0),'synthetic-key',time.monotonic()+20)
        connection.request.assert_called_once();response.read1.assert_not_called()
    def test_join_reject(self):
        x=self.fixture(1);p=x['features'][0]['properties'];coords=x['features'][0]['geometry']['coordinates'];idx=p['way_points'][1]
        coords[idx+1]=coords[idx-1]
        with self.assertRaises(ValueError):self.record(1,x)
    def test_source_pins(self):
        h,t,p=deps();self.assertEqual(h.PATH,'/openrouteservice/v2/directions/driving-hgv/geojson')
        self.assertEqual(len(manifest()['cases']),8)
    def fixture(self,i):
        h,t,p=deps();m=manifest();q=parse(body(i,m));q['profile']='driving-hgv';a,b=q['coordinates'][:2]
        if i==0:legs=[[a,*map(list,h.PROBES[0]),b],[b,*map(list,h.PROBES[1]),a]]
        elif i==1:legs=[[a,[18.468,-34.105],[18.470,-34.105],b],[b,[18.471,-34.106],[18.471,-34.104],[18.468,-34.104],a]]
        else:
            # Mock paths only: deliberately different north-side turns at each
            # waypoint, plus the fixed eastbound low AB bridge control.
            legs=[]
            seq=m['cases'][i]['sequence']
            for j,(start,end) in enumerate(zip(q['coordinates'],q['coordinates'][1:])):
                if i%2==0 and seq[j:j+2]=='AB':
                    legs.append([start,*map(list,h.PROBES[0]),end])
                else:
                    legs.append([start,[18.4665+j*.002,-34.1045-j*.0002],end])
        coords=[];indices=[0];segments=[]
        for j,leg in enumerate(legs):
            coords.extend(leg if j==0 else leg[1:]);indices.append(len(coords)-1)
            path=list(map(h.xy,leg));distance=round(math.fsum(math.dist(x,y) for x,y in zip(path,path[1:])),1)
            segments.append(dict(distance=distance,duration=round(distance/10,1)))
        summary={k:round(sum(s[k] for s in segments),1) for k in ('distance','duration')}
        return dict(type='FeatureCollection',features=[dict(type='Feature',geometry=dict(type='LineString',coordinates=coords),properties=dict(summary=summary,segments=segments,way_points=indices))],metadata=dict(service='routing',query=q,engine=dict(version='10.1.2',graph_date='2026-12-01T00:00:00Z')))
    def record(self,i,x=None):
        h,t,_=deps()
        return normalise(i,canonical(self.fixture(i) if x is None else x),'2026-12-09T05:00:00Z',h,t)
    def test_available_geometry(self):
        for i in range(8):
            with self.subTest(i=i):
                r=self.record(i)
                self.assertEqual(len(r['segment_distance_tenths']),len(manifest()['cases'][i]['sequence'])-1)
                self.assertEqual(r['cumulative_mm'][-1],sum(r['segment_distance_tenths'])*100)
                self.assertEqual(r['way_points'][-1],len(r['geometry'])-1)
                self.assertTrue(all(a<b for a,b in zip(r['cumulative_mm'],r['cumulative_mm'][1:])))
                if i in (0,1):self.assertEqual(r['bridge_controls'],['TRAVERSES']*2 if i==0 else ['AVOIDS']*2)
    def test_response_reject(self):
        for name,mutate in (
            ('QUERY',lambda x:x['metadata']['query'].pop('continue_straight')),
            ('QUERY',lambda x:x['metadata']['query']['options']['profile_params']['restrictions'].update(height=3.5)),
            ('WARNING',lambda x:x['features'][0]['properties'].update(warnings=[{'code':1}])),
            ('SNAP',lambda x:x['features'][0]['properties'].update(way_points=[0,0,9])),
            ('METRIC',lambda x:x['features'][0]['properties']['summary'].update(distance=1)),
            ('BRIDGE',lambda x:x['features'][0]['geometry']['coordinates'].__setitem__(3,[18.469,-34.105]))):
            x=self.fixture(0);mutate(x)
            with self.assertRaises((ValueError,KeyError)):self.record(0,x)
    def test_high_bridge_rejection(self):
        x=self.fixture(0);x['metadata']['query']=self.fixture(1)['metadata']['query']
        with self.assertRaisesRegex(ValueError,'BRIDGE'):self.record(1,x)
    def test_sequence_stop_and_private(self):
        import tempfile
        _,_,p=deps();m=manifest();clock=[0]
        with tempfile.TemporaryDirectory() as d:
            def sleep(n):clock[0]+=n
            def execute(head,i,key,timeout):return dict(code='OK',record=self.record(i)) if i<2 else dict(code='QUOTA')
            root=Path(d)
            r=sequence(root,'a'*40,'synthetic',p,m,execute,lambda:clock[0],sleep,lambda:'2026-12-09T05:00:00Z')
            self.assertEqual((r['code'],r['attempts_reserved_upper_bound'],r['validated_retained'],clock[0]),('QUOTA',3,2,6))
            self.assertEqual(len(list(root.glob('record-*.json'))),2);self.assertNotIn('geometry',r)
    def test_graph_stop(self):
        import tempfile
        _,_,p=deps();m=manifest()
        with tempfile.TemporaryDirectory() as d:
            def execute(head,i,key,timeout):
                r=self.record(i)
                if i==1:r['graph']='2026-12-02T00:00:00Z'
                return dict(code='OK',record=r)
            r=sequence(Path(d),'a'*40,'synthetic',p,m,execute,lambda:0,lambda _:None,lambda:'2026-12-09T05:00:00Z')
            self.assertEqual((r['code'],r['attempts_reserved_upper_bound'],r['validated_retained']),('GRAPH',2,1))
    def test_complete_session(self):
        import tempfile
        _,_,p=deps();m=manifest();clock=[0]
        with tempfile.TemporaryDirectory() as d:
            def sleep(n):clock[0]+=n
            def execute(head,i,key,timeout):return dict(code='OK',record=self.record(i))
            root=Path(d)
            r=sequence(root,'a'*40,'synthetic',p,m,execute,lambda:clock[0],sleep,lambda:'2026-12-09T05:00:00Z')
            self.assertEqual((r['code'],r['attempts_reserved_upper_bound'],r['validated_retained'],clock[0]),('OK',8,8,21))
            self.assertEqual(len(list(root.glob('record-*.json'))),8)
            self.assertNotIn('geometry',r)
    def test_summary_reconciliation(self):
        for i in range(8):
            x=self.fixture(i)
            properties=x['features'][0]['properties']
            properties['summary']['duration']=round(properties['summary']['duration']+.1,1)
            with self.assertRaisesRegex(ValueError,'METRIC'):self.record(i,x)
    def test_receipt_redaction(self):
        r=receipt('a'*40,'secret',1,0)
        self.assertEqual(r['code'],'UNKNOWN');self.assertNotIn('secret',str(r))

if __name__=='__main__':
    if len(sys.argv)==1:unittest.main(verbosity=2)
    elif len(sys.argv)==2 and sys.argv[1]=='--pins':
        deps();print(json.dumps(dict(launcher_sha256=pin(Path(__file__)),request_hashes=[sha(body(i)) for i in range(8)]),sort_keys=True))
    elif len(sys.argv)==3 and sys.argv[1]=='--run':
        r=owner(sys.argv[2]);print(json.dumps(r,ensure_ascii=True));sys.exit(0 if r['code']=='OK' else 2)
    elif len(sys.argv)==4 and sys.argv[1]=='--child' and sys.argv[3] in tuple(str(i) for i in range(8)):
        try:
            key=sys.stdin.buffer.read(2049).decode('ascii');r=worker(sys.argv[2],int(sys.argv[3]),key) if 1<=len(key)<=2048 else dict(code='KEY')
        except Exception as e:r=dict(code=str(e) if str(e) in CODES else 'RESPONSE')
        raw=canonical(r);sys.stdout.buffer.write(raw if len(raw)<=CAP else b'{"code":"RESPONSE"}')
    else:sys.exit(2)
