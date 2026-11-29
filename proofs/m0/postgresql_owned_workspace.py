"""Fail-closed job-owned directory selection. No ACL modifications or privilege bypass."""
import ctypes as C
from ctypes import wintypes as W
from contextlib import contextmanager
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import uuid

def check(ok,message):
    if not ok: raise RuntimeError(message)

def no_reparse(path):
    for p in (path,*path.parents):
        st=p.lstat()
        check(not getattr(st,"st_file_attributes",0)&stat.FILE_ATTRIBUTE_REPARSE_POINT,"Reparse-point path rejected")

# Only inspect DACL, owner and rules. No identity/path values in receipt.
def acl(path):
    ps=shutil.which("pwsh.exe")
    check(bool(ps),"PowerShell required for ACL review")
    env=dict(os.environ)
    env["LAP_ACL_TARGET"]=str(path)
    script=r'''
$ErrorActionPreference='Stop'
$target=Get-Acl -LiteralPath $env:LAP_ACL_TARGET
$me=[System.Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$owner=$target.GetOwner([System.Security.Principal.SecurityIdentifier]).Value
$allowed=@($me,'S-1-5-18','S-1-5-32-544')
$rules=@($target.GetAccessRules($true,$true,[System.Security.Principal.SecurityIdentifier]))
$bad=0
foreach($rule in $rules) {
    if($rule.AccessControlType -ne [System.Security.AccessControl.AccessControlType]::Allow) { continue }
    $sid=$rule.IdentityReference.Value
    $creator=($sid -eq 'S-1-3-0') -and (($rule.PropagationFlags -band [System.Security.AccessControl.PropagationFlags]::InheritOnly) -ne 0)
    if(($sid -notin $allowed) -and (-not $creator)) { $bad++ }
}
# Reject null/empty DACL, broad allow rules and unrelated owner. Do not emit actual SIDs.
$raw=[System.Security.AccessControl.RawSecurityDescriptor]::new($target.GetSecurityDescriptorBinaryForm(),0)
[pscustomobject]@{owner_allowed=($owner -in $allowed);rule_count=$rules.Count;unexpected_allow_count=$bad;dacl_present=($null -ne $raw.DiscretionaryAcl);protected=$target.AreAccessRulesProtected} | ConvertTo-Json -Compress
'''
    p=subprocess.run([ps,"-NoLogo","-NoProfile","-NonInteractive","-Command",script],env=env,capture_output=True,encoding="utf-8",errors="replace",timeout=20)
    check(p.returncode==0,"ACL inspection failed")
    return json.loads(p.stdout)

def require_private(path):
    no_reparse(path)
    r=acl(path)
    check(r["owner_allowed"] and r["rule_count"]>0 and r["unexpected_allow_count"]==0 and r["dacl_present"],"Inherited ACL not job-private")
    return r

def reduced_access(root):
    # Same group-disable flags as upstream PostgreSQL; diagnostic only.
    a=C.WinDLL("advapi32",use_last_error=True)
    k=C.WinDLL("kernel32",use_last_error=True)
    class SID_AND_ATTRIBUTES(C.Structure):
        _fields_=[("Sid",C.c_void_p),("Attributes",W.DWORD)]
    k.GetCurrentProcess.argtypes=[];k.GetCurrentProcess.restype=W.HANDLE
    k.CloseHandle.argtypes=[W.HANDLE];k.CloseHandle.restype=W.BOOL
    k.LocalFree.argtypes=[C.c_void_p];k.LocalFree.restype=C.c_void_p
    a.OpenProcessToken.argtypes=[W.HANDLE,W.DWORD,C.POINTER(W.HANDLE)];a.OpenProcessToken.restype=W.BOOL
    a.ConvertStringSidToSidW.argtypes=[W.LPCWSTR,C.POINTER(C.c_void_p)];a.ConvertStringSidToSidW.restype=W.BOOL
    a.CreateRestrictedToken.argtypes=[W.HANDLE,W.DWORD,W.DWORD,C.POINTER(SID_AND_ATTRIBUTES),W.DWORD,C.c_void_p,W.DWORD,C.c_void_p,C.POINTER(W.HANDLE)];a.CreateRestrictedToken.restype=W.BOOL
    a.ImpersonateLoggedOnUser.argtypes=[W.HANDLE];a.ImpersonateLoggedOnUser.restype=W.BOOL
    a.RevertToSelf.argtypes=[];a.RevertToSelf.restype=W.BOOL
    a.CheckTokenMembership.argtypes=[W.HANDLE,C.c_void_p,C.POINTER(W.BOOL)];a.CheckTokenMembership.restype=W.BOOL
    original=W.HANDLE();restricted=W.HANDLE();sid1=C.c_void_p();sid2=C.c_void_p()
    child=root/"synthetic";child.mkdir()
    f=child/"fixture.txt";f.write_bytes(b"synthetic")
    try:
        require_private(child);require_private(f)
        check(a.OpenProcessToken(k.GetCurrentProcess(),0x0002|0x0008|0x0001,C.byref(original)),"OpenProcessToken failed")
        check(a.ConvertStringSidToSidW("S-1-5-32-544",C.byref(sid1)),"Administrator SID failed")
        check(a.ConvertStringSidToSidW("S-1-5-32-547",C.byref(sid2)),"Power Users SID failed")
        groups=(SID_AND_ATTRIBUTES*2)(SID_AND_ATTRIBUTES(sid1,0),SID_AND_ATTRIBUTES(sid2,0))
        check(a.CreateRestrictedToken(original,1,2,groups,0,None,0,None,C.byref(restricted)),"CreateRestrictedToken failed")
        check(a.ImpersonateLoggedOnUser(restricted),"Reduced impersonation failed")
        try:
            memberships=[]
            for sid in (sid1,sid2):
                member=W.BOOL()
                check(a.CheckTokenMembership(None,sid,C.byref(member)),"Reduced group check failed")
                memberships.append(bool(member.value))
            check(not any(memberships),"Privileged group remains enabled")
            check(f.read_bytes()==b"synthetic","Reduced file read failed")
            with (root/"write-test.txt").open("xb") as out:
                out.write(b"synthetic")
            with (child/"write-test.txt").open("xb") as out:
                out.write(b"synthetic")
        finally:
            if not a.RevertToSelf():os._exit(2)
        check((root/"write-test.txt").read_bytes()==b"synthetic" and (child/"write-test.txt").read_bytes()==b"synthetic","Owner readback failed")
        require_private(root/"write-test.txt")
        require_private(child/"write-test.txt")
        return {"administrator_group_enabled":memberships[0],"power_users_group_enabled":memberships[1],"read":True,"root_write":True,"nested_write":True}
    finally:
        if restricted:k.CloseHandle(restricted)
        if original:k.CloseHandle(original)
        if sid1:k.LocalFree(sid1)
        if sid2:k.LocalFree(sid2)
        shutil.rmtree(child)
        (root/"write-test.txt").unlink(missing_ok=True)

@contextmanager
def owned_root(result):
    # Both are existing directories on an ephemeral standard hosted VM. Never create or alter parents.
    choices=[("runner_temp",Path(os.environ["RUNNER_TEMP"])),("runner_user_temp",Path(os.environ["LOCALAPPDATA"])/"Temp")]
    result["workspace_gate"]=[]
    selected=None
    for label,parent in choices:
        row={"candidate":label,"accepted":False,"cleanup":True}
        result["workspace_gate"].append(row)
        root=None
        try:
            check(parent.is_dir(),"Candidate parent absent")
            row["parent_acl"]=acl(parent)
            require_private(parent)
            check(shutil.disk_usage(parent).free>=5*1024**3,"Insufficient disk headroom")
            candidate=parent/("lap-pg-runtime-"+uuid.uuid4().hex)
            candidate.mkdir(exist_ok=False)
            root=candidate
            row["root_acl"]=require_private(root)
            row["reduced_access"]=reduced_access(root)
            check(not any(root.iterdir()),"Synthetic fixture cleanup incomplete")
            row["accepted"]=True
            selected=root
            break
        except Exception as e:
            row["error"]=str(e) if isinstance(e,RuntimeError) else type(e).__name__
            if root is not None:
                shutil.rmtree(root)
                row["cleanup"]=not root.exists()
                check(row["cleanup"],"Rejected owned root cleanup failed")
    check(selected is not None,"No verified private inherited directory; stop before acquisition")
    result["workspace_acl_verified"]=True
    result["acl_changes"]=0
    try:
        yield selected
    finally:
        if not result.get("retain_owned_root",False):
            shutil.rmtree(selected)
