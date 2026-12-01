"""D-150 diagnostic only. Never extract, install, execute, or accept archive contents."""
import base64, gzip, hashlib, http.client, io, json, re, ssl, subprocess, sys, tarfile, time
from pathlib import Path

OP = "LAP-P011-D150-GEOJSON-20261201"
HOST = "registry.npmjs.org"
PATH = "/@types/geojson/-/geojson-7946.0.16.tgz"
INTEGRITY = "sha512-6C8nqWur3j98U6+lXDfTUWIfgvZU+EumvpHKcYjujKH7woYyLj2sUmff0tRhrqM7BohUw7Pz3ZB1jj2gW9Fvmg=="
M = 1024**2
PRIOR = (8441876, 41809920, 1593)
CAP = min(16*M, 64*M-PRIOR[0])
EXP = min(64*M, 128*M-PRIOR[1])
ENT = min(5000, 15000-PRIOR[2])
START = time.monotonic()

class Hold(Exception): pass
def need(ok, code):
    if not ok: raise Hold(code)
def octal(v):
    s=v.strip(b"\0 ")
    need(bool(s) and re.fullmatch(rb"[0-7]+",s) is not None,"OCTAL")
    return int(s,8)
def field(v):
    a,sep,b=v.partition(b"\0")
    need(not any(b),"AMBIGUOUS_FIELD")
    try: return a.decode("utf-8","strict")
    except UnicodeError: raise Hold("UTF8")
def safe_name(name, directory=False):
    if directory and name.endswith("/"): name=name[:-1]
    parts=name.split("/")
    need(len(name)<=512 and all(not re.fullmatch(r"(?i)(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?",p) for p in parts),"RESERVED_OR_LONG_PATH")
    need(all(p not in ("",".","..") and not p.endswith((" ",".")) and not re.search(r'[\x00-\x1f\x7f\\:*?"<>|]',p) for p in parts),"UNSAFE_PATH")
    return name

def scan(raw, rows, limit=ENT):
    need(len(raw)<=EXP and len(raw)%512==0,"ALIGNMENT_OR_CAP")
    pos=0; seen={}; first=None; roots=set()
    while pos+512<=len(raw):
        offset=pos; h=raw[pos:pos+512]; pos+=512
        if not any(h):
            need(len(raw)-pos>=512 and not any(raw[pos:]),"TRAILER")
            return {"first_original_nonregular":first,"roots":sorted(roots),"entries":len(rows),"manifest_paths":[r["path"] for r in rows if r.get("path","").endswith("/package.json") and r["typeflag_hex"] in ("30","00")]}
        need(len(rows)<limit,"ENTRY_CAP")
        flag=h[156:157]
        row={"offset":offset,"typeflag_hex":flag.hex(),"raw_name_hex":h[:100].rstrip(b"\0").hex(),"raw_prefix_hex":h[345:500].rstrip(b"\0").hex()}
        rows.append(row)
        row["checksum_stored"]=octal(h[148:156]);row["checksum_computed"]=sum(h[:148])+256+sum(h[156:])
        need(row["checksum_stored"]==row["checksum_computed"],"CHECKSUM")
        row["size"]=octal(h[124:136])
        need(h[257:263] in (b"ustar\0",b"ustar ",b"\0"*6),"FORMAT")
        name=field(h[:100]); prefix=field(h[345:500])
        need(not prefix or h[257:263]==b"ustar\0","PREFIX")
        if prefix: name=prefix+"/"+name
        row["path"]=name
        if flag not in (b"0",b"\0") and first is None: first=dict(row)
        # Report type before stopping, but never treat the archive as accepted.
        need(flag in (b"0",b"\0",b"5"),"UNSAFE_OR_UNREVIEWED_TYPE")
        need(not any(h[157:257]),"LINK_METADATA")
        directory=flag==b"5"
        need(not directory or row["size"]==0,"DIRECTORY_SIZE")
        name=safe_name(name,directory); row["path"]=name
        key=name.casefold(); need(key not in seen,"DUPLICATE_PATH")
        for i in range(1,len(key.split("/"))):
            ancestor="/".join(key.split("/")[:i])
            need(seen.get(ancestor)!=False,"FILE_ANCESTOR")
        need(directory or not any(x.startswith(key+"/") for x in seen),"FILE_DESCENDANT")
        seen[key]=directory; roots.add(name.split("/")[0])
        end=pos+row["size"]; pad=pos+((row["size"]+511)//512)*512
        row["data_offset"]=pos; row["next_offset"]=pad
        need(pad<=len(raw) and not any(raw[end:pad]),"MEMBER_BOUNDS")
        pos=pad
    raise Hold("NO_TRAILER")

def fixture(items):
    b=io.BytesIO()
    with tarfile.open(fileobj=b,mode="w",format=tarfile.USTAR_FORMAT) as t:
        for name,flag in items:
            info=tarfile.TarInfo(name);info.type=flag
            if flag in (tarfile.SYMTYPE,tarfile.LNKTYPE): info.linkname="target"
            if flag==tarfile.REGTYPE: info.size=1;t.addfile(info,io.BytesIO(b"x"))
            else: t.addfile(info)
    return b.getvalue()
def selftest():
    results=[]
    def check(label,raw,expected=None,limit=ENT):
        rows=[]
        try: s=scan(raw,rows,limit);actual="DIAGNOSTIC" 
        except Hold as e: actual=str(e)
        need(actual==(expected or "DIAGNOSTIC"),"SELFTEST_"+label)
        results.append(label)
        return rows
    check("regular",fixture([("package/package.json",b"0")]))
    d=check("directory",fixture([("geojson",b"5"),("geojson/package.json",b"0")]))
    need(d[0]["typeflag_hex"]=="35" and d[0]["size"]==0,"SELFTEST_DIRECTORY_METADATA")
    for label,flag in [("symlink",b"2"),("hardlink",b"1"),("device",b"3"),("sparse",b"S"),("gnu",b"L"),("pax",b"x"),("fifo",b"6")]:
        # Patch a regular header to avoid tarfile's extension interpretation.
        raw=bytearray(fixture([("package/a",b"0")]))
        raw[156:157]=flag;raw[148:156]=b"        ";raw[148:156]=("%06o\0 "%sum(raw[:512])).encode()
        rows=check(label,bytes(raw),"UNSAFE_OR_UNREVIEWED_TYPE")
        need(rows[0]["typeflag_hex"]==flag.hex(),"SELFTEST_TYPE")
    check("duplicate",fixture([("package/a",b"0"),("package/A",b"0")]),"DUPLICATE_PATH")
    check("traversal",fixture([("package/../a",b"0")]),"UNSAFE_PATH")
    check("alternate_root",fixture([("geojson/package.json",b"0")]))
    bad=bytearray(fixture([("package/a",b"0")]));bad[0]^=1
    check("checksum",bytes(bad),"CHECKSUM")
    check("entry_cap",fixture([("package/a",b"0"),("package/b",b"0")]),"ENTRY_CAP",1)
    check("alignment",b"x","ALIGNMENT_OR_CAP")
    check("reserved",fixture([("package/CON.txt",b"0")]),"RESERVED_OR_LONG_PATH")
    check("file_ancestor",fixture([("package/a",b"0"),("package/a/b",b"0")]),"FILE_ANCESTOR")
    check("file_descendant",fixture([("package/a/b",b"0"),("package/a",b"0")]),"FILE_DESCENDANT")
    return results

def child():
    r={"bytes":0,"ok":False}
    conn=http.client.HTTPSConnection(HOST,timeout=19,context=ssl.create_default_context())
    try:
        conn.request("GET",PATH,headers={"Accept-Encoding":"identity","Connection":"close","User-Agent":"LaPioche-D150-diagnostic/1"})
        res=conn.getresponse();r["status"]=res.status
        headers={k.lower():v for k,v in res.getheaders()}
        for k in ("content-length","content-range","content-encoding","transfer-encoding","etag"):
            need(sum(a.lower()==k for a,v in res.getheaders())<=1,"DUPLICATE_HEADER")
        need(res.status==200 and "content-range" not in headers,"HTTP_STATUS")
        need(headers.get("content-encoding","identity").lower()=="identity","ENCODING")
        need(headers.get("content-type","").split(";")[0].lower() in ("application/octet-stream","application/gzip","application/x-gzip","application/x-tar"),"CONTENT_TYPE")
        need(not ("content-length" in headers and "transfer-encoding" in headers),"FRAMING")
        need(headers.get("transfer-encoding","chunked").lower()=="chunked","TRANSFER_ENCODING")
        cl=headers.get("content-length")
        need(cl is None or (cl.isdigit() and 0<int(cl)<=CAP),"LENGTH")
        data=bytearray()
        while True:
            left=CAP-len(data)
            need(left>0 or res.length==0 or res.isclosed(),"COMPRESSED_CAP")
            if left==0: break
            chunk=res.read1(min(left,65536))
            if not chunk: break
            data.extend(chunk);r["bytes"]=len(data)
        need(cl is None or len(data)==int(cl),"LENGTH_MISMATCH")
        need(len(data)==3385,"FROZEN_LENGTH")
        r.update(ok=True,body=base64.b64encode(data).decode())
    except Hold as e:r["error"]=str(e)
    except Exception as e:r["error"]=type(e).__name__
    finally:conn.close()
    print(json.dumps(r,ensure_ascii=True))

def main():
    import os
    r={"operation_id":OP,"source_sha":os.environ.get("LAP_D150_SOURCE"),"activation_sha":os.environ.get("GITHUB_SHA"),"run_id":os.environ.get("GITHUB_RUN_ID"),"run_attempt":os.environ.get("GITHUB_RUN_ATTEMPT"),"requests":0,"compressed_bytes":0,"expanded_bytes":0,"headers":[],"status":"HELD","final_clearance":False,"map_requests":0,"npm_invocations":0,"package_execution":0,"archive_persisted":False,"prior_charges":PRIOR}
    try:
        r["selftests"]=selftest()
        need(os.environ.get("LAP_D150_APPROVAL")==OP and r["run_attempt"]=="1","APPROVAL")
        n=[n for n in json.loads(Path("proofs/m0/map-d149/frozen_a2a.json").read_text(encoding="utf-8"))["nodes"] if n["name"]=="@types/geojson"]
        need(len(n)==1 and n[0]["version"]=="7946.0.16" and n[0]["integrity"]==INTEGRITY and n[0]["tarball_metadata_only"]=="https://"+HOST+PATH,"FROZEN_IDENTITY")
        r["requests"]=1
        try:p=subprocess.run([sys.executable,"-B",__file__,"--fetch"],capture_output=True,timeout=20,check=False)
        except subprocess.TimeoutExpired:r["unknown_transfer_upper_bound"]=CAP;raise Hold("REQUEST_DEADLINE")
        need(p.returncode==0 and len(p.stdout)<=2*CAP,"CHILD_OUTPUT")
        f=json.loads(p.stdout);r["compressed_bytes"]=f["bytes"];r["http_status"]=f.get("status")
        need(f["ok"],f.get("error","FETCH"))
        data=base64.b64decode(f["body"],validate=True)
        need(len(data)==r["compressed_bytes"] and "sha512-"+base64.b64encode(hashlib.sha512(data).digest()).decode()==INTEGRITY,"INTEGRITY")
        r["integrity"]="PASS"
        with gzip.GzipFile(fileobj=io.BytesIO(data)) as g: raw=g.read(EXP+1)
        r["expanded_bytes"]=len(raw)
        need(len(raw)<=EXP and len(raw)==14336,"EXPANDED_CAP_OR_FROZEN_SIZE")
        r["diagnostic"]=scan(raw,r["headers"])
        need(r["diagnostic"]["first_original_nonregular"] is not None,"ORIGINAL_FAILURE_NOT_REPRODUCED")
        r["status"]="DIAGNOSTIC_COMPLETE_REVIEW_REQUIRED"
    except Hold as e:r["error"]=str(e)
    except Exception as e:r["error"]=type(e).__name__
    finally:
        r["conservative_cumulative"]={"compressed":PRIOR[0]+r.get("unknown_transfer_upper_bound",r["compressed_bytes"]),"expanded":PRIOR[1]+r["expanded_bytes"],"entries":PRIOR[2]+(r["expanded_bytes"]+511)//512}
        r["elapsed_seconds"]=time.monotonic()-START
        # JSON escapes control characters; never log archive contents.
        print("LAP_D150_RECEIPT "+json.dumps(r,ensure_ascii=True,separators=(",",":")),flush=True)
    return 0 if r["status"]=="DIAGNOSTIC_COMPLETE_REVIEW_REQUIRED" else 1

if __name__=="__main__":
    if sys.argv[1:]==["--selftest"]: print(json.dumps(selftest()))
    elif sys.argv[1:]==["--fetch"]:
        import os
        if os.environ.get("LAP_D150_APPROVAL")!=OP:sys.exit(2)
        child()
    elif not sys.argv[1:]:sys.exit(main())
    else:sys.exit(2)
