import datetime as dt
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import muizenberg_graph_recovery as r
from muizenberg_graph_intake import Tests as IntakeTests, QUERY


class RecoveryTests(unittest.TestCase):
    def execute(self,statuses,*,retry_header=None,body_hint=b'gateway unavailable',invalid=False,timeout=False):
        with tempfile.TemporaryDirectory() as tmp, patch('builtins.print'), patch.object(r.time,'sleep') as sleep, patch.object(r.http.client,'HTTPSConnection') as factory:
            root=Path(tmp)
            raw=json.dumps(IntakeTests().fixture()).encode()
            calls=[]
            def launch(n):
                if timeout:
                    raise subprocess.TimeoutExpired('mock',60)
                status=statuses[n-1]
                conn=factory.return_value
                def request(method,path,body,headers):
                    self.assertTrue((root/f'attempt-{n}/claim.json').is_file())
                    self.assertEqual((method,path),('POST','/api/interpreter'))
                    self.assertEqual(r.urllib.parse.parse_qs(body.decode()),{'data':[QUERY]})
                    calls.append(n)
                conn.request.side_effect=request
                response=conn.getresponse.return_value
                response.status=status
                payload=(b'{}' if invalid else raw) if status==200 else body_hint
                response.getheader.side_effect=lambda k,d=None: {'Content-Type':'application/json','Content-Length':str(len(payload)),'Retry-After':retry_header}.get(k,d)
                response.read.return_value=payload
                try:
                    r.attempt(root,n)
                    return 0
                except Exception:
                    return 1
            with patch.object(r,'launch',side_effect=launch):
                code=r.run(root)
                summary=r.load(root/'terminal.json')
                with self.assertRaises(FileExistsError): r.run(root)
                self.assertEqual(summary['http_claims'],len(calls))
                self.assertEqual(len(list(root.glob('attempt-*/graph.json'))),int(summary['status']=='STRUCTURE_ONLY'))
                return code,summary,calls,sleep.call_count
    def test_success_stops(self):
        code,s,c,w=self.execute([200]);self.assertEqual((code,c,w),(0,[1],0))
    def test_retry_then_success(self):
        code,s,c,w=self.execute([503,200]);self.assertEqual((code,c,w),(0,[1,2],1))
        self.assertEqual(s['attempts'][0]['diagnostic']['http_status'],503)
    def test_two_failures(self):
        code,s,c,w=self.execute([429,504],retry_header='90');self.assertEqual((code,c,w),(1,[1,2],1))
        self.assertEqual(s['attempts'][0]['retry_delay_seconds'],91)
    def test_permanent(self):
        for status in (400,403,406,302):
            with self.subTest(status=status):
                code,s,c,w=self.execute([status]);self.assertEqual((code,c,w),(1,[1],0))
    def test_invalid_200(self):
        code,s,c,w=self.execute([200],invalid=True);self.assertEqual((code,c,w),(1,[1],0))
        self.assertEqual(s['attempts'][0]['http_status'],200)
        self.assertIn('error',s['attempts'][0])
    def test_memory_or_parse(self):
        for body in (b'out of memory',b'line 4: parse error'):
            code,s,c,w=self.execute([504],body_hint=body);self.assertEqual((code,c,w),(1,[1],0))
    def test_retry_after(self):
        now=dt.datetime(2026,12,9,tzinfo=dt.timezone.utc)
        d={'http_status':429,'body_hint':'RATE_LIMIT'}
        self.assertEqual(r.delay_for(d,None,now),60)
        self.assertEqual(r.delay_for(d,'Wed, 09 Dec 2026 00:01:30 GMT',now),91)
        self.assertIsNone(r.delay_for(d,'121',now))
        self.assertIsNone(r.delay_for(d,'invalid',now))
    def test_timeout_no_retry(self):
        code,s,c,w=self.execute([],timeout=True);self.assertEqual((code,c,w),(1,[],0))
    def test_no_permit(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(r.http.client,'HTTPSConnection') as factory:
            with self.assertRaisesRegex(ValueError,'NO_PERMIT'): r.attempt(Path(tmp),2)
            factory.assert_not_called()


if __name__=='__main__':
    unittest.main()
