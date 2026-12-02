"""D-172 foreground one-use launcher. Default invocation: offline tests only."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
sys.path.insert(0,str(HERE))
import joint_guard as guard

TASK='D172-P014-JOINT-01'
MANIFEST='proofs/m0/joint_activation.json'
ORIGINS=('https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch.git','https://github.com/Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch','git@github.com:Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch.git')
SOURCE_NAMES=('joint_launch.py','joint_guard.py','joint_controller.py','joint_run.py','joint_components.py','joint_policy.py','hei_stage_c_adapter.py','hei_stage_c_plan.py','hei_stage_a.py','hei_stage_a_transport.py','map-s2/run_s2.py','map-s2/tar_guard.py','map-s2/pins.json','managed-d145/Baseline.cs','managed-d145/Baseline.csproj','managed-d145/Program.cs','managed-d145/S25.json','managed-d145/T1.json','managed-d145/fixture-manifest.json','managed-d145/independent_validator.py')
ASSET_URL='https://registry.npmjs.org/maplibre-gl/-/maplibre-gl-6.20.0.tgz'
ADVISORY_URL='https://registry.npmjs.org/-/npm/v1/security/advisories/bulk'
M=1024**2


def need(ok,code):
    if not ok: raise ValueError(code)


def git(*args):
    return subprocess.check_output(['git','-C',str(ROOT),*args],stderr=subprocess.DEVNULL,timeout=15).decode('utf-8').strip()


def check_manifest(m,head,git_read=git,read_blob=None):
    need(bool(re.fullmatch('[0-9a-f]{40}',head)),'HEAD')
    need(git_read('rev-parse','HEAD')==head and git_read('rev-parse','refs/remotes/origin/main')==head and git_read('branch','--show-current')=='main' and not git_read('status','--porcelain','--untracked-files=all'),'CHECKOUT')
    need(git_read('remote','get-url','origin') in ORIGINS,'ORIGIN')
    need(m.get('id')==TASK and m.get('authority')=='D-172' and m.get('status')=='READY' and m.get('source_commit')==git_read('rev-parse','HEAD^'),'ACTIVATION')
    pins=m.get('pins',{})
    need(set(pins)=={'proofs/m0/'+p for p in SOURCE_NAMES},'PIN_SET')
    for path,digest in pins.items():
        need(bool(re.fullmatch('[0-9a-f]{40}',digest)) and git_read('rev-parse','HEAD:'+path)==digest,'TREE_PIN')
        if read_blob is None:
            p=ROOT/path
            st=p.lstat()
            need(p.is_file() and not p.is_symlink() and not getattr(st,'st_file_attributes',0)&0x400 and st.st_size<=2*M,'SOURCE_FILE')
            raw=p.read_bytes()
        else: raw=read_blob(path)
        need(guard.text_blob(raw)==digest,'WORKTREE_PIN')


def preflight(head):
    need(sys.platform=='win32','WINDOWS_REQUIRED')
    manifest=ROOT/MANIFEST
    need(not manifest.is_symlink() and manifest.stat().st_size<=65536,'MANIFEST')
    need(guard.text_blob(manifest.read_bytes())==git('rev-parse','HEAD:'+MANIFEST),'MANIFEST_PIN')
    m=json.loads(manifest.read_text(encoding='utf-8'))
    check_manifest(m,head)
    for parent in (ROOT/'.runtime',ROOT/'.runtime'/'joint'):
        if parent.exists() or parent.is_symlink(): guard.regular_directory(parent)
    need(not (ROOT/'.runtime'/'joint'/TASK).exists(),'ALREADY_CONSUMED')
    return m


def offline_gate():
    env={k:v for k,v in os.environ.items() if not k.upper().startswith('PYTHON')}
    for name in ('joint_guard.py','joint_run.py','joint_controller.py','joint_launch.py'):
        p=subprocess.run([sys.executable,'-B','-E','-s',str(HERE/name)],cwd=HERE,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=30)
        need(p.returncode==0 and len(p.stdout)<65536,'OFFLINE_GATE')


def toolchain(root):
    dotnet=Path(r'C:\Program Files\dotnet\dotnet.exe')
    need(dotnet.is_file(),'SDK_MISSING')
    env={k:v for k,v in os.environ.items() if not k.upper().startswith(('DOTNET_','NUGET_','MSBUILD','ASPNETCORE_'))}
    env.update(DOTNET_CLI_HOME=str(root/'dotnet-check'),DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1',DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true',MSBUILDDISABLENODEREUSE='1')
    def query(arg):
        p=subprocess.run([str(dotnet),arg],cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=20,check=False,text=True)
        need(p.returncode==0 and not p.stderr.strip() and len(p.stdout)<65536,'SDK_HELD')
        return p.stdout.splitlines()
    need(any(x.startswith('10.0.404 [') for x in query('--list-sdks')),'SDK_VERSION')
    runtimes=query('--list-runtimes')
    need(all(any(x.startswith(prefix+' 10.0.15 [') for x in runtimes) for prefix in ('Microsoft.NETCore.App','Microsoft.AspNetCore.App')),'RUNTIME_VERSION')


def exact_assets(folder,a):
    guard.regular_directory(folder)
    result={}
    for name,size,digest in a['assets']:
        filename=name.rsplit('/',1)[-1];p=folder/filename;st=p.lstat()
        need(p.is_file() and not p.is_symlink() and not getattr(st,'st_file_attributes',0)&0x400 and st.st_size==size,'ASSET_FILE')
        need(hashlib.sha256(p.read_bytes()).hexdigest()==digest,'ASSET_HASH')
        result[filename]=digest
    return result


def unpack_exact(raw,a,tar,folder):
    need(a['url']==ASSET_URL and len(raw)==a['bytes'] and hashlib.sha256(raw).hexdigest()==a['sha256'],'ARCHIVE_IDENTITY')
    tar.verify_hash(raw,a['sha512']);expanded=tar.inflate(raw,64*M);files,count=tar.inspect_tar(expanded,5000)
    need(count==a['entries'] and len(expanded)==a['expanded'],'ARCHIVE_SHAPE')
    inventory=[]
    for name,(x,y) in sorted(files.items()):
        data=expanded[x:y];need(not tar.native_magic(data),'NATIVE_PAYLOAD');inventory.append([name,y-x,hashlib.sha256(data).hexdigest()])
    need(inventory==a['inventory'],'ARCHIVE_INVENTORY')
    for name,size,digest in a['assets']:
        data=expanded[slice(*files[name])]
        need(len(data)==size and hashlib.sha256(data).hexdigest()==digest,'ASSET_HASH')
        with (folder/name.rsplit('/',1)[-1]).open('xb') as stream:stream.write(data)
    return exact_assets(folder,a)


def acquire(module,folder,existing,receipt,persist):
    p=module.P;a=p['archive'];targets=p['targets']
    need(len(targets)==25 and sum(map(len,targets.values()))==27 and a['url']==ASSET_URL and a['bytes']==6560075 and a['sha256']=='6e38bea528895e64b5c9fd14971233bb863566a627b97073c0e18c567c277451','ACQUISITION_PIN')
    # If a pre-existing directory is present, verify it before spending any authorised query.
    have=existing.exists() or existing.is_symlink()
    if have:exact_assets(existing,a)
    receipt['npm_advisory_reserved']=1;persist()
    try:
        data,record=module.request(ADVISORY_URL,2*M,receipt['npm'],module.canonical(targets))
        need(record['encoding']=='identity' and module.strict(data)=={},'ADVISORY_HOLD')
    finally:persist()
    if have:
        receipt['asset_hashes']=exact_assets(existing,a);receipt['asset_source']='EXISTING_VERIFIED';persist();return existing
    receipt['npm_archive_reserved']=1;persist()
    try:
        raw,record=module.request(ASSET_URL,16*M,receipt['npm'],limit=120,allow_tls_wait=True)
        need(record['encoding']=='identity','ARCHIVE_ENCODING')
        receipt['asset_hashes']=unpack_exact(raw,a,module.tar,folder);receipt['asset_source']='DISPOSABLE_VERIFIED_ARCHIVE'
    finally:persist()
    return folder


def owner(head):
    journal=None;receipt={'id':TASK,'head':head,'authority':'D-172','state':'HELD','code':'PREFLIGHT_HELD','npm_advisory_reserved':0,'npm_archive_reserved':0,'npm':[],'geographic_provider_requests':0,'physical_acceptance':False}
    try:
        m=preflight(head);offline_gate()
        print('Local fictional joint proof only. No routing key or live geography. One current npm advisory query and conditional exact archive GET; no install. Use an existing ordinary non-elevated browser, never launch it from Administrator PowerShell. Keep the proof tab visible. No automatic retry.',flush=True)
        need(input('Type START to consent to this one bounded operation: ')=='START','CANCELLED')
        runtime=ROOT/'.runtime';runtime.mkdir(exist_ok=True);guard.regular_directory(runtime)
        receipt.update(state='ISSUED',code='UNKNOWN',source_commit=m['source_commit'],offline_gate='PASS',owner_confirmed_ordinary_browser=True)
        journal=guard.begin_journal(runtime/'joint',TASK,receipt)
        def persist():guard.save_receipt(journal,receipt)
        with tempfile.TemporaryDirectory(prefix='lap-joint-assets-') as tmp:
            folder=Path(tmp);toolchain(folder);receipt['toolchain']='EXACT_VERSION_PREFLIGHT';persist()
            sys.path.insert(0,str(HERE/'map-s2'))
            import run_s2 as archive
            assetdir=folder/'assets';assetdir.mkdir()
            assets=acquire(archive,assetdir,runtime/'joint-assets',receipt,persist)
            import joint_controller as controller
            def checkpoint(record):receipt['workload']=record;persist()
            controller.ENABLED=True
            try:receipt['workload']=controller.run_candidate(assets,checkpoint)
            finally:controller.ENABLED=False
            receipt['code']=receipt['workload']['code']
        receipt['state']='REVIEW_REQUIRED' if receipt['code']=='REVIEW_REQUIRED' else 'HELD'
    except (Exception,KeyboardInterrupt) as e:
        code=str(e)
        receipt['state']='HELD';receipt['code']=code if isinstance(e,ValueError) and re.fullmatch('[A-Z_]{1,64}',code) else 'HELD'
    if journal is not None:guard.save_receipt(journal,receipt)
    print('LAP_D172_JOINT_RECEIPT '+json.dumps(receipt,sort_keys=True,allow_nan=False),flush=True)
    return 0 if receipt['state']=='REVIEW_REQUIRED' else 2


class Regression(unittest.TestCase):
    def manifest(self):
        h='a'*40;s='b'*40;blob=guard.text_blob(b'x\n');m={'id':TASK,'authority':'D-172','status':'READY','source_commit':s,'pins':{'proofs/m0/'+p:blob for p in SOURCE_NAMES}}
        def git_read(*a):
            if a==('rev-parse','HEAD') or a==('rev-parse','refs/remotes/origin/main'):return h
            if a==('rev-parse','HEAD^'):return s
            if a==('branch','--show-current'):return 'main'
            if a==('status','--porcelain','--untracked-files=all'):return ''
            if a==('remote','get-url','origin'):return ORIGINS[0]
            if a[0]=='rev-parse' and a[1].startswith('HEAD:'):return blob
            raise AssertionError(a)
        return m,h,git_read
    def test_manifest(self):
        m,h,g=self.manifest();check_manifest(m,h,g,lambda p:b'x\r\n')
    def test_pin(self):
        m,h,g=self.manifest()
        with self.assertRaisesRegex(ValueError,'WORKTREE_PIN'):check_manifest(m,h,g,lambda p:b'wrong')
    def test_disarmed(self):
        m,h,g=self.manifest();m['status']='CONSUMED'
        with self.assertRaisesRegex(ValueError,'ACTIVATION'):check_manifest(m,h,g,lambda p:b'x\n')
    def test_dirty(self):
        m,h,g=self.manifest()
        with self.assertRaisesRegex(ValueError,'CHECKOUT'):check_manifest(m,h,lambda *a:'dirty' if a[0]=='status' else g(*a),lambda p:b'x\n')
    def test_advisory_hold(self):
        mod=Mock();mod.P={'targets':{str(i):['v','w'] if i<2 else ['v'] for i in range(25)},'archive':{'url':ASSET_URL,'bytes':6560075,'sha256':'6e38bea528895e64b5c9fd14971233bb863566a627b97073c0e18c567c277451'}};mod.request.return_value=(b'{"bad":1}',{'encoding':'identity'});mod.strict.return_value={'bad':1}
        with tempfile.TemporaryDirectory() as d:
            r={'npm':[]};p=Path(d)
            with self.assertRaisesRegex(ValueError,'ADVISORY_HOLD'):acquire(mod,p,p/'missing',r,lambda:None)
            self.assertEqual(mod.request.call_count,1);self.assertNotIn('npm_archive_reserved',r)
    def test_archive_identity(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,'ARCHIVE_IDENTITY'):unpack_exact(b'bad',{'url':ASSET_URL,'bytes':5},Mock(),Path(d))
    def test_assets(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'a').write_bytes(b'x');a={'assets':[['package/a',1,hashlib.sha256(b'x').hexdigest()]]}
            self.assertEqual(exact_assets(p,a),{'a':hashlib.sha256(b'x').hexdigest()});(p/'a').write_bytes(b'y')
            with self.assertRaisesRegex(ValueError,'ASSET_HASH'):exact_assets(p,a)


if __name__=='__main__':
    if len(sys.argv)==1:unittest.main(verbosity=2)
    elif len(sys.argv)==3 and sys.argv[1]=='--run':sys.exit(owner(sys.argv[2]))
    else:sys.exit(2)
