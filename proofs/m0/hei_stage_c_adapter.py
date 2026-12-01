"""D-167 C1 offline adapter. No live mode, real credentials or network transport."""
import hashlib
import json
from pathlib import Path
import time
import unittest
from unittest.mock import Mock, patch

HERE = Path(__file__).resolve().parent
PINS = {'hei_stage_c_plan.py':'be36037aa75aac05f7441d1e86f49279f8370dff4bcec0c7bd34e16465719790',
        'hei_stage_a.py':'00d6059b04a6ef4b51899fb21665f7b7d30352d4195df057fc26f22b6995f66e',
        'hei_stage_a_transport.py':'599cfaf471dc177bcd4f87c2af97d52731f98617a6f39b5fa7049ec8ad54caaf'}
HASHES = (('812563fb780dd6417590f453502acf2f971ea0fa98df84c8fcc572bd12488d7b','32a111222e232d4f6d650167542864eeb4252d9b0d4c040e5f1ecc2b6e18adc7','c409ef67b036b953f9690fd40ebd5655aed0fcb1b2059c0d1077935ca7e7367d'),
          ('82307f104d5d37bb371f325d422458f89568a7ba084db96e4fee0b4c448aa41f','2c76c2296c17c5eead7b238354dd1b6a740cc526d96c21d58be7bf635d9c4d8f','6a65cf1708f2e4b2059ad3e4daef0253854583a9d5f977d81232b009142b6190'))


def verify():
    for name, expected in PINS.items():
        if hashlib.sha256((HERE/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()!=expected:
            raise ValueError('PIN')
    import hei_stage_c_plan as p
    import hei_stage_a as v
    import hei_stage_a_transport as t
    if len(p.plan())!=12 or any(m['body_sha256']!=HASHES[i//6][i%3] for i,m in enumerate(p.manifest())):
        raise ValueError('BODY')
    return p,v,t


def spec(i):
    if type(i) is not int or not 0<=i<12: raise ValueError('INDEX')
    p,v,t=verify()
    region,profile,kind,path,body=p.plan()[i]
    req=v.Request(profile,kind,(1,0) if i%3==2 else (0,1))
    points=(p.POINTS['gauteng'],p.POINTS[region])
    return req,path,body,points


def inspect(i,raw):
    p,v,t=verify(); req,path,body,points=spec(i)
    x=v.decode(200,raw)
    identity=t.provenance(x,req.profile,'matrix' if req.kind=='matrix' else 'routing')
    field='locations' if req.kind=='matrix' else 'coordinates'
    query=x['metadata']['query']
    v.require(query.get(field)==body[field] and query.get('units','m')=='m','QUERY')
    # Reuse exact Stage B validation approach in a single-threaded proof.
    old=v.POINTS
    try:
        v.POINTS=points
        return v.validate(req,x),identity
    finally:
        v.POINTS=old


def fixture(i,n=12000):
    req,path,body,points=spec(i)
    d=600000 if i<6 else 1500000
    seconds=d//20
    if req.kind=='matrix':
        snaps=[{'location':list(q),'snapped_distance':0} for q in points]
        x={'distances':[[0,d],[d+1000,0]],'durations':[[0,seconds],[seconds+100,0]],'sources':snaps,'destinations':snaps}
    else:
        a,b=body['coordinates']; coords=[[round(a[j]+(b[j]-a[j])*k/(n-1),6) for j in range(2)] for k in range(n)]
        reverse=i%3==2
        x={'type':'FeatureCollection','features':[{'geometry':{'type':'LineString','coordinates':coords},'properties':{'summary':{'distance':d+1000*reverse,'duration':seconds+100*reverse}}}]}
    field='locations' if req.kind=='matrix' else 'coordinates'
    x['metadata']={'service':'matrix' if req.kind=='matrix' else 'routing','query':{'profile':req.profile,field:body[field],'units':'m'},'engine':{'version':'9.10.0','graph_date':'2026-11-20T00:00:00Z'}}
    return x


def mock_exchange(i,status,raw):
    p,v,t=verify(); req,path,body,points=spec(i)
    response=Mock(status=status)
    response.getheader.side_effect=lambda k,d=None: {'Content-Type':'application/json'}.get(k,d)
    response.read1.side_effect=[raw[j:j+65536] for j in range(0,len(raw),65536)]+[b'']
    conn=Mock(); conn.getresponse.return_value=response
    with patch('http.client.HTTPSConnection',return_value=conn) as factory:
        data=t.exchange(path,json.dumps(body,sort_keys=True,separators=(',',':')).encode('ascii'),'synthetic-key',time.monotonic()+20)
    if factory.call_count!=1 or conn.request.call_count!=1: raise ValueError('MOCK_COUNT')
    return inspect(i,data)


def run_offline(responses):
    """Fixed inert responses only. Stop entire plan on first held result."""
    receipt={'mode':'OFFLINE_ONLY','code':'HELD','validated':0,'sessions_completed':0,'provider_requests':0}
    if type(responses) is not list or len(responses)!=12: return receipt
    try:
        p,v,t=verify(); values=[]; identities={}
        for i,entry in enumerate(responses):
            status,raw=entry
            value,identity=mock_exchange(i,status,raw)
            region,profile,*_=p.plan()[i]
            k=(region,profile)
            if k in identities and identities[k]!=identity: return receipt
            identities[k]=identity; values.append(value); receipt['validated']+=1
            if i%3==2:
                d,times=values[-3]
                for k,(a,b) in enumerate(((0,1),(1,0))):
                    rd,rt=values[-2+k]
                    if not (v.close(d[a][b],rd,100,.05) and v.close(times[a][b],rt,60,.10)): return receipt
            if i%6==5: receipt['sessions_completed']+=1
        receipt['code']='PASS_OFFLINE_ONLY'
    except Exception:
        pass
    return receipt


def fixtures():
    return [(200,json.dumps(fixture(i),separators=(',',':')).encode()) for i in range(12)]


class Regression(unittest.TestCase):
    def test_pins_and_payloads(self): self.assertEqual(len(verify()[0].manifest()),12)
    def test_long_geometry(self):
        x=fixture(7); self.assertEqual(len(x['features'][0]['geometry']['coordinates']),12000)
        self.assertEqual(inspect(7,json.dumps(x).encode())[0][0],1500000)
    def test_full_plan(self):
        self.assertEqual(run_offline(fixtures()),{'mode':'OFFLINE_ONLY','code':'PASS_OFFLINE_ONLY','validated':12,'sessions_completed':2,'provider_requests':0})
    def test_geometry_limit(self):
        p,v,t=verify()
        with self.assertRaises(v.Held): inspect(7,json.dumps(fixture(7,50001)).encode())
    def test_stream_cap(self):
        p,v,t=verify()
        with self.assertRaisesRegex(t.Held,'RESPONSE_CAP'): mock_exchange(7,200,b'x'*(1048576+1))
    def test_stop_quota(self):
        f=fixtures(); f[2]=(429,b'private synthetic diagnostic')
        r=run_offline(f); self.assertEqual((r['code'],r['validated'],r['sessions_completed']),('HELD',2,0)); self.assertNotIn('private',str(r))
    def test_graph_change(self):
        f=fixtures(); x=fixture(7); x['metadata']['engine']['graph_date']='2026-11-21T00:00:00Z'; f[7]=(200,json.dumps(x).encode())
        r=run_offline(f); self.assertEqual((r['code'],r['validated'],r['sessions_completed']),('HELD',7,1))
    def test_parity(self):
        f=fixtures(); x=fixture(2); x['features'][0]['properties']['summary']['distance']=100; f[2]=(200,json.dumps(x).encode())
        r=run_offline(f); self.assertEqual((r['code'],r['validated'],r['sessions_completed']),('HELD',3,0))
    def test_reverse_order(self):
        p,v,t=verify(); x=fixture(8); x['features'][0]['geometry']['coordinates'].reverse()
        with self.assertRaisesRegex(v.Held,'GEOMETRY_ORDER'): inspect(8,json.dumps(x).encode())
    def test_no_live_cli(self):
        self.assertNotIn('key_input',run_offline.__code__.co_names)
        self.assertEqual(run_offline([])['provider_requests'],0)


if __name__=='__main__': unittest.main(verbosity=2)
