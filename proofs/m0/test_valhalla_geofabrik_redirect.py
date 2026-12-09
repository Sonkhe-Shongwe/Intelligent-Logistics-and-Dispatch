import unittest
from valhalla_geofabrik_redirect import LATEST, dated_target


class RedirectTests(unittest.TestCase):
    def test_allowed_relative(self):
        self.assertEqual(dated_target(LATEST, 307, 'south-africa-260801.osm.pbf'), 'https://download.geofabrik.de/africa/south-africa-260801.osm.pbf')

    def test_allowed_absolute(self):
        url = 'https://download.geofabrik.de/africa/south-africa/south-africa-260801.osm.pbf'
        self.assertEqual(dated_target(LATEST, 302, url), url)

    def test_block_origin(self):
        for host in ['http://download.geofabrik.de', 'https://evil.invalid', 'https://download.geofabrik.de.evil.invalid', 'https://evil@download.geofabrik.de', 'https://download.geofabrik.de:443']:
            with self.subTest(host=host), self.assertRaises(ValueError):
                dated_target(LATEST, 307, host + '/africa/south-africa-260801.osm.pbf')

    def test_block_wrong_path(self):
        for path in ['south-africa-latest.osm.pbf', 'south-africa-and-lesotho-260801.osm.pbf', 'south-africa-260801.osm.pbf?x=1', 'south-africa-260801.osm.pbf#x', 'south-africa-260801.osm.pbf?', 'south-africa-260801.osm.pbf.zip', 'south-africa-260832.osm.pbf', 'south-africa-991231.osm.pbf', 'south-africa-260801-internal.osm.pbf', '../south-africa-260801.osm.pbf', '%73outh-africa-260801.osm.pbf', 'south-africa-260801.osm.pbf\n']:
            with self.subTest(path=path), self.assertRaises(ValueError):
                dated_target(LATEST, 307, path)

    def test_block_second_redirect(self):
        with self.assertRaises(ValueError):
            dated_target('https://download.geofabrik.de/africa/south-africa-260801.osm.pbf', 307, 'south-africa-260802.osm.pbf')

    def test_block_status(self):
        with self.assertRaises(ValueError):
            dated_target(LATEST, 200, 'south-africa-260801.osm.pbf')


if __name__ == '__main__':
    unittest.main()
