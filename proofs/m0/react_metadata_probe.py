"""Stage 2 dependency metadata only. No package installation or code execution."""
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

PACKAGES = ("react", "react-dom", "typescript", "vite", "@types/react", "@types/react-dom")
REGISTRY = "https://registry.npmjs.org/"
FIELDS = ("name", "version", "license", "engines", "peerDependencies", "peerDependenciesMeta",
          "dependencies", "optionalDependencies", "dist.tarball", "dist.integrity", "deprecated")

def main():
    receipt = {"scope": "P0.05 stage 2 metadata only; no install or package execution",
               "started_utc": datetime.now(timezone.utc).isoformat(),
               "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               "packages": [], "status": "FAIL"}
    try:
        if sys.platform != "win32":
            raise RuntimeError("Expected target Windows.")
        node = shutil.which("node.exe")
        npm = shutil.which("npm.cmd")
        if not node or not npm:
            raise RuntimeError("Existing Node/npm not found.")
        cli = Path(npm).parent / "node_modules" / "npm" / "bin" / "npm-cli.js"
        if not cli.is_file():
            raise RuntimeError("Cannot locate npm CLI at reviewed standard install path.")
        with tempfile.TemporaryDirectory(prefix="lapioche-react-metadata-") as tmp:
            root = Path(tmp)
            config = root / "user.npmrc"
            global_config = root / "global.npmrc"
            global_config.write_text("", encoding="utf-8")
            config.write_text("registry=" + REGISTRY + "\nstrict-ssl=true\nignore-scripts=true\n", encoding="utf-8")
            env = {k: v for k, v in os.environ.items()
                   if not k.lower().startswith(("npm_config_", "npm_token", "node_auth_token", "node_options"))}
            env.update(NPM_CONFIG_USERCONFIG=str(config), NPM_CONFIG_GLOBALCONFIG=str(global_config),
                       NPM_CONFIG_CACHE=str(root / "cache"), NPM_CONFIG_REGISTRY=REGISTRY,
                       NPM_CONFIG_IGNORE_SCRIPTS="true", NPM_CONFIG_STRICT_SSL="true",
                       NPM_CONFIG_FETCH_RETRIES="0", NPM_CONFIG_FETCH_TIMEOUT="20000",
                       NPM_CONFIG_UPDATE_NOTIFIER="false", NPM_CONFIG_PROGRESS="false",
                       NPM_CONFIG_LOGLEVEL="error")
            def run(args, stage):
                p = subprocess.run(args, cwd=root, env=env, capture_output=True, text=True,
                                   encoding="utf-8", errors="replace", timeout=35)
                if p.returncode:
                    # Emit only allowlisted diagnostic categories, never raw npm stderr.
                    combined = p.stderr + "\n" + p.stdout
                    known = ("ENOTFOUND", "EAI_AGAIN", "ECONNREFUSED", "ECONNRESET", "ETIMEDOUT",
                             "E404", "E401", "E403", "EACCES", "EPERM", "EINVALIDPROXY",
                             "CERT_HAS_EXPIRED", "UNABLE_TO_VERIFY_LEAF_SIGNATURE",
                             "SELF_SIGNED_CERT_IN_CHAIN", "UNABLE_TO_GET_ISSUER_CERT_LOCALLY")
                    codes = [code for code in known if re.search(r"\b" + code + r"\b", combined)]
                    if "double-loading config" in combined:
                        codes.append("DOUBLE_LOADING_CONFIG")
                    receipt["failure"] = {"stage": stage, "exit_code": p.returncode,
                                          "categories": codes or ["UNCLASSIFIED"]}
                    raise RuntimeError("Command failed at " + stage + " (exit " + str(p.returncode) + ").")
                return p.stdout.strip()
            def view(spec, fields):
                return json.loads(run([node, str(cli), "view", spec, *fields, "--json"], "npm view " + spec))
            receipt["node"] = run([node, "--version"], "node version")
            receipt["npm"] = run([node, str(cli), "--version"], "npm version")
            for name in PACKAGES:
                version = view(name + "@latest", ["version"])
                if not isinstance(version, str) or not re.fullmatch(r"\d+\.\d+\.\d+", version):
                    raise RuntimeError("Unexpected non-stable tag for " + name)
                meta = view(name + "@" + version, FIELDS)
                if not isinstance(meta, dict) or meta.get("name") != name or meta.get("version") != version:
                    raise RuntimeError("Registry identity mismatch for " + name)
                url = urlsplit(meta.get("dist.tarball", ""))
                integrity = meta.get("dist.integrity", "")
                if (url.scheme != "https" or url.netloc != "registry.npmjs.org" or url.query or url.fragment or
                    not re.fullmatch(r"sha512-[A-Za-z0-9+/]+={0,2}", integrity)):
                    raise RuntimeError("Unexpected tarball/integrity for " + name)
                if meta.get("deprecated"):
                    raise RuntimeError("Deprecated candidate " + name)
                receipt["packages"].append(meta)
            if receipt["packages"][0]["version"] != receipt["packages"][1]["version"]:
                raise RuntimeError("React and React DOM latest version tags disagree; manual pinned pair review needed.")
        receipt["status"] = "PASS"
    except Exception as e:
        receipt["error_type"] = type(e).__name__
        receipt["error"] = str(e) if isinstance(e, RuntimeError) else "Metadata retrieval/cleanup failed; review locally."
    receipt["finished_utc"] = datetime.now(timezone.utc).isoformat()
    print(json.dumps(receipt, indent=2))
    return 0 if receipt["status"] == "PASS" else 1

if __name__ == "__main__":
    raise SystemExit("D128_METADATA_ONLY: inherited runner disabled")

if __name__ == "__main__":
    sys.exit(main())
