"""P0-B B1: read-only target inventory and public NuGet metadata.
No restore, package download, database connection, service change or installation.
"""
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
from datetime import datetime, timezone
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

PINS = {
    "Microsoft.EntityFrameworkCore": "10.0.15",
    "Microsoft.EntityFrameworkCore.Relational": "10.0.15",
    "Npgsql.EntityFrameworkCore.PostgreSQL": "10.0.4",
    "Microsoft.EntityFrameworkCore.Sqlite.Core": "10.0.15",
    "SQLitePCLRaw.bundle_e_sqlite3": "3.0.5",
    "SQLite": "3.54.1",
    "Microsoft.AspNetCore.Identity.EntityFrameworkCore": "10.0.15",
}
def utc():
    return datetime.now(timezone.utc).isoformat()

def get_json(url):
    p = urlsplit(url)
    if p.scheme != "https" or p.netloc != "api.nuget.org" or p.query or p.fragment:
        raise RuntimeError("Unreviewed metadata host")
    with urlopen(Request(url, headers={"Accept":"application/json","Accept-Encoding":"gzip"}), timeout=15) as response:
        final = urlsplit(response.geturl())
        if final.scheme != "https" or final.netloc != "api.nuget.org":
            raise RuntimeError("Unexpected metadata redirect")
        raw = response.read(2097153)
        if len(raw) > 2097152:
            raise RuntimeError("Metadata response too large")
        if response.headers.get("Content-Encoding","").lower() == "gzip":
            raw = gzip.decompress(raw)
        if len(raw) > 2097152:
            raise RuntimeError("Metadata response too large")
        return json.loads(raw)

def main():
    receipt = {"scope":"P0-B B1 read-only inventory and exact candidate NuGet metadata; no acquisition",
               "started_utc":utc(),"source_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               "status":"PARTIAL","packages":[]}
    if sys.platform != "win32":
        receipt["error"]="Expected owner Windows"
        print(json.dumps(receipt,indent=2))
        return 1
    tools = ("psql.exe","postgres.exe","initdb.exe","pg_ctl.exe","pg_dump.exe","pg_restore.exe","sqlite3.exe","dotnet.exe")
    receipt["inventory"]={"python_sqlite_version":sqlite3.sqlite_version,
                           "path_detected":{x:bool(shutil.which(x)) for x in tools},
                           "postgres_program_files_versions":[]}
    for key in ("ProgramFiles","ProgramFiles(x86)"):
        parent=os.environ.get(key)
        if not parent:
            continue
        base=Path(parent)/"PostgreSQL"
        try:
            if base.is_dir():
                for p in base.iterdir():
                    if p.is_dir() and re.fullmatch(r"\d+(?:\.\d+)?",p.name):
                        receipt["inventory"]["postgres_program_files_versions"].append(
                            {"version_directory":p.name,"server_binary_present":(p/"bin"/"postgres.exe").is_file()})
        except OSError:
            receipt["inventory"]["program_files_probe_error"]=True
    try:
        cmd=shutil.which("powershell.exe")
        if not cmd:
            raise RuntimeError("PowerShell not detected")
        p=subprocess.run([cmd,"-NoProfile","-NonInteractive","-Command",
            "$s = @(Get-Service -Name 'postgresql*' -ErrorAction SilentlyContinue | ForEach-Object { [pscustomobject]@{status=$_.Status.ToString()} }); ConvertTo-Json -InputObject $s -Compress"],
            capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=15)
        if p.returncode:
            raise RuntimeError("Service query failed")
        receipt["inventory"]["postgres_service_statuses"]=json.loads(p.stdout.strip())
    except Exception as e:
        receipt["inventory"]["service_probe_error"]=type(e).__name__
    for name, version in PINS.items():
        item={"id":name,"requested_version":version}
        try:
            url="https://api.nuget.org/v3/registration5-gz-semver2/"+name.lower()+"/"+version+".json"
            leaf=get_json(url)
            catalog=leaf.get("catalogEntry")
            detail=get_json(catalog) if isinstance(catalog,str) else catalog
            if not isinstance(detail,dict) or detail.get("id","").lower()!=name.lower() or detail.get("version")!=version:
                raise RuntimeError("Metadata identity mismatch")
            item["status"]="PASS"
            item["registration_url"]=url
            item["listed"]=leaf.get("listed",detail.get("listed"))
            item["metadata"]={k:detail[k] for k in ("id","version","licenseExpression","licenseUrl",
                "dependencyGroups","requireLicenseAcceptance","published","deprecation","vulnerabilities",
                "packageHash","packageHashAlgorithm") if k in detail}
            item["package_content"]=leaf.get("packageContent",detail.get("packageContent"))
        except Exception as e:
            item["status"]="FAIL"
            item["error_type"]=type(e).__name__
            if hasattr(e,"code") and isinstance(e.code,int):
                item["http_status"]=e.code
        receipt["packages"].append(item)
    if all(p["status"]=="PASS" for p in receipt["packages"]):
        receipt["status"]="PASS_METADATA_ONLY"
    receipt["finished_utc"]=utc()
    print(json.dumps(receipt,indent=2,ensure_ascii=True))
    return 0 if receipt["status"]=="PASS_METADATA_ONLY" else 1

if __name__ == "__main__":
    raise SystemExit("D128_METADATA_ONLY: inherited runner disabled")

if __name__=="__main__":
    sys.exit(main())
