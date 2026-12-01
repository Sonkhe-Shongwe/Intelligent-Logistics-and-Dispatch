"""D-157 S1. One official advisory POST, one exact archive, isolated synthetic browser."""
import ast,base64,hashlib,json,os,pathlib,re,shutil,socket,subprocess,sys,tempfile,time,threading,urllib.request,urllib.parse,urllib.error,ssl
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import tar_guard as tar
import network_guard as net
HERE=pathlib.Path(__file__).resolve().parent
SPEC=json.loads((HERE/'scope.json').read_bytes())
OP=SPEC['operation_id']; START=time.monotonic(); M=1024**2
R={'operation_id':OP,'run_id':os.getenv('GITHUB_RUN_ID'),'run_attempt':os.getenv('GITHUB_RUN_ATTEMPT'),'activation_sha':os.getenv('GITHUB_SHA'),'status':'HELD','requests':[],'phases':[],'browser_requests':[],'external_map_requests':None,'npm_invocations':0,'package_execution':False,'cleanup':False}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def phase(name):R['phase']=name;R['phases'].append(name)
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def unique(pairs):
    d={}
    for k,v in pairs:
        need(k not in d,'DUPLICATE_JSON');d[k]=v
    return d
def strict(b):return json.loads(b,object_pairs_hook=unique,parse_constant=lambda x:(_ for _ in ()).throw(RuntimeError('NONFINITE_JSON')))
def deadline():need(time.monotonic()-START<370,'CONTROLLER_DEADLINE')
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a):raise RuntimeError('REDIRECT_DENIED')
def transfer(url,body,cap):
    deadline(); need(len(R['requests'])<2,'REQUEST_CAP')
    allowed='https://registry.npmjs.org/-/npm/v1/security/advisories/bulk' if body is not None else SPEC['archive']['url']
    need(url==allowed and len(R['requests'])==(0 if body is not None else 1),'EXACT_REQUEST')
    rec={'url':url,'method':'POST' if body is not None else 'GET','bytes':0};R['requests'].append(rec)
    req=urllib.request.Request(url,data=body,headers={'Accept-Encoding':'identity','Content-Type':'application/json','User-Agent':'LaPioche-P011-S1/1.0'},method=rec['method'])
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect(),urllib.request.HTTPSHandler(context=ssl.create_default_context()))
    started=time.monotonic();out=bytearray()
    with opener.open(req,timeout=20) as res:
        rec['status']=res.status;rec['content_type']=res.headers.get('Content-Type','')
        need(res.status==200 and res.geturl()==url and res.headers.get('Content-Encoding','identity')=='identity','HTTP_SHAPE')
        length=res.headers.get('Content-Length')
        if length is not None:need(length.isdecimal() and int(length)<=cap,'DECLARED_LENGTH')
        while True:
            need(time.monotonic()-started<20,'REQUEST_DEADLINE')
            part=res.read(min(65536,cap+1-len(out)))
            if not part:break
            out+=part;rec['bytes']=len(out);need(len(out)<=cap,'RESPONSE_CAP')
        if length is not None:need(len(out)==int(length),'LENGTH_MISMATCH')
    rec['sha256']=sha(out);return bytes(out)
def advisory():
    d=strict(transfer('https://registry.npmjs.org/-/npm/v1/security/advisories/bulk',canon(SPEC['targets']),2*M))
    # Fail conservatively on ANY returned advisory rather than interpreting a new range.
    need(isinstance(d,dict) and not d,'ADVISORY_NONEMPTY_OR_INVALID');R['advisory']='NO_MATCHES_RETURNED';R['advisory_identities']=sum(map(len,SPEC['targets'].values()))
def archive(root):
    a=SPEC['archive'];b=transfer(a['url'],None,16*M)
    need(len(b)==a['bytes'] and sha(b)==a['sha256'],'ARCHIVE_SHA256_LENGTH');tar.verify_hash(b,a['sha512'])
    raw=tar.inflate(b,64*M);need(len(raw)==a['expanded'],'EXPANDED_LENGTH')
    files,count=tar.inspect_tar(raw,5000);need(count==a['entries'],'ENTRY_COUNT')
    inventory=[]
    for name,(x,y) in sorted(files.items()):
        deadline();data=raw[x:y]
        need(not tar.native_magic(data) and not re.search(r'(?i)\.(exe|dll|node|so(?:\.\d+)*|dylib|wasm|sys|com|msi|elf|a|lib|o|obj)$',name),'NATIVE_PAYLOAD')
        inventory.append([name,y-x,sha(data)])
    need(inventory==a['inventory'] and sha(canon(inventory))==a['inventory_sha256'],'EXACT_INVENTORY')
    result={}
    for name,size,digest in a['assets']:
        data=raw[slice(*files[name])];need(len(data)==size and sha(data)==digest,'ASSET_HASH')
        if name.endswith('.mjs'):
            txt=data.decode('utf-8','strict')
            # Direct module import/export specifiers must be local reviewed asset names.
            # Source build config confirms main and worker are separately self-contained.
            for m in re.finditer(r'''(?:\bfrom\s*|\bimport\s*(?:\(\s*)?)(["'])([^"'\r\n]+)\1''',txt):
                target=m.group(2)
                need(target in ('./maplibre-gl-shared.mjs','./maplibre-gl-worker.mjs'),'UNEXPECTED_MODULE_SPECIFIER')
        filename=name.rsplit('/',1)[-1];(root/filename).write_bytes(data);result[filename]=digest
    R.update(inventory_entries=count,expanded_bytes=len(raw),asset_hashes=result)
def resource(url,kind,ctype,size):
    p=urllib.parse.urlsplit(url)
    if p.scheme!='https' or p.netloc!='tiles.openfreemap.org' or p.username or p.password or p.query or p.fragment or size<0 or size>4*M:return False
    paths={'style':r'/styles/liberty','tile':r'/tiles/[0-9]+/[0-9]+/[0-9]+\.pbf','sprite':r'/sprites/ofm_f384/ofm(?:@2x)?\.(?:json|png)','glyph':r'/fonts/Noto%20Sans%20(?:Regular|Bold|Italic)/[0-9]+-[0-9]+\.pbf'}
    mime={'style':('application/json',),'tile':('application/vnd.mapbox-vector-tile','application/x-protobuf'),'sprite':('application/json','image/png'),'glyph':('application/x-protobuf',)}
    return kind in paths and re.fullmatch(paths[kind],p.path) is not None and ctype in mime[kind]
def selftest():
    base='https://tiles.openfreemap.org'
    cases=[(base+'/styles/liberty','style','application/json',100,True),(base+'.evil/styles/liberty','style','application/json',100,False),('https://user@tiles.openfreemap.org/styles/liberty','style','application/json',100,False),(base+'/other','style','application/json',100,False),(base+'/styles/liberty','style','text/html',100,False),(base+'/styles/liberty','style','application/javascript',100,False),(base+'/styles/liberty','style','application/json',4*M+1,False),(base+'/tiles/1/2/3.pbf','tile','application/x-protobuf',100,True),(base+'/tiles/../2/3.pbf','tile','application/x-protobuf',100,False),(base+'/sprites/ofm_f384/ofm.png','sprite','image/png',100,True),(base+'/sprites/ofm_f384/ofm.png','sprite','text/html',100,False),(base+'/fonts/Noto%20Sans%20Regular/0-255.pbf','glyph','application/x-protobuf',100,True),(base+'/fonts/unknown/0-255.pbf','glyph','application/x-protobuf',100,False),(base+'/styles/liberty?x=1','style','application/json',100,False),('https://evil.invalid/styles/liberty','style','application/json',100,False)]
    for i,(*args,expected) in enumerate(cases):need(resource(*args)==expected,'RESOURCE_NEGATIVE_'+str(i))
    for b in (b'{"a":1,"a":2}',b'{"a":NaN}',b'{'):
        try:strict(b)
        except (RuntimeError,ValueError):continue
        raise RuntimeError('MALFORMED_JSON_ACCEPTED')
    R['offline_policy_cases']=len(cases)+3
    R['network_classification_cases']=net.tests()
    # No external resources are admitted during S1, even valid example shapes.
    need(sum(map(len,SPEC['targets'].values()))==27,'TARGET_COUNT')
def main():
    need(sys.platform=='win32' and os.getenv('GITHUB_ACTIONS')=='true' and os.getenv('RUNNER_ENVIRONMENT')=='github-hosted' and os.getenv('RUNNER_OS')=='Windows' and os.getenv('RUNNER_ARCH')=='X64' and os.getenv('GITHUB_REPOSITORY')=='Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch' and os.getenv('GITHUB_EVENT_NAME')=='push' and os.getenv('GITHUB_RUN_ATTEMPT')=='1' and os.getenv('GITHUB_REF')=='refs/heads/'+SPEC['branch'] and os.getenv('LAP_PUBLIC_PILOT')=='true' and os.getenv('LAP_D157_APPROVAL')==OP,'RUNNER_GATE')
    need(shutil.disk_usage(os.environ['RUNNER_TEMP']).free>=2*1024**3,'SCRATCH_MINIMUM')
    selftest()
    # Exact previously exercised helper closure, no application build or native package.
    sys.path.insert(0,str(HERE.parent))
    import s10_d142_pilot_c3_ci as h
    from s10_d142_native_job import Native,OwnedJob,FileDiagnostics
    from browser_helpers import native_version,chrome_args,native_window
    h.deadline=deadline
    def sample(root):
        deadline();size=0
        for p in root.rglob('*'):
            try:
                need(not p.is_symlink(),'TEMP_LINK')
                if p.is_file():size+=p.stat().st_size
            except FileNotFoundError:pass
        R['peak_temp_bytes']=max(R.get('peak_temp_bytes',0),size);need(size<=192*M,'TEMP_CAP')
    h.sample=sample
    phase('desktop_preflight');h.desktop_preflight();R['desktop_preflight']=h.R['desktop_preflight']
    root=None
    try:
        with tempfile.TemporaryDirectory(prefix='lap-p011-s1-',dir=os.environ['RUNNER_TEMP']) as tmp:
            root=pathlib.Path(tmp);h.SAMPLE_ROOT=root
            work=root/'work';work.mkdir();env=h.clean_env(work);profile=work/'profile';profile.mkdir()
            env=h.native_query_env(env,profile);env.pop('PSModulePath',None)
            chrome=pathlib.Path(os.environ['ProgramFiles'])/'Google'/'Chrome'/'Application'/'chrome.exe';driver=pathlib.Path(os.environ['CHROMEWEBDRIVER'])/'chromedriver.exe'
            need(chrome.is_file() and driver.is_file(),'PREINSTALLED_TOOLS');h.no_link(chrome);h.no_link(driver)
            bv=native_version(chrome,env);dv=h.command(str(driver),['--version'],work,env,'driver_version',15).strip()
            match=re.fullmatch(r'ChromeDriver ([0-9.]+)(?: .*)?',dv);need(match and bv.split('.')[:3]==match[1].split('.')[:3],'BROWSER_VERSION')
            R.update(browser_version=bv,driver_version=match[1],browser_sha256=h.file_digest(chrome),driver_sha256=h.file_digest(driver))
            api=Native();need(not api.snapshot(),'BROWSER_BASELINE')
            contents={}
            class Handler(BaseHTTPRequestHandler):
                def log_message(self,*a):pass
                def do_GET(self):
                    if len(R['browser_requests'])>=256:
                        R['browser_request_cap_hit']=True;self.send_error(429);return
                    path=self.path;allowed=path in contents or path=='/favicon.ico'
                    R['browser_requests'].append({'path':path[:150] if allowed else '<unrecognised>','allowed':allowed})
                    if not allowed:self.send_error(404);return
                    b=contents.get(path,b'');self.send_response(200 if path in contents else 204)
                    self.send_header('Content-Type','text/javascript' if path.endswith('.mjs') else 'text/css' if path.endswith('.css') else 'text/html; charset=utf-8')
                    self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; worker-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self'; font-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
                    self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
            http=ThreadingHTTPServer(('127.0.0.1',0),Handler);thread=threading.Thread(target=http.serve_forever,daemon=True);thread.start()
            p=wd=proxy=None
            try:
                with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
                diag=FileDiagnostics(work/'driver-warning.log');p=OwnedJob(api);p.launch(driver,['--port='+str(port),'--allowed-ips=127.0.0.1','--log-level=WARNING','--log-path='+str(diag.path)],work,env)
                wd=h.Driver(port,root,time.monotonic(),diag)
                until=time.monotonic()+15
                while True:
                    need(p.poll() is None and time.monotonic()<until,'DRIVER_READY')
                    try:
                        if wd.request('GET','/status').get('ready'):break
                    except (OSError,urllib.error.URLError):pass
                    except h.Hold as e:
                        if str(e)!='DRIVER_TIMEOUT_STATUS':raise
                    time.sleep(.1)
                phase('deny_proxy_setup')
                proxy=net.DenyProxy()
                origin='http://127.0.0.1:'+str(http.server_port)
                args=[x for x in chrome_args(profile) if not x.startswith('--proxy-server=')]+['--remote-debugging-port=0','--proxy-server=http://127.0.0.1:'+str(proxy.port),'--proxy-bypass-list=<-loopback>;127.0.0.1:'+str(http.server_port),'--disable-quic','--disable-extensions','--force-webrtc-ip-handling-policy=disable_non_proxied_udp']
                caps=wd.request('POST','/session',{'capabilities':{'alwaysMatch':{'browserName':'chrome','acceptInsecureCerts':False,'goog:loggingPrefs':{'performance':'ALL'},'goog:chromeOptions':{'binary':str(chrome),'args':args,'excludeSwitches':['enable-logging'],'prefs':{'credentials_enable_service':False,'profile.password_manager_enabled':False}}}}})
                wd.sid=caps['sessionId'];need(re.fullmatch(r'[A-Za-z0-9-]+',wd.sid) is not None,'SESSION_ID')
                c=caps['capabilities'];need(c['browserVersion']==bv and c['chrome']['chromedriverVersion'].split(' ')[0]==match[1] and c['acceptInsecureCerts'] is False,'CAPABILITY_IDENTITY')
                p.browser_pids(chrome,driver);R['owned_browser']=True
                url=origin+'/index.html'
                phase('deny_proxy_preflight')
                # Reserved .invalid synthetic probe; deny-only local proxy cannot forward.
                wd.session('POST','/url',{'url':net.PROBE})
                need(any(x['synthetic_probe'] for x in proxy.snapshot()['denied']),'PROXY_PROBE_NOT_DENIED')
                pre=net.ledger(wd.session('POST','/log',{'type':'performance'}),origin,'preflight');R['preflight_network']=pre
                need(not pre['unexpected'],'PREFLIGHT_NETWORK_HOLD')
                need(any(x['classification']=='synthetic_deny_probe' and x['event']=='response' and x.get('status')==403 for x in pre['events']),'PROXY_RESPONSE_NOT_403')
                preproxy=proxy.snapshot()
                need(preproxy['forwarded']==0 and not preproxy['cap_hit'],'PREFLIGHT_PROXY_CAP')
                R['deny_proxy_preflight']=True
                phase('fresh_advisory');advisory()
                phase('exact_archive');web=root/'web';web.mkdir();archive(web)
                for name in ('index.html','proof.css','proof.mjs'):
                    b=(HERE/name).read_bytes();contents['/'+name]=b
                for name in ('maplibre-gl.mjs','maplibre-gl-worker.mjs','maplibre-gl-shared.mjs','maplibre-gl.css'):
                    contents['/'+name]=(web/name).read_bytes()
                R['fixture_hashes']={k:sha(v) for k,v in contents.items()}
                phase('actual_map_navigation');R['package_execution']=True;wd.session('POST','/url',{'url':url})
                need(wd.session('GET','/url')==url,'LOCAL_URL')
                phase('initial_map_state')
                def state():
                    result=wd.session('POST','/execute/sync',{'script':"try { return typeof window.proofState==='function' ? window.proofState() : null; } catch(e) { return {proof_state_error: ['TypeError','ReferenceError','RangeError','Error'].includes(e.name)?e.name:'Other', project_method: String(e.message).includes('toArray'), invalid_projected_point:String(e.message).includes('invalid_projected_point')}; }",'args':[]})
                    if isinstance(result,dict) and 'proof_state_error' in result:
                        R['page_state_error']=result;raise RuntimeError('PAGE_STATE_EXCEPTION')
                    return result
                def click(id):wd.session('POST','/element/'+wd.element(id)+'/click',{})
                def wait(pred,limit=15):
                    end=time.monotonic()+limit
                    while time.monotonic()<end:
                        st=state()
                        if st:
                            R['last_state']={k:st[k] for k in ('ready','visible','focused','capability','errors','filter','selected','unavailable','localAssetCount','localRouteCount','expected','listed','rendered','renderedRoutes','renderedSelection','pressed','pending','mapClickCount')}
                            need(not st['errors'],'BROWSER_ERROR');need(st['localAssetCount']==150 and st['localRouteCount']==100,'LOCAL_COUNTS')
                            if pred(st):return st
                        time.sleep(.05)
                    raise RuntimeError('STATE_TIMEOUT')
                st=wait(lambda s:s['ready']);R['webgl']=st['capability'];need(st['capability']['webgl2'],'WEBGL2')
                def parity(s):
                    need(s['listed']==s['expected'] and s['rendered']==s['expected'] and s['renderedRoutes']==list(range(100)),'RENDER_LIST_PARITY')
                    expected=[] if s['selected'] is None else [s['selected']]
                    need(s['pressed']==expected and s['renderedSelection']==expected,'SELECTION_PARITY')
                phase('initial_parity');parity(st);R['initial_parity']={'assets':len(st['rendered']),'routes':len(st['renderedRoutes'])}
                phase('initial_selection');click('asset-0');st=wait(lambda s:len(s['actions'])==1 and not s['pending']);parity(st)
                need(st['focused'] and st['visible']=='visible' and native_window(p.browser_pids(chrome,driver))['foreground'],'FOREGROUND')
                phase('100_interactions')
                for i in range(100):
                    R['interaction_index']=i;click('filter' if i%2==0 else 'asset-0');st=wait(lambda s:len(s['actions'])==i+2 and not s['pending']);parity(st)
                vals=sorted(x['ms'] for x in st['actions'][1:101]);R['measured_interactions']=len(vals);R['p95_ms']=vals[94];need(len(vals)==100 and all(isinstance(x,(int,float)) and 0<=x<15000 for x in vals) and vals[94]<=500,'INTERACTION_P95')
                phase('keyboard')
                key=wd.element('asset-2');wd.session('POST','/element/'+key+'/value',{'text':'\ue007','value':['\ue007']});st=wait(lambda s:s['selected']==2 and len(s['actions'])==102 and not s['pending']);parity(st);R['keyboard_selection']=True
                phase('map_click')
                # Actual W3C pointer click at the projected feature, using viewport coordinates.
                point=st['point'];rect=st['mapRect'];x=round(rect['x']+point[0]);y=round(rect['y']+point[1])
                wd.session('POST','/actions',{'actions':[{'type':'pointer','id':'mouse','parameters':{'pointerType':'mouse'},'actions':[{'type':'pointerMove','duration':0,'origin':'viewport','x':x,'y':y},{'type':'pointerDown','button':0},{'type':'pointerUp','button':0}]}]})
                st=wait(lambda s:s['mapClickCount']==1 and s['selected']==74 and not s['pending']);parity(st);R['map_selection']=True
                phase('synthetic_outage')
                click('outage');st=wait(lambda s:s['unavailable'] and not s['pending']);need(st['listed']==st['expected'] and 'unavailable' in st['status'],'OUTAGE_LIST')
                click('restore');st=wait(lambda s:not s['unavailable'] and not s['pending']);parity(st);R['outage_recovery']=True
                phase('network_ledger')
                result=net.ledger(wd.session('POST','/log',{'type':'performance'}),origin,'fixture')
                R['fixture_network']=result
                R['deny_proxy']=proxy.snapshot()
                need(not result['unexpected'],'EXTERNAL_BROWSER_REQUEST')
                need(not R['deny_proxy']['cap_hit'] and R['deny_proxy']['forwarded']==0,'PROXY_FORWARD_OR_CAP')
                need(any(x['path']=='/maplibre-gl-worker.mjs' and x['allowed'] for x in R['browser_requests']) and all(x['allowed'] for x in R['browser_requests']) and not R.get('browser_request_cap_hit'),'WORKER_OR_REQUEST_GATE')
                R['external_map_requests']=0
                R['network_request_count']=sum(x['event']=='request' for x in result['events'])
                R['network_paths']=sorted({x['path'] for x in result['events'] if 'path' in x})
                R['status']='S1_REVIEW_REQUIRED'
            except Exception:
                R['failed_driver_command']=h.R.get('driver_last_command')
                raise
            finally:
                try:
                    if wd and wd.sid:wd.session('DELETE','')
                finally:
                    try:
                        if p:R['native_cleanup']=p.cleanup()
                    finally:
                        if proxy:
                            R['deny_proxy_final']=proxy.snapshot();proxy.close()
                        http.shutdown();thread.join(timeout=3);http.server_close()
                    need(not thread.is_alive(),'HTTP_CLEANUP')
                    if proxy:need(R['deny_proxy_final']['forwarded']==0 and not R['deny_proxy_final']['cap_hit'],'FINAL_PROXY_GATE')
    finally:R['cleanup']=root is None or not root.exists()
if __name__=='__main__':
    try:
        if '--selftest' in sys.argv:selftest();R['status']='SELFTEST_PASS'
        else:main()
    except Exception as e:
        R['error']=str(e) if isinstance(e,(RuntimeError,tar.Hold)) and re.fullmatch(r'[A-Z0-9_]+',str(e)) else type(e).__name__;R['status']='HELD'
    finally:
        R['elapsed_seconds']=round(time.monotonic()-START,6);print('LAP_D157_S1_RECEIPT '+json.dumps(R,separators=(',',':'),ensure_ascii=True),flush=True)
    sys.exit(0 if R['status']=='SELFTEST_PASS' or R['status']=='S1_REVIEW_REQUIRED' and R['cleanup'] and R.get('native_cleanup',{}).get('independent_browser_counts')==[0,0] else 1)
