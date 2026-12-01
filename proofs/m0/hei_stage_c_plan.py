"""D-167 inert national fixture and restriction evidence policy. No live transport."""
import hashlib
import json
import math
import unittest

POINTS = {'gauteng': (28.10235, -26.04281), 'kwazulu_natal': (31.02151, -29.75373),
          'western_cape': (18.43528, -33.92000)}
PROFILES = ('driving-car', 'driving-hgv')
BASE = '/openrouteservice/v2/'


def plan():
    out = []
    for region in ('kwazulu_natal', 'western_cape'):
        points = [list(POINTS['gauteng']), list(POINTS[region])]
        for profile in PROFILES:
            body = {'locations': points, 'sources': ['0','1'], 'destinations': ['0','1'],
                    'metrics': ['distance','duration'], 'units': 'm', 'resolve_locations': False}
            out.append((region, profile, 'matrix', BASE+'matrix/'+profile, body))
            for order in (points, points[::-1]):
                out.append((region, profile, 'directions', BASE+'directions/'+profile+'/geojson',
                            {'coordinates': order, 'units': 'm', 'instructions': False}))
    return out


def manifest():
    return [{'index': i, 'region': region, 'profile': profile, 'kind': kind, 'path': path,
             'body_sha256': hashlib.sha256(json.dumps(body, sort_keys=True, separators=(',', ':')).encode('ascii')).hexdigest()}
            for i,(region,profile,kind,path,body) in enumerate(plan())]


def budget(stops, profiles, restricted=True):
    """Conservative square tiles, including one depot. Planning only."""
    if type(stops) is not int or type(profiles) is not int or stops < 1 or profiles < 1:
        raise ValueError('INPUT')
    tile = 5 if restricted else 59
    return math.ceil((stops+1)/tile)**2*profiles


def restriction_result(independent_fixture, low_crosses, high_avoids, low_parity, high_parity, control_parity):
    """Inputs are independently reviewed evidence flags, not provider echoes."""
    if not all(type(x) is bool for x in (independent_fixture,low_crosses,high_avoids,low_parity,high_parity,control_parity)):
        return 'HELD_INVALID_EVIDENCE'
    if not independent_fixture or not low_crosses or not control_parity:
        return 'HELD_INCONCLUSIVE_CONTROL'
    if not high_avoids:
        return 'HELD_DIRECTIONS_RESTRICTION'
    if not (low_parity and high_parity):
        return 'HELD_MATRIX_RESTRICTION'
    return 'REVIEW_REQUIRED_NOT_LIVE_PASS'


class Regression(unittest.TestCase):
    def test_counts(self):
        p=plan(); self.assertEqual(len(p),12)
        self.assertEqual(sum(x[2]=='matrix' for x in p),4)
        self.assertEqual(sum(x[2]=='directions' for x in p),8)
    def test_direction_order(self):
        p=plan()
        for i in range(0,12,3):
            self.assertEqual(p[i][4]['locations'],p[i+1][4]['coordinates'])
            self.assertEqual(p[i][4]['locations'][::-1],p[i+2][4]['coordinates'])
    def test_frozen_payloads(self):
        self.assertEqual(manifest(),manifest()); self.assertEqual(len({(x['path'],x['body_sha256']) for x in manifest()}),12)
        self.assertTrue(all(len(json.dumps(x[4]).encode())<=4096 for x in plan()))
    def test_default_only(self):
        self.assertTrue(all('options' not in x[4] for x in plan()))
    def test_budget(self):
        self.assertEqual(budget(25,3),108); self.assertEqual(budget(25,3,False),3)
        self.assertEqual(budget(100,3),1323)
    def test_invalid_budget(self):
        for a,b in ((0,1),(1,0),(True,1),(1,1.5)):
            with self.assertRaises(ValueError): budget(a,b)
    def test_inconclusive(self):
        self.assertEqual(restriction_result(False,True,True,True,True,True),'HELD_INCONCLUSIVE_CONTROL')
        self.assertEqual(restriction_result(True,False,True,True,True,True),'HELD_INCONCLUSIVE_CONTROL')
    def test_ignored_height(self):
        self.assertEqual(restriction_result(True,True,False,True,True,True),'HELD_DIRECTIONS_RESTRICTION')
    def test_matrix_mismatch(self):
        self.assertEqual(restriction_result(True,True,True,True,False,True),'HELD_MATRIX_RESTRICTION')
    def test_no_auto_pass(self):
        self.assertEqual(restriction_result(True,True,True,True,True,True),'REVIEW_REQUIRED_NOT_LIVE_PASS')
        self.assertEqual(restriction_result(1,True,True,True,True,True),'HELD_INVALID_EVIDENCE')


if __name__ == '__main__':
    unittest.main(verbosity=2)
