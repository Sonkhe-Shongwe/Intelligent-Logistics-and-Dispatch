"""D-154 exact nested labels and bounded inert diagnostics; no metadata/advisory replay."""
import os,sys,json,re,hashlib,base64,ssl,http.client,urllib.parse,subprocess,time,copy,posixpath
import run_d152 as old
from run_d152 import Hold,need,canon,sha,strict,verify_hash,inflate,inspect_tar,manifest,classify_path,notice_review,safe_name
OP="LAP-P011-D154-PROVENANCE-20261201"
BRANCH="qa/p0-11-map-d154-20261201"
START=time.monotonic()
M=1024*1024
def load(name,cap=2*M):
    with open(os.path.join(os.path.dirname(__file__),name),"rb") as f:
        b=f.read(cap+1);need(len(b)<=cap,"FIXTURE_CAP");return strict(b)
S=load("d153_scope.json");T=load("d154_scope.json");C=S["caps"];N=old.N
NESTED={x["raw_label"]:x for x in T["exact_nested_labels"]}
P={n["name"]:n for n in N}
R={"operation_id":OP,"activation_sha":os.getenv("GITHUB_SHA"),"run_id":os.getenv("GITHUB_RUN_ID"),"run_attempt":os.getenv("GITHUB_RUN_ATTEMPT"),"status":"HELD","requests":[],"metadata":[],"advisory_status":"NOT_RUN","packages":[],"stages":[],"charges":dict(T["prior_charges"]),"metadata_bytes":0,"evidence_bytes":0,"evidence_by_identity":{},"npm_invocations":0,"package_execution":0,"map_tile_requests":0,"final_clearance":False}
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

def require_runner():
    need(sys.platform=="win32" and os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and os.getenv("RUNNER_OS")=="Windows" and os.getenv("RUNNER_ARCH")=="X64" and os.getenv("GITHUB_REPOSITORY")=="Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch" and os.getenv("GITHUB_EVENT_NAME")=="push" and os.getenv("GITHUB_REF")=="refs/heads/"+BRANCH and os.getenv("GITHUB_RUN_ATTEMPT")=="1" and os.getenv("LAP_PUBLIC_PILOT")=="true" and os.getenv("LAP_D154_APPROVAL")==OP,"APPROVAL_RUNNER")
def time_gate():
    need(time.monotonic()-START<398,"CONTROLLER_CAP")
def scope_check():
    old.validate_fixture()
    need(S["graph_digest"]==old.F["graph_digest"] and S["prior"]=={"compressed":8925988,"expanded":44382208,"entries":1888},"SCOPE_PRIOR")
    need([(x["name"],x["version"]) for x in S["metadata"]]==[("@maplibre/mlt","1.3.0"),("pbf","5.2.0")],"METADATA_SCOPE")
    union={n["name"]:[n["version"]] for n in N}
    for m in S["metadata"]:
        union[m["name"]].append(m["version"]);union[m["name"]].sort()
        need(m["integrity"]!=P[m["name"]]["integrity"] and m["url"]=="https://registry.npmjs.org/"+urllib.parse.quote(m["name"],safe="")+"/"+m["version"],"OLDER_PIN")
        need(all(k in P and satisfies(version(P[k]["version"]),v) for k,v in m["dependencies"].items()),"OLDER_EDGE")
    need(union==S["advisory"]["body"] and len(union)==28 and sum(map(len,union.values()))==30,"UNION30")
    need([(a["name"],a["version"]) for a in S["archive_order"]]==[("maplibre-gl","6.20.0"),("@maplibre/maplibre-gl-style-spec","26.11.0")],"ARCHIVE_SCOPE")
    for a in S["archive_order"]:need(a["sha512"]==P[a["name"]]["integrity"] and a["url"]==P[a["name"]]["tarball_metadata_only"],"ARCHIVE_PIN")
    need(C["compressed_total"]==64*M and C["expanded_total"]==128*M and C["entries_total"]==15000 and C["evidence_total"]==2*M and C["evidence_per_package"]==512*1024,"CAP_BIND")
def bind_history():
    snap=copy.deepcopy(old.R)
    try:old.bind_prior();old.bind_d150();old.bind_d151()
    finally:old.R.clear();old.R.update(snap)
    p=load("prior_d152.json",4*M);d=p["receipt"]
    need(p["run_id"]==46566957055 and p["run_conclusion"]=="success" and p["disarm_sha"]=="f920e8516cce5d812c1975106a981b0279052ed5" and d["conservative_cumulative"]==S["prior"] and len(p["packages"])==17 and len(d["prior_packages"])==11,"D152_BIND")
    for i,x in enumerate(p["packages"]):
        n=N[i+11];r=x["record"];s=x["summary"]
        need(r["name"]==n["name"] and r["version"]==n["version"] and r["sha512"]==n["integrity"] and sha(canon(r))==s["sha256"] and len(canon(r))==s["bytes"],"D152_RECORD")
    c3=load("prior_a2a_c3.json");c4=load("prior_d149_c4.json",4*M)
    prior=c3["reused_packages"]+c3["packages"]+c4["chunk_reconstruction"]["records"]+[x["record"] for x in p["packages"]]
    need(len(prior)==28 and all(x["name"]==n["name"] and x["version"]==n["version"] and x["sha512"]==n["integrity"] for x,n in zip(prior,N)),"HISTORY_28")
    return {x["name"]:x for x in prior}
def request_spec(i):
    need(type(i) is int and i in (3,4),"REQUEST_SCOPE")
    return "GET",S["archive_order"][i-3]["url"],None,C["compressed_each"]
def owned(i,cap):
    require_runner()
    method,url,payload,maxcap=request_spec(i);need(0<cap<=maxcap,"REQUEST_CAP")
    u=urllib.parse.urlsplit(url);need(u.scheme=="https" and u.netloc=="registry.npmjs.org" and not u.query and not u.fragment,"REQUEST_HOST")
    row={"index":i,"method":method,"url":url,"bytes":0};out={"ok":False,"row":row}
    conn=http.client.HTTPSConnection(u.hostname,timeout=19,context=ssl.create_default_context())
    try:
        headers={"Accept":"application/json" if i<3 else "application/octet-stream","Accept-Encoding":"identity","User-Agent":"LaPioche-D154/1","Connection":"close"}
        if method=="POST":headers["Content-Type"]="application/json"
        conn.request(method,u.path,body=canon(payload) if payload is not None else None,headers=headers)
        resp=conn.getresponse();row["status"]=resp.status;h={k.lower():v for k,v in resp.getheaders()}
        for k in ("content-length","content-range","content-encoding","content-type","transfer-encoding"):
            need(sum(a.lower()==k for a,v in resp.getheaders())<=1,"DUPLICATE_HEADER")
        need(resp.status==200 and "content-range" not in h,"HTTP_STATUS")
        need(h.get("content-encoding","identity").lower()=="identity" and not ("content-length" in h and "transfer-encoding" in h),"FRAMING")
        need(h.get("transfer-encoding","chunked").lower()=="chunked","TRANSFER_ENCODING")
        ct=h.get("content-type","").split(";")[0].strip().lower();row["content_type"]=ct
        need(ct in ("application/json","application/vnd.npm.install-v1+json") or (i==2 and ct=="") if i<3 else ct in ("application/octet-stream","application/gzip","application/x-gzip","application/x-tar"),"CONTENT_TYPE")
        cl=h.get("content-length");row["content_length"]=cl
        need(cl is None or (cl.isdigit() and int(cl)<=cap),"CONTENT_LENGTH")
        data=bytearray()
        while True:
            left=cap-len(data)
            if not left:need(resp.length==0 or resp.isclosed(),"BYTE_CAP");break
            b=resp.read1(min(65536,left))
            if not b:break
            data.extend(b);row["bytes"]=len(data)
        need(bool(data) and (cl is None or len(data)==int(cl)),"BODY_LENGTH")
        row["sha256"]=sha(data);out.update(ok=True,data=base64.b64encode(data).decode("ascii"))
    except Hold as e:out["error"]=str(e)
    except Exception as e:out["error"]="FETCH_"+type(e).__name__
    finally:conn.close()
    return out
def stage_gate(i):
    need(i in (3,4) and i==len(R["requests"])+3,"REQUEST_ORDER")
    if i>=3:need(len(R["metadata"])==2 and R["advisory_status"]=="NO_MATCHES_RETURNED_NOT_CLEARANCE" and len(R["packages"])==i-3 and not R.get("diagnostic_hold"),"ARCHIVE_GATE")
def fetch(i):
    stage_gate(i);time_gate();method,url,payload,limit=request_spec(i)
    cap=min(limit,(C["metadata_total"]-R["metadata_bytes"]) if i<3 else (C["compressed_total"]-R["charges"]["compressed"]))
    need(cap>0,"REQUEST_CAP")
    row={"index":i,"method":method,"url":url,"bytes":0};R["requests"].append(row)
    key="metadata_bytes" if i<3 else "compressed"
    charge=R if i<3 else R["charges"]
    try:
        p=subprocess.run([sys.executable,"-B",__file__,"--owned",str(i),str(cap)],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=min(20,400-(time.monotonic()-START)),check=False)
        need(len(p.stdout)<=4*((cap+2)//3)+8192,"CHILD_OUTPUT_CAP")
        d=strict(p.stdout);q=d["row"];need(q["index"]==i and q["url"]==url and q["method"]==method and type(q["bytes"]) is int and 0<=q["bytes"]<=cap,"CHILD_RECEIPT");row.update(q)
        need(p.returncode==0 and d.get("ok") is True,d.get("error","FETCH_CHILD"))
        b=base64.b64decode(d["data"],validate=True);need(len(b)==q["bytes"] and sha(b)==q["sha256"],"BODY_HASH")
    except Exception:
        charge[key]+=cap;row["conservative_charge"]=cap;raise
    charge[key]+=len(b);return b
def meta_check(p,m):
    need(isinstance(p,dict) and p.get("name")==m["name"] and p.get("version")==m["version"],"METADATA_IDENTITY")
    d=p.get("dist");need(isinstance(d,dict) and d.get("integrity")==m["integrity"] and d.get("tarball")==m["expected_tarball"],"METADATA_PIN")
    need(p.get("license")==m["licence"] and (p.get("dependencies") or {})==m["dependencies"],"METADATA_LICENCE_OR_GRAPH")
    for k in ("optionalDependencies","peerDependencies","peerDependenciesMeta"):need(p.get(k) in (None,{}),"METADATA_OPTIONAL_OR_PEER")
    need(not any(p.get(k) for k in ("deprecated","bundleDependencies","bundledDependencies","os","cpu","libc")),"METADATA_RESTRICTION")
    for k in ("scripts","engines"):
        v=p.get(k) or {};need(isinstance(v,dict) and all(isinstance(a,str) and isinstance(b,str) and len(b)<=4096 for a,b in v.items()),"METADATA_FIELD_SHAPE")
    need(not any(k in (p.get("scripts") or {}) for k in ("preinstall","install","postinstall")),"METADATA_INSTALL_SCRIPT")
    return {"name":m["name"],"version":m["version"],"integrity":m["integrity"],"licence":m["licence"],"dependencies":m["dependencies"],"scripts_sha256":sha(canon(p.get("scripts") or {})),"engines_sha256":sha(canon(p.get("engines") or {})),"script_names":sorted((p.get("scripts") or {}).keys()),"status":"METADATA_MATCH_NOT_CLEARANCE"}
def advisory_check(d):
    u=S["advisory"]["body"];need(isinstance(d,dict) and set(d)<=set(u),"ADVISORY_SHAPE")
    rows=[]
    for name,items in sorted(d.items()):
        need(isinstance(items,list) and 0<len(items)<=1024,"ADVISORY_ITEMS")
        for x in items:
            need(isinstance(x,dict) and x.get("name")==name and type(x.get("id")) is int and all(isinstance(x.get(k),str) and 0<len(x[k])<=4096 for k in ("vulnerable_versions","url","title","severity")),"ADVISORY_ITEM")
            rng=x["vulnerable_versions"];need(bool(rng.strip()),"ADVISORY_RANGE")
            rows.append({"name":name,"id":x["id"],"range":rng,"matching_versions":[v for v in u[name] if satisfies(version(v),rng)],"severity":x["severity"]})
    need(len(canon(rows))<=256*1024,"ADVISORY_EVIDENCE_CAP")
    return rows
def bounded_depth(b):
    # Pre-parse lexical nesting bound, ignoring brackets within JSON strings.
    depth=0;quoted=False;escape=False
    for c in b:
        if quoted:
            if escape:escape=False
            elif c==92:escape=True
            elif c==34:quoted=False
        elif c==34:quoted=True
        elif c in (91,123):
            depth+=1;need(depth<=32,"MAP_DEPTH")
        elif c in (93,125):
            depth-=1;need(depth>=0,"MAP_DEPTH")
    need(depth==0 and not quoted,"MAP_DEPTH")
def label(s):
    need(isinstance(s,str) and 0<len(s.encode("utf-8"))<=C["path_utf8_bytes"],"MAP_LABEL_SIZE")
    need(re.fullmatch(r"[A-Za-z0-9_@./ +~-]+",s) is not None and not s.startswith("/") and not re.match(r"^[A-Za-z]:",s),"MAP_LABEL_SHAPE")
    return s
def source_class(s,root,map_path,n,allowed):
    label(s)
    if root:label(root)
    joined=posixpath.normpath(posixpath.join(posixpath.dirname(map_path),root,s))
    need(joined.startswith("package/") and joined!="package/" and not joined.startswith("package/../"),"MAP_SOURCE_NAMESPACE")
    safe_name(joined)
    parts=joined.split("/")
    if "node_modules" not in parts:return "PACKAGE_SOURCE"
    if parts.count("node_modules")!=1:
        x=NESTED.get(s)
        need(x is not None and n["name"]=="maplibre-gl" and n["version"]=="6.20.0" and n["integrity"]==T["archive_order"][0]["sha512"] and root=="" and joined==x["canonical_label"] and x["name"] in allowed,"MAP_SOURCE_NESTED")
        return "EMBEDDED_TRANSFORMED:"+x["name"]+"@"+x["version"]
    i=parts.index("node_modules")+1;need(i<len(parts),"MAP_SOURCE_NAMESPACE")
    name="/".join(parts[i:i+2]) if parts[i].startswith("@") else parts[i]
    need(name in allowed,"MAP_UNKNOWN_IDENTITY")
    return name
def transformed_status(txt,expected):
    return "ABSENT" if txt is None else "MATCH" if sha(txt.encode("utf-8"))==expected else "MISMATCH"
def map_record(content,path,files,raw,n,allowed,known,table,counters,diagnostics=None):
    need(len(content)<=C["source_map_each"],"MAP_SIZE")
    counters["bytes"]+=len(content);need(counters["bytes"]<=C["source_map_total_per_package"],"MAP_TOTAL")
    bounded_depth(content);d=strict(content)
    need(isinstance(d,dict) and type(d.get("version")) is int and d["version"]==3 and set(d)<={"version","file","sourceRoot","sources","sourcesContent","names","mappings","ignoreList","x_google_ignoreList"},"MAP_SHAPE")
    src=d.get("sources");names=d.get("names");mapping=d.get("mappings");root=d.get("sourceRoot","")
    if root is None:root=""
    need(isinstance(src,list) and isinstance(names,list) and all(isinstance(x,str) for x in names) and isinstance(mapping,str) and re.fullmatch(r"[A-Za-z0-9+/;,]*",mapping) is not None and isinstance(root,str),"MAP_FIELDS")
    counters["sources"]+=len(src);need(counters["sources"]<=C["source_entries_per_package"],"MAP_SOURCE_COUNT")
    need(all(isinstance(x,str) for x in src),"MAP_SOURCES")
    texts=d.get("sourcesContent");need(texts is None or (isinstance(texts,list) and len(texts)==len(src) and all(x is None or isinstance(x,str) for x in texts)),"MAP_CONTENT")
    for k in ("ignoreList","x_google_ignoreList"):
        if k in d:need(isinstance(d[k],list) and all(type(x) is int and 0<=x<len(src) for x in d[k]),"MAP_IGNORE")
    generated=path[:-4];need(generated in files,"MAP_ORPHAN")
    if d.get("file") is not None:need(isinstance(d["file"],str) and label(d["file"])==posixpath.basename(generated),"MAP_GENERATED")
    g=raw[slice(*files[generated])]
    refs=re.findall(rb"(?m)(?://[#@]|/\*[#@])\s*sourceMappingURL=([^\s*]+)",g)
    need(refs==[posixpath.basename(path).encode("utf-8")],"MAP_REFERENCE")
    rows=[]
    if diagnostics is not None and n["name"]=="maplibre-gl" and path==T["matched_label"]["map_path"]:
        k=T["matched_label"]["source_index"];need(len(src)>k and sha(src[k].encode("utf-8"))==T["matched_label"]["sha256"],"D153_LABEL_BIND")
    if root:label(root)
    for i,s in enumerate(src):
        time_gate()
        try:cls=source_class(s,root,path,n,allowed)
        except Hold as e:
            reason=str(e)
            R["map_hold"]={"map_path":path,"source_index":i,"label_sha256":sha(s.encode("utf-8")),"reason":reason}
            if diagnostics is None or reason not in ("MAP_SOURCE_NESTED","MAP_UNKNOWN_IDENTITY","MAP_SOURCE_NAMESPACE","MAP_LABEL_SHAPE","UNSAFE_PATH"):raise
            diagnostics.append({**R["map_hold"],"node_modules_segments":s.split("/").count("node_modules")})
            rows.append([sha(s.encode("utf-8")),"HELD:"+reason,None])
            continue
        txt=texts[i] if texts is not None else None
        k=None
        if txt is not None:
            b=txt.encode("utf-8");k=sha(b)+":"+str(len(b))
            if k not in table:table[k]={"sha256":sha(b),"bytes":len(b),"matches":known.get(sha(b),[])}
        if cls.startswith("EMBEDDED_TRANSFORMED:"):
            x=NESTED[s];status=transformed_status(txt,x["transformed_sha256"])
            cls+=":"+status
            if status!="MATCH" and diagnostics is not None:
                diagnostics.append({"map_path":path,"source_index":i,"label_sha256":sha(s.encode("utf-8")),"reason":"TRANSFORMED_CONTENT_"+status,"known_identity":x["name"]+"@"+x["version"]})
        rows.append([sha(s.encode("utf-8")),cls,k])
    return {"path":path,"generated":generated,"sha256":sha(content),"root_sha256":sha(root.encode()),"mappings_sha256":sha(mapping.encode()),"names_sha256":sha(canon(names)),"source_count":len(src),"sources":rows}
def emit(ident,phase,data):
    b=canon({"identity":ident,"phase":phase,"data":data});used=R["evidence_by_identity"].get(ident,0)
    need(used+len(b)<=C["evidence_per_package"] and R["evidence_bytes"]+len(b)<=C["evidence_total"],"EVIDENCE_CAP")
    h=sha(b);chunks=[b[i:i+C["chunk_bytes"]] for i in range(0,len(b),C["chunk_bytes"])]
    for i,c in enumerate(chunks):print("LAP_D154_CHUNK "+json.dumps({"identity":ident,"phase":phase,"index":i,"total":len(chunks),"sha256":h,"base64":base64.b64encode(c).decode()},separators=(",",":")),flush=True)
    row={"identity":ident,"phase":phase,"sha256":h,"bytes":len(b),"chunks":len(chunks)}
    R["evidence_by_identity"][ident]=used+len(b);R["evidence_bytes"]+=len(b);R["stages"].append(row);return row
def archive(data,a,history):
    n=P[a["name"]];ident=n["name"]+"@"+n["version"];prior=history[n["name"]]
    R["phase"]="integrity";verify_hash(data,a["sha512"]);need(len(data)==a["compressed"],"ARCHIVE_LENGTH")
    cap=min(C["expanded_each"],C["expanded_total"]-R["charges"]["expanded"]);ecap=min(C["entries_each"],C["entries_total"]-R["charges"]["entries"]);need(cap>0 and ecap>0,"ARCHIVE_REMAINING_CAP")
    R["phase"]="inflate"
    try:raw=inflate(data,cap)
    except Exception:R["charges"]["expanded"]+=cap;R["charges"]["entries"]+=ecap;raise
    R["charges"]["expanded"]+=len(raw)
    R["phase"]="tar"
    try:files,count=inspect_tar(raw,ecap)
    except Exception:R["charges"]["entries"]+=min(ecap,len(raw)//512);raise
    R["charges"]["entries"]+=count;need(len(raw)==a["expanded"] and count==a["entries"],"ARCHIVE_SHAPE")
    p=manifest(raw,files,n);need(sha(raw[slice(*files["package/package.json"])])==a["manifest_sha256"],"MANIFEST_HASH")
    R["phase"]="inventory"
    inv=[];notices=[];bundles=[];known={}
    for h in history.values():
        for x in h.get("standalone_js",[]):known.setdefault(x["sha256"],[]).append(h["name"]+"@"+h["version"]+":"+x["path"])
    for path,(x,y) in sorted(files.items()):
        time_gate();content=raw[x:y];digest=sha(content);inv.append([path,y-x,digest])
        try:q=classify_path(path,content,n)
        except Hold as e:R["hard_finding"]={"path":path,"sha256":digest,"reason":str(e)};raise
        if q:bundles.append(q)
        if re.search(r"(?i)^(licen[cs]e|copying|notice|copyright|third[-_ ]?party)",path.rsplit("/",1)[-1]):
            need(len(content)<=M,"NOTICE_SIZE");t=content.decode("utf-8","strict")
            need(not re.search(r"(?i)\b(?:no inspection|inspection (?:is )?prohibited|no reverse engineering|reverse engineering (?:is )?prohibited)\b",t),"INSPECTION_RESTRICTION")
            markers=[k for k,pat in [("MIT","permission is hereby granted"),("BSD","redistribution and use in source and binary forms"),("ISC","permission to use, copy, modify"),("Apache-2.0","apache license"),("copyright","copyright")] if re.search(pat,t,re.I)]
            notices.append({"path":path,"bytes":len(content),"sha256":digest,"markers":markers})
    need(sha(canon(inv))==prior["inventory_sha256"],"INVENTORY_HASH")
    actual={x[0]:x[2] for x in inv}
    if n["name"]=="maplibre-gl":need([x for x in inv if x[0].endswith(".map")]==T["map_inventory"],"D153_MAP_INVENTORY")
    for x in prior["notices"]+prior["dist_worker_inventory"]+prior["bundled_binary_flags"]:need(actual.get(x["path"])==x["sha256"],"HISTORICAL_FILE_HASH")
    need({x["path"] for x in bundles}=={x["path"] for x in prior["bundled_binary_flags"]},"BUNDLE_SET")
    notice_link={"source_status":"PRIOR_PUBLISHER_NOTICE_REVIEW_NOT_ARCHIVE_BOUND","source_commit":"a0f70ce3c9fd8cb8371cf0d7c15cd7c375d9c","blob":"6669db787d1d39df082fce7223f48d5be67e5842","limitation":"Current source ref retrieval unavailable; earlier ISC/BSD-MIT discrepancy retained."}
    if n["name"]=="maplibre-gl":
        need(actual.get("package/LICENSE.txt")=="ee5fc05a0677eaf69601d2c7db0d9ecd6cc27c3abc1d0733bc9ed34707cf8ef2","PUBLISHER_NOTICE_HASH")
        notice_link={"source_status":"EXACT_PUBLISHER_NOTICE_SHA256_MATCH","source_commit":"0a5b073a639c4b2855901c1ba8e0bb351d768243","blob":"1e8acbb54fa7baddc844377507cc5a79353174fb","sha256":actual["package/LICENSE.txt"]}
    direct=old.direct_entrypoints(p,files,n,count,[],False)
    emit(ident,"inventory",{"inventory":inv,"inventory_sha256":sha(canon(inv)),"magic_checked_entries":count,"notices":notices,"publisher_notice":notice_link,"notice_status":notice_review(n["license"],notices),"bundle":bundles,"direct_entrypoints":direct,"manifest_sha256":a["manifest_sha256"],"static_safety":"BOUNDED_SCAN_NO_HARD_FINDING"})
    R["phase"]="source_maps";table={};maps=[];diagnostics=[];counters={"bytes":0,"sources":0};allowed=set(n["dependencies"])
    # Include only transitively declared frozen identities.
    queue=list(allowed)
    while queue:
        for dep in P[queue.pop()]["dependencies"]:
            if dep not in allowed:allowed.add(dep);queue.append(dep)
    for path in sorted(files):
        time_gate()
        if path.endswith(".map"):
            R["current_map"]=path
            try:maps.append(map_record(raw[slice(*files[path])],path,files,raw,n,allowed,known,table,counters,diagnostics))
            except Hold as e:
                if str(e) not in ("MAP_ORPHAN","MAP_REFERENCE","MAP_GENERATED"):raise
                diagnostics.append({"map_path":path,"reason":str(e)})
        elif re.search(r"\.(js|mjs|cjs|css|ts)$",path):
            refs=re.findall(rb"(?m)(?://[#@]|/\*[#@])\s*sourceMappingURL=([^\s*]+)",raw[slice(*files[path])])
            if refs and not (refs==[posixpath.basename(path).encode()+b".map"] and path+".map" in files):diagnostics.append({"generated":path,"reason":"MAP_REFERENCE"})
    keys=sorted(table);idx={k:i for i,k in enumerate(keys)}
    for m in maps:m["sources"]=[[x[0],x[1],idx[x[2]] if x[2] is not None else None] for x in m["sources"]]
    R.pop("current_map",None)
    label_keys=sorted({(x[0],x[1]) for m in maps for x in m["sources"]});li={x:i for i,x in enumerate(label_keys)}
    for m in maps:m["sources"]=[[li[(x[0],x[1])],x[2]] for x in m["sources"]]
    result={"maps":maps,"label_table":label_keys,"source_table":[table[k] for k in keys],"counts":counters,"diagnostics":diagnostics,"manifest_verified":True,"integrity_verified":True,"disposition":"HELD" if diagnostics else "REVIEW_REQUIRED"}
    record=emit(ident,"provenance",result)
    if diagnostics:
        R["diagnostic_hold"]={"count":len(diagnostics),"reasons":sorted(set(x["reason"] for x in diagnostics)),"record":record}
        raise Hold("MAP_DIAGNOSTIC_HOLD")
    return record
def tests():
    snap=copy.deepcopy(R);lsnap=copy.deepcopy(old.R);names=[]
    def reject(name,fn,expected):
        try:fn()
        except Hold as e:need(str(e)==expected,"TEST_WRONG_"+name+"_"+str(e));names.append(name);return
        raise Hold("TEST_ACCEPTED_"+name)
    try:
        old.selftest();g=old.geo_tests();i=old.integrated_tests()
        inherited=len(old.R["selftests"])+len(g)+len(i)
        scope_check()
        for v,r,e in [("1.3.0","<1.4.0",True),("1.4.0","<1.4.0",False),("5.2.0","5.2.0",True),("5.2.1","5.2.0",False),("0.2.9","^0.2.3",True),("2.4.0","1.0 - 2.3",False)]:need(satisfies(version(v),r)==e,"RANGE_TEST")
        names.append("multi_version_ranges")
        reject("unsupported_range",lambda:satisfies(version("1.3.0"),"git+https://x"),"UNSUPPORTED_RANGE:git+https://x")
        m=S["metadata"][0];p={"name":m["name"],"version":m["version"],"dist":{"integrity":m["integrity"],"tarball":m["expected_tarball"]},"license":m["licence"],"dependencies":m["dependencies"]}
        meta_check(p,m);names.append("metadata_positive")
        reject("metadata_pin",lambda:meta_check({**p,"dist":{}},m),"METADATA_PIN")
        reject("metadata_graph",lambda:meta_check({**p,"dependencies":{"x":"1"}},m),"METADATA_LICENCE_OR_GRAPH")
        reject("metadata_install",lambda:meta_check({**p,"scripts":{"install":"x"}},m),"METADATA_INSTALL_SCRIPT")
        ad={"@maplibre/mlt":[{"name":"@maplibre/mlt","id":1,"vulnerable_versions":"<1.4.0","url":"https://example.invalid","title":"fixture","severity":"high"}]}
        need(advisory_check(ad)[0]["matching_versions"]==["1.3.0"] and advisory_check({})==[],"ADVISORY_TEST");names.append("advisory_both_versions")
        reject("advisory_unknown",lambda:advisory_check({"unknown":[]}),"ADVISORY_SHAPE")
        reject("advisory_malformed",lambda:advisory_check({"pbf":[{}]}),"ADVISORY_ITEM")
        reject("stage_stop",lambda:stage_gate(3),"ARCHIVE_GATE")
        n=P["maplibre-gl"];path="package/dist/a.js.map";raw=b"//# sourceMappingURL=a.js.map";files={"package/dist/a.js":(0,len(raw))}
        d={"version":3,"sources":["../src/a.ts","../node_modules/pbf/index.js"],"sourcesContent":["x",None],"names":[],"mappings":"AAAA"}
        def scan(d=d,f=files,g=raw):return map_record(canon(d),path,f,g,n,{"pbf"},{sha(b"x"):["fixture"]},{},{"bytes":0,"sources":0})
        q=scan();need(q["source_count"]==2 and q["sources"][0][2]==sha(b"x")+":1" and q["sources"][1][2] is None,"MAP_TEST");names.append("map_contents")
        need(scan({k:v for k,v in d.items() if k!="sourcesContent"})["sources"][0][2] is None,"MAP_ABSENT");names.append("map_absent")
        reject("map_version",lambda:scan({**d,"version":2}),"MAP_SHAPE")
        reject("map_sections",lambda:scan({**d,"sections":[]}),"MAP_SHAPE")
        reject("map_bad_label",lambda:scan({**d,"sources":["https://x","a"]}),"MAP_LABEL_SHAPE")
        reject("map_escape",lambda:scan({**d,"sources":["../../../x","a"]}),"MAP_SOURCE_NAMESPACE")
        reject("map_unknown",lambda:scan({**d,"sources":["../node_modules/unknown/x","a"]}),"MAP_UNKNOWN_IDENTITY")
        reject("map_orphan",lambda:scan(f={}),"MAP_ORPHAN")
        reject("map_ref",lambda:scan(g=b"no reference"),"MAP_REFERENCE")
        reject("map_content",lambda:scan({**d,"sourcesContent":[]}),"MAP_CONTENT")
        reject("map_depth",lambda:bounded_depth(b"["*33+b"]"*33),"MAP_DEPTH")
        reject("duplicate_json",lambda:strict(b'{"x":1,"x":2}'),"DUPLICATE_JSON_KEY")
        reject("source_label_cap",lambda:label("a"*513),"MAP_LABEL_SIZE")
        reject("map_bytes",lambda:map_record(b"x"*(C["source_map_each"]+1),path,files,raw,n,set(),{}, {},{"bytes":0,"sources":0}),"MAP_SIZE")
        reject("map_total",lambda:map_record(canon(d),path,files,raw,n,set(),{}, {},{"bytes":C["source_map_total_per_package"],"sources":0}),"MAP_TOTAL")
        reject("source_count",lambda:map_record(canon(d),path,files,raw,n,set(),{}, {},{"bytes":0,"sources":C["source_entries_per_package"]}),"MAP_SOURCE_COUNT")
        R["evidence_bytes"]=C["evidence_total"];reject("evidence_cap",lambda:emit("fixture","test",{}),"EVIDENCE_CAP")

        need(len(NESTED)==4 and sha(T["matched_label"]["raw_label"].encode())==T["matched_label"]["sha256"],"LABEL_HASH_TEST");names.append("recovered_label_hash")
        for x in NESTED.values():
            need(source_class(x["raw_label"],"",path,n,set(P))=="EMBEDDED_TRANSFORMED:"+x["name"]+"@"+x["version"],"EXACT_NESTED_TEST")
            names.append("nested_"+x["name"])
        x=T["matched_label"];s=x["raw_label"]
        for tag,lab in [("parent",s.replace("maplibre-gl-style-spec","other")),("child",s.replace("unitbezier","unknown")),("leaf",s.replace("index.mjs","other.mjs")),("extra",s.replace("index.mjs","node_modules/x/index.mjs"))]:
            reject("nested_"+tag,lambda lab=lab:source_class(lab,"",path,n,set(P)),"MAP_SOURCE_NESTED")
        reject("nested_wrong_pin",lambda:source_class(s,"",path,{**n,"integrity":"wrong"},set(P)),"MAP_SOURCE_NESTED")
        reject("nested_wrong_version",lambda:source_class(s,"",path,{**n,"version":"wrong"},set(P)),"MAP_SOURCE_NESTED")
        reject("nested_root",lambda:source_class(s,".",path,n,set(P)),"MAP_SOURCE_NESTED")
        diag=[];m={**d,"sources":[s,"../node_modules/unknown/x","../node_modules/unknown/y"],"sourcesContent":[None,"a","b"]}
        row=map_record(canon(m),path,files,raw,n,set(P),{}, {},{"bytes":0,"sources":0},diag)
        need(len(diag)==3 and row["source_count"]==3 and row["sources"][0][1].endswith(":ABSENT"),"DIAGNOSTIC_ALL");names.append("comprehensive_diagnostic")
        need(transformed_status("fixture",sha(b"fixture"))=="MATCH" and transformed_status(None,sha(b"fixture"))=="ABSENT" and transformed_status("wrong",sha(b"fixture"))=="MISMATCH","TRANSFORMED_STATUS");names.append("transformed_status_three_cases")
        reject("recovered_index_mismatch",lambda:map_record(canon(d),T["matched_label"]["map_path"],{"package/dist/maplibre-gl-dev.mjs":(0,len(b"//# sourceMappingURL=maplibre-gl-dev.mjs.map"))},b"//# sourceMappingURL=maplibre-gl-dev.mjs.map",n,set(P),{}, {},{"bytes":0,"sources":0},[]),"D153_LABEL_BIND")
        diag=[];row=map_record(canon({**d,"sources":[s],"sourcesContent":["wrong"]}),path,files,raw,n,set(P),{}, {},{"bytes":0,"sources":0},diag)
        need(diag[0]["reason"]=="TRANSFORMED_CONTENT_MISMATCH","TRANSFORMED_TEST");names.append("transformed_mismatch")
        R["metadata"]=[{},{}];R["advisory_status"]="NO_MATCHES_RETURNED_NOT_CLEARANCE";R["requests"]=[{}];R["packages"]=[{}];R["diagnostic_hold"]={"count":1}
        reject("diagnostic_blocks_second",lambda:stage_gate(4),"ARCHIVE_GATE")
        for i in (0,1,2,5):reject("forbidden_request_"+str(i),lambda i=i:request_spec(i),"REQUEST_SCOPE")
        # Simulate chunk reassembly and prove corruption/reordering detectable.
        import io,contextlib
        R["evidence_bytes"]=0;R["evidence_by_identity"]={};R["stages"]=[]
        out=io.StringIO()
        with contextlib.redirect_stdout(out):r=emit("fixture","test",{"x":"x"*24000})
        chunks=[json.loads(l.split(" ",1)[1]) for l in out.getvalue().splitlines()]
        def reconstruct(ch):
            need(len(ch)==r["chunks"] and all(x["index"]==i and x["total"]==r["chunks"] and x["sha256"]==r["sha256"] for i,x in enumerate(ch)),"CHUNK_BIND")
            b=b"".join(base64.b64decode(x["base64"],validate=True) for x in ch);need(len(b)==r["bytes"] and sha(b)==r["sha256"],"CHUNK_HASH");return b
        need(strict(reconstruct(chunks))["data"]["x"]=="x"*24000,"CHUNK_ROUNDTRIP");names.append("chunk_roundtrip")
        reject("chunk_order",lambda:reconstruct(chunks[::-1]),"CHUNK_BIND")
        reject("chunk_missing",lambda:reconstruct(chunks[:-1]),"CHUNK_BIND")
        reject("chunk_duplicate",lambda:reconstruct([chunks[0]]+chunks[:-1]),"CHUNK_BIND")
        bad=copy.deepcopy(chunks);bad[0]["base64"]=base64.b64encode(b"corrupt").decode();reject("chunk_corrupt",lambda:reconstruct(bad),"CHUNK_HASH")
    finally:
        R.clear();R.update(snap);old.R.clear();old.R.update(lsnap)
    need(R==snap and old.R==lsnap and not R["requests"] and "hard_finding" not in R and "map_hold" not in R,"STATE_ISOLATION")
    names.append("state_isolation")
    return {"inherited":inherited,"new":names}

def bind_d153(history):
    p=load("prior_d153.json",2*M);d=p["receipt"]
    need(p["run_id"]==T["prior_run"]==46597138674 and p["disarm_sha"]==T["prior_disarm"] and p["run_conclusion"]=="failure" and d["error"]=="MAP_SOURCE_NESTED" and d["charges"]==T["prior_charges"],"D153_BIND")
    need(len(d["requests"])==4 and len(d["metadata"])==2 and d["advisories"]==[] and d["advisory_status"]=="NO_MATCHES_RETURNED_NOT_CLEARANCE" and d["advisory_response_sha256"]==sha(b"{}") and T["metadata_replay"]==T["advisory_replay"]==0,"D153_ADVISORY_BIND")
    for x,m in zip(d["metadata"],S["metadata"]):need(x["name"]==m["name"] and x["version"]==m["version"] and x["integrity"]==m["integrity"] and x["licence"]==m["licence"] and x["dependencies"]==m["dependencies"],"D153_META_BIND")
    a=p["stages"][0];need(sha(canon(a["record"]))==a["summary"]["sha256"] and len(canon(a["record"]))==a["summary"]["bytes"] and a["record"]["data"]["inventory_sha256"]==history["maplibre-gl"]["inventory_sha256"],"D153_INVENTORY_BIND")
    need([x for x in a["record"]["data"]["inventory"] if x[0].endswith(".map")]==T["map_inventory"] and d["map_hold"]["label_sha256"]==sha(T["matched_label"]["raw_label"].encode())==T["matched_label"]["sha256"],"D153_MAP_BIND")
    flags={x["path"]:x["sha256"] for x in history["@maplibre/maplibre-gl-style-spec"]["bundled_binary_flags"]}
    need(T["archive_order"]==S["archive_order"] and T["caps"]==S["caps"] and len(NESTED)==4 and T["graph_digest"]==S["graph_digest"],"D154_SCOPE")
    need(all(T["expected_both"][k]==T["prior_charges"][k]+sum(x[k] for x in T["archive_order"]) and T["expected_both"][k]<=C[k+"_total"] for k in ("compressed","expanded","entries")),"D154_BUDGET")
    for x in NESTED.values():
        n=P[x["name"]];need(x["version"]==n["version"] and x["integrity"]==n["integrity"] and x["name"] in P["@maplibre/maplibre-gl-style-spec"]["dependencies"] and flags[x["style_archive_path"]]==x["transformed_sha256"] and flags[x["style_archive_path"]+".map"]==x["associated_map_sha256"],"NESTED_BIND")
    return d

def main():
    require_runner();R["phase"]="offline";R["selftests"]=tests();history=bind_history();R["prior_records"]=len(history)
    d=bind_d153(history);R["metadata"]=d["metadata"];R["advisory_status"]=d["advisory_status"];R["advisory_response_sha256"]=d["advisory_response_sha256"];R["advisories"]=d["advisories"];R["reused_metadata_advisory_run"]=46597138674
    for i,a in enumerate(S["archive_order"],3):
        R["phase"]="archive_fetch";R["current_package"]=a["name"];b=fetch(i);r=archive(b,a,history);R["packages"].append(r)
    R["status"]="PROVENANCE_COLLECTED_REVIEW_REQUIRED"
if __name__=="__main__":
    if len(sys.argv)==4 and sys.argv[1]=="--owned":
        q=owned(int(sys.argv[2]),int(sys.argv[3]));print(json.dumps(q,separators=(",",":")),flush=True);sys.exit(0 if q["ok"] else 1)
    if sys.argv[1:]==["--selftest"]:
        print(json.dumps(tests(),separators=(",",":")));bind_d153(bind_history());sys.exit(0)
    try:main()
    except Hold as e:R["error"]=str(e)
    except Exception as e:R["error"]="UNEXPECTED_"+type(e).__name__
    finally:
        R["elapsed_seconds"]=round(time.monotonic()-START,6);R["cleanup"]=True
        print("LAP_D154_RECEIPT "+json.dumps(R,separators=(",",":")),flush=True)
    sys.exit(0 if R["status"]=="PROVENANCE_COLLECTED_REVIEW_REQUIRED" else 1)
