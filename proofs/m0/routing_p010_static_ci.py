"""P0.10 Stage A: bounded static inspection. No extraction, install, import or execution of wheel contents."""
import base64, csv, hashlib, io, json, os, platform, re, ssl, stat, struct, sys, time, urllib.parse, urllib.request, zipfile
from email.parser import BytesParser
from pathlib import Path, PurePosixPath
from html.parser import HTMLParser
sys.path.insert(0, str(Path(__file__).resolve().parent))
from postgresql_owned_workspace import owned_root, require_private, check

NAME="pyvalhalla-3.9.3-cp312-abi3-win_amd64.whl"
HASH="2cf0d92f878783add8d2354e5e525d80dbb85052203f6a8752951ac19c8382c7"
COMMIT="5c7f918e61306521d79cc4496d40c19c5305fa4b"
CITY="https://download.bbbike.org/osm/bbbike/Johannesburg/"
M=1024*1024
START=time.monotonic()
R={"scope":"P0.10 Stage A static only","status":"REVIEW_REQUIRED","run_id":os.environ.get("GITHUB_RUN_ID"),"run_attempt":os.environ.get("GITHUB_RUN_ATTEMPT"),"activation_sha":os.environ.get("GITHUB_SHA"),"source_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),"runner_environment":os.environ.get("RUNNER_ENVIRONMENT"),"runner_os":os.environ.get("RUNNER_OS"),"runner_arch":os.environ.get("RUNNER_ARCH"),"image_version":os.environ.get("ImageVersion"),"python":platform.python_version(),"wheel_executed":False,"wheel_installed":False,"pbf_acquired":False,"graph_built":False,"artifact_upload":False,"persistent_cache":False,"cleanup":False}
def digest(b): return hashlib.sha256(b).hexdigest()
def emit(kind, data):
    print("LAP_ROUTING_"+kind+" "+json.dumps({"run_id":R["run_id"],"activation_sha":R["activation_sha"],**data},ensure_ascii=True,separators=(",",":")),flush=True)
def gate(ok, label): check(ok,label)
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**k): return None
OPENER=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect(),urllib.request.HTTPSHandler(context=ssl.create_default_context()))
def fetch(url,host,cap):
    p=urllib.parse.urlsplit(url)
    gate(p.scheme=="https" and p.hostname==host and p.port in (None,443) and not p.username and not p.password and not p.query and not p.fragment,"URL policy")
    gate(time.monotonic()-START<600,"Total deadline")
    req=urllib.request.Request(url,headers={"User-Agent":"LaPioche-P0.10-static-proof/1.0","Accept-Encoding":"identity"})
    with OPENER.open(req,timeout=20) as resp:
        gate(resp.status==200 and resp.geturl()==url,"HTTP identity")
        declared=resp.headers.get("Content-Length")
        gate(not declared or (declared.isdigit() and int(declared)<=cap),"Content length cap")
        out=bytearray()
        while True:
            gate(time.monotonic()-START<600,"Total deadline")
            chunk=resp.read(min(65536,cap+1-len(out)))
            if not chunk:break
            out.extend(chunk);gate(len(out)<=cap,"Response byte cap")
        gate(not declared or len(out)==int(declared),"Content length mismatch")
        return bytes(out),{"url":url,"bytes":len(out),"sha256":digest(out),"last_modified":resp.headers.get("Last-Modified")}
def safe_member(n):
    gate(len(n)<=240 and n and n.isascii() and "\\" not in n and ":" not in n and not n.startswith("/") and all(32<=ord(c)<127 for c in n),"Unsafe member name")
    parts=n.rstrip("/").split("/")
    gate(all(p not in ("",".","..") and p==p.rstrip(" .") and p.split(".")[0].upper() not in {"CON","PRN","AUX","NUL",*["COM"+str(i) for i in range(1,10)],*["LPT"+str(i) for i in range(1,10)]} for p in parts),"Unsafe member path")
def pe(b):
    def get(fmt,o):
        gate(0<=o<=len(b)-struct.calcsize(fmt),"PE bounds")
        return struct.unpack_from(fmt,b,o)
    gate(b[:2]==b"MZ","PE DOS header")
    o=get("<I",60)[0];gate(b[o:o+4]==b"PE\0\0","PE signature")
    machine,count,_,_,_,optlen,_=get("<HHIIIHH",o+4)
    gate(machine==0x8664 and 0<count<=96,"PE x64 sections")
    opt=o+24;gate(get("<H",opt)[0]==0x20b and optlen>=112,"PE32+")
    dirs=get("<I",opt+108)[0];sec=opt+optlen
    sections=[]
    for i in range(count):
        vs,va,rs,rp=get("<IIII",sec+40*i+8)
        gate(rp+rs<=len(b),"PE raw section bounds");sections.append((va,vs,rs,rp))
    def offset(rva,n=1):
        for va,vs,rs,rp in sections:
            if va<=rva and rva-va+n<=rs and rva-va<max(vs,rs):
                return rp+rva-va
        raise RuntimeError("PE unmapped RVA")
    def name(rva):
        at=offset(rva);end=b.find(b"\0",at,min(len(b),at+260))
        gate(end>at,"PE DLL string")
        val=b[at:end].decode("ascii")
        gate(re.fullmatch(r"[A-Za-z0-9_.+-]{1,200}",val)!=None,"PE DLL name")
        return val.lower()
    def imports(index,stride,nameoff,delay=False):
        if dirs<=index or optlen<112+8*(index+1):return []
        rva,size=get("<II",opt+112+8*index)
        if not rva:return []
        gate(size>=stride and size<=M,"PE import size")
        vals=[]
        for j in range(min(size//stride,4096)):
            at=offset(rva+j*stride,stride);v=b[at:at+stride]
            if not any(v):return sorted(set(vals))
            if delay:gate(get("<I",at)[0]&1,"Delay import not RVA")
            vals.append(name(get("<I",at+nameoff)[0]))
        raise RuntimeError("PE import terminator missing")
    # Fixed file-info signatures are candidate version hints, not authenticated resource parsing.
    hints=[]
    for m in re.finditer(b"\xbd\x04\xef\xfe\x00\x00\x01\x00",b):
        if m.start()+16<=len(b):
            hi,lo=get("<II",m.start()+8);hints.append(".".join(map(str,(hi>>16,hi&65535,lo>>16,lo&65535))))
        if len(hints)>=8:break
    return {"machine":"AMD64","imports":imports(1,20,12),"delay_imports":imports(13,32,4,True),"version_hints":sorted(set(hints))}
def inspect(blob):
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        infos=z.infolist();gate(0<len(infos)<=4096,"ZIP entry cap")
        gate(sum(x.file_size for x in infos)<=256*M,"ZIP expanded cap")
        names=set(); files={}
        for x in infos:
            safe_member(x.filename);key=x.filename.rstrip("/").casefold()
            gate(key not in names,"ZIP case collision");names.add(key)
            mode=(x.external_attr>>16)&0xffff;typ=stat.S_IFMT(mode)
            gate(typ in (0,stat.S_IFREG,stat.S_IFDIR) and not x.flag_bits&1 and not (x.create_system==0 and x.external_attr&0x400),"ZIP member type")
            if not x.is_dir():files[x.filename]=x
        for n in files:
            gate(not any(str(p) in files for p in PurePosixPath(n).parents if str(p)!="."),"ZIP parent collision")
        prefix="pyvalhalla-3.9.3.dist-info/"
        record=prefix+"RECORD"
        gate(record in files and prefix+"METADATA" in files and prefix+"WHEEL" in files,"Required wheel metadata")
        def read(n):
            x=files[n];gate(x.file_size<=256*M,"Member cap")
            b=z.read(x);gate(len(b)==x.file_size,"Member length")
            return b
        rb=read(record);gate(len(rb)<=2*M,"RECORD cap")
        rows=list(csv.reader(io.StringIO(rb.decode("utf-8"))))
        gate(all(len(x)==3 for x in rows),"RECORD row")
        table={x[0]:x[1:] for x in rows}
        gate(len(table)==len(rows) and set(table)==set(files),"RECORD coverage")
        inventory=[];native=[];notices=[]
        for n in sorted(files):
            b=read(n);sha=digest(b);hv,sz=table[n]
            if n==record:gate(hv==sz=="","RECORD self")
            else:gate(hv=="sha256="+base64.urlsafe_b64encode(bytes.fromhex(sha)).decode().rstrip("=") and sz==str(len(b)),"RECORD mismatch")
            inventory.append({"name":n,"bytes":len(b),"sha256":sha})
            if n.lower().endswith((".dll",".pyd",".exe")):
                native.append({"name":n,**pe(b)})
            if re.search(r"(^|/)(licenses?|copying|notices?|copyright|third.party|credits)([./_-]|$)",n,re.I):
                if len(b)<=2*M:
                    txt=b.decode("utf-8",errors="replace")
                    labels=[k for k,p in [("MIT",r"Permission is hereby granted, free of charge"),("Apache-2.0",r"Apache License.{0,80}Version 2\.0"),("LGPL",r"GNU Lesser General Public License"),("GPL",r"GNU General Public License"),("BSD",r"Redistribution and use in source and binary forms"),("Public domain",r"public domain")] if re.search(p,txt,re.I|re.S)]
                    notices.append({"name":n,"sha256":sha,"bytes":len(b),"text_indicators":labels})
        md=BytesParser().parsebytes(read(prefix+"METADATA"));wh=BytesParser().parsebytes(read(prefix+"WHEEL"))
        gate(md["Name"].lower()=="pyvalhalla" and md["Version"]=="3.9.3" and "cp312-abi3-win_amd64" in wh.get_all("Tag",[]) and wh["Root-Is-Purelib"].lower()=="false","Wheel identity")
        deps=md.get_all("Requires-Dist",[])
        # Do not assume optional requirements are installed or native inventory complete SBOM.
        gate(len(deps)<=64 and all(len(x)<=500 for x in deps),"Metadata bounds")
        for batch in range(0,len(inventory),12):emit("INVENTORY",{"entries":inventory[batch:batch+12]})
        for n in native:emit("NATIVE",n)
        for n in notices:emit("NOTICE",n)
        bundled={PurePosixPath(x["name"]).name.lower() for x in native}
        imports=sorted({i for x in native for i in x["imports"]+x["delay_imports"]})
        return {"entries":len(infos),"files":len(files),"expanded_bytes":sum(x.file_size for x in infos),"record_verified":True,"native_count":len(native),"notice_count":len(notices),"imports_not_bundled":[i for i in imports if i not in bundled],"requires_python":md["Requires-Python"],"requires_dist":deps,"license_expression":md["License-Expression"],"license_files":md.get_all("License-File",[]),"tag":wh.get_all("Tag",[]),"graph_builder_present":any(PurePosixPath(x["name"]).name.lower()=="valhalla_build_tiles.exe" for x in native),"service_present":any(PurePosixPath(x["name"]).name.lower()=="valhalla_service.exe" for x in native)}
def provenance():
    url="https://pypi.org/integrity/pyvalhalla/3.9.3/"+NAME+"/provenance"
    b,meta=fetch(url,"pypi.org",2*M);j=json.loads(b)
    rows=[]
    for bundle in j.get("attestation_bundles",[]):
        p=bundle.get("publisher",{})
        for a in bundle.get("attestations",[]):
            st=json.loads(base64.b64decode(a["envelope"]["statement"],validate=True))
            subjects=st.get("subject",[])
            rows.append({"publisher":{k:p.get(k) for k in ("kind","repository","workflow","environment","ref") if k in p},"predicate_type":st.get("predicateType"),"subject_match":any(x.get("name")==NAME and x.get("digest",{}).get("sha256")==HASH for x in subjects),"commit_in_statement":COMMIT in json.dumps(st),"certificate_present":bool(a.get("verification_material",{}).get("certificate"))})
    gate(len(rows)<=16,"Attestation bound")
    return {"http":meta,"attestations":rows,"subject_match":any(x["subject_match"] for x in rows),"signature_verified":False,"limitation":"Publisher statement and subject binding only; no Sigstore verifier installed or signature verification claimed"}
class Links(HTMLParser):
    def __init__(self):super().__init__();self.pbf=[]
    def handle_starttag(self,tag,attrs):
        if tag=="a":
            h=dict(attrs).get("href","")
            if re.fullmatch(r"Johannesburg[0-9A-Za-z_.-]*\.osm\.pbf",h):self.pbf.append(h)
def regional():
    results={};remaining=256*1024
    for label,leaf in [("listing",""),("checksum","CHECKSUM.txt"),("polygon","Johannesburg.poly")]:
        try:
            b,m=fetch(CITY+leaf,"download.bbbike.org",remaining);remaining-=len(b);txt=b.decode("utf-8")
            row={"status":"RETRIEVED","http":m}
            if label=="listing":
                p=Links();p.feed(txt);row["pbf_names"]=sorted(set(p.pbf))[:20]
                # Capture only the matching public directory rows, not arbitrary page text.
                row["pbf_listing_lines"]=[re.sub(r"<[^>]*>","",l).strip()[:220] for l in txt.splitlines() if re.search(r"Johannesburg[0-9A-Za-z_.-]*\.osm\.pbf",l)][:8]
            elif label=="checksum":
                row["pbf_checksums"]=[{"digest":v.lower(),"filename":n} for v,n in re.findall(r"(?m)^([a-fA-F0-9]{32,128})\s+\*?(Johannesburg[0-9A-Za-z_.-]*\.osm\.pbf)\s*$",txt)][:20]
            else:
                pairs=[]
                for line in txt.splitlines():
                    m1=re.fullmatch(r"\s*([+-]?\d+(?:\.\d+)?(?:[Ee][+-]?\d+)?)\s+([+-]?\d+(?:\.\d+)?(?:[Ee][+-]?\d+)?)\s*",line)
                    if m1:
                        x,y=map(float,m1.groups());gate(-180<=x<=180 and -90<=y<=90,"Polygon coordinate");pairs.append((x,y))
                gate(3<=len(pairs)<=10000,"Polygon point count")
                row["points"]=len(pairs);row["bbox"]=[min(x for x,y in pairs),min(y for x,y in pairs),max(x for x,y in pairs),max(y for x,y in pairs)]
            results[label]=row
        except Exception as e:results[label]={"status":"BLOCKED","error_type":type(e).__name__,"http_status":getattr(e,"code",None)}
    return results
def main():
    gate(R["runner_environment"]=="github-hosted" and R["runner_os"]=="Windows" and R["runner_arch"]=="X64" and os.environ.get("LAP_PUBLIC_PILOT")=="true" and R["run_attempt"]=="1","Runner gate")
    gate(sys.implementation.name=="cpython" and sys.version_info>=(3,12) and struct.calcsize("P")==8,"Python x64 gate")
    root=None
    try:
        with owned_root(R) as root:
            emit("STAGE",{"stage":"workspace_verified"})
            meta,m=fetch("https://pypi.org/pypi/pyvalhalla/3.9.3/json","pypi.org",2*M)
            j=json.loads(meta);items=[x for x in j["urls"] if x["filename"]==NAME]
            gate(j["info"]["version"]=="3.9.3" and len(items)==1,"PyPI release identity")
            v=items[0];gate(v["digests"]["sha256"]==HASH and not v["yanked"] and 0<v["size"]<=32*M,"PyPI hash/size/yank")
            u=urllib.parse.urlsplit(v["url"]);gate(u.hostname=="files.pythonhosted.org" and re.fullmatch(r"/packages/[a-f0-9]{2}/[a-f0-9]{2}/[a-f0-9]+/"+re.escape(NAME),u.path)!=None,"Exact wheel URL")
            R["publisher"]={"metadata":m,"filename":NAME,"url":v["url"],"size":v["size"],"sha256":HASH,"upload_time":v.get("upload_time_iso_8601"),"yanked":False}
            try:R["provenance"]=provenance()
            except Exception as e:R["provenance"]={"status":"BLOCKED","error_type":type(e).__name__,"http_status":getattr(e,"code",None),"signature_verified":False}
            b,hm=fetch(v["url"],"files.pythonhosted.org",32*M)
            gate(len(b)==v["size"] and digest(b)==HASH,"Wheel bytes mismatch")
            dest=root/NAME;dest.write_bytes(b);require_private(dest)
            R["archive"]={**hm,"publisher_hash_match":True}
            emit("STAGE",{"stage":"wheel_verified","bytes":len(b),"sha256":HASH})
            try:
                R["inspection"]=inspect(b)
                emit("STAGE",{"stage":"static_inspection_complete","files":R["inspection"]["files"],"native_count":R["inspection"]["native_count"]})
            except Exception as e:
                R["inspection"]={"status":"BLOCKED","error_type":type(e).__name__,"check":str(e) if isinstance(e,RuntimeError) else None}
            R["regional"]=regional()
            emit("STAGE",{"stage":"regional_metadata_complete","results":{k:v["status"] for k,v in R["regional"].items()}})
    finally:
        R["cleanup"]=root is not None and not root.exists()
try:
    main()
except Exception as e:
    R["status"]="BLOCKED";R["error_type"]=type(e).__name__;R["check"]=str(e) if isinstance(e,RuntimeError) else None;R["http_status"]=getattr(e,"code",None)
finally:
    if not R["cleanup"] or not R.get("inspection",{}).get("record_verified"):R["status"]="BLOCKED"
    R["elapsed_seconds"]=round(time.monotonic()-START,3)
    emit("RECEIPT",R)
sys.exit(0 if R["status"]=="REVIEW_REQUIRED" else 1)
