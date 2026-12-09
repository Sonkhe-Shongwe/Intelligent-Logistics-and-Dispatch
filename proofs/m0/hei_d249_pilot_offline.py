"""D249 offline contract. No network, credentials, live CLI or persistent writes.
Control points derived from OpenStreetMap contributors, ODbL 1.0.
Only private validated pilot records may be retained by a separately verified launcher.
"""
import datetime as dt
import hashlib
import json
import math
import re
import unittest

POINTS = ((18.467992, -34.1059306), (18.470195, -34.1066855), (18.4689818, -34.1061502))
PAIRS = ((0,1),(1,0),(0,2),(2,0),(1,2),(2,1))
PATH = '/openrouteservice/v2/directions/driving-hgv/geojson'
ATTRIBUTION = '© openrouteservice by HeiGIT | Data from OpenStreetMap'
LICENCE = 'https://creativecommons.org/licenses/by-sa/4.0/'
KX = 111195 * math.cos(math.radians(-34.1068))
KY = 111195
RAILS = ((18.4690227,-34.1067989),(18.4690681,-34.1067939),(18.4690636,-34.1068456),(18.4690185,-34.1068519))


def require(ok, code):
    if not ok:
        raise ValueError(code)


def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode('ascii')


def body(index):
    require(type(index) is int and 0<=index<12,'INDEX')
    a,b=PAIRS[index//2]
    return canonical(dict(coordinates=[POINTS[a],POINTS[b]],preference='fastest',units='m',geometry=True,instructions=True,radiuses=[10,10],options=dict(vehicle_type='hgv',profile_params=dict(restrictions=dict(length=6.0,width=2.0,height=(2.2,3.5)[index%2],weight=3.5,axleload=2.0,hazmat=False)))))


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def number(v):
    return type(v) in (int,float) and math.isfinite(v)


def same(a,b):
    if type(b) is bool: return type(a) is bool and a==b
    if type(b) in (int,float): return number(a) and a==b
    if type(b) is list: return type(a) is list and len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
    return type(a) is type(b) and a==b


def xy(p):
    require(isinstance(p,(list,tuple)) and len(p)==2 and all(map(number,p)) and abs(p[0])<=180 and abs(p[1])<=90,'COORDINATE')
    return ((p[0]-18.469)*KX,(p[1]+34.1068)*KY)


def segment_distance(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]
    f=0 if dx==dy==0 else min(1,max(0,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy)))
    return math.dist(p,(a[0]+f*dx,a[1]+f*dy))


def unique(pairs):
    out={}
    for k,v in pairs:
        require(k not in out,'DUPLICATE_KEY');out[k]=v
    return out


def stamp(value):
    require(type(value) is str and re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z',value),'TIME')
    return dt.datetime.strptime(value,'%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=dt.timezone.utc)


def normalise(index,raw,captured,bridge_oracle):
    """The separately pinned H02 oracle must classify AB/BA controls; no route legality claim."""
    expected=json.loads(body(index));stamp(captured)
    require(type(raw) is bytes and 0<len(raw)<=1048576,'RESPONSE_CAP')
    x=json.loads(raw.decode('utf-8'),object_pairs_hook=unique,parse_constant=lambda _: require(False,'NUMBER'))
    meta=x['metadata'];q=meta['query'];engine=meta['engine']
    require(meta['service']=='routing' and q['profile']=='driving-hgv' and same(q['coordinates'],expected['coordinates']) and q['units']=='m','QUERY')
    for k in ('preference','geometry','instructions','radiuses'):
        if k in q: require(same(q[k],expected[k]),'QUERY')
    opts=q['options'];r=opts['profile_params']['restrictions'];require(opts['vehicle_type']=='hgv','QUERY')
    for k,v in expected['options']['profile_params']['restrictions'].items():
        require(same(r.get(k,False if k=='hazmat' else None),v),'QUERY')
    version,graph=engine['version'],engine['graph_date']
    require(type(version) is str and re.fullmatch(r'[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}',version),'ENGINE');stamp(graph)
    require(x['type']=='FeatureCollection' and type(x['features']) is list and len(x['features'])==1,'SHAPE')
    f=x['features'][0];g=f['geometry'];s=f['properties']['summary'];coords=g['coordinates']
    require(f['type']=='Feature' and g['type']=='LineString' and type(coords) is list and 2<=len(coords)<=20000,'SHAPE')
    path=list(map(xy,coords));a,b=expected['coordinates'];snaps=[math.dist(path[0],xy(a)),math.dist(path[-1],xy(b))]
    require(max(snaps)<=10,'SNAP')
    steps=[math.dist(u,v) for u,v in zip(path,path[1:])];length=sum(steps);distance,seconds=s['distance'],s['duration']
    require(all(map(number,(distance,seconds))) and 0<distance<=50000 and 0<seconds<=86400 and 0<length<=50000 and min(steps)>0 and abs(distance-length)<=max(20,.15*length),'METRIC')
    if index<4:
        require(bridge_oracle(coords,index)==('TRAVERSES' if index%2==0 else 'AVOIDS'),'BRIDGE')
    if index%2:
        require(all(segment_distance(xy(p),u,v)>25 for p in RAILS for u,v in zip(path,path[1:])),'BRIDGE')
    # Retain original provider metrics and geometry. Derived index scales local
    # planar segment lengths to the provider distance in integer millimetres.
    cumulative=[0];walked=0.0;total=math.floor(distance*1000+.5)
    for step in steps:
        walked+=step;cumulative.append(math.floor(walked/length*total+.5))
    cumulative[-1]=total
    require(all(v>u for u,v in zip(cumulative,cumulative[1:])),'INDEX_RESOLUTION')
    return dict(schema=1,index=index,request_sha256=digest(body(index)),endpoints=expected['coordinates'],profile=expected['options']['profile_params']['restrictions'],engine=version,graph=graph,captured=captured,distance_m=distance,duration_s=seconds,geometry=coords,cumulative_mm=cumulative,snap_m=snaps,status='Validated bounded pilot only',attribution=ATTRIBUTION,licence=LICENCE,underlying='https://www.openstreetmap.org/copyright',modification='Selected fields; derived cumulative millimetre index and snap distances; no raw payload',disclaimer='Fictional development only; not road legality or navigation advice')


def eligible(records,now):
    """Read-side completeness and age gate, not a substitute for record integrity or admission."""
    at=stamp(now)
    if len(records)!=12 or {r.get('index') for r in records}!=set(range(12)): return False
    identities={(r.get('engine'),r.get('graph')) for r in records}
    return len(identities)==1 and all(r.get('status')=='Validated bounded pilot only' and r.get('request_sha256')==digest(body(r['index'])) and dt.timedelta(0)<=at-stamp(r['captured'])<=dt.timedelta(hours=24) for r in records)


class Tests(unittest.TestCase):
    def fixture(self,index):
        q=json.loads(body(index));q['profile']='driving-hgv';a,b=q['coordinates']
        points=[a,[18.4683,-34.1055],b];distance=sum(math.dist(xy(u),xy(v)) for u,v in zip(points,points[1:]))
        return {'type':'FeatureCollection','features':[{'type':'Feature','geometry':{'type':'LineString','coordinates':points},'properties':{'summary':{'distance':distance,'duration':distance/10}}}], 'metadata':{'service':'routing','query':q,'engine':{'version':'10.1.2','graph_date':'2026-12-01T00:00:00Z'}}}
    def record(self,index,payload=None):
        return normalise(index,canonical(self.fixture(index) if payload is None else payload),'2026-12-09T05:00:00Z',lambda _,i:'AVOIDS' if i%2 else 'TRAVERSES')
    def test_requests(self):
        self.assertEqual(len({digest(body(i)) for i in range(12)}),12)
        for i in range(0,12,2):
            a,b=map(json.loads,(body(i),body(i+1)));a['options']['profile_params']['restrictions']['height']=3.5;self.assertEqual(a,b)
    def test_historical_controls(self):
        self.assertEqual([digest(body(i)) for i in range(4)],['fced6adf5c2ec07c900e52a42bb70afead25fdf7830bbf3eb82210485be2d9d1','26d3f35396f92d582fe864e20e6f3ab658c649c6cabb32ab061500797cbc900e','69f2b4e202f8cf5cdeb4bf44f76d8852c05d8db5f20371800fa8eea3b0048349','8e8c1a7cb3d33d69c5a313c662096e72e4e15efdaad132b21ba83022094a2fef'])
    def test_normalisation(self):
        for i in range(12):
            r=self.record(i);self.assertEqual(r['request_sha256'],digest(body(i)));self.assertEqual(r['cumulative_mm'][0],0);self.assertNotIn('metadata',r)
    def test_rejection(self):
        for key,value in [('height',9),('hazmat',0),('width',True)]:
            x=self.fixture(0);x['metadata']['query']['options']['profile_params']['restrictions'][key]=value
            with self.assertRaisesRegex(ValueError,'QUERY'): self.record(0,x)
        x=self.fixture(0);x['features'][0]['geometry']['coordinates'][0]=[0,0]
        with self.assertRaisesRegex(ValueError,'SNAP'): self.record(0,x)
        x=self.fixture(0);x['features'][0]['properties']['summary']['distance']=1
        with self.assertRaisesRegex(ValueError,'METRIC'): self.record(0,x)
        with self.assertRaisesRegex(ValueError,'BRIDGE'): normalise(0,canonical(self.fixture(0)),'2026-12-09T05:00:00Z',lambda *_:'AVOIDS')
    def test_age_and_graph(self):
        rs=[self.record(i) for i in range(12)];self.assertTrue(eligible(rs,'2026-12-10T05:00:00Z'));self.assertFalse(eligible(rs,'2026-12-10T05:00:01Z'));self.assertFalse(eligible(rs[:-1],'2026-12-09T05:00:00Z'))
        rs[-1]['graph']='2026-12-02T00:00:00Z';self.assertFalse(eligible(rs,'2026-12-09T05:00:00Z'))


if __name__=='__main__':
    unittest.main(verbosity=2)
