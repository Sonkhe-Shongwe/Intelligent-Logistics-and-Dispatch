"""S2 adapter regression. All process/network calls mocked or disposable local Git."""
import json,pathlib,sys,tempfile,unittest
from unittest.mock import patch
import workspace as w
import workspace_s2 as s

def task():
    return {"schema":1,"id":w.S2_TASK,"status":"READY","authority":"D-158/D-159","adapter":"s2-existing-browser-v2","source_sha":"a"*40,"source_tree":"b"*40,"runner_blob":"c"*40,"receipt_ref":w.S2_REF,"receipt_path":w.S2_RECEIPT,"publish":True,"network_scope":"github+npm+openfreemap-bounded","s2_suspended":False,"pins":{p:"d"*40 for p in (w.S2_ADAPTER,)+tuple(w.S2_PREFIX+n for n in w.S2_FILES)}}
def raw():
    return {"operation_id":"LAP-P011-S2-D158-BROWSER-04-20261201","status":"HELD","errors":["OWNER_STOP","C:/Users/private"],"cleanup":True,"browser_mode":"owner_existing_browser","owner_browser_confirmed":False,"fixture_csp":False,"provider":[],"acquisition":[],"provider_forwarded_bytes":0,"browser":None,"proxy":None,"private_path":"C:/Users/private"}
def browser():
    return {"cap":{"webgl2":True,"renderer":"NVIDIA private driver string"},"browser":"Mozilla Chrome/158.0.1234.1 private","viewport":{"width":1366,"height":768,"pixelRatio":1},"visits":[{"view":"gauteng","tag":"initial","ms":500,"parity":True,"ownerConfirmed":True,"attributionVisible":True}],"actions":[{"kind":"filter","view":"gauteng","online":True,"parity":True}],"times":[25]*100,"measured":100,"p95_ms":25,"keyboard":True,"pointer":True,"blockedParity":True,"reconnectParity":True,"blockedInteraction":True,"staleShown":True,"attributionVisible":True,"reconnected":True,"focused":True,"visible":"visible","errors":[],"final":{"view":"gauteng","online":True,"blocked":False,"ready":True,"selected":0,"filter":False,"listed":list(range(150)),"expected":list(range(150)),"rendered":list(range(150)),"routes":list(range(100)),"selection":[0],"pressed":[0]},"credit":"private text"}
class FakeRepo:
    def __init__(self,t):self.t=t
    def file(self,sha,path):return ("fixture:"+path).encode()
class Tests(unittest.TestCase):
    def test_task_allowlist(self):
        t=task();self.assertEqual(w.validate_task(t),t)
        for k,v in (("adapter","shell"),("authority","D-159"),("status","PREPARED"),("s2_suspended",True),("receipt_ref","refs/heads/main"),("network_scope","unbounded"),("command","arbitrary")):
            with self.subTest(k=k),self.assertRaises(w.Hold):w.validate_task({**t,k:v})
        with self.assertRaises(w.Hold):w.validate_task({**t,"pins":{**t["pins"],"other.py":"d"*40}})
    def test_privacy_projection(self):
        r=raw();r["browser"]=browser()
        r["private_proxy_log"]={"denied":[{"target_sha256":"a"*64}]}
        r["provider"]=[{"url":s.HOST+"/styles/liberty","bytes":100,"decoded_bytes":100,"sha256":"a"*64,"status":200,"ms":10,"mime":"application/json","encoding":"identity","private":"do not publish"}]
        o=s.sanitise(r);s.validate_projected(o)
        b=w.raw_json(o)
        for v in (b"private",b"Mozilla",b"NVIDIA",b"target_sha256",b"credit"):
            self.assertNotIn(v,b)
        self.assertEqual(o["errors"],["OWNER_STOP","UNRECOGNISED_ERROR"])
        self.assertEqual(o["browser"]["p95_ms"],25)
        with self.assertRaises(w.Hold):s.validate_projected({**o,"owner":"private"})
        with self.assertRaises(w.Hold):s.sanitise({**r,"proxy":{"forwarded":0}})
    def test_tls_error_projection(self):
        r=raw();r["errors"]=["SSLWantReadError","SSLWantWriteError","SSLCertVerificationError","TLS_READ_TEST","C:/Users/private"]
        o=s.sanitise(r);s.validate_projected(o)
        self.assertEqual(o["errors"],["SSLWantReadError","SSLWantWriteError","SSLCertVerificationError","TLS_READ_TEST","UNRECOGNISED_ERROR"])
        self.assertNotIn(b"private",w.raw_json(o))
    def test_archive_deadline_telemetry(self):
        r=raw();archive="https://registry.npmjs.org/maplibre-gl/-/maplibre-gl-6.20.0.tgz"
        r["errors"]=["TimeoutError","REQUEST_LIMIT_SCOPE"]
        r["acquisition"]=[{"url":archive,"bytes":3489783,"ms":120010,"status":200}]
        o=s.sanitise(r);s.validate_projected(o)
        self.assertEqual(o["acquisition"][0]["ms"],120010)
        self.assertEqual(o["errors"],r["errors"])
        with self.assertRaises(w.Hold):s.req({"url":archive,"bytes":0,"ms":900001},False)
        with self.assertRaises(w.Hold):s.req({"url":"https://registry.npmjs.org/-/npm/v1/security/advisories/bulk","bytes":0,"ms":120001},False)
        with self.assertRaises(w.Hold):s.req({"url":s.HOST+"/styles/liberty","bytes":0,"ms":120001},True)
    def test_style_projection(self):
        r=raw()
        pin="93916cbfd913bac9416c9785a670b36a32fabbfcc58805916c47956eba48ad8b"
        req={"url":s.HOST+"/styles/liberty","bytes":100,"style_variant":"backup_alias_normalised","style_canonical_sha256":pin}
        r["provider"]=[req]
        o=s.sanitise(r);s.validate_projected(o)
        self.assertEqual(o["provider"][0]["style_variant"],"backup_alias_normalised")
        for change in ({"url":s.HOST+"/planet"},{"style_variant":"other"},{"style_canonical_sha256":"a"*64}):
            with self.subTest(change=change),self.assertRaises(w.Hold):
                s.sanitise({**r,"provider":[{**req,**change}]})
    def test_resource_negative(self):
        for url in ("https://evil.invalid/styles/liberty",s.HOST+".evil/styles/liberty",s.HOST+"/planet?x=1",s.HOST+"/planet/20261130_000000_pt/1/2/0.pbf",s.HOST+"/fonts/Noto%20Sans%20Bold/1-256.pbf"):
            r=raw();r["provider"]=[{"url":url,"bytes":1}]
            with self.subTest(url=url),self.assertRaises(w.Hold):s.sanitise(r)
        r=raw();r["provider"]=[{"url":s.HOST+"/planet","bytes":1}]*129
        with self.assertRaises(w.Hold):s.sanitise(r)
    def test_receipt_hold_and_success_gate(self):
        t=task();o=s.sanitise(raw())
        r={"schema":1,"task_id":w.S2_TASK,"authority":"D-158/D-159","source_sha":t["source_sha"],"source_tree":t["source_tree"],"runner_blob":t["runner_blob"],"manifest_head":"e"*40,"kind":"owner_local_s2","result":"HELD","checks":{"offline_gate":True,"child_exit":1,"raw_sha256":"f"*64,"error":None},"proof":o}
        w.validate_receipt(r,t)
        with self.assertRaises(w.Hold):w.validate_receipt({**r,"result":"REVIEW_REQUIRED"},t)
        with self.assertRaises(w.Hold):w.validate_receipt({**r,"checks":{**r["checks"],"private":"x"}},t)
        with self.assertRaises(w.Hold):w.validate_receipt({**r,"proof":{**o,"secret":"x"}},t)
    def test_exact_export(self):
        t=task();r=FakeRepo(t)
        for n in w.S2_FILES:
            p=w.S2_PREFIX+n;t["pins"][p]=w.blob(r.file(t["source_sha"],p))
        with tempfile.TemporaryDirectory() as d:
            journal=pathlib.Path(d);p=s.export(r,t,journal)
            self.assertEqual(sorted(x.name for x in p.iterdir()),sorted(w.S2_FILES))
            for n in w.S2_FILES:self.assertEqual((p/n).read_bytes(),r.file(t["source_sha"],w.S2_PREFIX+n))
            with self.assertRaises(FileExistsError):s.export(r,t,journal)
    def test_mocked_foreground_held_receipt(self):
        t=task();r=FakeRepo(t)
        for n in w.S2_FILES:
            p=w.S2_PREFIX+n;t["pins"][p]=w.blob(r.file(t["source_sha"],p))
        with tempfile.TemporaryDirectory() as d:
            journal=pathlib.Path(d);remote="e"*40;calls=[]
            def child(args,cwd,env,timeout,check):
                calls.append(list(args))
                self.assertEqual(pathlib.Path(cwd),journal/"proof")
                self.assertNotIn("shell",args)
                if args[-1]=="run_s2.py":
                    (pathlib.Path(cwd)/s.RAW_NAME).write_text(json.dumps(raw()),encoding="utf-8")
                    return type("Result",(),{"returncode":1})()
                return type("Result",(),{"returncode":0})()
            with patch.dict("os.environ",{"TEMP":d}),patch.object(s.shutil,"which",return_value="node"),patch.object(s.subprocess,"run",side_effect=child),patch.object(w,"load_task",return_value=(t,remote)):
                receipt=s.execute(r,t,remote,journal)
            self.assertEqual(len(calls),3)
            self.assertEqual(receipt["result"],"HELD")
            self.assertEqual(receipt["checks"]["child_exit"],1)
            self.assertIsNotNone(receipt["proof"])
            w.validate_receipt(receipt,t)
            self.assertNotIn(b"private",w.raw_json(receipt))
    def test_prior_attempt_folder_hold(self):
        with tempfile.TemporaryDirectory() as d:
            journal=pathlib.Path(d);(journal/"LaPioche-S2-D158").mkdir()
            t=task()
            with patch.dict("os.environ",{"TEMP":d}),patch.object(s.subprocess,"run",side_effect=AssertionError("must not execute")):
                r=s.execute(FakeRepo(t),t,"e"*40,journal)
            self.assertEqual(r["checks"]["error"],"PRIOR_FOLDER_PRESENT")
            w.validate_receipt(r,t)
if __name__=="__main__":unittest.main(verbosity=2)
