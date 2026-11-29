"""P0-B B1: isolated restore-only dependency graph and audit; no build or runtime."""
import argparse
import base64
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

sys.dont_write_bytecode = True
from database_archive_probe import EXPECTED, inspect_archive, expected_url, download

HERE = Path(__file__).resolve().parent
PINS = HERE / "database_candidate_pins.json"
INSPECTOR = HERE / "database_archive_probe.py"
RECOVERED_LOCK = HERE / "postgresql_restore_observed_lock.json"
# Exact lock content hashes from the reconciled owner receipt, not raw archive hashes.
RECOVERED_CONTENT = {
    "microsoft.aspnetcore.identity.entityframeworkcore/10.0.15": "vazYMsviWu/+efWfWiD95ZHZZ/SUf10MAfWeJ8ADK8oa5SjLO41NE7ii0eVQhHqWBBXh4s0zMQor2F8J25Oh5g==",
    "microsoft.entityframeworkcore/10.0.15": "cp0ocqFrk6SXPy5xAI4gf2RlTk7jO4LcybDGWKp5F5zjPKyn2fEulElXIrCWreQFe8/4u01xoVhscrabhOOnhw==",
    "microsoft.entityframeworkcore.relational/10.0.15": "8rEj7IN4+cW1fXkENqCsHeqDrty3izIvWIw6YlXA3sYLPpie1S1MMAWrF3/QjPSI9AWL3sXT6tQqBeNeX6QWEw==",
    "npgsql.entityframeworkcore.postgresql/10.0.4": "KRFbmHOn260bgSSQTKZsKtvEFW1k1AaZUtb/IPmW31M47qMkzAOglP7FHQgMeqpZeMJ2rjRwczfEUP5lyWUAdA==",
    "microsoft.entityframeworkcore.abstractions/10.0.15": "aLHlTnngp1CcWF5gWbqNwcfROjINCaQVKoySCFpl8O/EQaCdvtW+miv9KoSpKDtWIN+W7lZ8yr4KnbK3hp9oYQ==",
    "microsoft.entityframeworkcore.analyzers/10.0.15": "13C007jEmO1JVsoJ+Vvn0AzOaR5bpGsDsaOB9nQt6denQR8hmv1eWmQ0qGarvz+1Zu5b511uF74A90BQigdYHA==",
    "npgsql/10.0.4": "m2VCpcU9MKD8lLxTn+YaNIRWd+Gz3y/9wIaM+2ifDF24xZ2Kvvjx4CDB2BIgobr1Gj6a/gsdmfz1sQ+kmd7liw=="
}
SDK = "10.0.404"
FEED = "https://api.nuget.org/v3/index.json"
PROFILES = {
    "postgresql": [
        "Microsoft.EntityFrameworkCore", "Microsoft.EntityFrameworkCore.Relational",
        "Npgsql.EntityFrameworkCore.PostgreSQL", "Microsoft.AspNetCore.Identity.EntityFrameworkCore",
    ],
    "sqlite": [
        "Microsoft.EntityFrameworkCore", "Microsoft.EntityFrameworkCore.Relational",
        "Microsoft.EntityFrameworkCore.Sqlite.Core", "SQLitePCLRaw.bundle_e_sqlite3",
        "SQLite", "Microsoft.AspNetCore.Identity.EntityFrameworkCore",
    ],
}
MAX_DISK = 512 * 1024 * 1024
MAX_ARCHIVES = 128 * 1024 * 1024
MAX_PACKAGES = 80
MAX_LOG = 2 * 1024 * 1024
PROFILE_SECONDS = 600
CERTS = (
    "0E5F38F57DC1BCC806D8494F4F90FBCEDD988B46760709CBEEC6F4219AA6157D",
    "5A2901D6ADA3D18260B9C6DFE2133C95D74B9EEF6AE0E5DC334C8454D1477DF4",
    "1F4B311D9ACC115C8DC8018B5A49E00FCE6DA8E2855F9F014CA6F34570BC482D",
)

def utc():
    return datetime.now(timezone.utc).isoformat()

def digest(path, algorithm="sha256"):
    h = hashlib.new(algorithm)
    with path.open("rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest() if algorithm == "sha256" else base64.b64encode(h.digest()).decode("ascii")

def validated_pins():
    data = json.loads(PINS.read_bytes())
    pins = data["packages"]
    if len(pins) != 7 or {p["id"]:(p["version"],p["metadata_package_sha512"]) for p in pins} != EXPECTED:
        raise RuntimeError("Frozen direct pins mismatch")
    if data["proposed_profiles"] != PROFILES:
        raise RuntimeError("Frozen profiles mismatch")
    if any(p["official_content_url"] != expected_url(p["id"],p["version"]) for p in pins):
        raise RuntimeError("Frozen package source mismatch")
    return {p["id"].lower():p for p in pins}

def project(profile):
    refs = "\n".join('    <PackageReference Include="%s" Version="[%s]" />' %
                     (name, EXPECTED[name][0]) for name in PROFILES[profile])
    return """<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework>
    <RuntimeIdentifier>win-x64</RuntimeIdentifier>
    <SelfContained>false</SelfContained>
    <RestorePackagesWithLockFile>true</RestorePackagesWithLockFile>
    <NuGetAudit>true</NuGetAudit>
    <NuGetAuditMode>all</NuGetAuditMode>
    <NuGetAuditLevel>low</NuGetAuditLevel>
    <TreatWarningsAsErrors>true</TreatWarningsAsErrors>
    <RestoreIgnoreFailedSources>false</RestoreIgnoreFailedSources>
  </PropertyGroup>
  <ItemGroup>
    <FrameworkReference Include="Microsoft.AspNetCore.App" />
%s
  </ItemGroup>
</Project>
""" % refs

def configuration():
    certificates = "\n".join('      <certificate fingerprint="%s" hashAlgorithm="SHA256" allowUntrustedRoot="false" />' %
                             fp for fp in CERTS)
    return """<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <config><add key="signatureValidationMode" value="require" /></config>
  <packageSources><clear /><add key="nuget.org" value="%s" protocolVersion="3" /></packageSources>
  <auditSources><clear /><add key="nuget.org" value="%s" /></auditSources>
  <fallbackPackageFolders><clear /></fallbackPackageFolders>
  <packageSourceMapping><packageSource key="nuget.org"><package pattern="*" /></packageSource></packageSourceMapping>
  <trustedSigners><repository name="nuget.org" serviceIndex="%s">
%s
  </repository></trustedSigners>
</configuration>
""" % (FEED, FEED, FEED, certificates)

def self_test():
    validated_pins()
    config = ET.fromstring(configuration())
    assert config.find("./config/add").get("value") == "require"
    assert len(config.findall("./trustedSigners/repository/certificate")) == 3
    assert config.find("./auditSources/add").get("value") == FEED
    for profile, names in PROFILES.items():
        doc = ET.fromstring(project(profile))
        assert doc.findtext("./PropertyGroup/NuGetAuditMode") == "all"
        assert doc.findtext("./PropertyGroup/RuntimeIdentifier") == "win-x64"
        assert [(n.get("Include"), n.get("Version")) for n in doc.findall("./ItemGroup/PackageReference")] == [
            (name, "[" + EXPECTED[name][0] + "]") for name in names]
    raw = EXPECTED["Microsoft.AspNetCore.Identity.EntityFrameworkCore"][1]
    content = RECOVERED_CONTENT["microsoft.aspnetcore.identity.entityframeworkcore/10.0.15"]
    assert raw != content
    validate_cache_hashes(FEED, raw, raw, content, content)
    for candidate in ((FEED,raw,content,content,content),
                      (FEED,raw,raw,raw,content),
                      ("https://unexpected.invalid",raw,raw,content,content)):
        try:
            validate_cache_hashes(*candidate)
        except RuntimeError:
            pass
        else:
            raise RuntimeError("Cache regression test failed")
    validate_verifier_hashes([content], content)
    try:
        validate_verifier_hashes([raw], content)
    except RuntimeError:
        pass
    else:
        raise RuntimeError("Verifier regression test failed")
    recovered_rows()
    return {"status":"PASS_SOURCE_SELF_TEST_ONLY","profiles":list(PROFILES),
            "hash_regression":"PASS_SOURCE_SELF_TEST_ONLY","recovered_lock":"MATCH"}

def clean_env(root):
    keys = {"systemroot","windir","path","pathext","comspec","systemdrive","os",
            "processor_architecture","processor_identifier","number_of_processors",
            "programfiles","programfiles(x86)","programw6432","commonprogramfiles",
            "commonprogramfiles(x86)","commonprogramw6432"}
    env = {k:v for k,v in os.environ.items() if k.lower() in keys}
    for name in ("cli","home","appdata","localappdata","temp","packages","http","plugins","scratch"):
        (root/name).mkdir()
    env.update(DOTNET_CLI_HOME=str(root/"cli"), USERPROFILE=str(root/"home"), HOME=str(root/"home"),
               APPDATA=str(root/"appdata"), LOCALAPPDATA=str(root/"localappdata"),
               TEMP=str(root/"temp"), TMP=str(root/"temp"),
               DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1",
               DOTNET_GENERATE_ASPNET_CERTIFICATE="false", DOTNET_CLI_UI_LANGUAGE="en-US",
               DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="true", MSBUILDDISABLENODEREUSE="1",
               NUGET_PACKAGES=str(root/"packages"), NUGET_HTTP_CACHE_PATH=str(root/"http"),
               NUGET_PLUGINS_CACHE_PATH=str(root/"plugins"), NUGET_SCRATCH=str(root/"scratch"))
    return env

def observed_sizes(root):
    total = archives = 0
    for folder, _, files in os.walk(root):
        for name in files:
            p = Path(folder)/name
            try:
                size = p.stat().st_size
            except FileNotFoundError:
                continue
            total += size
            if name.lower().endswith(".nupkg"):
                archives += size
    return total, archives

def redact(text, root):
    for value, replacement in ((str(root),"<temporary>"),(str(Path.home()),"<home>"),
                               (str(HERE.parent.parent),"<repository>")):
        text = re.sub(re.escape(value), lambda _: replacement, text, flags=re.I)
        text = re.sub(re.escape(value.replace("\\","/")), lambda _: replacement, text, flags=re.I)
    return text

def run(root, env, dotnet, args, deadline, result, label, seconds):
    remaining = min(seconds, deadline - time.monotonic())
    if remaining <= 0:
        raise RuntimeError("Profile deadline reached")
    entry = {"name":label, "arguments": [redact(str(a),root) for a in args]}
    result["commands"].append(entry)
    log = root/"command.log"
    start = time.monotonic()
    reason = None
    with log.open("wb") as out:
        p = subprocess.Popen([dotnet]+[str(x) for x in args],cwd=root,env=env,
                             stdout=out,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL)
        try:
            while p.poll() is None:
                total, archives = observed_sizes(root)
                result["peak_observed_temporary_bytes"] = max(result["peak_observed_temporary_bytes"],total)
                result["peak_observed_archive_bytes"] = max(result["peak_observed_archive_bytes"],archives)
                if time.monotonic()-start > remaining:
                    reason = "Command timeout"
                elif total > MAX_DISK or archives > MAX_ARCHIVES or log.stat().st_size > MAX_LOG:
                    reason = "Observed temporary storage/log limit exceeded"
                if reason:
                    break
                time.sleep(0.5)
        finally:
            if p.poll() is None:
                killer = Path(os.environ["SystemRoot"])/"System32"/"taskkill.exe"
                try:
                    killed = subprocess.run([str(killer),"/PID",str(p.pid),"/T","/F"],
                                            capture_output=True,timeout=20)
                    entry["tree_stop_exit"] = killed.returncode
                finally:
                    if p.poll() is None:
                        p.kill()
                    p.wait(timeout=20)
    entry["exit_code"] = p.returncode
    entry["elapsed_seconds"] = round(time.monotonic()-start,3)
    total, archives = observed_sizes(root)
    result["peak_observed_temporary_bytes"] = max(result["peak_observed_temporary_bytes"],total)
    result["peak_observed_archive_bytes"] = max(result["peak_observed_archive_bytes"],archives)
    with log.open("rb") as f:
        if log.stat().st_size > MAX_LOG:
            f.seek(-MAX_LOG,2)
            entry["log_truncated"] = True
        output = redact(f.read(MAX_LOG).decode("utf-8","replace"),root)
    entry["output"] = output
    log.unlink()
    if reason or total > MAX_DISK or archives > MAX_ARCHIVES:
        raise RuntimeError(reason or "Observed storage limit exceeded")
    if p.returncode != 0:
        raise RuntimeError(label+" failed; preserve receipt and stop")
    if re.search(r"\b(?:warning|error)\s+NU\d{4}\b",output,re.I):
        raise RuntimeError(label+" reported a NuGet warning/error; review before proceeding")
    return output

def bounded_json(path):
    if path.stat().st_size > 4*1024*1024:
        raise RuntimeError("Unexpected JSON size")
    return json.loads(path.read_bytes())

def lock_inventory(lock, profile):
    rows = {}
    direct = set()
    for framework, dependencies in lock["dependencies"].items():
        for name, value in dependencies.items():
            k = (name.lower(),value["resolved"])
            if not re.fullmatch(r"[A-Za-z0-9_.-]+",name) or not re.fullmatch(r"[A-Za-z0-9.+-]+",value["resolved"]):
                raise RuntimeError("Unsafe resolved identity")
            content_hash = value.get("contentHash")
            if not content_hash or len(base64.b64decode(content_hash,validate=True)) != 64:
                raise RuntimeError("Missing or invalid lock content hash")
            if k in rows and rows[k] != content_hash:
                raise RuntimeError("Conflicting lock hash")
            rows[k] = content_hash
            if value["type"] == "Direct":
                direct.add(k)
    expected = {(n.lower(),EXPECTED[n][0]) for n in PROFILES[profile]}
    if direct != expected or not rows or len(rows)>MAX_PACKAGES:
        raise RuntimeError("Unexpected direct graph or package count")
    return rows

def validate_cache_hashes(source, raw, sidecar, metadata_hash, lock_hash):
    if source != FEED or sidecar != raw or metadata_hash != lock_hash:
        raise RuntimeError("Cache source, raw archive hash or content hash mismatch")

def validate_verifier_hashes(hashes, lock_hash):
    if hashes != [lock_hash]:
        raise RuntimeError("Signed verifier content hash does not match lock")

def verifier_hashes(output):
    return list(dict.fromkeys(re.findall(
        r"(?im)content hash\s*:\s*([A-Za-z0-9+/]{86}==)",output)))

def recovered_rows():
    lock = bounded_json(RECOVERED_LOCK)
    rows = lock_inventory(lock,"postgresql")
    if {name+"/"+version:h for (name,version),h in rows.items()} != RECOVERED_CONTENT:
        raise RuntimeError("Recovered PostgreSQL lock identity or content hash changed")
    return lock, rows

def recover_postgresql(root, dotnet, pins, result):
    # Prior successful restore/audit is retained; acquire only three missing transitive
    # archives, not a second restore or a repeat of the four direct static inspections.
    deadline = time.monotonic()+PROFILE_SECONDS
    env = clean_env(root)
    config = root/"NuGet.Config"
    config.write_text(configuration(),encoding="utf-8")
    (root/"global.json").write_text(json.dumps({"sdk":{"version":SDK,"rollForward":"disable"}}),encoding="utf-8")
    result["mode"] = "RECOVER_STATIC_ONLY_NO_RESTORE"
    result["previous_restore_receipt"] = "5822c609ef8ae5154f93842b853a6d2195846acfc723140feb43d538eda95686"
    result["lockfile"], rows = recovered_rows()
    result["recovered_lock_sha256"] = digest(RECOVERED_LOCK)
    result["config_xml"] = configuration()
    result["sdk"] = run(root,env,dotnet,["--version"],deadline,result,"sdk_version",30).strip()
    if result["sdk"] != SDK:
        raise RuntimeError("Reviewed SDK changed")
    result["downloaded_bytes"] = 0
    for (name,version), content_hash in sorted(rows.items()):
        if deadline-time.monotonic() < 140:
            raise RuntimeError("Insufficient profile time for bounded archive inspection")
        item = {"id":name,"version":version,"lock_content_sha512":content_hash,"status":"REVIEW_REQUIRED"}
        result["packages"].append(item)
        if name in pins:
            if version != pins[name]["version"]:
                raise RuntimeError("Recovered direct version mismatch")
            item["raw_archive_sha512"] = pins[name]["metadata_package_sha512"]
            item["status"] = "REUSED_PRIOR_STATIC_EVIDENCE"
            item["evidence"] = "P0_B_ARCHIVE_INSPECTION_REPORT.md: exact prior verifier content hash matches recovered lock"
            continue
        archive = root/(name+"."+version+".nupkg")
        item["official_content_url"] = expected_url(name,version)
        count, raw = download(item["official_content_url"],archive,MAX_ARCHIVES-result["downloaded_bytes"])
        result["downloaded_bytes"] += count
        item.update(bytes=count,raw_archive_sha512=raw)
        total, archives = observed_sizes(root)
        result["peak_observed_temporary_bytes"] = max(result["peak_observed_temporary_bytes"],total)
        result["peak_observed_archive_bytes"] = max(result["peak_observed_archive_bytes"],archives)
        if total > MAX_DISK or archives > MAX_ARCHIVES or time.monotonic() >= deadline:
            raise RuntimeError("Recovery storage or time bound exceeded")
        output = run(root,env,dotnet,["nuget","verify",archive,"--all","--verbosity","detailed","--configfile",config],
                     deadline,result,"verify:"+name+"/"+version,90)
        item["verifier_content_hashes"] = verifier_hashes(output)
        validate_verifier_hashes(item["verifier_content_hashes"],content_hash)
        item["archive"] = inspect_archive(archive,name,version)
        if not item["archive"]["signature_entry_present"]:
            raise RuntimeError("Signature entry missing")
        item["status"] = "INSPECTED_REVIEW_REQUIRED"
        archive.unlink()
    result["status"] = "REVIEW_REQUIRED"

def profile_probe(root, profile, dotnet, pins, result):
    deadline = time.monotonic()+PROFILE_SECONDS
    env = clean_env(root)
    config = root/"NuGet.Config"
    config.write_text(configuration(),encoding="utf-8")
    csproj = root/"Probe.csproj"
    csproj.write_text(project(profile),encoding="utf-8")
    (root/"global.json").write_text(json.dumps({"sdk":{"version":SDK,"rollForward":"disable"}}),encoding="utf-8")
    result["project_xml"] = project(profile)
    result["config_xml"] = configuration()
    sdk = run(root,env,dotnet,["--version"],deadline,result,"sdk_version",30).strip()
    result["sdk"] = sdk
    if sdk != SDK:
        raise RuntimeError("Reviewed SDK changed")
    args = ["restore",csproj,"--configfile",config,"--packages",root/"packages",
            "--use-lock-file","--no-http-cache","--disable-parallel","--disable-build-servers",
            "--verbosity","normal","-p:ImportDirectoryBuildProps=false",
            "-p:ImportDirectoryBuildTargets=false","-p:ImportProjectExtensionProps=false",
            "-p:ImportProjectExtensionTargets=false","-p:RestoreAdditionalProjectSources=",
            "-p:RestoreFallbackFolders=","-p:RestoreAdditionalProjectFallbackFolders=",
            "-p:NuGetAudit=true","-p:NuGetAuditMode=all","-p:NuGetAuditLevel=low",
            "-p:TreatWarningsAsErrors=true","-p:RestoreIgnoreFailedSources=false"]
    try:
        run(root,env,dotnet,args,deadline,result,"restore_only",300)
    finally:
        lockpath = root/"packages.lock.json"
        if lockpath.is_file():
            result["lockfile"] = bounded_json(lockpath)
            result["lockfile_sha256"] = digest(lockpath)
    lock = result["lockfile"]
    rows = lock_inventory(lock,profile)
    assets = bounded_json(root/"obj"/"project.assets.json")
    targets = {k: sorted(n for n,v in target.items() if v.get("type")=="package")
               for k,target in assets["targets"].items()}
    result["asset_target_packages"] = targets
    asset_packages = {tuple(x.rsplit("/",1)) for arr in targets.values() for x in arr}
    if {(n.lower(),v) for n,v in asset_packages} != set(rows):
        raise RuntimeError("Lock and assets package identities differ")
    if not any(k.endswith("/win-x64") for k in targets):
        raise RuntimeError("Windows x64 target graph missing")
    cache = root/"packages"
    observed = {(p.parent.parent.name.lower(),p.parent.name) for p in cache.rglob("*.nupkg")}
    if observed != set(rows):
        raise RuntimeError("Unexpected cache/lock archive identity mismatch")
    for (name,version), content_hash in sorted(rows.items()):
        if time.monotonic() >= deadline:
            raise RuntimeError("Profile deadline reached")
        directory = cache/name/version
        archive = directory/(name+"."+version+".nupkg")
        item = {"id":name,"version":version,"lock_content_sha512":content_hash,"status":"REVIEW_REQUIRED"}
        result["packages"].append(item)
        item["bytes"] = archive.stat().st_size
        item["raw_archive_sha512"] = digest(archive,"sha512")
        item["cache_sha512"] = (directory/(archive.name+".sha512")).read_text(encoding="utf-8").strip()
        metadata = bounded_json(directory/".nupkg.metadata")
        item["cache_source"] = metadata.get("source")
        item["cache_content_hash"] = metadata.get("contentHash")
        validate_cache_hashes(item["cache_source"], item["raw_archive_sha512"], item["cache_sha512"],
                              item["cache_content_hash"], content_hash)
        if name in pins:
            pin = pins[name]
            if version != pin["version"] or item["raw_archive_sha512"] != pin["metadata_package_sha512"]:
                raise RuntimeError("Direct signed archive differs from frozen pin")
        output = run(root,env,dotnet,["nuget","verify",archive,"--all","--verbosity","detailed","--configfile",config],
                     deadline,result,"verify:"+name+"/"+version,90)
        item["verifier_content_hashes"] = verifier_hashes(output)
        validate_verifier_hashes(item["verifier_content_hashes"],content_hash)
        item["archive"] = inspect_archive(archive,name,version)
        if not item["archive"]["signature_entry_present"]:
            raise RuntimeError("Signature entry missing")
        item["status"] = "INSPECTED_REVIEW_REQUIRED"
    result["status"] = "REVIEW_REQUIRED"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test",action="store_true")
    opts = parser.parse_args()
    if opts.self_test:
        print(json.dumps(self_test(),indent=2))
        return 0
    receipt = {"scope":"P0-B B1 isolated NuGet restore-only, audit and static graph inspection; no build/runtime",
               "started_utc":utc(),"status":"FAIL","source_sha256":digest(Path(__file__)),
               "pins_sha256":digest(PINS),"inspector_sha256":digest(INSPECTOR),
               "recovered_lock_sha256":digest(RECOVERED_LOCK),"profiles":[],
               "limits":{"per_profile_seconds":PROFILE_SECONDS,"observed_temp_bytes":MAX_DISK,
                         "observed_archive_bytes":MAX_ARCHIVES,"packages_per_profile":MAX_PACKAGES,
                         "hard_network_byte_cap":False}}
    try:
        if sys.platform != "win32":
            raise RuntimeError("Windows required")
        receipt["administrator"] = bool(ctypes.windll.shell32.IsUserAnAdmin())
        receipt["privilege_warning"] = None
        if receipt["administrator"]:
            receipt["privilege_warning"] = "Owner-approved elevated restore-only run; elevated privileges increase potential impact. No elevation requested or security controls disabled."
            print("WARNING: " + receipt["privilege_warning"], file=sys.stderr, flush=True)
        receipt["self_test"] = self_test()
        pins = validated_pins()
        dotnet = shutil.which("dotnet.exe")
        if not dotnet:
            raise RuntimeError("Existing .NET SDK not found")
        if shutil.disk_usage(tempfile.gettempdir()).free < 2*1024**3:
            raise RuntimeError("Less than 2 GiB temporary disk headroom")
        for profile in PROFILES:
            result = {"profile":profile,"status":"FAIL","commands":[],"packages":[],
                      "peak_observed_temporary_bytes":0,"peak_observed_archive_bytes":0}
            receipt["profiles"].append(result)
            print("Restoring and auditing "+profile,file=sys.stderr,flush=True)
            with tempfile.TemporaryDirectory(prefix="lapioche-restore-") as tmp:
                root = Path(tmp)
                try:
                    if profile == "postgresql":
                        recover_postgresql(root,dotnet,pins,result)
                    else:
                        result["mode"] = "FRESH_RESTORE"
                        profile_probe(root,profile,dotnet,pins,result)
                except Exception as e:
                    result["status"] = "FAIL"
                    result["error"] = redact(str(e),root) if isinstance(e,RuntimeError) else type(e).__name__
            result["temporary_cleanup"] = True
            if result["status"] != "REVIEW_REQUIRED":
                raise RuntimeError("Profile failed; remaining profile not attempted")
        receipt["status"] = "REVIEW_REQUIRED"
    except Exception as e:
        receipt["error_type"] = type(e).__name__
        receipt["error"] = str(e) if isinstance(e,RuntimeError) else "Unexpected failure; inspect recorded stage"
    receipt["finished_utc"] = utc()
    print(json.dumps(receipt,indent=2,ensure_ascii=True))
    return 0 if receipt["status"]=="REVIEW_REQUIRED" else 1

if __name__ == "__main__":
    raise SystemExit("D128_METADATA_ONLY: inherited runner disabled")

if __name__ == "__main__":
    sys.exit(main())
