import os,sys,subprocess,pathlib,json,hashlib,tempfile,time,shutil
OP="LAP-P012-M01-M02-D145-C2-20261130"
R={"operation_id":OP,"activation_sha":os.environ.get("GITHUB_SHA"),"run_id":os.environ.get("GITHUB_RUN_ID"),"run_attempt":os.environ.get("GITHUB_RUN_ATTEMPT"),"status":"HELD","phase":"gate","commands":[],"external_packages":0,"native_ortools":False,"persistent_cache":False,"artifact_upload":False}
START=time.monotonic()
class Hold(Exception):pass
def need(b,c):
    if not b:raise Hold(c)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def cmd(dotnet,args,cwd,env,name,limit):
    need(time.monotonic()-START<400,"CONTROLLER_BOUND")
    t=time.monotonic()
    try:
        p=subprocess.run([str(dotnet),*args],cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=limit,check=False)
    except subprocess.TimeoutExpired:
        R["commands"].append({"name":name,"timeout":True,"seconds":round(time.monotonic()-t,6)})
        raise Hold("TIMEOUT_"+name) from None
    need(len(p.stdout)<=1024*1024,"COMMAND_OUTPUT_CAP")
    out=p.stdout.decode("utf-8",errors="replace")
    R["commands"].append({"name":name,"exit":p.returncode,"seconds":round(time.monotonic()-t,6),"output_sha256":hashlib.sha256(p.stdout).hexdigest(),"tail":out[-3000:] if p.returncode else None})
    need(p.returncode==0,"COMMAND_"+name)
    return out
def main(root):
    need(sys.platform=="win32" and os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted" and os.environ.get("RUNNER_OS")=="Windows" and os.environ.get("RUNNER_ARCH")=="X64" and os.environ.get("GITHUB_REPOSITORY")=="Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch" and os.environ.get("GITHUB_EVENT_NAME")=="push" and R["run_attempt"]=="1" and os.environ.get("GITHUB_REF")=="refs/heads/qa/p0-12-managed-m01-m02-d145-c2-20261130" and os.environ.get("LAP_PUBLIC_PILOT")=="true" and os.environ.get("LAP_D145_APPROVAL")==OP,"APPROVAL_RUNNER")
    source=pathlib.Path(__file__).resolve().parent
    R["phase"]="copy_immutable_inputs"
    names=["Program.cs","Oracle.csproj","T1.json","S25.json","fixture-manifest.json"]
    R["source_sha256"]={}
    for n in names:
        src=source/n;dst=root/n
        need(src.is_file() and not src.is_symlink() and src.stat().st_size<1024*1024,"SOURCE_FILE")
        shutil.copyfile(src,dst);h=sha(src);need(sha(dst)==h,"COPY_HASH");R["source_sha256"][n]=h
    manifest=json.loads((root/"fixture-manifest.json").read_text(encoding="utf-8"))
    for n,p in manifest["fixtures"].items():
        need((root/n).stat().st_size==p["bytes"] and sha(root/n)==p["sha256"],"FROZEN_FIXTURE_HASH")
    R["phase"]="sdk"
    sdk=pathlib.Path(r"C:\Program Files\dotnet")
    dotnet=sdk/"dotnet.exe"
    pins={"dotnet.exe":"0a1b7ca731245de1f267a9c3c4d1ef8705e0821923fcdd6e0d61c31132f51240","sdk/10.0.404/MSBuild.dll":"3043cc9392f816045580bd0d80ab54576623e8316c7108510c10c6c9aaac4a88","sdk/10.0.404/Roslyn/Microsoft.CSharp.Core.targets":"a1c9c8bc54d3443e3a3a918e7384f2a8d4593534e096c5930d0cf96fb628b8f1","sdk/10.0.404/Roslyn/bincore/csc.dll":"ba32863cd72d260295d739ed26cd1019994fef9d14e171dbfb9bfd298f7db226"}
    R["toolchain_hashes"]={}
    for n,h in pins.items():
        p=sdk/n;need(p.is_file(),"TOOLCHAIN_MISSING");R["toolchain_hashes"][n]=sha(p);need(R["toolchain_hashes"][n]==h,"TOOLCHAIN_HASH")
    (root/"global.json").write_text('{"sdk":{"version":"10.0.404","rollForward":"disable","allowPrerelease":false}}',encoding="utf-8")
    (root/"NuGet.Config").write_text('<configuration><packageSources><clear /></packageSources><fallbackPackageFolders><clear /></fallbackPackageFolders><packageSourceMapping><clear /></packageSourceMapping></configuration>',encoding="utf-8")
    env=dict(os.environ)
    for k in list(env):
        if k.upper().startswith(("NUGET_","MSBUILD","DOTNET_")):env.pop(k)
    env.update(DOTNET_ROOT=str(sdk),DOTNET_CLI_HOME=str(root/"home"),DOTNET_NOLOGO="1",DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1",DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="true",DOTNET_MULTILEVEL_LOOKUP="0",NUGET_PACKAGES=str(root/"packages"),NUGET_HTTP_CACHE_PATH=str(root/"http-cache"),NUGET_PLUGINS_CACHE_PATH=str(root/"plugins-cache"),MSBUILDDISABLENODEREUSE="1")
    R["sdk"]=cmd(dotnet,["--version"],root,env,"sdk_version",15).strip()
    need(R["sdk"]=="10.0.404","SDK_VERSION")
    runtimes=cmd(dotnet,["--list-runtimes"],root,env,"runtime_inventory",15)
    need(any(l.startswith("Microsoft.NETCore.App 10.0.15 [") for l in runtimes.splitlines()),"RUNTIME_MISSING")
    R["phase"]="offline_framework_restore"
    props=["-p:ImportDirectoryBuildProps=false","-p:ImportDirectoryBuildTargets=false","-p:RestoreAdditionalProjectSources=","-p:RestoreFallbackFolders=","-p:DisableImplicitLibraryPacksFolder=true","-p:NuGetAudit=false","-p:UseSharedCompilation=false","-p:RestoreIgnoreFailedSources=false"]
    cmd(dotnet,["restore","Oracle.csproj","--configfile",str(root/"NuGet.Config"),"--no-http-cache","--disable-parallel","--disable-build-servers",*props],root,env,"restore",60)
    assets=json.loads((root/"obj"/"project.assets.json").read_text(encoding="utf-8-sig"))
    need(assets.get("libraries")=={} and all(x=={} for x in assets["targets"].values()),"EXTERNAL_PACKAGE_GRAPH")
    restore=assets["project"]["restore"]
    sources=restore.get("sources") or {}
    fallback=restore.get("fallbackFolders") or []
    frameworks=assets["project"]["frameworks"]
    R["restore_isolation"]={"source_count":len(sources),"fallback_count":len(fallback),"framework_dependency_counts":{k:len(v.get("dependencies") or {}) for k,v in frameworks.items()},"source_kinds":["local_path" if pathlib.Path(x).is_absolute() else "other" for x in sources]}
    need(not sources,"RESTORE_SOURCES_NOT_EMPTY")
    need(not fallback,"RESTORE_FALLBACK_NOT_EMPTY")
    need(all(not x.get("dependencies") for x in frameworks.values()),"RESTORE_FRAMEWORK_DEPENDENCIES")
    need(not list((root/"packages").rglob("*.nupkg")),"PACKAGE_ARCHIVE_FOUND")
    R["assets_sha256"]=sha(root/"obj"/"project.assets.json");R["external_graph_empty"]=True
    R["phase"]="compile_inputs"
    items=json.loads(cmd(dotnet,["msbuild","Oracle.csproj","-nologo","-getItem:Compile","-p:Configuration=Release",*props],root,env,"compile_items",30))["Items"]["Compile"]
    need(len(items)==1 and items[0]["Identity"]=="Program.cs" and pathlib.Path(items[0]["FullPath"]).resolve()==(root/"Program.cs").resolve(),"COMPILE_INPUTS")
    R["compile_inputs"]=["Program.cs"]
    R["phase"]="build"
    cmd(dotnet,["build","Oracle.csproj","--no-restore","--disable-build-servers","-c","Release",*props],root,env,"build",90)
    dll=root/"bin"/"Release"/"net10.0"/"Oracle.dll"
    need(dll.is_file(),"WORKER_DLL");R["worker_sha256"]=sha(dll)
    R["phase"]="worker"
    out=cmd(dotnet,[str(dll)],root,env,"worker",15)
    prefix="LAP_D145_M01_M02_WORKER "
    lines=[l[len(prefix):] for l in out.splitlines() if l.startswith(prefix)]
    need(len(lines)==1,"WORKER_RECEIPT")
    w=json.loads(lines[0]);R["worker"]=w
    need(w["status"]=="M01_M02_REVIEW_REQUIRED" and w["runtime"]=="10.0.15" and w["fixture_hashes_verified"] and w["tiny_cells"]==36 and w["small_cells"]==2028,"WORKER_SCOPE")
    R["phase"]="review_required";R["status"]="M01_M02_REVIEW_REQUIRED"
if __name__=="__main__":
    root=None
    try:
        root=pathlib.Path(tempfile.mkdtemp(prefix="lap-d145-m01-m02-",dir=os.environ.get("RUNNER_TEMP")))
        main(root)
    except Hold as e:R["error"]=str(e)
    except Exception as e:R["error"]="UNEXPECTED_"+type(e).__name__
    finally:
        try:
            if root is not None:shutil.rmtree(root)
            R["cleanup"]=root is None or not root.exists()
        except Exception:R["cleanup"]=False
        if not R["cleanup"]:R["status"]="HELD";R["error"]="CLEANUP"
        R["elapsed_seconds"]=round(time.monotonic()-START,6)
        print("LAP_D145_M01_M02_RECEIPT "+json.dumps(R,separators=(",",":")),flush=True)
    sys.exit(0 if R["status"]=="M01_M02_REVIEW_REQUIRED" else 1)
