import pathlib
import tempfile
import unittest
from unittest.mock import patch
import valhalla_measured_acquisition as acq


class MeasuredTests(unittest.TestCase):
    def run_case(self, mode):
        calls=[]
        def fake(url, path, cap, stage, deadline, head=False):
            calls.append(stage)
            self.assertEqual(url, acq.PRIMARY)
            self.assertGreater(deadline-acq.time.monotonic(), 29 if head else 599)
            self.assertLessEqual(deadline-acq.time.monotonic(), 30 if head else 600)
            if head:
                size = acq.CAP+1 if mode=='oversize' else 3
                path.write_bytes(f'HTTP/1.1 200 OK\r\nContent-Length: {size}\r\n\r\n'.encode())
            elif mode=='timeout':
                raise RuntimeError('TIMEOUT')
            else:
                path.write_bytes(b'xx' if mode=='short' else b'pbf')
        def validate(path, supplier):
            calls.append('VALIDATE')
            self.assertEqual(supplier,'geofabrik')
            if mode=='invalid':raise RuntimeError('PBF_FRAME')
        with tempfile.TemporaryDirectory() as d, patch.object(acq,'curl',side_effect=fake), patch.object(acq,'diagnostics'):
            work=pathlib.Path(d)
            if mode=='pass':
                acq.fetch_graph(work,validate)
                self.assertEqual((work/'sa.osm.pbf').read_bytes(),b'pbf')
            else:
                with self.assertRaises(RuntimeError):acq.fetch_graph(work,validate)
                self.assertFalse((work/'sa.osm.pbf').exists())
        return calls

    def test_success(self):self.assertEqual(self.run_case('pass'),['GEOFABRIK_HEAD','GEOFABRIK_GET','VALIDATE'])
    def test_oversize(self):self.assertEqual(self.run_case('oversize'),['GEOFABRIK_HEAD'])
    def test_timeout(self):self.assertEqual(self.run_case('timeout'),['GEOFABRIK_HEAD','GEOFABRIK_GET'])
    def test_short(self):self.assertEqual(self.run_case('short'),['GEOFABRIK_HEAD','GEOFABRIK_GET'])
    def test_invalid(self):self.assertEqual(self.run_case('invalid'),['GEOFABRIK_HEAD','GEOFABRIK_GET','VALIDATE'])
