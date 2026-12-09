import copy
import unittest
from road_time_reference import freeze, compare


def model():
    return dict(graph='synthetic-graph',profile='synthetic-truck',objective='duration',model_source='synthetic test only',edges=[
        dict(id='A>B',length_mm=1000000,speed_low_kmh=20,speed_high_kmh=40,evidence='synthetic'),
        dict(id='B>C',length_mm=1000000,speed_low_kmh=30,speed_high_kmh=60,evidence='synthetic')],
        turns=[{'from':'A>B','to':'B>C','low_tenths':30,'high_tenths':90,'evidence':'synthetic'}])

class TestTime(unittest.TestCase):
    def test_exact_interval(self):
        r=freeze(model()); self.assertEqual((r['lower_tenths'],r['upper_tenths']),(1530,3090))
    def test_wide_interval_sensitivity(self):
        m=model(); r=compare(m,freeze(m)['sha256'],2000,300,2500)
        self.assertTrue(r['within_interval']); self.assertTrue(r['lower_fits_window']); self.assertFalse(r['upper_fits_window'])
        self.assertEqual(r['relative_width'],'52/77')
    def test_endpoints_inclusive(self):
        m=model(); d=freeze(m)['sha256']; self.assertTrue(compare(m,d,1530,0,4000)['within_interval']); self.assertTrue(compare(m,d,3090,0,4000)['within_interval']); self.assertFalse(compare(m,d,3091,0,4000)['within_interval'])
    def test_frozen_change(self):
        m=model(); d=freeze(m)['sha256']; m['edges'][0]['speed_low_kmh']=21
        with self.assertRaisesRegex(ValueError,'MODEL_CHANGED'): compare(m,d,2000,0,4000)
    def test_missing_evidence_or_speed(self):
        for key,value in [('evidence',''),('speed_low_kmh',0),('speed_high_kmh',True),('speed_high_kmh',10)]:
            m=model(); m['edges'][0][key]=value
            with self.subTest(key=key,value=value),self.assertRaises(ValueError): freeze(m)
    def test_turn_coverage(self):
        m=model(); m['turns']=[]
        with self.assertRaisesRegex(ValueError,'PATH_COVERAGE'): freeze(m)
        m=model(); m['turns'][0]['to']='C>B'
        with self.assertRaisesRegex(ValueError,'TURN_BOUNDS'): freeze(m)
    def test_round_outwards(self):
        m=model(); m['edges']=m['edges'][:1];m['turns']=[];m['edges'][0]['length_mm']=100001
        r=freeze(m);self.assertEqual((r['lower_tenths'],r['upper_tenths']),(90,181))

if __name__=='__main__': unittest.main()
