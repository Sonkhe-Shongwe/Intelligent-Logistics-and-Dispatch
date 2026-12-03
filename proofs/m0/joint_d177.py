"""D-177 representative-environment cache-only proof; unchanged D-176 workload."""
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
TASK='D177-P014-JOINT-06'
MANIFEST='proofs/m0/joint_activation_d177.json'
CURL_SHA='a6092ef37a7f41cc7cf1a8ff1192aa294e82c73fda0fd2143d813c46b81e55a2'
CURL_VERSION='curl 8.22.0 (Windows) libcurl/8.22.0 Schannel zlib/1.3.2 WinIDN WinLDAP'
NAMES=('joint_d177.py','joint_activation_d176.json','joint_d176.py','joint_controller_d176.py','joint_sync_d176.py','joint_timing_d176.py','joint_activation_d175.json','joint_d175.py','joint_controller_d175.py','joint_browser_d175.py','joint_activation_d174.json','joint_d174.py','joint_controller_d174.py','joint_activation_d173.json','joint_d173.py','joint_acquire.py','joint_launch.py','joint_guard.py','joint_controller.py','joint_run.py','joint_components.py','joint_policy.py','joint_activation.json','hei_stage_c_adapter.py','hei_stage_c_plan.py','hei_stage_a.py','hei_stage_a_transport.py','map-s2/run_s2.py','map-s2/tar_guard.py','map-s2/pins.json','managed-d145/Baseline.cs','managed-d145/Baseline.csproj','managed-d145/Program.cs','managed-d145/S25.json','managed-d145/T1.json','managed-d145/fixture-manifest.json','managed-d145/independent_validator.py')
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
    need((m.get('id'),m.get('authority'),m.get('status'),m.get('source_commit'),m.get('curl_sha256'))==(TASK,'D-177','READY',git_read('rev-parse','HEAD^'),CURL_SHA),'ACTIVATION')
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


def prior_d173(raw):
    r=json.loads(raw)
    need(r.get('id')=='D173-P014-JOINT-02' and r.get('head')=='2f54ea1fa792fc87e6bb7f12f3b4ed57a6c9425f' and r.get('state')=='HELD' and r.get('npm_advisory_reserved')==1 and r.get('npm_archive_reserved')==1 and r.get('physical_acceptance') is False and r.get('cache')=='VERIFIED_PUBLISHED' and r.get('cache_sha256')=='6e38bea528895e64b5c9fd14971233bb863566a627b97073c0e18c567c277451','PRIOR_D173_RECEIPT')


def prior_d174(raw):
    r=json.loads(raw)
    need(r.get('id')=='D174-P014-JOINT-03' and r.get('head')=='79b3f7947c69a4c9941e7dc6f2ed7556dfbc8498' and r.get('state')=='HELD' and r.get('npm_advisory_reserved')==1 and r.get('npm_archive_reserved')==0 and r.get('physical_acceptance') is False and r.get('cache')=='VERIFIED_HIT' and r.get('cache_sha256')=='6e38bea528895e64b5c9fd14971233bb863566a627b97073c0e18c567c277451','PRIOR_D174_RECEIPT')


def prior_d175(raw):
    r=json.loads(raw);w=r.get('workload',{})
    need(r.get('id')=='D175-P014-JOINT-04' and r.get('head')=='4074581c082a444b4cf17e75d53595a08e7f0b87' and r.get('state')=='HELD' and r.get('reason')=='WINDOW_COVERAGE' and r.get('npm_advisory_reserved')==1 and r.get('npm_archive_reserved')==0 and r.get('physical_acceptance') is False and r.get('cache')=='VERIFIED_HIT' and r.get('cache_sha256')=='6e38bea528895e64b5c9fd14971233bb863566a627b97073c0e18c567c277451' and w.get('browser_end_events')==100 and w.get('three_way_overlap') is False,'PRIOR_D175_RECEIPT')


def prior_d176(raw):
    r=json.loads(raw);w=r.get('workload',{})
    need(r.get('id')=='D176-P014-JOINT-05' and r.get('head')=='21a217eff1e4ac169f1b7f21771747ee17dabd88' and r.get('state')=='HELD' and r.get('code')=='HEADROOM_HELD' and r.get('npm_advisory_reserved')==1 and r.get('npm_archive_reserved')==0 and r.get('physical_acceptance') is False and r.get('cache')=='VERIFIED_HIT' and r.get('cache_sha256')=='6e38bea528895e64b5c9fd14971233bb863566a627b97073c0e18c567c277451' and w.get('browser_end_events')==100 and w.get('three_way_overlap') is True and w.get('headroom_target_met') is False and w.get('owned_cleanup') is True,'PRIOR_D176_RECEIPT')


def confirm_environment(read=input):
    raw=read('Confirm NORMAL working environment (no tuning, keep ordinary browser/security/services). Enter NORMAL followed by NONE or comma-separated categories closed normally since D-176: SPOTIFY,STEAM,COPILOT,TASKMGR,OTHER. Example: NORMAL SPOTIFY,STEAM. OTHER means another ordinary app; do not enter private names. Anything else cancels: ')
    need(isinstance(raw,str) and len(raw)<=128 and raw.startswith('NORMAL '),'ENVIRONMENT_UNCONFIRMED')
    items=raw[7:].split(',')
    need(bool(items) and len(items)==len(set(items)) and set(items)<= {'NONE','SPOTIFY','STEAM','COPILOT','TASKMGR','OTHER'} and ('NONE' not in items or len(items)==1),'ENVIRONMENT_UNCONFIRMED')
    return {'representative_owner_confirmed':True,'normally_closed_categories':items}


def existing_cache(runtime,a):
    path=runtime/'dependencies'/'maplibre-6.20.0'/(a.SHA+'.tgz')
    need(path.exists(),'CACHE_MISSING')
    for parent in (runtime,path.parent.parent,path.parent):a.directory(parent)
    need(all(p==path for p in path.parent.iterdir()),'CACHE_UNEXPECTED')
    need(a.regular(path).st_size==a.SIZE,'CACHE_LENGTH')
    need(hashlib.sha256(path.read_bytes()).hexdigest()==a.SHA,'CACHE_HASH')
    return path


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
    need(json.loads((HERE/'joint_activation_d173.json').read_bytes())['status']=='CONSUMED','PRIOR_D173_ACTIVATION')
    p173=journal/'D173-P014-JOINT-02';g.regular_directory(p173)
    prior_d173(source_file(p173/'receipt.json',1048576))
    need(json.loads((HERE/'joint_activation_d174.json').read_bytes())['status']=='CONSUMED','PRIOR_D174_ACTIVATION')
    p174=journal/'D174-P014-JOINT-03';g.regular_directory(p174)
    prior_d174(source_file(p174/'receipt.json',1048576))
    need(json.loads((HERE/'joint_activation_d175.json').read_bytes())['status']=='CONSUMED','PRIOR_D175_ACTIVATION')
    p175=journal/'D175-P014-JOINT-04';g.regular_directory(p175)
    prior_d175(source_file(p175/'receipt.json',1048576))
    need(json.loads((HERE/'joint_activation_d176.json').read_bytes())['status']=='CONSUMED','PRIOR_D176_ACTIVATION')
    p176=journal/'D176-P014-JOINT-05';g.regular_directory(p176)
    prior_d176(source_file(p176/'receipt.json',1048576))
    need(not (journal/TASK).exists() and not (journal/TASK).is_symlink(),'ALREADY_CONSUMED')
    cache=existing_cache(runtime,a);relative=cache.relative_to(ROOT).as_posix()
    need(git('check-ignore',relative)==relative,'CACHE_NOT_IGNORED')
    import winreg
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'SOFTWARE\Microsoft\Windows NT\CurrentVersion') as k:
        build=str(winreg.QueryValueEx(k,'CurrentBuild')[0]);ubr=winreg.QueryValueEx(k,'UBR')[0]
    need((build,ubr)==('26300',9974),'WINDOWS_BUILD_CHANGED')
    curl=Path(os.environ['SystemRoot'])/'System32'/'curl.exe';curl_identity(curl)
    return m,curl,cache


def offline_gate(report=lambda name:None):
    env={k:v for k,v in os.environ.items() if not k.upper().startswith('PYTHON')}
    for name in ('joint_guard.py','joint_policy.py','joint_components.py','joint_run.py','joint_controller.py','joint_launch.py','joint_acquire.py','joint_d173.py','joint_controller_d174.py','joint_d174.py','joint_browser_d175.py','joint_controller_d175.py','joint_d175.py','joint_timing_d176.py','joint_sync_d176.py','joint_controller_d176.py','joint_d176.py','joint_d177.py'):
        print('Offline gate: '+name,flush=True)
        try:p=subprocess.run([sys.executable,'-B','-E','-s',str(HERE/name)],cwd=HERE,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=30)
        except subprocess.TimeoutExpired:
            report(name);raise ValueError('OFFLINE_GATE_TIMEOUT') from None
        if p.returncode!=0 or len(p.stdout)>=65536:
            report(name);raise ValueError('OFFLINE_GATE')


def reserve(root,initial,save):
    path=root/TASK;path.mkdir(exist_ok=False);save(path,initial);return path


def prepare_assets(curl,pins,cache,root,receipt,persist,unpack,tar,*,identity=curl_identity):
    import joint_acquire as a
    spec=pins['archive'];targets=pins['targets']
    need(len(targets)==25 and sum(map(len,targets.values()))==27 and spec['url']==a.ARCHIVE and spec['bytes']==a.SIZE and spec['sha256']==a.SHA,'ACQUISITION_PIN')
    a.directory(cache.parent);need(all(p==cache for p in cache.parent.iterdir()),'CACHE_UNEXPECTED')
    assets=root/'assets';assets.mkdir();hashes={}
    def verify(raw):hashes.update(unpack(raw,spec,tar,assets))
    need(cache.exists(),'CACHE_MISSING')
    need(receipt.get('npm_advisory_reserved')==0 and receipt.get('npm_archive_reserved')==0 and receipt.get('npm')==[],'REQUEST_RESERVED')
    a.cache_read(cache,verify,size=a.SIZE,digest=a.SHA);receipt['cache']='VERIFIED_HIT';receipt['asset_hashes']=hashes;receipt['cache_sha256']=a.SHA;persist()
    body=root/'advisory-body.json';body.write_bytes(json.dumps(targets,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode())
    advisory=root/'advisory';advisory.mkdir();identity(curl)
    receipt['npm_advisory_reserved']=1;persist()
    raw=a.transfer(curl,a.ADVISORY,advisory,receipt['npm'],persist,body)
    # No archive GET or cache-write fallback exists in D-174.
    try:advice=json.loads(raw)
    except (ValueError,UnicodeError):raise ValueError('ADVISORY_JSON') from None
    need(advice=={},'ADVISORY_HOLD');receipt['advisory']='EMPTY_OBJECT';persist()
    return assets


def owner(head):
    journal=None;receipt={'id':TASK,'head':head,'authority':'D-177','state':'HELD','code':'PREFLIGHT_HELD','npm_advisory_reserved':0,'npm_archive_reserved':0,'npm':[],'geographic_provider_requests':0,'physical_acceptance':False}
    try:
        m,curl,cache=preflight(head);offline_gate(lambda name:receipt.update(offline_failed_module=name))
        import joint_guard as g
        import joint_launch as old
        import joint_acquire as a
        import joint_controller_d176 as controller
        print('Read-only counter qualification before consent (8 samples; no npm or joint workload).',flush=True)
        receipt['sampler_qualification']=controller.qualify()
        receipt['owner_environment']=confirm_environment()
        print('CACHE-ONLY proof: no archive download. One current npm advisory. After START leave PowerShell running. Wait for ACTION REQUIRED and open its localhost URL immediately in your existing ordinary non-elevated browser. Stay on the proof webpage until it says FINISHED or HELD. Do not switch tabs/windows or press Ctrl+C. No further terminal input until completion.',flush=True)
        need(input('Type START to consent to this one bounded operation: ')=='START','CANCELLED')
        receipt.update(state='ISSUED',code='UNKNOWN',source_commit=m['source_commit'],offline_gate='PASS',owner_confirmed_ordinary_browser=True,curl_sha256=CURL_SHA)
        journal=reserve(ROOT/'.runtime'/'joint',receipt,g.save_receipt)
        def persist():g.save_receipt(journal,receipt)
        with tempfile.TemporaryDirectory(prefix='lap-d177-') as tmp:
            folder=Path(tmp);old.toolchain(folder);receipt['toolchain']='EXACT_VERSION_PREFLIGHT';persist()
            need(existing_cache(ROOT/'.runtime',a)==cache,'CACHE_CHANGED')
            sys.path.insert(0,str(HERE/'map-s2'))
            import tar_guard as tar
            pins=json.loads((HERE/'map-s2'/'pins.json').read_bytes())
            print('Revalidating retained archive and current advisory. No archive GET.',flush=True)
            assets=prepare_assets(curl,pins,cache,folder,receipt,persist,old.unpack_exact,tar)
            def checkpoint(record):receipt['workload']=record;persist()
            controller.ENABLED=True
            try:receipt['workload']=controller.run_candidate(assets,checkpoint)
            finally:controller.ENABLED=False
            receipt['code']=receipt['workload']['code']
            if 'reason' in receipt['workload']:receipt['reason']=receipt['workload']['reason']
        receipt['state']='REVIEW_REQUIRED' if receipt['code']=='REVIEW_REQUIRED' else 'HELD'
    except (Exception,KeyboardInterrupt) as e:
        code=str(e);receipt['state']='HELD';receipt['code']=code if isinstance(e,(ValueError,RuntimeError)) and re.fullmatch('[A-Z_]{1,64}',code) else ('OWNER_INTERRUPTED' if isinstance(e,KeyboardInterrupt) else 'HELD')
    if journal is not None:g.save_receipt(journal,receipt)
    print('LAP_D177_JOINT_RECEIPT '+json.dumps(receipt,sort_keys=True,allow_nan=False),flush=True)
    return 0 if receipt['state']=='REVIEW_REQUIRED' else 2


class Regression(unittest.TestCase):
    def fixture(self):
        blob=text_blob(b'x\n');h='a'*40;s='b'*40
        m=dict(id=TASK,authority='D-177',status='READY',source_commit=s,curl_sha256=CURL_SHA,pins={'proofs/m0/'+n:blob for n in NAMES})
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
            if mode in ('hit','advisory','badarchive','reserved','invalidjson'):p.write_bytes(raw)
            if mode=='corrupt':p.write_bytes(b'bad')
            if mode=='reserved':r['npm_advisory_reserved']=1
            f=Mock(return_value=b'{"bad":1}' if mode=='advisory' else (b'not json' if mode=='invalidjson' else b'{}'));v=Mock(return_value={'asset':'digest'})
            if mode=='badarchive':v.side_effect=ValueError('ARCHIVE_INVENTORY')
            with patch.object(a,'transfer',f):
                run=lambda:prepare_assets('curl',pins,p,work,r,lambda:None,v,None,identity=Mock())
                if mode!='hit':
                    with self.assertRaises(ValueError):run()
                else:run()
            self.assertEqual(f.call_count,{'hit':1,'miss':0,'corrupt':0,'advisory':1,'badarchive':0,'reserved':0,'invalidjson':1}[mode])
            self.assertEqual(r['npm_archive_reserved'],0)
            for call in f.call_args_list:self.assertEqual(call.args[1],a.ADVISORY)
            if mode=='hit':self.assertEqual(p.read_bytes(),raw);self.assertEqual(r['asset_hashes'],{'asset':'digest'});v.assert_called_once()
            if mode=='miss':self.assertFalse(p.exists())
            if mode in ('advisory','badarchive','reserved','invalidjson'):self.assertEqual(p.read_bytes(),raw)
    def test_hit(self):self.scenario('hit')
    def test_miss(self):self.scenario('miss')
    def test_corrupt(self):self.scenario('corrupt')
    def test_advisory_hold(self):self.scenario('advisory')
    def test_badarchive(self):self.scenario('badarchive')
    def test_reserved(self):self.scenario('reserved')
    def test_invalidjson(self):self.scenario('invalidjson')
    def test_prior_d173(self):
        r=dict(id='D173-P014-JOINT-02',head='2f54ea1fa792fc87e6bb7f12f3b4ed57a6c9425f',state='HELD',npm_advisory_reserved=1,npm_archive_reserved=1,physical_acceptance=False,cache='VERIFIED_PUBLISHED',cache_sha256='6e38bea528895e64b5c9fd14971233bb863566a627b97073c0e18c567c277451');prior_d173(json.dumps(r));r['cache']='MISSING'
        with self.assertRaisesRegex(ValueError,'PRIOR_D173_RECEIPT'):prior_d173(json.dumps(r))
    def test_prior_d174(self):
        r=dict(id='D174-P014-JOINT-03',head='79b3f7947c69a4c9941e7dc6f2ed7556dfbc8498',state='HELD',npm_advisory_reserved=1,npm_archive_reserved=0,physical_acceptance=False,cache='VERIFIED_HIT',cache_sha256='6e38bea528895e64b5c9fd14971233bb863566a627b97073c0e18c567c277451');prior_d174(json.dumps(r));r['npm_archive_reserved']=1
        with self.assertRaisesRegex(ValueError,'PRIOR_D174_RECEIPT'):prior_d174(json.dumps(r))
    def test_prior_d175(self):
        r=dict(id='D175-P014-JOINT-04',head='4074581c082a444b4cf17e75d53595a08e7f0b87',state='HELD',reason='WINDOW_COVERAGE',npm_advisory_reserved=1,npm_archive_reserved=0,physical_acceptance=False,cache='VERIFIED_HIT',cache_sha256='6e38bea528895e64b5c9fd14971233bb863566a627b97073c0e18c567c277451',workload={'browser_end_events':100,'three_way_overlap':False});prior_d175(json.dumps(r));r['workload']['three_way_overlap']=True
        with self.assertRaisesRegex(ValueError,'PRIOR_D175_RECEIPT'):prior_d175(json.dumps(r))
    def test_prior_d176(self):
        r=dict(id='D176-P014-JOINT-05',head='21a217eff1e4ac169f1b7f21771747ee17dabd88',state='HELD',code='HEADROOM_HELD',npm_advisory_reserved=1,npm_archive_reserved=0,physical_acceptance=False,cache='VERIFIED_HIT',cache_sha256='6e38bea528895e64b5c9fd14971233bb863566a627b97073c0e18c567c277451',workload={'browser_end_events':100,'three_way_overlap':True,'headroom_target_met':False,'owned_cleanup':True});prior_d176(json.dumps(r))
        for key,value in [('headroom_target_met',True),('three_way_overlap',False),('owned_cleanup',False)]:
            changed=json.loads(json.dumps(r));changed['workload'][key]=value
            with self.assertRaisesRegex(ValueError,'PRIOR_D176_RECEIPT'):prior_d176(json.dumps(changed))
        for key,value in [('head','wrong'),('state','ISSUED'),('npm_archive_reserved',1)]:
            changed=dict(r);changed[key]=value
            with self.assertRaisesRegex(ValueError,'PRIOR_D176_RECEIPT'):prior_d176(json.dumps(changed))
    def test_environment(self):
        for raw,items in [('NORMAL NONE',['NONE']),('NORMAL SPOTIFY,STEAM',['SPOTIFY','STEAM']),('NORMAL OTHER',['OTHER'])]:
            self.assertEqual(confirm_environment(Mock(return_value=raw)),{'representative_owner_confirmed':True,'normally_closed_categories':items})
    def test_environment_rejects(self):
        for raw in ('START','NORMAL','NORMAL NONE,STEAM','NORMAL STEAM,STEAM','NORMAL PRIVATE','NORMAL ','NORMAL '+('X'*130)):
            with self.assertRaisesRegex(ValueError,'ENVIRONMENT_UNCONFIRMED'):confirm_environment(Mock(return_value=raw))
    def test_offline_gate_reports_module(self):
        report=Mock();ok=subprocess.CompletedProcess([],0,b'ok');bad=subprocess.CompletedProcess([],1,b'private output')
        with patch.object(subprocess,'run',side_effect=[ok,bad]) as run,patch('builtins.print'):
            with self.assertRaisesRegex(ValueError,'^OFFLINE_GATE$'):offline_gate(report)
        report.assert_called_once_with('joint_policy.py');self.assertEqual(run.call_count,2)
    def test_offline_gate_timeout(self):
        report=Mock()
        with patch.object(subprocess,'run',side_effect=subprocess.TimeoutExpired('private',30)) as run,patch('builtins.print'):
            with self.assertRaisesRegex(ValueError,'^OFFLINE_GATE_TIMEOUT$'):offline_gate(report)
        report.assert_called_once_with('joint_guard.py');run.assert_called_once()
    def test_curl_pin(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'curl.exe';p.write_bytes(b'x');f=Mock()
            with self.assertRaisesRegex(ValueError,'CURL_IDENTITY'):curl_identity(p,f)
            f.assert_not_called()


if __name__=='__main__':
    if len(sys.argv)==1:unittest.main(verbosity=2)
    elif len(sys.argv)==3 and sys.argv[1]=='--run':sys.exit(owner(sys.argv[2]))
    else:sys.exit(2)
