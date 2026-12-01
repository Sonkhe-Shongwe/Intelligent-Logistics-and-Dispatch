"""D-166 one-shot Stage B owner-local launcher. Default invocation is offline tests."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
TASK = 'HEIGIT-B-SMOKE-01'
PINS = {'hei_stage_b.py':'277dcc446e15f1237f1ef086caca857d12acfadf1f73835af97781df30d0001e',
        'hei_stage_a.py':'00d6059b04a6ef4b51899fb21665f7b7d30352d4195df057fc26f22b6995f66e',
        'hei_stage_a_transport.py':'599cfaf471dc177bcd4f87c2af97d52731f98617a6f39b5fa7049ec8ad54caaf'}
HASHES = ('b41edbeaffcb34e86fb492a65b03d5cfa80766174f218a14ea04515b1bc8d911',
          '80906de8bae8ec97efb665d5f33a8e3af71315e19ee4e8598c9a975b3d988a32',
          '557d5bd453cb7c4e292538712f980794622fdd945d5ac669f7a219c05a521205')
ATTR = '© openrouteservice by HeiGIT | Data from OpenStreetMap'
CODES = {'OK','PREFLIGHT','REPLAY','CANCELLED','KEY','UNKNOWN','JOURNAL','DEADLINE','WATCHDOG','CHILD','AUTH','FORBIDDEN','QUOTA','HTTP_FAILURE','TRANSPORT','RESPONSE','GRAPH','PARITY'}


def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest()


def dependencies():
    if not all(digest(HERE/name)==value for name,value in PINS.items()):
        raise ValueError('PIN')
    import hei_stage_b as b
    for i in range(6):
        req,path,body=b.spec(i)
        raw=json.dumps(body,sort_keys=True,separators=(',',':')).encode('ascii')
        if hashlib.sha256(raw).hexdigest()!=HASHES[i%3]:
            raise ValueError('BODY')
    return b


def git(*args):
    return subprocess.check_output(['git','-C',str(ROOT),*args],stderr=subprocess.DEVNULL,timeout=10).decode().strip()


def preflight(head):
    if len(head)!=40 or any(c not in '0123456789abcdef' for c in head):
        raise ValueError('HEAD')
    if git('rev-parse','HEAD')!=head or git('branch','--show-current')!='main' or git('status','--porcelain'):
        raise ValueError('CHECKOUT')
    if git('remote','get-url','origin') not in ('https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch.git','https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch','git@github.com:Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch.git'):
        raise ValueError('ORIGIN')
    if git('rev-parse','refs/remotes/origin/main')!=head:
        raise ValueError('REMOTE')
    # Activation record is tracked in this exact checkout. No user-supplied code.
    m=json.loads((HERE/'hei_stage_b_activation.json').read_text(encoding='utf-8'))
    if m['task']!=TASK or m['authority']!='D-166' or m['mode']!='OWNER_LOCAL_ONCE' or m['launcher_sha256']!=digest(Path(__file__)):
        raise ValueError('ACTIVATION')
    return dependencies()


def write_once(path,obj):
    with path.open('x',encoding='utf-8') as f:
        json.dump(obj,f,sort_keys=True); f.flush(); os.fsync(f.fileno())


def record(code,head,attempts,validated):
    code=code if type(code) is str and code in CODES else 'CHILD'
    return {'task':TASK,'source_sha':head,'code':code,'disposition':'REVIEW_REQUIRED' if code=='OK' else 'HELD',
            'attempts_reserved_upper_bound':attempts,'validated':validated,'attribution':ATTR,
            'licence':'https://creativecommons.org/licenses/by-sa/4.0/'}


def claim(root,head,i):
    grant=json.loads((root/f'grant-{i}.json').read_text(encoding='utf-8'))
    if grant!={'task':TASK,'head':head,'index':i} or (root/'receipt.json').exists():
        raise ValueError('GRANT')
    write_once(root/f'claim-{i}.json',grant)


def worker(head,i,key):
    b=preflight(head)
    root=ROOT/'.runtime'/'routing'/TASK
    if json.loads((root/'started.json').read_text(encoding='utf-8'))!={'task':TASK,'head':head}:
        raise ValueError('START')
    claim(root,head,i)
    _,path,body=b.spec(i)
    raw=json.dumps(body,sort_keys=True,separators=(',',':')).encode('ascii')
    try:
        return b.inspect(i,b.t.exchange(path,raw,key,time.monotonic()+20))
    except b.t.Held as e:
        return {'code':str(e) if str(e) in CODES else 'RESPONSE'}
    except Exception:
        return {'code':'RESPONSE'}


def child(head,i,key,timeout):
    try:
        p=subprocess.run([sys.executable,'-E','-s','-B',str(Path(__file__)), '--child',head,str(i)],input=key.encode('ascii'),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout,check=False)
        if p.returncode or p.stderr or len(p.stdout)>4096:
            return {'code':'CHILD'}
        return json.loads(p.stdout)
    except subprocess.TimeoutExpired:
        return {'code':'WATCHDOG'}
    except (OSError,ValueError):
        return {'code':'CHILD'}


def sequence(root,head,key,execute=child,clock=time.monotonic,sleep=time.sleep):
    b=dependencies(); start=clock(); count=0; values=[]; ids={}
    try:
        for i in range(6):
            if i: sleep(3)  # space from previous completion, not just launch
            left=180-(clock()-start)
            if left<=0: return record('DEADLINE',head,count,len(values))
            write_once(root/f'grant-{i}.json',{'task':TASK,'head':head,'index':i})
            count+=1  # upper bound even if child never transmitted
            begin=clock(); timeout=min(20,left)
            x=execute(head,i,key,timeout)
            if clock()-begin>timeout or clock()-start>180:
                return record('DEADLINE',head,count,len(values))
            if type(x) is not dict or x.get('code')!='OK':
                return record(x.get('code') if type(x) is dict else 'CHILD',head,count,len(values))
            profile=b.v.plan()[i].profile; identity=tuple(x['identity'])
            if profile in ids and ids[profile]!=identity:
                return record('GRAPH',head,count,len(values))
            ids[profile]=identity; values.append(x['value'])
        for j in (0,3):
            d,t=values[j]
            for k,(a,z) in enumerate(((0,1),(1,0)),1):
                rd,rt=values[j+k]
                if not (b.v.close(d[a][z],rd,100,.05) and b.v.close(t[a][z],rt,60,.10)):
                    return record('PARITY',head,count,len(values))
        return record('OK',head,count,len(values))
    except (Exception,KeyboardInterrupt):
        # If a grant write was interrupted, even its exact outcome is uncertain.
        return record('UNKNOWN',head,min(6,max(count+1,count)),len(values))


def owner(head):
    try:
        b=preflight(head)
        root=ROOT/'.runtime'/'routing'/TASK
        if root.exists(): return record('REPLAY',head,6,0)
        # A real Windows offline regression is a precondition to consent/key input.
        suite=unittest.defaultTestLoader.loadTestsFromTestCase(Regression)
        if not unittest.TextTestRunner(stream=sys.stderr,verbosity=1).run(suite).wasSuccessful():
            return record('PREFLIGHT',head,0,0)
        print('Confirm in ordinary browser: Basic/free; no billing/payment/trial; at least 2 matrix and 4 directions requests remaining. No upgrade. Type START only if confirmed.')
        if input('START: ')!='START': return record('CANCELLED',head,0,0)
        root.mkdir(parents=True,exist_ok=False)
        write_once(root/'started.json',{'task':TASK,'head':head})
        try:
            key=b.t.key_input()
        except (Exception,KeyboardInterrupt):
            r=record('KEY',head,0,0)
        else:
            try: r=sequence(root,head,key)
            finally: del key
        try: write_once(root/'receipt.json',r)
        except OSError: return record('UNKNOWN',head,6,0)
        return r
    except (Exception,KeyboardInterrupt):
        return record('UNKNOWN',head,6,0) if (ROOT/'.runtime'/'routing'/TASK).exists() else record('PREFLIGHT',head,0,0)


class Regression(unittest.TestCase):
    def mock(self,h,i,k,t):
        b=dependencies(); return b.inspect(i,json.dumps(b.fixture(i)).encode())
    def case(self,fn):
        now=[0]
        def sleep(n): now[0]+=n
        with tempfile.TemporaryDirectory() as p:
            root=Path(p); r=sequence(root,'a'*40,'synthetic',fn,lambda:now[0],sleep)
            return r,len(list(root.glob('grant-*.json'))),now[0]
    def test_pins(self): self.assertEqual(len(dependencies().POINTS),2)
    def test_pass(self):
        r,n,elapsed=self.case(self.mock); self.assertEqual((r['code'],n,elapsed),('OK',6,15))
    def test_quota(self):
        r,n,_=self.case(lambda h,i,k,t: {'code':'QUOTA'} if i==1 else self.mock(h,i,k,t)); self.assertEqual((r['code'],n,r['validated']),('QUOTA',2,1))
    def test_interruption(self):
        def interrupted(*a): raise KeyboardInterrupt
        r,n,_=self.case(interrupted); self.assertEqual((r['code'],n,r['attempts_reserved_upper_bound']),('UNKNOWN',1,2))
    def test_claim_once(self):
        with tempfile.TemporaryDirectory() as p:
            root=Path(p); write_once(root/'grant-0.json',{'task':TASK,'head':'a'*40,'index':0}); claim(root,'a'*40,0)
            with self.assertRaises(FileExistsError): claim(root,'a'*40,0)
            with self.assertRaises(FileNotFoundError): claim(root,'a'*40,1)
    def test_wrong_head(self):
        with tempfile.TemporaryDirectory() as p:
            root=Path(p); write_once(root/'grant-0.json',{'task':TASK,'head':'a'*40,'index':0})
            with self.assertRaises(ValueError): claim(root,'b'*40,0)
    def test_redacted(self):
        r,n,_=self.case(lambda *a: {'code':'synthetic-secret'}); self.assertEqual(r['code'],'CHILD'); self.assertNotIn('synthetic-secret',str(r))
    def test_preflight_denies(self):
        with patch(__name__+'.git',return_value='wrong'):
            with self.assertRaises(ValueError): preflight('a'*40)


if __name__=='__main__':
    if len(sys.argv)==1: unittest.main(verbosity=2)
    elif len(sys.argv)==3 and sys.argv[1]=='--run':
        r=owner(sys.argv[2]); print(json.dumps(r,ensure_ascii=True)); sys.exit(0 if r['code']=='OK' else 2)
    elif len(sys.argv)==4 and sys.argv[1]=='--child' and sys.argv[3] in tuple(map(str,range(6))):
        try:
            key=sys.stdin.buffer.read(2049).decode('ascii')
            out=worker(sys.argv[2],int(sys.argv[3]),key) if len(key)<=2048 else {'code':'KEY'}
        except Exception: out={'code':'CHILD'}
        print(json.dumps(out,separators=(',',':'),ensure_ascii=True))
    else: sys.exit(2)
