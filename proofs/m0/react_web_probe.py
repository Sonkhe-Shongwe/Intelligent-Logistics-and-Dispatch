"""P0.05 stage 2: locked disposable React/ASP.NET browser integration.
Owner executes explicitly on Windows. No global installs, lifecycle scripts,
production code or deployment. Temporary files only; existing browser opens.
"""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import webbrowser
from datetime import datetime, timezone
from react_lockfile_probe import review_lock

HERE = Path(__file__).resolve().parent
FIXTURE = HERE / "react_fixture"
META = HERE.parent.parent / "docs" / "engineering" / "m0" / "P0_A_REACT_METADATA_SUCCESS_RECEIPT.json"
LOCK_SHA = "894350c4871a87aa76940ad5474097c26454966c0817af99f237249883e9eb1e"
MANIFEST_SHA = "c5fb693e8bef4bfe83ab5ef6594f9aa3135d973c78f58aa5c32b400a831d218f"
REGISTRY = "https://registry.npmjs.org/"
HEALTH = {"status": "ok", "fixture": "synthetic"}
MARKER = "React received backend data: ok / synthetic"

HTML = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>LaPioche P0 React proof</title></head><body><div id="root"></div><script type="module" src="/src.tsx"></script></body></html>"""
TSX = """import React, {useEffect, useState} from 'react';
import {createRoot} from 'react-dom/client';
import './style.css';
type Health = {status: string; fixture: string};
const errors: string[] = [];
window.addEventListener('error', () => errors.push('window error'));
window.addEventListener('unhandledrejection', () => errors.push('unhandled rejection'));
const nonce = new URLSearchParams(location.search).get('nonce') ?? '';
function App() {
  const [health, setHealth] = useState<Health | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    fetch('/api/health', {cache:'no-store'})
      .then(r => {if (!r.ok) throw Error('API HTTP failure'); return r.json();})
      .then((h: Health) => {if(h.status !== 'ok' || h.fixture !== 'synthetic') throw Error('API mismatch'); setHealth(h);})
      .catch(() => setFailed(true));
  }, []);
  const message = failed ? 'Backend request failed' : health ? 'React received backend data: ' + health.status + ' / ' + health.fixture : 'Loading backend data';
  useEffect(() => {
    if (!health && !failed) return;
    const id = window.setTimeout(() => {
      const element = document.getElementById('result');
      const body = {status:failed?'FAIL':'PASS', domText:element?.textContent ?? '', health, errors:errors.slice(), userAgent:navigator.userAgent, visible:!!element && element.getBoundingClientRect().width > 0 && element.getBoundingClientRect().height > 0, styled:!!element && getComputedStyle(element).fontWeight === '700'};
      fetch('/api/browser-proof?nonce='+encodeURIComponent(nonce), {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}).catch(() => {});
    }, 500);
    return () => window.clearTimeout(id);
  }, [health, failed]);
  return <main><h1>LaPioche | P0 feasibility fixture</h1><p>Disposable synthetic data. Not the production interface.</p><p id="result" role="status">{message}</p><p>Leave this page open until the terminal completes.</p></main>;
}
const root = document.getElementById('root');
if (!root) throw Error('Missing React root');
createRoot(root).render(<App />);
"""
CSS = """body {margin:0;background:#f3f0e9;color:#202b28;font:16px system-ui,sans-serif} main {max-width:720px;margin:64px auto;padding:32px;background:white;border:1px solid #ddd;border-radius:12px} #result {font-weight:700;padding:16px;background:#e4f1e8;color:#215b4b}"""
CS = """using System.Text.Json;
using System.Collections.Concurrent;
var builder = WebApplication.CreateBuilder(args);
var app = builder.Build();
var receipts = new ConcurrentDictionary<string, JsonElement>();
const string nonce = "__NONCE__";
app.UseDefaultFiles();
app.UseStaticFiles();
app.MapGet("/api/health", () => Results.Ok(new { status = "ok", fixture = "synthetic" }));
app.MapPost("/api/browser-proof", (HttpRequest request, JsonElement body) => {
    if (request.Query["nonce"].ToString() != nonce) return Results.NotFound();
    receipts[nonce] = body.Clone();
    return Results.Ok(new { received = true });
});
app.MapGet("/api/browser-proof", (HttpRequest request) => {
    if (request.Query["nonce"].ToString() != nonce) return Results.NotFound();
    return receipts.TryGetValue(nonce, out var body) ? Results.Json(body) : Results.NotFound();
});
app.Run();
"""

def sha(b):
    return hashlib.sha256(b).hexdigest()

def utc():
    return datetime.now(timezone.utc).isoformat()

def checked_bytes(path, expected):
    raw = path.read_bytes()
    # Git may normalise CRLF on checkout. Reconstruct only the exact reviewed bytes.
    canonical = raw.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    if sha(canonical) != expected:
        raise RuntimeError("Reviewed bytes mismatch: " + path.name)
    return canonical

def memory():
    class MS(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(x, ctypes.c_ulonglong) for x in ("total","available","page_total","page_free","virtual_total","virtual_free","extended_free")]
    m = MS()
    m.length = ctypes.sizeof(m)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
        return None
    return {"available_GiB": round(m.available / 2**30, 3), "total_GiB": round(m.total / 2**30, 3)}

def main():
    receipt = {"scope":"P0.05 stage 2 locked React/TS/Vite and ASP.NET Core published loopback proof, not production",
               "started_utc":utc(), "source_sha256":sha(Path(__file__).read_bytes()),
               "status":"FAIL", "results":[]}
    root = None
    def passed(name, observed):
        receipt["results"].append({"name":name,"status":"PASS","observed":observed})
    try:
        if sys.platform != "win32":
            raise RuntimeError("Expected target Windows.")
        manifest_raw = checked_bytes(FIXTURE/"package.json", MANIFEST_SHA)
        lock_raw = checked_bytes(FIXTURE/"package-lock.json", LOCK_SHA)
        manifest, lock = json.loads(manifest_raw), json.loads(lock_raw)
        direct = {p["name"]:p for p in json.loads(META.read_bytes())["owner_receipt"]["packages"]}
        graph = review_lock(lock, manifest, direct)
        if graph["entries"] != 69 or graph["install_script_entries"] != ["node_modules/fsevents"] or len(graph["review_flags"]) != 12 or any(x["licence"] != "MPL-2.0" or not x["path"].startswith("node_modules/lightningcss") for x in graph["review_flags"]):
            raise RuntimeError("Graph differs from reviewed scope.")
        passed("frozen_inputs", {"manifest_sha256":MANIFEST_SHA,"lockfile_sha256":LOCK_SHA,"entries":69})
        node, npm, dotnet = shutil.which("node.exe"), shutil.which("npm.cmd"), shutil.which("dotnet.exe")
        if not all((node,npm,dotnet)):
            raise RuntimeError("Required existing tool missing.")
        cli = Path(npm).parent/"node_modules"/"npm"/"bin"/"npm-cli.js"
        if not cli.is_file():
            raise RuntimeError("Existing npm CLI layout unrecognised.")
        with tempfile.TemporaryDirectory(prefix="lapioche-react-web-") as tmp:
            root = Path(tmp)
            front, back = root/"frontend", root/"backend"
            front.mkdir(); back.mkdir()
            user, global_config = root/"user.npmrc", root/"global.npmrc"
            user.write_text("registry="+REGISTRY+"\nstrict-ssl=true\nignore-scripts=true\n",encoding="utf-8")
            global_config.write_text("",encoding="utf-8")
            env = {k:v for k,v in os.environ.items() if not k.lower().startswith(("npm_config_","npm_token","node_auth_token","node_options","dotnet_","aspnetcore_"))}
            env.update(NPM_CONFIG_USERCONFIG=str(user),NPM_CONFIG_GLOBALCONFIG=str(global_config),NPM_CONFIG_CACHE=str(root/"npm-cache"),
                NPM_CONFIG_REGISTRY=REGISTRY,NPM_CONFIG_IGNORE_SCRIPTS="true",NPM_CONFIG_STRICT_SSL="true",NPM_CONFIG_ENGINE_STRICT="true",
                NPM_CONFIG_FETCH_RETRIES="0",NPM_CONFIG_FETCH_TIMEOUT="30000",NPM_CONFIG_UPDATE_NOTIFIER="false",NPM_CONFIG_PROGRESS="false",NPM_CONFIG_FUND="false",
                DOTNET_CLI_HOME=str(root/"cli"),DOTNET_CLI_TELEMETRY_OPTOUT="1",DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1",DOTNET_GENERATE_ASPNET_CERTIFICATE="false",
                DOTNET_CLI_USE_MSBUILD_SERVER="0",MSBUILDDISABLENODEREUSE="1",NUGET_PACKAGES=str(root/"nuget"),ASPNETCORE_ENVIRONMENT="Production",DOTNET_ENVIRONMENT="Production")
            def run(name,args,cwd,timeout=180):
                start=time.monotonic()
                print("Running "+name, file=sys.stderr, flush=True)
                p=subprocess.run(args,cwd=cwd,env=env,capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=timeout)
                output=(p.stdout+"\n"+p.stderr).replace(str(root),"<temporary>").replace(str(Path.home()),"<home>")
                receipt["results"].append({"name":name,"status":"PASS" if p.returncode==0 else "FAIL","exit_code":p.returncode,
                    "elapsed_seconds":round(time.monotonic()-start,3),"available_memory_after":memory(),"output_tail":output[-2500:]})
                if p.returncode:
                    raise RuntimeError(name+" failed")
                return p.stdout.strip()
            receipt["memory_before"]=memory()
            receipt["free_disk_GiB"]=round(shutil.disk_usage(root).free/2**30,2)
            versions=(run("node version",[node,"--version"],front,30),run("node architecture",[node,"-p","process.platform+'-'+process.arch"],front,30),run("npm version",[node,str(cli),"--version"],front,30),run("SDK version",[dotnet,"--version"],back,30))
            if versions != ("v24.22.0","win32-x64","11.19.1","10.0.404"):
                raise RuntimeError("Reviewed tool versions or platform changed.")
            (front/"package.json").write_bytes(manifest_raw)
            (front/"package-lock.json").write_bytes(lock_raw)
            run("locked npm ci",[node,str(cli),"ci","--ignore-scripts","--no-audit","--no-fund","--include=dev","--include=optional","--registry",REGISTRY],front,300)
            if (front/"package-lock.json").read_bytes()!=lock_raw:
                raise RuntimeError("npm ci changed the frozen lock.")
            modules=front/"node_modules"
            actual={}
            for p in modules.iterdir():
                if p.name.startswith("."): continue
                candidates=list(p.iterdir()) if p.name.startswith("@") else [p]
                for q in candidates:
                    info=json.loads((q/"package.json").read_bytes())
                    name=q.relative_to(modules).as_posix()
                    if info.get("name")!=name or lock["packages"].get("node_modules/"+name,{}).get("version")!=info.get("version"):
                        raise RuntimeError("Unexpected installed package: "+name)
                    actual[name]=info["version"]
            required=set(direct)|{"@typescript/typescript-win32-x64","@rolldown/binding-win32-x64-msvc","lightningcss-win32-x64-msvc"}
            if not required.issubset(actual) or "fsevents" in actual:
                raise RuntimeError("Missing required Windows package or unexpected macOS dependency.")
            passed("installed_graph",{"packages":actual,"lock_unchanged":True,"lifecycle_scripts_disabled":True})
            (front/"index.html").write_text(HTML,encoding="utf-8")
            (front/"src.tsx").write_text(TSX,encoding="utf-8")
            (front/"style.css").write_text(CSS,encoding="utf-8")
            (front/"style.d.ts").write_text('declare module "*.css";\n',encoding="utf-8")
            (front/"tsconfig.json").write_text(json.dumps({"compilerOptions":{"target":"ES2022","lib":["ES2022","DOM","DOM.Iterable"],"module":"ESNext","moduleResolution":"Bundler","jsx":"react-jsx","strict":True,"noEmit":True,"skipLibCheck":False},"include":["src.tsx","style.d.ts"]}),encoding="utf-8")
            cmd=shutil.which("cmd.exe")
            if not cmd: raise RuntimeError("cmd.exe missing.")
            run("TypeScript typecheck",[cmd,"/d","/c",r"node_modules\.bin\tsc.cmd","--noEmit"],front)
            run("Vite production build",[node,str(modules/"vite"/"bin"/"vite.js"),"build"],front)
            dist=front/"dist"
            if not (dist/"index.html").is_file(): raise RuntimeError("Missing production index.")
            assets=[p for p in (dist/"assets").iterdir() if p.is_file()]
            if not any(p.suffix==".js" for p in assets) or not any(p.suffix==".css" for p in assets):
                raise RuntimeError("Missing compiled JS or CSS.")
            passed("compiled_assets",[{"name":p.name,"bytes":p.stat().st_size,"sha256":sha(p.read_bytes())} for p in sorted(assets)])
            shutil.copytree(dist,back/"wwwroot")
            nonce=secrets.token_hex(16)
            (back/"Program.cs").write_text(CS.replace("__NONCE__",nonce),encoding="utf-8")
            (back/"Probe.csproj").write_text('<Project Sdk="Microsoft.NET.Sdk.Web"><PropertyGroup><TargetFramework>net10.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings><Nullable>enable</Nullable><NuGetAudit>false</NuGetAudit></PropertyGroup></Project>',encoding="utf-8")
            (back/"global.json").write_text(json.dumps({"sdk":{"version":"10.0.404","rollForward":"disable"}}),encoding="utf-8")
            (back/"NuGet.Config").write_text('<?xml version="1.0" encoding="utf-8"?><configuration><packageSources><clear /></packageSources><auditSources><clear /></auditSources></configuration>',encoding="utf-8")
            run("framework restore",[dotnet,"restore","Probe.csproj","--configfile","NuGet.Config","--disable-build-servers"],back)
            run("combined release publish",[dotnet,"publish","Probe.csproj","-c","Release","--no-restore","--disable-build-servers","-o","published"],back)
            pub=back/"published"
            log=root/"server.log"
            with log.open("wb") as out:
                proc=subprocess.Popen([dotnet,"Probe.dll","--urls","http://127.0.0.1:0"],cwd=pub,env=env,stdout=out,stderr=subprocess.STDOUT)
                try:
                    start=time.monotonic()
                    base=None
                    while time.monotonic()-start<30:
                        if proc.poll() is not None: raise RuntimeError("Published process exited.")
                        m=re.search(r"Now listening on: (http://127\.0\.0\.1:\d+)",log.read_text(encoding="utf-8",errors="replace"))
                        if m: base=m.group(1); break
                        time.sleep(.2)
                    if not base: raise RuntimeError("Loopback readiness timeout.")
                    passed("loopback_ready",{"elapsed_seconds":round(time.monotonic()-start,3)})
                    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
                    def get(path):
                        with opener.open(base+path,timeout=5) as r:
                            return r.status,r.headers.get("Content-Type",""),r.read()
                    code,mime,body=get("/")
                    if code!=200 or "text/html" not in mime: raise RuntimeError("Published index failed.")
                    index=body.decode("utf-8")
                    for p in assets:
                        rel="/assets/"+p.name
                        if p.suffix not in (".js",".css"): continue
                        if rel not in index: raise RuntimeError("Compiled asset not referenced by index.")
                        code,mime,body=get(rel)
                        if code!=200 or sha(body)!=sha(p.read_bytes()) or (p.suffix==".js" and "javascript" not in mime) or (p.suffix==".css" and "text/css" not in mime):
                            raise RuntimeError("Published asset mismatch.")
                    passed("published_frontend","HTTP 200 index and exact compiled JS/CSS bytes")
                    code,mime,body=get("/api/health")
                    if code!=200 or "application/json" not in mime or json.loads(body)!=HEALTH: raise RuntimeError("Health mismatch.")
                    passed("same_origin_API","HTTP 200 exact JSON")
                    try:
                        get("/api/nonexistent")
                        raise RuntimeError("Missing API unexpectedly succeeded.")
                    except urllib.error.HTTPError as e:
                        if e.code!=404: raise
                    passed("missing_API","HTTP 404")
                    url=base+"/?nonce="+nonce
                    print("Opening disposable React proof in your default browser. If it does not open, visit "+url+" . Leave it open; waiting up to 120 seconds.",file=sys.stderr,flush=True)
                    webbrowser.open(url)
                    browser=None
                    until=time.monotonic()+120
                    while time.monotonic()<until:
                        if proc.poll() is not None: raise RuntimeError("Server exited before browser receipt.")
                        try:
                            _,_,body=get("/api/browser-proof?nonce="+nonce)
                            browser=json.loads(body); break
                        except urllib.error.HTTPError as e:
                            if e.code!=404: raise
                        time.sleep(.5)
                    if browser is None: raise RuntimeError("No actual browser receipt; inspect browser and report, do not assume success.")
                    receipt["browser_observation"]=browser
                    if (browser.get("status")!="PASS" or browser.get("domText")!=MARKER or browser.get("health")!=HEALTH or browser.get("errors")!=[] or browser.get("visible") is not True or browser.get("styled") is not True or not isinstance(browser.get("userAgent"),str) or not browser["userAgent"]):
                        raise RuntimeError("React browser observation failed.")
                    passed("browser_react","React committed visible styled API-derived text; client-reported error list empty at observation")
                finally:
                    if proc.poll() is None:
                        proc.terminate()
                        try: proc.wait(timeout=10)
                        except subprocess.TimeoutExpired: proc.kill(); proc.wait(timeout=10)
                    passed("owned_process_stopped",{"exit_code":proc.returncode,"scope":"forced termination, not graceful shutdown"})
            receipt["memory_after"]=memory()
        passed("temporary_cleanup","Owned temporary directory removed; browser tab may remain, close it manually.")
        receipt["status"]="PASS"
    except Exception as e:
        receipt["error_type"]=type(e).__name__
        receipt["error"]=str(e).replace(str(root),"<temporary>").replace(str(Path.home()),"<home>") if isinstance(e,RuntimeError) else "Execution or cleanup failed; review observed steps."
    receipt["finished_utc"]=utc()
    print(json.dumps(receipt,indent=2))
    return 0 if receipt["status"]=="PASS" else 1

if __name__ == "__main__":
    raise SystemExit("D128_METADATA_ONLY: inherited runner disabled")

if __name__=="__main__":
    sys.exit(main())
