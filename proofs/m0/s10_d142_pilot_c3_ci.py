"""D-142 short browser joint pilot; existing locks and pinned browser bundle."""
import datetime as dt
import base64
import stat
import ctypes
from ctypes import wintypes
import socket
import tarfile
import email.utils
import secrets
import ntpath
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
import threading
import urllib.error
import urllib.parse
import urllib.request

OP="LAP-P013-S10-PILOT-D142-C3-20261130"
BRANCH="refs/heads/qa/p0-13-s10-pilot-d142-c3-20261130"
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
   "restore_issued":False,"restore_command_passed":False,"build_compile_runtime":False,"persistent_cache":False,"artifact_upload":False}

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
        req=urllib.request.Request(url,method="GET",headers={"Accept-Encoding":"gzip","User-Agent":"LaPioche-D138-restore-isolation/1.0"})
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
         and os.environ.get("LAP_D142_PILOT_C3_APPROVAL")==OP,"APPROVAL_RUNNER_GATE")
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
MAX_ARCHIVE=32*M
MAX_EXPANDED=128*M
MAX_TOTAL_EXPANDED=512*M
R.update({"packages":[],"archive_requests":[],"archive_bytes":0,"expanded_bytes":0,
          "peak_observed_temporary_bytes":0,"commands":[],"signed_content_holds":[]})
SAMPLE_ROOT=None
def sample(root):
    root=SAMPLE_ROOT or root
    deadline()
    total=0
    for p in root.rglob("*"):
        try:
            need(not p.is_symlink(),"TEMP_SYMLINK")
            if p.is_file(): total+=p.stat().st_size
        except FileNotFoundError:pass
    R["peak_observed_temporary_bytes"]=max(R["peak_observed_temporary_bytes"],total)
    need(total<=1024*M,"TEMP_CAP")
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
            "output_sha256":hashlib.sha256(raw).hexdigest(),"nuget_codes":sorted(set(re.findall(r"NU\d{4}",output))),
            "diagnostics":[line[:400] for line in output.splitlines() if re.search(r"(?i)\b(error|warning|failed)\b",line)][:12] if p.returncode else []})
        if label=="transport":
            lines=[line for line in output.splitlines() if line.startswith("{")]
            if len(lines)==1:
                try: R["transport"]=json.loads(lines[0],object_pairs_hook=unique)
                except (ValueError,Hold): pass
        need(p.returncode==0,"COMMAND_FAILURE_"+label)
        return output
    finally:
        if p is not None and p.poll() is None:
            system32=pathlib.Path(os.environ["SystemRoot"])/"System32"/"taskkill.exe"
            subprocess.run([str(system32),"/PID",str(p.pid),"/T","/F"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10,check=False)
            if p.poll() is None: p.kill()
            p.wait(timeout=10)
        if out.exists(): out.unlink()
def download(ident,path,root,item):
    deadline()
    need(ident in PINS and TARGETS[ident]==PINS[ident]["version"],"ARCHIVE_PIN")
    v=TARGETS[ident]
    url="https://api.nuget.org/v3-flatcontainer/"+ident+"/"+v+"/"+ident+"."+v+".nupkg"
    need(len(R["archive_requests"])<27 and len(R["requests"])==4 and
         all(x["url"]!=url for x in R["archive_requests"]),"ARCHIVE_REQUEST_CAP")
    cap=min(MAX_ARCHIVE,MAX_ARCHIVES-R["archive_bytes"])
    need(cap>0,"ARCHIVE_TOTAL_CAP")
    rec={"url":url,"status":None,"bytes":0}
    R["archive_requests"].append(rec); R["archive_acquisition"]=True
    h256=hashlib.sha256(); h512=hashlib.sha512(); start=time.monotonic()
    try:
        req=urllib.request.Request(url,method="GET",headers={"Accept-Encoding":"identity","User-Agent":"LaPioche-D138-restore-isolation/1.0"})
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
                out.write(data); out.flush(); h256.update(data); h512.update(data)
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

PINS={
  "microsoft.aspnetcore.connections.abstractions": {
    "id": "Microsoft.AspNetCore.Connections.Abstractions",
    "bytes": 163559,
    "sha256": "7b57eec623ed79ca798f5f203b084b135498b31116ae0b96cb70e6eb414d47f2",
    "sha512": "AH8gDY8s0/9G0JLwHYIUDCnUPTt93rpS7nziSGc5Vn9XRWS23kiGXCyegcw9XA6NT1WzAJjYEnDoBm3u8DH92Q==",
    "signed": "gdR+wQ8UudWmp0zMxPYCQatkM6W8zkPQJQe/UpC2r4AQfJaB8CEKDVSnfqU6bdF4qhWtNHC9Qf0TCbWAaVCOCQ==",
    "dll": [
      {
        "path": "lib/net10.0/Microsoft.AspNetCore.Connections.Abstractions.dll",
        "bytes": 43344,
        "sha256": "ecd4b44008553830f54bea1293e6ba3ecfef28275c01a9f562fd63ac6c361d4d"
      }
    ],
    "notices": [
      {
        "path": "THIRD-PARTY-NOTICES.TXT",
        "bytes": 56748,
        "sha256": "307d014f65d8482314f1400ddeae7a0cbabb96c2207bcc77f6233cc10588e5d9"
      }
    ]
  },
  "microsoft.aspnetcore.http.connections.client": {
    "id": "Microsoft.AspNetCore.Http.Connections.Client",
    "bytes": 252142,
    "sha256": "2731f9493222445b337d9491c488a07adffdce021beea35bfb2cc593e70f151d",
    "sha512": "G320kt/3mQ1qQRnfqE5aRas2Rn0JlIH0ZEYoa8QZOPt9ByJQQm94f8GKAu43h2TH33cKn0HzwBoVxZHT4pQjlw==",
    "signed": "TxR1UiKDHUrKzVmiPrlF5QWROgk1GqmIAxUioZi1QaLi5fAhAgcjbs1odpoKDSfv8RxJXTPmAoQLgObZwighlg==",
    "dll": [
      {
        "path": "lib/net10.0/Microsoft.AspNetCore.Http.Connections.Client.dll",
        "bytes": 116520,
        "sha256": "01e1e412a4db4243003b25225d66a3d258b05cfbfcdfa1bbe0db3285f4363548"
      }
    ],
    "notices": [
      {
        "path": "THIRD-PARTY-NOTICES.TXT",
        "bytes": 56748,
        "sha256": "307d014f65d8482314f1400ddeae7a0cbabb96c2207bcc77f6233cc10588e5d9"
      }
    ]
  },
  "microsoft.aspnetcore.http.connections.common": {
    "id": "Microsoft.AspNetCore.Http.Connections.Common",
    "bytes": 93036,
    "sha256": "2af33129eba09a017f8e99140010ed73d13aa41a47b9c8f3a48db7de3fcb03f7",
    "sha512": "wys821fC0VZOn87i7F2CLi/sjCjYiN6ogzzR9shR4V5xFfVvfrfII+fjQKvUdRKPIXpoeW8aC0IRr+QK/2VryQ==",
    "signed": "lERai3qk54hE7DztFoIMZ9d3E2SJbPwIZcmS+pciOxjHA+X7lW4nQ9+DZHhq8YZuK6DlXEzWzwSuzcinWS4tXA==",
    "dll": [
      {
        "path": "lib/net10.0/Microsoft.AspNetCore.Http.Connections.Common.dll",
        "bytes": 28968,
        "sha256": "63847ce2fa9a9f70ed7cdcb89205d30b847862d8ba28f8674893f2680b20700d"
      }
    ],
    "notices": [
      {
        "path": "THIRD-PARTY-NOTICES.TXT",
        "bytes": 56748,
        "sha256": "307d014f65d8482314f1400ddeae7a0cbabb96c2207bcc77f6233cc10588e5d9"
      }
    ]
  },
  "microsoft.aspnetcore.signalr.client": {
    "id": "Microsoft.AspNetCore.SignalR.Client",
    "bytes": 82786,
    "sha256": "71ed60c5c46cdb165388494c9314f59f28c6ea6c408c53a117d1e37eec321a60",
    "sha512": "q3+vj+ftYYvtsC2xZndOq/6ooMaM6XKzllPYoFpdvlssfgUtyMa0IpERdSyfhB1fGH/4KB904cyOFuIbqrgd4w==",
    "signed": "mmv6w8Gt10Nqd7kz29V0IqnzrcYUeokmt1nufabfOth50LXYB2KNCzqCAfP9GO+iDc3iRuReX418uAnJjuma/A==",
    "dll": [
      {
        "path": "lib/net10.0/Microsoft.AspNetCore.SignalR.Client.dll",
        "bytes": 20776,
        "sha256": "e43bf73704bb62c36d7b6271637641fc175226d7f2128625108836cf3f04ddd1"
      }
    ],
    "notices": [
      {
        "path": "THIRD-PARTY-NOTICES.TXT",
        "bytes": 56748,
        "sha256": "307d014f65d8482314f1400ddeae7a0cbabb96c2207bcc77f6233cc10588e5d9"
      }
    ]
  },
  "microsoft.aspnetcore.signalr.client.core": {
    "id": "Microsoft.AspNetCore.SignalR.Client.Core",
    "bytes": 404405,
    "sha256": "2817b0e05b2743957b2c4f9588e2dbdbf1807baa798858bb6ec1244877ba92c7",
    "sha512": "tzBRppA3hzLjD4keg/jmfykksX7ns/IDgKEJSSK2UR3yrFTj+xv0O34cpCJvGoBcCHkJikkPIoN0Audo0tsmlg==",
    "signed": "z19Lex/ADfsq2XiJoFV1RkVqgmk3P4HTEzDdQmWHxf0Tv5jhzMZXrIxUIure193M1b0mgsQoLbK3bivcQkqKvw==",
    "dll": [
      {
        "path": "lib/net10.0/Microsoft.AspNetCore.SignalR.Client.Core.dll",
        "bytes": 211240,
        "sha256": "e82e983306e23bbf6a9fccf0f368b7574d1e08f48e969f17c84318314f7e1d3b"
      }
    ],
    "notices": [
      {
        "path": "THIRD-PARTY-NOTICES.TXT",
        "bytes": 56748,
        "sha256": "307d014f65d8482314f1400ddeae7a0cbabb96c2207bcc77f6233cc10588e5d9"
      }
    ]
  },
  "microsoft.aspnetcore.signalr.common": {
    "id": "Microsoft.AspNetCore.SignalR.Common",
    "bytes": 122999,
    "sha256": "32deda57bd249cabceed995ba58c9eb986f90eb917a35275a0dd5f512e7ea317",
    "sha512": "sOpe0oYuoVwCJKTLaEpwtL4mrqP9b205SjkUkPnTzbrGGDSrtI40p9qP79D06xf8HDERpdGC80v+tSP8b8DB+Q==",
    "signed": "YJ7JXv0P2NZ72ZrYQ40DI2nPDvSeoVFe51Mgm50sckjF+2IwAgSbEGj+Ekz/ojymkKSNY6jB1Kn4AlQePqNwWg==",
    "dll": [
      {
        "path": "lib/net10.0/Microsoft.AspNetCore.SignalR.Common.dll",
        "bytes": 42792,
        "sha256": "e2fdb6382db77c5c7b9c6b375a73b8c5a3c6465e959517a67a6dbbc4eddfe6f4"
      }
    ],
    "notices": [
      {
        "path": "THIRD-PARTY-NOTICES.TXT",
        "bytes": 56748,
        "sha256": "307d014f65d8482314f1400ddeae7a0cbabb96c2207bcc77f6233cc10588e5d9"
      }
    ]
  },
  "microsoft.aspnetcore.signalr.protocols.json": {
    "id": "Microsoft.AspNetCore.SignalR.Protocols.Json",
    "bytes": 113014,
    "sha256": "6988bd14d0b82ee6a0c7c471c089b3bc84823fbff7029be9bc8a76852d7313f4",
    "sha512": "2nVVw0KW0u2Jra6NADKSOPkHAWgNOtuKGTjBysxjHCZkolGbD92MptrbXUNjbGbtANYW5i6zIbGoE5fgdp3gwQ==",
    "signed": "FrNeCUyhsOQ0qV+s+pWU17MIlVTPU0qMp/c/Bn3zCRkoPoH05QfF3fsR+narKVke4pi5lMs3myEFH8IUZ0M9Mw==",
    "dll": [
      {
        "path": "lib/net10.0/Microsoft.AspNetCore.SignalR.Protocols.Json.dll",
        "bytes": 38184,
        "sha256": "5880de723a57a937679f22da0ba007a34dc678cea68ad970e1f7054403d76cf2"
      }
    ],
    "notices": [
      {
        "path": "THIRD-PARTY-NOTICES.TXT",
        "bytes": 56748,
        "sha256": "307d014f65d8482314f1400ddeae7a0cbabb96c2207bcc77f6233cc10588e5d9"
      }
    ]
  },
  "microsoft.extensions.dependencyinjection": {
    "id": "Microsoft.Extensions.DependencyInjection",
    "bytes": 349626,
    "sha256": "dab1222fd1f7854869ed0c7302f85456c333370115223ab8224b2f5d2bfb6218",
    "sha512": "ksorDyXnMansZdnvkdQ7tVT355WZu5i4TbBZ/dmzB9RMNi5vvu+fpPZmWnQPOpx2NZCpYQ72WLKbqSngmnexVQ==",
    "signed": "7DUIgHeJpBs1RG0hYwWDOImXP03+uPrV5KtyUPxrZsiWadlg95aYijNKCZ2j2UmufQAmN6XEQfx4B/J6TuE7lg==",
    "dll": [
      {
        "path": "lib/net10.0/Microsoft.Extensions.DependencyInjection.dll",
        "bytes": 95528,
        "sha256": "f89a743daecfae9bae17de7d21cd13b886dc7e969a4ae6b174a308ad57e1af71"
      }
    ],
    "notices": [
      {
        "path": "THIRD-PARTY-NOTICES.TXT",
        "bytes": 78041,
        "sha256": "6d15e10a101c6bfff2ab4429ed061bf76c456fc4b23ad6b03e0d0f8377148a21"
      }
    ]
  },
  "microsoft.extensions.dependencyinjection.abstractions": {
    "id": "Microsoft.Extensions.DependencyInjection.Abstractions",
    "bytes": 283999,
    "sha256": "0192135c4c8cf40f6287c64e482e0d0c0e5ee2893ae1624e79f91c034e7b06e2",
    "sha512": "/BgAnpJqGZShUhmN819eO638XinCiSfAhd6msE/Wa3Hp18bj+9YpV7PQiZRXtUYlEWy+fuR8dKCGDxuTtmG1Tw==",
    "signed": "KczR2nV7ooeimtZxAawPht/FJUHnX+uoWy7y4pba+iaRQBwUM2NwtiqZg+/FpZDHUf2RkkzveGkhMTWDNzmDUA==",
    "dll": [
      {
        "path": "lib/net10.0/Microsoft.Extensions.DependencyInjection.Abstractions.dll",
        "bytes": 65872,
        "sha256": "16089974a0a87a0cffffa6a0c778314c21776ca4093ed098bb866c65bd2e75eb"
      }
    ],
    "notices": [
      {
        "path": "THIRD-PARTY-NOTICES.TXT",
        "bytes": 78041,
        "sha256": "6d15e10a101c6bfff2ab4429ed061bf76c456fc4b23ad6b03e0d0f8377148a21"
      }
    ]
  },
  "microsoft.extensions.features": {
    "id": "Microsoft.Extensions.Features",
    "bytes": 91974,
    "sha256": "94064ccd354f4b36bdeddcd9a320e49521d5c72334d78e23784ea0deda31207f",
    "sha512": "sdv7FxQV5lsHPGVMraMWMYz4KeXqMiNgkDwYZ4rNKaZLNN80+HNVZEa/vibLchk1lW7NPsChh9zoSK6AXjwA6Q==",
    "signed": "IJmW3kUfW834XV01Q08fluFhKRfxCw21eyIiF3PCtF3THHSjj8AOOroGCORr0mW0JMH0E389UNdGyssxLcgsKg==",
    "dll": [
      {
        "path": "lib/net10.0/Microsoft.Extensions.Features.dll",
        "bytes": 26448,
        "sha256": "6af47f8efc3ae4abd455ac22d62a371201b0bea5623c11a011c55eb191625743"
      }
    ],
    "notices": [
      {
        "path": "THIRD-PARTY-NOTICES.TXT",
        "bytes": 56748,
        "sha256": "307d014f65d8482314f1400ddeae7a0cbabb96c2207bcc77f6233cc10588e5d9"
      }
    ]
  },
  "microsoft.extensions.logging": {
    "id": "Microsoft.Extensions.Logging",
    "bytes": 228236,
    "sha256": "35248b4aa3017ab98ec3bc7ef63ab4029c7ea208fd5833dc7d6ec01b78f07f04",
    "sha512": "pImcV5GyMudgKp/86Oh/hHSF/gEFZsY+QLU4hBcpCNORw4cykfUiKcNJL2BN/QEE+dLhwSC+kazdhEpTlIranw==",
    "signed": "Vya6t+hqCLeoZsbsJo5FzrEoOTK7syIeuaxLl3F8QagD3sXVxAQgmVEq5+jaA4gQ4yreg27fZ8gJH96bWtxoBQ==",
    "dll": [
      {
        "path": "lib/net10.0/Microsoft.Extensions.Logging.dll",
        "bytes": 51496,
        "sha256": "bdd49b25d0fdfe6561dc60332886dd5526bb9620fd73e08d1d9d3dcddfc96551"
      }
    ],
    "notices": [
      {
        "path": "THIRD-PARTY-NOTICES.TXT",
        "bytes": 78041,
        "sha256": "6d15e10a101c6bfff2ab4429ed061bf76c456fc4b23ad6b03e0d0f8377148a21"
      }
    ]
  },
  "microsoft.extensions.logging.abstractions": {
    "id": "Microsoft.Extensions.Logging.Abstractions",
    "bytes": 807959,
    "sha256": "e4f897f294eaf318276f6e5d16fbd5b9fc5465d9b088007416beef94062f098b",
    "sha512": "BxDcU6n0HWlprUFwWrpkNocsSmojQT9hb+mwDqKdk3CtwTuynGPM0zmRLoWXrE7Z/6QYK5TAVcGLPRp/qukYBg==",
    "signed": "s5xzXGWqqlmmThMnQ1rnmL7QLwbluB2JqX9NaK8C9HPuHzN7kfmiddTRbwts5rQssATkh2B18RrofjeUD8g14A==",
    "dll": [
      {
        "path": "lib/net10.0/Microsoft.Extensions.Logging.Abstractions.dll",
        "bytes": 66856,
        "sha256": "7bccdf600978551f2dda2031b07e57ca8500c6a511685cdde2f3fe92d015d0cc"
      }
    ],
    "notices": [
      {
        "path": "THIRD-PARTY-NOTICES.TXT",
        "bytes": 78041,
        "sha256": "6d15e10a101c6bfff2ab4429ed061bf76c456fc4b23ad6b03e0d0f8377148a21"
      }
    ]
  },
  "microsoft.extensions.options": {
    "id": "Microsoft.Extensions.Options",
    "bytes": 491672,
    "sha256": "f0987e03909500400b6e916daefec5b1efe934a26ec6bf5f060a918d56b4fa63",
    "sha512": "SoCO6AnicoTxVNgs3n10QZh4t9aXzHPdkzytW6yLng53y6WVeP81JVlmmBlXVBhgE0Qpx2mz3aEMUewKsSMQWw==",
    "signed": "vF3ghTChyyX3BDqRFUurk+fn8vZySFmWHm4vIeeOQbBrjnPqWrr5ceyCb1jrGpMasYdcK9IuJskLVQZWBfNxCg==",
    "dll": [
      {
        "path": "lib/net10.0/Microsoft.Extensions.Options.dll",
        "bytes": 65320,
        "sha256": "9efeba66804be6ee5b32e0c0c76cc04f0b98168d44f9441a92541809e6e45271"
      }
    ],
    "notices": [
      {
        "path": "THIRD-PARTY-NOTICES.TXT",
        "bytes": 78041,
        "sha256": "6d15e10a101c6bfff2ab4429ed061bf76c456fc4b23ad6b03e0d0f8377148a21"
      }
    ]
  },
  "microsoft.extensions.primitives": {
    "id": "Microsoft.Extensions.Primitives",
    "bytes": 207121,
    "sha256": "5be133916801ba62ce03dde9367b7a88e0bebf99f844b598fd22b4f6f360f6c5",
    "sha512": "M4UJKPQVXS4uIIf7g3cEyPTSau0hKWp6wXdFOoZ9i7+wiAcfieAjveY0qk1JY03c3Opxj3r+iLRzTKdfXLAAsw==",
    "signed": "NjzLiZ1/bYx8VwLqHxNnCfDTQQbCY7P1dwT7JM5FiANiaSfI6UKHi0/sla+jyRbOIbPAMJkhWQ/9pH3tMf+IrQ==",
    "dll": [
      {
        "path": "lib/net10.0/Microsoft.Extensions.Primitives.dll",
        "bytes": 44880,
        "sha256": "f3b14a9f611092703746f1f5122878582c798094238ce423a56dcc4662c97c46"
      }
    ],
    "notices": [
      {
        "path": "THIRD-PARTY-NOTICES.TXT",
        "bytes": 78041,
        "sha256": "6d15e10a101c6bfff2ab4429ed061bf76c456fc4b23ad6b03e0d0f8377148a21"
      }
    ]
  }
}

HERE=pathlib.Path(__file__).resolve().parent
def local(tag): return tag.rsplit("}",1)[-1]
def file_digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        while True:
            deadline()
            b=f.read(65536)
            if not b: break
            h.update(b)
    return h.hexdigest()
def local_config(feed):
    doc=ET.fromstring(configuration())
    for tag in ("packageSources","auditSources","packageSourceMapping","fallbackPackageFolders"):
        x=doc.find(tag); x.clear()
        if tag!="packageSourceMapping": ET.SubElement(x,"clear")
    ET.SubElement(doc.find("packageSources"),"add",key="verified-local",value=str(feed))
    mapping=ET.SubElement(doc.find("packageSourceMapping"),"packageSource",key="verified-local")
    for ident in sorted(PINS): ET.SubElement(mapping,"package",pattern=PINS[ident]["id"])
    return ET.tostring(doc,encoding="unicode")
def read_json(path):
    need(path.is_file() and path.stat().st_size<=16*M,"JSON_OUTPUT_SIZE")
    return json.loads(path.read_bytes(),object_pairs_hook=unique)
def no_link(path):
    st=path.lstat()
    need(not stat.S_ISLNK(st.st_mode) and not (getattr(st,"st_file_attributes",0)&0x400),"CACHE_LINK_OR_REPARSE")
def cache_inventory(cache):
    expected_dirs={ident for ident in PINS}
    need({p.name for p in cache.iterdir()}==expected_dirs,"CACHE_PACKAGE_SET")
    count=0
    for ident in sorted(expected_dirs):
        d=cache/ident
        no_link(d)
        need(d.is_dir() and {p.name for p in d.iterdir()}=={"10.0.15"},"CACHE_VERSION_SET")
        pkg=d/"10.0.15"
        no_link(pkg)
        for base,dirs,files in os.walk(pkg,followlinks=False):
            deadline()
            for name in dirs+files:
                child=pathlib.Path(base)/name
                no_link(child)
                count+=1
                need(count<=70000,"CACHE_ENTRY_CAP")
                if name.lower().endswith(".nupkg"):
                    need(child==pkg/(ident+".10.0.15.nupkg"),"UNEXPECTED_CACHE_ARCHIVE")
    R["cache_entry_count"]=count
def bounded_hash_value(s):
    return s if isinstance(s,str) and re.fullmatch(r"[A-Za-z0-9+/]{86}==",s) else "<invalid-or-missing>"
def check_file(path,pin):
    no_link(path)
    return path.is_file() and path.stat().st_size==pin["bytes"] and file_digest(path)==pin["sha256"]
# Pinned NuGet PackageSpecWriter writes Source strings as object keys.
# UriUtility.GetLocalPath/GetAbsolutePath supports file URI -> local path.
REVIEWED_TARGET_SUFFIXES=["microsoft.extensions.dependencyinjection/10.0.15/buildTransitive/netcoreapp2.0/Microsoft.Extensions.DependencyInjection.targets","microsoft.extensions.dependencyinjection/10.0.15/buildTransitive/net461/Microsoft.Extensions.DependencyInjection.targets","microsoft.extensions.dependencyinjection.abstractions/10.0.15/buildTransitive/netcoreapp2.0/Microsoft.Extensions.DependencyInjection.Abstractions.targets","microsoft.extensions.dependencyinjection.abstractions/10.0.15/buildTransitive/net461/Microsoft.Extensions.DependencyInjection.Abstractions.targets","microsoft.extensions.logging/10.0.15/buildTransitive/netcoreapp2.0/Microsoft.Extensions.Logging.targets","microsoft.extensions.logging/10.0.15/buildTransitive/net461/Microsoft.Extensions.Logging.targets","microsoft.extensions.logging.abstractions/10.0.15/buildTransitive/netstandard2.0/Microsoft.Extensions.Logging.Abstractions.targets","microsoft.extensions.logging.abstractions/10.0.15/buildTransitive/net8.0/Microsoft.Extensions.Logging.Abstractions.targets","microsoft.extensions.logging.abstractions/10.0.15/buildTransitive/net462/Microsoft.Extensions.Logging.Abstractions.targets","microsoft.extensions.logging.abstractions/10.0.15/buildTransitive/netcoreapp2.0/Microsoft.Extensions.Logging.Abstractions.targets","microsoft.extensions.logging.abstractions/10.0.15/buildTransitive/net461/Microsoft.Extensions.Logging.Abstractions.targets","microsoft.extensions.options/10.0.15/buildTransitive/netstandard2.0/Microsoft.Extensions.Options.targets","microsoft.extensions.options/10.0.15/buildTransitive/net8.0/Microsoft.Extensions.Options.targets","microsoft.extensions.options/10.0.15/buildTransitive/net462/Microsoft.Extensions.Options.targets","microsoft.extensions.options/10.0.15/buildTransitive/netcoreapp2.0/Microsoft.Extensions.Options.targets","microsoft.extensions.options/10.0.15/buildTransitive/net461/Microsoft.Extensions.Options.targets","microsoft.extensions.primitives/10.0.15/buildTransitive/netcoreapp2.0/Microsoft.Extensions.Primitives.targets","microsoft.extensions.primitives/10.0.15/buildTransitive/net461/Microsoft.Extensions.Primitives.targets"]
def value_hash(value):
    if isinstance(value,str):
        return hashlib.sha256(value.encode("utf-8")).hexdigest()
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("utf-8")).hexdigest()
def describe_location(value,expected):
    row={"shape":type(value).__name__,"sha256":value_hash(value),"class":"unknown","canonical_equal":False}
    if not isinstance(value,str): return row
    row["characters"]=len(value)
    if not value or len(value)>4096 or any(ord(x)<32 for x in value): return row
    v=value
    kind="absolute_drive_path"
    if v.lower().startswith("file://"):
        kind="file_uri"
        try:
            u=urllib.parse.urlsplit(v)
            if u.scheme.lower()!="file" or u.netloc or u.query or u.fragment or re.search(r"%(?![0-9a-fA-F]{2})",u.path): return row
            if re.search(r"%2f|%5c|%00",u.path,re.I): return row
            decoded=urllib.parse.unquote(u.path,encoding="utf-8",errors="strict")
            if not re.fullmatch(r"/[A-Za-z]:/.*",decoded): return row
            v=decoded[1:]
        except (ValueError,UnicodeError):
            return row
    elif re.match(r"^[A-Za-z][A-Za-z0-9+.-]*://",v) or v.startswith(("\\\\","//")):
        row["class"]="remote_or_unc"
        return row
    if not re.match(r"^[A-Za-z]:[\\/]",v) or any(ord(x)<32 for x in v) or any(x in v[2:] for x in (":","?","#","%","*","<",">","|")): return row
    parts=v[3:].replace("\\","/").split("/")
    if any(x in (".","..") or x.endswith((" ",".")) for x in parts if x): return row
    canonical=ntpath.normcase(ntpath.normpath(v))
    target=ntpath.normcase(ntpath.normpath(str(expected)))
    row["representation"]=kind
    row["canonical_equal"]=canonical==target
    row["class"]="exact_local" if row["canonical_equal"] else "other_local"
    # Fixed allowlisted suffixes only; never publish arbitrary path components.
    for suffix in ("verified-feed","packages","nuget.config","library-packs"):
        if ntpath.basename(canonical)==suffix: row["safe_suffix"]=suffix
    if row["canonical_equal"]:
        row["redacted"]="<temporary>/"+ntpath.basename(target)
    return row
def location_collection(value,expected,shape):
    info={"shape":type(value).__name__,"sha256":value_hash(value),"count":None,"entries":[],"valid_shape":False}
    if shape=="object" and isinstance(value,dict):
        info["count"]=len(value)
        info["valid_shape"]=len(value)<=64 and all(isinstance(x,str) and isinstance(y,dict) and not y for x,y in value.items())
        for k,v in list(value.items())[:64]:
            info["entries"].append({**describe_location(k,expected),"value_shape":type(v).__name__,"value_sha256":value_hash(v),"value_empty_object":v=={}})
    elif shape=="array" and isinstance(value,list):
        info["count"]=len(value)
        info["valid_shape"]=len(value)<=64 and all(isinstance(x,str) for x in value)
        info["entries"]=[describe_location(x,expected) for x in value[:64]]
    return info
def single_exact(info):
    return info["valid_shape"] and info["count"]==1 and info["entries"][0]["canonical_equal"]
def diagnostic_hold(reason,**kw):
    R["holds"].append({"reason":reason,**kw})
def review_sources(root,a):
    md=a.get("project",{}).get("restore",{})
    need(isinstance(md,dict),"RESTORE_METADATA_SHAPE")
    feed=root/"verified-feed"
    no_link(feed)
    need(feed.is_dir() and feed.resolve()==feed,"FEED_IDENTITY")
    out={}
    R["restore_source_diagnostics"]=out
    out["project_sources"]=location_collection(md.get("sources"),feed,"object")
    out["package_folders"]=location_collection(a.get("packageFolders"),root/"packages","object")
    out["fallback_folders"]=location_collection(md.get("fallbackFolders",[]),root/"packages","array")
    out["config_paths"]=location_collection(md.get("configFilePaths"),root/"NuGet.Config","array")
    for key,reason in (("project_sources","RESTORE_SOURCES"),("package_folders","PACKAGE_FOLDERS"),("config_paths","RESTORE_CONFIG_PATHS")):
        out[key]["verified"]=single_exact(out[key])
        if not out[key]["verified"]: diagnostic_hold(reason)
    fallback=out["fallback_folders"]
    fallback["verified"]=fallback["valid_shape"] and fallback["count"]==0
    if not fallback["verified"]: diagnostic_hold("FALLBACK_FOLDERS")
    cfg=root/"NuGet.Config"
    no_link(cfg)
    need(cfg.is_file() and cfg.stat().st_size<=M,"CONFIG_SIZE")
    txt=cfg.read_text(encoding="utf-8-sig")
    need("<!DOCTYPE" not in txt.upper() and "<!ENTITY" not in txt.upper(),"CONFIG_XML")
    doc=ET.fromstring(txt)
    ps=doc.find("packageSources"); fb=doc.find("fallbackPackageFolders"); au=doc.find("auditSources"); mapping=doc.find("packageSourceMapping")
    source_rows=[] if ps is None else [{ "tag":local(n.tag) if local(n.tag) in ("clear","add") else "<other>", "name_matches":n.get("key")=="verified-local", "value":describe_location(n.get("value"),feed)} for n in ps]
    expected_map={p["id"] for p in PINS.values()}
    map_rows=[] if mapping is None else list(mapping)
    mapping_ok=len(map_rows)==1 and local(map_rows[0].tag)=="packageSource" and map_rows[0].get("key")=="verified-local" and len(list(map_rows[0]))==len(PINS) and all(local(n.tag)=="package" for n in map_rows[0]) and {n.get("pattern") for n in map_rows[0]}==expected_map
    cfg_ok=ps is not None and [local(n.tag) for n in ps]==["clear","add"] and source_rows[1]["name_matches"] and source_rows[1]["value"]["canonical_equal"] and fb is not None and [local(n.tag) for n in fb]==["clear"] and au is not None and [local(n.tag) for n in au]==["clear"] and mapping_ok
    out["config_declarations"]={"sha256":file_digest(cfg),"package_sources":source_rows,"fallback_clear_only":fb is not None and [local(n.tag) for n in fb]==["clear"],"audit_clear_only":au is not None and [local(n.tag) for n in au]==["clear"],"exact_mapping":mapping_ok,"verified":cfg_ok}
    if not cfg_ok: diagnostic_hold("RESTORE_CONFIG_DECLARATIONS")
# Exact generated shape from pinned NuGet BuildAssetsUtils.cs (D-134 section 28).
# No XML/MSBuild evaluation, arbitrary Pkg properties, imports or executable nodes.
MSBUILD_NS="{http://schemas.microsoft.com/developer/msbuild/2003}"
EXCLUDE_CONDITION=" '$(ExcludeRestorePackageImports)' != 'true' "
STANDARD_PROPS={
    "RestoreSuccess":"True",
    "RestoreTool":"NuGet",
    "ProjectAssetsFile":"$(MSBuildThisFileDirectory)project.assets.json",
    "NuGetPackageRoot":None,
    "NuGetPackageFolders":None,
    "NuGetProjectStyle":"PackageReference",
    "NuGetToolVersion":"7.0.0",
}
def review_imports(root,project):
    R["generated_imports"]=[]
    known={"Project","PropertyGroup","ItemGroup","SourceRoot","Import","ImportGroup",*STANDARD_PROPS}
    def name(n):
        return local(n.tag) if isinstance(n.tag,str) else "<non-element>"
    def whitespace(v):
        return v is None or not v.strip()
    def expected_node(n,tag,attrs,children):
        return (n.tag==MSBUILD_NS+tag and n.attrib==attrs and
                [x.tag for x in n]==[MSBUILD_NS+x for x in children] and
                whitespace(n.text) and all(whitespace(x.tail) for x in n))
    for suffix in ("props","targets"):
        path=root/"obj"/(project.name+".nuget.g."+suffix)
        row={"file":path.name,"present":path.is_file(),"status":"HELD","imports":[],"unexpected_nodes":[],"nodes":[]}
        R["generated_imports"].append(row)
        try:
            need(row["present"],"GENERATED_IMPORT_FILE")
            no_link(path)
            need(path.stat().st_size<=M,"GENERATED_IMPORT_FILE")
            row["bytes"]=path.stat().st_size
            row["sha256"]=file_digest(path)
            txt=path.read_text(encoding="utf-8-sig")
            need("<!DOCTYPE" not in txt.upper() and "<!ENTITY" not in txt.upper(),"GENERATED_XML_DECLARATION")
            parser=ET.XMLParser(target=ET.TreeBuilder(insert_comments=True,insert_pis=True))
            # Reject processing instructions/comments even outside the root.
            need(re.search(r"<\?(?!xml\s)|<!--",txt,re.I) is None,"GENERATED_XML_EXTRA_MARKUP")
            tree=ET.fromstring(txt,parser=parser)
            nodes=list(tree.iter())
            row["node_count"]=len(nodes)
            need(len(nodes)<=64,"GENERATED_NODE_CAP")
            import io
            ns=list(ET.iterparse(io.StringIO(txt),events=("start-ns",)))
            row["namespace_declarations_exact"]=ns==[("start-ns",("",MSBUILD_NS[1:-1]))]
            row["namespace_declarations_count"]=len(ns)
            parents={child:parent for parent in nodes for child in parent}
            counts={}
            for n in nodes:
                tag=name(n); safe=tag if tag in known else "<other>"
                counts[safe]=counts.get(safe,0)+1
                if tag not in known or n.tag!=MSBUILD_NS+tag:
                    row["unexpected_nodes"].append({"tag_sha256":value_hash(str(n.tag)) if isinstance(n.tag,str) else value_hash("<non-element>")})
                obs={"tag":safe,"parent":name(parents[n]) if n in parents and name(parents[n]) in known else ("<other>" if n in parents else None),
                     "namespace_exact":n.tag==MSBUILD_NS+tag,"attribute_count":len(n.attrib),"attributes":[],
                     "text_sha256":value_hash(n.text),"text_characters":len(n.text or ""),"tail_whitespace":whitespace(n.tail)}
                for k,v in list(n.attrib.items())[:8]:
                    a={"key":k if k in ("ToolsVersion","Condition","Include","Project","Label") else "<other>",
                       "key_sha256":value_hash(k),"value_sha256":value_hash(v),"characters":len(v)}
                    if k=="Include": a["location"]=describe_location(v,root/"packages")
                    if k=="Condition":
                        expected=EXCLUDE_CONDITION if tag in ("ItemGroup","PropertyGroup") else (" '$("+tag+")' == '' " if tag in STANDARD_PROPS else None)
                        a["expected_match"]=expected is not None and v==expected
                        if a["expected_match"]: a["verified_value"]=expected
                    if k=="ToolsVersion": a["expected_match"]=v=="14.0"
                    obs["attributes"].append(a)
                if tag in ("NuGetPackageRoot","NuGetPackageFolders"):
                    obs["text_location"]=describe_location(n.text,root/"packages")
                    obs["text_match"]=obs["text_location"]["canonical_equal"] and obs["text_location"].get("representation")=="absolute_drive_path"
                elif tag in STANDARD_PROPS:
                    obs["text_match"]=n.text==STANDARD_PROPS[tag]
                    if obs["text_match"]: obs["verified_text"]=STANDARD_PROPS[tag]
                row["nodes"].append(obs)
                if tag=="Import": row["imports"].append(obs)
            row["node_counts"]=counts
            children=["PropertyGroup","ItemGroup"] if suffix=="props" else []
            root_ok=expected_node(tree,"Project",{"ToolsVersion":"14.0"},children)
            row["root_exact"]=root_ok
            row["standard_properties_exact"]=suffix=="targets" and root_ok
            row["source_root_exact"]=suffix=="targets" and root_ok
            if suffix=="props" and len(tree)==2:
                pg,ig=list(tree)
                prop_ok=expected_node(pg,"PropertyGroup",{"Condition":EXCLUDE_CONDITION},list(STANDARD_PROPS))
                for n in pg:
                    tag=name(n)
                    if tag not in STANDARD_PROPS:
                        prop_ok=False
                        continue
                    value=n.text
                    if STANDARD_PROPS[tag] is None:
                        loc=describe_location(value,root/"packages")
                        value_ok=loc["canonical_equal"] and loc.get("representation")=="absolute_drive_path"
                    else: value_ok=value==STANDARD_PROPS[tag]
                    prop_ok=prop_ok and n.tag==MSBUILD_NS+tag and n.attrib=={"Condition":" '$("+tag+")' == '' "} and len(n)==0 and value_ok
                row["standard_properties_exact"]=prop_ok
                item_ok=expected_node(ig,"ItemGroup",{"Condition":EXCLUDE_CONDITION},["SourceRoot"])
                if len(ig)==1:
                    item=ig[0]; include=item.get("Include")
                    loc=describe_location(include,root/"packages")
                    trailing=isinstance(include,str) and include.endswith(("\\","/")) and not include.endswith(("\\\\","//","\\/","/\\"))
                    row["source_root_include"]={**loc,"trailing_slash":trailing}
                    item_ok=item_ok and item.tag==MSBUILD_NS+"SourceRoot" and set(item.attrib)=={"Include"} and loc["canonical_equal"] and loc.get("representation")=="absolute_drive_path" and trailing and len(item)==0 and whitespace(item.text)
                else: item_ok=False
                row["source_root_exact"]=item_ok
            row["structure_exact"]=row["namespace_declarations_exact"] and root_ok and row["standard_properties_exact"] and row["source_root_exact"] and not row["imports"] and not row["unexpected_nodes"]
            if not row["structure_exact"]:
                diagnostic_hold("UNREVIEWED_IMPORT_OR_NODE",file=path.name)
            else: row["status"]="VERIFIED"
        except Exception as e:
            row["error"]=str(e) if isinstance(e,Hold) else type(e).__name__
            diagnostic_hold("GENERATED_IMPORT_DIAGNOSTIC",file=path.name,error=row["error"])
def independent_diagnostics(root,project,a):
    R["holds"]=[]
    try: review_sources(root,a)
    except Exception as e:
        diagnostic_hold("SOURCE_DIAGNOSTIC_ERROR",error=str(e) if isinstance(e,Hold) else type(e).__name__)
    review_imports(root,project)
    # Preserve per-package source provenance independently of later hash assertions.
    R["metadata_sources"]=[]
    for ident in sorted(PINS):
        row={"id":ident,"verified":False}
        R["metadata_sources"].append(row)
        try:
            pkg=root/"packages"/ident/"10.0.15"
            for p in (root/"packages",pkg.parent,pkg,pkg/".nupkg.metadata"): no_link(p)
            meta=pkg/".nupkg.metadata"
            need(meta.stat().st_size<=16384,"METADATA_SIZE")
            row["source"]=describe_location(read_json(meta).get("source"),root/"verified-feed")
            row["verified"]=row["source"]["canonical_equal"]
        except Exception as e:
            row["error"]=str(e) if isinstance(e,Hold) else type(e).__name__
        if not row["verified"]: diagnostic_hold("RESTORED_METADATA_SOURCE",id=ident)
def inspect_outputs(root,project,lock_expected,lock_bytes):
    assets_path=root/"obj"/"project.assets.json"
    lockpath=root/"packages.lock.json"
    a=read_json(assets_path)
    independent_diagnostics(root,project,a)
    actual=read_json(lockpath)
    R["assets_sha256"]=file_digest(assets_path);R["lock_sha256_after"]=file_digest(lockpath)
    R["lock_byte_equal"]=lockpath.read_bytes()==lock_bytes
    R["actual_lock"]=actual
    need(actual==lock_expected and R["lock_byte_equal"],"LOCK_CHANGED")
    need(set(a["targets"])=={"net10.0","net10.0/win-x64"},"ASSETS_TARGETS")
    expected={ident+"/10.0.15" for ident in PINS}
    need(set(x.lower() for x in a["libraries"])==expected,"LIBRARY_SET")
    R["libraries"]=[]
    cache=root/"packages"
    no_link(cache)
    cache_inventory(cache)
    for k,v in a["libraries"].items():
        ident=k.lower().split("/")[0]; pin=PINS[ident]
        pkg=cache/ident/"10.0.15"
        archive=pkg/(ident+".10.0.15.nupkg")
        side=pkg/(ident+".10.0.15.nupkg.sha512")
        meta_path=pkg/".nupkg.metadata"
        row={"id":ident,"version":"10.0.15","status":"HELD","contentHash":bounded_hash_value(v.get("sha512")),"notices":[],"net10_dll":[]}
        R["libraries"].append(row)
        need(v["type"]=="package" and v["sha512"]==pin["signed"] and v["path"]==ident+"/10.0.15","LIBRARY_IDENTITY")
        row["path"]=v["path"]
        for path in (archive,side,meta_path): no_link(path)
        need(archive.is_file() and archive.stat().st_size==pin["bytes"],"RESTORED_ARCHIVE_SIZE")
        raw=archive.read_bytes()
        row.update(raw_sha256=hashlib.sha256(raw).hexdigest(),raw_sha512=base64.b64encode(hashlib.sha512(raw).digest()).decode("ascii"),raw_bytes=len(raw))
        need(side.is_file() and side.stat().st_size<=256,"RAW_SIDECAR_SIZE")
        row["raw_sidecar_sha512"]=bounded_hash_value(side.read_text(encoding="utf-8-sig").strip())
        need(meta_path.is_file() and meta_path.stat().st_size<=16384,"METADATA_SIZE")
        meta=read_json(meta_path)
        row["metadata_content_sha512"]=bounded_hash_value(meta.get("contentHash"))
        row["metadata_source_local_feed"]=describe_location(meta.get("source"),root/"verified-feed")["canonical_equal"]
        row["raw_identity_match"]=row["raw_sha256"]==pin["sha256"] and row["raw_sha512"]==pin["sha512"]
        row["sidecar_match"]=row["raw_sidecar_sha512"]==pin["sha512"]
        row["signed_content_match"]=row["metadata_content_sha512"]==pin["signed"] and row["contentHash"]==pin["signed"]
        need(row["raw_identity_match"],"RESTORED_RAW_IDENTITY")
        need(row["sidecar_match"],"RESTORED_RAW_SIDECAR")
        need(row["signed_content_match"],"RESTORED_SIGNED_CONTENT")
        need(row["metadata_source_local_feed"],"RESTORED_METADATA_SOURCE")
        for key,field in (("notices","notices"),("dll","net10_dll")):
            for n in pin[key]:
                path=pkg/n["path"]
                verified=check_file(path,n)
                row[field].append({**n,"verified":verified})
                need(verified,"RESTORED_"+key.upper()+"_IDENTITY")
        row["inventory_only_special_files"]=[x for x in v.get("files",[]) if x.lower().startswith(("analyzers/","build/","buildtransitive/","buildmultitargeting/"))]
        row["status"]="VERIFIED"
    need(len(R["libraries"])==14,"LIBRARY_COUNT")
    expected_edges={k.lower():{n.lower():bounds(v) for n,v in x.get("dependencies",{}).items()} for k,x in lock_expected["dependencies"]["net10.0"].items()}
    need(sum(len(x) for x in expected_edges.values())==21,"EXPECTED_EDGE_COUNT")
    R["asset_targets"]={}
    for target,libs in a["targets"].items():
        need(set(x.lower() for x in libs)==expected,"TARGET_LIBRARY_SET")
        rows=[]
        for k,v in libs.items():
            ident=k.lower().split("/")[0];pin=PINS[ident]
            expected_dll={n["path"] for n in pin["dll"]}
            row={"id":ident,"type":v.get("type"),"dependencies":v.get("dependencies",{}),"compile":list(v.get("compile",{})),"runtime":list(v.get("runtime",{})),"other_asset_groups":{g:x for g,x in v.items() if g not in ("type","dependencies","compile","runtime","frameworkAssemblies","frameworkReferences")}}
            rows.append(row)
            actual_edges={n.lower():bounds(v) for n,v in row["dependencies"].items()}
            if actual_edges!=expected_edges[ident]: R["holds"].append({"target":target,"id":ident,"reason":"DEPENDENCY_EDGE_MISMATCH"})
            if set(row["compile"])!=expected_dll or set(row["runtime"])!=expected_dll or v.get("type")!="package":
                R["holds"].append({"target":target,"id":ident,"reason":"NET10_ASSET_MISMATCH"})
            for g,x in row["other_asset_groups"].items():
                if not isinstance(x,dict):
                    R["holds"].append({"target":target,"id":ident,"reason":"UNREVIEWED_ASSET_GROUP_"+g})
                    continue
                if any(not p.endswith("/_._") and p!="_._" for p in x):
                    R["holds"].append({"target":target,"id":ident,"reason":"UNEXPECTED_ACTIVE_"+g,"paths":list(x)})
        R["asset_targets"][target]=rows
        if sum(len(x["dependencies"]) for x in rows)!=21: R["holds"].append({"target":target,"reason":"EDGE_COUNT"})
    # Only inert metadata inspection; package inventory may contain analyzers even if not selected.
    # Compiler input exclusion remains a later gate.
    R["restore_complete"]=True
    need(not R["holds"],"RESTORE_SOURCE_ASSET_OR_IMPORT_HOLD")


MANIFEST=read_json(HERE/"signalr_d141_manifest.json")
ALL_PINS=MANIFEST["packages"]
PINS=ALL_PINS
def cache_review(root,project,lock,lock_path,kind):
    a=read_json(root/"obj"/"project.assets.json")
    R["holds"]=[]
    review_sources(root,a)
    need(not R["holds"],"SOURCE_ISOLATION_HOLD")
    need(read_json(root/"packages.lock.json")==lock,"LOCK_CHANGED")
    expected={k+"/"+v["version"] for k,v in PINS.items()}
    need(set(x.lower() for x in a["libraries"])==expected and set(a["targets"])=={"net10.0","net10.0/win-x64"},"EXACT_GRAPH")
    for target,libs in a["targets"].items():
        need(set(x.lower() for x in libs)==expected,"TARGET_PACKAGE_SET")
        lock_rows={**lock["dependencies"]["net10.0"],**lock["dependencies"].get(target,{})}
        lock_rows={k.lower():v for k,v in lock_rows.items()}
        for name,row in libs.items():
            ident=name.lower().split("/")[0]
            need(row.get("type")=="package" and ident in lock_rows,"TARGET_ROW")
            need(not row.get("contentFiles") and not row.get("buildMultiTargeting"),"UNREVIEWED_CONTENT_OR_BUILD")
            actual={k.lower():v for k,v in row.get("dependencies",{}).items()}
            wanted={k.lower():v for k,v in lock_rows[ident].get("dependencies",{}).items()}
            need(actual==wanted,"TARGET_EDGE_MISMATCH")
    cache=root/"packages";no_link(cache)
    need({p.name for p in cache.iterdir()}==set(PINS),"CACHE_SET")
    compile_paths=set();restored=[]
    for k,v in a["libraries"].items():
        ident=k.lower().split("/")[0];pin=PINS[ident];version=pin["version"]
        pkg=cache/ident/version
        no_link(pkg.parent);no_link(pkg)
        need(v["sha512"]==pin["signed"] and v["path"]==ident+"/"+version,"LIBRARY_IDENTITY")
        archive=pkg/(ident+"."+version+".nupkg")
        side=pkg/(ident+"."+version+".nupkg.sha512")
        meta=pkg/".nupkg.metadata"
        for p in (archive,side,meta):no_link(p)
        raw=archive.read_bytes()
        need(len(raw)==pin["bytes"] and base64.b64encode(hashlib.sha512(raw).digest()).decode()==pin["sha512"],"CACHE_ARCHIVE")
        need(side.read_text(encoding="utf-8-sig").strip()==pin["sha512"],"RAW_SIDECAR")
        m=read_json(meta)
        need(m["contentHash"]==pin["signed"] and describe_location(m["source"],root/"verified-feed")["canonical_equal"],"CACHE_METADATA")
        selected=set()
        for target in a["targets"].values():
            for asset_kind in ("compile","runtime","native","runtimeTargets"):
                for rel in target[k].get(asset_kind,{}):
                    if rel.endswith("/_._") or rel=="_._":continue
                    # exact archive member bytes and safe path; runtimeTargets may contain other reviewed RIDs but no execution.
                    need(re.fullmatch(r"[A-Za-z0-9_./+-]+",rel) and all(x not in ("",".","..") for x in rel.split("/")),"ASSET_PATH")
                    selected.add(rel)
                    if asset_kind=="compile":compile_paths.add(pkg/rel)
        with zipfile.ZipFile(archive) as z:
            for rel in selected:
                file=pkg/rel;no_link(file)
                for parent in file.parents:
                    if parent==pkg: break
                    no_link(parent)
                info=z.getinfo(rel);need(info.file_size<=64*M,"MEMBER_SIZE")
                need(file.is_file() and file.stat().st_size==info.file_size and file_digest(file)==hashlib.sha256(z.read(info)).hexdigest(),"MEMBER_IDENTITY")
            for q in MANIFEST["signalr_dlls"].get(ident,[]):
                need(check_file(pkg/q["path"],q),"SIGNALR_DLL_PIN")
        restored.append({"id":ident,"version":version,"raw_signed_source_verified":True,"selected_member_count":len(selected)})
    actual_imports=[]
    for suffix in ("props","targets"):
        p=root/"obj"/(project.name+".nuget.g."+suffix);no_link(p)
        need(p.is_file() and p.stat().st_size<=M,"GENERATED_XML")
        txt=p.read_text(encoding="utf-8-sig")
        need("<!DOCTYPE" not in txt.upper() and "<!ENTITY" not in txt.upper(),"GENERATED_XML")
        doc=ET.fromstring(txt)
        allowed={"Project","PropertyGroup","ItemGroup","SourceRoot","RestoreSuccess","RestoreTool","ProjectAssetsFile","NuGetPackageRoot","NuGetPackageFolders","NuGetProjectStyle","NuGetToolVersion","ImportGroup","Import"}
        for n in doc.iter():
            tag=local(n.tag)
            need(n.tag==MSBUILD_NS+tag and (tag in allowed or (tag.startswith("Pkg") and len(n)==0)),"UNEXPECTED_GENERATED_NODE")
            if tag=="Import":
                v=n.get("Project","").replace("\\","/")
                prefix="$(NuGetPackageRoot)"
                need(v.startswith(prefix),"IMPORT_ROOT")
                rel=v[len(prefix):].lstrip("/")
                need(rel in MANIFEST["reviewed_imports"],"UNREVIEWED_IMPORT")
                f=cache/rel;no_link(f)
                need(file_digest(f)==MANIFEST["reviewed_imports"][rel],"IMPORT_IDENTITY")
                actual_imports.append(rel)
    R["lanes"][kind]["reviewed_imports"]=actual_imports
    R["lanes"][kind]["restored"]=restored
    R["lanes"][kind]["lock_byte_equal"]=(root/"packages.lock.json").read_bytes()==lock_path.read_bytes()
    need(R["lanes"][kind]["lock_byte_equal"],"LOCK_BYTES")
    R["lanes"][kind]["source_isolation"]=R["restore_source_diagnostics"]
    return compile_paths
def build_guard(root,dotnet,compile_paths,kind):
    # Trusted SDK reference packs only; exact package paths already verified against archives.
    dotroot=pathlib.Path(dotnet).parent
    sdk=dotroot/"sdk"/"10.0.404"
    R["toolchain_hashes"]={str(p.relative_to(dotroot)).replace("\\","/"):file_digest(p) for p in (pathlib.Path(dotnet),sdk/"MSBuild.dll",sdk/"Roslyn"/"Microsoft.CSharp.Core.targets",sdk/"Roslyn"/"bincore"/"csc.dll")}
    packdirs=[dotroot/"packs"/x/"10.0.15"/"ref"/"net10.0" for x in (("Microsoft.NETCore.App.Ref","Microsoft.AspNetCore.App.Ref") if kind=="server" else ("Microsoft.NETCore.App.Ref",))]
    allowed=set(compile_paths)
    for d in packdirs:
        need(d.is_dir(),"FRAMEWORK_REFERENCE_PACK")
        for p in d.glob("*.dll"):
            no_link(p);allowed.add(p)
    # D-141: compare copied compiler item lists using documented MSBuild metadata matching.
    # Never remove actual ReferencePathWithRefAssemblies or Compile items.
    need(0<len(allowed)<=600,"REFERENCE_COUNT")
    sources=[root/"Program.cs",root/"obj"/"Release"/"net10.0"/"win-x64"/"Probe.GlobalUsings.g.cs",root/"obj"/"Release"/"net10.0"/"win-x64"/"Probe.AssemblyInfo.cs",root/"obj"/"Release"/"net10.0"/"win-x64"/".NETCoreApp,Version=v10.0.AssemblyAttributes.cs"]
    if kind=="server":sources.append(root/"Simulation.cs")
    values=sorted(str(p) for p in allowed)
    need(all(re.fullmatch(r"[A-Za-z0-9_ .,=:\\-]+",p) for p in values+[str(p) for p in sources]),"ALLOWLIST_PATH")
    xml=ET.Element("Project")
    t=ET.SubElement(xml,"Target",Name="LAPD141Guard",BeforeTargets="CoreCompile")
    ET.SubElement(t,"Error",Condition="'$(ImportProjectExtensionProps)' != 'false' Or '$(ImportProjectExtensionTargets)' != 'false' Or '$(ExcludeRestorePackageImports)' != 'true'",Text="Package imports not disabled")
    group=ET.SubElement(t,"ItemGroup");ET.SubElement(group,"Analyzer",Remove="@(Analyzer)")
    for path in values: ET.SubElement(group,"_LAPAllowedReference",Include=path)
    for path in sources: ET.SubElement(group,"_LAPAllowedSource",Include=str(path))
    ET.SubElement(group,"_LAPUnexpectedReference",Include="@(ReferencePathWithRefAssemblies)")
    ET.SubElement(group,"_LAPUnexpectedSource",Include="@(Compile)")
    ET.SubElement(group,"_LAPUnexpectedReference",Remove="@(_LAPAllowedReference)",MatchOnMetadata="FullPath",MatchOnMetadataOptions="PathLike")
    ET.SubElement(group,"_LAPUnexpectedSource",Remove="@(_LAPAllowedSource)",MatchOnMetadata="FullPath",MatchOnMetadataOptions="PathLike")
    ET.SubElement(t,"Error",Condition="'@(Analyzer)' != '' Or '@(ReferencePathWithRefAssemblies)' == '' Or '@(Compile)' == ''",Text="Unexpected compiler input")
    ET.SubElement(t,"Error",Condition="'@(_LAPUnexpectedReference)' != '' Or '@(_LAPUnexpectedSource)' != ''",Text="Unreviewed compiler reference or source")
    ET.SubElement(t,"Error",Condition="'@(AdditionalFiles)' != '' Or '@(EmbeddedFiles)' != '' Or '@(AddModules)' != '' Or '$(CompilerResponseFile)' != ''",Text="Unreviewed additional compiler inputs")
    ET.SubElement(t,"WriteLinesToFile",File=str(root/"compiler-sources.txt"),Lines="@(Compile->'%(FullPath)')",Overwrite="true")
    ET.SubElement(t,"WriteLinesToFile",File=str(root/"compiler-refs.txt"),Lines="@(ReferencePathWithRefAssemblies->'%(FullPath)')",Overwrite="true")
    ET.SubElement(t,"WriteLinesToFile",File=str(root/"compiler-guard.txt"),Lines="GUARD_PASS",Overwrite="true")
    ET.ElementTree(xml).write(root/"ProofGuard.targets",encoding="utf-8",xml_declaration=True)
    return allowed

def lane(root,kind,dotnet):
    global PINS
    spec=MANIFEST["split"][kind]
    PINS={k:ALL_PINS[k] for k in spec["packages"]}
    rr=R["lanes"][kind]={"package_count":len(PINS),"restore_issued":False,"build_issued":False}
    env=clean_env(root);env.update(MSBuildEnableWorkloadResolver="false",LAP_D140_RUNTIME="APPROVED")
    feed=root/"verified-feed";feed.mkdir()
    cfg=root/"NuGet.Config";cfg.write_text(local_config(feed),encoding="utf-8")
    (root/"global.json").write_text(json.dumps({"sdk":{"version":"10.0.404","rollForward":"disable"}}),encoding="utf-8")
    for ident,pin in sorted(PINS.items()):
        v=pin["version"];item={"id":ident,"version":v,"status":"HELD"};R["packages"].append(item)
        path=feed/(ident+"."+v+".nupkg");download(ident,path,root,item)
        need(item["bytes"]==pin["bytes"] and item["raw_archive_sha512"]==pin["sha512"] and (pin["sha256"] is None or item["raw_archive_sha256"]==pin["sha256"]),"RAW_PIN")
        out=command(dotnet,["nuget","verify",path,"--all","--verbosity","detailed","--configfile",cfg],root,env,"verify:"+ident,45)
        hashes=list(dict.fromkeys(re.findall(r"(?im)content hash\s*:\s*([A-Za-z0-9+/]{86}==)",out)))
        need(hashes==[pin["signed"]] and "successfully verified" in out.lower() and not re.search(r"\bNU\d{4}\b",out),"SIGNATURE_PIN")
        item["signed_content"]=hashes[0];item["status"]="VERIFIED"
    project=root/"Probe.csproj";lock_path=HERE/spec["lock"]
    need(file_digest(lock_path)==spec["sha256"],"ORIGINAL_LOCK_SHA256")
    shutil.copyfile(lock_path,root/"packages.lock.json")
    shutil.copyfile(HERE/("signalr_d140_"+kind+".csproj"),project)
    need(kind=="server","PILOT_SERVER_ONLY")
    shutil.copyfile(HERE/"s10_d142_pilot_server.cs",root/"Program.cs")
    if kind=="server":
        shutil.copyfile(HERE/"s10_d142_pilot_sim.cs",root/"Simulation.cs")
        shutil.copyfile(HERE/"simulation_p013_fixture.json",root/"fixture.json")
        shutil.copyfile(HERE/"signalr_d138_a1_identity_fixture.json",root/"identity.json")
    flags=["-p:RestoreSources="+str(feed),"-p:RestoreAdditionalProjectSources=","-p:DisableImplicitLibraryPacksFolder=true","-p:RestoreFallbackFolders=","-p:RestoreAdditionalProjectFallbackFolders=","-p:RestoreIgnoreFailedSources=false","-p:NuGetAudit=false","-p:ImportDirectoryBuildProps=false","-p:ImportDirectoryBuildTargets=false","-p:ImportDirectoryPackagesProps=false","-p:ImportProjectExtensionProps=false","-p:ImportProjectExtensionTargets=false"]
    R["restore_issued"]=True;rr["restore_issued"]=True
    out=command(dotnet,["restore",project,"--configfile",cfg,"--packages",root/"packages","--locked-mode","--no-http-cache","--disable-parallel","--disable-build-servers","--verbosity","normal",*flags],root,env,kind+":locked_restore",180)
    need(not re.search(r"\bNU\d{4}\b",out),"RESTORE_DIAGNOSTIC");rr["restore_passed"]=True
    paths=cache_review(root,project,read_json(lock_path),lock_path,kind)
    allowed=build_guard(root,dotnet,paths,kind)
    rr["build_issued"]=True
    out=command(dotnet,["build",project,"--no-restore","--disable-build-servers","-c","Release","--verbosity","minimal","-m:1","-p:ExcludeRestorePackageImports=true","-p:UseHostCompilerIfAvailable=false","-p:UseSharedCompilation=false",*flags],root,env,kind+":build",180)
    need((root/"compiler-guard.txt").read_text(encoding="utf-8-sig").strip()=="GUARD_PASS","COMPILER_GUARD_NOT_RUN")
    selected=[pathlib.Path(p) for p in (root/"compiler-refs.txt").read_text(encoding="utf-8-sig").splitlines() if p]
    need(selected and all(p in allowed for p in selected),"COMPILER_REFERENCE_SET")
    rr["compiler_references"]=[{"family":"package" if p in paths else "framework","name":p.name,"sha256":file_digest(p)} for p in selected]
    rr["compiler_guard"]="ALL_ANALYZERS_REMOVED_EXACT_REFERENCES_AND_SOURCES"
    source_rows=[pathlib.Path(p) for p in (root/"compiler-sources.txt").read_text(encoding="utf-8-sig").splitlines() if p]
    need(source_rows and len(source_rows)<=5 and all(p.is_file() for p in source_rows),"COMPILER_SOURCE_RECEIPT")
    rr["compiler_sources"]=[{"name":p.name,"sha256":file_digest(p)} for p in source_rows]
    output=root/"bin"/"Release"/"net10.0"/"win-x64"
    if kind=="server":
        native=root/"packages"/"sqlite"/"3.54.1"/"runtimes"/"win-x64"/"native"/"e_sqlite3.dll"
        need(file_digest(native)==MANIFEST["native_sha256"],"NATIVE_PIN")
        shutil.copyfile(native,output/"e_sqlite3.dll")
    need((output/"Probe.dll").is_file(),"BUILD_OUTPUT")
    rr["build_passed"]=True
    rr["binary_sha256"]=file_digest(output/"Probe.dll")
    return env,output/"Probe.dll"
def process_receipt(p,path,label):
    need(path.stat().st_size<=M,"RUNTIME_OUTPUT_CAP")
    raw=path.read_bytes()
    lines=raw.decode("utf-8",errors="strict").splitlines()
    rows=[json.loads(line,object_pairs_hook=unique) for line in lines if line.startswith("{")]
    R[label]={"exit_code":p.returncode,"output_sha256":hashlib.sha256(raw).hexdigest(),"receipt":rows[0] if len(rows)==1 else None}
    need(len(rows)==1,"RUNTIME_RECEIPT_"+label)
    return rows[0]
def stop_process(p):
    if p is not None and p.poll() is None:
        p.kill();p.wait(timeout=5)

BROWSER_PIN=read_json(HERE/"s10_d142_pilot_browser_pin.json")
def browser_download(root):
    pin=BROWSER_PIN
    static=dt.datetime.fromisoformat(pin["advisory_observed_utc"])
    now=dt.datetime.now(dt.timezone.utc)
    need(-300<=(now-static).total_seconds()<=48*3600,"STATIC_UNREVIEWED_SNAPSHOT_STALE")
    R["browser_requests"]=[]
    def fetch(url,kind,cap):
        deadline()
        u=urllib.parse.urlsplit(url)
        need(u.scheme=="https" and u.netloc in ("api.github.com","registry.npmjs.org") and not u.fragment and not u.username,"BROWSER_URL_SCOPE")
        need(len(R["browser_requests"])<3 and all(x["url"]!=url for x in R["browser_requests"]),"BROWSER_GET_CAP")
        row={"url":url,"kind":kind,"http":None,"bytes":0};R["browser_requests"].append(row)
        headers={"Accept-Encoding":"identity","User-Agent":"LaPioche-D142-pilot/1.0","Cache-Control":"no-cache"}
        if kind=="advisory":headers.update({"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28"})
        t=time.monotonic()
        with OPENER.open(urllib.request.Request(url,headers=headers,method="GET"),timeout=30) as res:
            row["http"]=res.status;need(res.status==200 and res.geturl()==url and res.headers.get("Content-Encoding","identity")=="identity","BROWSER_HTTP")
            size=res.headers.get("Content-Length")
            if size is not None:need(size.isdigit() and int(size)<=cap,"BROWSER_LENGTH")
            if kind=="advisory":
                need(not res.headers.get("Link") or 'rel="next"' not in res.headers["Link"],"BROWSER_ADVISORY_PAGINATION")
                date=email.utils.parsedate_to_datetime(res.headers.get("Date",""))
                need(-300<=(dt.datetime.now(dt.timezone.utc)-date).total_seconds()<=3600,"BROWSER_ADVISORY_STALE")
                age=res.headers.get("Age","0");need(age.isdigit() and int(age)<=3600,"BROWSER_ADVISORY_CACHE")
                row["server_date"]=date.isoformat();row["cache_age"]=int(age)
            buf=bytearray()
            while True:
                deadline();need(time.monotonic()-t<30,"BROWSER_REQUEST_TIMEOUT")
                b=res.read(min(65536,cap-len(buf)+1))
                if not b:break
                need(len(buf)+len(b)<=cap,"BROWSER_RESPONSE_CAP");buf.extend(b)
            data=bytes(buf);need(size is None or len(data)==int(size),"BROWSER_RESPONSE_SIZE")
            row.update(bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),seconds=round(time.monotonic()-t,6))
            return data
    for kind in ("reviewed","malware"):
        query=urllib.parse.urlencode({"ecosystem":"npm","type":kind,"affects":"@microsoft/signalr@"+pin["version"],"per_page":100,"is_withdrawn":"false"})
        rows=json.loads(fetch("https://api.github.com/advisories?"+query,"advisory",min(4*M,16*M-R["wire_bytes"]-sum(x["bytes"] for x in R["browser_requests"]))),object_pairs_hook=unique)
        need(isinstance(rows,list) and not rows,"BROWSER_ADVISORY_MATCH")
    need(pin["version"]=="10.0.11" and pin["archive"]=="https://registry.npmjs.org/@microsoft/signalr/-/signalr-10.0.11.tgz","BROWSER_PIN_SCOPE")
    raw=fetch(pin["archive"],"archive",min(16*M,128*M-R["archive_bytes"]))
    need(len(raw)==pin["archive_bytes"] and hashlib.sha256(raw).hexdigest()==pin["archive_sha256"] and "sha512-"+base64.b64encode(hashlib.sha512(raw).digest()).decode()==pin["integrity"],"BROWSER_ARCHIVE_PIN")
    data=gzip.GzipFile(fileobj=io.BytesIO(raw));expanded=data.read(64*M+1);data.close();need(len(expanded)<=64*M,"BROWSER_EXPANSION")
    selected={};names=set()
    with tarfile.open(fileobj=io.BytesIO(expanded),mode="r:") as tar:
        for m in tar:
            name=m.name;need(name.casefold() not in names and len(names)<10000 and name.split("/")[0]=="package" and all(x not in ("",".","..") for x in name.split("/")) and "\\" not in name and ":" not in name and (m.isfile() or m.isdir()),"BROWSER_TAR")
            names.add(name.casefold())
            if name in (pin["bundle"],pin["notice_path"]):
                need(m.isfile() and m.size<=4*M,"BROWSER_MEMBER")
                fp=tar.extractfile(m);need(fp is not None,"BROWSER_MEMBER_READ");selected[name]=fp.read(m.size+1)
    need(set(selected)=={pin["bundle"],pin["notice_path"]},"BROWSER_MEMBER_SET")
    bundle=selected[pin["bundle"]];notice=selected[pin["notice_path"]]
    need(len(bundle)==pin["bundle_bytes"] and hashlib.sha256(bundle).hexdigest()==pin["bundle_sha256"] and hashlib.sha256(notice).hexdigest()==pin["notice_sha256"],"BROWSER_MEMBER_PIN")
    web=root/"web";web.mkdir()
    (web/"signalr.js").write_bytes(bundle);(web/"THIRD-PARTY-NOTICES.txt").write_bytes(notice)
    for a,b in (("s10_d142_pilot.html","index.html"),("s10_d142_pilot.js","ui.js"),("s10_d142_pilot.css","ui.css"),("s10_d142_dotnet_mit.txt","DOTNET-LICENSE.txt"),("s10_d142_webpack_mit.txt","WEBPACK-LICENSE.txt")):shutil.copyfile(HERE/a,web/b)
    R["browser_bundle"]={"version":pin["version"],"archive_sha256":pin["archive_sha256"],"bundle_sha256":pin["bundle_sha256"],"notice_sha256":pin["notice_sha256"],"node_installed":False,"static_unreviewed_snapshot_utc":pin["advisory_observed_utc"],"fresh_advisory_categories":["reviewed","malware"],"expanded_bytes":len(expanded)}
    return web
def phase(label):
    R["phase"]=label
    R.setdefault("phase_trace",[]).append({"phase":label,"elapsed_seconds":round(time.monotonic()-START,3)})
def safe_error(e):
    if isinstance(e,Hold):return str(e)
    return type(e).__name__
def desktop_preflight():
    # Read-only Win32 checks of the current process/window station. No desktop switching.
    phase("desktop_preflight")
    k=ctypes.WinDLL("kernel32",use_last_error=True)
    u=ctypes.WinDLL("user32",use_last_error=True)
    k.ProcessIdToSessionId.argtypes=[wintypes.DWORD,ctypes.POINTER(wintypes.DWORD)]
    k.ProcessIdToSessionId.restype=wintypes.BOOL
    k.GetCurrentThreadId.restype=wintypes.DWORD
    u.GetProcessWindowStation.restype=wintypes.HANDLE
    u.GetThreadDesktop.argtypes=[wintypes.DWORD];u.GetThreadDesktop.restype=wintypes.HANDLE
    u.OpenInputDesktop.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD];u.OpenInputDesktop.restype=wintypes.HANDLE
    u.CloseDesktop.argtypes=[wintypes.HANDLE];u.CloseDesktop.restype=wintypes.BOOL
    u.GetUserObjectInformationW.argtypes=[wintypes.HANDLE,ctypes.c_int,ctypes.c_void_p,wintypes.DWORD,ctypes.POINTER(wintypes.DWORD)]
    u.GetUserObjectInformationW.restype=wintypes.BOOL
    class Flags(ctypes.Structure):
        _fields_=[("inherit",wintypes.BOOL),("reserved",wintypes.BOOL),("flags",wintypes.DWORD)]
    sid=wintypes.DWORD()
    need(k.ProcessIdToSessionId(os.getpid(),ctypes.byref(sid)),"SESSION_QUERY")
    station=u.GetProcessWindowStation();need(station,"WINDOW_STATION_QUERY")
    n=wintypes.DWORD();flags=Flags()
    need(u.GetUserObjectInformationW(station,1,ctypes.byref(flags),ctypes.sizeof(flags),ctypes.byref(n)),"WINDOW_STATION_FLAGS")
    visible=bool(flags.flags & 1)
    info={"session_id":sid.value,"visible_window_station":visible,"input_desktop_open":False,"same_input_desktop":False}
    R["desktop_preflight"]=info
    need(sid.value!=0 and visible,"HOSTED_INTERACTIVE_DESKTOP_UNAVAILABLE")
    def object_name(handle):
        buf=ctypes.create_unicode_buffer(256);size=wintypes.DWORD()
        need(handle and u.GetUserObjectInformationW(handle,2,buf,ctypes.sizeof(buf),ctypes.byref(size)),"DESKTOP_NAME_QUERY")
        return buf.value
    own=u.GetThreadDesktop(k.GetCurrentThreadId())
    inp=u.OpenInputDesktop(0,False,0x0001) # DESKTOP_READOBJECTS only
    info["input_desktop_open"]=bool(inp)
    if not inp:
        info["input_desktop_error"]=ctypes.get_last_error()
        raise Hold("HOSTED_INPUT_DESKTOP_UNAVAILABLE")
    try:
        info["same_input_desktop"]=object_name(own).casefold()==object_name(inp).casefold()
    finally: u.CloseDesktop(inp)
    need(info["same_input_desktop"],"HOSTED_INPUT_DESKTOP_MISMATCH")
    # Preflight only. Actual browser focus and visibility are still required.
def native_query_env(base,profile):
    # Native Windows COM/module discovery uses the disposable runner's actual shell context.
    # No GitHub/token/credential variables are copied; temp remains scoped.
    keys={"userprofile","home","appdata","localappdata","homedrive","homepath","username","userdomain","sessionname","programdata","allusersprofile"}
    env={k:v for k,v in base.items() if k.lower() not in keys and k.lower()!="psmodulepath"}
    env.update({k:v for k,v in os.environ.items() if k.lower() in keys})
    env["PSModulePath"]=str(pathlib.Path(os.environ["SystemRoot"])/"System32"/"WindowsPowerShell"/"v1.0"/"Modules")
    env["LAP_PROFILE"]=str(profile)
    return env
def native_shell(env,script,limit):
    deadline()
    shell=pathlib.Path(os.environ["SystemRoot"])/"System32"/"WindowsPowerShell"/"v1.0"/"powershell.exe"
    p=subprocess.run([str(shell),"-NoProfile","-NonInteractive","-Command",script],env=env,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=limit,check=False)
    need(p.returncode==0 and len(p.stdout)<=4096,"NATIVE_QUERY_FAILED")
    return p.stdout.decode("utf-8",errors="strict").strip()
def profile_count(env):
    raw=native_shell(env,r"""$ErrorActionPreference='Stop'
$rows=@(Get-CimInstance -ClassName Win32_Process -Filter "Name='chrome.exe'" -Property CommandLine,ProcessId -OperationTimeoutSec 10)
$unknown=@($rows | Where-Object { -not $_.CommandLine }).Count
$matching=@($rows | Where-Object { $_.CommandLine -and $_.CommandLine.IndexOf($env:LAP_PROFILE,[StringComparison]::OrdinalIgnoreCase) -ge 0 }).Count
ConvertTo-Json -InputObject @{matching=$matching;unknown=$unknown} -Compress
""",25)
    row=json.loads(raw,object_pairs_hook=unique)
    need(set(row)=={"matching","unknown"} and all(type(v) is int and v>=0 for v in row.values()),"PROFILE_QUERY_SHAPE")
    return row
def browser_native_preflight(root,env):
    phase("browser_native_preflight")
    dr=root/"browser";dr.mkdir();profile=dr/"profile";profile.mkdir()
    native=native_query_env(env,profile)
    chrome=pathlib.Path(os.environ["ProgramFiles"])/"Google"/"Chrome"/"Application"/"chrome.exe"
    need(chrome.is_file(),"PREINSTALLED_BROWSER");no_link(chrome)
    native["LAP_CHROME"]=str(chrome)
    version=native_shell(native,"$ErrorActionPreference='Stop'; (Get-Item -LiteralPath $env:LAP_CHROME).VersionInfo.ProductVersion",20)
    need(re.fullmatch(r"[0-9]+(?:\\.[0-9]+){3}",version) is not None,"INSTALLED_CHROME_VERSION")
    row=profile_count(native)
    R["browser_native_preflight"]={"installed_browser_version":version,"profile_query":row}
    need(row=={"matching":0,"unknown":0},"PROFILE_PREFLIGHT_HOLD")
def diagnostic_tags(raw):
    # Fixed categories only, no path, payload, session, cookie or credential text.
    lower=raw.lower()
    tokens={"devtools_port":b"devtoolsactiveport","chrome_launch":b"launching chrome","chrome_not_reachable":b"chrome not reachable","chrome_crash":b"chrome failed to start","session_not_created":b"session not created","version_mismatch":b"only supports chrome version","access_denied":b"access is denied","timeout":b"timed out","disconnected":b"disconnected","profile_in_use":b"user data directory is already in use","sandbox":b"sandbox","devtools":b"devtools"}
    return {key for key,token in tokens.items() if token in lower}
class DriverDiagnostics:
    def __init__(self,pipe):
        self.pipe=pipe;self.count=0;self.digest=hashlib.sha256();self.tags=set();self.overflow=False;self.error=None
        self.thread=threading.Thread(target=self.read,daemon=True);self.thread.start()
    def read(self):
        tail=b""
        try:
            with self.pipe:
                while True:
                    chunk=self.pipe.read1(4096)
                    if not chunk:break
                    self.count+=len(chunk)
                    if self.count>M:
                        self.overflow=True;break
                    self.digest.update(chunk);self.tags.update(diagnostic_tags(tail+chunk));tail=(tail+chunk)[-128:]
        except Exception as e:self.error=type(e).__name__
    def check(self):
        need(not self.overflow and self.error is None,"DRIVER_DIAGNOSTIC_CAP_OR_READ")
    def finish(self):
        self.thread.join(timeout=5)
        return {"bytes_observed":self.count,"sha256_prefix":self.digest.hexdigest(),"categories":sorted(self.tags),"overflow":self.overflow,"read_error":self.error,"reader_closed":not self.thread.is_alive()}
class Driver:
    def __init__(self,port,root,started,diagnostics):
        self.base="http://127.0.0.1:"+str(port);self.root=root;self.started=started;self.sid=None;self.diagnostics=diagnostics
        self.opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    def request(self,method,path,body=None):
        deadline();need(time.monotonic()-self.started<400,"PILOT_RUNTIME_DEADLINE")
        need(re.fullmatch(r"/[A-Za-z0-9_./:-]+",path) is not None and ".." not in path,"DRIVER_PATH")
        data=None if body is None else json.dumps(body,separators=(",",":")).encode()
        req=urllib.request.Request(self.base+path,data=data,headers={"Content-Type":"application/json"},method=method)
        route="status" if path=="/status" else "new_session" if path=="/session" else "session_command"
        R["driver_last_command"]={"method":method,"route":route}
        self.diagnostics.check();sample(self.root)
        request_timeout=3 if route=="status" else 75 if route=="new_session" else 15
        try:
            with self.opener.open(req,timeout=request_timeout) as res:
                raw=res.read(M+1);need(len(raw)<=M and res.status==200,"DRIVER_RESPONSE")
        except urllib.error.HTTPError as e:
            status=e.code
            if route=="new_session":
                error_body=e.read(16385)
                R["driver_session_http_error"]={"status":status,"bounded":len(error_body)<=16384,"categories":sorted(diagnostic_tags(error_body[:16384]))}
            e.close();raise Hold("DRIVER_HTTP_"+str(status)) from None
        except (TimeoutError,socket.timeout) as e:
            raise Hold("DRIVER_TIMEOUT_"+route.upper()) from None
        self.diagnostics.check();sample(self.root)
        result=json.loads(raw,object_pairs_hook=unique);need(isinstance(result,dict) and "value" in result,"DRIVER_SHAPE")
        value=result["value"];need(not isinstance(value,dict) or "error" not in value,"DRIVER_ERROR")
        return value
    def session(self,method,path,body=None):
        need(self.sid is not None,"DRIVER_SESSION");return self.request(method,"/session/"+self.sid+path,body)
    def state(self):
        return self.session("POST","/execute/sync",{"script":"return typeof window.proofState==='function' ? window.proofState() : null;","args":[]})
    def element(self,id):
        need(re.fullmatch(r"[a-z0-9-]+",id) is not None,"ELEMENT_ID")
        e=self.session("POST","/element",{"using":"css selector","value":"#"+id})
        key=e.get("element-6066-11e4-a52e-4f735466cecf");need(isinstance(key,str) and re.fullmatch(r"[A-Za-z0-9.:-]+",key),"ELEMENT_KEY");return key
    def type(self,id,value):
        self.session("POST","/element/"+self.element(id)+"/value",{"text":value,"value":list(value)})
    def wait(self,predicate,timeout=20):
        until=time.monotonic()+timeout
        while time.monotonic()<until:
            sample(self.root);s=self.state()
            if s is not None:
                need(isinstance(s,dict),"BROWSER_STATE_SHAPE")
                R["browser_last_state"]=s
                need(not s.get("errors"),"BROWSER_ASSERTION")
                need(s.get("visible")=="visible" and s.get("focused") is True,"FOREGROUND_UNAVAILABLE")
                if predicate(s):return s
            time.sleep(.1)
        raise Hold("BROWSER_WAIT_TIMEOUT")
    def click(self,id,label,timeout=20):
        prev=self.wait(lambda s:True)
        count=prev["actions"]["count"]
        self.session("POST","/element/"+self.element(id)+"/click",{})
        return self.wait(lambda s:s["actions"]["count"]>count and s["action_names"][-1]==label,timeout)
def driver_cleanup(p):
    if p is not None and p.poll() is None:
        exe=pathlib.Path(os.environ["SystemRoot"])/"System32"/"taskkill.exe"
        subprocess.run([str(exe),"/PID",str(p.pid),"/T","/F"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10,check=False)
        if p.poll() is None:p.kill()
        p.wait(timeout=10)
def resource_sample(env,label):
    deadline()
    # Scoped process tree by owned PIDs plus the unique profile directory; output numbers only.
    shell=pathlib.Path(os.environ["SystemRoot"])/"System32"/"WindowsPowerShell"/"v1.0"/"powershell.exe"
    script=r"""$ErrorActionPreference='Stop'
$server=[int]$env:LAP_SERVER_PID;$driver=[int]$env:LAP_DRIVER_PID
$all=@(Get-CimInstance -ClassName Win32_Process -OperationTimeoutSec 10)
$owned=@($driver)
$owned+=@($all | Where-Object {$_.Name -eq 'chrome.exe' -and $_.CommandLine -and $_.CommandLine.Contains($env:LAP_PROFILE)} | ForEach-Object {[int]$_.ProcessId})
do {$old=$owned.Count; $owned=@(($owned+@($all | Where-Object {$owned -contains [int]$_.ParentProcessId} | ForEach-Object {[int]$_.ProcessId}))|Sort-Object -Unique)} while($owned.Count -ne $old)
$rows=@()
foreach($id in @($owned+$server|Sort-Object -Unique)){
  $p=Get-Process -Id $id -ErrorAction SilentlyContinue
  if($p){$family=if($id -eq $server){'server'}elseif($id -eq $driver){'driver'}else{'browser_tree'}; $rows+=@{family=$family;cpu_seconds=[double]$p.CPU;working_set=[long]$p.WorkingSet64;private_bytes=[long]$p.PrivateMemorySize64}}
}
ConvertTo-Json -InputObject @($rows) -Compress
"""
    # Avoid automatic PowerShell $PID/$id ambiguity by using a non-reserved variable.
    p=subprocess.run([str(shell),"-NoProfile","-NonInteractive","-Command",script],env=env,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=15,check=False)
    need(p.returncode==0 and len(p.stdout)<=M,"RESOURCE_SAMPLE")
    rows=json.loads(p.stdout,object_pairs_hook=unique);need(isinstance(rows,list) and len(rows)<=128,"RESOURCE_ROWS")
    grouped={}
    for row in rows:
        family=row["family"];need(family in ("server","driver","browser_tree") and all(isinstance(row[k],(int,float)) and row[k]>=0 for k in ("cpu_seconds","working_set","private_bytes")),"RESOURCE_ROW")
        g=grouped.setdefault(family,{"processes":0,"cpu_seconds":0,"working_set":0,"private_bytes":0})
        g["processes"]+=1
        for k in ("cpu_seconds","working_set","private_bytes"):g[k]+=row[k]
    need(set(grouped)=={"server","driver","browser_tree"},"RESOURCE_FAMILIES")
    R.setdefault("resource_samples",[]).append({"label":label,"families":grouped})
def runtime(root,dotnet,server,web):
    phase("runtime_setup")
    start=time.monotonic();sr=root/"server";se,sbin=server
    creds={"LAP_D140_MANAGER":"Aa9!"+secrets.token_hex(24),"LAP_D140_DISPATCHER":"Aa9!"+secrets.token_hex(24)};se.update(creds)
    data=sr/"data";data.mkdir();ready=sr/"ready.json";sout=sr/"server-output.txt"
    dr=root/"browser";profile=dr/"profile";need(profile.is_dir(),"PROFILE_PREFLIGHT_MISSING")
    chrome=pathlib.Path(os.environ["ProgramFiles"])/"Google"/"Chrome"/"Application"/"chrome.exe"
    wdroot=pathlib.Path(os.environ["CHROMEWEBDRIVER"]);driver=wdroot/"chromedriver.exe"
    need(chrome.is_file() and driver.is_file(),"PREINSTALLED_BROWSER_DRIVER")
    no_link(chrome);no_link(driver)
    denv=clean_env(dr);denv.update({"LAP_PROFILE":str(profile)})
    denv.update({k:v for k,v in os.environ.items() if k.lower() in {"username","userdomain","sessionname","programdata","allusersprofile"}})
    drive,home=ntpath.splitdrive(denv["USERPROFILE"]);denv.update(HOMEDRIVE=drive,HOMEPATH=home)
    qenv=native_query_env(denv,profile)
    ver=command(str(driver),["--version"],dr,denv,"driver_version",15).strip()
    match=re.fullmatch(r"ChromeDriver ([0-9.]+)(?: .*)?",ver);need(match is not None,"DRIVER_VERSION")
    need(match[1].split(".")[0]==R["browser_native_preflight"]["installed_browser_version"].split(".")[0],"INSTALLED_BROWSER_DRIVER_MAJOR_MISMATCH")
    R["browser_toolchain"]={"driver_version":match[1],"driver_sha256":file_digest(driver),"browser_sha256":file_digest(chrome),"headless":False,"accept_insecure_certs":False,"exact_spki_exception_only":True}
    with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as sock:sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
    sp=dp=None;wd=None;diagnostics=None;R["runtime_issued"]=True
    def tick():
        sample(root);need(time.monotonic()-start<400,"PILOT_RUNTIME_DEADLINE");need(sout.stat().st_size<=M,"SERVER_OUTPUT_CAP");time.sleep(.05)
    try:
        with sout.open("wb") as sf:
            phase("server_launch")
            sp=subprocess.Popen([dotnet,"exec",str(sbin),str(data),str(sr/"identity.json"),str(sr/"fixture.json"),str(ready),str(web)],cwd=sr,env=se,stdin=subprocess.PIPE,stdout=sf,stderr=subprocess.STDOUT)
            while not ready.exists():need(sp.poll() is None,"SERVER_EARLY_EXIT");tick()
            phase("server_ready")
            no_link(ready);need(ready.stat().st_size<=4096,"READY_CAP");rd=read_json(ready);url=urllib.parse.urlsplit(rd["url"])
            need(set(rd)=={"url","thumb","spki","epoch"} and url.scheme=="https" and url.hostname=="127.0.0.1" and url.port and url.path=="/" and not url.query and not url.fragment and not url.username and re.fullmatch(r"[A-F0-9]{64}",rd["thumb"]) and rd["epoch"]=="SIM-LOAD-v1:W1:R1:1" and len(base64.b64decode(rd["spki"],validate=True))==32,"READY_ENDPOINT")
            phase("driver_launch")
            dp=subprocess.Popen([str(driver),"--port="+str(port),"--allowed-ips=127.0.0.1","--log-level=WARNING"],cwd=dr,env=denv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            diagnostics=DriverDiagnostics(dp.stdout)
            wd=Driver(port,root,start,diagnostics)
            until=time.monotonic()+20
            while True:
                need(dp.poll() is None and time.monotonic()<until,"DRIVER_START")
                try:
                    if wd.request("GET","/status").get("ready"):break
                except urllib.error.URLError:pass
                except Hold as e:
                    if str(e)!="DRIVER_TIMEOUT_STATUS":raise
                tick()
            phase("driver_ready")
            args=["--user-data-dir="+str(profile),"--ignore-certificate-errors-spki-list="+rd["spki"],"--window-size=1366,768","--no-first-run","--no-default-browser-check","--disable-background-networking","--disable-default-apps","--disable-component-update","--disable-sync","--proxy-server=direct://","--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"]
            phase("browser_session_create")
            caps=wd.request("POST","/session",{"capabilities":{"alwaysMatch":{"browserName":"chrome","acceptInsecureCerts":False,"goog:chromeOptions":{"binary":str(chrome),"args":args,"excludeSwitches":["enable-logging"],"prefs":{"credentials_enable_service":False,"profile.password_manager_enabled":False}}}}})
            wd.sid=caps["sessionId"];need(re.fullmatch(r"[A-Za-z0-9-]+",wd.sid),"SESSION_ID")
            c=caps["capabilities"];browser=c["browserVersion"];actualDriver=c["chrome"]["chromedriverVersion"].split(" ")[0]
            need(c["browserName"]=="chrome" and c["acceptInsecureCerts"] is False and browser.split(".")[0]==actualDriver.split(".")[0] and actualDriver==match[1],"BROWSER_DRIVER_MATCH")
            R["browser_toolchain"].update(browser_version=browser,actual_driver_version=actualDriver)
            phase("browser_navigation")
            wd.session("POST","/url",{"url":rd["url"]})
            state=wd.wait(lambda s:s.get("version")=="10.0.11",30)
            need(wd.session("GET","/url")==rd["url"],"EXACT_BROWSER_ORIGIN")
            phase("browser_foreground_verified")
            R["browser_foreground"]=True
            qenv.update(LAP_DRIVER_PID=str(dp.pid),LAP_SERVER_PID=str(sp.pid))
            phase("resource_before_load")
            resource_sample(qenv,"before_load")
            phase("authentication")
            wd.click("anonymous","anonymous")
            wd.type("user","manager-proof");wd.type("password",creds["LAP_D140_MANAGER"])
            wd.click("login","login")
            cookies=wd.session("GET","/cookie")
            ck=[x for x in cookies if x.get("name")=="__Host-LapProof"]
            need(len(ck)==1 and ck[0].get("httpOnly") is True and ck[0].get("secure") is True and ck[0].get("sameSite")=="Strict" and ck[0].get("path")=="/" and ck[0].get("domain")=="127.0.0.1","BROWSER_COOKIE_FLAGS")
            R["browser_cookie_flags"]=True
            wd.click("connect","connect");wd.click("deny","denial");wd.click("csrf-deny","csrf-denial")
            phase("joint_load")
            wd.click("start","start")
            wd.wait(lambda s:s["seq"]>=12 and s["assets"]==150)
            for i in range(3):wd.click("filter","filter");wd.click("asset-2","select")
            phase("t1_steps")
            wd.click("pause","pause")
            for i in range(15):wd.click("step","step")
            # Actual disconnect/catch-up with the producer running.
            phase("disconnect_recovery")
            wd.click("slow","slow");wd.wait(lambda s:not s["pumping"]);a=wd.click("disconnect","disconnect")["cursor"]
            until=time.monotonic()+3
            while time.monotonic()<until:tick()
            b=wd.click("reconnect","reconnect")["cursor"];need(b>a,"MISSED_FACT_RECOVERY")
            wd.click("resume","resume")
            R["disconnect_cursor"]={"before":a,"after":b}
            # Force a real cursor gap larger than the bounded notice buffer.
            phase("slow_consumer")
            before=wd.click("slow","slow")["resyncs"]
            for i in range(10):wd.click("filter","filter");wd.click("asset-2","select")
            slowState=wd.wait(lambda s:s["queued_cursor"]-s["cursor"]>64,50)
            R["slow_gap"]={"from":slowState["cursor"],"to":slowState["queued_cursor"],"buffer":slowState["buffer"]}
            resource_sample(qenv,"slow_consumer")
            wd.click("resume","resume");wd.wait(lambda s:s["resyncs"]>before and s["cursor"]>=slowState["queued_cursor"],20)
            phase("final_browser_oracle")
            wd.click("resync","resync")
            state=wd.wait(lambda s:s["complete"] and s["seq"]==1020 and s["cursor"]==170 and s["assets"]==150,60)
            need(state["auth"] and state["anonymous"]==1 and state["denials"]==1 and state["csrf_denied"]==1 and state["pause_verified"]==1 and state["t1steps"]==15 and state["races"]>0 and state["resyncs"]>=3 and state["overflow"]>0 and state["received"]>0 and state["applied"]>0 and state["interaction"]["count"]>=26 and state["interaction"]["p95"]<=500 and state["updates"]["count"]>0 and state["updates"]["p95"]<=2000 and state["frame_dropped"]==0 and all(x=="visible" for x in state["visibility"]),"BROWSER_FUNCTIONAL_OR_METRIC_HOLD")
            R["browser_result"]=state
            resource_sample(qenv,"final_live")
            phase("browser_session_close")
            wd.session("DELETE","");wd.sid=None
            phase("server_final_oracle")
            sp.stdin.write(b"STOP\n");sp.stdin.flush();sp.stdin.close()
            while sp.poll() is None:tick()
            s=process_receipt(sp,sout,"server_process")
            j=s["joint"];t1=s["t1"];con=s["continuation"]
            need(sp.returncode==0 and s["status"]=="PASS" and s["loaded_native_sha256"]==MANIFEST["native_sha256"] and s["pulse_count"]>0 and j["warm_wall_seconds"]>=5 and j["measured_wall_seconds"]>=80 and j["warm_batches"]==60 and j["measured_batches"]==960 and j["measured_samples"]==144000 and j["cursor"]==170 and j["seq"]==1020 and j["latest_rows"]==150 and j["retained_rows"]==1800 and j["digest"]==j["restored_digest"] and con["original_digest"]==con["restored_digest"] and con["seq"]==1026 and con["cursor"]==171 and con["backup_sha256"]==j["backup_sha256"] and t1["facts"]==13 and t1["steps"]==15 and t1["digest"]==t1["independent_digest"],"SERVER_JOINT_ORACLE")
            R["status"]="S10_PILOT_REVIEW_REQUIRED"
    except Exception as e:
        R["primary_failure"]={"phase":R.get("phase"),"error":safe_error(e)}
        raise
    finally:
        prior=R.get("phase");phase("cleanup")
        errors=[]
        if wd is not None and wd.sid is not None:
            try:wd.session("DELETE","")
            except Exception as e:errors.append({"step":"session_delete","error":safe_error(e)})
        if sp is not None and sp.poll() is not None and sout.exists() and "server_process" not in R:
            try:process_receipt(sp,sout,"server_process")
            except Exception as e:errors.append({"step":"server_receipt","error":safe_error(e)})
        for label,p in (("driver",dp),("server",sp)):
            try:driver_cleanup(p)
            except Exception as e:
                errors.append({"step":label+"_tree_stop","error":safe_error(e)})
                if p is not None and p.poll() is None:
                    try:p.kill();p.wait(timeout=5)
                    except Exception as e2:errors.append({"step":label+"_stop","error":safe_error(e2)})
        R["process_cleanup"]=all(p is None or p.poll() is not None for p in (dp,sp))
        if diagnostics is not None:
            R["driver_diagnostics"]=diagnostics.finish()
            if diagnostics.overflow or diagnostics.error or diagnostics.thread.is_alive():
                errors.append({"step":"driver_diagnostics","error":"DRIVER_DIAGNOSTIC_HOLD"})
        # Independent query uses native shell context and reports unknown rows fail-closed.
        remaining=None
        if dp is None:
            remaining=0
        else:
            try:
                row=profile_count(qenv);R["cleanup_profile_query"]=row
                if row["unknown"]==0:remaining=row["matching"]
                else:errors.append({"step":"profile_query","error":"PROFILE_QUERY_UNREADABLE_ROWS"})
            except Exception as e:errors.append({"step":"profile_query","error":safe_error(e)})
        R["browser_profile_processes_remaining"]=remaining
        R["cleanup_errors"]=errors
        R["runtime_seconds"]=round(time.monotonic()-start,6)
        R["phase_before_cleanup"]=prior
        if not(R["process_cleanup"] and remaining==0 and R["runtime_seconds"]<=420 and not errors):
            R["cleanup_hold"]=True
            if "primary_failure" not in R:raise Hold("PILOT_CLEANUP")
        else:R["cleanup_hold"]=False

def main():
    global SAMPLE_ROOT
    need(sys.version_info>=(3,13),"PRIVATE_TEMP_DIRECTORY_SUPPORT")
    phase("security_audit")
    audit()
    desktop_preflight()
    phase("dependency_and_build")
    need(len(ALL_PINS)==27 and set(ALL_PINS)==set(TARGETS)-{"microsoft.aspnetcore.app.runtime.win-x64"},"EXACT_PINS")
    a,b=map(lambda k:set(MANIFEST["split"][k]["packages"]),("server","client"))
    need(len(a)==13 and len(b)==14 and not a&b and a|b==set(ALL_PINS),"PARTITION")
    dotnet=shutil.which("dotnet.exe");need(dotnet is not None,"SDK_MISSING")
    dotroot=pathlib.Path(os.environ["ProgramFiles"])/"dotnet";need(pathlib.Path(dotnet).resolve()==(dotroot/"dotnet.exe").resolve(),"SDK_ROOT")
    root=None;R["lanes"]={}
    try:
        with tempfile.TemporaryDirectory(prefix="lap-d142-pilot-",dir=os.environ["RUNNER_TEMP"]) as tmp:
            root=pathlib.Path(tmp);SAMPLE_ROOT=root;R["temporary_files_written"]=True
            check=root/"preflight";check.mkdir();env=clean_env(check)
            (check/"global.json").write_text(json.dumps({"sdk":{"version":"10.0.404","rollForward":"disable"}}),encoding="utf-8")
            R["sdk"]=command(dotnet,["--version"],check,env,"sdk_version",30).strip();need(R["sdk"]=="10.0.404","SDK_VERSION")
            rt=command(dotnet,["--list-runtimes"],check,env,"runtime_inventory",30)
            R["runtime_versions"]=[l.split(" [")[0] for l in rt.splitlines() if l.startswith(("Microsoft.NETCore.App ","Microsoft.AspNetCore.App "))]
            need(all(x in R["runtime_versions"] for x in ("Microsoft.NETCore.App 10.0.15","Microsoft.AspNetCore.App 10.0.15")),"RUNTIME_VERSION")
            browser_native_preflight(root,env)
            (root/"server").mkdir()
            web=browser_download(root)
            server=lane(root/"server","server",dotnet)
            need(len(R["archive_requests"])==13 and len(R["requests"])==4 and len(R["packages"])==13 and len(R["browser_requests"])==3 and R["archive_bytes"]+BROWSER_PIN["archive_bytes"]<=128*M,"REQUEST_COUNT")
            R["restore_command_passed"]=True;R["build_compile_runtime"]=True
            runtime(root,dotnet,server,web)
    finally:
        SAMPLE_ROOT=None;R["cleanup"]=root is None or not root.exists()
if __name__=="__main__":
    try:main()
    except Exception as e:
        R["status"]="HELD";R["error"]=str(e) if isinstance(e,Hold) else type(e).__name__
    finally:
        R.setdefault("cleanup",True)
        R["elapsed_seconds"]=round(time.monotonic()-START,6)
        R["finished_utc"]=dt.datetime.now(dt.timezone.utc).isoformat()
        print("LAP_D142_S10_PILOT_C3_RECEIPT "+json.dumps(R,separators=(",",":"),ensure_ascii=True),flush=True)
    sys.exit(0 if R["status"]=="S10_PILOT_REVIEW_REQUIRED" and R["cleanup"] else 1)
