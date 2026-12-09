import unittest
from valhalla_curl_acquisition import bbbike_target, SECONDARY


class SupplierLinkTests(unittest.TestCase):
    def test_relative_pbf(self):
        self.assertEqual(bbbike_target('<a href="south-africa.osm.pbf">PBF</a>'),
                         SECONDARY+"south-africa.osm.pbf")

    def test_reject_external(self):
        with self.assertRaisesRegex(RuntimeError,"BBBIKE_PBF_LINK_NOT_UNIQUE"):
            bbbike_target('<a href="https://other.invalid/south-africa.osm.pbf">PBF</a>')

    def test_reject_wrong_region_and_query(self):
        with self.assertRaises(RuntimeError):
            bbbike_target('<a href="south-africa-and-lesotho.osm.pbf">x</a><a href="south-africa.osm.pbf?x=1">y</a>')

    def test_ambiguity(self):
        with self.assertRaises(RuntimeError):
            bbbike_target('<a href="south-africa.osm.pbf">x</a><a href="south-africa-261101.osm.pbf">y</a>')


import tempfile
import pathlib
from unittest.mock import patch
import valhalla_curl_acquisition as acq


class AcquisitionFlowTests(unittest.TestCase):
    def exercise(self, mode):
        calls=[]
        def fake(url, path, cap, stage, deadline, head=False):
            calls.append(stage)
            if stage=="GEOFABRIK_HEAD" and mode in ("fallback","both","policy"):
                if mode=="policy":raise RuntimeError("CURL_OR_HTTP_POLICY")
                raise acq.Unavailable("SUPPLIER_UNAVAILABLE")
            if stage=="BBBIKE_HEAD" and mode=="both":
                raise acq.Unavailable("SUPPLIER_UNAVAILABLE")
            if stage=="BBBIKE_LISTING":path.write_text('<a href="south-africa.osm.pbf">PBF</a>')
            elif head:path.write_bytes(b"HTTP/1.1 200 OK\r\nContent-Length: 3\r\n\r\n")
            else:path.write_bytes(b"pbf")
            return path
        def validate(path, supplier):
            calls.append("VALIDATE_"+supplier)
            if mode=="integrity":raise RuntimeError("PBF_FRAME")
        with tempfile.TemporaryDirectory() as d, patch.object(acq,"curl",side_effect=fake),patch.object(acq,"diagnostics"):
            work=pathlib.Path(d)
            if mode in ("both","policy","integrity"):
                with self.assertRaises(RuntimeError):acq.fetch_graph(work,validate)
                self.assertFalse((work/"sa.osm.pbf").exists())
            else:
                acq.fetch_graph(work,validate)
                self.assertEqual((work/"sa.osm.pbf").read_bytes(),b"pbf")
        return calls

    def test_primary(self):
        self.assertEqual(self.exercise("primary"),["GEOFABRIK_HEAD","GEOFABRIK_GET","VALIDATE_geofabrik"])

    def test_fallback(self):
        self.assertEqual(self.exercise("fallback"),["GEOFABRIK_HEAD","BBBIKE_LISTING","BBBIKE_HEAD","BBBIKE_GET","VALIDATE_bbbike"])

    def test_both_unavailable(self):
        self.assertEqual(self.exercise("both"),["GEOFABRIK_HEAD","BBBIKE_LISTING","BBBIKE_HEAD"])

    def test_no_fallback_on_policy(self):
        self.assertEqual(self.exercise("policy"),["GEOFABRIK_HEAD"])

    def test_no_fallback_on_invalid_graph(self):
        self.assertEqual(self.exercise("integrity"),["GEOFABRIK_HEAD","GEOFABRIK_GET","VALIDATE_geofabrik"])

    def test_head_arguments(self):
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"headers"
            def fake(args, **kw):
                self.assertIn("--head",args)
                self.assertNotIn("--max-filesize",args)
                self.assertIn("--ipv4",args)
                p.write_bytes(b"HTTP/1.1 200 OK\r\nContent-Length: 423624704\r\n\r\n")
                return subprocess.CompletedProcess(args,0,"200 0 0.1 0.2 0","")
            with patch.object(acq.subprocess,"run",side_effect=fake):
                acq.curl(acq.PRIMARY,p,65536,"HEAD",acq.time.monotonic()+20,head=True)


class CanonicalSupplierTests(unittest.TestCase):
    def test_canonical_dated_path(self):
        self.assertEqual(acq.PRIMARY, "https://download.geofabrik.de/africa/south-africa/south-africa-261101.osm.pbf")
        self.assertNotIn("latest", acq.PRIMARY)
