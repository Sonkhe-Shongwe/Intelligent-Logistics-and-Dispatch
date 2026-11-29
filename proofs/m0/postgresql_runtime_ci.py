"""P0.06 runtime CI: exact reviewed native bundle and provider, isolated SCRAM cluster."""
import ctypes
from contextlib import ExitStack
import hashlib
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

sys.dont_write_bytecode=True
import postgresql_native_static_ci as native
import postgresql_runtime_ci_build as build
import postgresql_version_probe_ci as version_probe
import postgresql_owned_workspace as workspace
import database_restore_probe as helper

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
STATIC=ROOT/"docs/engineering/m0/P0_B_POSTGRESQL_NATIVE_STATIC_RECEIPT.json"
BRANCH="refs/heads/qa/p0-06-pg-runtime-handles-20261129"
TEMP_RECEIPT=ROOT/"docs/engineering/m0/P0_B_POSTGRESQL_TEMP_ACCESS_RECEIPT.json"
VERSION=ROOT/"docs/engineering/m0/P0_B_POSTGRESQL_VERSION_DIAGNOSIS_RECEIPT.json"
EXTRA=ROOT/"docs/engineering/m0/P0_B_POSTGRESQL_RUNTIME_EXTRA_NOTICES.json"

def check(ok,message):
    if not ok:
        raise RuntimeError(message)

def compact(result):
    rows=[]
    for cmd in result.get("commands",[]):
        output=cmd.get("output","")
        row={k:cmd[k] for k in ("name","exit_code","elapsed_seconds","tree_stop_exit","log_truncated") if k in cmd}
        row["output_sha256"]=hashlib.sha256(output.encode()).hexdigest()
        row["nuget_codes"]=sorted(set(re.findall(r"\bNU\d{4}\b",output)))
        # Never print server logs, connection strings, raw SQL or passwords.
        if cmd.get("name") in {"locked_restore","build"} and cmd.get("exit_code")!=0:
            row["diagnostics"]=[l.strip()[:350] for l in output.splitlines()
                if re.search(r"\b(?:error|warning)\s+(?:CS|NU|MSB|NETSDK)\d+",l,re.I)][:20]
        rows.append(row)
    return rows

def extra_notice_gate(archive,reviewed,result):
    evidence=json.loads(EXTRA.read_bytes())
    known=evidence["reviewed_inventory"]
    check(len(known)==7 and len(evidence["documents"])==6,"Reviewed notice inventory shape changed")
    check(all(known.get(n["path"])==n["sha256"] for n in reviewed["notices"] if n["review_scope"]=="engine_or_unknown"),"Original legal notice binding changed")
    for doc in evidence["documents"]:
        check(hashlib.sha256(doc["text"].encode("utf-8")).hexdigest()==doc["sha256"] and known.get(doc["path"])==doc["sha256"],"Reviewed notice text binding changed")
    found={}
    unknown=[]
    with zipfile.ZipFile(archive) as z:
        items,_=native.inventory(z)
        for i in items:
            if i.is_dir() or not i.filename.startswith("pgsql/"):
                continue
            rel=i.filename[len("pgsql/"):]
            if native.optional_component(rel):
                continue
            leaf=rel.rsplit("/",1)[-1].casefold()
            # Include publisher's prefixed rights filenames as well as plain names.
            if native.notice_document(rel) or re.search(r"(?:^|[-_. ])(?:licen[cs]es?|copyright|notices?|copying)(?:[-_. ]|$)",leaf):
                if leaf.endswith((".dll",".exe",".py",".js",".css",".png",".svg",".json",".map",".pyc")):
                    continue
                check(i.file_size<=native.NOTICE_CAP,"Additional rights document exceeds review bound")
                data=z.read(i)
                h=hashlib.sha256(data).hexdigest()
                found[i.filename]=h
                if known.get(i.filename)!=h:
                    unknown.append({"path":i.filename,"sha256":h,"bytes":i.file_size})
        result["additional_notice_inventory"]=found
        result["new_notice_paths"]=unknown
        if unknown:
            check(sum(x["bytes"] for x in unknown)<=native.NOTICE_CAP,"Additional notice aggregate exceeds bound")
            for x in unknown:
                print("LAP_PG_NEW_NOTICE "+json.dumps({**x,"text":z.read(x["path"]).decode("utf-8-sig",errors="replace")},ensure_ascii=True),flush=True)
            raise RuntimeError("New native rights documents require reconciliation before execution")
        check(found==known,"Previously reviewed native notice inventory changed")
        result["reviewed_notice_inventory_verified"]=True

def native_inputs(root,result,deadline):
    prior=json.loads(STATIC.read_bytes())
    native.native_review(root,result,deadline)
    for key in ("publisher_sha256","archive","entries","expanded_bytes","engine_prefix","signatures","native_architectures","notices","vc_runtime_presence"):
        check(result[key]==prior[key],"Native rehydration differs: "+key)
    extra_notice_gate(root/"native.zip",prior,result)
    extracted=root/"x"/"pgsql"
    # Retain only needed native command executables and libraries. No GUI or optional tool execution.
    for f in (extracted/"bin").glob("*.exe"):
        if f.name not in native.REQUIRED:
            f.unlink()
    for f in (extracted/"bin").glob("wx*.dll"):
        f.unlink()
    with zipfile.ZipFile(root/"native.zip") as z:
        for i in z.infolist():
            if not i.filename.startswith("pgsql/share/") or i.is_dir():
                continue
            check(time.monotonic()<deadline,"Share extraction deadline")
            target=(root/"x").joinpath(*native.safe_name(i.filename))
            target.parent.mkdir(parents=True,exist_ok=True)
            with z.open(i) as src,target.open("xb") as dst:
                shutil.copyfileobj(src,dst,1024*1024)
            check(target.stat().st_size==i.file_size,"Share extraction size mismatch")
    result["runtime_native_inputs_verified"]=True
    return extracted/"bin"

def stage(result,name,evidence):
    print("LAP_PG_STAGE "+json.dumps({"run_id":result["run_id"],"activation_sha":result["activation_sha"],
        "stage":name,"evidence":evidence},ensure_ascii=True,separators=(",",":")),flush=True)

def native_command(bin,exe,args,env,result,deadline,label,stdin=None,seconds=40):
    check(time.monotonic()<deadline,"Runtime deadline")
    start=time.monotonic()
    rec={"name":label};result["native_commands"].append(rec)
    stage(result,label+"_begin",{"started":True})
    # Regular files do not wait for descendant pipe EOF. Never emit raw native output.
    io=bin.parents[2]/"command-io"
    io.mkdir(exist_ok=True)
    workspace.require_private(io)
    out=io/(label+".out")
    err=io/(label+".err")
    inp=io/(label+".in") if stdin is not None else None
    check(inp is None or exe=="psql.exe","SQL input restricted to psql")
    rec["stdin_mode"]="private_file" if inp is not None else "devnull"
    location="prepare_input"
    cap=1024*1024
    timed_out=False
    try:
        with ExitStack() as stack:
            if inp is not None:
                with inp.open("xb") as f:
                    f.write(stdin.encode("utf-8"))
                workspace.require_private(inp)
                fin=stack.enter_context(inp.open("rb"))
            else:
                fin=subprocess.DEVNULL
            location="open_output"
            fout=stack.enter_context(out.open("xb"))
            ferr=stack.enter_context(err.open("xb"))
            workspace.require_private(out);workspace.require_private(err)
            location="launch"
            p=subprocess.Popen([str(bin/exe),*[str(a) for a in args]],env=env,cwd=bin,
                stdin=fin,stdout=fout,stderr=ferr,close_fds=True)
            location="wait"
            limit=min(start+seconds,deadline)
            try:
                while p.poll() is None:
                    if time.monotonic()>=limit or out.stat().st_size+err.stat().st_size>cap:
                        timed_out=True
                        break
                    time.sleep(0.1)
            finally:
                if p.poll() is None:
                    p.kill()
                    try:p.wait(timeout=5)
                    except subprocess.TimeoutExpired:raise RuntimeError("Owned direct command termination unverified") from None
            rec["exit_code"]=p.returncode
        location="read_diagnostics"
        rec["elapsed_seconds"]=round(time.monotonic()-start,3)
        rec["timeout"]=timed_out
        rec["stdout_bytes"]=out.stat().st_size
        rec["stderr_bytes"]=err.stat().st_size
        if rec["stdout_bytes"]+rec["stderr_bytes"]<=cap:
            with out.open("rb") as f: stdout=f.read(cap+1)
            with err.open("rb") as f: stderr=f.read(cap+1)
            check(len(stdout)+len(stderr)<=cap,"Native diagnostic cap")
            rec["output_sha256"]=hashlib.sha256(stdout+stderr).hexdigest()
            combined=(stdout+stderr).decode("utf-8",errors="replace").lower()
            rec["diagnostic_classes"]=[x for x in ("administrator","permission denied","access is denied","could not find","not found","could not open","invalid locale","bootstrap","fatal","password","directory","server closed","no such file","could not create","ready to accept connections","address already in use") if x in combined]
        else:
            stdout=b""
            rec["output_cap_exceeded"]=True
        if p.returncode!=0:rec["ntstatus"]=hex(p.returncode & 0xffffffff)
        stage(result,label+"_end",rec)
        check(not timed_out and not rec.get("output_cap_exceeded") and p.returncode==0,label+" failed or timed out; raw output withheld")
        return stdout.decode("utf-8",errors="replace").strip()
    except OSError as e:
        stage(result,label+"_os_error",{"location":location,"type":type(e).__name__,"errno":e.errno,"winerror":getattr(e,"winerror",None)})
        raise
    finally:
        if inp is not None:
            try:
                inp.unlink(missing_ok=True)
            except PermissionError as e:
                # Retain in the already verified private root until owned shutdown; never log SQL.
                stage(result,label+"_input_delete_deferred",{"errno":e.errno,"winerror":getattr(e,"winerror",None)})

def owned_pid(bin,cluster):
    # A pid file alone is not ownership. Require exact executable path and data-dir argument.
    pidfile=cluster/"postmaster.pid"
    if not pidfile.is_file():return None
    lines=pidfile.read_text(encoding="utf-8",errors="strict").splitlines()
    check(len(lines)>=2 and Path(lines[1]).resolve()==cluster.resolve(),"Owned pid file identity mismatch")
    pid=int(lines[0]);check(pid>0,"Invalid owned pid")
    ps=shutil.which("pwsh.exe");check(bool(ps),"PowerShell unavailable")
    env=dict(os.environ);env.update(LAP_OWNED_PID=str(pid),LAP_OWNED_EXE=str(bin/"postgres.exe"))
    cmd=r'''
$ErrorActionPreference='Stop'
$p=Get-Process -Id ([int]$env:LAP_OWNED_PID) -ErrorAction SilentlyContinue
if($null -eq $p){@{alive=$false;path_matches=$false}|ConvertTo-Json -Compress}
else {@{alive=$true;path_matches=([IO.Path]::GetFullPath($p.Path) -ieq [IO.Path]::GetFullPath($env:LAP_OWNED_EXE))}|ConvertTo-Json -Compress}
'''
    proc=subprocess.run([ps,"-NoLogo","-NoProfile","-NonInteractive","-Command",cmd],env=env,capture_output=True,text=True,timeout=10)
    check(proc.returncode==0,"Owned pid identity inspection failed")
    info=json.loads(proc.stdout)
    check(not info["alive"] or info["path_matches"],"Refuse to stop unrelated process")
    return pid if info["alive"] else None

def server_log_summary(log):
    if not log.is_file():return {"present":False}
    size=log.stat().st_size
    with log.open("rb") as f:
        f.seek(max(0,size-65536));data=f.read(65536)
    low=data.decode("utf-8",errors="replace").lower()
    return {"present":True,"bytes":size,"tail_sha256":hashlib.sha256(data).hexdigest(),
        "classes":[x for x in ("ready to accept connections","fatal","permission denied","could not","address already in use","database system is shut down","database system is starting up","invalid","error") if x in low]}

def runtime(root,bin,dotnet,env,binary,run_dir,result,deadline,execution,verified_env):
    cluster=root/"cluster"
    log=root/"server.log"
    secret=secrets.token_hex(24)
    test_secret=secrets.token_hex(24)
    pwfile=root/"bootstrap-password"
    with socket.socket() as s:
        s.bind(("127.0.0.1",0));port=s.getsockname()[1]
    # Native commands use only owned loopback instance, generated credentials and explicit paths.
    base=dict(verified_env)
    check(len(base)==len({k.casefold() for k in base}),"Duplicate native environment keys")
    base.update(PGHOST="127.0.0.1",PGPORT=str(port),PGUSER="lap_bootstrap",PGPASSWORD=secret,PGSSLMODE="disable",
                PGCONNECT_TIMEOUT="5",PGPASSFILE=str(root/"no-pgpass"),PGOPTIONS="-c statement_timeout=5000 -c lock_timeout=5000 -c timezone=UTC")
    result["native_commands"]=[]
    result["server_stop_verified"]=False
    attempted=False
    workspace.require_private(root)
    with pwfile.open("x",encoding="ascii") as f:
        f.write(secret+"\n")
    workspace.require_private(pwfile)
    try:
        native_command(bin,"initdb.exe",["-D",cluster,"-U","lap_bootstrap","--auth=scram-sha-256","--pwfile",pwfile,"--locale=C","--encoding=UTF8"],base,result,deadline,"initdb",seconds=60)
        pwfile.unlink()
        attempted=True
        result["retain_owned_root"]=True
        native_command(bin,"pg_ctl.exe",["-D",cluster,"-l",log,"-o",f"-h 127.0.0.1 -p {port} -c shared_buffers=32MB -c max_connections=24 -c fsync=on -c synchronous_commit=on -c ssl=off","-w","-t","30","start"],base,result,deadline,"server_start")
        result["runtime_step"]="server_identity"
        query="SELECT current_user, current_database(), host(inet_server_addr()), inet_server_port(), current_setting('server_version_num'), current_setting('data_directory'), current_setting('fsync'), current_setting('synchronous_commit'), current_setting('password_encryption'), current_setting('listen_addresses');"
        identity=native_command(bin,"psql.exe",["-X","-w","-A","-t","-v","ON_ERROR_STOP=1","-d","postgres"],base,result,deadline,"server_identity",query).split("|")
        check(len(identity)==10 and identity[:5]==["lap_bootstrap","postgres","127.0.0.1",str(port),"180007"] and
              Path(identity[5]).resolve()==cluster.resolve() and identity[6:]==["on","on","scram-sha-256","127.0.0.1"],"Wrong owned server identity or durability")
        result["runtime_step"]="server_process_identity"
        pid=owned_pid(bin,cluster)
        check(pid is not None,"Owned server process missing")
        ps=shutil.which("pwsh.exe")
        check(bool(ps),"PowerShell missing for owned process verification")
        cmd=f'$p=Get-Process -Id {pid}; @{{hash=(Get-FileHash -LiteralPath $p.Path -Algorithm SHA256).Hash.ToLowerInvariant(); working_set=$p.WorkingSet64}} | ConvertTo-Json -Compress'
        proc=subprocess.run([ps,"-NoLogo","-NoProfile","-NonInteractive","-Command",cmd],capture_output=True,text=True,timeout=20)
        check(proc.returncode==0,"Owned process image identity unavailable")
        process=json.loads(proc.stdout)
        check(process["hash"]==native.sha(bin/"postgres.exe"),"Loaded PostgreSQL server image hash differs")
        result["owned_server"]={"version_num":180007,"loopback":True,"scram":True,"durability":True,"data_directory_verified":True,
            "loaded_server_sha256":process["hash"],"server_working_set_bytes":process["working_set"]}
        stage(result,"owned_server_verified",result["owned_server"])
        result["runtime_step"]="fixture_databases"
        names=["db01","db02","db03","db03_direct","db04","db05","db05_race","db06","db07","db08","db08_copy","db09_restart"]
        names += [f"db09_{kind}_{i}" for i in range(5) for kind in ("stock","reserve","id")]
        sql=f"CREATE ROLE lap_test LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION PASSWORD '{test_secret}';\n"
        sql+="".join(f"CREATE DATABASE {n} OWNER lap_test;\n" for n in names)
        native_command(bin,"psql.exe",["-X","-w","-q","-v","ON_ERROR_STOP=1","-d","postgres"],base,result,deadline,"fixture_databases",sql,60)
        env.update(PGHOST="127.0.0.1",PGPORT=str(port),LAP_PG_PORT=str(port),PGUSER="lap_test",PGPASSWORD=test_secret,
                   PGSSLMODE="disable",PGCONNECT_TIMEOUT="5",PGPASSFILE=str(root/"no-pgpass"),PGOPTIONS=base["PGOPTIONS"])
        result["runtime_step"]="managed_fixture"
        data=run_dir/"data";data.mkdir()
        try:
            helper.run(run_dir,env,dotnet,["exec",binary,data,run_dir/"fixture.json",bin],deadline,execution,"runtime",240)
        finally:
            for entry in execution["commands"]:
                if entry["name"]=="runtime":
                    for line in reversed(entry.get("output","").splitlines()):
                        if line.startswith("{"):
                            try:
                                execution["runtime"]=json.loads(line.replace(secret,"<redacted>").replace(test_secret,"<redacted>"))
                            except json.JSONDecodeError:
                                pass
                            break
        rt=execution.get("runtime",{})
        stage(result,"runtime_cases",{"status":rt.get("status"),"cases":[{"id":x.get("id"),"status":x.get("status")} for x in rt.get("cases",[])]})
        check(rt.get("status")=="PASS" and {x["id"] for x in rt.get("cases",[]) if x["status"]=="PASS"}=={f"DB{i:02}" for i in range(1,10)},"Incomplete P0.06 runtime evidence")
        result["cluster_disk_bytes"]=sum(f.stat().st_size for f in cluster.rglob("*") if f.is_file())
        result["native_total_disk_bytes"]=sum(f.stat().st_size for f in root.rglob("*") if f.is_file())
        check(result["native_total_disk_bytes"]<=3*1024**3,"Native storage bound exceeded")
    finally:
        if pwfile.exists():
            pwfile.unlink()
        env.pop("PGPASSWORD",None)
        result["server_log_summary"]=server_log_summary(log)
        stage(result,"server_log_summary",result["server_log_summary"])
        if attempted:
            if owned_pid(bin,cluster) is not None:
                native_command(bin,"pg_ctl.exe",["-D",cluster,"-m","fast","-w","-t","30","stop"],base,result,time.monotonic()+40,"server_stop",seconds=40)
            result["server_stop_verified"]=not (cluster/"postmaster.pid").exists()
            # No pid file following failed startup is not proof no child is pending.
            if not any(x["name"]=="server_start" and x.get("exit_code")==0 and not x.get("timeout") for x in result["native_commands"]):
                result["server_stop_verified"]=False
            if result["server_stop_verified"]:
                result["retain_owned_root"]=False
        else:
            result["server_stop_verified"]=True
        stage(result,"server_stop_verified",{"verified":result["server_stop_verified"]})
        check(result["server_stop_verified"],"Owned server stop not verified; disposable root retained")

def main():
    start=time.monotonic()
    result={"scope":"P0.06 actual PostgreSQL runtime proof","status":"FAIL","started_utc":helper.utc(),
        "run_id":os.environ.get("GITHUB_RUN_ID"),"run_attempt":os.environ.get("GITHUB_RUN_ATTEMPT"),
        "activation_sha":os.environ.get("GITHUB_SHA"),"runner_environment":os.environ.get("RUNNER_ENVIRONMENT"),
        "runner_os":os.environ.get("RUNNER_OS"),"runner_arch":os.environ.get("RUNNER_ARCH"),"image_version":os.environ.get("ImageVersion"),
        "source_sha256":helper.digest(Path(__file__)),"harness_sha256":helper.digest(build.HARNESS),
        "fixture_sha256":helper.digest(build.FIXTURE),"lock_sha256":helper.digest(build.LOCK),"static_receipt_sha256":helper.digest(STATIC),"extra_notice_receipt_sha256":helper.digest(EXTRA),
        "version_receipt_sha256":helper.digest(VERSION),"temp_access_receipt_sha256":helper.digest(TEMP_RECEIPT),
        "artifact_upload":False,"persistent_cache":False,"stage":"precondition","cleanup":False}
    ns={};ac={"packages":[],"commands":[],"downloaded_bytes":0,"peak_observed_temporary_bytes":0,"peak_observed_archive_bytes":0}
    ex={"commands":[],"peak_observed_temporary_bytes":0,"peak_observed_archive_bytes":0,"locked_restore_complete":False,"prebuild_checks_complete":False,"build_complete":False}
    root=None
    try:
        check(sys.platform=="win32" and os.environ.get("GITHUB_ACTIONS")=="true" and result["runner_environment"]=="github-hosted" and result["runner_os"]=="Windows"
              and result["runner_arch"]=="X64" and result["run_attempt"]=="1" and os.environ.get("GITHUB_EVENT_NAME")=="push"
              and os.environ.get("GITHUB_REPOSITORY")=="Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch"
              and os.environ.get("GITHUB_REF")==BRANCH and os.environ.get("LAP_PUBLIC_PILOT")=="true","Hosted public pilot scope mismatch")
        result["administrator"]=bool(ctypes.windll.shell32.IsUserAnAdmin())
        result["self_tests"]=[native.self_test(),build.self_test()]
        temp=Path(os.environ["RUNNER_TEMP"])
        check(temp.is_dir(),"Runner temp missing")
        dotnet=shutil.which("dotnet.exe");check(bool(dotnet),"Exact SDK unavailable")
        result["stage"]="owned_workspace_gate"
        with workspace.owned_root(result) as owned:
            root=owned
            stage(result,"workspace_verified",{"workspace_gate":result["workspace_gate"],"acl_changes":0})
            nr=root/"native";nr.mkdir()
            result["stage"]="native_rehydration"
            bin=native_inputs(nr,ns,start+300)
            stage(result,"native_inputs_verified",{"archive":ns["archive"],"signatures":len(ns["signatures"]),"notices":len(ns["additional_notice_inventory"])})
            result["stage"]="native_version_precondition"
            previous=json.loads(VERSION.read_bytes())
            result["contracts"]=version_probe.contracts()
            check(all(x["loaded"] and x["system32_host"] for x in result["contracts"]),"System API-set precondition failed")
            verified_env=version_probe.env_for(nr,bin)
            result["version_launches"]=[version_probe.version(bin,n,verified_env,start+360) for n in ("initdb.exe","postgres.exe")]
            check(all(x["exit_code"]==0 and x["version_matches"] and x["sha256"]==y["sha256"] for x,y in zip(result["version_launches"],previous["version_launches"])),"Version-only precondition failed")
            stage(result,"version_verified",{"contracts":len(result["contracts"]),"launches":result["version_launches"]})
            st=root/"verified";st.mkdir();rd=root/"run";rd.mkdir()
            result["stage"]="locked_dependency_build"
            build.prepare(st,dotnet,ac,start+480)
            retained=helper.observed_sizes(st)
            helper.MAX_DISK-=retained[0];helper.MAX_ARCHIVES-=retained[1]
            env,binary=build.build(rd,st,dotnet,ex,start+600)
            stage(result,"locked_build_verified",{"packages":len(ac["packages"]),"commands":compact(ex),"build_complete":ex["build_complete"]})
            result["stage"]="owned_cluster_runtime"
            runtime(nr,bin,dotnet,env,binary,rd,result,start+780,ex,verified_env)
            result["stage"]="cleanup"
        result["cleanup"]=not root.exists()
        check(result["cleanup"],"Owned cleanup incomplete")
        result["status"]="REVIEW_REQUIRED"
    except Exception as e:
        result["error_type"]=type(e).__name__
        if isinstance(e,OSError):
            result["os_error"]={"errno":e.errno,"winerror":getattr(e,"winerror",None)}
        # Only authored RuntimeErrors are public; never exception text from native tools.
        result["error"]=str(e) if isinstance(e,RuntimeError) else "Unexpected failure; inspect stage/command codes"
        if root is not None:
            result["cleanup"]=not root.exists()
        elif "workspace_gate" in result:
            result["cleanup"]=all(x.get("cleanup",True) for x in result["workspace_gate"])
    result["native"]={k:v for k,v in ns.items() if k not in {"signatures","notices","optional_executable_paths","native_architectures"}}
    result["native"]["signature_count"]=len(ns.get("signatures",[]))
    result["native"]["notice_count"]=len(ns.get("notices",[]))
    result["acquisition"]={k:v for k,v in ac.items() if k!="commands"};result["acquisition"]["commands"]=compact(ac)
    result["execution"]={k:v for k,v in ex.items() if k!="commands"};result["execution"]["commands"]=compact(ex)
    result["elapsed_seconds"]=round(time.monotonic()-start,3);result["finished_utc"]=helper.utc()
    print("LAP_PG_RUNTIME_RECEIPT "+json.dumps(result,ensure_ascii=True,separators=(",",":")),flush=True)
    return 0 if result["status"]=="REVIEW_REQUIRED" else 1

if __name__=="__main__":
    sys.exit(main())
