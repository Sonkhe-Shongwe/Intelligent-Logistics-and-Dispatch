"""Resolve and audit the exact P0.05 candidate graph without installing packages.

Run on owner Windows from the reviewed repository. JSON contains complete lockfile
and audit results; no npm logs or environment values. No lifecycle execution.
"""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from urllib.parse import urlsplit

REGISTRY = "https://registry.npmjs.org/"
HERE = Path(__file__).resolve().parent
METADATA = HERE.parent.parent / "docs" / "engineering" / "m0" / "P0_A_REACT_METADATA_SUCCESS_RECEIPT.json"
MANIFEST = HERE / "react_fixture" / "package.json"

def digest(b):
    return hashlib.sha256(b).hexdigest()

def utc():
    return datetime.now(timezone.utc).isoformat()

def official_url(value):
    u = urlsplit(value)
    return u.scheme == "https" and u.netloc == "registry.npmjs.org" and not u.query and not u.fragment and u.path.endswith(".tgz")

def valid_sri(value):
    if not isinstance(value, str) or not value.startswith("sha512-"):
        return False
    try:
        return len(base64.b64decode(value[7:], validate=True)) == 64
    except ValueError:
        return False

def review_lock(lock, manifest, direct):
    if lock.get("lockfileVersion") != 3:
        raise RuntimeError("Expected npm lockfile version 3.")
    entries = lock.get("packages", {})
    if not 1 < len(entries) <= 250:
        raise RuntimeError("Dependency graph outside reviewed bound (250 entries).")
    root = entries.get("", {})
    for key in ("dependencies", "devDependencies"):
        if root.get(key) != manifest[key]:
            raise RuntimeError("Root dependency pins changed.")
    for name, m in direct.items():
        p = entries.get("node_modules/" + name, {})
        if (p.get("version"), p.get("resolved"), p.get("integrity"), p.get("license")) != (
            m["version"], m["dist.tarball"], m["dist.integrity"], m["license"]):
            raise RuntimeError("Direct dependency metadata mismatch: " + name)
    report = {"entries": len(entries)-1, "licences": {}, "install_script_entries": [],
              "native_or_platform_entries": [], "review_flags": []}
    for path, p in sorted(entries.items()):
        if not path:
            continue
        if not re.fullmatch(r"node_modules/(?:[@a-zA-Z0-9_.-]+/)*[@a-zA-Z0-9_.-]+", path) or any(x in (".", "..") for x in path.split("/")):
            raise RuntimeError("Unexpected dependency path.")
        if p.get("link") or p.get("inBundle") or not official_url(p.get("resolved", "")) or not valid_sri(p.get("integrity")):
            raise RuntimeError("Unreviewed source or integrity: " + path)
        if not re.fullmatch(r"\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?", p.get("version", "")):
            raise RuntimeError("Non-exact dependency version: " + path)
        lic = p.get("license", "UNDECLARED")
        if not isinstance(lic, str):
            raise RuntimeError("Unexpected licence metadata.")
        report["licences"][lic] = report["licences"].get(lic, 0) + 1
        if lic not in ("MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "0BSD"):
            report["review_flags"].append({"path": path, "reason": "licence review", "licence": lic})
        if p.get("hasInstallScript"):
            report["install_script_entries"].append(path)
        if p.get("os") or p.get("cpu") or p.get("libc"):
            report["native_or_platform_entries"].append({"path": path, "os": p.get("os", []), "cpu": p.get("cpu", []), "libc": p.get("libc", [])})
        if p.get("deprecated"):
            report["review_flags"].append({"path": path, "reason": "deprecated"})
    return report

def main():
    receipt = {"scope": "P0.05 stage 2 lockfile resolution and advisory audit only; no package installation or execution",
               "started_utc": utc(), "source_sha256": digest(Path(__file__).read_bytes()),
               "status": "FAIL", "steps": []}
    try:
        if sys.platform != "win32":
            raise RuntimeError("Expected target Windows.")
        manifest = json.loads(MANIFEST.read_bytes())
        m = json.loads(METADATA.read_bytes())
        direct = {p["name"]: p for p in m["owner_receipt"]["packages"]}
        pins = manifest["dependencies"] | manifest["devDependencies"]
        if pins != {k:v["version"] for k,v in direct.items()} or set(manifest) != {"name","version","private","type","dependencies","devDependencies"} or manifest["private"] is not True:
            raise RuntimeError("Reviewed manifest mismatch.")
        receipt["manifest_sha256"] = digest(MANIFEST.read_bytes())
        node = shutil.which("node.exe")
        npm = shutil.which("npm.cmd")
        if not node or not npm:
            raise RuntimeError("Existing Node/npm not found.")
        cli = Path(npm).parent / "node_modules" / "npm" / "bin" / "npm-cli.js"
        if not cli.is_file():
            raise RuntimeError("Existing npm CLI location unrecognised.")
        with tempfile.TemporaryDirectory(prefix="lapioche-react-lock-") as tmp:
            root = Path(tmp)
            user = root / "user.npmrc"
            global_config = root / "global.npmrc"
            user.write_text("registry=" + REGISTRY + "\nstrict-ssl=true\nignore-scripts=true\n", encoding="utf-8")
            global_config.write_text("", encoding="utf-8")
            env = {k:v for k,v in os.environ.items() if not k.lower().startswith(("npm_config_", "npm_token", "node_auth_token", "node_options"))}
            env.update(NPM_CONFIG_USERCONFIG=str(user), NPM_CONFIG_GLOBALCONFIG=str(global_config),
                       NPM_CONFIG_CACHE=str(root/"cache"), NPM_CONFIG_REGISTRY=REGISTRY,
                       NPM_CONFIG_IGNORE_SCRIPTS="true", NPM_CONFIG_STRICT_SSL="true",
                       NPM_CONFIG_FETCH_RETRIES="0", NPM_CONFIG_FETCH_TIMEOUT="20000",
                       NPM_CONFIG_UPDATE_NOTIFIER="false", NPM_CONFIG_PROGRESS="false",
                       NPM_CONFIG_LOGLEVEL="error", NPM_CONFIG_ENGINE_STRICT="true",
                       NPM_CONFIG_FUND="false")
            def run(name, args, timeout=180, allow_failure=False):
                p = subprocess.run(args, cwd=root, env=env, capture_output=True, text=True,
                                   encoding="utf-8", errors="replace", timeout=timeout)
                receipt["steps"].append({"name":name,"exit_code":p.returncode})
                if p.returncode and not allow_failure:
                    codes = re.findall(r"\b(?:ENOTFOUND|EAI_AGAIN|ECONNRESET|ETIMEDOUT|E404|E401|E403|ERESOLVE|EBADENGINE|EINTEGRITY|EPERM|EACCES|EOVERRIDE)\b", p.stderr)
                    receipt["failure_categories"] = sorted(set(codes)) or ["UNCLASSIFIED"]
                    raise RuntimeError(name + " failed (see exit and categories).")
                return p
            receipt["node"] = run("node version",[node,"--version"],30).stdout.strip()
            receipt["npm"] = run("npm version",[node,str(cli),"--version"],30).stdout.strip()
            if (receipt["node"],receipt["npm"]) != ("v24.22.0","11.19.1"):
                raise RuntimeError("Target tool versions changed; review before resolution.")
            (root/"package.json").write_bytes(MANIFEST.read_bytes())
            run("lock only",[node,str(cli),"install","--package-lock-only","--ignore-scripts","--no-audit","--no-fund","--registry",REGISTRY])
            if (root/"node_modules").exists():
                raise RuntimeError("Unexpected node_modules from lock-only operation.")
            raw = (root/"package-lock.json").read_bytes()
            if len(raw) > 512000:
                raise RuntimeError("Lockfile exceeds reviewed size bound.")
            lock = json.loads(raw)
            receipt["lockfile_sha256"] = digest(raw)
            receipt["lockfile"] = lock
            # Preserve exact bytes (base64), not just reserialised JSON.
            receipt["lockfile_base64"] = base64.b64encode(raw).decode("ascii")
            receipt["graph_review"] = review_lock(lock,manifest,direct)
            a = run("npm audit lock only",[node,str(cli),"audit","--package-lock-only","--json","--ignore-scripts","--registry",REGISTRY],120,True)
            try:
                audit = json.loads(a.stdout)
            except ValueError:
                raise RuntimeError("Audit output was not valid JSON.")
            if not isinstance(audit,dict) or not isinstance(audit.get("metadata",{}).get("vulnerabilities"),dict) or not isinstance(audit.get("vulnerabilities"),dict):
                raise RuntimeError("Audit response incomplete; no clearance.")
            # Advisory data is public registry response; no raw stderr.
            receipt["audit"] = audit
            counts = audit["metadata"]["vulnerabilities"]
            if a.returncode != 0 or counts.get("total") != 0 or audit["vulnerabilities"]:
                receipt["status"] = "REVIEW_REQUIRED"
            elif receipt["graph_review"]["review_flags"]:
                receipt["status"] = "REVIEW_REQUIRED"
            else:
                receipt["status"] = "PASS"
            if (root/"node_modules").exists() or (root/"package-lock.json").read_bytes() != raw:
                raise RuntimeError("Unexpected mutation during audit.")
            receipt["node_modules_absent"] = True
        receipt["temporary_cleanup"] = True
    except Exception as e:
        receipt["status"] = "FAIL"
        receipt["error_type"] = type(e).__name__
        receipt["error"] = str(e) if isinstance(e,RuntimeError) else "Resolution, validation or cleanup failed; review locally."
    receipt["finished_utc"] = utc()
    print(json.dumps(receipt,indent=2))
    return 0 if receipt["status"] == "PASS" else 1

if __name__ == "__main__":
    raise SystemExit("D128_METADATA_ONLY: inherited runner disabled")

if __name__ == "__main__":
    sys.exit(main())
