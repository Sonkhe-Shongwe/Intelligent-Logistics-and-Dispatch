#!/usr/bin/env python3
"""LaPioche Workspace V2: finite foreground, explicitly allowed local task adapters."""
import argparse
import datetime as dt
import hashlib
import json
import os
import pathlib
import re
import shutil
import struct
import subprocess
import sys
import tempfile

ROOT_REPO = "Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch"
ORIGIN = "https://github.com/" + ROOT_REPO + ".git"
MANIFEST = "workspace/ACTIVE_TASK.json"
SELF = "scripts/workspace.py"
TASK = "D159-LOCAL-DIAGNOSTIC-01"
RECEIPT = "workspace/receipts/" + TASK + ".json"
REF = "refs/heads/receipts/workspace/" + TASK.lower()
HEX = re.compile(r"[0-9a-f]{40}\Z")
LIMIT = 262144
S2_TASK = "D158-S2-WORKSPACE-04"
S2_REF = "refs/heads/receipts/workspace/" + S2_TASK.lower()
S2_RECEIPT = "workspace/receipts/" + S2_TASK + ".json"
S2_FILES = ("index.html","pins.json","proof.css","proof.mjs","run_s2.py","tar_guard.py")
S2_PREFIX = "proofs/m0/map-s2/"
S2_ADAPTER = "scripts/workspace_s2.py"
S2_V3 = "s2-existing-browser-v3"
S2_V4 = "s2-split-browser-v4"
S2_ID = re.compile(r"D158-S2-WORKSPACE-([0-9]{2,6})\Z")
S2_LIMITS = {"execution":"foreground","provider_requests":128,"provider_bytes":33554432,"resource_bytes":4194304,"session_seconds":600,"request_seconds":20,"manual_interaction":True,"manual_start":True}
DIAGNOSTIC_V2 = "diagnostic-v2"
DIAGNOSTIC_ID = re.compile(r"D159-LOCAL-DIAGNOSTIC-([0-9]{2,6})\Z")
DIAGNOSTIC_LIMITS = {"execution":"foreground","provider_requests":0,"manual_interaction":False}

class Hold(RuntimeError):
    pass

def need(value, code):
    if not value:
        raise Hold(code)

def raw_json(value):
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=True, allow_nan=False) + "\n").encode("ascii")

def read_json(data, cap=LIMIT):
    need(len(data) <= cap, "JSON_CAP")
    def unique(pairs):
        d = {}
        for k, v in pairs:
            need(k not in d, "DUPLICATE_KEY")
            d[k] = v
        return d
    try:
        return json.loads(data, object_pairs_hook=unique, parse_constant=lambda _: (_ for _ in ()).throw(Hold("NONFINITE")))
    except (ValueError, UnicodeError):
        raise Hold("INVALID_JSON") from None

def oid(value):
    need(isinstance(value, str) and HEX.fullmatch(value), "INVALID_SHA")
    return value

def blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()

def exact_keys(obj, keys):
    need(isinstance(obj, dict) and set(obj) == set(keys), "SCHEMA_KEYS")

def safe_dir(path):
    need(not path.is_symlink() and not getattr(path, "is_junction", lambda: False)(), "LOCAL_LINK")
    path.mkdir(exist_ok=True)
    need(path.is_dir() and not path.is_symlink() and not getattr(path, "is_junction", lambda: False)(), "LOCAL_DIRECTORY")
    return path

def exclusive(path, data):
    with path.open("xb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())

class Repo:
    def __init__(self, root):
        self.root = pathlib.Path(root).resolve()
        # Inherited Git redirection can silently target a different repository.
        self.env = {k:v for k,v in os.environ.items() if not k.upper().startswith("GIT_")}
    def git(self, *args, data=None, env=None, timeout=60, allow=()):
        e = self.env.copy()
        if env:
            e.update(env)
        try:
            p = subprocess.run(["git", *args], cwd=self.root, input=data, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, env=e, timeout=timeout, check=False)
        except subprocess.TimeoutExpired:
            raise Hold("GIT_TIMEOUT_RECONCILE") from None
        except OSError:
            raise Hold("GIT_UNAVAILABLE") from None
        need(len(p.stdout) <= 4*1024*1024, "GIT_OUTPUT_CAP")
        need(p.returncode == 0 or p.returncode in allow, "GIT_" + args[0].upper().replace("-", "_") + "_FAILED")
        return p.stdout, p.returncode
    def txt(self, *args, **kw):
        return self.git(*args, **kw)[0].decode("utf-8", "strict").strip()
    def guard(self):
        need(not self.txt("rev-parse", "--show-prefix"), "RUN_FROM_REPO_ROOT")
        need(self.txt("branch", "--show-current") == "main", "EXPECTED_MAIN")
        need(self.txt("rev-parse", "--show-object-format") == "sha1", "OBJECT_FORMAT")
        need(not self.txt("status", "--porcelain=v1", "--untracked-files=all"), "DIRTY_WORKTREE_PRESERVED")
        urls = {ORIGIN, ORIGIN[:-4], "git@github.com:"+ROOT_REPO, "git@github.com:"+ROOT_REPO+".git", "ssh://git@github.com/"+ROOT_REPO, "ssh://git@github.com/"+ROOT_REPO+".git"}
        for args in (("remote","get-url","--all","origin"), ("remote","get-url","--push","--all","origin")):
            need(self.txt(*args) in urls, "UNEXPECTED_ORIGIN")
        # No automatic tags, mirror or extra branch publication.
        for key in ("remote.origin.mirror", "push.followTags"):
            val, code = self.git("config","--bool","--get",key,allow=(1,))
            need(code==1 or val.strip()==b"false", "UNSAFE_PUSH_CONFIG")
        for key in ("remote.origin.receivepack","remote.origin.uploadpack","push.pushOption"):
            _,code=self.git("config","--get-all",key,allow=(1,))
            need(code==1,"CUSTOM_GIT_TRANSPORT_REVIEW")
        # Preserve user hooks. Do not bypass them or execute an unknown hook.
        val, code = self.git("config","--get","core.hooksPath",allow=(1,))
        need(code==1, "CUSTOM_HOOKS_REVIEW")
        hook = pathlib.Path(self.txt("rev-parse","--git-path","hooks/pre-push"))
        if not hook.is_absolute():
            hook = self.root/hook
        need(not hook.exists() and not hook.is_symlink(), "PRE_PUSH_HOOK_REVIEW")
    def remote_ref(self, ref):
        out, code = self.git("ls-remote","--exit-code","--refs","origin",ref,allow=(2,))
        if code==2:
            return None
        rows=out.decode("ascii").splitlines()
        need(len(rows)==1, "REMOTE_REF_COUNT")
        parts=rows[0].split("\t")
        need(len(parts)==2 and parts[1]==ref, "REMOTE_REF_MISMATCH")
        return oid(parts[0])
    def fetch_ref(self, ref, expected):
        self.git("fetch","--no-tags","--no-recurse-submodules","origin",ref)
        need(self.txt("rev-parse","FETCH_HEAD")==expected,"REMOTE_CHANGED")
        return expected
    def file(self, sha, path):
        oid(sha)
        return self.git("show",sha+":"+path)[0]
    def tree(self, sha):
        return self.txt("rev-parse",oid(sha)+"^{tree}")
    def no_workflows(self, sha):
        need(not self.txt("ls-tree","-r","--name-only",oid(sha),"--",".github/workflows"),"WORKFLOWS_PRESENT")
    def verify_receipt_commit(self, commit, task):
        need(self.txt("show","-s","--format=%P",oid(commit))==task["source_sha"],"RECEIPT_PARENT")
        need(self.txt("diff-tree","--no-commit-id","--name-only","-r",commit)==task["receipt_path"],"RECEIPT_DIFF")
        body=self.file(commit,task["receipt_path"])
        validate_receipt(read_json(body),task)
        need(raw_json(read_json(body))==body,"RECEIPT_CANONICAL")
        return body
    def make_receipt_commit(self, task, body, journal):
        validate_receipt(read_json(body),task)
        self.no_workflows(task["source_sha"])
        need(not self.txt("ls-tree","-r","--name-only",task["source_sha"],"--",task["receipt_path"]),"RECEIPT_ALREADY_IN_SOURCE")
        # A separate temporary index only; never stage, commit or switch the owner's worktree.
        with tempfile.TemporaryDirectory(prefix="index-",dir=journal) as temp:
            env={"GIT_INDEX_FILE":str(pathlib.Path(temp)/"index")}
            self.git("read-tree",task["source_sha"],env=env)
            obj=self.txt("hash-object","-w","--stdin",data=body)
            need(obj==blob(body),"RECEIPT_BLOB")
            self.git("update-index","--add","--cacheinfo","100644,"+obj+","+task["receipt_path"],env=env)
            tree=self.txt("write-tree",env=env)
        # Explicit public machine identity; no owner username/email in the evidence commit.
        identity={"GIT_AUTHOR_NAME":"LaPioche Workspace","GIT_AUTHOR_EMAIL":"workspace@invalid",
                  "GIT_COMMITTER_NAME":"LaPioche Workspace","GIT_COMMITTER_EMAIL":"workspace@invalid"}
        commit=self.txt("commit-tree",oid(tree),"-p",task["source_sha"],"-m","Workspace reviewed-task receipt",env=identity)
        need(self.verify_receipt_commit(commit,task)==body,"RECEIPT_CONTENT")
        return commit

def diagnostic_number(task_id):
    match=DIAGNOSTIC_ID.fullmatch(task_id) if isinstance(task_id,str) else None
    need(match,"DIAGNOSTIC_ID")
    n=int(match[1])
    need(1<=n<=999999 and task_id==f"D159-LOCAL-DIAGNOSTIC-{n:02d}","DIAGNOSTIC_ID")
    return n

def receipt_ref(task_id):
    diagnostic_number(task_id)
    return "refs/heads/receipts/workspace/"+task_id.lower()

def receipt_path(task_id):
    diagnostic_number(task_id)
    return "workspace/receipts/"+task_id+".json"

def utc_time(value):
    need(isinstance(value,str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z",value),"TASK_TIME_SHAPE")
    try:return dt.datetime.strptime(value,"%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    except ValueError:raise Hold("TASK_TIME_SHAPE") from None

def validate_diagnostic_v2(task,common,now,historical):
    # Only this fixed benign diagnostic is reusable in V2.1.
    exact_keys(task,common+("issued_at","expires_at","limits","predecessor"))
    n=diagnostic_number(task["id"])
    need(n>=2 and type(task["schema"]) is int and task["schema"]==2 and task["status"]=="READY" and task["publish"] is True,"TASK_NOT_ALLOWED")
    need(task["adapter"]==DIAGNOSTIC_V2 and task["authority"]=="D-159" and task["network_scope"]=="github-only" and task["s2_suspended"] is True,"DIAGNOSTIC_V2_BOUNDARY")
    need(task["receipt_ref"]==receipt_ref(task["id"]) and task["receipt_path"]==receipt_path(task["id"]),"DIAGNOSTIC_RECEIPT_DESTINATION")
    exact_keys(task["limits"],DIAGNOSTIC_LIMITS)
    need(task["limits"]["execution"]=="foreground" and type(task["limits"]["provider_requests"]) is int and task["limits"]["provider_requests"]==0 and task["limits"]["manual_interaction"] is False,"DIAGNOSTIC_LIMITS")
    for k in ("source_sha","source_tree","runner_blob"):oid(task[k])
    issued,expires=utc_time(task["issued_at"]),utc_time(task["expires_at"])
    need(dt.timedelta(0)<expires-issued<=dt.timedelta(days=7),"TASK_LIFETIME")
    if not historical:
        now=now if now is not None else dt.datetime.now(dt.timezone.utc)
        need(issued<=now<expires,"TASK_NOT_CURRENT")
    prior=task["predecessor"]
    exact_keys(prior,("id","commit"))
    need(prior["id"]==f"D159-LOCAL-DIAGNOSTIC-{n-1:02d}","DIAGNOSTIC_PREDECESSOR")
    oid(prior["commit"])
    return task

def s2_number(task_id):
    match=S2_ID.fullmatch(task_id) if isinstance(task_id,str) else None
    need(match,"S2_TASK_ID")
    n=int(match[1])
    need(4<=n<=999999 and task_id==f"D158-S2-WORKSPACE-{n:02d}","S2_TASK_ID")
    return n

def s2_ref(task_id):
    s2_number(task_id)
    return "refs/heads/receipts/workspace/"+task_id.lower()

def s2_path(task_id):
    s2_number(task_id)
    return "workspace/receipts/"+task_id+".json"

def validate_s2_v3(task,common,now,historical):
    exact_keys(task,common+("pins","issued_at","expires_at","limits","predecessor"))
    n=s2_number(task["id"])
    need(n>=(6 if task["adapter"]==S2_V4 else 5) and type(task["schema"]) is int and task["schema"]==2 and task["status"]=="READY" and task["publish"] is True,"TASK_NOT_ALLOWED")
    need(task["adapter"] in (S2_V3,S2_V4) and task["authority"]=="D-158/D-159" and task["network_scope"]=="github+npm+openfreemap-bounded" and task["s2_suspended"] is False,"S2_V3_BOUNDARY")
    need(task["receipt_ref"]==s2_ref(task["id"]) and task["receipt_path"]==s2_path(task["id"]),"S2_RECEIPT_DESTINATION")
    exact_keys(task["limits"],S2_LIMITS)
    need(all(type(task["limits"][k]) is type(v) and task["limits"][k]==v for k,v in S2_LIMITS.items()),"S2_LIMITS")
    exact_keys(task["pins"],(S2_ADAPTER,)+tuple(S2_PREFIX+n for n in S2_FILES))
    for v in task["pins"].values():oid(v)
    for k in ("source_sha","source_tree","runner_blob"):oid(task[k])
    issued,expires=utc_time(task["issued_at"]),utc_time(task["expires_at"])
    need(dt.timedelta(0)<expires-issued<=dt.timedelta(days=7),"TASK_LIFETIME")
    if not historical:
        now=now if now is not None else dt.datetime.now(dt.timezone.utc)
        need(issued<=now<expires,"TASK_NOT_CURRENT")
    prior=task["predecessor"]
    exact_keys(prior,("id","commit"))
    need(prior["id"]==f"D158-S2-WORKSPACE-{n-1:02d}","S2_PREDECESSOR")
    oid(prior["commit"])
    return task

def is_s2(task):
    return task.get("adapter") in ("s2-existing-browser-v2",S2_V3,S2_V4)

def validate_task(task,*,now=None,historical=False):
    common=("schema","id","status","authority","adapter","source_sha","source_tree","runner_blob","receipt_ref","receipt_path","publish","network_scope","s2_suspended")
    need(isinstance(task,dict),"TASK_SHAPE")
    if task.get("schema")==2:
        if task.get("adapter") in (S2_V3,S2_V4):return validate_s2_v3(task,common,now,historical)
        return validate_diagnostic_v2(task,common,now,historical)
    s2=task.get("id")==S2_TASK
    exact_keys(task,common+("pins",) if s2 else common)
    need(task["schema"]==1 and task["status"]=="READY" and task["publish"] is True,"TASK_NOT_ALLOWED")
    if s2:
        need(task["authority"]=="D-158/D-159" and task["adapter"]=="s2-existing-browser-v2" and task["receipt_ref"]==S2_REF and task["receipt_path"]==S2_RECEIPT and task["network_scope"]=="github+npm+openfreemap-bounded" and task["s2_suspended"] is False,"S2_BOUNDARY")
        exact_keys(task["pins"],(S2_ADAPTER,)+tuple(S2_PREFIX+n for n in S2_FILES))
        for v in task["pins"].values():oid(v)
    else:
        need(task["id"]==TASK and task["authority"]=="D-159" and task["adapter"]=="diagnostic-v1" and task["receipt_ref"]==REF and task["receipt_path"]==RECEIPT and task["network_scope"]=="github-only" and task["s2_suspended"] is True,"TASK_BOUNDARY")
    for k in ("source_sha","source_tree","runner_blob"):oid(task[k])
    return task

def verify_diagnostic_predecessor(repo,task,state,remote):
    # Verify recorded reconciliation and exact receipt branch, not an arbitrary
    # prior commit supplied by a manifest. Historical expiry is review-only.
    prior=task["predecessor"]
    ws=state["workspace"]
    need(ws.get("diagnostic_predecessor")==prior and ws.get("diagnostic_predecessor_reconciled") is True,"DIAGNOSTIC_PRIOR_STATE")
    ref=receipt_ref(prior["id"])
    need(repo.remote_ref(ref)==prior["commit"],"DIAGNOSTIC_PRIOR_REF")
    repo.fetch_ref(ref,prior["commit"])
    raw=read_json(repo.file(prior["commit"],receipt_path(prior["id"])))
    previous_head=oid(raw.get("manifest_head"))
    repo.git("merge-base","--is-ancestor",previous_head,remote)
    previous=validate_task(read_json(repo.file(previous_head,MANIFEST)),historical=True)
    need(previous["id"]==prior["id"] and previous["adapter"] in ("diagnostic-v1",DIAGNOSTIC_V2),"DIAGNOSTIC_PRIOR_ID")
    repo.git("merge-base","--is-ancestor",previous["source_sha"],previous_head)
    need(repo.tree(previous["source_sha"])==previous["source_tree"] and blob(repo.file(previous["source_sha"],SELF))==previous["runner_blob"],"DIAGNOSTIC_PRIOR_SOURCE")
    need(repo.verify_receipt_commit(prior["commit"],previous)==raw_json(raw),"DIAGNOSTIC_PRIOR_RECEIPT")

def verify_s2_predecessor(repo,task,state,remote):
    prior=task["predecessor"];ws=state["workspace"]
    need(ws.get("s2_predecessor")==prior and ws.get("s2_predecessor_reconciled") is True and ws.get("s2_predecessor_disposition")=="HELD" and ws.get("s2_retry_reviewed_task")==task["id"],"S2_PRIOR_STATE")
    if prior["id"]==S2_TASK:
        need(prior["commit"]=="340b2074cdeb49965869e2d0e7d328f260d18b92" and ws.get("s2_task04_receipt",{}).get("commit")==prior["commit"] and ws["s2_task04_receipt"].get("local_task_consumed") is True,"S2_TASK04_PRIOR")
    if task["adapter"]==S2_V4 and prior["id"]=="D158-S2-WORKSPACE-05":
        need(prior["commit"]=="9fab6c7b87aebb69c83f91c8826be0bdf20afd1c" and ws.get("s2_task05_receipt",{}).get("commit")==prior["commit"] and ws["s2_task05_receipt"].get("local_task_consumed") is True,"S2_TASK05_PRIOR")
    ref=s2_ref(prior["id"])
    need(repo.remote_ref(ref)==prior["commit"],"S2_PRIOR_REF")
    repo.fetch_ref(ref,prior["commit"])
    raw=read_json(repo.file(prior["commit"],s2_path(prior["id"])))
    previous_head=oid(raw.get("manifest_head"))
    repo.git("merge-base","--is-ancestor",previous_head,remote)
    previous=validate_task(read_json(repo.file(previous_head,MANIFEST)),historical=True)
    need(previous["id"]==prior["id"] and is_s2(previous),"S2_PRIOR_ID")
    repo.git("merge-base","--is-ancestor",previous["source_sha"],previous_head)
    need(repo.tree(previous["source_sha"])==previous["source_tree"] and blob(repo.file(previous["source_sha"],SELF))==previous["runner_blob"],"S2_PRIOR_SOURCE")
    for p,h in previous["pins"].items():need(blob(repo.file(previous["source_sha"],p))==h,"S2_PRIOR_PINS")
    need(raw.get("result")=="HELD" and repo.verify_receipt_commit(prior["commit"],previous)==raw_json(raw),"S2_PRIOR_RECEIPT")

def load_task(repo):
    remote=repo.remote_ref("refs/heads/main")
    need(remote is not None,"MAIN_MISSING")
    repo.fetch_ref("refs/heads/main",remote)
    task=validate_task(read_json(repo.file(remote,MANIFEST)))
    state=read_json(repo.file(remote,"CONTINUATION_STATE.json"),1024*1024)
    need(state.get("workspace",{}).get("active_task")==task["id"] and state["workspace"].get("status")=="READY" and state["workspace"].get("s2_suspended") is task["s2_suspended"],"STATE_TASK_HOLD")
    need(state["operation"]["state"] in ("NONE","RECONCILED"),"UNRESOLVED_OPERATION")
    repo.git("merge-base","--is-ancestor",task["source_sha"],remote)
    need(repo.tree(task["source_sha"])==task["source_tree"],"SOURCE_TREE")
    source=repo.file(task["source_sha"],SELF)
    working=(repo.root/SELF).read_bytes()
    need(blob(source)==task["runner_blob"] and working in (source,source.replace(b"\n",b"\r\n")) and repo.file(remote,SELF)==source,"RUNNER_IDENTITY_SYNC_REQUIRED")
    repo.no_workflows(task["source_sha"])
    if task["adapter"]==DIAGNOSTIC_V2:
        ws=state["workspace"]
        need(all(ws.get(k)==task[k] for k in ("source_sha","source_tree","runner_blob","receipt_ref","receipt_path")),"DIAGNOSTIC_STATE_BINDING")
        verify_diagnostic_predecessor(repo,task,state,remote)
    if is_s2(task):
        need(task["adapter"]==S2_V4,"LEGACY_S2_RETIRED")
        ws=state["workspace"]
        need(all(ws.get(k)==task[k] for k in ("source_sha","source_tree","runner_blob","receipt_ref","receipt_path")),"S2_STATE_BINDING")
        verify_s2_predecessor(repo,task,state,remote)
        need(state["workspace"].get("suspended_task",{}).get("outcome")=="OWNER_CONFIRMED_NOT_RUN","PRIOR_S2_OUTCOME_HOLD")
        prior=state["workspace"].get("s2_owner_receipt",{})
        need(prior.get("provider_execution")=="NOT_STARTED" and prior.get("local_task_consumed") is True,"PRIOR_WORKSPACE_S2_HOLD")
        prior2=state["workspace"].get("s2_task02_receipt",{})
        need(prior2.get("commit")=="c8f9d989eb6696e8ce7a8f811b30adbbeea10a4e" and prior2.get("code")=="STYLE_PIN_MISMATCH" and prior2.get("local_task_consumed") is True and prior2.get("provider_execution")=="STYLE_ONLY_HELD","PRIOR_WORKSPACE_S2_02_HOLD")
        need(repo.remote_ref("refs/heads/receipts/workspace/d158-s2-workspace-02")==prior2["commit"],"PRIOR_WORKSPACE_S2_02_REF")
        prior3=state["workspace"].get("s2_task03_receipt",{})
        need(prior3.get("commit")=="5ab8eda1666e6e649019208b922d8947c7959a29" and prior3.get("code")=="OWNER_STOP" and prior3.get("local_task_consumed") is True and prior3.get("provider_execution")=="NOT_STARTED" and prior3.get("owner_browser_confirmed") is False,"PRIOR_WORKSPACE_S2_03_HOLD")
        need(repo.remote_ref("refs/heads/receipts/workspace/d158-s2-workspace-03")==prior3["commit"],"PRIOR_WORKSPACE_S2_03_REF")
        for p,h in task["pins"].items():
            exact=repo.file(task["source_sha"],p)
            need(blob(exact)==h and repo.file(remote,p)==exact,"S2_INPUT_IDENTITY")
            need((repo.root/p).read_bytes() in (exact,exact.replace(b"\n",b"\r\n")),"S2_LOCAL_IDENTITY_SYNC_REQUIRED")
    return task,remote

def diagnostic(repo,task,remote):
    version=repo.txt("--version")
    m=re.fullmatch(r"git version ([0-9]+(?:\.[0-9]+){1,3})(?:\.windows\.[0-9]+)?",version)
    need(m,"GIT_VERSION_SHAPE")
    return {"schema":1,"task_id":task["id"],"authority":"D-159","source_sha":task["source_sha"],"source_tree":task["source_tree"],
            "runner_blob":task["runner_blob"],"manifest_head":remote,"kind":"owner_local_diagnostic",
            "result":"REVIEW_REQUIRED","checks":{"windows":sys.platform=="win32","x64_python":struct.calcsize("P")==8,
                "python_version":".".join(map(str,sys.version_info[:3])),"git_version":m[1],
                "node_present":shutil.which("node") is not None,"dotnet_present":shutil.which("dotnet") is not None,
                "clean_main_at_start":True,"s2_executed":False,"private_data_collected":False}}

def validate_receipt(r,task):
    if is_s2(task):
        import workspace_s2
        workspace_s2.validate_receipt(r,task)
        return
    exact_keys(r,("schema","task_id","authority","source_sha","source_tree","runner_blob","manifest_head","kind","result","checks"))
    need(r["schema"]==1 and r["task_id"]==task["id"] and r["authority"]=="D-159" and r["kind"]=="owner_local_diagnostic" and r["result"]=="REVIEW_REQUIRED","RECEIPT_IDENTITY")
    for k in ("source_sha","source_tree","runner_blob"):
        need(r[k]==task[k],"RECEIPT_SOURCE")
    oid(r["manifest_head"])
    c=r["checks"]
    exact_keys(c,("windows","x64_python","python_version","git_version","node_present","dotnet_present","clean_main_at_start","s2_executed","private_data_collected"))
    for k in ("windows","x64_python","node_present","dotnet_present","clean_main_at_start","s2_executed","private_data_collected"):
        need(type(c[k]) is bool,"RECEIPT_BOOLEAN")
    need(c["windows"] and c["x64_python"] and c["clean_main_at_start"] and not c["s2_executed"] and not c["private_data_collected"],"TARGET_OR_SCOPE_HOLD")
    for k in ("python_version","git_version"):
        need(isinstance(c[k],str) and re.fullmatch(r"[0-9]{1,4}(?:\.[0-9]{1,4}){1,3}",c[k]),"VERSION_FIELD")

def publish(repo,task,journal,body):
    receipt=journal/"receipt.json"
    validate_receipt(read_json(body),task)
    need(receipt.read_bytes()==body,"LOCAL_RECEIPT_CHANGED")
    existing=repo.remote_ref(task["receipt_ref"])
    if existing:
        repo.fetch_ref(task["receipt_ref"],existing)
        need(repo.verify_receipt_commit(existing,task)==body,"EXISTING_RECEIPT_CONFLICT")
        return existing
    commit_file=journal/"commit.txt"
    if commit_file.exists():
        commit=oid(commit_file.read_text("ascii").strip())
        need(repo.verify_receipt_commit(commit,task)==body,"LOCAL_COMMIT_CONFLICT")
    else:
        commit=repo.make_receipt_commit(task,body,journal)
        exclusive(commit_file,(commit+"\n").encode("ascii"))
    # Recheck current remote manifest; never publish after cancellation.
    active,remote=load_task(repo)
    need(active==task,"TASK_CHANGED")
    existing=repo.remote_ref(task["receipt_ref"])
    if existing:
        need(existing==commit,"RECEIPT_BRANCH_CONFLICT")
    else:
        repo.git("push","--porcelain","--no-follow-tags","origin",commit+":"+task["receipt_ref"])
    need(repo.remote_ref(task["receipt_ref"])==commit,"PUSH_NOT_VERIFIED")
    repo.fetch_ref(task["receipt_ref"],commit)
    need(repo.verify_receipt_commit(commit,task)==body,"REMOTE_RECEIPT_CONTENT")
    return commit

def run(repo):
    repo.guard()
    need(sys.platform=="win32" and struct.calcsize("P")==8 and sys.version_info>=(3,12),"WINDOWS_X64_PYTHON_312_REQUIRED")
    task,remote=load_task(repo)
    current=repo.remote_ref(task["receipt_ref"])
    root=safe_dir(repo.root/".runtime")
    workspace=safe_dir(root/"workspace")
    journal=workspace/task["id"]
    if current:
        repo.fetch_ref(task["receipt_ref"],current)
        body=repo.verify_receipt_commit(current,task)
        if journal.exists():
            need(not journal.is_symlink() and not getattr(journal,"is_junction",lambda:False)(),"JOURNAL_LINK")
            if (journal/"receipt.json").exists():
                need((journal/"receipt.json").read_bytes()==body,"EXISTING_RECEIPT_CONFLICT")
        print("WORKSPACE_ALREADY_PUBLISHED",current)
        return
    try:
        journal.mkdir()
        new=True
    except FileExistsError:
        new=False
    need(journal.is_dir() and not journal.is_symlink() and not getattr(journal,"is_junction",lambda:False)(),"JOURNAL_LINK")
    for name in ("started.json","receipt.json","commit.txt","publishing.lock","published.txt"):
        f=journal/name
        need(not f.is_symlink() and not getattr(f,"is_junction",lambda:False)(),"JOURNAL_FILE_LINK")
        need(not f.exists() or f.is_file(),"JOURNAL_FILE_TYPE")
    if new:
        exclusive(journal/"started.json",raw_json({"task_id":task["id"],"source_sha":task["source_sha"],"manifest_head":remote}))
        if is_s2(task):
            import workspace_s2
            body=raw_json(workspace_s2.execute(repo,task,remote,journal))
        else:body=raw_json(diagnostic(repo,task,remote))
        validate_receipt(read_json(body),task)
        exclusive(journal/"receipt.json",body)
    else:
        need((journal/"started.json").is_file() and (journal/"receipt.json").is_file(),"LOCAL_OUTCOME_UNKNOWN_NO_REPLAY")
        body=(journal/"receipt.json").read_bytes()
        started=read_json((journal/"started.json").read_bytes())
        r=read_json(body)
        need(started=={"task_id":task["id"],"source_sha":task["source_sha"],"manifest_head":r["manifest_head"]},"JOURNAL_IDENTITY")
        validate_receipt(r,task)
    # A publication-only lock avoids two local processes racing; retain it on unknown outcome.
    lock=journal/"publishing.lock"
    try:
        exclusive(lock,b"one foreground publisher\n")
    except FileExistsError:
        raise Hold("PUBLICATION_OUTCOME_UNKNOWN_RECONCILE") from None
    commit=publish(repo,task,journal,body)
    exclusive(journal/"published.txt",(commit+"\n").encode("ascii"))
    lock.unlink()
    print("WORKSPACE_RECEIPT_PUBLISHED",commit)
    print("Receipt branch:",task["receipt_ref"])
    print("Engineering review required; do not repeat the task.")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("status","run"))
    a=parser.parse_args()
    try:
        repo=Repo(pathlib.Path.cwd())
        repo.guard()
        if a.action=="status":
            task,remote=load_task(repo)
            print("WORKSPACE_READY",task["id"],remote)
            print("Receipt exists:",repo.remote_ref(task["receipt_ref"]) is not None)
        else:
            run(repo)
        return 0
    except (Hold,OSError,ValueError,KeyError,TypeError,UnicodeError) as e:
        code=str(e) if isinstance(e,Hold) else type(e).__name__
        print("WORKSPACE_STOP:",code,"Preserve local journal; reconcile before retry.",file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("WORKSPACE_STOP: INTERRUPTED; preserve journal, reconcile before retry.",file=sys.stderr)
        return 1

if __name__=="__main__":
    sys.modules["workspace"]=sys.modules[__name__]
    sys.exit(main())
