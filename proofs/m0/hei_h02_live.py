"""D-247: single private H02 proof. Default CLI runs offline tests only."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
TASK = 'HEIGIT-H02-01'
PIN = 'aca079d91e962679fc1574f82c15c27f3784a97809995acbbd4a71db394055f9'
ORIGINS = ('https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch.git',
           'https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch',
           'git@github.com:Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch.git')
CODES = {'HOLD','FAIL','RESPONSE','PROVENANCE','QUERY','METRIC','GRAPH','QUOTA','AUTH',
         'FORBIDDEN','HTTP_FAILURE','WATCHDOG','DEADLINE','REPLAY','CHILD','UNKNOWN',
         'PREFLIGHT','CANCELLED','KEY','OK'}


def require(ok):
    if not ok: raise ValueError('PREFLIGHT')


def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest()


def deps():
    require(digest(HERE/'hei_h02_proof.py')==PIN)
    import hei_h02_proof as p
    o,t=p.deps()
    for i in range(4): o.body(i)
    return p,o,t


def git(*args):
    return subprocess.check_output(['git','-C',str(ROOT),*args],stderr=subprocess.DEVNULL,timeout=10).decode().strip()


def preflight(head):
    require(re.fullmatch('[0-9a-f]{40}',head) is not None)
    require(git('rev-parse','HEAD')==head and git('branch','--show-current')=='main'
            and git('rev-parse','refs/remotes/origin/main')==head and not git('status','--porcelain')
            and git('remote','get-url','origin') in ORIGINS)
    p,o,t=deps()
    m=json.loads((HERE/'hei_h02_activation.json').read_text(encoding='utf-8'))
    require(m=={'task':TASK,'authority':'D-247','mode':'OWNER_LOCAL_ONCE','launcher_sha256':digest(Path(__file__)),
                'proof_sha256':PIN,'request_hashes':list(o.HASHES),'max_attempts':4})
    s=json.loads((ROOT/'CONTINUATION_STATE.json').read_text(encoding='utf-8'))
    require(s['task']['id']=='MX06-H02-OWNER-LIVE-ONCE' and s['operation']['id']==TASK
            and s['operation']['state']=='AUTHORISED_AWAITING_OWNER' and s['operation']['consumed'] is False)
    return p,o,t


def write_once(path,obj):
    with path.open('x',encoding='utf-8') as f:
        json.dump(obj,f,sort_keys=True); f.flush(); os.fsync(f.fileno())


def grant(head,i): return {'task':TASK,'head':head,'index':i}


def claim(root,head,i):
    require(type(i) is int and 0<=i<4 and not (root/'receipt.json').exists())
    require(json.loads((root/'started.json').read_text(encoding='utf-8'))=={'task':TASK,'head':head})
    require(json.loads((root/f'grant-{i}.json').read_text(encoding='utf-8'))==grant(head,i))
    write_once(root/f'claim-{i}.json',grant(head,i))


def worker(head,i,key):
    p,o,t=preflight(head); root=ROOT/'.runtime'/'routing'/TASK
    claim(root,head,i)
    try:
        raw=t.exchange(o.PATH,o.body(i),key,time.monotonic()+20)
        return p.inspect(i,raw)
    except Exception as e:
        return {'code':str(e) if str(e) in CODES else 'RESPONSE'}


def child(head,i,key,timeout):
    try:
        r=subprocess.run([sys.executable,'-E','-s','-B',str(Path(__file__)),'--child',head,str(i)],
                         input=key.encode('ascii'),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout,check=False)
        if r.returncode or r.stderr or len(r.stdout)>4096: return {'code':'CHILD'}
        return json.loads(r.stdout)
    except subprocess.TimeoutExpired: return {'code':'WATCHDOG'}
    except (OSError,ValueError): return {'code':'CHILD'}


def receipt(head,code,count,validated):
    return {'task':TASK,'source_sha':head,'code':code if code in CODES else 'CHILD',
            'disposition':'REVIEW_REQUIRED' if code=='OK' else 'HELD',
            'attempts_reserved_upper_bound':count,'validated':validated,
            'attribution':'© openrouteservice by HeiGIT | Data from OpenStreetMap',
            'licence':'https://creativecommons.org/licenses/by-sa/4.0/'}


def sequence(root,head,key,execute=child,clock=time.monotonic,sleep=time.sleep):
    count=validated=0; identity=None; start=clock(); code='UNKNOWN'
    try:
        for i in range(4):
            if i: sleep(3)
            left=90-(clock()-start)
            if left<=0: code='DEADLINE'; break
            write_once(root/f'grant-{i}.json',grant(head,i)); count+=1
            begin=clock(); timeout=min(20,90-(begin-start))
            if timeout<=0: code='DEADLINE'; break
            x=execute(head,i,key,timeout)
            if clock()-begin>timeout or clock()-start>90: code='DEADLINE'; break
            code=x.get('code','CHILD') if type(x) is dict else 'CHILD'
            if code not in ('TRAVERSES','AVOIDS'):
                if type(code) is not str or code not in CODES or code=='OK': code='CHILD'
                break
            current=x.get('identity')
            if type(current) is not list or len(current)!=2 or not all(type(v) is str and len(v)<=32 for v in current): code='CHILD'; break
            if identity is not None and identity!=current: code='GRAPH'; break
            identity=current
            if code!=('TRAVERSES' if i%2==0 else 'AVOIDS'): code='FAIL' if i%2 else 'HOLD'; break
            validated+=1
        else: code='OK'
    except (Exception,KeyboardInterrupt): code='UNKNOWN'; count=4
    return receipt(head,code,count,validated)


def owner(head):
    root=ROOT/'.runtime'/'routing'/TASK
    try:
        p,o,t=preflight(head)
        if root.exists(): return receipt(head,'REPLAY',4,0)
        print('Confirm existing free account, no payment/billing/trial/upgrade, >=4 Directions remaining. No other provider use during proof.')
        if input('Type START only if confirmed: ')!='START': return receipt(head,'CANCELLED',0,0)
        root.mkdir(parents=True,exist_ok=False)
        write_once(root/'started.json',{'task':TASK,'head':head})
        try: key=t.key_input()
        except (Exception,KeyboardInterrupt): r=receipt(head,'KEY',0,0)
        else:
            try: r=sequence(root,head,key)
            finally: del key
        write_once(root/'receipt.json',r); return r
    except (Exception,KeyboardInterrupt): return receipt(head,'UNKNOWN' if root.exists() else 'PREFLIGHT',4 if root.exists() else 0,0)


class Tests(unittest.TestCase):
    def test_pins(self): self.assertEqual(len(deps()[1].HASHES),4)
    def test_preflight_reject(self):
        with patch(__name__+'.git',return_value='wrong'):
            with self.assertRaises(ValueError): preflight('a'*40)
    def test_claim(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d); h='a'*40; write_once(root/'started.json',{'task':TASK,'head':h})
            with self.assertRaises(FileNotFoundError): claim(root,h,0)
            write_once(root/'grant-0.json',grant(h,0)); claim(root,h,0)
            with self.assertRaises(FileExistsError): claim(root,h,0)
            with self.assertRaises(ValueError): claim(root,'b'*40,0)
    def case(self,fn):
        now=[0]; calls=[]
        def sleep(n): now[0]+=n
        def execute(h,i,k,t): calls.append(now[0]); return fn(i)
        with tempfile.TemporaryDirectory() as d:
            r=sequence(Path(d),'a'*40,'synthetic',execute,lambda:now[0],sleep)
            return r,calls,len(list(Path(d).glob('grant-*.json')))
    def mock(self,i): return deps()[0].mock_attempt(i)
    def test_complete(self):
        r,c,n=self.case(self.mock); self.assertEqual((r['code'],r['validated'],n,c),('OK',4,4,[0,3,6,9]))
    def test_quota(self):
        r,c,n=self.case(lambda i: {'code':'QUOTA'} if i==1 else self.mock(i)); self.assertEqual((r['code'],n),('QUOTA',2))
    def test_high(self):
        r,c,n=self.case(lambda i: {'code':'TRAVERSES','identity':['10.1.2','2026-12-01T00:00:00Z']} if i==1 else self.mock(i)); self.assertEqual((r['code'],n),('FAIL',2))
    def test_graph(self):
        r,c,n=self.case(lambda i: {'code':'AVOIDS','identity':['10.1.2','2026-12-02T00:00:00Z']} if i==1 else self.mock(i)); self.assertEqual((r['code'],n),('GRAPH',2))
    def test_invalid_and_redaction(self):
        for x in ({'code':'private-secret'},{'code':'OK'},{'code':['bad']}):
            r,c,n=self.case(lambda i:x); self.assertEqual((r['code'],n),('CHILD',1)); self.assertNotIn('private-secret',str(r))
    def test_interruption(self):
        def stop(i): raise KeyboardInterrupt
        r,c,n=self.case(stop); self.assertEqual((r['code'],r['attempts_reserved_upper_bound'],n),('UNKNOWN',4,1))
    def test_child_timeout(self):
        with patch('subprocess.run',side_effect=subprocess.TimeoutExpired('mock',20)):
            self.assertEqual(child('a'*40,0,'synthetic',20),{'code':'WATCHDOG'})


if __name__=='__main__':
    if len(sys.argv)==1: unittest.main(verbosity=2)
    elif len(sys.argv)==3 and sys.argv[1]=='--run':
        r=owner(sys.argv[2]); print(json.dumps(r,ensure_ascii=True)); sys.exit(0 if r['code']=='OK' else 2)
    elif len(sys.argv)==4 and sys.argv[1]=='--child' and sys.argv[3] in ('0','1','2','3'):
        try:
            key=sys.stdin.buffer.read(2049).decode('ascii')
            out=worker(sys.argv[2],int(sys.argv[3]),key) if 1<=len(key)<=2048 else {'code':'KEY'}
        except Exception: out={'code':'CHILD'}
        print(json.dumps(out,separators=(',',':'),ensure_ascii=True))
    else: sys.exit(2)
