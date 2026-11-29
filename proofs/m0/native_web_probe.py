"""P0.05 stage 1 only: framework-only native publish and same-origin HTTP proof.
No external packages, React, product source, database, or deployment.
Run explicitly on the target Windows machine. All build files are disposable.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

def utc():
    return datetime.now(timezone.utc).isoformat()

def main():
    receipt = {"scope": "P0.05 stage 1: framework-only static and API proof; NOT React or full gate",
               "started_utc": utc(), "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               "results": [], "status": "FAIL"}
    proc = None
    root = None
    def record(name, observed):
        receipt["results"].append({"name": name, "status": "PASS", "observed": observed})
    try:
        if sys.platform != "win32":
            raise RuntimeError("This probe is intended for the target Windows computer.")
        with tempfile.TemporaryDirectory(prefix="lapioche-p0-web-") as tmp:
            root = Path(tmp)
            env = os.environ.copy()
            env.update(DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1",
                       DOTNET_CLI_HOME=str(root / "cli"), DOTNET_CLI_USE_MSBUILD_SERVER="0",
                       MSBUILDDISABLENODEREUSE="1", NUGET_PACKAGES=str(root / "packages"),
                       ASPNETCORE_ENVIRONMENT="Production", DOTNET_ENVIRONMENT="Production")
            def run(name, args, timeout=120):
                p = subprocess.run(args, cwd=root, env=env, capture_output=True, text=True,
                                   encoding="utf-8", errors="replace", timeout=timeout)
                output = (p.stdout + "\n" + p.stderr).replace(str(root), "<temporary>")
                receipt["results"].append({"name": name, "exit_code": p.returncode,
                                           "status": "PASS" if p.returncode == 0 else "FAIL",
                                           "output_tail": output[-3500:]})
                if p.returncode != 0:
                    raise RuntimeError(name + " failed")
                return p.stdout.strip()
            sdk = run("sdk_version", ["dotnet", "--version"], 30)
            if not re.fullmatch(r"10\.0\.\d+", sdk):
                raise RuntimeError("Expected .NET 10 SDK.")
            (root / "global.json").write_text(json.dumps({"sdk": {"version": sdk, "rollForward": "disable"}}), encoding="utf-8")
            (root / "NuGet.Config").write_text('<?xml version="1.0" encoding="utf-8"?><configuration><packageSources><clear /></packageSources><auditSources><clear /></auditSources></configuration>', encoding="utf-8")
            (root / "Probe.csproj").write_text('<Project Sdk="Microsoft.NET.Sdk.Web"><PropertyGroup><TargetFramework>net10.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings><Nullable>enable</Nullable><NuGetAudit>false</NuGetAudit></PropertyGroup></Project>', encoding="utf-8")
            (root / "Program.cs").write_text('var builder = WebApplication.CreateBuilder(args);\nvar app = builder.Build();\napp.UseDefaultFiles();\napp.UseStaticFiles();\napp.MapGet("/api/health", () => Results.Ok(new { status = "ok", fixture = "synthetic" }));\napp.Run();\n', encoding="utf-8")
            (root / "wwwroot").mkdir()
            (root / "wwwroot" / "index.html").write_text('<!doctype html><html lang="en"><meta charset="utf-8"><title>P0 fixture</title><h1>LaPioche P0 synthetic proof</h1></html>', encoding="utf-8")
            run("restore_no_sources", ["dotnet", "restore", "Probe.csproj", "--configfile", "NuGet.Config", "--disable-build-servers"])
            run("build", ["dotnet", "build", "Probe.csproj", "-c", "Release", "--no-restore", "--disable-build-servers"])
            run("publish", ["dotnet", "publish", "Probe.csproj", "-c", "Release", "--no-restore", "--disable-build-servers", "-o", "published"])
            pub = root / "published"
            if not (pub / "Probe.dll").is_file() or not (pub / "wwwroot" / "index.html").is_file():
                raise RuntimeError("Missing published output")
            record("published_files", "Probe.dll and static index present")
            log = root / "server.log"
            with log.open("wb") as out:
                try:
                    proc = subprocess.Popen(["dotnet", "Probe.dll", "--urls", "http://127.0.0.1:0"],
                                            cwd=pub, env=env, stdout=out, stderr=subprocess.STDOUT)
                    start = time.monotonic()
                    base = None
                    while time.monotonic() - start < 30:
                        if proc.poll() is not None:
                            raise RuntimeError("Published process exited before readiness")
                        text = log.read_text(encoding="utf-8", errors="replace")
                        m = re.search(r"Now listening on: (http://127\.0\.0\.1:\d+)", text)
                        if m:
                            base = m.group(1)
                            break
                        time.sleep(0.2)
                    if not base:
                        raise RuntimeError("Loopback startup readiness timed out")
                    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
                    def get(path):
                        with opener.open(base + path, timeout=5) as response:
                            return response.status, response.headers.get("Content-Type", ""), response.read()
                    code, mime, body = get("/api/health")
                    if code != 200 or "application/json" not in mime or json.loads(body) != {"status": "ok", "fixture": "synthetic"}:
                        raise RuntimeError("API response mismatch")
                    record("api_health", "HTTP 200, exact synthetic JSON")
                    code, mime, body = get("/")
                    if code != 200 or "text/html" not in mime or b"LaPioche P0 synthetic proof" not in body:
                        raise RuntimeError("Static page mismatch")
                    record("same_origin_static", "HTTP 200, expected HTML")
                    try:
                        get("/api/nonexistent")
                        raise RuntimeError("Unknown API path incorrectly returned success")
                    except urllib.error.HTTPError as e:
                        if e.code != 404:
                            raise
                    record("missing_api", "HTTP 404")
                    record("startup", {"loopback": True, "elapsed_seconds": round(time.monotonic()-start, 2)})
                finally:
                    if proc is not None:
                        if proc.poll() is None:
                            proc.terminate()
                            try:
                                proc.wait(timeout=10)
                            except subprocess.TimeoutExpired:
                                proc.kill()
                                proc.wait(timeout=10)
                        record("owned_process_stopped", {"exit_code": proc.returncode, "note": "Termination, not graceful shutdown proof"})
                        proc = None
        record("temporary_cleanup", "Owned temporary directory removed")
        receipt["status"] = "PASS"
    except Exception as e:
        message = str(e)
        if root is not None:
            message = message.replace(str(root), "<temporary>")
        receipt["error"] = message
    finally:
        receipt["finished_utc"] = utc()
        print(json.dumps(receipt, indent=2))
    return 0 if receipt["status"] == "PASS" else 1

if __name__ == "__main__":
    raise SystemExit("D128_METADATA_ONLY: inherited runner disabled")

if __name__ == "__main__":
    sys.exit(main())
