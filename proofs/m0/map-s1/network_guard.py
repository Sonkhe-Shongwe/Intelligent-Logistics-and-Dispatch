"""C3 deny-only loopback HTTP proxy and sanitised browser request ledger."""
import hashlib,json,re,threading,urllib.parse
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
PROBE="http://s1-deny-probe.invalid/"
LOCAL_PATHS={"/index.html","/proof.css","/proof.mjs","/maplibre-gl.css","/maplibre-gl.mjs","/maplibre-gl-worker.mjs","/maplibre-gl-shared.mjs","/favicon.ico"}
def need(ok,reason):
    if not ok:raise RuntimeError(reason)
def digest(value):return hashlib.sha256(value.encode("utf-8",errors="replace")).hexdigest()
def classify(url,origin):
    if not isinstance(url,str) or len(url)>16384:return "unknown"
    if url==PROBE or url==PROBE+"favicon.ico":return "synthetic_deny_probe"
    if url in ("about:blank","data:,"):return "blank"
    p=urllib.parse.urlsplit(url)
    if p.scheme in ("http","https"):
        if url.startswith(origin+"/"):
            return "local_fixture" if url[len(origin):] in LOCAL_PATHS else "unknown_local_path"
        return "external_http"
    if p.scheme=="blob":
        return "local_blob" if re.fullmatch(re.escape("blob:"+origin+"/")+r"[0-9a-fA-F-]{36}",url) else "unknown_blob"
    if p.scheme=="data":return "data"
    if p.scheme in ("chrome","chrome-untrusted","chrome-error") and not p.username and not p.password:
        return "browser_internal"
    return "unknown"
def safe_url(url,origin):
    c=classify(url,origin)
    p=urllib.parse.urlsplit(url)
    out={"classification":c,"scheme":p.scheme[:24],"url_sha256":digest(url)}
    if c=="local_fixture":out["path"]=url[len(origin):]
    elif c=="synthetic_deny_probe":out["path"]="/synthetic-deny-probe"
    elif c=="browser_internal":out["internal_origin_sha256"]=digest(p.netloc)
    elif p.scheme in ("http","https"):
        out["origin_sha256"]=digest(p.scheme+"://"+p.netloc)
        out["provider_host"]=p.hostname=="tiles.openfreemap.org"
    return out
class DenyProxy:
    def __init__(self):
        self.records=[];self.cap_hit=False;self.forwarded=0;self.lock=threading.Lock()
        owner=self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def deny(self):
                target=self.path
                with owner.lock:
                    if len(owner.records)<256:
                        owner.records.append({"method":self.command,"synthetic_probe":self.command=="GET" and target==PROBE,"target_sha256":digest(target)})
                    else:owner.cap_hit=True
                self.send_response(403)
                self.send_header("Content-Length","0")
                self.send_header("Connection","close")
                self.end_headers()
                self.close_connection=True
            do_CONNECT=deny
            do_GET=deny
            do_POST=deny
            do_HEAD=deny
            do_OPTIONS=deny
            do_PUT=deny
            do_DELETE=deny
            do_PATCH=deny
        self.http=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        self.thread=threading.Thread(target=self.http.serve_forever,daemon=True)
        self.thread.start()
    @property
    def port(self):return self.http.server_port
    def close(self):
        self.http.shutdown();self.thread.join(timeout=3);self.http.server_close()
        need(not self.thread.is_alive(),"PROXY_CLEANUP")
    def snapshot(self):
        with self.lock:return {"denied":list(self.records),"cap_hit":self.cap_hit,"forwarded":self.forwarded}
def ledger(rows,origin,stage):
    need(isinstance(rows,list) and len(rows)<=5000,"LOG_CAP")
    out=[];unexpected=[]
    for row in rows:
        msg=json.loads(row["message"])["message"]
        method=msg.get("method")
        if method not in ("Network.requestWillBeSent","Network.responseReceived"):continue
        p=msg["params"];obj=p["request"] if method=="Network.requestWillBeSent" else p["response"]
        event=safe_url(obj["url"],origin)
        event["event"]="request" if method=="Network.requestWillBeSent" else "response"
        event["type"]=str(p.get("type",""))[:32]
        if method=="Network.responseReceived":event["status"]=obj.get("status")
        else:event["initiator"]=str(p.get("initiator",{}).get("type",""))[:32]
        c=event["classification"]
        permitted=c in ("local_fixture","local_blob","data","blank","browser_internal")
        if stage=="preflight" and c=="synthetic_deny_probe":permitted=method!="Network.responseReceived" or event["status"]==403
        if not permitted:unexpected.append(event)
        if len(out)<512:out.append(event)
        else:raise RuntimeError("NETWORK_EVENT_CAP")
    return {"stage":stage,"events":out,"unexpected":unexpected}
def tests():
    o="http://127.0.0.1:54321"
    pairs=[(o+"/proof.mjs","local_fixture"),(o+"/other","unknown_local_path"),(o+"/proof.mjs?x=1","unknown_local_path"),(o+".evil/proof.mjs","external_http"),("https://tiles.openfreemap.org/styles/liberty","external_http"),(PROBE,"synthetic_deny_probe"),("chrome://newtab/","browser_internal"),("about:blank","blank"),("data:,","blank"),("blob:"+o+"/12345678-1234-1234-1234-123456789abc","local_blob"),("blob:https://example.invalid/12345678-1234-1234-1234-123456789abc","unknown_blob"),("file:///tmp/private","unknown"),("chrome-extension://example/test","unknown")]
    for u,c in pairs:need(classify(u,o)==c,"NETWORK_CLASSIFICATION_TEST")
    return len(pairs)
