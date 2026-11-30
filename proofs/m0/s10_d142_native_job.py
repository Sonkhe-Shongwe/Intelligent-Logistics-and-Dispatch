"""Windows x64 native browser ownership; fail closed on any pre-existing browser."""
import ctypes as C
from ctypes import wintypes as W
import os, subprocess, time
import s10_d142_pilot_c3_ci as h
need=h.need
class Entry(C.Structure):
    _fields_=[("size",W.DWORD),("usage",W.DWORD),("pid",W.DWORD),("heap",C.c_size_t),("module",W.DWORD),("threads",W.DWORD),("parent",W.DWORD),("priority",W.LONG),("flags",W.DWORD),("name",W.WCHAR*260)]
class Limit(C.Structure):
    _fields_=[("per_process",C.c_longlong),("per_job",C.c_longlong),("flags",W.DWORD),("min_ws",C.c_size_t),("max_ws",C.c_size_t),("active",W.DWORD),("affinity",C.c_size_t),("priority",W.DWORD),("scheduling",W.DWORD)]
class Io(C.Structure):
    _fields_=[("values",C.c_ulonglong*6)]
class Extended(C.Structure):
    _fields_=[("basic",Limit),("io",Io),("process_memory",C.c_size_t),("job_memory",C.c_size_t),("peak_process",C.c_size_t),("peak_job",C.c_size_t)]
class Accounting(C.Structure):
    _fields_=[("times",C.c_longlong*4),("faults",W.DWORD),("total",W.DWORD),("active",W.DWORD),("terminated",W.DWORD)]
class Startup(C.Structure):
    _fields_=[("cb",W.DWORD),("reserved",W.LPWSTR),("desktop",W.LPWSTR),("title",W.LPWSTR),("dwords",W.DWORD*8),("show",W.WORD),("reserved2len",W.WORD),("reserved2",C.c_void_p),("stdin",W.HANDLE),("stdout",W.HANDLE),("stderr",W.HANDLE)]
class ProcessInfo(C.Structure):
    _fields_=[("process",W.HANDLE),("thread",W.HANDLE),("pid",W.DWORD),("tid",W.DWORD)]
class Native:
    def __init__(self):
        need([C.sizeof(x) for x in (Entry,Limit,Extended,Accounting,Startup,ProcessInfo)]==[568,64,144,48,104,24],"NATIVE_X64_ABI")
        k=C.WinDLL("kernel32",use_last_error=True);H=W.HANDLE;D=W.DWORD;B=W.BOOL;P=C.c_void_p
        def bind(name,args,result):
            f=getattr(k,name);f.argtypes=args;f.restype=result;setattr(self,name,f)
        bind("CreateToolhelp32Snapshot",[D,D],H)
        bind("Process32FirstW",[H,C.POINTER(Entry)],B)
        bind("Process32NextW",[H,C.POINTER(Entry)],B)
        bind("CloseHandle",[H],B)
        bind("CreateJobObjectW",[P,W.LPCWSTR],H)
        bind("SetInformationJobObject",[H,C.c_int,P,D],B)
        bind("QueryInformationJobObject",[H,C.c_int,P,D,C.POINTER(D)],B)
        bind("AssignProcessToJobObject",[H,H],B)
        bind("IsProcessInJob",[H,H,C.POINTER(B)],B)
        bind("CreateProcessW",[W.LPCWSTR,W.LPWSTR,P,P,B,D,P,W.LPCWSTR,C.POINTER(Startup),C.POINTER(ProcessInfo)],B)
        bind("ResumeThread",[H],D)
        bind("TerminateProcess",[H,D],B)
        bind("TerminateJobObject",[H,D],B)
        bind("WaitForSingleObject",[H,D],D)
        bind("OpenProcess",[D,B,D],H)
        bind("QueryFullProcessImageNameW",[H,D,W.LPWSTR,C.POINTER(D)],B)
    def check(self,value,label):
        if not value:raise h.Hold(label+"_WIN32_"+str(C.get_last_error()))
    def snapshot(self):
        snap=self.CreateToolhelp32Snapshot(2,0)
        self.check(snap and snap!=C.c_void_p(-1).value,"PROCESS_SNAPSHOT")
        rows={}
        try:
            entry=Entry();entry.size=C.sizeof(entry)
            self.check(self.Process32FirstW(snap,C.byref(entry)),"PROCESS_FIRST")
            while True:
                name=entry.name.casefold()
                if name in ("chrome.exe","chromedriver.exe"):rows[int(entry.pid)]=name
                if not self.Process32NextW(snap,C.byref(entry)):
                    need(C.get_last_error()==18,"PROCESS_ENUMERATION_INCOMPLETE");break
        finally:self.CloseHandle(snap)
        return rows
    def member(self,process,job):
        b=W.BOOL()
        self.check(self.IsProcessInJob(process,job,C.byref(b)),"JOB_MEMBERSHIP")
        return bool(b.value)
    def image(self,process):
        buf=C.create_unicode_buffer(32768);n=W.DWORD(len(buf))
        self.check(self.QueryFullProcessImageNameW(process,0,buf,C.byref(n)),"PROCESS_IMAGE_IDENTITY")
        return os.path.normcase(os.path.normpath(buf.value))
class OwnedJob:
    def __init__(self,api):
        self.api=api;self.process=None;self.pid=None;self.assigned=False
        self.handle=api.CreateJobObjectW(None,None);api.check(self.handle,"JOB_CREATE")
        try:
            lim=Extended();lim.basic.flags=0x2000
            api.check(api.SetInformationJobObject(self.handle,9,C.byref(lim),C.sizeof(lim)),"JOB_LIMIT")
            actual=Extended()
            api.check(api.QueryInformationJobObject(self.handle,9,C.byref(actual),C.sizeof(actual),None),"JOB_LIMIT_VERIFY")
            need(actual.basic.flags==0x2000,"JOB_LIMIT_MISMATCH")
        except BaseException:
            api.CloseHandle(self.handle);self.handle=None;raise
    def launch(self,exe,args,cwd,env):
        a=self.api;pi=ProcessInfo();si=Startup();si.cb=C.sizeof(si)
        cmd=C.create_unicode_buffer(subprocess.list2cmdline([str(exe),*args]))
        block=C.create_unicode_buffer("\0".join(k+"="+v for k,v in sorted(env.items(),key=lambda kv:kv[0].casefold()))+"\0\0")
        # Driver console only: NO_WINDOW | UNICODE_ENVIRONMENT | SUSPENDED; Chrome remains headed.
        # No inherited handles and no breakaway. Do not resume until ownership verified.
        a.check(a.CreateProcessW(str(exe),cmd,None,None,False,0x08000404,block,str(cwd),C.byref(si),C.byref(pi)),"DRIVER_CREATE_SUSPENDED")
        self.process=pi.process;self.pid=int(pi.pid)
        try:
            a.check(a.AssignProcessToJobObject(self.handle,self.process),"DRIVER_ASSIGN_JOB")
            self.assigned=True
            need(a.member(self.process,self.handle),"DRIVER_MEMBERSHIP")
            need(a.ResumeThread(pi.thread)==1,"DRIVER_RESUME")
        except BaseException:
            if not self.assigned:
                a.check(a.TerminateProcess(self.process,1),"UNASSIGNED_SUSPENDED_TERMINATE")
                need(a.WaitForSingleObject(self.process,5000)==0,"UNASSIGNED_SUSPENDED_WAIT")
            raise
        finally:a.CloseHandle(pi.thread)
    def poll(self):
        r=self.api.WaitForSingleObject(self.process,0);need(r in (0,258),"DRIVER_WAIT_STATUS")
        return 0 if r==0 else None
    def active(self):
        v=Accounting()
        self.api.check(self.api.QueryInformationJobObject(self.handle,1,C.byref(v),C.sizeof(v),None),"JOB_ACCOUNTING")
        return int(v.active)
    def browser_pids(self,chrome,driver):
        # A Chrome child may exit between the Toolhelp snapshot and image query.
        # Retry a complete inventory only if the failing PID is independently absent.
        # Never accept a live inaccessible/unowned process or a mismatched image.
        for attempt in range(4):
            rows=self.api.snapshot();need(rows.get(self.pid)=="chromedriver.exe","DRIVER_SNAPSHOT_IDENTITY")
            need(1<=len(rows)<=128,"BROWSER_PROCESS_COUNT")
            out=set();retry=False
            for pid,name in rows.items():
                proc=None
                try:
                    proc=self.api.OpenProcess(0x1000,False,pid);self.api.check(proc,"PROCESS_OPEN_IDENTITY")
                    need(self.api.member(proc,self.handle),"UNOWNED_BROWSER_PROCESS")
                    expected=chrome if name=="chrome.exe" else driver
                    need(self.api.image(proc)==os.path.normcase(os.path.normpath(str(expected))),"BROWSER_IMAGE_MISMATCH")
                    if name=="chrome.exe":out.add(pid)
                except h.Hold as e:
                    transient=str(e) in ("PROCESS_IMAGE_IDENTITY_WIN32_5","PROCESS_OPEN_IDENTITY_WIN32_5","PROCESS_OPEN_IDENTITY_WIN32_87")
                    fresh=self.api.snapshot()
                    if not transient or pid==self.pid or pid in fresh or attempt==3:raise
                    h.R.setdefault("vanished_browser_inventory_retries",[]).append({"reason":str(e),"attempt":attempt+1,"fresh_count":len(fresh)})
                    need(len(h.R["vanished_browser_inventory_retries"])<=32,"INVENTORY_RETRY_CAP")
                    retry=True;break
                finally:
                    if proc:self.api.CloseHandle(proc)
            if retry:
                time.sleep(.1);continue
            fresh=self.api.snapshot()
            if fresh!=rows and attempt<3:
                h.R.setdefault("browser_inventory_churn_retries",0)
                h.R["browser_inventory_churn_retries"]+=1
                need(h.R["browser_inventory_churn_retries"]<=64,"INVENTORY_CHURN_CAP")
                time.sleep(.1);continue
            need(fresh==rows and out and self.active()>=len(rows),"CHROME_JOB_DESCENDANTS")
            return out
        raise h.Hold("BROWSER_INVENTORY_STABILITY")
    def cleanup(self):
        a=self.api
        try:
            # Only terminate the job we created, or our still-suspended process if assignment failed.
            if self.process is not None and not self.assigned and self.poll() is None:
                a.check(a.TerminateProcess(self.process,1),"UNASSIGNED_TERMINATE")
            a.check(a.TerminateJobObject(self.handle,1),"OWNED_JOB_TERMINATE")
            until=time.monotonic()+10
            while self.active()!=0:
                need(time.monotonic()<until,"JOB_DRAIN_TIMEOUT");time.sleep(.1)
            if self.process is not None:need(a.WaitForSingleObject(self.process,5000)==0,"DRIVER_EXIT_WAIT")
            # Independent system-wide inventory twice; not job accounting alone.
            first=a.snapshot();time.sleep(.25);second=a.snapshot()
            need(not first and not second,"INDEPENDENT_BROWSER_REMAINS")
            return {"active_job_processes":0,"independent_browser_counts":[len(first),len(second)],"baseline_all_browser_names_zero":True}
        finally:
            if self.process is not None:a.CloseHandle(self.process);self.process=None
            if self.handle is not None:a.CloseHandle(self.handle);self.handle=None
class FileDiagnostics:
    def __init__(self,path):self.path=path
    def check(self):
        if self.path.exists():need(self.path.stat().st_size<=h.M,"DRIVER_DIAGNOSTIC_CAP")
    def finish(self):
        self.check()
        with self.path.open("rb") as f:raw=f.read(h.M+1)
        need(len(raw)<=h.M,"DRIVER_DIAGNOSTIC_CAP")
        return {"bytes_observed":len(raw),"sha256":h.hashlib.sha256(raw).hexdigest(),"categories":sorted(h.diagnostic_tags(raw))}
