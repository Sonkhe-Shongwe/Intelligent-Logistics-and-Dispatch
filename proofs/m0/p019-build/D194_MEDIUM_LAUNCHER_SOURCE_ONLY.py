"""Owner's elevated console stays elevated; fixed S2 child uses a verified desktop/linked token.
No account changes, UAC bypass, service, scheduled task, or elevated browser fallback.
"""
import ctypes as C
from ctypes import wintypes as W
import pathlib, subprocess, sys, time
import hashlib
import os
import json
import re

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
WORKER_BLOB = "41eeca2441c2af0e9229c3143e27e406f04fbe28"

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
    argv = [exe, "-I", "-S", "-B", str(runner), expected["config_sha256"]]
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

def read_control(root, name, expected_sha256=None):
    path = fixed_path(root / name)
    need(path.is_file() and 0 < path.stat().st_size <= 1048576, "CONTROL_SIZE")
    raw = path.read_bytes()
    need(0 < len(raw) <= 1048576, "CONTROL_SIZE")
    if expected_sha256 is not None:
        need(hashlib.sha256(raw).hexdigest() == expected_sha256, "CONTROL_DIGEST")
    def unique(pairs):
        result = {}
        for key, value in pairs:
            need(key not in result, "CONTROL_DUPLICATE_KEY")
            result[key] = value
        return result
    def reject_constant(value):
        raise PrivilegeHold("CONTROL_NONFINITE")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                      parse_constant=reject_constant)

def publish_control(root, name, value):
    # A completed record becomes visible only after a create-new write and
    # non-overwriting Windows rename. A failed partial record is preserved.
    path = root / name
    pending = root / (name + ".pending")
    need(not path.exists() and not pending.exists(), "CONTROL_EXISTS")
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    need(0 < len(raw) <= 1048576, "CONTROL_SIZE")
    with pending.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    need(os.name == "nt", "WINDOWS_CONTROL_REQUIRED")
    pending.rename(path)
    return hashlib.sha256(raw).hexdigest()

def bound_config(root, config_sha):
    need(re.fullmatch(r"[a-f0-9]{64}", config_sha) is not None, "CONFIG_DIGEST_FORMAT")
    spec = read_control(root, "build-launch.json", config_sha)
    need(set(spec) == {"schema_version", "operation_id", "issued_marker_blob",
                       "manifest_blob", "operation_sha256", "python_sha256",
                       "runner_sha256", "worker_sha256", "worker_blob",
                       "launcher_sha256", "dotnet_sha256", "dotnet_path",
                       "cert_der_sha256", "start_monotonic", "parent_pid"} and
         spec["schema_version"] == 1 and spec["operation_id"] == "LAP-P019-BUILD-01" and
         spec["worker_blob"] == WORKER_BLOB, "CONFIG_SCOPE")
    for label in ("operation_sha256", "python_sha256", "runner_sha256", "worker_sha256",
                  "launcher_sha256", "dotnet_sha256", "cert_der_sha256"):
        need(re.fullmatch(r"[a-f0-9]{64}", spec[label]) is not None, "CONFIG_HASH_FORMAT")
    for label in ("issued_marker_blob", "manifest_blob", "worker_blob"):
        need(re.fullmatch(r"[a-f0-9]{40}", spec[label]) is not None, "CONFIG_BLOB_FORMAT")
    operation = read_control(root, "operation.json", spec["operation_sha256"])
    need(operation["operation_id"] == spec["operation_id"] and
         operation["status"] == "RESERVED_NO_REPLAY" and
         operation["issued_marker_blob"] == spec["issued_marker_blob"] and
         operation["manifest_blob"] == spec["manifest_blob"], "CONFIG_RESERVATION")
    need(type(spec["start_monotonic"]) in (float, int) and
         0 <= time.monotonic() - spec["start_monotonic"] < 1440, "CONFIG_DEADLINE")
    need(type(spec["parent_pid"]) is int and spec["parent_pid"] > 0, "CONFIG_PARENT_PID")
    need(file_hash(fixed_path(root / "D194_MEDIUM_LAUNCHER_SOURCE_ONLY.py")) ==
         spec["launcher_sha256"], "CONFIG_LAUNCHER_HASH")
    return spec

def launcher_main():
    need(not SOURCE_ONLY, "SOURCE_ONLY")
    need(os.name == "nt" and len(sys.argv) == 2, "LAUNCHER_ARGV")
    root = fixed_path(pathlib.Path(__file__).absolute().parent)
    spec = bound_config(root, sys.argv[1])
    spec["config_sha256"] = sys.argv[1]
    need(os.getppid() == spec["parent_pid"], "LAUNCHER_PARENT")
    result = {"operation_id": spec["operation_id"], "config_sha256": sys.argv[1],
              "status": "HELD", "reason": "LAUNCHER_NOT_COMPLETED"}
    def check():
        need(time.monotonic() - spec["start_monotonic"] < 1440, "WORK_DEADLINE")
        need(not (root / "abort.json").exists(), "PARENT_ABORT")
        # The PowerShell parent and medium child independently monitor scratch.
        need(os.getppid() == spec["parent_pid"] and A["wait"](parent_handle, 0) == 258,
             "LAUNCHER_PARENT_CHANGED")
    rc = 1
    A = api()
    parent_handle = A["open_process"](0x00100000, False, spec["parent_pid"])
    need(bool(parent_handle), "LAUNCHER_PARENT_HANDLE")
    try:
        check()
        code = launch_fixed(root, pathlib.Path(sys.executable), spec, check, result)
        need(code == 0 and result["job_empty_confirmed"] and
             result["child_exit_confirmed"] and result["token_verified"], "CHILD_HELD")
        child = root / "build-child-terminal.json"
        terminal = read_control(root, child.name)
        need(terminal["operation_id"] == spec["operation_id"] and
             terminal["config_sha256"] == sys.argv[1] and
             terminal["status"] == "REVIEW_REQUIRED", "CHILD_RECEIPT")
        result["child_receipt_sha256"] = file_hash(child)
        result["status"] = "REVIEW_REQUIRED"
        result["reason"] = "OWNED_JOB_EXIT_CONFIRMED"
        rc = 0
    except Exception as error:
        code = str(error)
        result["reason"] = code if isinstance(error, PrivilegeHold) and re.fullmatch(
            r"[A-Z_0-9]{3,100}", code) else "LAUNCHER_EXCEPTION"
    finally:
        A["close"](parent_handle)
        publish_control(root, "build-launcher-terminal.json", result)
    return rc

if __name__ == "__main__":
    if SOURCE_ONLY:
        raise SystemExit("SOURCE_ONLY: no independent medium child launch")
    raise SystemExit(launcher_main())
