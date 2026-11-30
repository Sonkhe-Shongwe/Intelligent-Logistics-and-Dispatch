"""D-144 B0: exact NuGet metadata only; no nupkg bodies, restore, install or native execution."""
import os,sys,json,time,hashlib,base64,urllib.request,urllib.parse,urllib.error,gzip,io,re
OP="LAP-P012-B0-METADATA-C2-D144-20261130"
BRANCH="refs/heads/qa/p0-12-b0-metadata-c2-d144-20261130"
START=time.monotonic()
LIMIT=16*1024*1024
TOTAL=64*1024*1024
REG="https://api.nuget.org/v3/registration5-gz-semver2/"
FLAT="https://api.nuget.org/v3-flatcontainer/"
INDEX="https://api.nuget.org/v3/index.json"
VULN="https://api.nuget.org/v3/vulnerabilities/index.json"
PINS={x:"9.15.6755" for x in ["google.ortools","google.ortools.runtime.win-x64","google.ortools.runtime.linux-x64","google.ortools.runtime.linux-arm64","google.ortools.runtime.osx-x64","google.ortools.runtime.osx-arm64"]}
PINS["google.protobuf"]="3.36.2"
R={"operation_id":OP,"run_id":os.environ.get("GITHUB_RUN_ID"),"run_attempt":os.environ.get("GITHUB_RUN_ATTEMPT"),"activation_sha":os.environ.get("GITHUB_SHA"),"status":"HELD","phase":"initial","candidate_pins":PINS,"requests":[],"packages":{},"vulnerability_pages":[],"matched_advisory_ranges":{},"archive_gets":0,"restore":False,"build":False,"native_execution":False,"artifact_upload":False,"persistent_cache":False,"decoded_bytes":0}
class Hold(Exception):pass
def need(ok,code):
    if not ok:raise Hold(code)
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
OPENER=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
def allowed(url,kind):
    u=urllib.parse.urlsplit(url)
    need(u.scheme=="https" and u.netloc=="api.nuget.org" and not u.query and not u.fragment and not u.username and "%" not in u.path and ".." not in u.path,"URL_SCOPE")
    if kind=="service":return url==INDEX
    if kind=="registration":return url in {REG+k+"/"+v+".json" for k,v in PINS.items()}
    if kind=="catalog":return re.fullmatch(r"/v3/catalog0/data/[0-9.]+/[a-z0-9.-]+\.json",u.path) is not None and any(u.path.endswith("/"+k+"."+v+".json") for k,v in PINS.items())
    if kind=="hash":return url in {FLAT+k+"/"+v+"/"+k+"."+v+".nupkg.sha512" for k,v in PINS.items()}
    if kind=="advisory_index":return url==VULN
    if kind=="advisory_page":return re.fullmatch(r"/v3-vulnerabilities/[0-9.]+/(?:[0-9.]+/)?vulnerability\.(?:base|update)\.json",u.path) is not None
    return False
def get(url,kind,optional=False):
    need(time.monotonic()-START<420 and len(R["requests"])<64 and allowed(url,kind),"REQUEST_CAP_OR_SCOPE")
    rec={"kind":kind,"url":url};R["requests"].append(rec)
    try:
        with OPENER.open(urllib.request.Request(url,headers={"Accept":"application/json, text/plain","Accept-Encoding":"gzip","User-Agent":"LaPioche-B0-metadata/1"}),timeout=30) as response:
            need(response.geturl()==url and response.status==200,"HTTP_IDENTITY")
            rec["http_status"]=response.status
            wire=response.read(LIMIT+1);need(len(wire)<=LIMIT,"WIRE_CAP")
            encoding=response.headers.get("Content-Encoding","identity").lower()
            if encoding=="gzip" or wire[:2]==b"\x1f\x8b":
                with gzip.GzipFile(fileobj=io.BytesIO(wire)) as g:data=g.read(LIMIT+1)
            else:
                need(encoding in ("identity",""),"ENCODING");data=wire
            need(len(data)<=LIMIT and R["decoded_bytes"]+len(data)<=TOTAL,"DECODED_CAP")
            need(data[:2]!=b"PK","ARCHIVE_BODY_FORBIDDEN")
            R["decoded_bytes"]+=len(data)
            rec.update(wire_bytes=len(wire),decoded_bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
            return data
    except urllib.error.HTTPError as e:
        rec["http_status"]=e.code
        if optional and e.code==404:return None
        raise Hold("HTTP_"+str(e.code)) from None
def js(url,kind):
    return json.loads(get(url,kind))
def digest64(value):
    need(isinstance(value,str) and len(base64.b64decode(value,validate=True))==64,"SHA512_SHAPE")
    return value
def main():
    need(sys.platform=="win32" and os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted" and os.environ.get("RUNNER_OS")=="Windows" and os.environ.get("RUNNER_ARCH")=="X64" and os.environ.get("GITHUB_REPOSITORY")=="Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch" and os.environ.get("GITHUB_EVENT_NAME")=="push" and R["run_attempt"]=="1" and os.environ.get("GITHUB_REF")==BRANCH and os.environ.get("LAP_PUBLIC_PILOT")=="true" and os.environ.get("LAP_D144_B0_C2_APPROVAL")==OP,"APPROVAL_RUNNER_GATE")
    R["phase"]="service_index"
    index=js(INDEX,"service")
    resources=index["resources"]
    for url,typ in [(REG,"RegistrationsBaseUrl/3.6.0"),(FLAT,"PackageBaseAddress/3.0.0"),(VULN,"VulnerabilityInfo/6.7.0")]:
        need(any(x.get("@id")==url and x.get("@type")==typ for x in resources),"SERVICE_RESOURCE")
    for k,v in PINS.items():
        R["phase"]="registration:"+k
        leaf=js(REG+k+"/"+v+".json","registration")
        catalog=leaf["catalogEntry"]
        if isinstance(catalog,dict):catalog=catalog["@id"]
        expected=FLAT+k+"/"+v+"/"+k+"."+v+".nupkg"
        need(leaf.get("packageContent")==expected,"PACKAGE_CONTENT_IDENTITY")
        R["phase"]="catalog:"+k
        c=js(catalog,"catalog")
        need(c["id"].lower()==k and c["version"]==v and c.get("listed",True) is True,"CATALOG_IDENTITY")
        need(c["packageHashAlgorithm"].upper()=="SHA512","CATALOG_HASH_ALGORITHM")
        raw=digest64(c["packageHash"])
        groups=c.get("dependencyGroups",[])
        need(isinstance(groups,list) and len(groups)<=64,"DEPENDENCY_GROUPS")
        group_rows=[]
        for group in groups:
            deps=group.get("dependencies",[])
            need(isinstance(deps,list) and len(deps)<=64,"DEPENDENCY_CAP")
            group_rows.append({"tfm":group.get("targetFramework"),"dependencies":[{"id":d["id"],"range":d.get("range")} for d in deps]})
        R["phase"]="hash_sidecar:"+k
        side=get(expected+".sha512","hash",True)
        if side is not None:side=digest64(side.decode("ascii").strip())
        R["packages"][k]={"version":v,"catalog_url":catalog,"package_content_url":expected,"catalog_sha512":raw,"flat_sidecar_sha512":side,"hashes_equal_if_both":side==raw if side else None,"package_size":c.get("packageSize"),"published":c.get("published"),"license_expression":c.get("licenseExpression"),"license_url":c.get("licenseUrl"),"require_license_acceptance":c.get("requireLicenseAcceptance"),"dependency_groups":group_rows,"catalog_vulnerabilities":c.get("vulnerabilities",[]),"package_types":c.get("packageTypes",[])}
    R["phase"]="nuget_advisory_index"
    pages=js(VULN,"advisory_index")
    need(isinstance(pages,list) and 1<=len(pages)<=16,"ADVISORY_INDEX")
    for page in pages:
        R["phase"]="nuget_advisory_page"
        url=page["@id"]
        R.setdefault("advertised_page_urls",[]).append(url)
        data=js(url,"advisory_page")
        if data==[]:data={}
        need(isinstance(data,dict),"ADVISORY_PAGE_SHAPE")
        R["vulnerability_pages"].append({"url":url,"name":page.get("@name"),"updated":page.get("@updated"),"package_keys":len(data)})
        for k in PINS:
            entries=data.get(k,[])
            need(isinstance(entries,list) and len(entries)<=256,"ADVISORY_ENTRY_SHAPE")
            for entry in entries:
                # Preserve ranges for independent version applicability review, not a blanket security clearance.
                R["matched_advisory_ranges"].setdefault(k,[]).append({"url":entry.get("url"),"severity":entry.get("severity"),"versions":entry.get("versions")})
    need(len(R["packages"])==7 and len(R["vulnerability_pages"])==len(pages),"METADATA_COVERAGE")
    R["phase"]="receipt_review";R["status"]="B0_METADATA_REVIEW_REQUIRED"
if __name__=="__main__":
    try:main()
    except Hold as e:R["error"]=str(e)
    except Exception as e:R["error"]="UNEXPECTED_"+type(e).__name__
    finally:
        R["elapsed_seconds"]=round(time.monotonic()-START,6)
        R["cleanup"]="NO_TEMP_FILES_OR_ARCHIVES_CREATED"
        print("LAP_D144_B0_C2_METADATA_RECEIPT "+json.dumps(R,separators=(",",":"),ensure_ascii=True),flush=True)
    sys.exit(0 if R["status"]=="B0_METADATA_REVIEW_REQUIRED" else 1)
