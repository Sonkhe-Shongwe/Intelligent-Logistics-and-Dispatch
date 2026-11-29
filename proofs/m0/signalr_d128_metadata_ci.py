"""D-128: official NuGet metadata only; no archive, restore, build or client execution."""
import collections
import datetime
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
import xml.etree.ElementTree as ET

ROOT = "microsoft.aspnetcore.signalr.client"
VERSION = "10.0.15"
HOST = "https://api.nuget.org"
BRANCH = "refs/heads/qa/p0-13-signalr-metadata-d128-20261129"
OP = "LAP-P013-SIGNALR-METADATA-ONCE-20261129-D128"
MAX_GET, MAX_ONE, MAX_TOTAL = 40, 2*1024**2, 16*1024**2
ID = re.compile(r"[a-z0-9][a-z0-9_.-]{0,99}\Z")
VER = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\Z")
TFMS = ["net10.0", "net9.0", "net8.0", "netstandard2.1", "netstandard2.0", ""]
INDEX = HOST + "/v3/index.json"
REG = HOST + "/v3/registration5-gz-semver2/"
FLAT = HOST + "/v3-flatcontainer/"
START = time.monotonic()
R = {"operation_id": OP, "status": "HELD", "run_id": os.environ.get("GITHUB_RUN_ID"),
     "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"), "activation_sha": os.environ.get("GITHUB_SHA"),
     "started_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
     "target_tfm": "net10.0", "target_rid": "win-x64", "root": [ROOT, VERSION],
     "selection_policy": "Candidate only: stable inclusive lower bound or exact stable pin; existing reviewed lock pin only if within range; conflicting pins held. Known TFM fallback order explicitly recorded, not NuGet resolution.",
     "tfm_preference": TFMS, "requests": [], "nodes": [], "edges": [], "unresolved": [],
     "wire_bytes": 0, "decoded_bytes": 0, "archive_acquisition": False, "restore_build_runtime": False,
     "artifact_upload": False, "persistent_cache": False, "temporary_files_written": 0,
     "advisory_ids_to_review": ["GHSA-67wp-ghc2-fw2g","GHSA-334f-vvp4-7g6p","GHSA-wr8v-9x5q-ggcm"]}

class Hold(RuntimeError):
    pass

def require(ok, message):
    if not ok:
        raise Hold(message)

def deadline():
    require(time.monotonic() - START < 420, "CONTROLLER_DEADLINE")

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, msg, headers, fp)

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect(),
                                    urllib.request.HTTPSHandler(context=ssl.create_default_context()))

def valid_url(url):
    p = urllib.parse.urlsplit(url)
    require(p.scheme == "https" and p.netloc == "api.nuget.org" and not p.query and not p.fragment,
            "OFFICIAL_HOST_ONLY")
    require(url == INDEX or (url.startswith(REG) and re.fullmatch(r"[a-z0-9][a-z0-9_.-]{0,99}/(?:index|[0-9]+\.[0-9]+\.[0-9]+)\.json", url[len(REG):]))
            or (url.startswith(FLAT) and re.fullmatch(r"[a-z0-9][a-z0-9_.-]{0,99}/[0-9]+\.[0-9]+\.[0-9]+/[a-z0-9][a-z0-9_.-]{0,99}\.nuspec", url[len(FLAT):])),
            "METADATA_PATH_ONLY")

def get(url):
    deadline()
    valid_url(url)
    require(len(R["requests"]) < MAX_GET, "GET_CAP")
    require(R["wire_bytes"] < MAX_TOTAL and R["decoded_bytes"] < MAX_TOTAL, "TOTAL_CAP")
    rec = {"url": url, "status": None, "wire_bytes": 0}
    R["requests"].append(rec)
    req = urllib.request.Request(url, method="GET", headers={"Accept-Encoding":"identity",
                                "User-Agent":"LaPioche-D128-metadata-only/1.0"})
    tick = time.monotonic()
    buf = bytearray()
    try:
        with OPENER.open(req, timeout=20) as resp:
            rec["status"] = resp.status
            require(resp.status == 200 and resp.geturl() == url, "UNEXPECTED_HTTP_RESPONSE")
            enc = resp.headers.get("Content-Encoding", "identity").lower()
            rec["encoding"] = enc
            require(enc in ("identity", "gzip"), "UNSUPPORTED_ENCODING")
            length = resp.headers.get("Content-Length")
            cap = min(MAX_ONE, MAX_TOTAL - R["wire_bytes"])
            if length is not None:
                require(length.isdigit() and int(length) <= cap, "RESPONSE_LENGTH_CAP")
            while True:
                deadline()
                require(time.monotonic()-tick < 20, "REQUEST_DEADLINE")
                if len(buf)==cap:
                    require(length is not None and int(length)==cap, "RESPONSE_CAP_BOUNDARY")
                    break
                chunk = resp.read(min(65536, cap-len(buf)))
                if not chunk:
                    break
                buf.extend(chunk)
                rec["wire_bytes"] = len(buf)
                require(len(buf) <= cap, "RESPONSE_CAP")
            require(length is None or len(buf)==int(length), "CONTENT_LENGTH_MISMATCH")
            require(time.monotonic()-tick <= 20, "REQUEST_DEADLINE")
        data = bytes(buf)
        rec["wire_sha256"] = hashlib.sha256(data).hexdigest()
        dec_cap = min(MAX_ONE, MAX_TOTAL-R["decoded_bytes"])
        if enc == "gzip":
            with gzip.GzipFile(fileobj=io.BytesIO(data)) as z:
                data = z.read(dec_cap+1)
        rec["decoded_bytes"] = len(data)
        require(len(data) <= dec_cap, "DECODED_CAP")
        R["decoded_bytes"] += len(data)
        rec["metadata_sha256"] = hashlib.sha256(data).hexdigest()
        require(not data.startswith(b"PK"), "ARCHIVE_DENIED")
        return data
    except urllib.error.HTTPError as e:
        rec["status"] = e.code
        e.close()
        raise Hold("HTTP_STATUS_" + str(e.code)) from None
    finally:
        R["wire_bytes"] += rec["wire_bytes"]
        rec["elapsed_seconds"] = round(time.monotonic()-tick, 6)

def ver(s):
    require(isinstance(s,str) and VER.fullmatch(s), "UNSUPPORTED_VERSION")
    return tuple(map(int,s.split(".")))

def candidate_range(text, existing=None):
    text = text.strip()
    if VER.fullmatch(text):
        lo, hi, inclusive = text, None, False
    elif text.startswith("[") and text.endswith("]") and "," not in text:
        lo, hi, inclusive = text[1:-1].strip(), text[1:-1].strip(), True
    elif text.startswith("[") and text[-1:] in ("]",")") and text.count(",")==1:
        lo, hi = (x.strip() for x in text[1:-1].split(","))
        hi = hi or None
        inclusive = text.endswith("]")
    else:
        raise Hold("UNSUPPORTED_RANGE")
    low = ver(lo)
    if hi is not None:
        high = ver(hi)
        require(high > low or (high == low and inclusive), "INVALID_RANGE")
    pin = existing or lo
    p = ver(pin)
    require(p >= low and (hi is None or p < high or (inclusive and p == high)), "PIN_OUTSIDE_RANGE")
    return pin

def local(tag):
    return tag.rsplit("}",1)[-1]

def child(node, name):
    return next((x for x in node if local(x.tag)==name),None)

def value(node, name):
    x=child(node,name)
    return (x.text or "").strip() if x is not None else ""

def tfm(s):
    s=s.strip().lower().replace(" ","")
    for prefix in (".netcoreapp,version=v", ".netcoreapp"):
        if s.startswith(prefix):
            return "net"+s[len(prefix):]
    if s.startswith(".netstandard,version=v"):
        return "netstandard"+s[len(".netstandard,version=v"):]
    if s.startswith(".netstandard"):
        return "netstandard"+s[len(".netstandard"):]
    return s

def deps(group):
    result=[]
    for d in group:
        if local(d.tag)!="dependency":
            continue
        ident=d.get("id","").lower()
        require(ID.fullmatch(ident), "INVALID_PACKAGE_ID")
        result.append({"id":ident,"range":d.get("version",""),"include":d.get("include"),"exclude":d.get("exclude")})
    return result

def manifest(data, ident, version):
    require(b"<!DOCTYPE" not in data.upper() and b"<!ENTITY" not in data.upper(), "XML_DECLARATION_DENIED")
    root=ET.fromstring(data)
    md=child(root,"metadata")
    require(md is not None and value(md,"id").lower()==ident and value(md,"version")==version, "NUSPEC_IDENTITY")
    repository=child(md,"repository")
    licence=child(md,"license")
    provenance=dict(repository.attrib) if repository is not None else {}
    lic={"type":licence.get("type"),"value":(licence.text or "").strip()} if licence is not None else None
    lic_url=value(md,"licenseUrl")
    node={"id":ident,"version":version,"licence":lic,"licence_url":lic_url,
          "repository":provenance,"authors":value(md,"authors"),"project_url":value(md,"projectUrl")}
    node["holds"]=[]
    if not (provenance.get("url") and (provenance.get("commit") or provenance.get("branch"))):
        node["holds"].append("PROVENANCE_INCOMPLETE")
    if not ((lic and lic["value"]) or lic_url):
        node["holds"].append("LICENCE_METADATA_MISSING")
    d=child(md,"dependencies")
    groups={}
    if d is None:
        groups[""]=[]
    else:
        direct=deps(d)
        for g in d:
            if local(g.tag)=="group":
                k=tfm(g.get("targetFramework",""))
                require(k not in groups, "DUPLICATE_TFM")
                groups[k]=deps(g)
        if direct:
            require("" not in groups, "MIXED_UNGROUPED_DEPENDENCIES")
            groups[""]=direct
        if not groups:
            groups[""]=[]
    require(not any(k.startswith("net10.0-") for k in groups), "UNSUPPORTED_PLATFORM_TFM")
    selected=next((k for k in TFMS if k in groups),None)
    require(selected is not None, "UNSUPPORTED_TFM")
    node.update({"dependency_groups":groups,"selected_tfm":selected,"selected_dependencies":groups[selected]})
    return node

def read_leaf(ident, version):
    leaf=json.loads(get(REG+ident+"/"+version+".json"))
    require(isinstance(leaf,dict), "REGISTRATION_SHAPE")
    expected=FLAT+ident+"/"+version+"/"+ident+"."+version+".nupkg"
    require(leaf.get("packageContent")==expected, "PACKAGE_CONTENT_DECLARATION_MISMATCH")
    if leaf.get("version") is not None:
        require(leaf["version"]==version, "REGISTRATION_VERSION")
    ce=leaf.get("catalogEntry")
    require(isinstance(ce,(str,dict)), "CATALOG_PROVENANCE_MISSING")
    decl={k:leaf[k] for k in ("@id","catalogEntry","packageContent","packageHash","packageHashAlgorithm","listed","published","vulnerabilities") if k in leaf}
    if isinstance(ce,dict):
        decl["catalogEntry"]={k:ce[k] for k in ("@id","id","version","licenseExpression","licenseUrl","repository","vulnerabilities","packageHash","packageHashAlgorithm") if k in ce}
    return decl

def advisories(ident, version):
    data=json.loads(get(REG+ident+"/index.json"))
    for page in data.get("items",[]):
        for item in page.get("items",[]):
            ce=item.get("catalogEntry",{})
            if isinstance(ce,dict) and ce.get("version")==version and str(ce.get("id","")).lower()==ident:
                return {"status":"EXACT_INLINE_REGISTRATION_METADATA","listed":ce.get("listed"),
                        "vulnerabilities_field_present":"vulnerabilities" in ce,
                        "vulnerabilities":ce.get("vulnerabilities"),
                        "licence_expression":ce.get("licenseExpression"),"licence_url":ce.get("licenseUrl")}
    return {"status":"EXACT_INLINE_ENTRY_NOT_AVAILABLE","vulnerabilities":None}

def main():
    require(sys.platform=="win32" and os.environ.get("GITHUB_ACTIONS")=="true"
            and os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted" and os.environ.get("RUNNER_OS")=="Windows"
            and os.environ.get("RUNNER_ARCH")=="X64" and os.environ.get("GITHUB_REPOSITORY")=="Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch"
            and os.environ.get("GITHUB_EVENT_NAME")=="push" and R["run_attempt"]=="1"
            and os.environ.get("GITHUB_REF")==BRANCH and os.environ.get("LAP_PUBLIC_PILOT")=="true"
            and os.environ.get("LAP_D128_APPROVAL")==OP, "APPROVAL_RUNNER_GATE")
    temp=pathlib.Path(os.environ["RUNNER_TEMP"])
    R["scratch_free_bytes"]=shutil.disk_usage(temp).free
    require(R["scratch_free_bytes"]>=2*1024**3, "SCRATCH_MINIMUM")
    lockpath=pathlib.Path(__file__).with_name("sqlite_restore_observed_lock.json")
    lockbytes=lockpath.read_bytes()
    R["reviewed_lock_sha256"]=hashlib.sha256(lockbytes).hexdigest()
    require(R["reviewed_lock_sha256"]=="25d9f9dd050ee96dd691f2e3d0538b254c1e308420dfefa957f1139853479e4e","LOCK_IDENTITY")
    locked=json.loads(lockbytes)["dependencies"]["net10.0"]
    existing={k.lower():v["resolved"] for k,v in locked.items()}
    require(len(existing)==13, "LOCK_COUNT")
    R["existing_reviewed_pins"]=existing
    index=json.loads(get(INDEX))
    resources=index.get("resources",[])
    require(any(x.get("@id")==REG and str(x.get("@type","")).startswith("RegistrationsBaseUrl") for x in resources)
            and any(x.get("@id")==FLAT and str(x.get("@type","")).startswith("PackageBaseAddress") for x in resources),"OFFICIAL_RESOURCE_BINDING")
    pending=collections.deque([(ROOT,VERSION)])
    pins={ROOT:VERSION}
    visited=set()
    while pending:
        deadline()
        ident,version=pending.popleft()
        if ident in visited:
            continue
        visited.add(ident)
        if ident in existing:
            R["nodes"].append({"id":ident,"version":version,"status":"PREVIOUSLY_REVIEWED_REFERENCE_ONLY"})
            continue
        declaration=read_leaf(ident,version)
        node=manifest(get(FLAT+ident+"/"+version+"/"+ident+".nuspec"),ident,version)
        node["registration_declarations_unverified"]=declaration
        R["nodes"].append(node)
        for hold in node["holds"]:
            R["unresolved"].append({"id":ident,"version":version,"hold":hold})
        for edge in node["selected_dependencies"]:
            dep=edge["id"]
            record={"from":ident,"from_version":version,"to":dep,"range":edge["range"],"selected_tfm":node["selected_tfm"]}
            R["edges"].append(record)
            try:
                pin=candidate_range(edge["range"],existing.get(dep))
                record["candidate_pin"]=pin
                record["basis"]="reviewed prior lock reference" if dep in existing else "explicit candidate inclusive lower bound, not resolved lock"
                require(dep not in pins or pins[dep]==pin,"CANDIDATE_VERSION_CONFLICT")
                if dep not in pins:
                    pins[dep]=pin
                    pending.append((dep,pin))
            except Hold as e:
                record["hold"]=str(e)
                R["unresolved"].append(record.copy())
    R["candidate_pins"]=pins
    for node in R["nodes"]:
        if node.get("status")=="PREVIOUSLY_REVIEWED_REFERENCE_ONLY":
            continue
        if len(R["requests"])>=MAX_GET:
            R["unresolved"].append({"id":node["id"],"hold":"ADVISORY_METADATA_GET_CAP"})
            break
        node["advisory_metadata"]=advisories(node["id"],node["version"])
        if node["advisory_metadata"]["status"]!="EXACT_INLINE_REGISTRATION_METADATA":
            R["unresolved"].append({"id":node["id"],"version":node["version"],"hold":"ADVISORY_METADATA_UNRESOLVED"})
    require(not R["unresolved"] and set(pins)==visited, "CANDIDATE_GRAPH_INCOMPLETE")
    R["status"]="METADATA_REVIEW_REQUIRED"

if __name__=="__main__":
    raise SystemExit("D129_ADVISORY_ONLY: consumed D128 runner disabled")

if __name__=="__main__":
    try:
        main()
    except Exception as e:
        R["status"]="HELD"
        R["error"]=str(e) if isinstance(e,Hold) else type(e).__name__
    finally:
        R["finished_utc"]=datetime.datetime.now(datetime.timezone.utc).isoformat()
        R["elapsed_seconds"]=round(time.monotonic()-START,6)
        R["cleanup"]=True
        print("LAP_D128_SIGNALR_METADATA_RECEIPT "+json.dumps(R,separators=(",",":"),ensure_ascii=True),flush=True)
    sys.exit(0 if R["status"]=="METADATA_REVIEW_REQUIRED" else 1)
