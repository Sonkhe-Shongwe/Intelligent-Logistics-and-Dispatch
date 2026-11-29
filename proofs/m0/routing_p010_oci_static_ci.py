"""P0.10 guarded static inspector candidate; no image process or arbitrary extraction."""
import gzip, hashlib, json, os, pathlib, platform, re, resource
import io, shutil, ssl, subprocess, sys, tarfile, tempfile, time, urllib.request
from urllib.parse import urlsplit
from urllib.error import HTTPError
from collections import deque

IMAGE = "sha256:09474155aa81dbda1b6bfa7bd32917040dcdf5c7a9a9a6322915fe4703ae19c2"
REG = "https://ghcr.io/v2/valhalla/valhalla/"
MIB = 1024**2
GIB = 1024**3
DEADLINE = time.monotonic() + 720
META_MAX = 4*MIB
ROAD_MAX = 256*1024
MAX_ENTRIES = 250000
MAX_ELFS = 4096
MAX_SELECTED = 128*MIB
MAX_LOG = 2*MIB
NETWORK_ALLOWED = False
MAX_OVERLAY_SCANS = 10000000
stats = dict(metadata=0, road_metadata=0, compressed=0, expanded=0, entries=0, elfs=0, log=0, overlay_scans=0)
class Hold(Exception): pass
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
def safe_text(s, limit=300, *, field, unicode_path=False):
    # field is a fixed source label, never an archive-derived string.
    require(isinstance(s,str), "TEXT_"+field+"_TYPE")
    # Bound characters before encoding; UTF-8 bytes are independently bounded.
    require(len(s)<=limit, "TEXT_"+field+"_LENGTH")
    if unicode_path:
        try:
            encoded=s.encode("utf-8",errors="strict")
        except UnicodeEncodeError:
            raise Hold("TEXT_"+field+"_ENCODING") from None
        require(len(encoded)<=limit,"TEXT_"+field+"_BYTE_LENGTH")
        # Reject controls, format/bidi controls, surrogates, unassigned and
        # non-printing separator characters. Preserve exact Unicode spelling.
        require(all(c.isprintable() for c in s),"TEXT_"+field+"_NONPRINTABLE")
    else:
        require(all(32<=ord(c)<127 for c in s),"TEXT_"+field+"_NON_ASCII_OR_CONTROL")
    return s
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect(),
                                 urllib.request.HTTPSHandler(context=ssl.create_default_context()))
def request(url, hosts, headers=None, method="GET", redirect=False):
    require(NETWORK_ALLOWED,"NETWORK_NOT_AUTHORISED_IN_MODE")
    tick()
    def checked(u):
        require(method=="GET","HTTP_METHOD")
        p=urlsplit(u)
        require(p.scheme=="https" and p.hostname in hosts and p.hostname in {"ghcr.io","pkg-containers.githubusercontent.com"} and p.port in (None,443)
                and not p.username and not p.password and not p.fragment, "URL_SCOPE")
    checked(url)
    try:
        return opener.open(urllib.request.Request(url,headers={"Accept-Encoding":"identity",**(headers or {})},method=method),timeout=25)
    except HTTPError as e:
        if redirect and e.code in (301,302,303,307,308):
            target=e.headers.get("Location","")
            e.close()
            checked(target)
            require(urlsplit(target).hostname=="pkg-containers.githubusercontent.com", "REDIRECT_SCOPE")
            # No bearer credential forwarded to storage host. One hop, no retries.
            return opener.open(urllib.request.Request(target,headers={"Accept-Encoding":"identity"},method=method),timeout=25)
        code=e.code
        e.close()
        raise Hold("HTTP_"+str(code)) from None
def read_meta(url,hosts,bucket,cap,headers=None,redirect=False):
    with request(url,hosts,headers,redirect=redirect) as r:
        require(r.status==200 and r.headers.get("Content-Encoding","identity").lower()=="identity","METADATA_STATUS")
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
        require(r.status==200 and r.headers.get("Content-Encoding","identity").lower()=="identity","BLOB_STATUS")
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
        b=self.f.read(min(n,3*GIB-stats["expanded"]+1)); self.n+=len(b); stats["expanded"]+=len(b)
        require(stats["expanded"]<=3*GIB,"EXPANDED_CAP")
        self.h.update(b); return b
def path_name(n, field="MEMBER_NAME"):
    safe_text(n,1024,field=field,unicode_path=True)
    require(not n.startswith("/"),field+"_ABSOLUTE")
    # Linux virtual names only. A literal internal backslash is not a separator.
    # Reject Windows-root-like prefixes as unsupported even in the virtual map.
    require(not n.startswith("\\") and re.match(r"^[A-Za-z]:",n) is None,field+"_ROOT_LIKE")
    parts=n.split("/")
    require(".." not in parts,field+"_TRAVERSAL")
    clean=[x for x in parts if x not in ("",".")]
    require(len(clean)<=128 and all(len(x.encode("utf-8"))<=255 for x in clean),field+"_COMPONENT_BOUND")
    result="/".join(clean)
    require(not result.startswith("\\") and re.match(r"^[A-Za-z]:",result) is None,field+"_ROOT_LIKE")
    if field=="HARDLINK_TARGET": require(bool(result),"HARDLINK_TARGET_EMPTY")
    return result
def link_parts(target):
    safe_text(target,1024,field="SYMLINK_TARGET",unicode_path=True)
    require(target!="" and not target.startswith("\\") and re.match(r"^[A-Za-z]:",target) is None,"SYMLINK_TARGET_ROOT_LIKE_OR_EMPTY")
    parts=target.split("/")
    first=next((x for x in parts if x not in ("",".")),"")
    require(not first.startswith("\\") and re.match(r"^[A-Za-z]:",first) is None,"SYMLINK_TARGET_ROOT_LIKE_OR_EMPTY")
    require(len(parts)<=130 and all(len(x.encode("utf-8"))<=255 for x in parts),"SYMLINK_TARGET_COMPONENT_BOUND")
    return parts
def resolve(fs,p):
    # Resolve only in logical metadata map, never against runner filesystem.
    pending=p.split("/"); out=[]; hops=0; steps=0
    while pending:
        tick(); steps+=1
        require(steps<=8192 and len(pending)<=8192,"LINK_RESOLUTION_BOUND")
        item=pending.pop(0)
        if item in ("","."): continue
        if item=="..":
            require(out,"LINK_ESCAPE")
            out.pop(); continue
        out.append(item)
        e=fs.get("/".join(out))
        if e is None: return None
        if e["type"]=="sym":
            hops+=1; require(hops<=40,"LINK_CYCLE")
            out.pop()
            if e["target"].startswith("/"): out=[]
            pending=link_parts(e["target"])+pending
        elif e and pending and e["type"]!="dir":
            return None
    return "/".join(out)
def erase(fs,p,children_only=False):
    stats["overlay_scans"]+=len(fs)
    require(stats["overlay_scans"]<=MAX_OVERLAY_SCANS,"OVERLAY_WORK_CAP")
    for i,k in enumerate(list(fs)):
        if i%1024==0: tick()
        if (not children_only and k==p) or (k.startswith(p+"/") if p else bool(k)):
            del fs[k]
def parents(p):
    parts=p.split("/")
    return ["/".join(parts[:i]) for i in range(1,len(parts))]
def overlay(fs,layer,whiteouts):
    for p in layer:
        tick()
        for a in parents(p):
            require(a not in layer or layer[a]["type"]=="dir","NON_DIRECTORY_PARENT")
    # Apply whiteouts only to lower layers, irrespective of archive order.
    # Ambiguous symlink/non-directory ancestry is held, not followed.
    for p,opaque in whiteouts:
        tick()
        chain=parents(p)+([p] if opaque and p else [])
        for a in chain:
            require(a not in fs or fs[a]["type"]=="dir","WHITEOUT_NON_DIRECTORY_PARENT")
            require(a not in layer or layer[a]["type"]=="dir","WHITEOUT_NON_DIRECTORY_PARENT")
        erase(fs,p,opaque)
    # Preserve archive order for hardlink binding, not sorted-name order.
    for p,e in layer.items():
        tick()
        for a in parents(p):
            require(a not in fs or fs[a]["type"]=="dir","NON_DIRECTORY_PARENT")
            fs.setdefault(a,{"type":"dir"})
        if e["type"]=="hard":
            target=e["target"]
            # Only an already present regular file object; forward/cyclic or
            # symlink-mediated hardlinks are unsupported and fail closed.
            for a in parents(target):
                require(a in fs and fs[a]["type"]=="dir","HARDLINK_ANCESTRY")
            require(target!=p and target in fs and fs[target]["type"]=="file","HARDLINK_TARGET_ORDER_OR_TYPE")
            e=fs[target]
        if p in fs and fs[p]["type"]=="dir" and e["type"]!="dir": erase(fs,p)
        fs[p]=e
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
        try: txt=out.read_text(encoding="ascii",errors="strict")
        except UnicodeDecodeError: raise Hold("ELF_OUTPUT_ENCODING") from None
        needed=[safe_text(x,field="ELF_NEEDED") for x in re.findall(r"\(NEEDED\).*?\[([^\]]+)\]",txt)]
        soname=re.findall(r"\(SONAME\).*?\[([^\]]+)\]",txt)
        runpath=re.findall(r"\((?:RUNPATH|RPATH)\).*?\[([^\]]*)\]",txt)
        interp=re.findall(r"Requesting program interpreter: ([^\]]+)",txt)
        build=re.findall(r"Build ID: ([0-9a-f]+)",txt)
        machine=re.search(r"Machine:\s*([^\n]+)",txt)
        require(machine is not None,"ELF_MACHINE")
        require(len(needed)==len(re.findall(r"\(NEEDED\)",txt)) and len(soname)==len(re.findall(r"\(SONAME\)",txt)) and len(runpath)==len(re.findall(r"\((?:RUNPATH|RPATH)\)",txt)),"ELF_TAG_PARSE")
        return dict(hash="sha256:"+h.hexdigest(),machine=safe_text(machine.group(1).strip(),field="ELF_MACHINE"),
                    needed=needed,soname=[safe_text(x,field="ELF_SONAME") for x in soname],
                    paths=[safe_text(x,1024,field="ELF_SEARCH_PATH") for x in runpath],
                    interp=[safe_text(x,field="ELF_INTERPRETER") for x in interp],build_ids=build)
    finally:
        p.unlink(missing_ok=True); out.unlink(missing_ok=True)
def validate_pax(data,size,global_header):
    require(len(data)==((size+511)//512)*512 and not any(data[size:]),"PAX_PADDING")
    pos=0; keys=set()
    while pos<size:
        tick()
        match=re.match(rb"([0-9]{1,7}) ",data[pos:min(size,pos+9)])
        require(match is not None,"PAX_RECORD_LENGTH")
        n=int(match.group(1)); end=pos+n
        require(n>match.end()+2 and end<=size and data[end-1:end]==b"\n","PAX_RECORD_FRAME")
        key,sep,value=data[pos+match.end():end-1].partition(b"=")
        require(sep==b"=" and re.fullmatch(rb"[A-Za-z0-9_.-]{1,256}",key) is not None and key not in keys,"PAX_RECORD_KEY")
        require(len(keys)<1024,"PAX_RECORD_COUNT");keys.add(key)
        require(not key.startswith(b"GNU.sparse") and key!=b"SCHILY.realsize" and not (key==b"SCHILY.filetype" and value==b"sparse"),"PAX_SPARSE_UNSUPPORTED")
        if key==b"size":
            require(not global_header and re.fullmatch(rb"[0-9]{1,10}",value) is not None and int(value)<=3*GIB,"PAX_SIZE")
        if global_header: require(key not in (b"path",b"linkpath"),"PAX_GLOBAL_PATH")
        if key==b"hdrcharset": require(value!=b"BINARY","PAX_BINARY_ENCODING")
        pos=end
class PaxReader:
    # Validate the exact first read of the PAX payload before stdlib parsing.
    # Delegates stream position and all later reads without replaying bytes.
    def __init__(self,stream,size,global_header):
        self.stream=stream;self.size=size;self.global_header=global_header;self.first=True
    def read(self,n=-1):
        data=self.stream.read(n)
        if self.first:
            self.first=False;validate_pax(data,self.size,self.global_header)
        return data
    def __getattr__(self,name): return getattr(self.stream,name)
class StrictTarInfo(tarfile.TarInfo):
    @classmethod
    def fromtarfile(cls,tf):
        tick()
        buf=tf.fileobj.read(512)
        require(len(buf)==512,"TAR_HEADER_TRUNCATED")
        if not any(buf):
            require(getattr(tf,"_lap_depth",0)==0,"TAR_EXTENSION_WITHOUT_MEMBER")
            second=tf.fileobj.read(512)
            require(len(second)==512 and not any(second),"TAR_END_MARKER")
            while True:
                tick(); tail=tf.fileobj.read(MIB)
                if not tail: break
                require(not any(tail),"TAR_NONZERO_TRAILER")
            tf._lap_end_verified=True
            raise tarfile.EOFHeaderError("end")
        try: obj=cls.frombuf(buf,tf.encoding,tf.errors)
        except tarfile.HeaderError: raise Hold("TAR_INVALID_HEADER") from None
        obj.offset=tf.fileobj.tell()-512
        return obj._proc_member(tf)
    def _proc_member(self,tf):
        ext=self.type in (tarfile.GNUTYPE_LONGNAME,tarfile.GNUTYPE_LONGLINK,tarfile.XHDTYPE,tarfile.XGLTYPE,tarfile.SOLARIS_XHDTYPE)
        require(self.type!=tarfile.GNUTYPE_SPARSE,"TAR_SPARSE_UNSUPPORTED")
        require(0<=self.size<=3*GIB,"TAR_HEADER_SIZE")
        if not ext: return super()._proc_member(tf)
        depth=getattr(tf,"_lap_depth",0)
        require(depth<8,"TAR_EXTENSION_DEPTH")
        tf._lap_depth=depth+1
        try: return super()._proc_member(tf)
        finally: tf._lap_depth=depth
    def _proc_pax(self,tf):
        require(0<self.size<=MIB,"PAX_HEADER_BOUND")
        stream=tf.fileobj
        tf.fileobj=PaxReader(stream,self.size,self.type==tarfile.XGLTYPE)
        try: return super()._proc_pax(tf)
        finally: tf.fileobj=stream
    def _proc_gnulong(self,tf):
        require(0<self.size<=4096,"GNU_LONG_HEADER_BOUND")
        return super()._proc_gnulong(tf)
    def _proc_gnusparse_00(self,*args): raise Hold("PAX_SPARSE_UNSUPPORTED")
    def _proc_gnusparse_01(self,*args): raise Hold("PAX_SPARSE_UNSUPPORTED")
    def _proc_gnusparse_10(self,*args): raise Hold("PAX_SPARSE_UNSUPPORTED")
def parse_layer(blob,media,expected_diff,root,fs):
    layer={}; whiteouts=[]; seen=set(); root_seen=False
    with blob.open("rb") as raw:
        stream=gzip.GzipFile(fileobj=raw) if media.endswith(("+gzip",".gzip")) else raw
        reader=Expanded(stream)
        with tarfile.open(fileobj=reader,mode="r|",bufsize=64*1024,tarinfo=StrictTarInfo,encoding="utf-8",errors="surrogateescape") as tar:
            for m in tar:
                tick(); stats["entries"]+=1; require(stats["entries"]<=MAX_ENTRIES,"ENTRY_CAP")
                p=path_name(m.name)
                require(not m.issparse() and 0<=m.size<=3*GIB,"SPARSE_OR_SIZE")
                if m.isdir() or m.issym() or m.islnk(): require(m.size==0,"NONREGULAR_DATA")
                if not p:
                    require(m.isdir() and not root_seen,"ROOT_ENTRY");root_seen=True;continue
                require(p not in seen,"DUPLICATE_MEMBER"); seen.add(p)
                name=p.rsplit("/",1)[-1]; parent=p.rpartition("/")[0]
                if name.startswith(".wh."):
                    require(m.type in (tarfile.REGTYPE,tarfile.AREGTYPE) and m.size==0,"WHITEOUT_TYPE")
                    if name==".wh..wh..opq": whiteouts.append((parent,True))
                    else:
                        target=name[4:]; require(target not in ("",".",".."),"WHITEOUT_NAME")
                        whiteouts.append(("/".join(x for x in (parent,target) if x),False))
                    continue
                if m.isdir(): e={"type":"dir"}
                elif m.issym():
                    link_parts(m.linkname); e={"type":"sym","target":m.linkname}
                elif m.islnk(): e={"type":"hard","target":path_name(m.linkname,field="HARDLINK_TARGET")}
                elif m.type in (tarfile.REGTYPE,tarfile.AREGTYPE,tarfile.CONTTYPE):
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
            require(getattr(tar,"_lap_end_verified",False),"TAR_END_NOT_VERIFIED")
        while reader.read(MIB): pass
        require("sha256:"+reader.h.hexdigest()==expected_diff,"DIFF_ID")
        if stream is not raw: stream.close()
    overlay(fs,layer,whiteouts)
    return dict(entries=len(layer),whiteouts=len(whiteouts),expanded=reader.n)
def package_inventory(fs):
    status=fs.get(resolve(fs,"var/lib/dpkg/status") or "",{})
    require("data" in status,"DPKG_STATUS_MISSING")
    pkgs=[]; identities=set()
    for para in status["data"].decode("utf-8").split("\n\n"):
        fields={}
        for line in para.splitlines():
            if line and not line.startswith((" ","\t")) and ": " in line:
                k,v=line.split(": ",1)
                require(k not in fields,"DPKG_DUPLICATE_FIELD"); fields[k]=v
        if fields.get("Status")!="install ok installed": continue
        name=safe_text(fields.get("Package",""),field="PACKAGE_NAME"); version=safe_text(fields.get("Version",""),field="PACKAGE_VERSION")
        arch=safe_text(fields.get("Architecture",""),field="PACKAGE_ARCH")
        require(re.fullmatch(r"[a-z0-9][a-z0-9+.-]*",name) and version and arch,"PACKAGE_FIELDS")
        identity=(name,arch)
        require(identity not in identities,"DPKG_DUPLICATE_PACKAGE");identities.add(identity)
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
    queue=deque(roots); queued=set(roots); visited=set(); unresolved=0; ambiguous=0; unsupported_search=0
    while queue:
        tick(); p=queue.popleft()
        if p in visited: continue
        visited.add(p); e=native[p]; refs=[]
        # Inventory candidates, not a claim that the dynamic loader will choose them.
        search=list(dirs)
        for group in e["paths"]:
            for item in group.split(":"):
                if item=="$ORIGIN" or item.startswith("$ORIGIN/"): item=p.rpartition("/")[0]+item[len("$ORIGIN"):]
                elif item=="${ORIGIN}" or item.startswith("${ORIGIN}/"): item=p.rpartition("/")[0]+item[len("${ORIGIN}"):]
                elif item.startswith("/"): item=item.lstrip("/")
                else: unsupported_search+=1;continue
                if "$" not in item: search.insert(0,item)
                else: unsupported_search+=1
        for needed in e["needed"]+e["interp"]:
            candidates=set()
            guesses=([needed.lstrip("/")] if needed.startswith("/") else [] if "/" in needed else [d+"/"+needed for d in search])
            for guess in guesses:
                target=resolve(fs,guess)
                if target in native: candidates.add(target)
            if not candidates: unresolved+=1
            if len(candidates)>1: ambiguous+=1
            for candidate in sorted(candidates-queued):
                queued.add(candidate);queue.append(candidate)
            refs.append(dict(name=needed,candidates=sorted(candidates)))
        emit("native",path=p,elf=e,logical_candidates=refs)
    return dict(elf_files=len(native),roots=len(roots),closure=len(visited),unresolved=unresolved,ambiguous=ambiguous,unsupported_search_paths=unsupported_search,loader_resolution_verified=False,
                graph_builder_present=any(p.endswith("/valhalla_build_tiles") for p in roots),
                service_present=any(p.endswith("/valhalla_service") for p in roots))
def self_test():
    initial_stats=dict(stats)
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
    # Each fixture exercises a distinct rejection/acceptance; no network.
    def expect_hold(fn,code):
        try: fn()
        except Hold as e:
            require(str(e)==code,"SELF_WRONG_HOLD")
        else: raise Hold("SELF_EXPECTED_HOLD")
    require(path_name("usr/share/doc/caf\u00e9")== "usr/share/doc/caf\u00e9","SELF_UNICODE_NAME")
    require(path_name("a/\u00e9")!=path_name("a/e\u0301"),"SELF_EXACT_UNICODE")
    require(link_parts("../caf\u00e9")==["..","caf\u00e9"],"SELF_UNICODE_LINK")
    expect_hold(lambda:path_name("a/\x00b"),"TEXT_MEMBER_NAME_NONPRINTABLE")
    expect_hold(lambda:path_name("a/\u202eb"),"TEXT_MEMBER_NAME_NONPRINTABLE")
    expect_hold(lambda:path_name("a/\udcff"),"TEXT_MEMBER_NAME_ENCODING")
    expect_hold(lambda:path_name("a/"+"é"*512),"TEXT_MEMBER_NAME_BYTE_LENGTH")
    expect_hold(lambda:path_name("a/"+"x"*1023),"TEXT_MEMBER_NAME_LENGTH")
    expect_hold(lambda:path_name("/a"),"MEMBER_NAME_ABSOLUTE")
    require(path_name("a\\b")=="a\\b" and path_name("a\\b")!=path_name("a/b"),"SELF_LITERAL_BACKSLASH")
    expect_hold(lambda:path_name("a/../b"),"MEMBER_NAME_TRAVERSAL")
    expect_hold(lambda:link_parts("a/\n"),"TEXT_SYMLINK_TARGET_NONPRINTABLE")
    expect_hold(lambda:path_name("a/\udcff",field="HARDLINK_TARGET"),"TEXT_HARDLINK_TARGET_ENCODING")
    expect_hold(lambda:safe_text("lib\u00e9.so",field="ELF_NEEDED"),"TEXT_ELF_NEEDED_NON_ASCII_OR_CONTROL")
    expect_hold(lambda:safe_text("a\nb",field="ELF_INTERPRETER"),"TEXT_ELF_INTERPRETER_NON_ASCII_OR_CONTROL")
    expect_hold(lambda:safe_text("x"*1025,1024,field="ELF_SEARCH_PATH"),"TEXT_ELF_SEARCH_PATH_LENGTH")
    expect_hold(lambda:resolve({"a":{"type":"sym","target":"../x"}},"a"),"LINK_ESCAPE")
    # Actual synthetic PAX tar parsing through the same layer parser, not OCI.
    def tar_fixture(root,entries):
        data=io.BytesIO()
        with tarfile.open(fileobj=data,mode="w",format=tarfile.PAX_FORMAT) as tar:
            for name,kind,target in entries:
                member=tarfile.TarInfo(name)
                member.type=kind
                if target is not None: member.linkname=target
                if kind==tarfile.REGTYPE:
                    member.size=1;tar.addfile(member,io.BytesIO(b"x"))
                else: tar.addfile(member)
        payload=data.getvalue()
        blob=root/"fixture.tar"
        blob.write_bytes(payload)
        try:
            model={}
            parse_layer(blob,"application/vnd.oci.image.layer.v1.tar",sha(payload),root,model)
            return model
        finally: blob.unlink()
    baseline=dict(stats)
    with tempfile.TemporaryDirectory(prefix="lap-oci-synthetic-") as td:
        root=pathlib.Path(td)
        model=tar_fixture(root,[("a/caf\u00e9",tarfile.REGTYPE,None),
            ("a/cafe\u0301",tarfile.REGTYPE,None),
            ("a/link",tarfile.SYMTYPE,"caf\u00e9"),
            ("a/hard",tarfile.LNKTYPE,"a/caf\u00e9")])
        require("a/caf\u00e9" in model and "a/cafe\u0301" in model and
            resolve(model,"a/link")=="a/caf\u00e9" and
            model["a/hard"] is model["a/caf\u00e9"],"SELF_UNICODE_TAR")
        expect_hold(lambda:tar_fixture(root,[("a/x",tarfile.REGTYPE,None),
            ("a/./x",tarfile.REGTYPE,None)]),"DUPLICATE_MEMBER")
        expect_hold(lambda:tar_fixture(root,[("../x",tarfile.REGTYPE,None)]),"MEMBER_NAME_TRAVERSAL")
        expect_hold(lambda:tar_fixture(root,[("a/\u202ex",tarfile.REGTYPE,None)]),"TEXT_MEMBER_NAME_NONPRINTABLE")
    # Synthetic counters must not be credited to the external image.
    stats.update(baseline)
    # Additional guarded compatibility/security fixtures. Never download.
    expect_hold(lambda:path_name("/x",field="HARDLINK_TARGET"),"HARDLINK_TARGET_ABSOLUTE")
    expect_hold(lambda:path_name("C:\\x"),"MEMBER_NAME_ROOT_LIKE")
    expect_hold(lambda:path_name("\\\\x"),"MEMBER_NAME_ROOT_LIKE")
    expect_hold(lambda:path_name("../x",field="HARDLINK_TARGET"),"HARDLINK_TARGET_TRAVERSAL")
    expect_hold(lambda:path_name(".",field="HARDLINK_TARGET"),"HARDLINK_TARGET_EMPTY")
    expect_hold(lambda:path_name("a"*256),"MEMBER_NAME_COMPONENT_BOUND")
    require(link_parts("a\\b")==["a\\b"],"SELF_LITERAL_LINK")
    # Link binds to lower file as it existed at link creation.
    fs={"a":{"type":"file","hash":"old"}}
    overlay(fs,{"link":{"type":"hard","target":"a"},"a":{"type":"file","hash":"new"}},[])
    require(fs["link"]["hash"]=="old" and fs["a"]["hash"]=="new","SELF_HARDLINK_ORDER")
    expect_hold(lambda:overlay({},{"link":{"type":"hard","target":"a"},"a":{"type":"file"}},[]),"HARDLINK_TARGET_ORDER_OR_TYPE")
    expect_hold(lambda:overlay({"a":{"type":"sym","target":"b"}},{},[("a/x",False)]),"WHITEOUT_NON_DIRECTORY_PARENT")
    baseline=dict(stats)
    with tempfile.TemporaryDirectory(prefix="lap-oci-audit-fixture-") as td:
        root=pathlib.Path(td)
        model=tar_fixture(root,[("a/literal\\name",tarfile.REGTYPE,None),
            ("a/link",tarfile.LNKTYPE,"a/literal\\name"),("a/sym",tarfile.SYMTYPE,"literal\\name")])
        require(model["a/link"] is model["a/literal\\name"] and resolve(model,"a/sym")=="a/literal\\name","SELF_BACKSLASH_TAR")
        def raw_fixture(data):
            blob=root/"raw.tar";blob.write_bytes(data)
            try: return parse_layer(blob,"application/vnd.oci.image.layer.v1.tar",sha(data),root,{})
            finally: blob.unlink()
        # Valid USTAR file, then malformed second header or invalid end.
        member=tarfile.TarInfo("ok").tobuf(format=tarfile.USTAR_FORMAT)
        expect_hold(lambda:raw_fixture(member+b"x"*512+b"\0"*1024),"TAR_INVALID_HEADER")
        expect_hold(lambda:raw_fixture(member+b"\0"*512+b"x"*512),"TAR_END_MARKER")
        expect_hold(lambda:raw_fixture(member+b"\0"*1024+b"x"*512),"TAR_NONZERO_TRAILER")
        expect_hold(lambda:raw_fixture(member),"TAR_HEADER_TRUNCATED")
        # Malformed PAX record must be caught before stdlib record parsing.
        p=tarfile.TarInfo("PaxHeader");p.type=tarfile.XHDTYPE;p.size=5
        expect_hold(lambda:raw_fixture(p.tobuf()+b"0 x=\n"+b"\0"*507+member+b"\0"*1024),"PAX_RECORD_FRAME")
        expect_hold(lambda:tar_fixture(root,[("device",tarfile.CHRTYPE,None)]),"UNSUPPORTED_TAR_ENTRY")
    stats.update(baseline)
    expect_hold(lambda:path_name("./C:\\x"),"MEMBER_NAME_ROOT_LIKE")
    expect_hold(lambda:path_name("./\\x"),"MEMBER_NAME_ROOT_LIKE")
    expect_hold(lambda:link_parts("./\\x"),"SYMLINK_TARGET_ROOT_LIKE_OR_EMPTY")
    require(resolve({"a":{"type":"dir"},"a/b":{"type":"file"}},"a/missing/../b") is None,"SELF_MISSING_LINK_COMPONENT")
    expect_hold(lambda:resolve({"a":{"type":"sym","target":"a"}},"a"),"LINK_CYCLE")
    expect_hold(lambda:request(REG,{"ghcr.io"}),"NETWORK_NOT_AUTHORISED_IN_MODE")
    baseline=dict(stats)
    with tempfile.TemporaryDirectory(prefix="lap-oci-audit-extra-") as td:
        root=pathlib.Path(td)
        expect_hold(lambda:tar_fixture(root,[("a",tarfile.REGTYPE,None),("link",tarfile.LNKTYPE,"/a")]),"HARDLINK_TARGET_ABSOLUTE")
        # Genuine empty tar and GNU long name; these hit the strict reader.
        data=io.BytesIO()
        with tarfile.open(fileobj=data,mode="w",format=tarfile.GNU_FORMAT) as tar:
            m=tarfile.TarInfo("a/"+"x"*150);m.size=1;tar.addfile(m,io.BytesIO(b"x"))
        payload=data.getvalue();blob=root/"gnu.tar";blob.write_bytes(payload);model={}
        parse_layer(blob,"application/vnd.oci.image.layer.v1.tar",sha(payload),root,model)
        require("a/"+"x"*150 in model,"SELF_GNU_LONGNAME")
        blob.write_bytes(b"\0"*1024);model={}
        parse_layer(blob,"application/vnd.oci.image.layer.v1.tar",sha(b"\0"*1024),root,model)
        require(not model,"SELF_EMPTY_TAR")
    stats.update(baseline)
    def pax_records(*fields):
        out=b""
        for key,value in fields:
            body=key+b"="+value+b"\n";n=len(body)+2
            while n!=len(str(n))+1+len(body): n=len(str(n))+1+len(body)
            out+=str(n).encode("ascii")+b" "+body
        return out+b"\0"*((-len(out))%512),len(out)
    def pax_check(fields,global_header=False):
        data,n=pax_records(*fields);validate_pax(data,n,global_header)
    pax_check([(b"path",b"a/name"),(b"mtime",b"1.5")])
    expect_hold(lambda:pax_check([(b"path",b"a"),(b"path",b"b")]),"PAX_RECORD_KEY")
    expect_hold(lambda:pax_check([(b"path",b"a")],True),"PAX_GLOBAL_PATH")
    expect_hold(lambda:pax_check([(b"GNU.sparse.map",b"0,1")]),"PAX_SPARSE_UNSUPPORTED")
    expect_hold(lambda:pax_check([(b"size",b"9999999999")]),"PAX_SIZE")
    expect_hold(lambda:pax_check([(b"hdrcharset",b"BINARY")]),"PAX_BINARY_ENCODING")
    expect_hold(lambda:overlay({"a":{"type":"sym","target":"b"}},{"a/x":{"type":"file"}},[]),"NON_DIRECTORY_PARENT")
    baseline=dict(stats);stats["overlay_scans"]=MAX_OVERLAY_SCANS
    expect_hold(lambda:erase({"a":{"type":"file"}},"a"),"OVERLAY_WORK_CAP")
    stats.update(baseline)
    expect_hold(lambda:overlay({},{"a/x":{"type":"file"},"a":{"type":"sym","target":"b"}},[]),"NON_DIRECTORY_PARENT")
    stats.update(initial_stats)
    emit("self_test",checks=60)
def main():
    global NETWORK_ALLOWED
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
    result="BLOCKED"; error=None; summary={}
    try:
        require(root.stat().st_uid==os.geteuid() and root.stat().st_mode&0o777==0o700,"WORKSPACE_MODE")
        # Fingerprint the preinstalled static parser, not an image executable.
        readelf=pathlib.Path("/usr/bin/readelf")
        require(0<readelf.stat().st_size<=32*MIB,"READELF_TOOL_SIZE")
        tool_sha=sha(readelf.read_bytes())
        version=subprocess.run(["/usr/bin/readelf","--version"],stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,cwd=root,env={"LC_ALL":"C","PATH":"/usr/bin"},
                timeout=5,preexec_fn=child_limits,check=False)
        require(version.returncode==0 and 0<len(version.stdout)<=8192,"READELF_TOOL_VERSION")
        tool_version=safe_text(version.stdout.splitlines()[0].decode("ascii"),field="READELF_TOOL_VERSION")
        emit("environment",python=platform.python_version(),image=os.environ.get("ImageVersion","unknown"),
             platform=platform.machine(),free=shutil.disk_usage(root).free,private_mode="0700",
             readelf_sha256=tool_sha,readelf_version=tool_version)
        NETWORK_ALLOWED=True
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
        # Historical Stage A2 road receipt remains authoritative, not refreshed.
        summary["road_metadata_reused_from_run"]="46221289770"
        summary["road_metadata_refreshed"]=False
        fs={}
        for i,d in enumerate(layers):
            blob=root/"layer.blob"
            entry_start=stats["entries"]
            phase="compressed_acquisition"
            try:
                acquire_layer(d,headers,blob)
                phase="static_parse"
                info=parse_layer(blob,d["mediaType"],ids[i],root,fs)
                phase="layer_receipt"
                emit("layer",index=i,digest=d["digest"],diff_id=ids[i],**info)
            except Exception:
                # Numeric context only; no untrusted name, link, header or ELF value.
                summary["failure_context"]=dict(layer_index=i,phase=phase,
                    member_ordinal=stats["entries"]-entry_start)
                raise
            finally: blob.unlink(missing_ok=True)
        summary["failure_context"]=dict(phase="package_inventory")
        count,notices=package_inventory(fs)
        summary["failure_context"]=dict(phase="local_notices")
        local_notices=[dict(path=p,sha256=e["hash"]) for p,e in sorted(fs.items()) if p.startswith("usr/local/") and "hash" in e]
        require(len(local_notices)<=1000,"LOCAL_NOTICE_CAP")
        for i in range(0,len(local_notices),25): emit("local_notices",items=local_notices[i:i+25])
        summary["local_notice_hashes"]=len(local_notices)
        summary["failure_context"]=dict(phase="native_inventory")
        summary.update(packages=count,package_notice_hashes=notices,overlay_entries=len(fs),**native_inventory(fs))
        summary.pop("failure_context",None)
        result="STATIC_INVENTORY_COMPLETE_RUNTIME_HELD"
    except Hold as e: error=str(e)
    except Exception as e: error=type(e).__name__
    finally:
        NETWORK_ALLOWED=False
        try:
            shutil.rmtree(root);cleaned=not root.exists()
        except OSError:
            cleaned=False
            if error is None: error="CLEANUP_FAILED"
        print("LAP_OCI_RECEIPT "+json.dumps(dict(result=result,error=error,summary=summary,stats=stats,
            manifest=IMAGE,run=os.environ.get("GITHUB_RUN_ID"),activation=os.environ.get("GITHUB_SHA"),
            cleanup=cleaned,container_executed=False,installed=False,pbf_get=False,graph=False,
            advisory_clearance=False,licence_clearance=False,signature_verified=False),sort_keys=True),flush=True)
    return 0 if result.startswith("STATIC_INVENTORY_COMPLETE") and cleaned else 2
if __name__ == "__main__":
    raise SystemExit("D128_METADATA_ONLY: inherited runner disabled")

if __name__=="__main__":
    try:
        if sys.argv[1:]==["--self-test-only"]:
            self_test();sys.exit(0)
        require(sys.argv[1:]==["--inspect"],"EXPLICIT_MODE_REQUIRED")
        sys.exit(main())
    except Exception as e:
        print("LAP_OCI_PREFLIGHT_HOLD "+(str(e) if isinstance(e,Hold) else type(e).__name__),flush=True)
        sys.exit(2)
