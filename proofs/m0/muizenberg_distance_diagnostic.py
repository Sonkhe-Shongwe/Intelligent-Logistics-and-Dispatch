"""D256 static planar distance diagnostic on exact supplied extract.
Not a truck route admission, travel-time estimator or external-engine parity test.
© OpenStreetMap contributors, ODbL 1.0; BBBike extract.
"""
import collections as C
import gzip, hashlib, heapq, io, json, math, sys
from xml.etree import ElementTree as ET
CAP=8*1024*1024
DIGEST='016c73cd72c576e26fa17fd12296f98cdfae2641cb8d830e24eff2b0572a7cc5'
BOUNDS=(18.457,-34.11578,18.481,-34.097)
CLASSES={'primary','secondary','tertiary','residential','living_street'}
ENDPOINTS={'A':('228767727','34002798','34002799',(18.467992,-34.1059306)),'B':('225440247','205232964','34003146',(18.470195,-34.1066855)),'C':('228767698','745254347','13893652135',(18.4689818,-34.1061502))}
CHAIN={'744391059','5054774','744391060','744391055','744391056','744391058','225440245','228767686'}
PROBES=(((18.4688612,-34.1068167),(18.4690227,-34.1067989),(18.4690681,-34.1067939),(18.4692296,-34.1067761)),((18.4692245,-34.1068249),(18.4690636,-34.1068456),(18.4690185,-34.1068519),(18.4688579,-34.1068745)))
KX=111195*math.cos(math.radians(-34.1068)); KY=111195
TOL=1e-6 # metres, algorithm arithmetic comparison only; not engine tolerance
PAIRS=('AB','BA','AC','CA','BC','CB')

def require(ok):
    if not ok: raise ValueError('unexpected diagnostic input or mismatch')

def xy(p): return ((p[0]-18.469)*KX,(p[1]+34.1068)*KY)

def projection(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]; d=dx*dx+dy*dy
    t=max(0.,min(1.,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/d)) if d else 0.
    return (a[0]+t*dx,a[1]+t*dy)

def clearance(path):
    return min(math.dist(xy(p),projection(xy(p),a,b)) for direction in PROBES for p in direction[1:3] for a,b in zip(path,path[1:]))

def crossing(path,direction):
    # Same ordered 8m probe corridor test as the H02 geometry fixture.
    probes=list(map(xy,PROBES[direction])); sign=1 if direction==0 else -1
    hits=[]
    for i,(u,v) in enumerate(zip(path,path[1:])):
        if (v[0]-u[0])*sign<=0: continue
        for k,p in enumerate(probes):
            if (u[0]-p[0])*sign<=0<(v[0]-p[0])*sign:
                t=(p[0]-u[0])/(v[0]-u[0]); q=(p[0],u[1]+t*(v[1]-u[1]))
                if math.dist(p,q)<=8: hits.append((i+t,k,q))
    hits.sort()
    if [h[1] for h in hits]!=[0,1,2,3]: return False
    first,last=hits[0],hits[-1]
    middle=[first[2]]+path[math.floor(first[0])+1:math.floor(last[0])+1]+[last[2]]
    return all(math.dist(q,projection(q,probes[0],probes[-1]))<=8 for q in middle) and all((v[0]-u[0])*sign>=0 for u,v in zip(middle,middle[1:]))

def dijkstra(edges, banned, source, target):
    g=C.defaultdict(list)
    for u,v,k,w in edges: g[u].append((v,k,w))
    start=('',source,''); best={start:0.}; pred={}; todo=[(0.,start)]
    while todo:
        d,state=heapq.heappop(todo); prev,u,k=state
        if d!=best[state]: continue
        if u==target:
            path=[]; cur=state
            while cur!=start: path.append(cur); cur=pred[cur]
            return d,[start]+path[::-1]
        for v,nk,w in g[u]:
            if v==prev or (k,u,nk) in banned: continue
            nxt=(u,v,nk); nd=d+w
            if nd<best.get(nxt,math.inf): best[nxt]=nd; pred[nxt]=state; heapq.heappush(todo,(nd,nxt))
    return math.inf,[]

def relaxation(edges,banned,source):
    # Independent synchronous Bellman-Ford relaxation over explicit edge states.
    start=('',source,''); incoming=C.defaultdict(list)
    for u,v,k,w in edges: incoming[v].append((u,v,k))
    transitions=[]
    for u,v,k,w in edges:
        dest=(u,v,k)
        if u==source: transitions.append((start,dest,w))
        for p in incoming[u]:
            if p[0]!=v and (p[2],u,k) not in banned: transitions.append((p,dest,w))
    d={start:0.}
    for _ in range(len(edges)+1):
        nxt=d.copy()
        for a,b,w in transitions:
            nd=d.get(a,math.inf)+w
            if nd<nxt.get(b,math.inf): nxt[b]=nd
        if nxt==d: return d
        d=nxt
    raise ValueError('relaxation did not converge')

def review(raw, graph_review=None):
    require(len(raw)<=CAP and hashlib.sha256(raw).hexdigest()==DIGEST)
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as f: xml=f.read(CAP+1)
    require(len(xml)<=CAP and b'<!DOCTYPE' not in xml and b'<!ENTITY' not in xml)
    root=ET.fromstring(xml)
    def tags(e): return {x.attrib['k']:x.attrib['v'] for x in e.findall('tag')}
    nodes={x.attrib['id']:(float(x.attrib['lon']),float(x.attrib['lat']),tags(x)) for x in root.findall('node')}
    roads={x.attrib['id']:([y.attrib['ref'] for y in x.findall('nd')],tags(x)) for x in root.findall('way') if 'highway' in tags(x)}
    require(len(nodes)==10808 and len(roads)==782)
    w,s,e,n=BOUNDS
    def inside(i): return w<=nodes[i][0]<=e and s<=nodes[i][1]<=n
    banned=set()
    for x in root.findall('relation'):
        t=tags(x)
        if t.get('type')!='restriction': continue
        require(t.get('restriction') in ('no_u_turn','no_right_turn') and set(t)=={'type','restriction'})
        m=x.findall('member'); require(len(m)==3)
        by={y.attrib['role']:(y.attrib['type'],y.attrib['ref']) for y in m}
        a,v,b=(by[k][1] for k in ('from','via','to'))
        require(by['from'][0]==by['to'][0]=='way' and by['via'][0]=='node' and v in roads[a][0] and v in roads[b][0])
        banned.add((a,v,b))
    require(len(banned)==4 and {k for k,(ns,t) in roads.items() if t.get('maxheight')=='2.5'}==CHAIN)
    selected={k:(ns,t) for k,(ns,t) in roads.items() if t['highway'] in CLASSES and t.get('access','yes')=='yes' and t.get('motor_vehicle','yes')=='yes' and t.get('area','no')=='no'}
    coords={k:xy(v[:2]) for k,v in nodes.items() if inside(k)}
    snaps={}
    for label,(k,a,b,p) in ENDPOINTS.items():
        require(k in selected and any({u,v}=={a,b} for u,v in zip(selected[k][0],selected[k][0][1:])))
        coords[label]=projection(xy(p),coords[a],coords[b]); snaps[label]=math.dist(xy(p),coords[label]); require(snaps[label]<=10)
    left,bottom=xy((w,s)); right,top=xy((e,n))
    def to_boundary(p):
        x,y=coords[p]; return min(x-left,right-x,y-bottom,top-y)
    out={}
    for height in (2.2,3.5):
        def node_ok(i):
            t=nodes[i][2]
            return inside(i) and t.get('access','yes')=='yes' and t.get('motor_vehicle','yes')=='yes' and (not t.get('barrier') or (t['barrier']=='height_restrictor' and t.get('maxheight')=='2.5' and height<=2.5)) and ('maxheight' not in t or float(t['maxheight'])>=height)
        edge_set=set()
        for k,(ns,t) in selected.items():
            if 'maxheight' in t and float(t['maxheight'])<height: continue
            require(t.get('oneway','no') in ('yes','no') and t.get('junction','roundabout')=='roundabout')
            one=t.get('oneway','yes' if t.get('junction')=='roundabout' else 'no')=='yes'
            for a,b in zip(ns,ns[1:]):
                if a==b or not(node_ok(a) and node_ok(b)): continue
                label=next((x for x,(way,u,v,_) in ENDPOINTS.items() if k==way and {a,b}=={u,v}),None)
                for u,v in ([(a,label),(label,b)] if label else [(a,b)]):
                    edge_set.add((u,v,k))
                    if not one: edge_set.add((v,u,k))
        edges=[(u,v,k,math.dist(coords[u],coords[v])) for u,v,k in sorted(edge_set)]
        require(all(w>=0 and math.isfinite(w) for u,v,k,w in edges))
        if graph_review is not None:
            out[str(height)]=graph_review(edges,banned,coords,roads,height)
            continue
        comparisons={a:relaxation(edges,banned,a) for a in ENDPOINTS}
        rows={}; distances={}
        for pair in PAIRS:
            a,b=pair; distance,states=dijkstra(edges,banned,a,b)
            independent=min((d for k,d in comparisons[a].items() if k[1]==b),default=math.inf)
            require(states and abs(distance-independent)<=TOL)
            path=[coords[k[1]] for k in states]
            summed=math.fsum(math.dist(u,v) for u,v in zip(path,path[1:]))
            require(abs(distance-summed)<=TOL)
            require(all((u[1],v[1],v[2]) in edge_set and v[1]!=u[0] and (u[2],u[1],v[2]) not in banned for u,v in zip(states,states[1:])))
            distances[pair]=distance
            chain_count=sum(k[2] in CHAIN for k in states); near=clearance(path)
            lower=to_boundary(a)+to_boundary(b)
            rows[pair]={'distance_m':round(distance,3),'algorithm_delta_m':abs(distance-independent),'path_sum_delta_m':abs(distance-summed),'edge_count':len(states)-1,'restricted_edges':chain_count,'crossing_directions':[d for d in (0,1) if crossing(path,d)],'rail_probe_clearance_m':round(near,3),'avoids_25m':near>25,'boundary_exit_lower_bound_m':round(lower,3),'shorter_than_boundary_exit_bound':distance+TOL<lower}
            if height==3.5: require(chain_count==0)
        choices={'AB_RETURN':('AB','BA'),'AC_RETURN':('AC','CA'),'ABC_RETURN':('AB','BC','CA'),'ACB_RETURN':('AC','CB','BA'),'SEPARATE_RETURN':('AB','BA','AC','CA')}
        out[str(height)]={'edges':len(edges),'cases':rows,'distance_choice_sums_m':{k:round(math.fsum(distances[a] for a in v),3) for k,v in choices.items()}}
    if graph_review is not None: return out
    return {'status':'DISTANCE_DIAGNOSTIC_ONLY','objective':'sum of fixed local planar segment lengths, metres','algorithm_tolerance_m':TOL,'snap_distances_m':{k:round(v,6) for k,v in snaps.items()},'profiles':out,'duration':'NOT_RUN','actual_parity':'NOT_RUN','graph_completeness':'NOT_PROVEN','attribution':'OpenStreetMap contributors, ODbL 1.0; BBBike extract'}

if __name__=='__main__':
    with open(sys.argv[1],'rb') as f: raw=f.read(CAP+1)
    print(json.dumps(review(raw),sort_keys=True,indent=2))
