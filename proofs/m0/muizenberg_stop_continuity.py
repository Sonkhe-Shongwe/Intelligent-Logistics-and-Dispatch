"""Offline ordered-stop continuity on the prior provisional D256 graph."""
import collections as C
import heapq, math, json, sys
from muizenberg_distance_diagnostic import review, dijkstra, TOL, CAP

SEQUENCES={'AB_RETURN':'ABA','AC_RETURN':'ACA','ABC_RETURN':'ABCA','ACB_RETURN':'ACBA'}

def advance(state, v, way, sequence):
    prev,u,k,stage=state
    return (u,v,way,stage+int(stage<len(sequence) and v==sequence[stage]))

def solve(edges,banned,sequence,queue=False):
    g=C.defaultdict(list)
    for u,v,k,w in edges: g[u].append((v,k,w))
    start=('',sequence[0],'',1); best={start:0.}; pred={}; pending=C.deque([start]) if queue else [(0.,start)]
    queued={start}; finish=None
    while pending:
        if queue:
            state=pending.popleft();queued.discard(state);d=best[state]
        else:
            d,state=heapq.heappop(pending)
            if d!=best[state]: continue
        prev,u,k,stage=state
        if stage==len(sequence):
            if finish is None or d<best[finish]: finish=state
            if not queue: break
            continue
        for v,nk,w in g[u]:
            if v==prev or (k,u,nk) in banned: continue
            nxt=advance(state,v,nk,sequence);nd=d+w
            if nd<best.get(nxt,math.inf):
                best[nxt]=nd;pred[nxt]=state
                if queue:
                    if nxt not in queued: pending.append(nxt);queued.add(nxt)
                else: heapq.heappush(pending,(nd,nxt))
    if finish is None: return math.inf,[]
    path=[finish]
    while path[-1]!=start: path.append(pred[path[-1]])
    return best[finish],path[::-1]

def examine(edges,banned,coords,roads,height):
    rows={};weights={(u,v,k):w for u,v,k,w in edges}
    active={k for u,v,k,w in edges}; speed=lambda k: roads[k][1].get('maxspeed')
    for label,sequence in SEQUENCES.items():
        legs=[dijkstra(edges,banned,a,b) for a,b in zip(sequence,sequence[1:])]
        independent=math.fsum(d for d,p in legs)
        joins=[(p[-1],q[1]) for (_,p),(_,q) in zip(legs,legs[1:])]
        bad=sum(a[0]==b[1] or (a[2],a[1],b[2]) in banned for a,b in joins)
        d,path=solve(edges,banned,sequence);check,_=solve(edges,banned,sequence,True)
        if not math.isfinite(d):
            assert d==check==math.inf and not path
            rows[label]={"independent_leg_sum_m":round(independent,3),"continuous_distance_m":None,"continuity_penalty_m":None,"invalid_independent_joins":bad,"algorithm_agreement":True,"status":"UNREACHABLE_IN_MODEL","distance_without_speed_tag_m":None,"duration":"NOT_RUN"}
            continue
        assert abs(d-check)<=TOL and d+TOL>=independent
        assert ''.join(b[1] for a,b in zip(path,path[1:]) if b[3]>a[3])==sequence[1:]
        assert all(b==advance(a,b[1],b[2],sequence) and b[1]!=a[0] and (a[2],a[1],b[2]) not in banned for a,b in zip(path,path[1:]))
        lengths=[(weights[a[1],b[1],b[2]],speed(b[2])) for a,b in zip(path,path[1:])]
        assert abs(math.fsum(w for w,s in lengths)-d)<=TOL
        rows[label]={'status':'REACHABLE_IN_MODEL','algorithm_agreement':True,'independent_leg_sum_m':round(independent,3),'continuous_distance_m':round(d,3),'continuity_penalty_m':round(d-independent,3),'invalid_independent_joins':bad,'algorithm_delta_m':abs(d-check),'distance_without_speed_tag_m':round(math.fsum(w for w,s in lengths if s is None),3),'duration':'NOT_RUN'}
    return {'height_m':height,'active_ways':len(active),'active_ways_without_speed_tag':sum(speed(k) is None for k in active),'sequences':rows}

def main(raw):
    result=review(raw,graph_review=examine)
    return {'status':'STOP_CONTINUITY_DIAGNOSTIC_ONLY','profiles':result,'objective':'same fixed planar distance; ordered stops with incoming-state preservation','actual_parity':'NOT_RUN','duration':'NOT_RUN'}

def self_test():
    # Isolated two-way dead end: each leg is possible, turn-state return is not.
    dead=[('A','B','w',1.),('B','A','w',1.)]
    assert dijkstra(dead,set(),'A','B')[0]==dijkstra(dead,set(),'B','A')[0]==1.
    assert solve(dead,set(),'ABA')[0]==solve(dead,set(),'ABA',True)[0]==math.inf
    loop=dead+[('B','X','x',1.),('X','Y','y',1.),('Y','A','z',1.)]
    assert solve(loop,set(),'ABA')[0]==solve(loop,set(),'ABA',True)[0]==4.
    assert solve(loop,{('w','B','x')},'ABA')[0]==solve(loop,{('w','B','x')},'ABA',True)[0]==math.inf
    print('PASS 4 synthetic assertions: independent legs, dead end, loop, prohibited turn')

if __name__=='__main__':
    if sys.argv[1:]==['--self-test']:
        self_test();sys.exit(0)
    with open(sys.argv[1],'rb') as f: raw=f.read(CAP+1)
    print(json.dumps(main(raw),sort_keys=True,indent=2))
