"""P0.06 native archive static review, never execute acquired binaries."""
import ctypes
import datetime
import hashlib
import json
import os
import re
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

URL="https://get.enterprisedb.com/postgresql/postgresql-18.7-2-windows-x64-binaries.zip"
EXPECTED="74f3740a2e7844118857f297c2067d226f8f2b0652de96022ce54bb27cd60a79"
ARCHIVE_CAP=400*1024**2
EXPANDED_CAP=2*1024**3
ENTRY_CAP=30000
NOTICE_CAP=512*1024
REQUIRED=("postgres.exe","initdb.exe","pg_ctl.exe","psql.exe","pg_dump.exe","pg_restore.exe")
BRANCH="refs/heads/qa/p0-06-pg-native-static-corrected-20261129"

def check(ok,message):
    if not ok:
        raise RuntimeError(message)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise RuntimeError("Unexpected redirect from reviewed publisher URL")

def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):
            h.update(block)
    return h.hexdigest()

def fetch(url,cap,deadline,destination=None):
    opener=urllib.request.build_opener(NoRedirect())
    req=urllib.request.Request(url,headers={"User-Agent":"LaPioche-Feasibility/1.0","Accept-Encoding":"identity"})
    with opener.open(req,timeout=30) as response:
        check(response.geturl()==url and response.status==200,"Unexpected response URL/status")
        check(response.headers.get("Content-Encoding","identity").lower()=="identity","Unexpected content encoding")
        length=response.headers.get("Content-Length")
        if length is not None:
            check(length.isdecimal() and 0<int(length)<=cap,"Publisher Content-Length out of bounds")
        if destination is not None:
            check(length is not None,"Archive Content-Length required")
        data=bytearray()
        count=0
        h=hashlib.sha256()
        out=destination.open("xb") if destination else None
        try:
            while True:
                check(time.monotonic()<deadline,"Acquisition deadline exceeded")
                block=response.read(1024*1024 if out else cap+1)
                if not block:
                    break
                count+=len(block)
                check(count<=cap,"Response exceeded byte cap")
                h.update(block)
                if out:
                    out.write(block)
                else:
                    data.extend(block)
        finally:
            if out:
                out.close()
        check(count>0 and (length is None or int(length)==count),"Response length mismatch")
        return {"bytes":count,"sha256":h.hexdigest(),"content_length":int(length) if length else None},bytes(data)

def checksum(data):
    text=data.decode("utf-8-sig").strip()
    m=re.fullmatch(r"([0-9a-fA-F]{64})(?:[ \t]+\*?postgresql-18\.7-2-windows-x64-binaries\.zip)?",text)
    check(m is not None,"Unrecognised publisher checksum format")
    check(m.group(1).lower()==EXPECTED,"Publisher checksum differs from reviewed candidate")
    return m.group(1).lower()

def safe_name(name):
    check(not name.startswith("/") and "\\" not in name and not name.startswith("~"),"Unsafe archive path")
    parts=name.rstrip("/").split("/")
    for p in parts:
        check(bool(p) and p not in {".",".."} and not p.endswith(("."," ")) and
              not re.search(r'[\x00-\x1f<>:"|?*]',p) and
              not re.fullmatch(r"(?i)(CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])(?:\..*)?",p),
              "Unsafe Windows archive path component")
    return parts

def inventory(z):
    items=z.infolist()
    check(0<len(items)<=ENTRY_CAP,"Archive entry count exceeded")
    seen={}
    implicit={}
    total=0
    for info in items:
        parts=safe_name(info.filename)
        k="/".join(parts).casefold()
        check(k not in seen,"Duplicate or case-colliding archive entry")
        seen[k]=info.is_dir()
        for i in range(1,len(parts)):
            parent="/".join(parts[:i])
            pk=parent.casefold()
            check(pk not in implicit or implicit[pk]==parent,"Case-colliding implicit directory")
            implicit[pk]=parent
        mode=info.external_attr>>16
        check(stat.S_IFMT(mode) in (0,stat.S_IFREG,stat.S_IFDIR) and not (info.external_attr&0x400),
              "Unsupported symlink, reparse or special archive entry")
        check(info.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED) and not info.flag_bits&1,
              "Unsupported compression or encrypted entry")
        total+=info.file_size
        check(total<=EXPANDED_CAP,"Expanded size cap exceeded")
    check(all(seen.get(k,True) for k in implicit),"File/directory collision")
    return items,total

def pe_arch(path):
    with path.open("rb") as f:
        check(f.read(2)==b"MZ","Native binary missing MZ")
        f.seek(60); offset=struct.unpack("<I",f.read(4))[0]
        check(64<=offset<=1024*1024,"Invalid PE offset")
        f.seek(offset);check(f.read(4)==b"PE\0\0","Native binary missing PE")
        return hex(struct.unpack("<H",f.read(2))[0])

def self_test():
    import io
    for bad in ("../a","/a","C:/a","a\\b","a/NUL.txt","a/b."):
        try:
            safe_name(bad)
        except RuntimeError:
            continue
        raise RuntimeError("Unsafe path self-test failed")
    check(checksum((EXPECTED+" *"+URL.rsplit("/",1)[1]+"\n").encode())==EXPECTED,"Checksum parser")
    data=io.BytesIO()
    with zipfile.ZipFile(data,"w") as z:
        z.writestr("pgsql/bin/one.exe",b"fixture")
    with zipfile.ZipFile(data) as z:
        check(inventory(z)[1]==7,"Inventory self-test")
    check(notice_document("doc/LICENSE.txt") and notice_document("doc/legalnotice.html"),"Notice parser self-test")
    check(not notice_document("license/code.js") and not notice_document("license/data.bin"),"Notice false positive self-test")
    check(optional_component("pgAdmin 4/runtime/LICENSE.txt") and not optional_component("share/LICENSE.txt"),"Optional component scope self-test")
    return "PASS_SOURCE_SELF_TEST_ONLY"

def optional_component(relative):
    top=relative.split("/",1)[0].casefold()
    return top in {"pgadmin","pgadmin 4","pgadmin4","stackbuilder","stack builder"}

def notice_document(relative):
    # Only actual document basenames, not arbitrary descendants of notice directories.
    leaf=relative.rsplit("/",1)[-1].casefold()
    return bool(re.fullmatch(r"(?:licen[cs]e|copying|copyright|notices?|third[-_ .]?party[-_ .]?(?:notices?|licen[cs]es?)|legalnotice|legal[-_ .]notice)(?:[-_ .][a-z0-9_ .-]+)?",leaf)
        and not leaf.endswith((".dll",".exe",".py",".js",".css",".png",".svg",".json",".map",".pyc",".woff",".woff2")))

def native_review(root,receipt,deadline):
    receipt["stage"]="publisher_checksum"
    metadata,data=fetch(URL+".sha256",4096,deadline)
    receipt["checksum_response"]=metadata
    receipt["publisher_sha256"]=checksum(data)
    receipt["stage"]="archive"
    archive=root/"native.zip"
    meta,_=fetch(URL,ARCHIVE_CAP,deadline,archive)
    receipt["archive"]=meta
    check(meta["sha256"]==EXPECTED and sha(archive)==EXPECTED,"Native archive hash mismatch")
    receipt["stage"]="inventory"
    extracted=root/"x";extracted.mkdir()
    with zipfile.ZipFile(archive) as z:
        items,total=inventory(z)
        receipt["entries"]=len(items)
        receipt["expanded_bytes"]=total
        files=[i for i in items if not i.is_dir()]
        roots={i.filename.split("/")[0] for i in files}
        receipt["top_level"]=sorted(roots)
        exe_candidates=[i.filename for i in files if i.filename.lower().endswith("/bin/postgres.exe") or i.filename.lower()=="bin/postgres.exe"]
        check(len(exe_candidates)==1,"Expected one engine layout")
        prefix=exe_candidates[0][:-len("bin/postgres.exe")]
        receipt["engine_prefix"]=prefix
        natives=[]
        optional=[]
        notices=[]
        receipt["notices"]=notices
        notice_text_bytes=0
        unique_notices={}
        required_overflow=False
        for i in files:
            name=i.filename
            relative=name[len(prefix):] if name.startswith(prefix) else ""
            low=relative.lower()
            is_native=(low.startswith("bin/") and low.endswith((".exe",".dll")) or
                       low.startswith("lib/") and low.endswith(".dll"))
            is_notice=notice_document(relative)
            excluded=optional_component(relative)
            if is_native:
                natives.append(name)
            elif name.lower().endswith((".exe",".dll",".bat",".cmd",".ps1",".msi")):
                optional.append(name)
            if is_notice:
                # Inventory all named documents, including unused optional components.
                h=hashlib.sha256()
                with z.open(i) as doc:
                    for block in iter(lambda:doc.read(65536),b""):
                        check(time.monotonic()<deadline,"Notice inventory deadline exceeded")
                        h.update(block)
                hash_=h.hexdigest()
                notices.append({"path":name,"bytes":i.file_size,"sha256":hash_,
                                "review_scope":"excluded_optional_not_executed" if excluded else "engine_or_unknown"})
                if not excluded and hash_ not in unique_notices:
                    if i.file_size>NOTICE_CAP or notice_text_bytes+i.file_size>NOTICE_CAP:
                        required_overflow=True
                        continue
                    content=z.read(i)
                    notice_text_bytes+=len(content)
                    text=content.decode("utf-8-sig",errors="replace")
                    unique_notices[hash_]=text
        receipt["notices"]=notices
        receipt["notice_text_bytes"]=notice_text_bytes
        receipt["optional_executable_count"]=len(optional)
        receipt["optional_executable_paths"]=optional
        check(len(json.dumps(optional).encode("utf-8"))<=NOTICE_CAP,"Optional executable inventory exceeded bounded log size")
        check(any(n["review_scope"]=="engine_or_unknown" for n in notices),"No engine rights documents found")
        for hash_,text in unique_notices.items():
            print("LAP_PG_NOTICE "+json.dumps({"sha256":hash_,"text":text},ensure_ascii=True,separators=(",",":")),flush=True)
        check(not required_overflow,"Actual engine/unknown notice text exceeds unchanged review limit")
        check(all(prefix+"bin/"+n in natives for n in REQUIRED),"Required PostgreSQL binary missing")
        receipt["stage"]="extraction_for_static_signature_review"
        # Only bin/lib native files needed for static signature inspection; no optional extraction.
        for i in (x for x in files if x.filename in set(natives)):
            check(time.monotonic()<deadline,"Extraction deadline exceeded")
            dest=extracted.joinpath(*safe_name(i.filename))
            if i.is_dir():
                dest.mkdir(parents=True,exist_ok=True)
                continue
            dest.parent.mkdir(parents=True,exist_ok=True)
            with z.open(i) as src,dest.open("xb") as dst:
                shutil.copyfileobj(src,dst,1024*1024)
            check(dest.stat().st_size==i.file_size,"Extracted size differs")
    receipt["stage"]="signature_review"
    paths=[{"path":n,"file":str(extracted.joinpath(*n.split("/")))} for n in natives]
    manifest=root/"signature-input.json"
    manifest.write_text(json.dumps(paths),encoding="utf-8")
    ps=root/"verify.ps1"
    ps.write_text(r'''
param([string]$Manifest)
$ErrorActionPreference='Stop'
$rows=Get-Content -LiteralPath $Manifest -Raw | ConvertFrom-Json
$result=@(foreach($row in $rows){
    $s=Get-AuthenticodeSignature -LiteralPath $row.file
    [pscustomobject]@{path=$row.path;status=$s.Status.ToString();subject=$s.SignerCertificate.Subject;
        issuer=$s.SignerCertificate.Issuer;thumbprint=$s.SignerCertificate.Thumbprint;
        timestamp_thumbprint=$s.TimeStamperCertificate.Thumbprint}
})
ConvertTo-Json -InputObject $result -Depth 4 -Compress
''',encoding="utf-8")
    remaining=int(deadline-time.monotonic())
    check(remaining>=30,"Insufficient time for signature verification")
    pwsh=shutil.which("pwsh.exe")
    check(bool(pwsh),"Existing PowerShell required")
    proc=subprocess.run([pwsh,"-NoLogo","-NoProfile","-NonInteractive","-File",str(ps),str(manifest)],
        capture_output=True,encoding="utf-8",errors="replace",timeout=min(remaining,360))
    receipt["signature_command_exit"]=proc.returncode
    check(proc.returncode==0,"Authenticode verification command failed")
    signed=json.loads(proc.stdout)
    check(len(signed)==len(natives) and {x["path"] for x in signed}==set(natives),"Incomplete signature results")
    receipt["signatures"]=signed
    receipt["native_binary_count"]=len(natives)
    receipt["native_architectures"]={n:pe_arch(extracted.joinpath(*n.split("/"))) for n in natives}
    check(all(receipt["native_architectures"][prefix+"bin/"+n]=="0x8664" for n in REQUIRED),"Required engine executable not x64")
    check(all(x["status"]=="Valid" and re.search(r"(?i)(?:^|,\s*)(?:CN|O)=EnterpriseDB Corporation(?:,|$)",x["subject"] or "")
              and x["thumbprint"] and x["timestamp_thumbprint"] for x in signed),"Native signature/publisher/timestamp gate failed")
    system=Path(os.environ["SystemRoot"])/"System32"
    receipt["vc_runtime_presence"]={name:(system/name).is_file() for name in
        ("vcruntime140.dll","vcruntime140_1.dll","msvcp140.dll","ucrtbase.dll")}
    receipt["stage"]="static_review_complete"

def main():
    receipt={"scope":"P0.06 static native archive review only","status":"FAIL","started_utc":utc(),
             "run_id":os.environ.get("GITHUB_RUN_ID"),"run_attempt":os.environ.get("GITHUB_RUN_ATTEMPT"),
             "activation_sha":os.environ.get("GITHUB_SHA"),"source_sha256":sha(Path(__file__)),
             "runner_environment":os.environ.get("RUNNER_ENVIRONMENT"),"runner_os":os.environ.get("RUNNER_OS"),
             "runner_arch":os.environ.get("RUNNER_ARCH"),"image_version":os.environ.get("ImageVersion"),
             "artifact_upload":False,"persistent_cache":False,"engine_executions":0,"cleanup":False}
    root=None
    start=time.monotonic()
    try:
        check(sys.platform=="win32" and os.environ.get("GITHUB_ACTIONS")=="true" and
              receipt["runner_environment"]=="github-hosted" and receipt["runner_os"]=="Windows" and
              receipt["runner_arch"]=="X64" and receipt["run_attempt"]=="1" and
              os.environ.get("GITHUB_EVENT_NAME")=="push" and os.environ.get("GITHUB_REF")==BRANCH and
              os.environ.get("GITHUB_REPOSITORY")=="Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch" and
              os.environ.get("LAP_PUBLIC_PILOT")=="true","Hosted public pilot scope mismatch")
        receipt["administrator"]=bool(ctypes.windll.shell32.IsUserAnAdmin())
        receipt["self_test"]=self_test()
        temp=Path(os.environ["RUNNER_TEMP"])
        check(shutil.disk_usage(temp).free>=5*1024**3,"Insufficient disk headroom")
        with tempfile.TemporaryDirectory(prefix="lap-pg-static-",dir=temp) as owned:
            root=Path(owned)
            native_review(root,receipt,start+720)
        receipt["cleanup"]=not root.exists()
        check(receipt["cleanup"],"Owned directory cleanup failed")
        receipt["status"]="REVIEW_REQUIRED"
    except Exception as e:
        receipt["error_type"]=type(e).__name__
        receipt["error"]=str(e) if isinstance(e,RuntimeError) else "Unexpected error; stage and exception type retained"
        if root is not None:
            receipt["cleanup"]=not root.exists()
    receipt["finished_utc"]=utc()
    receipt["elapsed_seconds"]=round(time.monotonic()-start,3)
    print("LAP_PG_STATIC_RECEIPT "+json.dumps(receipt,ensure_ascii=True,separators=(",",":")),flush=True)
    return 0 if receipt["status"]=="REVIEW_REQUIRED" else 1

if __name__ == "__main__":
    raise SystemExit("D128_METADATA_ONLY: inherited runner disabled")

if __name__=="__main__":
    sys.exit(main())
