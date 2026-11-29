"""One-use P0.10 A2 static inspection; no image process or arbitrary extraction."""
import gzip, hashlib, html.parser, json, os, pathlib, platform, re, resource
import shutil, ssl, subprocess, sys, tarfile, tempfile, time, urllib.request
import io, runpy
from urllib.parse import urlsplit, urljoin
from urllib.error import HTTPError

IMAGE = "sha256:09474155aa81dbda1b6bfa7bd32917040dcdf5c7a9a9a6322915fe4703ae19c2"
REG = "https://ghcr.io/v2/valhalla/valhalla/"
CITY = "https://download.bbbike.org/osm/bbbike/Johannesburg/"
MIB = 1024**2
GIB = 1024**3
DEADLINE = time.monotonic() + 720
META_MAX = 4*MIB
ROAD_MAX = 256*1024
MAX_ENTRIES = 250000
MAX_ELFS = 4096
MAX_SELECTED = 128*MIB
MAX_LOG = 2*MIB
stats = dict(metadata=0, road_metadata=0, compressed=0, expanded=0, entries=0, elfs=0, log=0)
# The sibling is reviewed repository source, not image content. -I excludes
# implicit script imports, so resolve this fixed source file explicitly.
_text_policy=runpy.run_path(str(pathlib.Path(__file__).resolve().with_name("routing_p010_oci_text.py")))
Hold=_text_policy["Hold"]; TextHold=_text_policy["TextHold"]
safe_text=_text_policy["safe_text"]; path_name=_text_policy["path_name"]
link_parts=_text_policy["link_parts"]; self_test_text=_text_policy["self_test_text"]
def require(ok, code):
    if not ok: raise Hold(code)
def tick():
    require(time.monotonic() < DEADLINE, "DEADLINE")
def emit(kind, **data):
    line = json.dumps(dict(kind=kind, run=os.environ.get("GITHUB_RUN_ID"),
                           activation=os.environ.get("GITHUB_SHA"), **data), ensure_ascii=True, sort_keys=True)
    stats["log"] += len(line)
    require(stats["log"] <= MAX_LOG, "LOG_CAP")
    print("LAP_OCI_EVENT " + line, flush=True)
def sha(data): return "sha256:" + hashlib.sha256(data).hexdigest()
def digest_ok(d): return isinstance(d,str) and re.fullmatch(r"sha256:[0-9a-f]{64}",d) is not None
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect(),
                                 urllib.request.HTTPSHandler(context=ssl.create_default_context()))
def request(url, hosts, headers=None, method="GET", redirect=False):
    tick()
    def checked(u):
        p=urlsplit(u)
        require(p.scheme=="https" and p.hostname in hosts and p.port in (None,443)
                and not p.username and not p.password and not p.fragment, "URL_SCOPE")
    checked(url)
    try:
        return opener.open(urllib.request.Request(url,headers=headers or {},method=method),timeout=25)
    except HTTPError as e:
        if redirect and e.code in (301,302,303,307,308):
            target=e.headers.get("Location","")
            e.close()
            checked(target)
            require(urlsplit(target).hostname=="pkg-containers.githubusercontent.com", "REDIRECT_SCOPE")
            # No bearer credential forwarded to storage host. One hop, no retries.
            return opener.open(urllib.request.Request(target,method=method),timeout=25)
        code=e.code
        e.close()
        raise Hold("HTTP_"+str(code)) from None
def read_meta(url,hosts,bucket,cap,headers=None,redirect=False):
    with request(url,hosts,headers,redirect=redirect) as r:
        require(r.status==200,"METADATA_STATUS")
        rem=cap-stats[bucket]
        require(rem>0,"METADATA_CAP")
        data=r.read(rem+1)
        require(len(data)<=rem,"METADATA_CAP")
        stats[bucket]+=len(data)
        return data
def descriptor(d,types):
    require(isinstance(d,dict) and digest_ok(d.get("digest")) and type(d.get("size")) is int
            and d["size"]>0 and d.get("mediaType") in types and not d.get("urls")
            and not d.get("data"),"DESCRIPTOR")
    return d
def acquire_layer(d,headers,path):
    expected=d["size"]
    h=hashlib.sha256(); count=0
    with request(REG+"blobs/"+d["digest"],{"ghcr.io","pkg-containers.githubusercontent.com"},headers,redirect=True) as r, path.open("xb") as f:
        require(r.status==200,"BLOB_STATUS")
        length=r.headers.get("Content-Length")
        if length is not None: require(length.isdecimal() and int(length)==expected,"BLOB_LENGTH")
        while count<expected:
            tick()
            b=r.read(min(MIB,expected-count))
            require(b,"SHORT_BLOB")
            f.write(b); h.update(b); count+=len(b); stats["compressed"]+=len(b)
            require(stats["compressed"]<=GIB,"COMPRESSED_CAP")
        require(not r.read(1),"LONG_BLOB")
    require("sha256:"+h.hexdigest()==d["digest"],"BLOB_HASH")
class Expanded:
    def __init__(self,f): self.f=f; self.h=hashlib.sha256(); self.n=0
    def read(self,n=-1):
        tick()
        require(0<=n<=8*MIB,"TAR_READ_CAP")
        b=self.f.read(n); self.n+=len(b); stats["expanded"]+=len(b)
        require(stats["expanded"]<=3*GIB,"EXPANDED_CAP")
        self.h.update(b); return b
def resolve(fs,p):
    # Resolve only in logical metadata map, never against runner filesystem.
    pending=p.split("/"); out=[]; hops=0
    while pending:
        item=pending.pop(0)
        if item in ("","."): continue
        if item=="..":
            require(out,"LINK_ESCAPE")
            out.pop(); continue
        out.append(item)
        e=fs.get("/".join(out))
        if e and e["type"]=="sym":
            hops+=1; require(hops<=40,"LINK_CYCLE")
            out.pop()
            if e["target"].startswith("/"): out=[]
            pending=link_parts(e["target"])+pending
        elif e and pending and e["type"]!="dir":
            return None
    return "/".join(out)
def erase(fs,p,children_only=False):
    for k in list(fs):
        if (not children_only and k==p) or (k.startswith(p+"/") if p else bool(k)):
            del fs[k]
def parents(p):
    parts=p.split("/")
    return ["/".join(parts[:i]) for i in range(1,len(parts))]
def overlay(fs,layer,whiteouts):
    for p,opaque in whiteouts: erase(fs,p,opaque)
    # Archive entries are represented, not extracted; explicit dirs first.
    for p,e in sorted(layer.items(),key=lambda x:(x[0].count("/"),x[0])):
        for a in parents(p):
            require(a not in fs or fs[a]["type"]=="dir","NON_DIRECTORY_PARENT")
            fs.setdefault(a,{"type":"dir"})
        if p in fs and fs[p]["type"]=="dir" and e["type"]!="dir": erase(fs,p)
        fs[p]=e
    # Hardlinks bind to the referenced file object at layer application, not later replacements.
    for p,e in layer.items():
        if e["type"]=="hard":
            seen={p}; t=e["target"]
            while t in fs and fs[t]["type"]=="hard":
                require(t not in seen and len(seen)<40,"HARDLINK_CYCLE")
                seen.add(t); t=fs[t]["target"]
            require(t in fs and fs[t]["type"]=="file","HARDLINK_TARGET")
            fs[p]=fs[t]
    require(len(fs)<=MAX_ENTRIES,"OVERLAY_CAP")
def child_limits():
    resource.setrlimit(resource.RLIMIT_FSIZE,(MIB,MIB))
    resource.setrlimit(resource.RLIMIT_CPU,(8,8))
    resource.setrlimit(resource.RLIMIT_AS,(512*MIB,512*MIB))
def elf_info(f,first,size,root):
    require(size<=MAX_SELECTED,"ELF_SIZE")
    stats["elfs"]+=1; require(stats["elfs"]<=MAX_ELFS,"ELF_COUNT")
    p=root/"selected.elf"; out=root/"readelf.txt"; h=hashlib.sha256()
    try:
        with p.open("xb") as dest:
            dest.write(first); h.update(first); remaining=size-len(first)
            while remaining:
                tick(); b=f.read(min(MIB,remaining)); require(b,"SHORT_MEMBER")
                dest.write(b); h.update(b); remaining-=len(b)
        with out.open("xb") as log:
            result=subprocess.run(["/usr/bin/readelf","-W","-h","-l","-d","-n",str(p)],
                 stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.DEVNULL,
                 cwd=root,env={"LC_ALL":"C","PATH":"/usr/bin"},timeout=12,
                 preexec_fn=child_limits,check=False)
        require(result.returncode==0 and out.stat().st_size<=MIB,"READELF_FAILED")
        txt=out.read_text(encoding="ascii",errors="replace")
        needed=[safe_text(x,field="elf_needed") for x in re.findall(r"\(NEEDED\).*?\[([^\]]+)\]",txt)]
        soname=re.findall(r"\(SONAME\).*?\[([^\]]+)\]",txt)
        runpath=re.findall(r"\((?:RUNPATH|RPATH)\).*?\[([^\]]*)\]",txt)
        interp=re.findall(r"Requesting program interpreter: ([^\]]+)",txt)
        build=re.findall(r"Build ID: ([0-9a-f]+)",txt)
        machine=re.search(r"Machine:\s*([^\n]+)",txt)
        require(machine is not None,"ELF_MACHINE")
        return dict(hash="sha256:"+h.hexdigest(),machine=safe_text(machine.group(1).strip(),field="elf_machine"),
                    needed=needed,soname=[safe_text(x,field="elf_soname") for x in soname],
                    paths=[safe_text(x,1024,field="elf_runpath") for x in runpath],
                    interp=[safe_text(x,field="elf_interpreter") for x in interp],build_ids=build)
    finally:
        p.unlink(missing_ok=True); out.unlink(missing_ok=True)
def parse_layer(blob,media,expected_diff,root,fs):
    layer={}; whiteouts=[]; seen=set()
    with blob.open("rb") as raw:
        stream=gzip.GzipFile(fileobj=raw) if media.endswith(("+gzip",".gzip")) else raw
        reader=Expanded(stream)
        with tarfile.open(fileobj=reader,mode="r|",bufsize=64*1024) as tar:
            for m in tar:
                tick(); stats["entries"]+=1; require(stats["entries"]<=MAX_ENTRIES,"ENTRY_CAP")
                p=path_name(m.name)
                if not p:
                    require(m.isdir(),"ROOT_ENTRY"); continue
                require(p not in seen,"DUPLICATE_MEMBER"); seen.add(p)
                require(not m.issparse() and m.size>=0 and m.size<=3*GIB,"SPARSE_OR_SIZE")
                name=p.rsplit("/",1)[-1]; parent=p.rpartition("/")[0]
                if name.startswith(".wh."):
                    require(m.isfile() and m.size==0,"WHITEOUT_TYPE")
                    if name==".wh..wh..opq": whiteouts.append((parent,True))
                    else:
                        target=name[4:]; require(target not in ("",".",".."),"WHITEOUT_NAME")
                        whiteouts.append(("/".join(x for x in (parent,target) if x),False))
                    continue
                if m.isdir(): e={"type":"dir"}
                elif m.issym():
                    link_parts(m.linkname); e={"type":"sym","target":m.linkname}
                elif m.islnk(): e={"type":"hard","target":path_name(m.linkname,field="hardlink_target")}
                elif m.isfile():
                    f=tar.extractfile(m); require(f is not None,"FILE_READ")
                    first=f.read(min(4,m.size)); require(len(first)==min(4,m.size),"FILE_PREFIX")
                    e={"type":"file","size":m.size}
                    if first==b"\x7fELF": e["elf"]=elf_info(f,first,m.size,root)
                    elif p=="var/lib/dpkg/status" or p.startswith("usr/share/doc/") and name=="copyright" or p in ("etc/os-release","usr/lib/os-release") or p.startswith("usr/local/") and name.lower() in ("copying","license","notice","version","version.txt"):
                        require(m.size<=8*MIB,"NOTICE_SIZE")
                        data=first+f.read(); require(len(data)==m.size,"FILE_SHORT")
                        e["hash"]=sha(data)
                        if p=="var/lib/dpkg/status" or p in ("etc/os-release","usr/lib/os-release"): e["data"]=data
                else: raise Hold("UNSUPPORTED_TAR_ENTRY")
                layer[p]=e
        while reader.read(MIB): pass
        require("sha256:"+reader.h.hexdigest()==expected_diff,"DIFF_ID")
        if stream is not raw: stream.close()
    overlay(fs,layer,whiteouts)
    return dict(entries=len(layer),whiteouts=len(whiteouts),expanded=reader.n)
def package_inventory(fs):
    status=fs.get(resolve(fs,"var/lib/dpkg/status") or "",{})
    require("data" in status,"DPKG_STATUS_MISSING")
    pkgs=[]
    for para in status["data"].decode("utf-8").split("\n\n"):
        fields={}
        for line in para.splitlines():
            if line and not line.startswith((" ","\t")) and ": " in line:
                k,v=line.split(": ",1); fields[k]=v
        if fields.get("Status")!="install ok installed": continue
        name=safe_text(fields.get("Package",""),field="dpkg_package"); version=safe_text(fields.get("Version",""),field="dpkg_version")
        arch=safe_text(fields.get("Architecture",""),field="dpkg_architecture")
        require(re.fullmatch(r"[a-z0-9][a-z0-9+.-]*",name) and version and arch,"PACKAGE_FIELDS")
        notice=resolve(fs,"usr/share/doc/"+name+"/copyright")
        pkgs.append(dict(name=name,version=version,arch=arch,notice=notice if notice in fs else None,
                         notice_hash=fs.get(notice or "",{}).get("hash")))
    require(0<len(pkgs)<=2500,"PACKAGE_COUNT")
    for i in range(0,len(pkgs),25): emit("packages",items=pkgs[i:i+25])
    return len(pkgs),sum(bool(p["notice_hash"]) for p in pkgs)
def native_inventory(fs):
    native={p:e["elf"] for p,e in fs.items() if "elf" in e}
    roots=sorted(p for p in native if p.startswith("usr/local/") and ("valhalla" in p.lower() or "prime_server" in p.lower()))
    require(roots,"VALHALLA_ELF_MISSING")
    dirs=["lib/x86_64-linux-gnu","usr/lib/x86_64-linux-gnu","usr/local/lib","lib64","lib","usr/lib"]
    queue=list(roots); visited=set(); unresolved=0
    while queue:
        p=queue.pop(0)
        if p in visited: continue
        visited.add(p); e=native[p]; refs=[]
        # Inventory candidates, not a claim that the dynamic loader will choose them.
        search=list(dirs)
        for group in e["paths"]:
            for item in group.split(":"):
                if item.startswith("$ORIGIN"): item=p.rpartition("/")[0]+item[len("$ORIGIN"):]
                elif item.startswith("${ORIGIN}"): item=p.rpartition("/")[0]+item[len("${ORIGIN}"):]
                elif item.startswith("/"): item=item.lstrip("/")
                else: continue
                if "$" not in item: search.insert(0,item)
        for needed in e["needed"]+e["interp"]:
            candidates=set()
            for guess in ([needed.lstrip("/")] if "/" in needed else [d+"/"+needed for d in search]):
                target=resolve(fs,guess)
                if target in native: candidates.add(target)
            if not candidates: unresolved+=1
            queue.extend(sorted(candidates-visited))
            refs.append(dict(name=needed,candidates=sorted(candidates)))
        emit("native",path=p,elf=e,logical_candidates=refs)
    return dict(elf_files=len(native),roots=len(roots),closure=len(visited),unresolved=unresolved,
                graph_builder_present=any(p.endswith("/valhalla_build_tiles") for p in roots),
                service_present=any(p.endswith("/valhalla_service") for p in roots))
class Links(html.parser.HTMLParser):
    def __init__(self): super().__init__(); self.href=[]
    def handle_starttag(self,tag,attrs):
        if tag=="a": self.href.extend(v for k,v in attrs if k=="href" and v)
def road():
    data=read_meta(CITY,{"download.bbbike.org"},"road_metadata",ROAD_MAX)
    checksum=read_meta(CITY+"CHECKSUM.txt",{"download.bbbike.org"},"road_metadata",ROAD_MAX)
    polygon=read_meta(CITY+"Johannesburg.poly",{"download.bbbike.org"},"road_metadata",ROAD_MAX)
    links=Links(); links.feed(data.decode("utf-8",errors="replace"))
    exact={urljoin(CITY,x) for x in links.href if urlsplit(x).path.rsplit("/",1)[-1]=="Johannesburg.osm.pbf"}
    md5=re.findall(r"(?im)^([0-9a-f]{32})\s+\*?(?:\./)?Johannesburg\.osm\.pbf\s*$",checksum.decode("ascii"))
    record=dict(listing_hash=sha(data),checksum_hash=sha(checksum),polygon_hash=sha(polygon),
                publisher_md5=md5[0] if len(md5)==1 else None, snapshot="UNKNOWN", pbf_get=False)
    if len(exact)==1:
        url=exact.pop()
        require(url==CITY+"Johannesburg.osm.pbf","PBF_URL_SCOPE")
        with request(url,{"download.bbbike.org"},method="HEAD") as r:
            require(r.status==200,"PBF_HEAD_STATUS")
            length=r.headers.get("Content-Length","")
            record.update(url=url,length=int(length) if length.isdecimal() else None,
                          last_modified=safe_text(r.headers.get("Last-Modified",""),field="http_last_modified"),
                          etag=safe_text(r.headers.get("ETag",""),field="http_etag"))
    emit("road_metadata",**record)
    return bool(record.get("url") and record.get("length") and record["publisher_md5"])
def self_test_archive():
    # Entirely synthetic PAX tar streams, no publisher inputs and no ELF execution.
    saved=dict(stats); count=0
    def check(ok,code):
        nonlocal count
        require(ok,code); count+=1
    def blocked(fn,code,field=None,reason=None):
        try: fn()
        except Hold as e:
            check(str(e)==code and (field is None or isinstance(e,TextHold)
                  and e.diagnostic["field"]==field and e.diagnostic["reason"]==reason),"ARCHIVE_REGRESSION_CODE")
        else: raise Hold("ARCHIVE_REGRESSION_NOT_BLOCKED")
    def fixture(entries):
        buf=io.BytesIO()
        with tarfile.open(fileobj=buf,mode="w",format=tarfile.PAX_FORMAT) as t:
            for name,kind,value in entries:
                m=tarfile.TarInfo(name); m.type=kind
                if kind==tarfile.REGTYPE:
                    m.size=len(value); t.addfile(m,io.BytesIO(value))
                else:
                    if kind in (tarfile.SYMTYPE,tarfile.LNKTYPE): m.linkname=value
                    t.addfile(m)
        return buf.getvalue()
    try:
        with tempfile.TemporaryDirectory(prefix="lap-oci-synthetic-") as tmp:
            root=pathlib.Path(tmp); blob=root/"fixture.tar.gz"
            def apply(entries,fs,diff=None):
                data=fixture(entries)
                blob.write_bytes(gzip.compress(data,mtime=0))
                try: return parse_layer(blob,"application/vnd.oci.image.layer.v1.tar+gzip",diff or sha(data),root,fs)
                finally: blob.unlink(missing_ok=True)
            R=tarfile.REGTYPE; S=tarfile.SYMTYPE; H=tarfile.LNKTYPE
            fs={}
            apply([("a/café",R,b"first"),("a/cafe\u0301",R,b"distinct"),
                   ("a/日本語",S,"café"),("a/hard",H,"a/café")],fs)
            check("a/café" in fs and "a/cafe\u0301" in fs,"ARCHIVE_UNICODE_DISTINCT")
            check(resolve(fs,"a/日本語")=="a/café" and fs["a/hard"] is fs["a/café"],"ARCHIVE_UNICODE_LINKS")
            old=fs["a/hard"]
            apply([("a/.wh.café",R,b""),("a/café",R,b"replacement")],fs)
            check(fs["a/hard"] is old and fs["a/café"] is not old,"ARCHIVE_HARDLINK_BINDING")
            apply([("a/.wh..wh..opq",R,b""),("a/新",R,b"new")],fs)
            check(set(fs)=={"a","a/新"},"ARCHIVE_OPAQUE")
            blocked(lambda: apply([("a/x",R,b""),("a/./x",R,b"")],{}),"DUPLICATE_MEMBER")
            blocked(lambda: apply([("../x",R,b"")],{}),"MEMBER_TRAVERSAL")
            blocked(lambda: apply([("/x",R,b"")],{}),"MEMBER_PATH")
            blocked(lambda: apply([("a\\x",R,b"")],{}),"MEMBER_PATH")
            blocked(lambda: apply([("a/悪\u202e",R,b"")],{}),"TEXT_INVALID","archive_member","UNSAFE_CODEPOINT")
            blocked(lambda: apply([("a/link",S,"bad\u202e")],{}),"TEXT_INVALID","symlink_target","UNSAFE_CODEPOINT")
            blocked(lambda: apply([("a/link",H,"bad\u202e")],{}),"TEXT_INVALID","hardlink_target","UNSAFE_CODEPOINT")
            blocked(lambda: apply([("a/link",H,"../escape")],{}),"MEMBER_TRAVERSAL")
            blocked(lambda: apply([("a/device",tarfile.CHRTYPE,"")],{}),"UNSUPPORTED_TAR_ENTRY")
            blocked(lambda: apply([("a/.wh.x",R,b"nonempty")],{}),"WHITEOUT_TYPE")
            blocked(lambda: apply([("a/file",R,b""),("a/file/child",R,b"")],{}),"NON_DIRECTORY_PARENT")
            blocked(lambda: apply([("a/link",H,"missing")],{}),"HARDLINK_TARGET")
            blocked(lambda: apply([("a/link",H,"a/link")],{}),"HARDLINK_CYCLE")
            fs={}; apply([("a/link",S,"../../outside")],fs)
            blocked(lambda: resolve(fs,"a/link"),"LINK_ESCAPE")
            fs={}; apply([("a/link",S,"link")],fs)
            blocked(lambda: resolve(fs,"a/link"),"LINK_CYCLE")
            fs={}
            blocked(lambda: apply([("a/file",R,b"test")],fs,diff="sha256:"+"0"*64),"DIFF_ID")
            check(not fs,"ARCHIVE_BAD_DIFF_NO_OVERLAY")
            check(not list(root.iterdir()),"ARCHIVE_NO_EXTRACTION")
    finally:
        stats.clear(); stats.update(saved)
    return count

def self_test():
    fs={"a":{"type":"dir"},"a/old":{"type":"file","hash":"old"},"a/keep":{"type":"file","hash":"keep"}}
    overlay(fs,{"a/new":{"type":"file","hash":"new"}},[("a/old",False)])
    require("a/old" not in fs and "a/keep" in fs and "a/new" in fs,"SELF_WHITEOUT")
    overlay(fs,{"a/new":{"type":"file","hash":"next"},"a/link":{"type":"sym","target":"new"},
                "a/hard":{"type":"hard","target":"a/new"}},[("a",True)])
    require("a/keep" not in fs and resolve(fs,"a/link")=="a/new" and fs["a/hard"]["hash"]=="next","SELF_OVERLAY")
    overlay(fs,{"a/new":{"type":"file","hash":"later"}},[])
    require(fs["a/hard"]["hash"]=="next","SELF_HARDLINK")
    try: path_name("../bad")
    except Hold: pass
    else: raise Hold("SELF_TRAVERSAL")
    text_checks=self_test_text(); archive_checks=self_test_archive()
    emit("self_test",checks=4+text_checks+archive_checks,original_checks=4,text_checks=text_checks,archive_checks=archive_checks)
def main():
    require(os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted" and os.environ.get("RUNNER_OS")=="Linux"
            and os.environ.get("RUNNER_ARCH")=="X64" and os.environ.get("GITHUB_RUN_ATTEMPT")=="1"
            and os.geteuid()!=0 and platform.machine()=="x86_64","RUNNER_GATE")
    require(sys.version_info>=(3,12) and pathlib.Path("/usr/bin/readelf").is_file(),"TOOLS")
    resource.setrlimit(resource.RLIMIT_AS,(1024*MIB,1024*MIB))
    os.umask(0o077)
    self_test()
    parent=pathlib.Path(os.environ["RUNNER_TEMP"])
    require(parent.is_dir() and not parent.is_symlink() and shutil.disk_usage(parent).free>=8*GIB,"WORKSPACE_HEADROOM")
    root=pathlib.Path(tempfile.mkdtemp(prefix="lap-oci-",dir=parent))
    result="BLOCKED"; error=None; summary={}; diagnostic=None
    stage="workspace"; active_layer=None; layer_start_entries=None
    try:
        require(root.stat().st_uid==os.geteuid() and root.stat().st_mode&0o777==0o700,"WORKSPACE_MODE")
        emit("environment",python=platform.python_version(),image=os.environ.get("ImageVersion","unknown"),
             platform=platform.machine(),free=shutil.disk_usage(root).free,private_mode="0700")
        stage="registry_metadata"
        token_data=read_meta("https://ghcr.io/token?service=ghcr.io&scope=repository%3Avalhalla%2Fvalhalla%3Apull",
                             {"ghcr.io"},"metadata",META_MAX)
        token=json.loads(token_data).get("token")
        require(isinstance(token,str) and 0<len(token)<16000 and re.fullmatch(r"[A-Za-z0-9._~+/=-]+",token),"TOKEN_FORMAT")
        headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.oci.image.manifest.v1+json, application/vnd.docker.distribution.manifest.v2+json"}
        manifest=read_meta(REG+"manifests/"+IMAGE,{"ghcr.io"},"metadata",META_MAX,headers)
        require(sha(manifest)==IMAGE,"MANIFEST_HASH")
        m=json.loads(manifest)
        require(m.get("schemaVersion")==2 and m.get("mediaType") in ("application/vnd.oci.image.manifest.v1+json","application/vnd.docker.distribution.manifest.v2+json"),"MANIFEST_TYPE")
        cfg=descriptor(m["config"],{"application/vnd.oci.image.config.v1+json","application/vnd.docker.container.image.v1+json"})
        layers=m["layers"]; require(isinstance(layers,list) and 0<len(layers)<=32,"LAYER_COUNT")
        types={"application/vnd.oci.image.layer.v1.tar","application/vnd.oci.image.layer.v1.tar+gzip","application/vnd.docker.image.rootfs.diff.tar.gzip"}
        for d in layers: descriptor(d,types)
        total=sum(d["size"] for d in layers)
        require(total<=GIB and cfg["size"]<=META_MAX-stats["metadata"],"DECLARED_SIZE_CAP")
        cfgbytes=read_meta(REG+"blobs/"+cfg["digest"],{"ghcr.io","pkg-containers.githubusercontent.com"},"metadata",META_MAX,headers,True)
        require(len(cfgbytes)==cfg["size"] and sha(cfgbytes)==cfg["digest"],"CONFIG_HASH")
        c=json.loads(cfgbytes)
        require(c.get("os")=="linux" and c.get("architecture")=="amd64","CONFIG_PLATFORM")
        ids=c.get("rootfs",{}).get("diff_ids",[])
        require(c.get("rootfs",{}).get("type")=="layers" and len(ids)==len(layers) and all(digest_ok(x) for x in ids),"DIFF_IDS")
        emit("manifest",digest=IMAGE,config=cfg["digest"],compressed_declared=total,layers=[dict(digest=d["digest"],size=d["size"],media=d["mediaType"],diff_id=ids[i]) for i,d in enumerate(layers)])
        # The earlier road metadata is preserved, not re-fetched or re-credited.
        # No current snapshot claim; future revalidation requires applicable authority.
        summary["road_identity"]="PRIOR_RECEIPT_NOT_REFRESHED"
        emit("road_metadata_carried_forward",prior_run="46221289770",
             receipt_blob="7a5db87acd410609cac0bf99688a1defd4fda577",snapshot="UNKNOWN",pbf_get=False)
        fs={}
        for i,d in enumerate(layers):
            stage="layer_acquisition"; active_layer=i; layer_start_entries=stats["entries"]
            blob=root/"layer.blob"
            try:
                acquire_layer(d,headers,blob)
                stage="layer_parse"
                info=parse_layer(blob,d["mediaType"],ids[i],root,fs)
                stage="layer_receipt"
                emit("layer",index=i,digest=d["digest"],diff_id=ids[i],**info)
            except Exception:
                # Preserve numeric failure context for every layer hold, including non-text failures.
                summary["failure_context"]=dict(layer_index=i,phase=stage,
                    member_ordinal=stats["entries"]-layer_start_entries)
                raise
            finally: blob.unlink(missing_ok=True)
        active_layer=None; layer_start_entries=None; stage="package_inventory"
        count,notices=package_inventory(fs)
        stage="native_inventory"
        summary.update(packages=count,package_notice_hashes=notices,overlay_entries=len(fs),**native_inventory(fs))
        result="STATIC_INVENTORY_COMPLETE_RUNTIME_HELD"
    except TextHold as e:
        error=str(e); diagnostic=dict(e.diagnostic,stage=stage,layer_index=active_layer,
                                      entry_ordinal=stats["entries"],
                                      layer_entry_ordinal=None if layer_start_entries is None else stats["entries"]-layer_start_entries)
    except Hold as e: error=str(e)
    except Exception as e: error=type(e).__name__
    finally:
        shutil.rmtree(root)
        cleaned=not root.exists()
        print("LAP_OCI_RECEIPT "+json.dumps(dict(result=result,error=error,diagnostic=diagnostic,summary=summary,stats=stats,
            manifest=IMAGE,run=os.environ.get("GITHUB_RUN_ID"),activation=os.environ.get("GITHUB_SHA"),
            cleanup=cleaned,container_executed=False,installed=False,pbf_get=False,graph=False,
            advisory_clearance=False,licence_clearance=False,signature_verified=False),sort_keys=True),flush=True)
    return 0 if result.startswith("STATIC_INVENTORY_COMPLETE") and cleaned else 2
if __name__=="__main__":
    try:
        if sys.argv[1:]==["--self-test-only"]:
            self_test(); sys.exit(0)
        require(len(sys.argv)==1,"UNEXPECTED_ARGUMENT")
        sys.exit(main())
    except Exception as e:
        print("LAP_OCI_PREFLIGHT_HOLD "+(str(e) if isinstance(e,Hold) else type(e).__name__),flush=True)
        sys.exit(2)
