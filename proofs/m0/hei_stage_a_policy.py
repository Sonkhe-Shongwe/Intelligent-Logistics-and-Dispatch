"""D-165 offline policy model only. No sockets, secrets, filesystem or live transport."""
import re
import unittest
from dataclasses import dataclass, replace

BASE = 'https://api.heigit.org/openrouteservice/v2'
PLAN = tuple((p, k, o) for p in ('driving-car', 'driving-hgv')
             for k, o in (('matrix', 'AB'), ('directions', 'AB'), ('directions', 'BA')))
CAP = 1048576


@dataclass(frozen=True)
class Event:
    index: int
    url: str
    start: int
    end: int
    status: int = 200
    size: int = 512
    redirected: bool = False
    profile: str = 'driving-car'
    engine: str = '9.10.0'
    graph: str = '2026-11-20T00:00:00Z'


def target(profile, kind):
    return BASE + '/' + kind + '/' + profile + ('/geojson' if kind == 'directions' else '')


def assess(events):
    """Evaluate synthetic attempt records, never send or schedule requests."""
    def result(code, count):
        return {'disposition': 'PASS_OFFLINE_ONLY' if code == 'OK' else 'HELD',
                'code': code, 'validated': count, 'provider_requests': 0}
    if type(events) is not list or len(events) > len(PLAN):
        return result('ATTEMPT_CAP', 0)
    previous = None
    provenance = {}
    for i, e in enumerate(events):
        if type(e) is not Event or type(e.index) is not int or e.index != i:
            return result('ORDER_OR_RETRY', i)
        p, k, _ = PLAN[i]
        if e.url != target(p, k) or e.redirected is not False:
            return result('TARGET_OR_REDIRECT', i)
        if any(type(v) is not int for v in (e.start, e.end, e.size, e.status)):
            return result('EVENT_TYPE', i)
        if not (0 <= e.start <= e.end <= 180000 and e.end-e.start <= 20000):
            return result('DEADLINE', i)
        if previous and (e.start < previous.end or e.start-previous.start < 3000):
            return result('PACE_OR_OVERLAP', i)
        if not 0 <= e.size <= CAP:
            return result('RESPONSE_CAP', i)
        if e.status != 200:
            return result({401:'AUTH', 403:'FORBIDDEN', 429:'QUOTA'}.get(e.status, 'HTTP_FAILURE'), i)
        if (e.profile != p or type(e.engine) is not str or type(e.graph) is not str or
                not re.fullmatch(r'[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}', e.engine) or
                not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z', e.graph)):
            return result('PROVENANCE', i)
        identity = (e.engine, e.graph)
        if p in provenance and provenance[p] != identity:
            return result('GRAPH_CHANGED', i)
        provenance[p] = identity
        previous = e
    return result('OK' if len(events) == len(PLAN) else 'INCOMPLETE', len(events))


def fixture():
    return [Event(i, target(p, k), i*3000, i*3000+100, profile=p)
            for i, (p, k, _) in enumerate(PLAN)]


class Regression(unittest.TestCase):
    def change(self, i, **kw):
        events = fixture()
        events[i] = replace(events[i], **kw)
        return assess(events)

    def test_pass(self): self.assertEqual(assess(fixture())['code'], 'OK')
    def test_attempt_cap(self): self.assertEqual(assess(fixture()*2)['code'], 'ATTEMPT_CAP')
    def test_incomplete(self): self.assertEqual(assess(fixture()[:2])['code'], 'INCOMPLETE')
    def test_retry(self): self.assertEqual(self.change(2, index=1)['code'], 'ORDER_OR_RETRY')
    def test_redirect(self): self.assertEqual(self.change(0, redirected=True)['code'], 'TARGET_OR_REDIRECT')
    def test_url(self): self.assertEqual(self.change(0, url=BASE+'?secret=fake')['code'], 'TARGET_OR_REDIRECT')
    def test_pace(self): self.assertEqual(self.change(1, start=2999)['code'], 'PACE_OR_OVERLAP')
    def test_overlap(self): self.assertEqual(self.change(0, end=4000)['code'], 'PACE_OR_OVERLAP')
    def test_deadline(self): self.assertEqual(self.change(0, end=20001)['code'], 'DEADLINE')
    def test_total(self): self.assertEqual(self.change(5, start=180000, end=180001)['code'], 'DEADLINE')
    def test_response_cap(self): self.assertEqual(self.change(0, size=CAP+1)['code'], 'RESPONSE_CAP')
    def test_type(self): self.assertEqual(self.change(0, status=True)['code'], 'EVENT_TYPE')
    def test_http(self):
        for status, code in ((401,'AUTH'), (403,'FORBIDDEN'), (429,'QUOTA'), (302,'HTTP_FAILURE')):
            self.assertEqual(self.change(1, status=status), {'disposition':'HELD','code':code,'validated':1,'provider_requests':0})
    def test_profile(self): self.assertEqual(self.change(3, profile='driving-car')['code'], 'PROVENANCE')
    def test_graph(self): self.assertEqual(self.change(1, graph='2026-11-21T00:00:00Z')['code'], 'GRAPH_CHANGED')
    def test_redaction(self):
        r = self.change(0, engine='fake-secret')
        self.assertEqual(r['code'], 'PROVENANCE')
        self.assertNotIn('fake-secret', str(r))


if __name__ == '__main__':
    unittest.main(verbosity=2)
