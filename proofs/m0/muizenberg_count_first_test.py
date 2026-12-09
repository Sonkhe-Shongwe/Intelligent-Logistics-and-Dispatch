import datetime as dt
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch, MagicMock
import muizenberg_count_first as r
from muizenberg_graph_intake import Tests as IntakeTests


def count_data(n=42):
    return {'osm3s':{'timestamp_osm_base':'2026-12-09T00:00:00Z'},'elements':[{'type':'count','id':0,'tags':{'nodes':'0','ways':str(n),'relations':'0','total':str(n)}}]}


class CountFirstTests(unittest.TestCase):
    def execute(self, statuses=(200,200), *, count=None, retry=None, invalid_graph=False, failure=None):
        with tempfile.TemporaryDirectory() as d, patch('builtins.print'), patch.object(r.time,'sleep') as sleep, patch.object(r,'connect',return_value=MagicMock()), patch.object(r.http.client,'HTTPSConnection') as factory:
            root=Path(d); calls=[]; timeouts=[]
            def launch(phase):
                if failure==phase:
                    raise subprocess.TimeoutExpired('mock',r.LIMITS[phase][4])
                idx=('count','graph').index(phase)
                conn=factory.return_value; response=conn.getresponse.return_value
                response.status=statuses[idx]
                payload=json.dumps(count if count is not None else count_data()).encode() if phase=='count' else (b'{}' if invalid_graph else json.dumps(IntakeTests().fixture()).encode())
                response.getheader.side_effect=lambda k,default=None: {'Content-Type':'application/json','Content-Length':str(len(payload)),'Retry-After':retry}.get(k,default)
                response.read.return_value=payload
                def request(method,path,body,headers):
                    calls.append(phase)
                    self.assertEqual((method,path),('POST','/api/interpreter'))
                    self.assertEqual(r.urllib.parse.parse_qs(body.decode()),{'data':[r.LIMITS[phase][0]]})
                    self.assertTrue((root/phase/'claim.json').is_file())
                    timeouts.append(r.LIMITS[phase][4])
                conn.request.side_effect=request
                try:
                    r.attempt(root,phase); return 0
                except Exception:
                    return 1
            with patch.object(r,'launch',side_effect=launch):
                code=r.run(root); summary=r.load(root/'terminal.json')
                with self.assertRaises(FileExistsError): r.run(root)
                self.assertEqual(summary['http_claims'],len(calls))
                self.assertEqual(len(list(root.glob('*/graph.json'))),int(summary['status']=='STRUCTURE_ONLY'))
                return code,summary,calls,sleep.call_count,timeouts
    def test_success(self):
        code,s,c,w,t=self.execute(); self.assertEqual((code,c,w,t),(0,['count','graph'],1,[90,180]));self.assertEqual(s['phases'][0]['receipt']['ways'],42)
        self.assertEqual([x['stage'] for x in s['phases'][1]['stages']],['SEND','HEADERS','BODY','VALIDATION','COMPLETE'])
    def test_count_http_failure(self):
        for status in (400,429,504,302):
            with self.subTest(status=status):
                code,s,c,w,t=self.execute((status,200)); self.assertEqual((code,c,w),(1,['count'],0));self.assertEqual(s['phases'][0]['http_status'],status)
    def test_count_limit(self):
        for n in (0,50001):
            code,s,c,w,t=self.execute(count=count_data(n));self.assertEqual((code,c,w),(1,['count'],0))
    def test_count_malformed(self):
        for bad in ({},dict(count_data(),remark='timeout'),{'elements':[]},dict(count_data(),elements=[{'type':'way','id':1,'nodes':[1,2]}])):
            code,s,c,w,t=self.execute(count=bad);self.assertEqual((code,c,w),(1,['count'],0))
    def test_count_mismatch(self):
        bad=count_data();bad['elements'][0]['tags']['total']='43'
        code,s,c,w,t=self.execute(count=bad);self.assertEqual((code,c,w),(1,['count'],0))
    def test_graph_failure_no_retry(self):
        code,s,c,w,t=self.execute((200,503));self.assertEqual((code,c,w),(1,['count','graph'],1))
    def test_invalid_graph_no_retry(self):
        code,s,c,w,t=self.execute(invalid_graph=True);self.assertEqual((code,c,w),(1,['count','graph'],1));self.assertEqual(s['phases'][1]['http_status'],200)
    def test_count_timeout(self):
        code,s,c,w,t=self.execute(failure='count');self.assertEqual((code,c,w),(1,[],0))
    def test_graph_timeout(self):
        code,s,c,w,t=self.execute(failure='graph');self.assertEqual((code,c,w),(1,['count'],1))
    def test_delay(self):
        now=dt.datetime(2026,12,9,tzinfo=dt.timezone.utc)
        self.assertEqual(r.delay_after(None,now),60);self.assertEqual(r.delay_after('90',now),91);self.assertEqual(r.delay_after('Wed, 09 Dec 2026 00:01:30 GMT',now),91)
        for header in ('121','invalid'):
            code,s,c,w,t=self.execute(retry=header);self.assertEqual((code,c,w),(1,['count'],0))
    def test_count_byte_cap_duplicate(self):
        for raw in (b'x'*16385,b'{"x":1,"x":2}'):
            with self.assertRaises(ValueError):r.count_receipt(raw)
    def test_no_permit(self):
        with tempfile.TemporaryDirectory() as d, patch.object(r,'connect') as connect:
            with self.assertRaisesRegex(ValueError,'NO_PERMIT'):r.attempt(Path(d),'graph')
            connect.assert_not_called()
    def test_body_caps(self):
        response=MagicMock(status=200);response.getheader.side_effect=lambda k,default=None:{'Content-Type':'application/json','Content-Length':'16385'}.get(k,default)
        with self.assertRaisesRegex(ValueError,'BYTE_CAP'):r.read_body(response,16384)
        response.read.assert_not_called()


if __name__=='__main__':
    unittest.main()
