"""V2.1 offline diagnostic manifest/recovery fixtures; no live provider or remote GitHub use."""
import contextlib, datetime as dt, io, pathlib, tempfile, unittest
from types import SimpleNamespace
from unittest.mock import patch
import workspace as w

def stamp(t):return t.strftime("%Y-%m-%dT%H:%M:%SZ")

def task(n=2,sha="a"*40,tree="b"*40,runner="c"*40,prior="d"*40):
    i=f"D159-LOCAL-DIAGNOSTIC-{n:02d}"
    now=dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    return {"schema":2,"id":i,"status":"READY","authority":"D-159","adapter":"diagnostic-v2",
            "source_sha":sha,"source_tree":tree,"runner_blob":runner,
            "receipt_ref":w.receipt_ref(i),"receipt_path":w.receipt_path(i),"publish":True,
            "network_scope":"github-only","s2_suspended":True,
            "issued_at":stamp(now-dt.timedelta(minutes=5)),"expires_at":stamp(now+dt.timedelta(days=1)),
            "limits":dict(w.DIAGNOSTIC_LIMITS),"predecessor":{"id":f"D159-LOCAL-DIAGNOSTIC-{n-1:02d}","commit":prior}}

def receipt(t,head):
    return {"schema":1,"task_id":t["id"],"authority":"D-159","source_sha":t["source_sha"],
            "source_tree":t["source_tree"],"runner_blob":t["runner_blob"],"manifest_head":head,
            "kind":"owner_local_diagnostic","result":"REVIEW_REQUIRED","checks":{"windows":True,
            "x64_python":True,"python_version":"3.12.3","git_version":"2.55.0","node_present":True,
            "dotnet_present":True,"clean_main_at_start":True,"s2_executed":False,"private_data_collected":False}}

class Fixture:
    def __init__(self,root):
        self.root=root;self.pub=w.Repo(root/"pub");self.pub.root.mkdir()
        self.bare=w.Repo(root/"remote.git");self.bare.root.mkdir()
        self.bare.git("init","--bare","--initial-branch=main")
        p=self.pub;p.git("init","--initial-branch=main")
        p.git("config","user.name","Fixture");p.git("config","user.email","fixture@invalid")
        self.source=b"# fixed fixture launcher\n";f=p.root/w.SELF;f.parent.mkdir();f.write_bytes(self.source)
        (p.root/".gitignore").write_text(".runtime/\n",encoding="ascii")
        (p.root/"owner.txt").write_text("preserve",encoding="ascii")
        p.git("add",".");p.git("commit","-m","source")
        self.sha=p.txt("rev-parse","HEAD");self.tree=p.tree(self.sha);self.runner=w.blob(self.source)
        p.git("remote","add","origin",str(self.bare.root));p.git("push","origin","HEAD:refs/heads/main")
        legacy={k:v for k,v in task(2,self.sha,self.tree,self.runner).items() if k not in ("issued_at","expires_at","limits","predecessor")}
        legacy.update(schema=1,id=w.TASK,adapter="diagnostic-v1",receipt_ref=w.REF,receipt_path=w.RECEIPT)
        old=self.issue(legacy)
        scratch=root/"scratch";scratch.mkdir()
        body=w.raw_json(receipt(legacy,old));self.prior=p.make_receipt_commit(legacy,body,scratch)
        p.git("push","origin",self.prior+":"+w.REF)
        owner=root/"owner";p.git("clone","--no-tags",str(self.bare.root),str(owner));self.owner=w.Repo(owner)
        self.owner_head=self.owner.txt("rev-parse","HEAD")
    def issue(self,t,changes=None):
        p=self.pub;f=p.root/w.MANIFEST;f.parent.mkdir(exist_ok=True);f.write_bytes(w.raw_json(t))
        ws={k:t[k] for k in ("source_sha","source_tree","runner_blob","receipt_ref","receipt_path")}
        ws.update(active_task=t["id"],status="READY",s2_suspended=True)
        if "predecessor" in t:ws.update(diagnostic_predecessor=t["predecessor"],diagnostic_predecessor_reconciled=True)
        if changes:ws.update(changes)
        (p.root/"CONTINUATION_STATE.json").write_bytes(w.raw_json({"workspace":ws,"operation":{"state":"RECONCILED"}}))
        p.git("add",w.MANIFEST,"CONTINUATION_STATE.json");p.git("commit","-m","manifest")
        p.git("push","origin","HEAD:refs/heads/main");return p.txt("rev-parse","HEAD")
    def next(self,n=2,prior=None):return task(n,self.sha,self.tree,self.runner,prior or self.prior)

class Tests(unittest.TestCase):
    def test_reusable_id_and_scope(self):
        a,b=task(2),task(3)
        self.assertEqual(w.validate_task(a),a);self.assertEqual(w.validate_task(b),b)
        self.assertEqual(a["runner_blob"],b["runner_blob"])
        for changes in ({"id":"../escape"},{"id":"D159-LOCAL-DIAGNOSTIC-002"},{"adapter":"shell"},
                        {"command":"whoami"},{"receipt_ref":"refs/heads/main"},{"receipt_path":"owner.txt"},
                        {"network_scope":"unbounded"},{"s2_suspended":False},{"publish":False},
                        {"limits":{**a["limits"],"provider_requests":True}},{"predecessor":{"id":b["id"],"commit":"d"*40}}):
            with self.subTest(changes=changes),self.assertRaises(w.Hold):w.validate_task({**a,**changes})
    def test_expiry(self):
        t=task();now=w.utc_time(t["issued_at"])
        self.assertEqual(w.validate_task(t,now=now),t)
        for when in (now-dt.timedelta(seconds=1),w.utc_time(t["expires_at"])):
            with self.assertRaisesRegex(w.Hold,"TASK_NOT_CURRENT"):w.validate_task(t,now=when)
        for expiry in (t["issued_at"],stamp(now+dt.timedelta(days=8)),"2026-99-01T00:00:00Z"):
            with self.assertRaises(w.Hold):w.validate_task({**t,"expires_at":expiry})
        self.assertEqual(w.validate_task(t,historical=True),t)
    def test_receipt_identity(self):
        t=task();r=receipt(t,"e"*40);w.validate_receipt(r,t)
        for v in (w.TASK,task(3)["id"]):
            with self.assertRaises(w.Hold):w.validate_receipt({**r,"task_id":v},t)
        with self.assertRaises(w.Hold):w.validate_receipt({**r,"checks":{**r["checks"],"private_data_collected":True}},t)
    def test_manifest_only_two_tasks_and_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            f=Fixture(pathlib.Path(d));o=f.owner;a=f.next();head=f.issue(a)
            self.assertEqual(w.load_task(o),(a,head))
            self.assertEqual(o.txt("rev-parse","HEAD"),f.owner_head)
            self.assertEqual((o.root/w.SELF).read_bytes(),f.source)
            journal=o.root/".runtime"/"workspace"/a["id"];journal.mkdir(parents=True)
            body=w.raw_json(receipt(a,head))
            w.exclusive(journal/"started.json",w.raw_json({"task_id":a["id"],"source_sha":a["source_sha"],"manifest_head":head}))
            w.exclusive(journal/"receipt.json",body)
            with patch.object(o,"guard"),patch.object(w,"sys",SimpleNamespace(platform="win32",version_info=(3,12,0))),patch.object(w,"diagnostic",side_effect=AssertionError("must not replay")),contextlib.redirect_stdout(io.StringIO()):
                w.run(o);w.run(o)
            commit=o.remote_ref(a["receipt_ref"])
            self.assertTrue(commit);self.assertEqual(o.verify_receipt_commit(commit,a),body)
            b=f.next(3,commit);newhead=f.issue(b)
            self.assertEqual(w.load_task(o),(b,newhead))
            self.assertEqual(a["source_sha"],b["source_sha"])
            self.assertEqual(o.txt("rev-parse","HEAD"),f.owner_head)
            self.assertEqual(o.txt("status","--porcelain"),"")
    def test_prior_and_source_holds(self):
        with tempfile.TemporaryDirectory() as d:
            f=Fixture(pathlib.Path(d));o=f.owner;t=f.next()
            f.issue(t,{"diagnostic_predecessor_reconciled":False})
            with self.assertRaisesRegex(w.Hold,"DIAGNOSTIC_PRIOR_STATE"):w.load_task(o)
            bad={**t,"predecessor":{**t["predecessor"],"commit":"f"*40}}
            f.issue(bad)
            with self.assertRaisesRegex(w.Hold,"DIAGNOSTIC_PRIOR_REF"):w.load_task(o)
            f.issue(t)
            (o.root/w.SELF).write_bytes(b"# modified\n")
            with self.assertRaisesRegex(w.Hold,"RUNNER_IDENTITY"):w.load_task(o)
            with self.assertRaisesRegex(w.Hold,"DIRTY_WORKTREE_PRESERVED"):o.guard()
    def test_unknown_execution_holds(self):
        with tempfile.TemporaryDirectory() as d:
            f=Fixture(pathlib.Path(d));o=f.owner;t=f.next();head=f.issue(t)
            j=o.root/".runtime"/"workspace"/t["id"];j.mkdir(parents=True)
            w.exclusive(j/"started.json",w.raw_json({"task_id":t["id"],"source_sha":t["source_sha"],"manifest_head":head}))
            with patch.object(o,"guard"),patch.object(w,"sys",SimpleNamespace(platform="win32",version_info=(3,12,0))),patch.object(w,"diagnostic",side_effect=AssertionError("must not replay")):
                with self.assertRaisesRegex(w.Hold,"LOCAL_OUTCOME_UNKNOWN_NO_REPLAY"):w.run(o)
                w.exclusive(j/"receipt.json",w.raw_json(receipt(t,head)));w.exclusive(j/"publishing.lock",b"unknown")
                with self.assertRaisesRegex(w.Hold,"PUBLICATION_OUTCOME_UNKNOWN_RECONCILE"):w.run(o)
            self.assertIsNone(o.remote_ref(t["receipt_ref"]))
            self.assertTrue((j/"publishing.lock").exists())
    def test_unknown_push_outcome_readback(self):
        with tempfile.TemporaryDirectory() as d:
            f=Fixture(pathlib.Path(d));o=f.owner;t=f.next();head=f.issue(t)
            real=o.git
            def lost(*args,**kwargs):
                result=real(*args,**kwargs)
                if args[0]=="push":raise w.Hold("SIMULATED_LOST_RESPONSE")
                return result
            with patch.object(o,"guard"),patch.object(w,"sys",SimpleNamespace(platform="win32",version_info=(3,12,0))),patch.object(w,"diagnostic",return_value=receipt(t,head)) as diagnostic,contextlib.redirect_stdout(io.StringIO()):
                with patch.object(o,"git",side_effect=lost):
                    with self.assertRaisesRegex(w.Hold,"SIMULATED_LOST_RESPONSE"):w.run(o)
                w.run(o)
                self.assertEqual(diagnostic.call_count,1)
            self.assertTrue(o.remote_ref(t["receipt_ref"]))
            self.assertEqual(o.txt("rev-parse","HEAD"),f.owner_head)

if __name__=="__main__":unittest.main(verbosity=2)
