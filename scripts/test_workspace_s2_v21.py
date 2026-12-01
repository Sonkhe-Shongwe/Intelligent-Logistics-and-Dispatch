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
    def test_positive_historical_predecessor(self):
        # A disposable Git remote exercises a later manifest-only predecessor,
        # including expired historical metadata, exact source and receipt binding.
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);p=w.Repo(root/"local");p.root.mkdir()
            bare=w.Repo(root/"remote.git");bare.root.mkdir()
            bare.git("init","--bare","--initial-branch=main")
            p.git("init","--initial-branch=main")
            p.git("config","user.name","Fixture");p.git("config","user.email","fixture@invalid")
            paths=(w.SELF,w.S2_ADAPTER)+tuple(w.S2_PREFIX+n for n in w.S2_FILES)
            for name in paths:
                f=p.root/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(("fixture:"+name).encode())
            p.git("add",".");p.git("commit","-m","source")
            source=p.txt("rev-parse","HEAD")
            a=task(5)
            a.update(source_sha=source,source_tree=p.tree(source),runner_blob=w.blob(p.file(source,w.SELF)),pins={name:w.blob(p.file(source,name)) for name in paths if name!=w.SELF},issued_at="2020-01-01T00:00:00Z",expires_at="2020-01-02T00:00:00Z")
            manifest=p.root/w.MANIFEST;manifest.parent.mkdir();manifest.write_bytes(w.raw_json(a))
            p.git("add",w.MANIFEST);p.git("commit","-m","historical manifest")
            historical=p.txt("rev-parse","HEAD")
            p.git("remote","add","origin",str(bare.root));p.git("push","origin","HEAD:refs/heads/main")
            raw={**legacy.raw(),"operation_id":a["id"]}
            body=w.raw_json({"schema":1,"task_id":a["id"],"authority":"D-158/D-159","source_sha":source,"source_tree":a["source_tree"],"runner_blob":a["runner_blob"],"manifest_head":historical,"kind":"owner_local_s2","result":"HELD","checks":{"offline_gate":True,"child_exit":1,"raw_sha256":"f"*64,"error":None},"proof":s.sanitise(raw,a["id"])})
            journal=root/"journal";journal.mkdir()
            commit=p.make_receipt_commit(a,body,journal);p.git("push","origin",commit+":"+a["receipt_ref"])
            b=task(6);b.update(source_sha=source,source_tree=a["source_tree"],runner_blob=a["runner_blob"],pins=a["pins"],predecessor={"id":a["id"],"commit":commit})
            manifest.write_bytes(w.raw_json(b));p.git("add",w.MANIFEST);p.git("commit","-m","next manifest");p.git("push","origin","HEAD:refs/heads/main")
            latest=p.txt("rev-parse","HEAD")
            state={"workspace":{"s2_predecessor":b["predecessor"],"s2_predecessor_reconciled":True,"s2_predecessor_disposition":"HELD","s2_retry_reviewed_task":b["id"]}}
            w.verify_s2_predecessor(p,b,state,latest)
            with self.assertRaisesRegex(w.Hold,"S2_PRIOR_STATE"):w.verify_s2_predecessor(p,b,{"workspace":{**state["workspace"],"s2_predecessor_disposition":"PASS"}},latest)
            wrong={**b,"predecessor":{"id":a["id"],"commit":"f"*40}}
            with self.assertRaisesRegex(w.Hold,"S2_PRIOR_REF"):w.verify_s2_predecessor(p,wrong,{"workspace":{**state["workspace"],"s2_predecessor":wrong["predecessor"]}},latest)
            self.assertEqual(p.remote_ref(b["receipt_ref"]),None)
            self.assertEqual(p.txt("rev-parse","HEAD"),latest)
    def test_split_manifest_and_projection(self):
        from copy import deepcopy
        x=task(6);x["adapter"]=w.S2_V4;self.assertEqual(w.validate_task(x),x)
        bad=task(5);bad["adapter"]=w.S2_V4
        with self.assertRaises(w.Hold):w.validate_task(bad)
        local={"initialParity":True,"webgl2":True,"complete":True,"samples":[{"kind":"list" if i%2==0 else "filter","ms":25} for i in range(100)]}
        b=legacy.browser()
        b["visits"]=[{"view":v,"tag":tag,"ms":200,"parity":True if v=="gauteng" else None,"ownerConfirmed":True,"attributionVisible":True} for v,tag in [("gauteng","initial"),("national","view"),("cape","view"),("durban","view"),("gauteng","view"),("gauteng","reconnect")]]
        b["times"]=[25,30,35];b["measured"]=3;b["p95_ms"]=None
        kinds=["keyboard","pointer","filter"]
        b["actions"]=[{"kind":k,"view":"gauteng","online":True,"parity":True} for k in kinds]+[{"kind":"list","view":"gauteng","online":False,"parity":True}]
        live={"samples":[{"kind":k,"ms":ms} for k,ms in zip(kinds,b["times"])],"visits":b["visits"],"keyboard":True,"pointer":True,"filterSeen":True,"blockedParity":True,"blockedInteraction":True,"staleShown":True,"reconnectParity":True,"reconnected":True}
        evidence={"sequence":20,"phase":"online","local":local,"live":live}
        raw={**legacy.raw(),"operation_id":x["id"],"split_protocol":s.SPLIT_PROTOCOL,"split_evidence":evidence,"local_provider_requests":0,"status":"REVIEW_REQUIRED","browser":b}
        projected=s.sanitise(raw,x["id"]);s.validate_projected(projected,x["id"])
        self.assertEqual(projected["split_evidence"],evidence)
        for mutate in ("sample","threshold","phase","pointer","parity","visit","provider"):
            wrong=deepcopy(raw)
            if mutate=="sample":wrong["split_evidence"]["local"]["samples"].pop()
            if mutate=="threshold":
                for y in wrong["split_evidence"]["local"]["samples"][94:]:y["ms"]=501
            if mutate=="phase":wrong["split_evidence"]["phase"]="local"
            if mutate=="pointer":wrong["split_evidence"]["live"]["pointer"]=False
            if mutate=="parity":wrong["browser"]["final"]["rendered"].pop()
            if mutate=="visit":wrong["split_evidence"]["live"]["visits"][0]["ownerConfirmed"]=False
            if mutate=="provider":wrong["local_provider_requests"]=1
            with self.subTest(mutate=mutate),self.assertRaises(w.Hold):s.sanitise(wrong,x["id"])
        partial=deepcopy(raw);partial["status"]="HELD";partial["browser"]=None
        partial["split_evidence"]["local"]["complete"]=False
        partial["split_evidence"]["local"]["samples"]=local["samples"][:10]
        partial["split_evidence"]["phase"]="local";partial.pop("local_provider_requests")
        partial["split_evidence"]["live"]={k:[] if k in ("samples","visits") else False for k in live}
        out=s.sanitise(partial,x["id"]);s.validate_projected(out,x["id"])
        self.assertEqual(len(out["split_evidence"]["local"]["samples"]),10)
    def test_recovery_projection(self):
        from copy import deepcopy
        x=task(9);x["adapter"]=w.S2_V4
        local={"initialParity":True,"webgl2":True,"complete":True,"samples":[{"kind":"list" if i%2==0 else "filter","ms":25} for i in range(100)]}
        b=legacy.browser()
        b.update(keyboard=False,pointer=False,measured=0,times=[],p95_ms=None,errors=[])
        b["visits"]=[{"view":"gauteng","tag":tag,"ms":200,"parity":True,"ownerConfirmed":True,"attributionVisible":True} for tag in ("initial","reconnect")]
        b["actions"]=[{"kind":"list","view":"gauteng","online":False,"parity":True}]
        live={"samples":[],"visits":b["visits"],"keyboard":False,"pointer":False,"filterSeen":False,"blockedParity":True,"blockedInteraction":True,"staleShown":True,"reconnectParity":True,"reconnected":True}
        evidence={"sequence":18,"phase":"online","local":local,"live":live}
        raw={**legacy.raw(),"operation_id":x["id"],"split_protocol":s.RECOVERY_PROTOCOL,"split_evidence":evidence,"local_provider_requests":0,"status":"REVIEW_REQUIRED","browser":b,"errors":[],"cleanup":True,"owner_browser_confirmed":True,"fixture_csp":True,"blocked":True,"reconnected":True,"browser_evidence_complete":True,"tilejson_attribution_verified":True,"session_held":False,"session_seconds":50,"advisory_identities":27}
        raw["acquisition"]=[{"url":"https://registry.npmjs.org/-/npm/v1/security/advisories/bulk","bytes":2,"status":200,"sha256":"44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a"},{"url":"https://registry.npmjs.org/maplibre-gl/-/maplibre-gl-6.20.0.tgz","bytes":6560075,"status":200,"sha256":"6e38bea528895e64b5c9fd14971233bb863566a627b97073c0e18c567c277451","ms":50000}]
        raw["asset_hashes"]={k:"a"*64 for k in ("LICENSE.txt","maplibre-gl.mjs","maplibre-gl-worker.mjs","maplibre-gl-shared.mjs","maplibre-gl.css")}
        raw["local_hashes"]={k:"b"*64 for k in ("/index.html","/proof.css","/proof.mjs","/maplibre-gl.mjs","/maplibre-gl-worker.mjs","/maplibre-gl-shared.mjs","/maplibre-gl.css")}
        raw["provider"]=[{"url":s.HOST+"/styles/liberty","bytes":123,"status":200}]
        o=s.sanitise(raw,x["id"]);s.validate_projected(o,x["id"])
        self.assertTrue(s.recovery_complete(o["split_evidence"],o["browser"]))
        self.assertFalse(s.split_complete(o["split_evidence"],o["browser"]))
        for mutate in ("protocol","blocked","reconnect","visits","final","action","error","timeout","archive","cleanup"):
            wrong=deepcopy(raw)
            if mutate=="protocol":wrong["split_protocol"]=s.SPLIT_PROTOCOL
            if mutate=="blocked":wrong["split_evidence"]["live"]["blockedInteraction"]=False
            if mutate=="reconnect":wrong["browser"]["reconnectParity"]=False
            if mutate=="visits":wrong["split_evidence"]["live"]["visits"][1]["ownerConfirmed"]=False
            if mutate=="final":wrong["browser"]["final"]["rendered"].pop()
            if mutate=="action":wrong["browser"]["actions"]=[]
            if mutate=="error":wrong["errors"]=["SESSION_SAVE_RESERVE"]
            if mutate=="timeout":wrong["session_seconds"]=600
            if mutate=="archive":wrong["acquisition"][1]["sha256"]="a"*64
            if mutate=="cleanup":wrong["cleanup"]=False
            with self.subTest(mutate=mutate),self.assertRaises(w.Hold):s.sanitise(wrong,x["id"])
        with self.assertRaises(w.Hold):s.sanitise({**raw,"operation_id":task(8)["id"]},task(8)["id"])
        partial={**raw,"status":"HELD","errors":["SPLIT_PHASE","POST_IO_ERROR","C:/private"]}
        projected=s.sanitise(partial,x["id"]);s.validate_projected(projected,x["id"])
        self.assertEqual(projected["errors"],["SPLIT_PHASE","POST_IO_ERROR","UNRECOGNISED_ERROR"])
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
