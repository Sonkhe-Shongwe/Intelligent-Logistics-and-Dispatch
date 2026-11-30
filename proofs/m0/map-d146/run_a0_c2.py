"""D-146 A0 C2: one publisher-source-verified metadata GET only; no map or archive bytes."""
import os,sys,json,re,hashlib,base64,ssl,http.client,subprocess,time,datetime
OP="LAP-P011-D146-A0-C2-20261130"
BRANCH="qa/p0-11-map-metadata-d146-a0-c2-20261130"
HOST="build-metadata.protomaps.dev"
PATH="/builds.json"
LIMIT=2*1024*1024
R={"operation_id":OP,"activation_sha":os.getenv("GITHUB_SHA"),"run_id":os.getenv("GITHUB_RUN_ID"),"run_attempt":os.getenv("GITHUB_RUN_ATTEMPT"),"status":"HELD","requests":[],"archive_requests":0,"binary_requests":0,"npm_invocations":0,"decoded_bytes":0,"publisher_source":{"repository":"protomaps/basemaps","commit":"42ffaaa4a85a41bfcb23e43cc0f5b492a5eca123","path":"app/src/Builds.tsx","blob":"c97e46796841466787bade9df8e9eaaf91608fc2"}}
START=time.monotonic()
class Hold(Exception):pass
def need(b,c):
    if not b:raise Hold(c)
def digest(b):return hashlib.sha256(b).hexdigest()
def child():
    row={"url":"https://"+HOST+PATH,"method":"GET","bytes":0};out={"ok":False,"row":row}
    conn=http.client.HTTPSConnection(HOST,timeout=19,context=ssl.create_default_context())
    try:
        conn.request("GET",PATH,headers={"Accept":"application/json","Accept-Encoding":"identity","User-Agent":"LaPioche-D146-A0-C2-metadata/1","Connection":"close"})
        resp=conn.getresponse();row["status"]=resp.status
        need(resp.status==200,"HTTP_STATUS")
        ct=resp.getheader("Content-Type","").split(";")[0].strip().lower();row["content_type"]=ct
        need(ct=="application/json","CONTENT_TYPE")
        need(resp.getheader("Content-Encoding","identity").lower()=="identity","ENCODING")
        cl=resp.getheader("Content-Length");row["declared_content_length"]=cl
        if cl is not None:need(cl.isdigit() and int(cl)<=LIMIT,"CONTENT_LENGTH")
        data=bytearray()
        while True:
            cap=LIMIT-len(data)
            if cap==0:need(resp.length==0 or resp.isclosed(),"BYTE_CAP");break
            chunk=resp.read1(min(16384,cap))
            if not chunk:break
            data.extend(chunk);row["bytes"]=len(data)
        row["sha256"]=digest(data)
        out.update(ok=True,data=base64.b64encode(data).decode("ascii"))
    except Hold as e:out["error"]=str(e)
    except Exception as e:out["error"]="FETCH_"+type(e).__name__
    finally:conn.close()
    return out
def pairs(p):
    d={}
    for k,v in p:
        need(k not in d,"DUPLICATE_JSON_KEY");d[k]=v
    return d
def parse(data):
    need(bool(data),"EMPTY_BODY")
    try:return json.loads(data.decode("utf-8",errors="strict"),object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(Hold("NONFINITE_JSON")))
    except (UnicodeError,json.JSONDecodeError):raise Hold("INVALID_JSON") from None
def main():
    need(sys.platform=="win32" and os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and os.getenv("RUNNER_OS")=="Windows" and os.getenv("RUNNER_ARCH")=="X64" and os.getenv("GITHUB_REPOSITORY")=="Sonkhe-Shongwe/Intelligent-Logistics-and-Dispatch" and os.getenv("GITHUB_EVENT_NAME")=="push" and os.getenv("GITHUB_REF")=="refs/heads/"+BRANCH and R["run_attempt"]=="1" and os.getenv("LAP_PUBLIC_PILOT")=="true" and os.getenv("LAP_D146_APPROVAL")==OP,"APPROVAL_RUNNER")
    row={"url":"https://"+HOST+PATH,"method":"GET","bytes":0};R["requests"].append(row);t=time.monotonic()
    try:p=subprocess.run([sys.executable,"-B",__file__,"--owned-fetch"],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=20,check=False)
    except subprocess.TimeoutExpired:
        row["timeout"]=True;R["decoded_bytes_upper_bound"]=LIMIT;raise Hold("REQUEST_DEADLINE")
    row["elapsed_seconds"]=round(time.monotonic()-t,6)
    need(len(p.stdout)<=3*1024*1024,"CHILD_OUTPUT_CAP")
    out=json.loads(p.stdout);row.update(out["row"]);R["decoded_bytes"]=row["bytes"]
    need(p.returncode==0 and out.get("ok"),out.get("error","FETCH_CHILD"))
    data=base64.b64decode(out["data"],validate=True);need(len(data)==row["bytes"] and len(data)<=LIMIT and digest(data)==row["sha256"],"BODY_HASH")
    records=parse(data);need(isinstance(records,list) and 0<len(records)<=2000,"LIST_SHAPE")
    seen=set();valid=[];excluded=0;today=datetime.datetime.now(datetime.timezone.utc).date()
    for x in records:
        need(isinstance(x,dict),"RECORD_SHAPE")
        key=x.get("key");ver=x.get("version");size=x.get("size");uploaded=x.get("uploaded");b3=x.get("b3sum")
        if not isinstance(key,str) or not re.fullmatch(r"[0-9]{8}\.pmtiles",key) or not isinstance(ver,str) or not re.fullmatch(r"4\.[0-9]+\.[0-9]+",ver) or type(size) is not int or not 0<size<=10**12 or not isinstance(b3,str) or not re.fullmatch(r"[0-9a-fA-F]{64}",b3) or not isinstance(uploaded,str):
            excluded+=1;continue
        try:
            day=datetime.datetime.strptime(key[:8],"%Y%m%d").date()
            stamp=datetime.datetime.fromisoformat(uploaded.replace("Z","+00:00"))
        except ValueError:excluded+=1;continue
        if stamp.tzinfo is None or day>today or stamp.date()>today or day>stamp.date():excluded+=1;continue
        need(key not in seen,"DUPLICATE_BUILD");seen.add(key)
        valid.append({"key":key,"date":day.isoformat(),"uploaded":stamp.isoformat(),"version":ver,"declared_bytes":size,"b3sum":b3.lower(),"archive_url_metadata_only":"https://build.protomaps.com/"+key,"days_since_build":(today-day).days})
    valid.sort(key=lambda x:x["key"],reverse=True)
    R.update(total_records=len(records),excluded_records=excluded,verified_schema_records=len(valid),recent_candidates=valid[:10])
    need(bool(valid) and valid[0]["days_since_build"]<=7,"NO_RECENT_HASHED_V4_BUILD")
    R["candidate"]=valid[0];R["status"]="A0_C2_REVIEW_REQUIRED"
if __name__=="__main__" and sys.argv[1:]==["--owned-fetch"]:
    out=child();print(json.dumps(out,separators=(",",":")),flush=True);sys.exit(0 if out["ok"] else 1)
if __name__=="__main__":
    try:main()
    except Hold as e:R["error"]=str(e)
    except Exception as e:R["error"]="UNEXPECTED_"+type(e).__name__
    finally:
        R["elapsed_seconds"]=round(time.monotonic()-START,6)
        print("LAP_D146_A0_C2_RECEIPT "+json.dumps(R,separators=(",",":")),flush=True)
    sys.exit(0 if R["status"]=="A0_C2_REVIEW_REQUIRED" else 1)
