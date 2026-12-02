"""D-175 joint controller: typed browser diagnostics, unchanged physical gates."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.request
import importlib.util
from unittest.mock import Mock
from concurrent.futures import ThreadPoolExecutor
import joint_run as local
import joint_browser_d175 as browser_ui
import joint_components as components
import joint_guard as guard

ENABLED = False
COUNTERS = r'''
param([int]$Count,[int]$AppPid,[string]$WorkerPidFile)
$ErrorActionPreference='Stop'
$paths=@('\Memory\Available Bytes','\Memory\Committed Bytes','\Memory\Page Reads/sec','\Processor(_Total)\% Processor Time','\PhysicalDisk(_Total)\Disk Bytes/sec','\PhysicalDisk(_Total)\Avg. Disk sec/Read','\GPU Engine(*)\Utilization Percentage')
Get-Counter -Counter $paths -SampleInterval 1 -MaxSamples $Count | ForEach-Object {
 $s=$_.CounterSamples
 function Value($suffix){$m=@($s|Where-Object {$_.Path.EndsWith($suffix,[StringComparison]::OrdinalIgnoreCase)});if($m.Count -ne 1 -or $m[0].Status -ne 0){throw 'COUNTER_HELD'};[double]$m[0].CookedValue}
 $gpu=@($s|Where-Object {$_.Path -match '\\gpu engine\('});if(!$gpu.Count -or @($gpu|Where-Object {$_.Status -ne 0}).Count){throw 'GPU_HELD'}
 $app=0;if($AppPid -gt 0){$app=(Get-Process -Id $AppPid -ErrorAction Stop).PrivateMemorySize64}
 $worker=0;$id=Get-Content -LiteralPath $WorkerPidFile -Raw -ErrorAction SilentlyContinue;if($id){$p=Get-Process -Id ([int]$id) -ErrorAction SilentlyContinue;if($p){$worker=$p.PrivateMemorySize64}}
 $b=@(Get-Process -Name chrome,msedge,firefox -ErrorAction SilentlyContinue);$browser=($b|Measure-Object -Property PrivateMemorySize64 -Sum).Sum
 [ordered]@{unix_ms=[DateTimeOffset]::new($_.Timestamp).ToUnixTimeMilliseconds();available_bytes=(Value '\memory\available bytes');commit_bytes=(Value '\memory\committed bytes');page_reads=(Value '\memory\page reads/sec');cpu_pct=(Value '\processor(_total)\% processor time');disk_bytes=(Value '\physicaldisk(_total)\disk bytes/sec');disk_read_seconds=(Value '\physicaldisk(_total)\avg. disk sec/read');gpu_max_instance_pct=($gpu|Measure-Object -Property CookedValue -Maximum).Maximum;app_private_bytes=$app;browser_private_bytes=[double]$browser;solver_private_bytes=$worker}|ConvertTo-Json -Compress
}
'''


def read_metrics(raw, minimum_seconds):
    import math
    rows=[json.loads(x) for x in raw.splitlines() if x.strip()]
    fields=('unix_ms','available_bytes','commit_bytes','page_reads','cpu_pct','disk_bytes','disk_read_seconds','gpu_max_instance_pct','app_private_bytes','browser_private_bytes','solver_private_bytes')
    if len(rows)<minimum_seconds or any(not guard.valid_row(r) for r in rows): raise ValueError('METRICS_MISSING')
    times=[r['unix_ms'] for r in rows]
    if times[-1]-times[0] < (minimum_seconds-1)*1000-250 or any(not 500<=b-a<=1750 for a,b in zip(times,times[1:])): raise ValueError('METRICS_CADENCE')
    if any(r['cpu_pct']>100 or r['gpu_max_instance_pct']>100 for r in rows): raise ValueError('METRICS_RANGE')
    return rows


def resource_summary(rows):
    return {'samples':len(rows),'span_ms':rows[-1]['unix_ms']-rows[0]['unix_ms'],'available_min_bytes':min(r['available_bytes'] for r in rows),'commit_peak_bytes':max(r['commit_bytes'] for r in rows),'cpu_peak_pct':max(r['cpu_pct'] for r in rows),'gpu_max_instance_pct':max(r['gpu_max_instance_pct'] for r in rows),'disk_peak_bytes_sec':max(r['disk_bytes'] for r in rows),'page_reads_peak_sec':max(r['page_reads'] for r in rows),'disk_read_peak_seconds':max(r['disk_read_seconds'] for r in rows),'app_private_peak_bytes':max(r['app_private_bytes'] for r in rows),'browser_group_private_peak_bytes':max(r['browser_private_bytes'] for r in rows),'sampled_solver_private_peak_bytes':max(r['solver_private_bytes'] for r in rows)}


def sample(root,n,app_pid=0):
    path=root/'sample.ps1';path.write_text(COUNTERS,encoding='utf-8')
    out=root/'metrics.jsonl';err=root/'metrics.err'
    with out.open('wb') as stdout,err.open('wb') as stderr:
        p=subprocess.Popen(['powershell.exe','-NoProfile','-NonInteractive','-File',str(path),str(n),str(app_pid),str(root/'worker.pid')],stdout=stdout,stderr=stderr)
    return p,out,err


def finish_sample(monitor,n):
    p,out,err=monitor;p.wait(timeout=n+20)
    if p.returncode or err.stat().st_size or out.stat().st_size>262144:raise ValueError('COUNTER_HELD')
    return read_metrics(out.read_text(encoding='utf-8-sig'),n)


def stop(p):
    if p is not None and p.poll() is None:
        p.terminate()
        try:p.wait(timeout=5)
        except subprocess.TimeoutExpired:p.kill();p.wait(timeout=5)


def wait_for(fn,seconds,code='WAIT_HELD'):
    deadline=time.monotonic()+seconds
    while time.monotonic()<deadline:
        value=fn()
        if value:return value
        time.sleep(.02)
    raise ValueError(code)


def failure_reason(error):
    if isinstance(error,KeyboardInterrupt):return 'OWNER_INTERRUPTED'
    if isinstance(error,subprocess.TimeoutExpired):return 'PROCESS_TIMEOUT'
    if isinstance(error,(ValueError,RuntimeError)) and re.fullmatch('[A-Z_]{1,64}',str(error)):return str(error)
    return 'RUNTIME_HELD'


def handoff(url):
    if not re.fullmatch(r'http://127\.0\.0\.1:[0-9]{1,5}',url):raise ValueError('LOOPBACK_URL')
    print('\n'+'='*64+'\nACTION REQUIRED: OPEN THE URL BELOW NOW (75 seconds to load).\n'+url+'\nUse your existing ordinary browser. Keep this PowerShell running.\nDo not press Ctrl+C. Keep the proof tab visible until the webpage says FINISHED or HELD.\nThe benchmark starts automatically. No additional terminal input.\n'+'='*64,flush=True)


def communicate_checked(worker,event_path,seconds):
    deadline=time.monotonic()+seconds
    while True:
        browser_ui.checked_events(event_path)
        remaining=deadline-time.monotonic()
        if remaining<=0:raise ValueError('SOLVER_PROCESS_TIMEOUT')
        try:
            result=worker.communicate(timeout=min(.1,remaining))
        except subprocess.TimeoutExpired:continue
        browser_ui.checked_events(event_path)
        return result


def run_candidate(asset_dir,persist=lambda r:None):
    if not ENABLED or sys.platform!='win32':return {'code':'DISABLED','provider_requests':0}
    # Called only by the reviewed one-use launcher after exact activation and asset gates.
    receipt={'code':'HELD','provider_requests':0,'physical_acceptance':False,'paging_disposition':'REVIEW_REQUIRED','owned_cleanup':False,'stage':'STAGING'}
    server=worker=monitor=None
    phase=None;event_path=None;root=None
    try:
        with tempfile.TemporaryDirectory(prefix='lap-joint-') as tmp:
            root=Path(tmp);host,solver=browser_ui.stage(root,asset_dir)
            dotnet=Path(r'C:\Program Files\dotnet\dotnet.exe')
            env={k:v for k,v in os.environ.items() if not k.upper().startswith(('NUGET_','MSBUILD','DOTNET_','ASPNETCORE_'))}
            env.update(DOTNET_CLI_HOME=str(root/'home'),DOTNET_CLI_TELEMETRY_OPTOUT='1',DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true',DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1',MSBUILDDISABLENODEREUSE='1',NUGET_PACKAGES=str(root/'packages'),NUGET_HTTP_CACHE_PATH=str(root/'http-cache'))
            try:
                receipt['stage']='BUILD';persist(receipt);print('[1/4] Building host and solver. Keep PowerShell running.',flush=True)
                t=time.monotonic();receipt['builds']=[]
                def report_build(name,record):receipt['builds'].append(dict(record,project=name));persist(receipt)
                local.build(host,'Joint.csproj',dotnet,env,report=lambda r:report_build('host',r))
                local.build(solver,'Baseline.csproj',dotnet,env,report=lambda r:report_build('solver',r))
                receipt['build_ms']=(time.monotonic()-t)*1000;persist(receipt)
                receipt['stage']='BASELINE';persist(receipt);print('[2/4] Measuring baseline (32 samples). Wait for the browser URL.',flush=True)
                phase='baseline';monitor=sample(root,32);rows=finish_sample(monitor,32);receipt['baseline_samples']=rows;monitor=None
                receipt['baseline']=resource_summary(rows)
                if receipt['baseline']['span_ms']<30000:raise ValueError('BASELINE_COVERAGE')
                persist(receipt)
                receipt['stage']='HOST_START';persist(receipt)
                with (root/'host.log').open('wb') as log:
                    server=subprocess.Popen([str(dotnet),str(host/'bin/Release/net10.0/Joint.dll'),'--urls','http://127.0.0.1:0'],cwd=host,env=env,stdout=log,stderr=subprocess.STDOUT)
                    def address():
                        m=re.search(r'Now listening on: (http://127\.0\.0\.1:\d+)',(root/'host.log').read_text(errors='replace'));return m.group(1) if m else None
                    url=wait_for(address,30,'HOST_START_TIMEOUT');event_path=host/'events.jsonl'
                    receipt['stage']='BROWSER_READY';persist(receipt);handoff(url)
                    ready=wait_for(lambda:browser_ui.checked_events(event_path),75,'BROWSER_NOT_READY')
                    if len(ready)!=1 or ready[0]['data']!={'kind':'ready','webgl2':True,'parity':True}:raise ValueError('BROWSER_GATE')
                    receipt['stage']='JOINT';persist(receipt);print('[3/4] Browser ready. Joint benchmark running; keep the tab visible.',flush=True)
                    phase='joint';monitor=sample(root,63,server.pid)
                    def sampler_ready():
                        browser_ui.checked_events(event_path)
                        return monitor[1].stat().st_size>0
                    wait_for(sampler_ready,15,'JOINT_COUNTER_START_TIMEOUT')
                    start=time.time_ns()//1000000;mono=time.monotonic()
                    (host/'start.tmp').write_text(str(start),encoding='ascii');os.replace(host/'start.tmp',host/'start')
                    wait_for(lambda:any(x['data']=={'kind':'begin','index':10} for x in browser_ui.checked_events(event_path)),20,'BROWSER_BEGIN_TIMEOUT')
                    import hei_stage_c_adapter as adapter
                    def route_work():
                        start_ms=time.time_ns()/1000000;t=time.monotonic();result=components.adapter_fixture(adapter)
                        result['elapsed_ms']=(time.monotonic()-t)*1000
                        return result,start_ms,time.time_ns()/1000000
                    with ThreadPoolExecutor(max_workers=1) as pool:
                        wt=time.monotonic()
                        worker=subprocess.Popen([str(dotnet),str(solver/'bin/Release/net10.0/Baseline.dll')],cwd=solver,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
                        wstart=time.time_ns()/1000000;routing=pool.submit(route_work)
                        (root/'worker.pid').write_text(str(worker.pid));out,err=communicate_checked(worker,event_path,10);wend=time.time_ns()/1000000;worker_ms=(time.monotonic()-wt)*1000;(root/'worker.pid').unlink()
                        wait_for(lambda:(browser_ui.checked_events(event_path),routing.done())[1],10,'ADAPTER_TIMEOUT')
                        receipt['adapter'],astart,aend=routing.result()
                        receipt['worker_interval_ms']=[wstart,wend];receipt['adapter_interval_ms']=[astart,aend];receipt['worker_exit']=worker.returncode;persist(receipt)
                    if worker.returncode or err.strip() or len(out)>1048576:raise ValueError('WORKER_HELD')
                    validation_start=time.monotonic();spec=importlib.util.spec_from_file_location('joint_verifier',solver/'independent_validator.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
                    receipt['solver']=components.review_worker(out,v,v.load_fixture(solver/'S25.json'));receipt['solver']['elapsed_ms']=worker_ms+1000*(time.monotonic()-validation_start)
                    if receipt['solver']['elapsed_ms']>10000:raise ValueError('SOLVER_TIME')
                    measured=json.loads(next(x[len('LAP_D145_M03_WORKER '):] for x in out.splitlines() if x.startswith('LAP_D145_M03_WORKER ')))
                    receipt['solver']['peak_working_set_bytes']=measured['peak_working_set_bytes'];receipt['solver']['cpu_ms']=measured['cpu_ms']
                    persist(receipt)
                    wait_for(lambda:len(browser_ui.checked_events(event_path))>=202, max(.1,62-(time.monotonic()-mono)),'BROWSER_COMPLETION_TIMEOUT')
                    browser=local.browser_evidence(browser_ui.checked_events(event_path,complete=True),start,start+60000)
                    receipt['browser']=browser;receipt['feedback_p95_ms']=browser['feedback_p95_ms']
                    overlap=max(wstart,astart)<min(wend,aend) and local.concurrent(browser,max(wstart,astart),min(wend,aend))
                    receipt['three_way_overlap']=overlap;receipt['queue_upper_bound']=1;persist(receipt)
                    rows=finish_sample(monitor,63);receipt['joint_samples']=rows;monitor=None;persist(receipt)
                    local.browser_evidence(browser_ui.checked_events(event_path,complete=True),start,start+60000)
                    rows=guard.joint_window(rows,start,start+60000)
                    receipt['joint_window_ms']=[start,start+60000]
                    receipt['joint']=resource_summary(rows);receipt['headroom_target_met']=receipt['joint']['available_min_bytes']>=1024**3
                    receipt['solver_private_nonzero_samples']=sum(r['solver_private_bytes']>0 for r in rows)
                    persist(receipt)
                    if not overlap:raise ValueError('NO_CONCURRENT_FEEDBACK')
                    if abs((time.time_ns()//1000000-start)/1000-(time.monotonic()-mono))>1:raise ValueError('CLOCK_DRIFT')
                stop(server);server=None;print('[4/4] Close ONLY the joint proof tab now. Leave PowerShell running for post monitoring.',flush=True)
                receipt['stage']='POST';persist(receipt)
                phase='post';monitor=sample(root,17);rows=finish_sample(monitor,17);receipt['post_samples']=rows;monitor=None
                receipt['post']=resource_summary(rows)
                if receipt['post']['span_ms']<15000:raise ValueError('POST_COVERAGE')
                receipt['code']='REVIEW_REQUIRED' if receipt['headroom_target_met'] else 'HEADROOM_HELD'
            finally:
                cleanup=True
                for p in (worker,server,monitor[0] if monitor is not None else None):
                    try:stop(p)
                    except Exception:cleanup=False
                if monitor is not None and phase is not None:
                    receipt['partial_metrics']={'phase':phase,**guard.partial_metrics(monitor[1])}
                if event_path is not None:
                    try:
                        prefix=browser_ui.prefix(event_path);events=prefix['rows'];receipt['browser_event_prefix']=prefix
                        receipt['browser_event_count']=len(events)
                        receipt['browser_end_events']=sum(isinstance(x.get('data'),dict) and x['data'].get('kind')=='end' for x in events)
                    except Exception:receipt['browser_events_held']=True
                if receipt['code']=='REVIEW_REQUIRED':
                    try:browser_ui.checked_events(event_path,complete=True)
                    except Exception as e:receipt['code']='HELD';receipt['reason']=failure_reason(e)
                receipt['owned_processes_stopped']=cleanup;persist(receipt)
                if not cleanup:raise ValueError('CLEANUP_HELD')
    except (Exception,KeyboardInterrupt) as e:
        receipt['code']='HELD';receipt['reason']=failure_reason(e)
    if root is not None:
        receipt['temporary_directory_removed']=not root.exists()
        receipt['owned_cleanup']=receipt['temporary_directory_removed'] and receipt.get('owned_processes_stopped') is True
    if receipt['code']=='REVIEW_REQUIRED' and not receipt['owned_cleanup']:
        receipt['code']='HELD';receipt['reason']='CLEANUP_HELD'
    persist(receipt)
    return receipt


class Regression(unittest.TestCase):
    def rows(self):
        return [dict(unix_ms=i*1000,available_bytes=2*1024**3,commit_bytes=3*1024**3,page_reads=0,cpu_pct=10,disk_bytes=100,disk_read_seconds=.001,gpu_max_instance_pct=8,app_private_bytes=100,browser_private_bytes=200,solver_private_bytes=0) for i in range(61)]
    def test_metrics(self):
        rows=read_metrics('\n'.join(map(json.dumps,self.rows())),61);self.assertEqual(resource_summary(rows)['span_ms'],60000)
    def test_missing(self):
        rows=self.rows();rows[1]['gpu_max_instance_pct']=None
        with self.assertRaisesRegex(ValueError,'METRICS_MISSING'):read_metrics('\n'.join(map(json.dumps,rows)),61)
    def test_gap(self):
        rows=self.rows();rows[2]['unix_ms']=4000
        with self.assertRaisesRegex(ValueError,'METRICS_CADENCE'):read_metrics('\n'.join(map(json.dumps,rows)),61)
    def test_disabled(self):self.assertEqual(run_candidate(None),{'code':'DISABLED','provider_requests':0})
    def test_failure_reason(self):
        self.assertEqual(failure_reason(KeyboardInterrupt()),'OWNER_INTERRUPTED')
        self.assertEqual(failure_reason(subprocess.TimeoutExpired('private',10)),'PROCESS_TIMEOUT')
        self.assertEqual(failure_reason(ValueError('BROWSER_NOT_READY')),'BROWSER_NOT_READY')
        self.assertEqual(failure_reason(OSError('private path')),'RUNTIME_HELD')
    def test_wait_timeout(self):
        with self.assertRaisesRegex(ValueError,'BROWSER_NOT_READY'):wait_for(lambda:False,0,'BROWSER_NOT_READY')
    def test_handoff(self):
        from unittest.mock import patch
        with patch('builtins.print') as p:
            handoff('http://127.0.0.1:1234');self.assertIn('75 seconds',p.call_args.args[0]);self.assertIn('Do not press Ctrl+C',p.call_args.args[0]);self.assertIn('http://127.0.0.1:1234',p.call_args.args[0])
        with self.assertRaisesRegex(ValueError,'LOOPBACK_URL'):handoff('https://example.invalid')
    def test_interrupted_handoff(self):
        self.handoff_fixture(KeyboardInterrupt(),'OWNER_INTERRUPTED')
    def test_no_browser(self):
        self.handoff_fixture(ValueError('BROWSER_NOT_READY'),'BROWSER_NOT_READY')
    def handoff_fixture(self,error,reason):
        from unittest.mock import patch
        from contextlib import ExitStack
        def stage(root,assets):
            host=root/'host';solver=root/'solver';host.mkdir();solver.mkdir();return host,solver
        def build(folder,project,dotnet,env,report):report({'exit':0})
        with ExitStack() as stack:
            for target,attr,value in ((sys,'platform','win32'),(browser_ui,'stage',stage),(local,'build',build),(browser_ui,'prefix',lambda p:{'rows':[],'status':'READ'}),(subprocess,'Popen',Mock())):
                stack.enter_context(patch.object(target,attr,value,create=True))
            g=globals()
            stack.enter_context(patch.dict(g,ENABLED=True,sample=Mock(return_value=(Mock(),None,None)),finish_sample=Mock(return_value=self.rows()[:32]),wait_for=Mock(side_effect=['http://127.0.0.1:1234',error]),stop=Mock(),handoff=Mock()))
            stack.enter_context(patch('builtins.print'))
            result=run_candidate(None)
        self.assertEqual((result['code'],result['reason'],result['stage']),('HELD',reason,'BROWSER_READY'))
        self.assertTrue(result['owned_processes_stopped']);self.assertTrue(result['owned_cleanup']);self.assertTrue(result['temporary_directory_removed'])
        self.assertFalse(result['physical_acceptance']);self.assertEqual(result['browser_event_count'],0);self.assertEqual(result['baseline']['samples'],32)
    def test_browser_held(self):
        self.handoff_fixture(ValueError('BROWSER_VISIBILITY_LOST'),'BROWSER_VISIBILITY_LOST')
    def test_worker_held(self):
        from unittest.mock import patch
        worker=Mock();worker.communicate.side_effect=subprocess.TimeoutExpired('worker',.1)
        with patch.object(browser_ui,'checked_events',side_effect=[[],ValueError('BROWSER_VISIBILITY_LOST')]):
            with self.assertRaisesRegex(ValueError,'BROWSER_VISIBILITY_LOST'):communicate_checked(worker,None,10)
        worker.communicate.assert_called_once()
    def test_worker_success(self):
        from unittest.mock import patch
        worker=Mock();worker.communicate.side_effect=[subprocess.TimeoutExpired('worker',.1),('result','')]
        with patch.object(browser_ui,'checked_events',return_value=[]):self.assertEqual(communicate_checked(worker,None,10),('result',''))
        self.assertEqual(worker.communicate.call_count,2)
    def test_cleanup(self):
        p=Mock();p.poll.return_value=None;stop(p);p.terminate.assert_called_once();p.wait.assert_called_once_with(timeout=5)


if __name__=='__main__':
    if len(sys.argv)!=1:print('DISABLED');sys.exit(2)
    unittest.main(verbosity=2)
