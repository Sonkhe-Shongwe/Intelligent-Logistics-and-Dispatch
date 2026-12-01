"""D-165 Stage B candidate; deliberately disabled pending distinct approval."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

import hei_stage_a as v
import hei_stage_a_transport as t

SOURCE = Path(__file__).resolve()
LIVE_ENABLED = False
TASK = 'HEIGIT-B-SMOKE-01'
POINTS = ((28.10235, -26.04281), (28.13474, -25.95311))
ATTRIBUTION = '© openrouteservice by HeiGIT | Data from OpenStreetMap'
PINS = {'hei_stage_a.py': '00d6059b04a6ef4b51899fb21665f7b7d30352d4195df057fc26f22b6995f66e',
        'hei_stage_a_transport.py': '599cfaf471dc177bcd4f87c2af97d52731f98617a6f39b5fa7049ec8ad54caaf'}
CODES = {'OK', 'DISABLED', 'PIN', 'REPLAY', 'JOURNAL', 'DEADLINE', 'WATCHDOG', 'CHILD',
         'AUTH', 'FORBIDDEN', 'QUOTA', 'HTTP_FAILURE', 'TRANSPORT', 'RESPONSE', 'GRAPH', 'PARITY', 'KEY'}


def pins_ok():
    try:
        return all(hashlib.sha256((SOURCE.parent/name).read_bytes()).hexdigest() == digest
                   for name, digest in PINS.items())
    except OSError:
        return False


def spec(i):
    req = v.plan()[i]
    url, body = req.spec()
    field = 'locations' if req.kind == 'matrix' else 'coordinates'
    body[field] = [list(POINTS[j]) for j in req.order]
    return req, urlsplit(url).path, body


def inspect(i, raw):
    req, _, body = spec(i)
    data = v.decode(200, raw)
    service = 'matrix' if req.kind == 'matrix' else 'routing'
    identity = t.provenance(data, req.profile, service)
    query = data['metadata']['query']
    field = 'locations' if req.kind == 'matrix' else 'coordinates'
    v.require(query.get(field) == body[field] and query.get('units', 'm') == 'm', 'QUERY')
    # Existing validator is scoped to the fixed candidate points in this process.
    old = v.POINTS
    try:
        v.POINTS = POINTS
        value = v.validate(req, data)
    finally:
        v.POINTS = old
    return {'code': 'OK', 'value': value, 'identity': identity}


def worker(i, key):
    if not LIVE_ENABLED or not pins_ok():
        return {'code': 'DISABLED'}
    try:
        _, path, body = spec(i)
        raw = t.exchange(path, json.dumps(body, sort_keys=True, separators=(',', ':')).encode('ascii'), key, time.monotonic()+20)
        return inspect(i, raw)
    except t.Held as exc:
        return {'code': str(exc) if str(exc) in CODES else 'RESPONSE'}
    except Exception:
        return {'code': 'RESPONSE'}


def child(i, key, timeout):
    if not LIVE_ENABLED:
        return {'code': 'DISABLED'}
    try:
        p = subprocess.run([sys.executable, '-E', '-s', '-B', str(SOURCE), '--worker', str(i)],
                           input=key.encode('ascii'), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           timeout=timeout, check=False)
        if p.returncode or p.stderr or len(p.stdout) > 4096:
            return {'code': 'CHILD'}
        return json.loads(p.stdout)
    except subprocess.TimeoutExpired:
        return {'code': 'WATCHDOG'}
    except (OSError, ValueError):
        return {'code': 'CHILD'}


def result(code, attempts, validated):
    code = code if type(code) is str and code in CODES else 'CHILD'
    return {'task': TASK, 'code': code, 'attempts': attempts, 'validated': validated,
            'disposition': 'REVIEW_REQUIRED' if code == 'OK' else 'HELD',
            'attribution': ATTRIBUTION}


def run(key, execute=child, clock=time.monotonic, sleep=time.sleep):
    start = clock(); previous = None; values = []; ids = {}; attempts = 0
    for i in range(6):
        if previous is not None:
            sleep(max(0, previous+3-clock()))
        now = clock(); left = 180-(now-start)
        if now < start or left <= 0 or (previous is not None and now < previous+3):
            return result('DEADLINE', attempts, len(values))
        timeout = min(20, left); attempts += 1
        try:
            x = execute(i, key, timeout)
            if clock()-now > timeout or clock()-start > 180:
                return result('DEADLINE', attempts, len(values))
            if type(x) is not dict or x.get('code') != 'OK':
                return result(x.get('code') if type(x) is dict else 'CHILD', attempts, len(values))
            profile = v.plan()[i].profile
            identity = tuple(x['identity'])
            if profile in ids and ids[profile] != identity:
                return result('GRAPH', attempts, len(values))
            ids[profile] = identity; values.append(x['value']); previous = now
        except Exception:
            return result('CHILD', attempts, len(values))
    try:
        for j in (0, 3):
            d, duration = values[j]
            for k, (a, b) in enumerate(((0, 1), (1, 0)), 1):
                rd, rt = values[j+k]
                if not (v.close(d[a][b], rd, 100, .05) and v.close(duration[a][b], rt, 60, .10)):
                    return result('PARITY', attempts, len(values))
    except Exception:
        return result('CHILD', attempts, len(values))
    return result('OK', attempts, len(values))


def reserve(root):
    """Exclusive one-shot marker; any existing marker means stop, never replay."""
    root.mkdir(parents=True, exist_ok=True)
    with (root/'started.json').open('x', encoding='utf-8') as f:
        json.dump({'task': TASK, 'state': 'STARTED'}, f)
        f.flush(); os.fsync(f.fileno())


def save(root, receipt):
    with (root/'receipt.json').open('x', encoding='utf-8') as f:
        json.dump(receipt, f, sort_keys=True)
        f.flush(); os.fsync(f.fileno())


def guarded_run(root, input_key=t.key_input, execute=child):
    if not LIVE_ENABLED:
        return result('DISABLED', 0, 0)
    if not pins_ok():
        return result('PIN', 0, 0)
    try:
        reserve(root)
    except FileExistsError:
        return result('REPLAY', 0, 0)
    except OSError:
        return result('JOURNAL', 0, 0)
    try:
        key = input_key()
        receipt = run(key, execute)
    except (Exception, KeyboardInterrupt):
        receipt = result('KEY', 0, 0)
    try:
        save(root, receipt)
    except OSError:
        return result('JOURNAL', receipt['attempts'], receipt['validated'])
    return receipt


def fixture(i):
    req, _, body = spec(i)
    old = v.POINTS
    try:
        v.POINTS = POINTS
        x = json.loads(v.fixtures()[i][1])
    finally:
        v.POINTS = old
    field = 'locations' if req.kind == 'matrix' else 'coordinates'
    x['metadata'] = {'service': 'matrix' if req.kind == 'matrix' else 'routing',
                     'query': {'profile': req.profile, field: body[field], 'units': 'm'},
                     'engine': {'version': '9.10.0', 'graph_date': '2026-11-20T00:00:00Z'}}
    return x


class Regression(unittest.TestCase):
    def run_case(self, execute):
        clock = [0]
        def sleep(n): clock[0] += n
        return run('synthetic-key', execute, lambda: clock[0], sleep)
    def mocked(self, i, key, timeout):
        return inspect(i, json.dumps(fixture(i)).encode())
    def test_fixed_fixture(self):
        self.assertTrue(pins_ok()); self.assertEqual(len({(spec(i)[1],json.dumps(spec(i)[2])) for i in range(6)}),6)
    def test_disabled(self):
        with patch.object(t, 'exchange') as network:
            self.assertEqual(worker(0,'fake'), {'code':'DISABLED'}); network.assert_not_called()
        with patch('subprocess.run') as spawn:
            self.assertEqual(child(0,'fake',1), {'code':'DISABLED'}); spawn.assert_not_called()
    def test_pass_mock(self): self.assertEqual(self.run_case(self.mocked),result('OK',6,6))
    def test_stop_quota(self):
        self.assertEqual(self.run_case(lambda i,k,d: {'code':'QUOTA'} if i==1 else self.mocked(i,k,d)),result('QUOTA',2,1))
    def test_routing_metadata(self):
        x=fixture(1); x['metadata']['service']='directions'
        with self.assertRaises(t.Held): inspect(1,json.dumps(x).encode())
    def test_wrong_query(self):
        x=fixture(1); x['metadata']['query']['coordinates'].reverse()
        with self.assertRaises(v.Held): inspect(1,json.dumps(x).encode())
    def test_wrong_units(self):
        x=fixture(0); x['metadata']['query']['units']='km'
        with self.assertRaises(v.Held): inspect(0,json.dumps(x).encode())
    def test_graph_change(self):
        def f(i,k,d):
            x=self.mocked(i,k,d)
            if i==1: x['identity']=('9.10.0','2026-11-21T00:00:00Z')
            return x
        self.assertEqual(self.run_case(f),result('GRAPH',2,1))
    def test_replay(self):
        with tempfile.TemporaryDirectory() as p:
            root=Path(p); reserve(root)
            with self.assertRaises(FileExistsError): reserve(root)
            save(root,result('OK',6,6))
            with self.assertRaises(FileExistsError): save(root,result('OK',6,6))
            self.assertEqual(json.loads((root/'receipt.json').read_text())['attempts'],6)
    def test_guarded_disabled(self):
        with tempfile.TemporaryDirectory() as p, patch.object(t, 'exchange') as network:
            root=Path(p)/'journal'
            self.assertEqual(guarded_run(root),result('DISABLED',0,0)); self.assertFalse(root.exists())
            network.assert_not_called()
    def test_guarded_once(self):
        with tempfile.TemporaryDirectory() as p, patch(__name__+'.LIVE_ENABLED', True), patch(__name__+'.run', return_value=result('OK',6,6)) as mock_run:
            root=Path(p); self.assertEqual(guarded_run(root,lambda:'fake'),result('OK',6,6))
            self.assertEqual(guarded_run(root,lambda:self.fail('repeated prompt')),result('REPLAY',0,0))
            mock_run.assert_called_once()
    def test_redaction(self):
        r=self.run_case(lambda *a: {'code':'synthetic-key'})
        self.assertEqual(r,result('CHILD',1,0)); self.assertNotIn('synthetic-key',str(r))
    def test_pacing(self):
        clock=[0]; starts=[]
        def sleep(n): clock[0]+=n
        def f(i,k,d): starts.append(clock[0]); return self.mocked(i,k,d)
        self.assertEqual(run('fake',f,lambda:clock[0],sleep),result('OK',6,6))
        self.assertEqual(starts,[0,3,6,9,12,15])


if __name__ == '__main__':
    # Separate reviewed activation must enable the literal guard and bind the
    # exact clean checkout, manifest, operation ID and journal/receipt lane.
    if len(sys.argv)==1:
        unittest.main(verbosity=2)
    elif LIVE_ENABLED and len(sys.argv)==3 and sys.argv[1]=='--worker' and sys.argv[2] in tuple(map(str,range(6))):
        try:
            key=sys.stdin.buffer.read(2049).decode('ascii')
            out=worker(int(sys.argv[2]),key) if len(key)<=2048 else {'code':'KEY'}
        except Exception:
            out={'code':'KEY'}
        print(json.dumps(out, separators=(',',':')))
    else:
        print(json.dumps(result('DISABLED',0,0)))
        sys.exit(2)
