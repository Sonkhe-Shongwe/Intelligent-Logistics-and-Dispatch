"""Offline-only D-160 restricted-token feasibility proof.
No network, browser, account changes, UAC changes or arbitrary child command.
"""
import ctypes as C
from ctypes import wintypes as W
import json, pathlib, subprocess, sys
import workspace_privilege as p

def need(ok,code):
    if not ok:raise p.PrivilegeHold(code)

def extra(A):
    a=C.WinDLL("advapi32",use_last_error=True);k=C.WinDLL("kernel32",use_last_error=True)
    H=W.HANDLE;P=C.c_void_p;D=W.DWORD;B=W.BOOL
    class SID_ATTR(C.Structure):
        _fields_=[("sid",P),("attributes",D)]
    class LUID(C.Structure):
        _fields_=[("low",D),("high",W.LONG)]
    class PRIV(C.Structure):
        _fields_=[("luid",LUID),("attributes",D)]
    def bind(lib,n,args,res):
        f=getattr(lib,n);f.argtypes=args;f.restype=res;return f
    A.update(SID_ATTR=SID_ATTR,PRIV=PRIV,
        sid_from_text=bind(a,"ConvertStringSidToSidW",[W.LPCWSTR,C.POINTER(P)],B),
        free=bind(k,"LocalFree",[P],P),
        restrict=bind(a,"CreateRestrictedToken",[H,D,D,P,D,P,D,P,C.POINTER(H)],B),
        set_info=bind(a,"SetTokenInformation",[H,C.c_int,P,D],B),
        create_as=bind(a,"CreateProcessAsUserW",[H,W.LPCWSTR,W.LPWSTR,P,P,B,D,P,W.LPCWSTR,C.POINTER(A["STARTUPINFO"]),C.POINTER(A["PROCESSINFO"])],B))
    return A

def inspect(A,h,admin_sid):
    f=p.facts(A,h)
    groups=p.info(A,h,2);n=W.DWORD.from_buffer_copy(groups).value
    offset=C.alignment(A["SID_ATTR"]);size=C.sizeof(A["SID_ATTR"])
    need(n<=4096 and offset+n*size<=len(groups),"GROUP_BOUNDS")
    admin_bytes=C.string_at(admin_sid,A["sidlen"](admin_sid))
    admin=[]
    for i in range(n):
        row=A["SID_ATTR"].from_buffer_copy(groups,offset+i*size)
        l=A["sidlen"](row.sid);need(8<=l<=256,"GROUP_SID")
        if C.string_at(row.sid,l)==admin_bytes:admin.append(row.attributes)
    priv=p.info(A,h,3);n=W.DWORD.from_buffer_copy(priv).value;size=C.sizeof(A["PRIV"])
    need(n<=256 and 4+n*size<=len(priv),"PRIVILEGE_BOUNDS")
    values=[A["PRIV"].from_buffer_copy(priv,4+i*size) for i in range(n)]
    # SeChangeNotifyPrivilege is LUID 23. No other retained privileges.
    f["admin_disabled"]=all((x&0x10)!=0 and not (x&0x4) for x in admin)
    f["privilege_minimal"]=all(v.luid.high==0 and v.luid.low==23 for v in values)
    f["privileges"]=n
    return f

def restricted(A,parent,admin,medium):
    h=W.HANDLE()
    disable=A["SID_ATTR"](admin,0)
    # Disable the Administrators SID and remove all privileges except traversal.
    # LUA_TOKEN is an additional reduction; never SANDBOX_INERT.
    need(A["restrict"](parent,0x1|0x4,1,C.byref(disable),0,None,0,None,C.byref(h)),"RESTRICT_CREATE")
    try:
        label=A["SID_ATTR"](medium,0x20)
        need(A["set_info"](h,25,C.byref(label),C.sizeof(label)+A["sidlen"](medium)),"RESTRICT_MEDIUM")
        return h
    except BaseException:
        A["close"](h);raise

def proof():
    A=extra(p.api());admin=C.c_void_p();medium=C.c_void_p();parent=None;child=None;job=None;pi=A["PROCESSINFO"]();created=False;assigned=False;env=C.c_void_p()
    R={"status":"HELD","parent_elevated":None,"parent_integrity":None,"restricted_token":False,"child_token":False,"child_exit":None,"cleanup":False,"error":None,"environment_created":False,"explicit_desktop":False,"child_assertion":False,"job_empty":False}
    try:
        need(A["sid_from_text"]("S-1-5-32-544",C.byref(admin)),"ADMIN_SID")
        need(A["sid_from_text"]("S-1-16-8192",C.byref(medium)),"MEDIUM_SID")
        parent=p.token(A,A["current"](),0x0001|0x0002|0x0008|0x0080)
        orig=p.facts(A,parent);R["parent_elevated"]=orig["elevated"];R["parent_integrity"]=orig["integrity"]
        need(orig["elevated"]==1 and orig["integrity"]>=0x3000,"HOST_NOT_ELEVATED")
        child=restricted(A,parent,admin,medium)
        cf=inspect(A,child,admin)
        need(p.permitted(orig,cf) and cf["admin_disabled"] and cf["privilege_minimal"],"RESTRICT_TOKEN_FACTS")
        R["restricted_token"]=True
        job=A["job"](None,None);need(job,"JOB_CREATE")
        lim=A["Extended"]();lim.basic.flags=0x2000
        need(A["job_set"](job,9,C.byref(lim),C.sizeof(lim)),"JOB_LIMIT")
        actual=A["Extended"]();need(A["job_query"](job,9,C.byref(actual),C.sizeof(actual),None) and actual.basic.flags==0x2000,"JOB_LIMIT_VERIFY")
        exe=str(pathlib.Path(sys.executable).resolve())
        # The only child is a fixed, harmless local Python assertion. No environment or network access.
        command=subprocess.list2cmdline([exe,"-I","-S","-B","-c","import ctypes,sys; sys.exit(1 if ctypes.windll.shell32.IsUserAnAdmin() else 0)"])
        cmd=C.create_unicode_buffer(command);si=A["STARTUPINFO"]();si.cb=C.sizeof(si)
        # Same existing interactive desktop required by the eventual proof; never edit its DACL.
        si.lpDesktop="winsta0\\default";R["explicit_desktop"]=True
        C.set_last_error(0)
        need(A["env"](C.byref(env),child,False),"RESTRICT_ENVIRONMENT")
        R["environment_created"]=True
        # CreateProcessAsUser accepts a restricted version of the caller's primary token.
        # No privilege enabling, account switch, or fallback to elevated execution.
        C.set_last_error(0)
        need(A["create_as"](child,exe,cmd,None,None,False,0x00000010|0x00000400|0x00000004,env,str(pathlib.Path(exe).parent),C.byref(si),C.byref(pi)),"RESTRICT_CHILD_CREATE")
        created=True
        need(A["job_assign"](job,pi.hProcess),"JOB_ASSIGN");assigned=True
        member=W.BOOL();need(A["job_member"](pi.hProcess,job,C.byref(member)) and member.value,"JOB_MEMBER")
        h=p.token(A,pi.hProcess)
        try:
            f=inspect(A,h,admin);need(p.permitted(orig,f) and f["admin_disabled"] and f["privilege_minimal"],"RESTRICT_CHILD_FACTS")
        finally:A["close"](h)
        R["child_token"]=True
        need(A["resume"](pi.hThread)==1,"CHILD_RESUME")
        need(A["wait"](pi.hProcess,15000)==0,"CHILD_WAIT")
        rc=W.DWORD();need(A["exitcode"](pi.hProcess,C.byref(rc)),"CHILD_EXIT")
        R["child_exit"]=rc.value
        if rc.value!=0:
            raise p.PrivilegeHold("CHILD_DLL_INIT_FAILED" if rc.value==0xC0000142 else "CHILD_NONZERO_EXIT")
        R["child_assertion"]=True
        count=A["Accounting"]();need(A["job_query"](job,1,C.byref(count),C.sizeof(count),None) and count.active==0,"JOB_ACTIVE")
        R["job_empty"]=True
        R["status"]="PASS"
    except p.PrivilegeHold as e:
        R["error"]=str(e)
        if str(e) in ("RESTRICT_ENVIRONMENT","RESTRICT_CHILD_CREATE"):R["win32_error"]=C.get_last_error()
    finally:
        if created:
            if not assigned:A["terminate"](pi.hProcess,1)
            if assigned and job:A["job_terminate"](job,1)
            R["cleanup"]=A["wait"](pi.hProcess,3000)==0
            A["close"](pi.hThread);A["close"](pi.hProcess)
        else:R["cleanup"]=True
        if job:A["close"](job)
        if env.value:A["env_destroy"](env)
        if child:A["close"](child)
        if parent:A["close"](parent)
        if medium.value:A["free"](medium)
        if admin.value:A["free"](admin)
    if not R["cleanup"]:R["status"]="HELD"
    print("LAP_D160_RESTRICTED_TOKEN_RECEIPT "+json.dumps(R,sort_keys=True),flush=True)
    return 0 if R["status"]=="PASS" else 1
if __name__=="__main__":sys.exit(proof())
