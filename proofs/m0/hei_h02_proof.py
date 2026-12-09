"""H02 offline proof integration. No live command, real key or activation.
Existing TLS transport exercised only under a synthetic HTTPS mock.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

HERE = Path(__file__).resolve().parent
PINS = {'hei_h02_offline.py': '7ccb22ced75e9283e0ba98ba828376b9d19d550971b90f195fc1611f86e3b254',
        'hei_stage_a_transport.py': '599cfaf471dc177bcd4f87c2af97d52731f98617a6f39b5fa7049ec8ad54caaf'}
CODES = {'TRAVERSES','AVOIDS','HOLD','FAIL','RESPONSE','PROVENANCE','QUERY','METRIC','GRAPH','QUOTA','AUTH','FORBIDDEN','HTTP_FAILURE','WATCHDOG','DEADLINE','REPLAY','CHILD','UNKNOWN'}


def deps():
    for name, digest in PINS.items():
        if hashlib.sha256((HERE/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()!=digest:
            raise ValueError('PIN')
    import hei_h02_offline as o
    import hei_stage_a_transport as t
    if o.PATH not in t.PATHS:
        raise ValueError('TARGET')
    return o,t


def require(ok, code):
    if not ok:
        raise ValueError(code)


def unique(pairs):
    out={}
    for k,v in pairs:
        require(k not in out,'RESPONSE')
        out[k]=v
    return out


def same(a,b):
    if type(b) is bool:
        return type(a) is bool and a==b
    if type(b) in (float,int):
        return type(a) in (int,float) and a==b
    if type(b) is list:
        return type(a) is list and len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
    return type(a) is type(b) and a==b


def inspect(index, raw):
    o,t=deps(); expected=json.loads(o.body(index))
    require(type(raw) is bytes and 0<len(raw)<=t.CAP,'RESPONSE')
    x=json.loads(raw.decode('utf-8'),object_pairs_hook=unique,parse_constant=lambda _: require(False,'RESPONSE'))
    identity=t.provenance(x,'driving-hgv','routing'); q=x['metadata']['query']
    require(same(q.get('coordinates'),expected['coordinates']) and q.get('units')=='m','QUERY')
    for key in ('preference','geometry','instructions','radiuses'):
        if key in q: require(same(q[key],expected[key]),'QUERY')
    opts=q['options']; restriction=opts['profile_params']['restrictions']
    require(opts.get('vehicle_type')=='hgv','QUERY')
    for key,value in expected['options']['profile_params']['restrictions'].items():
        # False default may be omitted by NON_DEFAULT serialisation.
        require(same(restriction.get(key,False if key=='hazmat' else None),value),'QUERY')
    require(x['type']=='FeatureCollection' and type(x['features']) is list and len(x['features'])==1,'RESPONSE')
    f=x['features'][0]; g=f['geometry']; summary=f['properties']['summary']
    require(f['type']=='Feature' and g['type']=='LineString','RESPONSE')
    coords=g['coordinates']; require(type(coords) is list and 2<=len(coords)<=20000,'RESPONSE')
    path=list(map(o.xy,coords)); length=sum(math.dist(a,b) for a,b in zip(path,path[1:]))
    distance,duration=summary['distance'],summary['duration']
    require(all(type(v) in (int,float) and math.isfinite(v) and v>0 for v in (distance,duration)),'METRIC')
    require(0<length<=50000 and abs(distance-length)<=max(20,.15*length),'METRIC')
    verdict=o.classify(coords,index)
    # Prevent a low positive from passing after an opposite-direction crossing.
    sign=1 if index<2 else -1
    for p in map(o.xy,o.PROBES[index//2][1:3]):
        if any((b[0]-a[0])*sign<0 and min(a[0],b[0])<=p[0]<=max(a[0],b[0]) and o.point_segment(p,a,b)<=8 for a,b in zip(path,path[1:])):
            verdict='HOLD'
    return {'code':verdict,'identity':list(identity)}


def fixture(index):
    o,_=deps(); q=json.loads(o.body(index)); q['profile']='driving-hgv'
    a,b=q['coordinates']; coords=[a,*map(list,o.PROBES[index//2]),b] if index%2==0 else [a,[18.468,-34.105],[18.470,-34.105],b] if index<2 else [a,[18.470,-34.105],[18.468,-34.105],b]
    path=list(map(o.xy,coords)); d=sum(math.dist(u,v) for u,v in zip(path,path[1:]))
    return {'type':'FeatureCollection','features':[{'type':'Feature','geometry':{'type':'LineString','coordinates':coords},'properties':{'summary':{'distance':d,'duration':d/10}}}], 'metadata':{'service':'routing','query':q,'engine':{'version':'10.1.2','graph_date':'2026-12-01T00:00:00Z'}}}


def mock_attempt(index, payload=None, status=200):
    o,t=deps(); raw=json.dumps(fixture(index) if payload is None else payload).encode()
    response=Mock(status=status); response.getheader.side_effect=lambda k,d=None: {'Content-Type':'application/geo+json'}.get(k,d)
    response.read1.side_effect=[raw,b'']; conn=Mock(); conn.getresponse.return_value=response
    try:
        with patch('http.client.HTTPSConnection',return_value=conn) as factory:
            data=t.exchange(o.PATH,o.body(index),'synthetic-key',time.monotonic()+20)
        require(factory.call_count==1 and conn.request.call_count==1 and conn.request.call_args.kwargs['body']==o.body(index),'RESPONSE')
        return inspect(index,data)
    except Exception as e:
        return {'code':str(e) if str(e) in CODES else 'RESPONSE'}


def watchdog(index, timeout, slow=False):
    try:
        p=subprocess.run([sys.executable,'-E','-s','-B',str(Path(__file__)),'--mock-child',str(index),'slow' if slow else 'normal'],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout,check=False)
        if p.returncode or p.stderr or len(p.stdout)>4096: return {'code':'CHILD'}
        return json.loads(p.stdout)
    except subprocess.TimeoutExpired: return {'code':'WATCHDOG'}
    except (OSError,ValueError): return {'code':'CHILD'}


def write_once(path,value):
    with path.open('x',encoding='utf-8') as f:
        json.dump(value,f,sort_keys=True); f.flush(); os.fsync(f.fileno())


def sequence(root, execute=watchdog, clock=time.monotonic, sleep=time.sleep):
    """Offline synthetic session only; root must be a new disposable directory."""
    count=validated=0; identity=None; code='UNKNOWN'; started=clock()
    try:
        root.mkdir(exist_ok=False)
    except FileExistsError:
        return {'mode':'OFFLINE_ONLY','code':'REPLAY','reserved':0,'validated':0,'provider_requests':0}
    try:
        for i in range(4):
            if i: sleep(3)
            timeout=min(20,90-(clock()-started))
            if timeout<=0: code='DEADLINE'; break
            write_once(root/f'claim-{i}.json',{'index':i,'mode':'OFFLINE_ONLY'}); count+=1
            begin=clock(); result=execute(i,timeout)
            if clock()-begin>timeout: code='DEADLINE'; break
            code=result.get('code','CHILD') if type(result) is dict else 'CHILD'
            if code not in CODES: code='CHILD'
            if code not in ('TRAVERSES','AVOIDS'): break
            current=result['identity']
            if identity is not None and current!=identity: code='GRAPH'; break
            identity=current
            if code!=('TRAVERSES' if i%2==0 else 'AVOIDS'):
                code='FAIL' if i%2 else 'HOLD'; break
            validated+=1
        else: code='PASS_OFFLINE_ONLY'
    except (Exception,KeyboardInterrupt): code='UNKNOWN'
    receipt={'mode':'OFFLINE_ONLY','code':code,'reserved':count,'validated':validated,'provider_requests':0}
    write_once(root/'receipt.json',receipt)
    return receipt


class Tests(unittest.TestCase):
    def test_all(self):
        for i in range(4): self.assertEqual(mock_attempt(i)['code'],'TRAVERSES' if i%2==0 else 'AVOIDS')
    def test_bad_echo(self):
        for key,value in (('height',3.5),('width',True),('hazmat',0)):
            x=fixture(0); x['metadata']['query']['options']['profile_params']['restrictions'][key]=value
            self.assertEqual(mock_attempt(0,x)['code'],'QUERY')
    def test_metrics(self):
        x=fixture(0); x['features'][0]['properties']['summary']['distance']=1
        self.assertEqual(mock_attempt(0,x)['code'],'METRIC')
    def test_shape_and_metadata(self):
        x=fixture(0); x['features'].append(x['features'][0]); self.assertEqual(mock_attempt(0,x)['code'],'RESPONSE')
        x=fixture(0); x['metadata']['engine']['graph_date']='wrong'; self.assertEqual(mock_attempt(0,x)['code'],'PROVENANCE')
        with self.assertRaises(ValueError): inspect(0,b'{"x":1,"x":2}')
    def test_no_route_quota(self):
        self.assertEqual(mock_attempt(1,status=404)['code'],'HTTP_FAILURE')
        self.assertEqual(mock_attempt(1,status=429)['code'],'QUOTA')
    def test_actual_child(self): self.assertEqual(watchdog(0,5)['code'],'TRAVERSES')
    def test_actual_timeout(self): self.assertEqual(watchdog(0,.1,True)['code'],'WATCHDOG')
    def case(self,execute):
        now=[0]; starts=[]
        def sleep(n): now[0]+=n
        def run(i,t): starts.append(now[0]); return execute(i,t)
        with tempfile.TemporaryDirectory() as p:
            root=Path(p)/'once'; r=sequence(root,run,lambda:now[0],sleep)
            self.assertEqual(sequence(root,run)['code'],'REPLAY')
            self.assertEqual(len(list(root.glob('claim-*.json'))),r['reserved'])
            return r,starts
    def test_sequence(self):
        r,starts=self.case(lambda i,t: mock_attempt(i)); self.assertEqual((r['code'],r['validated'],starts),('PASS_OFFLINE_ONLY',4,[0,3,6,9]))
    def test_high_traversal_stop(self):
        def run(i,t):
            x=fixture(i)
            if i==1:
                x['features']=fixture(0)['features']
            return mock_attempt(i,x)
        r,_=self.case(run); self.assertEqual((r['code'],r['reserved'],r['validated']),('FAIL',2,1))
    def test_graph_stop(self):
        def run(i,t):
            x=fixture(i)
            if i==1: x['metadata']['engine']['graph_date']='2026-12-02T00:00:00Z'
            return mock_attempt(i,x)
        r,_=self.case(run); self.assertEqual((r['code'],r['reserved']),('GRAPH',2))
    def test_low_stop_and_redaction(self):
        r,_=self.case(lambda i,t: {'code':'AVOIDS','identity':['a','b']}); self.assertEqual((r['code'],r['reserved']),('HOLD',1))
        r,_=self.case(lambda i,t: {'code':'synthetic-secret'}); self.assertEqual(r['code'],'CHILD'); self.assertNotIn('synthetic-secret',str(r))


if __name__=='__main__':
    if len(sys.argv)==1: unittest.main(verbosity=2)
    elif len(sys.argv)==4 and sys.argv[1]=='--mock-child' and sys.argv[2] in ('0','1','2','3') and sys.argv[3] in ('normal','slow'):
        if sys.argv[3]=='slow': time.sleep(5)
        print(json.dumps(mock_attempt(int(sys.argv[2])),separators=(',',':')))
    else: sys.exit(2)
