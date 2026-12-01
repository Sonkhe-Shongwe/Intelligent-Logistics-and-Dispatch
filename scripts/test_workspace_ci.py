"""Pure renderer tests, including local activation byte roundtrip."""
import pathlib,tempfile,unittest
import workspace_ci as c

def spec():
    return {"slug":"fixture-20261201","source_sha":"a"*40,"source_tree":"b"*40,"source_pins":{"scripts/workspace.py":"c"*40,"README.md":"d"*40}}

class Tests(unittest.TestCase):
    def test_deterministic_binding(self):
        a=spec();r=c.render(a)
        self.assertEqual(r,c.render({**a,"source_pins":dict(reversed(list(a["source_pins"].items())))}))
        self.assertEqual(r["branch"],"qa/workspace-fixture-20261201")
        self.assertIn(c.blob(r["marker"]).encode(),r["workflow"])
        self.assertIn(b"runs-on: windows-2025",r["workflow"])
        self.assertIn(b"contents: read",r["workflow"])
        self.assertIn(b"github.run_attempt == 1",r["workflow"])
        self.assertIn(b"persist-credentials: false",r["workflow"])
        self.assertNotIn(b"workflow_dispatch",r["workflow"])
        self.assertNotIn(b"@@",r["workflow"])
    def test_invalid_spec(self):
        a=spec()
        for change in ({"slug":"../bad"},{"slug":"test'; whoami"},{"source_sha":"a"*39},{"source_tree":"B"*40},{"source_pins":{}},{"source_pins":{"../x":"a"*40}},{"source_pins":{"a.py":"a"*40,"A.py":"b"*40}},{"source_pins":{".github/workflows/live.yml":"a"*40}},{"source_pins":{"x\ncommand":"a"*40}},{"command":"arbitrary"},{"scope":"unbounded"}):
            with self.subTest(change=change),self.assertRaises(ValueError):c.render({**a,**change})
    def test_activation_verification(self):
        r=c.render(spec())
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            for k in ("marker","workflow"):
                p=root/r[k+"_path"];p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(r[k])
            c.verify(root,r["marker_path"],r["workflow_path"])
            (root/r["workflow_path"]).write_bytes(r["workflow"]+b"\n")
            with self.assertRaisesRegex(ValueError,"CI_ACTIVATION_MISMATCH"):c.verify(root,r["marker_path"],r["workflow_path"])
            with self.assertRaisesRegex(ValueError,"CI_VERIFY_PATH"):c.verify(root,"../outside",r["workflow_path"])
    def test_duplicate_json(self):
        with self.assertRaisesRegex(ValueError,"CI_DUPLICATE_KEY"):c.load_json(b'{"a":1,"a":2}')

if __name__=="__main__":unittest.main(verbosity=2)
