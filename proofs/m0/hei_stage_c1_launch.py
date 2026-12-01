"""D-168: fixed owner-local national proof. Default invocation runs offline tests."""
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
TASK = 'HEIGIT-C1-NATIONAL-01'
ADAPTER_SHA = '4ef764ed3658a4b2dec6a443c7d94186fff2c7768a153f9903dc8e197e9af456'
CODES = {'OK','PREFLIGHT','REPLAY','CANCELLED','KEY','UNKNOWN','DEADLINE','WATCHDOG','CHILD','AUTH','FORBIDDEN','QUOTA','HTTP_FAILURE','TRANSPORT','RESPONSE','GRAPH','PARITY'}


def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest()


def deps():
    if digest(HERE/'hei_stage_c_adapter.py') != ADAPTER_SHA:
        raise ValueError('PIN')
    import hei_stage_c_adapter as a
    a.verify()
    return a


def git(*args):
    return subprocess.check_output(['git','-C',str(ROOT),*args],stderr=subprocess.DEVNULL,timeout=10).decode().strip()


def preflight(head):
    if len(head)!=40 or any(c not in '0123456789abcdef' for c in head): raise ValueError('HEAD')
    if git('rev-parse','HEAD')!=head or git('branch','--show-current')!='main' or git('status','--porcelain') or git('rev-parse','refs/remotes/origin/main')!=head: raise ValueError('CHECKOUT')
    if git('remote','get-url','origin') not in ('https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch.git','https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch','git@github.com:Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch.git'): raise ValueError('ORIGIN')
    m=json.loads((HERE/'hei_stage_c1_activation.json').read_text(encoding='utf-8'))
    if (m['task'],m['authority'],m['mode'],m['launcher_sha256'])!=(TASK,'D-168','OWNER_LOCAL_ONCE',digest(Path(__file__))): raise ValueError('ACTIVATION')
    if json.loads((HERE/'hei_stage_b_activation.json').read_text(encoding='utf-8'))['mode']!='CONSUMED': raise ValueError('STAGE_B')
    a=deps(); proposal=json.loads((HERE/'hei_stage_c_proposal.json').read_text(encoding='utf-8'))
    if proposal['specs']!=a.verify()[0].manifest() or proposal['live_authorised'] is not False: raise ValueError('PROPOSAL')
    return a


def write_once(path,obj):
    with path.open('x',encoding='utf-8') as f:
        json.dump(obj,f,sort_keys=True); f.flush(); os.fsync(f.fileno())


def record(code,head,count,validated,sessions):
    code=code if type(code) is str and code in CODES else 'CHILD'
    return {'task':TASK,'source_sha':head,'code':code,'disposition':'REVIEW_REQUIRED' if code=='OK' else 'HELD','attempts_reserved_upper_bound':count,'validated':validated,'sessions_completed':sessions,'attribution':'© openrouteservice by HeiGIT | Data from OpenStreetMap','licence':'https://creativecommons.org/licenses/by-sa/4.0/'}


def claim(root,head,i):
    grant={'task':TASK,'head':head,'index':i}
    if (root/'receipt.json').exists() or json.loads((root/f'grant-{i}.json').read_text(encoding='utf-8'))!=grant: raise ValueError('GRANT')
    write_once(root/f'claim-{i}.json',grant)


def worker(head,i,key):
    a=preflight(head); root=ROOT/'.runtime'/'routing'/TASK
    if not 0<=i<12 or json.loads((root/'started.json').read_text(encoding='utf-8'))!={'task':TASK,'head':head}: raise ValueError('START')
    claim(root,head,i)
    _,_,t=a.verify(); _,path,body,_=a.spec(i)
    try:
        raw=t.exchange(path,json.dumps(body,sort_keys=True,separators=(',',':')).encode('ascii'),key,time.monotonic()+20)
        value,identity=a.inspect(i,raw); return {'code':'OK','value':value,'identity':identity}
    except t.Held as e: return {'code':str(e) if str(e) in CODES else 'RESPONSE'}
    except Exception: return {'code':'RESPONSE'}


def child(head,i,key,timeout):
    try:
        p=subprocess.run([sys.executable,'-E','-s','-B',str(Path(__file__)),'--child',head,str(i)],input=key.encode('ascii'),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout,check=False)
        if p.returncode or p.stderr or len(p.stdout)>4096: return {'code':'CHILD'}
        return json.loads(p.stdout)
    except subprocess.TimeoutExpired: return {'code':'WATCHDOG'}
    except (OSError,ValueError): return {'code':'CHILD'}


def sequence(root,head,key,execute=child,clock=time.monotonic,sleep=time.sleep):
    a=deps(); p,v,_=a.verify(); count=validated=sessions=0; values=[]; identities={}; start=clock()
    try:
        for i in range(12):
            if i: sleep(3)
            if i==6: start=clock()
            left=180-(clock()-start)
            if left<=0: return record('DEADLINE',head,count,validated,sessions)
            write_once(root/f'grant-{i}.json',{'task':TASK,'head':head,'index':i}); count+=1
            begin=clock(); timeout=min(20,180-(begin-start))
            if timeout<=0: return record('DEADLINE',head,count,validated,sessions)
            x=execute(head,i,key,timeout)
            if clock()-begin>timeout or clock()-start>180: return record('DEADLINE',head,count,validated,sessions)
            if type(x) is not dict or x.get('code')!='OK': return record(x.get('code') if type(x) is dict else 'CHILD',head,count,validated,sessions)
            region,profile,*_=p.plan()[i]; k=(region,profile); identity=tuple(x['identity'])
            if k in identities and identities[k]!=identity: return record('GRAPH',head,count,validated,sessions)
            identities[k]=identity; values.append(x['value']); validated+=1
            if i%3==2:
                d,times=values[-3]
                for j,(u,w) in enumerate(((0,1),(1,0))):
                    rd,rt=values[-2+j]
                    if not(v.close(d[u][w],rd,100,.05) and v.close(times[u][w],rt,60,.10)): return record('PARITY',head,count,validated,sessions)
            if i%6==5: sessions+=1
        return record('OK',head,count,validated,sessions)
    except (Exception,KeyboardInterrupt): return record('UNKNOWN',head,min(12,count+1),validated,sessions)


def owner(head):
    root=ROOT/'.runtime'/'routing'/TASK
    try:
        a=preflight(head)
        if root.exists(): return record('REPLAY',head,12,0,0)
        if not unittest.TextTestRunner(stream=sys.stderr,verbosity=1).run(unittest.defaultTestLoader.loadTestsFromTestCase(Regression)).wasSuccessful(): return record('PREFLIGHT',head,0,0,0)
        print('Confirm in ordinary browser: Basic/free, no billing/payment/trial, at least 4 matrix and 8 directions remaining. No upgrade.')
        if input('Type START only if confirmed: ')!='START': return record('CANCELLED',head,0,0,0)
        root.mkdir(parents=True,exist_ok=False); write_once(root/'started.json',{'task':TASK,'head':head})
        try: key=a.verify()[2].key_input()
        except (Exception,KeyboardInterrupt): r=record('KEY',head,0,0,0)
        else:
            try: r=sequence(root,head,key)
            finally: del key
        write_once(root/'receipt.json',r); return r
    except (Exception,KeyboardInterrupt): return record('UNKNOWN' if root.exists() else 'PREFLIGHT',head,12 if root.exists() else 0,0,0)


class Regression(unittest.TestCase):
    def mock(self,h,i,k,t):
        a=deps(); value,identity=a.inspect(i,json.dumps(a.fixture(i,2)).encode()); return {'code':'OK','value':value,'identity':identity}
    def case(self,fn):
        now=[0]; starts=[]
        def sleep(n): now[0]+=n
        def execute(h,i,k,t): starts.append(now[0]); return fn(h,i,k,t)
        with tempfile.TemporaryDirectory() as p:
            root=Path(p); r=sequence(root,'a'*40,'synthetic',execute,lambda:now[0],sleep)
            return r,len(list(root.glob('grant-*.json'))),starts
    def test_pins(self): self.assertEqual(len(deps().verify()[0].manifest()),12)
    def test_pass(self):
        r,n,starts=self.case(self.mock); self.assertEqual((r['code'],n,r['validated'],r['sessions_completed']),('OK',12,12,2)); self.assertEqual(starts,list(range(0,36,3)))
    def test_stop_first_lane(self):
        r,n,_=self.case(lambda h,i,k,t: {'code':'QUOTA'} if i==2 else self.mock(h,i,k,t)); self.assertEqual((r['code'],n,r['sessions_completed']),('QUOTA',3,0))
    def test_stop_second_lane(self):
        r,n,_=self.case(lambda h,i,k,t: {'code':'WATCHDOG'} if i==8 else self.mock(h,i,k,t)); self.assertEqual((r['code'],n,r['sessions_completed']),('WATCHDOG',9,1))
    def test_interrupted(self):
        def f(*a): raise KeyboardInterrupt
        r,n,_=self.case(f); self.assertEqual((r['code'],n,r['attempts_reserved_upper_bound']),('UNKNOWN',1,2))
    def test_claim_once(self):
        with tempfile.TemporaryDirectory() as p:
            root=Path(p); write_once(root/'grant-0.json',{'task':TASK,'head':'a'*40,'index':0}); claim(root,'a'*40,0)
            with self.assertRaises(FileExistsError): claim(root,'a'*40,0)
            with self.assertRaises(ValueError): claim(root,'b'*40,0)
    def test_graph(self):
        def f(h,i,k,t):
            x=self.mock(h,i,k,t)
            if i==1: x['identity']=('9.10.0','2026-11-21T00:00:00Z')
            return x
        r,n,_=self.case(f); self.assertEqual((r['code'],n),('GRAPH',2))
    def test_parity(self):
        def f(h,i,k,t):
            x=self.mock(h,i,k,t)
            if i==2: x['value']=(100,100)
            return x
        r,n,_=self.case(f); self.assertEqual((r['code'],n,r['sessions_completed']),('PARITY',3,0))
    def test_preflight_denies(self):
        with patch(__name__+'.git',return_value='wrong'):
            with self.assertRaises(ValueError): preflight('a'*40)
    def test_redaction(self):
        r,n,_=self.case(lambda *a: {'code':'synthetic-secret'}); self.assertEqual(r['code'],'CHILD'); self.assertNotIn('synthetic-secret',str(r))


if __name__=='__main__':
    if len(sys.argv)==1: unittest.main(verbosity=2)
    elif len(sys.argv)==3 and sys.argv[1]=='--run':
        r=owner(sys.argv[2]); print(json.dumps(r,ensure_ascii=True)); sys.exit(0 if r['code']=='OK' else 2)
    elif len(sys.argv)==4 and sys.argv[1]=='--child' and sys.argv[3] in tuple(map(str,range(12))):
        try:
            key=sys.stdin.buffer.read(2049).decode('ascii'); out=worker(sys.argv[2],int(sys.argv[3]),key) if len(key)<=2048 else {'code':'KEY'}
        except Exception: out={'code':'CHILD'}
        print(json.dumps(out,separators=(',',':'),ensure_ascii=True))
    else: sys.exit(2)
