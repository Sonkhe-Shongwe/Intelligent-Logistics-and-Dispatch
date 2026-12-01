#!/usr/bin/env python3
"""LaPioche Workspace V2: finite foreground, explicitly allowed local task adapters."""
import argparse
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
LIMIT = 65536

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
        need(self.txt("diff-tree","--no-commit-id","--name-only","-r",commit)==RECEIPT,"RECEIPT_DIFF")
        body=self.file(commit,RECEIPT)
        validate_receipt(read_json(body),task)
        need(raw_json(read_json(body))==body,"RECEIPT_CANONICAL")
        return body
    def make_receipt_commit(self, task, body, journal):
        validate_receipt(read_json(body),task)
        self.no_workflows(task["source_sha"])
        need(not self.txt("ls-tree","-r","--name-only",task["source_sha"],"--",RECEIPT),"RECEIPT_ALREADY_IN_SOURCE")
        # A separate temporary index only; never stage, commit or switch the owner's worktree.
        with tempfile.TemporaryDirectory(prefix="index-",dir=journal) as temp:
            env={"GIT_INDEX_FILE":str(pathlib.Path(temp)/"index")}
            self.git("read-tree",task["source_sha"],env=env)
            obj=self.txt("hash-object","-w","--stdin",data=body)
            need(obj==blob(body),"RECEIPT_BLOB")
            self.git("update-index","--add","--cacheinfo","100644,"+obj+","+RECEIPT,env=env)
            tree=self.txt("write-tree",env=env)
        # Explicit public machine identity; no owner username/email in the evidence commit.
        identity={"GIT_AUTHOR_NAME":"LaPioche Workspace","GIT_AUTHOR_EMAIL":"workspace@invalid",
                  "GIT_COMMITTER_NAME":"LaPioche Workspace","GIT_COMMITTER_EMAIL":"workspace@invalid"}
        commit=self.txt("commit-tree",oid(tree),"-p",task["source_sha"],"-m","D-159 workspace diagnostic receipt",env=identity)
        need(self.verify_receipt_commit(commit,task)==body,"RECEIPT_CONTENT")
        return commit

def validate_task(task):
    exact_keys(task,("schema","id","status","authority","adapter","source_sha","source_tree","runner_blob","receipt_ref","receipt_path","publish","network_scope","s2_suspended"))
    need(task["schema"]==1 and task["id"]==TASK and task["status"]=="READY" and task["authority"]=="D-159" and task["adapter"]=="diagnostic-v1","TASK_NOT_ALLOWED")
    need(task["receipt_ref"]==REF and task["receipt_path"]==RECEIPT and task["publish"] is True and task["network_scope"]=="github-only" and task["s2_suspended"] is True,"TASK_BOUNDARY")
    for k in ("source_sha","source_tree","runner_blob"):
        oid(task[k])
    return task

def load_task(repo):
    remote=repo.remote_ref("refs/heads/main")
    need(remote is not None,"MAIN_MISSING")
    repo.fetch_ref("refs/heads/main",remote)
    task=validate_task(read_json(repo.file(remote,MANIFEST)))
    state=read_json(repo.file(remote,"CONTINUATION_STATE.json"),1024*1024)
    need(state.get("workspace",{}).get("active_task")==TASK and state["workspace"].get("status")=="READY" and state["workspace"].get("s2_suspended") is True,"STATE_TASK_HOLD")
    need(state["operation"]["state"] in ("NONE","RECONCILED"),"UNRESOLVED_OPERATION")
    repo.git("merge-base","--is-ancestor",task["source_sha"],remote)
    need(repo.tree(task["source_sha"])==task["source_tree"],"SOURCE_TREE")
    source=repo.file(task["source_sha"],SELF)
    working=(repo.root/SELF).read_bytes()
    need(blob(source)==task["runner_blob"] and working in (source,source.replace(b"\n",b"\r\n")) and repo.file(remote,SELF)==source,"RUNNER_IDENTITY_SYNC_REQUIRED")
    repo.no_workflows(task["source_sha"])
    return task,remote

def diagnostic(repo,task,remote):
    version=repo.txt("--version")
    m=re.fullmatch(r"git version ([0-9]+(?:\.[0-9]+){1,3})(?:\.windows\.[0-9]+)?",version)
    need(m,"GIT_VERSION_SHAPE")
    return {"schema":1,"task_id":TASK,"authority":"D-159","source_sha":task["source_sha"],"source_tree":task["source_tree"],
            "runner_blob":task["runner_blob"],"manifest_head":remote,"kind":"owner_local_diagnostic",
            "result":"REVIEW_REQUIRED","checks":{"windows":sys.platform=="win32","x64_python":struct.calcsize("P")==8,
                "python_version":".".join(map(str,sys.version_info[:3])),"git_version":m[1],
                "node_present":shutil.which("node") is not None,"dotnet_present":shutil.which("dotnet") is not None,
                "clean_main_at_start":True,"s2_executed":False,"private_data_collected":False}}

def validate_receipt(r,task):
    exact_keys(r,("schema","task_id","authority","source_sha","source_tree","runner_blob","manifest_head","kind","result","checks"))
    need(r["schema"]==1 and r["task_id"]==TASK and r["authority"]=="D-159" and r["kind"]=="owner_local_diagnostic" and r["result"]=="REVIEW_REQUIRED","RECEIPT_IDENTITY")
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
    existing=repo.remote_ref(REF)
    if existing:
        repo.fetch_ref(REF,existing)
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
    existing=repo.remote_ref(REF)
    if existing:
        need(existing==commit,"RECEIPT_BRANCH_CONFLICT")
    else:
        repo.git("push","--porcelain","--no-follow-tags","origin",commit+":"+REF)
    need(repo.remote_ref(REF)==commit,"PUSH_NOT_VERIFIED")
    repo.fetch_ref(REF,commit)
    need(repo.verify_receipt_commit(commit,task)==body,"REMOTE_RECEIPT_CONTENT")
    return commit

def run(repo):
    repo.guard()
    need(sys.platform=="win32" and struct.calcsize("P")==8 and sys.version_info>=(3,12),"WINDOWS_X64_PYTHON_312_REQUIRED")
    task,remote=load_task(repo)
    current=repo.remote_ref(REF)
    root=safe_dir(repo.root/".runtime")
    workspace=safe_dir(root/"workspace")
    journal=workspace/TASK
    if current:
        repo.fetch_ref(REF,current)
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
        exclusive(journal/"started.json",raw_json({"task_id":TASK,"source_sha":task["source_sha"],"manifest_head":remote}))
        body=raw_json(diagnostic(repo,task,remote))
        validate_receipt(read_json(body),task)
        exclusive(journal/"receipt.json",body)
    else:
        need((journal/"started.json").is_file() and (journal/"receipt.json").is_file(),"LOCAL_OUTCOME_UNKNOWN_NO_REPLAY")
        body=(journal/"receipt.json").read_bytes()
        started=read_json((journal/"started.json").read_bytes())
        r=read_json(body)
        need(started=={"task_id":TASK,"source_sha":task["source_sha"],"manifest_head":r["manifest_head"]},"JOURNAL_IDENTITY")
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
    print("Receipt branch:",REF)
    print("S2 remains suspended; engineering review required.")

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
            print("Receipt exists:",repo.remote_ref(REF) is not None)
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
    sys.exit(main())
