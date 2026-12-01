"""Offline tests: isolated local Git fixture, no GitHub/network or owner-machine mutations."""
import pathlib, tempfile, sys, unittest, subprocess
import workspace as w

class Tests(unittest.TestCase):
    def task(self,sha="a"*40,tree="b"*40,runner="c"*40):
        return {"schema":1,"id":w.TASK,"status":"READY","authority":"D-159","adapter":"diagnostic-v1","source_sha":sha,"source_tree":tree,"runner_blob":runner,"receipt_ref":w.REF,"receipt_path":w.RECEIPT,"publish":True,"network_scope":"github-only","s2_suspended":True}
    def receipt(self,t):
        return {"schema":1,"task_id":w.TASK,"authority":"D-159","source_sha":t["source_sha"],"source_tree":t["source_tree"],"runner_blob":t["runner_blob"],"manifest_head":"d"*40,"kind":"owner_local_diagnostic","result":"REVIEW_REQUIRED","checks":{"windows":True,"x64_python":True,"python_version":"3.12.3","git_version":"2.55.0","node_present":True,"dotnet_present":True,"clean_main_at_start":True,"s2_executed":False,"private_data_collected":False}}
    def test_manifest(self):
        t=self.task();self.assertEqual(w.validate_task(t),t)
        for k,v in (("adapter","shell"),("status","SUSPENDED"),("authority","D-158"),("receipt_ref","refs/heads/main"),("publish",False),("s2_suspended",False),("source_sha","../bad"),("command","whoami")):
            with self.subTest(k=k),self.assertRaises(w.Hold):w.validate_task({**t,k:v})
    def test_receipt(self):
        t=self.task();r=self.receipt(t);w.validate_receipt(r,t)
        for k,v in (("username","private"),("windows",False),("python_version","C:/Users/private"),("s2_executed",True),("private_data_collected",True),("node_present",1)):
            with self.subTest(k=k),self.assertRaises(w.Hold):w.validate_receipt({**r,"checks":{**r["checks"],k:v}},t)
        with self.assertRaises(w.Hold):w.validate_receipt({**r,"source_sha":"f"*40},t)
    def test_json(self):
        for b in (b'{"a":1,"a":2}',b'{"a":NaN}',b'{' ,b'x'*(w.LIMIT+1)):
            with self.subTest(size=len(b)),self.assertRaises(w.Hold):w.read_json(b)
    def test_exclusive(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"receipt.json";w.exclusive(p,b"first")
            with self.assertRaises(FileExistsError):w.exclusive(p,b"second")
            self.assertEqual(p.read_bytes(),b"first")
    def test_git_receipt_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);local=root/"local";local.mkdir();remote=root/"remote.git";remote.mkdir()
            r=w.Repo(local);bare=w.Repo(remote)
            bare.git("init","--bare","--initial-branch=main")
            r.git("init","--initial-branch=main")
            r.git("config","user.name","Fixture");r.git("config","user.email","fixture@invalid")
            (local/"owner.txt").write_text("original",encoding="utf-8")
            r.git("add","owner.txt");r.git("commit","-m","fixture")
            sha=r.txt("rev-parse","HEAD");t=self.task(sha,r.tree(sha))
            r.git("remote","add","origin",str(remote));r.git("push","origin","HEAD:refs/heads/main")
            (local/"owner.txt").write_text("unpublished",encoding="utf-8")
            before=r.txt("status","--porcelain");journal=root/"journal";journal.mkdir()
            body=w.raw_json(self.receipt(t))
            self.assertIsNone(r.remote_ref(w.REF))
            c=r.make_receipt_commit(t,body,journal)
            self.assertEqual(r.verify_receipt_commit(c,t),body)
            r.git("push","--no-follow-tags","origin",c+":"+w.REF)
            self.assertEqual(r.remote_ref(w.REF),c)
            r.fetch_ref(w.REF,c);self.assertEqual(r.verify_receipt_commit(c,t),body)
            self.assertEqual(r.remote_ref("refs/heads/main"),sha)
            self.assertEqual(r.txt("rev-parse","HEAD"),sha)
            self.assertEqual(r.txt("status","--porcelain"),before)
            self.assertEqual((local/"owner.txt").read_text(),"unpublished")
            other=w.raw_json({**self.receipt(t),"manifest_head":"e"*40})
            c2=r.make_receipt_commit(t,other,journal)
            with self.assertRaises(w.Hold):r.git("push","--no-follow-tags","origin",c2+":"+w.REF)
            self.assertEqual(r.remote_ref(w.REF),c)
            with self.assertRaises(w.Hold):r.verify_receipt_commit(sha,t)
    def test_manifest_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);local=root/"local";local.mkdir();remote=root/"remote.git";remote.mkdir()
            r=w.Repo(local);bare=w.Repo(remote)
            bare.git("init","--bare","--initial-branch=main")
            r.git("init","--initial-branch=main");r.git("config","user.name","Fixture");r.git("config","user.email","fixture@invalid")
            f=local/w.SELF;f.parent.mkdir();source=b"# exact fixture runner\n";f.write_bytes(source)
            r.git("add",w.SELF);r.git("commit","-m","source")
            sha=r.txt("rev-parse","HEAD");t=self.task(sha,r.tree(sha),w.blob(source))
            manifest=local/w.MANIFEST;manifest.parent.mkdir();manifest.write_bytes(w.raw_json(t))
            state={"workspace":{"active_task":w.TASK,"status":"READY","s2_suspended":True},"operation":{"state":"RECONCILED"},"large_history":"x"*90000}
            (local/"CONTINUATION_STATE.json").write_bytes(w.raw_json(state))
            r.git("add",w.MANIFEST,"CONTINUATION_STATE.json");r.git("commit","-m","manifest")
            r.git("remote","add","origin",str(remote));r.git("push","origin","HEAD:refs/heads/main")
            observed,head=w.load_task(r);self.assertEqual(observed,t);self.assertEqual(head,r.txt("rev-parse","HEAD"))
            f.write_bytes(source.replace(b"\n",b"\r\n"));self.assertEqual(w.load_task(r)[0],t)
            f.write_bytes(b"# modified\n")
            with self.assertRaises(w.Hold):w.load_task(r)
            f.write_bytes(source)
            journal=root/"journal";journal.mkdir()
            body=w.raw_json({**self.receipt(t),"manifest_head":head})
            w.exclusive(journal/"receipt.json",body)
            c=w.publish(r,t,journal,body)
            self.assertEqual(r.remote_ref(w.REF),c)
            self.assertEqual(w.publish(r,t,journal,body),c)
            self.assertEqual(r.remote_ref("refs/heads/main"),head)
            self.assertEqual(r.txt("status","--porcelain"),"")
            state["workspace"]["status"]="SUSPENDED"
            (local/"CONTINUATION_STATE.json").write_bytes(w.raw_json(state));r.git("add","CONTINUATION_STATE.json");r.git("commit","-m","suspended");r.git("push","origin","HEAD:refs/heads/main")
            with self.assertRaises(w.Hold):w.load_task(r)
    def test_workflow_gate(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d);r=w.Repo(p)
            r.git("init","--initial-branch=main");r.git("config","user.name","Fixture");r.git("config","user.email","fixture@invalid")
            f=p/".github/workflows/test.yml";f.parent.mkdir(parents=True);f.write_text("name: fixture")
            r.git("add",".github/workflows/test.yml");r.git("commit","-m","fixture")
            with self.assertRaises(w.Hold):r.no_workflows(r.txt("rev-parse","HEAD"))

if __name__=="__main__":
    unittest.main(verbosity=2)
