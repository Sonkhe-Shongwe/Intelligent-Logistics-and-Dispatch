"""D-129: official NuGet VulnerabilityInfo only. No packages or executable inputs."""
import datetime as dt
import gzip
import hashlib
import io
import json
import os
import pathlib
import re
import shutil
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

OP="LAP-P013-SIGNALR-ADVISORY-ONCE-20261129-D129"
BRANCH="refs/heads/qa/p0-13-signalr-advisory-d129-20261129"
INDEX="https://api.nuget.org/v3/index.json"
VINDEX="https://api.nuget.org/v3/vulnerabilities/index.json"
TARGETS={
  "microsoft.aspnetcore.signalr.client": "10.0.15",
  "microsoft.aspnetcore.signalr.client.core": "10.0.15",
  "microsoft.aspnetcore.http.connections.client": "10.0.15",
  "microsoft.aspnetcore.signalr.protocols.json": "10.0.15",
  "microsoft.aspnetcore.signalr.common": "10.0.15",
  "microsoft.extensions.dependencyinjection": "10.0.15",
  "microsoft.extensions.logging": "10.0.15",
  "microsoft.aspnetcore.http.connections.common": "10.0.15",
  "microsoft.extensions.logging.abstractions": "10.0.15",
  "microsoft.extensions.options": "10.0.15",
  "microsoft.aspnetcore.connections.abstractions": "10.0.15",
  "microsoft.extensions.dependencyinjection.abstractions": "10.0.15",
  "microsoft.extensions.primitives": "10.0.15",
  "microsoft.extensions.features": "10.0.15",
  "microsoft.aspnetcore.identity.entityframeworkcore": "10.0.15",
  "microsoft.entityframeworkcore": "10.0.15",
  "microsoft.entityframeworkcore.relational": "10.0.15",
  "microsoft.entityframeworkcore.sqlite.core": "10.0.15",
  "sqlite": "3.54.1",
  "sqlitepclraw.bundle_e_sqlite3": "3.0.5",
  "microsoft.data.sqlite.core": "10.0.15",
  "microsoft.entityframeworkcore.abstractions": "10.0.15",
  "microsoft.entityframeworkcore.analyzers": "10.0.15",
  "microsoft.extensions.dependencymodel": "10.0.15",
  "sqlitepclraw.config.e_sqlite3": "3.0.5",
  "sqlitepclraw.core": "3.0.5",
  "sqlitepclraw.provider.e_sqlite3": "3.0.5",
  "microsoft.aspnetcore.app.runtime.win-x64": "10.0.15"
}
M=1024**2
START=time.monotonic()
R={"operation_id":OP,"status":"HELD","run_id":os.environ.get("GITHUB_RUN_ID"),
   "run_attempt":os.environ.get("GITHUB_RUN_ATTEMPT"),"activation_sha":os.environ.get("GITHUB_SHA"),
   "started_utc":dt.datetime.now(dt.timezone.utc).isoformat(),"targets":TARGETS,
   "requests":[],"pages":[],"results":{},"known_comparisons":[],"unknowns":[],
   "wire_bytes":0,"decoded_bytes":0,"temporary_files_written":0,"archive_acquisition":False,
   "restore_build_runtime":False,"persistent_cache":False,"artifact_upload":False}

class Hold(RuntimeError): pass
def need(ok,msg):
    if not ok: raise Hold(msg)
def deadline():
    need(time.monotonic()-START<420,"CONTROLLER_DEADLINE")
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        raise urllib.error.HTTPError(req.full_url,code,msg,headers,fp)
OPENER=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect(),
    urllib.request.HTTPSHandler(context=ssl.create_default_context()))
PAGE=re.compile(r"https://api\.nuget\.org/v3-vulnerabilities/(?:[0-9.]+/)+vulnerability\.(base|update)\.json\Z")
def unique(pairs):
    out={}
    for k,v in pairs:
        need(k not in out,"DUPLICATE_JSON_KEY")
        out[k]=v
    return out
def get(url):
    deadline()
    need(url in (INDEX,VINDEX) or PAGE.fullmatch(url),"OFFICIAL_METADATA_PATH_ONLY")
    need(len(R["requests"])<4 and all(x["url"]!=url for x in R["requests"]),"GET_CAP_OR_DUPLICATE")
    cap=16*M-R["wire_bytes"]
    need(cap>0,"WIRE_TOTAL_CAP")
    tick=time.monotonic()
    rec={"url":url,"status":None,"wire_bytes":0}
    R["requests"].append(rec)
    buf=bytearray()
    try:
        req=urllib.request.Request(url,method="GET",headers={"Accept-Encoding":"gzip","User-Agent":"LaPioche-D129-advisory-only/1.0"})
        with OPENER.open(req,timeout=20) as resp:
            rec["status"]=resp.status
            need(resp.status==200 and resp.geturl()==url,"HTTP_RESPONSE")
            enc=resp.headers.get("Content-Encoding","identity").lower()
            need(enc in ("gzip","identity"),"ENCODING")
            rec["encoding"]=enc
            length=resp.headers.get("Content-Length")
            if length is not None: need(length.isdigit() and int(length)<=cap,"WIRE_LENGTH_CAP")
            while True:
                deadline()
                need(time.monotonic()-tick<20,"REQUEST_DEADLINE")
                if len(buf)==cap:
                    need(length is not None and int(length)==cap,"WIRE_CAP_BOUNDARY")
                    break
                chunk=resp.read(min(65536,cap-len(buf)))
                if not chunk: break
                buf.extend(chunk)
                rec["wire_bytes"]=len(buf)
            need(length is None or len(buf)==int(length),"CONTENT_LENGTH_MISMATCH")
            need(time.monotonic()-tick<=20,"REQUEST_DEADLINE")
        data=bytes(buf)
        rec["wire_sha256"]=hashlib.sha256(data).hexdigest()
        dc=min(32*M,64*M-R["decoded_bytes"])
        need(dc>0,"DECODED_TOTAL_CAP")
        if enc=="gzip":
            with gzip.GzipFile(fileobj=io.BytesIO(data)) as z: data=z.read(dc+1)
        rec["decoded_bytes"]=len(data)
        need(len(data)<=dc,"DECODED_CAP")
        R["decoded_bytes"]+=len(data)
        rec["metadata_sha256"]=hashlib.sha256(data).hexdigest()
        need(not data.startswith(b"PK"),"ARCHIVE_DENIED")
        deadline()
        return json.loads(data,object_pairs_hook=unique)
    except urllib.error.HTTPError as e:
        rec["status"]=e.code
        e.close()
        raise Hold("HTTP_STATUS_"+str(e.code)) from None
    finally:
        R["wire_bytes"]+=rec["wire_bytes"]
        rec["elapsed_seconds"]=round(time.monotonic()-tick,6)

# NuGet numeric 1-4 segment versions; stable pins only. SemVer prerelease
# identifiers compared case-insensitively, numeric before text, release last.
VR=re.compile(r"([0-9]+(?:\.[0-9]+){0,3})(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?\Z")
def version(s):
    m=VR.fullmatch(s)
    need(m is not None,"UNSUPPORTED_VERSION")
    nums=tuple(map(int,m[1].split(".")))
    nums=nums+(0,)*(4-len(nums))
    pre=m[2]
    if pre is None: return (nums,1,())
    labels=tuple((0,int(x)) if x.isdigit() else (1,x.lower()) for x in pre.split("."))
    return (nums,0,labels)
def bounds(s):
    s=s.strip()
    if VR.fullmatch(s): return (version(s),True,None,False)
    need(len(s)>=3 and s[0] in "[(" and s[-1] in "])","UNSUPPORTED_RANGE")
    if "," not in s:
        need(s[0]=="[" and s[-1]=="]","UNSUPPORTED_SINGLE_RANGE")
        v=version(s[1:-1].strip())
        return (v,True,v,True)
    need(s.count(",")==1,"UNSUPPORTED_RANGE")
    a,b=(x.strip() for x in s[1:-1].split(","))
    lo=version(a) if a else None
    hi=version(b) if b else None
    li=s[0]=="["; ui=s[-1]=="]"
    need((lo is not None or not li) and (hi is not None or not ui),"INVALID_UNBOUNDED_RANGE")
    need(lo is None or hi is None or lo<hi or (lo==hi and li and ui),"INVALID_RANGE")
    return lo,li,hi,ui
def affected(pin,s):
    v=version(pin); lo,li,hi,ui=bounds(s)
    return (lo is None or v>lo or (li and v==lo)) and (hi is None or v<hi or (ui and v==hi))
def timestamp(s):
    need(isinstance(s,str) and re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|\+00:00)",s),"TIMESTAMP_FORMAT")
    v=dt.datetime.fromisoformat(s.replace("Z","+00:00"))
    need(v.utcoffset()==dt.timedelta(0),"TIMESTAMP_NOT_UTC")
    return v

KNOWN=[
 ("GHSA-67wp-ghc2-fw2g","microsoft.aspnetcore.app.runtime.win-x64","10.0.0-preview.1.25120.3","10.0.15"),
 ("GHSA-334f-vvp4-7g6p","microsoft.aspnetcore.signalr.common","10.0.0","10.0.13"),
 ("GHSA-wr8v-9x5q-ggcm","microsoft.aspnetcore.app.runtime.win-x64","10.0.0-preview.1.25120.3","10.0.15")]
def main():
    need(sys.platform=="win32" and os.environ.get("GITHUB_ACTIONS")=="true"
         and os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted" and os.environ.get("RUNNER_OS")=="Windows"
         and os.environ.get("RUNNER_ARCH")=="X64" and os.environ.get("GITHUB_REPOSITORY")=="Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch"
         and os.environ.get("GITHUB_EVENT_NAME")=="push" and R["run_attempt"]=="1"
         and os.environ.get("GITHUB_REF")==BRANCH and os.environ.get("LAP_PUBLIC_PILOT")=="true"
         and os.environ.get("LAP_D129_APPROVAL")==OP,"APPROVAL_RUNNER_GATE")
    R["scratch_free_bytes"]=shutil.disk_usage(pathlib.Path(os.environ["RUNNER_TEMP"])).free
    need(R["scratch_free_bytes"]>=2*1024**3,"SCRATCH_MINIMUM")
    need(len(TARGETS)==28 and all(version(v)[1]==1 for v in TARGETS.values()),"TARGET_PINS")
    # Pure in-process assertions, no external requests.
    need(affected("10.0.0","[10.0.0-preview.1.25120.3, 10.0.15)") and
         not affected("10.0.15","[10.0.0-preview.1.25120.3,10.0.15)") and
         affected("3.0.5","[3.0.5]") and not affected("3.0.5","(,3.0.5)") and
         affected("3.0.5","(,3.0.5]") and affected("3.0.5","3.0.5"),"RANGE_SELF_CHECK")
    index=get(INDEX)
    need(isinstance(index,dict) and any(x.get("@type")=="VulnerabilityInfo/6.7.0" and x.get("@id")==VINDEX for x in index["resources"]),"VULNERABILITY_RESOURCE_BINDING")
    vi=get(VINDEX)
    need(isinstance(vi,list) and len(vi)==2 and all(isinstance(x,dict) for x in vi),"INDEX_PAGE_COUNT")
    entries={x["@name"]:x for x in vi}
    need(set(entries)=={"base","update"} and len({x["@id"] for x in vi})==2,"INDEX_NAMES_OR_DUPLICATE")
    now=dt.datetime.now(dt.timezone.utc)
    times={k:timestamp(v["@updated"]) for k,v in entries.items()}
    for k in ("base","update"):
        x=entries[k]; match=PAGE.fullmatch(x["@id"])
        need(match is not None and match[1]==k,"PAGE_PATH_BINDING")
        age=(now-times[k]).total_seconds()
        R["pages"].append({"name":k,"url":x["@id"],"updated":x["@updated"],"age_seconds":age})
        need(age>=-300,"FUTURE_TIMESTAMP")
    need(times["base"]<=times["update"] and (now-times["update"]).total_seconds()<=48*3600,"STALE_OR_UNORDERED_UPDATE")
    for k,pin in TARGETS.items(): R["results"][k]={"version":pin,"entries":[],"affected_count":0}
    seen=set()
    for page in R["pages"]:
        data=get(page["url"])
        if data==[]: data={}
        need(isinstance(data,dict),"PAGE_SCHEMA")
        page["package_count"]=len(data); page["advisory_entry_count"]=0; page["target_entries"]=0
        for ident,items in data.items():
            deadline()
            need(isinstance(ident,str) and ident==ident.lower() and isinstance(items,list),"PACKAGE_SCHEMA")
            page["advisory_entry_count"]+=len(items)
            for item in items:
                need(isinstance(item,dict) and isinstance(item.get("url"),str) and
                     type(item.get("severity")) is int and 0<=item["severity"]<=3 and
                     isinstance(item.get("versions"),str),"ADVISORY_SCHEMA")
                if ident not in TARGETS: continue
                page["target_entries"]+=1
                row={"page":page["name"],"url":item["url"],"severity":item["severity"],"range":item["versions"]}
                key=(ident,row["url"],row["severity"],row["range"])
                if key in seen:
                    row["duplicate_additive_entry"]=True
                seen.add(key)
                try:
                    row["affected"]=affected(TARGETS[ident],row["range"])
                    if row["affected"]: R["results"][ident]["affected_count"]+=1
                except Hold as e:
                    row["affected"]=None; row["hold"]=str(e)
                    R["unknowns"].append({"id":ident,**row})
                R["results"][ident]["entries"].append(row)
        page["complete"]=True
    for ghsa,ident,lo,hi in KNOWN:
        matches=[x for x in R["results"][ident]["entries"] if ghsa.lower() in x["url"].lower()]
        expected=(version(lo),True,version(hi),False)
        comparable=[]
        for x in matches:
            try: comparable.append(bounds(x["range"])==expected and x["affected"] is False)
            except Hold: comparable.append(False)
        check={"id":ident,"advisory":ghsa,"introduced":lo,"fixed":hi,"pin":TARGETS[ident],
               "matching_entries":matches,"published_range_matched":any(comparable)}
        R["known_comparisons"].append(check)
        if not check["published_range_matched"]: R["unknowns"].append({"id":ident,"advisory":ghsa,"hold":"KNOWN_RANGE_NOT_MATCHED"})
    R["affected_pins"]=[k for k,v in R["results"].items() if v["affected_count"]]
    R["zero_entry_pins"]=[k for k,v in R["results"].items() if not v["entries"]]
    need(len(R["requests"])==4 and all(x.get("complete") for x in R["pages"]),"INCOMPLETE_FEED")
    need(not R["unknowns"] and not R["affected_pins"],"SECURITY_HOLD")
    R["status"]="ADVISORY_METADATA_REVIEW_REQUIRED"

if __name__=="__main__":
    raise SystemExit("D130_STATIC_ONLY: consumed D129 runner disabled")

if __name__=="__main__":
    try:
        main()
    except Exception as e:
        R["status"]="HELD"; R["error"]=str(e) if isinstance(e,Hold) else type(e).__name__
    finally:
        R["finished_utc"]=dt.datetime.now(dt.timezone.utc).isoformat()
        R["elapsed_seconds"]=round(time.monotonic()-START,6)
        R["cleanup"]=True
        print("LAP_D129_SIGNALR_ADVISORY_RECEIPT "+json.dumps(R,separators=(",",":"),ensure_ascii=True),flush=True)
    sys.exit(0 if R["status"]=="ADVISORY_METADATA_REVIEW_REQUIRED" else 1)
