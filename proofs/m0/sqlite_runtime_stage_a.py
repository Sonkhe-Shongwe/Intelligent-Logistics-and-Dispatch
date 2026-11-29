"""P0.07 stage A: verified local feed and build-asset review receipt only."""
import argparse
import ctypes
import hashlib
import json
import re
import shutil
import sys
import tempfile
import time
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True
from database_restore_probe import (
    HERE, PINS, INSPECTOR, SDK, MAX_DISK, MAX_ARCHIVES, PROFILE_SECONDS,
    utc, digest, clean_env, configuration, run, observed_sizes, redact,
    verifier_hashes, validate_verifier_hashes,
)
from database_sqlite_recovery_probe import LOCK, EXPECTED, checked_graph
from database_archive_probe import download, expected_url, inspect_archive

RAW = {
    "microsoft.aspnetcore.identity.entityframeworkcore/10.0.15": "1sPd+vja6FAden0wA3EVn8X4gCqXGLxYgIQu8ixhTjYCyYXLGjZC8d3GnPHqQeSFtlFrlws33+u5RYFmA9I0mw==",
    "microsoft.entityframeworkcore/10.0.15": "Mdz83qbhBlsHidzLGR9Yn4fti3mR5BYmo7DnIrfVK/bZ8fvXxExQ1Ohn/LQjtfQZsXGtMHtADlj3NKZtW8Xeaw==",
    "microsoft.entityframeworkcore.relational/10.0.15": "ZwyzheFgjM/FJuPJePTaS3OeX36qe1nZRRInQEKvMF0kfdpi+WGs6Gh51bw9yCBHzl2iRmzXmzBuYurYw3dfJw==",
    "microsoft.entityframeworkcore.sqlite.core/10.0.15": "3sYUy+3YNo85uqP1w/yZ3tZtSCgToPAR6aBYqZDuDdoRprXxbqXiO08Llcu7ZwJ5FDL9gtyeSCRLIbkE1Bt3WA==",
    "sqlite/3.54.1": "rXvPt6zM1qg3cdynrl/X+Bz7Idgpe4TL/v65t3XfcsQ1ZaktBxhJAJEWEj0C+j5NO75F49PGegoSM0c5xqyRDg==",
    "sqlitepclraw.bundle_e_sqlite3/3.0.5": "EvmAAUwl8MPiDHszFBiTP8hMdjW2VZfOqwnCDqAMBVBDyGa++GFOprw416SE2P8znUOHu+dgvIkvTicCzSOrLw==",
    "microsoft.entityframeworkcore.abstractions/10.0.15": "oRyWy9Ei2lvt5IILzYbzLrP4xAn6p5GCs3M+bC8l/D4MkxxtUw8+Y6xt9neNW47dAXBT+QRPc+nXDvTm1YlJPA==",
    "microsoft.entityframeworkcore.analyzers/10.0.15": "R4O1gQkeRva4PBso1KutuZkj6nD++72xFG5xBCJpCjcZiMLrrp+PCdh//2W3VE+oj1XhS8BVU5taQEmWUEynWw==",
    "microsoft.data.sqlite.core/10.0.15": "eGkeotCCTox6XLG5s42KtschJlxmTJnPPzlmdvI8oc8Q4b4eL4Yku8Q39BtzQ04+etzaW34YbdqVsTL5y5zbGA==",
    "microsoft.extensions.dependencymodel/10.0.15": "HTnr+2XqwxY4/MGJk0QsyeyYySiB3xZDBGT5sEDFyu32SlM/AdkQlCZlE61VDFtMTs7xi+5JTq51BTkeePuBDw==",
    "sqlitepclraw.config.e_sqlite3/3.0.5": "CiXpXuMj3f64/JINJlUbSv7YVKPZ3agzw1BzMasgQ+DJ8W1iwhAFYDc6/CDlTT9p9Cq91tpude99zA6oYbWvEg==",
    "sqlitepclraw.core/3.0.5": "JCCdZVJ+D4K7ThUbYQGV05y0cyiRzh8OK6CWU3HaOB8eY2zZJWrn3Ft2xgTjbTO3ymOv3gnmqKQKmy/LXwGqAw==",
    "sqlitepclraw.provider.e_sqlite3/3.0.5": "cW7pWhJGlc5bLiyDRQnmaZFYW1rRhDtMxtE1/geN/i0uhnoug5eN7wm4aRgzNwgDJR95JTflkgNFUFSsJPgsyQ=="
}
FIXTURE = HERE / "database_fixture.json"
MAX_ASSET = 128 * 1024
MAX_ASSET_TOTAL = 512 * 1024

def asset_inventory(archive):
    documents, executable_assets = [], []
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            name = info.filename
            low = name.lower()
            if info.is_dir():
                continue
            parts = low.split("/")
            if low.endswith((".props", ".targets", ".tasks", ".proj", ".ps1", ".cmd", ".bat", ".sh", ".csx", ".fsx")):
                if info.file_size > MAX_ASSET:
                    raise RuntimeError("Build asset exceeds review bound")
                data = z.read(info)
                # Do not parse, import, extract or execute MSBuild documents.
                text = data.decode("utf-8-sig", errors="strict")
                documents.append({"path":name,"bytes":len(data),
                                  "sha256":hashlib.sha256(data).hexdigest(),"text":text})
            if parts[0] in {"analyzers","tools","build","buildtransitive","buildmultitargeting","contentfiles"}:
                if low.endswith((".dll",".exe",".so",".dylib",".ps1",".cmd",".bat",".sh",".csx",".fsx")):
                    executable_assets.append({"path":name,"bytes":info.file_size})
    return documents, executable_assets

def self_test():
    _, rows = checked_graph()
    assert len(rows)==13 and set(RAW)==set(EXPECTED)
    for value in RAW.values():
        assert re.fullmatch(r"[A-Za-z0-9+/]{86}==",value)
    with tempfile.TemporaryDirectory(prefix="lapioche-sqlite-selftest-") as tmp:
        file = Path(tmp)/"sample.zip"
        with zipfile.ZipFile(file,"w") as z:
            z.writestr("buildTransitive/net10.0/test.props","<Project />")
            z.writestr("analyzers/dotnet/cs/test.dll",b"not executable")
            z.writestr("lib/net10.0/test.dll",b"not executable")
        docs, executables = asset_inventory(file)
        assert len(docs)==1 and docs[0]["text"]=="<Project />"
        assert len(executables)==1 and executables[0]["path"].startswith("analyzers/")
    return {"status":"PASS_SOURCE_SELF_TEST_ONLY","selected":13,
            "restore_commands":0,"build_commands":0}

def prepare(root, dotnet, result):
    deadline = time.monotonic()+PROFILE_SECONDS
    env = clean_env(root)
    config = root/"NuGet.Config"
    config.write_text(configuration(),encoding="utf-8")
    (root/"global.json").write_text(json.dumps({"sdk":{"version":SDK,"rollForward":"disable"}}),encoding="utf-8")
    result["sdk"] = run(root,env,dotnet,["--version"],deadline,result,"sdk_version",30).strip()
    if result["sdk"]!=SDK:
        raise RuntimeError("Reviewed SDK changed")
    feed = root/"feed"
    feed.mkdir()
    lock, rows = checked_graph()
    shutil.copyfile(LOCK,root/"packages.lock.json")
    total_assets = 0
    for (name,version), content in sorted(rows.items()):
        key = name+"/"+version
        if deadline-time.monotonic()<140:
            raise RuntimeError("Insufficient time for bounded acquisition and verification")
        print("Preparing "+key,file=sys.stderr,flush=True)
        archive = feed/(name+"."+version+".nupkg")
        item = {"id":name,"version":version,"expected_content_sha512":content,"status":"PENDING"}
        result["packages"].append(item)
        count, raw = download(expected_url(name,version),archive,MAX_ARCHIVES-result["downloaded_bytes"])
        result["downloaded_bytes"] += count
        item.update(bytes=count,raw_archive_sha512=raw)
        if raw!=RAW[key]:
            raise RuntimeError("Raw archive changed from reviewed evidence")
        inventory = inspect_archive(archive,name,version)
        if not inventory["signature_entry_present"]:
            raise RuntimeError("Signature entry missing")
        output = run(root,env,dotnet,["nuget","verify",archive,"--all","--verbosity","detailed","--configfile",config],
                     deadline,result,"verify:"+key,90)
        hashes = verifier_hashes(output)
        validate_verifier_hashes(hashes,content)
        item["verifier_content_hashes"] = hashes
        docs, executables = asset_inventory(archive)
        total_assets += sum(x["bytes"] for x in docs)
        if total_assets>MAX_ASSET_TOTAL:
            raise RuntimeError("Aggregate build asset text exceeds review bound")
        item["build_documents"] = docs
        item["build_executable_assets"] = executables
        item["status"] = "VERIFIED_FOR_STATIC_REVIEW"
        total, archives = observed_sizes(root)
        result["peak_observed_temporary_bytes"] = max(result["peak_observed_temporary_bytes"],total)
        result["peak_observed_archive_bytes"] = max(result["peak_observed_archive_bytes"],archives)
        if total>MAX_DISK or archives>MAX_ARCHIVES:
            raise RuntimeError("Observed storage limit exceeded")
    result["build_document_bytes"] = total_assets
    result["status"] = "REVIEW_REQUIRED"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test",action="store_true")
    args = parser.parse_args()
    if args.self_test:
        print(json.dumps(self_test(),indent=2))
        return 0
    receipt = {"scope":"P0.07 stage A locked-input acquisition and static build-asset review; no restore/build/runtime",
               "started_utc":utc(),"status":"FAIL","source_sha256":digest(Path(__file__)),
               "lock_sha256":digest(LOCK),"fixture_sha256":digest(FIXTURE),
               "helper_sha256":digest(HERE/"database_restore_probe.py"),
               "recovery_helper_sha256":digest(HERE/"database_sqlite_recovery_probe.py"),
               "inspector_sha256":digest(INSPECTOR),"pins_sha256":digest(PINS),
               "packages":[],"commands":[],"downloaded_bytes":0,
               "peak_observed_temporary_bytes":0,"peak_observed_archive_bytes":0,
               "staging_id":None,"retained":False}
    root = None
    try:
        if sys.platform!="win32":
            raise RuntimeError("Windows required")
        receipt["administrator"] = bool(ctypes.windll.shell32.IsUserAnAdmin())
        if receipt["administrator"]:
            receipt["privilege_warning"] = "Static acquisition/verification only; prior restore-only privilege exception does not authorise elevated build/runtime."
            print("WARNING: "+receipt["privilege_warning"],file=sys.stderr,flush=True)
        receipt["self_test"] = self_test()
        dotnet = shutil.which("dotnet.exe")
        if not dotnet:
            raise RuntimeError("Existing SDK missing")
        if shutil.disk_usage(tempfile.gettempdir()).free<2*1024**3:
            raise RuntimeError("Less than 2 GiB free temporary disk")
        root = Path(tempfile.mkdtemp(prefix="lapioche-sqlite-p07-"))
        receipt["staging_id"] = root.name
        prepare(root,dotnet,receipt)
        # Retain only the verified feed and lock for the next reviewed stage.
        for child in root.iterdir():
            if child.name in {"feed","packages.lock.json"}:
                continue
            if child.is_dir():
                shutil.rmtree(child)
            else:
                child.unlink()
        receipt["retained"] = True
    except Exception as e:
        receipt["status"] = "FAIL"
        receipt["error_type"] = type(e).__name__
        receipt["error"] = redact(str(e),root) if root and isinstance(e,RuntimeError) else (
            str(e) if isinstance(e,RuntimeError) else "Unexpected failure; inspect recorded stage")
        if root:
            try:
                shutil.rmtree(root)
                receipt["temporary_cleanup"] = True
            except Exception:
                receipt["temporary_cleanup"] = False
    receipt["finished_utc"] = utc()
    print(json.dumps(receipt,indent=2,ensure_ascii=True))
    return 0 if receipt["status"]=="REVIEW_REQUIRED" and receipt["retained"] else 1

if __name__ == "__main__":
    raise SystemExit("D128_METADATA_ONLY: inherited runner disabled")

if __name__=="__main__":
    sys.exit(main())
