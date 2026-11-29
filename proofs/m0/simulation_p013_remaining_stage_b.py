"""D-123 remaining-scope database proof source only; execution not authorised."""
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
from sqlite_runtime_stage_a import RAW, asset_inventory
FIXTURE = HERE / "simulation_p013_fixture.json"
from database_sqlite_recovery_probe import LOCK, EXPECTED, checked_graph

HARNESS = HERE / "simulation_p013_remaining_harness.cs"
STAGE_A_RECEIPT_SHA256 = "5e2b0c786cc8e10a1ee21c79737d096de5c621045c1e30ba86839966ef5ebd13"
REVIEWED = {
    "microsoft.entityframeworkcore/10.0.15/buildTransitive/net10.0/Microsoft.EntityFrameworkCore.props": "53aa2060a8bdc73506ff9cec8670f83b31a421c55d1f9578ef50a61e09d24954",
    "microsoft.extensions.dependencymodel/10.0.15/buildTransitive/netcoreapp2.0/Microsoft.Extensions.DependencyModel.targets": "52b398950c0e7ef4a5c435647914123272315cb5a90872ca42968bcfb881b5ec",
    "microsoft.extensions.dependencymodel/10.0.15/buildTransitive/net461/Microsoft.Extensions.DependencyModel.targets": "751387c9e54e8edc2e520499aacbf5b9b053900da3bc77aa2d1df1232e07e18e",
    "sqlite/3.54.1/build/net471/SQLite.props": "6166313f0c08787480713e2ba49553c86a5be00621fc64f105a4f48153d3bd92",
    "sqlite/3.54.1/build/net471/SQLite.targets": "84caaac85b7444c9c2d2ebc7e86aaa719759c83c00b105abad59ab202c7f6616",
    "sqlite/3.54.1/buildTransitive/net471/SQLite.props": "6166313f0c08787480713e2ba49553c86a5be00621fc64f105a4f48153d3bd92",
    "sqlite/3.54.1/buildTransitive/net471/SQLite.targets": "84caaac85b7444c9c2d2ebc7e86aaa719759c83c00b105abad59ab202c7f6616",
    "sqlite/3.54.1/buildTransitive/net8.0/SQLite.targets": "6fd80ebbc21cecfea7ec5bd89efba03759718511460929dc2ce8df85db551695",
    "sqlite/3.54.1/buildTransitive/net9.0/SQLite.targets": "9c4fd2ab19c6daa7767c5d2f58c0c6eeec33f883ed068c29c94bdc3a2969c226"
}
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
    return project("sqlite").replace("<TargetFramework>", """<OutputType>Exe</OutputType>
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
    assert len(rows)==13 and set(RAW)==set(EXPECTED) and len(REVIEWED)==9
    doc=ET.fromstring(local_config(Path("verified-feed")))
    assert doc.find("./auditSources/add").get("value")==FEED
    assert doc.find("./packageSources/add").get("key")=="verified-local"
    assert doc.find("./config/add").get("value")=="require"
    p=ET.fromstring(build_project())
    assert p.findtext("./PropertyGroup/RunAnalyzers")=="false"
    assert p.find("./Target/ItemGroup/Analyzer").get("Remove")=="@(Analyzer)"
    return {"status":"PASS_SOURCE_SELF_TEST_ONLY","selected":13,"reviewed_documents":9,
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
    rows=lock_inventory(observed,"sqlite")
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

def native_hash(feed):
    with zipfile.ZipFile(feed/"sqlite.3.54.1.nupkg") as z:
        import hashlib
        return hashlib.sha256(z.read("runtimes/win-x64/native/e_sqlite3.dll")).hexdigest()

def execute(root,stage,dotnet,result,mode):
    if mode not in {"full-pace","load-1","load-10","load-60"}:
        raise RuntimeError("Invalid exact lane")
    deadline=time.monotonic()+PROFILE_SECONDS
    feed=verify_feed(stage)
    result["verified_feed_packages"]=13
    env=clean_env(root)
    env["LAP_P013_REMAINING_RUNTIME"]="SEPARATELY_APPROVED_REMAINING"
    cfg=root/"NuGet.Config"
    cfg.write_text(local_config(feed),encoding="utf-8")
    (root/"global.json").write_text(json.dumps({"sdk":{"version":SDK,"rollForward":"disable"}}),encoding="utf-8")
    csproj=root/"Probe.csproj"
    csproj.write_text(build_project(),encoding="utf-8")
    shutil.copyfile(HARNESS,root/"Program.cs")
    shutil.copyfile(FIXTURE,root/"fixture.json")
    shutil.copyfile(LOCK,root/"packages.lock.json")
    result["sdk"]=run(root,env,dotnet,["--version"],deadline,result,"sdk_version",30).strip()
    if result["sdk"]!=SDK:
        raise RuntimeError("Reviewed SDK changed")
    restore=["restore",csproj,"--configfile",cfg,"--packages",root/"packages",
             "--locked-mode","--no-http-cache","--disable-parallel","--disable-build-servers",
             "--verbosity","normal","-p:ImportProjectExtensionProps=false",
             "-p:ImportProjectExtensionTargets=false"]+FLAGS
    output=run(root,env,dotnet,restore,deadline,result,"locked_restore",180)
    # Explicit online audit source; warnings/errors including NU1900/NU1905 are fatal.
    audit_urls=re.findall(r"(?im)^\s*OK\s+(https://api\.nuget\.org/[^\s]+vulnerab[^\s]+)",output)
    if not audit_urls:
        raise RuntimeError("No positive official advisory retrieval evidence in restore log")
    result["audit_ok_urls"]=sorted(set(audit_urls))
    result["locked_restore_complete"]=True
    validate_assets(root,result,feed)
    result["prebuild_checks_complete"]=True
    run(root,env,dotnet,["build",csproj,"--no-restore","--disable-build-servers","-c","Release",
                          "--verbosity","normal","-m:1"]+FLAGS,deadline,result,"build",120)
    result["build_complete"]=True
    out=root/"bin"/"Release"/"net10.0"/"win-x64"
    binary=out/"Probe.dll"
    native=out/"e_sqlite3.dll"
    if not binary.is_file() or not native.is_file() or digest(native)!=native_hash(feed) or digest(native)!="922ab7ff7e47ef2694ca5f62adbefcc44c637bf5d082488c286816ed5d06363f":
        raise RuntimeError("Missing or mismatched x64 native output")
    result["native_output_sha256"]=digest(native)
    data=root/"data"
    data.mkdir()
    try:
        run(root,env,dotnet,["exec",binary,data,root/"fixture.json",mode],deadline,result,"runtime",1500 if mode=="full-pace" else 2400)
    finally:
        entries=[x for x in result["commands"] if x["name"]=="runtime"]
        if entries:
            for line in reversed(entries[-1].get("output","").splitlines()):
                if line.startswith("{"):
                    try: result["runtime"]=json.loads(line)
                    except json.JSONDecodeError: pass
                    break
    runtime=result.get("runtime",{})
    actual=runtime.get("actual",[])
    if (runtime.get("status")!="REMAINING_SLICE_REVIEW_REQUIRED" or runtime.get("mode")!=mode or
        runtime.get("native_version")!="3.54.1" or runtime.get("loaded_native_sha256")!=result["native_output_sha256"] or
        set(runtime.get("held",[]))!={"S09-real-transport","S10-real-UI","P0.13-full-acceptance"}):
        raise RuntimeError("Incomplete remaining-scope receipt")
    if mode=="full-pace":
        if (len(actual)!=3 or {x["speed"] for x in actual}!={1,10,60} or len({x["digest"] for x in actual})!=1 or
            any(x["horizon"]!=1000 or x["consumed"]!=15 or x["accepted_groups"]!=13 or x["pause_step_count"]!=1 or
                x["active_wall_seconds"]<1000/x["speed"] for x in actual)):
            raise RuntimeError("Full-pacing receipt mismatch")
    else:
        speed=int(mode[5:])
        if len(actual)!=1 or actual[0]["speed"]!=speed:
            raise RuntimeError("Sustained lane receipt mismatch")
        x=actual[0]
        if (x["measured_batches"]!=1800*speed//5 or x["measured_samples"]!=1800*speed*30 or
            x["business_groups"]!=1800*speed//30 or x["retained_rows"]!=1800 or x["latest_rows"]!=150 or
            x["cursor"]!=2100*speed//30 or x["lifetime_samples"]!=2100*speed*30 or
            x["expired_samples"]!=x["lifetime_samples"]-1800 or x["busy_locked_exceptions"]!=0 or
            x["checkpoint_calls"]!=35 or len(x["checkpoint_samples"])!=35 or
            x["digest"]!=x["restored_digest"] or x["continued_digest"]!=x["restored_continued_digest"]):
            raise RuntimeError("Sustained retention/recovery receipt mismatch")
    result["status"]="REVIEW_REQUIRED"
