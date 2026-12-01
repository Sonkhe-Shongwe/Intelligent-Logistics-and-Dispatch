"""Offline-only tests for reusable S2 identity; no live provider, browser or owner task."""
import datetime as dt,json,pathlib,tempfile,unittest,sys
from unittest.mock import patch
import workspace as w
import workspace_s2 as s
import test_workspace_s2 as legacy

def task(n=5):
    i=f"D158-S2-WORKSPACE-{n:02d}"
    now=dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    return {**legacy.task(),"schema":2,"id":i,"adapter":w.S2_V3,
        "receipt_ref":w.s2_ref(i),"receipt_path":w.s2_path(i),
        "issued_at":(now-dt.timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "expires_at":(now+dt.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "limits":dict(w.S2_LIMITS),"predecessor":{"id":f"D158-S2-WORKSPACE-{n-1:02d}","commit":"d"*40}}

class Tests(unittest.TestCase):
    def test_manifest_scope(self):
        a,b=task(),task(6)
        self.assertEqual(w.validate_task(a),a);self.assertEqual(w.validate_task(b),b)
        self.assertEqual(a["runner_blob"],b["runner_blob"])
        for change in ({"id":"../bad"},{"id":"D158-S2-WORKSPACE-005"},{"command":"arbitrary"},{"receipt_ref":"refs/heads/main"},{"receipt_path":"owner.txt"},{"s2_suspended":True},{"adapter":"shell"},{"authority":"D-159"},{"network_scope":"unbounded"},{"limits":{**a["limits"],"manual_start":False}},{"limits":{**a["limits"],"provider_requests":129}},{"predecessor":{"id":b["id"],"commit":"d"*40}},{"pins":{**a["pins"],"extra.py":"d"*40}}):
            with self.subTest(change=change),self.assertRaises(w.Hold):w.validate_task({**a,**change})
        with self.assertRaisesRegex(w.Hold,"TASK_NOT_CURRENT"):w.validate_task(a,now=w.utc_time(a["expires_at"]))
    def test_predecessor_state_hold(self):
        t=task();repo=legacy.FakeRepo(t)
        with self.assertRaisesRegex(w.Hold,"S2_PRIOR_STATE"):w.verify_s2_predecessor(repo,t,{"workspace":{}},"e"*40)
        ws={"s2_predecessor":t["predecessor"],"s2_predecessor_reconciled":True,"s2_predecessor_disposition":"HELD","s2_retry_reviewed_task":t["id"]}
        with self.assertRaisesRegex(w.Hold,"S2_TASK04_PRIOR"):w.verify_s2_predecessor(repo,t,{"workspace":ws},"e"*40)
    def test_raw_binding(self):
        a,b=task(),task(6);raw={**legacy.raw(),"operation_id":a["id"]}
        out=s.sanitise(raw,s.raw_operation(a));s.validate_projected(out,s.raw_operation(a))
        with self.assertRaisesRegex(w.Hold,"S2_RAW_ID"):s.sanitise(raw,s.raw_operation(b))
        with self.assertRaisesRegex(w.Hold,"S2_RAW_ID"):s.sanitise(legacy.raw(),s.raw_operation(a))
    def test_fixed_child_and_input(self):
        t=task();r=legacy.FakeRepo(t)
        for n in w.S2_FILES:
            p=w.S2_PREFIX+n;t["pins"][p]=w.blob(r.file(t["source_sha"],p))
        with tempfile.TemporaryDirectory() as d:
            journal=pathlib.Path(d);remote="e"*40;calls=[]
            def child(args,**options):
                calls.append((list(args),options))
                if "--task-id" in args:
                    self.assertEqual(args[-2:],["--task-id",t["id"]])
                    self.assertNotIn("stdin",options)
                    (pathlib.Path(options["cwd"])/s.RAW_V3).write_text(json.dumps({**legacy.raw(),"operation_id":t["id"]}),encoding="utf-8")
                    return type("Result",(),{"returncode":1})()
                self.assertEqual(options["stdin"],s.subprocess.DEVNULL)
                return type("Result",(),{"returncode":0})()
            with patch.dict("os.environ",{"TEMP":d}),patch.object(s.shutil,"which",return_value="node"),patch.object(s.subprocess,"run",side_effect=child),patch.object(w,"load_task",return_value=(t,remote)):
                result=s.execute(r,t,remote,journal)
            self.assertEqual(len(calls),3);self.assertEqual(result["result"],"HELD");self.assertIsNotNone(result["proof"])
            self.assertEqual(result["task_id"],t["id"]);w.validate_receipt(result,t)
            with self.assertRaises(w.Hold):w.validate_receipt(result,task(6))
    def test_proof_identity_parser(self):
        import importlib.util
        root=pathlib.Path(__file__).resolve().parents[1]/w.S2_PREFIX
        sys.path.insert(0,str(root))
        try:
            spec=importlib.util.spec_from_file_location("proof_identity",root/"run_s2.py")
            proof=importlib.util.module_from_spec(spec);spec.loader.exec_module(proof)
            self.assertEqual(proof.task_identity(["--task-id",task()["id"]]),task()["id"])
            for args in ([],["--selftest","extra"],["--task-id","../bad"],["--task-id","D158-S2-WORKSPACE-04"],["--task-id","D158-S2-WORKSPACE-005"]):
                with self.subTest(args=args),self.assertRaises(RuntimeError):proof.task_identity(args)
        finally:sys.path.pop(0)

if __name__=="__main__":unittest.main(verbosity=2)
