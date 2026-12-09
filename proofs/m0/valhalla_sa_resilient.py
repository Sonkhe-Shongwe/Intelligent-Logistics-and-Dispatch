"""D264 approved bounded resilient acquisition."""
import datetime, hashlib, json, math, os, pathlib, re, shutil, struct, subprocess, sys, time, urllib.request, zlib

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from valhalla_transport_diagnostics import classify
from valhalla_curl_acquisition import fetch_graph
M = json.loads((ROOT / "valhalla_resilient_candidate.json").read_text())
CAP = M["runner"]["max_scratch_bytes"]
MEM = M["runner"]["max_memory_bytes"]
W = None
def require(ok, stage):
    if not ok:
        raise RuntimeError(stage)
def mark(stage, **kw):
    print("VALHALLA_SA " + json.dumps({"stage":stage, **kw}, sort_keys=True), flush=True)
def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **kw):
        return None  # surface HTTPError; no automatic redirect
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
def request(url, method="GET"):
    require(url.startswith("https://"),"HTTPS")
    return OPENER.open(urllib.request.Request(url,headers={"User-Agent":"LaPioche-Logistique-one-off-research/1.0"},method=method),timeout=45)
def download(url, path, cap, stage, deadline):
    mark(stage+"_START")
    n=0
    try:
        with request(url) as r, path.open("xb") as f:
            require(r.status==200 and r.geturl()==url,stage+"_HTTP")
            size=r.headers.get("Content-Length")
            require(size is None or 0<int(size)<=cap,stage+"_SIZE")
            while True:
                require(time.monotonic()<deadline,stage+"_TIME")
                b=r.read(1024*1024)
                if not b: break
                n+=len(b);require(n<=cap,stage+"_CAP");f.write(b)
            require(n>0 and (size is None or n==int(size)),stage+"_TRUNCATED")
    except (urllib.error.URLError,OSError) as e:
        mark("TRANSPORT_ERROR",operation=stage,**classify(e))
        raise
    mark(stage+"_DONE",bytes=n,sha256=digest(path))
def varint(b,i):
    x=0
    for k in range(10):
        require(i<len(b),"PBF_VARINT");v=b[i];i+=1;x|=(v&127)<<(7*k)
        if v<128:return x,i
    raise RuntimeError("PBF_VARINT")
def fields(b):
    i=0
    while i<len(b):
        t,i=varint(b,i);k=t>>3;w=t&7
        require(k>0,"PBF_FIELD")
        if w==0:v,i=varint(b,i)
        elif w==2:
            n,i=varint(b,i);require(i+n<=len(b),"PBF_FIELD_LENGTH");v=b[i:i+n];i+=n
        elif w in (1,5):
            n=8 if w==1 else 4;require(i+n<=len(b),"PBF_FIELD_LENGTH");v=b[i:i+n];i+=n
        else:raise RuntimeError("PBF_WIRE")
        yield k,v
def pbf_check(path):
    blocks=0;stamp=None
    with path.open("rb") as f:
        while True:
            p=f.read(4)
            if not p:break
            require(len(p)==4,"PBF_FRAME");n=struct.unpack(">I",p)[0];require(0<n<=65536,"PBF_HEADER_CAP")
            h=f.read(n);require(len(h)==n,"PBF_HEADER_TRUNCATED")
            d=dict(fields(h));n=d.get(3,0);require(isinstance(n,int) and 0<n<=32*1024*1024,"PBF_BLOB_CAP")
            b=f.read(n);require(len(b)==n,"PBF_BLOB_TRUNCATED")
            require(d.get(1)==(b"OSMHeader" if blocks==0 else b"OSMData"),"PBF_TYPE")
            if blocks==0:
                z=dict(fields(b))
                if 1 in z: raw=z[1]
                else:
                    require(3 in z and 0<z.get(2,0)<=32*1024*1024,"PBF_HEADER_ENCODING")
                    dec=zlib.decompressobj();raw=dec.decompress(z[3],z[2]+1)
                    require(dec.eof and not dec.unused_data and len(raw)==z[2],"PBF_HEADER_DECOMPRESS")
                fs=list(fields(raw));stamp=dict(fs).get(32)
                require(isinstance(stamp,int) and 0<stamp<=time.time()+86400,"PBF_SNAPSHOT")
                require(b"OsmSchema-V0.6" in [v for k,v in fs if k==4],"PBF_SCHEMA")
            blocks+=1
    require(blocks>1,"PBF_EMPTY")
    mark("GRAPH_FRAMING",blocks=blocks,snapshot=datetime.datetime.fromtimestamp(stamp,datetime.timezone.utc).isoformat(),scope="framing_only_not_relation_completeness")

def privacy_check(path):
    """Inspect metadata field presence only; never print names/identifiers."""
    with path.open("rb") as f:
        while True:
            prefix=f.read(4)
            if not prefix:break
            require(len(prefix)==4,"PRIVACY_FRAME")
            n=struct.unpack(">I",prefix)[0]
            require(0<n<=65536,"PRIVACY_HEADER")
            h=dict(fields(f.read(n)));size=h.get(3,0)
            require(0<size<=32*1024*1024,"PRIVACY_BLOB")
            b=f.read(size);require(len(b)==size,"PRIVACY_TRUNCATED")
            if h.get(1)==b"OSMHeader":continue
            require(h.get(1)==b"OSMData","PRIVACY_TYPE")
            z=dict(fields(b))
            if 1 in z: raw=z[1]
            else:
                require(3 in z and 0<z.get(2,0)<=32*1024*1024,"PRIVACY_ENCODING")
                dec=zlib.decompressobj();raw=dec.decompress(z[3],z[2]+1)
                require(dec.eof and not dec.unused_data and len(raw)==z[2],"PRIVACY_DECOMPRESS")
            for k,group in fields(raw):
                if k!=2:continue
                for typ,obj in fields(group):
                    require(typ in (1,2,3,4),"PRIVACY_UNKNOWN_OBJECT")
                    for key,meta in fields(obj):
                        if typ==2 and key==5:
                            # DenseInfo: changeset, uid and user_sid.
                            require(not any(q in (3,4,5) for q,_ in fields(meta)),"CONTRIBUTOR_METADATA")
                        elif typ!=2 and key==4:
                            # Info: changeset, uid and user_sid.
                            require(not any(q in (3,4,5) for q,_ in fields(meta)),"CONTRIBUTOR_METADATA")
    mark("BBBIKE_CONTRIBUTOR_FIELD_CHECK_PASS",scope="known_OSM_PBF_metadata_fields_only")

def validate_graph(path, supplier):
    pbf_check(path)
    if supplier=="bbbike":
        privacy_check(path)

def isolate():
    require(os.getuid()!=0,"ROOT_NATIVE")
    names={x.split(":")[0].strip() for x in pathlib.Path("/proc/net/dev").read_text().splitlines()[2:]}
    require(names=={"lo"},"EXTERNAL_INTERFACE")
    require(len(pathlib.Path("/proc/net/route").read_text().splitlines())<=1,"IPV4_ROUTE")
    require(all(x.split()[-1]=="lo" for x in pathlib.Path("/proc/net/ipv6_route").read_text().splitlines()),"IPV6_ROUTE")
    cg=pathlib.Path("/sys/fs/cgroup") / pathlib.Path("/proc/self/cgroup").read_text().split("::",1)[1].strip().lstrip("/")
    require(int((cg/"memory.max").read_text())==MEM,"MEMORY_CAP")
    require((cg/"memory.swap.max").read_text().strip()=="0","SWAP_CAP")
    require(not any(re.search(r"TOKEN|SECRET|PASSWORD|CREDENTIAL|PROXY|GITHUB|ACTIONS",x,re.I) for x in os.environ),"ENVIRONMENT")
    return cg
def usage():
    return sum(p.stat().st_size for p in W.rglob("*") if p.is_file() and not p.is_symlink())
def bounded(args,stage,seconds,stdout=None):
    log=W/(stage+".log")
    start=time.monotonic()
    with log.open("wb") as err:
        p=subprocess.Popen(args,cwd=W,stdout=err if stdout is None else stdout,stderr=err,start_new_session=True)
        try:
            while p.poll() is None:
                require(time.monotonic()-start<seconds,stage+"_TIME")
                require(usage()<=CAP and shutil.disk_usage(W).free>=512*1024*1024,stage+"_DISK")
                time.sleep(0.5)
            require(p.returncode==0,stage+"_EXIT_"+str(p.returncode))
            require(usage()<=CAP,stage+"_DISK")
        finally:
            if p.poll() is None:
                import signal
                os.killpg(p.pid,signal.SIGKILL);p.wait()
    mark(stage,seconds=round(time.monotonic()-start,2),scratch_bytes=usage())
def shape(s):
    require(isinstance(s,str) and 0<len(s)<=2_000_000,"SHAPE")
    i=0;lat=lon=0;pts=[]
    def take():
        nonlocal i
        v=0;shift=0
        while True:
            require(i<len(s) and shift<=30,"POLYLINE")
            c=ord(s[i])-63;i+=1;require(0<=c<=63,"POLYLINE")
            v|=(c&31)<<shift;shift+=5
            if c<32:return ~(v>>1) if v&1 else v>>1
    while i<len(s):
        lat+=take();lon+=take();p=(lat/1e6,lon/1e6)
        require(abs(p[0])<=90 and abs(p[1])<=180,"COORDINATE")
        if not pts or pts[-1]!=p:pts.append(p)
    require(len(pts)>=2,"SHAPE_SHORT")
    return pts
def metres(a,b):
    x,y=map(math.radians,a);u,v=map(math.radians,b)
    q=math.sin((u-x)/2)**2+math.cos(x)*math.cos(u)*math.sin((v-y)/2)**2
    return 6371008.8*2*math.asin(min(1,math.sqrt(max(0,q))))
def reversed_join(a,b):
    x=(a[-2][0]-a[-1][0],a[-2][1]-a[-1][1]);y=(b[1][0]-b[0][0],b[1][1]-b[0][1])
    nx=math.hypot(*x);ny=math.hypot(*y)
    return nx>0 and ny>0 and abs((x[0]*y[1]-x[1]*y[0])/(nx*ny))<=1e-6 and (x[0]*y[0]+x[1]*y[1])>0
def validate(result,case):
    t=result.get("trip",{});legs=t.get("legs",[]);loc=case["request"]["locations"]
    require(t.get("status")==0 and t.get("units")=="kilometers","TRIP_STATUS")
    require(not result.get("warnings") and not t.get("warnings"),"WARNING")
    require(not t.get("summary",{}).get("has_time_restrictions"),"TIME_RESTRICTIONS")
    require(len(legs)==len(loc)-1 and len(t.get("locations",[]))==len(loc),"LEG_COUNT")
    prev=None;dist=0;duration=0
    for i,leg in enumerate(legs):
        p=shape(leg["shape"]);s=leg["summary"]
        d=s["length"];tm=s["time"]
        require(all(type(v) in (float,int) and math.isfinite(v) and v>0 for v in (d,tm)),"COST")
        require(metres(p[0],(loc[i]["lat"],loc[i]["lon"]))<=10 and metres(p[-1],(loc[i+1]["lat"],loc[i+1]["lon"]))<=10,"SNAP")
        if prev:
            require(metres(prev[-1],p[0])<=0.2,"GAP")
            require(not reversed_join(prev,p),"RETRACE")
        prev=p;dist+=d;duration+=tm
    total=t["summary"]
    require(abs(total["length"]-dist)<=0.0005*(len(legs)+1)+1e-8 and abs(total["time"]-duration)<=0.001*(len(legs)+1)+1e-8,"TOTAL")
    return "FINITE_GEOMETRY_RESTRICTIONS_UNVERIFIED"
def routes():
    from valhalla import Actor, __version__
    require(__version__.split("-")[0]=="3.9.3","VERSION")
    a=Actor(str(W/"config.json"));counts={}
    for c in M["cases"]:
        try:status=validate(a.route(c["request"]),c)
        except RuntimeError as e:
            status="HELD_"+str(e) if str(e) in {"TRIP_STATUS","WARNING","TIME_RESTRICTIONS","LEG_COUNT","SHAPE","SHAPE_SHORT","POLYLINE","COORDINATE","COST","SNAP","GAP","RETRACE","TOTAL"} else "HELD_ENGINE"
        except Exception:status="HELD_ENGINE_OR_RESPONSE"
        mark("CASE",id=c["id"],disposition=status)
        if status=="FINITE_GEOMETRY_RESTRICTIONS_UNVERIFIED":
            key=c["profile"]+(":"+("arc" if len(c["sequence"])==2 else "tour"))
            counts[key]=counts.get(key,0)+1
    mark("ROUTE_SUMMARY",attempted=len(M["cases"]),finite_counts=counts,operational_admission=False)
    require(all(counts.get(p+":"+k,0)>0 for p in {c["profile"] for c in M["cases"]} for k in ("arc","tour")),"FINITE_COVERAGE")
def native():
    cg=isolate();mark("ISOLATION_PASS")
    py=sys.executable
    wheel=W/M["engine"]["wheel"]
    require(digest(wheel)==M["engine"]["wheel_sha256"],"WHEEL_HASH")
    # pip writes only inside the disposable target; no resolver/network.
    bounded([py,"-m","pip","--isolated","--disable-pip-version-check","install","--no-index","--no-deps","--no-cache-dir","--target",str(W/"pkg"),str(wheel)],"INSTALL",120)
    pkg=W/"pkg"
    require(any(pkg.glob("pyvalhalla-*.dist-info/licenses/COPYING")) or any(pkg.glob("pyvalhalla-*.dist-info/COPYING")),"LICENCE_NOTICE")
    sys.path.insert(0,str(pkg))
    from valhalla import get_config
    (W/"tiles").mkdir();(W/"elevation").mkdir()
    cfg=get_config(tile_extract="",tile_dir=str(W/"tiles"),verbose=False)
    require(isinstance(cfg,dict),"CONFIG")
    mj=cfg["mjolnir"]
    mj.update(tile_dir=str(W/"tiles"),tile_extract="",traffic_extract="",admin="",timezone="",concurrency=1)
    for k in ("tile_url","tile_url_user_pw","tile_url_gz"):mj.pop(k,None)
    mj["data_processing"]["use_admin_db"]=False
    cfg["additional_data"]["elevation"]=str(W/"elevation")
    for k in ("elevation_url","elevation_url_user_pw"):cfg["additional_data"].pop(k,None)
    (W/"config.json").write_text(json.dumps(cfg))
    exe=pkg/"valhalla/bin/valhalla_build_tiles"
    require(exe.is_file() and os.access(exe,os.X_OK),"TILE_BUILDER")
    try:
        bounded([str(exe),"-c",str(W/"config.json"),str(W/"sa.osm.pbf")],"GRAPH_BUILD",1800)
        require(any((W/"tiles").rglob("*.gph")),"NO_TILES")
    finally:
        mark("GRAPH_RESOURCES",memory_peak_bytes=int((cg/"memory.peak").read_text()),scratch_bytes=usage())
    # child output contains only fixed summary markers; do not emit native logs.
    output=W/"route_results.log"
    try:
        with output.open("wb") as f:
            bounded([py,"-I",str(pathlib.Path(__file__).resolve()),"routes",str(W)],"ROUTING",240,stdout=f)
    finally:
        if output.exists():
            for line in output.read_text(errors="replace").splitlines():
                if not line.startswith("VALHALLA_SA "):continue
                try:obj=json.loads(line[len("VALHALLA_SA "):])
                except ValueError:continue
                if obj.get("stage") in ("CASE","ROUTE_SUMMARY"):
                    mark("NATIVE_"+obj.pop("stage"),**obj)
        mark("RESOURCES",memory_peak_bytes=int((cg/"memory.peak").read_text()),scratch_bytes=usage())
    mark("FEASIBILITY_FINITE_GEOMETRY_ONLY",operational_admission=False)
def main():
    global W
    require(M["status"]=="APPROVED_PREPARED","RECOVERY_NOT_AUTHORISED")
    mode=sys.argv[1];W=pathlib.Path(sys.argv[2]).resolve()
    if mode=="preflight":isolate();mark("ISOLATION_PREFLIGHT_PASS");return
    if mode=="acquire":
        require(shutil.disk_usage(W).free>=M["runner"]["min_free_disk_bytes"],"DISK_PREFLIGHT")
        e=M["engine"]
        fetch_graph(W,validate_graph)
        mark("GRAPH_SHA256",sha256=digest(W/"sa.osm.pbf"))
        try:
            with request(e["metadata"]) as r:
                meta=json.loads(r.read(2*1024*1024+1))
        except (urllib.error.URLError,OSError) as exc:
            mark("TRANSPORT_ERROR",operation="OFFICIAL_METADATA",**classify(exc))
            raise
        matches=[x for x in meta["urls"] if x["filename"]==e["wheel"]]
        require(len(matches)==1 and matches[0]["url"]==e["wheel_url"] and matches[0]["digests"]["sha256"]==e["wheel_sha256"] and not matches[0]["yanked"],"OFFICIAL_PIN_MISMATCH")
        mark("OFFICIAL_PIN_PASS")
        end=time.monotonic()+360
        download(e["wheel_url"],W/e["wheel"],e["wheel_max_bytes"],"WHEEL",end)
        require(digest(W/e["wheel"])==e["wheel_sha256"],"WHEEL_HASH")
        return
    if mode=="native":native();return
    if mode=="routes":
        isolate();sys.path.insert(0,str(W/"pkg"));routes();return
    raise RuntimeError("MODE")
if __name__=="__main__":
    try:main()
    except Exception as e:
        # Only safe fixed diagnostics, never upstream exceptions or raw outputs.
        s=str(e)
        mark("STOP",reason=s if re.fullmatch(r"[A-Z0-9_+-]{1,100}",s) else type(e).__name__)
        sys.exit(1)
