import unittest
from muizenberg_http_diagnostic import http_failure

class Fake:
    def __init__(self, status, body=b'', headers=None):
        self.status, self.body, self.headers = status, body, headers or {}
        self.read_size = None
    def getheader(self, key, default=None):
        return self.headers.get(key, default)
    def read(self, n):
        self.read_size = n
        if isinstance(self.body, Exception):
            raise self.body
        return self.body[:n]

class Tests(unittest.TestCase):
    def test_parse(self):
        r = Fake(400, b'Error: line 7: parse error: private body')
        self.assertEqual(http_failure(r), {'http_status':400,'retry_after_seconds':None,'error_kind':'QUERY_REJECTED','body_hint':'QUERY_PARSE_OR_STATIC_ERROR','query_error_line':7})
        self.assertEqual(r.read_size,4096)
    def test_rate(self):
        r = http_failure(Fake(429,b'Too Many Requests',{'Retry-After':'30'}))
        self.assertEqual((r['error_kind'],r['retry_after_seconds'],r['body_hint']),('RATE_LIMIT',30,'RATE_LIMIT'))
    def test_gateway(self):
        r = http_failure(Fake(504,b'Runtime error: Query timed out'))
        self.assertEqual((r['http_status'],r['body_hint']),(504,'TIMEOUT'))
    def test_unreadable(self):
        self.assertEqual(http_failure(Fake(503,OSError('offline')))['http_status'],503)
    def test_encoded(self):
        r=Fake(400,b'encoded',{'Content-Encoding':'gzip'})
        self.assertEqual(http_failure(r)['body_hint'],'UNAVAILABLE')
        self.assertIsNone(r.read_size)
    def test_no_echo(self):
        r=http_failure(Fake(502,b'PRIVATE TOKEN',{'Retry-After':'PRIVATE TOKEN'}))
        self.assertNotIn('PRIVATE TOKEN',str(r))
        self.assertIsNone(r['retry_after_seconds'])

if __name__ == '__main__':
    unittest.main()
