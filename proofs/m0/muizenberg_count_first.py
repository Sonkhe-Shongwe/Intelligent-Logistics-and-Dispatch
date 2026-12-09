"""D255 count-first acquisition; standard library, no routing requests or retries."""
import datetime as dt
import hashlib
import http.client
import json
from pathlib import Path
import re
import socket
import ssl
import subprocess
import sys
import time
from email.utils import parsedate_to_datetime
import urllib.parse
from muizenberg_graph_intake import HOST, QUERY, CAP, inspect, require, unique
from muizenberg_http_diagnostic import http_failure

RELATIVE = '.runtime/routing/OSM-D255-MUIZENBERG-01'
COUNT = '[out:json][timeout:30][maxsize:33554432];way["highway"](-34.11578,18.457,-34.09683,18.48119);out count;'
FULL = QUERY.replace('[timeout:30][maxsize:33554432]', '[timeout:90][maxsize:134217728]', 1)
LIMITS = {'count':(COUNT,16384,60,15,90), 'graph':(FULL,CAP,120,30,180)}


def save(path, value):
    with path.open('x', encoding='utf-8') as f:
        json.dump(value, f, ensure_ascii=True)


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def count_receipt(raw):
    require(0 < len(raw) <= 16384, 'COUNT_BYTE_CAP')
    d = json.loads(raw.decode('utf-8'), object_pairs_hook=unique)
    require(isinstance(d,dict) and 'remark' not in d, 'COUNT_INCOMPLETE')
    stamp = d['osm3s']['timestamp_osm_base']
    require(isinstance(stamp,str) and stamp.endswith('Z'), 'COUNT_TIMESTAMP')
    dt.datetime.fromisoformat(stamp.replace('Z','+00:00'))
    e = d['elements']
    require(isinstance(e,list) and len(e)==1 and isinstance(e[0],dict), 'COUNT_SHAPE')
    require(e[0].get('type')=='count' and type(e[0].get('id')) is int and e[0]['id']==0 and set(e[0])=={'type','id','tags'}, 'COUNT_ELEMENT')
    t=e[0]['tags']
    require(isinstance(t,dict) and {'nodes','ways','relations','total'}<=set(t)<= {'nodes','ways','relations','areas','total'}, 'COUNT_TAGS')
    require(all(isinstance(v,str) and re.fullmatch(r'[0-9]{1,12}',v) for v in t.values()), 'COUNT_NUMBERS')
    n={k:int(v) for k,v in t.items()}
    require(n['nodes']==n['relations']==n.get('areas',0)==0 and n['ways']==n['total'] and 0<n['ways']<=50000, 'COUNT_LIMIT_OR_MISMATCH')
    return {'status':'COUNT_ONLY','ways':n['ways'],'snapshot':stamp,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}


def delay_after(header, now):
    if header is None:
        return 60
    try:
        if re.fullmatch(r'[0-9]{1,6}',header):
            seconds=int(header)
        else:
            when=parsedate_to_datetime(header)
            if when.tzinfo is None:
                return None
            seconds=(when-now).total_seconds()
        delay=max(60,int(seconds)+1)
        return delay if delay<=120 else None
    except (ValueError,TypeError,OverflowError):
        return None


def root_path():
    repo=Path(__file__).resolve().parents[2]
    require(subprocess.run(['git','check-ignore','-q','--',RELATIVE],cwd=repo).returncode==0,'NOT_IGNORED')
    require(not subprocess.check_output(['git','ls-files','--',RELATIVE],cwd=repo).strip(),'TRACKED_PATH')
    for p in (repo/'.runtime',repo/'.runtime/routing',repo/RELATIVE):
        require(not p.is_symlink() and not (hasattr(p,'is_junction') and p.is_junction()),'LINKED_PATH')
        p.mkdir(mode=0o700,exist_ok=True)
    return repo/RELATIVE


def mark(folder, stage, start):
    with (folder/'stages.jsonl').open('a',encoding='utf-8') as f:
        f.write(json.dumps({'stage':stage,'elapsed_seconds':round(time.monotonic()-start,3)})+'\n')


def connect(folder,start):
    mark(folder,'DNS',start)
    addresses=socket.getaddrinfo(HOST,443,type=socket.SOCK_STREAM)
    deadline=start+15
    mark(folder,'TCP',start)
    raw=None
    last=None
    for family,kind,proto,_,address in addresses:
        remaining=deadline-time.monotonic()
        if remaining<=0:
            raise TimeoutError('connect deadline')
        raw=socket.socket(family,kind,proto)
        try:
            raw.settimeout(remaining)
            raw.connect(address)
            break
        except OSError as exc:
            last=exc
            raw.close()
            raw=None
    if raw is None:
        raise last or OSError('no address')
    try:
        mark(folder,'TLS',start)
        remaining=deadline-time.monotonic()
        if remaining<=0:
            raise TimeoutError('connect deadline')
        raw.settimeout(remaining)
        return ssl.create_default_context().wrap_socket(raw,server_hostname=HOST)
    except BaseException:
        raw.close()
        raise


def read_body(response, cap):
    require(response.status==200,'HTTP_NOT_200')
    require(response.getheader('Content-Encoding','identity').lower()=='identity','ENCODING')
    require(response.getheader('Content-Type','').split(';')[0].strip().lower()=='application/json','CONTENT_TYPE')
    size=response.getheader('Content-Length')
    require(size is None or (re.fullmatch(r'[0-9]{1,12}',size) and 0<int(size)<=cap),'BYTE_CAP')
    raw=response.read(cap+1)
    require(0<len(raw)<=cap and (size is None or len(raw)==int(size)),'BYTE_CAP_OR_TRUNCATED')
    return raw


def attempt(root, phase):
    require(phase in LIMITS and (root/'run.json').is_file() and (root/f'permit-{phase}.json').is_file(),'NO_PERMIT')
    if phase=='graph':
        first=load(root/'count/result.json')
        require(first['outcome']=='COUNT_ONLY' and 0<first['receipt']['ways']<=50000 and type(first['delay_seconds']) is int and 60<=first['delay_seconds']<=120,'COUNT_GATE')
    folder=root/phase
    folder.mkdir(mode=0o700)
    query,cap,header_timeout,body_timeout,_=LIMITS[phase]
    start=time.monotonic()
    conn=http.client.HTTPSConnection(HOST,timeout=15)
    sock=response=None
    try:
        sock=connect(folder,start)
        conn.sock=sock
        conn.auto_open=0
        save(folder/'claim.json',{'authority':'D-255','phase':phase,'utc':dt.datetime.now(dt.timezone.utc).isoformat()})
        mark(folder,'SEND',start)
        sock.settimeout(15)
        body=urllib.parse.urlencode({'data':query}).encode('ascii')
        conn.request('POST','/api/interpreter',body=body,headers={'Content-Type':'application/x-www-form-urlencoded','Accept':'application/json','Accept-Encoding':'identity','User-Agent':'LaPioche-Portfolio-Reference/1.0','Connection':'close'})
        mark(folder,'HEADERS',start)
        sock.settimeout(header_timeout)
        response=conn.getresponse()
        save(folder/'http_status.json',{'http_status':response.status})
        mark(folder,'BODY',start)
        sock.settimeout(body_timeout)
        if response.status!=200:
            result={'outcome':'HTTP_FAILURE','diagnostic':http_failure(response)}
        else:
            raw=read_body(response,cap)
            mark(folder,'VALIDATION',start)
            if phase=='count':
                result={'outcome':'COUNT_ONLY','receipt':count_receipt(raw),'delay_seconds':delay_after(response.getheader('Retry-After'),dt.datetime.now(dt.timezone.utc))}
            else:
                receipt=inspect(raw)
                with (folder/'graph.json').open('xb') as f:
                    f.write(raw)
                require(hashlib.sha256((folder/'graph.json').read_bytes()).hexdigest()==receipt['sha256'],'WRITE_VERIFY')
                result={'outcome':'STRUCTURE_ONLY','receipt':receipt}
        mark(folder,'COMPLETE',start)
        save(folder/'result.json',result)
        return result
    except Exception as exc:
        code=str(exc) if isinstance(exc,ValueError) and re.fullmatch(r'[A-Z0-9_]{1,64}',str(exc)) else type(exc).__name__
        save(folder/'failure.json',{'error':code})
        raise
    finally:
        if response is not None:
            response.close()
        conn.close()
        if sock is not None:
            sock.close()


def launch(phase):
    return subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),'--phase',phase],timeout=LIMITS[phase][4]).returncode


def run(root):
    save(root/'run.json',{'authority':'D-255','max_requests':2,'retries':0})
    results=[]
    terminal='HELD'
    for phase in ('count','graph'):
        save(root/f'permit-{phase}.json',{'phase':phase})
        folder=root/phase
        try:
            code=launch(phase)
        except subprocess.TimeoutExpired:
            code=-1
        result={'outcome':'UNKNOWN_OR_FAILED_NO_RETRY'}
        if code==0 and (folder/'result.json').is_file():
            result=load(folder/'result.json')
        for name in ('http_status.json','failure.json'):
            if (folder/name).is_file():
                result.update(load(folder/name))
        if (folder/'stages.jsonl').is_file():
            result['stages']=[json.loads(line) for line in (folder/'stages.jsonl').read_text().splitlines()]
        result['phase']=phase
        results.append(result)
        if phase=='graph':
            if result['outcome']=='STRUCTURE_ONLY':
                terminal='STRUCTURE_ONLY'
            break
        delay=result.get('delay_seconds')
        if result['outcome']!='COUNT_ONLY' or type(delay) is not int or not 60<=delay<=120:
            break
        print('Count passed:',result['receipt']['ways'],'highway ways. Waiting',delay,'seconds before one full graph request.',flush=True)
        time.sleep(delay)
    summary={'authority':'D-255','status':terminal,'phases':results,'http_claims':sum((root/p/'claim.json').is_file() for p in LIMITS),'actual_parity':'NOT_RUN'}
    save(root/'terminal.json',summary)
    print(json.dumps(summary,ensure_ascii=True))
    return 0 if terminal=='STRUCTURE_ONLY' else 1


if __name__=='__main__':
    try:
        if sys.argv[1:]==['--acquire']:
            raise SystemExit(run(root_path()))
        if len(sys.argv)==3 and sys.argv[1]=='--phase' and sys.argv[2] in LIMITS:
            attempt(root_path(),sys.argv[2])
            raise SystemExit(0)
        raise SystemExit('Use --acquire only for approved D255 session.')
    except Exception as exc:
        print('HELD:',type(exc).__name__,'; preserve local evidence; no replay.')
        raise SystemExit(1)
