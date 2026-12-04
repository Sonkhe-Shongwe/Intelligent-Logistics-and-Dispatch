"""Owner's elevated console stays elevated; fixed S2 child uses a verified desktop/linked token.
No account changes, UAC bypass, service, scheduled task, or elevated browser fallback.
"""
import ctypes as C
from ctypes import wintypes as W
import pathlib, subprocess, sys, time
import hashlib
import os

class PrivilegeHold(RuntimeError):pass
def need(ok,code):
    if not ok:raise PrivilegeHold(code)

# Only native Windows calls, bound lazily for offline import and tests.
def api():
    k=C.WinDLL("kernel32",use_last_error=True)
    a=C.WinDLL("advapi32",use_last_error=True)
    u=C.WinDLL("user32",use_last_error=True)
    e=C.WinDLL("userenv",use_last_error=True)
    def bind(lib,name,args,res):
        f=getattr(lib,name);f.argtypes=args;f.restype=res;return f
    H=W.HANDLE;P=C.c_void_p;D=W.DWORD;B=W.BOOL;PD=C.POINTER(D);PH=C.POINTER(H)
    class STARTUPINFO(C.Structure):
        _fields_=[("cb",D),("lpReserved",W.LPWSTR),("lpDesktop",W.LPWSTR),("lpTitle",W.LPWSTR),("dwX",D),("dwY",D),("dwXSize",D),("dwYSize",D),("dwXCountChars",D),("dwYCountChars",D),("dwFillAttribute",D),("dwFlags",D),("wShowWindow",W.WORD),("cbReserved2",W.WORD),("lpReserved2",C.POINTER(W.BYTE)),("hStdInput",H),("hStdOutput",H),("hStdError",H)]
    class PROCESSINFO(C.Structure):
        _fields_=[("hProcess",H),("hThread",H),("dwProcessId",D),("dwThreadId",D)]
    class Limit(C.Structure):
        _fields_=[("per_process",C.c_longlong),("per_job",C.c_longlong),("flags",D),("min_ws",C.c_size_t),("max_ws",C.c_size_t),("active",D),("affinity",C.c_size_t),("priority",D),("scheduling",D)]
    class Io(C.Structure):
        _fields_=[("values",C.c_ulonglong*6)]
    class Extended(C.Structure):
        _fields_=[("basic",Limit),("io",Io),("process_memory",C.c_size_t),("job_memory",C.c_size_t),("peak_process",C.c_size_t),("peak_job",C.c_size_t)]
    class Accounting(C.Structure):
        _fields_=[("times",C.c_longlong*4),("faults",D),("total",D),("active",D),("terminated",D)]
    need([C.sizeof(x) for x in (STARTUPINFO,PROCESSINFO,Extended,Accounting)]==[104,24,144,48],"TOKEN_X64_ABI")
    return dict(
        job=bind(k,"CreateJobObjectW",[P,W.LPCWSTR],H),
        job_set=bind(k,"SetInformationJobObject",[H,C.c_int,P,D],B),
        job_query=bind(k,"QueryInformationJobObject",[H,C.c_int,P,D,PD],B),
        job_assign=bind(k,"AssignProcessToJobObject",[H,H],B),
        job_member=bind(k,"IsProcessInJob",[H,H,C.POINTER(B)],B),
        job_terminate=bind(k,"TerminateJobObject",[H,D],B),
        Extended=Extended,Accounting=Accounting,
        current=bind(k,"GetCurrentProcess",[],H),
        close=bind(k,"CloseHandle",[H],B),
        open_process=bind(k,"OpenProcess",[D,B,D],H),
        open_token=bind(a,"OpenProcessToken",[H,D,PH],B),
        info=bind(a,"GetTokenInformation",[H,C.c_int,P,D,PD],B),
        sidlen=bind(a,"GetLengthSid",[P],D),
        sidcount=bind(a,"GetSidSubAuthorityCount",[P],C.POINTER(W.BYTE)),
        sidpart=bind(a,"GetSidSubAuthority",[P,D],PD),
        shell=bind(u,"GetShellWindow",[],W.HWND),
        window_pid=bind(u,"GetWindowThreadProcessId",[W.HWND,PD],D),
        duplicate=bind(a,"DuplicateTokenEx",[H,D,P,C.c_int,C.c_int,PH],B),
        create=bind(a,"CreateProcessWithTokenW",[H,D,W.LPCWSTR,W.LPWSTR,D,P,W.LPCWSTR,C.POINTER(STARTUPINFO),C.POINTER(PROCESSINFO)],B),
        env=bind(e,"CreateEnvironmentBlock",[C.POINTER(P),H,B],B),
        env_destroy=bind(e,"DestroyEnvironmentBlock",[P],B),
        resume=bind(k,"ResumeThread",[H],D),
        terminate=bind(k,"TerminateProcess",[H,W.UINT],B),
        wait=bind(k,"WaitForSingleObject",[H,D],D),
        exitcode=bind(k,"GetExitCodeProcess",[H,PD],B),
        STARTUPINFO=STARTUPINFO,PROCESSINFO=PROCESSINFO)
def token(A,proc,rights=0x0008):
    h=W.HANDLE();need(A["open_token"](proc,rights,C.byref(h)),"TOKEN_OPEN")
    return h
def info(A,h,kind):
    n=W.DWORD()
    A["info"](h,kind,None,0,C.byref(n))
    need(0<n.value<=65536,"TOKEN_INFO_SIZE")
    b=C.create_string_buffer(n.value)
    need(A["info"](h,kind,b,len(b),C.byref(n)),"TOKEN_INFO")
    return b
def facts(A,h):
    # TOKEN_USER and TOKEN_MANDATORY_LABEL both begin with SID_AND_ATTRIBUTES.
    user=info(A,h,1);sid=C.cast(user,C.POINTER(C.c_void_p))[0]
    n=A["sidlen"](sid);need(8<=n<=256,"TOKEN_SID")
    identity=C.string_at(sid,n)
    il=info(A,h,25);il_sid=C.cast(il,C.POINTER(C.c_void_p))[0]
    count=A["sidcount"](il_sid)[0];need(1<=count<=15,"TOKEN_INTEGRITY")
    integrity=A["sidpart"](il_sid,count-1)[0]
    return {"sid":identity,"session":W.DWORD.from_buffer_copy(info(A,h,12)).value,
            "elevated":W.DWORD.from_buffer_copy(info(A,h,20)).value,
            "integrity":integrity}
def permitted(parent,child):
    return (parent["sid"]==child["sid"] and parent["session"]==child["session"] and
            child["elevated"]==0 and 0x2000<=child["integrity"]<0x3000)
def current_facts():
    A=api();h=token(A,A["current"]())
    try:return facts(A,h)
    finally:A["close"](h)
def choose(A,parent_token,parent):
    # Prefer existing interactive desktop token. Never borrow another user's token.
    candidates=[]
    window=A["shell"]()
    if window:
        pid=W.DWORD()
        if A["window_pid"](window,C.byref(pid)) and pid.value:
            p=A["open_process"](0x1000,False,pid.value)
            if p:
                try:
                    try:candidates.append(token(A,p,0x0002|0x0008))
                    except PrivilegeHold:pass
                finally:A["close"](p)
    try:
        linked=info(A,parent_token,19)
        h=W.HANDLE.from_buffer_copy(linked)
        if h.value:candidates.append(h)
    except PrivilegeHold:pass
    try:
        for h in candidates:
            try:
                if not permitted(parent,facts(A,h)):continue
                primary=W.HANDLE()
                if A["duplicate"](h,0x0001|0x0002|0x0008,None,2,1,C.byref(primary)):
                    if permitted(parent,facts(A,primary)):return primary
                    A["close"](primary)
            except PrivilegeHold:continue
        raise PrivilegeHold("STANDARD_TOKEN_UNAVAILABLE")
    finally:
        for h in candidates:A["close"](h)

# D-194 adaptation, reusing D-187 token and Win32 job helpers unchanged.
SOURCE_ONLY = True
FIXED_ENTRY = "D194_BUILD_CHILD_SOURCE_ONLY.py"
FIXED_WORKER = "D194_BUILD_WORKER_SOURCE_ONLY.py"
WORKER_BLOB = "f83846392873effc893604ac2e3e1982fb729f75"

def file_hash(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(65536), b""):
            h.update(block)
    return h.hexdigest()

def fixed_path(path):
    need(path.is_absolute() and path.drive and not str(path).startswith("\\\\"), "FIXED_LOCAL_PATH")
    for p in (path, *path.parents):
        stat = p.lstat()
        need(not p.is_symlink() and not (getattr(stat, "st_file_attributes", 0) & 1024), "FIXED_REPARSE")
    return path

def launch_fixed(root, python_exe, expected, check, result):
    """Source candidate only. Parent must bind expected to reviewed one-use record.
    check() is the parent monotonic/observed-storage guard, not a hard quota.
    No arbitrary entrypoint, caller argv, new account, elevated fallback or retry.
    """
    need(not SOURCE_ONLY, "SOURCE_ONLY")
    root = fixed_path(root)
    python_exe = fixed_path(python_exe)
    runner = fixed_path(root / FIXED_ENTRY)
    worker = fixed_path(root / FIXED_WORKER)
    need(python_exe.name.lower() == "python.exe", "FIXED_PYTHON")
    need(expected["worker_blob"] == WORKER_BLOB, "WORKER_BLOB")
    for label, path in (("python", python_exe), ("runner", runner), ("worker", worker)):
        check()
        need(file_hash(path) == expected[label + "_sha256"], "FIXED_INPUT_HASH")
    exe = str(python_exe)
    argv = [exe, "-I", "-B", str(runner)]
    A = api()
    parent_token = token(A, A["current"](), 0x0008)
    primary = None
    env = C.c_void_p()
    pi = A["PROCESSINFO"]()
    created = assigned = False
    job = None
    result.update(child_created=False, child_resumed=False, token_verified=False,
                  job_assigned=False, child_exit_confirmed=False, child_exit_code=None,
                  job_empty_confirmed=False, termination_requested=False)
    try:
        parent = facts(A, parent_token)
        need(parent["elevated"] == 1 and parent["integrity"] >= 0x3000, "ADMIN_SHELL_REQUIRED")
        primary = choose(A, parent_token, parent)
        need(A["env"](C.byref(env), primary, False), "STANDARD_ENVIRONMENT")
        job = A["job"](None, None)
        need(job, "STANDARD_JOB_CREATE")
        lim = A["Extended"]()
        lim.basic.flags = 0x2000
        need(A["job_set"](job, 9, C.byref(lim), C.sizeof(lim)), "STANDARD_JOB_LIMIT")
        actual = A["Extended"]()
        need(A["job_query"](job, 9, C.byref(actual), C.sizeof(actual), None)
             and actual.basic.flags == 0x2000, "STANDARD_JOB_LIMIT")
        si = A["STARTUPINFO"]()
        si.cb = C.sizeof(si)
        si.lpDesktop = "winsta0\\default"
        cmd = C.create_unicode_buffer(subprocess.list2cmdline(argv))
        check()
        need(A["create"](primary, 0, exe, cmd, 0x00000010 | 0x00000400 | 0x00000004,
                         env, str(root), C.byref(si), C.byref(pi)), "STANDARD_CHILD_CREATE")
        created = True
        result["child_created"] = True
        need(A["job_assign"](job, pi.hProcess), "STANDARD_JOB_ASSIGN")
        assigned = True
        result["job_assigned"] = True
        member = W.BOOL()
        need(A["job_member"](pi.hProcess, job, C.byref(member)) and member.value,
             "STANDARD_JOB_MEMBERSHIP")
        h = token(A, pi.hProcess)
        try:
            need(permitted(parent, facts(A, h)), "STANDARD_CHILD_TOKEN")
            result["token_verified"] = True
        finally:
            A["close"](h)
        check()
        need(A["resume"](pi.hThread) == 1, "STANDARD_CHILD_RESUME")
        result["child_resumed"] = True
        # Poll the actual owned child; parent check enforces the shared work deadline
        # and observes all scratch usage while the child and descendants run.
        while True:
            check()
            state = A["wait"](pi.hProcess, 250)
            if state == 0:
                result["child_exit_confirmed"] = True
                break
            need(state == 258, "STANDARD_CHILD_WAIT")
        rc = W.DWORD()
        need(A["exitcode"](pi.hProcess, C.byref(rc)), "STANDARD_CHILD_EXIT")
        result["child_exit_code"] = rc.value
        count = A["Accounting"]()
        need(A["job_query"](job, 1, C.byref(count), C.sizeof(count), None)
             and count.active == 0, "STANDARD_JOB_DESCENDANTS_REMAIN")
        result["job_empty_confirmed"] = True
        check()
        return rc.value
    finally:
        if created and not result["job_empty_confirmed"]:
            # Do not leave suspended or running owned processes behind. Never use
            # a global process name kill or assume that a terminate request succeeded.
            result["termination_requested"] = True
            if assigned and job:
                result["termination_call_ok"] = bool(A["job_terminate"](job, 1))
            else:
                result["termination_call_ok"] = bool(A["terminate"](pi.hProcess, 1))
            end = time.monotonic() + 5
            while time.monotonic() < end:
                result["child_exit_confirmed"] = A["wait"](pi.hProcess, 100) == 0
                if assigned:
                    count = A["Accounting"]()
                    result["job_empty_confirmed"] = bool(A["job_query"](job, 1, C.byref(count),
                                                                         C.sizeof(count), None)
                                                        and count.active == 0)
                else:
                    result["job_empty_confirmed"] = result["child_exit_confirmed"]
                if result["child_exit_confirmed"] and result["job_empty_confirmed"]:
                    break
            if result["child_exit_confirmed"]:
                rc = W.DWORD()
                if A["exitcode"](pi.hProcess, C.byref(rc)):
                    result["child_exit_code"] = rc.value
        result["child_exit_unknown"] = created and not (result["child_exit_confirmed"] and result["job_empty_confirmed"])
        if created:
            A["close"](pi.hThread)
            A["close"](pi.hProcess)
        if job:
            A["close"](job)
        if env.value:
            A["env_destroy"](env)
        if primary:
            A["close"](primary)
        A["close"](parent_token)

if __name__ == "__main__":
    raise SystemExit("SOURCE_ONLY: no independent medium child launch")
