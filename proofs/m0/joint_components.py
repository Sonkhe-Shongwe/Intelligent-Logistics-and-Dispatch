"""D-171 source preparation; CLI only runs fixed offline regressions."""
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import Mock

HERE = Path(__file__).resolve().parent
SOLVER_PINS = {'Program.cs':'7e5b6bac6876068f03e64cbe8daa58173e8633b1ab78c22d8ebd29dc8e578d9b',
    'Baseline.cs':'f6e098ae58fc3db13d4aaaad59bd816a3455a69672ada0ee8529c938570ef444',
    'Baseline.csproj':'e468dbcf1ef9854674be16b974e19f51c6a44911997dafd89d13b742ba7d9432',
    'T1.json':'9ac88d2992c6d5fb9693355574db17bd253214fa1f73b4b05bfb00ee3ebf4919',
    'S25.json':'a5398b975afd259cb0886f4394d670c517c5c34346eba16e9e478ae7011f5e57',
    'fixture-manifest.json':'497f78a92bde9c80b9a2fb1c51210183c737ee58502ce0ebac031117f7474193',
    'independent_validator.py':'4899d801a398f85e44de4b51c1540d72bed95b478ba0bfa4c27a46a4966097cd'}


def source_bytes(folder, pins=SOLVER_PINS):
    out={}
    for name,expected in pins.items():
        p=folder/name
        if p.is_symlink() or not p.is_file() or p.stat().st_size>1048576: raise ValueError('SOURCE_FILE')
        raw=p.read_bytes().replace(b'\r\n',b'\n')
        if hashlib.sha256(raw).hexdigest()!=expected: raise ValueError('SOURCE_PIN')
        out[name]=raw
    return out


def review_worker(stdout, verifier, fixture):
    """Use actual D-145 output contract and independent verifier, no execution here."""
    prefix='LAP_D145_M03_WORKER '
    if len(stdout)>1048576: raise ValueError('WORKER_CAP')
    lines=[line[len(prefix):] for line in stdout.splitlines() if line.startswith(prefix)]
    if len(lines)!=1: raise ValueError('WORKER_RECEIPT')
    w=json.loads(lines[0])
    if w['status']!='M03_REVIEW_REQUIRED' or w['runtime']!='10.0.15' or w['fixture_sha256']!=SOLVER_PINS['S25.json'] or not 0<=w['elapsed_ms']<=10000 or len(w['pairs'])!=3: raise ValueError('WORKER_SCOPE')
    checked=[]
    for pair in w['pairs']:
        if len(pair)!=2 or {p['Method'] for p in pair}!={'FIFO','CHEAPEST'}: raise ValueError('PAIR_METHODS')
        for p in pair:
            if not 0<=p['FirstFeasibleMs']<=p['SearchMs']<=5000 or not 0<=p['Evaluations']<=100000: raise ValueError('SEARCH_BOUND')
            result=verifier.validate(fixture,p)
            if any(result[k]!=v for k,v in {'hard_violations':0,'served':24,'cases':60,'unserved':['J25'],'tiers':{'mandatory':5,'high':5,'normal':14},'metres':154700 if p['Method']=='FIFO' else 89400}.items()): raise ValueError('SOLVER_RESULT')
            checked.append(result)
    return {'validated_plans':len(checked),'hard_violations':0,'served':24,'cases':60,'unserved':['J25']}


def adapter_fixture(adapter):
    """Existing C1 adapter patches HTTPS internally. No provider response or key."""
    r=adapter.run_offline(adapter.fixtures())
    if r!={'mode':'OFFLINE_ONLY','code':'PASS_OFFLINE_ONLY','validated':12,'sessions_completed':2,'provider_requests':0}: raise ValueError('ADAPTER_HELD')
    return {'adapter_mode':'SYNTHETIC','adapter_ok':True,'provider_requests':0}


def empty_restore(assets):
    restore=assets['project']['restore']
    if assets['libraries']!={} or not all(x=={} for x in assets['targets'].values()) or restore.get('sources') or restore.get('fallbackFolders') or any(x.get('dependencies') for x in assets['project']['frameworks'].values()): raise ValueError('EXTERNAL_GRAPH')


class Regression(unittest.TestCase):
    def worker(self):
        return {'status':'M03_REVIEW_REQUIRED','runtime':'10.0.15','fixture_sha256':SOLVER_PINS['S25.json'],'elapsed_ms':300,
            'pairs':[[{'Method':m,'FirstFeasibleMs':1,'SearchMs':2,'Evaluations':10} for m in ('FIFO','CHEAPEST')] for _ in range(3)]}
    def verifier(self):
        v=Mock(); v.validate.side_effect=lambda f,p:dict(hard_violations=0,served=24,cases=60,unserved=['J25'],tiers={'mandatory':5,'high':5,'normal':14},metres=154700 if p['Method']=='FIFO' else 89400);return v
    def check(self,w,v=None): return review_worker('LAP_D145_M03_WORKER '+json.dumps(w),self.verifier() if v is None else v,{})
    def test_worker(self): self.assertEqual(self.check(self.worker())['validated_plans'],6)
    def test_wrong_service(self):
        v=self.verifier();v.validate.side_effect=None;v.validate.return_value={'hard_violations':1}
        with self.assertRaisesRegex(ValueError,'SOLVER_RESULT'): self.check(self.worker(),v)
    def test_wrong_fixture(self):
        w=self.worker();w['fixture_sha256']='wrong'
        with self.assertRaisesRegex(ValueError,'WORKER_SCOPE'):self.check(w)
    def test_budget(self):
        w=self.worker();w['pairs'][0][0]['SearchMs']=5001
        with self.assertRaisesRegex(ValueError,'SEARCH_BOUND'):self.check(w)
    def test_adapter(self):
        a=Mock();a.run_offline.return_value={'mode':'OFFLINE_ONLY','code':'PASS_OFFLINE_ONLY','validated':12,'sessions_completed':2,'provider_requests':0}
        self.assertEqual(adapter_fixture(a)['provider_requests'],0)
        a.run_offline.return_value['provider_requests']=1
        with self.assertRaisesRegex(ValueError,'ADAPTER_HELD'):adapter_fixture(a)
    def test_empty_restore(self):
        a={'libraries':{},'targets':{'net10.0':{}},'project':{'restore':{'sources':{}},'frameworks':{'net10.0':{}}}}
        empty_restore(a);a['project']['restore']['sources']={'https://example.invalid':{}}
        with self.assertRaisesRegex(ValueError,'EXTERNAL_GRAPH'):empty_restore(a)
    def test_source_pin(self):
        import tempfile
        with tempfile.TemporaryDirectory() as p:
            folder=Path(p); (folder/'a').write_bytes(b'abc\r\n'); h=hashlib.sha256(b'abc\n').hexdigest()
            self.assertEqual(source_bytes(folder,{'a':h}),{'a':b'abc\n'})
            with self.assertRaisesRegex(ValueError,'SOURCE_PIN'):source_bytes(folder,{'a':'wrong'})


if __name__=='__main__': unittest.main(verbosity=2)
