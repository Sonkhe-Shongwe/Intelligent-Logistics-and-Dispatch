"""Fixed D-158 interactive adapter. No manifest-supplied command or raw receipt publication."""
import hashlib,json,math,os,pathlib,re,shutil,subprocess,sys
import workspace as w

HEX64=re.compile(r"[0-9a-f]{64}\Z")
HOST="https://tiles.openfreemap.org"
RAW_NAME="S2_D158_BROWSER_04_RECEIPT.json"
RAW_V3="S2_D158_WORKSPACE_RECEIPT.json"
LEGACY_OPERATION="LAP-P011-S2-D158-BROWSER-04-20261201"

def raw_operation(task):
    if task.get("adapter") in (w.S2_V3,w.S2_V4):
        w.s2_number(task["id"])
        return task["id"]
    return LEGACY_OPERATION
VIEWS={"gauteng","national","cape","durban"}
KINDS={"list","keyboard","pointer","filter"}
ERRORS={"LOCAL_POST","POST_CAP","SESSION_DEADLINE","SESSION_SAVE_RESERVE","SPLIT_SNAPSHOT_DISABLED","SPLIT_EVIDENCE_SHAPE","SPLIT_EVIDENCE_FLAG","SPLIT_EVIDENCE_TIME","SPLIT_EVIDENCE_COUNT","SPLIT_EVIDENCE_KIND","SPLIT_EVIDENCE_SEQUENCE","SPLIT_EVIDENCE_VISITS","SPLIT_EVIDENCE_VIEW","SPLIT_LOCAL_GATE","SPLIT_LOCAL_ONLY","SPLIT_PHASE","SPLIT_SEQUENCE","SPLIT_SAMPLE_REWRITE","SPLIT_LOCAL_REWRITE","SPLIT_SNAPSHOT_CAP","SPLIT_ONLINE_BODY","SPLIT_ONLINE_GATE","BLOCK_STATE","RECONNECT_STATE","RECOVERY_BASELINE","RECOVERY_BLOCKED_GATE","BROWSER_RECEIPT","UNKNOWN_POST","DUPLICATE_JSON","NONFINITE","POST_IO_ERROR","POST_REJECTED","RECOVERY_TASK_ONLY","RECOVERY_TEST","CLOCK_UNAVAILABLE","REQUEST_LIMIT_SCOPE","ARCHIVE_DEADLINE_TEST","SSLWantReadError","SSLWantWriteError","SSLError","SSLEOFError","SSLCertVerificationError","IncompleteRead","ConnectionResetError","ConnectionAbortedError","BrokenPipeError","TLS_READ_TEST","ADVISORY_HOLD","ARCHIVE_IDENTITY","ARCHIVE_SHAPE","ARCHIVE_INVENTORY","ASSET_IDENTITY","NATIVE_PAYLOAD","SHA512_MISMATCH","EXPANDED_CAP","Hold","HTTPError","URLError","TimeoutError","OSError","RuntimeError","ValueError","TypeError","KeyError","JSONDecodeError","REDIRECT_DENIED","DECLARED_CAP","WIRE_CAP","REQUEST_DEADLINE","CONTENT_LENGTH","HTTP_STATUS_OR_URL","ENCODING_HOLD","GZIP_CAP_OR_SHAPE","MIME_HOLD","STYLE_PIN_MISMATCH","TILEJSON_SHAPE","TILE_TEMPLATE","TILEJSON_COORDS","TILEJSON_BOUNDS","TILEJSON_ZOOM","TILEJSON_LAYERS","TILEJSON_ATTRIBUTION","LAYER_ID","PNG_SHAPE","PNG_DIMENSIONS","SPRITE_JSON","SPRITE_ENTRY","PBF_SHAPE","UNKNOWN_RESOURCE_PATH","PROVIDER_CAP","AGGREGATE_CAP","SESSION_DEADLINE","PROVIDER_UNAVAILABLE","REQUEST_ORIGIN_HOLD","OWNER_STOP","OWNER_INTERRUPTED","OWNER_WINDOW_REMAINS","TEMP_CLEANUP","BROWSER_EVIDENCE_INCOMPLETE","WINDOWS_PYTHON_REQUIRED","EXISTING_CHROME_REQUIRED","TEMP_DISK_MINIMUM","LOCAL_DENY_PROXY_TEST","LOCAL_DENY_PROXY_LEDGER","DUPLICATE_JSON","NONFINITE","STYLE_GATE","TILEJSON_GATE","map_error","page_error","promise_error","parity","idle_assertion","style_overlay","block","reconnect","NODE_SYNTAX","OFFLINE_TESTS","NODE_MISSING","CHILD_TIMEOUT","RAW_RECEIPT_MISSING","RAW_RECEIPT_INVALID","PRIOR_FOLDER_PRESENT","ADAPTER_EXCEPTION","UNRECOGNISED_ERROR","PROXY_CLEANUP","EVIDENCE_CAP","STANDARD_TOKEN_UNAVAILABLE","TOKEN_OPEN","TOKEN_INFO_SIZE","TOKEN_INFO","TOKEN_SID","TOKEN_INTEGRITY","STANDARD_ENVIRONMENT","STANDARD_CHILD_CREATE","STANDARD_CHILD_TOKEN","STANDARD_CHILD_RESUME","STANDARD_CHILD_TIMEOUT","STANDARD_CHILD_WAIT","STANDARD_CHILD_EXIT","S2_ENTRYPOINT","TOKEN_X64_ABI","STANDARD_JOB_CREATE","STANDARD_JOB_LIMIT","STANDARD_JOB_ASSIGN","STANDARD_JOB_MEMBERSHIP","STANDARD_JOB_ACCOUNTING","STANDARD_JOB_DESCENDANTS_REMAIN","NONADMIN_REQUIRED","STYLE_NUMERIC_BOUND","STYLE_NUMERIC_TAG_COLLISION","CONTENT_NEGATIVE_TEST","S2_TASK_CHANGED","SESSION_TIMEOUT","OWNER_BROWSER_REQUIRED","LOCAL_SERVER_TEST","SPLIT_SNAPSHOT_FAILED","snapshot_failed","local_timeout","local_gate","local_action","SPLIT_LOCAL_GATE","SPLIT_ONLINE_GATE","SPLIT_EVIDENCE_SHAPE","SPLIT_EVIDENCE_FLAG","SPLIT_EVIDENCE_TIME","SPLIT_EVIDENCE_COUNT","SPLIT_EVIDENCE_KIND","SPLIT_EVIDENCE_SEQUENCE","SPLIT_EVIDENCE_VISITS","SPLIT_EVIDENCE_VIEW","SPLIT_LOCAL_ONLY","SPLIT_SNAPSHOT_DISABLED","SPLIT_PHASE","SPLIT_SEQUENCE","SPLIT_SAMPLE_REWRITE","SPLIT_LOCAL_REWRITE","SPLIT_SNAPSHOT_CAP","SPLIT_ONLINE_BODY","SPLIT_REQUIRED","SPLIT_TEST"}
def need(x,c):w.need(x,c)
def sha(x):return hashlib.sha256(x).hexdigest()
def dig(x):need(isinstance(x,str) and HEX64.fullmatch(x),"S2_HASH");return x
def boolean(x):need(type(x) is bool,"S2_BOOLEAN");return x
def integer(x,lo,hi):need(type(x) is int and lo<=x<=hi,"S2_INTEGER");return x
def num(x,lo,hi):
    need(type(x) in (int,float) and math.isfinite(x) and lo<=x<=hi,"S2_NUMBER")
    return x
def enum(x,allowed):
    need(isinstance(x,str) and x in allowed,"S2_ENUM")
    return x
def error_list(x):
    need(isinstance(x,list) and len(x)<=512,"S2_ERROR_CAP")
    return [v if isinstance(v,str) and v in ERRORS else "UNRECOGNISED_ERROR" for v in x]
def path_kind(url):
    need(isinstance(url,str) and url.startswith(HOST+"/"),"S2_PROVIDER_HOST")
    p=url[len(HOST):]
    if p=="/styles/liberty":return "style"
    if p=="/planet":return "tilejson"
    m=re.fullmatch(r"/planet/\d{8}_\d{6}_pt/(\d{1,2})/(\d{1,8})/(\d{1,8})\.pbf",p)
    if m:
        z,x,y=map(int,m.groups());need(z<=14 and x<2**z and y<2**z,"S2_TILE_COORDS");return "vector"
    m=re.fullmatch(r"/natural_earth/ne2sr/(\d{1,2})/(\d{1,8})/(\d{1,8})\.png",p)
    if m:
        z,x,y=map(int,m.groups());need(z<=6 and x<2**z and y<2**z,"S2_TILE_COORDS");return "raster"
    if re.fullmatch(r"/sprites/ofm_f384/ofm(?:@2x)?\.(json|png)",p):return "sprite"
    m=re.fullmatch(r"/fonts/Noto%20Sans%20(?:Regular|Bold|Italic)/(\d{1,5})-(\d{1,5})\.pbf",p)
    if m:
        a,b=map(int,m.groups());need(a%256==0 and b==a+255 and b<=65535,"S2_GLYPH_RANGE");return "glyph"
    raise w.Hold("S2_PROVIDER_PATH")
def req(x,provider):
    need(isinstance(x,dict),"S2_REQUEST")
    url=x.get("url")
    if provider:kind=path_kind(url)
    else:
        kind=enum(url,{"https://registry.npmjs.org/-/npm/v1/security/advisories/bulk","https://registry.npmjs.org/maplibre-gl/-/maplibre-gl-6.20.0.tgz"})
    out={"url":url,"kind":kind,"bytes":integer(x.get("bytes"),0,4194305 if provider else 16777217)}
    for k in ("sha256",):
        if k in x:out[k]=dig(x[k])
    if "status" in x:out["status"]=integer(x["status"],100,599)
    # Archive failure elapsed telemetry may slightly exceed its deadline; the child ceiling remains 900s.
    # This changes receipt capacity, not the actual request execution limit.
    if "ms" in x:out["ms"]=num(x["ms"],0,900000 if not provider and url=="https://registry.npmjs.org/maplibre-gl/-/maplibre-gl-6.20.0.tgz" else 120000)
    if "decoded_bytes" in x:out["decoded_bytes"]=integer(x["decoded_bytes"],0,4194304)
    if "mime" in x:
        out["mime"]=x["mime"] if isinstance(x["mime"],str) and x["mime"] in {"application/json","application/vnd.mapbox-vector-tile","application/x-protobuf","application/octet-stream","image/png"} else "OTHER"
    if "encoding" in x:out["encoding"]=x["encoding"] if x["encoding"] in ("identity","gzip") else "OTHER"
    if "style_variant" in x or "style_canonical_sha256" in x:
        need(provider and kind=="style" and x.get("style_canonical_sha256")=="93916cbfd913bac9416c9785a670b36a32fabbfcc58805916c47956eba48ad8b","S2_STYLE_RECEIPT")
        out["style_variant"]=enum(x.get("style_variant"),{"primary","backup_alias_normalised"})
        out["style_canonical_sha256"]=dig(x["style_canonical_sha256"])
    return out
def ids(x,cap):
    need(isinstance(x,list) and len(x)<=cap,"S2_IDS")
    return [integer(v,0,cap-1) for v in x]
def state(x):
    need(isinstance(x,dict),"S2_STATE")
    o={"view":enum(x["view"],VIEWS),"selected":None if x["selected"] is None else integer(x["selected"],0,149)}
    for k in ("online","blocked","ready","filter"):o[k]=boolean(x[k])
    for k in ("listed","expected","rendered","selection","pressed"):o[k]=ids(x[k],150)
    o["routes"]=ids(x["routes"],100)
    return o
def browser(x):
    if x is None:return None
    need(isinstance(x,dict),"S2_BROWSER")
    o={}
    c=x.get("cap",{});o["webgl2"]=boolean(c.get("webgl2"))
    # Publish no raw renderer string or full user agent.
    renderer=c.get("renderer","")
    need(isinstance(renderer,str) and len(renderer)<=180,"S2_RENDERER")
    o["renderer_class"]="software" if re.search(r"swiftshader|basic render|llvmpipe|software",renderer,re.I) else "unavailable" if renderer=="unavailable" else "other"
    ua=x.get("browser","");need(isinstance(ua,str) and len(ua)<=250,"S2_BROWSER_VERSION")
    v=re.search(r"\bChrome/([0-9]{1,4}(?:\.[0-9]{1,6}){1,3})\b",ua);o["chrome_version"]=v[1] if v else None
    vp=x["viewport"];o["viewport"]={"width":integer(vp["width"],1,16384),"height":integer(vp["height"],1,16384),"pixelRatio":num(vp["pixelRatio"],0.1,16)}
    for k in ("keyboard","pointer","blockedParity","reconnectParity","reconnected","focused","attributionVisible","blockedInteraction","staleShown"):o[k]=boolean(x[k])
    o["visible"]=enum(x["visible"],{"visible","hidden"})
    o["errors"]=error_list(x["errors"])
    need(isinstance(x["times"],list) and len(x["times"])<=100,"S2_TIMES")
    o["times"]=[num(v,0,600000) for v in x["times"]];o["measured"]=integer(x["measured"],0,100)
    need(o["measured"]==len(o["times"]),"S2_TIMES_COUNT")
    o["p95_ms"]=None if o["measured"]!=100 else sorted(o["times"])[94]
    need(o["p95_ms"]==x["p95_ms"],"S2_P95")
    vs=x["visits"];need(isinstance(vs,list) and len(vs)<=12,"S2_VISITS")
    o["visits"]=[{"view":enum(v["view"],VIEWS),"tag":enum(v["tag"],{"initial","view","reconnect"}),"ms":num(v["ms"],0,600000),"parity":None if v["parity"] is None else boolean(v["parity"]),"ownerConfirmed":boolean(v["ownerConfirmed"]),"attributionVisible":boolean(v["attributionVisible"])} for v in vs]
    aa=x["actions"];need(isinstance(aa,list) and len(aa)<=500,"S2_ACTIONS")
    o["actions"]=[{"kind":enum(v["kind"],KINDS),"view":enum(v["view"],VIEWS),"online":boolean(v["online"]),"parity":None if v["parity"] is None else boolean(v["parity"])} for v in aa]
    o["final"]=state(x["final"]);return o
# Compact, private-data-free partial evidence. Same strict contract in relay and adapter.
SPLIT_PROTOCOL="local-auto-live-manual-v1"
RECOVERY_TASK="D158-S2-WORKSPACE-09"
RECOVERY_PROTOCOL="targeted-gauteng-recovery-v1"
def expected_protocol(operation):return RECOVERY_PROTOCOL if operation==RECOVERY_TASK else SPLIT_PROTOCOL
def split_snapshot(d):
    def keys(x,ks):
        need(type(x) is dict and set(x)==set(ks),"SPLIT_EVIDENCE_SHAPE")
    def flag(x):
        need(type(x) is bool,"SPLIT_EVIDENCE_FLAG")
    def number(x):
        need(type(x) in (int,float) and math.isfinite(x) and 0<=x<=600000,"SPLIT_EVIDENCE_TIME")
    def samples(x,kinds,cap):
        need(type(x) is list and len(x)<=cap,"SPLIT_EVIDENCE_COUNT")
        for a in x:
            keys(a,("kind","ms"));need(a["kind"] in kinds,"SPLIT_EVIDENCE_KIND");number(a["ms"])
    keys(d,("sequence","phase","local","live"))
    need(type(d["sequence"]) is int and 1<=d["sequence"]<=128 and d["phase"] in ("local","online","blocked"),"SPLIT_EVIDENCE_SEQUENCE")
    a,b=d["local"],d["live"]
    keys(a,("initialParity","webgl2","complete","samples"))
    for k in ("initialParity","webgl2","complete"):flag(a[k])
    samples(a["samples"],("list","filter"),100)
    if a["complete"]:
        need(a["initialParity"] and a["webgl2"] and len(a["samples"])==100 and sorted(x["ms"] for x in a["samples"])[94]<=500 and sum(x["kind"]=="list" for x in a["samples"])==50,"SPLIT_LOCAL_GATE")
    keys(b,("samples","visits","keyboard","pointer","filterSeen","blockedParity","blockedInteraction","staleShown","reconnectParity","reconnected"))
    for k in ("keyboard","pointer","filterSeen","blockedParity","blockedInteraction","staleShown","reconnectParity","reconnected"):flag(b[k])
    samples(b["samples"],("list","filter","keyboard","pointer"),100)
    v=b["visits"];need(type(v) is list and len(v)<=12,"SPLIT_EVIDENCE_VISITS")
    for x in v:
        keys(x,("view","tag","ms","parity","ownerConfirmed","attributionVisible"))
        need(x["view"] in ("gauteng","national","cape","durban") and x["tag"] in ("initial","view","reconnect"),"SPLIT_EVIDENCE_VIEW")
        number(x["ms"]);flag(x["ownerConfirmed"]);flag(x["attributionVisible"])
        if x["parity"] is not None:flag(x["parity"])
    if d["phase"]=="local":need(not b["samples"] and not v and not any(b[k] for k in ("keyboard","pointer","filterSeen","blockedParity","blockedInteraction","staleShown","reconnectParity","reconnected")),"SPLIT_LOCAL_ONLY")
    else:need(a["complete"],"SPLIT_LOCAL_GATE")
    return d

def split_complete(d,b):
    if d is None or b is None:return False
    a,l=d["local"],d["live"]
    order=[("gauteng","initial"),("national","view"),("cape","view"),("durban","view"),("gauteng","view"),("gauteng","reconnect")]
    vs=l["visits"]
    final=b["final"];selected=[] if final["selected"] is None else [final["selected"]]
    expected=[i for i in range(150) if not final["filter"] or i%2==0]
    parity=(final["view"]=="gauteng" and final["online"] and not final["blocked"] and final["ready"] and final["expected"]==expected and final["listed"]==expected and final["rendered"]==expected and final["routes"]==list(range(100)) and final["selection"]==selected and final["pressed"]==selected and all(x in expected for x in selected))
    kinds=[x["kind"] for x in b["actions"] if x["online"] and x["view"]=="gauteng" and x["parity"] is True]
    return bool(parity and b["measured"]==len(l["samples"]) and kinds==[x["kind"] for x in l["samples"]] and any(not x["online"] and x["view"]=="gauteng" and x["parity"] is True for x in b["actions"]) and a["complete"] and d["phase"]=="online" and l["keyboard"] and l["pointer"] and l["filterSeen"] and l["blockedParity"] and l["blockedInteraction"] and l["staleShown"] and l["reconnectParity"] and l["reconnected"] and {x["kind"] for x in l["samples"]}.issuperset({"keyboard","pointer","filter"}) and [(v["view"],v["tag"]) for v in vs]==order and all(v["ownerConfirmed"] and v["attributionVisible"] and (v["view"]!="gauteng" or v["parity"] is True) for v in vs) and b["visits"]==vs and b["times"]==[x["ms"] for x in l["samples"]] and all(b[k]==l[k] for k in ("keyboard","pointer","blockedParity","blockedInteraction","staleShown","reconnectParity","reconnected")) and not b["errors"])

def recovery_complete(d,b):
    # Distinct task09 evidence only; never project prior live checks into this receipt.
    if d is None or b is None:return False
    a,l=d["local"],d["live"];v=l["visits"];f=b["final"]
    selected=[] if f["selected"] is None else [f["selected"]]
    expected=[i for i in range(150) if not f["filter"] or i%2==0]
    parity=(f["view"]=="gauteng" and f["online"] and not f["blocked"] and f["ready"] and f["expected"]==expected and f["listed"]==expected and f["rendered"]==expected and f["routes"]==list(range(100)) and f["selection"]==selected and f["pressed"]==selected and all(x in expected for x in selected))
    actions=b["actions"]
    return bool(parity and a["complete"] and d["phase"]=="online" and not l["samples"] and b["times"]==[] and b["measured"]==0 and not any(l[k] for k in ("keyboard","pointer","filterSeen")) and all(l[k] and b[k] for k in ("blockedParity","blockedInteraction","staleShown","reconnectParity","reconnected")) and not b["keyboard"] and not b["pointer"] and len(actions)==1 and actions[0]["kind"] in ("list","keyboard","pointer","filter") and actions[0]["view"]=="gauteng" and actions[0]["online"] is False and actions[0]["parity"] is True and [(x["view"],x["tag"]) for x in v]==[("gauteng","initial"),("gauteng","reconnect")] and all(x["ownerConfirmed"] and x["attributionVisible"] and x["parity"] is True for x in v) and b["visits"]==v and b["attributionVisible"] and not b["errors"])

def sanitise(raw,operation=LEGACY_OPERATION):
    need(isinstance(raw,dict) and raw.get("operation_id")==operation,"S2_RAW_ID")
    o={"status":enum(raw["status"],{"HELD","REVIEW_REQUIRED"}),"errors":error_list(raw["errors"]),"cleanup":boolean(raw["cleanup"]),"browser_mode":enum(raw["browser_mode"],{"owner_existing_browser"}),"owner_browser_confirmed":boolean(raw["owner_browser_confirmed"]),"fixture_csp":boolean(raw["fixture_csp"])}
    for k,cap in (("provider",128),("acquisition",2)):
        v=raw[k];need(isinstance(v,list) and len(v)<=cap,"S2_REQUEST_CAP");o[k]=[req(r,k=="provider") for r in v]
    o["provider_forwarded_bytes"]=integer(raw["provider_forwarded_bytes"],0,33554432)
    o["browser"]=browser(raw["browser"])
    if "split_protocol" in raw:
        protocol=expected_protocol(operation);need(raw["split_protocol"]==protocol,"SPLIT_PROTOCOL")
        o["split_protocol"]=protocol;o["split_evidence"]=None if raw.get("split_evidence") is None else split_snapshot(raw["split_evidence"])
        if "local_provider_requests" in raw:o["local_provider_requests"]=integer(raw["local_provider_requests"],0,0)
        if o["status"]=="REVIEW_REQUIRED":need(o.get("local_provider_requests")==0 and (recovery_complete if protocol==RECOVERY_PROTOCOL else split_complete)(o["split_evidence"],o["browser"]),"SPLIT_REVIEW_GATE")
    for k in ("blocked","reconnected","session_held","browser_evidence_complete","tilejson_attribution_verified"):
        if k in raw:o[k]=boolean(raw[k])
    for k,hi in (("offline_tests",1000),("advisory_identities",27),("deny_proxy_probe",403),("blocked_requests",100000)):
        if k in raw:o[k]=integer(raw[k],0,hi)
    if "session_seconds" in raw:o["session_seconds"]=num(raw["session_seconds"],0,630)
    if "tile_version" in raw:
        v=raw["tile_version"];need(isinstance(v,str) and re.fullmatch(r"\d{8}_\d{6}_pt",v),"S2_TILE_VERSION");o["tile_version"]=v
    for key,allowed in (("asset_hashes",{"LICENSE.txt","maplibre-gl.mjs","maplibre-gl-worker.mjs","maplibre-gl-shared.mjs","maplibre-gl.css"}),("local_hashes",{"/index.html","/proof.css","/proof.mjs","/maplibre-gl.mjs","/maplibre-gl-worker.mjs","/maplibre-gl-shared.mjs","/maplibre-gl.css"})):
        if key in raw:
            need(isinstance(raw[key],dict) and set(raw[key])==allowed,"S2_LOCAL_HASH_KEYS")
            o[key]={k:dig(v) for k,v in raw[key].items()}
    if raw.get("unknown_resource") is not None:
        u=raw["unknown_resource"];o["unknown_resource"]={"sha256":dig(u["sha256"]),"characters":integer(u["characters"],0,65536)}
    if o.get("split_protocol")==RECOVERY_PROTOCOL and o["status"]=="REVIEW_REQUIRED":
        need(o["cleanup"] and o["owner_browser_confirmed"] and o["fixture_csp"] and not o["errors"] and o.get("blocked") is True and o.get("reconnected") is True and o.get("browser_evidence_complete") is True and o.get("tilejson_attribution_verified") is True and o.get("session_held") is False and o.get("session_seconds",600)<600 and o["browser"]["webgl2"] and o.get("advisory_identities")==27 and len(o["acquisition"])==2,"RECOVERY_REVIEW_GATE")
        a=o["acquisition"]
        need(a[0]["url"]=="https://registry.npmjs.org/-/npm/v1/security/advisories/bulk" and a[0].get("status")==200 and a[0].get("sha256")=="44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a" and a[1]["url"]=="https://registry.npmjs.org/maplibre-gl/-/maplibre-gl-6.20.0.tgz" and a[1].get("status")==200 and a[1]["bytes"]==6560075 and a[1].get("sha256")=="6e38bea528895e64b5c9fd14971233bb863566a627b97073c0e18c567c277451" and a[1].get("ms",120001)<=120000 and bool(o.get("asset_hashes")) and bool(o.get("local_hashes")) and bool(o["provider"]) and all(x.get("status")==200 for x in o["provider"]),"RECOVERY_ACQUISITION_GATE")
    need(raw.get("proxy") is None,"S2_NO_PROCESS_PROXY")
    o["proxy"]=None
    return o
def validate_projected(o,operation=LEGACY_OPERATION):
    # Reconstruct the exact allowed projection, including public request fields, from its own schema.
    need(isinstance(o,dict),"S2_PROJECTED")
    raw={**o,"operation_id":operation}
    b=o.get("browser")
    if b is not None:
        need(b.get("renderer_class") in ("software","unavailable","other"),"S2_RENDERER_CLASS")
        if b["chrome_version"] is not None:need(isinstance(b["chrome_version"],str) and re.fullmatch(r"[0-9]{1,4}(?:\.[0-9]{1,6}){1,3}",b["chrome_version"]),"S2_CHROME_VERSION")
        raw["browser"]={**b,"cap":{"webgl2":b["webgl2"],"renderer":{"software":"software","unavailable":"unavailable","other":"other"}[b["renderer_class"]]},"browser":"Chrome/"+b["chrome_version"] if b["chrome_version"] else ""}
    need(sanitise(raw,operation)==o,"S2_PROJECTION_MISMATCH")
def validate_receipt(r,task):
    w.exact_keys(r,("schema","task_id","authority","source_sha","source_tree","runner_blob","manifest_head","kind","result","checks","proof"))
    need(r["schema"]==1 and r["task_id"]==task["id"] and r["authority"]=="D-158/D-159" and r["kind"]=="owner_local_s2" and r["result"] in ("HELD","REVIEW_REQUIRED"),"S2_RECEIPT_ID")
    for k in ("source_sha","source_tree","runner_blob"):need(r[k]==task[k],"S2_RECEIPT_SOURCE")
    w.oid(r["manifest_head"])
    c=r["checks"];w.exact_keys(c,("offline_gate","child_exit","raw_sha256","error"))
    boolean(c["offline_gate"])
    if c["child_exit"] is not None:integer(c["child_exit"],-2147483648,4294967295)
    if c["raw_sha256"] is not None:dig(c["raw_sha256"])
    if c["error"] is not None:enum(c["error"],ERRORS)
    if r["proof"] is not None:
        validate_projected(r["proof"],raw_operation(task))
        if task["adapter"]==w.S2_V4:need(r["proof"].get("split_protocol")==expected_protocol(raw_operation(task)),"SPLIT_PROTOCOL")
    if r["result"]=="REVIEW_REQUIRED":need(c["offline_gate"] and c["child_exit"]==0 and c["error"] is None and c["raw_sha256"] is not None and r["proof"] is not None and r["proof"]["status"]=="REVIEW_REQUIRED" and r["proof"]["owner_browser_confirmed"] and r["proof"]["fixture_csp"],"S2_REVIEW_GATE")
def export(repo,task,journal):
    proof=journal/"proof";proof.mkdir()
    for n in w.S2_FILES:
        path=w.S2_PREFIX+n;b=repo.file(task["source_sha"],path)
        need(w.blob(b)==task["pins"][path],"S2_EXPORT_IDENTITY");w.exclusive(proof/n,b)
    return proof
def execute(repo,task,remote,journal):
    r={"schema":1,"task_id":task["id"],"authority":"D-158/D-159","source_sha":task["source_sha"],"source_tree":task["source_tree"],"runner_blob":task["runner_blob"],"manifest_head":remote,"kind":"owner_local_s2","result":"HELD","checks":{"offline_gate":False,"child_exit":None,"raw_sha256":None,"error":None},"proof":None}
    c=r["checks"]
    try:
        # Guard historical direct handoff folder; never consume a possibly existing attempt.
        if (pathlib.Path(os.environ.get("TEMP",str(journal)))/"LaPioche-S2-D158").exists():
            c["error"]="PRIOR_FOLDER_PRESENT";return r
        proof=export(repo,task,journal)
        node=shutil.which("node")
        if not node:c["error"]="NODE_MISSING";return r
        env={k:v for k,v in os.environ.items() if not k.upper().startswith(("PYTHON","NODE_OPTIONS","NODE_PATH"))}
        reusable=task.get("adapter") in (w.S2_V3,w.S2_V4)
        def call(args,timeout,interactive=False):
            options={"cwd":proof,"env":env,"timeout":timeout,"check":False}
            if reusable and not interactive:options["stdin"]=subprocess.DEVNULL
            return subprocess.run(args,**options).returncode
        if call([node,"--check","proof.mjs"],30):c["error"]="NODE_SYNTAX";return r
        if call([sys.executable,"-E","-s","-B","run_s2.py","--selftest"],30):c["error"]="OFFLINE_TESTS";return r
        c["offline_gate"]=True
        # No automatic START or clicks. Owner approves provider terms in the child.
        active,latest=w.load_task(repo);need(active==task and latest==remote,"S2_TASK_CHANGED")
        print("S2: read https://openfreemap.org/tos/ and https://openfreemap.org/privacy/ before START.",flush=True)
        args=[sys.executable,"-E","-s","-B","run_s2.py"]
        if reusable:args+=["--task-id",task["id"]]
        if task.get("adapter")==w.S2_V4:args+=["--split"]
        c["child_exit"]=call(args,900,interactive=True)
        raw=proof/(RAW_V3 if reusable else RAW_NAME)
        if not raw.is_file() or raw.is_symlink():c["error"]="RAW_RECEIPT_MISSING";return r
        need(raw.stat().st_size<=512*1024,"S2_RAW_CAP")
        data=raw.read_bytes();c["raw_sha256"]=sha(data)
        try:r["proof"]=sanitise(w.read_json(data,512*1024),raw_operation(task))
        except (w.Hold,ValueError,KeyError,TypeError,OverflowError):c["error"]="RAW_RECEIPT_INVALID";return r
        if c["child_exit"]==0 and r["proof"]["status"]=="REVIEW_REQUIRED":r["result"]="REVIEW_REQUIRED"
    except subprocess.TimeoutExpired:c["error"]="CHILD_TIMEOUT"
    except (w.Hold,OSError,ValueError,KeyError,TypeError):c["error"]="ADAPTER_EXCEPTION"
    return r
