"""Synthetic Windows temporary-directory access check; no PostgreSQL code or ACL changes."""
import ctypes as C
from ctypes import wintypes as W
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import uuid

BRANCH="refs/heads/qa/p0-06-pg-temp-access-20261129"

def check(ok,message):
    if not ok:
        raise RuntimeError(message)

def probe(r):
    a=C.WinDLL("advapi32",use_last_error=True)
    k=C.WinDLL("kernel32",use_last_error=True)
    class SID_AND_ATTRIBUTES(C.Structure):
        _fields_=[("Sid",C.c_void_p),("Attributes",W.DWORD)]
    k.GetCurrentProcess.argtypes=[];k.GetCurrentProcess.restype=W.HANDLE
    k.CloseHandle.argtypes=[W.HANDLE];k.CloseHandle.restype=W.BOOL
    k.LocalFree.argtypes=[C.c_void_p];k.LocalFree.restype=C.c_void_p
    a.OpenProcessToken.argtypes=[W.HANDLE,W.DWORD,C.POINTER(W.HANDLE)]
    a.OpenProcessToken.restype=W.BOOL
    a.ConvertStringSidToSidW.argtypes=[W.LPCWSTR,C.POINTER(C.c_void_p)]
    a.ConvertStringSidToSidW.restype=W.BOOL
    a.CreateRestrictedToken.argtypes=[W.HANDLE,W.DWORD,W.DWORD,C.POINTER(SID_AND_ATTRIBUTES),W.DWORD,C.c_void_p,W.DWORD,C.c_void_p,C.POINTER(W.HANDLE)]
    a.CreateRestrictedToken.restype=W.BOOL
    a.ImpersonateLoggedOnUser.argtypes=[W.HANDLE];a.ImpersonateLoggedOnUser.restype=W.BOOL
    a.RevertToSelf.argtypes=[];a.RevertToSelf.restype=W.BOOL
    a.IsTokenRestricted.argtypes=[W.HANDLE];a.IsTokenRestricted.restype=W.BOOL
    original=W.HANDLE();restricted=W.HANDLE()
    sid1=C.c_void_p();sid2=C.c_void_p()
    temp=Path(os.environ["RUNNER_TEMP"]).resolve()
    inherited=temp/("lap-access-"+uuid.uuid4().hex)
    inherited.mkdir(exist_ok=False)
    try:
        with tempfile.TemporaryDirectory(prefix="lap-access-private-",dir=temp) as d:
            private=Path(d)
            paths={"python_temporary":private/"fixture.txt","inherited_directory":inherited/"fixture.txt"}
            for p in paths.values():
                p.write_bytes(b"synthetic fixture")
            r["normal_reads"]={name:p.read_bytes()==b"synthetic fixture" for name,p in paths.items()}
            check(all(r["normal_reads"].values()),"Parent fixture read failed")
            check(a.OpenProcessToken(k.GetCurrentProcess(),0x0002|0x0008|0x0001,C.byref(original)),"OpenProcessToken failed")
            check(a.ConvertStringSidToSidW("S-1-5-32-544",C.byref(sid1)),"Administrator SID failed")
            check(a.ConvertStringSidToSidW("S-1-5-32-547",C.byref(sid2)),"Power Users SID failed")
            groups=(SID_AND_ATTRIBUTES*2)(SID_AND_ATTRIBUTES(sid1,0),SID_AND_ATTRIBUTES(sid2,0))
            check(a.CreateRestrictedToken(original,1,2,groups,0,None,0,None,C.byref(restricted)),"CreateRestrictedToken failed")
            r["is_restricted"]=bool(a.IsTokenRestricted(restricted))
            check(a.ImpersonateLoggedOnUser(restricted),"Reduced token impersonation failed")
            try:
                reduced={}
                for name,p in paths.items():
                    row={}
                    try:
                        row["read"]=p.read_bytes()==b"synthetic fixture"
                    except OSError as e:
                        row["read"]=False;row["read_winerror"]=e.winerror
                    try:
                        with (p.parent/"write-test.txt").open("xb") as out:
                            out.write(b"synthetic")
                        row["write"]=True
                    except OSError as e:
                        row["write"]=False;row["write_winerror"]=e.winerror
                    reduced[name]=row
                r["reduced_token"]=reduced
            finally:
                if not a.RevertToSelf():
                    # Do not continue running under an uncertain identity.
                    os._exit(2)
        r["python_temp_cleaned"]=not private.exists()
    finally:
        if restricted:k.CloseHandle(restricted)
        if original:k.CloseHandle(original)
        if sid1:k.LocalFree(sid1)
        if sid2:k.LocalFree(sid2)
        shutil.rmtree(inherited)
    r["inherited_temp_cleaned"]=not inherited.exists()
    r["cleanup"]=r["python_temp_cleaned"] and r["inherited_temp_cleaned"]

def main():
    r={"scope":"Synthetic temporary-directory access check","status":"FAIL","run_id":os.environ.get("GITHUB_RUN_ID"),"activation_sha":os.environ.get("GITHUB_SHA"),"attempt":os.environ.get("GITHUB_RUN_ATTEMPT"),"source_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),"image_version":os.environ.get("ImageVersion"),"python":sys.version.split()[0],"engine_executions":0,"acl_changes":0}
    try:
        check(sys.platform=="win32" and os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted" and os.environ.get("RUNNER_OS")=="Windows" and os.environ.get("RUNNER_ARCH")=="X64" and os.environ.get("GITHUB_EVENT_NAME")=="push" and r["attempt"]=="1" and os.environ.get("GITHUB_REF")==BRANCH and os.environ.get("GITHUB_REPOSITORY")=="Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch" and os.environ.get("LAP_PUBLIC_PILOT")=="true","Runner scope mismatch")
        r["administrator"]=bool(C.windll.shell32.IsUserAnAdmin())
        probe(r)
        check(r["cleanup"],"Cleanup failed")
        r["status"]="REVIEW_REQUIRED"
    except Exception as e:
        r["error"]=str(e) if isinstance(e,RuntimeError) else type(e).__name__
    print("LAP_PG_TEMP_ACCESS "+json.dumps(r,ensure_ascii=True,separators=(",",":")),flush=True)
    return 0 if r["status"]=="REVIEW_REQUIRED" else 1

if __name__ == "__main__":
    raise SystemExit("D128_METADATA_ONLY: inherited runner disabled")

if __name__=="__main__":
    sys.exit(main())
