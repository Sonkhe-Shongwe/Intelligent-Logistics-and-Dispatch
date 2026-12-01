"""Exact D-143 C5 native browser helpers; reviewed subset without display/zoom mutation."""
import ctypes,re,subprocess,sys
from ctypes import wintypes
import s10_d142_pilot_c3_ci as h
need=h.need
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
