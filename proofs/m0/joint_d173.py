"""D-173 bounded foreground recovery. Default CLI is offline regression only."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
TASK='D173-P014-JOINT-02'
MANIFEST='proofs/m0/joint_activation_d173.json'
CURL_SHA='a6092ef37a7f41cc7cf1a8ff1192aa294e82c73fda0fd2143d813c46b81e55a2'
CURL_VERSION='curl 8.22.0 (Windows) libcurl/8.22.0 Schannel zlib/1.3.2 WinIDN WinLDAP'
NAMES=('joint_d173.py','joint_acquire.py','joint_launch.py','joint_guard.py','joint_controller.py','joint_run.py','joint_components.py','joint_policy.py','joint_activation.json','hei_stage_c_adapter.py','hei_stage_c_plan.py','hei_stage_a.py','hei_stage_a_transport.py','map-s2/run_s2.py','map-s2/tar_guard.py','map-s2/pins.json','managed-d145/Baseline.cs','managed-d145/Baseline.csproj','managed-d145/Program.cs','managed-d145/S25.json','managed-d145/T1.json','managed-d145/fixture-manifest.json','managed-d145/independent_validator.py')
ORIGINS=('https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch.git','https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch','git@github.com:Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch.git')


def need(ok,code):
    if not ok:raise ValueError(code)


def git(*args):
    return subprocess.check_output(['git','-C',str(ROOT),*args],stderr=subprocess.DEVNULL,timeout=15).decode('utf-8').strip()


def text_blob(raw):
    data=raw.replace(b'\r\n',b'\n')
    return hashlib.sha1(('blob %d\0'%len(data)).encode()+data).hexdigest()


def source_file(p,cap):
    st=p.lstat()
    need(p.is_file() and not p.is_symlink() and not getattr(st,'st_file_attributes',0)&0x400 and st.st_size<=cap,'SOURCE_FILE')
    raw=p.read_bytes();need(len(raw)==st.st_size,'SOURCE_LENGTH');return raw


def check_manifest(m,head,git_read=git,read_blob=None):
    need(bool(re.fullmatch('[0-9a-f]{40}',head)),'HEAD')
    need(git_read('rev-parse','HEAD')==head and git_read('rev-parse','refs/remotes/origin/main')==head and git_read('branch','--show-current')=='main' and not git_read('status','--porcelain','--untracked-files=all'),'CHECKOUT')
    need(git_read('remote','get-url','origin') in ORIGINS,'ORIGIN')
    need((m.get('id'),m.get('authority'),m.get('status'),m.get('source_commit'),m.get('curl_sha256'))==(TASK,'D-173','READY',git_read('rev-parse','HEAD^'),CURL_SHA),'ACTIVATION')
    pins=m.get('pins',{});need(set(pins)=={'proofs/m0/'+n for n in NAMES},'PIN_SET')
    for path,digest in pins.items():
        need(bool(re.fullmatch('[0-9a-f]{40}',digest)) and git_read('rev-parse','HEAD:'+path)==digest,'TREE_PIN')
        raw=source_file(ROOT/path,2*1024**2) if read_blob is None else read_blob(path)
        need(text_blob(raw)==digest,'WORKTREE_PIN')


def curl_identity(curl,execute=subprocess.run):
    need(hashlib.sha256(source_file(curl,32*1024**2)).hexdigest()==CURL_SHA,'CURL_IDENTITY')
    env={k:v for k,v in os.environ.items() if k.upper() in ('SYSTEMROOT','WINDIR','TEMP','TMP','SYSTEMDRIVE')}
    p=execute([str(curl),'-q','--version'],cwd=curl.parent,env=env,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=10,check=False)
    need(p.returncode==0 and len(p.stdout)<=4096 and p.stdout.decode('ascii').splitlines()[0]==CURL_VERSION,'CURL_VERSION')


def prior_receipt(raw):
    r=json.loads(raw)
    need(r.get('id')=='D172-P014-JOINT-01' and r.get('head')=='ecc535b6f6f03433e5995a7a613240a4fea1a923' and r.get('state')=='HELD' and r.get('npm_advisory_reserved')==1 and r.get('npm_archive_reserved')==1 and r.get('physical_acceptance') is False,'PRIOR_RECEIPT')


def preflight(head):
    need(sys.platform=='win32' and sys.version_info>=(3,12),'WINDOWS_REQUIRED')
    raw=source_file(ROOT/MANIFEST,65536);need(text_blob(raw)==git('rev-parse','HEAD:'+MANIFEST),'MANIFEST_PIN')
    m=json.loads(raw);check_manifest(m,head)
    sys.path.insert(0,str(HERE))
    import joint_acquire as a
    import joint_guard as g
    need(json.loads((HERE/'joint_activation.json').read_bytes())['status']=='CONSUMED','PRIOR_ACTIVATION')
    runtime=ROOT/'.runtime';journal=runtime/'joint';prior=journal/'D172-P014-JOINT-01'
    for path in (runtime,journal,prior):g.regular_directory(path)
    prior_receipt(source_file(prior/'receipt.json',1048576))
    need(not (journal/TASK).exists() and not (journal/TASK).is_symlink(),'ALREADY_CONSUMED')
    need(git('check-ignore','.runtime/dependencies/maplibre-6.20.0/asset.tgz')=='.runtime/dependencies/maplibre-6.20.0/asset.tgz','CACHE_NOT_IGNORED')
    import winreg
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'SOFTWARE\Microsoft\Windows NT\CurrentVersion') as k:
        build=str(winreg.QueryValueEx(k,'CurrentBuild')[0]);ubr=winreg.QueryValueEx(k,'UBR')[0]
    need((build,ubr)==('26300',9974),'WINDOWS_BUILD_CHANGED')
    curl=Path(os.environ['SystemRoot'])/'System32'/'curl.exe';curl_identity(curl)
    return m,curl


def offline_gate():
    env={k:v for k,v in os.environ.items() if not k.upper().startswith('PYTHON')}
    for name in ('joint_guard.py','joint_policy.py','joint_components.py','joint_run.py','joint_controller.py','joint_launch.py','joint_acquire.py','joint_d173.py'):
        p=subprocess.run([sys.executable,'-B','-E','-s',str(HERE/name)],cwd=HERE,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=30)
        need(p.returncode==0 and len(p.stdout)<65536,'OFFLINE_GATE')


def reserve(root,initial,save):
    path=root/TASK;path.mkdir(exist_ok=False);save(path,initial);return path


def prepare_assets(curl,pins,cache,root,receipt,persist,unpack,tar,*,identity=curl_identity):
    import joint_acquire as a
    spec=pins['archive'];targets=pins['targets']
    need(len(targets)==25 and sum(map(len,targets.values()))==27 and spec['url']==a.ARCHIVE and spec['bytes']==a.SIZE and spec['sha256']==a.SHA,'ACQUISITION_PIN')
    a.directory(cache.parent);need(all(p==cache for p in cache.parent.iterdir()),'CACHE_UNEXPECTED')
    assets=root/'assets';assets.mkdir();hashes={}
    def verify(raw):hashes.update(unpack(raw,spec,tar,assets))
    have=cache.exists() or cache.is_symlink()
    if have:
        a.cache_read(cache,verify,size=a.SIZE,digest=a.SHA);receipt['cache']='VERIFIED_HIT';persist()
    body=root/'advisory-body.json';body.write_bytes(json.dumps(targets,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode())
    advisory=root/'advisory';advisory.mkdir();identity(curl)
    receipt['npm_advisory_reserved']=1;persist()
    raw=a.transfer(curl,a.ADVISORY,advisory,receipt['npm'],persist,body)
    # An empty object only; duplicate keys/nonfinite or any advisory never pass.
    need(json.loads(raw)=={},'ADVISORY_HOLD');receipt['advisory']='EMPTY_OBJECT';persist()
    if not have:
        archive=root/'archive';archive.mkdir();identity(curl)
        receipt['npm_archive_reserved']=1;persist()
        raw=a.transfer(curl,a.ARCHIVE,archive,receipt['npm'],persist)
        a.cache_promote(cache,raw,verify,size=a.SIZE,digest=a.SHA)
        need(a.regular(cache).st_size==a.SIZE and hashlib.sha256(cache.read_bytes()).hexdigest()==a.SHA,'CACHE_PUBLISH_HASH')
        receipt['cache']='VERIFIED_PUBLISHED';persist()
    receipt['asset_hashes']=hashes;receipt['cache_sha256']=a.SHA;persist()
    return assets


def owner(head):
    journal=None;receipt={'id':TASK,'head':head,'authority':'D-173','state':'HELD','code':'PREFLIGHT_HELD','npm_advisory_reserved':0,'npm_archive_reserved':0,'npm':[],'geographic_provider_requests':0,'physical_acceptance':False}
    try:
        m,curl=preflight(head);offline_gate()
        import joint_guard as g
        import joint_launch as old
        import joint_acquire as a
        print('One local fictional joint proof. One current npm advisory and conditional exact archive; verified archive retained privately. No retry, install, keys or live geography. Open only the printed loopback URL in your existing ordinary non-elevated browser; keep the tab visible.',flush=True)
        need(input('Type START to consent to this one bounded operation: ')=='START','CANCELLED')
        receipt.update(state='ISSUED',code='UNKNOWN',source_commit=m['source_commit'],offline_gate='PASS',owner_confirmed_ordinary_browser=True,curl_sha256=CURL_SHA)
        journal=reserve(ROOT/'.runtime'/'joint',receipt,g.save_receipt)
        def persist():g.save_receipt(journal,receipt)
        with tempfile.TemporaryDirectory(prefix='lap-d173-') as tmp:
            folder=Path(tmp);old.toolchain(folder);receipt['toolchain']='EXACT_VERSION_PREFLIGHT';persist()
            cache=ROOT/'.runtime'/'dependencies'/'maplibre-6.20.0'
            for path in (cache.parent,cache):path.mkdir(exist_ok=True);a.directory(path)
            sys.path.insert(0,str(HERE/'map-s2'))
            import tar_guard as tar
            pins=json.loads((HERE/'map-s2'/'pins.json').read_bytes())
            assets=prepare_assets(curl,pins,cache/(a.SHA+'.tgz'),folder,receipt,persist,old.unpack_exact,tar)
            import joint_controller as controller
            def checkpoint(record):receipt['workload']=record;persist()
            controller.ENABLED=True
            try:receipt['workload']=controller.run_candidate(assets,checkpoint)
            finally:controller.ENABLED=False
            receipt['code']=receipt['workload']['code']
        receipt['state']='REVIEW_REQUIRED' if receipt['code']=='REVIEW_REQUIRED' else 'HELD'
    except (Exception,KeyboardInterrupt) as e:
        code=str(e);receipt['state']='HELD';receipt['code']=code if isinstance(e,(ValueError,RuntimeError)) and re.fullmatch('[A-Z_]{1,64}',code) else ('OWNER_INTERRUPTED' if isinstance(e,KeyboardInterrupt) else 'HELD')
    if journal is not None:g.save_receipt(journal,receipt)
    print('LAP_D173_JOINT_RECEIPT '+json.dumps(receipt,sort_keys=True,allow_nan=False),flush=True)
    return 0 if receipt['state']=='REVIEW_REQUIRED' else 2


class Regression(unittest.TestCase):
    def fixture(self):
        blob=text_blob(b'x\n');h='a'*40;s='b'*40
        m=dict(id=TASK,authority='D-173',status='READY',source_commit=s,curl_sha256=CURL_SHA,pins={'proofs/m0/'+n:blob for n in NAMES})
        def git_read(*args):
            return {('rev-parse','HEAD'):h,('rev-parse','refs/remotes/origin/main'):h,('branch','--show-current'):'main',('status','--porcelain','--untracked-files=all'):'',('remote','get-url','origin'):ORIGINS[0],('rev-parse','HEAD^'):s}.get(args,blob)
        return m,h,git_read
    def test_manifest(self):
        m,h,g=self.fixture();check_manifest(m,h,g,lambda p:b'x\r\n')
    def test_manifest_hold(self):
        m,h,g=self.fixture();m['status']='CONSUMED'
        with self.assertRaisesRegex(ValueError,'ACTIVATION'):check_manifest(m,h,g,lambda p:b'x\n')
    def test_source_hold(self):
        m,h,g=self.fixture()
        with self.assertRaisesRegex(ValueError,'WORKTREE_PIN'):check_manifest(m,h,g,lambda p:b'y\n')
    def test_prior(self):
        r=dict(id='D172-P014-JOINT-01',head='ecc535b6f6f03433e5995a7a613240a4fea1a923',state='HELD',npm_advisory_reserved=1,npm_archive_reserved=1,physical_acceptance=False);prior_receipt(json.dumps(r));r['state']='ISSUED'
        with self.assertRaisesRegex(ValueError,'PRIOR_RECEIPT'):prior_receipt(json.dumps(r))
    def test_reserve_once(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);save=Mock();reserve(p,{},save)
            with self.assertRaises(FileExistsError):reserve(p,{},save)
            save.assert_called_once()
    def scenario(self,mode):
        import joint_acquire as a
        raw=b'abc';digest=hashlib.sha256(raw).hexdigest();targets={str(i):['v','w'] if i<2 else ['v'] for i in range(25)}
        pins={'archive':{'url':a.ARCHIVE,'bytes':3,'sha256':digest},'targets':targets}
        with tempfile.TemporaryDirectory() as d,patch.object(a,'SIZE',3),patch.object(a,'SHA',digest):
            root=Path(d);cache=root/'cache';cache.mkdir();p=cache/'archive';work=root/'work';work.mkdir();r={'npm':[],'npm_archive_reserved':0,'npm_advisory_reserved':0}
            if mode=='hit':p.write_bytes(raw)
            if mode=='corrupt':p.write_bytes(b'bad')
            f=Mock(side_effect=[b'{"bad":1}' if mode=='advisory' else b'{}',raw]);v=Mock(return_value={'asset':'digest'})
            if mode=='badarchive':v.side_effect=ValueError('ARCHIVE_INVENTORY')
            with patch.object(a,'transfer',f):
                run=lambda:prepare_assets('curl',pins,p,work,r,lambda:None,v,None,identity=Mock())
                if mode in ('corrupt','advisory','badarchive'):
                    with self.assertRaises(ValueError):run()
                else:run()
            self.assertEqual(f.call_count,{'hit':1,'miss':2,'corrupt':0,'advisory':1,'badarchive':2}[mode])
            self.assertEqual(r['npm_archive_reserved'],int(mode in ('miss','badarchive')))
            if mode in ('hit','miss'):self.assertEqual(p.read_bytes(),raw);self.assertEqual(r['asset_hashes'],{'asset':'digest'});v.assert_called_once()
            if mode in ('advisory','badarchive'):self.assertFalse(p.exists())
    def test_hit(self):self.scenario('hit')
    def test_miss(self):self.scenario('miss')
    def test_corrupt(self):self.scenario('corrupt')
    def test_advisory_hold(self):self.scenario('advisory')
    def test_badarchive(self):self.scenario('badarchive')
    def test_curl_pin(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'curl.exe';p.write_bytes(b'x');f=Mock()
            with self.assertRaisesRegex(ValueError,'CURL_IDENTITY'):curl_identity(p,f)
            f.assert_not_called()


if __name__=='__main__':
    if len(sys.argv)==1:unittest.main(verbosity=2)
    elif len(sys.argv)==3 and sys.argv[1]=='--run':sys.exit(owner(sys.argv[2]))
    else:sys.exit(2)
