"""D268 single private regional input. No routing, cloud, or package installation."""
import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zlib

ID = 'REGIONAL-CAPETOWN-01'
BASE = 'https://download.bbbike.org/osm/bbbike/CapeTown/'
FILES = {'polygon': 'CapeTown.poly', 'checksum': 'CHECKSUM.txt', 'head': 'CapeTown.osm.pbf', 'graph': 'CapeTown.osm.pbf'}
CAP = 64 * 1024 * 1024
META = 64 * 1024
BLOCK = 32 * 1024 * 1024
MEMORY = 256 * 1024 * 1024
CONTROLS = ((18.467992,-34.1059306),(18.470195,-34.1066855),(18.4689818,-34.1061502))
REL = '.runtime/routing/' + ID


def need(ok, code):
    if not ok:
        raise ValueError(code)


def safe(exc):
    return str(exc) if type(exc) is ValueError and re.fullmatch(r'[A-Z0-9_]{1,80}',str(exc)) else type(exc).__name__


def write_json(path, obj):
    tmp = path.with_name(path.name + '.tmp')
    with tmp.open('x',encoding='utf-8') as f:
        json.dump(obj,f,sort_keys=True)
    tmp.replace(path)


def plain(path):
    if path.exists() or path.is_symlink():
        s = path.lstat()
        need(not stat.S_ISLNK(s.st_mode) and not (getattr(s,'st_file_attributes',0)&0x400),'LINKED_PATH')


def root_path(create=False):
    repo = Path(__file__).absolute().parents[2]
    for p in (repo,*repo.parents): plain(p)
    def git(*args):
        return subprocess.run(['git',*args],cwd=repo,capture_output=True,text=True,timeout=15)
    top=git('rev-parse','--show-toplevel')
    need(top.returncode==0 and Path(top.stdout.strip()).resolve()==repo.resolve(),'CANONICAL_CHECKOUT')
    origin=git('remote','get-url','origin')
    need(origin.returncode==0 and origin.stdout.strip().lower().removesuffix('.git') in ('https://github.com/sonkhe-shongwe/intelligent-logistics-and-dispatch','git@github.com:sonkhe-shongwe/intelligent-logistics-and-dispatch'),'CANONICAL_ORIGIN')
    tracked=git('ls-files','--',REL)
    need(tracked.returncode==0 and not tracked.stdout.strip(),'TRACKED_PATH')
    for p in (repo/'.runtime',repo/'.runtime/routing',repo/REL): plain(p)
    need(git('check-ignore','-q','--',REL+'/receipt.json').returncode==0,'NOT_IGNORED')
    root=repo/REL
    if create:
        need(not root.exists(),'SESSION_ALREADY_CLAIMED')
        for p in (repo/'.runtime',repo/'.runtime/routing'):
            p.mkdir(mode=0o700,exist_ok=True); plain(p)
        root.mkdir(mode=0o700)
    else:
        need(root.is_dir() and (root/'claim.json').is_file(),'NO_CLAIM')
    return root


def checksum(raw):
    text=raw.decode('ascii'); matches=[]
    for line in text.splitlines():
        m=re.fullmatch(r'([a-fA-F0-9]{32})\s+\*?(?:\./)?CapeTown\.osm\.pbf',line.strip())
        if m: matches.append(m[1].lower())
    need(len(matches)==1,'CHECKSUM_ENTRY')
    return matches[0]


def orient(a,b,c): return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def segments_touch(a,b,c,d):
    if max(a[0],b[0])<min(c[0],d[0]) or max(c[0],d[0])<min(a[0],b[0]) or max(a[1],b[1])<min(c[1],d[1]) or max(c[1],d[1])<min(a[1],b[1]): return False
    return orient(a,b,c)*orient(a,b,d)<=0 and orient(c,d,a)*orient(c,d,b)<=0


def distance_segment(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]
    t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy)))
    return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)


def polygon(raw):
    lines=[x.strip() for x in raw.decode('ascii').splitlines() if x.strip()]
    # Support one simple closed exterior ring. Hold unsupported holes/multi-rings.
    need(7<=len(lines)<=516 and lines[-2:]==['END','END'] and not lines[1].startswith('!'),'POLYGON_FORMAT')
    pts=[]
    for line in lines[2:-2]:
        words=line.split(); need(len(words)==2,'POLYGON_FORMAT')
        x,y=map(float,words)
        need(math.isfinite(x) and math.isfinite(y) and 17<=x<=20 and -36<=y<=-32,'POLYGON_SCOPE')
        pts.append((x,y))
    need(len(pts)>=4 and pts[0]==pts[-1] and len(set(pts[:-1]))==len(pts)-1,'POLYGON_RING')
    edges=list(zip(pts,pts[1:])); n=len(edges)
    for i,(a,b) in enumerate(edges):
        for j in range(i+2,n):
            if i==0 and j==n-1: continue
            need(not segments_touch(a,b,*edges[j]),'POLYGON_INTERSECTION')
    # Conservative local planar margin (degree scales below actual regional scales).
    scale=(110000*math.cos(math.radians(max(abs(y) for x,y in pts))),110000)
    def xy(p): return (p[0]*scale[0],p[1]*scale[1])
    margins=[]
    for p in CONTROLS:
        x,y=p; inside=False
        for a,b in edges:
            if (a[1]>y)!=(b[1]>y) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]: inside=not inside
        margin=min(distance_segment(xy(p),xy(a),xy(b)) for a,b in edges)
        need(inside and margin>=2000,'POLYGON_COVERAGE')
        margins.append(int(margin))
    return min(margins)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None


def fetch(root,phase):
    need(phase in FILES,'PHASE')
    with (root/('attempt-'+phase)).open('x') as f: f.write('claimed\n')
    url=BASE+FILES[phase]; cap=CAP if phase in ('head','graph') else META
    method='HEAD' if phase=='head' else 'GET'
    req=urllib.request.Request(url,method=method,headers={'Accept-Encoding':'identity','User-Agent':'LaPioche-Logistique-bounded-reference/1.0','Cache-Control':'no-cache'})
    opener=urllib.request.build_opener(NoRedirect()) # standard configured proxy/TLS, no redirect
    try:
        with opener.open(req,timeout=30) as r:
            need(r.status==200 and r.geturl()==url,'HTTP_POLICY')
            need(r.headers.get('Content-Encoding','identity').lower()=='identity','CONTENT_ENCODING')
            lengths=r.headers.get_all('Content-Length',[])
            need(len(lengths)<=1,'CONTENT_LENGTH')
            size=None
            if lengths:
                need(bool(re.fullmatch(r'[0-9]{1,12}',lengths[0])),'CONTENT_LENGTH')
                size=int(lengths[0]); need(0<size<=cap,'CONTENT_CAP')
            if phase=='head':
                need(size is not None,'HEAD_LENGTH')
                write_json(root/'head.json',{'bytes':size}); return
            if phase=='graph':
                expected=json.loads((root/'head.json').read_text())['bytes']
                need(size is None or size==expected,'GET_LENGTH_CHANGED')
            out=root/('graph.part' if phase=='graph' else FILES[phase])
            n=0
            with out.open('xb') as f:
                while True:
                    chunk=r.read(min(65536,cap+1-n))
                    if not chunk: break
                    n+=len(chunk); need(n<=cap,'CONTENT_CAP'); f.write(chunk)
            need(n>0 and (size is None or n==size),'TRUNCATED')
            if phase=='graph': need(n==expected,'GET_LENGTH_CHANGED')
    except urllib.error.HTTPError as e:
        raise ValueError('HTTP_'+str(e.code)) from None


def varint(data,i):
    v=0
    for k in range(10):
        need(i<len(data),'PBF_VARINT'); b=data[i]; i+=1
        v|=(b&127)<<(7*k)
        if b<128:
            need(k<9 or b<=1,'PBF_VARINT'); return v,i
    raise ValueError('PBF_VARINT')


def fields(data):
    data=memoryview(data); i=0
    while i<len(data):
        tag,i=varint(data,i); k,w=tag>>3,tag&7
        need(0<k<2**29,'PBF_FIELD')
        if w==0: value,i=varint(data,i)
        elif w in (1,2,5):
            if w==2: n,i=varint(data,i)
            else: n=8 if w==1 else 4
            need(i+n<=len(data),'PBF_LENGTH'); value=data[i:i+n]; i+=n
        else: raise ValueError('PBF_WIRE')
        yield k,w,value


def unique(data,allowed):
    out={}
    for k,w,v in fields(data):
        need(k in allowed and k not in out and w==allowed[k],'PBF_SCHEMA'); out[k]=v
    return out


def decode_blob(data):
    b=unique(data,{1:2,2:0,3:2})
    need((1 in b)!=(3 in b),'PBF_ENCODING')
    if 1 in b:
        need(0<len(b[1])<=BLOCK and (2 not in b or b[2]==len(b[1])),'PBF_RAW_SIZE'); return b[1]
    n=b.get(2,0); need(0<n<=BLOCK,'PBF_RAW_SIZE')
    d=zlib.decompressobj(); raw=d.decompress(b[3],n+1)
    need(len(raw)==n and d.eof and not d.unused_data and not d.unconsumed_tail,'PBF_ZLIB'); return raw


def header(raw):
    required=set(); stamps=[]
    for k,w,v in fields(raw):
        need(k in (1,4,5,16,17,32,33,34),'PBF_HEADER_FIELD')
        if k in (4,5):
            need(w==2 and len(v)<=128,'PBF_FEATURE')
            feature=bytes(v)
            need(feature!=b'HistoricalInformation','HISTORICAL_DATA')
            if k==4: required.add(feature)
        elif k==32:
            need(w==0,'PBF_SNAPSHOT'); stamps.append(v)
    need(b'OsmSchema-V0.6' in required and required<={b'OsmSchema-V0.6',b'DenseNodes'},'PBF_REQUIRED_FEATURE')
    need(len(stamps)==1 and 0<stamps[0]<=time.time()+86400,'PBF_SNAPSHOT')
    return datetime.datetime.fromtimestamp(stamps[0],datetime.timezone.utc).isoformat()


def info(raw,dense):
    for k,w,v in fields(raw):
        need(k not in (3,4,5),'CONTRIBUTOR_METADATA')
        need(k in (1,2,6) and w in ((0,2) if dense else (0,)),'PBF_INFO_FIELD')
        if k==6:
            need(v==1 if w==0 else all(b==1 for b in v),'HISTORICAL_DATA')


def audit_group(raw,counts):
    for k,w,v in fields(raw):
        need(k in (1,2,3,4) and w==2,'PBF_GROUP_OR_CHANGESET')
        if k==2:
            ids=0
            for a,b,c in fields(v):
                need(a in (1,5,8,9,10) and b in (0,2),'PBF_DENSE_FIELD')
                if a==5: need(b==2,'PBF_DENSE_INFO'); info(c,True)
                if a==1:
                    if b==0: ids+=1
                    else:
                        j=0
                        while j<len(c): _,j=varint(c,j); ids+=1
            need(ids>0,'PBF_DENSE_EMPTY'); counts['nodes']+=ids
        else:
            for a,b,c in fields(v):
                need(a in ({1,2,3,4,8,9} if k==1 else {1,2,3,4,8,9,10}),'PBF_ENTITY_FIELD')
                if a==4: need(b==2,'PBF_INFO'); info(c,False)
            counts[{1:'nodes',3:'ways',4:'relations'}[k]]+=1


def peak_memory():
    if os.name=='nt':
        import ctypes
        from ctypes import wintypes
        class Counters(ctypes.Structure):
            _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD)]+[(x,ctypes.c_size_t) for x in ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage')]
        c=Counters(); c.cb=ctypes.sizeof(c)
        kernel=ctypes.WinDLL('kernel32'); kernel.GetCurrentProcess.restype=wintypes.HANDLE
        api=ctypes.WinDLL('psapi').GetProcessMemoryInfo
        api.argtypes=[wintypes.HANDLE,ctypes.POINTER(Counters),wintypes.DWORD]; api.restype=wintypes.BOOL
        need(api(kernel.GetCurrentProcess(),ctypes.byref(c),c.cb),'MEMORY_MEASURE')
        return max(c.PeakWorkingSetSize,c.PeakPagefileUsage)
    import resource
    n=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return n if sys.platform=='darwin' else n*1024


def audit(path):
    need(0<path.stat().st_size<=CAP,'GRAPH_SIZE')
    counts={'nodes':0,'ways':0,'relations':0}; blocks=0; snapshot=None
    with path.open('rb') as f:
        while True:
            size=f.read(4)
            if not size: break
            need(len(size)==4,'PBF_FRAME'); n=struct.unpack('>I',size)[0]; need(0<n<=META,'PBF_FRAME')
            raw=f.read(n); need(len(raw)==n,'PBF_TRUNCATED'); h=unique(raw,{1:2,2:2,3:0})
            n=h.get(3,0); need(0<n<=BLOCK,'PBF_BLOB_SIZE')
            need(h.get(1)==(b'OSMHeader' if blocks==0 else b'OSMData'),'PBF_BLOCK_TYPE')
            blob=f.read(n); need(len(blob)==n,'PBF_TRUNCATED'); data=decode_blob(blob)
            if blocks==0: snapshot=header(data)
            else:
                groups=0; tables=0
                for k,w,v in fields(data):
                    need(k in (1,2,17,18,19,20),'PBF_PRIMITIVE_FIELD')
                    if k==1: need(w==2,'PBF_STRINGTABLE'); tables+=1
                    elif k==2: need(w==2,'PBF_GROUP'); audit_group(v,counts); groups+=1
                    else: need(w==0,'PBF_PRIMITIVE_FIELD')
                need(tables==1 and groups>0,'PBF_PRIMITIVE_BLOCK')
            blocks+=1; need(peak_memory()<=MEMORY,'AUDIT_MEMORY_TARGET')
            del blob,data
    need(blocks>1 and counts['nodes']>0 and counts['ways']>0,'PBF_EMPTY')
    return {'snapshot':snapshot,'blocks':blocks,'counts':counts,'contributor_fields':'ABSENT_IN_SCANNED_INFO','peak_bytes':peak_memory(),'scope':'framing_and_metadata_only'}


def worker(root,phase):
    phases=('polygon','checksum','head','graph','audit')
    need(phase in phases,'PHASE')
    r=json.loads((root/'receipt.json').read_text())
    need(r.get('status')=='CLAIMED' and r.get('id')==ID,'SESSION_CLOSED')
    need(all((root/('attempt-'+p)).is_file() for p in phases[:phases.index(phase)]),'PHASE_ORDER')
    if phase in ('head','graph','audit'):
        need(r.get('polygon_margin_lower_estimate_m',0)>=2000 and bool(r.get('supplier_md5')),'METADATA_NOT_FROZEN')
    if phase=='audit':
        with (root/'attempt-audit').open('x') as f: f.write('claimed\n')
        write_json(root/'audit.json',audit(root/'graph.part'))
    else: fetch(root,phase)


def run_phase(phase,timeout):
    need(timeout>0,'SESSION_TIME')
    try:
        p=subprocess.run([sys.executable,'-I',str(Path(__file__).absolute()),'--worker',phase],capture_output=True,text=True,timeout=timeout)
    except subprocess.TimeoutExpired: raise ValueError('TIME_'+phase.upper()) from None
    if p.returncode!=0:
        reason=p.stdout.strip()
        raise ValueError(reason if re.fullmatch(r'[A-Z0-9_]{1,80}',reason) else 'WORKER_FAILED')


def hashes(path):
    md5=hashlib.md5(usedforsecurity=False); sha=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(65536),b''): md5.update(b); sha.update(b)
    return md5.hexdigest(),sha.hexdigest()


def session(root,run=run_phase):
    receipt={'id':ID,'status':'CLAIMED','source':BASE+FILES['graph'],'attribution':'OpenStreetMap contributors; ODbL 1.0; BBBike extract','scope':'input_only_no_routing'}
    write_json(root/'claim.json',{'id':ID,'authority':'D-268','utc':datetime.datetime.now(datetime.timezone.utc).isoformat()})
    write_json(root/'receipt.json',receipt)
    end=time.monotonic()+300
    def network(phase,limit): run(phase,min(limit,end-time.monotonic())); need(time.monotonic()<=end,'SESSION_TIME')
    partial=root/'graph.part'
    try:
        network('polygon',30); raw=(root/FILES['polygon']).read_bytes(); need(0<len(raw)<=META,'POLYGON_CAP')
        margin=polygon(raw)
        network('checksum',30); cs=(root/FILES['checksum']).read_bytes(); need(0<len(cs)<=META,'CHECKSUM_CAP')
        md5=checksum(cs)
        receipt.update(polygon_margin_lower_estimate_m=margin,polygon_sha256=hashlib.sha256(raw).hexdigest(),supplier_md5=md5,checksum_manifest_sha256=hashlib.sha256(cs).hexdigest())
        write_json(root/'receipt.json',receipt)
        network('head',30); expected=json.loads((root/'head.json').read_text())['bytes']; need(type(expected) is int and 0<expected<=CAP,'HEAD_LENGTH')
        network('graph',180); need(partial.stat().st_size==expected,'GET_LENGTH_CHANGED')
        actual,sha=hashes(partial); need(actual==md5,'CHECKSUM_MISMATCH')
        run('audit',300); result=json.loads((root/'audit.json').read_text()); need(result['peak_bytes']<=MEMORY,'AUDIT_MEMORY_TARGET')
        need(hashes(partial)==(actual,sha) and partial.stat().st_size==expected,'GRAPH_CHANGED')
        final=root/FILES['graph']; need(not final.exists(),'OUTPUT_EXISTS'); partial.rename(final)
        receipt.update(result,bytes=expected,sha256=sha,status='VALIDATED_INPUT_ONLY')
    except (Exception,KeyboardInterrupt) as e:
        receipt.update(status='HELD',reason=safe(e))
        if partial.is_file() and not partial.is_symlink(): partial.unlink()
    write_json(root/'receipt.json',receipt); return receipt


def main():
    if len(sys.argv)==3 and sys.argv[1]=='--worker':
        try: worker(root_path(),sys.argv[2])
        except Exception as e: print(safe(e)); return 1
        return 0
    need(sys.argv[1:]==['--start'],'EXPLICIT_START_REQUIRED')
    root=root_path(create=True); result=session(root)
    print(json.dumps(result,sort_keys=True)); return 0 if result['status']=='VALIDATED_INPUT_ONLY' else 1


if __name__=='__main__':
    try: sys.exit(main())
    except Exception as e: print(json.dumps({'id':ID,'status':'HELD','reason':safe(e)})); sys.exit(1)
