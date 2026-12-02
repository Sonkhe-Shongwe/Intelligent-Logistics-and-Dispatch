"""D-167 synthetic restriction-policy feasibility fixture; no provider or product runtime."""
import math
import unittest

# Fictional directed edges: origin, destination, cost, clearance m, gross tonnes, domestic.
EDGES = (('A','B',10,3.0,10.0,True), ('A','C',12,4.5,30.0,True),
         ('C','B',13,4.5,30.0,True), ('B','C',14,4.5,30.0,True),
         ('C','A',15,4.5,30.0,True), ('A','D',1,None,30.0,True),
         ('A','E',1,4.5,30.0,False), ('E','B',1,4.5,30.0,False))


def positive(x):
    return type(x) in (int,float) and math.isfinite(x) and x>0


def use_cost(source, profile, required_profile, restriction_verified):
    """Default hosted costs never authorise a dimension-sensitive dispatch."""
    if profile!=required_profile: return 'HELD_PROFILE'
    if source=='HOSTED_DEFAULT': return 'ESTIMATE_ONLY'
    if source=='SYNTHETIC' and restriction_verified is True: return 'SYNTHETIC_ELIGIBLE'
    return 'HELD_UNKNOWN'


def paths(start,end,height,mass):
    """Tiny exhaustive synthetic oracle, not a production route engine."""
    if not positive(height) or not positive(mass): return ('HELD_PROFILE',None,None)
    candidates=[]
    def walk(node,visited,cost):
        if node==end:
            candidates.append((cost,visited)); return
        for a,b,c,h,w,domestic in EDGES:
            if a==node and b not in visited and domestic is True and all(map(positive,(c,h,w))) and height<=h and mass<=w:
                walk(b,visited+(b,),cost+c)
    walk(start,(start,),0)
    if not candidates: return ('NO_ELIGIBLE_FIXTURE_PATH',None,None)
    cost,route=min(candidates)
    return ('SYNTHETIC_ELIGIBLE',cost,route)


class Regression(unittest.TestCase):
    def test_low(self): self.assertEqual(paths('A','B',2.5,8),('SYNTHETIC_ELIGIBLE',10,('A','B')))
    def test_height(self): self.assertEqual(paths('A','B',3.5,8),('SYNTHETIC_ELIGIBLE',25,('A','C','B')))
    def test_mass(self): self.assertEqual(paths('A','B',2.5,15),('SYNTHETIC_ELIGIBLE',25,('A','C','B')))
    def test_direction(self): self.assertEqual(paths('B','A',2.5,8),('SYNTHETIC_ELIGIBLE',29,('B','C','A')))
    def test_unknown(self): self.assertEqual(paths('A','D',2.5,8),('NO_ELIGIBLE_FIXTURE_PATH',None,None))
    def test_border(self): self.assertEqual(paths('A','E',2.5,8),('NO_ELIGIBLE_FIXTURE_PATH',None,None))
    def test_no_path(self): self.assertEqual(paths('A','B',5,8),('NO_ELIGIBLE_FIXTURE_PATH',None,None))
    def test_invalid(self):
        for h,w in ((None,8),(2.5,0),(True,8),(float('nan'),8)):
            self.assertEqual(paths('A','B',h,w),('HELD_PROFILE',None,None))
    def test_no_silent_substitute(self): self.assertEqual(use_cost('HOSTED_DEFAULT','car','hgv',True),'HELD_PROFILE')
    def test_estimate_only(self):
        self.assertEqual(use_cost('HOSTED_DEFAULT','hgv','hgv',True),'ESTIMATE_ONLY')
        self.assertEqual(use_cost('SYNTHETIC','hgv','hgv',False),'HELD_UNKNOWN')
        self.assertEqual(use_cost('SYNTHETIC','hgv','hgv',True),'SYNTHETIC_ELIGIBLE')


if __name__=='__main__': unittest.main(verbosity=2)
