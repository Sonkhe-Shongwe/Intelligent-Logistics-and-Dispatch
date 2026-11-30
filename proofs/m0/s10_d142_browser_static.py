"""D-142 static browser package inspection. No package code executed or installed."""
import base64, datetime as dt, email.utils, gzip, hashlib, io, json, os, pathlib, re, shutil, ssl, stat, sys, tarfile, tempfile, time, urllib.error, urllib.parse, urllib.request

OP="LAP-P013-S10-BROWSER-STATIC-D142-20261130"
BRANCH="refs/heads/qa/p0-13-s10-browser-static-d142-20261130"
NAME="@microsoft/signalr"
VERSIONS=("10.0.15","10.0.11")
REG="https://registry.npmjs.org"
M=1024*1024
START=time.monotonic()
R={"operation_id":OP,"status":"HELD","run_id":os.environ.get("GITHUB_RUN_ID"),"run_attempt":os.environ.get("GITHUB_RUN_ATTEMPT"),"activation_sha":os.environ.get("GITHUB_SHA"),"requests":[],"candidates":[],"metadata_bytes":0,"archive_bytes":0,"expanded_bytes":0,"peak_sampled_temp_bytes":0,"package_execution":False,"installation":False,"artifact_upload":False,"persistent_cache":False,"cleanup":False}
class Hold(Exception): pass
def need(ok,code):
    if not ok:raise Hold(code)
def deadline():need(time.monotonic()-START<420,"CONTROLLER_TIMEOUT")
def unique(pairs):
    out={}
    for k,v in pairs:
        need(k not in out,"DUPLICATE_JSON_KEY");out[k]=v
    return out
def digest(data):return hashlib.sha256(data).hexdigest()
def parse(data):return json.loads(data,object_pairs_hook=unique)
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):raise Hold("REDIRECT_DENIED")
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect(),urllib.request.HTTPSHandler(context=ssl.create_default_context()))
def get(url,kind,allow404=False):
    deadline(); u=urllib.parse.urlsplit(url)
    need(u.scheme=="https" and u.netloc in ("registry.npmjs.org","api.github.com") and not u.username and not u.fragment,"URL_SCOPE")
    need(len(R["requests"])<12 and all(x["url"]!=url for x in R["requests"]),"REQUEST_CAP")
    limit=(16*M if kind=="archive" else min(4*M,16*M-R["metadata_bytes"]))
    need(limit>0,"RESPONSE_BUDGET")
    if kind=="archive":need(R["archive_bytes"]==0,"ONE_ARCHIVE_ONLY")
    row={"url":url,"kind":kind,"http":None,"bytes":0};R["requests"].append(row)
    headers={"Accept-Encoding":"identity","User-Agent":"LaPioche-D142-static-proof/1.0","Accept":"application/json" if kind!="archive" else "application/octet-stream","Cache-Control":"no-cache"}
    if u.netloc=="api.github.com":headers.update({"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28"})
    began=time.monotonic()
    try:
        with opener.open(urllib.request.Request(url,headers=headers,method="GET"),timeout=30) as response:
            row["http"]=response.status
            need(response.status==200 and response.geturl()==url,"RESPONSE_SCOPE")
            need(response.headers.get("Content-Encoding","identity").lower()=="identity","ENCODING")
            need(not response.headers.get("Link") or 'rel="next"' not in response.headers["Link"],"PAGINATION_HELD")
            size=response.headers.get("Content-Length")
            if size is not None:need(size.isdigit() and int(size)<=limit,"CONTENT_LENGTH")
            if kind=="advisory":
                now=dt.datetime.now(dt.timezone.utc);date=email.utils.parsedate_to_datetime(response.headers.get("Date",""))
                need(-300<=(now-date).total_seconds()<=3600,"ADVISORY_DATE")
                age=response.headers.get("Age","0");need(age.isdigit() and int(age)<=3600,"ADVISORY_CACHE_AGE")
                row["server_date"]=date.isoformat();row["cache_age"]=int(age)
            result=bytearray()
            while True:
                deadline();need(time.monotonic()-began<30,"REQUEST_TIMEOUT")
                chunk=response.read(min(65536,limit-len(result)+1))
                if not chunk:break
                need(len(result)+len(chunk)<=limit,"RESPONSE_CAP");result.extend(chunk)
                row["bytes"]=len(result)
            data=bytes(result);need(size is None or len(data)==int(size),"TRUNCATED_RESPONSE")
            row["sha256"]=digest(data)
            if kind=="archive":R["archive_bytes"]+=len(data)
            else:R["metadata_bytes"]+=len(data)
            return data
    except urllib.error.HTTPError as e:
        row["http"]=e.code;e.close()
        if e.code==404 and allow404:return None
        raise Hold("HTTP_"+str(e.code)) from None
    finally:row["seconds"]=round(time.monotonic()-began,6)
def advisory(version):
    for category in ("reviewed","unreviewed","malware"):
        query=urllib.parse.urlencode({"ecosystem":"npm","type":category,"affects":NAME+"@"+version,"per_page":100,"is_withdrawn":"false"})
        data=parse(get("https://api.github.com/advisories?"+query,"advisory"))
        need(isinstance(data,list) and len(data)<100,"ADVISORY_RESPONSE_SHAPE")
        rows=[]
        for a in data:
            need(isinstance(a,dict) and isinstance(a.get("ghsa_id"),str),"ADVISORY_ROW")
            rows.append({"ghsa_id":a["ghsa_id"],"severity":a.get("severity"),"type":a.get("type"),"withdrawn_at":a.get("withdrawn_at"),"vulnerabilities":[{"name":v.get("package",{}).get("name"),"ecosystem":v.get("package",{}).get("ecosystem"),"range":v.get("vulnerable_version_range")} for v in a.get("vulnerabilities",[])]})
        R.setdefault("advisories",[]).append({"version":version,"category":category,"matches":rows})
        need(not rows,"ADVISORY_MATCH_HELD")
def meta_candidate(version):
    url=REG+"/@microsoft%2fsignalr/"+version
    data=get(url,"metadata",True)
    if data is None:R["candidates"].append({"version":version,"status":"404"});return None
    m=parse(data);need(isinstance(m,dict) and m.get("name")==NAME and m.get("version")==version,"METADATA_IDENTITY")
    d=m.get("dist",{});archive=REG+"/@microsoft/signalr/-/signalr-"+version+".tgz"
    need(d.get("tarball")==archive and re.fullmatch(r"sha512-[A-Za-z0-9+/]{86}==",d.get("integrity","")),"ARCHIVE_PROVENANCE")
    repo=m.get("repository",{});loc=repo.get("url","") if isinstance(repo,dict) else repo
    need(loc in ("git+https://github.com/dotnet/aspnetcore.git","https://github.com/dotnet/aspnetcore.git","https://github.com/dotnet/aspnetcore","git+https://github.com/aspnet/AspNetCore.git"),"PUBLISHER_REPO")
    need(m.get("license")=="MIT" and not m.get("deprecated"),"LICENCE_OR_DEPRECATION")
    need(isinstance(m.get("dependencies",{}),dict),"DEPENDENCY_SHAPE")
    rec={"version":version,"status":"METADATA","registry_sha256":digest(data),"archive":archive,"integrity":d["integrity"],"shasum":d.get("shasum"),"license":m["license"],"repository":loc,"gitHead":m.get("gitHead"),"dependencies":m.get("dependencies",{}),"optionalDependencies":m.get("optionalDependencies",{}),"peerDependencies":m.get("peerDependencies",{}),"browser":m.get("browser"),"main":m.get("main"),"module":m.get("module"),"dist_fileCount":d.get("fileCount"),"dist_unpackedSize":d.get("unpackedSize")}
    R["candidates"].append(rec)
    return m,rec
def inspect(data,m,rec):
    need("sha512-"+base64.b64encode(hashlib.sha512(data).digest()).decode()==rec["integrity"],"SRI_MISMATCH")
    if rec["shasum"] is not None:need(hashlib.sha1(data).hexdigest()==rec["shasum"],"SHA1_MISMATCH")
    R["archive_sha256"]=digest(data)
    # Limit decompression before tar parsing; no filesystem extraction.
    chunks=[];total=0
    with gzip.GzipFile(fileobj=io.BytesIO(data)) as z:
        while True:
            deadline();chunk=z.read(min(65536,64*M-total+1))
            if not chunk:break
            total+=len(chunk);need(total<=64*M,"EXPANSION_CAP");chunks.append(chunk)
    R["expanded_bytes"]=total
    tarbytes=b"".join(chunks);del chunks
    files={};names=set()
    with tarfile.open(fileobj=io.BytesIO(tarbytes),mode="r:") as tar:
        for member in tar:
            deadline();name=member.name;parts=name.split("/")
            need(len(names)<10000 and name not in names and name.casefold() not in {x.casefold() for x in names},"DUPLICATE_OR_COUNT")
            need(parts[0]=="package" and all(p not in ("",".","..") for p in parts) and "\\" not in name and ":" not in name and not name.startswith("/") and not any(ord(c)<32 for c in name),"UNSAFE_TAR_NAME")
            names.add(name);need(member.isfile() or member.isdir(),"UNSAFE_TAR_TYPE")
            if member.isdir():continue
            need(0<=member.size<=16*M,"TAR_MEMBER_CAP")
            fp=tar.extractfile(member);need(fp is not None,"TAR_READ")
            payload=fp.read(member.size+1);need(len(payload)==member.size,"TAR_MEMBER_SIZE")
            files[name]=payload
    R["file_count"]=len(files)
    R["file_inventory"]=[{"path":p,"bytes":len(b),"sha256":digest(b)} for p,b in sorted(files.items())]
    need("package/package.json" in files,"PACKAGE_JSON")
    package=parse(files["package/package.json"])
    for key in ("name","version","license","dependencies","optionalDependencies","peerDependencies","browser","main","module"):
        need(package.get(key)==m.get(key),"PACKAGE_METADATA_MISMATCH_"+key)
    need(not package.get("bundledDependencies") and not package.get("bundleDependencies"),"BUNDLED_NODE_DEPENDENCIES")
    need(not any(p.startswith("package/node_modules/") for p in files),"EMBEDDED_NODE_MODULES")
    notice_paths=[p for p in files if re.search(r"(?i)(?:^|/)(?:licen[cs]e|notice|third[-_ ]?party|copyright)[^/]*$",p)]
    R["licence_documents"]=[]
    for p in sorted(notice_paths):
        raw=files[p];need(len(raw)<=128*1024,"LICENCE_DOC_CAP")
        text=raw.decode("utf-8-sig")
        R["licence_documents"].append({"path":p,"sha256":digest(raw),"text":text})
    need(any("permission is hereby granted" in x["text"].lower() and "microsoft" in x["text"].lower() for x in R["licence_documents"]),"MIT_NOTICE_HELD")
    bundle=files.get("package/dist/browser/signalr.js")
    need(bundle is not None and 1000<len(bundle)<=4*M,"BROWSER_BUNDLE")
    code=bundle.decode("utf-8-sig")
    mapfile=files.get("package/dist/browser/signalr.js.map")
    need(mapfile is not None and len(mapfile)<=8*M,"BROWSER_SOURCE_MAP_HELD")
    sm=parse(mapfile);need(sm.get("version")==3 and isinstance(sm.get("sources"),list) and isinstance(sm.get("sourcesContent"),list) and len(sm["sources"])==len(sm["sourcesContent"])<=1000,"SOURCE_MAP_SHAPE")
    source_rows=[]
    for p,content in zip(sm["sources"],sm["sourcesContent"]):
        need(isinstance(p,str) and isinstance(content,str) and len(p)<=1024,"SOURCE_MAP_MEMBER")
        source_rows.append({"name":p,"bytes":len(content.encode()),"sha256":digest(content.encode())})
    external_candidates=sorted(set(re.findall(r"""(?<![\w.])require\s*\(\s*["']([^"']+)["']\s*\)""",code)))
    static_imports=sorted(set(re.findall(r"""(?m)^\s*(?:import|export)\b[^\n]*?\bfrom\s*["']([^"']+)["']""",code)))
    R["browser"]={"path":"package/dist/browser/signalr.js","bytes":len(bundle),"sha256":digest(bundle),"source_map_sha256":digest(mapfile),"sources":source_rows,"literal_require_names":external_candidates,"static_import_names":static_imports,"webpack_bootstrap":("__webpack_require__" in code),"node_dependency_declarations":package.get("dependencies",{}),"browser_mapping":package.get("browser"),"source_map_third_party_candidates":[x["name"] for x in source_rows if "node_modules" in x["name"] or "/vendor/" in x["name"].lower()],"bundle_banner":code[:1600]}
    # Do not assert that all runtime paths or notice terms are cleared just from a regex.
    # Evidence reviewed independently before any browser execution.
    R["selected_version"]=rec["version"];R["status"]="STATIC_REVIEW_REQUIRED"
def main():
    need(os.environ.get("LAP_D142_STATIC_APPROVAL")==OP and os.environ.get("GITHUB_REF")==BRANCH and os.environ.get("GITHUB_EVENT_NAME")=="push" and os.environ.get("GITHUB_RUN_ATTEMPT")=="1","APPROVAL_GATE")
    need(os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted" and os.environ.get("RUNNER_OS")=="Windows" and os.environ.get("RUNNER_ARCH")=="X64" and os.environ.get("LAP_PUBLIC_PILOT")=="true","RUNNER_GATE")
    root=pathlib.Path(os.environ["RUNNER_TEMP"]);need(shutil.disk_usage(root).free>=2*1024**3,"SCRATCH")
    R["scratch_free_bytes"]=shutil.disk_usage(root).free
    found=[]
    for version in VERSIONS:
        x=meta_candidate(version)
        if x is not None:found.append(x)
    need(found,"NO_APPROVED_VERSION")
    m,rec=found[0]
    advisory(rec["version"])
    data=get(rec["archive"],"archive")
    inspect(data,m,rec)
if __name__=="__main__":
    try:main()
    except Hold as e:R["status"]="HELD";R["error"]=str(e)
    except Exception as e:R["status"]="HELD";R["error"]=type(e).__name__
    finally:
        R["cleanup"]=True  # no extracted or persisted files; in-memory only
        R["elapsed_seconds"]=round(time.monotonic()-START,6)
        print("LAP_D142_BROWSER_STATIC_RECEIPT "+json.dumps(R,separators=(",",":"),ensure_ascii=True),flush=True)
    sys.exit(0 if R["status"]=="STATIC_REVIEW_REQUIRED" else 1)
