"""D-165 integration proof, offline only. No live activation or real secret input."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
import unittest
from unittest.mock import Mock, patch
from urllib.parse import urlsplit

import hei_stage_a as validator
import hei_stage_a_policy as policy
import hei_stage_a_transport as transport

SOURCE = Path(__file__).resolve()
SCENARIOS = ('ok', 'quota', 'graph', 'bad', 'hang')
PINS = {'hei_stage_a.py': '00d6059b04a6ef4b51899fb21665f7b7d30352d4195df057fc26f22b6995f66e',
        'hei_stage_a_policy.py': '7db4c4117350bfa0519ad6c11e78c035fbc9a007a780d7249b0ad8679a913011',
        'hei_stage_a_transport.py': '599cfaf471dc177bcd4f87c2af97d52731f98617a6f39b5fa7049ec8ad54caaf'}
CODES = {'OK', 'PIN_MISMATCH', 'WATCHDOG', 'CHILD_FAILURE', 'CHILD_SCHEMA', 'AUTH', 'FORBIDDEN',
         'QUOTA', 'HTTP_FAILURE', 'TRANSPORT', 'DEADLINE', 'RESPONSE', 'GRAPH_CHANGED', 'PARITY',
         'POLICY', 'CLOCK', 'SESSION_DEADLINE', 'INCOMPLETE'}


def pins_ok():
    try:
        return all(hashlib.sha256((SOURCE.parent / name).read_bytes()).hexdigest() == digest
                   for name, digest in PINS.items())
    except OSError:
        return False


def spec(index):
    req = validator.plan()[index]
    url, body = req.spec()
    return req, url, json.dumps(body, sort_keys=True, separators=(',', ':')).encode('ascii')


def receipt(code, attempts, validated):
    return {'mode': 'OFFLINE_ONLY', 'disposition': 'PASS_OFFLINE_ONLY' if code == 'OK' else 'HELD',
            'code': code if type(code) is str and code in CODES else 'CHILD_FAILURE', 'attempts': attempts,
            'validated': validated, 'provider_requests': 0}


def worker(index, scenario):
    """Fixed synthetic worker. All HTTPS constructors patched before exchange."""
    if not pins_ok():
        return {'code': 'PIN_MISMATCH'}
    if scenario == 'hang':
        time.sleep(60)
    req, url, body = spec(index)
    raw = validator.fixtures()[index][1]
    obj = json.loads(raw)
    obj['metadata'] = {'service': req.kind, 'query': {'profile': req.profile},
                       'engine': {'version': '9.10.0', 'graph_date':
                                  '2026-11-21T00:00:00Z' if scenario == 'graph' else '2026-11-20T00:00:00Z'}}
    if scenario == 'bad':
        obj = {'synthetic': 'invalid'}
    raw = json.dumps(obj).encode('utf-8')
    response = Mock(status=429 if scenario == 'quota' else 200)
    response.getheader.side_effect = lambda k, d=None: {'Content-Type': 'application/json'}.get(k, d)
    response.read1.side_effect = [raw, b'']
    connection = Mock()
    connection.getresponse.return_value = response
    try:
        with patch('http.client.HTTPSConnection', return_value=connection) as factory:
            data = transport.exchange(urlsplit(url).path, body, 'synthetic-key', time.monotonic()+20)
        if factory.call_count != 1 or connection.request.call_count != 1:
            return {'code': 'CHILD_FAILURE'}
        return {'code': 'OK', 'payload': json.loads(data)}
    except transport.Held as exc:
        return {'code': str(exc) if str(exc) in CODES else 'RESPONSE'}
    except Exception:
        return {'code': 'CHILD_FAILURE'}


def launch(index, scenario, timeout):
    """Kill and reap a fixed offline child on timeout; no user commands accepted."""
    if type(index) is not int or not 0 <= index < 6 or scenario not in SCENARIOS:
        return {'code': 'CHILD_SCHEMA'}
    try:
        p = subprocess.run([sys.executable, '-E', '-s', str(SOURCE), '--offline-worker', str(index), scenario],
                           stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        return {'code': 'WATCHDOG'}
    except OSError:
        return {'code': 'CHILD_FAILURE'}
    if p.returncode != 0 or len(p.stdout) > 1048576 or p.stderr:
        return {'code': 'CHILD_FAILURE'}
    try:
        x = json.loads(p.stdout)
    except (ValueError, UnicodeError):
        return {'code': 'CHILD_SCHEMA'}
    return x if type(x) is dict and type(x.get('code')) is str and x['code'] in CODES else {'code': 'CHILD_SCHEMA'}


def run_offline(scenarios=None, clock=time.monotonic, sleep=time.sleep, execute=launch):
    """Fixed six-attempt offline sequence. Results and geometry remain in memory."""
    if not pins_ok():
        return receipt('PIN_MISMATCH', 0, 0)
    scenarios = ('ok',)*6 if scenarios is None else scenarios
    if type(scenarios) is not tuple or len(scenarios) != 6 or any(x not in SCENARIOS for x in scenarios):
        return receipt('CHILD_SCHEMA', 0, 0)
    start = clock(); previous = None; events = []; values = []; attempts = 0
    for i, scenario in enumerate(scenarios):
        if previous is not None:
            sleep(max(0, previous+3-clock()))
        t = clock()
        if t < start or (previous is not None and t < previous+3):
            return receipt('CLOCK', attempts, len(values))
        left = 180-(t-start)
        if left <= 0:
            return receipt('SESSION_DEADLINE', attempts, len(values))
        timeout = min(20, left)
        attempts += 1
        try:
            out = execute(i, scenario, timeout)
        except Exception:
            return receipt('CHILD_FAILURE', attempts, len(values))
        end = clock()
        if end < t or end-t > timeout or end-start > 180:
            return receipt('DEADLINE', attempts, len(values))
        if type(out) is not dict or out.get('code') != 'OK':
            return receipt(out.get('code', 'CHILD_FAILURE') if type(out) is dict else 'CHILD_FAILURE', attempts, len(values))
        req, url, _ = spec(i)
        try:
            raw = json.dumps(out['payload'], allow_nan=False).encode('utf-8')
            data = validator.decode(200, raw)
            val = validator.validate(req, data)
            version, graph = transport.provenance(data, req.profile, req.kind)
        except (validator.Held, transport.Held, ValueError, KeyError, TypeError):
            return receipt('RESPONSE', attempts, len(values))
        events.append(policy.Event(i, url, round((t-start)*1000), round((end-start)*1000),
                                   size=len(raw), profile=req.profile, engine=version, graph=graph))
        outcome = policy.assess(events)
        if outcome['code'] not in ('OK', 'INCOMPLETE'):
            return receipt('GRAPH_CHANGED' if outcome['code']=='GRAPH_CHANGED' else 'POLICY', attempts, len(values))
        values.append(val); previous = t
    for j in (0, 3):
        d, t = values[j]
        for k, (a, b) in enumerate(((0, 1), (1, 0)), 1):
            rd, rt = values[j+k]
            if not (validator.close(d[a][b], rd, 100, .05) and validator.close(t[a][b], rt, 60, .10)):
                return receipt('PARITY', attempts, len(values))
    return receipt('OK', attempts, len(values))


class Clock:
    def __init__(self): self.t = 0
    def now(self): return self.t
    def sleep(self, n): self.t += n


class Regression(unittest.TestCase):
    def run_case(self, scenarios=None, executor=launch):
        c = Clock()
        return run_offline(scenarios, c.now, c.sleep, executor)

    def test_real_six_mock_children(self):
        self.assertEqual(self.run_case(), receipt('OK', 6, 6))
    def test_real_watchdog(self):
        t = time.monotonic()
        self.assertEqual(launch(0, 'hang', .25), {'code':'WATCHDOG'})
        self.assertLess(time.monotonic()-t, 5)
    def test_stop_quota(self):
        self.assertEqual(self.run_case(('ok','quota')+('ok',)*4), receipt('QUOTA', 2, 1))
    def test_graph_change(self):
        self.assertEqual(self.run_case(('ok','graph')+('ok',)*4), receipt('GRAPH_CHANGED', 2, 1))
    def test_bad_response(self):
        self.assertEqual(self.run_case(('bad',)+('ok',)*5), receipt('RESPONSE', 1, 0))
    def test_bad_invocation(self):
        self.assertEqual(launch(6,'ok',1), {'code':'CHILD_SCHEMA'})
        self.assertEqual(launch(0,'live',1), {'code':'CHILD_SCHEMA'})
    def test_pins_fail_closed(self):
        with patch(__name__+'.pins_ok', return_value=False):
            f=Mock(); self.assertEqual(self.run_case(executor=f),receipt('PIN_MISMATCH',0,0)); f.assert_not_called()
    def test_pacing(self):
        c=Clock(); starts=[]
        def f(i,s,t): starts.append(c.now()); return worker(i,s)
        self.assertEqual(run_offline(None,c.now,c.sleep,f),receipt('OK',6,6))
        self.assertEqual(starts,[0,3,6,9,12,15])
    def test_deadline(self):
        c=Clock()
        def f(i,s,t): c.t += 21; return worker(i,s)
        self.assertEqual(run_offline(None,c.now,c.sleep,f),receipt('DEADLINE',1,0))
    def test_session_deadline(self):
        c=Clock()
        def sleep(n): c.t += 181
        self.assertEqual(run_offline(None,c.now,sleep,worker_call),receipt('SESSION_DEADLINE',1,1))
    def test_parity(self):
        def f(i,s,t):
            x=worker(i,s)
            if i==2: x['payload']['features'][0]['properties']['summary']['distance']=100
            return x
        self.assertEqual(self.run_case(executor=f),receipt('PARITY',6,6))
    def test_redaction(self):
        for code in ('secret-text', [], {'unexpected': 'value'}):
            self.assertEqual(self.run_case(executor=lambda *a: {'code':code}),receipt('CHILD_FAILURE',1,0))
    def test_frozen_specs(self):
        self.assertTrue(pins_ok())
        self.assertEqual(len({(spec(i)[1],spec(i)[2]) for i in range(6)}),6)
        self.assertTrue(all(len(spec(i)[2])<=4096 for i in range(6)))


def worker_call(i,s,t): return worker(i,s)


if __name__ == '__main__':
    if len(sys.argv)==4 and sys.argv[1]=='--offline-worker' and sys.argv[2] in tuple(map(str,range(6))) and sys.argv[3] in SCENARIOS:
        print(json.dumps(worker(int(sys.argv[2]),sys.argv[3]), separators=(',',':')))
    elif len(sys.argv)==1:
        unittest.main(verbosity=2)
    else:
        sys.exit(2)
