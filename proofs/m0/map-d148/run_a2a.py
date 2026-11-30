"""D-148 A2a: bounded static inspection and exact header only; never install or execute package code."""
import os,sys,io,json,re,hashlib,base64,ssl,http.client,subprocess,time,urllib.parse,gzip,tarfile,struct
OP="LAP-P011-D148-A2A-C3-20261130"
BRANCH="qa/p0-11-map-static-d148-a2a-c3-20261130"
M=1024*1024; C=16*M; CT=64*M; E=64*M; ET=128*M; START=time.monotonic()
R={"operation_id":OP,"activation_sha":os.getenv("GITHUB_SHA"),"run_id":os.getenv("GITHUB_RUN_ID"),"run_attempt":os.getenv("GITHUB_RUN_ATTEMPT"),"status":"HELD","requests":[],"packages":[],"compressed_bytes":0,"expanded_bytes":0,"entry_count":0,"npm_invocations":0,"package_execution":0,"map_tile_requests":0,"temporary_disk_bytes":0,"header_status":"NOT_RUN","package_status":"NOT_RUN"}
class Hold(Exception):pass
def need(b,c):
    if not b:raise Hold(c)
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def strict(data):
    def pairs(p):
        d={}
        for k,v in p:
            need(k not in d,"DUPLICATE_JSON_KEY");d[k]=v
        return d
    try:return json.loads(data.decode("utf-8",errors="strict"),object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(Hold("NONFINITE_JSON")))
    except (UnicodeError,json.JSONDecodeError):raise Hold("INVALID_JSON") from None
with open(os.path.join(os.path.dirname(__file__),"frozen_a2a.json"),"rb") as f:F=strict(f.read(2*M))
N=F["nodes"]; B=F["candidate"]; URL=B["archive_url_metadata_only"]; SIZE=B["declared_bytes"]
def validate_fixture():
    need(len(N)==28 and len({n["name"] for n in N})==28 and len(F["edges"])==36,"FROZEN_GRAPH_SHAPE")
    actual=sha(canon({"nodes":sorted(N,key=lambda x:(x["name"],x["version"])),"edges":sorted(F["edges"],key=lambda x:(x["from"],x["to"],x["range"])),"peer_constraints":F["peer_constraints"]}))
    need(actual==F["graph_digest"]=="18ba83ca101bae1a0b0e48153f66d9b07cb1262788f08e4430227be2e0119d3d","GRAPH_HASH")
    need(URL=="https://build.protomaps.com/20261130.pmtiles" and SIZE==139949517460 and B["b3sum"]=="d548de4bb0e0530591967440f02c632ceeff52305015690c17b6bb64fc359392","BUILD_ID")
    for n in N:
        u=urllib.parse.urlsplit(n["tarball_metadata_only"])
        need(u.scheme=="https" and u.netloc=="registry.npmjs.org" and not u.query and not u.fragment and u.path.endswith(".tgz"),"URL_SCOPE")
        need(n["integrity"].startswith("sha512-") and len(base64.b64decode(n["integrity"][7:],validate=True))==64,"INTEGRITY_PIN")
def range_headers(status,h):
    need(status==206,"RANGE_STATUS")
    need(h.get("content-range")=="bytes 0-126/"+str(SIZE),"CONTENT_RANGE")
    need(h.get("content-encoding","identity").lower()=="identity","ENCODING")
    need(h.get("content-length") in (None,"127"),"HEADER_LENGTH")
    et=h.get("etag","")
    need(isinstance(et,str) and re.fullmatch(r'"[!#-~]{1,256}"',et) is not None and '"' not in et[1:-1],"STRONG_ETAG")
    return et
def header(data):
    need(len(data)==127 and data[:8]==b"PMTiles\x03","PMTILES_MAGIC_LENGTH")
    vals=struct.unpack_from("<11Q",data,8)
    names=["root_offset","root_length","metadata_offset","metadata_length","leaf_offset","leaf_length","tile_offset","tile_length","addressed_tiles","tile_entries","tile_contents"]
    d=dict(zip(names,vals));sections=[(vals[i],vals[i+1]) for i in range(0,8,2)]
    need(sections[0][0]>=127 and 0<sections[0][1] and sum(sections[0])<=16384,"ROOT_SECTION")
    need(all(a>=127 and a+n<=SIZE for a,n in sections),"SECTION_BOUNDS")
    nonempty=sorted((a,a+n) for a,n in sections if n)
    need(all(nonempty[i][1]<=nonempty[i+1][0] for i in range(len(nonempty)-1)),"SECTION_OVERLAP")
    need(vals[7]>0 and 0<vals[10]<=vals[9]<=vals[8],"TILE_COUNTS")
    cluster,ic,tc,typ,zmin,zmax=struct.unpack_from("<6B",data,96)
    need(cluster==1 and ic in (1,2,3,4) and tc in (1,2,3,4) and typ==1 and 0<=zmin<=zmax<=31,"HEADER_FLAGS")
    w,s,e,n=struct.unpack_from("<4i",data,102);cz,lon,lat=struct.unpack_from("<B2i",data,118)
    need(-1800000000<=w<e<=1800000000 and -900000000<=s<n<=900000000 and zmin<=cz<=zmax and w<=lon<=e and s<=lat<=n,"HEADER_BOUNDS")
    d.update(clustered=True,internal_compression=ic,tile_compression=tc,tile_type=typ,minzoom=zmin,maxzoom=zmax,bounds_e7=[w,s,e,n],center=[cz,lon,lat],sha256=sha(data))
    return d
def fetch_child(kind,index,cap):
    need(kind in ("header","package") and 0<cap<=(127 if kind=="header" else C),"FETCH_SCOPE")
    url=URL if kind=="header" else N[index]["tarball_metadata_only"]
    u=urllib.parse.urlsplit(url);need(u.scheme=="https" and u.netloc==("build.protomaps.com" if kind=="header" else "registry.npmjs.org") and not u.query and not u.fragment,"FETCH_URL")
    row={"kind":kind,"url":url,"method":"GET","bytes":0};out={"ok":False,"row":row}
    conn=http.client.HTTPSConnection(u.hostname,timeout=19,context=ssl.create_default_context())
    try:
        h={"Accept-Encoding":"identity","User-Agent":"LaPioche-D148-A2a/1","Connection":"close"}
        if kind=="header":h["Range"]="bytes=0-126"
        conn.request("GET",u.path,headers=h)
        resp=conn.getresponse();row["status"]=resp.status
        hdr={k.lower():v for k,v in resp.getheaders()}
        # Duplicate framing or identity fields are ambiguous.
        for k in ("content-length","content-range","content-encoding","etag","transfer-encoding"):
            need(sum(a.lower()==k for a,v in resp.getheaders())<=1,"DUPLICATE_HEADER")
        row["content_type"]=hdr.get("content-type");row["declared_content_length"]=hdr.get("content-length")
        need(hdr.get("content-encoding","identity").lower()=="identity","ENCODING")
        if kind=="header":row["etag"]=range_headers(resp.status,hdr);row["content_range"]=hdr.get("content-range")
        else:
            need(resp.status==200,"ARCHIVE_STATUS")
            need((hdr.get("content-type") or "").split(";")[0].lower() in ("application/octet-stream","application/gzip","application/x-gzip","application/x-tar"),"ARCHIVE_CONTENT_TYPE")
        cl=hdr.get("content-length")
        if cl is not None:need(cl.isdigit() and int(cl)<=cap,"COMPRESSED_CAP")
        data=bytearray()
        while True:
            left=cap-len(data)
            if left==0:
                # Never read past cap. Unknown framing at exact limit is a hold.
                need(resp.length==0 or resp.isclosed(),"COMPRESSED_CAP");break
            chunk=resp.read1(min(65536,left))
            if not chunk:break
            data.extend(chunk);row["bytes"]=len(data)
        need(cl is None or len(data)==int(cl),"CONTENT_LENGTH_MISMATCH")
        need(len(data)==127 if kind=="header" else len(data)>0,"BODY_LENGTH")
        row["sha256"]=sha(data);out.update(ok=True,data=base64.b64encode(data).decode("ascii"))
    except Hold as e:out["error"]=str(e)
    except Exception as e:out["error"]="FETCH_"+type(e).__name__
    finally:conn.close()
    return out
def fetch(kind,index,cap):
    need(time.monotonic()-START<399,"CONTROLLER_CAP")
    url=URL if kind=="header" else N[index]["tarball_metadata_only"]
    need(not any(x["url"]==url for x in R["requests"]),"DUPLICATE_REQUEST")
    row={"kind":kind,"url":url,"method":"GET","bytes":0};R["requests"].append(row);t=time.monotonic()
    try:p=subprocess.run([sys.executable,"-B",__file__,"--fetch",kind,str(index),str(cap)],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=min(20,400-(t-START)),check=False)
    except subprocess.TimeoutExpired:
        row.update(timeout=True,elapsed_seconds=time.monotonic()-t);R["unobserved_bytes_upper_bound"]=cap;raise Hold("REQUEST_DEADLINE")
    row["elapsed_seconds"]=round(time.monotonic()-t,6)
    need(len(p.stdout)<=4*((cap+2)//3)+8192,"CHILD_OUTPUT_CAP")
    out=strict(p.stdout);row.update(out["row"])
    if kind=="package":R["compressed_bytes"]+=row["bytes"];need(R["compressed_bytes"]<=CT,"AGGREGATE_COMPRESSED")
    need(p.returncode==0 and out.get("ok"),out.get("error","FETCH_CHILD"))
    data=base64.b64decode(out["data"],validate=True);need(len(data)==row["bytes"] and len(data)<=cap and sha(data)==row["sha256"],"BODY_HASH")
    return data,row
def verify_hash(data,pin):
    need("sha512-"+base64.b64encode(hashlib.sha512(data).digest()).decode()==pin,"SHA512_MISMATCH")
def inflate(data,cap):
    with gzip.GzipFile(fileobj=io.BytesIO(data)) as z:
        out=bytearray()
        while len(out)<cap:
            chunk=z.read(min(65536,cap-len(out)))
            if not chunk:return bytes(out)
            out.extend(chunk)
        # An exact-cap stream is conservatively held instead of decompressing beyond cap.
        raise Hold("EXPANDED_CAP")
def octal(b):
    s=b.strip(b"\0 ")
    need(bool(re.fullmatch(rb"[0-7]+",s)),"TAR_NUMERIC")
    return int(s,8)
def safe_name(p):
    need(isinstance(p,str) and len(p)<=512 and p.startswith("package/") and not any(ord(c)<32 or ord(c)==127 for c in p) and "\\" not in p and ":" not in p,"UNSAFE_PATH")
    parts=p.split("/")
    need(all(x not in ("",".","..") and not x.endswith((" ",".")) and not re.fullmatch(r"(?i)(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?",x) for x in parts),"UNSAFE_PATH")
    return p
def inspect_tar(raw,limit):
    need(len(raw)%512==0,"TAR_ALIGNMENT")
    pos=0;files={};seen=set();entries=0
    while pos+512<=len(raw):
        h=raw[pos:pos+512];pos+=512
        if h==b"\0"*512:
            need(len(raw)-pos>=512 and not any(raw[pos:]),"TAR_TRAILER");return files,entries
        entries+=1;need(entries<=limit,"ENTRY_CAP")
        need(octal(h[148:156])==sum(h[:148])+8*32+sum(h[156:]),"TAR_CHECKSUM")
        # No PAX/GNU extensions, links, sparse records or device entries.
        need(h[156:157] in (b"0",b"\0"),"NONREGULAR_ENTRY")
        need(h[257:263] in (b"ustar\0",b"ustar ",b"\0"*6),"TAR_FORMAT")
        need(not any(h[157:257]),"LINK_METADATA")
        def field(v):
            a,sep,b=v.partition(b"\0");need(not any(b),"AMBIGUOUS_NAME");return a.decode("utf-8",errors="strict")
        name=field(h[:100]);prefix=field(h[345:500])
        if prefix:
            need(h[257:263]==b"ustar\0","AMBIGUOUS_PREFIX");name=prefix+"/"+name
        name=safe_name(name);key=name.casefold();need(key not in seen,"DUPLICATE_PATH");seen.add(key)
        size=octal(h[124:136]);end=pos+size;pad=pos+((size+511)//512)*512
        need(pad<=len(raw) and not any(raw[end:pad]),"TAR_MEMBER_BOUNDS")
        files[name]=(pos,end);pos=pad
    raise Hold("TAR_NO_TRAILER")
def manifest(raw,files,n):
    need("package/package.json" in files,"MANIFEST_MISSING")
    a,b=files["package/package.json"];need(b-a<=M,"MANIFEST_SIZE");p=strict(raw[a:b])
    need(isinstance(p,dict) and p.get("name")==n["name"] and p.get("version")==n["version"],"MANIFEST_IDENTITY")
    for k in ("dependencies","optionalDependencies","peerDependencies","peerDependenciesMeta"):
        need((p.get(k) or {})==n[k],"MANIFEST_"+k)
    need(p.get("license")==n["license"],"MANIFEST_LICENCE")
    need(not (p.get("bundleDependencies") or p.get("bundledDependencies")),"BUNDLED_DEPENDENCIES")
    need((p.get("scripts") or {})==n["scripts"],"MANIFEST_SCRIPTS")
    return p
def inspect_static(data,n,cap,entries_cap):
    verify_hash(data,n["integrity"])
    raw=inflate(data,cap);R["expanded_bytes"]+=len(raw);need(R["expanded_bytes"]<=ET,"AGGREGATE_EXPANDED")
    files,count=inspect_tar(raw,entries_cap);R["entry_count"]+=count;need(R["entry_count"]<=15000,"AGGREGATE_ENTRIES")
    p=manifest(raw,files,n)
    inventory=[];notices=[];candidates=[];flags=[];scripts=p.get("scripts") or {}
    for path,(a,b) in sorted(files.items()):
        content=raw[a:b];h=sha(content);inventory.append([path,b-a,h])
        leaf=path.rsplit("/",1)[-1]
        if re.search(r"(?i)^(licen[cs]e|copying|notice|copyright|third[-_ ]?party)",leaf):
            need(b-a<=M,"NOTICE_SIZE")
            try:t=content.decode("utf-8",errors="strict")
            except UnicodeError:raise Hold("NOTICE_ENCODING") from None
            # Record detected standard licence markers and hash, not raw external text.
            markers=[x for x,pat in [("MIT",r"permission is hereby granted"),("BSD",r"redistribution and use in source and binary forms"),("ISC",r"permission to use, copy, modify"),("Apache-2.0",r"apache license"),("copyright",r"copyright")] if re.search(pat,t,re.I)]
            notices.append({"path":path,"bytes":b-a,"sha256":h,"markers":markers})
        if "/node_modules/" in path or re.search(r"(?i)\.(exe|dll|node|so|dylib|wasm)$",path):flags.append({"path":path,"sha256":h,"reason":"bundled_or_binary_review"})
        if re.search(r"(?i)(?:/dist/|worker|bundle)",path) and re.search(r"\.(?:js|mjs|cjs|css)$",path):
            # Bounded lexical hints only, not a parser or complete import analysis.
            candidates.append({"path":path,"bytes":b-a,"sha256":h,"import_markers":len(re.findall(rb"\b(?:import|require)\s*[\(\"']",content)),"source_map_marker":b"sourceMappingURL=" in content,"licence_marker":b"@license" in content.lower()})
    entrypoints={k:p.get(k) for k in ("main","module","browser","exports","types","bin","style") if k in p}
    direct=[]
    for k in ("main","module","types","style"):
        v=p.get(k)
        if isinstance(v,str):
            path="package/"+v.removeprefix("./");safe_name(path)
            direct.append({"field":k,"path":path,"present":path in files or path+".js" in files or path+"/index.js" in files})
    return {"name":n["name"],"version":n["version"],"sha512":n["integrity"],"compressed":len(data),"expanded":len(raw),"entries":count,"inventory_sha256":sha(canon(inventory)),"manifest_sha256":sha(raw[slice(*files["package/package.json"])]),"license":p["license"],"notices":notices,"entrypoints":entrypoints,"direct_entrypoints":direct,"dist_worker_inventory":candidates[:80],"dist_worker_total":len(candidates),"bundled_binary_flags":flags[:80],"bundled_binary_total":len(flags),"lifecycle_scripts":[k for k in scripts if k in ("preinstall","install","postinstall","prepare","prepack","postpack")],"review":"STATIC_REVIEW_REQUIRED" if notices and not flags else "HOLD_RIGHTS_OR_BUNDLING"}
def selftest():
    tests=[]
    def reject(label,fn,expected):
        try:fn()
        except Hold as e:need(str(e)==expected,"SELFTEST_WRONG_"+label);tests.append(label);return
        raise Hold("SELFTEST_ACCEPTED_"+label)
    def make(names):
        o=io.BytesIO()
        with tarfile.open(fileobj=o,mode="w",format=tarfile.USTAR_FORMAT) as t:
            for name,typ,body in names:
                i=tarfile.TarInfo(name);i.type=typ;i.size=len(body);t.addfile(i,io.BytesIO(body))
        return o.getvalue()
    valid=make([("package/package.json",tarfile.REGTYPE,b'{"name":"demo","version":"1.0.0"}')])
    files,count=inspect_tar(valid,10);need(count==1,"SELFTEST_VALID_TAR");tests.append("valid_tar")
    reject("hash",lambda:verify_hash(b"x","sha512-"+base64.b64encode(bytes(64)).decode()),"SHA512_MISMATCH")
    reject("compressed_cap",lambda:need(17*M<=C,"COMPRESSED_CAP"),"COMPRESSED_CAP")
    reject("expanded_cap",lambda:inflate(gzip.compress(valid),512),"EXPANDED_CAP")
    reject("path",lambda:inspect_tar(make([("package/../x",tarfile.REGTYPE,b"x")]),10),"UNSAFE_PATH")
    reject("duplicate",lambda:inspect_tar(make([("package/a",tarfile.REGTYPE,b"x"),("package/A",tarfile.REGTYPE,b"x")]),10),"DUPLICATE_PATH")
    reject("link",lambda:inspect_tar(make([("package/link",tarfile.SYMTYPE,b"")]),10),"NONREGULAR_ENTRY")
    reject("manifest",lambda:manifest(valid,files,{"name":"other","version":"1.0.0"}),"MANIFEST_IDENTITY")
    good={"content-range":"bytes 0-126/"+str(SIZE),"etag":'"test"',"content-length":"127"}
    need(range_headers(206,good)=='"test"',"SELFTEST_RANGE");tests.append("valid_range")
    reject("full_response",lambda:range_headers(200,good),"RANGE_STATUS")
    reject("wrong_total",lambda:range_headers(206,{**good,"content-range":"bytes 0-126/999"}),"CONTENT_RANGE")
    reject("weak_etag",lambda:range_headers(206,{**good,"etag":'W/"test"'}),"STRONG_ETAG")
    reject("truncated",lambda:header(b"PMTiles"),"PMTILES_MAGIC_LENGTH")
    reject("magic",lambda:header(bytes(127)),"PMTILES_MAGIC_LENGTH")
    h=bytearray(127);h[:8]=b"PMTiles\x03";struct.pack_into("<11Q",h,8,127,50,177,10,187,10,197,100,1,1,1);struct.pack_into("<6B",h,96,1,2,2,1,0,15);struct.pack_into("<4i",h,102,-1800000000,-850000000,1800000000,850000000);struct.pack_into("<B2i",h,118,5,0,0)
    need(header(h)["maxzoom"]==15,"SELFTEST_HEADER");tests.append("valid_header")
    h[8:16]=struct.pack("<Q",0);reject("bad_offset",lambda:header(h),"ROOT_SECTION")
    R["selftests"]=tests
def main():
    need(sys.platform=="win32" and os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and os.getenv("RUNNER_OS")=="Windows" and os.getenv("RUNNER_ARCH")=="X64" and os.getenv("GITHUB_REPOSITORY")=="Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch" and os.getenv("GITHUB_EVENT_NAME")=="push" and os.getenv("GITHUB_REF")=="refs/heads/"+BRANCH and R["run_attempt"]=="1" and os.getenv("LAP_PUBLIC_PILOT")=="true" and os.getenv("LAP_D148_APPROVAL")==OP,"APPROVAL_RUNNER")
    validate_fixture();selftest()
    # Exact previously verified header and archive are evidence only; no repeat requests.
    with open(os.path.join(os.path.dirname(__file__),"prior_a2a.json"),"rb") as stream: prior=strict(stream.read(2*M))
    previous=prior["prior"];first=previous["packages"][0]
    need(previous["run_id"]=="46517223992" and previous["activation_sha"]=="03af8df5de56ebb496e5a1ee7a6929a604beac86" and previous["error"]=="STATIC_RIGHTS_OR_BUNDLING","PRIOR_IDENTITY")
    need(previous["header_status"]=="HEADER_REVIEW_REQUIRED" and previous["header"]["sha256"]=="5c7e17d6e6f0963610ae1b1832a5bcf1f3836bfa7b0484f158d331ff155e4389" and previous["header"]["etag"]=='"342cee8857db18aecce3d8b0f3da972c-522"',"PRIOR_HEADER")
    need(first["name"]==N[0]["name"]=="@protomaps/basemaps" and first["version"]==N[0]["version"]=="5.7.2" and first["sha512"]==N[0]["integrity"] and first["manifest_sha256"]==prior["source_manifest_sha256"]=="00ae41b1463017fc6f6a78eec7489316edd60bb7cc81ed52e5342a18dec96a3d" and not first["notices"] and first["bundled_binary_total"]==0,"PRIOR_PACKAGE")
    need(prior["source_commit"]=="42ffaaa4a85a41bfcb23e43cc0f5b492a5eca123" and prior["source_license_blob"]=="8441b0881b14c8c2f0184f50ca8ec2f138d9438e","PUBLISHER_NOTICE_ID")
    R.update(header=previous["header"],header_status="HEADER_REVIEW_REQUIRED",header_reused_run_id=46517223992,reused_package=first,external_notice_review={"source_commit":prior["source_commit"],"manifest_blob":prior["source_manifest_blob"],"manifest_sha256":prior["source_manifest_sha256"],"license_blob":prior["source_license_blob"],"data_license_blob":prior["source_data_license_blob"],"example_blob":prior["source_example_blob"],"disposition":"STATIC_INSPECTION_ONLY_PUBLISHER_NOTICE_IDENTIFIED_NO_REDISTRIBUTION_CLEARANCE"},prior_compressed_bytes=previous["compressed_bytes"],prior_expanded_bytes=previous["expanded_bytes"],prior_entry_count=previous["entry_count"])
    # Reuse C2 inspected archives, bind missing PMTiles notice to exact publisher manifest.
    with open(os.path.join(os.path.dirname(__file__),"prior_a2a_c2.json"),"rb") as stream: c2=strict(stream.read(2*M))
    prev=c2["prior"];ml,pm=prev["packages"]
    need(prev["run_id"]=="46519688556" and prev["activation_sha"]=="0bc41c824e8c57789aeeba7d6d92bddc3a041b5c" and prev["error"]=="STATIC_RIGHTS_OR_BUNDLING","C2_IDENTITY")
    need(prev["header"]==R["header"] and prev["reused_package"]==first and prev["external_notice_review"]==R["external_notice_review"],"C2_PRIOR_BINDING")
    need(ml["name"]==N[1]["name"]=="maplibre-gl" and ml["version"]==N[1]["version"]=="6.20.0" and ml["sha512"]==N[1]["integrity"] and ml["review"]=="STATIC_REVIEW_REQUIRED" and len(ml["notices"])>0 and ml["bundled_binary_total"]==0,"C2_MAPLIBRE")
    need(pm["name"]==N[2]["name"]=="pmtiles" and pm["version"]==N[2]["version"]=="4.5.0" and pm["sha512"]==N[2]["integrity"] and pm["manifest_sha256"]==c2["source_manifest_sha256"]=="5c1f63156b0f76dcda943273176ebbd77ebef73b138602c53ddba22e06c708e4" and not pm["notices"] and pm["bundled_binary_total"]==0,"C2_PMTILES")
    need(c2["source_commit"]=="aec8fa1341222fdddb3318e9ffa8e18e19b312f7" and c2["source_license_blob"]=="ec3d69a55220793cb4b2074ebe202df25f9cb417","C2_PUBLISHER_NOTICE")
    need(prev["compressed_bytes"]==sum(x["compressed"] for x in (ml,pm)) and prev["expanded_bytes"]==sum(x["expanded"] for x in (ml,pm)) and prev["entry_count"]==sum(x["entries"] for x in (ml,pm)),"C2_CAP_BINDING")
    R["prior_compressed_bytes"]+=prev["compressed_bytes"];R["prior_expanded_bytes"]+=prev["expanded_bytes"];R["prior_entry_count"]+=prev["entry_count"]
    R.update(reused_packages=[first,ml,pm],reused_c2_run_id=46519688556,pmtiles_external_notice_review={"source_commit":c2["source_commit"],"manifest_blob":c2["source_manifest_blob"],"manifest_sha256":c2["source_manifest_sha256"],"license_blob":c2["source_license_blob"],"disposition":"STATIC_INSPECTION_ONLY_PUBLISHER_NOTICE_IDENTIFIED_NO_REDISTRIBUTION_CLEARANCE"})
    for i,n in enumerate(N[3:],3):
        R["current_package"]=n["name"]+"@"+n["version"]
        ccap=min(C,CT-R["compressed_bytes"]-R["prior_compressed_bytes"]);ecap=min(E,ET-R["expanded_bytes"]-R["prior_expanded_bytes"]);ncap=min(5000,15000-R["entry_count"]-R["prior_entry_count"])
        need(ccap>0 and ecap>0 and ncap>0,"COMBINED_CAP")
        data,row=fetch("package",i,ccap)
        result=inspect_static(data,n,ecap,ncap);R["packages"].append(result)
        need(result["review"]!="HOLD_RIGHTS_OR_BUNDLING","STATIC_RIGHTS_OR_BUNDLING")
    R["package_status"]="STATIC_REVIEW_REQUIRED";R["status"]="A2A_REVIEW_REQUIRED" if R["header_status"]=="HEADER_REVIEW_REQUIRED" else "HELD"
if __name__=="__main__" and len(sys.argv)==5 and sys.argv[1]=="--fetch":
    try:out=fetch_child(sys.argv[2],int(sys.argv[3]),int(sys.argv[4]))
    except Exception as e:out={"ok":False,"row":{"bytes":0},"error":"CHILD_"+type(e).__name__}
    print(json.dumps(out,separators=(",",":")),flush=True);sys.exit(0 if out["ok"] else 1)
if __name__=="__main__":
    try:main()
    except Hold as e:R["error"]=str(e)
    except Exception as e:R["error"]="UNEXPECTED_"+type(e).__name__
    finally:
        R["elapsed_seconds"]=round(time.monotonic()-START,6);R["cleanup"]=True
        print("LAP_D148_A2A_RECEIPT "+json.dumps(R,separators=(",",":")),flush=True)
    sys.exit(0 if R["status"]=="A2A_REVIEW_REQUIRED" else 1)
