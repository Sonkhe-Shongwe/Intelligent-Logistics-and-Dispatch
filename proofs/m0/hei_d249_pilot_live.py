"""D249 one-use private pilot. Default CLI is offline synthetic tests."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
TASK='HEIGIT-PILOT-01'
PINS={'hei_d249_pilot_offline.py':'4850b6a51fa689032559e5ffb18b86f75b6773c7cf7307ab4ff16e3de1759c61',
      'hei_h02_proof.py':'aca079d91e962679fc1574f82c15c27f3784a97809995acbbd4a71db394055f9'}
ORIGINS=('https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch.git','https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch','git@github.com:Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch.git')
CAP=2097152
CODES={'OK','PREFLIGHT','REPLAY','CANCELLED','KEY','CHILD','WATCHDOG','DEADLINE','AUTH','QUOTA','FORBIDDEN','HTTP_FAILURE','TRANSPORT','RESPONSE','BRIDGE','GRAPH','RECORD','UNKNOWN'}


def require(ok,code='PREFLIGHT'):
    if not ok: raise ValueError(code)


def sha(raw): return hashlib.sha256(raw).hexdigest()
def pin(path): return sha(path.read_bytes().replace(b'\r\n',b'\n'))


def deps():
    for name,digest in PINS.items(): require(pin(HERE/name)==digest)
    import hei_d249_pilot_offline as p
    import hei_h02_proof as h
    o,t=h.deps();require(p.PATH==o.PATH and p.PATH in t.PATHS)
    return p,h,t


def git(*args):
    return subprocess.check_output(['git','-C',str(ROOT),*args],stderr=subprocess.DEVNULL,timeout=10).decode().strip()


def plain_dir(path):
    s=path.lstat()
    require(stat.S_ISDIR(s.st_mode) and not stat.S_ISLNK(s.st_mode) and not getattr(s,'st_file_attributes',0)&getattr(stat,'FILE_ATTRIBUTE_REPARSE_POINT',1024))


def journal(create=False):
    root=ROOT/'.runtime'/'routing'/TASK
    require(git('check-ignore','--',root.relative_to(ROOT).as_posix()+'/receipt.json')!='' and not git('ls-files','--',root.relative_to(ROOT).as_posix()))
    for path in (ROOT,ROOT/'.runtime',ROOT/'.runtime'/'routing'):
        if path!=ROOT and create:
            try: path.mkdir(mode=0o700)
            except FileExistsError: pass
        if path.exists() or path.is_symlink(): plain_dir(path)
    if root.exists() or root.is_symlink(): plain_dir(root)
    return root


def preflight(head):
    require(re.fullmatch('[0-9a-f]{40}',head) is not None)
    require(git('rev-parse','HEAD')==head and git('branch','--show-current')=='main' and git('rev-parse','refs/remotes/origin/main')==head and not git('status','--porcelain') and git('remote','get-url','origin') in ORIGINS)
    p,h,t=deps();m=json.loads((HERE/'hei_d249_pilot_contract.json').read_text(encoding='utf-8'))
    require(m['task']==TASK and m['authority']=='D-249' and m['mode']=='OWNER_LOCAL_ONCE' and m['max_attempts']==12 and m['launcher_sha256']==pin(Path(__file__)) and m['offline_sha256']==PINS['hei_d249_pilot_offline.py'] and m['request_hashes']==[sha(p.body(i)) for i in range(12)] and m['retention']=={'max_records':12,'preview_age_hours':24,'private_only':True,'raw_payload':False})
    s=json.loads((ROOT/'CONTINUATION_STATE.json').read_text(encoding='utf-8'))
    require(s['task']['id']=='MX06-D249-OWNER-LIVE-ONCE' and s['operation']['id']==TASK and s['operation']['state']=='AUTHORISED_AWAITING_OWNER' and s['operation']['consumed'] is False)
    return p,h,t


def write_once(path,value):
    raw=json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode('ascii')
    require(len(raw)<=CAP,'RECORD')
    # Exclusive creation, never replace, truncate or delete an existing file.
    with path.open('xb') as f: f.write(raw);f.flush();os.fsync(f.fileno())
    return sha(raw)


def grant(head,i): return {'task':TASK,'head':head,'index':i}


def claim(root,head,i):
    plain_dir(root);require(type(i) is int and 0<=i<12 and not (root/'receipt.json').exists())
    require(json.loads((root/'started.json').read_text())=={'task':TASK,'head':head})
    require(json.loads((root/f'grant-{i:02}.json').read_text())==grant(head,i))
    write_once(root/f'claim-{i:02}.json',grant(head,i))


def worker(head,i,key):
    p,h,t=preflight(head);root=journal();claim(root,head,i)
    raw=t.exchange(p.PATH,p.body(i),key,time.monotonic()+20)
    # Preserve full pinned H02 response checks including opposite-direction rejection.
    verdict=h.inspect(i,raw)['code'] if i<4 else None
    captured=dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    record=p.normalise(i,raw,captured,lambda *_:verdict)
    return {'code':'OK','record':record}


def child(head,i,key,timeout):
    try:
        r=subprocess.run([sys.executable,'-E','-s','-B',str(Path(__file__)),'--child',head,str(i)],input=key.encode('ascii'),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout,check=False)
        if r.returncode or r.stderr or len(r.stdout)>CAP:return {'code':'CHILD'}
        return json.loads(r.stdout)
    except subprocess.TimeoutExpired:return {'code':'WATCHDOG'}
    except (OSError,ValueError):return {'code':'CHILD'}


def receipt(head,code,count,validated):
    return {'task':TASK,'source_sha':head,'code':code if code in CODES else 'CHILD','disposition':'REVIEW_REQUIRED' if code=='OK' else 'HELD','attempts_reserved_upper_bound':count,'validated_retained':validated,'attribution':'© openrouteservice by HeiGIT | Data from OpenStreetMap','licence':'https://creativecommons.org/licenses/by-sa/4.0/'}


def sequence(root,head,key,execute=child,clock=time.monotonic,sleep=time.sleep,now=None):
    p,_,_=deps();count=validated=0;start=clock();identity=None;code='UNKNOWN';records=[]
    if now is None: now=lambda:dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    try:
        plain_dir(root)
        for i in range(12):
            if i:sleep(3)
            if clock()-start>=300:code='DEADLINE';break
            write_once(root/f'grant-{i:02}.json',grant(head,i));count+=1
            begin=clock();timeout=min(20,300-(begin-start))
            if timeout<=0:code='DEADLINE';break
            x=execute(head,i,key,timeout)
            if clock()-begin>timeout or clock()-start>300:code='DEADLINE';break
            code=x.get('code','CHILD') if type(x) is dict else 'CHILD'
            if type(code) is not str or code not in CODES:code='CHILD'
            if code!='OK':break
            record=x.get('record')
            # Child is pinned and validates raw response; parent checks exact allow-list,
            # request identity, age, attribution and common graph before any write.
            fields={'schema','index','request_sha256','endpoints','profile','engine','graph','captured','distance_m','duration_s','geometry','cumulative_mm','snap_m','status','attribution','licence','underlying','modification','disclaimer'}
            expected=json.loads(p.body(i));restrictions=expected['options']['profile_params']['restrictions']
            if type(record) is not dict or set(record)!=fields or type(record['index']) is not int or record['index']!=i or record['request_sha256']!=sha(p.body(i)) or record['endpoints']!=expected['coordinates'] or record['profile']!=restrictions or record['status']!='Validated bounded pilot only' or record['attribution']!=p.ATTRIBUTION or record['licence']!=p.LICENCE or not dt.timedelta(0)<=p.stamp(now())-p.stamp(record['captured'])<=dt.timedelta(hours=24):code='RECORD';break
            current=(record['engine'],record['graph'])
            if identity is not None and current!=identity:code='GRAPH';break
            identity=current
            target=root/f'record-{i:02}.json';digest=write_once(target,record)
            require(sha(target.read_bytes())==digest,'RECORD')
            records.append(record);validated+=1
        else:
            code='OK' if p.eligible(records,now()) else 'RECORD'
    except (Exception,KeyboardInterrupt):code='UNKNOWN';count=12
    return receipt(head,code,count,validated)


def owner(head):
    root=None
    try:
        _,_,t=preflight(head);root=journal(create=True)
        if root.exists() or root.is_symlink():return receipt(head,'REPLAY',12,0)
        print('Confirm current unchanged free account and applicable terms, no billing/payment/trial/upgrade, >=12 Directions remaining, no concurrent use. Private retention only; no raw output or redistribution.')
        if input('Type START only if all conditions hold: ')!='START':return receipt(head,'CANCELLED',0,0)
        root.mkdir(mode=0o700,exist_ok=False);plain_dir(root)
        write_once(root/'started.json',{'task':TASK,'head':head})
        try:key=t.key_input()
        except (Exception,KeyboardInterrupt):r=receipt(head,'KEY',0,0)
        else:
            try:r=sequence(root,head,key)
            finally:del key
        write_once(root/'receipt.json',r);return r
    except (Exception,KeyboardInterrupt):return receipt(head,'UNKNOWN' if root is not None and root.exists() else 'PREFLIGHT',12 if root is not None and root.exists() else 0,0)


class Tests(unittest.TestCase):
    def test_pins(self): self.assertEqual(len({sha(deps()[0].body(i)) for i in range(12)}),12)
    def test_preflight_reject(self):
        with patch(__name__+'.git',return_value='wrong'):
            with self.assertRaises(ValueError):preflight('a'*40)
    def test_claim(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);head='a'*40;write_once(root/'started.json',{'task':TASK,'head':head})
            with self.assertRaises(FileNotFoundError):claim(root,head,0)
            write_once(root/'grant-00.json',grant(head,0));claim(root,head,0)
            with self.assertRaises(FileExistsError):claim(root,head,0)
    def fixture(self,i):return {'code':'OK','record':deps()[0].Tests().record(i)}
    def case(self,fn):
        clock=[0];starts=[]
        def sleep(n):clock[0]+=n
        def execute(h,i,k,t):starts.append(clock[0]);return fn(i)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);r=sequence(root,'a'*40,'synthetic',execute,lambda:clock[0],sleep,lambda:'2026-12-09T05:00:00Z')
            return r,starts,len(list(root.glob('record-*.json'))),len(list(root.glob('grant-*.json')))
    def test_complete(self):
        r,s,n,g=self.case(self.fixture);self.assertEqual((r['code'],r['validated_retained'],n,g,s),('OK',12,12,12,list(range(0,36,3))))
        self.assertNotIn('geometry',r);self.assertNotIn('synthetic',str(r))
    def test_quota(self):
        r,_,n,g=self.case(lambda i:{'code':'QUOTA'} if i==2 else self.fixture(i));self.assertEqual((r['code'],n,g),('QUOTA',2,3))
    def test_graph(self):
        def fn(i):
            x=self.fixture(i)
            if i==1:x['record']['graph']='2026-12-02T00:00:00Z'
            return x
        r,_,n,g=self.case(fn);self.assertEqual((r['code'],n,g),('GRAPH',1,2))
    def test_invalid(self):
        r,_,n,g=self.case(lambda i:{'code':'OK','record':{'key':'secret'}});self.assertEqual((r['code'],n,g),('RECORD',0,1));self.assertNotIn('secret',str(r))
    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'record.json';write_once(f,{'a':1})
            with self.assertRaises(FileExistsError):write_once(f,{'a':2})
            self.assertEqual(json.loads(f.read_text()),{'a':1})
    def test_link_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'target').mkdir();(root/'link').symlink_to(root/'target',target_is_directory=True)
            with self.assertRaises(ValueError):plain_dir(root/'link')
    def test_child_timeout(self):
        with patch('subprocess.run',side_effect=subprocess.TimeoutExpired('mock',20)):
            self.assertEqual(child('a'*40,0,'synthetic',20),{'code':'WATCHDOG'})
    def test_child_key_not_argument(self):
        with patch('subprocess.run') as run:
            run.return_value.returncode=0;run.return_value.stderr=b'';run.return_value.stdout=b'{"code":"QUOTA"}'
            self.assertEqual(child('a'*40,0,'synthetic-private',20),{'code':'QUOTA'});self.assertNotIn('synthetic-private',run.call_args.args[0]);self.assertEqual(run.call_args.kwargs['input'],b'synthetic-private')


if __name__=='__main__':
    if len(sys.argv)==1:unittest.main(verbosity=2)
    elif len(sys.argv)==3 and sys.argv[1]=='--run':
        result=owner(sys.argv[2]);print(json.dumps(result,ensure_ascii=True));sys.exit(0 if result['code']=='OK' else 2)
    elif len(sys.argv)==4 and sys.argv[1]=='--child' and sys.argv[3] in tuple(str(i) for i in range(12)):
        try:
            key=sys.stdin.buffer.read(2049).decode('ascii');result=worker(sys.argv[2],int(sys.argv[3]),key) if 1<=len(key)<=2048 else {'code':'KEY'}
        except Exception as e:result={'code':str(e) if str(e) in CODES else 'RESPONSE'}
        raw=json.dumps(result,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii');sys.stdout.buffer.write(raw if len(raw)<=CAP else b'{"code":"RESPONSE"}')
    else:sys.exit(2)
