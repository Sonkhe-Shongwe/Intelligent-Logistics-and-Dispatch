"""D256 offline topology diagnostic, not an operational router or cost oracle."""
import collections as C
import gzip, hashlib, io, json, math, sys
from xml.etree import ElementTree as ET
CAP=8*1024*1024
DIGEST='016c73cd72c576e26fa17fd12296f98cdfae2641cb8d830e24eff2b0572a7cc5'
BOUNDS=(18.457,-34.11578,18.481,-34.097)
CLASSES={'primary','secondary','tertiary','residential','living_street'}
ENDPOINTS={'A':('228767727','34002798','34002799'),'B':('225440247','205232964','34003146'),'C':('228767698','745254347','13893652135')}
CHAIN={'744391059','5054774','744391060','744391055','744391056','744391058','225440245','228767686'}

def require(ok):
    if not ok: raise ValueError('unexpected diagnostic input')

def review(raw):
    require(len(raw)<=CAP and hashlib.sha256(raw).hexdigest()==DIGEST)
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as f: xml=f.read(CAP+1)
    require(len(xml)<=CAP and b'<!DOCTYPE' not in xml and b'<!ENTITY' not in xml)
    root=ET.fromstring(xml)
    def tags(e): return {x.attrib['k']:x.attrib['v'] for x in e.findall('tag')}
    nodes={x.attrib['id']:(float(x.attrib['lon']),float(x.attrib['lat']),tags(x)) for x in root.findall('node')}
    ways={x.attrib['id']:([y.attrib['ref'] for y in x.findall('nd')],tags(x)) for x in root.findall('way')}
    roads={k:v for k,v in ways.items() if 'highway' in v[1]}
    require(len(nodes)==10808 and len(roads)==782)
    w,s,e,n=BOUNDS
    def inside(i): return w<=nodes[i][0]<=e and s<=nodes[i][1]<=n
    banned=set(); bridge_missing=[]
    for x in root.findall('relation'):
        t=tags(x); m=[(y.attrib['type'],y.attrib['ref'],y.attrib['role']) for y in x.findall('member')]
        if t.get('type')=='restriction':
            require(t.get('restriction') in ('no_u_turn','no_right_turn') and set(t)=={'type','restriction'} and len(m)==3)
            by={role:(kind,ref) for kind,ref,role in m}
            a,v,b=(by[k][1] for k in ('from','via','to'))
            require(by['from'][0]==by['to'][0]=='way' and by['via'][0]=='node' and v in ways[a][0] and v in ways[b][0])
            banned.add((a,v,b))
        if t.get('type')=='bridge':
            absent=sum(kind=='way' and ref not in ways for kind,ref,_ in m)
            if absent: bridge_missing.append({'missing_ways':absent,'present_highway_members':sum(kind=='way' and ref in roads for kind,ref,_ in m)})
    require(len(banned)==4 and {k for k,(ns,t) in roads.items() if t.get('maxheight')=='2.5'}==CHAIN)
    selected={k:(ns,t) for k,(ns,t) in roads.items() if t['highway'] in CLASSES and t.get('access','yes')=='yes' and t.get('motor_vehicle','yes')=='yes' and t.get('area','no')=='no'}
    def graph(height):
        g=C.defaultdict(list); edges=set(); active=set()
        def node_ok(i):
            t=nodes[i][2]
            return inside(i) and t.get('access','yes')=='yes' and t.get('motor_vehicle','yes')=='yes' and (not t.get('barrier') or (t['barrier']=='height_restrictor' and t.get('maxheight')=='2.5' and height<=2.5)) and ('maxheight' not in t or float(t['maxheight'])>=height)
        for k,(ns,t) in selected.items():
            if 'maxheight' in t and float(t['maxheight'])<height: continue
            require(t.get('oneway','no') in ('yes','no') and t.get('junction','roundabout')=='roundabout')
            one=t.get('oneway','yes' if t.get('junction')=='roundabout' else 'no')=='yes'
            for a,b in zip(ns,ns[1:]):
                if a==b or not(node_ok(a) and node_ok(b)): continue
                label=next((x for x,(way,u,v) in ENDPOINTS.items() if k==way and {a,b}=={u,v}),None)
                parts=[(a,label),(label,b)] if label else [(a,b)]
                for u,v in parts:
                    edges.add((u,v,k))
                    if not one: edges.add((v,u,k))
                active.add(k)
        for u,v,k in sorted(edges): g[u].append((v,k))
        return g,edges,active
    def reach(g,source,target,require_bridge=False):
        # Incoming way AND prior node; no immediate reversal, mapped forbidden turns.
        todo=C.deque([(None,source,None,False)]); seen=set(todo)
        while todo:
            prev,u,k,crossed=todo.popleft()
            if u==target and (crossed or not require_bridge): return True
            for v,nk in g[u]:
                if v==prev or (k,u,nk) in banned: continue
                state=(u,v,nk,crossed or nk in CHAIN)
                if state not in seen: seen.add(state);todo.append(state)
        return False
    out={}
    for h in (2.2,3.5):
        g,edges,active=graph(h)
        pairs=[a+b for a in ENDPOINTS for b in ENDPOINTS if a!=b]
        out[str(h)]={'directed_edges':len(edges),'active_ways':len(active),'restricted_ways_present':len(CHAIN&active),'reachable':{p:reach(g,*p) for p in pairs},'blocked_turns_represented':sum(any(v==via and k==a for u,v,k in edges) and any(u==via and k==b for u,v,k in edges) for a,via,b in banned)}
    return {'status':'TOPOLOGY_DIAGNOSTIC_ONLY','selected_ways_before_node_height_checks':len(selected),'explicit_turn_rules':len(banned),'height_restrictor_nodes':sum(inside(i) and t.get('barrier')=='height_restrictor' and t.get('maxheight')=='2.5' for i,(_,_,t) in nodes.items()),'incomplete_bridge_relations':bridge_missing,'profiles':out,'costs':'NOT_RUN','actual_parity':'NOT_RUN','graph_completeness':'NOT_PROVEN'}

if __name__=='__main__':
    with open(sys.argv[1],'rb') as f: raw=f.read(CAP+1)
    print(json.dumps(review(raw),sort_keys=True))
