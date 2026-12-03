"""D-187 fixed parent, source-only. No activation manifest present."""
import pathlib, json, hashlib, importlib.util, sys
SOURCE_ONLY=True
HERE=pathlib.Path(__file__).resolve().parent
def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def main():
    if SOURCE_ONLY:raise SystemExit("SOURCE_ONLY")
    p=HERE/"activation.json";m=json.loads(p.read_text(encoding="utf-8"))
    if not m.get("activation_enabled"):raise SystemExit("ACTIVATION")
    exe=pathlib.Path(sys.executable).resolve()
    if sha(exe)!=m["python_sha256"]:raise SystemExit("PYTHON_PIN")
    helper=HERE/"medium_launcher.py"
    if sha(helper)!=m["launcher_sha256"]:raise SystemExit("LAUNCHER_PIN")
    spec=importlib.util.spec_from_file_location("p019_medium_launcher",helper)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod.launch_fixed(p,exe,HERE/"recovery_worker.py")
if __name__=="__main__":raise SystemExit(main())
