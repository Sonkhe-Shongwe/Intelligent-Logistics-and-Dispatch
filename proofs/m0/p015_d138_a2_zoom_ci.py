"""D-138 A2 actual browser zoom closure; no build, downloads or external navigation."""
import ctypes, json, os, pathlib, re, shutil, socket, subprocess, sys, tempfile, time
from ctypes import wintypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
import s10_d142_pilot_c3_ci as h
from s10_d142_native_job import Native, OwnedJob, FileDiagnostics
OP="LAP-P015-A2-ZOOM-C4-D143-20261130"
BRANCH="refs/heads/qa/p0-15-a2-zoom-c4-d143-20261130"
R={"operation_id":OP,"run_id":os.environ.get("GITHUB_RUN_ID"),"run_attempt":os.environ.get("GITHUB_RUN_ATTEMPT"),"activation_sha":os.environ.get("GITHUB_SHA"),"status":"HELD","lanes":[],"external_requests_issued":0,"application_build":False,"artifact_upload":False,"persistent_cache":False}
def need(ok,msg):h.need(ok,msg)
R["trace"]=[]
def phase(name):
    R["phase"]=name;R["trace"].append({"phase":name,"elapsed_seconds":round(time.monotonic()-h.START,6)})
def step(name,fn):
    phase(name);started=time.monotonic()
    try:
        value=fn()
        R["trace"][-1].update(status="PASS",duration_seconds=round(time.monotonic()-started,6))
        return value
    except Exception as e:
        R["trace"][-1].update(status="HELD",duration_seconds=round(time.monotonic()-started,6),error=h.safe_error(e))
        raise
def native_version(chrome,env):
    # Bounded child reads the local PE version resource, without a shell or browser launch.
    script=r"""import ctypes,sys
from ctypes import wintypes as w
v=ctypes.WinDLL('version',use_last_error=True)
v.GetFileVersionInfoSizeW.argtypes=[w.LPCWSTR,ctypes.POINTER(w.DWORD)]
v.GetFileVersionInfoSizeW.restype=w.DWORD
v.GetFileVersionInfoW.argtypes=[w.LPCWSTR,w.DWORD,w.DWORD,ctypes.c_void_p]
v.GetFileVersionInfoW.restype=w.BOOL
v.VerQueryValueW.argtypes=[ctypes.c_void_p,w.LPCWSTR,ctypes.POINTER(ctypes.c_void_p),ctypes.POINTER(w.UINT)]
v.VerQueryValueW.restype=w.BOOL
handle=w.DWORD();size=v.GetFileVersionInfoSizeW(sys.argv[1],ctypes.byref(handle))
if not 52<=size<=1048576:sys.exit(2)
buf=ctypes.create_string_buffer(size)
if not v.GetFileVersionInfoW(sys.argv[1],0,size,buf):sys.exit(3)
ptr=ctypes.c_void_p();length=w.UINT()
if not v.VerQueryValueW(buf,'\\',ctypes.byref(ptr),ctypes.byref(length)) or not ptr.value or length.value<52:sys.exit(4)
row=ctypes.cast(ptr,ctypes.POINTER(w.DWORD*13)).contents
if row[0]!=0xFEEF04BD:sys.exit(5)
print('.'.join(map(str,(row[4]>>16,row[4]&65535,row[5]>>16,row[5]&65535))))
"""
    p=subprocess.run([sys.executable,"-B","-c",script,str(chrome)],env=env,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=10,check=False)
    need(p.returncode==0 and len(p.stdout)<=128,"NATIVE_FILE_VERSION")
    version=p.stdout.decode("ascii").strip()
    need(re.fullmatch(r"[0-9]+(?:\.[0-9]+){3}",version) is not None,"NATIVE_VERSION_SHAPE")
    return version
def owned_window(pid):
    u=ctypes.WinDLL("user32",use_last_error=True)
    callback=ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
    u.EnumWindows.argtypes=[callback,wintypes.LPARAM];u.EnumWindows.restype=wintypes.BOOL
    u.GetWindowThreadProcessId.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.DWORD)];u.GetWindowThreadProcessId.restype=wintypes.DWORD
    u.IsWindowVisible.argtypes=[wintypes.HWND];u.IsWindowVisible.restype=wintypes.BOOL
    u.GetForegroundWindow.restype=wintypes.HWND
    u.GetClassNameW.argtypes=[wintypes.HWND,wintypes.LPWSTR,ctypes.c_int];u.GetClassNameW.restype=ctypes.c_int
    state={"owned_visible_chrome_windows":0,"owned_foreground_chrome_window":False}
    foreground=u.GetForegroundWindow()
    @callback
    def visit(hwnd,unused):
        owner=wintypes.DWORD();u.GetWindowThreadProcessId(hwnd,ctypes.byref(owner))
        if owner.value==pid and u.IsWindowVisible(hwnd):
            name=ctypes.create_unicode_buffer(128)
            if u.GetClassNameW(hwnd,name,128) and name.value.startswith("Chrome_WidgetWin_"):
                state["owned_visible_chrome_windows"]+=1
                if hwnd==foreground:state["owned_foreground_chrome_window"]=True
        return True
    need(u.EnumWindows(visit,0),"ENUM_WINDOWS")
    return state
def chrome_args(profile):
    return ["--user-data-dir="+str(profile),"--window-size=1366,768","--no-first-run","--no-default-browser-check","--disable-background-networking","--disable-default-apps","--disable-component-update","--disable-sync","--proxy-server=direct://","--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"]
def native_window(pids):
    states=[owned_window(pid) for pid in pids]
    return {"count":sum(s["owned_visible_chrome_windows"] for s in states),"foreground":any(s["owned_foreground_chrome_window"] for s in states)}
PAGE=(pathlib.Path(__file__).resolve().parents[2]/"docs/engineering/m0/design_d138_prototype.html").read_bytes()
class LocalPage(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_GET(self):
        if self.path!="/design":
            self.send_response(404);self.send_header("Content-Length","0");self.end_headers();return
        self.send_response(200)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Content-Security-Policy","default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; form-action 'none'; base-uri 'none'; frame-ancestors 'none'; connect-src 'none'")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length",str(len(PAGE)));self.end_headers();self.wfile.write(PAGE)
class BoundedOpener:
    def __init__(self,base,until):self.base=base;self.until=until
    def open(self,req,timeout):
        remaining=self.until-time.monotonic()
        need(remaining>0,"FOCUS_READINESS_DEADLINE")
        return self.base.open(req,timeout=min(timeout,remaining,2))
def observation(wd,pids,origin,started):
    before=native_window(pids)
    state=wd.session("POST","/execute/sync",{"script":"return {visible:document.visibilityState,focused:document.hasFocus(),active:document.activeElement?document.activeElement.tagName:'NONE',probe:!!document.getElementById('probe')&&document.activeElement===document.getElementById('probe'),local:location.href===arguments[0]};","args":[origin]})
    after=native_window(pids)
    need(set(state)=={"visible","focused","active","probe","local"} and state["visible"] in ("visible","hidden","prerender") and all(type(state[k]) is bool for k in ("focused","probe","local")) and isinstance(state["active"],str),"FOCUS_STATE_SHAPE")
    need(state["local"],"LOCAL_PAGE_IDENTITY")
    active=state["active"] if state["active"] in ("BODY","HTML","INPUT","BUTTON","NONE") else "OTHER"
    return {"elapsed_seconds":round(time.monotonic()-started,6),"visible":state["visible"],"focused":state["focused"],"active_category":active,"probe_focused":state["probe"],"owned_os_foreground":before["foreground"] and after["foreground"],"owned_visible_windows":min(before["count"],after["count"])}


class DisplayMode(ctypes.Structure):
    # Public DEVMODEW display branch, not private driver data.
    _fields_=[("device",wintypes.WCHAR*32),("spec",wintypes.WORD),("driver",wintypes.WORD),
      ("size",wintypes.WORD),("extra",wintypes.WORD),("fields",wintypes.DWORD),
      ("x",wintypes.LONG),("y",wintypes.LONG),("orientation",wintypes.DWORD),("fixed",wintypes.DWORD),
      ("printer",wintypes.SHORT*5),("form",wintypes.WCHAR*32),("logpixels",wintypes.WORD),
      ("bpp",wintypes.DWORD),("width",wintypes.DWORD),("height",wintypes.DWORD),
      ("flags",wintypes.DWORD),("frequency",wintypes.DWORD),("tail",wintypes.DWORD*8)]
class Display:
    def __init__(self):
        need(ctypes.sizeof(DisplayMode)==220 and DisplayMode.width.offset==172 and DisplayMode.height.offset==176,"DEVMODE_ABI")
        self.u=ctypes.WinDLL("user32",use_last_error=True)
        self.u.EnumDisplaySettingsW.argtypes=[wintypes.LPCWSTR,wintypes.DWORD,ctypes.POINTER(DisplayMode)]
        self.u.EnumDisplaySettingsW.restype=wintypes.BOOL
        self.u.ChangeDisplaySettingsW.argtypes=[ctypes.POINTER(DisplayMode),wintypes.DWORD]
        self.u.ChangeDisplaySettingsW.restype=wintypes.LONG
        self.u.GetSystemMetrics.argtypes=[ctypes.c_int];self.u.GetSystemMetrics.restype=ctypes.c_int
        self.u.SystemParametersInfoW.argtypes=[wintypes.UINT,wintypes.UINT,ctypes.c_void_p,wintypes.UINT]
        self.u.SystemParametersInfoW.restype=wintypes.BOOL
        self.original=self.mode(0xffffffff);need(self.original is not None,"CURRENT_DISPLAY_MODE")
        self.changed=False
    def mode(self,i):
        m=DisplayMode();m.size=ctypes.sizeof(m);m.extra=0
        if not self.u.EnumDisplaySettingsW(None,i,ctypes.byref(m)):return None
        need(m.size==220 and m.extra==0 and m.width>0 and m.height>0,"DISPLAY_MODE_SHAPE")
        return m
    @staticmethod
    def info(m):
        return {k:int(getattr(m,k)) for k in ("width","height","bpp","frequency","orientation","flags","fields","x","y")}
    def snapshot(self):
        rect=wintypes.RECT()
        need(self.u.SystemParametersInfoW(0x30,0,ctypes.byref(rect),0),"DISPLAY_WORKAREA")
        m=self.mode(0xffffffff);need(m is not None,"CURRENT_DISPLAY_MODE")
        return {"mode":self.info(m),"screen_system_metrics":[self.u.GetSystemMetrics(0),self.u.GetSystemMetrics(1)],"workarea":[rect.left,rect.top,rect.right,rect.bottom],"monitor_count":self.u.GetSystemMetrics(80)}
    def prepare(self):
        R["display"]={"before":self.snapshot(),"modes":[],"change_attempted":False,"restored":False}
        d=R["display"]
        choices=[]
        for i in range(256):
            m=self.mode(i)
            if m is None:break
            d["modes"].append(self.info(m))
            if m.bpp==self.original.bpp and m.orientation==self.original.orientation and m.flags==self.original.flags and m.frequency==self.original.frequency and 1920<=m.width<=2560 and 1080<=m.height<=1600 and (m.fields&0x00180000)==0x00180000:
                choices.append(m)
        else:raise h.Hold("DISPLAY_MODE_ENUMERATION_CAP")
        if d["before"]["monitor_count"]!=1:
            d["decision"]="NO_CHANGE_MULTIMONITOR";return
        if self.original.width>=1940 and self.original.height>=1240:
            d["decision"]="CURRENT_MODE_SUFFICIENT_CANDIDATE";return
        if not choices:
            d["decision"]="NO_SUPPORTED_TARGET_MODE";return
        # Prefer room for browser chrome, then largest available width; preserve refresh/colour/orientation.
        m=sorted(choices,key=lambda x:(not(x.width>=1940 and x.height>=1240),-x.width,-x.height))[0]
        d["selected"]=self.info(m)
        if self.info(m)==self.info(self.original):
            d["decision"]="CURRENT_MODE_ALREADY_SELECTED";return
        test=self.u.ChangeDisplaySettingsW(ctypes.byref(m),2);d["cds_test"]=test
        if test!=0:
            d["decision"]="SUPPORTED_MODE_TEST_REJECTED";return
        # Zero flags is dynamic, no registry writes. Mark attempt before call, restore even if later checks fail.
        d["change_attempted"]=True;self.changed=True
        result=self.u.ChangeDisplaySettingsW(ctypes.byref(m),0);d["change_result"]=result
        if result!=0:
            d["decision"]="TEMPORARY_CHANGE_REJECTED";return
        time.sleep(1);d["after_change"]=self.snapshot()
        d["decision"]="TEMPORARY_MODE_APPLIED"
        need(d["after_change"]["mode"]["width"]==m.width and d["after_change"]["mode"]["height"]==m.height,"DISPLAY_CHANGE_NOT_CONFIRMED")
    def restore(self):
        d=R.get("display")
        if d is None:return
        if self.changed:
            # Restore exact original enumerated mode, not guessed registry defaults.
            d["restore_result"]=self.u.ChangeDisplaySettingsW(ctypes.byref(self.original),0)
            time.sleep(.5)
        d["after_cleanup"]=self.snapshot()
        d["restored"]=(d["after_cleanup"]["mode"]==d["before"]["mode"] and d["after_cleanup"]["monitor_count"]==d["before"]["monitor_count"] and (not self.changed or d["restore_result"]==0))
        need(d["restored"],"DISPLAY_RESTORE_HOLD")

def native_shortcut(pids,key):
    # Browser chrome keyboard input, not DOM events, CSS zoom or device emulation.
    need(native_window(pids)["foreground"],"OWNED_FOREGROUND_BEFORE_KEY")
    u=ctypes.WinDLL("user32",use_last_error=True)
    u.keybd_event.argtypes=[wintypes.BYTE,wintypes.BYTE,wintypes.DWORD,ctypes.c_size_t]
    u.keybd_event.restype=None
    u.keybd_event(0x11,0,0,0)
    try:
        u.keybd_event(key,0,0,0)
        u.keybd_event(key,0,2,0)
    finally:u.keybd_event(0x11,0,2,0)
    time.sleep(.35)
    need(native_window(pids)["foreground"],"OWNED_FOREGROUND_AFTER_KEY")
def metrics(wd,origin):
    out=wd.session("POST","/execute/sync",{"script":"""const d=document.documentElement,b=document.body,v=visualViewport; const shown=[...document.querySelectorAll('.section')].filter(x=>!x.hidden); const nav=[...document.querySelectorAll('nav button')]; const visibleButtons=[...document.querySelectorAll('button:not(:disabled)')].filter(x=>x.getClientRects().length); const bad=visibleButtons.filter(x=>{const r=x.getBoundingClientRect();return r.left< -2||r.right>d.clientWidth+2||r.width<=0||r.height<=0}); return {local:location.href===arguments[0],title:document.title,visible:document.visibilityState,focused:document.hasFocus(),dpr:devicePixelRatio,inner:[innerWidth,innerHeight],outer:[outerWidth,outerHeight],viewport_scale:v.scale,client:[d.clientWidth,d.clientHeight],scroll:[Math.max(d.scrollWidth,b.scrollWidth),Math.max(d.scrollHeight,b.scrollHeight)],screen:shown.length===1?shown[0].id:null,theme:b.classList.contains('cool')?'cool':'warm',nav_selected:nav.filter(x=>x.getAttribute('aria-pressed')==='true').map(x=>x.dataset.screen),theme_selected:[...document.querySelectorAll('#warm,#cool')].filter(x=>x.getAttribute('aria-pressed')==='true').map(x=>x.id),bad_buttons:bad.length,button_count:visibleButtons.length,scroll_regions:[...document.querySelectorAll('.table,.schedule')].filter(x=>x.getClientRects().length).map(x=>({width:x.clientWidth,scroll:x.scrollWidth,overflow:getComputedStyle(x).overflowX})),css_zoom:getComputedStyle(d).zoom,body_zoom:getComputedStyle(b).zoom};""","args":[origin]})
    need(out["local"] and out["visible"]=="visible" and out["title"]=="LaPioché Logistique | Design review","EXACT_LOCAL_DESIGN_VISIBLE")
    need(out["dpr"]>0 and out["inner"][0]>0 and abs(out["viewport_scale"]-1)<.01 and out["css_zoom"]=="1" and out["body_zoom"]=="1","NO_PINCH_OR_CSS_ZOOM")
    return out
def click_selector(wd,selector):
    e=wd.session("POST","/element",{"using":"css selector","value":selector})
    key=e.get("element-6066-11e4-a52e-4f735466cecf")
    need(isinstance(key,str) and re.fullmatch(r"[A-Za-z0-9.:-]+",key),"ELEMENT_KEY")
    wd.session("POST","/element/"+key+"/click",{})
def zoom_review(wd,p,chrome,driver,origin,row):
    row["zoom_cases"]=[];row["zoom_steps"]=[];row["viewports"]=[];row["resize_diagnostics"]=[];row["exact_width_holds"]=[]
    pids=lambda:p.browser_pids(chrome,driver)
    # Two requested sizes; actual viewport is recorded and checked, not inferred from setWindowRect.
    for width,height in ((1366,768),(1920,1080)):
        need(time.monotonic()-wd.started<300,"ZOOM_RUNTIME_LIMIT")
        native_shortcut(pids(),0x30)
        # Window rect is real browser resize; no device metrics override.
        base=metrics(wd,origin)
        ow=width+base["outer"][0]-base["inner"][0];oh=height+base["outer"][1]-base["inner"][1]
        requested={"x":0,"y":0,"width":ow,"height":oh}
        returned=wd.session("POST","/window/rect",requested)
        rd={"requested_viewport":[width,height],"baseline":base,"requested_rect":requested,"returned_rect":returned,"samples":[]}
        row["resize_diagnostics"].append(rd)
        last=None
        for attempt in range(8):
            time.sleep(.25)
            observed=metrics(wd,origin)
            geometry=[observed["inner"],observed["outer"],observed["dpr"]]
            rd["samples"].append(geometry)
            if geometry==last:break
            last=geometry
        click_selector(wd,"#warm")
        base=metrics(wd,origin);need(base["focused"] and native_window(pids())["foreground"],"ZOOM_FOREGROUND")
        # The hosted display may clamp height; prior A2 rendered both exact sizes.
        # Do not claim exact dimensions unless measured. Width must be representative and distinct.
        row["viewports"].append({"requested":[width,height],"actual":base["inner"],"outer":base["outer"],"dpr":base["dpr"]})
        exact=abs(base["inner"][0]-width)<=24
        if not exact:row["exact_width_holds"].append({"requested":width,"actual":base["inner"][0]})
        for level in (100,200):
            if level==200:
                for attempt in range(6):
                    current=metrics(wd,origin)
                    if abs(current["dpr"]/base["dpr"]-2)<.025:break
                    need(current["dpr"]/base["dpr"]<2,"ZOOM_OVERSHOOT")
                    native_shortcut(pids(),0x6b)
                    after=metrics(wd,origin)
                    need(after["dpr"]>current["dpr"],"NATIVE_ZOOM_KEY_NO_CHANGE")
                    row["zoom_steps"].append({"requested_width":width,"ratio":after["dpr"]/base["dpr"],"inner":after["inner"],"outer":after["outer"]})
            now=metrics(wd,origin)
            need(abs(now["dpr"]/base["dpr"]-level/100)<.025 and abs(now["inner"][0]*level/100-base["inner"][0])<=4 and abs(now["outer"][0]-base["outer"][0])<=2,"ACTUAL_BROWSER_ZOOM_GEOMETRY")
            for theme in ("warm","cool"):
                click_selector(wd,"#"+theme)
                for screen in ("login","map","dispatch","roster"):
                    click_selector(wd,'nav [data-screen="'+screen+'"]')
                    st=metrics(wd,origin)
                    need(st["focused"] and native_window(pids())["foreground"],"CASE_FOREGROUND")
                    need(st["screen"]==screen and st["theme"]==theme and st["nav_selected"]==[screen] and st["theme_selected"]==[theme],"SCREEN_THEME_SELECTION")
                    need(abs(st["dpr"]/base["dpr"]-level/100)<.025 and st["inner"]==now["inner"],"CASE_ZOOM_CHANGED")
                    row["zoom_cases"].append({"requested_viewport":[width,height],"actual_baseline":base["inner"],"exact_width_gate":exact,"zoom_percent":level,"screen":screen,"theme":theme,"metrics":st})
                    need(st["scroll"][0]<=st["client"][0]+2 and st["bad_buttons"]==0 and st["button_count"]>=6,"ZOOM_LAYOUT_OVERFLOW_OR_CONTROL_CLIPPING")
                    need(all(x["scroll"]<=x["width"]+2 or x["overflow"] in ("auto","scroll") for x in st["scroll_regions"]),"SCROLL_REGION_CLIPPING")
        native_shortcut(pids(),0x30)
        reset=metrics(wd,origin)
        need(abs(reset["dpr"]/base["dpr"]-1)<.025 and abs(reset["inner"][0]-base["inner"][0])<=2,"BROWSER_ZOOM_RESET")
    need(len(row["zoom_cases"])==32,"ALL_ZOOM_CASES")
    need(not row["exact_width_holds"],"REQUESTED_DESKTOP_WIDTH_UNAVAILABLE")

def run_lane(root,chrome,driver,mode):
    row={"mode":mode,"status":"HELD","readiness_samples":[],"ordinary_click_issued":False};R["lanes"].append(row)
    work=root/mode;work.mkdir();profile=work/"profile";profile.mkdir()
    env=h.native_query_env(h.clean_env(work),profile)
    env.pop("PSModulePath",None)
    api=Native()
    baseline=step("native_process_baseline",api.snapshot);row["baseline_browser_count"]=len(baseline)
    need(not baseline,"HOSTED_BROWSER_BASELINE_NOT_EMPTY")
    p=wd=diag=http=thread=None;start=time.monotonic();errors=[]
    h.R.pop("driver_session_http_error",None)
    try:
        phase("local_page_start")
        http=ThreadingHTTPServer(("127.0.0.1",0),LocalPage)
        thread=threading.Thread(target=http.serve_forever,kwargs={"poll_interval":.1},daemon=True);thread.start()
        origin="http://127.0.0.1:"+str(http.server_port)+"/design"
        with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as sock:
            sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
        phase(mode+"_driver_launch")
        p=OwnedJob(api)
        logfile=work/"driver-warning.log";diag=FileDiagnostics(logfile)
        step("native_job_contained_driver_launch",lambda:p.launch(driver,["--port="+str(port),"--allowed-ips=127.0.0.1","--log-level=WARNING","--log-path="+str(logfile)],work,env))
        row["driver_assigned_before_resume"]=True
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
        args=chrome_args(profile)
        args.append("--remote-debugging-port=0")
        phase(mode+"_session_create")
        caps=wd.request("POST","/session",{"capabilities":{"alwaysMatch":{"browserName":"chrome","acceptInsecureCerts":False,"goog:chromeOptions":{"binary":str(chrome),"args":args,"excludeSwitches":["enable-logging"],"prefs":{"credentials_enable_service":False,"profile.password_manager_enabled":False}}}}})
        wd.sid=caps["sessionId"];need(re.fullmatch(r"[A-Za-z0-9-]+",wd.sid),"SESSION_ID")
        c=caps["capabilities"];bv=c["browserVersion"];dv=c["chrome"]["chromedriverVersion"].split(" ")[0]
        need(c["browserName"]=="chrome" and c["acceptInsecureCerts"] is False and bv==R["installed_browser_version"] and dv==R["driver_version"],"CAPABILITY_IDENTITY")
        row["session_created"]=True;row["browser_version"]=bv;row["driver_version"]=dv
        pids=step("native_job_browser_identity",lambda:p.browser_pids(chrome,driver));row["owned_browser_process_count"]=len(pids)
        phase("blank_observation")
        wd.session("POST","/url",{"url":"about:blank"})
        row["blank"]=observation(wd,p.browser_pids(chrome,driver),"about:blank",start)
        phase("local_page_navigation")
        wd.session("POST","/url",{"url":origin})
        need(wd.session("GET","/url")==origin,"LOCAL_PAGE_ONLY")
        phase("foreground_readiness")
        ready_start=time.monotonic();until=ready_start+15
        base=wd.opener;wd.opener=BoundedOpener(base,until);consecutive=0
        try:
            while time.monotonic()<until:
                pids=p.browser_pids(chrome,driver)
                sample=observation(wd,pids,origin,ready_start);row["readiness_samples"].append(sample)
                if sample["owned_os_foreground"] and sample["visible"]=="visible" and sample["focused"]:
                    consecutive+=1
                    if consecutive>=2 and time.monotonic()<=until:
                        row["status"]="FOREGROUND_DIAGNOSTIC_PASS";break
                else:consecutive=0
                if sample["owned_os_foreground"] and sample["visible"]=="visible" and not sample["focused"] and not row["ordinary_click_issued"]:
                    key=wd.element("warm")
                    need(native_window(pids)["foreground"],"FOREGROUND_LOST_BEFORE_CLICK")
                    row["ordinary_click_issued"]=True
                    wd.session("POST","/element/"+key+"/click",{})
                time.sleep(min(.25,max(0,until-time.monotonic())))
        finally:
            wd.opener=base;row["readiness_elapsed_seconds"]=round(time.monotonic()-ready_start,6)
        need(row["status"]=="FOREGROUND_DIAGNOSTIC_PASS","FOREGROUND_READINESS_NOT_ESTABLISHED")
        phase("actual_browser_zoom");zoom_review(wd,p,chrome,driver,origin,row)
        row["status"]="A2_ZOOM_PASS"
    except Exception as e:
        row["error"]=h.safe_error(e);row["primary_failure_phase"]=R.get("phase")
        R["primary_failure"]={"phase":row["primary_failure_phase"],"error":row["error"]}
        if "driver_session_http_error" in h.R:row["http_error"]=h.R["driver_session_http_error"]
    finally:
        phase("cleanup")
        if wd is not None and wd.sid is not None:
            try:wd.session("DELETE","")
            except Exception as e:errors.append({"step":"session_delete","error":h.safe_error(e)})
        try:
            if p is not None:row["native_cleanup"]=step("owned_job_and_independent_cleanup",p.cleanup)
            else:
                first=api.snapshot();time.sleep(.25);second=api.snapshot()
                need(not first and not second,"INDEPENDENT_BROWSER_REMAINS")
                row["native_cleanup"]={"active_job_processes":0,"independent_browser_counts":[len(first),len(second)],"baseline_all_browser_names_zero":True}
        except Exception as e:errors.append({"step":"native_cleanup","error":h.safe_error(e)})
        if diag and diag.path.exists():
            try:row["diagnostics"]=diag.finish()
            except Exception as e:errors.append({"step":"diagnostic_log","error":h.safe_error(e)})
        if http is not None:
            try:
                if thread is not None and thread.is_alive():http.shutdown();thread.join(timeout=3)
                http.server_close()
                if thread is not None and thread.is_alive():errors.append({"step":"local_page_cleanup","error":"HOLD"})
            except Exception as e:errors.append({"step":"local_page_cleanup","error":h.safe_error(e)})
        row["process_stopped"]=row.get("native_cleanup",{}).get("active_job_processes")==0
        row["cleanup_errors"]=errors;row["elapsed_seconds"]=round(time.monotonic()-start,6)
        row["cleanup_verified"]=row["process_stopped"] and row.get("native_cleanup",{}).get("independent_browser_counts")==[0,0] and not errors
    need(row["cleanup_verified"],"LANE_CLEANUP_HOLD")
    need(row["status"]=="A2_ZOOM_PASS",row.get("error","ZOOM_NOT_ESTABLISHED"))
def main():
    need(sys.platform=="win32" and os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted" and os.environ.get("RUNNER_OS")=="Windows" and os.environ.get("RUNNER_ARCH")=="X64" and os.environ.get("GITHUB_REPOSITORY")=="Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch" and os.environ.get("GITHUB_EVENT_NAME")=="push" and R["run_attempt"]=="1" and os.environ.get("GITHUB_REF")==BRANCH and os.environ.get("LAP_PUBLIC_PILOT")=="true" and os.environ.get("LAP_D143_A2_ZOOM_C4_APPROVAL")==OP,"APPROVAL_RUNNER_GATE")
    need(shutil.disk_usage(os.environ["RUNNER_TEMP"]).free>=2*1024**3,"SCRATCH_MINIMUM")
    need(h.hashlib.sha256(PAGE).hexdigest()=="4f83d8961cfa64d2b3cd4c613d8d3744f930fe373784b6121f3848313b8ac48e","EXACT_DESIGN_HASH")
    R["prototype_sha256"]=h.hashlib.sha256(PAGE).hexdigest();step("desktop_preflight",h.desktop_preflight);R["desktop_preflight"]=h.R["desktop_preflight"]
    root=None
    try:
        with tempfile.TemporaryDirectory(prefix="lap-d138-a2-zoom-",dir=os.environ["RUNNER_TEMP"]) as tmp:
            root=pathlib.Path(tmp);h.SAMPLE_ROOT=root
            phase("preflight_paths");check=root/"preflight";check.mkdir();env=h.clean_env(check)
            chrome=pathlib.Path(os.environ["ProgramFiles"])/"Google"/"Chrome"/"Application"/"chrome.exe"
            driver=pathlib.Path(os.environ["CHROMEWEBDRIVER"])/"chromedriver.exe"
            need(chrome.is_file() and driver.is_file(),"PREINSTALLED_TOOLS");h.no_link(chrome);h.no_link(driver)
            bv=step("native_browser_file_version",lambda:native_version(chrome,env));R["installed_browser_version"]=bv
            dv=step("driver_version",lambda:h.command(str(driver),["--version"],check,env,"driver_version",15).strip())
            match=re.fullmatch(r"ChromeDriver ([0-9.]+)(?: .*)?",dv)
            need(re.fullmatch(r"[0-9]+(?:\.[0-9]+){3}",bv) and match and bv.split(".")[:3]==match[1].split(".")[:3],"BROWSER_DRIVER_BUILD_MATCH")
            R.update(installed_browser_version=bv,driver_version=match[1],browser_sha256=step("browser_sha256",lambda:h.file_digest(chrome)),driver_sha256=step("driver_sha256",lambda:h.file_digest(driver)))
            display=Display()
            try:
                display.prepare()
                run_lane(root,chrome,driver,"native_port")
            finally:display.restore()
            R["status"]="A2_ZOOM_REVIEW_REQUIRED"
    finally:
        h.SAMPLE_ROOT=None;R["cleanup"]=root is None or not root.exists();R["peak_sampled_temp_bytes"]=h.R["peak_observed_temporary_bytes"]
if __name__=="__main__":
    try:main()
    except Exception as e:R["status"]="HELD";R["error"]=h.safe_error(e);R["failure_phase"]=R.get("primary_failure",{}).get("phase",R.get("phase"))
    finally:
        R["elapsed_seconds"]=round(time.monotonic()-h.START,6)
        R["vanished_browser_inventory_retries"]=h.R.get("vanished_browser_inventory_retries",[])
        R["browser_inventory_churn_retries"]=h.R.get("browser_inventory_churn_retries",0)
        print("LAP_D143_A2_ZOOM_C4_RECEIPT "+json.dumps(R,separators=(",",":"),ensure_ascii=True),flush=True)
    sys.exit(0 if R["status"]=="A2_ZOOM_REVIEW_REQUIRED" and R.get("cleanup") and any(x["status"]=="A2_ZOOM_PASS" for x in R["lanes"]) else 1)
