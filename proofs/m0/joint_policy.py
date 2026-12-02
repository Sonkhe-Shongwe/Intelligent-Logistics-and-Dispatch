"""D-171 offline joint-workload contract. No device access or live entry point."""
import math
import statistics
import unittest

GIB = 1024**3
WINDOW = 60


def number(x):
    return type(x) in (int, float) and math.isfinite(x) and x >= 0


def assess(d):
    """Conservative review of bounded, synthetic receipt shape, never grant acceptance."""
    def held(code):
        return {'code': code, 'disposition': 'HELD', 'provider_requests': 0}
    try:
        if d['mode'] != 'OFFLINE_FIXTURE' or d['provider_requests'] != 0:
            return held('SCOPE')
        if any(d[k] is not True for k in ('webgl2','initial_parity','final_parity','cleanup','assets_verified','ordinary_browser')):
            return held('GATE')
        samples = d['system']
        if len(samples) != 61 or [s['t'] for s in samples] != list(range(61)):
            return held('SAMPLE_COVERAGE')
        fields = ('available_bytes','commit_bytes','cpu_pct','page_reads','disk_bytes','gpu_pct','app_private_bytes','browser_private_bytes','solver_private_bytes')
        if any(not all(number(s[k]) for k in fields) for s in samples):
            return held('MISSING_METRIC')
        if any(s['cpu_pct']>100 or s['gpu_pct']>100 for s in samples):
            return held('INVALID_METRIC')
        if min(s['available_bytes'] for s in samples) < GIB:
            return held('HEADROOM')
        if d['paging_stalls'] is not False or d['queue_peak'] != 1:
            return held('STALL_OR_QUEUE')
        browser = d['browser']
        if len(browser)!=100 or sum(x['kind']=='list' for x in browser)!=50 or sum(x['kind']=='filter' for x in browser)!=50:
            return held('BROWSER_COUNT')
        if any(not number(x['ms']) or not number(x['t']) or x['t']>WINDOW for x in browser):
            return held('BROWSER_TIME')
        p95=sorted(x['ms'] for x in browser)[94]
        if p95>500: return held('FEEDBACK')
        runs=d['runs']
        if len(runs)!=1: return held('RUN_COUNT')
        previous=0
        for r in runs:
            if not all(number(r[k]) for k in ('start','end','elapsed_ms','adapter_ms')) or not previous<=r['start']<r['end']<=WINDOW:
                return held('OVERLAP')
            if r['elapsed_ms']>10000 or r['hard_violations']!=0 or r['validated_plans']!=6 or r['served']!=24 or r['cases']!=60 or r['unserved']!=['J25'] or r['adapter_mode']!='SYNTHETIC' or r['adapter_ok'] is not True:
                return held('SOLVER_ADAPTER')
            if not any(r['start']<=b['t']<=r['end'] for b in browser):
                return held('NO_CONCURRENT_FEEDBACK')
            previous=r['end']
        return {'code':'OK','disposition':'REVIEW_REQUIRED_OFFLINE_ONLY','provider_requests':0,
                'available_min_bytes':min(s['available_bytes'] for s in samples),
                'feedback_p95_ms':p95,'solver_median_ms':statistics.median(r['elapsed_ms'] for r in runs)}
    except (KeyError,TypeError,ValueError,IndexError):
        return held('SCHEMA')


def fixture():
    """All values invented for regression; not measurements of any computer."""
    return dict(mode='OFFLINE_FIXTURE',provider_requests=0,webgl2=True,initial_parity=True,final_parity=True,cleanup=True,assets_verified=True,ordinary_browser=True,paging_stalls=False,queue_peak=1,
        system=[dict(t=i,available_bytes=2*GIB,commit_bytes=3*GIB,cpu_pct=10,page_reads=0,disk_bytes=1024,gpu_pct=5,app_private_bytes=1000,browser_private_bytes=2000,solver_private_bytes=1000) for i in range(61)],
        browser=[dict(kind='list' if i%2==0 else 'filter',ms=40,t=i*.6) for i in range(100)],
        runs=[dict(start=t,end=t+2,elapsed_ms=2000,adapter_ms=10,hard_violations=0,validated_plans=6,served=24,cases=60,unserved=['J25'],adapter_mode='SYNTHETIC',adapter_ok=True) for t in (5,)])


class Regression(unittest.TestCase):
    def test_review_only(self): self.assertEqual(assess(fixture())['disposition'],'REVIEW_REQUIRED_OFFLINE_ONLY')
    def test_headroom(self):
        d=fixture();d['system'][40]['available_bytes']=GIB-1;self.assertEqual(assess(d)['code'],'HEADROOM')
    def test_missing_metric(self):
        d=fixture();d['system'][40]['gpu_pct']=None;self.assertEqual(assess(d)['code'],'MISSING_METRIC')
    def test_sample_gap(self):
        d=fixture();d['system'].pop();self.assertEqual(assess(d)['code'],'SAMPLE_COVERAGE')
    def test_feedback(self):
        d=fixture()
        for x in d['browser'][:6]: x['ms']=501
        self.assertEqual(assess(d)['code'],'FEEDBACK')
    def test_overlap(self):
        d=fixture();d['runs'][0]['end']=61;self.assertEqual(assess(d)['code'],'OVERLAP')
    def test_concurrent(self):
        d=fixture();d['runs'][0]['start']=5.1;d['runs'][0]['end']=5.2;self.assertEqual(assess(d)['code'],'NO_CONCURRENT_FEEDBACK')
    def test_hard_violation(self):
        d=fixture();d['runs'][0]['hard_violations']=1;self.assertEqual(assess(d)['code'],'SOLVER_ADAPTER')
    def test_no_live(self):
        d=fixture();d['provider_requests']=1;self.assertEqual(assess(d)['code'],'SCOPE')
    def test_paging(self):
        d=fixture();d['paging_stalls']=True;self.assertEqual(assess(d)['code'],'STALL_OR_QUEUE')
    def test_invalid(self):
        d=fixture();d['system'][0]['cpu_pct']=float('nan');self.assertEqual(assess(d)['code'],'MISSING_METRIC')
    def test_cleanup(self):
        d=fixture();d['cleanup']=False;self.assertEqual(assess(d)['code'],'GATE')


if __name__=='__main__': unittest.main(verbosity=2)
