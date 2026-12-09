import pathlib
import struct
import tempfile
import unittest
from unittest.mock import patch
import valhalla_custody_acquisition as a


def vint(n):
    b = bytearray()
    while n > 127:
        b.append((n & 127) | 128); n >>= 7
    b.append(n); return bytes(b)


def field(k, v):
    if isinstance(v, bytes):
        return vint(k*8+2)+vint(len(v))+v
    return vint(k*8)+vint(v)


def block(name, raw):
    blob=field(1,raw); h=field(1,name)+field(3,len(blob))
    return struct.pack('>I',len(h))+h+blob


def graph(stamp=1700000000):
    return block(b'OSMHeader',field(4,b'OsmSchema-V0.6')+field(32,stamp))+block(b'OSMData',b'x')


class CustodyTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.work=pathlib.Path(self.tmp.name); self.now=0; self.calls=[]; self.sleeps=[]
        self.addCleanup(patch.stopall); patch.object(a,'mark').start()

    def sleep(self,n):
        self.sleeps.append(n); self.now+=n

    def run_attempts(self, head, outcomes):
        def send(url,path,cap,deadline,h):
            self.assertEqual((url,h,cap),(a.PRIMARY,head,65536 if head else a.CAP))
            self.calls.append((path.name,deadline)); result,elapsed,data=next(it)
            self.now+=elapsed
            if data is not None: path.write_bytes(data)
            return result
        it=iter(outcomes)
        return a.attempts(self.work,head,lambda:self.now,self.sleep,send)

    def zero(self,code=7,elapsed=1): return a.Outcome(code,0,0,0,0),elapsed,None
    def ok(self,elapsed=1): return a.Outcome(0,200,3,3,0),elapsed,b'pbf'

    def test_head_recovery(self):
        self.run_attempts(True,[self.zero(6,29),self.zero(7,29),self.ok(29)])
        self.assertEqual(self.sleeps,[2,5]); self.assertEqual([x[1] for x in self.calls],[30,61,95])
        self.assertEqual(len(set(x[0] for x in self.calls)),3)

    def test_head_exhausted(self):
        with self.assertRaisesRegex(RuntimeError,'TRANSIENT_EXHAUSTED'):
            self.run_attempts(True,[self.zero(),self.zero(),self.zero()])
        self.assertEqual(len(self.calls),3)

    def test_get_shared_budget(self):
        self.run_attempts(False,[self.zero(28,40),self.ok(500)])
        self.assertEqual([x[1] for x in self.calls],[600,600]); self.assertEqual(self.sleeps,[2])

    def test_get_budget_exhausted(self):
        with self.assertRaisesRegex(RuntimeError,'ACQUISITION_TIME'):
            self.run_attempts(False,[self.zero(28,599)])
        self.assertEqual(len(self.calls),1)

    def test_get_partial_terminal(self):
        with self.assertRaisesRegex(RuntimeError,'CURL_OR_HTTP_POLICY'):
            self.run_attempts(False,[(a.Outcome(28,0,1,1,0),1,b'x')])
        self.assertEqual(len(self.calls),1)

    def test_http_tls_rights_cap_terminal(self):
        for exit,http,ssl in [(0,429,0),(0,403,0),(0,301,0),(0,503,0),(60,0,20),(63,0,0),(23,0,0),(28,200,0),(7,0,20)]:
            with self.subTest(exit=exit,http=http,ssl=ssl),self.assertRaisesRegex(RuntimeError,'CURL_OR_HTTP_POLICY'):
                self.run_attempts(True,[(a.Outcome(exit,http,0,0,ssl),0,None)])
        self.assertEqual(len(self.calls),9); self.assertEqual(self.sleeps,[])

    def test_retryable_codes_only(self):
        self.assertEqual({i for i in range(100) if a.Outcome(i,0,0,0,0).retryable},a.TRANSIENT)
        self.assertFalse(a.Outcome(7,0,1,0,0).retryable)
        self.assertFalse(a.Outcome(7,0,0,1,0).retryable)

    def test_malformed_headers(self):
        p=self.work/'headers'
        for raw in [b'HTTP/2 200\r\n\r\n',b'HTTP/2 200\r\nContent-Length: 536870913\r\n\r\n',b'HTTP/2 200\r\nContent-Length: 0\r\n\r\n',b'HTTP/2 200\r\nContent-Length: 2\r\nContent-Length: 2\r\n\r\n',b'HTTP/2 301\r\nContent-Length: 2\r\n\r\n']:
            p.write_bytes(raw)
            with self.assertRaises(RuntimeError): a.expected_length(p)

    def take(self,data,declared=None):
        def take(work,head):
            p=work/('head' if head else 'body.part')
            p.write_bytes(('HTTP/2 200\r\nContent-Length: %d\r\n\r\n'%(len(data) if declared is None else declared)).encode() if head else data)
            return p
        return take

    def test_atomic_intake_and_rehash(self):
        data=graph(); r=a.fetch_graph(self.work,self.take(data))
        self.assertEqual(r['snapshot'],'2023-11-14T22:13:20+00:00')
        self.assertFalse((self.work/'body.part').exists()); self.assertEqual(a.verify_graph(self.work),r)
        (self.work/'sa.osm.pbf').write_bytes(data[:-1]+b'z')
        with self.assertRaisesRegex(RuntimeError,'GRAPH_RECEIPT_MISMATCH'): a.verify_graph(self.work)

    def test_size_failure_no_promotion(self):
        with self.assertRaisesRegex(RuntimeError,'GRAPH_SIZE_CHANGED'): a.fetch_graph(self.work,self.take(graph(),1))
        self.assertFalse((self.work/'sa.osm.pbf').exists())

    def test_framing_failure_no_promotion(self):
        with self.assertRaises(RuntimeError): a.fetch_graph(self.work,self.take(graph()[:-1]))
        self.assertFalse((self.work/'sa.osm.pbf').exists())

    def test_invalid_snapshot_no_promotion(self):
        with self.assertRaisesRegex(RuntimeError,'PBF_SNAPSHOT'): a.fetch_graph(self.work,self.take(graph(0)))
        self.assertFalse((self.work/'sa.osm.pbf').exists())

    def test_existing_input_held(self):
        p=self.work/'sa.osm.pbf'; p.write_bytes(b'old')
        with self.assertRaisesRegex(RuntimeError,'GRAPH_EXISTS'): a.fetch_graph(self.work,self.take(graph()))
        self.assertEqual(p.read_bytes(),b'old')

    def test_missing_receipt_held(self):
        (self.work/'sa.osm.pbf').write_bytes(graph())
        with self.assertRaisesRegex(RuntimeError,'GRAPH_RECEIPT'): a.verify_graph(self.work)
