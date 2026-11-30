"""D-147 A1 exact registry candidate graph; no packages downloaded or executed."""
import os,sys,json,re,hashlib,base64,ssl,http.client,urllib.parse,subprocess,time,collections
OP="LAP-P011-D147-A1-C2-20261130"
BRANCH="qa/p0-11-map-metadata-d147-a1-c2-20261130"
ROOTS=json.loads(r'''[{"name":"maplibre-gl","version":"6.20.0","integrity":"sha512-7manvqXeNoN0mKRzenYDopkb3VW9j7iag45RvopkOVFZ7c+La7CBWtK8eBS5bKrI6NyxqAIxPxIG1PMcotcY1w==","dependencies":{"pbf":"^5.2.0","earcut":"^3.2.4","kdbush":"^4.1.0","bidi-js":"^1.1.0","potpack":"^2.1.0","zustand":"^5.1.0","gl-matrix":"^3.4.4","tinyqueue":"^3.0.0","quickselect":"^3.0.0","@maplibre/mlt":"^1.3.0","murmurhash-js":"^1.0.0","@types/geojson":"^7946.0.16","@mapbox/tiny-sdf":"^2.3.0","@maplibre/vt-pbf":"^4.3.3","@mapbox/unitbezier":"^1.0.0","@mapbox/vector-tile":"^3.0.0","@maplibre/geojson-vt":"^7.0.1","@mapbox/point-geometry":"^1.1.0","@maplibre/maplibre-gl-style-spec":"^26.11.0"}},{"name":"pmtiles","version":"4.5.0","integrity":"sha512-CBeD4SoUluFziGdy/8k7FOjQxQy486n+929W/tWophauvMICpkZ26vGBWhDt/6b1FZQWNaf4jFdT/5+q0Wii5w==","dependencies":{"fflate":"^0.8.2"}},{"name":"@protomaps/basemaps","version":"5.7.2","integrity":"sha512-K1Yk6bWdULulYg+R2QRVXx4NzJZan5YQhpejEG0c1/sXruJrfPIPZuakpf3jwAgVmjIRVQwAv+yRafDeN0aaUQ==","dependencies":{}}]''')
LIMIT=2*1024*1024; TOTAL=32*1024*1024; START=time.monotonic()
AUDIT="/-/npm/v1/security/advisories/bulk"
R={"operation_id":OP,"activation_sha":os.getenv("GITHUB_SHA"),"run_id":os.getenv("GITHUB_RUN_ID"),"run_attempt":os.getenv("GITHUB_RUN_ATTEMPT"),"status":"HELD","requests":[],"decoded_bytes":0,"archive_requests":0,"binary_requests":0,"npm_invocations":0,"nodes":[],"edges":[],"advisory_status":"NOT_RUN"}
class Hold(Exception):pass
def need(b,c):
    if not b:raise Hold(c)
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
def digest(b):return hashlib.sha256(b).hexdigest()
def name_ok(n):return isinstance(n,str) and len(n)<=214 and re.fullmatch(r"(?:@[a-z0-9][a-z0-9._-]*/)?[a-z0-9][a-z0-9._-]*",n) is not None
def version(v):
    if not isinstance(v,str) or not re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)",v):return None
    return tuple(map(int,v.split(".")))
def partial(s):
    m=re.fullmatch(r"(0|[1-9][0-9]*)(?:\.(0|[1-9][0-9]*|[xX*]))?(?:\.(0|[1-9][0-9]*|[xX*]))?",s)
    need(m is not None,"UNSUPPORTED_RANGE:"+s[:100])
    parts=m.groups(); vals=[];wild=False
    for x in parts:
        if x is None or x in ("x","X","*"):wild=True
        else:
            need(not wild,"UNSUPPORTED_RANGE:"+s[:100]);vals.append(int(x))
    return tuple(vals+[0]*(3-len(vals))),len(vals)
def match_atom(v,t):
    if t in ("*","x","X"):return True
    m=re.fullmatch(r"(\^|~|>=|<=|>|<|=)?(.+)",t);need(m is not None,"UNSUPPORTED_RANGE")
    op=m.group(1) or "";lo,n=partial(m.group(2))
    hi=(lo[0]+1,0,0) if n==1 else (lo[0],lo[1]+1,0) if n==2 else None
    if op=="^":
        upper=(lo[0]+1,0,0) if lo[0] or n==1 else (0,lo[1]+1,0) if lo[1] or n==2 else (0,0,lo[2]+1)
        return lo<=v<upper
    if op=="~":return lo<=v<((lo[0]+1,0,0) if n==1 else (lo[0],lo[1]+1,0))
    if op in ("","="):return v==lo if n==3 else lo<=v<hi
    if op==">=":return v>=lo
    if op=="<":return v<lo
    if op==">":return v>lo if n==3 else v>=hi
    if op=="<=":return v<=lo if n==3 else v<hi
    raise Hold("UNSUPPORTED_RANGE")
def satisfies(v,s):
    need(v is not None and isinstance(s,str) and len(s)<256,"RANGE_SHAPE")
    s=s.strip()
    if not s or s=="*":return True
    answers=[]
    for group in s.split("||"):
        group=group.strip();need(bool(group),"UNSUPPORTED_RANGE")
        hy=re.fullmatch(r"(\S+)\s+-\s+(\S+)",group)
        if hy:
            a,n=partial(hy[1]);b,k=partial(hy[2]);upper=(b[0]+1,0,0) if k==1 else (b[0],b[1]+1,0) if k==2 else None
            answers.append(v>=a and (v<=b if k==3 else v<upper));continue
        atoms=re.sub(r"([<>=~^]+)\s+",r"\1",group).split()
        answers.append(all([match_atom(v,t) for t in atoms]))
    return any(answers)
def semver_selftest():
    tests=[("1.2.9","^1.2.3",True),("2.0.0","^1.2.3",False),("0.2.9","^0.2.3",True),("0.3.0","^0.2.3",False),("0.0.4","^0.0.3",False),("1.3.0","~1.2.3",False),("1.2.9","1.2.x",True),("2.0.0",">=1.0.0 <2.0.0",False),("2.1.0","^1.0.0 || ^2.0.0",True),("2.3.9","1.0 - 2.3",True),("2.4.0","1.0 - 2.3",False),("0.0.9","^0.0",True),("1.9.0",">1",False),("2.0.0",">1",True)]
    for v,s,expected in tests:need(satisfies(version(v),s)==expected,"SEMVER_SELFTEST")
    for s in ("git+https://x","npm:other@1","file:../x","latest"):
        try:satisfies((1,0,0),s)
        except Hold:continue
        raise Hold("SEMVER_REJECTION")
    R["semver_selftests"]=len(tests)+4
def path_for(n,v=None):
    need(name_ok(n),"PACKAGE_NAME")
    path="/"+urllib.parse.quote(n,safe="@")
    if v is not None:need(version(v) is not None,"VERSION_SHAPE");path+="/"+v
    return path
def owned(method,path,budget,payload,kind):
    need(0<=budget<=TOTAL,"BUDGET")
    if method=="GET":
        raw=urllib.parse.unquote(path[1:]); parts=raw.rsplit("/",1)
        n,v=(parts[0],parts[1]) if len(parts)==2 and version(parts[1]) is not None else (raw,None)
        need(path==path_for(n,v) and kind in ("packument","manifest"),"GET_SCOPE")
    else:
        need(method=="POST" and path==AUDIT and kind=="advisory" and isinstance(payload,dict) and len(payload)<=64 and all(name_ok(n) and isinstance(v,list) and all(version(x) is not None for x in v) for n,v in payload.items()),"POST_SCOPE")
    row={"method":method,"path":path,"bytes":0};out={"ok":False,"row":row}
    conn=http.client.HTTPSConnection("registry.npmjs.org",timeout=19,context=ssl.create_default_context())
    try:
        headers={"Accept":"application/vnd.npm.install-v1+json" if kind=="packument" else "application/json","Accept-Encoding":"identity","User-Agent":"LaPioche-D147-A1-metadata/1","Connection":"close"}
        if method=="POST":headers["Content-Type"]="application/json"
        conn.request(method,path,body=canon(payload) if method=="POST" else None,headers=headers)
        response=conn.getresponse();row["status"]=response.status
        need(response.status==200,"HTTP_STATUS:"+str(response.status))
        ct=response.getheader("Content-Type","").split(";")[0].strip().lower();row["content_type"]=ct
        need(ct in ("application/json","application/vnd.npm.install-v1+json") or (method=="POST" and path==AUDIT and kind=="advisory" and ct==""),"CONTENT_TYPE")
        row["missing_content_type_advisory_only"]=ct==""
        need(response.getheader("Content-Encoding","identity").lower()=="identity","ENCODING")
        cap=min(LIMIT,budget);cl=response.getheader("Content-Length")
        if cl is not None:need(cl.isdigit() and int(cl)<=cap,"CONTENT_LENGTH")
        row["declared_content_length"]=int(cl) if cl is not None else None
        row["transfer_encoding"]=response.getheader("Transfer-Encoding")
        data=bytearray()
        while True:
            left=cap-len(data)
            if left==0:need(response.length==0 or response.isclosed(),"BYTE_CAP");break
            chunk=response.read1(min(16384,left))
            if not chunk:break
            data.extend(chunk);row["bytes"]=len(data)
        row["sha256"]=digest(data);out.update(ok=True,data=base64.b64encode(data).decode("ascii"))
    except Hold as e:out["error"]=str(e)
    except Exception as e:out["error"]="FETCH_"+type(e).__name__
    finally:conn.close()
    return out
def fetch(method,path,kind,payload=None):
    count=sum(x["method"]=="GET" for x in R["requests"]);posts=sum(x["method"]=="POST" for x in R["requests"])
    need((method=="GET" and count<100) or (method=="POST" and posts==0),"REQUEST_CAP")
    remaining=400-(time.monotonic()-START);need(remaining>1,"CONTROLLER_CAP")
    row={"method":method,"path":path,"bytes":0};R["requests"].append(row);t=time.monotonic()
    try:
        p=subprocess.run([sys.executable,"-B",__file__,"--owned-fetch",method,path,str(TOTAL-R["decoded_bytes"]),kind],input=canon(payload),stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=min(20,remaining),check=False)
    except subprocess.TimeoutExpired:
        row.update(timeout=True,elapsed_seconds=round(time.monotonic()-t,6));R["decoded_bytes_upper_bound"]=TOTAL;raise Hold("REQUEST_DEADLINE")
    row["elapsed_seconds"]=round(time.monotonic()-t,6)
    need(len(p.stdout)<=3*1024*1024,"CHILD_OUTPUT_CAP");result=json.loads(p.stdout);row.update(result["row"]);R["decoded_bytes"]+=row["bytes"]
    need(R["decoded_bytes"]<=TOTAL,"TOTAL_CAP");need(p.returncode==0 and result.get("ok"),result.get("error","FETCH_CHILD"))
    data=base64.b64decode(result["data"],validate=True);need(len(data)==row["bytes"] and digest(data)==row["sha256"],"BODY_HASH")
    need(bool(data),"EMPTY_RESPONSE_BODY")
    try:
        def unique_pairs(pairs):
            result={}
            for k,v in pairs:
                need(k not in result,"DUPLICATE_JSON_KEY")
                result[k]=v
            return result
        value=json.loads(data.decode("utf-8",errors="strict"),object_pairs_hook=unique_pairs,parse_constant=lambda x:(_ for _ in ()).throw(Hold("NONFINITE_JSON")))
    except (UnicodeError,json.JSONDecodeError):raise Hold("INVALID_JSON") from None
    row["strict_json_parsed"]=True
    return value,row["sha256"]
def mapping(p,key):
    d=p.get(key) or {};need(isinstance(d,dict),"MANIFEST_"+key);return d
def manifest(n,v):
    p,h=fetch("GET",path_for(n,v),"manifest")
    need(p.get("name")==n and p.get("version")==v,"IDENTITY")
    d=mapping(p,"dist");integ=d.get("integrity","");need(integ.startswith("sha512-") and len(base64.b64decode(integ[7:],validate=True))==64,"INTEGRITY")
    tar=d.get("tarball","");u=urllib.parse.urlsplit(tar)
    need(u.scheme=="https" and u.netloc=="registry.npmjs.org" and not u.query and not u.fragment and u.path.endswith(".tgz"),"TARBALL_METADATA")
    lic=p.get("license");need(isinstance(lic,str) and bool(lic),"LICENCE_DECLARATION")
    deps=mapping(p,"dependencies");opts=mapping(p,"optionalDependencies");peers=mapping(p,"peerDependencies");meta=mapping(p,"peerDependenciesMeta")
    need(all(name_ok(k) and isinstance(x,str) for k,x in deps.items()),"DEPENDENCY_SHAPE")
    node={"name":n,"version":v,"integrity":integ,"tarball_metadata_only":tar,"manifest_sha256":h,"license":lic,"dependencies":deps,"optionalDependencies":opts,"peerDependencies":peers,"peerDependenciesMeta":meta,"engines":mapping(p,"engines"),"scripts":mapping(p,"scripts"),"os":p.get("os"),"cpu":p.get("cpu"),"libc":p.get("libc"),"deprecated":p.get("deprecated"),"bundledDependencies":p.get("bundleDependencies") or p.get("bundledDependencies"),"declared_unpacked_size":d.get("unpackedSize")}
    return node
def main():
    need(sys.platform=="win32" and os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and os.getenv("RUNNER_OS")=="Windows" and os.getenv("RUNNER_ARCH")=="X64" and os.getenv("GITHUB_REPOSITORY")=="Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch" and os.getenv("GITHUB_EVENT_NAME")=="push" and os.getenv("GITHUB_REF")=="refs/heads/"+BRANCH and R["run_attempt"]=="1" and os.getenv("LAP_PUBLIC_PILOT")=="true" and os.getenv("LAP_D147_APPROVAL")==OP,"APPROVAL_RUNNER")
    semver_selftest()
    # Reuse the exact completed graph from the reconciled failed operation; no registry GET replay.
    frozen_path=os.path.join(os.path.dirname(__file__),"frozen_a1_graph.json")
    with open(frozen_path,"rb") as stream:
        raw=stream.read(2*1024*1024)
    frozen=json.loads(raw)
    nodes={n["name"]+"@"+n["version"]:n for n in frozen["nodes"]}
    edges=frozen["edges"];constraints=frozen["peer_constraints"]
    need(len(nodes)==len(frozen["nodes"])==28 and len(edges)==36,"FROZEN_GRAPH_SHAPE")
    need(frozen["prior_run_id"]==46512369327 and frozen["prior_job_id"]==142178792078,"FROZEN_RECEIPT_ID")
    expected="18ba83ca101bae1a0b0e48153f66d9b07cb1262788f08e4430227be2e0119d3d"
    actual=digest(canon({"nodes":sorted(nodes.values(),key=lambda x:(x["name"],x["version"])),"edges":sorted(edges,key=lambda x:(x["from"],x["to"],x["range"])),"peer_constraints":constraints}))
    need(actual==frozen["graph_digest"]==expected,"FROZEN_GRAPH_DIGEST")
    for root in ROOTS:
        n=nodes[root["name"]+"@"+root["version"]]
        need(n["integrity"]==root["integrity"] and n["dependencies"]==root["dependencies"],"FROZEN_ROOT_DRIFT")
    expected_edges={(k,n,s) for k,x in nodes.items() for n,s in x["dependencies"].items()}
    need(len(edges)==len(expected_edges) and {(e["from"],e["name"],e["range"]) for e in edges}==expected_edges,"FROZEN_EDGE_COVERAGE")
    for e in edges:
        need(e["from"] in nodes and e["to"] in nodes and nodes[e["to"]]["name"]==e["name"] and satisfies(version(nodes[e["to"]]["version"]),e["range"]),"FROZEN_EDGE_CONSTRAINT")
    for x in constraints:
        need(x["node"] in nodes and nodes[x["node"]]["peerDependencies"].get(x["name"])==x["range"] and nodes[x["node"]]["peerDependenciesMeta"][x["name"]]["optional"] is True,"FROZEN_PEER")
        present=[n["version"] for n in nodes.values() if n["name"]==x["name"]]
        need(present==x["present_versions"] and all(satisfies(version(v),x["range"]) for v in present),"FROZEN_PEER_CONSTRAINT")
    R.update(nodes=frozen["nodes"],edges=edges,peer_constraints=constraints,graph_digest=actual,unique_names=len({n["name"] for n in nodes.values()}),versioned_nodes=len(nodes),graph_status="CANDIDATE_COMPLETE_NOT_NPM_LOCK",frozen_graph_sha256=digest(raw),reused_run_id=46512369327)
    payload={}
    for n in nodes.values():payload.setdefault(n["name"],[]).append(n["version"])
    payload={k:sorted(set(v),key=version) for k,v in sorted(payload.items())}
    R["advisory_request_sha256"]=digest(canon(payload))
    need(R["advisory_request_sha256"]==frozen["advisory_request_sha256"]=="34a50fe45c007c6a12ed22eb8485b1e3d56d7c3034bce90e6e6836e0ef485bc6","FROZEN_ADVISORY_PAYLOAD")
    a,h=fetch("POST",AUDIT,"advisory",payload);need(isinstance(a,dict) and set(a)<=set(payload),"ADVISORY_SHAPE")
    matches=[]
    for n,items in sorted(a.items()):
        need(isinstance(items,list) and len(items)>0,"ADVISORY_ITEMS")
        for x in items:
            need(isinstance(x,dict) and x.get("name")==n and isinstance(x.get("id"),int) and isinstance(x.get("vulnerable_versions"),str) and bool(x["vulnerable_versions"].strip()) and isinstance(x.get("url"),str) and isinstance(x.get("title"),str) and isinstance(x.get("severity"),str),"ADVISORY_ITEM")
            row={k:x.get(k) for k in ("id","name","title","url","severity","vulnerable_versions","cwe","cvss")}
            row["package"]=n;row["matching_versions"]=[v for v in payload[n] if satisfies(version(v),x["vulnerable_versions"])]
            matches.append(row)
    R["advisories"]=matches;R["advisory_response_sha256"]=h
    R["advisory_status"]="MATCHES_REVIEW_REQUIRED" if any(x["matching_versions"] for x in matches) else "NO_MATCHES_RETURNED_NOT_CLEARANCE"
    R["status"]="A1_REVIEW_REQUIRED"
if __name__=="__main__" and len(sys.argv)==6 and sys.argv[1]=="--owned-fetch":
    result=owned(sys.argv[2],sys.argv[3],int(sys.argv[4]),json.loads(sys.stdin.buffer.read(65536)),sys.argv[5])
    print(json.dumps(result,separators=(",",":")),flush=True);sys.exit(0 if result["ok"] else 1)
if __name__=="__main__":
    try:main()
    except Hold as e:R["error"]=str(e)
    except Exception as e:R["error"]="UNEXPECTED_"+type(e).__name__
    finally:
        R["elapsed_seconds"]=round(time.monotonic()-START,6)
        print("LAP_D147_A1_RECEIPT "+json.dumps(R,separators=(",",":")),flush=True)
    sys.exit(0 if R["status"]=="A1_REVIEW_REQUIRED" else 1)
