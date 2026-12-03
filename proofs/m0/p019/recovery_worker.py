"""D-187 source-only P0.19 controller. No live activation exists."""
import ctypes, datetime, getpass, hashlib, json, os, pathlib, queue, re, subprocess, threading, time, uuid
SOURCE_ONLY=True
HERE=pathlib.Path(__file__).resolve().parent
class Hold(RuntimeError):pass
def need(ok,code):
    if not ok:raise Hold(code)
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def local(p):
    p=pathlib.Path(os.path.abspath(p))
    need(p.drive and not str(p).startswith("\\\\"),"LOCAL_PATH")
    need(ctypes.windll.kernel32.GetDriveTypeW(str(pathlib.Path(p.anchor)))==3,"FIXED_DRIVE")
    for q in (p,*p.parents):
        if q.exists():
            need(not getattr(q.stat(follow_symlinks=False),"st_file_attributes",0)&1024,"REPARSE")
    return p
def observed_network():
    # Query local Windows configuration only. No address/name output or endpoint probe.
    ps=local(pathlib.Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/powershell.exe")
    script="$ErrorActionPreference='Stop'; $p=@(Get-NetConnectionProfile); $r=@(Get-NetRoute | Where-Object {$_.DestinationPrefix -eq '0.0.0.0/0' -or $_.DestinationPrefix -eq '::/0'}); [pscustomobject]@{internet=[bool](@($p|Where-Object {$_.IPv4Connectivity -eq 'Internet' -or $_.IPv6Connectivity -eq 'Internet'}).Count);default_route=[bool]$r.Count}|ConvertTo-Json -Compress"
    q=subprocess.run([str(ps),"-NoProfile","-NonInteractive","-Command",script],capture_output=True,text=True,timeout=10,check=False)
    need(q.returncode==0 and len(q.stdout)<2048,"NETWORK_QUERY")
    o=json.loads(q.stdout);need(set(o)=={"internet","default_route"} and all(type(v) is bool for v in o.values()),"NETWORK_SCHEMA")
    return o
def offline(o):return not o["internet"] and not o["default_route"]
def connected(o):return o["internet"] and o["default_route"]
def check_state(o,cursor,stock):
    need(o["cursor"]==cursor and o["stock"]==stock and o["receipts"]==cursor and o["ledger"]==cursor and o["outbox"]==cursor and o["audit"]==cursor and o["tick"]==cursor*10 and bool(re.fullmatch("[a-f0-9]{64}",o["digest"])),"STATE_ORACLE")
def check_delta(a,b,key,n=1):need(b.get(key,0)-a.get(key,0)==n,"BROWSER_EVIDENCE_"+key.upper())
class Host:
    def __init__(self,exe,root,fixture,web,port,cert,password,deadline):
        self.q=queue.Queue(maxsize=32);self.deadline=deadline
        env={k:v for k,v in os.environ.items() if not k.upper().startswith(("DOTNET_","ASPNETCORE_","CORECLR_","COMPLUS_","LAP_"))}
        if password is not None:env["LAP_P019_EPHEMERAL_PASSWORD"]=password
        self.p=subprocess.Popen([str(exe),str(root),str(fixture),str(web),str(port),cert],cwd=exe.parent,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,encoding="utf-8",bufsize=1)
        env.pop("LAP_P019_EPHEMERAL_PASSWORD",None)
        def read():
            try:
                while True:
                    line=self.p.stdout.readline(16385)
                    if not line:break
                    if len(line)>16384 or not line.endswith("\n"):self.q.put(None);return
                    self.q.put(json.loads(line))
            except Exception:pass
            finally:self.q.put(None)
        threading.Thread(target=read,daemon=True).start()
    def receive(self,stage,seconds=15):
        remain=min(seconds,self.deadline-time.monotonic());need(remain>0,"DEADLINE")
        try:o=self.q.get(timeout=remain)
        except queue.Empty:raise Hold("HOST_TIMEOUT")
        need(isinstance(o,dict) and o.get("stage")==stage,"HOST_PROTOCOL")
        return o
    def command(self,name,stage,seconds=15):
        need(name in ("SNAPSHOT","BACKUP","STOP") and self.p.poll() is None,"OWNED_CHILD")
        self.p.stdin.write(name+"\n");self.p.stdin.flush();return self.receive(stage,seconds)
    def snap(self):return self.command("SNAPSHOT","SNAPSHOT")
    def stop(self):
        o=self.command("STOP","STOPPING");self.receive("STOPPED",15)
        need(self.p.wait(timeout=5)==0,"GRACEFUL_EXIT");return o

def validate_review_candidate(r):
    # Internal structural/oracle check, not independent receipt acceptance.
    # A successful return never awards a PASS or authorises deletion.
    need(r["schema_version"]==1 and r["provider_requests"]==0,"RECEIPT_SCOPE")
    need([x["id"] for x in r["cases"]]==["R0"+str(i) for i in range(1,10)] and all(x["status"]=="REVIEW_REQUIRED" for x in r["cases"]),"RECEIPT_CASES")
    procs=r["processes"]
    need(len(procs)==2 and procs[0]["pid"]!=procs[1]["pid"] and all(x["exit"]==0 for x in procs) and 0<=procs[1]["startup_ms"]<=30000,"RECEIPT_PROCESSES")
    c={x["id"]:x["observed"] for x in r["cases"]}
    for name,cursor,stock in (("R01",0,10),("R02",1,7),("R04",2,5),("R05",2,5),("R07",3,4),("R08",3,4)):
        check_state(c[name]["state"],cursor,stock)
    need(c["R02"]["initial"]==c["R02"]["negative"]==c["R01"]["state"],"RECEIPT_NEGATIVE")
    need(c["R04"]["state"]==c["R05"]["state"]==c["R06"]["before"]==c["R06"]["duplicate"],"RECEIPT_RESTART")
    check_state(c["R06"]["after"],3,4)
    need(c["R06"]["after"]==c["R07"]["state"]==c["R08"]["state"],"RECEIPT_RESTORE_RECONNECT")
    net=r["network_observations"]
    need(len(net)>=5 and connected(net[0]) and connected(net[-1]) and all(offline(o) for o in net[1:-1]),"RECEIPT_NETWORK")
    need(c["R07"]["integrity"] and c["R07"]["foreign_keys"] and c["R07"]["bytes"]>0 and c["R09"]["cleanup_pending"],"RECEIPT_BACKUP_CLEANUP")

def run():
    need(not SOURCE_ONLY,"SOURCE_ONLY")
    spec=json.loads((HERE/"activation.json").read_text(encoding="utf-8"))
    need(spec.get("activation_enabled") is True and re.fullmatch(r"LAP-P019-[A-Z0-9-]+",spec["operation_id"]),"ACTIVATION")
    # A future reviewed manifest must bind all paths, source/output hashes and
    # privilege/TLS/advisory admission. No manifest is shipped on this branch.
    need(spec["fresh_security_admitted"] is True and spec["tls_admitted"] is True,"ADMISSION")
    for name in ("fixture.json","web/index.html","web/ui.js","web/ui.css"):
        need(sha(local(HERE/name))==spec["source_hashes"][name],"SOURCE_HASH")
    build=local(spec["build_directory"]);exe=local(build/"RecoveryProof.exe")
    expected=spec["output_hashes"]
    entries=list(build.rglob("*"))
    need(len(entries)<=512,"BUILD_ENTRY_CAP")
    for p in entries:local(p)
    actual={p.relative_to(build).as_posix():sha(p) for p in entries if p.is_file()}
    need(actual==expected,"BUILD_HASH_SET")
    root=local(spec["private_session_root"])
    need(not root.exists() and root.parent.is_dir(),"NEW_OWNED_ROOT")
    need(not root.is_relative_to(HERE) and not HERE.is_relative_to(root) and not root.is_relative_to(build) and not build.is_relative_to(root),"PRIVATE_ROOT_SEPARATION")
    # ACL review and same-user medium token are required before activation.
    need(spec["private_parent_acl_admitted"] is True,"PRIVATE_ACL")
    root.mkdir()
    receipt={"schema_version":1,"operation_id":spec["operation_id"],"source_commit":spec["source_commit"],"source_tree":spec["source_tree"],"fixture_sha256":spec["source_hashes"]["fixture.json"],"status":"IN_PROGRESS","started_utc":utc(),"cases":[],"processes":[],"network_observations":[],"state_digests":[],"provider_requests":0,"cleanup":None,"limitations":["Owner observations and local OS state; no live provider probe","Cleanup pending independent receipt review","Not production or full release proof"]}
    journal=root/"receipt.json"
    def save():
        temp=root/"receipt.tmp"
        with temp.open("w",encoding="utf-8") as f:
            json.dump(receipt,f,ensure_ascii=True);f.flush();os.fsync(f.fileno())
        os.replace(temp,journal)
    def case(i,obs):receipt["cases"].append({"id":i,"status":"REVIEW_REQUIRED","observed":obs});save()
    def net(expect):
        o=observed_network();receipt["network_observations"].append({"utc":utc(),**o});save();need(expect(o),"CONNECTIVITY_AMBIGUOUS");return o
    def prompt(msg):
        # Parent job owns a hard 900-second deadline. No automatic retries.
        need(time.monotonic()<deadline,"DEADLINE")
        need(input(msg+" Type CONFIRM: ").strip()=="CONFIRM","OWNER_CANCEL")
        need(time.monotonic()<deadline,"DEADLINE")
    def snapshot(h,cursor,stock):
        o=h.snap();check_state(o["state"],cursor,stock)
        receipt["state_digests"].append(o["state"]["digest"]);save();return o
    def start(password,expected_fresh):
        nonlocal h
        t=time.monotonic()
        h=Host(exe,root,HERE/"fixture.json",HERE/"web",spec["port"],spec["certificate_sha256"],password,deadline)
        receipt["processes"].append({"pid":h.p.pid,"startup_ms":None,"exit":None});save()
        o=h.receive("READY",30);ms=round((time.monotonic()-t)*1000)
        need(o["pid"]==h.p.pid and o["fresh"]==expected_fresh and o["fixture_hash"]==spec["source_hashes"]["fixture.json"],"HOST_IDENTITY")
        receipt["processes"][-1]["startup_ms"]=ms;save()
        return h,o,ms
    def stop(h):
        o=h.stop();receipt["processes"][-1]["exit"]=0;save();return o
    deadline=time.monotonic()+870
    h=None;save()
    try:
        net(connected)
        prompt("Use only your existing ordinary non-elevated browser; no certificate warning bypass")
        password=getpass.getpass("Choose a temporary fictional password of at least 24 characters, including upper/lowercase, digit and symbol: ")
        need(len(password)>=24,"PASSWORD")
        h,ready,_=start(password,True);password=None
        check_state(ready["state"],0,10)
        print("Open https://localhost:"+str(spec["port"])+" in that browser.")
        prompt("Verify trusted HTTPS, sign in as fictional-writer, refresh local state")
        a=snapshot(h,0,10);need(a["counts"].get("login_ok",0)==1 and a["counts"].get("read_ok",0)>=1 and a["keys_protected"],"AUTH")
        case("R01",{"state":a["state"],"trusted_https_owner_attested":True,"ordinary_browser_attested":True,"keys_protected":True})
        prompt("Check denied workspace and missing CSRF; do not execute E01 yet")
        neg=snapshot(h,0,10);need(neg["state"]==a["state"],"NEGATIVE_MUTATION")
        for key in ("scope_denied","csrf_denied"):check_delta(a["counts"],neg["counts"],key)
        prompt("Execute E01 and refresh")
        b=snapshot(h,1,7);check_delta(neg["counts"],b["counts"],"committed")
        case("R02",{"initial":a["state"],"negative":neg["state"],"state":b["state"],"scope_denied":True,"csrf_denied":True,"counts_before":a["counts"],"counts_after_negative":neg["counts"],"counts_after_commit":b["counts"]})
        prompt("Manually disconnect internet while keeping loopback, then record browser connectivity")
        n=net(offline);c=snapshot(h,1,7);check_delta(b["counts"],c["counts"],"browser_offline")
        need(c["state"]==b["state"],"OUTAGE_MUTATION")
        case("R03",{"os":n,"browser_offline":True,"owner_attested":True})
        prompt("Sign out, sign in offline, execute E02, refresh local state and verify map/routing unavailable")
        d=snapshot(h,2,5);net(offline)
        for key in ("logout","login_ok","committed"):check_delta(c["counts"],d["counts"],key)
        case("R04",{"state":d["state"],"offline_login":True,"unavailable_ui_owner_attested":True})
        before=stop(h);need(before["state"]==d["state"],"STOP_STATE")
        pid=h.p.pid;h,ready,ms=start(None,False);net(offline)
        need(h.p.pid!=pid and ms<=30000 and ready["state"]==d["state"] and ready["keys_protected"],"RESTART")
        prompt("Reload page without signing in first; refresh local state")
        persisted=snapshot(h,2,5);need(persisted["counts"].get("read_ok",0)>=1 and persisted["counts"].get("login_ok",0)==0,"PERSISTED_SESSION")
        prompt("Sign out and sign in again offline, then refresh local state")
        e=snapshot(h,2,5);need(e["state"]==persisted["state"] and e["counts"].get("login_ok",0)==1 and e["counts"].get("logout",0)==1,"RESTART_AUTH")
        case("R05",{"state":e["state"],"new_pid":True,"warm_ms":ms,"graceful_exit":True,"persisted_session_read":True,"fresh_offline_login":True,"persisted_counts":persisted["counts"],"fresh_counts":e["counts"]})
        prompt("Replay E02 once and run conflict probe without E03")
        f=snapshot(h,2,5);need(f["state"]==e["state"],"DUPLICATE_MUTATION")
        for key in ("duplicate","conflict"):check_delta(e["counts"],f["counts"],key)
        prompt("Execute E03 and refresh")
        g=snapshot(h,3,4);check_delta(f["counts"],g["counts"],"committed")
        case("R06",{"before":e["state"],"duplicate":f["state"],"after":g["state"]})
        z=h.command("BACKUP","BACKUP",30);need(z["state"]==g["state"] and z["integrity"] and z["foreign_keys"] and z["bytes"]>0,"BACKUP")
        case("R07",{"state":z["state"],"bytes":z["bytes"],"elapsed_ms":z["elapsed_ms"],"integrity":True,"foreign_keys":True})
        prompt("Reconnect internet, record browser connectivity and refresh local state")
        n=net(connected);k=snapshot(h,3,4);check_delta(g["counts"],k["counts"],"browser_online");need(k["state"]==g["state"],"RECONNECT_MUTATION")
        case("R08",{"os":n,"state":k["state"],"browser_online":True,"live_provider_refresh":False})
        stop(h);h=None
        case("R09",{"owned_process_exit":True,"temporary_data_retained_for_review":True,"cleanup_pending":True})
        receipt["cleanup"]="PENDING_SEPARATE_REVIEW"
        validate_review_candidate(receipt)
        receipt["status"]="REVIEW_REQUIRED"
    except (Exception,KeyboardInterrupt) as error:
        # Never publish paths, exception messages, credentials or arbitrary output.
        receipt["status"]="HELD"
        receipt["reason"]=str(error) if isinstance(error,Hold) and re.fullmatch("[A-Z0-9_]+",str(error)) else "LOCAL_FAILURE"
        if h is not None and h.p.poll() is None:
            try:stop(h)
            except Exception:receipt["owned_exit_unknown"]=True
    finally:
        receipt["finished_utc"]=utc();save()
        print("LAP_P019_RECEIPT "+json.dumps(receipt,separators=(",",":")))
    return 0 if receipt["status"]=="REVIEW_REQUIRED" else 2
if __name__=="__main__":
    if SOURCE_ONLY:raise SystemExit("SOURCE_ONLY: recovery worker disabled")
    raise SystemExit(run())
