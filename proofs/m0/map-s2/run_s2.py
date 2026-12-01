"""D-158 S2 owner-operated ordinary interactive display. No automatic map navigation."""
import http.client
import select
import sys,os,re,json,time,hashlib,math,ssl,urllib.request,urllib.error,urllib.parse,zlib,tempfile,pathlib,shutil,threading,platform
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from decimal import Decimal
import tar_guard as tar
HERE=pathlib.Path(__file__).resolve().parent
P=json.loads((HERE/'pins.json').read_bytes())
M=1024**2; HOST='https://tiles.openfreemap.org'
ARCHIVE_URL='https://registry.npmjs.org/maplibre-gl/-/maplibre-gl-6.20.0.tgz'
ARCHIVE_DEADLINE=120
ATTR='OpenFreeMap | © OpenMapTiles | Data from OpenStreetMap | Liberty with local fictional overlays'
R={'operation_id':P['operation_id'],'status':'HELD','provider':[],'acquisition':[],'provider_forwarded_bytes':0,'browser':None,'errors':[],'cleanup':False,'proxy':None,'browser_mode':'owner_existing_browser','owner_browser_confirmed':False,'fixture_csp':False}
def need(x,msg):
    if not x:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def strict(b,decimal=False):
    def unique(pairs):
        d={}
        for k,v in pairs:
            need(k not in d,'DUPLICATE_JSON');d[k]=v
        return d
    return json.loads(b,object_pairs_hook=unique,parse_constant=lambda x:(_ for _ in ()).throw(RuntimeError('NONFINITE')),parse_float=Decimal if decimal else float)
def norm(x):
    if type(x) in (int,Decimal):
        need(abs(x)<=1000000 and (type(x) is int or (x.is_finite() and -20<=x.as_tuple().exponent<=20)),'STYLE_NUMERIC_BOUND')
        d=format(x,'f')
        if '.' in d:d=d.rstrip('0').rstrip('.')
        return ['#number','0' if d in ('-0','') else d]
    if isinstance(x,str):need(x!='#number','STYLE_NUMERIC_TAG_COLLISION');return x
    if isinstance(x,list):return [norm(y) for y in x]
    if isinstance(x,dict):return {k:norm(v) for k,v in x.items()}
    return x
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a):raise RuntimeError('REDIRECT_DENIED')
OPEN=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect(),urllib.request.HTTPSHandler(context=ssl.create_default_context()))
def read_response_chunk(res,size,deadline,allow_tls_wait=False):
    while True:
        remaining=deadline-time.monotonic();need(remaining>0,'REQUEST_DEADLINE')
        sock=getattr(getattr(res.fp,'raw',None),'_sock',None)
        if sock is not None:sock.settimeout(remaining)
        try:
            v=res.read1(size)
        except (ssl.SSLWantReadError,ssl.SSLWantWriteError) as e:
            # Only a fixed-length archive body is safe to continue here.
            # Never re-open a response or retry a provider request.
            if not allow_tls_wait or sock is None or res.chunked or res.length is None:raise
            remaining=deadline-time.monotonic();need(remaining>0,'REQUEST_DEADLINE')
            r,w,_=select.select([sock] if isinstance(e,ssl.SSLWantReadError) else [],[sock] if isinstance(e,ssl.SSLWantWriteError) else [],[],remaining)
            need(bool(r or w),'REQUEST_DEADLINE')
            continue
        need(time.monotonic()<=deadline,'REQUEST_DEADLINE')
        return v

def request(url,cap,ledger,body=None,limit=20,allow_tls_wait=False):
    # D-162: only the exact archive GET may use the longer deadline.
    need(type(limit) is int and (limit==20 or (limit==ARCHIVE_DEADLINE and url==ARCHIVE_URL and body is None and cap==16*M)), 'REQUEST_LIMIT_SCOPE')
    rec={'url':url,'bytes':0};ledger.append(rec)
    start=time.monotonic();deadline=start+limit
    q=urllib.request.Request(url,data=body,method='POST' if body is not None else 'GET',headers={'Accept-Encoding':'identity','User-Agent':'LaPioche-S2-interactive-proof/1.0','Content-Type':'application/json'})
    try:
        with OPEN.open(q,timeout=limit) as res:
            rec.update(status=res.status,mime=res.headers.get_content_type(),encoding=res.headers.get('Content-Encoding','identity'))
            need(res.status==200 and res.geturl()==url,'HTTP_STATUS_OR_URL')
            n=res.headers.get('Content-Length')
            if n is not None:need(n.isdecimal() and int(n)<=cap,'DECLARED_CAP')
            b=bytearray()
            while True:
                need(time.monotonic()<deadline,'REQUEST_DEADLINE')
                if res.fp is None:break
                need(len(b)<cap,'WIRE_CAP')
                v=read_response_chunk(res,min(65536,cap-len(b)),deadline,allow_tls_wait)
                if not v:break
                b+=v;rec['bytes']=len(b);need(len(b)<=cap,'WIRE_CAP')
            if n is not None:need(len(b)==int(n),'CONTENT_LENGTH')
        need(time.monotonic()<=deadline,'REQUEST_DEADLINE')
        rec['sha256']=sha(b)
        return bytes(b),rec
    finally:
        rec['ms']=round((time.monotonic()-start)*1000,2)

def tls_read_tests():
    from unittest.mock import MagicMock,Mock,patch
    url='https://example.invalid/archive'
    def fixture(events,chunked=False,length=4):
        res=MagicMock();res.__enter__.return_value=res;res.status=200;res.geturl.return_value=url
        res.headers.get_content_type.return_value='application/octet-stream'
        res.headers.get.side_effect=lambda k,default=None: str(length) if k=='Content-Length' and length is not None else default
        res.chunked=chunked;res.length=length;res.read1.side_effect=events
        return res,res.fp.raw._sock
    def held(events,code,*,chunked=False,length=4,allow=True,ready=False):
        res,sock=fixture(events,chunked,length);ledger=[]
        with patch.object(OPEN,'open',return_value=res) as opened,patch.object(select,'select',return_value=([sock],[],[]) if ready else ([],[],[])) as wait:
            try:request(url,8,ledger,allow_tls_wait=allow)
            except Exception as e:need((str(e) if isinstance(e,RuntimeError) else type(e).__name__)==code,'TLS_READ_TEST')
            else:raise RuntimeError('TLS_READ_TEST')
            need(opened.call_count==1 and len(ledger)==1 and ledger[0]['bytes']==2 and 'sha256' not in ledger[0] and 'ms' in ledger[0],'TLS_READ_TEST')
            return wait.call_count
    res,sock=fixture([b'ab',ssl.SSLWantReadError(),ssl.SSLWantWriteError(),b'cd',b'']);ledger=[]
    with patch.object(OPEN,'open',return_value=res) as opened,patch.object(select,'select',side_effect=[([sock],[],[]),([],[sock],[])]) as wait:
        data,rec=request(url,8,ledger,allow_tls_wait=True)
        need(data==b'abcd' and rec['sha256']==sha(data) and rec['bytes']==4 and opened.call_count==1 and len(ledger)==1 and wait.call_count==2,'TLS_READ_TEST')
        need(wait.call_args_list[0].args[:3]==([sock],[],[]) and wait.call_args_list[1].args[:3]==([],[sock],[]) and all(0<c.args[3]<=20 for c in wait.call_args_list),'TLS_READ_TEST')
    need(held([b'ab',ssl.SSLWantReadError()],'REQUEST_DEADLINE')==1,'TLS_READ_TEST')
    need(held([b'ab',ssl.SSLWantReadError()],'SSLWantReadError',allow=False)==0,'TLS_READ_TEST')
    need(held([b'ab',ssl.SSLWantReadError()],'SSLWantReadError',chunked=True)==0,'TLS_READ_TEST')
    need(held([b'ab',ssl.SSLWantReadError()],'SSLWantReadError',length=None)==0,'TLS_READ_TEST')
    need(held([b'ab',ssl.SSLCertVerificationError()],'SSLCertVerificationError')==0,'TLS_READ_TEST')
    need(held([b'ab',b''],'CONTENT_LENGTH')==0,'TLS_READ_TEST')
    res,sock=fixture([ssl.SSLWantReadError(),b'cd'])
    with patch.object(time,'monotonic',side_effect=[0,0,2]),patch.object(select,'select',return_value=([sock],[],[])) as wait:
        try:read_response_chunk(res,4,1,True)
        except RuntimeError as e:need(str(e)=='REQUEST_DEADLINE','TLS_READ_TEST')
        else:raise RuntimeError('TLS_READ_TEST')
        need(res.read1.call_count==1 and wait.call_count==1 and wait.call_args.args[3]==1,'TLS_READ_TEST')
    return 8

def package(root):
    d,rec=request('https://registry.npmjs.org/-/npm/v1/security/advisories/bulk',2*M,R['acquisition'],canonical(P['targets']))
    need(rec['encoding']=='identity' and strict(d)=={},'ADVISORY_HOLD')
    a=P['archive'];need(a['url']==ARCHIVE_URL,'ARCHIVE_IDENTITY');b,rec=request(a['url'],16*M,R['acquisition'],limit=ARCHIVE_DEADLINE,allow_tls_wait=True)
    need(rec['encoding']=='identity' and len(b)==a['bytes'] and sha(b)==a['sha256'],'ARCHIVE_IDENTITY')
    tar.verify_hash(b,a['sha512']);raw=tar.inflate(b,64*M);files,count=tar.inspect_tar(raw,5000)
    need(count==a['entries'] and len(raw)==a['expanded'],'ARCHIVE_SHAPE')
    inv=[]
    for name,(x,y) in sorted(files.items()):
        data=raw[x:y];need(not tar.native_magic(data),'NATIVE_PAYLOAD');inv.append([name,y-x,sha(data)])
    need(inv==a['inventory'],'ARCHIVE_INVENTORY')
    result={}
    for name,size,digest in a['assets']:
        data=raw[slice(*files[name])];need(len(data)==size and sha(data)==digest,'ASSET_IDENTITY')
        filename=name.rsplit('/',1)[-1];(root/filename).write_bytes(data);result[filename]=digest
    R['asset_hashes']=result
    R['advisory_identities']=sum(map(len,P['targets'].values()))
def archive_deadline_tests():
    # Entirely mocked transport and clock. No external calls or real waits.
    from unittest.mock import MagicMock,patch
    url=ARCHIVE_URL
    def scenario(target,cap,limit,elapsed,body=None):
        now=[0]
        res=MagicMock();res.__enter__.return_value=res;res.status=200;res.geturl.return_value=target
        res.headers.get_content_type.return_value='application/octet-stream'
        res.headers.get.side_effect=lambda k,default=None:'4' if k=='Content-Length' else default
        res.chunked=False;res.length=4
        def read(size):
            if now[0]==0:now[0]=elapsed;return b'abcd'
            return b''
        res.read1.side_effect=read
        ledger=[];result=None;error=None
        with patch.object(OPEN,'open',return_value=res) as opened,patch.object(time,'monotonic',side_effect=lambda:now[0]):
            try:result=request(target,cap,ledger,body=body,limit=limit)
            except RuntimeError as e:error=str(e)
            return result,error,ledger,opened.call_count,opened.call_args
    result,error,ledger,calls,call=scenario(url,16*M,120,40)
    need(error is None and result[0]==b'abcd' and ledger[0]['ms']==40000 and ledger[0]['sha256']==sha(b'abcd') and calls==1 and call.kwargs['timeout']==120,'ARCHIVE_DEADLINE_TEST')
    result,error,ledger,calls,_=scenario(url,16*M,120,121)
    need(result is None and error=='REQUEST_DEADLINE' and calls==1 and ledger[0]['ms']==121000 and 'sha256' not in ledger[0],'ARCHIVE_DEADLINE_TEST')
    for target,cap,limit,body in ((HOST+'/styles/liberty',4*M,120,None),('https://registry.npmjs.org/-/npm/v1/security/advisories/bulk',2*M,120,b'{}'),(url,16*M,120,b'{}'),(url,16*M,121,None),(url,4*M,120,None)):
        result,error,ledger,calls,_=scenario(target,cap,limit,1,body)
        need(result is None and error=='REQUEST_LIMIT_SCOPE' and not ledger and calls==0,'ARCHIVE_DEADLINE_TEST')
    for target,cap,body in ((HOST+'/styles/liberty',4*M,None),('https://registry.npmjs.org/-/npm/v1/security/advisories/bulk',2*M,b'{}')):
        result,error,ledger,calls,call=scenario(target,cap,20,21,body)
        need(result is None and error=='REQUEST_DEADLINE' and calls==1 and call.kwargs['timeout']==20,'ARCHIVE_DEADLINE_TEST')
    # Actual package call routing: advisory succeeds; archive deliberately stops before extraction.
    snapshot=R['acquisition']
    R['acquisition']=[]
    try:
        with patch(__name__+'.request',side_effect=[(b'{}',{'encoding':'identity'}),RuntimeError('ARCHIVE_DEADLINE_TEST')]) as mocked:
            try:package(None)
            except RuntimeError as e:need(str(e)=='ARCHIVE_DEADLINE_TEST','ARCHIVE_DEADLINE_TEST')
            else:raise RuntimeError('ARCHIVE_DEADLINE_TEST')
            need(mocked.call_count==2 and mocked.call_args_list[0].args[:2]==('https://registry.npmjs.org/-/npm/v1/security/advisories/bulk',2*M) and mocked.call_args_list[0].kwargs=={} and mocked.call_args_list[1].args[:2]==(ARCHIVE_URL,16*M) and mocked.call_args_list[1].kwargs=={'limit':120,'allow_tls_wait':True},'ARCHIVE_DEADLINE_TEST')
    finally:R['acquisition']=snapshot
    need(20+ARCHIVE_DEADLINE+600<900,'ARCHIVE_DEADLINE_TEST')
    return 11

def tile_coords(z,x,y,maxzoom):
    return 0<=z<=maxzoom and 0<=x<2**z and 0<=y<2**z
def classify(path,version):
    if path=='/styles/liberty':return 'style'
    if path=='/planet':return 'tilejson'
    m=re.fullmatch(r'/planet/(\d{8}_\d{6}_pt)/(\d{1,2})/(\d{1,8})/(\d{1,8})\.pbf',path)
    if m and version==m[1] and tile_coords(*map(int,m.groups()[1:]),14):return 'vector'
    m=re.fullmatch(r'/natural_earth/ne2sr/(\d{1,2})/(\d{1,8})/(\d{1,8})\.png',path)
    if m and tile_coords(*map(int,m.groups()),6):return 'raster'
    if re.fullmatch(r'/sprites/ofm_f384/ofm(?:@2x)?\.json',path):return 'spritejson'
    if re.fullmatch(r'/sprites/ofm_f384/ofm(?:@2x)?\.png',path):return 'spritepng'
    m=re.fullmatch(r'/fonts/Noto%20Sans%20(?:Regular|Bold|Italic)/(\d{1,5})-(\d{1,5})\.pbf',path)
    if m and int(m[1])%256==0 and int(m[2])==int(m[1])+255 and int(m[2])<=65535:return 'glyph'
    return None
def normalise_style_source(d):
    # Publisher backup_mode changes only this exact URL. Keep all relay
    # requests on the already authorised primary /planet path.
    sources=d.get('sources') if isinstance(d,dict) else None
    source=sources.get('openmaptiles') if isinstance(sources,dict) else None
    if isinstance(source,dict) and source.get('url')==HOST+'/backup_planet':
        source['url']=HOST+'/planet'
        return 'backup_alias_normalised'
    return 'primary'
def style(data,origin,rec=None):
    d=strict(data,True)
    variant=normalise_style_source(d)
    digest=sha(canonical(norm(d)))
    need(digest==P['style_canonical_sha256'],'STYLE_PIN_MISMATCH')
    # Exact reviewed publisher style after the single scoped normalisation.
    d=strict(data)
    need(normalise_style_source(d)==variant,'STYLE_PIN_MISMATCH')
    for v in d['sources'].values():
        if 'url' in v:v['url']=v['url'].replace(HOST,origin+'/ofm')
        if 'tiles' in v:v['tiles']=[x.replace(HOST,origin+'/ofm') for x in v['tiles']]
    d['sprite']=d['sprite'].replace(HOST,origin+'/ofm');d['glyphs']=d['glyphs'].replace(HOST,origin+'/ofm')
    body=canonical(d)
    if rec is not None:
        rec['style_variant']=variant
        rec['style_canonical_sha256']=digest
    return body
def tilejson(data,origin):
    d=strict(data)
    need(isinstance(d,dict) and d.get('tilejson')=='3.0.0' and isinstance(d.get('tiles'),list) and len(d['tiles'])==1,'TILEJSON_SHAPE')
    m=re.fullmatch(re.escape(HOST)+r'/planet/(\d{8}_\d{6}_pt)/\{z\}/\{x\}/\{y\}\.pbf',d['tiles'][0]);need(m,'TILE_TEMPLATE')
    for key,n,lo,hi in [('bounds',4,-180,180),('center',3,-180,180)]:
        v=d.get(key);need(isinstance(v,list) and len(v)==n and all(type(x) in (int,float) and math.isfinite(x) and lo<=x<=hi for x in v),'TILEJSON_COORDS')
    need(-180<=d['bounds'][0]<d['bounds'][2]<=180 and -90<=d['bounds'][1]<d['bounds'][3]<=90 and -90<=d['center'][1]<=90 and 0<=d['center'][2]<=14,'TILEJSON_BOUNDS')
    need(type(d.get('minzoom')) is int and type(d.get('maxzoom')) is int and 0<=d['minzoom']<=d['maxzoom']<=14,'TILEJSON_ZOOM')
    expected_attr='<a href="https://openfreemap.org" target="_blank">OpenFreeMap</a> <a href="https://www.openmaptiles.org/" target="_blank">&copy; OpenMapTiles</a> Data from <a href="https://www.openstreetmap.org/copyright" target="_blank">OpenStreetMap</a>'
    need(d.get('attribution')==expected_attr,'TILEJSON_ATTRIBUTION')
    layers=d.get('vector_layers');need(isinstance(layers,list) and 1<=len(layers)<=128,'TILEJSON_LAYERS')
    clean=[]
    for row in layers:
        need(isinstance(row,dict) and isinstance(row.get('id'),str) and re.fullmatch(r'[A-Za-z0-9_]{1,80}',row['id']),'LAYER_ID')
        clean.append({'id':row['id'],'fields':{}})
    R['tilejson_attribution_verified']=True
    return canonical({'tilejson':'3.0.0','tiles':[d['tiles'][0].replace(HOST,origin+'/ofm')],'bounds':d['bounds'],'center':d['center'],'minzoom':d['minzoom'],'maxzoom':d['maxzoom'],'vector_layers':clean,'attribution':ATTR}),m[1]
def decoded(data,rec,cap):
    if rec['encoding']=='identity':return data
    need(rec['encoding']=='gzip','ENCODING_HOLD')
    if not data:return data
    z=zlib.decompressobj(16+zlib.MAX_WBITS);v=z.decompress(data,cap+1)
    need(len(v)<=cap and z.eof and not z.unconsumed_tail and not z.unused_data,'GZIP_CAP_OR_SHAPE')
    return v
def wire_fields(data):
    pos=0;count=0
    def varint():
        nonlocal pos
        n=0
        for shift in range(0,70,7):
            need(pos<len(data),'PBF_SHAPE')
            b=data[pos];pos+=1
            need(shift!=63 or b<=1,'PBF_SHAPE');n|=(b&127)<<shift
            if not b&128:return n
        raise RuntimeError('PBF_SHAPE')
    while pos<len(data):
        count+=1;need(count<=100000,'PBF_SHAPE')
        k=varint();field=k>>3;typ=k&7;need(0<field<2**29 and typ in (0,1,2,5),'PBF_SHAPE')
        if typ==0:varint();body=None
        elif typ==2:
            n=varint();need(n<=len(data)-pos,'PBF_SHAPE');body=data[pos:pos+n];pos+=n
        else:
            n=8 if typ==1 else 4;need(n<=len(data)-pos,'PBF_SHAPE');pos+=n;body=None
        yield field,typ,body
def validate(data,kind):
    if kind in ('raster','spritepng'):
        need(len(data)>=45 and data.startswith(b'\x89PNG\r\n\x1a\n'),'PNG_SHAPE')
        pos=8;count=0;seen_end=False;seen_data=False
        while pos<len(data):
            count+=1;need(count<=4096 and pos+12<=len(data),'PNG_SHAPE')
            n=int.from_bytes(data[pos:pos+4],'big');name=data[pos+4:pos+8];end=pos+12+n
            need(end<=len(data) and re.fullmatch(rb'[A-Za-z]{4}',name),'PNG_SHAPE')
            payload=data[pos+8:pos+8+n]
            need(zlib.crc32(name+payload)&0xffffffff==int.from_bytes(data[pos+8+n:end],'big'),'PNG_SHAPE')
            if count==1:
                need(name==b'IHDR' and n==13,'PNG_SHAPE')
                w=int.from_bytes(payload[:4],'big');h=int.from_bytes(payload[4:8],'big')
                need(0<w<=4096 and 0<h<=4096 and w*h<=4096**2,'PNG_DIMENSIONS')
            else:need(name!=b'IHDR','PNG_SHAPE')
            if name==b'IDAT':seen_data=True
            if name==b'IEND':need(n==0 and end==len(data),'PNG_SHAPE');seen_end=True
            pos=end
        need(seen_data and seen_end,'PNG_SHAPE')
    elif kind=='spritejson':
        d=strict(data);need(isinstance(d,dict) and len(d)<=10000,'SPRITE_JSON')
        def numeric(v,depth=0):
            if depth>4:return False
            if type(v) is bool:return True
            if type(v) in (int,float):return math.isfinite(v) and -4096<=v<=4096
            if isinstance(v,list):return len(v)<=64 and all(numeric(x,depth+1) for x in v)
            return False
        for k,v in d.items():
            need(isinstance(k,str) and len(k)<=200 and isinstance(v,dict) and all(type(v.get(x)) is int and 0<=v[x]<=4096 for x in ('x','y','width','height')),'SPRITE_ENTRY')
            need(all(isinstance(k,str) and len(k)<=40 and numeric(x) for k,x in v.items()),'SPRITE_ENTRY')
    elif kind in ('vector','glyph'):
        # Bounded outer and immediate nested wire structure; renderer validates full semantics.
        fields=list(wire_fields(data));want=3 if kind=='vector' else 1
        need((kind=='vector' or fields) and all(f==want and t==2 and b for f,t,b in fields),'PBF_SHAPE')
        for _,_,b in fields:need(any(True for _ in wire_fields(b)),'PBF_SHAPE')
    return data
def style_tests(origin):
    from unittest.mock import patch
    fixture={'version':8,'sources':{'openmaptiles':{'type':'vector','url':HOST+'/planet'}},'sprite':HOST+'/sprites/ofm_f384/ofm','glyphs':HOST+'/fonts/{fontstack}/{range}.pbf','layers':[]}
    original=canonical(fixture);pin=sha(canonical(norm(strict(original,True))))
    alias=original.replace((HOST+'/planet').encode(),(HOST+'/backup_planet').encode())
    with patch.dict(P,{'style_canonical_sha256':pin}):
        for data,variant in ((original,'primary'),(alias,'backup_alias_normalised')):
            rec={};body=strict(style(data,origin,rec))
            need(body['sources']['openmaptiles']['url']==origin+'/ofm/planet' and rec=={'style_variant':variant,'style_canonical_sha256':pin},'STYLE_REWRITE_TEST')
        negatives=[
            alias.replace(b'backup_planet',b'backup_planet?x=1'),
            alias.replace(HOST.encode(),b'https://example.invalid'),
            alias.replace(b'"version":8',b'"version":9'),
            alias.replace(b'"layers":[]',b'"layers":[{"id":"changed"}]'),
            alias.replace(b'/sprites/ofm_f384/ofm',b'/backup_planet'),
            alias.replace(b'"version":8',b'"version":8,"version":8')]
        for data in negatives:
            rec={}
            try:style(data,origin,rec)
            except RuntimeError:
                need(not rec,'STYLE_NEGATIVE_TEST')
                continue
            raise RuntimeError('STYLE_NEGATIVE_TEST')
    return 8
def tests():
    cases=[('/styles/liberty',None,'style'),('/planet',None,'tilejson'),('/planet/20261130_000000_pt/8/146/155.pbf','20261130_000000_pt','vector'),('/planet/20261130_000000_pt/8/146/155.pbf',None,None),('/planet/20261130_000000_pt/8/256/155.pbf','20261130_000000_pt',None),('/backup_planet',None,None),('/planet?x=1',None,None),('/natural_earth/ne2sr/6/1/2.png',None,'raster'),('/natural_earth/ne2sr/7/1/2.png',None,None),('/sprites/ofm_f384/ofm@2x.png',None,'spritepng'),('/fonts/Noto%20Sans%20Bold/0-255.pbf',None,'glyph'),('/fonts/Noto%20Sans%20Bold/1-256.pbf',None,None),('/fonts/Unknown/0-255.pbf',None,None),('/sprites/ofm_f384/ofm.js',None,None),('/planet/../etc',None,None)]
    for p,v,e in cases:need(classify(p,v)==e,'CLASSIFIER_TEST')
    need(sha(b'abc')=='ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad','HASH_TEST')
    need(canonical(norm(strict(b'{"a":1.0,"b":0.1}',True)))==b'{"a":["#number","1"],"b":["#number","0.1"]}','CANON_TEST')
    # Validate synthetic TileJSON and its exact same-origin rewritten template.
    fixture={'tilejson':'3.0.0','tiles':[HOST+'/planet/20261130_000000_pt/{z}/{x}/{y}.pbf'],'bounds':[-180,-85,180,85],'center':[28,-26,1],'minzoom':0,'maxzoom':14,'vector_layers':[{'id':'transportation','fields':{}}],'attribution':'<a href="https://openfreemap.org" target="_blank">OpenFreeMap</a> <a href="https://www.openmaptiles.org/" target="_blank">&copy; OpenMapTiles</a> Data from <a href="https://www.openstreetmap.org/copyright" target="_blank">OpenStreetMap</a>'}
    origin='http://127.0.0.1:54321'
    body,version=tilejson(canonical(fixture),origin)
    need(version=='20261130_000000_pt' and strict(body)['tiles']==[origin+'/ofm/planet/20261130_000000_pt/{z}/{x}/{y}.pbf'],'TILEJSON_REWRITE_TEST')
    for bad in ['https://example.invalid/planet/20261130_000000_pt/{z}/{x}/{y}.pbf',HOST+'/backup_planet/20261130_000000_pt/{z}/{x}/{y}.pbf',HOST+'/planet/20261130_000000_pt/{z}/{x}/{y}.pbf?x=1']:
        try:tilejson(canonical({**fixture,'tiles':[bad]}),origin)
        except RuntimeError:continue
        raise RuntimeError('TILEJSON_NEGATIVE_TEST')
    negatives=[(b'<html>','vector'),(b'\x1a\xff','vector'),(b'','glyph'),(b'not a PNG','raster'),(b'{"bad":{"x":1,"y":1,"width":2,"height":2,"url":"https://example.invalid"}}','spritejson')]
    for data,kind in negatives:
        try:validate(data,kind)
        except (RuntimeError,ValueError):continue
        raise RuntimeError('CONTENT_NEGATIVE_TEST')
    need(validate(b'','vector')==b'','EMPTY_VECTOR')
    need(validate(b'\x1a\x03\x0a\x01a','vector')==b'\x1a\x03\x0a\x01a','WIRE_VECTOR')
    R.pop('tilejson_attribution_verified',None)
    return len(cases)+13+style_tests(origin)
# Compact, private-data-free partial evidence. Same strict contract in relay and adapter.
SPLIT_PROTOCOL="local-auto-live-manual-v1"
RECOVERY_TASK="D158-S2-WORKSPACE-09"
RECOVERY_PROTOCOL="targeted-gauteng-recovery-v1"
SAVE_RESERVE_SECONDS=45
def split_snapshot(d):
    def keys(x,ks):
        need(type(x) is dict and set(x)==set(ks),"SPLIT_EVIDENCE_SHAPE")
    def flag(x):
        need(type(x) is bool,"SPLIT_EVIDENCE_FLAG")
    def number(x):
        need(type(x) in (int,float) and math.isfinite(x) and 0<=x<=600000,"SPLIT_EVIDENCE_TIME")
    def samples(x,kinds,cap):
        need(type(x) is list and len(x)<=cap,"SPLIT_EVIDENCE_COUNT")
        for a in x:
            keys(a,("kind","ms"));need(a["kind"] in kinds,"SPLIT_EVIDENCE_KIND");number(a["ms"])
    keys(d,("sequence","phase","local","live"))
    need(type(d["sequence"]) is int and 1<=d["sequence"]<=128 and d["phase"] in ("local","online","blocked"),"SPLIT_EVIDENCE_SEQUENCE")
    a,b=d["local"],d["live"]
    keys(a,("initialParity","webgl2","complete","samples"))
    for k in ("initialParity","webgl2","complete"):flag(a[k])
    samples(a["samples"],("list","filter"),100)
    if a["complete"]:
        need(a["initialParity"] and a["webgl2"] and len(a["samples"])==100 and sorted(x["ms"] for x in a["samples"])[94]<=500 and sum(x["kind"]=="list" for x in a["samples"])==50,"SPLIT_LOCAL_GATE")
    keys(b,("samples","visits","keyboard","pointer","filterSeen","blockedParity","blockedInteraction","staleShown","reconnectParity","reconnected"))
    for k in ("keyboard","pointer","filterSeen","blockedParity","blockedInteraction","staleShown","reconnectParity","reconnected"):flag(b[k])
    samples(b["samples"],("list","filter","keyboard","pointer"),100)
    v=b["visits"];need(type(v) is list and len(v)<=12,"SPLIT_EVIDENCE_VISITS")
    for x in v:
        keys(x,("view","tag","ms","parity","ownerConfirmed","attributionVisible"))
        need(x["view"] in ("gauteng","national","cape","durban") and x["tag"] in ("initial","view","reconnect"),"SPLIT_EVIDENCE_VIEW")
        number(x["ms"]);flag(x["ownerConfirmed"]);flag(x["attributionVisible"])
        if x["parity"] is not None:flag(x["parity"])
    if d["phase"]=="local":need(not b["samples"] and not v and not any(b[k] for k in ("keyboard","pointer","filterSeen","blockedParity","blockedInteraction","staleShown","reconnectParity","reconnected")),"SPLIT_LOCAL_ONLY")
    else:need(a["complete"],"SPLIT_LOCAL_GATE")
    return d

def split_complete(d,b):
    if d is None or b is None:return False
    a,l=d["local"],d["live"]
    order=[("gauteng","initial"),("national","view"),("cape","view"),("durban","view"),("gauteng","view"),("gauteng","reconnect")]
    vs=l["visits"]
    final=b["final"];selected=[] if final["selected"] is None else [final["selected"]]
    expected=[i for i in range(150) if not final["filter"] or i%2==0]
    parity=(final["view"]=="gauteng" and final["online"] and not final["blocked"] and final["ready"] and final["expected"]==expected and final["listed"]==expected and final["rendered"]==expected and final["routes"]==list(range(100)) and final["selection"]==selected and final["pressed"]==selected and all(x in expected for x in selected))
    kinds=[x["kind"] for x in b["actions"] if x["online"] and x["view"]=="gauteng" and x["parity"] is True]
    return bool(parity and b["measured"]==len(l["samples"]) and kinds==[x["kind"] for x in l["samples"]] and any(not x["online"] and x["view"]=="gauteng" and x["parity"] is True for x in b["actions"]) and a["complete"] and d["phase"]=="online" and l["keyboard"] and l["pointer"] and l["filterSeen"] and l["blockedParity"] and l["blockedInteraction"] and l["staleShown"] and l["reconnectParity"] and l["reconnected"] and {x["kind"] for x in l["samples"]}.issuperset({"keyboard","pointer","filter"}) and [(v["view"],v["tag"]) for v in vs]==order and all(v["ownerConfirmed"] and v["attributionVisible"] and (v["view"]!="gauteng" or v["parity"] is True) for v in vs) and b["visits"]==vs and b["times"]==[x["ms"] for x in l["samples"]] and all(b[k]==l[k] for k in ("keyboard","pointer","blockedParity","blockedInteraction","staleShown","reconnectParity","reconnected")) and not b["errors"])

def recovery_complete(d,b):
    # Distinct task09 evidence only; never project prior live checks into this receipt.
    if d is None or b is None:return False
    a,l=d["local"],d["live"];v=l["visits"];f=b["final"]
    selected=[] if f["selected"] is None else [f["selected"]]
    expected=[i for i in range(150) if not f["filter"] or i%2==0]
    parity=(f["view"]=="gauteng" and f["online"] and not f["blocked"] and f["ready"] and f["expected"]==expected and f["listed"]==expected and f["rendered"]==expected and f["routes"]==list(range(100)) and f["selection"]==selected and f["pressed"]==selected and all(x in expected for x in selected))
    actions=b["actions"]
    return bool(parity and a["complete"] and d["phase"]=="online" and not l["samples"] and b["times"]==[] and b["measured"]==0 and not any(l[k] for k in ("keyboard","pointer","filterSeen")) and all(l[k] and b[k] for k in ("blockedParity","blockedInteraction","staleShown","reconnectParity","reconnected")) and not b["keyboard"] and not b["pointer"] and len(actions)==1 and actions[0]["kind"] in ("list","keyboard","pointer","filter") and actions[0]["view"]=="gauteng" and actions[0]["online"] is False and actions[0]["parity"] is True and [(x["view"],x["tag"]) for x in v]==[("gauteng","initial"),("gauteng","reconnect")] and all(x["ownerConfirmed"] and x["attributionVisible"] and x["parity"] is True for x in v) and b["visits"]==v and b["attributionVisible"] and not b["errors"])

class Session:
    def __init__(self,split=False,snapshot_path=None,recovery=False):
        self.recovery=recovery;self.split=split;self.snapshot_path=snapshot_path;self.partial=None;self.online_started=False
        self.start=None;self.version=None;self.mode='local' if split else 'online';self.held=False;self.done=False;self.total=0;self.cache={};self.reconnected=False;self.lock=threading.RLock();self.origin=None;self.style_verified=False;self.tilejson_verified=False
    def gate(self):need(self.start is not None and time.monotonic()-self.start<600 and not self.done,'SESSION_DEADLINE')
    def remaining_ms(self):
        return max(0,min(600000,math.floor((600-(time.monotonic()-self.start))*1000)))
    def activity_gate(self):
        self.gate()
        if self.recovery:need(self.remaining_ms()>SAVE_RESERVE_SECONDS*1000,"SESSION_SAVE_RESERVE")
    def recovery_block(self):
        if not self.recovery:return
        need(self.partial is not None and self.partial["phase"]=="online","RECOVERY_BASELINE")
        v=self.partial["live"]["visits"]
        need(len(v)==1 and v[0]["view"]=="gauteng" and v[0]["tag"]=="initial" and all(v[0][k] is True for k in ("ownerConfirmed","attributionVisible","parity")) and not self.partial["live"]["samples"],"RECOVERY_BASELINE")
    def recovery_reconnect(self):
        if not self.recovery:return
        need(self.partial is not None and self.partial["phase"]=="blocked" and all(self.partial["live"][k] for k in ("blockedParity","blockedInteraction","staleShown")),"RECOVERY_BLOCKED_GATE")
    def save_snapshot(self,d):
        need(self.split and self.snapshot_path is not None,"SPLIT_SNAPSHOT_DISABLED")
        d=split_snapshot(d)
        need(d["phase"]==self.mode,"SPLIT_PHASE")
        prior=self.partial
        need(d["sequence"]==(1 if prior is None else prior["sequence"]+1),"SPLIT_SEQUENCE")
        if prior is not None:
            for k in ("local","live"):
                old=prior[k]["samples"];need(d[k]["samples"][:len(old)]==old,"SPLIT_SAMPLE_REWRITE")
            if prior["local"]["complete"]:need(d["local"]==prior["local"],"SPLIT_LOCAL_REWRITE")
        raw=canonical({"operation_id":R["operation_id"],"evidence":d})
        need(len(raw)<=128*1024,"SPLIT_SNAPSHOT_CAP")
        temp=self.snapshot_path.with_suffix(".tmp")
        with temp.open("xb") as f:
            f.write(raw);f.flush();os.fsync(f.fileno())
        os.replace(temp,self.snapshot_path)
        self.partial=d;R["split_evidence"]=d
    def start_online(self):
        need(self.split and self.mode=="local" and not self.online_started and not self.held and self.partial is not None and self.partial["local"]["complete"] and not R["provider"] and self.total==0,"SPLIT_ONLINE_GATE")
        R["local_provider_requests"]=0;self.online_started=True;self.mode="online"
    def relay(self,path):
        self.activity_gate();need(not self.held and self.mode=='online','PROVIDER_UNAVAILABLE')
        kind=classify(path,self.version)
        if not kind:R['unknown_resource']={'sha256':sha(path.encode()),'characters':len(path)}
        need(kind,'UNKNOWN_RESOURCE_PATH')
        need(kind=='style' or self.style_verified,'STYLE_GATE')
        need(kind!='vector' or self.tilejson_verified,'TILEJSON_GATE')
        if path in self.cache:return self.cache[path]
        need(len(R['provider'])<128 and self.total<32*M,'PROVIDER_CAP')
        need(600-(time.monotonic()-self.start)>=20,'SESSION_DEADLINE')
        cap=min(4*M,32*M-self.total);need(cap>0,'AGGREGATE_CAP')
        data,rec=request(HOST+path,cap,R['provider'],limit=20)
        # Both wire and decoded budget are charged conservatively using the greater size.
        data=decoded(data,rec,cap);charge=max(rec['bytes'],len(data));self.total+=charge;R['provider_forwarded_bytes']=self.total;rec['decoded_bytes']=len(data)
        need(self.total<=32*M,'AGGREGATE_CAP')
        allowed={'style':('application/json',),'tilejson':('application/json',),'vector':('application/vnd.mapbox-vector-tile','application/x-protobuf','application/octet-stream'),'glyph':('application/x-protobuf','application/octet-stream','application/vnd.mapbox-vector-tile'),'raster':('image/png',),'spritepng':('image/png',),'spritejson':('application/json',)}
        need(rec['mime'] in allowed[kind],'MIME_HOLD')
        if kind=='style':data=style(data,self.origin,rec);self.style_verified=True
        elif kind=='tilejson':data,self.version=tilejson(data,self.origin);R['tile_version']=self.version;self.tilejson_verified=True
        else:data=validate(data,kind)
        mime={'style':'application/json','tilejson':'application/json','spritejson':'application/json','spritepng':'image/png','raster':'image/png','glyph':'application/x-protobuf','vector':'application/vnd.mapbox-vector-tile'}[kind]
        self.cache[path]=(data,mime);return self.cache[path]
def create_server(contents,session):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*a):pass
        def setup(self):
            super().setup();self.connection.settimeout(20)
        def send(self,status,b=b'',mime='text/plain'):
            self.send_response(status);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(b)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; worker-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self'; font-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'");self.end_headers()
            if b:self.wfile.write(b)
        def local(self):
            return self.headers.get('Host')=='127.0.0.1:'+str(server.server_port)
        def do_GET(self):
            if not self.local():self.send(403);return
            if self.path in contents:
                b=contents[self.path];self.send(200,b,'text/javascript' if self.path.endswith('.mjs') else 'text/css' if self.path.endswith('.css') else 'text/html; charset=utf-8');return
            if self.path=='/favicon.ico':self.send(204);return
            if self.path=='/session-clock' and session.recovery:
                if self.headers.get('Sec-Fetch-Site')!='same-origin':self.send(403);return
                self.send(200,canonical({'remaining_ms':session.remaining_ms()}),'application/json');return
            if not self.path.startswith('/ofm/'):self.send(404);return
            try:
                need(self.headers.get('Sec-Fetch-Site')=='same-origin','REQUEST_ORIGIN_HOLD')
                with session.lock:
                    try:b,mime=session.relay(self.path[4:])
                    except Exception:
                        if session.mode!='blocked':session.held=True
                        raise
                self.send(200,b,mime)
            except Exception as e:
                reason=str(e) if isinstance(e,RuntimeError) and re.fullmatch(r'[A-Z0-9_]+',str(e)) else type(e).__name__
                with session.lock:
                    if session.mode!='blocked':session.held=True;R['errors'].append(reason)
                    else:R['blocked_requests']=R.get('blocked_requests',0)+1
                self.send(503)
        def do_POST(self):
            local_ok=self.local() and self.headers.get('Origin')=='http://127.0.0.1:'+str(server.server_port)
            try:
                need(local_ok,'LOCAL_POST')
                n=self.headers.get('Content-Length','');need(n.isdecimal() and int(n)<=128*1024,'POST_CAP')
                d=strict(self.rfile.read(int(n)))
                with session.lock:
                    session.gate()
                    if self.path=='/snapshot':session.save_snapshot(d)
                    elif self.path=='/mode/online':session.activity_gate();need(d=={},'SPLIT_ONLINE_BODY');session.start_online()
                    elif self.path=='/mode/blocked':
                        session.activity_gate();need(d=={} and session.mode=='online' and not session.reconnected and not session.held,'BLOCK_STATE');session.recovery_block();session.mode='blocked';R['blocked']=True
                    elif self.path=='/mode/reconnect':
                        session.activity_gate();need(d=={} and session.mode=='blocked' and not session.reconnected and not session.held,'RECONNECT_STATE');session.recovery_reconnect();session.reconnected=True;session.mode='online';session.cache.clear();session.style_verified=False;session.tilejson_verified=False;session.version=None;R['reconnected']=True
                    elif self.path=='/finish':need(isinstance(d,dict),'BROWSER_RECEIPT');R['browser']=d;session.done=True
                    else:raise RuntimeError('UNKNOWN_POST')
                self.send(200)
            except Exception as e:
                reason=str(e) if isinstance(e,RuntimeError) and str(e) in ("LOCAL_POST","POST_CAP","SESSION_DEADLINE","SESSION_SAVE_RESERVE","SPLIT_SNAPSHOT_DISABLED","SPLIT_EVIDENCE_SHAPE","SPLIT_EVIDENCE_FLAG","SPLIT_EVIDENCE_TIME","SPLIT_EVIDENCE_COUNT","SPLIT_EVIDENCE_KIND","SPLIT_EVIDENCE_SEQUENCE","SPLIT_EVIDENCE_VISITS","SPLIT_EVIDENCE_VIEW","SPLIT_LOCAL_GATE","SPLIT_LOCAL_ONLY","SPLIT_PHASE","SPLIT_SEQUENCE","SPLIT_SAMPLE_REWRITE","SPLIT_LOCAL_REWRITE","SPLIT_SNAPSHOT_CAP","SPLIT_ONLINE_BODY","SPLIT_ONLINE_GATE","BLOCK_STATE","RECONNECT_STATE","RECOVERY_BASELINE","RECOVERY_BLOCKED_GATE","BROWSER_RECEIPT","UNKNOWN_POST","DUPLICATE_JSON","NONFINITE") else "POST_IO_ERROR" if isinstance(e,OSError) else "POST_REJECTED"
                if session.recovery and local_ok and self.path in ("/snapshot","/mode/online","/mode/blocked","/mode/reconnect","/finish"):
                    with session.lock:
                        if not session.done and len(R["errors"])<128:R["errors"].append(reason)
                self.send(400,reason.encode("ascii"))
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler);server.timeout=.25
    session.origin='http://127.0.0.1:'+str(server.server_port)
    server.daemon_threads=False
    server.block_on_close=True
    return server

def server_tests():
    # Local HTTP tests only; no package, external request or browser launch.
    from unittest.mock import patch
    s=Session();s.start=time.monotonic()
    h=create_server({'/index.html':b'fixture'},s)
    thread=threading.Thread(target=h.serve_forever,kwargs={'poll_interval':0.05})
    thread.start()
    def local(method,path,headers=None,body=None):
        conn=http.client.HTTPConnection('127.0.0.1',h.server_port,timeout=3)
        try:
            conn.request(method,path,body=body,headers=headers or {})
            r=conn.getresponse();return r.status,r.read(),dict(r.getheaders())
        finally:conn.close()
    snapshot=json.loads(json.dumps(R))
    try:
        status,body,headers=local('GET','/index.html')
        need(status==200 and body==b'fixture' and "connect-src 'self'" in headers['Content-Security-Policy'],'LOCAL_SERVER_TEST')
        need(local('GET','/index.html',{'Host':'example.invalid'})[0]==403,'LOCAL_SERVER_TEST')
        need(local('GET','/unknown')[0]==404,'LOCAL_SERVER_TEST')
        with patch.object(s,'relay',return_value=(b'local synthetic style','application/json')) as relay:
            need(local('GET','/ofm/styles/liberty',{'Sec-Fetch-Site':'same-origin'})[:2]==(200,b'local synthetic style'),'LOCAL_SERVER_TEST')
            need(relay.call_count==1,'LOCAL_SERVER_TEST')
            need(local('GET','/ofm/styles/liberty')[0]==503 and relay.call_count==1,'LOCAL_SERVER_TEST')
        need(local('POST','/finish',{'Origin':'https://example.invalid','Content-Type':'application/json'},b'{}')[0]==400,'LOCAL_SERVER_TEST')
        need(local('POST','/finish',{'Origin':s.origin,'Content-Type':'application/json'},b'{}')[0]==200 and s.done,'LOCAL_SERVER_TEST')
        return 7
    finally:
        h.shutdown();h.server_close();thread.join(3)
        R.clear();R.update(snapshot)
        need(not thread.is_alive(),'LOCAL_SERVER_TEST')

def split_server_tests():
    # Real loopback HTTP, no network forwarding or browser/package acquisition.
    from unittest.mock import patch
    snapshot=json.loads(json.dumps(R))
    with tempfile.TemporaryDirectory(prefix="lap-split-test-") as temp:
        path=pathlib.Path(temp)/"partial.json";s=Session(split=True,snapshot_path=path);s.start=time.monotonic()
        R["provider"]=[];R["provider_forwarded_bytes"]=0
        h=create_server({},s);thread=threading.Thread(target=h.serve_forever,kwargs={"poll_interval":0.05});thread.start()
        def call(method,route,d=None,origin=None):
            conn=http.client.HTTPConnection("127.0.0.1",h.server_port,timeout=3)
            try:
                headers={"Origin":origin or s.origin,"Sec-Fetch-Site":"same-origin","Content-Type":"application/json"}
                conn.request(method,route,body=None if d is None else canonical(d),headers=headers)
                res=conn.getresponse();res.read();return res.status
            finally:conn.close()
        def fixture(n=0,seq=1,complete=False):
            return {"sequence":seq,"phase":"local","local":{"initialParity":True,"webgl2":True,"complete":complete,"samples":[{"kind":"list" if i%2==0 else "filter","ms":25} for i in range(n)]},"live":{"samples":[],"visits":[],"keyboard":False,"pointer":False,"filterSeen":False,"blockedParity":False,"blockedInteraction":False,"staleShown":False,"reconnectParity":False,"reconnected":False}}
        try:
            with patch(__name__+".request",side_effect=AssertionError("external traffic forbidden")) as outbound:
                need(call("POST","/mode/online",{})==400 and s.mode=="local","SPLIT_TEST")
                need(call("GET","/ofm/styles/liberty")==503 and outbound.call_count==0 and s.held,"SPLIT_TEST")
                # A fresh synthetic session state for the remaining bounded tests.
                s.held=False;R["errors"]=[];R["browser"]=None
                first=fixture(10)
                need(call("POST","/snapshot",first,origin="https://example.invalid")==400 and not path.exists(),"SPLIT_TEST")
                need(call("POST","/snapshot",first)==200 and strict(path.read_bytes())["evidence"]==first,"SPLIT_TEST")
                need(call("POST","/snapshot",first)==400 and s.partial==first,"SPLIT_TEST")
                wrong=fixture(20,2);wrong["local"]["samples"][0]["ms"]=26
                need(call("POST","/snapshot",wrong)==400 and strict(path.read_bytes())["evidence"]==first,"SPLIT_TEST")
                slow=fixture(100,2,True)
                for x in slow["local"]["samples"][94:]:x["ms"]=501
                need(call("POST","/snapshot",slow)==400 and s.partial==first,"SPLIT_TEST")
                bad=fixture(100,2,True);bad["private"]="forbidden"
                need(call("POST","/snapshot",bad)==400,"SPLIT_TEST")
                full=fixture(100,2,True)
                need(call("POST","/snapshot",full)==200 and strict(path.read_bytes())["evidence"]==full,"SPLIT_TEST")
                need(call("POST","/mode/online",{})==200 and s.mode=="online" and R["local_provider_requests"]==0 and outbound.call_count==0,"SPLIT_TEST")
                need(call("POST","/mode/online",{})==400,"SPLIT_TEST")
                s.start=time.monotonic()-601
                need(call("POST","/finish",{})==400 and R["browser"] is None and R["split_evidence"]==full and strict(path.read_bytes())["evidence"]==full,"SPLIT_TEST")
                return 12
        finally:
            h.shutdown();h.server_close();thread.join(3);R.clear();R.update(snapshot)
            need(not thread.is_alive(),"SPLIT_TEST")

def recovery_server_tests():
    # Synthetic payloads over real loopback. No external calls or browser execution.
    from unittest.mock import patch
    from copy import deepcopy
    original=deepcopy(R)
    with tempfile.TemporaryDirectory(prefix="lap-recovery-test-") as tmp:
        path=pathlib.Path(tmp)/"partial.json";s=Session(split=True,snapshot_path=path,recovery=True);s.start=time.monotonic()
        R["provider"]=[];R["provider_forwarded_bytes"]=0;R["errors"]=[];R["browser"]=None
        h=create_server({},s);thread=threading.Thread(target=h.serve_forever,kwargs={"poll_interval":0.05});thread.start()
        def call(method,route,d=None,origin=None,site="same-origin"):
            conn=http.client.HTTPConnection("127.0.0.1",h.server_port,timeout=3)
            try:
                conn.request(method,route,body=None if d is None else canonical(d),headers={"Origin":origin or s.origin,"Sec-Fetch-Site":site,"Content-Type":"application/json"})
                res=conn.getresponse();return res.status,res.read()
            finally:conn.close()
        def visit(tag):return {"view":"gauteng","tag":tag,"ms":25,"parity":True,"ownerConfirmed":True,"attributionVisible":True}
        local={"initialParity":True,"webgl2":True,"complete":True,"samples":[{"kind":"list" if i%2==0 else "filter","ms":25} for i in range(100)]}
        live={"samples":[],"visits":[],"keyboard":False,"pointer":False,"filterSeen":False,"blockedParity":False,"blockedInteraction":False,"staleShown":False,"reconnectParity":False,"reconnected":False}
        def snap(seq,phase):return {"sequence":seq,"phase":phase,"local":deepcopy(local),"live":deepcopy(live)}
        try:
            with patch(__name__+".request",side_effect=AssertionError("external traffic forbidden")) as outbound:
                code,body=call("GET","/session-clock");need(code==200 and 0<strict(body)["remaining_ms"]<=600000,"RECOVERY_TEST")
                need(call("GET","/session-clock",site="cross-site")[0]==403,"RECOVERY_TEST")
                need(call("POST","/snapshot",snap(1,"local"))[0]==200,"RECOVERY_TEST")
                need(call("POST","/mode/online",{})[0]==200 and R["local_provider_requests"]==0,"RECOVERY_TEST")
                need(call("POST","/mode/blocked",{})==(400,b"RECOVERY_BASELINE"),"RECOVERY_TEST")
                live["visits"]=[visit("initial")]
                need(call("POST","/snapshot",snap(2,"online"))[0]==200,"RECOVERY_TEST")
                need(call("POST","/mode/blocked",{})[0]==200 and s.mode=="blocked","RECOVERY_TEST")
                live.update(blockedParity=True,staleShown=True)
                need(call("POST","/snapshot",snap(3,"blocked"))[0]==200,"RECOVERY_TEST")
                need(call("GET","/ofm/styles/liberty")[0]==503 and outbound.call_count==0 and not s.held,"RECOVERY_TEST")
                need(call("POST","/mode/reconnect",{})==(400,b"RECOVERY_BLOCKED_GATE"),"RECOVERY_TEST")
                live["blockedInteraction"]=True;held=snap(4,"blocked")
                need(call("POST","/snapshot",held)[0]==200 and strict(path.read_bytes())["evidence"]==held,"RECOVERY_TEST")
                need(call("POST","/snapshot",held)==(400,b"SPLIT_SEQUENCE") and s.partial==held,"RECOVERY_TEST")
                with patch("os.replace",side_effect=PermissionError("private fixture path")):
                    need(call("POST","/snapshot",snap(5,"blocked"))==(400,b"POST_IO_ERROR"),"RECOVERY_TEST")
                need(s.partial==held and strict(path.read_bytes())["evidence"]==held and R["errors"]==["RECOVERY_BASELINE","RECOVERY_BLOCKED_GATE","SPLIT_SEQUENCE","POST_IO_ERROR"],"RECOVERY_TEST")
                # Clear only deliberately injected test errors and failed fixture temp.
                path.with_suffix(".tmp").unlink();R["errors"]=[]
                need(call("POST","/mode/reconnect",{})[0]==200 and s.reconnected and s.mode=="online","RECOVERY_TEST")
                live.update(reconnectParity=True,reconnected=True);live["visits"].append(visit("reconnect"))
                complete=snap(5,"online")
                need(call("POST","/snapshot",complete)[0]==200,"RECOVERY_TEST")
                final={"view":"gauteng","online":True,"blocked":False,"ready":True,"selected":2,"filter":False,"expected":list(range(150)),"listed":list(range(150)),"rendered":list(range(150)),"routes":list(range(100)),"selection":[2],"pressed":[2]}
                b={"final":final,"visits":deepcopy(live["visits"]),"times":[],"measured":0,"actions":[{"kind":"list","view":"gauteng","online":False,"parity":True}],"attributionVisible":True,"errors":[],**{k:live[k] for k in ("keyboard","pointer","blockedParity","blockedInteraction","staleShown","reconnectParity","reconnected")}}
                need(recovery_complete(complete,b) and not split_complete(complete,b),"RECOVERY_TEST")
                for mutate in ("blockedInteraction","reconnectParity","reconnected"):
                    wrong=deepcopy(complete);wrong["live"][mutate]=False
                    need(not recovery_complete(wrong,b),"RECOVERY_TEST")
                wrong=deepcopy(b);wrong["final"]["rendered"].pop();need(not recovery_complete(complete,wrong),"RECOVERY_TEST")
                wrong=deepcopy(b);wrong["actions"]=[];need(not recovery_complete(complete,wrong),"RECOVERY_TEST")
                wrong=deepcopy(b);wrong["errors"]=["SESSION_SAVE_RESERVE"];need(not recovery_complete(complete,wrong),"RECOVERY_TEST")
                s.start=time.monotonic()-556
                need(call("POST","/mode/reconnect",{})==(400,b"SESSION_SAVE_RESERVE") and R["errors"]==["SESSION_SAVE_RESERVE"],"RECOVERY_TEST")
                need(call("GET","/ofm/styles/liberty")[0]==503 and outbound.call_count==0,"RECOVERY_TEST")
                need(call("POST","/snapshot",snap(6,"online"))[0]==200,"RECOVERY_TEST")
                need(call("POST","/finish",b)[0]==200 and s.done and R["browser"]==b,"RECOVERY_TEST")
                need(outbound.call_count==0,"RECOVERY_TEST")
                return 27
        finally:
            h.shutdown();h.server_close();thread.join(3);R.clear();R.update(original)
            need(not thread.is_alive(),"RECOVERY_TEST")

RAW_NAME='S2_D158_WORKSPACE_RECEIPT.json'
def task_identity(args):
    need(len(args)==2 and args[0]=='--task-id','S2_TASK_ID')
    match=re.fullmatch(r'D158-S2-WORKSPACE-([0-9]{2,6})',args[1])
    need(match and 5<=int(match[1])<=999999 and args[1]==f'D158-S2-WORKSPACE-{int(match[1]):02d}','S2_TASK_ID')
    return args[1]

def run():
    need(R['operation_id']==RECOVERY_TASK,'RECOVERY_TASK_ONLY')
    need(sys.platform=='win32' and sys.version_info>=(3,12),'WINDOWS_PYTHON_REQUIRED')
    need(not (pathlib.Path.cwd()/RAW_NAME).exists(),'EXISTING_RECEIPT_STOP')
    R['python']=platform.python_version();R['os']=platform.system();R['machine']=platform.machine()
    print('Use your existing everyday Chrome or Edge browser, not a browser started as Administrator.',flush=True)
    print('Type START and press Enter only if you agree and are ready. Any other input stops without acquisition.',flush=True)
    need(input('Read provider terms/privacy and confirm ordinary browser use? Type START: ').strip()=='START','OWNER_STOP')
    R['owner_browser_confirmed']=True
    need(shutil.disk_usage(tempfile.gettempdir()).free>=512*M,'TEMP_DISK_MINIMUM')
    root=pathlib.Path(tempfile.mkdtemp(prefix='lap-s2-browser-'));server=None;session=Session(split=True,snapshot_path=pathlib.Path.cwd()/'S2_PARTIAL_EVIDENCE.json',recovery=True)
    R['split_protocol']=RECOVERY_PROTOCOL;R['split_evidence']=None
    try:
        package(root)
        contents={}
        for n in ('index.html','proof.css','proof.mjs'):contents['/'+n]=(HERE/n).read_bytes()
        for n in ('maplibre-gl.mjs','maplibre-gl-worker.mjs','maplibre-gl-shared.mjs','maplibre-gl.css'):contents['/'+n]=(root/n).read_bytes()
        R['local_hashes']={k:sha(v) for k,v in contents.items()}
        server=create_server(contents,session);R['fixture_csp']=True
        session.start=time.monotonic()
        print('\nOpen this address in a new tab in your EXISTING browser:',flush=True)
        print(session.origin+'/index.html',flush=True)
        print('Recovery-only: follow the guide continuously; no regional tour or intermediate screenshots. Max 10 minutes; save reserve 45s.',flush=True)
        while not session.done and time.monotonic()-session.start<600:server.handle_request()
        with session.lock:
            finished=R['browser'] is not None;session.done=True
        R['session_seconds']=round(time.monotonic()-session.start,2);R['session_held']=session.held
        if not finished:R['errors'].append('SESSION_TIMEOUT')
        R['status']='REVIEW_REQUIRED' if finished and not session.held and not R['errors'] else 'HELD'
        # The owner's observed view confirmations and measured evidence remain review inputs, not automatic acceptance.
        if finished:
            b=R['browser']
            R['browser_evidence_complete']=bool(recovery_complete(R.get('split_evidence'),b) and R.get('local_provider_requests')==0 and R.get('tilejson_attribution_verified') and b.get('cap',{}).get('webgl2') and R.get('blocked') and R.get('reconnected') and R.get('session_seconds',600)<600)
            if not R['browser_evidence_complete']:R['status']='HELD';R['errors'].append('BROWSER_EVIDENCE_INCOMPLETE')
        print('Proof ended. Close the proof tab. Existing browser stays open.',flush=True)
    finally:
        if server:server.server_close()
        try:shutil.rmtree(root);R['cleanup']=not root.exists()
        except OSError:R['errors'].append('TEMP_CLEANUP')
        if not R['cleanup']:R['status']='HELD'
def main():
    args=sys.argv[1:]
    offline=args==['--selftest']
    if not offline:
        try:
            need(len(args)==3 and args[-1]=='--split','S2_SPLIT_REQUIRED')
            R['operation_id']=task_identity(args[:2])
        except RuntimeError:print('S2_TASK_ID');return 1
        if any((pathlib.Path.cwd()/n).exists() for n in (RAW_NAME,'S2_PARTIAL_EVIDENCE.json','S2_PARTIAL_EVIDENCE.tmp')):print('S2_EXISTING_RECEIPT_STOP');return 1
    if not offline:R['split_protocol']=RECOVERY_PROTOCOL if R['operation_id']==RECOVERY_TASK else SPLIT_PROTOCOL;R['split_evidence']=None
    try:
        R['offline_tests']=tests()+server_tests()+split_server_tests()+tls_read_tests()+archive_deadline_tests()+recovery_server_tests()
        if offline:print('S2_OFFLINE_PASS '+str(R['offline_tests']));return 0
        run()
    except KeyboardInterrupt:R['errors'].append('OWNER_INTERRUPTED');R['status']='HELD'
    except Exception as e:R['errors'].append(str(e) if isinstance(e,RuntimeError) and re.fullmatch(r'[A-Z0-9_]+',str(e)) else type(e).__name__);R['status']='HELD'
    if offline:return 1
    out=pathlib.Path.cwd()/RAW_NAME
    # Do not overwrite an earlier receipt.
    if out.exists():print('S2_EXISTING_RECEIPT_STOP');return 1
    with out.open('x',encoding='utf-8') as f:json.dump(R,f,indent=2,ensure_ascii=True,allow_nan=False)
    print('S2_RECEIPT '+str(out.name)+' '+R['status'])
    print('Receipt SHA256: '+sha(out.read_bytes()))
    return 0 if R['status']=='REVIEW_REQUIRED' else 1
if __name__=='__main__':sys.exit(main())
