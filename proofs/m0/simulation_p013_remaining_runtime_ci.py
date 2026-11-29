"""D-123 remaining-scope source-only draft; execution deliberately blocked."""
import ctypes
import hashlib
import json
import os
import platform
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
import sqlite_runtime_stage_a as a
import simulation_p013_remaining_stage_b as b
import database_restore_probe as helper

def check(condition, message):
    if not condition:
        raise RuntimeError(message)

def scrub(value, roots):
    result=str(value)
    for root in roots:
        if root:
            for variant in (str(root),str(root).replace("\\","/")):
                result=re.sub(re.escape(variant),"<runner-path>",result,flags=re.I)
    return result[:500]

def compact_commands(result, roots):
    out=[]
    for command in result.get("commands",[]):
        output=command.get("output","")
        entry={k:command[k] for k in ("name","exit_code","elapsed_seconds","tree_stop_exit","log_truncated") if k in command}
        entry["nuget_codes"]=sorted(set(re.findall(r"\bNU\d{4}\b",output)))
        entry["output_sha256"]=hashlib.sha256(output.encode("utf-8")).hexdigest()
        if command.get("exit_code")!=0 or entry["nuget_codes"]:
            entry["diagnostics"]=[scrub(line.strip(),roots) for line in output.splitlines()
                 if re.search(r"(?i)\b(?:error|warning|exception|failed)\b",line)][:18]
        out.append(entry)
    return out

def main():
    started=time.monotonic()
    receipt={"scope":"P0.13 remaining-scope database proof candidate",
             "status":"FAIL","started_utc":helper.utc(),
             "run_id":os.environ.get("GITHUB_RUN_ID"),"run_attempt":os.environ.get("GITHUB_RUN_ATTEMPT"),
             "activation_sha":os.environ.get("GITHUB_SHA"),"runner_os":os.environ.get("RUNNER_OS"),
             "runner_arch":os.environ.get("RUNNER_ARCH"),"runner_environment":os.environ.get("RUNNER_ENVIRONMENT"),
             "image_os":os.environ.get("ImageOS"),"image_version":os.environ.get("ImageVersion"),
             "python":platform.python_version(),"sdk":helper.SDK,"source_sha256":helper.digest(Path(__file__)),
             "harness_sha256":helper.digest(b.HARNESS),"fixture_sha256":helper.digest(b.FIXTURE),
             "lock_sha256":helper.digest(a.LOCK),"artifact_upload":False,"persistent_cache":False,
             "stage":"precondition","cleanup":False}
    stage_a={"packages":[],"commands":[],"downloaded_bytes":0,
             "peak_observed_temporary_bytes":0,"peak_observed_archive_bytes":0}
    stage_b={"commands":[],"peak_observed_temporary_bytes":0,"peak_observed_archive_bytes":0,
             "locked_restore_complete":False,"prebuild_checks_complete":False,"build_complete":False}
    root=None
    roots=[Path.home(),a.HERE.parent.parent,os.environ.get("RUNNER_TEMP"),os.environ.get("GITHUB_WORKSPACE")]
    try:
        check(sys.platform=="win32" and os.environ.get("GITHUB_ACTIONS")=="true" and
              os.environ.get("RUNNER_ENVIRONMENT")=="github-hosted" and os.environ.get("RUNNER_OS")=="Windows" and
              os.environ.get("RUNNER_ARCH")=="X64" and os.environ.get("GITHUB_RUN_ATTEMPT")=="1" and
              os.environ.get("GITHUB_EVENT_NAME")=="push" and os.environ.get("GITHUB_REPOSITORY")==
              "Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch" and
              os.environ.get("GITHUB_REF")=="refs/heads/qa/p0-13-remaining-d123-20261129",
              "Expected exact first-attempt hosted Windows x64 pilot")
        check(os.environ.get("LAP_PUBLIC_PILOT")=="true" and os.environ.get("LAP_P013_APPROVAL")=="D123-SOURCE-ONLY-NOT-AUTHORITY","Approval binding required")
        raise RuntimeError("SOURCE_ONLY: separate exact lane approval required")
        mode=os.environ.get("LAP_P013_REMAINING_MODE","")
        check(mode in {"full-pace","load-1","load-10","load-60"},"Exact lane required")
        receipt["mode"]=mode
        receipt["administrator"]=bool(ctypes.windll.shell32.IsUserAnAdmin())
        receipt["privilege_scope"]="Disposable GitHub-hosted runner only; no owner-device privilege exception"
        receipt["self_tests"]=[a.self_test(),b.self_test()]
        dotnet=shutil.which("dotnet.exe")
        check(dotnet is not None,"Exact SDK executable unavailable")
        temp=Path(os.environ["RUNNER_TEMP"])
        check(shutil.disk_usage(temp).free>=2*1024**3,"Less than 2 GiB free temporary disk")
        with tempfile.TemporaryDirectory(prefix="lapioche-p013-ci-",dir=temp) as owned:
            root=Path(owned);roots.append(root)
            stage=root/"verified";stage.mkdir()
            run=root/"run";run.mkdir()
            receipt["stage"]="runtime_input_acquisition"
            a.prepare(stage,dotnet,stage_a)
            check(stage_a.get("status")=="REVIEW_REQUIRED" and len(stage_a["packages"])==13,"Incomplete exact input acquisition")
            for child in stage.iterdir():
                if child.name in {"feed","packages.lock.json"}:
                    continue
                if child.is_dir():
                    shutil.rmtree(child)
                else:
                    child.unlink()
            retained=helper.observed_sizes(stage)[0]
            check(retained<=a.MAX_ARCHIVES,"Retained feed exceeds archive cap")
            receipt["stage"]="locked_restore_build_runtime"
            # Account for the retained feed in the original total soft storage limits.
            helper.MAX_DISK-=retained
            helper.MAX_ARCHIVES-=helper.observed_sizes(stage)[1]
            b.PROFILE_SECONDS=int((1650 if mode=="full-pace" else 2550)-(time.monotonic()-started))
            check(b.PROFILE_SECONDS>=60,"Insufficient remaining bounded profile time")
            b.execute(run,stage,dotnet,stage_b,mode)
            check(stage_b.get("status")=="REVIEW_REQUIRED","Incomplete reviewed runtime proof")
            receipt["stage"]="cleanup"
        receipt["cleanup"]=not root.exists()
        check(receipt["cleanup"],"Owned temporary cleanup incomplete")
        receipt["status"]="REVIEW_REQUIRED"
    except Exception as e:
        receipt["error_type"]=type(e).__name__
        receipt["error"]=scrub(str(e),roots) if isinstance(e,RuntimeError) else "Unexpected failure; see stage and command receipts"
        if root is not None:
            receipt["cleanup"]=not root.exists()
    receipt["acquisition"]={k:v for k,v in stage_a.items() if k in
        {"status","downloaded_bytes","peak_observed_temporary_bytes","peak_observed_archive_bytes","sdk","build_document_bytes"}}
    receipt["acquisition"]["packages"]=[{k:v for k,v in p.items() if k in
        {"id","version","status","bytes","raw_archive_sha512","expected_content_sha512","verifier_content_hashes"}} for p in stage_a["packages"]]
    receipt["acquisition"]["commands"]=compact_commands(stage_a,roots)
    receipt["execution"]={k:v for k,v in stage_b.items() if k!="commands"}
    receipt["execution"]["commands"]=compact_commands(stage_b,roots)
    receipt["finished_utc"]=helper.utc()
    receipt["elapsed_seconds"]=round(time.monotonic()-started,3)
    print("LAP_P013_REMAINING_RECEIPT "+json.dumps(receipt,ensure_ascii=True,separators=(",",":")),flush=True)
    return 0 if receipt["status"]=="REVIEW_REQUIRED" else 1

if __name__ == "__main__":
    raise SystemExit("D128_METADATA_ONLY: inherited runner disabled")

if __name__=="__main__":
    sys.exit(main())
