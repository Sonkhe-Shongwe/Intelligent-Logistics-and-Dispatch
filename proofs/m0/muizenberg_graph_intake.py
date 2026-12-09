"""D253 bounded public OSM intake. No routing calls, no native engine, no dependencies."""
import collections
import datetime as dt
import hashlib
import http.client
import json
import math
from pathlib import Path
import ssl
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import urllib.parse
from muizenberg_http_diagnostic import http_failure

HOST = 'overpass-api.de'
CAP = 8 * 1024 * 1024
BOUNDS = (18.457, -34.11578, 18.48119, -34.09683)
POINTS = ((18.467992, -34.1059306), (18.470195, -34.1066855), (18.4689818, -34.1061502))
QUERY = '[out:json][timeout:30][maxsize:33554432];\nway["highway"](-34.11578,18.457,-34.09683,18.48119)->.roads;\nnode(w.roads)->.roadnodes;\nrel(bw.roads)["type"~"^restriction(:.*)?$"]->.rw;\nrel(bn.roadnodes)["type"~"^restriction(:.*)?$"]->.rn;\nway["railway"](-34.11578,18.457,-34.09683,18.48119)->.rails;\n(.roads;.roadnodes;.rw;.rn;.rails;); >>; out body;'
RELATIVE = '.runtime/routing/OSM-D253-MUIZENBERG-01'
ATTRIBUTION = '© OpenStreetMap contributors, ODbL 1.0, https://www.openstreetmap.org/copyright'


def require(ok, code):
    if not ok:
        raise ValueError(code)


def unique(pairs):
    result = {}
    for k, v in pairs:
        require(k not in result, 'DUPLICATE_JSON_KEY')
        result[k] = v
    return result


def valid_id(value):
    return type(value) is int and 0 < value <= 9007199254740991


def finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def inspect(raw):
    require(0 < len(raw) <= CAP, 'BYTE_CAP')
    data = json.loads(raw.decode('utf-8'), object_pairs_hook=unique)
    require(isinstance(data, dict) and 'remark' not in data, 'INCOMPLETE')
    stamp = data['osm3s']['timestamp_osm_base']
    require(isinstance(stamp, str) and stamp.endswith('Z'), 'TIMESTAMP')
    dt.datetime.fromisoformat(stamp.replace('Z', '+00:00'))
    elements = data['elements']
    require(isinstance(elements, list) and 0 < len(elements) <= 50000, 'ELEMENT_CAP')
    sets = {k: {} for k in ('node', 'way', 'relation')}
    tags = collections.Counter()
    refs = 0
    for e in elements:
        require(isinstance(e, dict) and e.get('type') in sets and valid_id(e.get('id')), 'ELEMENT')
        kind, key = e['type'], e['id']
        require(key not in sets[kind], 'DUPLICATE_ELEMENT')
        require(not any(k in e for k in ('user', 'uid', 'changeset')), 'CONTRIBUTOR_METADATA')
        t = e.get('tags', {})
        require(isinstance(t, dict) and len(t) <= 512 and all(len(k) <= 256 and isinstance(v, str) and len(v) <= 8192 for k, v in t.items()), 'TAGS')
        for k in t:
            if k.split(':')[0] in ('access','vehicle','motor_vehicle','motorcar','hgv','goods','oneway','maxheight','maxwidth','maxlength','maxweight','maxaxleload','maxaxles','hazmat','barrier','restriction','except','maxspeed','junction','bridge','tunnel','layer'):
                tags[k] += 1
        if kind == 'node':
            require(finite(e.get('lon')) and finite(e.get('lat')) and abs(e['lon']) <= 180 and abs(e['lat']) <= 90, 'COORDINATE')
        elif kind == 'way':
            require(isinstance(e.get('nodes'), list) and 2 <= len(e['nodes']) <= 20000 and all(valid_id(n) for n in e['nodes']), 'WAY_NODES')
            refs += len(e['nodes'])
        else:
            m = e.get('members')
            require(isinstance(m, list) and 0 < len(m) <= 20000 and all(isinstance(x, dict) and x.get('type') in sets and valid_id(x.get('ref')) and isinstance(x.get('role'), str) and len(x['role']) <= 256 for x in m), 'RELATION_MEMBERS')
            refs += len(m)
        require(refs <= 250000, 'REFERENCE_CAP')
        sets[kind][key] = e
    nodes, ways, relations = (sets[k] for k in ('node','way','relation'))
    require(all(n in nodes for w in ways.values() for n in w['nodes']), 'MISSING_NODE')
    require(all(m['ref'] in sets[m['type']] for r in relations.values() for m in r['members']), 'MISSING_MEMBER')
    roads = [w for w in ways.values() if 'highway' in w.get('tags', {})]
    require(bool(roads), 'NO_ROADS')
    w,s,e,n = BOUNDS
    inside = lambda v: w <= v['lon'] <= e and s <= v['lat'] <= n
    boundary = sum(any(inside(nodes[i]) for i in a['nodes']) and any(not inside(nodes[i]) for i in a['nodes']) for a in roads)
    # Approximate local plane: candidate road-way proximity only, not an engine snap or access proof.
    def distance(p, a, b):
        scale = 111195 * math.cos(math.radians(p[1]))
        x,y = (a['lon']-p[0])*scale, (a['lat']-p[1])*111195
        u,v = (b['lon']-a['lon'])*scale, (b['lat']-a['lat'])*111195
        t = max(0., min(1., -(x*u+y*v)/(u*u+v*v))) if u or v else 0.
        return math.hypot(x+t*u,y+t*v)
    proximity = {}
    for label, p in zip('ABC', POINTS):
        nearest = sorted(min(distance(p,nodes[i],nodes[j]) for i,j in zip(a['nodes'],a['nodes'][1:])) for a in roads)
        proximity[label] = {'nearest_highway_m': round(nearest[0], 3), 'highway_ways_within_10m': sum(d <= 10 for d in nearest)}
    return {'status':'STRUCTURE_ONLY','snapshot':stamp,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'counts':{'nodes':len(nodes),'ways':len(ways),'relations':len(relations),'road_ways':len(roads),'rail_ways':sum('railway' in a.get('tags',{}) for a in ways.values()),'restriction_relations':sum(a.get('tags',{}).get('type','').split(':')[0]=='restriction' for a in relations.values()),'refs':refs,'outside_nodes':sum(not inside(a) for a in nodes.values()),'boundary_road_ways':boundary},'restriction_tag_counts':dict(sorted(tags.items())),'candidate_proximity':proximity,'graph_completeness':'NOT_PROVEN','axle_count':'UNRESOLVED','restriction_interpretation':'NOT_RUN','actual_parity':'NOT_RUN','attribution':ATTRIBUTION}


def read_response(response):
    require(response.status == 200, 'HTTP_NOT_200')
    require(response.getheader('Content-Encoding','identity').lower() == 'identity', 'ENCODING')
    require(response.getheader('Content-Type','').split(';')[0].strip().lower() == 'application/json', 'CONTENT_TYPE')
    declared = response.getheader('Content-Length')
    require(declared is None or 0 <= int(declared) <= CAP, 'BYTE_CAP')
    raw = response.read(CAP + 1)
    require(0 < len(raw) <= CAP and (declared is None or len(raw) == int(declared)), 'BYTE_CAP_OR_TRUNCATED')
    return raw


def private_root():
    repo = Path(__file__).resolve().parents[2]
    root = repo / RELATIVE
    require(subprocess.run(['git','check-ignore','-q','--',RELATIVE],cwd=repo).returncode == 0, 'NOT_IGNORED')
    require(not subprocess.check_output(['git','ls-files','--',RELATIVE],cwd=repo).strip(), 'TRACKED_PATH')
    for part in (repo / '.runtime', repo / '.runtime/routing', root):
        require(not part.is_symlink() and not (hasattr(part,'is_junction') and part.is_junction()), 'LINKED_PATH')
        part.mkdir(mode=0o700, exist_ok=True)
    return root


def worker():
    root = private_root()
    require(not (root/'claim.json').exists() and not (root/'graph.json').exists(), 'ALREADY_CLAIMED')
    conn = http.client.HTTPSConnection(HOST, timeout=30, context=ssl.create_default_context())
    try:
        conn.connect()  # DNS/TLS only; no HTTP request yet.
        conn.auto_open = 0
        with (root/'claim.json').open('x', encoding='utf-8') as f:
            json.dump({'authority':'D-253','source':HOST,'claimed_utc':dt.datetime.now(dt.timezone.utc).isoformat()},f)
        body = urllib.parse.urlencode({'data': QUERY}).encode('ascii')
        conn.request('POST','/api/interpreter',body=body,headers={'Content-Type':'application/x-www-form-urlencoded','Accept':'application/json','Accept-Encoding':'identity','User-Agent':'LaPioche-Portfolio-Reference/1.0','Connection':'close'})
        response = conn.getresponse()
        if response.status != 200:
            # Persist the numeric status before any optional diagnostic-body read.
            with (root/'http_status.json').open('x', encoding='utf-8') as f:
                json.dump({'http_status': response.status}, f)
            diagnostic = http_failure(response)
            with (root/'http_failure.json').open('x', encoding='utf-8') as f:
                json.dump(diagnostic, f)
            print(json.dumps(diagnostic, ensure_ascii=True))
            raise ValueError('HTTP_NOT_200_' + str(response.status))
        raw = read_response(response)
        receipt = inspect(raw)
        with (root/'graph.json').open('xb') as f:
            f.write(raw)
        require(hashlib.sha256((root/'graph.json').read_bytes()).hexdigest() == receipt['sha256'], 'WRITE_VERIFY')
        with (root/'receipt.json').open('x',encoding='utf-8') as f:
            json.dump(receipt,f,ensure_ascii=False,indent=2)
        print(json.dumps(receipt,ensure_ascii=True))
    finally:
        conn.close()


def acquire():
    try:
        result = subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),'--worker'],timeout=60)
        return result.returncode
    except subprocess.TimeoutExpired:
        print('HELD: deadline reached; inspect claim/receipt, never retry a claimed or uncertain operation.')
        return 1


class Tests(unittest.TestCase):
    def fixture(self):
        return {'osm3s':{'timestamp_osm_base':'2026-12-09T00:00:00Z'},'elements':[{'type':'node','id':1,'lon':POINTS[0][0],'lat':POINTS[0][1]},{'type':'node','id':2,'lon':18.4681,'lat':-34.1059},{'type':'way','id':3,'nodes':[1,2],'tags':{'highway':'residential','maxheight':'2.5','hgv:conditional':'no @ (Mo-Fr)'}},{'type':'relation','id':4,'tags':{'type':'restriction'},'members':[{'type':'way','ref':3,'role':'from'},{'type':'node','ref':2,'role':'via'},{'type':'way','ref':3,'role':'to'}]}]}
    def audit(self,d): return inspect(json.dumps(d).encode())
    def test_good(self):
        r=self.audit(self.fixture()); self.assertEqual(r['counts']['road_ways'],1); self.assertEqual(r['counts']['restriction_relations'],1); self.assertEqual(r['candidate_proximity']['A']['nearest_highway_m'],0); self.assertEqual(r['actual_parity'],'NOT_RUN')
    def test_missing(self):
        d=self.fixture();d['elements'][2]['nodes'][1]=99
        with self.assertRaisesRegex(ValueError,'MISSING_NODE'): self.audit(d)
        d=self.fixture();d['elements'][3]['members'][0]['ref']=99
        with self.assertRaisesRegex(ValueError,'MISSING_MEMBER'): self.audit(d)
    def test_duplicate(self):
        d=self.fixture();d['elements'].append(d['elements'][0])
        with self.assertRaisesRegex(ValueError,'DUPLICATE_ELEMENT'): self.audit(d)
        with self.assertRaisesRegex(ValueError,'DUPLICATE_JSON_KEY'): inspect(b'{"x":1,"x":2}')
    def test_remark_and_metadata(self):
        d=self.fixture();d['remark']='timeout'
        with self.assertRaisesRegex(ValueError,'INCOMPLETE'): self.audit(d)
        d=self.fixture();d['elements'][0]['uid']=1
        with self.assertRaisesRegex(ValueError,'CONTRIBUTOR_METADATA'): self.audit(d)
    def test_cap(self):
        with self.assertRaisesRegex(ValueError,'BYTE_CAP'): inspect(b'x'*(CAP+1))
    def test_response(self):
        class Response:
            status=200
            headers={'Content-Type':'application/json','Content-Length':'2'}
            def getheader(self,k,d=None): return self.headers.get(k,d)
            def read(self,n): return b'{}'
        r=Response(); self.assertEqual(read_response(r),b'{}')
        r.status=302
        with self.assertRaisesRegex(ValueError,'HTTP_NOT_200'): read_response(r)
        r.status=200;r.headers['Content-Encoding']='gzip'
        with self.assertRaisesRegex(ValueError,'ENCODING'): read_response(r)
        del r.headers['Content-Encoding'];r.headers['Content-Length']=str(CAP+1)
        with self.assertRaisesRegex(ValueError,'BYTE_CAP'): read_response(r)

    def test_worker_and_replay(self):
        raw=json.dumps(self.fixture()).encode()
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            with patch(__name__+'.private_root', return_value=root), patch('http.client.HTTPSConnection') as factory, patch('builtins.print'):
                conn=factory.return_value
                def request(method,path,body,headers):
                    self.assertTrue((root/'claim.json').is_file())
                    self.assertEqual((method,path),('POST','/api/interpreter'))
                    self.assertEqual(urllib.parse.parse_qs(body.decode()),{'data':[QUERY]})
                conn.request.side_effect=request
                response=conn.getresponse.return_value
                response.status=200
                response.getheader.side_effect=lambda k,d=None: {'Content-Type':'application/json','Content-Length':str(len(raw))}.get(k,d)
                response.read.return_value=raw
                worker()
                self.assertEqual((root/'graph.json').read_bytes(),raw)
                self.assertEqual(json.loads((root/'receipt.json').read_text(encoding='utf-8'))['sha256'],hashlib.sha256(raw).hexdigest())
                with self.assertRaisesRegex(ValueError,'ALREADY_CLAIMED'): worker()
                self.assertEqual(conn.request.call_count,1)
    def test_preconnect_failure(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            with patch(__name__+'.private_root',return_value=root), patch('http.client.HTTPSConnection') as factory:
                conn=factory.return_value;conn.connect.side_effect=OSError('preconnect')
                with self.assertRaises(OSError): worker()
                self.assertFalse((root/'claim.json').exists());conn.request.assert_not_called()


if __name__ == '__main__':
    if sys.argv[1:] == ['--self-test']:
        unittest.main(argv=[sys.argv[0]])
    elif sys.argv[1:] in (['--acquire'], ['--worker']):
        raise SystemExit('D253 consumed; live acquisition retired. No retry authority.')
    else:
        raise SystemExit('D253 retired; --self-test only.')
