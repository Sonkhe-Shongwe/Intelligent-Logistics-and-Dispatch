import hashlib
import json
import pathlib
import struct
import tempfile
import unittest
from unittest.mock import patch
import zlib
import regional_capetown_intake as a


def vint(n):
    out=bytearray()
    while n>127: out.append((n&127)|128); n>>=7
    out.append(n);return bytes(out)

def field(k,v):
    return vint(k*8+2)+vint(len(v))+v if isinstance(v,bytes) else vint(k*8)+vint(v)

def frame(kind,raw,compress=False):
    blob=field(2,len(raw))+field(3,zlib.compress(raw)) if compress else field(1,raw)
    header=field(1,kind)+field(3,len(blob))
    return struct.pack('>I',len(header))+header+blob

def graph(info=b'',dense=b'',extra=b'',stamp=1700000000,feature=b'DenseNodes'):
    h=field(4,b'OsmSchema-V0.6')+field(4,feature)+field(32,stamp)
    node=field(1,1)+field(8,1)+field(9,1)
    way=field(1,1)+field(4,info)+field(8,b'\x02\x02')
    group=field(1,node)+field(3,way)+dense+extra
    return frame(b'OSMHeader',h)+frame(b'OSMData',field(1,field(1,b''))+field(2,group),True)

POLY=b'CapeTown\n1\n18.3 -34.3\n18.7 -34.3\n18.7 -33.9\n18.3 -33.9\n18.3 -34.3\nEND\nEND\n'

class Intake(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=pathlib.Path(self.tmp.name)
    def audit(self,data):
        p=self.root/'pbf';p.write_bytes(data);return a.audit(p)
    def test_polygon(self): self.assertGreater(a.polygon(POLY),2000)
    def test_polygon_holds(self):
        for p in (POLY.replace(b'18.7',b'18.47'),POLY.replace(b'18.3 -34.3\nEND',b'18.4 -34.3\nEND'),POLY.replace(b'18.7 -34.3\n18.7 -33.9',b'18.7 -33.9\n18.7 -34.3')):
            with self.assertRaises(ValueError):a.polygon(p)
    def test_checksum_exact(self):
        line=b'a'*32+b'  CapeTown.osm.pbf\n';self.assertEqual(a.checksum(line),'a'*32)
        for raw in (line+line,line.replace(b'CapeTown',b'Elsewhere')):
            with self.assertRaisesRegex(ValueError,'CHECKSUM_ENTRY'):a.checksum(raw)
    def test_valid_pbf(self):
        r=self.audit(graph());self.assertEqual(r['counts'],{'nodes':1,'ways':1,'relations':0});self.assertEqual(r['blocks'],2);self.assertEqual(r['snapshot'],'2023-11-14T22:13:20+00:00')
    def test_contributor_fields(self):
        for k in (3,4,5):
            with self.assertRaisesRegex(ValueError,'CONTRIBUTOR_METADATA'):self.audit(graph(info=field(k,0)))
            with self.assertRaisesRegex(ValueError,'CONTRIBUTOR_METADATA'):self.audit(graph(dense=field(2,field(1,b'\x02')+field(5,field(k,b'\x00')))))
    def test_dense_nodes(self):
        r=self.audit(graph(dense=field(2,field(1,b'\x02\x02')+field(5,field(1,b'\x01\x01')))));self.assertEqual(r['counts']['nodes'],3)
    def test_history(self):
        for data in (graph(feature=b'HistoricalInformation'),graph(info=field(6,0)),graph(extra=field(5,b''))):
            with self.assertRaises(ValueError):self.audit(data)
    def test_snapshot_framing_encoding(self):
        for data in (graph(stamp=0),graph()[:-1],frame(b'OSMHeader',b'x'),graph()+b'\x00'):
            with self.assertRaises(ValueError):self.audit(data)
    def test_raw_cap(self):
        with self.assertRaisesRegex(ValueError,'PBF_RAW_SIZE'):a.decode_blob(field(2,a.BLOCK+1)+field(3,zlib.compress(b'x')))
    def test_peak_memory_hold(self):
        with patch.object(a,'peak_memory',return_value=a.MEMORY+1),self.assertRaisesRegex(ValueError,'AUDIT_MEMORY_TARGET'):self.audit(graph())
    def mock_run(self,fail=None,bad_hash=False,bad_poly=False):
        calls=[];data=graph();root=self.root
        def run(phase,timeout):
            calls.append(phase);self.assertGreater(timeout,0)
            if phase==fail:raise ValueError('TEST_HOLD')
            if phase=='polygon':(root/a.FILES[phase]).write_bytes(b'bad' if bad_poly else POLY)
            elif phase=='checksum':(root/a.FILES[phase]).write_text(('0'*32 if bad_hash else hashlib.md5(data).hexdigest())+'  CapeTown.osm.pbf\n')
            elif phase=='head':a.write_json(root/'head.json',{'bytes':len(data)})
            elif phase=='graph':(root/'graph.part').write_bytes(data)
            elif phase=='audit':a.write_json(root/'audit.json',a.audit(root/'graph.part'))
        return run,calls
    def test_session_success(self):
        run,calls=self.mock_run();r=a.session(self.root,run);self.assertEqual(r['status'],'VALIDATED_INPUT_ONLY');self.assertEqual(calls,['polygon','checksum','head','graph','audit']);self.assertTrue((self.root/'CapeTown.osm.pbf').is_file());self.assertFalse((self.root/'graph.part').exists())
    def test_metadata_hold_no_graph(self):
        run,calls=self.mock_run(bad_poly=True);r=a.session(self.root,run);self.assertEqual(r['status'],'HELD');self.assertEqual(calls,['polygon'])
    def test_hash_hold_cleanup(self):
        run,calls=self.mock_run(bad_hash=True);r=a.session(self.root,run);self.assertEqual(r['reason'],'CHECKSUM_MISMATCH');self.assertEqual(calls,['polygon','checksum','head','graph']);self.assertFalse((self.root/'graph.part').exists())
    def test_audit_hold_cleanup(self):
        run,calls=self.mock_run(fail='audit');r=a.session(self.root,run);self.assertEqual(r['status'],'HELD');self.assertFalse((self.root/'graph.part').exists())
    def test_worker_closed_and_order(self):
        a.write_json(self.root/'receipt.json',{'id':a.ID,'status':'HELD'})
        with self.assertRaisesRegex(ValueError,'SESSION_CLOSED'):a.worker(self.root,'graph')
        a.write_json(self.root/'receipt.json',{'id':a.ID,'status':'CLAIMED'})
        with self.assertRaisesRegex(ValueError,'PHASE_ORDER'):a.worker(self.root,'graph')
    def test_phase_timeout(self):
        with patch.object(a.subprocess,'run',side_effect=a.subprocess.TimeoutExpired('child',1)),self.assertRaisesRegex(ValueError,'TIME_GRAPH'):a.run_phase('graph',1)
    def test_no_redirect(self):self.assertIsNone(a.NoRedirect().redirect_request(None,None,None,None,None))

if __name__=='__main__':unittest.main()
