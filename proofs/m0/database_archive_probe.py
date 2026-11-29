"""P0-B: seven exact archives, static inspection only. No restore or execution."""
import base64
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime, timezone
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
PINS = HERE / "database_candidate_pins.json"
EXPECTED = {
    "Microsoft.EntityFrameworkCore": ("10.0.15", "Mdz83qbhBlsHidzLGR9Yn4fti3mR5BYmo7DnIrfVK/bZ8fvXxExQ1Ohn/LQjtfQZsXGtMHtADlj3NKZtW8Xeaw=="),
    "Microsoft.EntityFrameworkCore.Relational": ("10.0.15", "ZwyzheFgjM/FJuPJePTaS3OeX36qe1nZRRInQEKvMF0kfdpi+WGs6Gh51bw9yCBHzl2iRmzXmzBuYurYw3dfJw=="),
    "Npgsql.EntityFrameworkCore.PostgreSQL": ("10.0.4", "rx01+RDGDH9Pr51PoAYx95xZlWPcQvgQYRuKKtOKBjZPhl+9Ey5+irHyh8FCoXOQ4rCP9zB5bqA6ecrHMDqEXw=="),
    "Microsoft.EntityFrameworkCore.Sqlite.Core": ("10.0.15", "3sYUy+3YNo85uqP1w/yZ3tZtSCgToPAR6aBYqZDuDdoRprXxbqXiO08Llcu7ZwJ5FDL9gtyeSCRLIbkE1Bt3WA=="),
    "SQLitePCLRaw.bundle_e_sqlite3": ("3.0.5", "EvmAAUwl8MPiDHszFBiTP8hMdjW2VZfOqwnCDqAMBVBDyGa++GFOprw416SE2P8znUOHu+dgvIkvTicCzSOrLw=="),
    "SQLite": ("3.54.1", "rXvPt6zM1qg3cdynrl/X+Bz7Idgpe4TL/v65t3XfcsQ1ZaktBxhJAJEWEj0C+j5NO75F49PGegoSM0c5xqyRDg=="),
    "Microsoft.AspNetCore.Identity.EntityFrameworkCore": ("10.0.15", "1sPd+vja6FAden0wA3EVn8X4gCqXGLxYgIQu8ixhTjYCyYXLGjZC8d3GnPHqQeSFtlFrlws33+u5RYFmA9I0mw=="),
}
MAX_TOTAL = 100 * 1024 * 1024
MAX_SINGLE = 64 * 1024 * 1024
MAX_UNPACKED = 512 * 1024 * 1024

def utc():
    return datetime.now(timezone.utc).isoformat()

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise RuntimeError("Unexpected redirect; no alternate host accepted.")

def expected_url(name, version):
    n = name.lower()
    return "https://api.nuget.org/v3-flatcontainer/" + n + "/" + version + "/" + n + "." + version + ".nupkg"

def download(url, path, budget):
    u = urlsplit(url)
    if u.scheme != "https" or u.netloc != "api.nuget.org" or u.query or u.fragment:
        raise RuntimeError("Unreviewed source")
    cap = min(MAX_SINGLE, budget)
    if cap <= 0:
        raise RuntimeError("Aggregate download bound exceeded")
    total = 0
    digest = hashlib.sha512()
    started = time.monotonic()
    with build_opener(NoRedirect()).open(Request(url, headers={"Accept-Encoding":"identity"}), timeout=20) as response:
        if response.geturl() != url:
            raise RuntimeError("Unexpected final URL")
        length = response.headers.get("Content-Length")
        if length and int(length) > cap:
            raise RuntimeError("Archive exceeds size bound")
        with path.open("xb") as out:
            while True:
                if time.monotonic() - started > 120:
                    raise RuntimeError("Download deadline exceeded")
                chunk = response.read(min(65536, cap-total+1))
                if not chunk:
                    break
                total += len(chunk)
                if total > cap:
                    raise RuntimeError("Archive exceeds size bound")
                digest.update(chunk)
                out.write(chunk)
    if length and total != int(length):
        raise RuntimeError("Incomplete download")
    return total, base64.b64encode(digest.digest()).decode("ascii")

def inspect_archive(path, name, version):
    with zipfile.ZipFile(path) as z:
        infos = z.infolist()
        if not infos or len(infos)>5000 or sum(x.file_size for x in infos)>MAX_UNPACKED:
            raise RuntimeError("Archive layout exceeds inspection bounds")
        names = [x.filename for x in infos]
        if len({n.casefold() for n in names}) != len(names):
            raise RuntimeError("Duplicate archive entry")
        for n in names:
            p = PurePosixPath(n)
            if p.is_absolute() or ".." in p.parts or "\\" in n or ":" in n:
                raise RuntimeError("Unexpected archive path")
        by_name = {x.filename:x for x in infos}
        def small(n, cap=131072):
            if by_name[n].file_size > cap:
                raise RuntimeError("Inspection document exceeds bound: " + n)
            return z.read(n)
        specs = [n for n in names if n.lower().endswith(".nuspec") and "/" not in n]
        if len(specs)!=1:
            raise RuntimeError("Expected one root nuspec")
        raw = small(specs[0])
        if b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
            raise RuntimeError("Unexpected XML declaration")
        root = ET.fromstring(raw)
        def tag(x):
            return x.tag.rsplit("}",1)[-1]
        metadata = next((e for e in root if tag(e)=="metadata"),None)
        if metadata is None:
            raise RuntimeError("Missing nuspec metadata")
        def field(key):
            return next((e for e in metadata if tag(e)==key),None)
        def value(key):
            e=field(key)
            return (e.text or "").strip() if e is not None else None
        if (value("id") or "").casefold()!=name.casefold() or value("version")!=version:
            raise RuntimeError("Package identity mismatch")
        lic=field("license")
        licence={"type":lic.get("type"),"value":(lic.text or "").strip()} if lic is not None else None
        docs=[]
        wanted=set(n for n in names if not n.endswith("/") and
                   re.search(r"(licen[cs]e|copying|notice|copyright|third.party)",PurePosixPath(n).name,re.I))
        if licence and licence["type"]=="file":
            if licence["value"] not in by_name:
                raise RuntimeError("Declared licence file missing")
            wanted.add(licence["value"])
        if len(wanted)>40:
            raise RuntimeError("Too many licence/notice entries")
        for n in sorted(wanted):
            info=by_name[n]
            doc={"path":n,"bytes":info.file_size}
            if info.file_size<=131072:
                b=small(n)
                doc["sha256"]=hashlib.sha256(b).hexdigest()
                try:
                    doc["text"]=b.decode("utf-8-sig")
                except UnicodeDecodeError:
                    doc["review_required"]="Non UTF-8 licence or notice; inspect separately"
            else:
                doc["review_required"]="Licence or notice exceeds text inspection bound"
            docs.append(doc)
        native=[]
        for n in names:
            if "/native/" not in n.lower() or n.endswith("/"):
                continue
            item={"path":n,"bytes":by_name[n].file_size}
            if n.lower().endswith(".dll") and "win" in n.lower():
                with z.open(n) as f:
                    b=f.read(65536)
                if len(b)>=64 and b[:2]==b"MZ":
                    off=struct.unpack_from("<I",b,60)[0]
                    if off+6<=len(b) and b[off:off+4]==b"PE\0\0":
                        machine=struct.unpack_from("<H",b,off+4)[0]
                        item["pe_machine"]=hex(machine)
                        item["architecture"]={0x8664:"x64",0x14c:"x86",0xaa64:"arm64"}.get(machine,"unknown")
            native.append(item)
        if len(native)>300:
            raise RuntimeError("Native inventory exceeds bound")
        return {"nuspec_identity":{"id":value("id"),"version":value("version")},
                "authors":value("authors"),"license":licence,"licenseUrl":value("licenseUrl"),
                "requires_license_acceptance":value("requireLicenseAcceptance"),
                "licence_and_notice_files":docs,"native_assets":native,
                "signature_entry_present":".signature.p7s" in names,
                "build_assets":[n for n in names if n.lower().startswith(("build/","buildtransitive/","buildmultitargeting/","analyzers/","tools/"))],
                "entries":len(infos)}

def main():
    receipt={"scope":"P0-B static inspection of seven pinned nupkg archives only; no restore or package execution",
             "started_utc":utc(),"source_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
             "pins_sha256":hashlib.sha256(PINS.read_bytes()).hexdigest(),"packages":[],"status":"FAIL",
             "download_limit_bytes":MAX_TOTAL}
    root=None
    try:
        if sys.platform!="win32":
            raise RuntimeError("Expected owner Windows")
        pins=json.loads(PINS.read_bytes())["packages"]
        if len(pins)!=7 or {p["id"]:(p["version"],p["metadata_package_sha512"]) for p in pins}!=EXPECTED:
            raise RuntimeError("Frozen pins mismatch")
        if any(p["official_content_url"]!=expected_url(p["id"],p["version"]) for p in pins):
            raise RuntimeError("Frozen URL mismatch")
        dotnet=shutil.which("dotnet.exe")
        if not dotnet:
            raise RuntimeError("Existing .NET SDK missing")
        with tempfile.TemporaryDirectory(prefix="lapioche-nupkg-review-") as tmp:
            root=Path(tmp)
            env={k:v for k,v in os.environ.items() if not k.lower().startswith(("nuget_","dotnet_","aspnetcore_"))}
            env.update(DOTNET_CLI_HOME=str(root/"cli"),DOTNET_CLI_TELEMETRY_OPTOUT="1",
                       DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1",DOTNET_GENERATE_ASPNET_CERTIFICATE="false",
                       DOTNET_CLI_UI_LANGUAGE="en-US",NUGET_PACKAGES=str(root/"packages"))
            config=root/"NuGet.Config"
            config.write_text('<?xml version="1.0" encoding="utf-8"?><configuration><packageSources><clear /></packageSources></configuration>',encoding="utf-8")
            p=subprocess.run([dotnet,"--version"],cwd=root,env=env,capture_output=True,text=True,timeout=30)
            receipt["sdk"]=p.stdout.strip()
            if p.returncode or receipt["sdk"]!="10.0.404":
                raise RuntimeError("Reviewed SDK version changed")
            total=0
            for pin in pins:
                name,version=pin["id"],pin["version"]
                item={"id":name,"version":version,"status":"FAIL"}
                receipt["packages"].append(item)
                print("Inspecting "+name+" "+version,file=sys.stderr,flush=True)
                path=root/(name.lower()+"."+version+".nupkg")
                count,raw_hash=download(pin["official_content_url"],path,MAX_TOTAL-total)
                total+=count
                receipt["downloaded_bytes"]=total
                item.update(bytes=count,raw_archive_sha512=raw_hash,
                            catalog_sha512=pin["metadata_package_sha512"],
                            raw_hash_matches_catalog=raw_hash==pin["metadata_package_sha512"])
                # Only read the signed archive via installed verifier and Python ZIP reader.
                v=subprocess.run([dotnet,"nuget","verify",str(path),"--all","--verbosity","detailed","--configfile",str(config)],
                    cwd=root,env=env,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=120)
                output=(v.stdout+"\n"+v.stderr).replace(str(root),"<temporary>").replace(str(Path.home()),"<home>")
                item["signature_verification"]={"exit_code":v.returncode,"output":output[-16000:]}
                hashes=re.findall(r"(?im)content hash\s*:\s*([A-Za-z0-9+/]{86}==)",output)
                item["reported_content_hashes"]=list(dict.fromkeys(hashes))
                item["content_hash_matches_catalog"]=pin["metadata_package_sha512"] in hashes
                if v.returncode!=0:
                    raise RuntimeError("Signature verification failed: "+name)
                if not item["raw_hash_matches_catalog"] and not item["content_hash_matches_catalog"]:
                    raise RuntimeError("Catalog hash could not be reconciled: "+name)
                item["archive"]=inspect_archive(path,name,version)
                if not item["archive"]["signature_entry_present"]:
                    raise RuntimeError("Signature entry missing: "+name)
                # A successful static inspection is NOT licence acceptance.
                item["status"]="INSPECTED_REVIEW_REQUIRED"
                path.unlink()
            receipt["status"]="REVIEW_REQUIRED"
        receipt["temporary_cleanup"]=True
    except Exception as e:
        receipt["status"]="FAIL"
        receipt["error_type"]=type(e).__name__
        receipt["error"]=str(e) if isinstance(e,RuntimeError) else "Download, verification or archive inspection failed; inspect recorded stage."
    receipt["finished_utc"]=utc()
    print(json.dumps(receipt,indent=2,ensure_ascii=True))
    return 0 if receipt["status"]=="REVIEW_REQUIRED" else 1

if __name__ == "__main__":
    raise SystemExit("D128_METADATA_ONLY: inherited runner disabled")

if __name__=="__main__":
    sys.exit(main())
