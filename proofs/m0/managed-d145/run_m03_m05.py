import os,sys,subprocess,pathlib,json,hashlib,tempfile,time,shutil,ctypes,statistics
import independent_validator as verifier
OP="LAP-P012-M03-M05-D145-20261130"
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
def host_memory():
    class Memory(ctypes.Structure):
        _fields_=[("length",ctypes.c_ulong),("load",ctypes.c_ulong)]+[(n,ctypes.c_ulonglong) for n in ("total_phys","avail_phys","total_page","avail_page","total_virtual","avail_virtual","avail_extended")]
    m=Memory();m.length=ctypes.sizeof(m)
    need(ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))!=0,"HOST_MEMORY")
    return {"logical_cpus":os.cpu_count(),"physical_total_bytes":m.total_phys,"physical_available_bytes":m.avail_phys,"load_percent":m.load}
def digest(p):
    return hashlib.sha256(json.dumps(p,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def lifecycle(dotnet,dll,root,env,validated):
    # Direct owned .NET child, known single-process sleep probe. No unrelated process touched.
    rows=[]
    for reason,incumbent in (("CANCELLED",False),("CANCELLED",True),("TIMEOUT",False),("TIMEOUT",True)):
        t=time.monotonic();ready=False
        with tempfile.TemporaryFile(dir=root) as output:
            child=subprocess.Popen([str(dotnet),str(dll),"termination-probe"],cwd=root,env=env,stdout=output,stderr=subprocess.STDOUT)
            try:
                while time.monotonic()-t<3:
                    output.seek(0);ready=b"OWNED_WORKER_READY" in output.read(4096)
                    if ready:break
                    need(child.poll() is None,"PROBE_EARLY_EXIT")
                    time.sleep(.02)
                need(ready and child.poll() is None,"PROBE_NOT_READY")
                # Cancellation is a controller-requested stop; timeout expires an actual monotonic deadline.
                if reason=="TIMEOUT":
                    deadline=time.monotonic()+.25
                    while time.monotonic()<deadline:
                        need(child.poll() is None,"PROBE_EARLY_EXIT")
                        time.sleep(.01)
                child.kill();child.wait(timeout=3)
            finally:
                if child.poll() is None:
                    child.kill();child.wait(timeout=3)
            need(child.poll() is not None and time.monotonic()-t<15,"OWNED_WORKER_CLEANUP")
        rows.append({"event":reason,"validated_incumbent":incumbent,"disposition":"RETAIN_VALIDATED_INCUMBENT" if incumbent else "NO_USABLE_INCUMBENT","incumbent_sha256":validated if incumbent else None,"worker_ready":ready,"worker_exit":child.returncode,"worker_exited":True,"elapsed_seconds":round(time.monotonic()-t,6)})
    return rows

def main(root):
    need(sys.platform=="win32" and os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted" and os.environ.get("RUNNER_OS")=="Windows" and os.environ.get("RUNNER_ARCH")=="X64" and os.environ.get("GITHUB_REPOSITORY")=="Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch" and os.environ.get("GITHUB_EVENT_NAME")=="push" and R["run_attempt"]=="1" and os.environ.get("GITHUB_REF")=="refs/heads/qa/p0-12-managed-m03-m05-d145-20261130" and os.environ.get("LAP_PUBLIC_PILOT")=="true" and os.environ.get("LAP_D145_APPROVAL")==OP,"APPROVAL_RUNNER")
    source=pathlib.Path(__file__).resolve().parent
    R["phase"]="copy_immutable_inputs"
    names=["Program.cs","Baseline.cs","Baseline.csproj","T1.json","S25.json","fixture-manifest.json","independent_validator.py"]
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
    cmd(dotnet,["restore","Baseline.csproj","--configfile",str(root/"NuGet.Config"),"--no-http-cache","--disable-parallel","--disable-build-servers",*props],root,env,"restore",60)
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
    items=json.loads(cmd(dotnet,["msbuild","Baseline.csproj","-nologo","-getItem:Compile","-p:Configuration=Release",*props],root,env,"compile_items",30))["Items"]["Compile"]
    expected={"Program.cs","Baseline.cs"}
    need(len(items)==2 and {i["Identity"] for i in items}==expected and all(pathlib.Path(i["FullPath"]).resolve()==(root/i["Identity"]).resolve() for i in items),"COMPILE_INPUTS")
    R["compile_inputs"]=sorted(expected)
    R["phase"]="build"
    cmd(dotnet,["build","Baseline.csproj","--no-restore","--disable-build-servers","-c","Release",*props],root,env,"build",90)
    dll=root/"bin"/"Release"/"net10.0"/"Baseline.dll"
    need(dll.is_file(),"WORKER_DLL");R["worker_sha256"]=sha(dll)
    R["phase"]="worker"
    R["host_before"]=host_memory()
    workload=time.monotonic()
    out=cmd(dotnet,[str(dll)],root,env,"worker",15)
    prefix="LAP_D145_M03_WORKER "
    lines=[l[len(prefix):] for l in out.splitlines() if l.startswith(prefix)]
    need(len(lines)==1,"WORKER_RECEIPT")
    w=json.loads(lines[0]);R["worker"]=w
    need(w["status"]=="M03_REVIEW_REQUIRED" and w["runtime"]=="10.0.15" and w["fixture_sha256"]==verifier.EXPECTED_S25 and len(w["pairs"])==3 and w["elapsed_ms"]<=10000,"WORKER_SCOPE")
    R["phase"]="independent_validation"
    f=verifier.load_fixture(root/"S25.json")
    checked=[]; stable={}; summaries={}
    for i,pair in enumerate(w["pairs"]):
        need(len(pair)==2 and {x["Method"] for x in pair}=={"FIFO","CHEAPEST"},"PAIR_METHODS")
        for plan in pair:
            t=time.monotonic();valid=verifier.validate(f,plan);elapsed=(time.monotonic()-t)*1000
            method=plan["Method"];need(plan["SearchMs"]<=5000 and plan["Evaluations"]<=100000 and 0<=plan["FirstFeasibleMs"]<=plan["SearchMs"],"SEARCH_BOUND")
            identity=digest({k:v for k,v in plan.items() if k not in ("FirstFeasibleMs","SearchMs")})
            if method in stable:need(stable[method]==identity,"DETERMINISTIC_PLAN")
            stable[method]=identity
            checked.append({"pair":i+1,"method":method,"validation_ms":elapsed,"plan_sha256":identity,"validation":valid,"unserved_reasons":verifier.unserved_reasons(f,plan)})
            summaries.setdefault(method,[]).append(plan["SearchMs"])
    R["baseline_validation"]=checked
    R["search_summary_ms"]={k:{"median":statistics.median(v),"min":min(v),"max":max(v)} for k,v in summaries.items()}
    R["witness_validation"]=verifier.validate(f,verifier.fixed_witness(f))
    need(R["witness_validation"]["served"]==24 and R["witness_validation"]["cases"]==60 and R["witness_validation"]["metres"]==182400,"WITNESS")
    need(len(w["negatives"])==3 and all(x["Status"]=="NO_USABLE_INCUMBENT" for x in w["negatives"]),"MANDATORY_NEGATIVES")
    R["negative_validation"]=verifier.negative_cases(f,w["pairs"][0][0])
    R["exact_negative_validation"]=verifier.exact_negative_cases(f,verifier.fixed_witness(f))
    need(len(R["negative_validation"])==24 and len(R["exact_negative_validation"])==6,"NEGATIVE_COUNTS")
    R["benchmark_end_to_end_ms"]=(time.monotonic()-workload)*1000
    need(R["benchmark_end_to_end_ms"]<=10000,"BENCHMARK_TARGET")
    R["phase"]="termination"
    R["lifecycle"]=lifecycle(dotnet,dll,root,env,stable["CHEAPEST"])
    R["host_after"]=host_memory()
    R["output_digest"]=digest({"plans":stable,"validation":checked,"negative":R["negative_validation"],"exact_negative":R["exact_negative_validation"],"lifecycle":R["lifecycle"]})
    R["phase"]="review_required";R["status"]="M03_M05_REVIEW_REQUIRED"
if __name__=="__main__":
    root=None
    try:
        root=pathlib.Path(tempfile.mkdtemp(prefix="lap-d145-m03-m05-",dir=os.environ.get("RUNNER_TEMP")))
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
        print("LAP_D145_M03_M05_RECEIPT "+json.dumps(R,separators=(",",":")),flush=True)
    sys.exit(0 if R["status"]=="M03_M05_REVIEW_REQUIRED" else 1)
