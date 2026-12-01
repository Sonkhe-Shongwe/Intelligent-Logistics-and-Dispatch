"""D-152 exact declaration entrypoint and incremental static evidence only."""
import os,sys,io,json,re,hashlib,base64,ssl,http.client,subprocess,time,urllib.parse,gzip,tarfile,struct
OP="LAP-P011-D152-A2A-20261201"
BRANCH="qa/p0-11-map-d152-20261201"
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
    need(kind=="package" and 11<=index<len(N) and 0<cap<=C,"FETCH_SCOPE")
    url=URL if kind=="header" else N[index]["tarball_metadata_only"]
    u=urllib.parse.urlsplit(url);need(u.scheme=="https" and u.netloc==("build.protomaps.com" if kind=="header" else "registry.npmjs.org") and not u.query and not u.fragment,"FETCH_URL")
    row={"kind":kind,"url":url,"method":"GET","bytes":0};out={"ok":False,"row":row}
    conn=http.client.HTTPSConnection(u.hostname,timeout=19,context=ssl.create_default_context())
    try:
        h={"Accept-Encoding":"identity","User-Agent":"LaPioche-D152-A2a/1","Connection":"close"}
        if kind=="header":h["Range"]="bytes=0-126"
        conn.request("GET",u.path,headers=h)
        resp=conn.getresponse();row["status"]=resp.status
        hdr={k.lower():v for k,v in resp.getheaders()}
        # Duplicate framing or identity fields are ambiguous.
        for k in ("content-length","content-range","content-encoding","etag","transfer-encoding"):
            need(sum(a.lower()==k for a,v in resp.getheaders())<=1,"DUPLICATE_HEADER")
        row["content_type"]=hdr.get("content-type");row["declared_content_length"]=hdr.get("content-length")
        need(hdr.get("content-encoding","identity").lower()=="identity","ENCODING")
        need(not ("content-length" in hdr and "transfer-encoding" in hdr),"AMBIGUOUS_FRAMING")
        need(hdr.get("transfer-encoding","chunked").lower()=="chunked","TRANSFER_ENCODING")
        if kind=="header":row["etag"]=range_headers(resp.status,hdr);row["content_range"]=hdr.get("content-range")
        else:
            need(resp.status==200 and "content-range" not in hdr,"ARCHIVE_STATUS")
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
    need(kind=="package" and 11<=index<len(N),"FETCH_SCOPE")
    need(time.monotonic()-START<399,"CONTROLLER_CAP")
    url=URL if kind=="header" else N[index]["tarball_metadata_only"]
    need(not any(x["url"]==url for x in R["requests"]),"DUPLICATE_REQUEST")
    row={"kind":kind,"url":url,"method":"GET","bytes":0};R["requests"].append(row);t=time.monotonic()
    try:p=subprocess.run([sys.executable,"-B",__file__,"--fetch",kind,str(index),str(cap)],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=min(20,400-(t-START)),check=False)
    except subprocess.TimeoutExpired:
        row.update(timeout=True,elapsed_seconds=time.monotonic()-t);R["unobserved_bytes_upper_bound"]=cap;raise Hold("REQUEST_DEADLINE")
    row["elapsed_seconds"]=round(time.monotonic()-t,6)
    if len(p.stdout)>4*((cap+2)//3)+8192:R["unobserved_bytes_upper_bound"]=cap;raise Hold("CHILD_OUTPUT_CAP")
    try:out=strict(p.stdout);row.update(out["row"])
    except Exception:R["unobserved_bytes_upper_bound"]=cap;raise
    if kind=="package":R["compressed_bytes"]+=row["bytes"];need(R["compressed_bytes"]+R["prior_compressed_bytes"]<=CT,"AGGREGATE_COMPRESSED")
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
# Candidate parser is isolated; original inspect_tar above is byte-identical.
GEO_PIN="sha512-6C8nqWur3j98U6+lXDfTUWIfgvZU+EumvpHKcYjujKH7woYyLj2sUmff0tRhrqM7BohUw7Pz3ZB1jj2gW9Fvmg=="
GEO_URL="https://registry.npmjs.org/@types/geojson/-/geojson-7946.0.16.tgz"
GEO_PREFIX=bytes(131)+b"14744506103\0"*2
def geo_mode(n):
    return n.get("name")=="@types/geojson" and n.get("version")=="7946.0.16" and n.get("integrity")==GEO_PIN and n.get("tarball_metadata_only")==GEO_URL
def geo_field(v):
    a,_,b=v.partition(b"\0")
    need(not any(b),"GEO_AMBIGUOUS_FIELD")
    try:return a.decode("ascii",errors="strict")
    except UnicodeError:raise Hold("GEO_PATH")
def geo_path(name,directory=False):
    if directory and name.endswith("/"):name=name[:-1]
    need(len(name)<=512 and (name=="geojson" or name.startswith("geojson/")),"GEO_ROOT")
    parts=name.split("/")
    need(all(re.fullmatch(r"[A-Za-z0-9_@.+ -]+",x) and x not in (".","..") and not x.endswith((" ",".")) and not re.fullmatch(r"(?i)(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?",x) for x in parts),"GEO_PATH")
    need(name!="geojson" or directory,"GEO_ROOT_FILE")
    canonical="package"+name[len("geojson"):]
    if canonical!="package":safe_name(canonical)
    return name,canonical
def geo_numeric(b,optional=False):
    if optional and not any(b):return 0
    return octal(b)
def inspect_geo_tar(raw,limit,headers,live=True):
    need(len(raw)%512==0,"TAR_ALIGNMENT")
    pos=0;files={};seen={};spell={};count=0
    while pos+512<=len(raw):
        h=raw[pos:pos+512];offset=pos;pos+=512
        if not any(h):
            need(len(raw)-pos>=512 and not any(raw[pos:]),"TAR_TRAILER")
            need(count>0 and "package/package.json" in files,"MANIFEST_MISSING")
            return files,count
        count+=1;need(count<=limit,"ENTRY_CAP")
        flag=h[156:157];calc=sum(h[:148])+256+sum(h[156:])
        row={"offset":offset,"typeflag_hex":flag.hex(),"magic_version_hex":h[257:265].hex(),"name_hex":h[:100].rstrip(b"\0").hex(),"prefix_hex":h[345:500].hex(),"header_sha256":sha(h),"computed_checksum":calc}
        headers.append(row)
        row["checksum"]=octal(h[148:156]);need(row["checksum"]==calc,"TAR_CHECKSUM")
        size=octal(h[124:136]);row["size"]=size
        if count==1 and live:need(h[:100]==b"geojson/"+bytes(92) and flag==b"5" and size==0 and calc==6279 and h[345:500]==GEO_PREFIX,"GEO_FIRST_HEADER")
        need(h[257:265]==b"ustar\0"+b"00","GEO_MAGIC_VERSION")
        need(flag in (b"0",b"\0",b"5"),"NONREGULAR_ENTRY")
        need(not any(h[157:257]),"LINK_METADATA")
        need(not any(h[345:476]) and not any(h[500:512]),"GEO_PREFIX_OR_PADDING")
        for field in (h[476:488],h[488:500]):
            need(not any(field) or re.fullmatch(rb"[0-7]{11}\x00",field) is not None,"GEO_TIMESTAMP")
        mode=geo_numeric(h[100:108]);need(mode<=0o777,"GEO_MODE")
        for field in (h[108:116],h[116:124],h[136:148]):geo_numeric(field,True)
        need(geo_numeric(h[329:337],True)==0 and geo_numeric(h[337:345],True)==0,"GEO_DEVICE")
        # Owner/group are inert; require normal ASCII, NUL padding, no controls.
        for field in (h[265:297],h[297:329]):
            need(all(32<=ord(x)<127 for x in geo_field(field)),"GEO_OWNER_FIELD")
        directory=flag==b"5";need(not directory or size==0,"GEO_DIRECTORY_SIZE")
        raw_name=geo_field(h[:100]);name,canonical=geo_path(raw_name,directory)
        row.update(raw_path=raw_name,canonical_path=canonical,directory=directory)
        key=name.casefold();need(key not in seen,"DUPLICATE_PATH")
        if name=="geojson":need(count==1 and directory,"GEO_ROOT_POSITION")
        parts=name.split("/")
        for i in range(1,len(parts)+1):
            actual="/".join(parts[:i]);k=actual.casefold()
            need(spell.get(k,actual)==actual,"GEO_CASE_COLLISION");spell[k]=actual
            if i<len(parts):need(seen.get(k)!=False,"GEO_FILE_ANCESTOR")
        need(directory or not any(x.startswith(key+"/") for x in spell),"GEO_FILE_DESCENDANT")
        seen[key]=directory
        end=pos+size;pad=pos+((size+511)//512)*512
        need(pad<=len(raw) and not any(raw[end:pad]),"TAR_MEMBER_BOUNDS")
        row.update(data_offset=pos,next_offset=pad)
        if not directory:
            need(canonical.rsplit("/",1)[-1].lower()!="package.json" or canonical=="package/package.json","GEO_NESTED_MANIFEST")
            files[canonical]=(pos,end)
        pos=pad
    raise Hold("TAR_NO_TRAILER")

def geo_tests():
    tests=[]
    n=N[11];need(geo_mode(n) and not geo_mode({**n,"version":"x"}) and not geo_mode({**n,"integrity":"x"}) and not geo_mode({**n,"tarball_metadata_only":"x"}),"GEO_IDENTITY_TEST")
    tests.append("identity_binding")
    manifest_bytes=canon({"name":n["name"],"version":n["version"],"license":n["license"],"types":"index.d.ts"})
    def mk(name,flag=b"0",body=b"",prefix=GEO_PREFIX,magic=b"ustar\0"+b"00",patch=None):
        h=bytearray(512)
        if isinstance(name,str):name=name.encode()
        h[:len(name)]=name
        h[100:108]=b"0000755\0";h[108:116]=b"0000000\0";h[116:124]=b"0000000\0"
        h[124:136]=("%011o\0"%len(body)).encode();h[136:148]=b"00000000000\0"
        h[156:157]=flag;h[257:265]=magic;h[345:500]=prefix
        if patch:
            for a,b in patch:h[a:a+len(b)]=b
        h[148:156]=b"        ";h[148:156]=("%06o\0 "%sum(h)).encode()
        return bytes(h)+body+bytes((-len(body))%512)
    root=mk("geojson/",b"5")
    mf=mk("geojson/package.json",body=manifest_bytes)
    tail=bytes(1024)
    def scan(b,limit=5000):return inspect_geo_tar(b,limit,[],False)
    def reject(label,fn,expected):
        try:fn()
        except Hold as e:need(str(e)==expected,"GEO_TEST_WRONG_"+label+"_"+str(e));tests.append(label);return
        raise Hold("GEO_TEST_ACCEPTED_"+label)
    valid=root+mf+mk("geojson/lib/",b"5",prefix=bytes(155))+mk("geojson/index.d.ts",body=b"export {}")+tail
    files,count=scan(valid);need(count==4 and len(files)==2 and manifest(valid,files,n)["types"]=="index.d.ts" and valid[slice(*files["package/index.d.ts"])]==b"export {}","GEO_TEST_POSITIVE");tests.append("canonical_manifest_entrypoint_directory_timestamp")
    reject("strict_default",lambda:inspect_tar(valid,5000),"NONREGULAR_ENTRY")
    reject("live_first",lambda:inspect_geo_tar(valid,5000,[],True),"GEO_FIRST_HEADER")
    reject("magic",lambda:scan(mk("geojson/",b"5",magic=b"ustar  \0")+mf+tail),"GEO_MAGIC_VERSION")
    reject("checksum",lambda:scan(b"x"+valid[1:]),"TAR_CHECKSUM")
    for label,patch,expected in [
        ("prefix",[(345,b"x")],"GEO_PREFIX_OR_PADDING"),("padding",[(500,b"x")],"GEO_PREFIX_OR_PADDING"),("timestamp",[(476,b"9")],"GEO_TIMESTAMP"),("base256",[(476,b"\x80")],"GEO_TIMESTAMP"),("linkmeta",[(157,b"x")],"LINK_METADATA"),("device_number",[(329,b"0000001\0")],"GEO_DEVICE"),("setuid",[(100,b"0004755\0")],"GEO_MODE"),("size_base256",[(124,b"\x80")],"TAR_NUMERIC")]:
        reject(label,lambda p=patch:scan(mk("geojson/",b"5",patch=p)+mf+tail),expected)
    for flag in (b"1",b"2",b"3",b"4",b"6",b"S",b"x",b"g",b"L",b"K"):
        reject("type_"+flag.hex(),lambda f=flag:scan(root+mk("geojson/x",f)+mf+tail),"NONREGULAR_ENTRY")
    reject("directory_nonzero",lambda:scan(mk("geojson/",b"5",body=b"x")+mf+tail),"GEO_DIRECTORY_SIZE")
    reject("root_regular",lambda:scan(mk("geojson")+mf+tail),"GEO_ROOT_FILE")
    reject("root_duplicate",lambda:scan(root+root+mf+tail),"DUPLICATE_PATH")
    for label,name,expected in [("mixed","package/x","GEO_ROOT"),("absolute","/geojson/x","GEO_ROOT"),("drive","C:/geojson/x","GEO_ROOT"),("unc","//geojson/x","GEO_ROOT"),("traversal","geojson/../x","GEO_PATH"),("backslash","geojson/a\\b","GEO_PATH"),("reserved","geojson/CON.txt","GEO_PATH"),("nonascii","geojson/\u00e9","GEO_PATH"),("control","geojson/\x01","GEO_PATH")]:
        reject(label,lambda name=name:scan(root+mk(name)+mf+tail),expected)
    reject("duplicate",lambda:scan(root+mf+mf+tail),"DUPLICATE_PATH")
    reject("case",lambda:scan(root+mk("geojson/A/x")+mk("geojson/a/y")+mf+tail),"GEO_CASE_COLLISION")
    reject("ancestor",lambda:scan(root+mk("geojson/a")+mk("geojson/a/b")+mf+tail),"GEO_FILE_ANCESTOR")
    reject("descendant",lambda:scan(root+mk("geojson/a/b")+mk("geojson/a")+mf+tail),"GEO_FILE_DESCENDANT")
    reject("alignment",lambda:scan(valid[:-1]),"TAR_ALIGNMENT")
    reject("trailer",lambda:scan(valid[:-1024]),"TAR_NO_TRAILER")
    reject("bad_member_padding",lambda:scan(root+mf+mk("geojson/x",body=b"x")[:-1]+b"z"+tail),"TAR_MEMBER_BOUNDS")
    reject("entry_cap",lambda:scan(valid,1),"ENTRY_CAP")
    reject("missing_manifest",lambda:scan(root+tail),"MANIFEST_MISSING")
    reject("nested_manifest",lambda:scan(root+mk("geojson/lib/package.json")+mf+tail),"GEO_NESTED_MANIFEST")
    for label,change,expected in [("wrong_name",{"name":"x"},"MANIFEST_IDENTITY"),("wrong_dependency",{"dependencies":{"x":"1"}},"MANIFEST_dependencies"),("wrong_script",{"scripts":{"install":"x"}},"MANIFEST_SCRIPTS"),("wrong_licence",{"license":"x"},"MANIFEST_LICENCE")]:
        m=canon({**strict(manifest_bytes),**change});raw=root+mk("geojson/package.json",body=m)+tail
        reject(label,lambda raw=raw:manifest(raw,scan(raw)[0],n),expected)
    reject("entrypoint_traversal",lambda:geo_path("geojson/../x"),"GEO_PATH")
    reject("executable",lambda:classify_path("package/x.d.ts",b"MZ",n),"NATIVE_OR_EXECUTABLE")
    need(CT-8445261==58663603 and ET-41824256==92393472 and 15000-1621==13379,"GEO_CUMULATIVE_TEST");tests.append("cumulative_caps")
    need(not R["requests"],"GEO_NETWORK_BEFORE_TESTS");tests.append("zero_get_before_tests")
    return tests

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
PERMISSIVE={"MIT","ISC","BSD-2-Clause","BSD-3-Clause","(MIT OR Apache-2.0)"}
PINNED={n["name"]:n for n in N}
JS=re.compile(r"(?i)\.(js|mjs|cjs)(\.map)?$")
NATIVE=re.compile(r"(?i)\.(exe|dll|node|so(?:\.\d+)*|dylib|wasm|sys|com|msi|elf|a|lib|o|obj)$")
def native_magic(b):
    return b.startswith((b"MZ",b"\x7fELF",b"\x00asm",b"\xfe\xed\xfa\xce",b"\xce\xfa\xed\xfe",b"\xfe\xed\xfa\xcf",b"\xcf\xfa\xed\xfe",b"\xca\xfe\xba\xbe",b"\xbe\xba\xfe\xca",b"\xca\xfe\xba\xbf",b"\xbf\xba\xfe\xca",b"!<arch>\n",b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"))
def classify_path(path,content,n):
    need(not NATIVE.search(path) and not native_magic(content),"NATIVE_OR_EXECUTABLE")
    parts=path.split("/")
    if "node_modules" not in [x.lower() for x in parts]:return None
    need(parts.count("node_modules")==1,"BUNDLE_PATH")
    i=parts.index("node_modules")+1
    need(i<len(parts),"BUNDLE_PATH")
    count=2 if parts[i].startswith("@") else 1
    name="/".join(parts[i:i+count]);tail="/".join(parts[i+count:])
    need(name in PINNED and name in n["dependencies"],"UNKNOWN_BUNDLED_IDENTITY")
    if tail=="package.json":
        m=strict(content);need(isinstance(m,dict) and m.get("name")==name and m.get("version")==PINNED[name]["version"],"BUNDLED_VERSION_MISMATCH")
        # The review-only exception is limited to JS and source maps, not nested manifests.
        raise Hold("UNEXPECTED_BUNDLED_SHAPE")
    need(bool(JS.search(tail)) and bool(tail),"UNEXPECTED_BUNDLED_SHAPE")
    return {"name":name,"candidate_version":PINNED[name]["version"],"path":path,"bytes":len(content),"sha256":sha(content),"provenance":"UNRESOLVED_NAME_ONLY"}
def sourcemap(content):
    # Never follow sourceRoot or URLs; hash source paths and text, no raw source in logs.
    if len(content)>8*M:return {"status":"NOT_PARSED_SIZE_LIMIT","sha256":sha(content)}
    try:
        d=strict(content)
        need(isinstance(d,dict) and d.get("version")==3 and isinstance(d.get("sources"),list),"SOURCEMAP_SHAPE")
        src=d["sources"];texts=d.get("sourcesContent")
        need(len(src)<=5000 and all(isinstance(x,str) and len(x)<=4096 for x in src),"SOURCEMAP_SOURCES")
        need(texts is None or (isinstance(texts,list) and len(texts)==len(src) and all(x is None or isinstance(x,str) for x in texts)),"SOURCEMAP_CONTENT")
        return {"status":"HASHED","source_count":len(src),"source_root_sha256":sha(str(d.get("sourceRoot","")).encode()),"sources":[{"path_sha256":sha(x.encode()),"content_sha256":sha(texts[i].encode()) if texts is not None and texts[i] is not None else None} for i,x in enumerate(src)]}
    except (Hold,UnicodeError,RecursionError):return {"status":"NOT_PARSED_UNSUPPORTED","sha256":sha(content)}
def notice_review(lic,notices):
    need(lic in PERMISSIVE,"LICENCE_OUTSIDE_APPROVED_SET")
    # A marker is evidence, never a legal clearance. Missing/ambiguous text is review only.
    expected={"MIT":"MIT","ISC":"ISC","BSD-2-Clause":"BSD","BSD-3-Clause":"BSD","(MIT OR Apache-2.0)":"MIT"}[lic]
    return "NOTICE_REVIEW_REQUIRED" if not notices or not any(expected in x["markers"] or (lic=="(MIT OR Apache-2.0)" and "Apache-2.0" in x["markers"]) for x in notices) else "NOTICE_PRESENT_REVIEW_PENDING"
ENTRY_FIELDS=("main","module","browser","exports","types","bin","style","imports")
GEO_FILES={"package/LICENSE","package/README.md","package/index.d.ts","package/package.json"}
def bounded_fields(p):
    out={}
    for k in ENTRY_FIELDS:
        if k not in p:continue
        v=p[k]
        if isinstance(v,str):
            need(len(v)<=512,"ENTRYPOINT_EVIDENCE_CAP")
            # Only inert path-like values are logged literally; URLs, controls and
            # other unexpected shapes retain a digest without revealing secrets.
            out[k]={"kind":"string","length":len(v),"sha256":sha(canon(v))}
            if re.fullmatch(r"[A-Za-z0-9_@./ +\\-]*",v):out[k]["value"]=v
        else:
            b=canon(v);need(len(b)<=64*1024,"ENTRYPOINT_EVIDENCE_CAP")
            out[k]={"kind":type(v).__name__,"sha256":sha(b),"bytes":len(b)}
    return out
def evidence(n,phase,payload,live):
    if not live:return
    ident=n["name"]+"@"+n["version"]
    d=canon({"identity":ident,"phase":phase,"data":payload})
    used=R.setdefault("evidence_bytes_by_package",{}).get(ident,0)
    total=R.get("evidence_bytes",0)
    need(used+len(d)<=512*1024 and total+len(d)<=2*M,"EVIDENCE_CAP")
    R["evidence_bytes_by_package"][ident]=used+len(d);R["evidence_bytes"]=total+len(d)
    chunks=[d[i:i+12000] for i in range(0,len(d),12000)]
    digest=sha(d)
    for i,b in enumerate(chunks):
        print("LAP_D152_STAGE_CHUNK "+json.dumps({"identity":ident,"phase":phase,"index":i,"total":len(chunks),"sha256":digest,"base64":base64.b64encode(b).decode()},separators=(",",":")),flush=True)
    R.setdefault("stages",[]).append({"identity":ident,"phase":phase,"sha256":digest,"bytes":len(d),"chunks":len(chunks)})
def phase(name,live):
    if live:R["phase"]=name
def direct_entrypoints(p,files,n,count,gh,live):
    direct=[]
    sentinel=geo_mode(n) and p.get("main")=="" and "main" in p
    if sentinel:
        if live:R["entrypoint_field"]="main"
        need(p.get("types")=="index.d.ts" and "package/index.d.ts" in files,"DECLARATION_TYPES")
        need(set(files)==GEO_FILES and count==5 and len(gh)==5 and sum(x["directory"] for x in gh)==1,"DECLARATION_SHAPE")
        for k in ("module","style","bin","imports","exports","browser"):
            if live:R["entrypoint_field"]=k
            need(k not in p or p[k] is None,"DECLARATION_RUNTIME_FIELD")
        direct.append({"field":"main","classification":"DECLARATION_ONLY_EMPTY_SENTINEL","runtime_entrypoint":False})
    for k in ("main","module","types","style"):
        if live:R["entrypoint_field"]=k
        v=p.get(k)
        if sentinel and k=="main":continue
        if isinstance(v,str):
            path="package/"+v.removeprefix("./");safe_name(path)
            if geo_mode(n):
                geo_path("geojson/"+v.removeprefix("./"))
                need(k=="types","DECLARATION_RUNTIME_FIELD")
            direct.append({"field":k,"path":path,"present":path in files or path+".js" in files or path+"/index.js" in files})
    if geo_mode(n):
        if live:R["entrypoint_field"]="main"
        need(sentinel,"DECLARATION_SENTINEL_REQUIRED")
    if live:R.pop("entrypoint_field",None)
    return direct

def inspect_static(data,n,cap,entries_cap):
    phase("integrity",True)
    verify_hash(data,n["integrity"])
    evidence(n,"integrity",{"sha512":n["integrity"],"compressed":len(data),"status":"VERIFIED"},True)
    phase("inflate",True)
    try:raw=inflate(data,cap)
    except Exception:R["unobserved_expansion_upper_bound"]=cap;R["pending_entry_charge"]=entries_cap;raise
    R["expanded_bytes"]+=len(raw);need(R["expanded_bytes"]+R["prior_expanded_bytes"]<=ET,"AGGREGATE_EXPANDED")
    R["pending_entry_charge"]=min(entries_cap,len(raw)//512)
    gh=[]
    phase("tar_structure",True)
    if geo_mode(n):
        need(len(data)==3385 and len(raw)==14336,"GEO_FROZEN_LENGTH")
        R["geo_headers"]=gh
        files,count=inspect_geo_tar(raw,entries_cap,gh)
    else:files,count=inspect_tar(raw,entries_cap)
    R["entry_count"]+=count;R["pending_entry_charge"]=0;need(R["entry_count"]+R["prior_entry_count"]<=15000,"AGGREGATE_ENTRIES")
    evidence(n,"tar_structure",{"entries":count,"regular_files":len(files),"expanded":len(raw),"geo_headers":gh},True)
    return inspect_members(raw,files,n,count,gh,len(data),True)
def inspect_members(raw,files,n,count,gh,compressed,live=False):
    phase("manifest",live)
    need("package/package.json" in files,"MANIFEST_MISSING")
    a,b=files["package/package.json"];need(b-a<=M,"MANIFEST_SIZE")
    evidence(n,"manifest_raw",{"sha256":sha(raw[a:b]),"size":b-a},live)
    p=manifest(raw,files,n)
    fields=bounded_fields(p)
    evidence(n,"manifest_verified",{"sha256":sha(raw[a:b]),"size":b-a,"entrypoints":fields,"identity":"VERIFIED","dependencies":"VERIFIED","scripts":"VERIFIED","license":p["license"]},live)
    need(p["license"] in PERMISSIVE,"LICENCE_OUTSIDE_APPROVED_SET")
    phase("static_scan",live)
    inventory=[];notices=[];bundles=[];standalone=[];candidates=[];scripts=p.get("scripts") or {}
    for path,(a,b) in sorted(files.items()):
        need(time.monotonic()-START<398,"CONTROLLER_CAP")
        content=raw[a:b];h=sha(content);inventory.append([path,b-a,h])
        # Record all detected executable/bundle findings before a hard stop.
        try:bundle=classify_path(path,content,n)
        except Hold as e:
            R["hard_finding"]={"name":n["name"],"path":path,"bytes":b-a,"sha256":h,"reason":str(e)};raise
        if bundle:
            if path.lower().endswith(".map"):bundle["source_map"]=sourcemap(content)
            bundles.append(bundle)
        elif JS.search(path):
            standalone.append({"path":path,"bytes":b-a,"sha256":h})
        leaf=path.rsplit("/",1)[-1]
        if re.search(r"(?i)^(licen[cs]e|copying|notice|copyright|third[-_ ]?party)",leaf):
            need(b-a<=M,"NOTICE_SIZE")
            try:t=content.decode("utf-8",errors="strict")
            except UnicodeError:raise Hold("NOTICE_ENCODING") from None
            markers=[x for x,pat in [("MIT",r"permission is hereby granted"),("BSD",r"redistribution and use in source and binary forms"),("ISC",r"permission to use, copy, modify"),("Apache-2.0",r"apache license"),("copyright",r"copyright")] if re.search(pat,t,re.I)]
            # Explicit contrary terms are a stop, not a review-only exception.
            need(not re.search(r"(?i)\b(?:no inspection|inspection (?:is )?prohibited|no reverse engineering|reverse engineering (?:is )?prohibited)\b",t),"INSPECTION_RESTRICTION")
            notices.append({"path":path,"bytes":b-a,"sha256":h,"markers":markers})
        if re.search(r"(?i)(?:/dist/|worker|bundle)",path) and re.search(r"\.(?:js|mjs|cjs|css)$",path):
            candidates.append({"path":path,"bytes":b-a,"sha256":h,"import_markers":len(re.findall(rb"\b(?:import|require)\s*[\(\"']",content)),"source_map_marker":b"sourceMappingURL=" in content,"licence_marker":b"@license" in content.lower()})
    evidence(n,"static_scan",{"inventory":inventory,"notices":notices,"bundled":bundles,"standalone_js":standalone,"magic_checked_entries":len(files),"status":"BOUNDED_SCAN_NO_HARD_FINDING"},live)
    phase("entrypoints",live)
    direct=direct_entrypoints(p,files,n,count,gh,live)
    evidence(n,"entrypoints",{"direct":direct,"status":"VALIDATED_METADATA_ONLY"},live)
    entrypoints=fields
    result={"name":n["name"],"version":n["version"],"sha512":n["integrity"],"compressed":compressed,"expanded":len(raw),"entries":count,"inventory_sha256":sha(canon(inventory)),"manifest_sha256":sha(raw[slice(*files["package/package.json"])]),"license":p["license"],"notices":notices,"entrypoints":entrypoints,"direct_entrypoints":direct,"dist_worker_inventory":candidates,"dist_worker_total":len(candidates),"bundled":bundles,"standalone_js":standalone,"lifecycle_scripts":[k for k in scripts if k in ("preinstall","install","postinstall","prepare","prepack","postpack")],"script_metadata_sha256":sha(canon(scripts)),"static_safety":"BOUNDED_SCAN_NO_HARD_FINDING","magic_checked_entries":len(files),"integrity":"VERIFIED","manifest":"VERIFIED","notice_status":notice_review(p["license"],notices),"bundle_status":"BUNDLE_PROVENANCE_REVIEW_REQUIRED" if bundles else "NO_NAMED_BUNDLE_FINDING_NOT_CLEARANCE","advisory_status":"PRIOR_NO_MATCHES_NOT_CLEARANCE","clearance":"REVIEW_REQUIRED"}
    if geo_mode(n):result.update(raw_headers=gh,regular_inventory=inventory,raw_root="geojson",directories=count-len(files))
    # No silent truncation of relevant evidence; compact, chunked logs are bounded.
    need(len(canon(result))<=512*1024,"EVIDENCE_CAP")
    return result
def emit_package(p):
    data=canon(p);need(len(data)<=512*1024,"EVIDENCE_CAP")
    ident=p["name"]+"@"+p["version"];used=R.setdefault("evidence_bytes_by_package",{}).get(ident,0);total=R.get("evidence_bytes",0)
    need(used+len(data)<=512*1024 and total+len(data)<=2*M,"EVIDENCE_CAP")
    R["evidence_bytes_by_package"][ident]=used+len(data);R["evidence_bytes"]=total+len(data)
    chunks=[data[i:i+12000] for i in range(0,len(data),12000)]
    ident=p["name"]+"@"+p["version"];digest=sha(data)
    for i,b in enumerate(chunks):
        print("LAP_D152_PACKAGE_CHUNK "+json.dumps({"identity":ident,"index":i,"total":len(chunks),"sha256":digest,"base64":base64.b64encode(b).decode()},separators=(",",":")),flush=True)
    return {"name":p["name"],"version":p["version"],"sha256":digest,"chunks":len(chunks),"bytes":len(data),"compressed":p["compressed"],"expanded":p["expanded"],"entries":p["entries"],"notice_status":p["notice_status"],"bundle_status":p["bundle_status"],"clearance":"REVIEW_REQUIRED"}
def final_gate(records):
    return len(records)==28 and all(x.get("clearance")=="VERIFIED_CLEARANCE" for x in records)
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
    n=PINNED["@maplibre/maplibre-gl-style-spec"]
    need(notice_review("ISC",[])=="NOTICE_REVIEW_REQUIRED","SELFTEST_NOTICE");tests.append("missing_notice_review")
    need(notice_review("ISC",[{"markers":["BSD"]}])=="NOTICE_REVIEW_REQUIRED","SELFTEST_AMBIGUOUS_NOTICE");tests.append("ambiguous_notice_review")
    q=classify_path("package/dist/node_modules/quickselect/index.mjs",b"export default 1",n);need(q["name"]=="quickselect" and q["candidate_version"]=="3.0.0","SELFTEST_BUNDLE");tests.append("declared_js_bundle_review")
    reject("unknown_bundle",lambda:classify_path("package/dist/node_modules/unknown/index.js",b"x",n),"UNKNOWN_BUNDLED_IDENTITY")
    reject("bundle_wrong_version",lambda:classify_path("package/dist/node_modules/quickselect/package.json",b'{"name":"quickselect","version":"2.0.0"}',n),"BUNDLED_VERSION_MISMATCH")
    reject("unexpected_bundle_shape",lambda:classify_path("package/dist/node_modules/quickselect/x.txt",b"x",n),"UNEXPECTED_BUNDLED_SHAPE")
    reject("binary_magic",lambda:classify_path("package/x.js",b"MZfake",n),"NATIVE_OR_EXECUTABLE")
    reject("wasm_magic",lambda:classify_path("package/x.js",b"\x00asm",n),"NATIVE_OR_EXECUTABLE")
    reject("binary_extension",lambda:classify_path("package/x.dll",b"x",n),"NATIVE_OR_EXECUTABLE")
    need(not final_gate([{"clearance":"VERIFIED_CLEARANCE"}]*27+[{"clearance":"REVIEW_REQUIRED"}]),"SELFTEST_CLEARANCE");tests.append("final_gate_refusal")
    need(final_gate([{"clearance":"VERIFIED_CLEARANCE"}]*28),"SELFTEST_GATE_POSITIVE");tests.append("final_gate_positive")
    need(sourcemap(b'{"version":3,"sources":["x.js"],"sourcesContent":["a"]}')["sources"][0]["content_sha256"]==sha(b"a"),"SELFTEST_MAP");tests.append("sourcemap_hash")
    R["selftests"]=tests
def bind_prior():
    with open(os.path.join(os.path.dirname(__file__),"prior_a2a_c3.json"),"rb") as f:p=strict(f.read(2*M))
    need(p["run_id"]=="46520649669" and p["activation_sha"]=="923368f485371139958c1a864caf2b45d36df1e5" and p["error"]=="STATIC_RIGHTS_OR_BUNDLING" and p["disarm_sha"]=="f7023ffe42aa369390c6fed687fbd229a821b93b","PRIOR_IDENTITY")
    prior=p["reused_packages"]+p["packages"]
    need(len(prior)==9 and len({x["name"] for x in prior})==9 and all(x["name"]==n["name"] and x["version"]==n["version"] and x["sha512"]==n["integrity"] for x,n in zip(prior,N[:9])),"PRIOR_PACKAGE_BINDING")
    need(p["header_status"]=="HEADER_REVIEW_REQUIRED" and p["header"]["sha256"]=="5c7e17d6e6f0963610ae1b1832a5bcf1f3836bfa7b0484f158d331ff155e4389" and p["header"]["etag"]=='"342cee8857db18aecce3d8b0f3da972c-522"',"PRIOR_HEADER")
    totals=tuple(sum(x[k] for x in prior) for k in ("compressed","expanded","entries"));need(totals==(8214017,40302080,1294),"PRIOR_TOTALS")
    need(p["compressed_bytes"]+p["prior_compressed_bytes"]==totals[0] and p["expanded_bytes"]+p["prior_expanded_bytes"]==totals[1] and p["entry_count"]+p["prior_entry_count"]==totals[2],"PRIOR_ACCOUNTING")
    need(len(prior[8]["bundled_binary_flags"])==8 and prior[8]["bundled_binary_total"]==8 and all(JS.search(x["path"]) for x in prior[8]["bundled_binary_flags"]),"PRIOR_BUNDLE")
    R.update(prior_compressed_bytes=totals[0],prior_expanded_bytes=totals[1],prior_entry_count=totals[2],prior_receipt_sha256=sha(canon(p)),header_status="HEADER_REVIEW_REQUIRED",header=p["header"],prior_run_id=46520649669,prior_packages=[{"name":x["name"],"version":x["version"],"integrity":"VERIFIED","manifest":"VERIFIED","notice_status":"PRIOR_EVIDENCE_REVIEW_PENDING","bundle_status":"PRIOR_EVIDENCE_REVIEW_PENDING","clearance":"REVIEW_REQUIRED","inventory_sha256":x["inventory_sha256"]} for x in prior],prior_evidence_gap="No replay; prior receipt has no complete standalone or source-map source hashes, no new magic scan; style-spec embedded bytes not independently bound.")
    return prior
def bind_d150():
    with open(os.path.join(os.path.dirname(__file__),"prior_d149_c4.json"),"rb") as f:c=strict(f.read(4*M))
    with open(os.path.join(os.path.dirname(__file__),"prior_d150.json"),"rb") as f:d=strict(f.read(2*M))
    need(c["run_id"]=="46523096869" and c["error"]=="NONREGULAR_ENTRY" and c["disarm_sha"]=="d87a2ecb67e79f2ba009cfbefdb657e36dd5adf5","C4_BIND")
    need(d["run_id"]=="46555198230" and d["error"]=="AMBIGUOUS_FIELD" and d["integrity"]=="PASS" and d["disarm_sha"]=="4fa30adae062b34f6839c14603600fb6654f1e65","D150_BIND")
    records=c["chunk_reconstruction"]["records"]
    need(c["chunk_reconstruction"]["verified_packages"]==2 and len(records)==2 and len(c["packages"])==2,"C4_RECORD_COUNT")
    for x,n,s in zip(records,N[9:11],c["packages"]):
        need(x["name"]==n["name"]==s["name"] and x["version"]==n["version"]==s["version"] and x["sha512"]==n["integrity"] and sha(canon(x))==s["sha256"] and len(canon(x))==s["bytes"],"C4_PACKAGE_BIND")
    need(c["cumulative"]["compressed_bytes"]==8441876 and c["cumulative"]["expanded_bytes"]==41809920 and c["cumulative"]["conservative_entry_charge"]==1593,"C4_CAP_BIND")
    need(d["prior_charges"]==[8441876,41809920,1593] and d["compressed_bytes"]==3385 and d["expanded_bytes"]==14336 and d["headers"][0]["raw_name_hex"]=="67656f6a736f6e2f" and bytes.fromhex(d["headers"][0]["raw_prefix_hex"]).ljust(155,b"\0")==GEO_PREFIX,"D150_HEADER_BIND")
    need(d["conservative_cumulative"]=={"compressed":8445261,"expanded":41824256,"entries":1621},"D150_CAP_BIND")
    R.update(prior_compressed_bytes=8445261,prior_expanded_bytes=41824256,prior_entry_count=1621,prior_c4_sha256=sha(canon(c)),prior_d150_sha256=sha(canon(d)))
    R["prior_packages"].extend({"name":x["name"],"version":x["version"],"integrity":"VERIFIED","manifest":"VERIFIED","notice_status":x["notice_status"],"bundle_status":x["bundle_status"],"clearance":"REVIEW_REQUIRED","inventory_sha256":x["inventory_sha256"]} for x in records)
    need(len(R["prior_packages"])==11,"PRIOR_COUNT")

def integrated_tests():
    tests=[];n=N[11]
    p={"name":n["name"],"version":n["version"],"license":n["license"],"main":"","types":"index.d.ts"}
    def fixture(manifest_p=p,omit=None,extra=None,body=b"export {}"):
        content={"geojson/LICENSE":b"Permission is hereby granted","geojson/README.md":b"fixture","geojson/index.d.ts":body,"geojson/package.json":canon(manifest_p)}
        if omit:content.pop(omit)
        if extra:content.update(extra)
        o=io.BytesIO()
        with tarfile.open(fileobj=o,mode="w",format=tarfile.USTAR_FORMAT) as t:
            d=tarfile.TarInfo("geojson/");d.type=tarfile.DIRTYPE;t.addfile(d)
            for name,b in content.items():
                i=tarfile.TarInfo(name);i.size=len(b);t.addfile(i,io.BytesIO(b))
        raw=o.getvalue();headers=[];files,count=inspect_geo_tar(raw,5000,headers,False)
        return raw,files,count,headers
    def run(p=p,omit=None,extra=None,body=b"export {}"):
        raw,files,count,headers=fixture(p,omit,extra,body)
        return inspect_members(raw,files,n,count,headers,0,False)
    def reject(label,fn,expected):
        try:fn()
        except Hold as e:need(str(e)==expected,"D152_TEST_WRONG_"+label+"_"+str(e));tests.append(label);return
        raise Hold("D152_TEST_ACCEPTED_"+label)
    r=run()
    need(r["clearance"]=="REVIEW_REQUIRED" and r["magic_checked_entries"]==4 and r["directories"]==1 and r["notice_status"]=="NOTICE_PRESENT_REVIEW_PENDING" and r["direct_entrypoints"]==[{"field":"main","classification":"DECLARATION_ONLY_EMPTY_SENTINEL","runtime_entrypoint":False},{"field":"types","path":"package/index.d.ts","present":True}] and any(x[0]=="package/index.d.ts" and x[2]==sha(b"export {}") for x in r["regular_inventory"]),"D152_INTEGRATED_POSITIVE")
    tests.append("full_pipeline_declaration_fixture")
    reject("original_empty_main",lambda:safe_name("package/"),"UNSAFE_PATH")
    raw,files,count,headers=fixture()
    for k in ("name","version","integrity","tarball_metadata_only"):
        reject("wrong_identity_"+k,lambda k=k:direct_entrypoints(p,files,{**n,k:"wrong"},count,headers,False),"UNSAFE_PATH")
    reject("missing_declaration",lambda:run(omit="geojson/index.d.ts"),"DECLARATION_TYPES")
    reject("wrong_types",lambda:run({**p,"types":"./index.d.ts"}),"DECLARATION_TYPES")
    reject("empty_types",lambda:run({**p,"types":""}),"DECLARATION_TYPES")
    for k in ("module","style","bin","imports","exports","browser"):
        reject("runtime_"+k,lambda k=k:run({**p,k:"runtime.js"}),"DECLARATION_RUNTIME_FIELD")
    for k in ("module","style"):
        reject("empty_"+k,lambda k=k:run({**p,k:""}),"DECLARATION_RUNTIME_FIELD")
    for label,v,reason in [("space"," ","UNSAFE_PATH"),("dot",".","UNSAFE_PATH"),("dot_slash","./","UNSAFE_PATH"),("traversal","../x","UNSAFE_PATH"),("absolute","/x","UNSAFE_PATH"),("drive","C:/x","UNSAFE_PATH"),("backslash","a\\b","UNSAFE_PATH")]:
        reject(label,lambda v=v:run({**p,"main":v}),reason)
    reject("nonempty_main",lambda:run({**p,"main":"index.d.ts"}),"DECLARATION_RUNTIME_FIELD")
    reject("absent_main",lambda:run({k:v for k,v in p.items() if k!="main"}),"DECLARATION_SENTINEL_REQUIRED")
    reject("unexpected_js",lambda:run(extra={"geojson/runtime.js":b"export {}"}),"DECLARATION_SHAPE")
    reject("unexpected_native",lambda:run(extra={"geojson/x.dll":b"MZ"}),"NATIVE_OR_EXECUTABLE")
    reject("native_magic",lambda:run(body=b"MZ"),"NATIVE_OR_EXECUTABLE")
    reject("unexpected_member",lambda:run(extra={"geojson/other.txt":b"x"}),"DECLARATION_SHAPE")
    reject("unsafe_type",lambda:run({**p,"types":"../index.d.ts"}),"DECLARATION_TYPES")
    reject("wrong_manifest",lambda:run({**p,"version":"x"}),"MANIFEST_IDENTITY")
    reject("oversize_field",lambda:bounded_fields({"main":"x"*513}),"ENTRYPOINT_EVIDENCE_CAP")
    need(bounded_fields({"main":"","types":"index.d.ts"})["main"]["value"]=="" and "value" not in bounded_fields({"main":"https://example.com/private?token=x"})["main"],"D152_REDACTION");tests.append("bounded_metadata")
    # Exercise stage serialization and caps without network, package data or live logs.
    import contextlib
    snapshot=dict(R)
    try:
        R.pop("evidence_bytes",None);R.pop("evidence_bytes_by_package",None);R.pop("stages",None)
        buf=io.StringIO()
        with contextlib.redirect_stdout(buf):evidence(n,"fixture",{"field":"main","value":""},True)
        line=buf.getvalue().strip();need(line.startswith("LAP_D152_STAGE_CHUNK "),"D152_STAGE_PREFIX")
        chunk=json.loads(line.split(" ",1)[1]);decoded=base64.b64decode(chunk["base64"],validate=True)
        need(chunk["index"]==0 and chunk["total"]==1 and sha(decoded)==chunk["sha256"] and strict(decoded)["data"]["value"]=="" and R["stages"][0]["bytes"]==len(decoded),"D152_STAGE_BIND")
        tests.append("stage_chunk_roundtrip")
        R["evidence_bytes"]=2*M
        reject("stage_cap",lambda:evidence(n,"fixture",{},True),"EVIDENCE_CAP")
    finally:
        R.clear();R.update(snapshot)
    need(not R["requests"],"D152_NETWORK_BEFORE_TESTS");tests.append("zero_get_before_integrated_tests")
    return tests

def bind_d151():
    with open(os.path.join(os.path.dirname(__file__),"prior_d151.json"),"rb") as f:d=strict(f.read(2*M))
    need(d["run_id"]=="46558066709" and d["error"]=="UNSAFE_PATH" and d["disarm_sha"]=="e0e1001c0249d6609a25f3e88426e1b8d7dd8d11" and len(d["requests"])==1 and not d["packages"] and d["entry_count"]==5 and d["compressed_bytes"]==3385 and d["expanded_bytes"]==14336,"D151_BIND")
    need(d["requests"][0]["url"]==GEO_URL and d["prior_compressed_bytes"]==8445261 and d["prior_expanded_bytes"]==41824256 and d["prior_entry_count"]==1621 and d["conservative_cumulative"]=={"compressed":8448646,"expanded":41838592,"entries":1626},"D151_CAP_BIND")
    need([x["canonical_path"] for x in d["geo_headers"]]==["package","package/LICENSE","package/README.md","package/index.d.ts","package/package.json"],"D151_HEADER_BIND")
    R.update(prior_compressed_bytes=8448646,prior_expanded_bytes=41838592,prior_entry_count=1626,prior_d151_sha256=sha(canon(d)))
def main():
    need(sys.platform=="win32" and os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and os.getenv("RUNNER_OS")=="Windows" and os.getenv("RUNNER_ARCH")=="X64" and os.getenv("GITHUB_REPOSITORY")=="Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch" and os.getenv("GITHUB_EVENT_NAME")=="push" and os.getenv("GITHUB_REF")=="refs/heads/"+BRANCH and R["run_attempt"]=="1" and os.getenv("LAP_PUBLIC_PILOT")=="true" and os.getenv("LAP_D152_APPROVAL")==OP,"APPROVAL_RUNNER")
    validate_fixture();selftest();R["geo_selftests"]=geo_tests();R["integrated_selftests"]=integrated_tests();prior=bind_prior();bind_d150();bind_d151()
    need(not final_gate(R["prior_packages"]),"PRIOR_CLEARANCE_GATE")
    R["selftests"].append("prior_binding_and_totals")
    need(all(x["license"] in PERMISSIVE for x in N),"LICENCE_OUTSIDE_APPROVED_SET")
    # Exact A1 advisory receipt bound by checked-in evidence; no live advisory POST.
    with open(os.path.join(os.path.dirname(__file__),"a1_advisory.json"),"rb") as f:a=strict(f.read(2*M))
    need(a["graph_digest"]==F["graph_digest"] and a["advisory_status"]=="NO_MATCHES_RETURNED_NOT_CLEARANCE" and a["advisories"]==[],"ADVISORY_HOLD")
    R["advisory_status"]="PRIOR_NO_MATCHES_NOT_CLEARANCE"
    evidence_bytes=0
    for i,n in enumerate(N[11:],11):
        R["current_package"]=n["name"]+"@"+n["version"]
        ccap=min(C,CT-R["compressed_bytes"]-R["prior_compressed_bytes"]);ecap=min(E,ET-R["expanded_bytes"]-R["prior_expanded_bytes"]);ncap=min(5000,15000-R["entry_count"]-R["prior_entry_count"])
        need(ccap>0 and ecap>0 and ncap>0,"COMBINED_CAP")
        phase("fetch",True)
        data,row=fetch("package",i,ccap)
        result=inspect_static(data,n,ecap,ncap)
        evidence_bytes+=len(canon(result));need(evidence_bytes<=2*M,"AGGREGATE_EVIDENCE_CAP")
        phase("package_receipt",True)
        R["packages"].append(emit_package(result))
        need(not final_gate(R["prior_packages"]+R["packages"]),"UNEXPECTED_CLEARANCE")
    need(len(R["packages"])==17 and len(R["requests"])==17,"COLLECTION_COUNT")
    R["package_status"]="COLLECTED_REVIEW_REQUIRED";R["status"]="COLLECTED_REVIEW_REQUIRED"
if __name__=="__main__" and sys.argv[1:]==["--selftest"]:
    validate_fixture();selftest();R["geo_selftests"]=geo_tests();R["integrated_selftests"]=integrated_tests();bind_prior();bind_d150();bind_d151();print(json.dumps({"strict":R["selftests"],"geo":R["geo_selftests"],"integrated":R["integrated_selftests"],"prior":len(R["prior_packages"])}));sys.exit(0)
if __name__=="__main__" and len(sys.argv)==5 and sys.argv[1]=="--fetch":
    try:
        need(os.getenv("LAP_D152_APPROVAL")==OP,"APPROVAL_CHILD")
        out=fetch_child(sys.argv[2],int(sys.argv[3]),int(sys.argv[4]))
    except Exception as e:out={"ok":False,"row":{"bytes":0},"error":"CHILD_"+type(e).__name__}
    print(json.dumps(out,separators=(",",":")),flush=True);sys.exit(0 if out["ok"] else 1)
if __name__=="__main__":
    try:main()
    except Hold as e:R["error"]=str(e)
    except Exception as e:R["error"]="UNEXPECTED_"+type(e).__name__
    finally:
        R["elapsed_seconds"]=round(time.monotonic()-START,6);R["cleanup"]=True;R["final_clearance"]=False
        R["conservative_cumulative"]={"compressed":R.get("prior_compressed_bytes",8448646)+R["compressed_bytes"]+R.get("unobserved_bytes_upper_bound",0),"expanded":R.get("prior_expanded_bytes",41838592)+R["expanded_bytes"]+R.get("unobserved_expansion_upper_bound",0),"entries":R.get("prior_entry_count",1626)+R["entry_count"]+R.get("pending_entry_charge",0)}
        print("LAP_D152_A2A_RECEIPT "+json.dumps(R,separators=(",",":")),flush=True)
    sys.exit(0 if R["status"]=="COLLECTED_REVIEW_REQUIRED" else 1)
