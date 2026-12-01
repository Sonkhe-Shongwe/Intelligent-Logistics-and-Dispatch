"""D-165: transport source for review; CLI runs mocks only, never live requests."""
import datetime
import getpass
import http.client
import json
import re
import ssl
import sys
import time
import unittest
import warnings
from unittest.mock import Mock, patch

HOST = 'api.heigit.org'
BASE = '/openrouteservice/v2/'
CAP = 1048576
REQUEST_CAP = 4096
PATHS = tuple(BASE + k + '/' + p + suffix for p in ('driving-car', 'driving-hgv')
              for k, suffix in (('matrix', ''), ('directions', '/geojson'), ('directions', '/geojson')))


class Held(Exception):
    pass


def check(ok, code):
    if not ok:
        raise Held(code)


def key_input():
    """Future local foreground use only; reject an echoing fallback."""
    check(sys.stdin.isatty() and sys.stderr.isatty(), 'TTY_REQUIRED')
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', getpass.GetPassWarning)
            key = getpass.getpass('HeiGIT key (not echoed): ')
        check(type(key) is str and 1 <= len(key) <= 2048 and key.isascii() and
              all(33 <= ord(c) <= 126 for c in key), 'KEY_FORMAT')
        return key
    except (getpass.GetPassWarning, EOFError, OSError, KeyboardInterrupt):
        raise Held('KEY_INPUT') from None


def remaining(deadline):
    left = deadline - time.monotonic()
    check(left > 0, 'DEADLINE')
    return left


def exchange(path, body, key, deadline):
    """One reviewed HTTPS attempt. Not wired to any live entry point.

    Cooperative monotonic checks and socket timeout; an outer process watchdog
    is still required for a hard wall-clock bound, including DNS/TLS/header reads.
    """
    check(path in PATHS, 'TARGET')
    check(type(body) is bytes and 0 < len(body) <= REQUEST_CAP, 'REQUEST_CAP')
    check(type(key) is str and 1 <= len(key) <= 2048 and key.isascii() and
          all(33 <= ord(c) <= 126 for c in key), 'KEY_FORMAT')
    conn = None
    try:
        conn = http.client.HTTPSConnection(HOST, 443, timeout=remaining(deadline),
                                           context=ssl.create_default_context())
        conn.connect()
        conn.sock.settimeout(remaining(deadline))
        conn.request('POST', path, body=body, headers={'Authorization': key,
                     'Content-Type': 'application/json', 'Accept': 'application/json, application/geo+json',
                     'Accept-Encoding': 'identity', 'Connection': 'close'})
        conn.sock.settimeout(remaining(deadline))
        response = conn.getresponse()
        remaining(deadline)
        check(response.status == 200, {401:'AUTH', 403:'FORBIDDEN', 429:'QUOTA'}.get(response.status, 'HTTP_FAILURE'))
        check(response.getheader('Content-Encoding', 'identity').lower() == 'identity', 'ENCODING')
        check(response.getheader('Content-Type', '').split(';')[0].strip().lower() in
              ('application/json', 'application/geo+json'), 'CONTENT_TYPE')
        length = response.getheader('Content-Length')
        if length is not None:
            check(length.isascii() and length.isdecimal() and len(length) <= 10 and int(length) <= CAP, 'RESPONSE_CAP')
        data = bytearray()
        while True:
            remaining(deadline)
            if conn.sock is not None:
                conn.sock.settimeout(remaining(deadline))
            chunk = response.read1(min(65536, CAP+1-len(data)))
            remaining(deadline)
            if not chunk:
                break
            data.extend(chunk)
            check(len(data) <= CAP, 'RESPONSE_CAP')
        check(length is None or len(data) == int(length), 'TRUNCATED')
        return bytes(data)
    except Held:
        raise
    except (OSError, http.client.HTTPException, ValueError):
        raise Held('TRANSPORT') from None
    finally:
        if conn is not None:
            conn.close()


def provenance(payload, profile, service):
    """Validate metadata in memory; never return it in a published receipt."""
    try:
        meta = payload['metadata']; engine = meta['engine']; query = meta['query']
        check(meta['service'] == service and query['profile'] == profile, 'PROVENANCE')
        version, graph = engine['version'], engine['graph_date']
        check(type(version) is str and re.fullmatch(r'[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}', version), 'PROVENANCE')
        check(type(graph) is str and re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z', graph), 'PROVENANCE')
        datetime.datetime.strptime(graph, '%Y-%m-%dT%H:%M:%SZ')
        return version, graph
    except (KeyError, TypeError, ValueError):
        raise Held('PROVENANCE') from None


class Regression(unittest.TestCase):
    def setUp(self):
        self.connection = Mock(); self.response = Mock(status=200)
        self.connection.getresponse.return_value = self.response
        self.response.getheader.side_effect = lambda k, d=None: {'Content-Type':'application/json'}.get(k,d)
        self.response.read1.side_effect = [b'{}', b'']
        self.p = patch('http.client.HTTPSConnection', return_value=self.connection)
        self.factory = self.p.start(); self.addCleanup(self.p.stop)

    def run_exchange(self, path=PATHS[0], body=b'{}', key='synthetic-key', seconds=20):
        return exchange(path, body, key, time.monotonic()+seconds)

    def held(self, code, **kw):
        with self.assertRaisesRegex(Held, '^'+code+'$'):
            self.run_exchange(**kw)

    def test_exact_tls_post(self):
        self.assertEqual(self.run_exchange(), b'{}')
        self.assertEqual(self.factory.call_args.args, (HOST,443))
        ctx = self.factory.call_args.kwargs['context']
        self.assertTrue(ctx.check_hostname and ctx.verify_mode == ssl.CERT_REQUIRED)
        self.assertEqual(self.connection.request.call_args.args, ('POST', PATHS[0]))
        self.assertEqual(self.connection.request.call_args.kwargs['headers']['Authorization'], 'synthetic-key')
        self.connection.close.assert_called_once()

    def test_target(self):
        self.held('TARGET', path=PATHS[0]+'?key=secret'); self.factory.assert_not_called()
    def test_request_cap(self):
        self.held('REQUEST_CAP', body=b'x'*(REQUEST_CAP+1)); self.factory.assert_not_called()
    def test_key_format(self):
        self.held('KEY_FORMAT', key='abc\r\n'); self.factory.assert_not_called()
    def test_deadline(self):
        self.held('DEADLINE', seconds=-1); self.factory.assert_not_called()
    def test_http_failure_no_retry(self):
        for status, code in ((301,'HTTP_FAILURE'), (401,'AUTH'), (403,'FORBIDDEN'), (429,'QUOTA'), (500,'HTTP_FAILURE')):
            self.connection.reset_mock(); self.response.status=status
            self.held(code); self.connection.request.assert_called_once(); self.connection.close.assert_called_once()
        self.response.read1.assert_not_called()
    def test_encoding(self):
        self.response.getheader.side_effect=lambda k,d=None: {'Content-Encoding':'gzip'}.get(k,d)
        self.held('ENCODING'); self.response.read1.assert_not_called()
    def test_content_type(self):
        self.response.getheader.side_effect=lambda k,d=None: {'Content-Type':'text/html'}.get(k,d)
        self.held('CONTENT_TYPE')
    def test_declared_cap(self):
        self.response.getheader.side_effect=lambda k,d=None: {'Content-Type':'application/json','Content-Length':str(CAP+1)}.get(k,d)
        self.held('RESPONSE_CAP'); self.response.read1.assert_not_called()
    def test_stream_cap(self):
        self.response.read1.side_effect=[b'x'*65536]*16+[b'x']
        self.held('RESPONSE_CAP')
    def test_truncated(self):
        self.response.getheader.side_effect=lambda k,d=None: {'Content-Type':'application/json','Content-Length':'10'}.get(k,d)
        self.held('TRUNCATED')
    def test_transport_redaction(self):
        self.connection.connect.side_effect=OSError('synthetic-key')
        self.held('TRANSPORT'); self.connection.close.assert_called_once()
    def test_key_no_tty(self):
        with patch('sys.stdin.isatty', return_value=False), patch('getpass.getpass') as prompt:
            with self.assertRaisesRegex(Held, 'TTY_REQUIRED'): key_input()
            prompt.assert_not_called()
    def test_key_warning(self):
        with patch('sys.stdin.isatty', return_value=True), patch('sys.stderr.isatty', return_value=True), patch('getpass.getpass', side_effect=getpass.GetPassWarning):
            with self.assertRaisesRegex(Held, 'KEY_INPUT'): key_input()
    def test_key_mock(self):
        with patch('sys.stdin.isatty', return_value=True), patch('sys.stderr.isatty', return_value=True), patch('getpass.getpass', return_value='synthetic-key'):
            self.assertEqual(key_input(), 'synthetic-key')
    def test_provenance(self):
        x={'metadata':{'service':'matrix','query':{'profile':'driving-car'},'engine':{'version':'9.10.0','graph_date':'2026-11-20T00:00:00Z'}}}
        self.assertEqual(provenance(x,'driving-car','matrix'), ('9.10.0','2026-11-20T00:00:00Z'))
        with self.assertRaisesRegex(Held,'PROVENANCE'): provenance(x,'driving-hgv','matrix')
        x['metadata']['engine']['graph_date']='2026-02-31T00:00:00Z'
        with self.assertRaisesRegex(Held,'PROVENANCE'): provenance(x,'driving-car','matrix')


if __name__ == '__main__':
    unittest.main(verbosity=2)
