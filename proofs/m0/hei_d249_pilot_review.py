"""D249 private read-side review. No network, writes, keys or route export.
Structural consistency only: original live record digests were not retained separately.
"""
import datetime as dt
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import stat
import sys
import tempfile
import unittest

TASK='HEIGIT-PILOT-01'
SOURCE='3cd72141b07e8bb4de096d70a45fe943f6d72617'
ATTR='© openrouteservice by HeiGIT | Data from OpenStreetMap'
LIC='https://creativecommons.org/licenses/by-sa/4.0/'
CAP=2097152
PAIRS=('AB','BA','AC','CA','BC','CB')
CHOICES=(('AB','BA'),('AC','CA'),('AB','BC','CA'),('AC','CB','BA'))
HERE=Path(__file__).resolve().parent


def require(ok):
    if not ok: raise ValueError('HOLD')


def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode('ascii')


def plain(path,directory=False):
    s=path.lstat()
    require((stat.S_ISDIR(s.st_mode) if directory else stat.S_ISREG(s.st_mode) and s.st_nlink==1) and not getattr(s,'st_file_attributes',0)&1024)
    return s


def read(path):
    before=plain(path);require(0<before.st_size<=CAP)
    with path.open('rb') as f: raw=f.read(CAP+1)
    after=plain(path);require(all(getattr(before,k)==getattr(after,k) for k in ('st_dev','st_ino','st_size','st_mtime_ns','st_mode')) and len(raw)==before.st_size)
    value=json.loads(raw.decode('ascii'))
    require(canonical(value)==raw)
    return value


def stamp(value):
    at=dt.datetime.strptime(value,'%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=dt.timezone.utc)
    require(at.strftime('%Y-%m-%dT%H:%M:%SZ')==value)
    return at


def check(root,now,revalidate):
    """Pure read-only journal review. No original authenticity or independent matrix claim."""
    at=stamp(now);plain(root,True)
    expected={'started.json','receipt.json'}|{f'{kind}-{i:02}.json' for i in range(12) for kind in ('grant','claim','record')}
    require({x.name for x in root.iterdir()}==expected)
    require(read(root/'started.json')=={'task':TASK,'head':SOURCE})
    require(read(root/'receipt.json')=={'task':TASK,'source_sha':SOURCE,'code':'OK','disposition':'REVIEW_REQUIRED','attempts_reserved_upper_bound':12,'validated_retained':12,'attribution':ATTR,'licence':LIC})
    records=[];identity=None;fresh=True;previous=None
    for i in range(12):
        grant={'task':TASK,'head':SOURCE,'index':i}
        require(read(root/f'grant-{i:02}.json')==grant and read(root/f'claim-{i:02}.json')==grant)
        r=read(root/f'record-{i:02}.json');require(type(r) is dict and type(r.get('index')) is int and r['index']==i)
        require(canonical(revalidate(i,r))==canonical(r))
        key=(r['engine'],r['graph']);require(identity is None or identity==key);identity=key
        captured=stamp(r['captured']);require(captured<=at and (previous is None or captured>=previous));previous=captured
        fresh=fresh and at-captured<=dt.timedelta(hours=24);records.append(r)
    require({x.name for x in root.iterdir()}==expected)
    # In-memory totals only. No route metrics in returned receipt, no output dataset.
    for profile in range(2):
        costs={pair:records[2*i+profile] for i,pair in enumerate(PAIRS)}
        for choice in CHOICES:
            for metric in ('distance_m','duration_s'):
                total=sum(Decimal(str(costs[p][metric])) for p in choice)
                require(total.is_finite() and total>0)
    return {'task':TASK,'source_sha':SOURCE,'code':'OK' if fresh else 'EXPIRED','records_checked':12,'preview_age_eligible':fresh,'private_choice_totals_checked':8,'independent_matrix_parity':False,'provider_requests':0,'record_writes':0}


def dependencies():
    pins={'hei_d249_pilot_offline.py':'4850b6a51fa689032559e5ffb18b86f75b6773c7cf7307ab4ff16e3de1759c61','hei_h02_proof.py':'aca079d91e962679fc1574f82c15c27f3784a97809995acbbd4a71db394055f9'}
    for name,pin in pins.items():require(hashlib.sha256((HERE/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==pin)
    import hei_d249_pilot_offline as p
    import hei_h02_proof as h
    h.deps()
    def validate(i,r):
        q=json.loads(p.body(i));q['profile']='driving-hgv'
        # Reconstruct only the fields originally retained, never pretend this
        # is an independent provider response or original request echo.
        x={'type':'FeatureCollection','features':[{'type':'Feature','geometry':{'type':'LineString','coordinates':r['geometry']},'properties':{'summary':{'distance':r['distance_m'],'duration':r['duration_s']}}}], 'metadata':{'service':'routing','query':q,'engine':{'version':r['engine'],'graph_date':r['graph']}}}
        raw=canonical(x);verdict=h.inspect(i,raw)['code'] if i<4 else None
        return p.normalise(i,raw,r['captured'],lambda *_:verdict)
    return validate


def owner_review():
    root=HERE.parent.parent/'.runtime'/'routing'/TASK
    try:
        for directory in (root.parent.parent.parent,root.parent.parent,root.parent,root):plain(directory,True)
        now=dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        return check(root,now,dependencies())
    except (Exception,KeyboardInterrupt):return {'task':TASK,'source_sha':SOURCE,'code':'HOLD','records_checked':0,'preview_age_eligible':False,'provider_requests':0,'record_writes':0}


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.now='2026-12-09T07:00:00Z'
        self.put('started.json',{'task':TASK,'head':SOURCE})
        self.put('receipt.json',{'task':TASK,'source_sha':SOURCE,'code':'OK','disposition':'REVIEW_REQUIRED','attempts_reserved_upper_bound':12,'validated_retained':12,'attribution':ATTR,'licence':LIC})
        for i in range(12):
            for k in ('grant','claim'):self.put(f'{k}-{i:02}.json',{'task':TASK,'head':SOURCE,'index':i})
            self.put(f'record-{i:02}.json',self.fixture(i))
    def fixture(self,i):return {'index':i,'engine':'1.0.0','graph':'G','captured':'2026-12-09T06:00:00Z','distance_m':100+i,'duration_s':20+i}
    def put(self,name,value):(self.root/name).write_bytes(canonical(value))
    def validate(self,i,_):return self.fixture(i)
    def review(self,now=None):return check(self.root,now or self.now,self.validate)
    def test_complete_readonly(self):
        before={p.name:p.read_bytes() for p in self.root.iterdir()};r=self.review();self.assertEqual((r['code'],r['records_checked'],r['private_choice_totals_checked']),('OK',12,8));self.assertEqual(before,{p.name:p.read_bytes() for p in self.root.iterdir()})
    def test_expiry(self):
        self.assertEqual(self.review('2026-12-10T06:00:00Z')['code'],'OK');self.assertEqual(self.review('2026-12-10T06:00:01Z')['code'],'EXPIRED')
    def test_future(self):
        with self.assertRaises(ValueError):self.review('2026-12-09T05:59:59Z')
    def test_missing(self):
        (self.root/'claim-00.json').unlink()
        with self.assertRaises(ValueError):self.review()
    def test_extra(self):
        self.put('extra.json',{})
        with self.assertRaises(ValueError):self.review()
    def test_changed_record(self):
        self.put('record-00.json',{**self.fixture(0),'distance_m':999})
        with self.assertRaises(ValueError):self.review()
    def test_noncanonical(self):
        f=self.root/'record-00.json';f.write_bytes(f.read_bytes()+b'\n')
        with self.assertRaises(ValueError):self.review()
    def test_link(self):
        f=self.root/'record-00.json';f.unlink();f.symlink_to(self.root/'record-01.json')
        with self.assertRaises(ValueError):self.review()
    def test_graph(self):
        self.put('record-01.json',{**self.fixture(1),'graph':'H'})
        with self.assertRaises(ValueError):check(self.root,self.now,lambda i,r:r)


if __name__=='__main__':
    if len(sys.argv)==1:unittest.main(verbosity=2)
    elif sys.argv[1:]==['--review']:
        result=owner_review();print(json.dumps(result,ensure_ascii=True));sys.exit(0 if result['code']=='OK' else 2)
    else:sys.exit(2)
