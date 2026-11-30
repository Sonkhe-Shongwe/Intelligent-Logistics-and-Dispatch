"""D-142 browser-only diagnostic; no application build, downloads or external navigation."""
import json, os, pathlib, re, shutil, socket, subprocess, sys, tempfile, time
import s10_d142_pilot_c3_ci as h
OP="LAP-P013-BROWSER-DIAG-D142-20261130"
BRANCH="refs/heads/qa/p0-13-browser-diag-d142-20261130"
R={"operation_id":OP,"run_id":os.environ.get("GITHUB_RUN_ID"),"run_attempt":os.environ.get("GITHUB_RUN_ATTEMPT"),"activation_sha":os.environ.get("GITHUB_SHA"),"status":"HELD","lanes":[],"external_requests_issued":0,"application_build":False,"artifact_upload":False,"persistent_cache":False}
def need(ok,msg):h.need(ok,msg)
def run_lane(root,chrome,driver,mode):
    row={"mode":mode,"status":"HELD"};R["lanes"].append(row)
    work=root/mode;work.mkdir();profile=work/"profile";profile.mkdir()
    env=h.native_query_env(h.clean_env(work),profile)
    need(h.profile_count(env)=={"matching":0,"unknown":0},"PROFILE_BASELINE")
    p=wd=diag=None;start=time.monotonic();errors=[]
    h.R.pop("driver_session_http_error",None)
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as sock:
            sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
        p=subprocess.Popen([str(driver),"--port="+str(port),"--allowed-ips=127.0.0.1","--log-level=WARNING"],cwd=work,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        diag=h.DriverDiagnostics(p.stdout)
        wd=h.Driver(port,root,start,diag)
        until=time.monotonic()+15
        while True:
            need(p.poll() is None and time.monotonic()<until,"DRIVER_READY")
            try:
                if wd.request("GET","/status").get("ready"):break
            except (OSError,h.urllib.error.URLError):pass
            except h.Hold as e:
                if str(e)!="DRIVER_TIMEOUT_STATUS":raise
            time.sleep(.1)
        row["driver_ready"]=True
        args=["--user-data-dir="+str(profile),"--window-size=1366,768","--no-first-run","--no-default-browser-check","--disable-background-networking","--disable-default-apps","--disable-component-update","--disable-sync","--proxy-server=direct://","--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"]
        args.append("--remote-debugging-port=0" if mode=="native_port" else "--remote-debugging-pipe")
        caps=wd.request("POST","/session",{"capabilities":{"alwaysMatch":{"browserName":"chrome","acceptInsecureCerts":False,"goog:chromeOptions":{"binary":str(chrome),"args":args,"excludeSwitches":["enable-logging"],"prefs":{"credentials_enable_service":False,"profile.password_manager_enabled":False}}}}})
        wd.sid=caps["sessionId"];need(re.fullmatch(r"[A-Za-z0-9-]+",wd.sid),"SESSION_ID")
        c=caps["capabilities"];bv=c["browserVersion"];dv=c["chrome"]["chromedriverVersion"].split(" ")[0]
        need(c["browserName"]=="chrome" and c["acceptInsecureCerts"] is False and bv==R["installed_browser_version"] and dv==R["driver_version"],"CAPABILITY_IDENTITY")
        row["session_created"]=True;row["browser_version"]=bv;row["driver_version"]=dv
        wd.session("POST","/url",{"url":"about:blank"})
        need(wd.session("GET","/url")=="about:blank","LOCAL_BLANK_ONLY")
        state=wd.session("POST","/execute/sync",{"script":"return {visible:document.visibilityState,focused:document.hasFocus()};","args":[]})
        need(set(state)=={"visible","focused"} and state["visible"] in ("visible","hidden","prerender") and type(state["focused"]) is bool,"FOREGROUND_SHAPE")
        row["foreground"]=state
        need(state=={"visible":"visible","focused":True},"FOREGROUND_UNAVAILABLE")
        row["status"]="FOREGROUND_DIAGNOSTIC_PASS"
    except Exception as e:
        row["error"]=h.safe_error(e)
        if "driver_session_http_error" in h.R:row["http_error"]=h.R["driver_session_http_error"]
    finally:
        if wd is not None and wd.sid is not None:
            try:wd.session("DELETE","")
            except Exception as e:errors.append({"step":"session_delete","error":h.safe_error(e)})
        try:h.driver_cleanup(p)
        except Exception as e:errors.append({"step":"driver_cleanup","error":h.safe_error(e)})
        if diag:
            row["diagnostics"]=diag.finish()
            if diag.overflow or diag.error or diag.thread.is_alive():errors.append({"step":"diagnostic_reader","error":"HOLD"})
        try:row["profile_cleanup"]=h.profile_count(env)
        except Exception as e:errors.append({"step":"profile_query","error":h.safe_error(e)})
        row["process_stopped"]=p is None or p.poll() is not None
        row["cleanup_errors"]=errors;row["elapsed_seconds"]=round(time.monotonic()-start,6)
        row["cleanup_verified"]=row["process_stopped"] and row.get("profile_cleanup")=={"matching":0,"unknown":0} and not errors
    need(row["cleanup_verified"],"LANE_CLEANUP_HOLD")
    # No second launch if actual session exists but is not foreground.
    if row.get("session_created") and row.get("error")=="FOREGROUND_UNAVAILABLE":raise h.Hold("HOSTED_FOREGROUND_UNAVAILABLE")
def main():
    need(sys.platform=="win32" and os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted" and os.environ.get("RUNNER_OS")=="Windows" and os.environ.get("RUNNER_ARCH")=="X64" and os.environ.get("GITHUB_REPOSITORY")=="Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch" and os.environ.get("GITHUB_EVENT_NAME")=="push" and R["run_attempt"]=="1" and os.environ.get("GITHUB_REF")==BRANCH and os.environ.get("LAP_PUBLIC_PILOT")=="true" and os.environ.get("LAP_D142_BROWSER_DIAG_APPROVAL")==OP,"APPROVAL_RUNNER_GATE")
    need(shutil.disk_usage(os.environ["RUNNER_TEMP"]).free>=2*1024**3,"SCRATCH_MINIMUM")
    h.desktop_preflight();R["desktop_preflight"]=h.R["desktop_preflight"]
    root=None
    try:
        with tempfile.TemporaryDirectory(prefix="lap-d142-browser-diag-",dir=os.environ["RUNNER_TEMP"]) as tmp:
            root=pathlib.Path(tmp);h.SAMPLE_ROOT=root
            check=root/"preflight";check.mkdir();env=h.clean_env(check);q=h.native_query_env(env,check/"profile")
            chrome=pathlib.Path(os.environ["ProgramFiles"])/"Google"/"Chrome"/"Application"/"chrome.exe"
            driver=pathlib.Path(os.environ["CHROMEWEBDRIVER"])/"chromedriver.exe"
            need(chrome.is_file() and driver.is_file(),"PREINSTALLED_TOOLS");h.no_link(chrome);h.no_link(driver)
            q["LAP_CHROME"]=str(chrome)
            bv=h.native_shell(q,"$ErrorActionPreference='Stop'; (Get-Item -LiteralPath $env:LAP_CHROME).VersionInfo.ProductVersion",20)
            dv=h.command(str(driver),["--version"],check,env,"driver_version",15).strip()
            match=re.fullmatch(r"ChromeDriver ([0-9.]+)(?: .*)?",dv)
            need(re.fullmatch(r"[0-9]+(?:\.[0-9]+){3}",bv) and match and bv.split(".")[:3]==match[1].split(".")[:3],"BROWSER_DRIVER_BUILD_MATCH")
            R.update(installed_browser_version=bv,driver_version=match[1],browser_sha256=h.file_digest(chrome),driver_sha256=h.file_digest(driver))
            run_lane(root,chrome,driver,"native_port")
            need(time.monotonic()-h.START<135,"SECOND_LANE_BUDGET")
            run_lane(root,chrome,driver,"native_pipe")
            R["status"]="DIAGNOSTIC_REVIEW_REQUIRED"
    finally:
        h.SAMPLE_ROOT=None;R["cleanup"]=root is None or not root.exists();R["peak_sampled_temp_bytes"]=h.R["peak_observed_temporary_bytes"]
if __name__=="__main__":
    try:main()
    except Exception as e:R["status"]="HELD";R["error"]=h.safe_error(e)
    finally:
        R["elapsed_seconds"]=round(time.monotonic()-h.START,6)
        print("LAP_D142_BROWSER_DIAG_RECEIPT "+json.dumps(R,separators=(",",":"),ensure_ascii=True),flush=True)
    sys.exit(0 if R["status"]=="DIAGNOSTIC_REVIEW_REQUIRED" and R.get("cleanup") and any(x["status"]=="FOREGROUND_DIAGNOSTIC_PASS" for x in R["lanes"]) else 1)
