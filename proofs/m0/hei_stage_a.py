"""D-165 Stage A: inert routing proof contract; no live transport or credential input."""
import json
import math
import unittest
from dataclasses import dataclass

BASE = 'https://api.heigit.org/openrouteservice/v2'
POINTS = ((28.1236284, -26.0047041), (28.0405476, -26.1929931))
PROFILES = ('driving-car', 'driving-hgv')
CAP = 1048576
SNAP_M = 150
ATTRIBUTION = '© openrouteservice by HeiGIT | Data from OpenStreetMap'


class Held(Exception):
    pass


def require(ok, code):
    if not ok:
        raise Held(code)


def number(x):
    return type(x) in (int, float) and abs(x) <= 1e12 and math.isfinite(x) and x >= 0


def point(x):
    return (isinstance(x, (tuple, list)) and len(x) == 2 and
            all(type(v) in (int, float) and abs(v) <= 180 for v in x) and abs(x[1]) <= 90)


def metres(a, b):
    require(point(a) and point(b), 'POINT')
    lon1, lat1, lon2, lat2 = map(math.radians, (*a, *b))
    q = math.sin((lat2-lat1)/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin((lon2-lon1)/2)**2
    return 12742000 * math.asin(min(1, math.sqrt(q)))


@dataclass(frozen=True)
class Request:
    profile: str
    kind: str
    order: tuple

    def spec(self):
        require(self.profile in PROFILES, 'PROFILE')
        require(self.kind in ('matrix', 'directions'), 'ENDPOINT')
        require(self.order in ((0, 1), (1, 0)), 'ORDER')
        coords = [list(POINTS[i]) for i in self.order]
        if self.kind == 'matrix':
            require(self.order == (0, 1), 'MATRIX_ORDER')
            return BASE+'/matrix/'+self.profile, {'locations': coords, 'sources': ['0','1'], 'destinations': ['0','1'], 'metrics': ['distance','duration'], 'units': 'm', 'resolve_locations': False}
        return BASE+'/directions/'+self.profile+'/geojson', {'coordinates': coords, 'units': 'm', 'instructions': False}


def plan():
    return tuple(Request(p,k,o) for p in PROFILES for k,o in [('matrix',(0,1)),('directions',(0,1)),('directions',(1,0))])


def decode(status, raw):
    require(type(status) is int and status == 200, 'HTTP_'+str(status) if type(status) is int and status in (401,403,429) else 'HTTP_FAILURE')
    require(type(raw) is bytes and len(raw) <= CAP, 'RESPONSE_CAP')
    def pairs(items):
        d = {}
        for k,v in items:
            require(k not in d, 'DUPLICATE_KEY')
            d[k] = v
        return d
    try:
        x = json.loads(raw, object_pairs_hook=pairs)
    except (ValueError, UnicodeError, RecursionError):
        raise Held('JSON') from None
    require(type(x) is dict, 'JSON_SHAPE')
    return x


def validate(req, x):
    req.spec()
    try:
        if req.kind == 'matrix':
            values = []
            for key in ('distances','durations'):
                m = x[key]
                require(type(m) is list and len(m)==2 and all(type(r) is list and len(r)==2 for r in m), 'MATRIX_SHAPE')
                require(all(number(v) for r in m for v in r), 'UNAVAILABLE_OR_INVALID')
                require(m[0][0]==m[1][1]==0 and m[0][1]>0 and m[1][0]>0, 'DIAGONAL_OR_ARC')
                values.append(m)
            for k in ('sources','destinations'):
                require(len(x[k])==2, 'SNAP_SHAPE')
                for i,s in enumerate(x[k]):
                    require(number(s['snapped_distance']) and s['snapped_distance']<=SNAP_M and metres(s['location'], POINTS[i])<=SNAP_M, 'SNAP_OR_ORDER')
            return tuple(values)
        require(x['type']=='FeatureCollection' and len(x['features'])==1, 'FEATURES')
        f=x['features'][0]; g=f['geometry']; v=f['properties']['summary']
        require(g['type']=='LineString' and 2<=len(g['coordinates'])<=50000 and all(point(p) for p in g['coordinates']), 'GEOMETRY')
        require(metres(g['coordinates'][0], POINTS[req.order[0]])<=SNAP_M and metres(g['coordinates'][-1], POINTS[req.order[1]])<=SNAP_M, 'GEOMETRY_ORDER')
        require(all(number(v[k]) and v[k]>0 for k in ('distance','duration')), 'ROUTE_METRIC')
        return v['distance'],v['duration']
    except (KeyError, TypeError, IndexError, OverflowError):
        raise Held('RESPONSE_SHAPE') from None


def close(a,b,absolute,relative):
    return abs(a-b)<=max(absolute,relative*max(a,b))


def offline_run(responses):
    """Only accepts an exact list of inert (status, bytes) fixtures. No callbacks."""
    require(type(responses) is list and len(responses)==6, 'FIXTURE_COUNT')
    done=[]
    try:
        for req, response in zip(plan(), responses):
            require(type(response) is tuple and len(response)==2, 'FIXTURE_SHAPE')
            done.append(validate(req, decode(*response)))
        for j in (0,3):
            d,t=done[j]
            for k,(a,b) in enumerate(((0,1),(1,0)),1):
                rd,rt=done[j+k]
                require(close(d[a][b],rd,100,.05) and close(t[a][b],rt,60,.10), 'PARITY')
    except Held as exc:
        return {'disposition':'HELD','code':str(exc),'validated':len(done),'provider_requests':0}
    return {'disposition':'PASS_OFFLINE_ONLY','validated':6,'provider_requests':0}


def fixtures():
    snaps=[{'location':list(p),'snapped_distance':0} for p in POINTS]
    m={'distances':[[0,25000],[26000,0]],'durations':[[0,1800],[1900,0]],'sources':snaps,'destinations':snaps}
    def route(o,d,t):
        return {'type':'FeatureCollection','features':[{'geometry':{'type':'LineString','coordinates':[list(POINTS[i]) for i in o]},'properties':{'summary':{'distance':d,'duration':t}}}]}
    return [(200,json.dumps(x).encode()) for x in (m,route((0,1),25000,1800),route((1,0),26000,1900))*2]


class Regression(unittest.TestCase):
    def test_plan(self):
        self.assertEqual(len(plan()),6)
        self.assertEqual(len({(r.spec()[0],json.dumps(r.spec()[1])) for r in plan()}),6)
        self.assertTrue(all(r.spec()[0].startswith(BASE+'/') for r in plan()))
    def test_pass_asymmetric(self):
        self.assertEqual(offline_run(fixtures()),{'disposition':'PASS_OFFLINE_ONLY','validated':6,'provider_requests':0})
    def test_http_stop_redacted(self):
        for status in (401,403,429,302,500):
            f=fixtures(); f[1]=(status,b'fake-secret')
            r=offline_run(f); self.assertEqual(r['validated'],1); self.assertNotIn('fake-secret',str(r)); self.assertEqual(r['provider_requests'],0)
    def test_bad_json(self):
        for raw in (b'{',b'[]',b'{"a":1,"a":2}',b'x'*(CAP+1)):
            f=fixtures(); f[0]=(200,raw); self.assertEqual(offline_run(f)['validated'],0)
    def mutate(self,i,fn):
        f=fixtures(); x=json.loads(f[i][1]); fn(x); f[i]=(200,json.dumps(x).encode()); return offline_run(f)
    def test_bad_metrics(self):
        for v in (None,True,-1,float('nan'),float('inf'),10**100):
            self.assertEqual(self.mutate(0,lambda x:x['distances'][0].__setitem__(1,v))['code'],'UNAVAILABLE_OR_INVALID')
    def test_matrix_shape(self):
        self.assertEqual(self.mutate(0,lambda x:x['durations'].pop())['code'],'MATRIX_SHAPE')
    def test_diagonal(self):
        self.assertEqual(self.mutate(0,lambda x:x['distances'][0].__setitem__(0,1))['code'],'DIAGONAL_OR_ARC')
    def test_snap_order(self):
        self.assertEqual(self.mutate(0,lambda x:x['sources'].reverse())['code'],'SNAP_OR_ORDER')
    def test_geometry_order(self):
        self.assertEqual(self.mutate(1,lambda x:x['features'][0]['geometry']['coordinates'].reverse())['code'],'GEOMETRY_ORDER')
    def test_parity(self):
        self.assertEqual(self.mutate(2,lambda x:x['features'][0]['properties']['summary'].update(distance=100))['code'],'PARITY')
    def test_profile_path(self):
        with self.assertRaisesRegex(Held,'PROFILE'): Request('../other','matrix',(0,1)).spec()
    def test_count(self):
        with self.assertRaisesRegex(Held,'FIXTURE_COUNT'): offline_run(fixtures()*2)


if __name__ == '__main__':
    unittest.main(verbosity=2)
