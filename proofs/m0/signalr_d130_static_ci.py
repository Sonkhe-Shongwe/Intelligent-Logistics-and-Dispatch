"""D-130: exact SignalR archives, static inspection only; never load package code."""
import datetime as dt
import base64
import stat
import subprocess
import tempfile
import zipfile
import xml.etree.ElementTree as ET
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

OP="LAP-P013-SIGNALR-STATIC-ONCE-20261129-D130"
BRANCH="refs/heads/qa/p0-13-signalr-static-d130-20261129"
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
    need(time.monotonic()-START<780,"CONTROLLER_DEADLINE")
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
        req=urllib.request.Request(url,method="GET",headers={"Accept-Encoding":"gzip","User-Agent":"LaPioche-D130-static-only/1.0"})
        with OPENER.open(req,timeout=30) as resp:
            rec["status"]=resp.status
            need(resp.status==200 and resp.geturl()==url,"HTTP_RESPONSE")
            enc=resp.headers.get("Content-Encoding","identity").lower()
            need(enc in ("gzip","identity"),"ENCODING")
            rec["encoding"]=enc
            length=resp.headers.get("Content-Length")
            if length is not None: need(length.isdigit() and int(length)<=cap,"WIRE_LENGTH_CAP")
            while True:
                deadline()
                need(time.monotonic()-tick<30,"REQUEST_DEADLINE")
                if len(buf)==cap:
                    need(length is not None and int(length)==cap,"WIRE_CAP_BOUNDARY")
                    break
                chunk=resp.read(min(65536,cap-len(buf)))
                if not chunk: break
                buf.extend(chunk)
                rec["wire_bytes"]=len(buf)
            need(length is None or len(buf)==int(length),"CONTENT_LENGTH_MISMATCH")
            need(time.monotonic()-tick<=30,"REQUEST_DEADLINE")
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
def audit():
    need(sys.platform=="win32" and os.environ.get("GITHUB_ACTIONS")=="true"
         and os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted" and os.environ.get("RUNNER_OS")=="Windows"
         and os.environ.get("RUNNER_ARCH")=="X64" and os.environ.get("GITHUB_REPOSITORY")=="Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch"
         and os.environ.get("GITHUB_EVENT_NAME")=="push" and R["run_attempt"]=="1"
         and os.environ.get("GITHUB_REF")==BRANCH and os.environ.get("LAP_PUBLIC_PILOT")=="true"
         and os.environ.get("LAP_D130_APPROVAL")==OP,"APPROVAL_RUNNER_GATE")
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
        matches=[x for x in R["results"][ident]["entries"] if x["url"].lower()=="https://github.com/advisories/"+ghsa.lower()]
        expected=(version(lo),True,version(hi),False)
        comparable=[]
        for x in matches:
            try:
                lo_v,li,hi_v,ui=bounds(x["range"])
                previous="10.0."+str(int(hi.split(".")[-1])-1)
                comparable.append(lo_v==version(lo) and li and
                    ((hi_v==version(hi) and not ui) or (hi_v==version(previous) and ui))
                    and x["affected"] is False and not affected(TARGETS[ident],"["+lo+","+hi+")"))
            except Hold: comparable.append(False)
        check={"id":ident,"advisory":ghsa,"introduced":lo,"fixed":hi,"pin":TARGETS[ident],
               "matching_entries":matches,"published_range_matched":any(comparable)}
        R["known_comparisons"].append(check)
        if not check["published_range_matched"]: R["unknowns"].append({"id":ident,"advisory":ghsa,"hold":"KNOWN_RANGE_NOT_MATCHED"})
    R["affected_pins"]=[k for k,v in R["results"].items() if v["affected_count"]]
    R["zero_entry_pins"]=[k for k,v in R["results"].items() if not v["entries"]]
    need(len(R["requests"])==4 and all(x.get("complete") for x in R["pages"]),"INCOMPLETE_FEED")
    need(not R["unknowns"] and not R["affected_pins"],"SECURITY_HOLD")
    R["advisory_status"]="EXACT_PIN_SNAPSHOT_REVIEW_REQUIRED"


FEED=INDEX
CERTS = (
    "0E5F38F57DC1BCC806D8494F4F90FBCEDD988B46760709CBEEC6F4219AA6157D",
    "5A2901D6ADA3D18260B9C6DFE2133C95D74B9EEF6AE0E5DC334C8454D1477DF4",
    "1F4B311D9ACC115C8DC8018B5A49E00FCE6DA8E2855F9F014CA6F34570BC482D",
)
def configuration():
    certificates = "\n".join('      <certificate fingerprint="%s" hashAlgorithm="SHA256" allowUntrustedRoot="false" />' %
                             fp for fp in CERTS)
    return """<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <config><add key="signatureValidationMode" value="require" /></config>
  <packageSources><clear /><add key="nuget.org" value="%s" protocolVersion="3" /></packageSources>
  <auditSources><clear /><add key="nuget.org" value="%s" /></auditSources>
  <fallbackPackageFolders><clear /></fallbackPackageFolders>
  <packageSourceMapping><packageSource key="nuget.org"><package pattern="*" /></packageSource></packageSourceMapping>
  <trustedSigners><repository name="nuget.org" serviceIndex="%s">
%s
  </repository></trustedSigners>
</configuration>
""" % (FEED, FEED, FEED, certificates)

def clean_env(root):
    keys = {"systemroot","windir","path","pathext","comspec","systemdrive","os",
            "processor_architecture","processor_identifier","number_of_processors",
            "programfiles","programfiles(x86)","programw6432","commonprogramfiles",
            "commonprogramfiles(x86)","commonprogramw6432"}
    env = {k:v for k,v in os.environ.items() if k.lower() in keys}
    for name in ("cli","home","appdata","localappdata","temp","packages","http","plugins","scratch"):
        (root/name).mkdir()
    env.update(DOTNET_CLI_HOME=str(root/"cli"), USERPROFILE=str(root/"home"), HOME=str(root/"home"),
               APPDATA=str(root/"appdata"), LOCALAPPDATA=str(root/"localappdata"),
               TEMP=str(root/"temp"), TMP=str(root/"temp"),
               DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1",
               DOTNET_GENERATE_ASPNET_CERTIFICATE="false", DOTNET_CLI_UI_LANGUAGE="en-US",
               DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="true", MSBUILDDISABLENODEREUSE="1",
               NUGET_PACKAGES=str(root/"packages"), NUGET_HTTP_CACHE_PATH=str(root/"http"),
               NUGET_PLUGINS_CACHE_PATH=str(root/"plugins"), NUGET_SCRATCH=str(root/"scratch"))
    return env

EXPECTED={
  "microsoft.aspnetcore.signalr.client": {
    ".netframework4.6.2": [
      {
        "id": "microsoft.aspnetcore.signalr.client.core",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.aspnetcore.http.connections.client",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "net10.0": [
      {
        "id": "microsoft.aspnetcore.signalr.client.core",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.aspnetcore.http.connections.client",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "netstandard2.0": [
      {
        "id": "microsoft.aspnetcore.signalr.client.core",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.aspnetcore.http.connections.client",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ]
  },
  "microsoft.aspnetcore.signalr.client.core": {
    ".netframework4.6.2": [
      {
        "id": "microsoft.aspnetcore.signalr.protocols.json",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.aspnetcore.signalr.common",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.bcl.timeprovider",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.dependencyinjection",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.logging",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.threading.channels",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "net10.0": [
      {
        "id": "microsoft.aspnetcore.signalr.protocols.json",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.aspnetcore.signalr.common",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.dependencyinjection",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.logging",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "netstandard2.0": [
      {
        "id": "microsoft.aspnetcore.signalr.protocols.json",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.aspnetcore.signalr.common",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.bcl.timeprovider",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.dependencyinjection",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.logging",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.threading.channels",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "netstandard2.1": [
      {
        "id": "microsoft.aspnetcore.signalr.protocols.json",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.aspnetcore.signalr.common",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.bcl.timeprovider",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.dependencyinjection",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.logging",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.threading.channels",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ]
  },
  "microsoft.aspnetcore.http.connections.client": {
    ".netframework4.6.2": [
      {
        "id": "microsoft.aspnetcore.http.connections.common",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.logging.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.options",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.net.http",
        "range": "4.3.4",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.net.serversentevents",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.runtime.interopservices.runtimeinformation",
        "range": "4.3.0",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "net10.0": [
      {
        "id": "microsoft.aspnetcore.http.connections.common",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.logging.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.options",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "netstandard2.0": [
      {
        "id": "microsoft.aspnetcore.http.connections.common",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.logging.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.options",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.net.serversentevents",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "netstandard2.1": [
      {
        "id": "microsoft.aspnetcore.http.connections.common",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.logging.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.options",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.net.serversentevents",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ]
  },
  "microsoft.aspnetcore.signalr.protocols.json": {
    ".netframework4.6.2": [
      {
        "id": "microsoft.aspnetcore.signalr.common",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "net10.0": [
      {
        "id": "microsoft.aspnetcore.signalr.common",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "netstandard2.0": [
      {
        "id": "microsoft.aspnetcore.signalr.common",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ]
  },
  "microsoft.aspnetcore.signalr.common": {
    ".netframework4.6.2": [
      {
        "id": "microsoft.aspnetcore.connections.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.options",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.net.sockets",
        "range": "4.3.0",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.text.json",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "net10.0": [
      {
        "id": "microsoft.aspnetcore.connections.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.options",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "netstandard2.0": [
      {
        "id": "microsoft.aspnetcore.connections.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.options",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.text.json",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ]
  },
  "microsoft.extensions.dependencyinjection": {
    ".netframework4.6.2": [
      {
        "id": "microsoft.bcl.asyncinterfaces",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.dependencyinjection.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.threading.tasks.extensions",
        "range": "4.6.3",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "net8.0": [
      {
        "id": "microsoft.extensions.dependencyinjection.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "net9.0": [
      {
        "id": "microsoft.extensions.dependencyinjection.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "net10.0": [
      {
        "id": "microsoft.extensions.dependencyinjection.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "netstandard2.0": [
      {
        "id": "microsoft.bcl.asyncinterfaces",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.dependencyinjection.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.threading.tasks.extensions",
        "range": "4.6.3",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "netstandard2.1": [
      {
        "id": "microsoft.extensions.dependencyinjection.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ]
  },
  "microsoft.extensions.logging": {
    ".netframework4.6.2": [
      {
        "id": "microsoft.bcl.asyncinterfaces",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.dependencyinjection",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.logging.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.options",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.diagnostics.diagnosticsource",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.valuetuple",
        "range": "4.6.2",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "net8.0": [
      {
        "id": "microsoft.extensions.dependencyinjection",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.logging.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.options",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "net9.0": [
      {
        "id": "microsoft.extensions.dependencyinjection",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.logging.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.options",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "net10.0": [
      {
        "id": "microsoft.extensions.dependencyinjection",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.logging.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.options",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "netstandard2.0": [
      {
        "id": "microsoft.bcl.asyncinterfaces",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.dependencyinjection",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.logging.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.options",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.diagnostics.diagnosticsource",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "netstandard2.1": [
      {
        "id": "microsoft.extensions.dependencyinjection",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.logging.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.options",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.diagnostics.diagnosticsource",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ]
  },
  "microsoft.aspnetcore.http.connections.common": {
    ".netframework4.6.2": [
      {
        "id": "microsoft.aspnetcore.connections.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.text.json",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "net10.0": [
      {
        "id": "microsoft.aspnetcore.connections.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "netstandard2.0": [
      {
        "id": "microsoft.aspnetcore.connections.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.text.json",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ]
  },
  "microsoft.extensions.logging.abstractions": {
    ".netframework4.6.2": [
      {
        "id": "microsoft.extensions.dependencyinjection.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.diagnostics.diagnosticsource",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.buffers",
        "range": "4.6.1",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.memory",
        "range": "4.6.3",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "net8.0": [
      {
        "id": "microsoft.extensions.dependencyinjection.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.diagnostics.diagnosticsource",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "net9.0": [
      {
        "id": "microsoft.extensions.dependencyinjection.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.diagnostics.diagnosticsource",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "net10.0": [
      {
        "id": "microsoft.extensions.dependencyinjection.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "netstandard2.0": [
      {
        "id": "microsoft.extensions.dependencyinjection.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.diagnostics.diagnosticsource",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.buffers",
        "range": "4.6.1",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.memory",
        "range": "4.6.3",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ]
  },
  "microsoft.extensions.options": {
    ".netframework4.6.2": [
      {
        "id": "microsoft.extensions.dependencyinjection.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.primitives",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.valuetuple",
        "range": "4.6.2",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "net8.0": [
      {
        "id": "microsoft.extensions.dependencyinjection.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.primitives",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "net9.0": [
      {
        "id": "microsoft.extensions.dependencyinjection.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.primitives",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "net10.0": [
      {
        "id": "microsoft.extensions.dependencyinjection.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.primitives",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "netstandard2.0": [
      {
        "id": "microsoft.extensions.dependencyinjection.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.primitives",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.componentmodel.annotations",
        "range": "5.0.0",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "netstandard2.1": [
      {
        "id": "microsoft.extensions.dependencyinjection.abstractions",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.extensions.primitives",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.componentmodel.annotations",
        "range": "5.0.0",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ]
  },
  "microsoft.aspnetcore.connections.abstractions": {
    ".netframework4.6.2": [
      {
        "id": "microsoft.extensions.features",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.bcl.asyncinterfaces",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.io.pipelines",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "net10.0": [
      {
        "id": "microsoft.extensions.features",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "netstandard2.0": [
      {
        "id": "microsoft.extensions.features",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.bcl.asyncinterfaces",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.io.pipelines",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "netstandard2.1": [
      {
        "id": "microsoft.extensions.features",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "microsoft.bcl.asyncinterfaces",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.io.pipelines",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ]
  },
  "microsoft.extensions.dependencyinjection.abstractions": {
    ".netframework4.6.2": [
      {
        "id": "microsoft.bcl.asyncinterfaces",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.threading.tasks.extensions",
        "range": "4.6.3",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "net8.0": [],
    "net9.0": [],
    "net10.0": [],
    "netstandard2.0": [
      {
        "id": "microsoft.bcl.asyncinterfaces",
        "range": "10.0.15",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.threading.tasks.extensions",
        "range": "4.6.3",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "netstandard2.1": []
  },
  "microsoft.extensions.primitives": {
    ".netframework4.6.2": [
      {
        "id": "system.memory",
        "range": "4.6.3",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.runtime.compilerservices.unsafe",
        "range": "6.1.2",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ],
    "net8.0": [],
    "net9.0": [],
    "net10.0": [],
    "netstandard2.0": [
      {
        "id": "system.memory",
        "range": "4.6.3",
        "include": None,
        "exclude": "Build,Analyzers"
      },
      {
        "id": "system.runtime.compilerservices.unsafe",
        "range": "6.1.2",
        "include": None,
        "exclude": "Build,Analyzers"
      }
    ]
  },
  "microsoft.extensions.features": {
    ".netframework4.6.2": [],
    "net10.0": [],
    "netstandard2.0": []
  }
}

MAX_ARCHIVES=128*M
MAX_ARCHIVE=16*M
MAX_EXPANDED=128*M
MAX_TOTAL_EXPANDED=512*M
R.update({"packages":[],"archive_requests":[],"archive_bytes":0,"expanded_bytes":0,
          "peak_observed_temporary_bytes":0,"commands":[],"signed_content_holds":[]})
def sample(root):
    deadline()
    total=0
    for p in root.rglob("*"):
        need(not p.is_symlink(),"TEMP_SYMLINK")
        if p.is_file(): total+=p.stat().st_size
    R["peak_observed_temporary_bytes"]=max(R["peak_observed_temporary_bytes"],total)
    need(total<=512*M,"TEMP_CAP")
def command(dotnet,args,root,env,label,limit):
    deadline()
    start=time.monotonic()
    # Bound tool output on disk; sample during execution and stop on limit.
    out=root/"command-output.txt"
    p=None
    try:
        with out.open("wb") as fp:
            p=subprocess.Popen([dotnet,*map(str,args)],cwd=root,env=env,stdout=fp,stderr=subprocess.STDOUT)
            while p.poll() is None:
                sample(root)
                need(out.stat().st_size<=M,"COMMAND_OUTPUT_CAP")
                need(time.monotonic()-start<limit,"COMMAND_TIMEOUT")
                time.sleep(.1)
        need(out.stat().st_size<=M,"COMMAND_OUTPUT_CAP")
        raw=out.read_bytes()
        output=raw.decode("utf-8",errors="replace").replace(str(root),"<temporary>").replace(str(pathlib.Path.home()),"<home>")
        R["commands"].append({"name":label,"exit_code":p.returncode,"elapsed_seconds":round(time.monotonic()-start,3),
            "output_sha256":hashlib.sha256(raw).hexdigest(),"nuget_codes":sorted(set(re.findall(r"NU\d{4}",output)))})
        need(p.returncode==0,"COMMAND_FAILURE_"+label)
        return output
    finally:
        if p is not None and p.poll() is None:
            p.kill(); p.wait(timeout=10)
        if out.exists(): out.unlink()
def download(ident,path,root,item):
    deadline()
    need(ident in EXPECTED and TARGETS[ident]=="10.0.15","ARCHIVE_PIN")
    url="https://api.nuget.org/v3-flatcontainer/"+ident+"/10.0.15/"+ident+".10.0.15.nupkg"
    need(len(R["archive_requests"])<14 and len(R["requests"])==4 and
         all(x["url"]!=url for x in R["archive_requests"]),"ARCHIVE_REQUEST_CAP")
    cap=min(MAX_ARCHIVE,MAX_ARCHIVES-R["archive_bytes"])
    need(cap>0,"ARCHIVE_TOTAL_CAP")
    rec={"url":url,"status":None,"bytes":0}
    R["archive_requests"].append(rec); R["archive_acquisition"]=True
    h256=hashlib.sha256(); h512=hashlib.sha512(); start=time.monotonic()
    try:
        req=urllib.request.Request(url,method="GET",headers={"Accept-Encoding":"identity","User-Agent":"LaPioche-D130-static-only/1.0"})
        with OPENER.open(req,timeout=30) as resp,path.open("xb") as out:
            rec["status"]=resp.status
            need(resp.status==200 and resp.geturl()==url and resp.headers.get("Content-Encoding","identity").lower()=="identity","ARCHIVE_HTTP")
            length=resp.headers.get("Content-Length")
            if length is not None: need(length.isdigit() and int(length)<=cap,"ARCHIVE_LENGTH_CAP")
            while True:
                deadline()
                need(time.monotonic()-start<30,"ARCHIVE_REQUEST_DEADLINE")
                if rec["bytes"]==cap:
                    need(length is not None and int(length)==cap,"ARCHIVE_CAP_BOUNDARY")
                    break
                data=resp.read(min(65536,cap-rec["bytes"]))
                if not data: break
                out.write(data); h256.update(data); h512.update(data)
                rec["bytes"]+=len(data); R["archive_bytes"]+=len(data)
                sample(root)
            need(length is None or rec["bytes"]==int(length),"ARCHIVE_LENGTH_MISMATCH")
            need(time.monotonic()-start<=30,"ARCHIVE_REQUEST_DEADLINE")
        need(rec["bytes"]>0,"EMPTY_ARCHIVE")
        item.update(bytes=rec["bytes"],raw_archive_sha256=h256.hexdigest(),
                    raw_archive_sha512=base64.b64encode(h512.digest()).decode("ascii"))
    except urllib.error.HTTPError as e:
        rec["status"]=e.code; e.close()
        raise Hold("ARCHIVE_HTTP_"+str(e.code)) from None
    finally:
        rec["elapsed_seconds"]=round(time.monotonic()-start,6)
def local(tag): return tag.rsplit("}",1)[-1]
def child(node,name): return next((x for x in node if local(x.tag)==name),None)
def val(node,name):
    x=child(node,name)
    return (x.text or "").strip() if x is not None else ""
def tfm(s):
    s=s.strip().lower().replace(" ","")
    for prefix in (".netcoreapp,version=v",".netcoreapp"):
        if s.startswith(prefix): return "net"+s[len(prefix):]
    if s.startswith(".netstandard,version=v"): return "netstandard"+s[len(".netstandard,version=v"):]
    if s.startswith(".netstandard"): return "netstandard"+s[len(".netstandard"):]
    return s
def deps(group):
    return [{"id":d.get("id","").lower(),"range":d.get("version",""),"include":d.get("include"),"exclude":d.get("exclude")}
            for d in group if local(d.tag)=="dependency"]
def manifest(data,ident):
    need(b"<!DOCTYPE" not in data.upper() and b"<!ENTITY" not in data.upper(),"XML_DECLARATION")
    md=child(ET.fromstring(data),"metadata")
    need(md is not None and val(md,"id").lower()==ident and val(md,"version")=="10.0.15","NUSPEC_IDENTITY")
    repo=child(md,"repository"); lic=child(md,"license")
    need(repo is not None and repo.get("url")=="https://github.com/dotnet/dotnet" and
         repo.get("commit")=="8e0f8ed2312954727f8919d7d1c2f78b483b4ee7","REPOSITORY_MISMATCH")
    need(lic is not None and lic.get("type")=="expression" and (lic.text or "").strip()=="MIT","LICENCE_MISMATCH")
    groups={}; d=child(md,"dependencies")
    if d is not None:
        for g in d:
            if local(g.tag)=="group":
                k=tfm(g.get("targetFramework",""))
                need(k not in groups,"DUPLICATE_TFM")
                groups[k]=deps(g)
        direct=deps(d)
        if direct:
            need("" not in groups,"MIXED_DEPENDENCY_GROUP")
            groups[""]=direct
    if not groups: groups[""]=[]
    def canonical(g):
        return {k:sorted(v,key=lambda x:json.dumps(x,sort_keys=True)) for k,v in g.items()}
    need(canonical(groups)==canonical(EXPECTED[ident]),"MANIFEST_GRAPH_MISMATCH")
    return {"id":val(md,"id"),"version":val(md,"version"),"licence_expression":"MIT",
            "licence_url":val(md,"licenseUrl"),"repository":dict(repo.attrib),
            "dependency_groups":groups,"matches_d128":True}
def inspect(path,ident,item):
    with zipfile.ZipFile(path) as z:
        infos=z.infolist(); total=sum(x.file_size for x in infos)
        need(0<len(infos)<=5000 and total<=MAX_EXPANDED and R["expanded_bytes"]+total<=MAX_TOTAL_EXPANDED,"ZIP_EXPANSION_CAP")
        seen=set(); members=[]; rights=[]; dll=[]; assets=[]; special=[]; manifests=[]
        for info in infos:
            deadline()
            name=info.filename; low=name.casefold()
            seg=name.rstrip("/").split("/")
            need(name and not name.startswith("/") and "\\" not in name and ":" not in name and
                 all(x not in ("",".","..") and not x.endswith((" ",".")) for x in seg) and
                 not any(ord(x)<32 for x in name),"ZIP_PATH")
            need(low.rstrip("/") not in seen,"ZIP_DUPLICATE")
            seen.add(low.rstrip("/"))
            mode=(info.external_attr>>16)&0xffff
            need(stat.S_IFMT(mode) in (0,stat.S_IFREG,stat.S_IFDIR) and not(info.flag_bits&1),"ZIP_LINK_OR_ENCRYPTION")
            if info.is_dir(): continue
            need(info.file_size<=MAX_EXPANDED and info.file_size<=max(info.compress_size,1)*1000,"ZIP_MEMBER_CAP")
            h=hashlib.sha256(); n=0
            # All files are streamed in memory; no extraction or binary loading.
            with z.open(info) as stream:
                while True:
                    deadline()
                    block=stream.read(65536)
                    if not block: break
                    n+=len(block); need(n<=info.file_size,"ZIP_SIZE_MISMATCH"); h.update(block)
            need(n==info.file_size,"ZIP_SIZE_MISMATCH")
            row={"path":name,"bytes":n,"sha256":h.hexdigest()}
            members.append(row)
            if low.endswith(".dll"): dll.append(row)
            first=low.split("/")[0]
            if first in ("lib","ref","runtimes"): assets.append(row)
            if first in ("build","buildtransitive","buildmultitargeting","analyzers","tools","contentfiles","native") or "/native/" in low or low.endswith((".props",".targets",".tasks",".ps1",".cmd",".bat",".sh",".exe",".so",".dylib")):
                special.append(row)
            if low.endswith(".nuspec") and "/" not in low: manifests.append(info)
            if any(x in low.rsplit("/",1)[-1] for x in ("license","licence","notice","thirdparty","third-party","copying")):
                need(n<=2*M,"RIGHTS_DOCUMENT_CAP")
                data=z.read(info)
                try: txt=data.decode("utf-8-sig")
                except UnicodeDecodeError: txt=data.decode("utf-16") if data.startswith((b"\xff\xfe",b"\xfe\xff")) else data.decode("utf-8",errors="replace")
                lc=txt.lower()
                rights.append({**row,"text_decoded":True,"mit_permission_phrase":"permission is hereby granted" in lc,
                    "mit_notice_condition":"copyright notice" in lc and "permission notice" in lc,
                    "warranty_disclaimer":"as is" in lc and "warranty" in lc,
                    "third_party_notice":("third" in low and "notice" in low) or "third party" in lc or "third-party" in lc,
                    "other_licence_markers":[x for x in ("apache license","bsd","gnu general public license","mozilla public license","creative commons","unicode license","openssl license") if x in lc],
                    "rights_review_required":True})
        need(len(manifests)==1 and manifests[0].file_size<=M,"NUSPEC_COUNT_OR_SIZE")
        need(".signature.p7s" in seen,"SIGNATURE_ENTRY_MISSING")
        item.update(manifest=manifest(z.read(manifests[0]),ident),member_count=len(infos),
                    expanded_bytes=total,member_hashes=members,rights_documents=rights,
                    embedded_dlls=dll,target_assets=assets,special_assets=special)
        R["expanded_bytes"]+=total
        need(any(x["mit_permission_phrase"] and x["mit_notice_condition"] and x["warranty_disclaimer"] for x in rights),"MIT_TEXT_NOT_IDENTIFIED")
        need(any(x["path"].lower().startswith(("lib/net10.0/","ref/net10.0/")) and x["path"].lower().endswith(".dll") for x in assets),"NET10_ASSET_MISSING")
def main():
    audit()
    need(R.get("advisory_status")=="EXACT_PIN_SNAPSHOT_REVIEW_REQUIRED","ADVISORY_GATE")
    dotnet=shutil.which("dotnet.exe")
    need(dotnet is not None,"SDK_MISSING")
    root=None
    try:
        with tempfile.TemporaryDirectory(prefix="lapioche-d130-",dir=os.environ["RUNNER_TEMP"]) as tmp:
            root=pathlib.Path(tmp); R["temporary_files_written"]=True
            env=clean_env(root)
            # No package sources for verification; trust roots and certificate fingerprints retained.
            config=root/"NuGet.Config"
            config.write_text(configuration().replace('<packageSources><clear /><add key="nuget.org" value="%s" protocolVersion="3" /></packageSources>'%FEED,'<packageSources><clear /></packageSources>'),encoding="utf-8")
            (root/"global.json").write_text(json.dumps({"sdk":{"version":"10.0.404","rollForward":"disable"}}),encoding="utf-8")
            R["sdk"]=command(dotnet,["--version"],root,env,"sdk_version",30).strip()
            need(R["sdk"]=="10.0.404","SDK_VERSION_MISMATCH")
            R["trust_settings"]={"require_signature":True,"repository":"nuget.org","fingerprints":CERTS,
                                 "allow_untrusted_root":False,"package_sources_cleared":True,"revocation_mode":"SDK default"}
            for ident in sorted(EXPECTED):
                item={"id":ident,"version":"10.0.15","status":"HELD"}
                R["packages"].append(item)
                path=root/(ident+".10.0.15.nupkg")
                try:
                    download(ident,path,root,item)
                    inspect(path,ident,item)
                    output=command(dotnet,["nuget","verify",path,"--all","--verbosity","detailed","--configfile",config],root,env,"verify:"+ident,45)
                    hashes=list(dict.fromkeys(re.findall(r"(?im)content hash\s*:\s*([A-Za-z0-9+/]{86}==)",output)))
                    compact=re.sub(r"[^A-Fa-f0-9]","",output).upper()
                    fingerprints=[x for x in CERTS if x in compact]
                    item["signature_verification"]={"exit_code":0,"reported_content_hashes":hashes,
                        "reviewed_fingerprints_seen":fingerprints,"output":output[-12000:]}
                    need(fingerprints and "repository" in output.lower() and "successfully verified" in output.lower() and not re.search(r"\bNU\d{4}\b",output),"SIGNER_OR_TRUST_UNRESOLVED")
                    if len(hashes)!=1:
                        R["signed_content_holds"].append(ident)
                        item["status"]="STATIC_INSPECTED_LOCK_BINDING_HELD"
                    else:
                        item["status"]="STATIC_INSPECTED_REVIEW_REQUIRED"
                finally:
                    if path.exists(): path.unlink()
                    sample(root)
            need(len(R["packages"])==14 and len(R["archive_requests"])==14,"PACKAGE_COUNT")
            need(not R["signed_content_holds"],"SIGNED_CONTENT_LOCK_BINDING_HELD")
            R["status"]="STATIC_REVIEW_REQUIRED"
    finally:
        R["cleanup"]=root is None or not root.exists()
if __name__=="__main__":
    raise SystemExit("D131_TEXT_ONLY: consumed D130 runner disabled")

if __name__=="__main__":
    try:
        main()
    except Exception as e:
        R["status"]="HELD"
        R["error"]=str(e) if isinstance(e,Hold) else type(e).__name__
    finally:
        R.setdefault("cleanup",True)
        R["finished_utc"]=dt.datetime.now(dt.timezone.utc).isoformat()
        R["elapsed_seconds"]=round(time.monotonic()-START,6)
        print("LAP_D130_SIGNALR_STATIC_RECEIPT "+json.dumps(R,separators=(",",":"),ensure_ascii=True),flush=True)
    sys.exit(0 if R["status"]=="STATIC_REVIEW_REQUIRED" and R["cleanup"] else 1)
