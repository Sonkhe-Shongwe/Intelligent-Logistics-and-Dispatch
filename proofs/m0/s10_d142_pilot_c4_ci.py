"""C4: original C3 dependency/oracle gates plus verified native browser containment."""
import s10_d142_pilot_c3_ci as h
from s10_d142_pilot_c3_ci import *
from s10_d142_native_job import Native, OwnedJob, FileDiagnostics
from s10_d142_browser_focus_native_ci import native_version, native_window, BoundedOpener
OP="LAP-P013-S10-PILOT-D142-C4-20261130"
BRANCH="refs/heads/qa/p0-13-s10-pilot-d142-c4-20261130"
h.OP=OP;h.BRANCH=BRANCH;R["operation_id"]=OP
def browser_native_preflight(root,env):
    phase("browser_native_preflight")
    dr=root/"browser";dr.mkdir();profile=dr/"profile";profile.mkdir()
    chrome=pathlib.Path(os.environ["ProgramFiles"])/"Google"/"Chrome"/"Application"/"chrome.exe"
    need(chrome.is_file(),"PREINSTALLED_BROWSER");no_link(chrome)
    version=native_version(chrome,env)
    baseline=Native().snapshot()
    R["browser_native_preflight"]={"installed_browser_version":version,"baseline_browser_count":len(baseline)}
    need(not baseline,"HOSTED_BROWSER_BASELINE_NOT_EMPTY")
class JobPidList(ctypes.Structure):
    _fields_=[("assigned",wintypes.DWORD),("count",wintypes.DWORD),("pids",ctypes.c_size_t*128)]
class MemoryCounters(ctypes.Structure):
    _fields_=[("cb",wintypes.DWORD),("faults",wintypes.DWORD)]+[(x,ctypes.c_size_t) for x in ("peak_ws","ws","peak_paged","paged","peak_nonpaged","nonpaged","pagefile","peak_pagefile","private")]
def job_pids(job):
    v=JobPidList();need(ctypes.sizeof(v)==1032,"RESOURCE_JOB_ABI")
    job.api.check(job.api.QueryInformationJobObject(job.handle,3,ctypes.byref(v),ctypes.sizeof(v),None),"RESOURCE_JOB_IDS")
    need(1<=v.count==v.assigned<=128,"RESOURCE_JOB_COUNT")
    ids={int(x) for x in v.pids[:v.count]}
    need(len(ids)==v.count and job.pid in ids,"RESOURCE_JOB_IDENTITY")
    return ids
def resource_sample(job,sp,chrome,driver,label):
    deadline()
    need(sp.poll() is None,"RESOURCE_SERVER_EXIT")
    job.browser_pids(chrome,driver)
    a=job.api;k=ctypes.WinDLL("kernel32",use_last_error=True)
    H=wintypes.HANDLE;D=wintypes.DWORD;B=wintypes.BOOL;FT=wintypes.FILETIME
    times=k.GetProcessTimes;times.argtypes=[H,*([ctypes.POINTER(FT)]*4)];times.restype=B
    mem=k.K32GetProcessMemoryInfo;mem.argtypes=[H,ctypes.POINTER(MemoryCounters),D];mem.restype=B
    need(ctypes.sizeof(MemoryCounters)==80,"RESOURCE_MEMORY_ABI")
    def read(handle):
        ft=[FT() for _ in range(4)]
        a.check(times(handle,*[ctypes.byref(x) for x in ft]),"RESOURCE_PROCESS_TIMES")
        v=MemoryCounters();v.cb=ctypes.sizeof(v)
        a.check(mem(handle,ctypes.byref(v),v.cb),"RESOURCE_PROCESS_MEMORY")
        units=lambda f:(int(f.dwHighDateTime)<<32)|int(f.dwLowDateTime)
        return {"cpu_seconds":(units(ft[2])+units(ft[3]))/10000000,"working_set":int(v.ws),"private_bytes":int(v.private)}
    began=time.monotonic();grouped={}
    def append(family,row):
        g=grouped.setdefault(family,{"processes":0,"cpu_seconds":0,"working_set":0,"private_bytes":0})
        g["processes"]+=1
        for key in row:g[key]+=row[key]
    # The live CPython Windows subprocess handle belongs to the server we launched.
    append("server",read(int(sp._handle)))
    ids=job_pids(job)
    for pid in sorted(ids):
        p=a.OpenProcess(0x1000,False,pid);a.check(p,"RESOURCE_PROCESS_OPEN")
        try:
            need(a.member(p,job.handle),"RESOURCE_MEMBERSHIP")
            append("driver" if pid==job.pid else "browser_tree",read(p))
        finally:a.CloseHandle(p)
    need(job_pids(job)==ids and sp.poll() is None and set(grouped)=={"server","driver","browser_tree"} and time.monotonic()-began<=5,"RESOURCE_SNAPSHOT_CHANGED_OR_DEADLINE")
    R.setdefault("resource_samples",[]).append({"label":label,"families":grouped,"sample_seconds":round(time.monotonic()-began,6),"source":"native_job_process_list_and_Win32_times_memory"})
def foreground_ready(wd,job,chrome,driver,origin):
    need(wd.session("GET","/url")==origin,"EXACT_BROWSER_ORIGIN")
    began=time.monotonic();until=began+15
    old=wd.opener;wd.opener=BoundedOpener(old,until)
    trace=[];clicked=False;consecutive=0
    try:
        while time.monotonic()<until:
            pids=job.browser_pids(chrome,driver)
            before=native_window(pids)
            state=wd.state()
            after=native_window(pids)
            if state is None:
                time.sleep(.1);continue
            need(isinstance(state,dict) and not state.get("errors"),"BROWSER_ASSERTION")
            need(type(state.get("focused")) is bool and state.get("visible") in ("visible","hidden","prerender"),"FOREGROUND_SHAPE")
            os_focus=before["foreground"] and after["foreground"]
            trace.append({"elapsed_seconds":round(time.monotonic()-began,6),"visible":state["visible"],"focused":state["focused"],"owned_os_foreground":os_focus,"version_ready":state.get("version")=="10.0.11"})
            if os_focus and state["visible"]=="visible" and state["focused"] and state.get("version")=="10.0.11":
                consecutive+=1
                if consecutive>=2 and time.monotonic()<=until:return state
            else:consecutive=0
            if os_focus and state["visible"]=="visible" and not state["focused"] and not clicked:
                key=wd.element("user")
                need(native_window(job.browser_pids(chrome,driver))["foreground"],"FOREGROUND_LOST_BEFORE_CLICK")
                clicked=True
                wd.session("POST","/element/"+key+"/click",{})
            time.sleep(min(.25,max(0,until-time.monotonic())))
        raise Hold("FOREGROUND_READINESS_NOT_ESTABLISHED")
    finally:
        wd.opener=old
        R["foreground_readiness"]={"samples":trace,"ordinary_click_issued":clicked,"elapsed_seconds":round(time.monotonic()-began,6)}

def audit():
    need(sys.platform=="win32" and os.environ.get("GITHUB_ACTIONS")=="true"
         and os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted" and os.environ.get("RUNNER_OS")=="Windows"
         and os.environ.get("RUNNER_ARCH")=="X64" and os.environ.get("GITHUB_REPOSITORY")=="Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch"
         and os.environ.get("GITHUB_EVENT_NAME")=="push" and R["run_attempt"]=="1"
         and os.environ.get("GITHUB_REF")==BRANCH and os.environ.get("LAP_PUBLIC_PILOT")=="true"
         and os.environ.get("LAP_D142_PILOT_C4_APPROVAL")==OP,"APPROVAL_RUNNER_GATE")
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
        sample(root);need(time.monotonic()-start<400,"PILOT_RUNTIME_DEADLINE");need(sout.stat().st_size<=M,"SERVER_OUTPUT_CAP");time.sleep(.05)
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
            wd=Driver(port,root,start,diagnostics)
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
            phase("joint_load")
            wd.click("start","start")
            wd.wait(lambda s:s["seq"]>=12 and s["assets"]==150)
            for i in range(3):wd.click("filter","filter");wd.click("asset-2","select")
            phase("t1_steps")
            wd.click("pause","pause")
            for i in range(15):wd.click("step","step")
            # Actual disconnect/catch-up with the producer running.
            phase("disconnect_recovery")
            wd.click("slow","slow");wd.wait(lambda s:not s["pumping"]);a=wd.click("disconnect","disconnect")["cursor"]
            until=time.monotonic()+3
            while time.monotonic()<until:tick()
            b=wd.click("reconnect","reconnect")["cursor"];need(b>a,"MISSED_FACT_RECOVERY")
            wd.click("resume","resume")
            R["disconnect_cursor"]={"before":a,"after":b}
            # Force a real cursor gap larger than the bounded notice buffer.
            phase("slow_consumer")
            before=wd.click("slow","slow")["resyncs"]
            for i in range(10):wd.click("filter","filter");wd.click("asset-2","select")
            slowState=wd.wait(lambda s:s["queued_cursor"]-s["cursor"]>64,50)
            R["slow_gap"]={"from":slowState["cursor"],"to":slowState["queued_cursor"],"buffer":slowState["buffer"]}
            resource_sample(dp,sp,chrome,driver,"slow_consumer")
            wd.click("resume","resume");wd.wait(lambda s:s["resyncs"]>before and s["cursor"]>=slowState["queued_cursor"],20)
            phase("final_browser_oracle")
            wd.click("resync","resync")
            state=wd.wait(lambda s:s["complete"] and s["seq"]==1020 and s["cursor"]==170 and s["assets"]==150,60)
            need(state["auth"] and state["anonymous"]==1 and state["denials"]==1 and state["csrf_denied"]==1 and state["pause_verified"]==1 and state["t1steps"]==15 and state["races"]>0 and state["resyncs"]>=3 and state["overflow"]>0 and state["received"]>0 and state["applied"]>0 and state["interaction"]["count"]>=26 and state["interaction"]["p95"]<=500 and state["updates"]["count"]>0 and state["updates"]["p95"]<=2000 and state["frame_dropped"]==0 and all(x=="visible" for x in state["visibility"]),"BROWSER_FUNCTIONAL_OR_METRIC_HOLD")
            R["browser_result"]=state
            resource_sample(dp,sp,chrome,driver,"final_live")
            phase("browser_session_close")
            wd.session("DELETE","");wd.sid=None
            phase("server_final_oracle")
            sp.stdin.write(b"STOP\n");sp.stdin.flush();sp.stdin.close()
            while sp.poll() is None:tick()
            s=process_receipt(sp,sout,"server_process")
            j=s["joint"];t1=s["t1"];con=s["continuation"]
            need(sp.returncode==0 and s["status"]=="PASS" and s["loaded_native_sha256"]==MANIFEST["native_sha256"] and s["pulse_count"]>0 and j["warm_wall_seconds"]>=5 and j["measured_wall_seconds"]>=80 and j["warm_batches"]==60 and j["measured_batches"]==960 and j["measured_samples"]==144000 and j["cursor"]==170 and j["seq"]==1020 and j["latest_rows"]==150 and j["retained_rows"]==1800 and j["digest"]==j["restored_digest"] and con["original_digest"]==con["restored_digest"] and con["seq"]==1026 and con["cursor"]==171 and con["backup_sha256"]==j["backup_sha256"] and t1["facts"]==13 and t1["steps"]==15 and t1["digest"]==t1["independent_digest"],"SERVER_JOINT_ORACLE")
            R["status"]="S10_PILOT_REVIEW_REQUIRED"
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
        if not(R["process_cleanup"] and remaining==0 and R["runtime_seconds"]<=420 and not errors):
            R["cleanup_hold"]=True
            if "primary_failure" not in R:raise Hold("PILOT_CLEANUP")
        else:R["cleanup_hold"]=False


# Reuse the exact original package/build/security/oracle implementation and shared receipt.
# Only the entry gate, native browser preflight and runtime are replaced.
if __name__=="__main__":
    h.audit=audit;h.browser_native_preflight=browser_native_preflight;h.runtime=runtime
    try:h.main()
    except Exception as e:
        R["status"]="HELD";R["error"]=str(e) if isinstance(e,Hold) else type(e).__name__
    finally:
        R.setdefault("cleanup",True)
        R["elapsed_seconds"]=round(time.monotonic()-START,6)
        R["finished_utc"]=dt.datetime.now(dt.timezone.utc).isoformat()
        print("LAP_D142_S10_PILOT_C4_RECEIPT "+json.dumps(R,separators=(",",":"),ensure_ascii=True),flush=True)
    sys.exit(0 if R["status"]=="S10_PILOT_REVIEW_REQUIRED" and R["cleanup"] else 1)
