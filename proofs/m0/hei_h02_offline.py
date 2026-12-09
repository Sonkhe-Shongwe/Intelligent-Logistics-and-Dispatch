"""H02 offline contract only. No credential, socket or live CLI.
Derived reference points: © OpenStreetMap contributors, ODbL 1.0,
https://www.openstreetmap.org/copyright; base 2026-12-09T04:32:16Z.
Not a survey or real-world navigation recommendation.
"""
import hashlib
import json
import math
import unittest

PATH = '/openrouteservice/v2/directions/driving-hgv/geojson'
WEST = (18.467992, -34.1059306)
EAST = (18.470195, -34.1066855)
# Ordered road-side gates and rail intersections; each direction has its own reference.
PROBES = (
    ((18.4688612,-34.1068167),(18.4690227,-34.1067989),
     (18.4690681,-34.1067939),(18.4692296,-34.1067761)),
    ((18.4692245,-34.1068249),(18.4690636,-34.1068456),
     (18.4690185,-34.1068519),(18.4688579,-34.1068745)),
)
HASHES = (
    'fced6adf5c2ec07c900e52a42bb70afead25fdf7830bbf3eb82210485be2d9d1',
    '26d3f35396f92d582fe864e20e6f3ab658c649c6cabb32ab061500797cbc900e',
    '69f2b4e202f8cf5cdeb4bf44f76d8852c05d8db5f20371800fa8eea3b0048349',
    '8e8c1a7cb3d33d69c5a313c662096e72e4e15efdaad132b21ba83022094a2fef',
)
KX = 111195 * math.cos(math.radians(-34.1068))
KY = 111195


def body(index):
    if type(index) is not int or not 0 <= index < 4:
        raise ValueError('INDEX')
    coords = [WEST,EAST] if index < 2 else [EAST,WEST]
    request = dict(coordinates=coords, preference='fastest', units='m',
                   geometry=True, instructions=True, radiuses=[10,10],
                   options=dict(vehicle_type='hgv',profile_params=dict(restrictions=dict(
                       length=6.0,width=2.0,height=(2.2,3.5)[index%2],
                       weight=3.5,axleload=2.0,hazmat=False))))
    raw = json.dumps(request,sort_keys=True,separators=(',',':'),allow_nan=False).encode('ascii')
    if hashlib.sha256(raw).hexdigest() != HASHES[index]:
        raise ValueError('REQUEST_HASH')
    return raw


def xy(p):
    if not isinstance(p,(list,tuple)) or len(p)!=2 or any(type(v) not in (int,float) or not math.isfinite(v) for v in p):
        raise ValueError('COORDINATE')
    if not -180<=p[0]<=180 or not -90<=p[1]<=90:
        raise ValueError('COORDINATE')
    return ((p[0]-18.469)*KX,(p[1]+34.1068)*KY)


def point_segment(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]
    t=0 if dx==dy==0 else max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy)))
    return math.dist(p,(a[0]+t*dx,a[1]+t*dy))


def classify(coords,index):
    """Geometry-only verdict. Transport, metrics and provenance remain separate gates."""
    body(index)
    if not isinstance(coords,(list,tuple)) or not 2<=len(coords)<=20000:
        return 'HOLD'
    try:
        path=list(map(xy,coords))
    except (ValueError,OverflowError):
        return 'HOLD'
    start,end=(WEST,EAST) if index<2 else (EAST,WEST)
    if math.dist(path[0],xy(start))>10 or math.dist(path[-1],xy(end))>10:
        return 'HOLD'
    probes=list(map(xy,PROBES[index//2])); sign=1 if index<2 else -1
    a,b=probes[0],probes[-1]
    # Require ordered crossings on a contiguous direction-consistent corridor.
    hits=[]
    for i,(u,v) in enumerate(zip(path,path[1:])):
        if (v[0]-u[0])*sign<=0:
            continue
        for k,p in enumerate(probes):
            if (u[0]-p[0])*sign<=0<(v[0]-p[0])*sign:
                t=(p[0]-u[0])/(v[0]-u[0]); q=(p[0],u[1]+t*(v[1]-u[1]))
                if math.dist(p,q)<=8:
                    hits.append((i+t,k,q))
    hits.sort()
    # Multiple crossings or ambiguous loops are held rather than matched greedily.
    if [h[1] for h in hits]==[0,1,2,3]:
        first,last=hits[0],hits[-1]
        middle=[first[2]]+path[math.floor(first[0])+1:math.floor(last[0])+1]+[last[2]]
        if all(point_segment(q,a,b)<=8 for q in middle) and all((v[0]-u[0])*sign>=0 for u,v in zip(middle,middle[1:])):
            return 'TRAVERSES'
    # Conservative avoidance: reject even near passes to either mapped carriageway at either rail.
    rail_probes=[xy(p) for direction in PROBES for p in direction[1:3]]
    if not hits and all(point_segment(p,u,v)>25 for p in rail_probes for u,v in zip(path,path[1:])):
        return 'AVOIDS'
    return 'HOLD'


class Tests(unittest.TestCase):
    def test_hashes(self):
        self.assertEqual([hashlib.sha256(body(i)).hexdigest() for i in range(4)],list(HASHES))
        for i in (0,2):
            low,high=map(json.loads,(body(i),body(i+1)))
            low['options']['profile_params']['restrictions']['height']=3.5
            self.assertEqual(low,high)
    def test_direction(self):
        for i in (0,2):
            start,end=(WEST,EAST) if i==0 else (EAST,WEST)
            route=[start,*PROBES[i//2],end]
            self.assertEqual(classify(route,i),'TRAVERSES')
            self.assertEqual(classify(route,i+1),'TRAVERSES')
            self.assertEqual(classify(list(reversed(route)),i),'HOLD')
    def test_avoidance(self):
        route=[WEST,(18.468,-34.105),(18.470,-34.105),EAST]
        self.assertEqual(classify(route,1),'AVOIDS')
        self.assertEqual(classify(list(reversed(route)),3),'AVOIDS')
    def test_ambiguous(self):
        route=[WEST,PROBES[0][0],(18.46904,-34.10668),PROBES[0][-1],EAST]
        self.assertEqual(classify(route,1),'HOLD')
        self.assertEqual(classify([WEST,PROBES[0][0],PROBES[0][2],PROBES[0][0],*PROBES[0][1:],EAST],0),'HOLD')
    def test_bad_input(self):
        for coords in ([],[WEST,(float('nan'),0),EAST],[EAST,WEST],[WEST,(0,0)]):
            self.assertEqual(classify(coords,0),'HOLD')
        for i in (-1,4,True):
            with self.assertRaises(ValueError): body(i)


if __name__=='__main__':
    unittest.main(verbosity=2)
