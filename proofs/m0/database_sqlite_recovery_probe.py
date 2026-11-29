"""P0-B: only five missing SQLite selected-graph static inspections. Never restore."""
import argparse
import ctypes
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
from database_restore_probe import (
    HERE, PINS, INSPECTOR, SDK, MAX_DISK, MAX_ARCHIVES, PROFILE_SECONDS,
    utc, digest, validated_pins, bounded_json, lock_inventory, clean_env,
    configuration, run, observed_sizes, redact, verifier_hashes,
    validate_verifier_hashes,
)
from database_archive_probe import download, expected_url, inspect_archive

LOCK = HERE / "sqlite_restore_observed_lock.json"
EXPECTED = {
    "microsoft.aspnetcore.identity.entityframeworkcore/10.0.15": "vazYMsviWu/+efWfWiD95ZHZZ/SUf10MAfWeJ8ADK8oa5SjLO41NE7ii0eVQhHqWBBXh4s0zMQor2F8J25Oh5g==",
    "microsoft.entityframeworkcore/10.0.15": "cp0ocqFrk6SXPy5xAI4gf2RlTk7jO4LcybDGWKp5F5zjPKyn2fEulElXIrCWreQFe8/4u01xoVhscrabhOOnhw==",
    "microsoft.entityframeworkcore.relational/10.0.15": "8rEj7IN4+cW1fXkENqCsHeqDrty3izIvWIw6YlXA3sYLPpie1S1MMAWrF3/QjPSI9AWL3sXT6tQqBeNeX6QWEw==",
    "microsoft.entityframeworkcore.sqlite.core/10.0.15": "+StxCQ7r+6JOt37kltnnJo07Ik7KZEPYCNRWgOM0x2Cy4fKYaE8kB3YOwJF//4uIXZdkzvNgtE+6V6HsLZcQMQ==",
    "sqlite/3.54.1": "PVpXeQFwnsQ1vXFEiZR3JYYdzmsPLtxObig62uHVfeVOVX8hAemTpr3bRC1n+eVvrohV2BQ/fuQpXaj59uVnHw==",
    "sqlitepclraw.bundle_e_sqlite3/3.0.5": "SW8iASIyWMrLzqabUHYQRvALhvD4ylSBsj4PgEVGwc36kQjc9xT5kSV/XQ9rU7nIpBWD+LPyX3Hlw5FzyUzGeQ==",
    "microsoft.data.sqlite.core/10.0.15": "mjDz/zleAF78J1KRN9FludN2bzbsMWoXYSLVcawADle7RBhZYpFZYivGRvbvlH/RtXT/gjO0yhG99tzdFiET+A==",
    "microsoft.entityframeworkcore.abstractions/10.0.15": "aLHlTnngp1CcWF5gWbqNwcfROjINCaQVKoySCFpl8O/EQaCdvtW+miv9KoSpKDtWIN+W7lZ8yr4KnbK3hp9oYQ==",
    "microsoft.entityframeworkcore.analyzers/10.0.15": "13C007jEmO1JVsoJ+Vvn0AzOaR5bpGsDsaOB9nQt6denQR8hmv1eWmQ0qGarvz+1Zu5b511uF74A90BQigdYHA==",
    "microsoft.extensions.dependencymodel/10.0.15": "087ome/PndkacsUGmB6OoTyhQ3UwoSRqv9odKbvdD4h3o6TqSIVIK/v1WaNKZ/oiMUVuMcV0l2yXdt55RHRxGw==",
    "sqlitepclraw.config.e_sqlite3/3.0.5": "aSk8WE5tF2MybESMgtZAEyMVCAWA0nBqOMc48HFoa9UoSdtm3goDXVzNRnefeKIwE6bV9NaNXptn1F9ReMQI0Q==",
    "sqlitepclraw.core/3.0.5": "k81AYXXRCw3Zj8rOhyBoCsx/U97KYDFI2CSKr/ijl5BwpsW/hX/4kBiDmerFaoust8nxBwa0IHQFw8MmSHRtnQ==",
    "sqlitepclraw.provider.e_sqlite3/3.0.5": "um8YSWduhhuskTG2bHfZrBqMNQOydfU8pcseT+cu5RivOGyoUbCrGXxgoRNTmRYw2VbMWnEZVVFcneZT/5dsBg=="
}
REUSED = {
    "microsoft.aspnetcore.identity.entityframeworkcore/10.0.15": {
        "content": "vazYMsviWu/+efWfWiD95ZHZZ/SUf10MAfWeJ8ADK8oa5SjLO41NE7ii0eVQhHqWBBXh4s0zMQor2F8J25Oh5g==",
        "raw": "1sPd+vja6FAden0wA3EVn8X4gCqXGLxYgIQu8ixhTjYCyYXLGjZC8d3GnPHqQeSFtlFrlws33+u5RYFmA9I0mw==",
        "origin": "direct archive report"
    },
    "microsoft.entityframeworkcore/10.0.15": {
        "content": "cp0ocqFrk6SXPy5xAI4gf2RlTk7jO4LcybDGWKp5F5zjPKyn2fEulElXIrCWreQFe8/4u01xoVhscrabhOOnhw==",
        "raw": "Mdz83qbhBlsHidzLGR9Yn4fti3mR5BYmo7DnIrfVK/bZ8fvXxExQ1Ohn/LQjtfQZsXGtMHtADlj3NKZtW8Xeaw==",
        "origin": "direct archive report"
    },
    "microsoft.entityframeworkcore.relational/10.0.15": {
        "content": "8rEj7IN4+cW1fXkENqCsHeqDrty3izIvWIw6YlXA3sYLPpie1S1MMAWrF3/QjPSI9AWL3sXT6tQqBeNeX6QWEw==",
        "raw": "ZwyzheFgjM/FJuPJePTaS3OeX36qe1nZRRInQEKvMF0kfdpi+WGs6Gh51bw9yCBHzl2iRmzXmzBuYurYw3dfJw==",
        "origin": "direct archive report"
    },
    "microsoft.entityframeworkcore.sqlite.core/10.0.15": {
        "content": "+StxCQ7r+6JOt37kltnnJo07Ik7KZEPYCNRWgOM0x2Cy4fKYaE8kB3YOwJF//4uIXZdkzvNgtE+6V6HsLZcQMQ==",
        "raw": "3sYUy+3YNo85uqP1w/yZ3tZtSCgToPAR6aBYqZDuDdoRprXxbqXiO08Llcu7ZwJ5FDL9gtyeSCRLIbkE1Bt3WA==",
        "origin": "direct archive report"
    },
    "sqlite/3.54.1": {
        "content": "PVpXeQFwnsQ1vXFEiZR3JYYdzmsPLtxObig62uHVfeVOVX8hAemTpr3bRC1n+eVvrohV2BQ/fuQpXaj59uVnHw==",
        "raw": "rXvPt6zM1qg3cdynrl/X+Bz7Idgpe4TL/v65t3XfcsQ1ZaktBxhJAJEWEj0C+j5NO75F49PGegoSM0c5xqyRDg==",
        "origin": "direct archive report"
    },
    "sqlitepclraw.bundle_e_sqlite3/3.0.5": {
        "content": "SW8iASIyWMrLzqabUHYQRvALhvD4ylSBsj4PgEVGwc36kQjc9xT5kSV/XQ9rU7nIpBWD+LPyX3Hlw5FzyUzGeQ==",
        "raw": "EvmAAUwl8MPiDHszFBiTP8hMdjW2VZfOqwnCDqAMBVBDyGa++GFOprw416SE2P8znUOHu+dgvIkvTicCzSOrLw==",
        "origin": "direct archive report"
    },
    "microsoft.entityframeworkcore.abstractions/10.0.15": {
        "content": "aLHlTnngp1CcWF5gWbqNwcfROjINCaQVKoySCFpl8O/EQaCdvtW+miv9KoSpKDtWIN+W7lZ8yr4KnbK3hp9oYQ==",
        "raw": "oRyWy9Ei2lvt5IILzYbzLrP4xAn6p5GCs3M+bC8l/D4MkxxtUw8+Y6xt9neNW47dAXBT+QRPc+nXDvTm1YlJPA==",
        "origin": "PostgreSQL recovery receipt"
    },
    "microsoft.entityframeworkcore.analyzers/10.0.15": {
        "content": "13C007jEmO1JVsoJ+Vvn0AzOaR5bpGsDsaOB9nQt6denQR8hmv1eWmQ0qGarvz+1Zu5b511uF74A90BQigdYHA==",
        "raw": "R4O1gQkeRva4PBso1KutuZkj6nD++72xFG5xBCJpCjcZiMLrrp+PCdh//2W3VE+oj1XhS8BVU5taQEmWUEynWw==",
        "origin": "PostgreSQL recovery receipt"
    }
}
MISSING = {
    "microsoft.data.sqlite.core/10.0.15",
    "microsoft.extensions.dependencymodel/10.0.15",
    "sqlitepclraw.config.e_sqlite3/3.0.5",
    "sqlitepclraw.core/3.0.5",
    "sqlitepclraw.provider.e_sqlite3/3.0.5",
}
PREVIOUS_RECEIPT = "7b62d3214a7951d1f27a8903461ec797f6132d7d9a6b875edf11586ecbf59791"
UNSELECTED = {"id":"sqlitepclraw.core","version":"2.1.13",
              "content_sha512":"2joofoinuHBFs0nMX3nKuXgxpXryRkCOdM2Ua6HBqQLLy6IW+5f28ZI+HAvMyF8vG7XfNz/lwfBfE6V4juru8Q==",
              "status":"OBSERVED_ACQUIRED_NOT_SELECTED_NOT_REACQUIRED"}

def checked_graph():
    pins = validated_pins()
    lock = bounded_json(LOCK)
    rows = lock_inventory(lock,"sqlite")
    actual = {name+"/"+version:h for (name,version),h in rows.items()}
    if actual != EXPECTED or set(actual)-set(REUSED) != MISSING:
        raise RuntimeError("Recovered SQLite graph mismatch")
    if len(REUSED)!=8 or len(MISSING)!=5 or set(REUSED)&MISSING:
        raise RuntimeError("Unexpected reuse or missing set")
    if UNSELECTED["id"]+"/"+UNSELECTED["version"] in actual:
        raise RuntimeError("Unselected version unexpectedly in resolved graph")
    for key, evidence in REUSED.items():
        if actual[key] != evidence["content"]:
            raise RuntimeError("Prior signed content hash mismatch")
        name, version = key.split("/")
        if name in pins and (version!=pins[name]["version"] or evidence["raw"]!=pins[name]["metadata_package_sha512"]):
            raise RuntimeError("Prior direct archive hash mismatch")
    return lock, rows

def self_test():
    _, rows = checked_graph()
    assert len(rows)==13
    assert len([key for key in rows if key[0]=="sqlitepclraw.core"])==1
    assert ("sqlitepclraw.core","3.0.5") in rows
    return {"status":"PASS_SOURCE_SELF_TEST_ONLY","selected":13,"reuse":8,"missing":5,
            "unselected":1,"restore_commands":0}

def inspect_missing(root, dotnet, result):
    deadline = time.monotonic()+PROFILE_SECONDS
    env = clean_env(root)
    config = root/"NuGet.Config"
    config.write_text(configuration(),encoding="utf-8")
    (root/"global.json").write_text(json.dumps({"sdk":{"version":SDK,"rollForward":"disable"}}),encoding="utf-8")
    result["config_xml"] = configuration()
    result["sdk"] = run(root,env,dotnet,["--version"],deadline,result,"sdk_version",30).strip()
    if result["sdk"] != SDK:
        raise RuntimeError("Reviewed SDK changed")
    result["downloaded_bytes"] = 0
    result["lockfile"], rows = checked_graph()
    for (name,version), content in sorted(rows.items()):
        key = name+"/"+version
        item = {"id":name,"version":version,"lock_content_sha512":content,"status":"REVIEW_REQUIRED"}
        result["packages"].append(item)
        if key in REUSED:
            item.update(status="REUSED_PRIOR_STATIC_EVIDENCE",raw_archive_sha512=REUSED[key]["raw"],
                        evidence=REUSED[key]["origin"])
            continue
        if deadline-time.monotonic()<140:
            raise RuntimeError("Insufficient profile time for bounded archive inspection")
        archive = root/(name+"."+version+".nupkg")
        item["official_content_url"] = expected_url(name,version)
        print("Inspecting "+key,file=sys.stderr,flush=True)
        count, raw = download(item["official_content_url"],archive,MAX_ARCHIVES-result["downloaded_bytes"])
        result["downloaded_bytes"] += count
        item.update(bytes=count,raw_archive_sha512=raw)
        total, archives = observed_sizes(root)
        result["peak_observed_temporary_bytes"] = max(result["peak_observed_temporary_bytes"],total)
        result["peak_observed_archive_bytes"] = max(result["peak_observed_archive_bytes"],archives)
        if total>MAX_DISK or archives>MAX_ARCHIVES or time.monotonic()>=deadline:
            raise RuntimeError("Recovery storage or time bound exceeded")
        output = run(root,env,dotnet,["nuget","verify",archive,"--all","--verbosity","detailed","--configfile",config],
                     deadline,result,"verify:"+key,90)
        item["verifier_content_hashes"] = verifier_hashes(output)
        validate_verifier_hashes(item["verifier_content_hashes"],content)
        item["archive"] = inspect_archive(archive,name,version)
        if not item["archive"]["signature_entry_present"]:
            raise RuntimeError("Signature entry missing")
        item["status"] = "INSPECTED_REVIEW_REQUIRED"
        archive.unlink()
    result["status"] = "REVIEW_REQUIRED"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test",action="store_true")
    opts = parser.parse_args()
    if opts.self_test:
        print(json.dumps(self_test(),indent=2))
        return 0
    result = {"profile":"sqlite","mode":"RECOVER_STATIC_ONLY_NO_RESTORE",
              "status":"FAIL","packages":[],"commands":[],"peak_observed_temporary_bytes":0,
              "peak_observed_archive_bytes":0}
    receipt = {"scope":"P0-B B1 SQLite selected-graph static recovery only; no restore or build/runtime",
               "status":"FAIL","started_utc":utc(),"previous_receipt_sha256":PREVIOUS_RECEIPT,
               "source_sha256":digest(Path(__file__)),"helper_sha256":digest(HERE/"database_restore_probe.py"),
               "inspector_sha256":digest(INSPECTOR),"pins_sha256":digest(PINS),"lock_sha256":digest(LOCK),
               "postgresql":"REUSED_COMPLETE_STATIC_AND_RESTORE_EVIDENCE_NO_REPEAT",
               "unselected_archive":UNSELECTED,"profiles":[result]}
    try:
        if sys.platform!="win32":
            raise RuntimeError("Windows required")
        receipt["administrator"] = bool(ctypes.windll.shell32.IsUserAnAdmin())
        receipt["privilege_warning"] = None
        if receipt["administrator"]:
            receipt["privilege_warning"] = "Owner-approved elevated P0-B restore-only proof recovery; higher potential impact."
            print("WARNING: "+receipt["privilege_warning"],file=sys.stderr,flush=True)
        receipt["self_test"] = self_test()
        dotnet = shutil.which("dotnet.exe")
        if not dotnet:
            raise RuntimeError("Existing .NET SDK not found")
        if shutil.disk_usage(tempfile.gettempdir()).free<2*1024**3:
            raise RuntimeError("Less than 2 GiB temporary disk headroom")
        with tempfile.TemporaryDirectory(prefix="lapioche-sqlite-recovery-") as tmp:
            root = Path(tmp)
            try:
                inspect_missing(root,dotnet,result)
            except Exception as e:
                result["status"] = "FAIL"
                result["error"] = redact(str(e),root) if isinstance(e,RuntimeError) else type(e).__name__
        result["temporary_cleanup"] = True
        if result["status"] != "REVIEW_REQUIRED":
            raise RuntimeError("SQLite static recovery failed; preserve receipt")
        receipt["status"] = "REVIEW_REQUIRED"
    except Exception as e:
        receipt["error_type"] = type(e).__name__
        receipt["error"] = str(e) if isinstance(e,RuntimeError) else "Unexpected failure; inspect recorded stage"
    receipt["finished_utc"] = utc()
    print(json.dumps(receipt,indent=2,ensure_ascii=True))
    return 0 if receipt["status"]=="REVIEW_REQUIRED" else 1

if __name__ == "__main__":
    raise SystemExit("D128_METADATA_ONLY: inherited runner disabled")

if __name__=="__main__":
    sys.exit(main())
