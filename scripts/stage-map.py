"""D241: stage reviewed MapLibre assets only. No npm install, scripts or provider requests."""
import hashlib, json, pathlib, sys, tarfile, io, urllib.request
ROOT=pathlib.Path(__file__).resolve().parents[1]
P=json.loads((ROOT/"proofs/m0/map-s2/pins.json").read_text(encoding="utf-8"))
def need(ok,code):
    if not ok: raise RuntimeError(code)
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None
opener=urllib.request.build_opener(NoRedirect())
def request(url,cap,body=None):
    headers={"Accept-Encoding":"identity","User-Agent":"LaPioche-Map-Dependency/1"}
    if body is not None: headers["Content-Type"]="application/json"
    with opener.open(urllib.request.Request(url,data=body,headers=headers),timeout=90) as r:
        need(r.status==200 and r.geturl()==url and r.headers.get("Content-Encoding","identity")=="identity","DEPENDENCY_RESPONSE")
        data=r.read(cap+1);need(len(data)<=cap,"DEPENDENCY_SIZE");return data
def main():
    need(len(sys.argv)==2,"DESTINATION")
    dest=pathlib.Path(sys.argv[1]).resolve()
    allowed=(ROOT/"src/LaPioche.Recovery/web/map-vendor").resolve(),(ROOT/".runtime/development/publish/web/map-vendor").resolve(),(ROOT/".runtime/development/publish-next/web/map-vendor").resolve()
    need(dest in allowed,"DESTINATION")
    dest.mkdir(parents=True,exist_ok=True)
    ready=dest/"ready.txt"
    if ready.exists(): ready.unlink()
    result=request("https://registry.npmjs.org/-/npm/v1/security/advisories/bulk",2*1024*1024,json.dumps(P["targets"]).encode())
    need(json.loads(result)=={},"MAP_ADVISORY_HOLD")
    a=P["archive"];need(a["url"]=="https://registry.npmjs.org/maplibre-gl/-/maplibre-gl-6.20.0.tgz","ARCHIVE_URL")
    b=request(a["url"],a["bytes"])
    import base64
    need(len(b)==a["bytes"] and hashlib.sha256(b).hexdigest()==a["sha256"] and "sha512-"+base64.b64encode(hashlib.sha512(b).digest()).decode()==a["sha512"],"ARCHIVE_IDENTITY")
    staged={}
    with tarfile.open(fileobj=io.BytesIO(b),mode="r:gz") as archive:
        members=archive.getmembers()
        for name,size,digest in a["assets"]:
            matches=[m for m in members if m.name==name]
            need(len(matches)==1 and matches[0].isfile() and matches[0].size==size,"ASSET_SHAPE")
            data=archive.extractfile(matches[0]).read(size+1)
            need(len(data)==size and hashlib.sha256(data).hexdigest()==digest,"ASSET_HASH")
            staged[pathlib.PurePosixPath(name).name]=data
    for name,data in staged.items(): (dest/name).write_bytes(data)
    ready.write_text("MapLibre 6.20.0; reviewed archive and fresh advisory check\n",encoding="utf-8")
    print("MAP_DEPENDENCY_PASS version=6.20.0 assets=5 advisory_identities="+str(sum(map(len,P["targets"].values()))))
if __name__=="__main__":
    try: main()
    except Exception as e:
        print("MAP_DEPENDENCY_HELD "+(str(e) if isinstance(e,RuntimeError) else type(e).__name__),file=sys.stderr)
        sys.exit(1)
