"""Static PE import closure for the exact previously verified PostgreSQL bundle. No native binary execution."""
import hashlib
import json
import os
import re
import shutil
import struct
import sys
import tempfile
import time
import zipfile
from pathlib import Path
sys.dont_write_bytecode=True
import postgresql_native_static_ci as native

ROOT=Path(__file__).resolve().parents[2]
DOC=ROOT/"docs/engineering/m0"
BRANCH="refs/heads/qa/p0-06-pg-loader-diagnosis-20261129"

def check(ok,msg):
    if not ok:
        raise RuntimeError(msg)

def imports(data):
    check(len(data)>=256 and data[:2]==b"MZ","Invalid PE")
    def u16(p):
        return struct.unpack_from("<H",data,p)[0]
    def u32(p):
        return struct.unpack_from("<I",data,p)[0]
    pe=u32(60)
    check(pe+24<=len(data) and data[pe:pe+4]==b"PE\0\0","Invalid PE signature")
    check(u16(pe+4)==0x8664,"Expected x64 PE")
    opt=pe+24
    size=u16(pe+20)
    count=u16(pe+6)
    check(u16(opt)==0x20b and 112<=size<=4096 and 0<count<=96 and opt+size+40*count<=len(data),"Invalid PE headers")
    dirs=u32(opt+108)
    sections=[]
    for j in range(count):
        p=opt+size+j*40
        sections.append((u32(p+12),u32(p+20),u32(p+16)))
    def offset(rva,n):
        for v,p,s in sections:
            if v<=rva and rva-v+n<=s and p+rva-v+n<=len(data):
                return p+rva-v
        raise RuntimeError("Unmapped PE RVA")
    def name(rva):
        p=offset(rva,1)
        end=data.find(b"\0",p,min(p+260,len(data)))
        check(end>p,"Invalid imported DLL name")
        raw=data[p:end].decode("ascii").lower()
        check(bool(re.fullmatch(r"[a-z0-9_.+-]+\.dll",raw)),"Unexpected DLL name")
        return raw
    result=[]
    for kind,idx,width in (("static",1,20),("delay",13,32)):
        if dirs<=idx:
            continue
        check(112+(idx+1)*8<=size,"Truncated directory")
        rva,length=struct.unpack_from("<II",data,opt+112+idx*8)
        if rva==0:
            continue
        check(length>=width and length<=1024*1024,"Invalid import directory size")
        ended=False
        for pos in range(0,length-width+1,width):
            p=offset(rva+pos,width)
            words=struct.unpack_from("<"+"I"*(width//4),data,p)
            if not any(words):
                ended=True
                break
            if kind=="delay":
                check(words[0]==1,"Unexpected legacy delay import")
                nrva=words[1]
            else:
                nrva=words[3]
            result.append((kind,name(nrva)))
        check(ended,"Unterminated import table")
    return sorted(set(result))

def self_test():
    b=bytearray(1024)
    b[:2]=b"MZ";struct.pack_into("<I",b,60,64);b[64:68]=b"PE\0\0"
    struct.pack_into("<HH",b,68,0x8664,1);struct.pack_into("<H",b,84,240)
    opt=88
    struct.pack_into("<H",b,opt,0x20b);struct.pack_into("<I",b,opt+108,16)
    struct.pack_into("<II",b,opt+112+8,0x1000,40)
    struct.pack_into("<II",b,opt+112+13*8,0x1040,64)
    struct.pack_into("<III",b,opt+240+12,0x1000,512,512)
    struct.pack_into("<I",b,512+12,0x1090)
    struct.pack_into("<II",b,512+64,1,0x10a0)
    b[512+144:512+153]=b"test.dll\0";b[512+160:512+169]=b"late.dll\0"
    check(imports(bytes(b))==[("delay","late.dll"),("static","test.dll")],"PE parser fixture failed")
    return "PASS_SOURCE_SELF_TEST_ONLY"

def analyse(root,receipt,deadline):
    prior=json.loads((DOC/"P0_B_POSTGRESQL_NATIVE_STATIC_RECEIPT.json").read_bytes())
    extra=json.loads((DOC/"P0_B_POSTGRESQL_RUNTIME_EXTRA_NOTICES.json").read_bytes())
    current={}
    native.native_review(root,current,deadline)
    for key in ("publisher_sha256","archive","entries","expanded_bytes","engine_prefix","signatures","native_architectures","notices","vc_runtime_presence"):
        check(current[key]==prior[key],"Verified native input differs: "+key)
    receipt["archive"]=current["archive"]
    receipt["signature_count"]=len(current["signatures"])
    with zipfile.ZipFile(root/"native.zip") as z:
        files,_=native.inventory(z)
        inventory={}
        for i in files:
            if not i.is_dir() and i.filename.lower().endswith(".dll"):
                inventory.setdefault(i.filename.rsplit("/",1)[-1].lower(),[]).append(i.filename)
        known=extra["reviewed_inventory"]
        check(len(known)==7 and all(hashlib.sha256(z.read(p)).hexdigest()==h for p,h in known.items()),"Reviewed notice hash mismatch")
    receipt["notice_count"]=len(known)
    bin=root/"x"/"pgsql"/"bin"
    lib=root/"x"/"pgsql"/"lib"
    system=Path(os.environ["SystemRoot"])
    system32=system/"System32"
    check(system32.is_dir() and native.pe_arch(system32/"kernel32.dll")=="0x8664","System32 x64 check")
    reviewed={x["path"] for x in current["signatures"]}
    by_name={p.name.lower():p for p in bin.glob("*.dll")}
    rows={}
    def scan(root_name):
        queue=[(bin/root_name,False)]
        seen=set()
        edges=[]
        while queue:
            p,delayed=queue.pop()
            key=(p.name.lower(),delayed)
            if key in seen:
                continue
            seen.add(key)
            check(len(seen)<=320 and time.monotonic()<deadline,"Closure bound")
            check(p.stat().st_size<=128*1024**2,"PE size bound")
            for kind,dep in imports(p.read_bytes()):
                is_delay=delayed or kind=="delay"
                other=by_name.get(dep)
                paths=inventory.get(dep,[])
                e={"importer":p.name.lower(),"dll":dep,"kind":kind,"delay_path":is_delay}
                if other is not None and not dep.startswith("wx"):
                    e["resolution"]="retained_signed_bin"
                    queue.append((other,is_delay))
                elif dep.startswith(("api-ms-win-","ext-ms-win-")):
                    e["resolution"]="windows_api_set_virtual_unresolved"
                elif (system32/dep).is_file():
                    e["resolution"]="system32_present"
                    e["arch"]=native.pe_arch(system32/dep)
                elif (system/dep).is_file():
                    e["resolution"]="windows_dir_present"
                    e["arch"]=native.pe_arch(system/dep)
                elif other is not None:
                    e["resolution"]="removed_by_runtime_wx_filter"
                    e["archive_paths"]=paths
                    queue.append((other,is_delay))
                elif paths:
                    e["resolution"]="archive_elsewhere_not_on_search_path"
                    e["archive_paths"]=paths
                    candidates=[lib/dep]
                    for candidate in candidates:
                        if candidate.is_file() and "pgsql/lib/"+candidate.name in reviewed:
                            queue.append((candidate,is_delay))
                else:
                    e["resolution"]="not_in_reviewed_search_locations"
                edges.append(e)
        return sorted(edges,key=lambda e:(e["importer"],e["dll"],e["kind"],e["delay_path"]))
    for n in native.REQUIRED:
        rows[n]=scan(n)
    receipt["imports_by_root"]=rows
    receipt["initdb_static_suspects"]=[e for e in rows["initdb.exe"] if not e["delay_path"] and e["resolution"] in {"removed_by_runtime_wx_filter","archive_elsewhere_not_on_search_path","not_in_reviewed_search_locations"}]
    receipt["limitations"]="Static import names only; no acquired binary load, export forwarder or dynamic LoadLibrary resolution; API set contracts are virtual, not missing-file findings. System DLLs not recursively traversed."

def main():
    start=time.monotonic()
    r={"scope":"P0.06 static loader diagnosis only","status":"FAIL","stage":"precondition","started_utc":native.utc(),"run_id":os.environ.get("GITHUB_RUN_ID"),"attempt":os.environ.get("GITHUB_RUN_ATTEMPT"),"activation_sha":os.environ.get("GITHUB_SHA"),"source_sha256":native.sha(Path(__file__)),"image_version":os.environ.get("ImageVersion"),"engine_executions":0,"cleanup":False}
    root=None
    try:
        check(sys.platform=="win32" and os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted" and os.environ.get("RUNNER_OS")=="Windows" and os.environ.get("RUNNER_ARCH")=="X64" and r["attempt"]=="1" and os.environ.get("GITHUB_EVENT_NAME")=="push" and os.environ.get("GITHUB_REF")==BRANCH and os.environ.get("GITHUB_REPOSITORY")=="Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch" and os.environ.get("LAP_PUBLIC_PILOT")=="true","Runner scope mismatch")
        r["self_test"]=self_test()
        temp=Path(os.environ["RUNNER_TEMP"])
        check(shutil.disk_usage(temp).free>=5*1024**3,"Insufficient disk")
        with tempfile.TemporaryDirectory(prefix="lap-pg-loader-",dir=temp) as d:
            root=Path(d);r["stage"]="native_static_imports"
            analyse(root,r,start+720)
        r["cleanup"]=not root.exists()
        check(r["cleanup"],"Cleanup failed")
        r["status"]="REVIEW_REQUIRED";r["stage"]="complete"
    except Exception as e:
        r["error_type"]=type(e).__name__
        r["error"]=str(e) if isinstance(e,RuntimeError) else "Unexpected parser or I/O failure"
        if root is not None:r["cleanup"]=not root.exists()
    r["elapsed_seconds"]=round(time.monotonic()-start,3)
    print("LAP_PG_LOADER_DIAG "+json.dumps(r,ensure_ascii=True,separators=(",",":")),flush=True)
    return 0 if r["status"]=="REVIEW_REQUIRED" else 1

if __name__ == "__main__":
    raise SystemExit("D128_METADATA_ONLY: inherited runner disabled")

if __name__=="__main__":
    sys.exit(main())
