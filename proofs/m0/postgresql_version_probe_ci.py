"""Bounded native loader diagnostic: system API-set resolution and exact signed version-only subprocesses."""
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path
sys.dont_write_bytecode=True
import postgresql_native_static_ci as native

ROOT=Path(__file__).resolve().parents[2]
DOC=ROOT/"docs/engineering/m0"
BRANCH="refs/heads/qa/p0-06-pg-version-probe-20261129"
def check(ok,msg):
    if not ok: raise RuntimeError(msg)

def contracts():
    previous=json.loads((DOC/"P0_B_POSTGRESQL_LOADER_DIAGNOSIS_RECEIPT.json").read_bytes())
    names=sorted({e["dll"] for rows in previous["imports_by_root"].values() for e in rows if e["resolution"]=="windows_api_set_virtual_unresolved"})
    check(len(names)==13 and all(re.fullmatch(r"api-ms-win-crt-[a-z]+-l1-1-0\.dll",n) for n in names),"Unexpected API-set inventory")
    # Only trusted OS API-set contracts, not archive DLLs; no global search-policy changes.
    k=ctypes.WinDLL("kernel32",use_last_error=True)
    k.LoadLibraryExW.argtypes=[wintypes.LPCWSTR,wintypes.HANDLE,wintypes.DWORD]
    k.LoadLibraryExW.restype=wintypes.HMODULE
    k.GetModuleFileNameW.argtypes=[wintypes.HMODULE,wintypes.LPWSTR,wintypes.DWORD]
    k.GetModuleFileNameW.restype=wintypes.DWORD
    k.FreeLibrary.argtypes=[wintypes.HMODULE];k.FreeLibrary.restype=wintypes.BOOL
    rows=[]
    sysdir=(Path(os.environ["SystemRoot"])/"System32").resolve()
    for n in names:
        ctypes.set_last_error(0)
        handle=k.LoadLibraryExW(n,None,0x800)
        error=ctypes.get_last_error()
        row={"contract":n,"loaded":bool(handle),"win32_error":0 if handle else error}
        if handle:
            try:
                buf=ctypes.create_unicode_buffer(32768)
                length=k.GetModuleFileNameW(handle,buf,len(buf))
                check(0<length<len(buf),"OS module identity unavailable")
                host=Path(buf.value)
                row["host"]=host.name.lower()
                row["system32_host"]=host.resolve().parent==sysdir
                check(row["system32_host"],"Unexpected API-set host location")
            finally:
                check(k.FreeLibrary(handle),"OS handle release failed")
        rows.append(row)
    return rows

def native_inputs(root,r,deadline):
    prior=json.loads((DOC/"P0_B_POSTGRESQL_NATIVE_STATIC_RECEIPT.json").read_bytes())
    extra=json.loads((DOC/"P0_B_POSTGRESQL_RUNTIME_EXTRA_NOTICES.json").read_bytes())
    n={}
    native.native_review(root,n,deadline)
    for key in ("publisher_sha256","archive","entries","expanded_bytes","engine_prefix","signatures","native_architectures","notices","vc_runtime_presence"):
        check(n[key]==prior[key],"Reviewed native input differs: "+key)
    known=extra["reviewed_inventory"]
    check(len(known)==7 and len(extra["documents"])==6,"Reviewed notice shape changed")
    for doc in extra["documents"]:
        check(hashlib.sha256(doc["text"].encode()).hexdigest()==doc["sha256"]==known[doc["path"]],"Reviewed notice text changed")
    found={}
    with zipfile.ZipFile(root/"native.zip") as z:
        for i in z.infolist():
            if i.is_dir() or not i.filename.startswith("pgsql/"):continue
            rel=i.filename[6:]
            if native.optional_component(rel):continue
            leaf=rel.rsplit("/",1)[-1].casefold()
            if native.notice_document(rel) or re.search(r"(?:^|[-_. ])(?:licen[cs]es?|copyright|notices?|copying)(?:[-_. ]|$)",leaf):
                if leaf.endswith((".dll",".exe",".py",".js",".css",".png",".svg",".json",".map",".pyc")):continue
                check(i.file_size<=native.NOTICE_CAP,"Notice bound")
                found[i.filename]=hashlib.sha256(z.read(i)).hexdigest()
    check(found==known,"Actual notice inventory changed")
    r.update(archive=n["archive"],signature_count=len(n["signatures"]),notice_count=len(found))
    bin=root/"x"/"pgsql"/"bin"
    # Same prior runtime filter, no optional executable launches.
    for f in bin.glob("*.exe"):
        if f.name not in native.REQUIRED:f.unlink()
    for f in bin.glob("wx*.dll"):f.unlink()
    return bin

def env_for(root,bin):
    allowed={"SYSTEMROOT","WINDIR","PATHEXT","COMSPEC","SYSTEMDRIVE","PROGRAMFILES","PROGRAMFILES(X86)"}
    env={k.upper():v for k,v in os.environ.items() if k.upper() in allowed}
    check("SYSTEMROOT" in env,"SYSTEMROOT missing")
    env["PATH"]=str(bin)+os.pathsep+str(Path(env["SYSTEMROOT"])/"System32")
    for k in ("TEMP","APPDATA","LOCALAPPDATA","USERPROFILE"):
        folder=root/k.lower();folder.mkdir()
        env[k]=str(folder)
    env["TMP"]=env["TEMP"];env["HOME"]=env["USERPROFILE"]
    check(len(env)==len({k.casefold() for k in env}),"Duplicate environment keys")
    return env

def version(bin,name,env,deadline):
    check(name in {"initdb.exe","postgres.exe"},"Scope violation")
    check(time.monotonic()<deadline,"Deadline")
    start=time.monotonic()
    # No arguments except --version. No database, no secrets, no existing service access.
    p=subprocess.run([str(bin/name),"--version"],cwd=bin,env=env,capture_output=True,timeout=20)
    stdout=p.stdout.decode("utf-8",errors="replace").strip()
    stderr=p.stderr.decode("utf-8",errors="replace").strip()
    match=bool(re.fullmatch(r"(?:initdb|postgres) \(PostgreSQL\) 18\.7(?:\s.*)?",stdout))
    return {"exe":name,"sha256":native.sha(bin/name),"exit_code":p.returncode,"ntstatus":hex(p.returncode & 0xffffffff),
            "version_matches":match,"version_line":stdout if match and len(stdout)<=120 else None,
            "stdout_bytes":len(p.stdout),"stderr_bytes":len(p.stderr),
            "output_sha256":hashlib.sha256(p.stdout+p.stderr).hexdigest(),"elapsed_seconds":round(time.monotonic()-start,3)}

def main():
    start=time.monotonic()
    r={"scope":"P0.06 system API-set and signed version-only diagnostic","status":"FAIL","stage":"precondition","run_id":os.environ.get("GITHUB_RUN_ID"),"attempt":os.environ.get("GITHUB_RUN_ATTEMPT"),"activation_sha":os.environ.get("GITHUB_SHA"),"source_sha256":native.sha(Path(__file__)),"image_version":os.environ.get("ImageVersion"),"started_utc":native.utc(),"cluster_started":False,"version_launches":[],"cleanup":False}
    root=None
    try:
        check(sys.platform=="win32" and os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted" and os.environ.get("RUNNER_OS")=="Windows" and os.environ.get("RUNNER_ARCH")=="X64" and r["attempt"]=="1" and os.environ.get("GITHUB_EVENT_NAME")=="push" and os.environ.get("GITHUB_REF")==BRANCH and os.environ.get("GITHUB_REPOSITORY")=="Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch" and os.environ.get("LAP_PUBLIC_PILOT")=="true","Runner scope mismatch")
        r["stage"]="api_set_load"
        r["contracts"]=contracts()
        if not all(x["loaded"] for x in r["contracts"]):
            r["stage"]="api_set_failure_no_archive_execution"
            r["status"]="REVIEW_REQUIRED"
            r["cleanup"]=True
        else:
            r["stage"]="native_rehydration"
            temp=Path(os.environ["RUNNER_TEMP"])
            check(shutil.disk_usage(temp).free>=5*1024**3,"Insufficient disk")
            with tempfile.TemporaryDirectory(prefix="lap-pg-version-",dir=temp) as d:
                root=Path(d)
                bin=native_inputs(root,r,start+720)
                env=env_for(root,bin)
                r["stage"]="version_only"
                r["environment_keys"]=sorted(env)
                for n in ("initdb.exe","postgres.exe"):
                    r["version_launches"].append(version(bin,n,env,start+780))
                r["stage"]="complete"
            r["cleanup"]=not root.exists()
            check(r["cleanup"],"Cleanup failed")
            r["status"]="REVIEW_REQUIRED"
    except Exception as e:
        r["error_type"]=type(e).__name__
        r["error"]=str(e) if isinstance(e,RuntimeError) else "Unexpected diagnostic exception; see stage"
        if root is not None:r["cleanup"]=not root.exists()
    r["elapsed_seconds"]=round(time.monotonic()-start,3)
    r["finished_utc"]=native.utc()
    print("LAP_PG_VERSION_DIAG "+json.dumps(r,ensure_ascii=True,separators=(",",":")),flush=True)
    return 0 if r["status"]=="REVIEW_REQUIRED" else 1

if __name__ == "__main__":
    raise SystemExit("D128_METADATA_ONLY: inherited runner disabled")

if __name__=="__main__":
    sys.exit(main())
