"""D256 offline OSM XML gzip audit; no network or routing execution."""
import collections
import gzip
import hashlib
import http.client
import io
import json
import math
from pathlib import Path
import re
import sys
import subprocess
from urllib.parse import urlsplit
from xml.parsers import expat

CAP = 8 * 1024 * 1024
BOUNDS = (18.457, -34.11578, 18.48119, -34.09683)


def require(condition, code):
    if not condition:
        raise ValueError(code)


def identifier(value):
    require(isinstance(value, str) and re.fullmatch(r'[1-9][0-9]{0,15}', value) and int(value) <= 9007199254740991, 'ID')
    return int(value)


def audit(raw):
    require(0 < len(raw) <= CAP and raw[:2] == b'\x1f\x8b', 'GZIP_INPUT')
    sets = {kind: {} for kind in ('node', 'way', 'relation')}
    stack, current = [], None
    refs = count = decoded = 0
    bounds_seen = False
    tags = collections.Counter()
    parser = expat.ParserCreate('UTF-8')

    def reject(*args):
        raise ValueError('XML_DECLARATION_FORBIDDEN')

    def start(name, attrs):
        nonlocal current, refs, count, bounds_seen
        require(len(stack) < 3 and len(attrs) <= 16, 'XML_DEPTH_OR_ATTRIBUTES')
        require(not {'user', 'uid', 'changeset'}.intersection(attrs), 'CONTRIBUTOR_METADATA')
        parent = stack[-1] if stack else None
        if parent is None:
            require(name == 'osm' and attrs.get('version') == '0.6', 'OSM_ROOT')
        elif parent == 'osm':
            if name == 'bounds':
                require(not bounds_seen and count == 0, 'BOUNDS_ORDER')
                bounds = tuple(float(attrs[k]) for k in ('minlon', 'minlat', 'maxlon', 'maxlat'))
                require(all(math.isfinite(v) and abs(v-b) <= 1e-7 for v,b in zip(bounds, BOUNDS)), 'BOUNDS_MISMATCH')
                bounds_seen = True
            else:
                require(name in sets, 'OSM_ELEMENT')
                count += 1
                require(count <= 50000, 'ELEMENT_CAP')
                key = identifier(attrs.get('id'))
                require(key not in sets[name], 'DUPLICATE_ELEMENT')
                current = {'tags': {}, 'refs': []}
                sets[name][key] = current
                if name == 'node':
                    lon, lat = float(attrs['lon']), float(attrs['lat'])
                    require(math.isfinite(lon) and math.isfinite(lat) and abs(lon)<=180 and abs(lat)<=90, 'COORDINATE')
                    current['point'] = (lon,lat)
        elif parent in sets:
            require(current is not None, 'ELEMENT_CONTEXT')
            if name == 'tag':
                k,v = attrs['k'],attrs['v']
                require(0<len(k)<=256 and len(v)<=8192 and k not in current['tags'] and len(current['tags'])<512, 'TAG')
                current['tags'][k] = v
                if k.split(':')[0] in ('access','vehicle','motor_vehicle','motorcar','hgv','goods','oneway','maxheight','maxwidth','maxlength','maxweight','maxaxleload','maxaxles','hazmat','barrier','restriction','except','maxspeed','junction','bridge','tunnel','layer'):
                    tags[k] += 1
            elif name == 'nd' and parent == 'way':
                current['refs'].append(('node', identifier(attrs['ref'])))
                refs += 1
            elif name == 'member' and parent == 'relation':
                require(attrs['type'] in sets and len(attrs['role'])<=256, 'MEMBER')
                current['refs'].append((attrs['type'], identifier(attrs['ref'])))
                refs += 1
            else:
                raise ValueError('OSM_CHILD')
            require(refs<=250000 and len(current['refs'])<=20000, 'REFERENCE_CAP')
        else:
            raise ValueError('OSM_NESTING')
        stack.append(name)

    def end(name):
        nonlocal current
        stack.pop()
        if name in sets:
            if name == 'way':
                require(len(current['refs'])>=2, 'WAY_NODES')
            if name == 'relation':
                require(bool(current['refs']), 'RELATION_MEMBERS')
            current = None

    def chars(value):
        require(not value.strip(), 'XML_TEXT')

    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = chars
    parser.StartDoctypeDeclHandler = reject
    parser.EntityDeclHandler = reject
    parser.ExternalEntityRefHandler = reject
    parser.ProcessingInstructionHandler = reject
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
        while True:
            chunk = stream.read(min(65536,CAP+1-decoded))
            if not chunk:
                break
            decoded += len(chunk)
            require(decoded<=CAP, 'DECODED_CAP')
            parser.Parse(chunk, False)
    parser.Parse(b'', True)
    nodes, ways, relations = (sets[k] for k in ('node','way','relation'))
    roads = [v for v in ways.values() if 'highway' in v['tags']]
    require(bool(roads), 'NO_ROADS')
    # Missing members of any relation are counted, not silently discarded.
    def missing(element):
        return sum(ref not in sets[kind] for kind,ref in element['refs'])
    restrictions = [v for v in relations.values() if v['tags'].get('type','').split(':')[0]=='restriction']
    missing_way_nodes = sum(map(missing,ways.values()))
    missing_restriction_members = sum(map(missing,restrictions))
    missing_all_members = sum(map(missing,relations.values()))
    w,s,e,n = BOUNDS
    outside = sum(not(w<=v['point'][0]<=e and s<=v['point'][1]<=n) for v in nodes.values())
    status = 'STRUCTURE_ONLY' if bounds_seen and not missing_way_nodes and not missing_all_members else 'STRUCTURE_HELD'
    return {'status':status,'supplier':'BBBike (owner supplied; not independently authenticated)','snapshot':None,'bounds_header':'MATCH' if bounds_seen else 'ABSENT_UNVERIFIED','compressed_bytes':len(raw),'decoded_bytes':decoded,'sha256':hashlib.sha256(raw).hexdigest(),'counts':{'nodes':len(nodes),'ways':len(ways),'relations':len(relations),'highway_ways':len(roads),'railway_ways':sum('railway' in v['tags'] for v in ways.values()),'restriction_relations':len(restrictions),'refs':refs,'outside_nodes':outside,'missing_way_nodes':missing_way_nodes,'missing_restriction_members':missing_restriction_members,'missing_all_relation_members':missing_all_members},'restriction_tag_counts':dict(sorted(tags.items())),'graph_completeness':'NOT_PROVEN','restriction_interpretation':'NOT_RUN','actual_parity':'NOT_RUN','attribution':'OpenStreetMap contributors, ODbL 1.0, https://www.openstreetmap.org/copyright'}


def download_target(url):
    require(len(url)<=2048 and not any(ord(c)<33 or ord(c)>126 for c in url), 'URL_SHAPE')
    u=urlsplit(url)
    require(u.scheme=='https' and u.netloc in ('download.bbbike.org','download2.bbbike.org') and not u.query and not u.fragment and u.path.startswith('/osm/extract/') and u.path.endswith('.osm.gz'), 'SUPPLIER_URL')
    return u.netloc,u.path


def fetch_file(url, root):
    host,path=download_target(url)
    root.mkdir(mode=0o700)  # separate exclusive session, no replay
    (root/'claim.json').write_text(json.dumps({'authority':'D-256','supplier_host':host}),encoding='utf-8')
    conn=http.client.HTTPSConnection(host,timeout=30)
    try:
        conn.request('GET',path,headers={'Accept-Encoding':'identity','User-Agent':'LaPioche-Portfolio-Reference/1.0','Connection':'close'})
        response=conn.getresponse()
        (root/'http_status.json').write_text(json.dumps({'http_status':response.status}),encoding='utf-8')
        require(response.status==200,'HTTP_NOT_200')
        require(response.getheader('Content-Encoding','identity').lower()=='identity','ENCODING')
        size=response.getheader('Content-Length')
        require(isinstance(size,str) and re.fullmatch(r'[0-9]{1,12}',size) and 0<int(size)<=CAP,'DOWNLOAD_LENGTH')
        raw=response.read(int(size)+1)
        require(len(raw)==int(size),'DOWNLOAD_TRUNCATED')
        with (root/'extract.osm.gz').open('xb') as f:
            f.write(raw)
        require(hashlib.sha256((root/'extract.osm.gz').read_bytes()).digest()==hashlib.sha256(raw).digest(),'WRITE_VERIFY')
        receipt=audit(raw)
        receipt['supplier']='BBBike HTTPS file; selected job and dataset snapshot not independently authenticated'
        with (root/'receipt.json').open('x',encoding='utf-8') as f:
            json.dump(receipt,f,ensure_ascii=True)
        return receipt
    finally:
        conn.close()


def private_root():
    repo=Path(__file__).resolve().parents[2]
    rel='.runtime/routing/OSM-D256-MUIZENBERG-01'
    require(subprocess.run(['git','check-ignore','-q','--',rel],cwd=repo).returncode==0,'NOT_IGNORED')
    require(not subprocess.check_output(['git','ls-files','--',rel],cwd=repo).strip(),'TRACKED_PATH')
    for p in (repo/'.runtime',repo/'.runtime/routing'):
        require(not p.is_symlink() and not (hasattr(p,'is_junction') and p.is_junction()),'LINKED_PATH')
        p.mkdir(mode=0o700,exist_ok=True)
    return repo/rel


def main():
    if len(sys.argv)==3 and sys.argv[1]=='--download':
        raise SystemExit('D256 acquisition consumed; use existing local file only, no redownload.')
    else:
        require(len(sys.argv)==2, 'SUPPLY_LOCAL_GZIP_PATH')
        path = Path(sys.argv[1])
        with path.open('rb') as f:
            raw = f.read(CAP+1)
        receipt=audit(raw)
    print(json.dumps(receipt,ensure_ascii=True))


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print('HELD:', str(exc) if type(exc) is ValueError and re.fullmatch(r'[A-Z0-9_]{1,64}',str(exc)) else type(exc).__name__)
        raise SystemExit(1)
