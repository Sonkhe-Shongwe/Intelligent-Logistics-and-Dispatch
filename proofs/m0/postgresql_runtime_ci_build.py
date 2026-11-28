"""P0.06 locked .NET build, same reviewed provider graph and CI controls."""
import argparse
import ctypes
import json
import os
import re
import shutil
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True
from database_restore_probe import (
    HERE, SDK, FEED, MAX_DISK, PROFILE_SECONDS, utc, digest, clean_env, configuration,
    project, run, bounded_json, observed_sizes, redact, lock_inventory,
)
from sqlite_runtime_stage_a import FIXTURE, asset_inventory
from database_restore_probe import RECOVERED_LOCK as LOCK, RECOVERED_CONTENT as EXPECTED, MAX_ARCHIVES, verifier_hashes, validate_verifier_hashes
from database_archive_probe import download, expected_url, inspect_archive

RAW = {
    "microsoft.entityframeworkcore/10.0.15": "Mdz83qbhBlsHidzLGR9Yn4fti3mR5BYmo7DnIrfVK/bZ8fvXxExQ1Ohn/LQjtfQZsXGtMHtADlj3NKZtW8Xeaw==",
    "microsoft.entityframeworkcore.relational/10.0.15": "ZwyzheFgjM/FJuPJePTaS3OeX36qe1nZRRInQEKvMF0kfdpi+WGs6Gh51bw9yCBHzl2iRmzXmzBuYurYw3dfJw==",
    "npgsql.entityframeworkcore.postgresql/10.0.4": "rx01+RDGDH9Pr51PoAYx95xZlWPcQvgQYRuKKtOKBjZPhl+9Ey5+irHyh8FCoXOQ4rCP9zB5bqA6ecrHMDqEXw==",
    "microsoft.aspnetcore.identity.entityframeworkcore/10.0.15": "1sPd+vja6FAden0wA3EVn8X4gCqXGLxYgIQu8ixhTjYCyYXLGjZC8d3GnPHqQeSFtlFrlws33+u5RYFmA9I0mw==",
    "microsoft.entityframeworkcore.abstractions/10.0.15": "oRyWy9Ei2lvt5IILzYbzLrP4xAn6p5GCs3M+bC8l/D4MkxxtUw8+Y6xt9neNW47dAXBT+QRPc+nXDvTm1YlJPA==",
    "microsoft.entityframeworkcore.analyzers/10.0.15": "R4O1gQkeRva4PBso1KutuZkj6nD++72xFG5xBCJpCjcZiMLrrp+PCdh//2W3VE+oj1XhS8BVU5taQEmWUEynWw==",
    "npgsql/10.0.4": "XnFM94iudYzR9C+qhk2Eb+fb7ShzZ5mCVfZmDcfoWexge0CdNOX/KAE7KZwJfvRhbCN66FMeHBJbSgrzB31oFw=="
}

def checked_graph():
    lock=bounded_json(LOCK)
    rows=lock_inventory(lock,"postgresql")
    if {n+"/"+v:h for (n,v),h in rows.items()}!=EXPECTED or set(RAW)!=set(EXPECTED):
        raise RuntimeError("Frozen PostgreSQL graph changed")
    return lock,rows

HARNESS = HERE / "postgresql_p06_ci_harness.cs"
STAGE_A_RECEIPT_SHA256 = "5e2b0c786cc8e10a1ee21c79737d096de5c621045c1e30ba86839966ef5ebd13"
REVIEWED = {"microsoft.entityframeworkcore/10.0.15/buildTransitive/net10.0/Microsoft.EntityFrameworkCore.props":"53aa2060a8bdc73506ff9cec8670f83b31a421c55d1f9578ef50a61e09d24954"}
ANALYZER = "microsoft.entityframeworkcore.analyzers/10.0.15/analyzers/dotnet/cs/Microsoft.EntityFrameworkCore.Analyzers.dll"
ALLOW_ELEVATED_BUILD_RUNTIME = False  # owner-local guard not used; CI wrapper requires GitHub-hosted Windows isolation
FLAGS = ["-p:ImportDirectoryBuildProps=false","-p:ImportDirectoryBuildTargets=false",
         "-p:RestoreAdditionalProjectSources=","-p:RestoreFallbackFolders=",
         "-p:RestoreAdditionalProjectFallbackFolders=","-p:NuGetAudit=true",
         "-p:NuGetAuditMode=all","-p:NuGetAuditLevel=low","-p:TreatWarningsAsErrors=true",
         "-p:RestoreIgnoreFailedSources=false"]

def local_config(feed):
    doc = ET.fromstring(configuration())
    source = doc.find("./packageSources/add")
    source.set("key","verified-local")
    source.set("value",str(feed))
    source.attrib.pop("protocolVersion",None)
    doc.find("./packageSourceMapping/packageSource").set("key","verified-local")
    return ET.tostring(doc,encoding="unicode")

def build_project():
    return project("postgresql").replace("<TargetFramework>", """<OutputType>Exe</OutputType>
    <Nullable>enable</Nullable>
    <ImplicitUsings>enable</ImplicitUsings>
    <RunAnalyzers>false</RunAnalyzers>
    <RunAnalyzersDuringBuild>false</RunAnalyzersDuringBuild>
    <UseSharedCompilation>false</UseSharedCompilation>
    <TargetFramework>""",1).replace("</Project>", """  <Target Name="RemoveProofAnalyzers" BeforeTargets="CoreCompile">
    <ItemGroup><Analyzer Remove="@(Analyzer)" /></ItemGroup>
    <Error Condition="'@(Analyzer)' != ''" Text="Unexpected analyzer retained in proof" />
  </Target>
</Project>""")

def self_test():
    _, rows = checked_graph()
    assert len(rows)==7 and set(RAW)==set(EXPECTED) and len(REVIEWED)==1
    doc=ET.fromstring(local_config(Path("verified-feed")))
    assert doc.find("./auditSources/add").get("value")==FEED
    assert doc.find("./packageSources/add").get("key")=="verified-local"
    assert doc.find("./config/add").get("value")=="require"
    p=ET.fromstring(build_project())
    assert p.findtext("./PropertyGroup/RunAnalyzers")=="false"
    assert p.find("./Target/ItemGroup/Analyzer").get("Remove")=="@(Analyzer)"
    return {"status":"PASS_SOURCE_SELF_TEST_ONLY","selected":7,"reviewed_documents":1,
            "elevated_build_runtime_allowed":ALLOW_ELEVATED_BUILD_RUNTIME}

def no_link(path):
    if path.is_symlink() or (getattr(path.stat(follow_symlinks=False),"st_file_attributes",0)&1024):
        raise RuntimeError("Unexpected symlink or reparse point")

def verify_feed(stage):
    no_link(stage)
    feed=stage/"feed"
    no_link(feed)
    if {x.name for x in stage.iterdir()}!={"feed","packages.lock.json"}:
        raise RuntimeError("Unexpected staging contents; preserve for review")
    no_link(stage/"packages.lock.json")
    if bounded_json(stage/"packages.lock.json")!=bounded_json(LOCK):
        raise RuntimeError("Retained lock differs")
    expected_names={key.replace("/",".")+".nupkg" for key in RAW}
    if {x.name for x in feed.iterdir()}!=expected_names:
        raise RuntimeError("Retained feed identity mismatch; do not reacquire automatically")
    docs, executables={},set()
    for key,raw in RAW.items():
        archive=feed/(key.replace("/",".")+".nupkg")
        no_link(archive)
        if not archive.is_file() or digest(archive,"sha512")!=raw:
            raise RuntimeError("Retained archive differs: "+key)
        d,e=asset_inventory(archive)
        docs.update({key+"/"+x["path"]:x["sha256"] for x in d})
        executables.update(key+"/"+x["path"] for x in e)
    if docs!=REVIEWED or executables!={ANALYZER}:
        raise RuntimeError("Build assets differ from reviewed set")
    return feed

def check_imports(root, result):
    cache=root/"packages"
    imported=[]
    for kind in ("props","targets"):
        path=root/"obj"/("Probe.csproj.nuget.g."+kind)
        if not path.is_file():
            raise RuntimeError("Missing generated NuGet "+kind)
        if path.stat().st_size>128*1024:
            raise RuntimeError("Unexpected generated import size")
        doc=ET.parse(path).getroot()
        for node in doc.iter():
            tag=node.tag.rsplit("}",1)[-1]
            if tag in {"UsingTask","Target","Exec","Choose"}:
                raise RuntimeError("Unexpected generated build logic: "+tag)
            if tag!="Import":
                continue
            value=node.attrib.get("Project","").replace("\\","/")
            prefix="$(NuGetPackageRoot)"
            if not value.startswith(prefix):
                raise RuntimeError("Unexpected NuGet import root")
            rel=value[len(prefix):].lstrip("/")
            if rel not in REVIEWED:
                raise RuntimeError("Unreviewed package import: "+rel)
            file=cache/rel
            no_link(file)
            if digest(file)!=REVIEWED[rel]:
                raise RuntimeError("Imported asset hash changed: "+rel)
            imported.append(rel)
    result["reviewed_imports"]=imported

def validate_assets(root, result, feed):
    observed=bounded_json(root/"packages.lock.json")
    if observed!=bounded_json(LOCK):
        raise RuntimeError("Locked replay changed graph")
    rows=lock_inventory(observed,"postgresql")
    assets=bounded_json(root/"obj"/"project.assets.json")
    targets={k:sorted(n for n,v in target.items() if v.get("type")=="package") for k,target in assets["targets"].items()}
    for items in targets.values():
        if {x.lower() for x in items}!=set(EXPECTED):
            raise RuntimeError("Selected assets differ")
    if not any(k.endswith("/win-x64") for k in targets):
        raise RuntimeError("Missing Windows x64 graph")
    result["asset_target_packages"]=targets
    cache=root/"packages"
    for (name,version),content in rows.items():
        key=name+"/"+version
        directory=cache/name/version
        archive=directory/(name+"."+version+".nupkg")
        if digest(archive,"sha512")!=RAW[key]:
            raise RuntimeError("Restored raw archive changed: "+key)
        meta=bounded_json(directory/".nupkg.metadata")
        sidecar=directory/(name+"."+version+".nupkg.sha512")
        if sidecar.read_text(encoding="utf-8-sig").strip()!=RAW[key]:
            raise RuntimeError("Restored raw sidecar differs: "+key)
        if meta.get("contentHash")!=content:
            raise RuntimeError("Restored content hash changed: "+key)
        if Path(meta.get("source","")).resolve()!=feed.resolve():
            raise RuntimeError("Unexpected restored source: "+key)
    observed_archives={p.parent.parent.name+"/"+p.parent.name for p in cache.rglob("*.nupkg")}
    if observed_archives!=set(EXPECTED):
        raise RuntimeError("Unexpected locked replay archive set")
    result["verified_cache_packages"]=len(rows)
    check_imports(root,result)


def prepare(root, dotnet, result, deadline):
    env=clean_env(root)
    cfg=root/"NuGet.Config"
    cfg.write_text(configuration(),encoding="utf-8")
    (root/"global.json").write_text(json.dumps({"sdk":{"version":SDK,"rollForward":"disable"}}),encoding="utf-8")
    result["sdk"]=run(root,env,dotnet,["--version"],deadline,result,"sdk_version",30).strip()
    if result["sdk"]!=SDK:
        raise RuntimeError("Reviewed SDK changed")
    feed=root/"feed";feed.mkdir()
    _,rows=checked_graph()
    shutil.copyfile(LOCK,root/"packages.lock.json")
    for (name,version),content in sorted(rows.items()):
        key=name+"/"+version
        archive=feed/(name+"."+version+".nupkg")
        item={"id":name,"version":version,"expected_content_sha512":content,"status":"PENDING"}
        result["packages"].append(item)
        count,raw=download(expected_url(name,version),archive,MAX_ARCHIVES-result["downloaded_bytes"])
        result["downloaded_bytes"]+=count
        item.update(bytes=count,raw_archive_sha512=raw)
        if raw!=RAW[key] or not inspect_archive(archive,name,version)["signature_entry_present"]:
            raise RuntimeError("Unreviewed package archive")
        output=run(root,env,dotnet,["nuget","verify",archive,"--all","--verbosity","detailed","--configfile",cfg],
                   deadline,result,"verify:"+key,90)
        hashes=verifier_hashes(output);validate_verifier_hashes(hashes,content)
        item["verifier_content_hashes"]=hashes
        docs,executables=asset_inventory(archive)
        item["build_documents"]=[{"path":d["path"],"sha256":d["sha256"]} for d in docs]
        item["build_executable_assets"]=executables
        item["status"]="VERIFIED"
        if time.monotonic()>=deadline:
            raise RuntimeError("Acquisition deadline")
    for child in root.iterdir():
        if child.name in {"feed","packages.lock.json"}:
            continue
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()
    verify_feed(root)
    result["status"]="REVIEW_REQUIRED"

def build(root,stage,dotnet,result,deadline):
    feed=verify_feed(stage)
    result["verified_feed_packages"]=7
    env=clean_env(root)
    cfg=root/"NuGet.Config";cfg.write_text(local_config(feed),encoding="utf-8")
    (root/"global.json").write_text(json.dumps({"sdk":{"version":SDK,"rollForward":"disable"}}),encoding="utf-8")
    csproj=root/"Probe.csproj";csproj.write_text(build_project(),encoding="utf-8")
    shutil.copyfile(HARNESS,root/"Program.cs")
    shutil.copyfile(FIXTURE,root/"fixture.json")
    shutil.copyfile(LOCK,root/"packages.lock.json")
    result["sdk"]=run(root,env,dotnet,["--version"],deadline,result,"sdk_version",30).strip()
    if result["sdk"]!=SDK:
        raise RuntimeError("Reviewed SDK changed")
    restore=["restore",csproj,"--configfile",cfg,"--packages",root/"packages",
             "--locked-mode","--no-http-cache","--disable-parallel","--disable-build-servers",
             "--verbosity","normal","-p:ImportProjectExtensionProps=false","-p:ImportProjectExtensionTargets=false"]+FLAGS
    output=run(root,env,dotnet,restore,deadline,result,"locked_restore",180)
    audit_urls=re.findall(r"(?im)^\s*OK\s+(https://api\.nuget\.org/[^\s]+vulnerab[^\s]+)",output)
    if not audit_urls:
        raise RuntimeError("No positive official advisory retrieval evidence")
    result["audit_ok_urls"]=sorted(set(audit_urls))
    result["locked_restore_complete"]=True
    validate_assets(root,result,feed)
    result["prebuild_checks_complete"]=True
    run(root,env,dotnet,["build",csproj,"--no-restore","--disable-build-servers","-c","Release","--verbosity","normal","-m:1"]+FLAGS,deadline,result,"build",120)
    result["build_complete"]=True
    binary=root/"bin"/"Release"/"net10.0"/"win-x64"/"Probe.dll"
    if not binary.is_file():
        raise RuntimeError("Missing compiled proof")
    return env,binary
