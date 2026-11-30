"""D-142 sustained 60x: exact C4 dependency and native browser closure, real 35-minute joint lane."""
import s10_d142_pilot_c4_ci as c4
from s10_d142_pilot_c4_ci import *
OP="LAP-P013-S10-LOAD60-D142-20261130"
BRANCH="refs/heads/qa/p0-13-s10-load60-d142-20261130"
h.OP=OP;h.BRANCH=BRANCH;R["operation_id"]=OP
R["sustained_speed"]=60
def deadline():
    need(time.monotonic()-START<2550,"CONTROLLER_DEADLINE")
class SustainedDriver(Driver):
    def request(self,method,path,body=None):
        deadline();need(time.monotonic()-self.started<2370,"PILOT_RUNTIME_DEADLINE")
        need(re.fullmatch(r"/[A-Za-z0-9_./:-]+",path) is not None and ".." not in path,"DRIVER_PATH")
        data=None if body is None else json.dumps(body,separators=(",",":")).encode()
        req=urllib.request.Request(self.base+path,data=data,headers={"Content-Type":"application/json"},method=method)
        route="status" if path=="/status" else "new_session" if path=="/session" else "session_command"
        R["driver_last_command"]={"method":method,"route":route}
        self.diagnostics.check();sample(self.root)
        request_timeout=3 if route=="status" else 75 if route=="new_session" else 15
        try:
            with self.opener.open(req,timeout=request_timeout) as res:
                raw=res.read(M+1);need(len(raw)<=M and res.status==200,"DRIVER_RESPONSE")
        except urllib.error.HTTPError as e:
            status=e.code
            if route=="new_session":
                error_body=e.read(16385)
                R["driver_session_http_error"]={"status":status,"bounded":len(error_body)<=16384,"categories":sorted(diagnostic_tags(error_body[:16384]))}
            e.close();raise Hold("DRIVER_HTTP_"+str(status)) from None
        except (TimeoutError,socket.timeout) as e:
            raise Hold("DRIVER_TIMEOUT_"+route.upper()) from None
        self.diagnostics.check();sample(self.root)
        result=json.loads(raw,object_pairs_hook=unique);need(isinstance(result,dict) and "value" in result,"DRIVER_SHAPE")
        value=result["value"];need(not isinstance(value,dict) or "error" not in value,"DRIVER_ERROR")
        return value
    def state(self):
        return self.session("POST","/execute/sync",{"script":"return typeof window.proofState==='function' ? window.proofState(false) : null;","args":[]})
    def full_state(self):
        return self.session("POST","/execute/sync",{"script":"return window.proofState(true);","args":[]})
    def wait(self,predicate,timeout=20):
        until=time.monotonic()+timeout
        while time.monotonic()<until:
            s=self.state()
            if s is not None:
                need(isinstance(s,dict) and not s.get("errors"),"BROWSER_ASSERTION")
                need(s.get("visible")=="visible" and s.get("focused") is True,"FOREGROUND_UNAVAILABLE")
                need(native_window(self.job.browser_pids(self.chrome,self.driver))["foreground"],"OS_FOREGROUND_UNAVAILABLE")
                R["browser_last_state"]=s
                if predicate(s):return s
            time.sleep(.5)
        raise Hold("BROWSER_WAIT_TIMEOUT")
def check_cookie(wd):
    cookies=wd.session("GET","/cookie")
    ck=[x for x in cookies if x.get("name")=="__Host-LapProof"]
    need(len(ck)==1 and ck[0].get("httpOnly") is True and ck[0].get("secure") is True and ck[0].get("sameSite")=="Strict" and ck[0].get("path")=="/" and ck[0].get("domain")=="127.0.0.1","BROWSER_COOKIE_FLAGS")

def audit():
    need(sys.platform=="win32" and os.environ.get("GITHUB_ACTIONS")=="true"
         and os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted" and os.environ.get("RUNNER_OS")=="Windows"
         and os.environ.get("RUNNER_ARCH")=="X64" and os.environ.get("GITHUB_REPOSITORY")=="Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch"
         and os.environ.get("GITHUB_EVENT_NAME")=="push" and R["run_attempt"]=="1"
         and os.environ.get("GITHUB_REF")==BRANCH and os.environ.get("LAP_PUBLIC_PILOT")=="true"
         and os.environ.get("LAP_D142_LOAD60_APPROVAL")==OP,"APPROVAL_RUNNER_GATE")
    R["scratch_free_bytes"]=shutil.disk_usage(pathlib.Path(os.environ["RUNNER_TEMP"])).free
    need(R["scratch_free_bytes"]>=2*1024**3,"SCRATCH_MINIMUM")
    need(len(TARGETS)==28 and all(version(v)[1]==1 for v in TARGETS.values()),"TARGET_PINS")
    # Pure in-process assertions, no external requests.
    need(affected("10.0.0","[10.0.0-preview.1.25120.3, 10.0.15)") and
         not affected("10.0.15","[10.0.0-preview.1.25120.3,10.0.15)") and
         affected("3.0.5","[3.0.5]") and not affected("3.0.5","(,3.0.5)") and
         affected("3.0.5","(,3.0.5]") and affected("3.0.5","3.0.5"),"RANGE_SELF_CHECK")
    index=get(INDEX)
    need(isinstance(index,dict) and any(x.get("@type")=="VulnerabilityInfo/6.7.0" and x.get("@id")==VINDEX for x in index["resources"]),"VULNERABILITY_RESOURCE_BINDING")
    vi=get(VINDEX)
    need(isinstance(vi,list) and len(vi)==2 and all(isinstance(x,dict) for x in vi),"INDEX_PAGE_COUNT")
    entries={x["@name"]:x for x in vi}
    need(set(entries)=={"base","update"} and len({x["@id"] for x in vi})==2,"INDEX_NAMES_OR_DUPLICATE")
    now=dt.datetime.now(dt.timezone.utc)
    times={k:timestamp(v["@updated"]) for k,v in entries.items()}
    for k in ("base","update"):
        x=entries[k]; match=PAGE.fullmatch(x["@id"])
        need(match is not None and match[1]==k,"PAGE_PATH_BINDING")
        age=(now-times[k]).total_seconds()
        R["pages"].append({"name":k,"url":x["@id"],"updated":x["@updated"],"age_seconds":age})
        need(age>=-300,"FUTURE_TIMESTAMP")
    need(times["base"]<=times["update"] and (now-times["update"]).total_seconds()<=48*3600,"STALE_OR_UNORDERED_UPDATE")
    for k,pin in TARGETS.items(): R["results"][k]={"version":pin,"entries":[],"affected_count":0}
    seen=set()
    for page in R["pages"]:
        data=get(page["url"])
        if data==[]: data={}
        need(isinstance(data,dict),"PAGE_SCHEMA")
        page["package_count"]=len(data); page["advisory_entry_count"]=0; page["target_entries"]=0
        for ident,items in data.items():
            deadline()
            need(isinstance(ident,str) and ident==ident.lower() and isinstance(items,list),"PACKAGE_SCHEMA")
            page["advisory_entry_count"]+=len(items)
            for item in items:
                need(isinstance(item,dict) and isinstance(item.get("url"),str) and
                     type(item.get("severity")) is int and 0<=item["severity"]<=3 and
                     isinstance(item.get("versions"),str),"ADVISORY_SCHEMA")
                if ident not in TARGETS: continue
                page["target_entries"]+=1
                row={"page":page["name"],"url":item["url"],"severity":item["severity"],"range":item["versions"]}
                key=(ident,row["url"],row["severity"],row["range"])
                if key in seen:
                    row["duplicate_additive_entry"]=True
                seen.add(key)
                try:
                    row["affected"]=affected(TARGETS[ident],row["range"])
                    if row["affected"]: R["results"][ident]["affected_count"]+=1
                except Hold as e:
                    row["affected"]=None; row["hold"]=str(e)
                    R["unknowns"].append({"id":ident,**row})
                R["results"][ident]["entries"].append(row)
        page["complete"]=True
    for ghsa,ident,lo,hi in KNOWN:
        matches=[x for x in R["results"][ident]["entries"] if x["url"].lower()=="https://github.com/advisories/"+ghsa.lower()]
        expected=(version(lo),True,version(hi),False)
        comparable=[]
        for x in matches:
            try:
                lo_v,li,hi_v,ui=bounds(x["range"])
                previous="10.0."+str(int(hi.split(".")[-1])-1)
                comparable.append(lo_v==version(lo) and li and
                    ((hi_v==version(hi) and not ui) or (hi_v==version(previous) and ui))
                    and x["affected"] is False and not affected(TARGETS[ident],"["+lo+","+hi+")"))
            except Hold: comparable.append(False)
        check={"id":ident,"advisory":ghsa,"introduced":lo,"fixed":hi,"pin":TARGETS[ident],
               "matching_entries":matches,"published_range_matched":any(comparable)}
        R["known_comparisons"].append(check)
        if not check["published_range_matched"]: R["unknowns"].append({"id":ident,"advisory":ghsa,"hold":"KNOWN_RANGE_NOT_MATCHED"})
    R["affected_pins"]=[k for k,v in R["results"].items() if v["affected_count"]]
    R["zero_entry_pins"]=[k for k,v in R["results"].items() if not v["entries"]]
    need(len(R["requests"])==4 and all(x.get("complete") for x in R["pages"]),"INCOMPLETE_FEED")
    need(not R["unknowns"] and not R["affected_pins"],"SECURITY_HOLD")
    R["advisory_status"]="EXACT_PIN_SNAPSHOT_REVIEW_REQUIRED"


FEED=INDEX
CERTS = (
    "0E5F38F57DC1BCC806D8494F4F90FBCEDD988B46760709CBEEC6F4219AA6157D",
    "5A2901D6ADA3D18260B9C6DFE2133C95D74B9EEF6AE0E5DC334C8454D1477DF4",
    "1F4B311D9ACC115C8DC8018B5A49E00FCE6DA8E2855F9F014CA6F34570BC482D",
)
def lane(root,kind,dotnet):
    global PINS
    spec=MANIFEST["split"][kind]
    PINS={k:ALL_PINS[k] for k in spec["packages"]};h.PINS=PINS
    rr=R["lanes"][kind]={"package_count":len(PINS),"restore_issued":False,"build_issued":False}
    env=clean_env(root);env.update(MSBuildEnableWorkloadResolver="false",LAP_D140_RUNTIME="APPROVED")
    feed=root/"verified-feed";feed.mkdir()
    cfg=root/"NuGet.Config";cfg.write_text(local_config(feed),encoding="utf-8")
    (root/"global.json").write_text(json.dumps({"sdk":{"version":"10.0.404","rollForward":"disable"}}),encoding="utf-8")
    for ident,pin in sorted(PINS.items()):
        v=pin["version"];item={"id":ident,"version":v,"status":"HELD"};R["packages"].append(item)
        path=feed/(ident+"."+v+".nupkg");download(ident,path,root,item)
        need(item["bytes"]==pin["bytes"] and item["raw_archive_sha512"]==pin["sha512"] and (pin["sha256"] is None or item["raw_archive_sha256"]==pin["sha256"]),"RAW_PIN")
        out=command(dotnet,["nuget","verify",path,"--all","--verbosity","detailed","--configfile",cfg],root,env,"verify:"+ident,45)
        hashes=list(dict.fromkeys(re.findall(r"(?im)content hash\s*:\s*([A-Za-z0-9+/]{86}==)",out)))
        need(hashes==[pin["signed"]] and "successfully verified" in out.lower() and not re.search(r"\bNU\d{4}\b",out),"SIGNATURE_PIN")
        item["signed_content"]=hashes[0];item["status"]="VERIFIED"
    project=root/"Probe.csproj";lock_path=HERE/spec["lock"]
    need(file_digest(lock_path)==spec["sha256"],"ORIGINAL_LOCK_SHA256")
    shutil.copyfile(lock_path,root/"packages.lock.json")
    shutil.copyfile(HERE/("signalr_d140_"+kind+".csproj"),project)
    need(kind=="server","PILOT_SERVER_ONLY")
    shutil.copyfile(HERE/"s10_d142_load60_server.cs",root/"Program.cs")
    if kind=="server":
        shutil.copyfile(HERE/"s10_d142_load60_sim.cs",root/"Simulation.cs")
        shutil.copyfile(HERE/"simulation_p013_fixture.json",root/"fixture.json")
        shutil.copyfile(HERE/"signalr_d138_a1_identity_fixture.json",root/"identity.json")
    flags=["-p:RestoreSources="+str(feed),"-p:RestoreAdditionalProjectSources=","-p:DisableImplicitLibraryPacksFolder=true","-p:RestoreFallbackFolders=","-p:RestoreAdditionalProjectFallbackFolders=","-p:RestoreIgnoreFailedSources=false","-p:NuGetAudit=false","-p:ImportDirectoryBuildProps=false","-p:ImportDirectoryBuildTargets=false","-p:ImportDirectoryPackagesProps=false","-p:ImportProjectExtensionProps=false","-p:ImportProjectExtensionTargets=false"]
    R["restore_issued"]=True;rr["restore_issued"]=True
    out=command(dotnet,["restore",project,"--configfile",cfg,"--packages",root/"packages","--locked-mode","--no-http-cache","--disable-parallel","--disable-build-servers","--verbosity","normal",*flags],root,env,kind+":locked_restore",180)
    need(not re.search(r"\bNU\d{4}\b",out),"RESTORE_DIAGNOSTIC");rr["restore_passed"]=True
    paths=cache_review(root,project,read_json(lock_path),lock_path,kind)
    allowed=build_guard(root,dotnet,paths,kind)
    rr["build_issued"]=True
    out=command(dotnet,["build",project,"--no-restore","--disable-build-servers","-c","Release","--verbosity","minimal","-m:1","-p:ExcludeRestorePackageImports=true","-p:UseHostCompilerIfAvailable=false","-p:UseSharedCompilation=false",*flags],root,env,kind+":build",180)
    need((root/"compiler-guard.txt").read_text(encoding="utf-8-sig").strip()=="GUARD_PASS","COMPILER_GUARD_NOT_RUN")
    selected=[pathlib.Path(p) for p in (root/"compiler-refs.txt").read_text(encoding="utf-8-sig").splitlines() if p]
    need(selected and all(p in allowed for p in selected),"COMPILER_REFERENCE_SET")
    rr["compiler_references"]=[{"family":"package" if p in paths else "framework","name":p.name,"sha256":file_digest(p)} for p in selected]
    rr["compiler_guard"]="ALL_ANALYZERS_REMOVED_EXACT_REFERENCES_AND_SOURCES"
    source_rows=[pathlib.Path(p) for p in (root/"compiler-sources.txt").read_text(encoding="utf-8-sig").splitlines() if p]
    need(source_rows and len(source_rows)<=5 and all(p.is_file() for p in source_rows),"COMPILER_SOURCE_RECEIPT")
    rr["compiler_sources"]=[{"name":p.name,"sha256":file_digest(p)} for p in source_rows]
    output=root/"bin"/"Release"/"net10.0"/"win-x64"
    if kind=="server":
        native=root/"packages"/"sqlite"/"3.54.1"/"runtimes"/"win-x64"/"native"/"e_sqlite3.dll"
        need(file_digest(native)==MANIFEST["native_sha256"],"NATIVE_PIN")
        shutil.copyfile(native,output/"e_sqlite3.dll")
    need((output/"Probe.dll").is_file(),"BUILD_OUTPUT")
    rr["build_passed"]=True
    rr["binary_sha256"]=file_digest(output/"Probe.dll")
    return env,output/"Probe.dll"
def browser_download(root):
    pin=BROWSER_PIN
    static=dt.datetime.fromisoformat(pin["advisory_observed_utc"])
    now=dt.datetime.now(dt.timezone.utc)
    need(-300<=(now-static).total_seconds()<=48*3600,"STATIC_UNREVIEWED_SNAPSHOT_STALE")
    R["browser_requests"]=[]
    def fetch(url,kind,cap):
        deadline()
        u=urllib.parse.urlsplit(url)
        need(u.scheme=="https" and u.netloc in ("api.github.com","registry.npmjs.org") and not u.fragment and not u.username,"BROWSER_URL_SCOPE")
        need(len(R["browser_requests"])<3 and all(x["url"]!=url for x in R["browser_requests"]),"BROWSER_GET_CAP")
        row={"url":url,"kind":kind,"http":None,"bytes":0};R["browser_requests"].append(row)
        headers={"Accept-Encoding":"identity","User-Agent":"LaPioche-D142-pilot/1.0","Cache-Control":"no-cache"}
        if kind=="advisory":headers.update({"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28"})
        t=time.monotonic()
        with OPENER.open(urllib.request.Request(url,headers=headers,method="GET"),timeout=30) as res:
            row["http"]=res.status;need(res.status==200 and res.geturl()==url and res.headers.get("Content-Encoding","identity")=="identity","BROWSER_HTTP")
            size=res.headers.get("Content-Length")
            if size is not None:need(size.isdigit() and int(size)<=cap,"BROWSER_LENGTH")
            if kind=="advisory":
                need(not res.headers.get("Link") or 'rel="next"' not in res.headers["Link"],"BROWSER_ADVISORY_PAGINATION")
                date=email.utils.parsedate_to_datetime(res.headers.get("Date",""))
                need(-300<=(dt.datetime.now(dt.timezone.utc)-date).total_seconds()<=3600,"BROWSER_ADVISORY_STALE")
                age=res.headers.get("Age","0");need(age.isdigit() and int(age)<=3600,"BROWSER_ADVISORY_CACHE")
                row["server_date"]=date.isoformat();row["cache_age"]=int(age)
            buf=bytearray()
            while True:
                deadline();need(time.monotonic()-t<30,"BROWSER_REQUEST_TIMEOUT")
                b=res.read(min(65536,cap-len(buf)+1))
                if not b:break
                need(len(buf)+len(b)<=cap,"BROWSER_RESPONSE_CAP");buf.extend(b)
            data=bytes(buf);need(size is None or len(data)==int(size),"BROWSER_RESPONSE_SIZE")
            row.update(bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),seconds=round(time.monotonic()-t,6))
            return data
    for kind in ("reviewed","malware"):
        query=urllib.parse.urlencode({"ecosystem":"npm","type":kind,"affects":"@microsoft/signalr@"+pin["version"],"per_page":100,"is_withdrawn":"false"})
        rows=json.loads(fetch("https://api.github.com/advisories?"+query,"advisory",min(4*M,16*M-R["wire_bytes"]-sum(x["bytes"] for x in R["browser_requests"]))),object_pairs_hook=unique)
        need(isinstance(rows,list) and not rows,"BROWSER_ADVISORY_MATCH")
    need(pin["version"]=="10.0.11" and pin["archive"]=="https://registry.npmjs.org/@microsoft/signalr/-/signalr-10.0.11.tgz","BROWSER_PIN_SCOPE")
    raw=fetch(pin["archive"],"archive",min(16*M,128*M-R["archive_bytes"]))
    need(len(raw)==pin["archive_bytes"] and hashlib.sha256(raw).hexdigest()==pin["archive_sha256"] and "sha512-"+base64.b64encode(hashlib.sha512(raw).digest()).decode()==pin["integrity"],"BROWSER_ARCHIVE_PIN")
    data=gzip.GzipFile(fileobj=io.BytesIO(raw));expanded=data.read(64*M+1);data.close();need(len(expanded)<=64*M,"BROWSER_EXPANSION")
    selected={};names=set()
    with tarfile.open(fileobj=io.BytesIO(expanded),mode="r:") as tar:
        for m in tar:
            name=m.name;need(name.casefold() not in names and len(names)<10000 and name.split("/")[0]=="package" and all(x not in ("",".","..") for x in name.split("/")) and "\\" not in name and ":" not in name and (m.isfile() or m.isdir()),"BROWSER_TAR")
            names.add(name.casefold())
            if name in (pin["bundle"],pin["notice_path"]):
                need(m.isfile() and m.size<=4*M,"BROWSER_MEMBER")
                fp=tar.extractfile(m);need(fp is not None,"BROWSER_MEMBER_READ");selected[name]=fp.read(m.size+1)
    need(set(selected)=={pin["bundle"],pin["notice_path"]},"BROWSER_MEMBER_SET")
    bundle=selected[pin["bundle"]];notice=selected[pin["notice_path"]]
    need(len(bundle)==pin["bundle_bytes"] and hashlib.sha256(bundle).hexdigest()==pin["bundle_sha256"] and hashlib.sha256(notice).hexdigest()==pin["notice_sha256"],"BROWSER_MEMBER_PIN")
    web=root/"web";web.mkdir()
    (web/"signalr.js").write_bytes(bundle);(web/"THIRD-PARTY-NOTICES.txt").write_bytes(notice)
    for a,b in (("s10_d142_load60.html","index.html"),("s10_d142_load60.js","ui.js"),("s10_d142_pilot.css","ui.css"),("s10_d142_dotnet_mit.txt","DOTNET-LICENSE.txt"),("s10_d142_webpack_mit.txt","WEBPACK-LICENSE.txt")):shutil.copyfile(HERE/a,web/b)
    R["browser_bundle"]={"version":pin["version"],"archive_sha256":pin["archive_sha256"],"bundle_sha256":pin["bundle_sha256"],"notice_sha256":pin["notice_sha256"],"node_installed":False,"static_unreviewed_snapshot_utc":pin["advisory_observed_utc"],"fresh_advisory_categories":["reviewed","malware"],"expanded_bytes":len(expanded)}
    return web
def runtime(root,dotnet,server,web):
    phase("runtime_setup")
    start=time.monotonic();sr=root/"server";se,sbin=server
    creds={"LAP_D140_MANAGER":"Aa9!"+secrets.token_hex(24),"LAP_D140_DISPATCHER":"Aa9!"+secrets.token_hex(24)};se.update(creds)
    data=sr/"data";data.mkdir();ready=sr/"ready.json";sout=sr/"server-output.txt"
    dr=root/"browser";profile=dr/"profile";need(profile.is_dir(),"PROFILE_PREFLIGHT_MISSING")
    chrome=pathlib.Path(os.environ["ProgramFiles"])/"Google"/"Chrome"/"Application"/"chrome.exe"
    wdroot=pathlib.Path(os.environ["CHROMEWEBDRIVER"]);driver=wdroot/"chromedriver.exe"
    need(chrome.is_file() and driver.is_file(),"PREINSTALLED_BROWSER_DRIVER")
    no_link(chrome);no_link(driver)
    denv=native_query_env(clean_env(dr),profile);denv.pop("PSModulePath",None)
    api=Native();need(not api.snapshot(),"HOSTED_BROWSER_BASELINE_NOT_EMPTY")
    ver=command(str(driver),["--version"],dr,denv,"driver_version",15).strip()
    match=re.fullmatch(r"ChromeDriver ([0-9.]+)(?: .*)?",ver);need(match is not None,"DRIVER_VERSION")
    need(match[1].split(".")[:3]==R["browser_native_preflight"]["installed_browser_version"].split(".")[:3],"INSTALLED_BROWSER_DRIVER_BUILD_MISMATCH")
    R["browser_toolchain"]={"driver_version":match[1],"driver_sha256":file_digest(driver),"browser_sha256":file_digest(chrome),"headless":False,"accept_insecure_certs":False,"exact_spki_exception_only":True}
    with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as sock:sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
    sp=dp=None;wd=None;diagnostics=None;R["runtime_issued"]=True
    def tick():
        sample(root);need(time.monotonic()-start<2370,"PILOT_RUNTIME_DEADLINE");need(sout.stat().st_size<=M,"SERVER_OUTPUT_CAP");time.sleep(.05)
    try:
        with sout.open("wb") as sf:
            phase("server_launch")
            sp=subprocess.Popen([dotnet,"exec",str(sbin),str(data),str(sr/"identity.json"),str(sr/"fixture.json"),str(ready),str(web)],cwd=sr,env=se,stdin=subprocess.PIPE,stdout=sf,stderr=subprocess.STDOUT)
            while not ready.exists():need(sp.poll() is None,"SERVER_EARLY_EXIT");tick()
            phase("server_ready")
            no_link(ready);need(ready.stat().st_size<=4096,"READY_CAP");rd=read_json(ready);url=urllib.parse.urlsplit(rd["url"])
            need(set(rd)=={"url","thumb","spki","epoch"} and url.scheme=="https" and url.hostname=="127.0.0.1" and url.port and url.path=="/" and not url.query and not url.fragment and not url.username and re.fullmatch(r"[A-F0-9]{64}",rd["thumb"]) and rd["epoch"]=="SIM-LOAD-v1:W1:R1:1" and len(base64.b64decode(rd["spki"],validate=True))==32,"READY_ENDPOINT")
            phase("driver_launch")
            need(not api.snapshot(),"HOSTED_BROWSER_BASELINE_CHANGED")
            dp=OwnedJob(api);logfile=dr/"driver-warning.log";diagnostics=FileDiagnostics(logfile)
            dp.launch(driver,["--port="+str(port),"--allowed-ips=127.0.0.1","--log-level=WARNING","--log-path="+str(logfile)],dr,denv)
            R["driver_assigned_before_resume"]=True
            wd=SustainedDriver(port,root,start,diagnostics);wd.job=dp;wd.chrome=chrome;wd.driver=driver
            until=time.monotonic()+20
            while True:
                need(dp.poll() is None and time.monotonic()<until,"DRIVER_START")
                try:
                    if wd.request("GET","/status").get("ready"):break
                except urllib.error.URLError:pass
                except Hold as e:
                    if str(e)!="DRIVER_TIMEOUT_STATUS":raise
                tick()
            phase("driver_ready")
            args=["--user-data-dir="+str(profile),"--ignore-certificate-errors-spki-list="+rd["spki"],"--window-size=1366,768","--no-first-run","--no-default-browser-check","--disable-background-networking","--disable-default-apps","--disable-component-update","--disable-sync","--proxy-server=direct://","--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1","--remote-debugging-port=0"]
            phase("browser_session_create")
            caps=wd.request("POST","/session",{"capabilities":{"alwaysMatch":{"browserName":"chrome","acceptInsecureCerts":False,"goog:chromeOptions":{"binary":str(chrome),"args":args,"excludeSwitches":["enable-logging"],"prefs":{"credentials_enable_service":False,"profile.password_manager_enabled":False}}}}})
            wd.sid=caps["sessionId"];need(re.fullmatch(r"[A-Za-z0-9-]+",wd.sid),"SESSION_ID")
            c=caps["capabilities"];browser=c["browserVersion"];actualDriver=c["chrome"]["chromedriverVersion"].split(" ")[0]
            need(c["browserName"]=="chrome" and c["acceptInsecureCerts"] is False and browser==R["browser_native_preflight"]["installed_browser_version"] and actualDriver==match[1],"BROWSER_DRIVER_MATCH")
            R["browser_toolchain"].update(browser_version=browser,actual_driver_version=actualDriver)
            phase("browser_navigation")
            wd.session("POST","/url",{"url":rd["url"]})
            phase("browser_foreground_readiness")
            state=foreground_ready(wd,dp,chrome,driver,rd["url"])
            need(wd.session("GET","/url")==rd["url"],"EXACT_BROWSER_ORIGIN")
            phase("browser_foreground_verified")
            R["browser_foreground"]=True
            phase("resource_before_load")
            resource_sample(dp,sp,chrome,driver,"before_load")
            phase("authentication")
            wd.click("anonymous","anonymous")
            wd.type("user","manager-proof");wd.type("password",creds["LAP_D140_MANAGER"])
            wd.click("login","login")
            cookies=wd.session("GET","/cookie")
            ck=[x for x in cookies if x.get("name")=="__Host-LapProof"]
            need(len(ck)==1 and ck[0].get("httpOnly") is True and ck[0].get("secure") is True and ck[0].get("sameSite")=="Strict" and ck[0].get("path")=="/" and ck[0].get("domain")=="127.0.0.1","BROWSER_COOKIE_FLAGS")
            R["browser_cookie_flags"]=True
            wd.click("connect","connect");wd.click("deny","denial");wd.click("csrf-deny","csrf-denial")
            phase("joint_load_warm")
            wd.click("start","start")
            wd.wait(lambda s:s["seq"]>=2 and s["assets"]==150,30)
            phase("t1_warm_correctness")
            wd.click("pause","pause")
            for i in range(15):wd.click("step","step")
            phase("warm_disconnect_recovery")
            wd.click("slow","slow");wd.wait(lambda s:not s["pumping"]);a=wd.click("disconnect","disconnect")["cursor"]
            until=time.monotonic()+10
            while time.monotonic()<until:
                tick();wd.wait(lambda s:True,3);time.sleep(.45)
            pre=wd.wait(lambda s:True)
            recovered=wd.click("reconnect","reconnect");b=recovered["cursor"];need(0<b-a<=64 and recovered["resyncs"]==pre["resyncs"],"SAME_EPOCH_MISSED_FACT_RECOVERY")
            wd.click("resume","resume")
            R["disconnect_cursor"]={"before":a,"after":b}
            phase("warm_slow_consumer")
            before=wd.click("slow","slow")
            slowState=wd.wait(lambda s:s["overflow"]>before["overflow"] and s["buffer"]==64,50)
            R["slow_gap"]={"from":slowState["cursor"],"to":slowState["queued_cursor"],"buffer":slowState["buffer"],"overflow_before":before["overflow"],"overflow_after":slowState["overflow"]}
            resource_sample(dp,sp,chrome,driver,"slow_consumer")
            wd.click("resume","resume")
            wd.wait(lambda s:s["buffer_resyncs"]>before["buffer_resyncs"] and s["cursor"]>=slowState["queued_cursor"],20)
            wd.wait(lambda s:s["seq"]>=3601,300)
            phase("measured_interactions")
            R["measured_schedule"]=[]
            for pair in range(50):
                target=3601+420*pair
                state=wd.wait(lambda s:s["seq"]>=target,50)
                need(state["seq"]<25200,"MEASURED_ACTION_OUTSIDE_WINDOW")
                # Retain the 30-minute cookie lifetime. Renew by actual sign-in while producer runs.
                if pair==34:
                    phase("measured_reauthentication")
                    wd.click("slow","slow");wd.wait(lambda s:not s["pumping"])
                    a=wd.click("disconnect","disconnect")["cursor"]
                    wd.type("password",creds["LAP_D140_MANAGER"]);wd.click("login","login");check_cookie(wd)
                    b=wd.click("reconnect","reconnect")["cursor"];need(b>=a,"REAUTH_CURSOR_REGRESSION")
                    wd.click("resume","resume")
                    R["reauthentication"]={"before":a,"after":b,"cookie_flags":True,"actual_sign_in":True}
                    phase("measured_interactions")
                prior=wd.wait(lambda s:True)
                toggled=wd.click("filter","filter");need(toggled["even_filter"]!=prior["even_filter"],"FILTER_VISIBLE_STATE")
                target_asset=2 if pair%2==0 else 4
                state=wd.click("asset-"+str(target_asset),"select");need(state["selected_asset"]==target_asset and state["selected_asset"]!=prior["selected_asset"],"SELECTION_VISIBLE_STATE")
                R["measured_schedule"].append({"pair":pair+1,"target_seq":target,"observed_seq":state["seq"],"cursor":state["cursor"]})
                if pair%5==0:resource_sample(dp,sp,chrome,driver,"measured_pair_"+str(pair+1))
                if pair==48:
                    phase("measured_expired_cursor")
                    wd.wait(lambda s:s["cursor"]>64,50)
                    wd.click("slow","slow");before=wd.wait(lambda s:not s["pumping"])
                    after=wd.click("expired","expired",45);need(after["expired_verified"]==1 and after["resyncs"]>before["resyncs"] and after["cursor"]>=before["cursor"],"EXPIRED_CURSOR_RECOVERY")
                    wd.click("resume","resume")
                    phase("measured_interactions")
            phase("final_browser_oracle")
            wd.click("slow","slow");wd.wait(lambda s:not s["pumping"])
            wd.click("resync","resync",45);wd.click("resume","resume")
            wd.wait(lambda s:s["complete"] and s["seq"]==25200 and s["cursor"]==4200 and s["assets"]==150,120)
            state=wd.full_state()
            need(state["auth"] and state["anonymous"]==1 and state["denials"]==1 and state["csrf_denied"]==1 and state["pause_verified"]==1 and state["t1steps"]==15 and state["races"]>0 and state["resyncs"]>=4 and state["overflow"]>0 and state["expired_verified"]==1 and state["buffer_resyncs"]>=1 and state["received"]>0 and state["applied"]>0 and state["measured_interaction"]["count"]>=100 and state["measured_interaction"]["p95"]<=500 and state["measured_updates"]["count"]>0 and state["measured_updates"]["p95"]<=2000 and state["interaction"]["p95"]<=500 and state["updates"]["p95"]<=2000 and state["measured_update_correlations"]["distinct_sequences"]>=3000 and state["frame_dropped"]==0 and all(x=="visible" for x in state["visibility"]) and state["focused"] and state["visible"]=="visible" and not state["errors"] and R.get("reauthentication",{}).get("cookie_flags") is True,"BROWSER_FUNCTIONAL_OR_METRIC_HOLD")
            correlations=state["measured_update_correlations"]
            rows=correlations["rows"]
            need(len(rows)==correlations["distinct_sequences"] and 3000<=len(rows)<=4200 and
                 [x["seq"] for x in rows]==sorted(set(x["seq"] for x in rows)) and
                 sum(x["count"] for x in rows)==state["measured_updates"]["count"] and
                 all(3600<x["seq"]<25200 and x["count"]>0 and 0<=x["max_ms"] and
                     max(0,x["seq"]//6-(1 if x["seq"]%6==0 else 0))<=x["min_cursor"]<=x["max_cursor"]<=x["seq"]//6
                     for x in rows),"MEASURED_CORRELATION_ORACLE")
            R["browser_result"]=state
            resource_sample(dp,sp,chrome,driver,"final_live")
            phase("browser_session_close")
            wd.session("DELETE","");wd.sid=None
            phase("server_final_oracle")
            sp.stdin.write(b"STOP\n");sp.stdin.flush();sp.stdin.close()
            while sp.poll() is None:tick()
            s=process_receipt(sp,sout,"server_process")
            j=s["joint"];t1=s["t1"];con=s["continuation"]
            need(sp.returncode==0 and s["status"]=="PASS" and s["loaded_native_sha256"]==MANIFEST["native_sha256"] and s["pulse_count"]>0 and j["warm_wall_seconds"]>=300 and j["measured_wall_seconds"]>=1800 and j["speed"]==60 and j["warm_batches"]==3600 and j["business_groups"]==3600 and j["lifetime_samples"]==3780000 and j["busy_locked_exceptions"]==0 and j["notice_count"]==4200 and j["measured_batches"]==21600 and j["measured_samples"]==3240000 and j["cursor"]==4200 and j["seq"]==25200 and j["latest_rows"]==150 and j["retained_rows"]==1800 and j["digest"]==j["restored_digest"] and con["original_digest"]==con["restored_digest"] and con["seq"]==25206 and con["cursor"]==4201 and con["backup_sha256"]==j["backup_sha256"] and t1["facts"]==13 and t1["steps"]==15 and t1["digest"]==t1["independent_digest"],"SERVER_JOINT_ORACLE")
            R["status"]="S10_LOAD60_REVIEW_REQUIRED"
    except Exception as e:
        R["primary_failure"]={"phase":R.get("phase"),"error":safe_error(e)}
        raise
    finally:
        prior=R.get("phase");phase("cleanup")
        errors=[]
        if wd is not None and wd.sid is not None:
            try:wd.session("DELETE","")
            except Exception as e:errors.append({"step":"session_delete","error":safe_error(e)})
        if sp is not None and sp.poll() is not None and sout.exists() and "server_process" not in R:
            try:process_receipt(sp,sout,"server_process")
            except Exception as e:errors.append({"step":"server_receipt","error":safe_error(e)})
        try:
            if dp is not None:R["native_browser_cleanup"]=dp.cleanup()
            else:
                first=api.snapshot();time.sleep(.25);second=api.snapshot()
                need(not first and not second,"INDEPENDENT_BROWSER_REMAINS")
                R["native_browser_cleanup"]={"active_job_processes":0,"independent_browser_counts":[0,0],"baseline_all_browser_names_zero":True}
        except Exception as e:errors.append({"step":"native_browser_cleanup","error":safe_error(e)})
        try:driver_cleanup(sp)
        except Exception as e:errors.append({"step":"server_tree_stop","error":safe_error(e)})
        browser_clean=R.get("native_browser_cleanup",{}).get("independent_browser_counts")==[0,0] and R.get("native_browser_cleanup",{}).get("active_job_processes")==0
        R["process_cleanup"]=browser_clean and (sp is None or sp.poll() is not None)
        if diagnostics is not None and diagnostics.path.exists():
            try:R["driver_diagnostics"]=diagnostics.finish()
            except Exception as e:errors.append({"step":"driver_diagnostics","error":safe_error(e)})
        remaining=0 if browser_clean else None
        R["browser_profile_processes_remaining"]=remaining
        R["cleanup_errors"]=errors
        R["runtime_seconds"]=round(time.monotonic()-start,6)
        R["phase_before_cleanup"]=prior
        if not(R["process_cleanup"] and remaining==0 and R["runtime_seconds"]<=2400 and not errors):
            R["cleanup_hold"]=True
            if "primary_failure" not in R:raise Hold("PILOT_CLEANUP")
        else:R["cleanup_hold"]=False



if __name__=="__main__":
    h.OP=OP;h.BRANCH=BRANCH;c4.OP=OP;c4.BRANCH=BRANCH
    h.deadline=deadline;c4.deadline=deadline
    h.audit=audit;h.lane=lane;h.browser_download=browser_download
    h.browser_native_preflight=browser_native_preflight;h.runtime=runtime
    try:h.main()
    except Exception as exc:
        R["status"]="HELD";R["error"]=str(exc) if isinstance(exc,Hold) else type(exc).__name__
    finally:
        R.setdefault("cleanup",True)
        R["elapsed_seconds"]=round(time.monotonic()-START,6)
        R["finished_utc"]=dt.datetime.now(dt.timezone.utc).isoformat()
        print("LAP_D142_S10_LOAD60_RECEIPT "+json.dumps(R,separators=(",",":"),ensure_ascii=True),flush=True)
    sys.exit(0 if R["status"]=="S10_LOAD60_REVIEW_REQUIRED" and R["cleanup"] else 1)
