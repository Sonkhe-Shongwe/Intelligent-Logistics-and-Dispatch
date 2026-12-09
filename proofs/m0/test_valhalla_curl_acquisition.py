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
