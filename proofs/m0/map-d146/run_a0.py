"""D-146 A0: only exact public metadata, no archive or binary requests."""
import os, sys, json, hashlib, base64, re, time, ssl, http.client, urllib.parse, html.parser, subprocess
OP="LAP-P011-D146-A0-20261130"
BRANCH="qa/p0-11-map-metadata-d146-a0-20261130"
LIMIT=2*1024*1024
TOTAL=8*1024*1024
PACKAGES=[("maplibre-gl","6.20.0"),("pmtiles","4.5.0"),("@protomaps/basemaps","5.7.2")]
LISTING="https://maps.protomaps.com/builds/"
URLS={("https://registry.npmjs.org/"+urllib.parse.quote(n,safe="@")+"/"+v):"json" for n,v in PACKAGES}
URLS[LISTING]="listing"
R={"operation_id":OP,"activation_sha":os.getenv("GITHUB_SHA"),"run_id":os.getenv("GITHUB_RUN_ID"),"run_attempt":os.getenv("GITHUB_RUN_ATTEMPT"),"status":"HELD","requests":[],"packages":[],"decoded_bytes":0,"archive_requests":0,"binary_requests":0,"npm_invocations":0}
START=time.monotonic()
class Hold(Exception): pass
def need(b,c):
    if not b: raise Hold(c)
def digest(b): return hashlib.sha256(b).hexdigest()
def fetch_owned(url):
    need(url in URLS and len(R["requests"])<8,"REQUEST_SCOPE")
    u=urllib.parse.urlsplit(url)
    need(u.scheme=="https" and not u.username and not u.password and not u.query and not u.fragment and u.port is None,"URL_SCOPE")
    row={"url":url,"method":"GET","bytes":0};R["requests"].append(row)
    deadline=time.monotonic()+20
    conn=http.client.HTTPSConnection(u.hostname,timeout=20,context=ssl.create_default_context())
    try:
        conn.request("GET",u.path,headers={"Accept":"application/json" if URLS[url]=="json" else "text/html, application/json","Accept-Encoding":"identity","User-Agent":"LaPioche-D146-A0-metadata/1","Connection":"close"})
        response=conn.getresponse()
        row["status"]=response.status
        need(response.status==200,"HTTP_STATUS")
        kind=response.getheader("Content-Type","").split(";")[0].lower().strip();row["content_type"]=kind
        need(kind in (("application/json",) if URLS[url]=="json" else ("text/html","application/json")),"CONTENT_TYPE")
        need(response.getheader("Content-Encoding","identity").lower()=="identity","CONTENT_ENCODING")
        cl=response.getheader("Content-Length")
        if cl is not None:need(cl.isdigit() and int(cl)<=LIMIT and int(cl)+R["decoded_bytes"]<=TOTAL,"CONTENT_LENGTH")
        data=bytearray()
        while True:
            remaining=deadline-time.monotonic();need(remaining>0,"REQUEST_DEADLINE")
            # Limit each socket read to the remaining wall-clock budget.
            if response.fp is not None:
                response.fp.raw._sock.settimeout(remaining)
            cap=min(LIMIT-len(data),TOTAL-R["decoded_bytes"])
            if cap==0:
                need(response.length==0 or response.isclosed(),"BYTE_CAP");break
            chunk=response.read1(min(16384,cap))
            if not chunk:break
            data.extend(chunk);row["bytes"]+=len(chunk);R["decoded_bytes"]+=len(chunk)
        need(time.monotonic()<=deadline,"REQUEST_DEADLINE")
        row["sha256"]=digest(data)
        return bytes(data),kind
    finally:
        conn.close()
        row["elapsed_seconds"]=round(20-(deadline-time.monotonic()),6)
def fetch(url):
    need(url in URLS and len(R["requests"])<8,"REQUEST_SCOPE")
    t=time.monotonic()
    row={"url":url,"method":"GET","bytes":0};R["requests"].append(row)
    # Separate owned child makes the absolute request timeout enforceable even during DNS/TLS/header reads.
    try:
        child=subprocess.run([sys.executable,"-B",__file__,"--owned-fetch",url,str(TOTAL-R["decoded_bytes"])],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=20,check=False)
    except subprocess.TimeoutExpired:
        row["timeout"]=True;row["elapsed_seconds"]=round(time.monotonic()-t,6)
        # Unknown partial bytes: stop all later requests, conservatively charge remaining allowance.
        R["decoded_bytes_upper_bound"]=TOTAL
        raise Hold("REQUEST_DEADLINE")
    need(len(child.stdout)<=3*1024*1024,"CHILD_OUTPUT_CAP")
    result=json.loads(child.stdout)
    observed=result["row"];row.update(observed);row["elapsed_seconds"]=round(time.monotonic()-t,6)
    R["decoded_bytes"]+=row.get("bytes",0)
    need(R["decoded_bytes"]<=TOTAL,"TOTAL_BYTE_CAP")
    need(child.returncode==0 and result.get("ok"),result.get("error","OWNED_FETCH"))
    data=base64.b64decode(result["data"],validate=True)
    need(len(data)==row["bytes"] and digest(data)==row["sha256"],"CHILD_BODY_HASH")
    return data,result["kind"]
def package(name,version):
    url="https://registry.npmjs.org/"+urllib.parse.quote(name,safe="@")+"/"+version
    body,_=fetch(url);p=json.loads(body)
    need(p.get("name")==name and p.get("version")==version,"PACKAGE_IDENTITY")
    d=p.get("dist") or {};integrity=d.get("integrity","")
    need(integrity.startswith("sha512-") and len(base64.b64decode(integrity[7:],validate=True))==64,"SHA512_INTEGRITY")
    tar=d.get("tarball","");u=urllib.parse.urlsplit(tar)
    need(u.scheme=="https" and u.netloc=="registry.npmjs.org" and not u.query and not u.fragment and u.path.endswith(".tgz"),"TARBALL_METADATA")
    # Never follow the tarball URL, never invoke scripts.
    fields={k:p.get(k) for k in ("dependencies","optionalDependencies","peerDependencies","peerDependenciesMeta","engines","license","scripts")}
    R["packages"].append({"name":name,"version":version,"integrity":integrity,"tarball_metadata_only":tar,"manifest_sha256":digest(body),"declared_unpacked_size":d.get("unpackedSize"),"declared_file_count":d.get("fileCount"),**fields})
class Listing(html.parser.HTMLParser):
    def __init__(self):super().__init__();self.links=[];self.text=[]
    def handle_starttag(self,tag,attrs):
        if tag=="a":
            h=dict(attrs).get("href","")
            if h and len(h)<400:self.links.append(h)
    def handle_data(self,data):
        if len(self.text)<10000:self.text.append(data.strip())
def listing():
    body,kind=fetch(LISTING)
    # No secondary metadata endpoint is authorised unless official provenance is independently established.
    if kind=="application/json":
        p=json.loads(body);R["publisher_listing"]={"format":"json","top_level_keys":sorted(p)[:40] if isinstance(p,dict) else [],"sha256":digest(body),"build_identity_status":"REVIEW_REQUIRED"}
        # Record only safe bounded metadata records matching a dated build and explicit hash/size.
        seq=p if isinstance(p,list) else p.get("builds",[]) if isinstance(p,dict) else []
        records=[]
        if isinstance(seq,list):
            for x in seq[:100]:
                if not isinstance(x,dict):continue
                key=x.get("key") or x.get("name") or ""
                if isinstance(key,str) and re.fullmatch(r"[0-9]{8}\\.pmtiles",key):
                    records.append({k:x[k] for k in ("key","name","date","size","bytes","blake3","version") if k in x and isinstance(x[k],(str,int))})
        R["publisher_listing"]["records"]=records[:20]
    else:
        parser=Listing();parser.feed(body.decode("utf-8",errors="strict"))
        links=[]
        for href in parser.links:
            u=urllib.parse.urlsplit(urllib.parse.urljoin(LISTING,href))
            if u.scheme=="https" and u.hostname in ("maps.protomaps.com","build.protomaps.com") and not u.query and not u.fragment and re.search(r"/[0-9]{8}\\.pmtiles$",u.path):
                links.append(urllib.parse.urlunsplit(u))
        R["publisher_listing"]={"format":"html","sha256":digest(body),"dated_archive_links_metadata_only":sorted(set(links))[:20],"build_identity_status":"REVIEW_REQUIRED","visible_hash_candidates":sorted(set(re.findall(r"(?i)\\b[0-9a-f]{64}\\b"," ".join(parser.text))))[:20]}
    # Listing alone may not disclose build hash/size association; fail closed, do not infer.
    R["publisher_listing"]["unverified_secondary_endpoint_not_requested"]=True
def main():
    need(sys.platform=="win32" and os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and os.getenv("RUNNER_OS")=="Windows" and os.getenv("RUNNER_ARCH")=="X64" and os.getenv("GITHUB_REPOSITORY")=="Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch" and os.getenv("GITHUB_EVENT_NAME")=="push" and os.getenv("GITHUB_REF")=="refs/heads/"+BRANCH and R["run_attempt"]=="1" and os.getenv("LAP_PUBLIC_PILOT")=="true" and os.getenv("LAP_D146_APPROVAL")==OP,"APPROVAL_RUNNER")
    for n,v in PACKAGES:package(n,v)
    try:listing()
    except (Hold, OSError, ValueError, http.client.HTTPException) as e:
        R["publisher_listing"]={"status":"HELD","error":str(e) if isinstance(e,Hold) else type(e).__name__}
    R["status"]="A0_REVIEW_REQUIRED"
if __name__=="__main__" and len(sys.argv)==4 and sys.argv[1]=="--owned-fetch":
    result={"ok":False}
    try:
        budget=int(sys.argv[3]);need(0<=budget<=TOTAL,"CHILD_BUDGET")
        R["decoded_bytes"]=TOTAL-budget
        data,kind=fetch_owned(sys.argv[2])
        result.update(ok=True,data=base64.b64encode(data).decode("ascii"),kind=kind)
    except Hold as e:result["error"]=str(e)
    except Exception as e:result["error"]="FETCH_"+type(e).__name__
    result["row"]=R["requests"][0] if R["requests"] else {"bytes":0}
    print(json.dumps(result,separators=(",",":")),flush=True)
    sys.exit(0 if result["ok"] else 1)
if __name__=="__main__":
    try:main()
    except Hold as e:R["error"]=str(e)
    except Exception as e:R["error"]="UNEXPECTED_"+type(e).__name__
    finally:
        R["elapsed_seconds"]=round(time.monotonic()-START,6)
        print("LAP_D146_A0_RECEIPT "+json.dumps(R,separators=(",",":")),flush=True)
    sys.exit(0 if R["status"]=="A0_REVIEW_REQUIRED" else 1)
